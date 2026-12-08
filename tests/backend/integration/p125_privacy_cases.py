"""Repeated real erasure and the accepted fail-closed replay limitation.

The authority rollback below is an explicit disposable SQL fault simulation,
not a real backup restore. The root-owned genuine dump/restore remains separate.
"""

import asyncio
import json
import os

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import finance, privacy
from fincopilot_api.privacy_lifecycle import authority_ready, replay_authority
from fincopilot_api.privacy_storage import load_control
from fincopilot_api.worker.privacy import execute_hint
from fincopilot_api.worker.store import TransientFailure
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.models import AccountInput
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import facts, imported
from test_finance import ledger as ledger
from test_privacy_lifecycle import action_for, claim, finish, request_job
from test_privacy_lifecycle import lifecycle_http as lifecycle_http
from test_privacy_lifecycle import lifecycle_worker as lifecycle_worker

pytestmark = pytest.mark.integration


async def test_two_live_erasures_then_old_authority_replay_stays_quarantined(
    ledger, lifecycle_http, lifecycle_worker, lifecycle_control, migration_engine
):
    assert os.environ.get("FINCOPILOT_P125_PROFILE") == "privacy", (
        "Exact isolated P1-25 privacy profile required"
    )
    client, _, _, settings, app = lifecycle_http
    await imported(ledger)
    tenant, workspace = ledger[3].tenant_id, ledger[3].id
    with migration_engine.connect() as db:
        before = db.execute(text("SELECT seq,mac FROM app.privacy_authority")).one()
    last_hint = None
    for cycle in range(2):
        if cycle:
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                await privacy.grant(context, workspace, "financial_data", privacy.POLICY_VERSION)
                scope = await resolve_scope(context, "workspace", [workspace])
                connection = await finance.create_connection(
                    context,
                    scope,
                    workspace,
                    "p125-regrant",
                    namespace_id=ledger[0].kw["info"]["namespace_id"],
                )
                account = await finance.create_account(
                    context,
                    scope,
                    workspace,
                    connection.id,
                    AccountInput("cash", "Synthetic repeated erasure", "USD", 2),
                )
                await finance.import_transaction(
                    context, scope, account.id, "p125-new-source", facts(-54321), 0
                )
        _, job, _ = await request_job(lifecycle_http, ledger, action_for(ledger, "delete"))
        last_hint = await claim(ledger, job["id"])
        assert await finish(lifecycle_worker, lifecycle_control, last_hint) == "waiting_backup"
        with migration_engine.connect() as db:
            assert (
                db.scalar(
                    text(
                        "SELECT count(*) FROM app.transactions WHERE tenant_id=:tenant AND source_workspace_id=:workspace"
                    ),
                    {"tenant": tenant, "workspace": workspace},
                )
                == 0
            )
            assert (
                db.scalar(
                    text("SELECT count(*) FROM app.workspaces WHERE id=:id"), {"id": ledger[6].id}
                )
                == 1
            )
    assert last_hint is not None
    # Snapshot only private authority/job metadata for restoring the injected
    # fixture fault afterwards. There are no bank rows or secret keys here.
    with migration_engine.connect() as db:
        live = db.execute(text("SELECT seq,mac FROM app.privacy_authority")).one()
        jobs = db.scalars(
            text("SELECT to_jsonb(j) FROM app.privacy_jobs j WHERE tenant_id=:tenant"),
            {"tenant": tenant},
        ).all()
        intents = db.scalars(
            text(
                "SELECT to_jsonb(i) FROM app.privacy_intents i WHERE tenant_id=:tenant AND seq>:seq ORDER BY seq"
            ),
            {"tenant": tenant, "seq": before.seq},
        ).all()
        fences = db.scalars(
            text("SELECT to_jsonb(f) FROM app.privacy_fences f WHERE tenant_id=:tenant"),
            {"tenant": tenant},
        ).all()
    assert live.seq == before.seq + 2 and len(intents) == 2
    try:
        with migration_engine.begin() as db:
            db.execute(
                text("DELETE FROM app.privacy_fences WHERE tenant_id=:tenant"), {"tenant": tenant}
            )
            db.execute(
                text("DELETE FROM app.privacy_jobs WHERE tenant_id=:tenant"), {"tenant": tenant}
            )
            db.execute(text("DELETE FROM app.privacy_intents WHERE seq>:seq"), {"seq": before.seq})
            db.execute(
                text("UPDATE app.privacy_authority SET seq=:seq,mac=:mac"),
                {"seq": before.seq, "mac": before.mac},
            )
        assert not await authority_ready(settings, app.state.sessions)
        with pytest.raises(DBAPIError) as conflict:
            await asyncio.to_thread(
                replay_authority, migration_engine, load_control(lifecycle_control)
            )
        assert conflict.value.orig.sqlstate == "40001"
        # Passing this security negative does NOT claim successful repeated
        # recovery. The existing fence refuses a second replayed deletion while
        # the first restored job has not completed. Recovery remains unresolved.
        assert not await authority_ready(settings, app.state.sessions)
        assert (await client.get("/api/v1/accounts")).status_code == 503
        assert (await client.get("/api/v1/meta")).status_code == 200
        with pytest.raises(TransientFailure, match="^privacy_authority_unavailable$"):
            await asyncio.to_thread(execute_hint, lifecycle_worker, lifecycle_control, last_hint)
        with migration_engine.connect() as db:
            assert db.scalar(text("SELECT seq FROM app.privacy_authority")) == before.seq
    finally:
        # Test-only reversal of fault injection to the already-verified live
        # completed state. This is not a runtime recovery API or supported fix.
        with migration_engine.begin() as db:
            db.execute(
                text("DELETE FROM app.privacy_fences WHERE tenant_id=:tenant"), {"tenant": tenant}
            )
            db.execute(
                text("DELETE FROM app.privacy_jobs WHERE tenant_id=:tenant"), {"tenant": tenant}
            )
            db.execute(text("DELETE FROM app.privacy_intents WHERE seq>:seq"), {"seq": before.seq})
            for table, values in (
                ("privacy_intents", intents),
                ("privacy_jobs", jobs),
                ("privacy_fences", fences),
            ):
                for value in values:
                    db.execute(
                        text(
                            f"INSERT INTO app.{table} SELECT * FROM jsonb_populate_record(NULL::app.{table},CAST(:value AS jsonb))"
                        ),
                        {"value": json.dumps(value)},
                    )
            db.execute(
                text("UPDATE app.privacy_authority SET seq=:seq,mac=:mac"),
                {"seq": live.seq, "mac": live.mac},
            )
    assert await authority_ready(settings, app.state.sessions)
