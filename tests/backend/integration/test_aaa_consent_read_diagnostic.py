"""Temporary fail-closed comparison on an owned synthetic fixture, not a gate waiver."""
import json
import time
from datetime import date

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import finance
from fincopilot_api.synthetic.contracts import DatasetConfig
from fincopilot_api.workspace_authorization import resolve_scope
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import ledger as ledger
from test_synthetic_demo import activations as activations

pytestmark = pytest.mark.integration


async def test_temporary_closed_jit_diagnostic(ledger, activations):
    factory, actor, *_ = ledger
    receipt = await activations.create(actor, DatasetConfig('salaried', 24, 314159, date(2026, 12, 4)))
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, 'unified', list(receipt.workspace_ids))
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
        # Deliberately cannot turn a reproduced production-path failure into green.
        pytest.fail('CLOSED_DIAGNOSTIC ' + json.dumps(result, sort_keys=True), pytrace=False)
