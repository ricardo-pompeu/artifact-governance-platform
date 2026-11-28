import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch, Mock
from agp.cli import main, confirm, install, export_reference, preflight
from agp.core import DiscoveryError, parse_reference
from test_core import PROJECT, COMMIT, REF_URL, reference

class CliTest(unittest.TestCase):
    def setUp(self): self.origin=parse_reference(PROJECT,COMMIT,REF_URL,reference())
    def test_inspect_json_never_installs(self):
        out=io.StringIO()
        with patch('agp.cli.Client.discover',return_value=self.origin),patch('agp.cli.subprocess.run',side_effect=AssertionError('must not install')),contextlib.redirect_stdout(out):
            self.assertEqual(main(['inspect',PROJECT.github,'--json']),0)
        self.assertIn(self.origin.fingerprint,out.getvalue())
    def test_noninteractive_requires_pinned_key(self):
        with self.assertRaises(DiscoveryError): confirm(self.origin,None,True)
        with self.assertRaises(DiscoveryError): confirm(self.origin,'0'*40,True)
        confirm(self.origin,self.origin.fingerprint,True)
    def test_interactive_confirmation(self):
        stdin=Mock();stdin.isatty.return_value=True;stdin.readline.return_value=self.origin.fingerprint+'\n'
        with contextlib.redirect_stdout(io.StringIO()): confirm(self.origin,None,False,stdin)
        stdin.readline.return_value='no\n'
        with contextlib.redirect_stdout(io.StringIO()),self.assertRaises(DiscoveryError): confirm(self.origin,None,False,stdin)
    def test_sandbox_never_executes_host(self):
        with patch('agp.cli.in_sandbox',return_value=True),patch('agp.cli.subprocess.run',side_effect=AssertionError('host access')),contextlib.redirect_stdout(io.StringIO()),self.assertRaisesRegex(DiscoveryError,'sandbox'):
            install(self.origin,'user',self.origin.fingerprint,True)
    def test_dry_run_never_executes(self):
        with patch('agp.cli.subprocess.run',side_effect=AssertionError('must not execute')),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(install(self.origin,'user',None,False,True),0)
    def test_export_exact_bytes_without_overwriting(self):
        with tempfile.TemporaryDirectory() as folder,contextlib.redirect_stdout(io.StringIO()):
            path=Path(folder)/'app.flatpakref';export_reference(self.origin,str(path))
            self.assertEqual(path.read_bytes(),self.origin.reference)
            self.assertEqual(path.stat().st_mode & 0o777,0o600)
            with self.assertRaises(FileExistsError): export_reference(self.origin,str(path))
    def test_native_installer_uses_reviewed_bytes(self):
        commands=[]
        def execute(command,**kwargs):
            commands.append(command)
            self.assertIn('--from',command);self.assertIn('--user',command)
            self.assertEqual(Path(command[-1]).read_bytes(),self.origin.reference)
            self.assertNotIn('shell',kwargs)
            return subprocess.CompletedProcess(command,0)
        with patch('agp.cli.in_sandbox',return_value=False),patch('agp.cli.shutil.which',return_value='/usr/bin/flatpak'),patch('agp.cli.preflight'),patch('agp.cli.subprocess.run',side_effect=execute),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(install(self.origin,'user',self.origin.fingerprint,True),0)
        self.assertEqual(len(commands),1)
    def test_other_scope_not_duplicated(self):
        with patch('agp.cli.subprocess.run',return_value=subprocess.CompletedProcess([],0,stdout='existing')):
            with self.assertRaisesRegex(DiscoveryError,'já existe'): preflight('/usr/bin/flatpak',self.origin,'user')
    def test_remote_collision_and_disabled_gpg(self):
        for remotes in ('example-demo\thttps://another.example/repo\t\n','demo\t'+self.origin.repository_url+'\tno-gpg-verify\n'):
            with patch('agp.cli.subprocess.run',side_effect=[subprocess.CompletedProcess([],1),subprocess.CompletedProcess([],0,stdout=remotes)]),self.assertRaises(DiscoveryError):
                preflight('/usr/bin/flatpak',self.origin,'user')
    def test_wrong_key_blocks_install(self):
        with patch('agp.cli.subprocess.run',side_effect=AssertionError('must not execute')),contextlib.redirect_stdout(io.StringIO()),self.assertRaises(DiscoveryError):
            install(self.origin,'user','0'*40,True)
