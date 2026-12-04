#!/usr/bin/env python3
"""Generate a worker-only login on an explicitly authorized owned dev database.

Does not start services, enroll a tenant/service principal or grant source scopes.
Existing roles/configuration are never silently adopted or rotated.
"""
import importlib.util
import os
from pathlib import Path
import secrets

SPEC = importlib.util.spec_from_file_location('dev_stack', Path(__file__).with_name('dev-stack.py'))
STACK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STACK)


def main():
    values = STACK.load_env()
    STACK.check_ownership(values)
    STACK.verify_database_target(values)
    target = STACK.ROOT/'.env.worker'
    if target.exists() or target.is_symlink():
        raise STACK.StackError('Worker configuration exists; verify it instead of rotating credentials.')
    password = secrets.token_hex(32)
    sql = """\n\\set ON_ERROR_STOP on
    SELECT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker') AS present \\gset
    \\if :present
      \\quit 2
    \\endif
    BEGIN;
    SELECT 1 / CASE WHEN to_regprocedure('worker.run_demo(uuid,uuid,uuid,uuid,integer,uuid)') IS NOT NULL THEN 1 ELSE 0 END;
    CREATE ROLE fincopilot_worker LOGIN PASSWORD '""" + password + "';\n"
    sql += (STACK.ROOT/'infrastructure/compose/worker-role.sql').read_text() + '\nCOMMIT;\n'
    # Password travels on stdin, never argv, and is redacted from any failure.
    try:
        STACK.compose('exec', '-T', 'postgres', 'psql', '-U', 'fincopilot_admin',
                      '-d', 'fincopilot_demo', '-Xq', values=values, stdin=sql)
        descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, 'w') as stream:
            stream.write('FINCOPILOT_WORKER_DATABASE_URL=postgresql+psycopg://fincopilot_worker:'+
                         password+'@postgres:5432/fincopilot_demo\n')
            stream.write('FINCOPILOT_WORKER_BROKER_URL=amqp://fincopilot:'+values['RABBITMQ_PASSWORD']+
                         '@rabbitmq:5672/fincopilot_demo\n')
            stream.write('FINCOPILOT_WORKER_INSTANCE_ID='+values['FINCOPILOT_INSTANCE_ID']+'\n')
            stream.write('# Add FINCOPILOT_WORKER_PRINCIPAL_ID after reviewed explicit enrollment.\n')
    except Exception:
        raise STACK.StackError('Worker setup failed; inspect owned role/config state before retry; values suppressed.') from None
    print('Created worker-only configuration; explicit service principal/source scope enrollment still required.')


if __name__ == '__main__':
    try:
        main()
    except STACK.StackError as error:
        raise SystemExit(str(error)) from None
