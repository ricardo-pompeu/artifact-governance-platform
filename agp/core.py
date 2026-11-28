# SPDX-License-Identifier: MIT
"""Descoberta somente leitura. Nenhum código remoto é executado.

A impressão digital identifica a chave OpenPGP; não valida suas assinaturas.
A verificação da origem e do conteúdo instalado é responsabilidade do Flatpak.
"""
import base64
import configparser
from dataclasses import dataclass
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import Request, HTTPSHandler, HTTPRedirectHandler, build_opener
from . import APP_ID, VERSION

MAX_DOWNLOAD = 1024 * 1024

class DiscoveryError(ValueError):
    pass

@dataclass(frozen=True)
class Project:
    owner: str
    repository: str
    @property
    def full_name(self): return f'{self.owner}/{self.repository}'
    @property
    def pages(self): return f'https://{self.owner.lower()}.github.io/{self.repository}/'
    @property
    def github(self): return f'https://github.com/{self.full_name}'

@dataclass(frozen=True)
class Origin:
    project: Project
    project_commit: str
    reference_url: str
    application_id: str
    branch: str
    title: str
    repository_url: str
    remote_name: str
    fingerprint: str
    reference_sha256: str
    reference: bytes
    runtime_repository: str


def parse_project(text):
    url = urlsplit(text.strip())
    if url.scheme != 'https' or url.netloc.lower() != 'github.com' or url.query or url.fragment:
        raise DiscoveryError('Informe https://github.com/autor/projeto, sem parâmetros.')
    parts = url.path.strip('/').split('/')
    if len(parts) != 2:
        raise DiscoveryError('Informe a página principal do projeto, sem /tree ou /releases.')
    owner, repository = parts
    if repository.endswith('.git'): repository = repository[:-4]
    if not re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?', owner):
        raise DiscoveryError('Nome de autor inválido.')
    if not re.fullmatch(r'[A-Za-z0-9_.-]{1,100}', repository) or repository in ('.', '..'):
        raise DiscoveryError('Nome de projeto inválido.')
    return Project(owner, repository)


def pages_url(project, url):
    parsed, base = urlsplit(url), urlsplit(project.pages)
    decoded = unquote(parsed.path)
    if (parsed.scheme != 'https' or parsed.netloc.lower() != base.netloc or parsed.query or
            parsed.fragment or not decoded.startswith(base.path) or '\\' in decoded or
            any(part in ('.', '..') for part in decoded.split('/')) or '%' in decoded or
            any(ord(c) < 32 for c in url)):
        raise DiscoveryError('A origem deve estar no GitHub Pages deste mesmo projeto, em HTTPS.')
    return url


def public_fingerprint(data):
    """Identifica uma chave pública OpenPGP v4/v6 (RFC 9580 §5.5.4).

    Não é verificador de assinaturas, validade, revogação ou identidade do autor.
    Pacotes parciais, comprimidos e chaves secretas não são aceitos aqui.
    """
    if not data or len(data) > 131072:
        raise DiscoveryError('Chave pública ausente ou muito grande.')
    offset, fingerprints, packets = 0, [], 0
    while offset < len(data):
        packets += 1
        if packets > 4096: raise DiscoveryError('Chave com pacotes demais.')
        first = data[offset]; offset += 1
        if not first & 0x80: raise DiscoveryError('Formato da chave pública inválido.')
        try:
            if first & 0x40:
                tag = first & 0x3f
                n = data[offset]; offset += 1
                if n < 192: size = n
                elif n <= 223:
                    size = ((n - 192) << 8) + data[offset] + 192; offset += 1
                elif n == 255:
                    if offset + 4 > len(data): raise IndexError
                    size = int.from_bytes(data[offset:offset+4], 'big'); offset += 4
                else: raise DiscoveryError('Pacotes parciais não são suportados.')
            else:
                tag, kind = (first >> 2) & 0xf, first & 3
                if kind == 3: raise DiscoveryError('Pacote sem tamanho não é suportado.')
                count = (1, 2, 4)[kind]
                if offset + count > len(data): raise IndexError
                size = int.from_bytes(data[offset:offset+count], 'big'); offset += count
            if size == 0 or offset + size > len(data): raise IndexError
            body = data[offset:offset+size]; offset += size
        except IndexError:
            raise DiscoveryError('Chave pública truncada.') from None
        if tag in (5, 7): raise DiscoveryError('A referência contém chave privada; instalação recusada.')
        if tag not in (2, 6, 10, 12, 13, 14, 17):
            raise DiscoveryError('Pacote inesperado na chave pública.')
        if tag == 6:
            if len(body) < 6: raise DiscoveryError('Chave pública incompleta.')
            if body[0] == 4 and len(body) <= 65535:
                digest = hashlib.sha1(b'\x99' + len(body).to_bytes(2, 'big') + body).hexdigest()
            elif body[0] == 6:
                digest = hashlib.sha256(b'\x9b' + len(body).to_bytes(4, 'big') + body).hexdigest()
            else: raise DiscoveryError('Somente chaves públicas OpenPGP v4 e v6 são suportadas.')
            fingerprints.append(digest.upper())
    if len(fingerprints) != 1: raise DiscoveryError('A referência deve informar uma única chave pública primária.')
    return fingerprints[0]


def parse_reference(project, commit, url, raw):
    pages_url(project, url)
    parser = configparser.ConfigParser(interpolation=None, strict=True)
    try:
        parser.read_string(raw.decode('utf-8'))
        if parser.sections() != ['Flatpak Ref'] or parser.defaults(): raise ValueError
        values = parser['Flatpak Ref']
        app = values['Name']
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*(?:\.[A-Za-z_][A-Za-z0-9_-]*){2,}', app) or len(app) > 255:
            raise ValueError
        branch = values.get('Branch', 'stable')
        if not re.fullmatch(r'[A-Za-z0-9_.-]{1,80}', branch): raise ValueError
        if values.getboolean('IsRuntime', fallback=False): raise DiscoveryError('Este demonstrador instala aplicativos, não runtimes avulsos.')
        repository = pages_url(project, values['Url'])
        if urlsplit(repository).path.rstrip('/') == urlsplit(project.pages).path.rstrip('/'):
            raise DiscoveryError('O endereço da origem deve apontar para o repositório Flatpak.')
        remote = values.get('SuggestRemoteName', project.repository.lower())
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,79}', remote): raise ValueError
        key = base64.b64decode(''.join(values['GPGKey'].split()), validate=True)
        fingerprint = public_fingerprint(key)
        runtime = values.get('RuntimeRepo', '')
        if runtime and runtime != 'https://dl.flathub.org/repo/flathub.flatpakrepo':
            raise DiscoveryError('Origem adicional de runtime não suportada. Revise essa origem adicional antes de usar a referência diretamente com o Flatpak.')
        allowed = {'name','branch','title','comment','url','suggestremotename','runtimerepo','isruntime','gpgkey','version'}
        if set(values) - allowed: raise DiscoveryError('A referência possui opções não suportadas para instalação assistida.')
        title = values.get('Title', app)
        if len(title) > 200 or any(ord(c) < 32 for c in title): raise ValueError
    except DiscoveryError:
        raise
    except (ValueError, KeyError, UnicodeError, configparser.Error):
        raise DiscoveryError('Arquivo .flatpakref inválido ou sem chave pública incorporada.') from None
    return Origin(project, commit, url, app, branch, title, repository, remote,
                  fingerprint, hashlib.sha256(raw).hexdigest(), raw, runtime)


class _Links(HTMLParser):
    def __init__(self): super().__init__(); self.links = []
    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            href = dict(attrs).get('href', '')
            if urlsplit(href).path.endswith('.flatpakref'): self.links.append(href)


class _Redirects(HTTPRedirectHandler):
    def __init__(self, validate): self.validate = validate
    def redirect_request(self, request, fp, code, message, headers, newurl):
        self.validate(newurl)
        return super().redirect_request(request, fp, code, message, headers, newurl)


class Client:
    def fetch(self, url, project, api=False):
        def validate(value):
            parsed = urlsplit(value)
            if api:
                if parsed.scheme != 'https' or parsed.netloc != 'api.github.com' or not parsed.path.startswith('/repos/' + project.full_name + '/') and parsed.path != '/repos/' + project.full_name:
                    raise DiscoveryError('Redirecionamento para outro projeto recusado.')
            else: pages_url(project, value)
        validate(url)
        opener = build_opener(HTTPSHandler(), _Redirects(validate))
        request = Request(url, headers={'User-Agent': f'ArtifactGovernancePlatform/{VERSION}', 'Accept': 'application/vnd.github+json' if api else '*/*'})
        with opener.open(request, timeout=15) as response:
            validate(response.geturl())
            if int(response.headers.get('Content-Length', '0')) > MAX_DOWNLOAD:
                raise DiscoveryError('Resposta maior que o limite de 1 MiB.')
            data = response.read(MAX_DOWNLOAD + 1)
            if len(data) > MAX_DOWNLOAD: raise DiscoveryError('Resposta maior que o limite de 1 MiB.')
            return data

    def json(self, url, project):
        try: return json.loads(self.fetch(url, project, api=True))
        except (UnicodeError, json.JSONDecodeError): raise DiscoveryError('Resposta JSON inválida.') from None

    def discover(self, text):
        project = parse_project(text)
        try:
            base = 'https://api.github.com/repos/' + project.full_name
            meta = self.json(base, project)
            if meta.get('full_name', '').lower() != project.full_name.lower() or meta.get('private'):
                raise DiscoveryError('Use o endereço canônico de um repositório público.')
            canonical = meta['full_name'].split('/')
            if len(canonical) != 2: raise DiscoveryError('Identidade do projeto inválida.')
            project = parse_project('https://github.com/' + meta['full_name'])
            base = 'https://api.github.com/repos/' + project.full_name
            branch = meta.get('default_branch', '')
            if not re.fullmatch(r'[A-Za-z0-9._/-]{1,200}', branch): raise DiscoveryError('Branch padrão inválida.')
            commit = self.json(base + '/commits/' + branch, project).get('sha', '')
            if not re.fullmatch(r'[0-9a-f]{40}', commit): raise DiscoveryError('Commit da origem não identificado.')
            reference_url = None
            try:
                descriptor = self.json(base + '/contents/.agp/distribution.json?ref=' + commit, project)
                if descriptor.get('encoding') != 'base64': raise DiscoveryError('Descritor de distribuição inválido.')
                settings = json.loads(base64.b64decode(descriptor['content'], validate=False))
                if settings.get('schema_version') != 1: raise DiscoveryError('Versão do descritor não suportada.')
                reference_url = pages_url(project, settings['flatpakref_url'])
            except HTTPError as error:
                error.close()
                if error.code != 404: raise
            if reference_url is None:
                links = _Links()
                links.feed(self.fetch(project.pages, project).decode('utf-8'))
                urls = []
                for href in links.links:
                    try: value = pages_url(project, urljoin(project.pages, href))
                    except DiscoveryError: continue
                    if value not in urls: urls.append(value)
                    if len(urls) > 1: break
                if len(urls) != 1:
                    raise DiscoveryError('Não foi encontrada uma única referência Flatpak. O projeto precisa publicar .agp/distribution.json ou um link .flatpakref no GitHub Pages.')
                reference_url = urls[0]
            raw = self.fetch(reference_url, project)
            return parse_reference(project, commit, reference_url, raw)
        except HTTPError as error:
            error.close()
            if error.code in (403, 429): raise DiscoveryError('O GitHub limitou as consultas públicas. Aguarde e tente novamente.') from None
            if error.code == 404: raise DiscoveryError('Projeto ou distribuição não encontrado. Esta versão usa repositórios públicos e GitHub Pages.') from None
            raise DiscoveryError(f'A origem respondeu com erro HTTP {error.code}.') from None
        except (URLError, TimeoutError, OSError):
            raise DiscoveryError('Não foi possível acessar a origem. Verifique a conexão e tente novamente.') from None
        except (KeyError, ValueError, TypeError, AttributeError, UnicodeError) as error:
            if isinstance(error, DiscoveryError): raise
            raise DiscoveryError('A distribuição publicou metadados inválidos.') from None


def installation_check(info=Path('/.flatpak-info')):
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read(info)
        installed = parser.get('Application', 'name', fallback='') == APP_ID
    except configparser.Error:
        installed = False
    native = False
    marker = Path(__file__).parent / 'installation.json'
    try:
        record = json.loads(marker.read_text())
        native = record == {'application_id': APP_ID, 'version': VERSION}
    except (OSError, ValueError):
        pass
    mode = 'flatpak' if installed else 'native' if native else 'source'
    checks = {'ambiente_identificado': installed or native, 'modulo_carregado': True,
              'cli_disponivel': Path(__file__).with_name('cli.py').is_file()}
    return {'application_id': APP_ID, 'version': VERSION, 'status': 'installed' if all(checks.values()) else 'development',
            'mode': mode, 'checks': checks, 'passed': sum(checks.values()), 'total': len(checks),
            'scope': 'Diagnóstico local da CLI; não certifica AWS, políticas de produção ou projetos externos.'}
