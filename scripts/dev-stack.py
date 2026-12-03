#!/usr/bin/env python3
"""Local synthetic development stack; fixed target, no secret values printed."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import socket
import stat
import subprocess
import sys
import hashlib
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PROJECT = 'fincopilot-dev'
SERVICES = {'postgres', 'redis', 'rabbitmq', 'keycloak', 'oidc-gateway', 'api', 'web', 'migrate'}
TOOL_SERVICES = {'migrate'}
VOLUMES = {PROJECT+'_'+name for name in ('postgres-data', 'redis-data', 'rabbitmq-data')}
PASSWORDS = (
    'POSTGRES_ADMIN_PASSWORD', 'FINCOPILOT_APP_PASSWORD',
    'FINCOPILOT_MIGRATOR_PASSWORD', 'KEYCLOAK_DB_PASSWORD', 'REDIS_PASSWORD',
    'RABBITMQ_PASSWORD', 'KEYCLOAK_ADMIN_PASSWORD', 'FINCOPILOT_DEMO_PASSWORD',
    'OIDC_CLIENT_SECRET', 'SESSION_ENCRYPTION_KEY',
)
IDENTITY_SECRETS = {'OIDC_CLIENT_SECRET', 'SESSION_ENCRYPTION_KEY'}
KEYS = {'APP_ENV', 'DATA_MODE', 'FINCOPILOT_INSTANCE_ID', 'FINCOPILOT_HOSTNAME', *PASSWORDS}


class StackError(Exception):
    pass


def validate_values(values, hostname=None):
    if set(values) != KEYS:
        raise StackError('Environment keys are missing/unknown; use make bootstrap and .env.example.')
    if values['APP_ENV'] != 'development' or values['DATA_MODE'] != 'synthetic':
        raise StackError('Refused: only APP_ENV=development and DATA_MODE=synthetic are supported.')
    if values['FINCOPILOT_HOSTNAME'] != (hostname or socket.gethostname()):
        raise StackError('Refused: .env belongs to a different host.')
    if not re.fullmatch(r'[a-f0-9]{32}', values['FINCOPILOT_INSTANCE_ID']):
        raise StackError('Invalid local instance identifier.')
    if any(not re.fullmatch(r'[a-f0-9]{64}', values[key]) for key in PASSWORDS):
        raise StackError('Missing/invalid generated local password; values suppressed.')
    if len({values[key] for key in PASSWORDS}) != len(PASSWORDS):
        raise StackError('Passwords must be independently generated.')


def read_env(root=ROOT):
    path = root/'.env'
    try:
        details = path.lstat()
    except FileNotFoundError:
        raise StackError('No private .env; run make bootstrap first.') from None
    if not stat.S_ISREG(details.st_mode) or details.st_uid != os.getuid():
        raise StackError('Refused: .env must be an operator-owned regular file, never a symlink.')
    if stat.S_IMODE(details.st_mode) != 0o600 or details.st_size > 8192:
        raise StackError('Refused: .env must have mode0600 and bounded size.')
    values = {}
    for line in path.read_text().splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        key, separator, value = line.partition('=')
        if not separator or key in values:
            raise StackError('Malformed/duplicate environment key; values suppressed.')
        values[key] = value
    return values


def load_env(root=ROOT):
    values = read_env(root)
    validate_values(values)
    return values


def configure_identity():
    """Extend only the previously valid owned environment; preserve old values."""
    path = ROOT/'.env'
    original = path.read_bytes() if path.exists() and not path.is_symlink() else b''
    values = read_env()
    if set(values) == KEYS:
        validate_values(values)
        print('Identity environment already configured; secrets not rotated.')
        return
    if set(values) != KEYS-IDENTITY_SECRETS:
        raise StackError('Refused: unexpected legacy environment shape.')
    candidate = {**values, **{key: secrets.token_hex(32) for key in IDENTITY_SECRETS}}
    validate_values(candidate)
    check_ownership(candidate)
    ids = docker('ps', '-q', '--filter', 'label=com.docker.compose.project='+PROJECT,
                 '--filter', 'label=com.docker.compose.service=postgres', values=candidate).split()
    if len(ids) != 1:
        raise StackError('Refused: owned development database must be running for identity configuration.')
    guard = docker('exec', ids[0], 'psql', '-U', 'fincopilot_admin', '-d', 'fincopilot_demo',
                   '-XAtqc', 'SELECT environment,data_mode,project,instance_id FROM infra.environment_guard;', values=candidate).strip()
    if guard != 'development|synthetic|'+PROJECT+'|'+values['FINCOPILOT_INSTANCE_ID']:
        raise StackError('Refused: legacy database target guard mismatch.')
    descriptor, temporary = tempfile.mkstemp(prefix='.env.p005-', dir=ROOT)
    try:
        os.chmod(temporary, 0o600)
        with os.fdopen(descriptor, 'w') as stream:
            stream.write('# Local synthetic development only; never commit or print.\n')
            stream.write(''.join(key+'='+value+'\n' for key, value in candidate.items()))
            stream.flush()
            os.fsync(stream.fileno())
        if hashlib.sha256(path.read_bytes()).digest() != hashlib.sha256(original).digest():
            raise StackError('Refused: concurrent private environment edit.')
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    print('Added independent identity/session secrets atomically; existing credentials/instance preserved.')


def redact(text, values):
    for key in PASSWORDS:
        if values.get(key):
            text = text.replace(values[key], '[REDACTED]')
    return text


def run(args, values=None, stdin=None, timeout=60):
    # Never inherit DOCKER_HOST/CONTEXT, COMPOSE_FILE/PROFILES or dotenv overrides.
    clean = {key: os.environ[key] for key in ('HOME', 'PATH', 'TERM') if key in os.environ}
    try:
        result = subprocess.run(args, input=stdin, capture_output=True, text=True,
                                timeout=timeout, env=clean, cwd=ROOT)
    except (OSError, subprocess.TimeoutExpired):
        raise StackError('Local command unavailable or timed out; inspect the documented prerequisites.') from None
    if result.returncode:
        # Compose configuration can contain secrets. All exceptions are sanitized.
        detail = redact(result.stderr[-3000:], values or {})
        raise StackError(f'Local command failed (exit{result.returncode}): {detail}')
    return result.stdout


def docker(*args, values=None, stdin=None, timeout=60):
    return run(['sudo', '-n', 'docker', '--host', 'unix:///var/run/docker.sock', *args],
               values, stdin, timeout)


def compose(*args, values=None, stdin=None, timeout=60):
    return docker('compose', '--project-name', PROJECT, '--project-directory', str(ROOT),
                  '--env-file', str(ROOT/'.env'), '-f', str(ROOT/'compose.yaml'), *args,
                  values=values, stdin=stdin, timeout=timeout)


def check_ownership(values):
    """Refuse reused names or foreign instances before any container mutation."""
    names = set(docker('volume', 'ls', '--format', '{{.Name}}', values=values).splitlines())
    for name in sorted(names & VOLUMES):
        volume = json.loads(docker('volume', 'inspect', name, values=values))[0]
        labels = volume.get('Labels') or {}
        expected = {'com.docker.compose.project': PROJECT,
                    'cv.fincopilot.instance': values['FINCOPILOT_INSTANCE_ID'],
                    'cv.fincopilot.data-mode': 'synthetic'}
        if any(labels.get(key) != value for key, value in expected.items()):
            raise StackError('Refused: named volume ownership/synthetic scope mismatch.')
    network_names = set(docker('network', 'ls', '--format', '{{.Name}}', values=values).splitlines())
    for suffix in ('private', 'loopback'):
        name = PROJECT+'_'+suffix
        if name in network_names:
            network = json.loads(docker('network', 'inspect', name, values=values))[0]
            labels = network.get('Labels') or {}
            if (labels.get('com.docker.compose.project') != PROJECT or
                    labels.get('cv.fincopilot.instance') != values['FINCOPILOT_INSTANCE_ID'] or
                    network['Internal'] != (suffix == 'private')):
                raise StackError('Refused: existing network ownership/isolation mismatch.')
    ids = docker('ps', '-aq', '--filter', 'label=com.docker.compose.project='+PROJECT,
                 values=values).split()
    if ids:
        for item in json.loads(docker('inspect', *ids, values=values)):
            labels = item['Config'].get('Labels') or {}
            if (labels.get('cv.fincopilot.instance') != values['FINCOPILOT_INSTANCE_ID'] or
                    labels.get('cv.fincopilot.environment') != 'development' or
                    labels.get('cv.fincopilot.data-mode') != 'synthetic' or
                    labels.get('com.docker.compose.service') not in SERVICES):
                raise StackError('Refused: foreign/unknown container in fixed development project.')


def sql(values, query, role='admin'):
    choices = {
        'admin': ('POSTGRES_PASSWORD', 'fincopilot_admin'),
        'app': ('FINCOPILOT_APP_PASSWORD', 'fincopilot_app'),
        'migrator': ('FINCOPILOT_MIGRATOR_PASSWORD', 'fincopilot_migrator'),
    }
    password_key, user = choices[role]
    command = f'PGPASSWORD="${password_key}" exec psql -h 127.0.0.1 -U {user} -d fincopilot_demo -X -v ON_ERROR_STOP=1 -Atq'
    return compose('exec', '-T', 'postgres', 'sh', '-ec', command,
                   values=values, stdin=query, timeout=30).strip()


def verify_database_target(values):
    guard = sql(values, 'SELECT environment,data_mode,project,instance_id FROM infra.environment_guard;')
    expected = 'development|synthetic|'+PROJECT+'|'+values['FINCOPILOT_INSTANCE_ID']
    if guard != expected:
        raise StackError('Refused: database environment/instance guard mismatch.')


def bootstrap(expected_hostname):
    if socket.gethostname() != expected_hostname:
        raise StackError('Refused: unexpected host; use the explicitly selected development host.')
    if (ROOT/'.env').exists() or (ROOT/'.env').is_symlink():
        values = load_env()
        check_ownership(values)
        compose('config', '--quiet', values=values)
        print('Existing local environment verified; secrets were not rotated.')
        return
    # Lost secrets must never be replaced over an existing database.
    names = set(docker('volume', 'ls', '--format', '{{.Name}}').splitlines())
    ids = docker('ps', '-aq', '--filter', 'label=com.docker.compose.project='+PROJECT).strip()
    if names & VOLUMES or ids:
        raise StackError('Refused: existing stack without .env; recover its original secrets, do not reset.')
    ignored = run(['git', 'check-ignore', '--no-index', '.env']).strip()
    if ignored != '.env':
        raise StackError('Private .env ignore rule is missing.')
    values = {'APP_ENV': 'development', 'DATA_MODE': 'synthetic',
              'FINCOPILOT_HOSTNAME': socket.gethostname(),
              'FINCOPILOT_INSTANCE_ID': secrets.token_hex(16),
              **{key: secrets.token_hex(32) for key in PASSWORDS}}
    validate_values(values)
    descriptor = os.open(ROOT/'.env', os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'w') as stream:
        stream.write('# Local synthetic development only; never commit or print.\n')
        stream.write(''.join(f'{key}={value}\n' for key, value in values.items()))
        stream.flush()
        os.fsync(stream.fileno())
    compose('config', '--quiet', values=values)
    print('Generated operator-only .env (0600). Services not started; run make up.')


def execute(action, expected_hostname='fincopilot-dev'):
    if sys.platform != 'linux' or os.geteuid() == 0:
        raise StackError('Use an unprivileged Linux operator with sudo -n Docker access.')
    if action == 'bootstrap':
        bootstrap(expected_hostname)
        return
    if action == 'configure-identity':
        configure_identity()
        return
    values = load_env()  # Validate environment before making any Docker call.
    if action == 'seed':
        raise StackError(action+' unavailable: application migrations/demo dataset are not implemented (P0-03/07/10).')
    check_ownership(values)
    compose('config', '--quiet', values=values)
    if action == 'config':
        print('Compose configuration and existing resource ownership verified; values suppressed.')
    elif action == 'up':
        compose('pull', '--quiet', '--policy', 'missing', '--ignore-buildable', values=values, timeout=600)
        compose('up', '-d', '--no-build', '--wait', '--wait-timeout', '300', values=values, timeout=360)
        verify_database_target(values)
        print('Dependencies, local gateway, API and web liveness healthy; check API /ready and the synthetic preview. Worker unavailable.')
    elif action == 'build':
        compose('build', 'api', values=values, timeout=1200)
        compose('build', 'web', values=values, timeout=1200)
        print('Built local API and web runtime images sequentially. Worker build remains unavailable.')
    elif action == 'migrate':
        verify_database_target(values)
        output = compose('run', '--rm', '--no-deps', 'migrate', values=values, timeout=120)
        print(redact(output, values), end='')
    elif action == 'down':
        compose('down', '--timeout', '30', values=values, timeout=120)
        print('Development containers stopped/removed; persistent volumes retained.')
    elif action == 'logs':
        print(redact(compose('logs', '--no-color', '--tail', '100', values=values), values), end='')
    elif action == 'status':
        print(compose('ps', '--all', values=values), end='')
    elif action == 'reset-demo':
        if not VOLUMES.issubset(set(docker('volume', 'ls', '--format', '{{.Name}}', values=values).splitlines())):
            raise StackError('Refused: development target volumes are missing.')
        verify_database_target(values)
        raise StackError('reset-demo unavailable: P0-10 must implement scoped application reset. No data deleted.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('bootstrap', 'configure-identity', 'config', 'build', 'up', 'down', 'logs', 'status', 'migrate', 'seed', 'reset-demo'))
    parser.add_argument('--expected-hostname', default='fincopilot-dev', help='Bootstrap host guard only')
    args = parser.parse_args()
    try:
        execute(args.action, args.expected_hostname)
    except (StackError, UnicodeError, ValueError) as exc:
        print(str(exc) if isinstance(exc, StackError) else 'Invalid local configuration; values suppressed.', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
