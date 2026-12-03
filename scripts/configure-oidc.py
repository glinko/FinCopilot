#!/usr/bin/env python3
"""Idempotent, scoped synthetic realm extension. No credentials in output/files."""
import argparse
import importlib.util
import json
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

SPEC = importlib.util.spec_from_file_location('stack', Path(__file__).with_name('dev-stack.py'))
STACK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STACK)
BASE = 'http://127.0.0.1:18080'
REALM = '/admin/realms/fincopilot-dev'
MARKER = 'fincopilot.p005.managed'
ORIGIN = 'http://localhost:13000'


def configure(check=False):
    values = STACK.load_env()
    STACK.check_ownership(values)
    STACK.verify_database_target(values)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    form = urllib.parse.urlencode({'client_id': 'admin-cli', 'grant_type': 'password',
                                  'username': 'fc-dev-admin', 'password': values['KEYCLOAK_ADMIN_PASSWORD']}).encode()
    with opener.open(urllib.request.Request(BASE+'/realms/master/protocol/openid-connect/token', data=form), timeout=5) as response:
        token = json.load(response)['access_token']

    def request(method, path, payload=None):
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(BASE+path, data=data, method=method,
                                     headers={'Authorization': 'Bearer '+token, 'Content-Type': 'application/json'})
        with opener.open(req, timeout=5) as response:
            raw = response.read(262144)
            return json.loads(raw) if raw else None

    realm = request('GET', REALM)
    if realm['realm'] != 'fincopilot-dev' or not realm.get('enabled'):
        raise STACK.StackError('Refused: unexpected development realm.')
    desired_realm = {'registrationAllowed': True, 'registrationEmailAsUsername': False,
                     'resetPasswordAllowed': False, 'rememberMe': False}
    if any(realm.get(key) != value for key, value in desired_realm.items()):
        if check:
            raise STACK.StackError('OIDC realm extension is not configured.')
        # Partial realm update preserves keys, users, flows and the protocol-test client.
        request('PUT', REALM, desired_realm)
    definitions = [
        {'clientId': 'fincopilot-api', 'enabled': True, 'bearerOnly': True,
         'publicClient': False, 'standardFlowEnabled': False, 'directAccessGrantsEnabled': False,
         'serviceAccountsEnabled': False, 'implicitFlowEnabled': False,
         'attributes': {MARKER: 'true'}},
        {'clientId': 'fincopilot-bff', 'enabled': True, 'protocol': 'openid-connect',
         'publicClient': False, 'clientAuthenticatorType': 'client-secret',
         'secret': values['OIDC_CLIENT_SECRET'], 'standardFlowEnabled': True,
         'directAccessGrantsEnabled': False, 'serviceAccountsEnabled': False,
         'implicitFlowEnabled': False, 'fullScopeAllowed': False,
         'redirectUris': [ORIGIN+'/api/auth/callback'], 'webOrigins': [],
         'defaultClientScopes': ['web-origins', 'acr', 'basic', 'email'],
         'optionalClientScopes': [],
         'attributes': {MARKER: 'true', 'pkce.code.challenge.method': 'S256',
                        'post.logout.redirect.uris': ORIGIN+'/login',
                        'access.token.lifespan': '300', 'oauth2.device.authorization.grant.enabled': 'false'},
         'protocolMappers': [{'name': 'fincopilot-api-audience', 'protocol': 'openid-connect',
                              'protocolMapper': 'oidc-audience-mapper',
                              'consentRequired': False,
                              'config': {'included.client.audience': 'fincopilot-api',
                                         'id.token.claim': 'false', 'access.token.claim': 'true'}}]},
    ]
    for desired in definitions:
        matches = request('GET', REALM+'/clients?'+urllib.parse.urlencode({'clientId': desired['clientId']}))
        if len(matches) > 1:
            raise STACK.StackError('Refused: ambiguous managed client.')
        if not matches:
            if check:
                raise STACK.StackError('Managed OIDC client is missing.')
            request('POST', REALM+'/clients', desired)
            matches = request('GET', REALM+'/clients?'+urllib.parse.urlencode({'clientId': desired['clientId']}))
        current = request('GET', REALM+'/clients/'+matches[0]['id'])
        if current.get('attributes', {}).get(MARKER) != 'true':
            raise STACK.StackError('Refused: client ID already belongs to an unmanaged client.')
        if check:
            for key, value in desired.items():
                if key in {'secret', 'protocolMappers'}:
                    continue
                if key == 'attributes':
                    if any(current.get(key, {}).get(k) != v for k, v in value.items()):
                        raise STACK.StackError('Managed OIDC attributes drifted.')
                elif key in {'defaultClientScopes', 'optionalClientScopes'}:
                    if set(current.get(key, [])) != set(value):
                        raise STACK.StackError('Managed OIDC client scopes drifted.')
                elif current.get(key) != value:
                    raise STACK.StackError('Managed OIDC client configuration drifted: '+desired['clientId']+'/'+key)
            if 'secret' in desired:
                actual = request('GET', REALM+'/clients/'+current['id']+'/client-secret')['value']
                if actual != desired['secret']:
                    raise STACK.StackError('Managed OIDC secret mismatch; values suppressed.')
                mappers = current.get('protocolMappers', [])
                if not any(m.get('name') == 'fincopilot-api-audience' and
                           m.get('protocolMapper') == 'oidc-audience-mapper' and
                           all(m.get('config', {}).get(k) == v for k, v in desired['protocolMappers'][0]['config'].items())
                           for m in mappers):
                    raise STACK.StackError('Managed API audience mapper drifted.')
        else:
            # Preserve unrelated provider-generated fields and mapper IDs.
            merged = {**current, **desired}
            for mapper in merged.get('protocolMappers', []):
                old = next((m for m in current.get('protocolMappers', []) if m['name'] == mapper['name']), None)
                if old:
                    mapper['id'] = old['id']
            request('PUT', REALM+'/clients/'+current['id'], merged)
            if desired['clientId'] == 'fincopilot-bff':
                # Scope links require the dedicated Admin API, not client PUT fields.
                available = {scope['name']: scope['id'] for scope in request('GET', REALM+'/client-scopes')}
                for kind, field in [('default', 'defaultClientScopes'), ('optional', 'optionalClientScopes')]:
                    selected = set(desired[field])
                    if not selected <= available.keys():
                        raise STACK.StackError('Required provider client scope is unavailable.')
                    path = REALM+'/clients/'+current['id']+'/'+kind+'-client-scopes'
                    linked = {scope['name']: scope['id'] for scope in request('GET', path)}
                    for name in linked.keys()-selected:
                        request('DELETE', path+'/'+linked[name])
                    for name in selected-linked.keys():
                        request('PUT', path+'/'+available[name])
    print('Verified managed BFF/API clients, exact redirects, PKCE and hosted registration.' if check else
          'Configured scoped development identity extension; existing realm/users/test client preserved.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    try:
        configure(args.check)
    except STACK.StackError as error:
        raise SystemExit(str(error)) from None
    except Exception:
        raise SystemExit('Identity configuration failed; credentials and provider diagnostics suppressed.') from None
