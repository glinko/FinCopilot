#!/usr/bin/env python3
"""Offline synthetic export or authenticated scoped demo commands; no DB credentials."""
import argparse
import json
import os
import re
import stat
import sys
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path
from uuid import UUID

ORIGINS = {'http://localhost:13000', 'https://localhost:13000', 'https://fincopilot.rootnode.cv'}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def session_inputs(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 16384 or not path.name.endswith('.private.json'):
        raise ValueError('Protected local session configuration required')
    if os.name != 'nt' and stat.S_IMODE(path.stat().st_mode) & 0o077:
        raise ValueError('Session file must be private to its owner')
    value = json.loads(path.read_text(encoding='utf-8'))
    return validate_session(value)


def validate_session(value):
    if not isinstance(value, dict) or value.keys() != {'origin', 'session_cookie', 'csrf_token', 'session_generation', 'tenant_id'}:
        raise ValueError('Invalid session configuration')
    if value['origin'] not in ORIGINS or str(UUID(value['tenant_id'])) != value['tenant_id']:
        raise ValueError('Invalid session target')
    for key in ('session_cookie', 'csrf_token', 'session_generation'):
        if not isinstance(value[key], str) or not re.fullmatch(r'[a-f0-9]{64}', value[key]):
            raise ValueError('Invalid current session inputs')
    return value


def post_session(session, action, payload):
    session = validate_session(session)
    if action not in {'activate', 'reset'}:
        raise ValueError('Invalid demo action')
    request = urllib.request.Request(session['origin'] + '/api/v1/demo/' + action,
        method='POST', data=json.dumps(payload).encode(), headers={
            'Content-Type': 'application/json', 'Origin': session['origin'],
            'Cookie': 'fc_session=' + session['session_cookie'], 'X-CSRF-Token': session['csrf_token'],
            'X-Tenant-Id': session['tenant_id'], 'X-Session-Generation': session['session_generation']})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with opener.open(request, timeout=60) as response:
            raw = response.read(65537)
            if len(raw) > 65536:
                raise ValueError('Oversized demo receipt')
            if action == 'reset' and response.status == 204:
                return {'reset': True}
            if action != 'activate' or response.status != 200:
                raise ValueError('Unexpected demo response')
            value = json.loads(raw)
            return {'dataset_id': str(UUID(value['dataset_id'])),
                'account_count': int(value['account_count']), 'transaction_count': int(value['transaction_count'])}
    except urllib.error.HTTPError as error:
        code = error.code
        error.close()
        # Never print response bodies, headers, session inputs or a traceback.
        raise ValueError('Demo request denied or unavailable (HTTP ' + str(code) + ')') from None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['generate', 'activate', 'reset'])
    parser.add_argument('--profile')
    parser.add_argument('--months', type=int)
    parser.add_argument('--seed', type=int)
    parser.add_argument('--reference-date', type=date.fromisoformat)
    parser.add_argument('--income-minor', type=int, default=400000)
    parser.add_argument('--expense-minor', type=int, default=200000)
    parser.add_argument('--session-file', type=Path)
    parser.add_argument('--dataset-id', type=UUID)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--consent-version', choices=['phase0-synthetic-v1'])
    args = parser.parse_args(argv)
    try:
        if args.action == 'reset':
            if args.session_file is None or args.dataset_id is None:
                raise ValueError('Reset requires current session and dataset ID')
            result = post_session(session_inputs(args.session_file), 'reset', {'dataset_id': str(args.dataset_id)})
        else:
            from fincopilot_api.synthetic.contracts import DatasetConfig
            config = DatasetConfig(args.profile, args.months, args.seed, args.reference_date,
                income_minor=args.income_minor, expense_minor=args.expense_minor)
            if args.action == 'generate':
                from fincopilot_api.synthetic.generator import generate
                if args.output is None or args.output.is_symlink() or args.output.exists():
                    raise ValueError('Supply a fresh explicit output path')
                args.output.parent.mkdir(parents=True, exist_ok=True)
                content = generate(config).canonical_bytes()
                with args.output.open('xb') as output:
                    output.write(content)
                result = {'generated': True, 'version': config.version}
            else:
                if args.session_file is None:
                    raise ValueError('Activation requires current protected session')
                if args.consent_version is None:
                    raise ValueError('Activation requires explicit synthetic processing consent version')
                result = post_session(session_inputs(args.session_file), 'activate',
                    {**config.canonical(), 'consent_version': args.consent_version})
        print(json.dumps(result))
        return 0
    except Exception:
        print('Demo command failed; verify config/current session and synthetic target. Private details suppressed.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
