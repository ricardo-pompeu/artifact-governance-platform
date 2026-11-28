#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Pacote de terminal somente Python; não inclui GTK, chaves ou scripts de release."""
from pathlib import Path
import tarfile
ROOT=Path(__file__).resolve().parents[1]
output=ROOT/'dist/AGP-cli.tar.gz';output.parent.mkdir(exist_ok=True)
files={'install.py':ROOT/'packaging/install.py','LICENSE':ROOT/'LICENSE'}
for name in ('__init__.py','__main__.py','core.py','cli.py'): files['agp/'+name]=ROOT/'agp'/name
with tarfile.open(output,'w:gz',format=tarfile.PAX_FORMAT) as archive:
    for name,path in sorted(files.items()):
        assert path.is_file() and not path.is_symlink()
        archive.add(path,arcname='agp-cli/'+name,recursive=False)
print(output)
