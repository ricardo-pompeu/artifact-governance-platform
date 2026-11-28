import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('agp_release',Path(__file__).resolve().parents[1]/'scripts/release.py')
release=importlib.util.module_from_spec(spec);spec.loader.exec_module(release)
FINGERPRINT='F99ACD13FF945A0F4FE39A053DCF8FD9C27530D0'

class ReleaseTest(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory();self.addCleanup(self.temporary.cleanup)
        self.site=Path(self.temporary.name)
        target=self.site/'repo/refs/heads/app'/release.APP_ID/'x86_64/stable'
        target.parent.mkdir(parents=True);target.write_text('b'*64+'\n')
        (self.site/'index.html').write_text('approved')
        self.document={'schema_version':1,'application_id':release.APP_ID,'version':'0.1.0','source_commit':'a'*40,'app_commit':'b'*64,'files':release.inventory(self.site)}
        self.save()
        self.call=patch.object(release,'call');self.call.start();self.addCleanup(self.call.stop)
        self.output=patch.object(release,'output',return_value='[GNUPG:] VALIDSIG '+FINGERPRINT+' 2026-11-28');self.mock=self.output.start();self.addCleanup(self.output.stop)
    def save(self): (self.site/'release.json').write_text(json.dumps(self.document))
    def verify(self): return release.verify(self.site,self.site/'public.asc',FINGERPRINT)
    def test_complete_snapshot(self): self.assertEqual(self.verify()['version'],'0.1.0')
    def test_extra_cache_rejected(self):
        extra=self.site/'repo/summaries/old.gz';extra.parent.mkdir();extra.write_text('old')
        with self.assertRaises(ValueError): self.verify()
    def test_modified_or_missing_rejected(self):
        (self.site/'index.html').write_text('changed')
        with self.assertRaises(ValueError): self.verify()
        (self.site/'index.html').unlink()
        with self.assertRaises(ValueError): self.verify()
    def test_symlink_rejected(self):
        (self.site/'link').symlink_to('/etc/passwd')
        with self.assertRaises(ValueError): self.verify()
    def test_different_key_rejected(self):
        self.mock.return_value='[GNUPG:] VALIDSIG '+'0'*40+' 2026-11-28'
        with self.assertRaises(ValueError): self.verify()
    def test_wrong_application_commit_rejected(self):
        self.document['app_commit']='0'*64;self.save()
        with self.assertRaises(ValueError): self.verify()
    def test_invalid_source_rejected(self):
        self.document['source_commit']='main; do something';self.save()
        with self.assertRaises(ValueError): self.verify()
