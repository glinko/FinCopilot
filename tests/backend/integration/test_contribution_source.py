"""Private source optimization through unchanged real public Owner entry points."""

from datetime import date
from uuid import UUID

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import economic_contributions, finance
from fincopilot_api.migrations.versions import p221_0047_contribution_source as migration
from fincopilot_api.migrations.versions import p221_0049_analytics_collectors as current_collectors
from fincopilot_api.workspace_authorization import resolve_scope
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_authority import guard as database_guard
from test_analytics_history_proof import trusted_history_source as trusted_history_source
from test_contribution_batches import LEGACY, bank_digest, ingest, params
from test_contribution_batches import recon_source as recon_source
from test_economic_contributions import contribution_ledger as contribution_ledger
from test_economic_relationship_invariants import decision, proposal
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_privacy import clear_financial_consent
from test_reconciliation import apply as reconcile
from test_transfer_matching import account, selection, write

pytestmark = pytest.mark.integration
SIGNATURE = "app.contribution_source(uuid[],uuid[],uuid,text)"
PRIVATE = "SELECT app.contribution_source(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),:transaction,:currency)"


def guard(db, ledger):
    database_guard(db, ledger)
    assert (
        db.scalar(text("SELECT version_num FROM app.alembic_version"))
        # Origin/reset/brand/enrollment DDL preserves the0049 source primitive.
        in {
            "p225_0054",
            "p225_0055",
            "p240_0056",
            "p241_0057",
            "p241_0058",
            "p225_0059",
            "p248_0060",
            "p235_0062",  # Isolated statistics preserve financial contracts.
            "p235_0063",
            "p236_0064",
            "p249_0065",
            "p250_0066",
            "p234_0067",
            "p232_0068",
            "p233_0069",  # Admin metadata leaves financial ACLs intact.
            "p229_0070",  # Quiltt pin metadata preserves financial ACLs.
        }
    )


def install(engine, ledger, definition):
    assert definition in (
        migration.LEGACY_SOURCE_SQL,
        migration.SOURCE_SQL,
        current_collectors.RESTORE_CONTRIBUTION_SOURCE_SQL,
    )
    with engine.begin() as db:
        guard(db, ledger)
        db.execute(text(definition))


def metadata(engine, ledger):
    with engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        guard(db, ledger)
        private = tuple(
            db.execute(
                text(
                    "SELECT p.oid,r.rolname,p.prosecdef,p.proconfig,p.proacl,has_function_privilege('fincopilot_app',p.oid,'EXECUTE'),has_function_privilege('fincopilot_worker',p.oid,'EXECUTE'),EXISTS(SELECT 1 FROM aclexplode(p.proacl) a WHERE a.grantee=0) FROM pg_proc p JOIN pg_roles r ON r.oid=p.proowner WHERE p.oid=CAST(:signature AS regprocedure)"
                ),
                {"signature": SIGNATURE},
            ).one()
        )
        parents = tuple(
            db.execute(
                text(
                    "SELECT pg_get_functiondef(CAST(:legacy AS regprocedure)),pg_get_functiondef(CAST(:batch AS regprocedure))"
                ),
                {
                    "legacy": "app.contribution_inputs(uuid[],uuid[],uuid[],date,date,text)",
                    "batch": "app.contribution_batch_inputs(uuid[],uuid[],uuid[],uuid[],date,date,text)",
                },
            ).one()
        )
        return private, parents


async def frames(ledger, selected, ids):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        assert await context.session.scalar(text("SHOW statement_timeout")) == "1500ms"
        assert await context.session.scalar(text("SHOW lock_timeout")) == "1s"
        raw = await context.session.scalar(text(LEGACY), params(selected, ids))
        current = await economic_contributions.contributions(context, selected, ids)
        return raw, current.revision


async def denied(ledger, values, *, actor=None, expected="42501", statement=LEGACY):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        with pytest.raises(DBAPIError) as error:
            await context.session.scalar(text(statement), values)
    assert getattr(error.value.orig, "sqlstate", None) == expected


async def test_private_contribution_source_matches_legacy_frames_and_preserves_privileges(
    contribution_ledger, migration_engine
):
    ledger = contribution_ledger
    purchase = await write(ledger, "private-source-purchase", -10000)
    refund = await write(ledger, "private-source-refund", 3000)
    pending = await write(ledger, "private-source-pending", -2500, status="pending")
    removed = await write(ledger, "private-source-removed", -700)
    await write(
        ledger, "private-source-removed", -700, status="removed", expected=removed.source_revision
    )
    await decision(ledger, await proposal(ledger, purchase, refund, 3000))
    selected = await selection(ledger, include_pending=True)
    ids = tuple(row.id for row in (purchase, refund, pending, removed))
    accounts = (ledger[8].id, ledger[9].id)
    saved = metadata(migration_engine, ledger)
    private, _ = saved
    assert private[1:3] == ("fincopilot_migrator", True)
    assert {value.replace(" ", "") for value in private[3]} == {"search_path=pg_catalog,pg_temp"}
    assert private[5:] == (False, False, False)
    try:
        for corrected in (False, True):
            if corrected:
                await write(
                    ledger, "private-source-purchase", -12000, expected=purchase.source_revision
                )
            before = await bank_digest(ledger, migration_engine, accounts, ids)
            results = []
            for definition in (
                migration.LEGACY_SOURCE_SQL,
                migration.SOURCE_SQL,
                current_collectors.RESTORE_CONTRIBUTION_SOURCE_SQL,
            ):
                install(migration_engine, ledger, definition)
                assert metadata(migration_engine, ledger) == saved
                results.append(await frames(ledger, selected, ids))
            assert results[0] == results[1] == results[2]
            raw = results[1][0]
            assert [row["posting"]["id"] for row in raw] == [str(identity) for identity in ids]
            assert raw[0]["posting"]["amount_minor"] == ("-12000" if corrected else "-10000")
            assert raw[2]["posting"]["status"] == "pending"
            assert raw[3]["posting"]["status"] == "removed"
            assert raw[0]["relationships"]
            assert {row["link"]["state"] for row in raw[0]["relationships"]} == (
                {"invalidated"} if corrected else {"confirmed"}
            )
            assert await bank_digest(ledger, migration_engine, accounts, ids) == before
    finally:
        install(migration_engine, ledger, current_collectors.RESTORE_CONTRIBUTION_SOURCE_SQL)
    assert metadata(migration_engine, ledger) == saved


async def test_private_contribution_source_retains_scope_consent_and_historical_alias_denials(
    ledger, second_tenant, trusted_history_source, recon_source, migration_engine
):
    first = await ingest(ledger, recon_source, ("private-source-canonical", "-1000", "posted"))
    cash = trusted_history_source[2]["cash"]
    assert len(first) == 1 and first[0]["account_id"] == str(cash.id)
    canonical_id = UUID(first[0]["transaction_id"])
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        canonical = await finance.get_transaction(
            context, await resolve_scope(context, "workspace", [ledger[3].id]), canonical_id
        )
    observed = await ingest(ledger, recon_source, ("private-source-alias", "-1000", "posted"))
    alias_row = next(row for row in observed if UUID(row["transaction_id"]) != canonical_id)
    alias = UUID(alias_row["transaction_id"])
    await reconcile(ledger, recon_source, alias_row, canonical.id, 1, "same_transaction")
    business_account = await account(ledger, "private-source-business", workspace=ledger[4])
    selected = await selection(ledger, start=date(2026, 12, 1), end_exclusive=date(2027, 1, 1))
    base = params(selected, (canonical_id,))
    saved = metadata(migration_engine, ledger)
    try:
        for definition in (
            migration.LEGACY_SOURCE_SQL,
            migration.SOURCE_SQL,
            current_collectors.RESTORE_CONTRIBUTION_SOURCE_SQL,
        ):
            install(migration_engine, ledger, definition)
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                raw = await context.session.scalar(text(LEGACY), base)
            assert len(raw) == 1 and raw[0]["posting"]["id"] == str(canonical_id)
            await denied(ledger, base, actor=ledger[2])
            await denied((second_tenant[0], *ledger[1:]), base)
            await denied(
                ledger, {**base, "workspaces": [ledger[4].id], "accounts": [business_account.id]}
            )
            await denied(ledger, {**base, "accounts": [ledger[8].id]})
            await denied(ledger, {**base, "currency": "EUR"})
            await denied(ledger, {**base, "transactions": [alias]}, expected="40001")
            await denied(ledger, {**base, "transaction": canonical_id}, statement=PRIVATE)
            assert metadata(migration_engine, ledger) == saved
        await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
        for definition in (
            migration.LEGACY_SOURCE_SQL,
            migration.SOURCE_SQL,
            current_collectors.RESTORE_CONTRIBUTION_SOURCE_SQL,
        ):
            install(migration_engine, ledger, definition)
            await denied(ledger, base)
    finally:
        install(migration_engine, ledger, current_collectors.RESTORE_CONTRIBUTION_SOURCE_SQL)
    assert metadata(migration_engine, ledger) == saved
