"""P0-08 through actual verified transactions, RLS and fixed canonical writers."""
from dataclasses import replace

import pytest
from fastapi import HTTPException
from financial_fixture import tenant_transaction
from fincopilot_api import finance, privacy
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.gateway import ProviderGateway, ProviderRegistry
from fincopilot_api.providers.mock import MockProvider, MockScenario
from fincopilot_api.tenancy import TenantAccessDenied
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.models import ClassificationInput
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant

pytestmark = pytest.mark.integration


def gateway(adapter=None):
    registry = ProviderRegistry()
    adapter = adapter or MockProvider()
    registry.register("mock", "synthetic", adapter, adapter)
    return ProviderGateway(registry)


async def connect(service, ledger, reference="p008"):
    factory, actor, _, workspace, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        return await service.connect(context, scope, workspace.id,
                                     factory.kw["info"]["namespace_id"], reference)


async def test_retry_is_idempotent_preserves_nulls_exact_money_and_user_decisions(ledger):
    service = gateway(MockProvider(MockScenario(missing_balance=True, enrichment_unavailable=True)))
    link = await connect(service, ledger)
    assert link.id == (await connect(service, ledger)).id
    factory, actor, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        first = await service.import_snapshot(context, scope, link.id)
        decision = await finance.classify(context, scope, first.transaction_ids[0], 1, 0,
                                         ClassificationInput(category="User choice"))
        second = await service.import_snapshot(context, scope, link.id)
        assert first == second
        for table, count in [("accounts", 2), ("transactions", 3), ("balance_snapshots", 2),
                             ("transaction_versions", 3)]:
            assert (await context.session.execute(text(
                f"SELECT count(*) FROM app.{table} WHERE " +
                ("connection_id=:link" if table == "accounts" else
                 "account_id IN (SELECT id FROM app.accounts WHERE connection_id=:link)" if
                 table in {"transactions", "balance_snapshots"} else
                 "transaction_id IN (SELECT id FROM app.transactions WHERE account_id IN "
                 "(SELECT id FROM app.accounts WHERE connection_id=:link))")
            ), {"link": link.id})).scalar_one() == count
        assert (await context.session.execute(text(
            "SELECT effective_classification_id FROM app.transactions WHERE id=:id"
        ), {"id": first.transaction_ids[0]})).scalar_one() == decision
        rows = (await context.session.execute(text(
            "SELECT current_minor,available_minor FROM app.balance_snapshots "
            "WHERE account_id=ANY(CAST(:ids AS uuid[]))"
        ), {"ids": list(first.account_ids)})).all()
        assert rows == [(None, None), (None, None)]
        assert (await finance.get_transaction(context, scope, first.transaction_ids[2])).facts.normalized() == Money(-3300, "EUR", 2)
        assert (await service.discover(context, scope, link.workspace_id,
                                      factory.kw["info"]["namespace_id"])).items


async def test_foreign_source_and_tenant_are_denied_before_adapter_call(ledger, second_tenant):
    class Counted(MockProvider):
        calls = 0

        async def get_accounts(self, *args):
            self.calls += 1
            return await super().get_accounts(*args)

    adapter = Counted()
    service = gateway(adapter)
    link = await connect(service, ledger)
    factory, actor, foreign, workspace, *_ = ledger
    second, *_ = second_tenant
    for target, user in [(factory, foreign), (second, actor)]:
        async with tenant_transaction(target, user) as context:
            scope = await resolve_scope(context, "unified", None)
            with pytest.raises(ProviderError) as error:
                await service.import_snapshot(context, scope, link.id)
            assert error.value.code == ErrorCode.DENIED
    assert adapter.calls == 0
    async with tenant_transaction(factory, foreign) as context:
        # Even a forged source projection must be rejected by current DB access.
        scope = await resolve_scope(context, "unified", None)
        forged = replace(scope, workspace_ids=(workspace.id,))
        with pytest.raises(HTTPException):
            await service.connect(context, forged, workspace.id,
                                  factory.kw["info"]["namespace_id"], "foreign")


async def test_same_actor_independent_tenants_keep_canonical_identity_separate(ledger, second_tenant):
    service = gateway()
    first = await connect(service, ledger)
    factory, actor, *_ = ledger
    second, workspace, *_ = second_tenant
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        a = await service.import_snapshot(context, scope, first.id)
    async with tenant_transaction(second, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        link = await service.connect(context, scope, workspace.id,
                                     second.kw["info"]["namespace_id"], "p008")
        b = await service.import_snapshot(context, scope, link.id)
        assert a.connection_id != b.connection_id
        assert not set(a.account_ids) & set(b.account_ids)
        assert not set(a.transaction_ids) & set(b.transaction_ids)


async def test_disconnect_blocks_sync_but_preserves_authorized_history(ledger):
    service = gateway()
    link = await connect(service, ledger)
    factory, actor, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        imported = await service.import_snapshot(context, scope, link.id)
        await service.disconnect(context, scope, link.id)
        with pytest.raises(ProviderError) as error:
            await service.import_snapshot(context, scope, link.id)
        assert error.value.code == ErrorCode.DISCONNECTED
        assert await finance.get_transaction(context, scope, imported.transaction_ids[0])
    with pytest.raises(TenantAccessDenied):
        await service.sync_page(context, scope, link.id)


@pytest.mark.parametrize("stage", ["balances", "sync", "enrichment"])
async def test_namespace_revoked_during_adapter_call_stops_delivery_and_import(ledger, migration_engine, stage):
    factory, actor = ledger[0], ledger[1]
    namespace = factory.kw["info"]["namespace_id"]

    class Revoking(MockProvider):
        def revoke_namespace(self):
            with migration_engine.begin() as db:
                db.execute(text("UPDATE app.provider_namespaces SET status='revoked' WHERE id=:id"),
                           {"id": namespace})

        async def get_balances(self, pc, connection_id):
            result = await super().get_balances(pc, connection_id)
            if stage == "balances":
                self.revoke_namespace()
            return result

        async def sync_transactions(self, pc, request):
            result = await super().sync_transactions(pc, request)
            if stage == "sync":
                self.revoke_namespace()
            return result

        async def enrich_transactions(self, pc, connection_id, transactions):
            result = await super().enrich_transactions(pc, connection_id, transactions)
            if stage == "enrichment":
                self.revoke_namespace()
            return result

    service = gateway(Revoking())
    link = await connect(service, ledger)
    try:
        async with tenant_transaction(factory, actor) as context:
            scope = await resolve_scope(context, "unified", None)
            with pytest.raises(ProviderError) as error:
                if stage == "enrichment":
                    await service.enrich_page(context, scope, link.id)
                else:
                    await service.import_snapshot(context, scope, link.id)
            assert error.value.code == ErrorCode.DENIED
            assert (await context.session.execute(text(
                "SELECT count(*) FROM app.accounts WHERE connection_id=:id"
            ), {"id": link.id})).scalar_one() == 0
    finally:
        with migration_engine.begin() as db:
            db.execute(text("UPDATE app.provider_namespaces SET status='active' WHERE id=:id"),
                       {"id": namespace})


async def test_failed_partial_import_rolls_back_its_savepoint(ledger):
    class InvalidCurrency(MockProvider):
        async def sync_transactions(self, pc, request):
            batch = await super().sync_transactions(pc, request)
            last = batch.transactions[-1]
            last = replace(last, facts=replace(last.facts, source_amount=Money(1, "USD", 2)))
            return replace(batch, transactions=(*batch.transactions[:-1], last))

    service = gateway(InvalidCurrency())
    link = await connect(service, ledger)
    factory, actor, *_ = ledger
    from fincopilot_financial_domain.errors import FinancialValidation
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        with pytest.raises(FinancialValidation):
            await service.import_snapshot(context, scope, link.id)
        assert (await context.session.execute(text(
            "SELECT count(*) FROM app.accounts WHERE connection_id=:id"
        ), {"id": link.id})).scalar_one() == 0


async def test_one_profile_across_workspaces_does_not_broaden_discovery_or_enrichment(ledger):
    class EnrichmentSpy(MockProvider):
        requested = None

        async def enrich_transactions(self, pc, connection_id, transactions):
            self.requested = transactions
            return await super().enrich_transactions(pc, connection_id, transactions)

    adapter = EnrichmentSpy()
    service = gateway(adapter)
    first = await connect(service, ledger)
    factory, actor, _, personal, business, *_ = ledger
    namespace = factory.kw["info"]["namespace_id"]
    async with tenant_transaction(factory, actor) as context:
        all_sources = await resolve_scope(context, "unified", None)
        await privacy.grant(context, business.id, 'financial_data', privacy.POLICY_VERSION)
        second = await service.connect(context, all_sources, business.id, namespace, "business")
        personal_scope = await resolve_scope(context, "workspace", [personal.id])
        discovery = await service.discover(context, personal_scope, personal.id, namespace)
        assert [item.external_id for item in discovery.items] == [first.external_id]
        assert second.external_id not in [item.external_id for item in discovery.items]
        result = await service.enrich_page(context, personal_scope, first.id)
        assert len(result) == 3 and len(adapter.requested) == 2
        assert all(item.enrichment is None for item in adapter.requested)
        assert (await service.capabilities(context, personal_scope, personal.id, namespace)).sync_mode == "bounded_snapshot"
        with pytest.raises(ProviderError) as error:
            await service.refresh(context, personal_scope, first.id)
        assert error.value.code == ErrorCode.UNSUPPORTED


@pytest.mark.parametrize("malformed", ["duplicate", "foreign_account", "paging_cycle", "snapshot_drift"])
async def test_malformed_snapshot_never_writes_partial_records(ledger, malformed):
    class Malformed(MockProvider):
        calls = 0

        async def sync_transactions(self, pc, request):
            self.calls += 1
            batch = await super().sync_transactions(pc, replace(request, page=replace(request.page, token=None)))
            if malformed == "duplicate":
                return replace(batch, transactions=(batch.transactions[0], batch.transactions[0]))
            if malformed == "foreign_account":
                return replace(batch, transactions=(replace(batch.transactions[0], account_id="foreign"),))
            if malformed == "snapshot_drift":
                return replace(batch, next_page="page", snapshot_ref=str(self.calls))
            return replace(batch, next_page="cycle")

    service = gateway(Malformed())
    link = await connect(service, ledger)
    factory, actor, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        with pytest.raises(ProviderError) as error:
            await service.import_snapshot(context, scope, link.id)
        assert error.value.code == ErrorCode.INVALID_RESPONSE
        assert (await context.session.execute(text(
            "SELECT count(*) FROM app.accounts WHERE connection_id=:id"
        ), {"id": link.id})).scalar_one() == 0


async def test_normalized_corrections_and_explicit_removals_preserve_source_history(ledger):
    class Revising(MockProvider):
        version = 1

        async def sync_transactions(self, pc, request):
            batch = await super().sync_transactions(pc, request)
            purchase = batch.transactions[0]
            if self.version > 1:
                purchase = replace(purchase, facts=replace(purchase.facts,
                    source_amount=Money(-130000, "USD", 2),
                    status="removed" if self.version == 3 else "posted"))
            return replace(batch, snapshot_ref=f"synthetic-revision-{self.version}",
                           transactions=(purchase, *batch.transactions[1:]))

    adapter = Revising()
    service = gateway(adapter)
    link = await connect(service, ledger)
    factory, actor, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        initial = await service.import_snapshot(context, scope, link.id)
        adapter.version = 2
        corrected = await service.import_snapshot(context, scope, link.id)
        adapter.version = 3
        removed = await service.import_snapshot(context, scope, link.id)
        assert initial.transaction_ids == corrected.transaction_ids == removed.transaction_ids
        source = await finance.get_transaction(context, scope, initial.transaction_ids[0])
        assert source.source_revision == 3 and source.facts.status == "removed"
        history = (await context.session.execute(text(
            "SELECT source_amount_minor,status FROM app.transaction_versions "
            "WHERE transaction_id=:id ORDER BY revision"
        ), {"id": source.id})).all()
        assert history == [(-120000, "posted"), (-130000, "posted"), (-130000, "removed")]
