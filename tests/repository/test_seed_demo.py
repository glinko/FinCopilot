"""P0-10 operator CLI boundaries; only fictional tokens and temporary files."""
import importlib.util
import io
import json
import tempfile
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

SPEC = importlib.util.spec_from_file_location('seed_demo', Path(__file__).resolve().parents[2]
    / 'scripts' / 'seed-demo.py')
seed = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(seed)
SYNTHETIC_COOKIE = 'a' * 64
TENANT = '2e426a91-c8b3-4ded-bfd6-d6fd0611f521'
DATASET = '2eba5fa0-de76-4650-8f38-8b90d2871928'


def session(**changes):
    return {'origin': 'http://localhost:13000', 'session_cookie': SYNTHETIC_COOKIE,
        'csrf_token': 'b' * 64, 'session_generation': 'c' * 64, 'tenant_id': TENANT, **changes}


class Response(io.BytesIO):
    def __init__(self, status, value=None):
        super().__init__(b'' if value is None else json.dumps(value).encode())
        self.status = status


class SeedDemoTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)

    def tearDown(self):
        self.directory.cleanup()

    def protected_file(self, value=None, name='session.private.json'):
        path = self.root / name
        path.write_text(json.dumps(value if value is not None else session()), encoding='utf-8')
        path.chmod(0o600)
        return path

    def invoke(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = seed.main(list(args))
        return code, stdout.getvalue() + stderr.getvalue()

    def test_missing_or_malformed_session_never_sends_request_or_echoes_input(self):
        malformed = self.root / 'bad.private.json'
        malformed.write_text('{"session_cookie":"' + SYNTHETIC_COOKIE, encoding='utf-8')
        with patch.object(seed, 'post_session') as request:
            for path in [self.root / 'missing.private.json', malformed]:
                code, output = self.invoke('reset', '--dataset-id', DATASET, '--session-file', str(path))
                self.assertEqual(code, 2)
                self.assertNotIn(SYNTHETIC_COOKIE, output)
                self.assertNotIn('Traceback', output)
        request.assert_not_called()

    def test_nonprivate_suffix_and_posix_readable_session_are_rejected(self):
        path = self.protected_file(name='session.json')
        with self.assertRaises(ValueError):
            seed.session_inputs(path)
        path = self.protected_file()
        path.chmod(0o644)
        with patch.object(seed.os, 'name', 'posix'), self.assertRaises(ValueError):
            seed.session_inputs(path)

    def test_symlink_session_is_rejected_before_read(self):
        path = Mock(spec=Path)
        path.is_symlink.return_value = True
        with self.assertRaises(ValueError):
            seed.session_inputs(path)
        path.read_text.assert_not_called()
        path.stat.assert_not_called()

    def test_large_or_unexpected_session_shape_is_rejected(self):
        for value in [[], {**session(), 'database_url': 'synthetic-not-a-database'}, {'tenant_id': TENANT},
            {**session(), 'session_cookie': 'a' * 17000}]:
            path = self.protected_file(value)
            with self.assertRaises(ValueError):
                seed.session_inputs(path)

    def test_foreign_query_or_noncanonical_destination_never_reaches_request(self):
        for origin in ['https://unrelated.example', 'http://localhost:13000?token=private',
            'http://localhost:13000/api', 'http://localhost:13000/',
            'https://fincopilot.rootnode.cv@unrelated.example', 'https://fincopilot.rootnode.cv#fragment']:
            with patch.object(seed, 'post_session') as request:
                code, _ = self.invoke('reset', '--dataset-id', DATASET, '--session-file',
                    str(self.protected_file(session(origin=origin))))
                self.assertEqual(code, 2)
                request.assert_not_called()

    def test_strict_current_tokens_and_canonical_tenant_id(self):
        for field in ['session_cookie', 'csrf_token', 'session_generation']:
            for invalid in ['d' * 63, 'd' * 65, 'D' * 64, 'x' * 64, True, 'd' * 63 + '\n']:
                with self.assertRaises(ValueError):
                    seed.session_inputs(self.protected_file(session(**{field: invalid})))
        for invalid in ['not-a-uuid', TENANT.upper(), TENANT.replace('-', ''), 'urn:uuid:' + TENANT]:
            with self.assertRaises(ValueError):
                seed.session_inputs(self.protected_file(session(tenant_id=invalid)))

    def test_uuid_alone_never_bypasses_session_authentication(self):
        with patch.object(seed, 'post_session') as request:
            code, _ = self.invoke('reset', '--dataset-id', DATASET)
            self.assertEqual(code, 2)
            code, _ = self.invoke('reset', '--session-file', str(self.protected_file()))
            self.assertEqual(code, 2)
        request.assert_not_called()

    def test_request_boundary_also_rejects_foreign_origin(self):
        opener = Mock()
        opener.open.side_effect = AssertionError('network guard bypass')
        with patch.object(seed.urllib.request, 'build_opener', return_value=opener):
            with self.assertRaises(ValueError):
                seed.post_session(session(origin='https://unrelated.example'), 'reset', {'dataset_id': DATASET})
        opener.open.assert_not_called()

    def test_fixed_paths_headers_no_proxy_redirect_and_receipt_allowlist(self):
        opener = Mock()
        opener.open.return_value = Response(200, {'dataset_id': DATASET, 'account_count': 2,
            'transaction_count': 12, 'private_token': SYNTHETIC_COOKIE})
        payload = {'persona': 'salaried', 'months': 1}
        with patch.object(seed.urllib.request, 'build_opener', return_value=opener) as build:
            result = seed.post_session(session(), 'activate', payload)
        request = opener.open.call_args.args[0]
        self.assertEqual(request.full_url, 'http://localhost:13000/api/v1/demo/activate')
        self.assertEqual(request.get_method(), 'POST')
        self.assertEqual(json.loads(request.data), payload)
        headers = {name.lower(): value for name, value in request.header_items()}
        self.assertEqual(headers['cookie'], 'fc_session=' + SYNTHETIC_COOKIE)
        self.assertEqual(headers['x-csrf-token'], 'b' * 64)
        self.assertEqual(headers['x-session-generation'], 'c' * 64)
        self.assertEqual(headers['x-tenant-id'], TENANT)
        self.assertEqual(headers['origin'], session()['origin'])
        self.assertTrue(any(isinstance(item, urllib.request.ProxyHandler) and item.proxies == {}
            for item in build.call_args.args))
        self.assertTrue(any(isinstance(item, seed.NoRedirect) for item in build.call_args.args))
        self.assertIsNone(seed.NoRedirect().redirect_request(None, None, 302, '', {}, 'https://unrelated.example'))
        self.assertEqual(set(result), {'dataset_id', 'account_count', 'transaction_count'})
        self.assertNotIn(SYNTHETIC_COOKIE, json.dumps(result))

    def test_reset_uses_fixed_post_and_invalid_actions_never_request(self):
        opener = Mock()
        opener.open.return_value = Response(204)
        with patch.object(seed.urllib.request, 'build_opener', return_value=opener):
            self.assertEqual(seed.post_session(session(), 'reset', {'dataset_id': DATASET}), {'reset': True})
            self.assertEqual(opener.open.call_args.args[0].full_url, 'http://localhost:13000/api/v1/demo/reset')
            opener.open.reset_mock()
            with self.assertRaises(ValueError):
                seed.post_session(session(), '../reset?x=1', {})
            opener.open.assert_not_called()

    def test_http_error_body_is_not_read_or_echoed(self):
        body = Mock()
        error = urllib.error.HTTPError('private-url', 403, SYNTHETIC_COOKIE, {'Private': SYNTHETIC_COOKIE}, body)
        opener = Mock()
        opener.open.side_effect = error
        with patch.object(seed.urllib.request, 'build_opener', return_value=opener):
            with self.assertRaises(ValueError) as denied:
                seed.post_session(session(), 'reset', {'dataset_id': DATASET})
        body.read.assert_not_called()
        body.close.assert_called_once()
        self.assertIn('403', str(denied.exception))
        self.assertNotIn(SYNTHETIC_COOKIE, str(denied.exception))

    def test_main_suppresses_transport_exception_details(self):
        path = self.protected_file()
        with patch.object(seed, 'post_session', side_effect=RuntimeError(SYNTHETIC_COOKIE)):
            code, output = self.invoke('reset', '--dataset-id', DATASET, '--session-file', str(path))
        self.assertEqual(code, 2)
        self.assertNotIn(SYNTHETIC_COOKIE, output)
        self.assertNotIn('Traceback', output)

    def test_generate_is_stable_public_only_and_refuses_existing_output(self):
        first, second = self.root / 'one.json', self.root / 'two.json'
        args = ['generate', '--profile', 'freelancer', '--months', '1', '--seed', '7',
            '--reference-date', '2026-12-04', '--output']
        with patch.object(seed, 'post_session') as network:
            self.assertEqual(self.invoke(*args, str(first))[0], 0)
            self.assertEqual(self.invoke(*args, str(second))[0], 0)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            original = first.read_bytes()
            self.assertEqual(self.invoke(*args, str(first))[0], 2)
            self.assertEqual(first.read_bytes(), original)
        network.assert_not_called()
        def inspect(value):
            if isinstance(value, dict):
                self.assertFalse({'ground_truth', 'expected_labels', 'economic_type', 'allocations'} & value.keys())
                for child in value.values():
                    inspect(child)
            elif isinstance(value, list):
                for child in value:
                    inspect(child)
        inspect(json.loads(first.read_bytes()))

    def test_generate_exclusive_creation_preserves_file_that_appears_after_check(self):
        output = self.root / 'raced.json'
        original_mkdir = Path.mkdir
        marker = b'non-demo-local-sentinel'
        def create_racing_file(path, *args, **kwargs):
            result = original_mkdir(path, *args, **kwargs)
            if path == output.parent and not output.exists():
                output.write_bytes(marker)
            return result
        with patch.object(Path, 'mkdir', create_racing_file):
            code, _ = self.invoke('generate', '--profile', 'salaried', '--months', '1', '--seed', '7',
                '--reference-date', '2026-12-04', '--output', str(output))
        self.assertEqual(code, 2)
        self.assertEqual(output.read_bytes(), marker)
