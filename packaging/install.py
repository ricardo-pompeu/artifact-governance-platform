#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Instala a CLI no prefixo escolhido, sem sudo ou execução de dependências."""
import argparse
import ast
import json
import os
from pathlib import Path
import shutil
import shlex
import sys
import tempfile

MARKER='# AGP_MANAGED_ENTRYPOINT v1'
FILES=('__init__.py','__main__.py','core.py','cli.py')

def install(prefix):
    if sys.version_info < (3,10): raise RuntimeError('Python 3.10 ou superior é necessário.')
    root=Path(__file__).resolve().parent
    source=root/'agp'
    tree=ast.parse((source/'__init__.py').read_text())
    constants={target.id:ast.literal_eval(node.value) for node in tree.body if isinstance(node,ast.Assign) for target in node.targets if isinstance(target,ast.Name)}
    version=constants['VERSION'];app_id=constants['APP_ID']
    import re
    if not re.fullmatch(r'\d+\.\d+\.\d+',version): raise RuntimeError('Versão inválida no pacote.')
    prefix=prefix.expanduser().resolve();base=prefix/'lib/agp-cli';destination=base/version
    command=prefix/'bin/agp'
    if command.is_symlink(): raise RuntimeError('O comando existente é um link; nenhum arquivo foi substituído.')
    if command.exists():
        try:
            with command.open() as stream: managed=MARKER in stream.read(256)
        except (OSError,UnicodeError): managed=False
        if not managed: raise RuntimeError('Já existe outro comando agp nesse prefixo. Escolha outro --prefix.')
    base.mkdir(parents=True,exist_ok=True);command.parent.mkdir(parents=True,exist_ok=True)
    record=json.dumps({'application_id':app_id,'version':version},sort_keys=True)+'\n'
    entry='import sys\nsys.path.insert(0, '+repr(str(destination))+')\nfrom agp.cli import main\nraise SystemExit(main())\n'
    if destination.exists() or destination.is_symlink():
        if destination.is_symlink(): raise RuntimeError('A pasta dessa versão é um link; instalação recusada.')
        for name in FILES:
            target=destination/'agp'/name
            if target.is_symlink() or not target.is_file() or target.read_bytes()!=(source/name).read_bytes():
                raise RuntimeError('Essa versão já existe com conteúdo diferente; use uma nova versão.')
        if (destination/'entry.py').read_text()!=entry:
            raise RuntimeError('Entrada da instalação existente foi alterada.')
        if (destination/'agp/installation.json').read_text()!=record:
            raise RuntimeError('Registro da instalação existente não corresponde ao pacote.')
    else:
        with tempfile.TemporaryDirectory(prefix='.agp-stage-',dir=base) as temporary:
            stage=Path(temporary)/'version';(stage/'agp').mkdir(parents=True)
            for name in FILES:
                path=source/name
                if path.is_symlink() or not path.is_file(): raise RuntimeError('Arquivo do pacote inválido: '+name)
                shutil.copy2(path,stage/'agp'/name)
            (stage/'agp/installation.json').write_text(record)
            (stage/'entry.py').write_text(entry)
            stage.rename(destination)
    # Fixe o interpretador selecionado na instalação, inclusive em hosts com vários Pythons.
    text='#!/bin/sh\n'+MARKER+'\nexec '+shlex.quote(sys.executable)+' '+shlex.quote(str(destination/'entry.py'))+' "$@"\n'
    with tempfile.NamedTemporaryFile('w',dir=command.parent,prefix='.agp-',delete=False) as stream:
        stream.write(text);temporary=Path(stream.name)
    try:
        temporary.chmod(0o755);os.replace(temporary,command)
    finally: temporary.unlink(missing_ok=True)
    print('CLI instalada: '+str(command))
    print('Diagnóstico: '+str(command)+' check')
    print('Se necessário, adicione '+str(command.parent)+' ao PATH.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix',type=Path,default=Path.home()/'.local')
    args=parser.parse_args()
    try: install(args.prefix)
    except (OSError,RuntimeError,ValueError) as error:
        print('Instalação não concluída: '+str(error),file=sys.stderr);raise SystemExit(1)
