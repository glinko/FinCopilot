import importlib.util
import io
import json
import unittest
import urllib.error
from decimal import Decimal
from pathlib import Path

spec = importlib.util.spec_from_file_location('plaid_probe',
    Path(__file__).resolve().parents[2]/'scripts/probe-plaid-sandbox.py')
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)


class Client:
    def __init__(self, fail_accounts=False, cleanup_failure=False, removed_code='ITEM_NOT_FOUND'):
        self.paths = []
        self.fail_accounts, self.cleanup_failure, self.removed_code = fail_accounts, cleanup_failure, removed_code
        self.removed = False

    def post(self, path, payload):
        self.paths.append(path)
        if path == '/sandbox/public_token/create':
            return {'public_token': 'synthetic-opaque-public'}
        if path == '/item/public_token/exchange':
            return {'access_token': 'synthetic-opaque-access'}
        if path == '/accounts/get':
            if self.removed:
                raise P.ProbeFailure(self.removed_code)
            if self.fail_accounts:
                raise P.ProbeFailure('PRODUCT_NOT_READY')
            return {'accounts': [{'balances': {'current': Decimal('0.10'), 'available': None}}]}
        if path == '/transactions/sync':
            return {'added': [{'amount': Decimal('0.10')}], 'modified': [], 'removed': [],
                    'has_more': False, 'next_cursor': 'synthetic-opaque-cursor'}
        if path == '/item/remove':
            if self.cleanup_failure:
                raise P.ProbeFailure('TRANSPORT_ERROR')
            self.removed = True
        return {}


class PlaidSandboxSafety(unittest.TestCase):
    def test_no_external_path_or_credential_override_can_send_a_request(self):
        client = P.Sandbox('synthetic-client', 'synthetic-secret')
        class Forbidden:
            def open(self, *args, **kwargs):
                raise AssertionError('Unsafe request reached network')
        client._opener = Forbidden()
        for path, payload in [('https://production.plaid.com/accounts/get', {}),
                              ('/accounts/get?private=x', {}), ('/accounts/get', {'secret': 'override'})]:
            with self.assertRaisesRegex(P.ProbeFailure, '^UNSAFE_REQUEST$'):
                client.post(path, payload)

    def test_provider_messages_and_identifiers_are_not_reflected(self):
        client = P.Sandbox('synthetic-client', 'synthetic-secret')
        class Broken:
            def open(self, *args, **kwargs):
                raise urllib.error.HTTPError('synthetic-private-url', 400, 'synthetic-secret', {},
                    io.BytesIO(json.dumps({'error_code': 'PRIVATE-ACCOUNT',
                        'error_message': 'synthetic-secret', 'request_id': 'synthetic-private-id'}).encode()))
        client._opener = Broken()
        with self.assertRaises(P.ProbeFailure) as error:
            client.post('/accounts/get', {})
        self.assertEqual(str(error.exception), 'PROBE_FAILED')
        self.assertNotIn('synthetic-secret', repr(client)+str(error.exception))
        self.assertTrue(error.exception.__suppress_context__)
        self.assertEqual(str(P.ProbeFailure({'error_message': 'synthetic-secret'})), 'PROBE_FAILED')

    def test_response_numbers_are_decimal_and_target_is_only_sandbox(self):
        seen = []
        class Response(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *args): self.close()
        class Opener:
            def open(self, request, timeout):
                seen.append((request.full_url, request.headers, timeout))
                return Response(b'{"amount":0.10}')
        client = P.Sandbox('synthetic-client', 'synthetic-secret')
        client._opener = Opener()
        result = client.post('/accounts/get', {})
        self.assertIsInstance(result['amount'], Decimal)
        self.assertEqual(result['amount'], Decimal('0.10'))
        self.assertEqual(seen[0][0], 'https://sandbox.plaid.com/accounts/get')
        self.assertEqual(seen[0][1]['Plaid-version'], '2020-09-14')

    def test_removal_is_attempted_after_read_failure_without_hiding_primary_error(self):
        client = Client(fail_accounts=True)
        result = P.probe(client)
        self.assertFalse(result['passed'])
        self.assertEqual(result['error_code'], 'PRODUCT_NOT_READY')
        self.assertEqual(result['cleanup'], 'removed')
        self.assertTrue(result['removed_token_rejected'])
        self.assertIn('/item/remove', client.paths)
        self.assertNotIn('synthetic-opaque', json.dumps(result))

    def test_unknown_balances_stay_unknown_and_removed_item_is_verified(self):
        result = P.probe(Client())
        self.assertTrue(result['passed'])
        self.assertEqual(result['unknown_balance_fields'], 2)
        self.assertEqual(result['removed_error_code'], 'ITEM_NOT_FOUND')
        self.assertNotIn('synthetic-opaque', json.dumps(result))

    def test_cleanup_failure_or_unrelated_post_removal_error_cannot_pass(self):
        self.assertFalse(P.probe(Client(cleanup_failure=True))['passed'])
        self.assertEqual(P.probe(Client(cleanup_failure=True))['cleanup'], 'failed')
        self.assertFalse(P.probe(Client(removed_code='RATE_LIMIT_EXCEEDED'))['passed'])

    def test_sync_mutation_discards_partial_pages_and_restarts_original_cursor(self):
        calls = []
        class Mutating:
            def post(self, path, payload):
                calls.append(payload['cursor'])
                if len(calls) == 2:
                    raise P.ProbeFailure('TRANSACTIONS_SYNC_MUTATION_DURING_PAGINATION')
                return {'added': [{'amount': Decimal('1'), 'id': 'old' if len(calls) == 1 else 'new'}],
                    'modified': [], 'removed': [], 'has_more': len(calls) == 1, 'next_cursor': 'synthetic-next'}
        added, _, _, pages = P.sync(Mutating(), 'synthetic-token', sleep=lambda seconds: None)
        self.assertEqual(calls, ['', 'synthetic-next', ''])
        self.assertEqual([row['id'] for row in added], ['new'])
        self.assertEqual(pages, 1)

    def test_pagination_has_a_hard_limit(self):
        class Endless:
            def post(self, path, payload):
                return {'added': [], 'modified': [], 'removed': [], 'has_more': True, 'next_cursor': 'next'}
        with self.assertRaisesRegex(P.ProbeFailure, '^PAGE_LIMIT$'):
            P.sync(Endless(), 'synthetic-token', sleep=lambda seconds: None)


if __name__ == '__main__':
    unittest.main()
