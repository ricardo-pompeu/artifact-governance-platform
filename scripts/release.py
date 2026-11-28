#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Publicação local do demonstrador. Não instala pacotes e não executa candidatos."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
REPOSITORY='ricardo-pompeu/artifact-governance-platform'
APP_ID='io.github.ricardo_pompeu.ArtifactGovernancePlatform'
BASE='https://ricardo-pompeu.github.io/artifact-governance-platform'

def call(*args,**kwargs): return subprocess.run(args,check=True,**kwargs)
def output(*args,**kwargs): return subprocess.check_output(args,text=True,**kwargs).strip()
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def inventory(site):
    files={}
    for path in sorted(site.rglob('*')):
        relative=path.relative_to(site)
        if '.git' in relative.parts: continue
        if path.is_symlink(): raise ValueError('Links não são aceitos no catálogo.')
        if path.is_file() and str(relative) not in ('release.json','release.json.asc'):
            files[str(relative)]=sha(path)
    return files

def verify(site, key=None, fingerprint=None):
    site=Path(site).resolve()
    key=Path(key or ROOT/'security/release-key.asc').resolve()
    fingerprint=fingerprint or (ROOT/'security/release-fingerprint.txt').read_text().strip()
    with tempfile.TemporaryDirectory(prefix='agp-key-check-') as home:
        call('gpg','--homedir',home,'--batch','--import',str(key),capture_output=True)
        result=output('gpg','--homedir',home,'--batch','--status-fd','1','--verify',str(site/'release.json.asc'),str(site/'release.json'),stderr=subprocess.PIPE)
        valid=[line.split()[2] for line in result.splitlines() if line.startswith('[GNUPG:] VALIDSIG ')]
        if valid != [fingerprint]: raise ValueError('Assinatura de outra identidade.')
    document=json.loads((site/'release.json').read_text())
    if document.get('schema_version')!=1 or document.get('application_id')!=APP_ID: raise ValueError('Publicação inválida.')
    if not re.fullmatch(r'\d+\.\d+\.\d+',document.get('version','')): raise ValueError('Versão inválida.')
    if not re.fullmatch('[0-9a-f]{40}',document.get('source_commit','')): raise ValueError('Commit inválido.')
    if document.get('files')!=inventory(site): raise ValueError('Arquivos extras, ausentes ou alterados depois da assinatura.')
    app=(site/'repo/refs/heads/app'/APP_ID/'x86_64/stable').read_text().strip()
    if app!=document.get('app_commit'): raise ValueError('Referência de aplicativo não corresponde à versão aprovada.')
    print('PASS: assinatura, inventário integral e referência do aplicativo.')
    return document

def promote(run_id,expected,native_expected):
    if not run_id.isdigit() or not all(re.fullmatch('[0-9a-f]{64}',value) for value in (expected,native_expected)): raise ValueError('Informe RUN_ID e os dois SHA-256 dos candidatos revisados.')
    if output('git','status','--porcelain',cwd=ROOT): raise ValueError('Use uma cópia Git limpa.')
    head=output('git','rev-parse','HEAD',cwd=ROOT)
    run=json.loads(output('gh','api',f'repos/{REPOSITORY}/actions/runs/{run_id}'))
    if (run['status']!='completed' or run['conclusion']!='success' or run['head_sha']!=head or run['head_branch']!='main'
            or run['path']!='.github/workflows/candidate.yml' or run['event']!='workflow_dispatch'):
        raise ValueError('Execução não é um candidato oficial bem-sucedido deste commit.')
    key_home=Path(os.environ.get('AGP_SIGNING_HOME',str(Path.home()/'.local/share/artifact-governance-platform-signing')))
    fingerprint=(ROOT/'security/release-fingerprint.txt').read_text().strip()
    key_args=['--homedir',str(key_home),'--batch']
    with tempfile.TemporaryDirectory(prefix='agp-promote-') as work:
        work=Path(work);download=work/'candidate';download.mkdir()
        call('gh','run','download',run_id,'--repo',REPOSITORY,'--name','agp-candidate','--dir',str(download))
        candidate=json.loads((download/'candidate.json').read_text());bundle=download/'AGP.flatpak'
        version=ET.parse(ROOT/'data'/f'{APP_ID}.metainfo.xml').find('.//release').get('version')
        if candidate!={'source_commit':head,'run_id':run_id,'version':version,'bundle_sha256':expected,'native_sha256':native_expected} or sha(bundle)!=expected or sha(download/'AGP-cli.tar.gz')!=native_expected:
            raise ValueError('O candidato não corresponde ao conteúdo revisado.')
        import gi
        gi.require_version('OSTree','1.0');gi.require_version('Flatpak','1.0')
        from gi.repository import OSTree,Gio,Flatpak
        before=Flatpak.BundleRef.new(Gio.File.new_for_path(str(bundle)))
        if before.get_name()!=APP_ID or before.get_branch()!='stable' or before.get_arch()!='x86_64': raise ValueError('Identidade inesperada.')
        repo=work/'repo';ostree=OSTree.Repo.new(Gio.File.new_for_path(str(repo)));ostree.create(OSTree.RepoMode.ARCHIVE,None)
        call('flatpak','build-import-bundle',f'--gpg-sign={fingerprint}',f'--gpg-homedir={key_home}',str(repo),str(bundle))
        call('flatpak','build-update-repo','--title=Artifact Governance Platform','--default-branch=stable',f'--gpg-sign={fingerprint}',f'--gpg-homedir={key_home}',str(repo))
        site=ROOT/'dist/site'
        if site.exists(): shutil.rmtree(site)
        site.mkdir(parents=True)
        # Preserve todos os objetos e caches publicados; depois sobreponha o snapshot novo.
        exists=subprocess.run(['gh','api',f'repos/{REPOSITORY}/branches/gh-pages'],capture_output=True)
        if exists.returncode==0:
            previous=work/'previous'
            call('git','clone','--depth=1','--branch','gh-pages','--single-branch',f'https://github.com/{REPOSITORY}.git',str(previous))
            shutil.copytree(previous,site,dirs_exist_ok=True,ignore=shutil.ignore_patterns('.git'))
        else:
            # Diferencie a primeira publicação de uma falha de autenticação/rede.
            response=json.loads(exists.stdout or b'{}')
            if str(response.get('status'))!='404': raise ValueError('Não foi possível consultar a distribuição anterior.')
        shutil.copytree(repo,site/'repo',dirs_exist_ok=True,ignore=shutil.ignore_patterns('.lock','tmp','state'))
        (site/'AGP-signing-key.asc').write_bytes(subprocess.check_output(['gpg',*key_args,'--armor','--export',fingerprint]))
        binary_key=work/'public.gpg';binary_key.write_bytes(subprocess.check_output(['gpg',*key_args,'--export',fingerprint]))
        encoded=base64.b64encode(binary_key.read_bytes()).decode()
        (site/'AGP.flatpakref').write_text(f'[Flatpak Ref]\nName={APP_ID}\nBranch=stable\nTitle=Artifact Governance Platform\nUrl={BASE}/repo/\nSuggestRemoteName=agp\nRuntimeRepo=https://dl.flathub.org/repo/flathub.flatpakrepo\nIsRuntime=false\nGPGKey={encoded}\n')
        (site/'AGP.flatpakrepo').write_text(f'[Flatpak Repo]\nTitle=Artifact Governance Platform\nUrl={BASE}/repo/\nHomepage=https://github.com/{REPOSITORY}\nDefaultBranch=stable\nGPGKey={encoded}\n')
        call('flatpak','build-bundle',f'--repo-url={BASE}/repo/',f'--gpg-keys={binary_key}','--runtime-repo=https://dl.flathub.org/repo/flathub.flatpakrepo',str(repo),str(site/'AGP.flatpak'),APP_ID,'stable')
        after=Flatpak.BundleRef.new(Gio.File.new_for_path(str(site/'AGP.flatpak')))
        if before.get_commit()!=after.get_commit(): raise ValueError('Conteúdo do candidato alterado na promoção.')
        shutil.copy2(download/'AGP-cli.tar.gz',site/'AGP-cli.tar.gz')
        sums=''.join(sha(site/name)+'  '+name+'\n' for name in ('AGP-cli.tar.gz','AGP.flatpak'))
        (site/'SHA256SUMS').write_text(sums)
        call('gpg',*key_args,'--yes','--local-user',fingerprint,'--armor','--detach-sign',str(site/'SHA256SUMS'))
        (site/'.nojekyll').touch()
        (site/'.gitignore').write_text('repo/.lock\nrepo/tmp/\nrepo/state/\n')
        (site/'index.html').write_text('<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Artifact Governance Platform</title><main><h1>Artifact Governance Platform</h1><p>CLI de descoberta e instalação de origens publicadas.</p><p><a href="AGP.flatpakref">Instalar o AGP pela loja</a></p><p>O programa é de terminal. O Flatpak permite instalar e receber atualizações pela loja do sistema.</p><p>Alternativa avançada: <a href="AGP-cli.tar.gz">CLI nativa</a> · <a href="SHA256SUMS">Hashes</a> · <a href="SHA256SUMS.asc">Assinatura</a></p><p>Use o guia do repositório para conferir a assinatura e instalar pelo terminal. O pacote Flatpak mantém a origem agp.</p><p><a href="https://github.com/ricardo-pompeu/artifact-governance-platform">Código, documentação e limitações</a></p></main></html>')
        document={'schema_version':1,'application_id':APP_ID,'version':version,'source_commit':head,'source_repository':REPOSITORY,
                  'candidate_run':run_id,'candidate_sha256':expected,'native_sha256':native_expected,'app_commit':after.get_commit(),'reviewer':output('gh','api','user','--jq','.login'),
                  'decision':'candidate-reviewed-publication-awaits-github-approval','files':inventory(site)}
        (site/'release.json').write_text(json.dumps(document,indent=2,sort_keys=True)+'\n')
        call('gpg',*key_args,'--yes','--local-user',fingerprint,'--armor','--detach-sign',str(site/'release.json'))
        verify(site)
        print('Pacote assinado em dist/site. Execute: python3 scripts/release.py publish')

def publish():
    site=ROOT/'dist/site';verify(site)
    with tempfile.TemporaryDirectory(prefix='agp-pages-') as temporary:
        stage=Path(temporary)/'stage'
        response=subprocess.run(['gh','api',f'repos/{REPOSITORY}/branches/gh-pages'],capture_output=True)
        if response.returncode==0:
            call('git','clone','--branch','gh-pages','--single-branch',f'https://github.com/{REPOSITORY}.git',str(stage))
        elif str(json.loads(response.stdout or b'{}').get('status'))=='404':
            stage.mkdir();call('git','init','-b','gh-pages',str(stage));call('git','-C',str(stage),'remote','add','origin',f'https://github.com/{REPOSITORY}.git')
        else: raise ValueError('Falha ao consultar a distribuição; nada foi publicado.')
        shutil.copytree(site,stage,dirs_exist_ok=True)
        verify(stage)
        call('git','-C',str(stage),'config','credential.https://github.com.helper','!gh auth git-credential')
        call('git','-C',str(stage),'add','.')
        if subprocess.run(['git','-C',str(stage),'diff','--cached','--quiet']).returncode:
            call('git','-C',str(stage),'commit','-m','Prepara distribuição assinada do demonstrador AGP')
            call('git','-C',str(stage),'push','origin','gh-pages')
        commit=output('git','-C',str(stage),'rev-parse','HEAD')
        call('gh','workflow','run','publish.yml','--repo',REPOSITORY,'--ref','main','-f',f'distribution_commit={commit}')
        print('A publicação só chega ao Pages após aprovação do ambiente agp-production.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    check=sub.add_parser('verify');check.add_argument('site')
    promote_parser=sub.add_parser('promote');promote_parser.add_argument('run_id');promote_parser.add_argument('sha256');promote_parser.add_argument('native_sha256')
    sub.add_parser('publish');args=parser.parse_args()
    if args.command=='verify': verify(args.site)
    elif args.command=='promote': promote(args.run_id,args.sha256,args.native_sha256)
    else: publish()
