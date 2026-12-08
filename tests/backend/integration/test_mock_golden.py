"""Exact10000-record synthetic golden on isolated real restricted PostgreSQL.

Run as the explicit backend-golden profile to keep aggregate regression bounds;
there are no skips, optional credentials or production/provider calls here.
"""

import hashlib
import json
import re

import pytest
from financial_fixture import tenant_transaction
from sqlalchemy import text
from test_mock_scenarios import ORACLE, execute_page, start, state
from test_mock_scenarios import ledger as ledger
from test_mock_scenarios import mock_binding as mock_binding
from test_mock_scenarios import recon_source as recon_source
from test_mock_scenarios import sandbox as sandbox
from test_mock_scenarios import scenario_source as scenario_source
from test_mock_scenarios import service as service
from test_mock_scenarios import source as source
from test_mock_scenarios import sync_source as sync_source

pytestmark = pytest.mark.integration


def closed_failure(error):
    """Recover structural SQL diagnostics; never stringify an exception/payload."""
    chain = []
    seen = set()
    while error is not None and id(error) not in seen and len(seen) < 16:
        seen.add(id(error))
        original = getattr(error, "orig", None)
        code = getattr(original, "sqlstate", None)
        if isinstance(code, str) and re.fullmatch(r"[A-Z0-9]{5}", code):
            diagnostic = getattr(original, "diag", None)
            context = getattr(diagnostic, "context", None)
            functions = (
                re.findall(
                    r"PL/pgSQL function ((?:app\.|worker\.)?[a-z_][a-z_0-9]{0,62})\(", context
                )
                if isinstance(context, str)
                else []
            )
            constraint = getattr(diagnostic, "constraint_name", None)
            if not isinstance(constraint, str) or not re.fullmatch(
                r"[a-z_][a-z_0-9]{0,62}", constraint
            ):
                constraint = None
            chain.append({"sqlstate": code, "functions": functions, "constraint": constraint})
        error = error.__cause__ or error.__context__
    return chain


async def financial_fingerprint(ledger, migration_engine):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        rows = (
            await context.session.execute(
                text(
                    "SELECT t.id::text,t.external_id,t.source_revision,v.amount_minor,v.currency,v.currency_exponent,v.status "
                    "FROM app.transactions t JOIN app.transaction_versions v ON v.tenant_id=t.tenant_id "
                    "AND v.transaction_id=t.id AND v.revision=t.source_revision "
                    "WHERE t.source_workspace_id=:workspace AND app.reconciliation_current(t.tenant_id,t.id,'transaction') "
                    "ORDER BY t.id"
                ),
                {"workspace": ledger[3].id},
            )
        ).all()
    expected = ORACLE["golden"]
    assert (
        len(rows)
        == len({row[0] for row in rows})
        == len({row[1] for row in rows})
        == expected["records"]
    )
    assert {row[2] for row in rows} == {1}
    assert {(row[4], row[5], row[6]) for row in rows} == {("USD", 2, "posted")}
    values = [row[3] for row in rows]
    assert sum(v > 0 for v in values) == expected["positive_count"]
    assert sum(v < 0 for v in values) == expected["negative_count"]
    assert sum(v for v in values if v > 0) == int(expected["positive_minor"])
    assert sum(v for v in values if v < 0) == int(expected["negative_minor"])
    assert sum(values) == int(expected["net_minor"])
    with migration_engine.connect() as db:
        p = {"tenant": ledger[3].tenant_id, "workspace": ledger[3].id}
        versions = db.execute(
            text(
                "SELECT count(*) FROM app.transaction_versions WHERE tenant_id=:tenant AND source_workspace_id=:workspace"
            ),
            p,
        ).scalar_one()
        events = db.execute(
            text(
                "SELECT count(*) FROM app.event_outbox WHERE tenant_id=:tenant AND workspace_id=:workspace AND event_version=1 AND event_type='transaction.created'"
            ),
            p,
        ).scalar_one()
        changes = db.execute(
            text(
                "SELECT count(*) FROM app.event_outbox WHERE tenant_id=:tenant AND workspace_id=:workspace AND event_version=1 AND event_type IN ('transaction.updated','transaction.removed')"
            ),
            p,
        ).scalar_one()
    assert versions == events == 10000 and changes == 0
    return hashlib.sha256(
        json.dumps([list(row) for row in rows], separators=(",", ":")).encode()
    ).hexdigest()


async def test_ten_thousand_golden_pages_replay_keeps_ids_versions_events(
    scenario_source, mock_binding, ledger, migration_engine
):
    source = await scenario_source(1, records=10000)
    original = None
    for replay in range(2):
        hint = await start(ledger, mock_binding)
        for page in range(100):
            try:
                result = await execute_page(
                    mock_binding[1], hint, mock_binding[2], source.readers(limit=100)
                )
            except Exception as error:
                raise AssertionError(
                    f"golden page failed: replay={replay} page={page} db={closed_failure(error)!r}"
                ) from None
            assert result == ("complete" if page == 99 else "more")
        assert (
            await execute_page(mock_binding[1], hint, mock_binding[2], source.readers(limit=100))
            == "idle"
        )
        view = await state(ledger, hint)
        assert view["pages"] == 100 and view["accepted"] == 10000
        assert view["created"] == (0 if replay else 10000)
        assert view["issues"] == 0 and view["available_pages_exhausted"]
        # Complete mock inputs do not prove complete real-bank history/freshness.
        assert view["history_coverage"] == "unknown" and view["total"] is view["percentage"] is None
        current = await financial_fingerprint(ledger, migration_engine)
        if original is None:
            original = current
        else:
            assert current == original
