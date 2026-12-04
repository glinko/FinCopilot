import importlib.util
import io
import unittest
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path
from unittest.mock import Mock, patch

SPEC = importlib.util.spec_from_file_location('quiltt_experiment', Path(__file__).resolve().parents[2]
    / 'scripts' / 'experiment-quiltt-sandbox.py')
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


def page(identifier='synthetic-row', amount=Decimal('-1.01'), *, more=False, cursor=None):
    return {'transactions': {'count': 1, 'edges': [{'node': {
        'id': identifier, 'amount': amount, 'entryType': 'DEBIT', 'status': 'POSTED',
        'currencyCode': 'USD', 'date': '2026-01-01', 'provider': 'MOCK',
        'account': {'id': 'synthetic-account'}}}],
        'pageInfo': {'hasNextPage': more, 'endCursor': cursor}}}


class QuilttExperimentTests(unittest.TestCase):
    def test_explicit_gates_precede_secret_and_network(self):
        with patch.object(probe.access, 'load_secret') as secret, redirect_stdout(io.StringIO()):
            self.assertEqual(probe.main(['start']), 2)
        secret.assert_not_called()

    def test_target_allowlist_and_safe_errors(self):
        client = probe.Client('synthetic-credential-only')
        client.opener = Mock()
        for scope, method, path in [('evil', 'POST', '/v1/profiles'),
            ('api', 'GET', '/v1/profiles'), ('api', 'DELETE', '/v1/profiles/p_test?x=1'),
            ('auth', 'POST', 'https://other.test/v1/users/sessions')]:
            with self.assertRaises(probe.Failure):
                client.request(scope, method, path)
        client.opener.open.assert_not_called()
        client.opener.open.side_effect = RuntimeError('private-provider-message')
        with self.assertRaises(probe.Failure) as error:
            client.request('api', 'GET', '/v1/profiles/p_test')
        self.assertNotIn('private', str(error.exception))
        self.assertNotIn('synthetic-credential', repr(client))

    def test_decimal_sign_null_and_no_duplicate_page_completion(self):
        client = Mock()
        client.gql.return_value = page()
        result = probe.paginate(client, {}, {'synthetic-account'})
        self.assertEqual(result['transactions'], 1)
        self.assertTrue(result['amounts_exact'])
        for bad in [1.01, None, True, Decimal('NaN')]:
            with self.assertRaises(probe.Failure):
                probe.exact(bad)
        for data in [page(amount=Decimal('1')), page(amount=None)]:
            client.gql.return_value = data
            with self.assertRaises(probe.Failure):
                probe.paginate(client, {}, {'synthetic-account'})
        client.gql.side_effect = [page(more=True, cursor='opaque'), page(more=True, cursor='opaque')]
        with self.assertRaises(probe.Failure):
            probe.paginate(client, {}, {'synthetic-account'})

    def test_pagination_bound_and_counts(self):
        client = Mock()
        client.gql.return_value = page(more=True, cursor='opaque')
        with self.assertRaises(probe.Failure):
            probe.paginate(client, {}, {'synthetic-account'}, max_pages=1)
        client.gql.return_value = {'transactions': {**page()['transactions'], 'count': 2}}
        with self.assertRaises(probe.Failure):
            probe.paginate(client, {}, {'synthetic-account'})

    def test_ownership_mismatch_never_deletes_and_other_cleanup_still_attempted(self):
        client = Mock()
        client.request.return_value = (200, {'uuid': 'owned-uuid', 'metadata': {'fincopilotProbe': 'foreign'}})
        state = {'nonce': 'mine', 'profiles': [{'uuid': 'owned-uuid'}, {'uuid': 'second-uuid'}]}
        with self.assertRaises(probe.Failure):
            probe.cleanup(client, state)
        self.assertEqual(client.request.call_count, 2)
        self.assertTrue(all(call.args[1] == 'GET' for call in client.request.call_args_list))

    def test_cleanup_distinguishes_purge_pending_and_checks_token(self):
        client = Mock()
        record = {'uuid': 'owned-uuid', 'id': 'p_test', 'metadata': {'fincopilotProbe': 'mine'}}
        client.request.side_effect = [(200, record), (204, None), (410, None), (401, None)]
        state = {'nonce': 'mine', 'profiles': [{'uuid': 'owned-uuid', 'id': 'p_test', 'token': 'private'}]}
        with patch.object(probe, 'save'):
            result = probe.cleanup(client, state)
        self.assertFalse(result['cleanup'][0]['purge_complete'])
        self.assertEqual(result['cleanup'][0]['old_session_status'], 401)
        self.assertNotIn('token', state['profiles'][0])

    def test_start_failure_invokes_owned_cleanup(self):
        client = Mock()
        client.request.return_value = (503, None)
        with patch.object(probe, 'STATE') as state_path, patch.object(probe, 'save') as save:
            state_path.exists.return_value = False
            with patch.object(probe, 'cleanup') as cleanup, self.assertRaises(probe.Failure):
                probe.start(client)
            cleanup.assert_called_once()
            self.assertEqual(len(cleanup.call_args.args[1]['profiles']), 2)
            save.assert_called_once()

    def test_graphql_http_200_with_errors_is_never_success(self):
        client = probe.Client('synthetic-credential-only')
        with patch.object(client, 'request', return_value=(200, {'data': {'profile': None},
            'errors': [{'message': 'sensitive-upstream-message'}]})):
            with self.assertRaises(probe.Failure) as error:
                client.gql({'token': 'private'}, 'query { profile { id } }')
        self.assertNotIn('sensitive', str(error.exception))

    def test_denial_requires_exact_path_code_and_explicit_null(self):
        denial = {'data': {'account': None}, 'errors': [
            {'path': ['account'], 'extensions': {'code': 'NOT_FOUND'}}]}
        probe.require_account_denial(200, denial)
        for response in [None, {'data': {'account': None}}, {'errors': denial['errors']},
            {'data': {'account': {'id': 'synthetic'}}, 'errors': denial['errors']},
            {'data': denial['data'], 'errors': [{'path': ['account'], 'extensions': {'code': 'UNAVAILABLE'}}]},
            {'data': denial['data'], 'errors': [{'path': ['other'], 'extensions': {'code': 'NOT_FOUND'}}]}]:
            with self.assertRaises(probe.Failure):
                probe.require_account_denial(200, response)

    def test_live_provider_is_rejected_before_lifecycle_mutation(self):
        client = Mock()
        client.gql.return_value = {'connections': [{'id': 'conn_test', 'provider': 'PLAID'}]}
        state = {'profiles': [{}, {}]}
        with patch.object(probe, 'verify_owner', return_value=200), self.assertRaises(probe.Failure):
            probe.lifecycle(client, state, 'simulate-error')
        self.assertEqual(client.gql.call_count, 1)
        client.request.assert_not_called()

    def test_enqueued_disconnect_is_observed_without_repeating_mutation(self):
        client = Mock()
        client.gql.side_effect = [
            {'connections': [{'id': 'conn_test', 'provider': 'MOCK', 'status': 'SYNCED'}]},
            {'connectionDisconnect': {'success': True, 'record': {'id': 'conn_test', 'status': 'SYNCED'}}},
            {'connection': {'id': 'conn_test', 'status': 'DISCONNECTED'}},
        ]
        state = {'profiles': [{}, {}]}
        with patch.object(probe, 'verify_owner', return_value=200), patch.object(probe, 'save'):
            result = probe.lifecycle(client, state, 'disconnect')
        self.assertEqual(result['status'], 'DISCONNECTED')
        queries = [call.args[1] for call in client.gql.call_args_list]
        self.assertEqual(sum('mutation(' in query for query in queries), 1)

    def test_purge_pending_is_not_complete(self):
        state = {'profiles': [{}, {}]}
        with patch.object(probe, 'verify_owner', side_effect=[410, 404]):
            self.assertFalse(probe.purge_status(Mock(), state)['all_purged'])

    def test_loopback_harness_refuses_missing_session_and_untrusted_connector(self):
        with self.assertRaises(probe.Failure):
            probe.serve({'cleanup': True}, 'connector123')
        with self.assertRaises(probe.Failure):
            probe.serve({}, 'https://foreign.test')
