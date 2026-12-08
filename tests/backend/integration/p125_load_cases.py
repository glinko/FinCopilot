"""Explicit mandatory P1-25 load profiles, never default or silently skipped.

Root's nonce-owned harness selects exact cases on a fresh synthetic database.
All setup/operation timings are separate. No external provider or paid request.
"""

import asyncio
import hashlib
import json
import os
import time
from pathlib import Path

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import finance
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.models import AccountInput
from p125_load_support import (
    TARGETS,
    Measurement,
    capacity_record,
    emit,
    footprint,
    readers,
    reference_total,
    seed_canonical,
)
from sqlalchemy import text
from test_finance import ledger as ledger
from test_initial_sync import execute_page, start
from test_mock_scenarios import mock_binding as mock_binding
from test_mock_scenarios import recon_source as recon_source
from test_mock_scenarios import sandbox as sandbox
from test_mock_scenarios import service as service
from test_mock_scenarios import source as source
from test_mock_scenarios import sync_source as sync_source

pytestmark = pytest.mark.integration


def selected(name):
    assert os.environ.get("FINCOPILOT_P125_PROFILE") == name, (
        "Exact isolated P1-25 profile required"
    )


async def eur_account(ledger):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "workspace", [ledger[3].id])
        return await finance.create_account(
            context,
            scope,
            ledger[3].id,
            ledger[7].id,
            AccountInput(
                "p125-eur", "Synthetic load EUR", "EUR", 2, "checking", "individual", "personal"
            ),
        )


async def exact_aggregate(ledger):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        rows = (
            await context.session.execute(
                text("""SELECT v.currency,v.currency_exponent,count(*),sum(v.amount_minor::numeric)::text
          FROM app.transactions t JOIN app.transaction_versions v ON v.tenant_id=t.tenant_id AND v.transaction_id=t.id AND v.revision=t.source_revision
          WHERE t.source_workspace_id=:workspace AND v.status='posted' AND app.reconciliation_current(t.tenant_id,t.id,'transaction')
          GROUP BY v.currency,v.currency_exponent ORDER BY v.currency"""),
                {"workspace": ledger[3].id},
            )
        ).all()
    return [(row[0], row[1], row[2], int(row[3])) for row in rows]


async def test_capacity_ten_thousand_before_million(ledger, migration_engine):
    selected("capacity")
    eur = await eur_account(ledger)
    before = footprint(migration_engine)
    started = time.perf_counter()
    await asyncio.to_thread(
        seed_canonical,
        migration_engine,
        ledger[3].tenant_id,
        ledger[3].id,
        ledger[8].id,
        eur.id,
        10000,
    )
    after = footprint(migration_engine)
    report = capacity_record(migration_engine, before, after, time.perf_counter() - started)
    assert await exact_aggregate(ledger) == [
        ("EUR", 2, 5000, reference_total(10000, 1)),
        ("USD", 2, 5000, reference_total(10000, 0)),
    ]
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.event_outbox WHERE tenant_id=:tenant AND event_type='transaction.created'"
                ),
                {"tenant": ledger[3].tenant_id},
            )
            == 10000
        )
    # The controlled runner's /tmp is ephemeral. Root copies this technical-only
    # receipt before destroying the owned profile; never a financial DB backup.
    path = Path("/tmp/p125-capacity.json")
    descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "w") as stream:
        json.dump(report, stream, sort_keys=True)
    emit(report)


async def test_profile_twenty_five_thousand_actual_writer_replay(
    mock_binding, ledger, migration_engine
):
    selected("profile")
    count = TARGETS["profile"]
    factory = readers(count, mock_binding[0])
    first = None
    for replay in range(2):
        measurement = Measurement("profile", count)
        hint = await start(ledger, mock_binding)
        for page in range(count // 50):
            started = time.perf_counter()
            result = await execute_page(mock_binding[1], hint, mock_binding[2], factory)
            measurement.add(time.perf_counter() - started)
            assert result == ("complete" if page == count // 50 - 1 else "more")
        assert await execute_page(mock_binding[1], hint, mock_binding[2], factory) == "idle"
        assert await exact_aggregate(ledger) == [("USD", 2, count, reference_total(count))]
        with migration_engine.connect() as db:
            rows = db.execute(
                text("""SELECT t.id::text,t.external_id,t.source_revision,v.amount_minor FROM app.transactions t
             JOIN app.transaction_versions v ON v.tenant_id=t.tenant_id AND v.transaction_id=t.id AND v.revision=t.source_revision
             WHERE t.tenant_id=:tenant AND t.source_workspace_id=:workspace ORDER BY t.id"""),
                {"tenant": ledger[3].tenant_id, "workspace": ledger[3].id},
            ).all()
            assert len(rows) == len({row[0] for row in rows}) == count
            assert {row[1] for row in rows} == {"p125-" + str(index) for index in range(count)}
            assert {row[2] for row in rows} == {1}
            assert (
                db.scalar(
                    text(
                        "SELECT count(*) FROM app.transaction_versions WHERE tenant_id=:tenant AND source_workspace_id=:workspace"
                    ),
                    {"tenant": ledger[3].tenant_id, "workspace": ledger[3].id},
                )
                == count
            )
            assert (
                db.scalar(
                    text(
                        "SELECT count(*) FROM app.event_outbox WHERE tenant_id=:tenant AND event_type='transaction.created'"
                    ),
                    {"tenant": ledger[3].tenant_id},
                )
                == count
            )
        current = hashlib.sha256(
            json.dumps([list(row) for row in rows], separators=(",", ":")).encode()
        ).hexdigest()
        if first is None:
            first = current
        else:
            assert current == first
        emit(
            measurement.record(
                replay=replay,
                bank_page_size=50,
                preserved_identities=True,
                history_coverage="unknown",
                footprint=footprint(migration_engine)["relations"],
            )
        )
