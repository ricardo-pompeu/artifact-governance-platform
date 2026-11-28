#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Política explícita do demonstrador; não substitui revisão do código."""
import json
from pathlib import Path
manifest=json.loads(Path('io.github.ricardo_pompeu.ArtifactGovernancePlatform.json').read_text())
assert manifest['app-id']=='io.github.ricardo_pompeu.ArtifactGovernancePlatform'
assert set(manifest['finish-args'])=={'--share=network','--share=ipc','--socket=wayland','--socket=fallback-x11','--device=dri'}
for workflow in Path('.github/workflows').glob('*.yml'):
    text=workflow.read_text()
    assert 'pull_request_target' not in text, 'Builds de propostas não devem usar contexto privilegiado.'
    assert 'secrets.' not in text, 'A chave de assinatura fica fora do CI.'
print('PASS: identidade, permissões previstas e workflows sem segredos de assinatura.')
