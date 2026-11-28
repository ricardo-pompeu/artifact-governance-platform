# SPDX-License-Identifier: MIT
"""CLI nativa; o sandbox só analisa e exporta, sem execução genérica no host."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from . import VERSION
from .core import Client, DiscoveryError, installation_check


def in_sandbox():
    return Path('/.flatpak-info').exists()


def origin_data(origin):
    return {key: value for key, value in vars(origin).items() if key not in ('reference', 'project')} | {'project': origin.project.full_name}


def show_origin(origin):
    for title, value in (
        ('Projeto', origin.project.full_name), ('Aplicativo', origin.application_id),
        ('Canal', origin.branch), ('Origem', origin.repository_url),
        ('Nome sugerido', origin.remote_name), ('Chave pública', origin.fingerprint),
        ('SHA-256 da referência', origin.reference_sha256),
    ):
        print(f'{title}: {value}')
    print('Identificar a chave não equivale a auditar o código. As assinaturas são verificadas pelo Flatpak na instalação.')


def normalize_fingerprint(value):
    return ''.join(value.split()).upper()


def confirm(origin, expected, yes, stdin=None):
    stdin = stdin or sys.stdin
    if expected:
        if normalize_fingerprint(expected) != origin.fingerprint:
            raise DiscoveryError('A chave encontrada não corresponde à impressão digital esperada. Nada foi instalado.')
    if yes:
        if not expected:
            raise DiscoveryError('--yes exige --fingerprint com a chave esperada, obtida por uma fonte confiável.')
        return
    if not stdin.isatty():
        raise DiscoveryError('Sem terminal interativo: use --yes e --fingerprint ou faça apenas inspect/reference.')
    print('Compare a chave com o mantenedor. Para autorizar, digite a impressão digital completa: ', end='', flush=True)
    if normalize_fingerprint(stdin.readline()) != origin.fingerprint:
        raise DiscoveryError('Confirmação não corresponde à chave. Nada foi instalado.')


def preflight(flatpak, origin, scope):
    # Evite criar uma segunda instalação no outro escopo sem o usuário perceber.
    other = 'system' if scope == 'user' else 'user'
    result = subprocess.run([flatpak, 'info', '--'+other, '--show-origin', origin.application_id], capture_output=True, text=True)
    if result.returncode == 0:
        raise DiscoveryError(f'O aplicativo já existe no escopo {other}. Use --scope {other} para não criar outra instalação.')
    remotes = subprocess.run([flatpak, 'remotes', '--'+scope, '--columns=name,url,options'], check=True, capture_output=True, text=True)
    for line in remotes.stdout.splitlines():
        fields = line.split('\t')
        if len(fields) < 2: continue
        name, url = fields[:2]
        if name == origin.remote_name and url.rstrip('/') != origin.repository_url.rstrip('/'):
            raise DiscoveryError('O nome sugerido já pertence a outra origem. Nada foi alterado.')
        if url.rstrip('/') == origin.repository_url.rstrip('/') and any('no-gpg-verify' in option for option in fields[2:]):
            raise DiscoveryError('A verificação GPG dessa origem está desativada. Corrija a configuração antes de instalar.')


def install(origin, scope, expected, yes, dry_run=False):
    show_origin(origin)
    if expected and normalize_fingerprint(expected) != origin.fingerprint:
        raise DiscoveryError('A chave encontrada não corresponde à impressão digital esperada.')
    if dry_run:
        print(f'Plano: flatpak install --{scope} --or-update --from [referência validada, SHA-256 {origin.reference_sha256}]')
        print('Simulação: nenhuma origem ou instalação foi alterada.')
        return 0
    if in_sandbox():
        raise DiscoveryError('A CLI está no sandbox Flatpak e não executa comandos no host. Exporte com "agp reference URL --output -" redirecionado pelo terminal do host e instale o arquivo com "flatpak install --user --from arquivo.flatpakref". Para instalação direta, use a CLI nativa.')
    flatpak = shutil.which('flatpak')
    if flatpak is None:
        raise DiscoveryError('Flatpak não está instalado no host. inspect/reference funcionam sem ele; a instalação exige o Flatpak configurado pelo administrador.')
    preflight(flatpak, origin, scope)
    confirm(origin, expected, yes)
    with tempfile.TemporaryDirectory(prefix='agp-install-') as temporary:
        path = Path(temporary)/'application.flatpakref'
        path.write_bytes(origin.reference)
        path.chmod(0o600)
        command = [flatpak, 'install', '--'+scope, '--or-update', '--from']
        if yes: command.append('--noninteractive')
        command.append(str(path))
        result = subprocess.run(command)
    if result.returncode != 0:
        print('O Flatpak não concluiu a operação. Consulte a mensagem acima; a execução pode ter baixado dependências ou criado uma origem.', file=sys.stderr)
        return result.returncode if result.returncode > 0 else 1
    print('O Flatpak concluiu a instalação/atualização. Confira: flatpak list --app --columns=application,origin')
    return 0


def export_reference(origin, destination):
    if destination == '-':
        sys.stdout.buffer.write(origin.reference)
        return
    path = Path(destination)
    # Não sobrescreva arquivos existentes, nem siga links na criação.
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'wb') as file:
        file.write(origin.reference)
    print(f'Referência exportada: {path}\nSHA-256: {origin.reference_sha256}')


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    # Compatibilidade com o diagnóstico automatizado da versão inicial.
    if argv == ['--check']: argv = ['check', '--json']
    elif len(argv) == 2 and argv[0] == '--inspect': argv = ['inspect', argv[1], '--json']
    parser = argparse.ArgumentParser(prog='agp', description='Analise origens Flatpak publicadas e instale pelo terminal após conferir a chave.')
    parser.add_argument('--version', action='version', version='AGP '+VERSION)
    commands = parser.add_subparsers(dest='command')
    check = commands.add_parser('check', help='diagnóstico local do pacote')
    check.add_argument('--json', action='store_true')
    inspect = commands.add_parser('inspect', help='consultar uma origem, sem instalar')
    inspect.add_argument('project'); inspect.add_argument('--json', action='store_true')
    reference = commands.add_parser('reference', help='exportar os bytes da referência analisada')
    reference.add_argument('project'); reference.add_argument('--output', required=True, help='arquivo novo ou - para stdout')
    reference.add_argument('--fingerprint')
    installation = commands.add_parser('install', help='instalar/atualizar pelo Flatpak do host; CLI nativa')
    installation.add_argument('project'); installation.add_argument('--scope', choices=('user','system'), default='user')
    installation.add_argument('--fingerprint'); installation.add_argument('--yes', action='store_true')
    installation.add_argument('--dry-run', action='store_true')
    args = parser.parse_args(argv)
    if args.command in (None, 'check'):
        report = installation_check()
        if args.command == 'check' and args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            state = 'instalado com sucesso' if report['status']=='installed' else 'em modo de desenvolvimento'
            print(f"Artifact Governance Platform {state} — {report['passed']}/{report['total']} verificações locais; versão {VERSION}; modo {report['mode']}.")
            if args.command is None: parser.print_help()
        return 0 if args.command is None or report['status']=='installed' else 1
    try:
        origin = Client().discover(args.project)
        if args.command == 'inspect':
            if args.json: print(json.dumps(origin_data(origin), ensure_ascii=False, indent=2))
            else: show_origin(origin)
            return 0
        if args.command == 'reference':
            if args.fingerprint and normalize_fingerprint(args.fingerprint) != origin.fingerprint:
                raise DiscoveryError('A chave encontrada não corresponde à impressão digital esperada.')
            export_reference(origin, args.output)
            return 0
        return install(origin,args.scope,args.fingerprint,args.yes,args.dry_run)
    except (DiscoveryError, OSError, subprocess.SubprocessError) as error:
        print(f'agp: {error}', file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print('\nagp: operação interrompida pelo usuário.', file=sys.stderr)
        return 130
