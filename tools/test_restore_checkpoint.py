import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import artifact_bundle
from restore_checkpoint import copy_missing


class RestoreCheckpointTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repo = self.base / 'repo'
        self.repo.mkdir()
        (self.repo / '.git').mkdir()
        self.source = self.base / 'source'
        self.source.write_bytes(b'checked data')

    def test_copy_missing_and_identical_only(self):
        target = self.repo / 'runs/example/result.json'
        self.assertTrue(copy_missing(self.source, target, self.repo))
        self.assertFalse(copy_missing(self.source, target, self.repo))
        target.write_bytes(b'user edit')
        with self.assertRaises(ValueError):
            copy_missing(self.source, target, self.repo)
        self.assertEqual(target.read_bytes(), b'user edit')

    def test_symlink_parent_and_file_refused(self):
        (self.repo / 'linked').symlink_to(self.base, target_is_directory=True)
        with self.assertRaises(ValueError):
            copy_missing(self.source, self.repo / 'linked/overwrite', self.repo)
        (self.repo / 'symlink').symlink_to(self.source)
        with self.assertRaises(ValueError):
            copy_missing(self.source, self.repo / 'symlink', self.repo)

    def fixture(self):
        source_root = self.base / 'payload'
        (source_root / 'runs').mkdir(parents=True)
        (source_root / 'runs/data.json').write_bytes(b'{"status":"pass"}\n')
        manifest = self.base / 'source.json'
        manifest.write_text(json.dumps({'schema_version': 1, 'campaign_id': 'fixture',
            'files': ['runs/data.json'], 'replay_argv': ['this-command-must-never-run']}))
        assets = self.base / 'assets'
        assets.mkdir()
        bundle = assets / 'runs-00.tar.gz'
        artifact_bundle.create(source_root, manifest, bundle)
        index = self.base / 'index.json'
        index.write_text(json.dumps({'assets': [{'name': 'runs-00', 'asset': bundle.name,
            'bytes': bundle.stat().st_size, 'sha256': hashlib.sha256(bundle.read_bytes()).hexdigest()}]}))
        return bundle, index, assets

    def command(self, index, assets):
        return [sys.executable, str(Path(__file__).with_name('restore_checkpoint.py')),
                '--index', str(index), '--assets-dir', str(assets), '--repo', str(self.repo)]

    def test_real_verified_restore_no_execution(self):
        bundle, index, assets = self.fixture()
        first = subprocess.run(self.command(index, assets), capture_output=True, text=True)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertIn('"code_executed": false', first.stdout)
        self.assertEqual((self.repo / 'runs/data.json').read_bytes(), b'{"status":"pass"}\n')
        second = subprocess.run(self.command(index, assets), capture_output=True, text=True)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertIn('"identical_existing": 1', second.stdout)

    def test_changed_compressed_asset_writes_nothing(self):
        bundle, index, assets = self.fixture()
        bundle.write_bytes(bundle.read_bytes() + b'changed')
        result = subprocess.run(self.command(index, assets), capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.repo / 'runs').exists())


if __name__ == '__main__':
    unittest.main()
