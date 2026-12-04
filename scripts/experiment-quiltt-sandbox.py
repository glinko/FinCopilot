#!/usr/bin/env python3
"""Owned synthetic Quiltt experiment; opt-in Sandbox only, never a product adapter."""
import argparse
import hashlib
import importlib.util
import json
import re
import secrets
import urllib.error
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from uuid import uuid4

SPEC = importlib.util.spec_from_file_location('quiltt_access',
    Path(__file__).with_name('probe-quiltt-sandbox.py'))
access = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(access)
STATE = Path(__file__).resolve().parents[1] / 'artifacts' / 'quiltt-experiment.private.json'
VERSION = '2026-04-01'
SUMMARY = '''query { profile { id } connections { id provider status }
  accounts { id kind currencyCode taxonomy provider transactedFirstOn transactedLastOn
    balance { at available current limit } } }'''
TRANSACTIONS = '''query($after:String) { transactions(first:25, after:$after, sort:DATE_ASC) {
  count edges { node { id amount currencyCode date entryType status provider account { id } } }
  pageInfo { endCursor hasNextPage } } }'''


class Failure(Exception):
    """No upstream messages, payloads or credentials in exception strings."""


def require(condition):
    if not condition:
        raise Failure('EXPERIMENT_FAILED')


def refresh_error_reason(status, raw):
    """Closed diagnostic vocabulary; no provider text, identifiers or arbitrary codes."""
    reasons = {401: 'invalid_credentials', 404: 'connection_not_found',
        409: 'refresh_in_progress', 429: 'refresh_rate_limited'}
    if status in reasons:
        return reasons[status]
    if status != 403 or len(raw) > 16384:
        return 'unclassified_http_error'
    try:
        payload = json.loads(raw)
        require(isinstance(payload, dict))
        text = ' '.join(payload.get(key, '') for key in ('message', 'instruction')
            if isinstance(payload.get(key), str)).lower()
    except Exception:
        return 'unclassified_http_error'
    disabled = re.search(r'not (?:been )?enabled|disabled', text) is not None
    if disabled and any(word in text for word in ('feature', 'transaction', 'refresh')):
        return 'environment_feature_disabled' if 'environment' in text else 'feature_disabled_scope_unknown'
    if 'mock' in text and any(word in text for word in ('unsupported', 'not supported', 'not available')):
        return 'mock_refresh_unsupported'
    if 'sandbox' in text and any(word in text for word in ('unsupported', 'not supported', 'not available')):
        return 'sandbox_refresh_unsupported'
    if 'connection' in text and any(word in text for word in ('repair', 'reconnect')):
        return 'connection_requires_repair'
    if 'connection' in text and 'state' in text:
        return 'connection_state_precondition'
    return 'unclassified_http_error'


class Client:
    def __init__(self, secret):
        self.secret = access.validate_secret(secret)
        self.last_refresh_error = None
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), access.NoRedirect())

    def __repr__(self):
        return 'QuilttExperiment(credentials=suppressed)'

    def request(self, scope, method, path, body=None, token=None):
        self.last_refresh_error = None
        rules = {
            'api': {'POST': r'/v1/(profiles|graphql|accounts/acct_[A-Za-z0-9]+/balances/refresh|connections/conn_[A-Za-z0-9]+/transactions/refresh)',
                'GET': r'/v1/profiles/[A-Za-z0-9_-]+', 'DELETE': r'/v1/profiles/[A-Za-z0-9_-]+'},
            'auth': {'POST': r'/v1/(users/sessions|introspect/session_token)', 'DELETE': r'/v1/users/session'},
        }
        require(scope in rules and method in rules[scope]
            and re.fullmatch(rules[scope][method], path) is not None)
        auth = token or self.secret
        request = urllib.request.Request(f'https://{scope}.quiltt.io' + path, method=method,
            data=None if body is None else json.dumps(body).encode(), headers={
                'Authorization': 'Bearer ' + auth, 'Content-Type': 'application/json',
                'Quiltt-Version': VERSION, 'User-Agent': 'FinCopilot-Sandbox-Experiment/1.0'})
        try:
            with self.opener.open(request, timeout=15) as response:
                version = response.headers.get('Quiltt-Version')
                if scope == 'api':
                    require(version == VERSION)
                raw = response.read(2_097_153)
                require(len(raw) <= 2_097_152)
                return response.status, json.loads(raw, parse_float=Decimal) if raw else None
        except urllib.error.HTTPError as error:
            code = error.code
            try:
                if scope == 'api' and method == 'POST' and path.endswith('/transactions/refresh'):
                    try:
                        raw = error.read(16385)
                        self.last_refresh_error = refresh_error_reason(code, raw)
                    except Exception:
                        self.last_refresh_error = 'unclassified_http_error'
            finally:
                error.close()
            return code, None
        except Failure:
            raise
        except Exception:
            raise Failure('TRANSPORT_OR_RESPONSE_FAILED') from None

    def gql(self, profile, query, variables=None):
        code, response = self.request('api', 'POST', '/v1/graphql',
            {'query': query, 'variables': variables or {}}, profile['token'])
        require(code == 200 and isinstance(response, dict) and not response.get('errors'))
        require(isinstance(response.get('data'), dict))
        return response['data']


def save(state, path=STATE):
    blob = access.protect(json.dumps(state).encode(), encrypt=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_bytes(blob)
    temporary.replace(path)


def load(path=STATE):
    require(path.stat().st_size <= 65536)
    state = json.loads(access.protect(path.read_bytes(), encrypt=False))
    require(state['mode'] == 'SANDBOX' and state['task'] == 'P0-09')
    require(len(state['profiles']) == 2)
    return state


def verify_owner(client, state, profile):
    code, record = client.request('api', 'GET', '/v1/profiles/' + profile['uuid'])
    if code in {404, 410}:
        return code
    require(code == 200 and record['uuid'] == profile['uuid']
        and record['metadata'].get('fincopilotProbe') == state['nonce'])
    require(not profile.get('id') or record['id'] == profile['id'])
    return code


def start(client):
    require(not STATE.exists())
    state = {'mode': 'SANDBOX', 'task': 'P0-09', 'nonce': str(uuid4()), 'profiles': [
        {'uuid': str(uuid4()), 'name': 'FinCopilot P0-09 Synthetic ' + label}
        for label in ('A', 'B')]}
    # Journal UUIDs before any network mutation. Never retry POST creation.
    save(state)
    try:
        for profile in state['profiles']:
            code, record = client.request('api', 'POST', '/v1/profiles', {
                'uuid': profile['uuid'], 'name': profile['name'],
                'metadata': {'fincopilotProbe': state['nonce'], 'purpose': 'synthetic sandbox P0-09'}})
            require(code == 201 and record['uuid'] == profile['uuid'])
            profile['id'] = record['id']
            save(state)
            require(verify_owner(client, state, profile) == 200)
            code, session = client.request('auth', 'POST', '/v1/users/sessions', {'userId': profile['id']})
            require(code == 201 and session['userId'] == profile['id'])
            profile['token'] = session['token']
            save(state)
            require(client.gql(profile, 'query { profile { id } }')['profile']['id'] == profile['id'])
        return {'profiles_created': 2, 'sessions_issued': 2, 'profile_identity_matches': True,
            'next': 'Connect only Quiltt Mock Data to FinCopilot P0-09 Synthetic A in Dashboard'}
    except BaseException:
        # Best-effort immediate cleanup; the journal survives for recovery.
        try:
            cleanup(client, state)
        except Exception:
            pass
        raise


def exact(value):
    require(type(value) is int or isinstance(value, Decimal))
    value = Decimal(value)
    require(value.is_finite())
    return value


def require_account_denial(code, response):
    data = response.get('data') if isinstance(response, dict) else None
    errors = response.get('errors') if isinstance(response, dict) else None
    require(code == 200 and isinstance(data, dict) and 'account' in data and data['account'] is None
        and isinstance(errors, list) and bool(errors) and all(error.get('path') == ['account']
            and error.get('extensions', {}).get('code') == 'NOT_FOUND' for error in errors))


def paginate(client, profile, account_ids, *, max_pages=80):
    after, seen, cursors, dates = None, set(), set(), []
    counts = {'positive': 0, 'negative': 0, 'zero': 0, 'pending': 0, 'posted': 0}
    currencies = set()
    total = None
    for page in range(1, max_pages + 1):
        data = client.gql(profile, TRANSACTIONS, {'after': after})['transactions']
        require(type(data['count']) is int and data['count'] >= 0)
        if total is None:
            total = data['count']
        require(total == data['count'] and isinstance(data['edges'], list) and len(data['edges']) <= 25)
        for edge in data['edges']:
            row = edge['node']
            require(row['id'] not in seen and row['account']['id'] in account_ids and row['provider'] == 'MOCK')
            seen.add(row['id'])
            amount = exact(row['amount'])
            if amount > 0:
                require(row['entryType'] == 'CREDIT')
                counts['positive'] += 1
            elif amount < 0:
                require(row['entryType'] == 'DEBIT')
                counts['negative'] += 1
            else:
                counts['zero'] += 1
            require(row['status'] in {'PENDING', 'POSTED'})
            counts[row['status'].lower()] += 1
            datetime.strptime(row['date'], '%Y-%m-%d')
            dates.append(row['date'])
            currencies.add(row['currencyCode'])
        info = data['pageInfo']
        require(type(info['hasNextPage']) is bool)
        if not info['hasNextPage']:
            require(len(seen) == total)
            return {'transactions': len(seen), 'pages': page, 'unique_ids': True,
                'identity_digest': hashlib.sha256('\n'.join(sorted(seen)).encode()).hexdigest(),
                'amounts_exact': True, 'entry_sign_matches': True, 'currencies': sorted(currencies),
                'coverage_days_observed': (datetime.fromisoformat(max(dates))
                    - datetime.fromisoformat(min(dates))).days if dates else None, **counts}
        after = info['endCursor']
        require(bool(data['edges']) and isinstance(after, str) and after and after not in cursors)
        cursors.add(after)
    raise Failure('PAGE_LIMIT')


def snapshot(client, state):
    a, b = state['profiles']
    require(all(verify_owner(client, state, p) == 200 for p in (a, b)))
    first, control = client.gql(a, SUMMARY), client.gql(b, SUMMARY)
    require(first['profile']['id'] == a['id'] and control['profile']['id'] == b['id'])
    require(not control['accounts'] and not control['connections'])
    connections, accounts = first['connections'], first['accounts']
    require(connections and accounts and len(accounts) <= 100 and len(connections) <= 5)
    require(all(c['provider'] == 'MOCK' for c in connections))
    nulls, balances, kinds, currencies = 0, 0, set(), set()
    for account in accounts:
        require(account['provider'] == 'MOCK')
        kinds.add(account['kind'])
        currencies.add(account['currencyCode'])
        balance = account['balance']
        if balance is None:
            nulls += 3
            continue
        balances += 1
        for key in ('available', 'current', 'limit'):
            if balance[key] is None:
                nulls += 1
            else:
                exact(balance[key])
    # Cross-Profile lookup must not disclose the data Profile's object.
    target = accounts[0]['id']
    code, denied = client.request('api', 'POST', '/v1/graphql', {
        'query': 'query($id:ID!){ account(id:$id){ id } }', 'variables': {'id': target}}, b['token'])
    require_account_denial(code, denied)
    rows = paginate(client, a, {account['id'] for account in accounts})
    require(rows['transactions'] > 0)
    repeat = client.gql(a, SUMMARY)
    require({r['id'] for r in repeat['accounts']} == {r['id'] for r in accounts})
    previous = state.get('transaction_digest')
    digest = rows.pop('identity_digest')
    if previous:
        require(digest == previous)
    state['transaction_digest'] = digest
    save(state)
    return {'connections': len(connections), 'connection_statuses': sorted({c['status'] for c in connections}),
        'accounts': len(accounts), 'balances': balances, 'unknown_balance_fields': nulls,
        'account_kinds': sorted(kinds), 'account_currencies': sorted(currencies),
        'empty_control_isolated': True, 'cross_profile_account_denied': True,
        'account_ids_stable_on_repeat': True, 'transaction_ids_match_previous': bool(previous), **rows}


def lifecycle(client, state, action):
    a, b = state['profiles']
    require(verify_owner(client, state, a) == 200)
    query = 'query { connections { id provider status } }' if action == 'diagnose-refresh' else SUMMARY
    data = client.gql(a, query)
    require(data['connections'])
    connection = data['connections'][0]
    if action == 'verify-disconnect':
        require(connection['id'] == state.get('repair_connection')
            and connection['provider'] == 'DISCONNECTED' and connection['status'] == 'DISCONNECTED')
        retained = client.gql(a, 'query { transactions(first:1) { count } }')['transactions']['count']
        return {'status': 'DISCONNECTED', 'retained_accounts': len(data['accounts']),
            'retained_transactions': retained, 'disconnect_is_not_deletion': True}
    require(all(c['provider'] == 'MOCK' for c in data['connections']))
    if action == 'diagnose-refresh':
        require(connection['status'] == 'SYNCED')
        negative, _ = client.request('api', 'POST',
            '/v1/connections/' + connection['id'] + '/transactions/refresh', {},
            token='invalid-synthetic-probe-token')
        require(negative == 401)
        code, _ = client.request('api', 'POST',
            '/v1/connections/' + connection['id'] + '/transactions/refresh', {})
        reason = client.last_refresh_error
        after = client.gql(a, 'query($id:ID!){connection(id:$id){id provider status}}',
            {'id': connection['id']})['connection']
        require(after and after['id'] == connection['id'])
        return {'invalid_credential_http': negative, 'transaction_refresh_http': code, 'reason': reason,
            'status_before': connection['status'], 'status_after': after['status'],
            'same_owned_connection': True, 'freshness_proven': False}
    if action == 'refresh':
        require(data['accounts'] and data['accounts'][0]['provider'] == 'MOCK')
        balance_status, _ = client.request('api', 'POST',
            '/v1/accounts/' + data['accounts'][0]['id'] + '/balances/refresh', {})
        transaction_status, _ = client.request('api', 'POST',
            '/v1/connections/' + connection['id'] + '/transactions/refresh', {})
        return {'balance_refresh_http': balance_status, 'transaction_refresh_http': transaction_status,
            'transaction_refresh_reason': client.last_refresh_error, 'freshness_proven': False}
    if action == 'revoke-control':
        require(verify_owner(client, state, b) == 200)
        revoked, _ = client.request('auth', 'DELETE', '/v1/users/session', token=b['token'])
        denied, _ = client.request('api', 'POST', '/v1/graphql', {'query': 'query { profile { id } }'}, b['token'])
        require(revoked == 204 and denied == 401)
        require(client.gql(a, 'query { profile { id } }')['profile']['id'] == a['id'])
        return {'session_revoke_http': revoked, 'old_session_http': denied, 'other_profile_still_authorized': True}
    mutation = 'connectionSimulateError' if action == 'simulate-error' else 'connectionDisconnect'
    query = 'mutation($id:ID!){' + mutation + '(input:{id:$id}){success record{id status}}}'
    state['repair_connection'] = connection['id']
    save(state)
    result = client.gql(a, query, {'id': connection['id']})[mutation]
    require(result['success'] is True and result['record']['id'] == connection['id'])
    status = result['record']['status']
    expected = 'ERROR_REPAIRABLE' if action == 'simulate-error' else 'DISCONNECTED'
    if status != expected and action == 'disconnect':
        # Disconnect is enqueued; never repeat the mutation to test completion.
        for _ in range(3):
            current = client.gql(a, 'query($id:ID!){connection(id:$id){id status}}',
                {'id': connection['id']})['connection']
            require(current and current['id'] == connection['id'])
            status = current['status']
            if status == expected:
                break
    require(status == expected)
    return {'action': action, 'success': True, 'status': status}


def cleanup(client, state):
    results = []
    for profile in state['profiles']:
        try:
            before = verify_owner(client, state, profile)
            if before == 200:
                code, _ = client.request('api', 'DELETE', '/v1/profiles/' + profile['uuid'])
                require(code == 204)
            after = verify_owner(client, state, profile)
            require(after in {410, 404})
            token = profile.get('token')
            token_code = None
            if token:
                token_code, _ = client.request('api', 'POST', '/v1/graphql',
                    {'query': 'query { profile { id } }'}, token)
                require(token_code == 401)
            results.append({'deleted': True, 'purge_complete': after == 404,
                'profile_status': after, 'old_session_status': token_code})
        except Exception:
            results.append({'deleted': False})
    require(all(r['deleted'] for r in results))
    state['cleanup'] = results
    # Tokens are no longer useful; keep only encrypted owned UUIDs for purge checks.
    for profile in state['profiles']:
        profile.pop('token', None)
    save(state)
    return {'cleanup': results}


def purge_status(client, state):
    statuses = [verify_owner(client, state, profile) for profile in state['profiles']]
    require(all(code in {404, 410} for code in statuses))
    return {'profile_statuses': statuses, 'all_purged': all(code == 404 for code in statuses)}


def serve(state, connector):
    """Loopback-only test harness; only this run's Profile A Session enters HTML."""
    require(re.fullmatch(r'[a-z0-9]{6,30}', connector) is not None)
    require(not state.get('cleanup') and isinstance(state['profiles'][0].get('token'), str))
    route = '/' + secrets.token_urlsafe(24)
    nonce = secrets.token_urlsafe(24)
    profile = state['profiles'][0]
    page = '''<!doctype html><html><meta charset="utf-8"><title>Quiltt P0-09 Synthetic Sandbox</title>
    <h1>Quiltt P0-09 Synthetic A — Sandbox only</h1>
    <p>No real bank credentials. Only Quiltt Mock Data. No Account Numbers.</p>
    <button id="connect">Connect Mock Data</button><button id="repair">Reconnect Mock Data</button>
    <p id="status">SDK loading</p>
    <script src="https://cdn.quiltt.io/v1/connector.js"></script>
    <script nonce="NONCE">
    const status=document.getElementById('status');
    Quiltt.authenticate(SESSION);
    status.textContent='Synthetic session ready';
    document.getElementById('connect').onclick=()=>Quiltt.connect(CONNECTOR,{
      onExitSuccess:(m)=>{status.textContent='connection-created; expected-profile='+(m.profileId===PROFILE);},
      onExitAbort:()=>{status.textContent='aborted';},
      onExitError:()=>{status.textContent='connector-error';}
    }).open();
    document.getElementById('repair').onclick=()=>Quiltt.reconnect(CONNECTOR,{
      connectionId:REPAIR,
      onExitSuccess:(m)=>{status.textContent='reconnected; expected-profile='+(m.profileId===PROFILE);},
      onExitError:()=>{status.textContent='connector-error';}
    }).open();
    </script></html>'''.replace('NONCE', nonce).replace('SESSION', json.dumps(profile['token']))
    page = page.replace('CONNECTOR', json.dumps(connector)).replace('PROFILE', json.dumps(profile['id']))
    page = page.replace('REPAIR', json.dumps(state.get('repair_connection')))

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path != route or self.headers.get('Origin'):
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('X-Frame-Options', 'DENY')
            self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'nonce-"
                + nonce + "' https://cdn.quiltt.io; style-src 'unsafe-inline'; "
                "frame-src https://*.quiltt.io https://*.quiltt.app; "
                "connect-src https://*.quiltt.io https://*.quiltt.app; img-src https://*.quiltt.io data:")
            self.end_headers()
            self.wfile.write(page.encode())

    server = HTTPServer(('127.0.0.1', 0), Handler)
    print('Synthetic harness: http://127.0.0.1:' + str(server.server_port) + route, flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['start', 'snapshot', 'cleanup', 'serve',
        'refresh', 'simulate-error', 'disconnect', 'verify-disconnect', 'revoke-control',
        'purge-status', 'diagnose-refresh'])
    parser.add_argument('--connector-id', help='Existing verified Mock Data Transactions Connector ID')
    parser.add_argument('--verified-sandbox', action='store_true')
    parser.add_argument('--synthetic-disposable', action='store_true')
    args = parser.parse_args(argv)
    if not args.verified_sandbox or not args.synthetic_disposable:
        print('Refused: explicit verified Sandbox and disposable synthetic scope required.')
        return 2
    try:
        client = Client(access.load_secret())
        if args.action == 'start':
            result = start(client)
        else:
            state = load()
            if args.action == 'serve':
                serve(state, args.connector_id or '')
                return 0
            if args.action == 'snapshot':
                result = snapshot(client, state)
            elif args.action == 'cleanup':
                result = cleanup(client, state)
            elif args.action == 'purge-status':
                result = purge_status(client, state)
                if result['all_purged']:
                    STATE.unlink()
                    result['encrypted_journal_removed'] = True
            else:
                result = lifecycle(client, state, args.action)
        print(json.dumps({'at': datetime.now(timezone.utc).isoformat(), 'api_version': VERSION, **result}))
        return 0
    except (Exception, KeyboardInterrupt):
        print('Experiment step failed; upstream details suppressed. Preserve encrypted journal and run cleanup.')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
