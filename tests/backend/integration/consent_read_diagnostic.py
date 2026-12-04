"""Temporary fail-closed probe at the exact failing test checkpoint."""
import json
import time

import pytest
from fincopilot_api import finance
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError


async def diagnose(context, scope):
    sql = finance.TRANSACTION_SELECT + ('WHERE t.tenant_id=:tenant AND '
        't.source_workspace_id=ANY(CAST(:ids AS uuid[])) ORDER BY t.id LIMIT :limit OFFSET :offset')
    params = {'tenant': context.scope.tenant_id, 'ids': list(scope.workspace_ids), 'limit': 100, 'offset': 0}
    plan = (await context.session.execute(text('EXPLAIN (FORMAT JSON) ' + sql), params)).scalar_one()[0]
    result = {'estimated_cost': int(plan['Plan']['Total Cost']),
        'jit_functions': int(plan.get('JIT', {}).get('Functions', 0)),
        'jit_on': (await context.session.execute(text('SHOW jit'))).scalar_one() == 'on',
        'statement_timeout': (await context.session.execute(text('SHOW statement_timeout'))).scalar_one()}
    for name, disable in (('baseline', False), ('jit_off', True)):
        start = time.perf_counter()
        try:
            async with context.session.begin_nested():
                if disable:
                    await context.session.execute(text('SET LOCAL jit=off'))
                rows = await finance.list_transactions(context, scope, limit=100, offset=0)
                result[name + '_rows'] = len(rows)
                result[name + '_state'] = 'passed'
        except DBAPIError as error:
            result[name + '_state'] = getattr(error.orig, 'sqlstate', 'unknown')
        result[name + '_ms'] = int((time.perf_counter() - start) * 1000)
    start = time.perf_counter()
    try:
        async with context.session.begin_nested():
            query = ('WITH page AS MATERIALIZED (SELECT t.* FROM app.transactions t '
                'WHERE t.tenant_id=:tenant AND t.source_workspace_id=ANY(CAST(:ids AS uuid[])) '
                'ORDER BY t.id LIMIT :limit OFFSET :offset) '
                'SELECT t.*,v.source_amount_minor,v.source_sign,v.transaction_date,v.status,v.merchant_name,v.provider_category '
                'FROM page t JOIN LATERAL (SELECT v.source_amount_minor,v.source_sign,v.transaction_date,v.status,v.merchant_name,v.provider_category '
                'FROM app.transaction_versions v WHERE v.tenant_id=t.tenant_id AND v.transaction_id=t.id '
                'AND v.revision=t.source_revision AND v.source_workspace_id=t.source_workspace_id OFFSET 0) v ON true ORDER BY t.id')
            rows = (await context.session.execute(text(query), params)).mappings().all()
            result['bounded_rows'] = len(rows)
            result['bounded_state'] = 'passed'
    except DBAPIError as error:
        result['bounded_state'] = getattr(error.orig, 'sqlstate', 'unknown')
    result['bounded_ms'] = int((time.perf_counter() - start) * 1000)
    pytest.fail('CLOSED_DIAGNOSTIC ' + json.dumps(result, sort_keys=True), pytrace=False)
