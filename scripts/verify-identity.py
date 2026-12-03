#!/usr/bin/env python3
"""Real hosted OIDC/browser regression; generated synthetic credentials stay in pipes."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import secrets
import subprocess
import time
import urllib.parse
import urllib.request

SPEC = importlib.util.spec_from_file_location('stack', Path(__file__).with_name('dev-stack.py'))
STACK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STACK)
ORIGIN = 'http://127.0.0.1:18080'


def main():
    values = STACK.load_env()
    STACK.check_ownership(values)
    STACK.verify_database_target(values)
    username = 'p005-qa-'+secrets.token_hex(12)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    form = urllib.parse.urlencode({'client_id': 'admin-cli', 'grant_type': 'password',
                                  'username': 'fc-dev-admin', 'password': values['KEYCLOAK_ADMIN_PASSWORD']}).encode()
    def admin_request(method, path):
        # Master administrator tokens are short-lived; never reuse across browser waits.
        with opener.open(urllib.request.Request(ORIGIN+'/realms/master/protocol/openid-connect/token', data=form), timeout=5) as response:
            admin = json.load(response)['access_token']
        request = urllib.request.Request(ORIGIN+'/admin/realms/fincopilot-dev'+path, method=method,
                                         headers={'Authorization': 'Bearer '+admin})
        with opener.open(request, timeout=5) as response:
            raw = response.read(65536)
            return json.loads(raw) if raw else None

    def browser(payload):
        result = subprocess.run(['node', 'apps/web/tests/identity-flow.mjs'], cwd=STACK.ROOT,
                                input=json.dumps(payload), capture_output=True, text=True, timeout=240)
        if result.returncode:
            # Only our fixed stage label is admitted, never raw browser output.
            label = result.stderr.strip()
            if re.fullmatch(r'Identity browser check failed at: [a-zA-Z0-9 /-]+\. Sensitive diagnostics suppressed\.', label):
                raise STACK.StackError(label)
            raise STACK.StackError('Identity browser check failed; sensitive diagnostics suppressed.')
        data = json.loads(result.stdout)
        if not data.get('passed'):
            raise STACK.StackError('Identity browser result is incomplete.')
        return data

    try:
        if admin_request('GET', '/users?'+urllib.parse.urlencode({'username': username, 'exact': 'true'})):
            raise STACK.StackError('Refused: generated QA identity already exists.')
        data = browser({'password': values['FINCOPILOT_DEMO_PASSWORD'], 'username': username,
                        'registration_password': secrets.token_hex(32)})
        cookie = data['cookie']
        if not re.fullmatch(r'[a-f0-9]{64}', cookie):
            raise STACK.StackError('Invalid opaque browser test credential; value suppressed.')
        key = 'fc:'+values['FINCOPILOT_INSTANCE_ID']+':auth:session:'+hashlib.sha256(cookie.encode()).hexdigest()
        # Expire only this run's opaque session using the actual Redis TTL mechanism.
        # This preserves every other session/data key and the provider realm.
        command = 'REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli --raw GET '+key
        encrypted = STACK.compose('exec', '-T', 'redis', 'sh', '-ec', command, values=values).strip()
        if not encrypted.startswith('gAAAA') or '.' in encrypted:
            raise STACK.StackError('Server session was not encrypted; value suppressed.')
        command = 'REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli EXPIRE '+key+' 1'
        if STACK.compose('exec', '-T', 'redis', 'sh', '-ec', command, values=values).strip() != '1':
            raise STACK.StackError('Owned browser session was missing before TTL check.')
        time.sleep(1.2)
        browser({'mode': 'expiry', 'cookie': cookie})
        print('PASS actual Keycloak code/PKCE sign-in, callback replay denial, immutable /users/me, HttpOnly cookie and no browser JWT/storage')
        print('PASS anonymous protection on 11 routes, CSRF denial, local/provider logout and replayed-cookie denial')
        print('PASS repeated sign-in identity, provider-hosted registration and distinct internal UUID')
        print('PASS open-tab cookie expiry: guard returns to login and API denies the expired browser credential')
        print('PASS encrypted Redis session and forced TTL expiry of only the owned QA session; protected UI/API denied')
        print('PASS 4 authenticated Chromium shell/layout/accessibility/error regression scenarios')
        if not data.get('workspace_flow'):
            raise STACK.StackError('Workspace browser evidence is incomplete.')
        print('PASS actual personal/household/two-business creation, switch/edit/version conflict, authorized Unified and second-user denial')
        if not data.get('financial_reads'):
            raise STACK.StackError('Financial browser read evidence is incomplete.')
        print('PASS actual hosted scoped financial reads return empty facts; second-user source scopes denied')
    finally:
        # Exact random QA username, provider-issued UUID, exact issuer/sub DB scope.
        # Never delete demo, an arbitrary username or user-supplied identity.
        matches = admin_request('GET', '/users?'+urllib.parse.urlencode({'username': username, 'exact': 'true'}))
        for user in matches:
            if user.get('username') != username or not re.fullmatch(r'[a-f0-9-]{36}', user.get('id', '')):
                raise STACK.StackError('Refused: unexpected QA cleanup identity.')
            subject = user['id']
            # Parent/child cleanup is one transaction. Deferred Owner FK stays valid
            # at commit; no broad reset, data-prefix deletion or existing user edits.
            owned = "SELECT id FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='"+subject+"'"
            spaces = 'SELECT id FROM app.workspaces WHERE owner_user_id IN ('+owned+')'
            STACK.sql(values, 'BEGIN; DELETE FROM app.business_entities WHERE workspace_id IN ('+spaces+'); DELETE FROM app.memberships WHERE workspace_id IN ('+spaces+'); DELETE FROM app.workspaces WHERE owner_user_id IN ('+owned+'); DELETE FROM app.users WHERE id IN ('+owned+'); COMMIT;')
            admin_request('DELETE', '/users/'+subject)
        print('Removed only this run’s generated registration identity; existing users preserved.' if matches else
              'Checked scoped QA registration cleanup; existing users preserved.')


if __name__ == '__main__':
    try:
        main()
    except STACK.StackError as error:
        raise SystemExit(str(error)) from None
    except Exception:
        raise SystemExit('Identity verification failed; credentials/provider/browser diagnostics suppressed.') from None
