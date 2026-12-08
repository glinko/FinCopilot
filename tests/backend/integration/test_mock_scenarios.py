"""Fifteen source fault/recovery scenarios through real restricted PostgreSQL.

No broker dependency: the worker login is provided by the owned verification
harness. Existing actual RabbitMQ crash/ACK tests remain complementary coverage.
Expected canonical, event and quality results are never imported by product code.
"""

import json
import os
import secrets
from collections import Counter
from contextlib import asynccontextmanager
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import (
    connection_lifecycle,
    data_quality,
    enrichment,
    finance,
    initial_sync,
    privacy,
    reconciliation,
)
from fincopilot_api.initial_sync import BankPage, claim_once
from fincopilot_api.provider_namespace import NamespaceIdentity
from fincopilot_api.providers.contracts import PageRequest, ProviderContext, SyncRequest
from fincopilot_api.providers.webhooks import WebhookConfig, WebhookGateway
from fincopilot_api.settings import load_settings
from fincopilot_api.synthetic.scenarios import ScenarioConfig, ScenarioProvider
from fincopilot_api.worker.contracts import WorkerConfig
from fincopilot_api.worker.store import TerminalFailure, TransientFailure, database
from fincopilot_api.worker.webhooks import execute_hint
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied
from fincopilot_financial_domain.models import ClassificationInput
from fincopilot_financial_domain.quality import Policy, Request
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_domain_events import Capture as EventCapture
from test_domain_events import dispatch
from test_domain_events import subscription as subscription
from test_initial_sync import clear_sync_metadata, counts, execute_page, start
from test_initial_sync import ledger as ledger
from test_initial_sync import sandbox as sandbox
from test_initial_sync import second_tenant as second_tenant
from test_initial_sync import source as source
from test_initial_sync import sync_source as sync_source
from test_reconciliation import apply, cleanup, ingest, transactions
from test_reconciliation import mock_binding as mock_binding
from test_reconciliation import recon_source as recon_source
from test_webhook_inbox import Capture
from test_webhook_inbox import inbox as inbox

pytestmark = pytest.mark.integration
DAY = date(2026, 12, 1)
NOW = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
ORACLE = json.loads(
    (Path(__file__).resolve().parents[2] / "evaluation/mock_scenarios_v1.json").read_text()
)


@pytest.fixture
def service(ledger, migration_engine):
    """Actual least-privilege DB principal; never create/connect a broker here."""
    url = os.environ.get("FINCOPILOT_SCENARIO_WORKER_DATABASE_URL") or os.environ.get(
        "FINCOPILOT_WORKER_DATABASE_URL"
    )
    assert url, "P1-24 requires the isolated restricted scenario-worker database login"
    principal = uuid4()
    config = WorkerConfig(
        "amqp://fincopilot:" + secrets.token_hex(32) + "@localhost:5672/fincopilot_demo",
        url,
        principal,
        load_settings().instance_id,
    )
    engine = database(config)
    try:
        with engine.connect() as db:
            assert tuple(
                db.execute(
                    text(
                        "SELECT current_user,rolsuper,rolbypassrls FROM pg_roles WHERE rolname=current_user"
                    )
                ).one()
            ) == ("fincopilot_worker", False, False)
    finally:
        engine.dispose()
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO worker.principals(id,tenant_id,db_role) VALUES(:id,:tenant,'fincopilot_worker')"
            ),
            {"id": principal, "tenant": ledger[3].tenant_id},
        )
    try:
        yield (config,)
    finally:
        with migration_engine.begin() as db:
            db.execute(text("DELETE FROM worker.principals WHERE id=:id"), {"id": principal})


@dataclass
class ScenarioSource:
    provider: ScenarioProvider
    context: ProviderContext
    connection: str
    binding: UUID
    workspace: UUID

    def readers(self, *, limit=100, before=None):
        @asynccontextmanager
        async def factory(claim):
            assert claim.adapter == "mock" and claim.environment == "synthetic"
            assert claim.binding == self.binding and claim.workspace == self.workspace
            assert claim.namespace == self.context.namespace.namespace_id
            owner = self

            class Reader:
                async def fetch(self, scope, cursor):
                    if before:
                        await before()
                    batch = await owner.provider.sync_transactions(
                        owner.context, SyncRequest(owner.connection, PageRequest(limit, cursor))
                    )
                    return BankPage(batch.transactions, batch.next_page)

            yield Reader()

        return factory


@pytest.fixture
async def scenario_source(mock_binding, ledger):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        namespace = (
            await context.session.execute(
                text("SELECT id,configuration_ref FROM app.provider_namespaces WHERE id=:id"),
                {"id": ledger[0].kw["info"]["namespace_id"]},
            )
        ).one()
    provider_context = ProviderContext(
        NamespaceIdentity(
            ledger[3].tenant_id, namespace.id, "mock", "synthetic", namespace.configuration_ref
        ),
        ledger[1].id,
    )

    async def build(number, records=1):
        provider = ScenarioProvider(ScenarioConfig(number, 17, DAY, records))
        await provider.create_profile(provider_context)
        connection = (
            await provider.create_connection_session(provider_context, "scenario")
        ).connection
        return ScenarioSource(
            provider, provider_context, connection.external_id, mock_binding[0], ledger[3].id
        )

    return build


async def state(ledger, hint):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await initial_sync.status(context, hint.run_id)


def transaction_events(engine, ledger):
    with engine.connect() as db:
        return Counter(
            dict(
                db.execute(
                    text(
                        "SELECT event_type,count(*) FROM app.event_outbox WHERE tenant_id=:tenant "
                        "AND event_version=1 AND aggregate_type='transaction' GROUP BY event_type"
                    ),
                    {"tenant": ledger[3].tenant_id},
                ).all()
            )
        )


async def assert_oracle(number, ledger, engine, hint):
    expected = ORACLE["cases"][str(number)]
    actual = sorted(
        [
            [row.facts.normalized().amount_minor, row.facts.status, row.source_revision]
            for row in await transactions(ledger)
        ]
    )
    assert actual == sorted(expected["records"])
    assert transaction_events(engine, ledger) == Counter(expected["transaction_events"])
    view = await state(ledger, hint)
    assert view["stage"] == "complete" and view["available_pages_exhausted"]
    assert view["history_coverage"] == expected["history_after_success"]
    with engine.connect() as db:
        issues = sorted(
            db.execute(
                text("SELECT reason FROM app.sync_issues WHERE run_id=:run"),
                {"run": hint.run_id},
            )
            .scalars()
            .all()
        )
    assert view["issues"] == len(issues)
    assert issues == expected["sync_issue_reasons"]
    assert view["total"] is view["percentage"] is None
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        quality = await data_quality.evaluate(
            context,
            await resolve_scope(context, "unified", None),
            Request(DAY, DAY, NOW, "spending_breakdown"),
            Policy("mock-scenarios-fixture-v1", timedelta(hours=1), timedelta(hours=1)),
        )
        assert quality.status == expected["quality_status"]


async def run(ledger, selected, source, *, limit=100, before=None):
    hint = await start(ledger, selected)
    for _ in range(101):
        result = await execute_page(
            selected[1], hint, selected[2], source.readers(limit=limit, before=before)
        )
        if result != "more":
            assert result == "complete"
            break
    else:
        pytest.fail("Bounded synthetic source did not exhaust its pages")
    assert await execute_page(selected[1], hint, selected[2], source.readers(limit=limit)) == "idle"
    return hint


def advance_clock(engine, ledger):
    with engine.begin() as db:
        for table in ("sync_work", "sync_source_cooldowns", "sync_provider_cooldowns"):
            db.execute(
                text(
                    f"UPDATE app.{table} SET not_before=clock_timestamp()-interval '1 second' WHERE tenant_id=:tenant"
                ),
                {"tenant": ledger[3].tenant_id},
            )


async def test_s01_normal_sync_and_replayed_hint_have_one_effect(
    scenario_source, mock_binding, ledger, migration_engine
):
    source = await scenario_source(1)
    hint = await run(ledger, mock_binding, source)
    before = transaction_events(migration_engine, ledger)
    await run(ledger, mock_binding, source)  # New full snapshot is also idempotent.
    assert transaction_events(migration_engine, ledger) == before
    await assert_oracle(1, ledger, migration_engine, hint)


async def test_s02_delayed_delivery_is_unknown_then_arrives(
    scenario_source, mock_binding, ledger, migration_engine
):
    source = await scenario_source(2)
    first = await run(ledger, mock_binding, source)
    assert not await transactions(ledger)
    assert (await state(ledger, first))["history_coverage"] == "unknown"
    source.provider.advance()
    hint = await run(ledger, mock_binding, source)
    await assert_oracle(2, ledger, migration_engine, hint)


async def test_s03_duplicate_webhooks_and_sync_replay_have_one_effect(
    scenario_source, mock_binding, ledger, migration_engine, inbox
):
    original, endpoint, notice, _ = inbox
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.webhook_subscriptions SET worker_principal_id=:principal,generation=generation+1 WHERE id=:id"
            ),
            {"principal": mock_binding[1].principal_id, "id": endpoint.id},
        )
    endpoint = endpoint.model_copy(update={"generation": 2})
    gateway = WebhookGateway(original.factory, WebhookConfig(endpoints=(endpoint,)))
    await gateway.receive(endpoint, (notice, notice, notice))
    queued = Capture()
    assert await gateway.dispatch_once(endpoint, queued) == 1
    assert len(queued.hints) == 1
    assert execute_hint(mock_binding[1], queued.hints[0]) == "ready"
    assert execute_hint(mock_binding[1], queued.hints[0]) == "duplicate"
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.webhook_events WHERE tenant_id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            ).scalar_one()
            == 1
        )
    source = await scenario_source(3)
    hint = await run(ledger, mock_binding, source)
    await run(ledger, mock_binding, source)
    await assert_oracle(3, ledger, migration_engine, hint)


async def test_s04_out_of_order_events_cannot_publish_old_bank_revision(
    scenario_source, mock_binding, ledger, migration_engine, subscription
):
    source = await scenario_source(4)
    await run(ledger, mock_binding, source)
    original = (await transactions(ledger))[0]
    source.provider.advance()
    hint = await run(ledger, mock_binding, source)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        observed = (await reconciliation.candidates(context, mock_binding[0]))[-1]
    await apply(ledger, mock_binding, observed, original.id, 1)
    await dispatch(subscription, EventCapture())
    with migration_engine.connect() as db:
        entries = db.execute(
            text(
                "SELECT e.aggregate_revision,d.state FROM app.event_deliveries d JOIN app.event_outbox e ON e.id=d.event_id "
                "WHERE d.subscription_id=:sub AND e.aggregate_id=:target ORDER BY e.aggregate_revision"
            ),
            {"sub": subscription[2], "target": original.id},
        ).all()
    assert len(entries) == 2 and entries[-1][1] == "published"
    assert entries[0][1] in {"suppressed", "superseded"}
    await assert_oracle(4, ledger, migration_engine, hint)


@pytest.mark.parametrize("number,operation", [(5, "pending_posted"), (6, "revise")])
async def test_s05_s06_source_changes_require_explicit_canonical_review(
    scenario_source, mock_binding, ledger, migration_engine, number, operation
):
    source = await scenario_source(number)
    await run(ledger, mock_binding, source)
    original = (await transactions(ledger))[0]
    source.provider.advance()
    hint = await run(ledger, mock_binding, source)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        observed = (await reconciliation.candidates(context, mock_binding[0]))[-1]
    assert (await finance_view(ledger, original.id)).source_revision == 1
    key = uuid4()
    receipt = await apply(ledger, mock_binding, observed, original.id, 1, operation, key)
    assert await apply(ledger, mock_binding, observed, original.id, 1, operation, key) == receipt
    assert (await transactions(ledger))[0].id == original.id
    await assert_oracle(number, ledger, migration_engine, hint)


async def finance_view(ledger, identity):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await finance.get_transaction(
            context, await resolve_scope(context, "unified", None), identity
        )


async def test_s07_absence_never_deletes_and_explicit_mock_removal_retains_history(
    scenario_source, mock_binding, ledger, migration_engine
):
    source = await scenario_source(7)
    await run(ledger, mock_binding, source)
    original = (await transactions(ledger))[0]
    source.provider.advance()
    await run(ledger, mock_binding, source)
    assert (await finance_view(ledger, original.id)).facts.status == "posted"
    source.provider.advance()
    hint = await run(ledger, mock_binding, source)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        observed = (await reconciliation.candidates(context, mock_binding[0]))[-1]
    await apply(ledger, mock_binding, observed, original.id, 1, "remove")
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.transaction_versions WHERE transaction_id=:id"),
                {"id": original.id},
            ).scalar_one()
            == 2
        )
    await assert_oracle(7, ledger, migration_engine, hint)


async def test_s08_expired_authorization_requires_explicit_repair_and_new_run(
    scenario_source, mock_binding, ledger, migration_engine
):
    source = await scenario_source(8)
    hint = await start(ledger, mock_binding)
    with pytest.raises(TerminalFailure):
        await execute_page(mock_binding[1], hint, mock_binding[2], source.readers())
    assert (await state(ledger, hint))["stage"] == "failed"
    assert tuple(counts(migration_engine, hint)) == (0, 0, 0, 0)
    # A synthetic upstream expiry observation is fixture maintenance only.
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.connection_lifecycle SET source_authorization='expired',revision=revision+1 WHERE connection_id=:id"
            ),
            {"id": ledger[7].id},
        )
    source.provider.recover()
    with pytest.raises(DBAPIError):
        await start(ledger, mock_binding)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        value = await connection_lifecycle.current(context, ledger[7].id)
        repair = connection_lifecycle.RepairStart(
            expected_revision=value.revision,
            request_id=uuid4(),
            nonce=uuid4().hex * 2,
            confirmed=True,
            consent_version="lifecycle-synthetic-v1",
        )
        attempt = await connection_lifecycle.mock_start(context, ledger[7].id, repair, "a" * 64)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await connection_lifecycle.mock_finish(
            context, ledger[7].id, attempt.id, repair.nonce, "a" * 64
        )
    assert await execute_page(mock_binding[1], hint, mock_binding[2], source.readers()) == "idle"
    completed = await run(ledger, mock_binding, source)
    await assert_oracle(8, ledger, migration_engine, completed)


@pytest.mark.parametrize("number", [9, 10])
async def test_s09_s10_rate_limit_and_partial_page_failure_recover_without_duplicate_effects(
    scenario_source, mock_binding, ledger, migration_engine, number
):
    source = await scenario_source(number)
    hint = await start(ledger, mock_binding)
    readers = source.readers(limit=1)
    if number == 10:
        # Model a worker disappearing after claim. A new worker may recover an
        # expired lease; the abandoned worker must never commit after recovery.
        abandoned = claim_once(mock_binding[1], hint)
        assert abandoned is not None
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "UPDATE app.sync_work SET lease_until=clock_timestamp()-interval '1 second' WHERE run_id=:id"
                ),
                {"id": hint.run_id},
            )
        assert await execute_page(mock_binding[1], hint, mock_binding[2], readers) == "more"
        worker = database(mock_binding[1])
        try:
            with pytest.raises(DBAPIError), worker.begin() as db:
                db.execute(
                    text(
                        "SELECT worker.sync_commit(:principal,:tenant,:run,:lease,0,CAST(:page AS jsonb),:cursor,:request,NULL,true)"
                    ),
                    {
                        "principal": mock_binding[1].principal_id,
                        "tenant": hint.tenant_id,
                        "run": hint.run_id,
                        "lease": abandoned.lease,
                        "page": json.dumps({"accepted": [], "issues": []}),
                        "cursor": mock_binding[2].seal(abandoned, None),
                        "request": initial_sync.cursor_digest(None),
                    },
                )
        finally:
            worker.dispose()
    with pytest.raises(TransientFailure):
        await execute_page(mock_binding[1], hint, mock_binding[2], readers)
    partial = await state(ledger, hint)
    assert partial["pages"] == (1 if number == 10 else 0)
    assert partial["history_coverage"] == ("partial" if number == 10 else "unknown")
    if number == 9:
        with migration_engine.connect() as db:
            assert (
                db.execute(
                    text(
                        "SELECT extract(epoch FROM not_before-clock_timestamp()) FROM app.sync_work WHERE run_id=:id"
                    ),
                    {"id": hint.run_id},
                ).scalar_one()
                > 30
            )
    assert await execute_page(mock_binding[1], hint, mock_binding[2], readers) == "idle"
    source.provider.recover()
    advance_clock(migration_engine, ledger)
    assert await execute_page(mock_binding[1], hint, mock_binding[2], readers) == "complete"
    assert await execute_page(mock_binding[1], hint, mock_binding[2], readers) == "idle"
    await assert_oracle(number, ledger, migration_engine, hint)


async def test_s11_account_reference_change_is_quarantined_until_explicit_proof_and_link(
    scenario_source, mock_binding, ledger, migration_engine
):
    source = await scenario_source(11)
    await run(ledger, mock_binding, source)
    original = (await transactions(ledger))[0]
    source.provider.advance()
    unknown = await run(ledger, mock_binding, source)
    assert (await state(ledger, unknown))["issues"] == 1
    assert len(await transactions(ledger)) == 1
    rebound = uuid4()
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.provider_source_bindings(id,tenant_id,workspace_id,connection_id,profile_id,configuration_id,external_connection_id,status,proof_digest) SELECT :new,tenant_id,workspace_id,connection_id,profile_id,configuration_id,'scenario-rebound','verified',repeat('f',64) FROM app.provider_source_bindings WHERE id=:old"
            ),
            {"new": rebound, "old": mock_binding[0]},
        )
        db.execute(
            text(
                "INSERT INTO app.account_external_refs(tenant_id,workspace_id,connection_id,binding_id,account_id,external_id,proof_digest) SELECT tenant_id,workspace_id,connection_id,:new,account_id,'cash-renamed',repeat('a',64) FROM app.account_external_refs WHERE binding_id=:old"
            ),
            {"new": rebound, "old": mock_binding[0]},
        )
    selected = (rebound, mock_binding[1], mock_binding[2])
    try:
        hint = await run(ledger, selected, replace(source, binding=rebound))
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            observation = (await reconciliation.candidates(context, rebound))[-1]
        # Only the account reference changed. The explicitly verified new
        # account mapping now identifies the original account, and its unchanged
        # transaction reference legitimately resolves the existing bank ID.
        assert UUID(observation["transaction_id"]) == original.id
        before_review = await finance_view(ledger, original.id)
        assert before_review.source_revision == 1 and before_review.facts == original.facts
        await apply(ledger, mock_binding, observation, original.id, 1, "same_transaction")
        assert (await transactions(ledger))[0].id == original.id
        assert (await transactions(ledger))[0].account_id == original.account_id
        await assert_oracle(11, ledger, migration_engine, hint)
    finally:
        cleanup(migration_engine, ledger[3].tenant_id)
        clear_sync_metadata(migration_engine, ledger[3].tenant_id)
        with migration_engine.begin() as db:
            db.execute(
                text("DELETE FROM app.account_external_refs WHERE binding_id=:id"), {"id": rebound}
            )
            db.execute(
                text("DELETE FROM app.provider_source_bindings WHERE id=:id"), {"id": rebound}
            )


async def test_s12_delayed_enrichment_preserves_bank_and_manual_confirmation(
    scenario_source, mock_binding, ledger, migration_engine
):
    source = await scenario_source(12)
    hint = await run(ledger, mock_binding, source)
    bank = (await transactions(ledger))[0]
    try:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await enrichment.configure(context, mock_binding[0], bank.account_id, 0, True, uuid4())
            await finance.classify(
                context,
                await resolve_scope(context, "unified", None),
                bank.id,
                1,
                0,
                ClassificationInput("personal", "User confirmed", "expense", "not_reviewed"),
            )

        @asynccontextmanager
        async def readers(scope):
            class Reader:
                async def fetch(self, scope):
                    batch = await source.provider.sync_transactions(
                        source.context, SyncRequest(source.connection)
                    )
                    values = await source.provider.enrich_transactions(
                        source.context, source.connection, batch.transactions
                    )
                    return enrichment.EnrichmentResult(
                        status="complete",
                        category=values[0].enrichment.category,
                        recurring=False,
                        tags=(),
                        observed_at=NOW,
                    )

            yield Reader()

        await enrichment.synchronize(
            ledger[0], ledger[1], ledger[3].tenant_id, mock_binding[0], bank.id, readers
        )
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            assert (await enrichment.history(context, bank.id))[0]["status"] == "failed"
        source.provider.advance()
        await enrichment.synchronize(
            ledger[0], ledger[1], ledger[3].tenant_id, mock_binding[0], bank.id, readers
        )
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            assert len(await enrichment.history(context, bank.id)) == 2
            assert (
                await context.session.scalar(
                    text("SELECT category FROM app.classifications WHERE transaction_id=:id"),
                    {"id": bank.id},
                )
                == "User confirmed"
            )
        await assert_oracle(12, ledger, migration_engine, hint)
    finally:
        with migration_engine.begin() as db:
            for table in (
                "transaction_enrichments",
                "enrichment_route_requests",
                "provider_route_revisions",
            ):
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": ledger[3].tenant_id},
                )


async def test_s13_consent_revocation_during_fetch_fences_commit_and_old_run_after_regrant(
    scenario_source, mock_binding, ledger, migration_engine
):
    source = await scenario_source(13)
    hint = await start(ledger, mock_binding)

    async def revoke():
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            for consent in await privacy.list_consents(context, limit=100):
                if consent.purpose == "financial_data" and consent.workspace_id == ledger[3].id:
                    await privacy.revoke(context, consent.id)

    with pytest.raises(TerminalFailure):
        await execute_page(mock_binding[1], hint, mock_binding[2], source.readers(before=revoke))
    assert tuple(counts(migration_engine, hint)) == (0, 0, 0, 0)
    assert transaction_events(migration_engine, ledger) == {}
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.grant(context, ledger[3].id, "financial_data", privacy.POLICY_VERSION)
    assert await execute_page(mock_binding[1], hint, mock_binding[2], source.readers()) == "idle"
    fresh = await run(ledger, mock_binding, source)
    await assert_oracle(13, ledger, migration_engine, fresh)


async def test_s14_cross_provider_duplicate_needs_explicit_account_and_transaction_link(
    scenario_source, mock_binding, recon_source, ledger, migration_engine
):
    source = await scenario_source(14)
    hint = await run(ledger, mock_binding, source)
    original = (await transactions(ledger))[0]
    observed = (
        await ingest(ledger, recon_source, ("second-provider-reference", "-10.17", "posted"))
    )[-1]
    assert len(await transactions(ledger)) == 2
    with pytest.raises(FinancialAccessDenied):
        await apply(ledger, mock_binding, observed, original.id, 1, "same_transaction")
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await reconciliation.link_accounts(
            context,
            recon_source[0],
            UUID(observed["account_id"]),
            mock_binding[0],
            original.account_id,
            uuid4(),
        )
    key = uuid4()
    decision = await apply(ledger, mock_binding, observed, original.id, 1, "same_transaction", key)
    assert (
        await apply(ledger, mock_binding, observed, original.id, 1, "same_transaction", key)
        == decision
    )
    assert (await transactions(ledger))[0].id == original.id
    await assert_oracle(14, ledger, migration_engine, hint)


async def test_s15_foreign_workspace_actor_and_tenant_cannot_read_or_schedule_then_owner_recovers(
    scenario_source, mock_binding, ledger, second_tenant, migration_engine
):
    source = await scenario_source(15)
    for factory, actor in ((ledger[0], ledger[2]), (second_tenant[0], ledger[1])):
        with pytest.raises(DBAPIError):
            async with tenant_transaction(factory, actor) as context:
                await initial_sync.schedule(
                    context, mock_binding[0], mock_binding[1].principal_id, "initial", uuid4()
                )
    hint = await run(ledger, mock_binding, source)
    bank = (await transactions(ledger))[0]
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        business_only = await resolve_scope(context, "workspace", [ledger[4].id])
        with pytest.raises(FinancialAccessDenied):
            await finance.get_transaction(context, business_only, bank.id)
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        with pytest.raises(FinancialAccessDenied):
            await finance.get_transaction(
                context, await resolve_scope(context, "unified", None), bank.id
            )
    await assert_oracle(15, ledger, migration_engine, hint)
