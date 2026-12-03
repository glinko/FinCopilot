import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts'))
import check_repository as checks


class FoundationSafety(unittest.TestCase):
    def test_synthetic_credential_is_rejected_without_echoing_its_value(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            token = 'gh'+'p_'+'A'*36
            (root/'sample.txt').write_text('token='+token)
            outcome = checks.scan_files(root, ['sample.txt'])
            self.assertEqual(len(outcome['errors']), 1)
            self.assertNotIn(token, json.dumps(outcome))

    def test_scanner_canary_is_detected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            marker = 'FINCOPILOT_'+'TEST_SECRET_'+'X'*24
            (root/'sample.txt').write_text(marker)
            self.assertTrue(checks.scan_files(root, ['sample.txt'])['errors'])

    def test_private_environment_is_rejected_without_reading_it(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'.env').mkdir()  # A content read would fail: this is deliberately not a file.
            outcome = checks.scan_files(root, ['.env'])
            self.assertIn('content not read', outcome['errors'][0])

    def test_broken_and_escaping_local_links_are_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'ok.md').write_text('present')
            errors = checks.broken_links(root, root/'README.md', '[ok](ok.md) [bad](missing.md) [escape](../private.md) [web](https://example.com)')
            self.assertEqual(len(errors), 2)

    def test_binary_is_counted_as_skipped_not_scanned(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'sample.bin').write_bytes(b'\0binary')
            outcome = checks.scan_files(root, ['sample.bin'])
            self.assertEqual(outcome['text_files_scanned'], 0)
            self.assertEqual(outcome['binary_or_large_files_skipped'], 1)

    @unittest.skipIf(os.name == 'nt', 'Linux development VM runs the real symlink boundary check')
    def test_symlink_does_not_read_outside_source(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'link').symlink_to('/etc/passwd')
            self.assertIn('symlink not followed', checks.scan_files(root, ['link'])['errors'][0])

    def test_actual_ignore_rules_keep_private_env_out_and_example_trackable(self):
        for path, expected in (('.env', 0), ('.env.local', 0), ('inventory.private.json', 0), ('.env.example', 1)):
            with self.subTest(path=path):
                code = subprocess.run(['git', '-C', str(ROOT), 'check-ignore', '--quiet', '--no-index', path], capture_output=True).returncode
                self.assertEqual(code, expected)


if __name__ == '__main__':
    unittest.main()
