import importlib.util
import io
import json
import os
import tempfile
import unittest
import urllib.error
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

SPEC = importlib.util.spec_from_file_location('quiltt_probe', Path(__file__).resolve().parents[2]
    / 'scripts' / 'probe-quiltt-sandbox.py')
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
SYNTHETIC = 'test-only-synthetic-credential'


class QuilttAccessTests(unittest.TestCase):
    def test_scope_gate_precedes_credentials_and_network(self):
        with patch.object(probe.getpass, 'getpass') as prompt, patch.object(probe, 'check_access') as call:
            with redirect_stdout(io.StringIO()):
                self.assertEqual(probe.main([]), 2)
            prompt.assert_not_called()
            call.assert_not_called()

    def test_read_only_auth_pair_discards_payloads(self):
        errors = [urllib.error.HTTPError('private-url', code, 'private-message', {}, io.BytesIO(b'private-data'))
            for code in (401, 404)]
        opener = Mock()
        opener.open.side_effect = errors
        result = probe.check_access(SYNTHETIC, opener=opener)
        self.assertTrue(result['access_verified'])
        requests = [call.args[0] for call in opener.open.call_args_list]
        self.assertEqual(requests[0].full_url, requests[1].full_url)
        for request in requests:
            self.assertEqual(request.get_method(), 'GET')
            self.assertEqual(request.get_header('User-agent'), 'FinCopilot-Sandbox-Access-Probe/1.0')
            self.assertRegex(request.full_url, r'^https://api\.quiltt\.io/v1/profiles/p_[1-9A-HJ-NP-Za-km-z]{23}$')
        self.assertNotIn(SYNTHETIC, json.dumps(result))
        self.assertNotIn('private', json.dumps(result))
        self.assertTrue(all(error.fp.closed for error in errors))

    def test_no_pass_for_unexpected_denial_redirect_or_data(self):
        for negative, positive in [(403, 404), (401, 401), (401, 302), (401, 200), (429, 404)]:
            opener = Mock()
            opener.open.side_effect = [urllib.error.HTTPError('', code, '', {}, None)
                for code in (negative, positive)]
            result = probe.check_access(SYNTHETIC, opener=opener)
            self.assertFalse(result['access_verified'])
            self.assertEqual(opener.open.call_count, 2 if negative == 401 else 1)
        self.assertIsNone(probe.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://other.test'))

    def test_bad_input_prevents_network_and_exception_messages_are_hidden(self):
        opener = Mock()
        for value in ['', 'x\r\nAuthorization: bad', 'x' * 257]:
            with self.assertRaises(probe.ProbeFailure):
                probe.check_access(value, opener=opener)
        opener.open.assert_not_called()
        opener.open.side_effect = RuntimeError(SYNTHETIC)
        self.assertNotIn(SYNTHETIC, json.dumps(probe.check_access(SYNTHETIC, opener=opener)))

    @unittest.skipUnless(os.name == 'nt', 'Windows current-user DPAPI')
    def test_dpapi_roundtrip_and_existing_secret_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'synthetic.private.json'
            probe.save_secret(SYNTHETIC, path)
            self.assertNotIn(SYNTHETIC, path.read_text())
            self.assertEqual(probe.load_secret(path), SYNTHETIC)
            original = path.read_bytes()
            with self.assertRaises(FileExistsError):
                probe.save_secret('another-synthetic-credential', path)
            self.assertEqual(original, path.read_bytes())
