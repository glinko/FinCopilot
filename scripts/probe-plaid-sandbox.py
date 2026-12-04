#!/usr/bin/env python3
"""Opt-in disposable Plaid Sandbox probe; no product adapter or real bank flow."""
import getpass
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal

BASE = 'https://sandbox.plaid.com'
VERSION = '2020-09-14'
PATHS = frozenset({'/institutions/get_by_id', '/sandbox/public_token/create',
    '/item/public_token/exchange', '/accounts/get', '/transactions/sync', '/item/remove'})
CODES = frozenset({'INVALID_API_KEYS', 'INVALID_ACCESS_TOKEN', 'INVALID_PUBLIC_TOKEN',
    'PRODUCT_NOT_READY', 'PRODUCTS_NOT_SUPPORTED', 'INVALID_FIELD', 'INVALID_REQUEST',
    'ITEM_LOGIN_REQUIRED', 'ITEM_NOT_FOUND', 'RATE_LIMIT_EXCEEDED', 'TRANSACTIONS_SYNC_MUTATION_DURING_PAGINATION',
    'INTERNAL_SERVER_ERROR'})


class ProbeFailure(Exception):
    def __init__(self, code='PROBE_FAILED'):
        self.code = code if isinstance(code, str) and code in CODES | {'PROBE_FAILED', 'TRANSPORT_ERROR', 'INVALID_RESPONSE',
            'UNSAFE_REQUEST', 'PAGE_LIMIT', 'EMPTY_TRANSACTIONS'} else 'PROBE_FAILED'
        super().__init__(self.code)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Sandbox:
    def __init__(self, client_id, secret):
        if not client_id or not secret or len(client_id) > 128 or len(secret) > 256:
            raise ProbeFailure('UNSAFE_REQUEST')
        self._credentials = {'client_id': client_id, 'secret': secret}
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

    def __repr__(self):
        return 'PlaidSandbox(credentials=suppressed)'

    def post(self, path, payload):
        if path not in PATHS or {'client_id', 'secret'} & payload.keys():
            raise ProbeFailure('UNSAFE_REQUEST')
        request = urllib.request.Request(BASE + path,
            data=json.dumps({**self._credentials, **payload}).encode(), method='POST',
            headers={'Content-Type': 'application/json', 'Plaid-Version': VERSION})
        try:
            with self._opener.open(request, timeout=12) as response:
                raw = response.read(4_194_305)
            if len(raw) > 4_194_304:
                raise ProbeFailure('INVALID_RESPONSE')
            result = json.loads(raw, parse_float=Decimal)
            if not isinstance(result, dict):
                raise ProbeFailure('INVALID_RESPONSE')
            return result
        except urllib.error.HTTPError as error:
            try:
                code = json.loads(error.read(65536)).get('error_code')
            except Exception:
                code = None
            raise ProbeFailure(code) from None
        except ProbeFailure:
            raise
        except Exception:
            raise ProbeFailure('TRANSPORT_ERROR') from None


def sync(client, token, sleep=time.sleep):
    # Commit each bounded page set only after has_more=false. A mutation restarts
    # the entire current update from its original cursor, never one failed page.
    for _ in range(5):
        cursor = ''
        added, modified, removed = [], [], []
        try:
            for page in range(20):
                result = client.post('/transactions/sync', {'access_token': token, 'cursor': cursor,
                    'count': 100})
                if type(result.get('has_more')) is not bool or not isinstance(result.get('next_cursor'), str):
                    raise ProbeFailure('INVALID_RESPONSE')
                for name, rows in [('added', added), ('modified', modified), ('removed', removed)]:
                    values = result.get(name)
                    if not isinstance(values, list):
                        raise ProbeFailure('INVALID_RESPONSE')
                    rows.extend(values)
                cursor = result['next_cursor']
                if not result['has_more']:
                    if added or modified or removed:
                        return added, modified, removed, page + 1
                    break
            else:
                raise ProbeFailure('PAGE_LIMIT')
        except ProbeFailure as error:
            if error.code not in {'PRODUCT_NOT_READY', 'TRANSACTIONS_SYNC_MUTATION_DURING_PAGINATION'}:
                raise
        sleep(2)
    raise ProbeFailure('EMPTY_TRANSACTIONS')


def probe(client):
    token = None
    result = {'environment': 'sandbox', 'api_version': VERSION, 'passed': False,
        'stage': 'credentials', 'cleanup': 'not_needed'}
    try:
        client.post('/institutions/get_by_id', {'institution_id': 'ins_109508', 'country_codes': ['US']})
        result['stage'] = 'create_synthetic_item'
        created = client.post('/sandbox/public_token/create', {
            'institution_id': 'ins_109508', 'initial_products': ['transactions']})
        result['cleanup'] = 'unknown_no_access_token'
        exchanged = client.post('/item/public_token/exchange', {'public_token': created['public_token']})
        token = exchanged['access_token']
        if not isinstance(token, str) or not token:
            token = None
            raise ProbeFailure('INVALID_RESPONSE')
        result['cleanup'] = 'pending'
        result['stage'] = 'read_accounts'
        accounts = client.post('/accounts/get', {'access_token': token})['accounts']
        if not isinstance(accounts, list) or not accounts:
            raise ProbeFailure('INVALID_RESPONSE')
        missing = 0
        for account in accounts:
            for name in ['available', 'current', 'limit']:
                amount = account['balances'].get(name)
                if amount is None:
                    missing += 1
                elif type(amount) is not int and not isinstance(amount, Decimal):
                    raise ProbeFailure('INVALID_RESPONSE')
        result.update({'account_count': len(accounts), 'balance_numbers_exact': True,
            'unknown_balance_fields': missing})
        result['stage'] = 'transactions_sync'
        added, modified, removed, pages = sync(client, token)
        if any(type(t.get('amount')) is not int and not isinstance(t.get('amount'), Decimal)
               for t in [*added, *modified]):
            raise ProbeFailure('INVALID_RESPONSE')
        result.update({'added_count': len(added), 'modified_count': len(modified),
            'removed_count': len(removed), 'completed_pages': pages,
            'transaction_numbers_exact': True, 'passed': True, 'stage': 'complete'})
    except ProbeFailure as error:
        result['error_code'] = error.code
    except Exception:
        result['error_code'] = 'INVALID_RESPONSE'
    finally:
        if token:
            try:
                client.post('/item/remove', {'access_token': token})
                result['cleanup'] = 'removed'
                try:
                    client.post('/accounts/get', {'access_token': token})
                except ProbeFailure as error:
                    result['removed_error_code'] = error.code
                    result['removed_token_rejected'] = error.code in {'INVALID_ACCESS_TOKEN', 'ITEM_NOT_FOUND'}
                else:
                    result['removed_token_rejected'] = False
                result['passed'] = result['passed'] and result['removed_token_rejected']
            except Exception:
                result.update({'cleanup': 'failed', 'passed': False})
    return result


def main():
    if sys.argv[1:] != ['--synthetic-disposable']:
        print('Requires --synthetic-disposable; Sandbox test Item only.', file=sys.stderr)
        return 2
    try:
        # No secret in argv, environment, logs or a persistent configuration.
        client_id = getpass.getpass('Plaid client ID (hidden): ')
        secret = getpass.getpass('Plaid Sandbox secret (hidden): ')
        result = probe(Sandbox(client_id, secret))
    except Exception:
        result = {'environment': 'sandbox', 'passed': False, 'error_code': 'PROBE_FAILED',
                  'cleanup': 'not_needed'}
    result['observed_at'] = datetime.now(timezone.utc).isoformat()
    print(json.dumps(result, sort_keys=True))
    return 0 if result['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
