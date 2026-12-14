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
from sqlalchemy.exc import DBAPIError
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
LOOKUP_INDEX = "transaction_account_external_lookup"
GOLDEN_RECORDS = 10000
PAGE_SIZE = 50
PAGE_COUNT = GOLDEN_RECORDS // PAGE_SIZE
FINGERPRINT_PAGE_SIZE = 50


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
            locations = (
                [
                    {"function": name, "line": int(line)}
                    for name, line in re.findall(
                        r"PL/pgSQL function ((?:app\.|worker\.)?[a-z_][a-z_0-9]{0,62})"
                        r"\([^\r\n)]{0,1024}\) line ([1-9][0-9]{0,5})\b",
                        context,
                    )
                ]
                if isinstance(context, str)
                else []
            )
            constraint = getattr(diagnostic, "constraint_name", None)
            if not isinstance(constraint, str) or not re.fullmatch(
                r"[a-z_][a-z_0-9]{0,62}", constraint
            ):
                constraint = None
            chain.append(
                {
                    "sqlstate": code,
                    "functions": functions,
                    "locations": locations,
                    "constraint": constraint,
                }
            )
        error = error.__cause__ or error.__context__
    return chain


def lookup_structure(migration_engine):
    with migration_engine.connect() as database:
        row = database.execute(
            text(
                "SELECT i.indnkeyatts,i.indisunique,i.indisvalid,i.indexprs IS NULL,i.indpred IS NULL,"
                "array_agg(a.attname ORDER BY k.ordinality) FROM pg_index i "
                "JOIN pg_class ix ON ix.oid=i.indexrelid JOIN pg_namespace n ON n.oid=ix.relnamespace "
                "CROSS JOIN LATERAL unnest(i.indkey) WITH ORDINALITY k(attnum,ordinality) "
                "JOIN pg_attribute a ON a.attrelid=i.indrelid AND a.attnum=k.attnum "
                "WHERE n.nspname='app' AND ix.relname=:index "
                "GROUP BY i.indnkeyatts,i.indisunique,i.indisvalid,(i.indexprs IS NULL),(i.indpred IS NULL)"
            ),
            {"index": LOOKUP_INDEX},
        ).one()
    assert tuple(row[:5]) == (3, False, True, True, True)
    assert row[5] == ["tenant_id", "account_id", "external_id", "id", "source_revision"]


def lookup_plan(migration_engine, ledger, records):
    """Fixed synthetic absent-key lookup; print no expression, literal or UUID."""
    with migration_engine.connect() as database:
        account = database.scalar(
            text(
                "SELECT id FROM app.accounts WHERE tenant_id=:tenant "
                "AND source_workspace_id=:workspace ORDER BY id LIMIT 1"
            ),
            {"tenant": ledger[3].tenant_id, "workspace": ledger[3].id},
        )
        plan = database.scalar(
            text(
                "EXPLAIN (ANALYZE,FORMAT JSON) SELECT id,source_revision FROM app.transactions "
                "WHERE tenant_id=:tenant AND account_id=:account AND external_id=:external"
            ),
            {
                "tenant": ledger[3].tenant_id,
                "account": account,
                "external": "synthetic-golden-absent-lookup-probe",
            },
        )[0]
    assert account is not None
    nodes = []
    pending = [plan["Plan"]]
    while pending:
        node = pending.pop()
        kind, index = node["Node Type"], node.get("Index Name")
        nodes.append((kind, index))
        pending.extend(node.get("Plans", []))
    assert any(
        kind in {"Index Scan", "Index Only Scan", "Bitmap Index Scan"} and index == LOOKUP_INDEX
        for kind, index in nodes
    )
    # Output is a closed structural record, never the raw EXPLAIN JSON.
    print(
        json.dumps(
            {
                "probe": "canonical_account_external_lookup",
                "records": records,
                "index": LOOKUP_INDEX,
                "node": next(
                    kind
                    for kind, index in nodes
                    if index == LOOKUP_INDEX
                    and kind in {"Index Scan", "Index Only Scan", "Bitmap Index Scan"}
                ),
                "rows": plan["Plan"]["Actual Rows"],
                "execution_ms": plan["Execution Time"],
            }
        )
    )


async def fingerprint_execute(context, stage, page, statement, parameters):
    try:
        return await context.session.execute(text(statement), parameters)
    except DBAPIError as error:
        raise AssertionError(
            f"golden fingerprint failed: stage={stage} page={page} db={closed_failure(error)!r}"
        ) from None


async def financial_fingerprint(ledger, migration_engine):
    rows = []
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        # Keep each restricted statement bounded; every row remains authorized
        # and included in the exact independent fingerprint, totals and ID audit.
        # One transaction holds current tenant/source roots through all pages.
        after = None
        for page_number in range(
            (GOLDEN_RECORDS + FINGERPRINT_PAGE_SIZE - 1) // FINGERPRINT_PAGE_SIZE + 1
        ):
            page = (
                await fingerprint_execute(
                    context,
                    "headers",
                    page_number,
                    "SELECT t.id::text,t.external_id,t.source_revision FROM app.transactions t "
                    "WHERE t.tenant_id=:tenant AND t.source_workspace_id=:workspace "
                    + ("AND t.id>CAST(:after AS uuid) " if after else "")
                    + "AND app.reconciliation_current(t.tenant_id,t.id,'transaction') "
                    "ORDER BY t.id LIMIT :page_size",
                    {
                        "tenant": context.scope.tenant_id,
                        "workspace": ledger[3].id,
                        "after": after,
                        "page_size": FINGERPRINT_PAGE_SIZE,
                    },
                )
            ).all()
            if not page:
                break
            assert len(page) <= FINGERPRINT_PAGE_SIZE
            assert after is None or all(row[0] > after for row in page)
            pairs = {(row[0], row[2]) for row in page}
            assert len(pairs) == len(page)
            versions = (
                await fingerprint_execute(
                    context,
                    "versions",
                    page_number,
                    "SELECT v.transaction_id::text,v.revision,v.amount_minor,v.currency,v.currency_exponent,v.status "
                    "FROM app.transaction_versions v JOIN "
                    "unnest(CAST(:ids AS uuid[]),CAST(:revisions AS integer[])) "
                    "AS requested(transaction_id,revision) "
                    "ON (v.transaction_id,v.revision)=(requested.transaction_id,requested.revision) "
                    "WHERE v.tenant_id=:tenant AND v.source_workspace_id=:workspace "
                    "AND v.transaction_id=ANY(CAST(:ids AS uuid[])) "
                    "ORDER BY v.transaction_id,v.revision",
                    {
                        "tenant": context.scope.tenant_id,
                        "workspace": ledger[3].id,
                        "ids": [row[0] for row in page],
                        "revisions": [row[2] for row in page],
                    },
                )
            ).all()
            version_map = {(row[0], row[1]): row for row in versions}
            assert len(versions) == len(version_map) == len(page)
            assert set(version_map) == pairs
            rows.extend(
                (header[0], header[1], header[2], *version_map[(header[0], header[2])][2:])
                for header in page
            )
            after = page[-1][0]
        else:
            pytest.fail("Golden current-view pagination exceeded exact10000 bound")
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
    lookup_structure(migration_engine)
    source = await scenario_source(1, records=GOLDEN_RECORDS)
    original = None
    for replay in range(2):
        hint = await start(ledger, mock_binding)
        for page in range(PAGE_COUNT):
            try:
                result = await execute_page(
                    mock_binding[1], hint, mock_binding[2], source.readers(limit=PAGE_SIZE)
                )
            except Exception as error:
                raise AssertionError(
                    f"golden page failed: replay={replay} page={page} db={closed_failure(error)!r}"
                ) from None
            assert result == ("complete" if page == PAGE_COUNT - 1 else "more")
            if replay == 0 and (page + 1) * PAGE_SIZE == 6000:
                lookup_plan(migration_engine, ledger, records=6000)
        assert (
            await execute_page(
                mock_binding[1], hint, mock_binding[2], source.readers(limit=PAGE_SIZE)
            )
            == "idle"
        )
        view = await state(ledger, hint)
        assert view["pages"] == PAGE_COUNT and view["accepted"] == GOLDEN_RECORDS
        assert view["created"] == (0 if replay else 10000)
        assert view["issues"] == 0 and view["available_pages_exhausted"]
        # Complete mock inputs do not prove complete real-bank history/freshness.
        assert view["history_coverage"] == "unknown" and view["total"] is view["percentage"] is None
        current = await financial_fingerprint(ledger, migration_engine)
        if original is None:
            original = current
        else:
            assert current == original
