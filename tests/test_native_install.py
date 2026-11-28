import json
import configparser
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]

class NativeInstallTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.payload=self.root/'payload';self.payload.mkdir()
        shutil.copy2(ROOT/'packaging/install.py',self.payload/'install.py')
        (self.payload/'agp').mkdir()
        for name in ('__init__.py','__main__.py','core.py','cli.py'):
            shutil.copy2(ROOT/'agp'/name,self.payload/'agp'/name)
        self.prefix=self.root/'prefix with spaces'
    def install(self):
        return subprocess.run([sys.executable,str(self.payload/'install.py'),'--prefix',str(self.prefix)],capture_output=True,text=True)
    def test_install_and_repeat(self):
        self.assertEqual(self.install().returncode,0)
        command=self.prefix/'bin/agp'
        report=json.loads(subprocess.check_output([str(command),'check','--json'],text=True))
        info=configparser.ConfigParser();info.read('/.flatpak-info')
        from agp import APP_ID
        expected_mode='flatpak' if info.get('Application','name',fallback='')==APP_ID else 'native'
        self.assertEqual(report['mode'],expected_mode);self.assertEqual(report['status'],'installed')
        self.assertEqual(report['passed'],report['total'])
        self.assertEqual(self.install().returncode,0)
    def test_existing_foreign_command_is_not_overwritten(self):
        command=self.prefix/'bin/agp';command.parent.mkdir(parents=True)
        command.write_text('another program\n')
        self.assertNotEqual(self.install().returncode,0)
        self.assertEqual(command.read_text(),'another program\n')
    def test_same_version_different_code_is_rejected(self):
        self.assertEqual(self.install().returncode,0)
        with (self.payload/'agp/core.py').open('a') as stream: stream.write('\n# changed candidate\n')
        result=self.install()
        self.assertNotEqual(result.returncode,0)
        self.assertIn('conteúdo diferente',result.stderr)
