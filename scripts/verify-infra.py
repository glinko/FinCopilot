#!/usr/bin/env python3
"""Verify the real owned synthetic stack; restarts its services once."""
import base64
import hashlib
from html.parser import HTMLParser
from http.cookiejar import CookieJar, DefaultCookiePolicy
import importlib.util
import json
from pathlib import Path
import secrets
import sys
import time
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import build_opener, HTTPCookieProcessor, HTTPRedirectHandler, Request, urlopen

SPEC = importlib.util.spec_from_file_location('dev_stack', Path(__file__).with_name('dev-stack.py'))
STACK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STACK)


def require(condition, message):
    if not condition:
        raise STACK.StackError(message)


def denied(values, query):
    try:
        STACK.sql(values, query, 'app')
    except STACK.StackError as error:
        require(any(message in str(error) for message in ('permission denied', 'must be owner of table')),
                'Expected permission/ownership denial, got another SQL failure.')
    else:
        raise STACK.StackError('Runtime identity unexpectedly received DDL/guard privileges.')


def verify_layout(values):
    config = json.loads(STACK.compose('config', '--format', 'json', values=values))
    require(set(config['services']) == STACK.SERVICES-STACK.TOOL_SERVICES, 'Unexpected active service catalogue.')
    tools = json.loads(STACK.compose('--profile', 'tools', 'config', '--format', 'json', values=values))
    require(set(tools['services']) == STACK.SERVICES, 'Unexpected tools-profile catalogue.')
    migration = tools['services']['migrate']
    require('FINCOPILOT_MIGRATION_DATABASE_URL' in migration['environment'] and
            'FINCOPILOT_DATABASE_URL' not in migration['environment'] and
            'FINCOPILOT_REDIS_URL' not in migration['environment'], 'Migration/runtime credentials mixed.')
    require('FINCOPILOT_MIGRATION_DATABASE_URL' not in config['services']['api']['environment'], 'Runtime received migration configuration.')
    require(all('@sha256:' in item['image'] or item['image'] in {'fincopilot-api:dev', 'fincopilot-web:dev'} for item in config['services'].values()), 'Unpinned dependency image.')
    require(all(item.get('healthcheck') and item.get('mem_limit') for name, item in config['services'].items() if name not in STACK.TOOL_SERVICES), 'Missing health/resource limit.')
    try:
        STACK.docker('compose', '--project-name', STACK.PROJECT, '--project-directory', str(STACK.ROOT),
                     '--env-file', '/dev/null', '-f', str(STACK.ROOT/'compose.yaml'), 'config', '--quiet', values=values)
    except STACK.StackError:
        pass
    else:
        raise STACK.StackError('Compose accepted missing required environment values.')
    ids = STACK.compose('ps', '-aq', values=values).split()
    require(len(ids) == len(STACK.SERVICES-STACK.TOOL_SERVICES), 'Unexpected number of infrastructure containers.')
    for item in json.loads(STACK.docker('inspect', *ids, values=values)):
        name = item['Config']['Labels']['com.docker.compose.service']
        require(item['State']['Status'] == 'running' and item['State']['Health']['Status'] == 'healthy', 'Service not healthy: '+name)
        require(not item['State']['OOMKilled'], 'Service was OOM-killed: '+name)
        bindings = item['HostConfig'].get('PortBindings') or {}
        expected = {'8080/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '18080'}], '8081/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '18000'}], '8082/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '13000'}]} if name == 'oidc-gateway' else {}
        require(bindings == expected, 'Unexpected host port binding: '+name)
        actual = {port: entries for port, entries in item['NetworkSettings']['Ports'].items() if entries}
        require(actual == expected, 'Actual published ports differ from configuration: '+name)
        if name != 'oidc-gateway':
            require(set(item['NetworkSettings']['Networks']) == {STACK.PROJECT+'_private'}, 'Dependency gained an external network: '+name)
    network = json.loads(STACK.docker('network', 'inspect', STACK.PROJECT+'_private', values=values))[0]
    require(network['Internal'] is True, 'Dependency network is not internal.')
    require(STACK.VOLUMES.issubset(set(STACK.docker('volume', 'ls', '--format', '{{.Name}}', values=values).splitlines())), 'Missing persistent volume.')
    print('PASS configuration, required-value rejection, active service health, limits, actual loopback bindings/private networks/volumes')


class LoginForm(HTMLParser):
    action = None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == 'form' and fields.get('id') == 'kc-form-login':
            self.action = fields.get('action')


class KeepRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        return None


class LocalhostBrowserCookies(DefaultCookiePolicy):
    def return_ok_secure(self, cookie, request):
        # Keycloak treats localhost as a trustworthy browser context. Python's
        # CookieJar lacks the browser/curl Secure-cookie localhost exception.
        # Match only this fixed local verification origin, never a remote host.
        target = urlsplit(request.full_url)
        if target.scheme == 'http' and target.hostname == 'localhost' and target.port == 18080:
            return True
        return super().return_ok_secure(cookie, request)


def verify_oidc(values):
    issuer = 'http://localhost:18080/realms/fincopilot-dev'
    with urlopen(issuer+'/.well-known/openid-configuration', timeout=15) as response:
        discovery = json.load(response)
    require(discovery['issuer'] == issuer and 'S256' in discovery['code_challenge_methods_supported'], 'OIDC discovery/PKCE mismatch.')
    with urlopen(discovery['jwks_uri'], timeout=15) as response:
        keys = json.load(response)['keys']
    verifier, nonce, state = secrets.token_urlsafe(48), secrets.token_hex(16), secrets.token_hex(16)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
    params = {'client_id': 'fincopilot-web', 'response_type': 'code', 'scope': 'openid',
              'redirect_uri': 'http://localhost:3000/callback', 'code_challenge_method': 'S256',
              'code_challenge': challenge, 'nonce': nonce, 'state': state}
    browser = build_opener(HTTPCookieProcessor(CookieJar(policy=LocalhostBrowserCookies())), KeepRedirect())
    form = LoginForm()
    with browser.open(discovery['authorization_endpoint']+'?'+urlencode(params), timeout=15) as response:
        form.feed(response.read().decode())
    require(form.action and urlsplit(form.action).netloc == 'localhost:18080', 'Unexpected OIDC login form target.')
    location = None
    try:
        browser.open(Request(form.action, data=urlencode({'username': 'demo', 'password': values['FINCOPILOT_DEMO_PASSWORD']}).encode()), timeout=15).close()
    except HTTPError as response:
        if response.code not in (302, 303):
            body = response.read().decode(errors='replace')
            known = next((label for label in ('Cookie not found', 'Invalid parameter', 'Invalid code', 'Invalid username', 'Session not active', 'HTTPS required', 'Unexpected error', 'Invalid requester') if label.lower() in body.lower()), 'unclassified response')
            raise STACK.StackError('OIDC login did not return authorization redirect; HTTP'+str(response.code)+' ('+known+').')
        location = response.headers.get('Location')
        response.close()
    require(location and urlsplit(location).netloc == 'localhost:3000', 'Synthetic OIDC login failed.')
    callback = parse_qs(urlsplit(location).query)
    require(callback.get('state') == [state] and 'code' in callback, 'OIDC callback/state mismatch.')
    body = {'client_id': 'fincopilot-web', 'grant_type': 'authorization_code',
            'code': callback['code'][0], 'redirect_uri': params['redirect_uri'], 'code_verifier': verifier}
    with urlopen(Request(discovery['token_endpoint'], data=urlencode(body).encode()), timeout=15) as response:
        tokens = json.load(response)
    token = tokens['id_token']
    # Node's native crypto verifies the actual RSA signature, using only stdin.
    script = "const c=require('node:crypto');let d='';process.stdin.on('data',x=>d+=x);process.stdin.on('end',()=>{const {token,keys}=JSON.parse(d);const p=token.split('.');const h=JSON.parse(Buffer.from(p[0],'base64url'));const j=keys.find(k=>k.kid===h.kid&&k.kty==='RSA');if(h.alg!=='RS256'||!j||!c.verify('RSA-SHA256',Buffer.from(p[0]+'.'+p[1]),c.createPublicKey({key:j,format:'jwk'}),Buffer.from(p[2],'base64url')))process.exit(1);});"
    STACK.run(['node', '-e', script], values, json.dumps({'token': token, 'keys': keys}))
    claims = json.loads(base64.urlsafe_b64decode(token.split('.')[1]+'==='))
    require(claims['iss'] == issuer and claims['aud'] == 'fincopilot-web' and claims['nonce'] == nonce and claims['preferred_username'] == 'demo' and claims['exp'] > time.time(), 'Signed OIDC claims mismatch.')
    print('PASS real synthetic OIDC login, authorization code/PKCE exchange, RSA signature and claims (tokens not persisted)')


def main():
    values = STACK.load_env()
    STACK.check_ownership(values)
    STACK.verify_database_target(values)
    verify_layout(values)
    roles = STACK.sql(values, "SELECT rolname,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls FROM pg_roles WHERE rolname IN ('fincopilot_app','fincopilot_migrator','keycloak_dev') ORDER BY rolname;")
    require(roles.splitlines() == [name+'|f|f|f|f|f' for name in ('fincopilot_app', 'fincopilot_migrator', 'keycloak_dev')], 'Runtime/migration/identity role flags differ.')
    privileges = STACK.sql(values, "SELECT has_database_privilege(current_user,'keycloak_dev','CONNECT'),has_schema_privilege(current_user,'app','CREATE'),pg_has_role(current_user,'fincopilot_migrator','MEMBER');", 'app')
    require(privileges == 'f|f|f', 'Runtime gained identity database/DDL/migration membership.')
    denied(values, 'CREATE TABLE app._forbidden_probe (id integer);')
    denied(values, 'UPDATE infra.environment_guard SET singleton=false;')
    print('PASS separate authenticated DB identities, non-superuser/non-bypass runtime, DDL/guard/cross-database denial')
    redis_ping = STACK.compose('exec', '-T', 'redis', 'sh', '-ec', 'REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli ping', values=values)
    require(redis_ping.strip() == 'PONG', 'Authenticated Redis ping failed.')
    noauth = STACK.compose('exec', '-T', 'redis', 'redis-cli', 'ping', values=values)
    require('NOAUTH' in noauth, 'Redis accepted unauthenticated access.')
    STACK.compose('exec', '-T', 'rabbitmq', 'sh', '-ec', 'rabbitmqctl -q authenticate_user fincopilot "$RABBITMQ_DEFAULT_PASS"', values=values)
    users = STACK.compose('exec', '-T', 'rabbitmq', 'rabbitmqctl', '-q', 'list_users', values=values)
    require('guest' not in users and 'administrator' not in users and 'fincopilot' in users, 'Unexpected broker user/tags.')
    print('PASS Redis authenticated/unauthenticated boundary and RabbitMQ real credential check/no guest/admin tags')
    verify_oidc(values)
    table = 'app._p002_probe_'+secrets.token_hex(8)
    marker = secrets.token_hex(16)
    created = False
    try:
        STACK.sql(values, f'CREATE TABLE {table} (id integer PRIMARY KEY, marker text NOT NULL);', 'migrator')
        created = True
        STACK.sql(values, f"INSERT INTO {table} VALUES (1,'{marker}');", 'app')
        require(STACK.sql(values, f'SELECT marker FROM {table};', 'app') == marker, 'Marker insert/read failed.')
        denied(values, f'ALTER TABLE {table} ADD COLUMN forbidden integer;')
        STACK.compose('restart', '--timeout', '30', values=values, timeout=150)
        STACK.compose('up', '-d', '--wait', '--wait-timeout', '300', values=values, timeout=360)
        STACK.verify_database_target(values)
        require(STACK.sql(values, f'SELECT marker FROM {table};', 'app') == marker, 'PostgreSQL marker did not persist.')
        STACK.sql(values, f"UPDATE {table} SET marker='synthetic-updated' WHERE id=1; DELETE FROM {table} WHERE id=1;", 'app')
        print('PASS actual table/marker persisted across stack restart; runtime DML works and ALTER denied')
    finally:
        if created:
            STACK.sql(values, f'DROP TABLE {table};', 'migrator')
    verify_layout(values)
    try:
        STACK.execute('reset-demo')
    except STACK.StackError as error:
        require('No data deleted' in str(error), 'Expected explicit unavailable application reset after target validation.')
    else:
        raise STACK.StackError('Unimplemented application reset unexpectedly succeeded.')
    print('PASS guarded reset target validation; unavailable application reset deleted no data')
    print('Infrastructure verification passed. Application identity is checked separately by make test-browser; workspace/financial readiness remains task-gated.')


if __name__ == '__main__':
    try:
        main()
    except STACK.StackError as error:
        print('FAIL '+str(error), file=sys.stderr)
        raise SystemExit(1)
    except Exception:
        # Responses, redirects, subprocess diagnostics or tokens must not leak.
        print('FAIL infrastructure verification; inspect service health and the failed stage. Sensitive diagnostics suppressed.', file=sys.stderr)
        raise SystemExit(1)
