"""Actual Owner/consent/version-bound enrichment SQL, with synthetic bank records."""

import asyncio
import json
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import enrichment, finance, privacy
from fincopilot_api.enrichment import EnrichmentResult
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.models import ClassificationInput
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_balance_sync import sync_source as sync_source
from test_finance import facts
from test_initial_sync import ledger as ledger
from test_initial_sync import sandbox as sandbox
from test_initial_sync import second_tenant as second_tenant
from test_initial_sync import source as source
from test_reconciliation import mock_binding as mock_binding
from test_reconciliation import recon_source as recon_source

pytestmark = pytest.mark.integration
NOW = datetime(2026, 12, 7, tzinfo=timezone.utc)


@pytest.fixture
async def enriched(mock_binding, ledger, migration_engine):
    factory, actor, _, workspace, _, _, _, connection, account, _ = ledger
    binding = mock_binding[0]
    async with tenant_transaction(factory, actor) as context:
        bank = await finance.import_transaction(
            context,
            await resolve_scope(context, "unified", None),
            account.id,
            "synthetic-enrichment",
            facts(-1000),
        )
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.transaction_external_refs(tenant_id,workspace_id,binding_id,account_id,transaction_id,external_id,proof_digest) VALUES(:tenant,:workspace,:binding,:account,:transaction,'synthetic-enrichment',repeat('a',64))"
            ),
            {
                "tenant": workspace.tenant_id,
                "workspace": workspace.id,
                "binding": binding,
                "account": account.id,
                "transaction": bank.id,
            },
        )
    try:
        async with tenant_transaction(factory, actor) as context:
            await enrichment.configure(context, binding, account.id, 0, True, uuid4())
        yield binding, bank
    finally:
        with migration_engine.begin() as db:
            p = {"tenant": workspace.tenant_id}
            db.execute(text("DELETE FROM app.transaction_enrichments WHERE tenant_id=:tenant"), p)
            db.execute(text("DELETE FROM app.enrichment_route_requests WHERE tenant_id=:tenant"), p)
            db.execute(text("DELETE FROM app.provider_route_revisions WHERE tenant_id=:tenant"), p)
            db.execute(
                text(
                    "DELETE FROM app.event_outbox WHERE tenant_id=:tenant AND run_id IN (SELECT id FROM app.sync_runs WHERE tenant_id=:tenant AND kind='enrichment')"
                ),
                p,
            )
            db.execute(
                text("DELETE FROM app.sync_runs WHERE tenant_id=:tenant AND kind='enrichment'"), p
            )


async def prepare(ledger, selected):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await enrichment.prepare(context, selected[0], selected[1].id)


async def store(ledger, scope, result):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await enrichment.commit(context, scope, result, NOW)


def complete(at=NOW):
    return EnrichmentResult(
        status="complete",
        category="Synthetic provider category",
        recurring=False,
        tags=("Synthetic tag",),
        observed_at=at,
    )


async def test_replay_partial_late_and_atomic_outbox_preserve_confirmed_decisions(
    enriched, ledger, migration_engine
):
    scope = await prepare(ledger, enriched)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await finance.classify(
            context,
            await resolve_scope(context, "unified", None),
            enriched[1].id,
            1,
            0,
            ClassificationInput("personal", "User confirmed", "expense", "not_reviewed"),
        )
    first = await store(ledger, scope, complete())
    assert await store(ledger, scope, complete()) == first
    assert (
        await store(ledger, scope, complete(NOW.astimezone(timezone(timedelta(hours=5))))) == first
    )
    await store(
        ledger,
        scope,
        EnrichmentResult(
            status="partial", category="Earlier partial", observed_at=NOW - timedelta(days=1)
        ),
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        rows = await enrichment.history(context, enriched[1].id)
        assert len(rows) == 2 and all(
            r["confidence"] is r["model_version"] is r["merchant_name"] is None for r in rows
        )
        assert all(r["provider"] == "mock" and r["source_alignment"] == "unknown" for r in rows)
        bank = await finance.get_transaction(
            context, await resolve_scope(context, "unified", None), enriched[1].id
        )
        assert bank.facts == enriched[1].facts and bank.classification_revision == 1
        assert (
            await context.session.scalar(
                text("SELECT category FROM app.classifications WHERE transaction_id=:id"),
                {"id": bank.id},
            )
            == "User confirmed"
        )
    with migration_engine.connect() as db:
        p = {"binding": enriched[0]}
        assert (
            db.execute(
                text(
                    "SELECT count(*) FROM app.event_outbox WHERE binding_id=:binding AND event_type='transaction.enrichment.updated'"
                ),
                p,
            ).scalar_one()
            == 2
        )
        assert (
            db.execute(
                text(
                    "SELECT count(*) FROM app.sync_runs WHERE binding_id=:binding AND kind='enrichment'"
                ),
                p,
            ).scalar_one()
            == 2
        )


async def test_concurrent_same_observation_once(enriched, ledger, migration_engine):
    scope = await prepare(ledger, enriched)
    a, b = await asyncio.gather(store(ledger, scope, complete()), store(ledger, scope, complete()))
    assert a == b
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        assert len(await enrichment.history(context, enriched[1].id)) == 1


@pytest.mark.parametrize("change", ["bank", "route", "consent", "generation"])
async def test_stale_result_denied_and_current_bank_intact(
    enriched, ledger, migration_engine, change
):
    scope = await prepare(ledger, enriched)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        if change == "bank":
            await finance.import_transaction(
                context,
                await resolve_scope(context, "unified", None),
                ledger[8].id,
                "synthetic-enrichment",
                facts(-2000),
                expected_source_revision=1,
            )
        elif change == "route":
            await enrichment.configure(context, enriched[0], ledger[8].id, 1, False, uuid4())
        elif change == "consent":
            await privacy.revoke(context, UUID(str(scope.proof["source"]["consent"])))
    if change == "generation":
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "UPDATE app.provider_source_bindings SET generation=generation+1 WHERE id=:id"
                ),
                {"id": enriched[0]},
            )
    with pytest.raises(DBAPIError) as error:
        await store(ledger, scope, complete())
    assert error.value.orig.sqlstate in {"42501", "40001"}
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.transaction_enrichments WHERE binding_id=:id"),
                {"id": enriched[0]},
            ).scalar_one()
            == 0
        )


async def test_owner_tenant_and_direct_dml_denials(enriched, ledger, second_tenant):
    for factory, actor in [(ledger[0], ledger[2]), (second_tenant[0], ledger[1])]:
        with pytest.raises(DBAPIError) as error:
            async with tenant_transaction(factory, actor) as context:
                await enrichment.prepare(context, enriched[0], enriched[1].id)
        assert error.value.orig.sqlstate == "42501"
    with pytest.raises(DBAPIError) as error:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await context.session.execute(text("DELETE FROM app.transaction_enrichments"))
    assert error.value.orig.sqlstate == "42501"


@pytest.mark.parametrize(
    "result",
    [
        EnrichmentResult(status="pending", reason="missing"),
        EnrichmentResult(status="unsupported", reason="schema_unsupported"),
        EnrichmentResult(status="failed", reason="provider_unavailable"),
    ],
)
async def test_unavailable_distinct_does_not_block_bank_import(enriched, ledger, result):
    scope = await prepare(ledger, enriched)
    await store(ledger, scope, result)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        rows = await enrichment.history(context, enriched[1].id)
        assert rows[0]["status"] == result.status and rows[0]["category"] is None
        bank = await finance.get_transaction(
            context, await resolve_scope(context, "unified", None), enriched[1].id
        )
        assert bank.facts == enriched[1].facts


async def test_provider_outage_service_records_failure_without_reimport(enriched, ledger):
    @asynccontextmanager
    async def readers(scope):
        class Reader:
            async def fetch(self, scope):
                raise ProviderError(ErrorCode.UNAVAILABLE)

        yield Reader()

    await enrichment.synchronize(
        ledger[0], ledger[1], ledger[3].tenant_id, enriched[0], enriched[1].id, readers
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        assert (await enrichment.history(context, enriched[1].id))[0]["status"] == "failed"


async def test_route_cas_independent_bank_routes_and_history_after_disable(enriched, ledger):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        before = (
            await context.session.execute(
                text(
                    "SELECT accounts_binding_id,balances_binding_id,transactions_binding_id FROM app.provider_route_revisions WHERE account_id=:id ORDER BY revision DESC LIMIT 1"
                ),
                {"id": ledger[8].id},
            )
        ).one()
        key = uuid4()
        route = await enrichment.configure(context, enriched[0], ledger[8].id, 1, True, key)
        assert await enrichment.configure(context, enriched[0], ledger[8].id, 1, True, key) == route
        after = (
            await context.session.execute(
                text(
                    "SELECT accounts_binding_id,balances_binding_id,transactions_binding_id FROM app.provider_route_revisions WHERE account_id=:id ORDER BY revision DESC LIMIT 1"
                ),
                {"id": ledger[8].id},
            )
        ).one()
        assert before == after
    scope = await prepare(ledger, enriched)
    await store(ledger, scope, complete())
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await enrichment.configure(context, enriched[0], ledger[8].id, 2, False, uuid4())
        assert not (await enrichment.history(context, enriched[1].id))[0]["selected_route"]


@pytest.mark.parametrize("invalid", ["raw", "coverage", "naive_time"])
async def test_direct_fixed_writer_rejects_invalid_payload_atomically(
    enriched, ledger, migration_engine, invalid
):
    scope = await prepare(ledger, enriched)
    value = json.loads(complete().model_dump_json())
    if invalid == "raw":
        value["raw_payload"] = {"unnecessary": "synthetic"}
    elif invalid == "coverage":
        value["category"] = None
    else:
        value["observed_at"] = "2026-12-07T00:00:00"
    with pytest.raises(DBAPIError) as error:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await context.session.scalar(
                text(
                    "SELECT app.enrichment_commit(:binding,:target,CAST(:proof AS jsonb),CAST(:value AS jsonb),:now)"
                ),
                {
                    "binding": scope.binding,
                    "target": scope.canonical,
                    "proof": json.dumps(scope.proof),
                    "value": json.dumps(value),
                    "now": NOW,
                },
            )
    assert error.value.orig.sqlstate == "23514"
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text(
                    "SELECT count(*) FROM app.sync_runs WHERE binding_id=:id AND kind='enrichment'"
                ),
                {"id": scope.binding},
            ).scalar_one()
            == 0
        )


async def test_consent_revoked_during_read_cannot_persist_or_regrant_old_work(enriched, ledger):
    @asynccontextmanager
    async def readers(scope):
        class Reader:
            async def fetch(self, scope):
                async with tenant_transaction(ledger[0], ledger[1]) as context:
                    await privacy.revoke(context, UUID(str(scope.proof["source"]["consent"])))
                return complete()

        yield Reader()

    with pytest.raises(DBAPIError) as error:
        await enrichment.synchronize(
            ledger[0], ledger[1], ledger[3].tenant_id, enriched[0], enriched[1].id, readers
        )
    assert error.value.orig.sqlstate == "42501"
    with pytest.raises(DBAPIError):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await enrichment.history(context, enriched[1].id)


async def test_explicit_removed_fact_is_not_applicable_without_network(enriched, ledger):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await finance.import_transaction(
            context,
            await resolve_scope(context, "unified", None),
            ledger[8].id,
            "synthetic-enrichment",
            replace(enriched[1].facts, status="removed"),
            expected_source_revision=1,
        )

    @asynccontextmanager
    async def forbidden_reader(scope):
        raise AssertionError("Removed facts must not trigger a provider read")
        yield  # pragma: no cover

    await enrichment.synchronize(
        ledger[0], ledger[1], ledger[3].tenant_id, enriched[0], enriched[1].id, forbidden_reader
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        row = (await enrichment.history(context, enriched[1].id))[0]
        assert row["status"] == "not_applicable" and row["reason"] == "removed"
        assert row["category"] is row["observed_at"] is None
