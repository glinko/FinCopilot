"""Shared adapter contract: add sandbox adapter fixtures here only when authorized."""
import socket
from dataclasses import replace
from uuid import uuid4

import pytest
from fincopilot_api.provider_namespace import NamespaceIdentity
from fincopilot_api.providers.contracts import (
    ErrorCode,
    FinancialDataProvider,
    PageRequest,
    ProviderContext,
    ProviderError,
    Support,
    SyncRequest,
    TransactionEnrichmentProvider,
)
from fincopilot_api.providers.gateway import ProviderRegistry
from fincopilot_api.providers.mock import MockProvider, MockScenario


@pytest.fixture
def provider_context():
    return ProviderContext(NamespaceIdentity(uuid4(), uuid4(), "mock", "synthetic", "fixture"),
                           uuid4())


@pytest.fixture(params=[MockProvider], ids=["mock"])
def adapter(request) -> FinancialDataProvider:
    return request.param()


async def connected(adapter, context, reference="link"):
    profile = await adapter.create_profile(context)
    session = await adapter.create_connection_session(context, reference)
    assert session.connection.profile_id == profile.external_id
    return session.connection.external_id


class TestFinancialProviderContract:
    async def test_lifecycle_and_normalized_exact_data(self, adapter, provider_context):
        pc = provider_context
        connection = await connected(adapter, pc)
        assert connection == await connected(adapter, pc)
        discovered = await adapter.get_connections(pc, PageRequest())
        assert [item.external_id for item in discovered.items] == [connection]
        accounts = await adapter.get_accounts(pc, connection)
        batch = await adapter.sync_transactions(pc, SyncRequest(connection))
        assert {t.account_id for t in batch.transactions} <= {a.external_id for a in accounts}
        assert batch.mode == (await adapter.get_capabilities()).sync_mode
        assert batch.next_page is None and batch.next_checkpoint is None
        assert batch == await adapter.sync_transactions(pc, SyncRequest(connection))
        assert [t.facts.normalized().amount_minor for t in batch.transactions] == [-120000, 1500, -3300]
        assert batch.history_start <= batch.history_end

    async def test_disconnect_is_idempotent_and_scoped(self, adapter, provider_context):
        first = await connected(adapter, provider_context)
        second = await connected(adapter, provider_context, "another-link")
        assert (await adapter.disconnect(provider_context, first)).status == "disconnected"
        await adapter.disconnect(provider_context, first)
        for operation in (
            adapter.get_accounts(provider_context, first),
            adapter.get_balances(provider_context, first),
            adapter.sync_transactions(provider_context, SyncRequest(first)),
        ):
            with pytest.raises(ProviderError) as error:
                await operation
            assert error.value.code == ErrorCode.DISCONNECTED
        assert await adapter.get_accounts(provider_context, second)

    async def test_profile_deletion_is_not_financial_record_deletion(self, adapter, provider_context):
        connection = await connected(adapter, provider_context)
        await adapter.delete_profile(provider_context)
        await adapter.delete_profile(provider_context)
        with pytest.raises(ProviderError) as error:
            await adapter.sync_transactions(provider_context, SyncRequest(connection))
        assert error.value.code == ErrorCode.DISCONNECTED
        with pytest.raises(ProviderError):
            await adapter.create_profile(provider_context)

    @pytest.mark.parametrize("change", ["tenant", "namespace", "configuration", "actor"])
    async def test_foreign_profile_cannot_resolve_connection(self, adapter, provider_context, change):
        pc = provider_context
        connection = await connected(adapter, pc)
        foreign = {
            "tenant": replace(pc, namespace=replace(pc.namespace, tenant_id=uuid4())),
            "namespace": replace(pc, namespace=replace(pc.namespace, namespace_id=uuid4())),
            "configuration": replace(pc, namespace=replace(pc.namespace, configuration_ref="second")),
            "actor": replace(pc, actor_id=uuid4()),
        }[change]
        other_connection = await connected(adapter, foreign)
        assert connection != other_connection
        with pytest.raises(ProviderError) as error:
            await adapter.get_accounts(foreign, connection)
        assert error.value.code == ErrorCode.DENIED
        assert str(error.value) == "denied"

    async def test_unsupported_refresh_and_checkpoint_are_explicit(self, adapter, provider_context):
        connection = await connected(adapter, provider_context)
        capabilities = await adapter.get_capabilities()
        assert capabilities.refresh == Support.UNSUPPORTED
        for operation in (
            adapter.refresh_connection(provider_context, connection),
            adapter.sync_transactions(provider_context, SyncRequest(connection, checkpoint="cursor")),
        ):
            with pytest.raises(ProviderError) as error:
                await operation
            assert error.value.code == ErrorCode.UNSUPPORTED

    async def test_page_token_is_not_incremental_checkpoint(self, adapter, provider_context):
        connection = await connected(adapter, provider_context)
        first = await adapter.sync_transactions(provider_context, SyncRequest(connection, PageRequest(1)))
        assert first.next_page is not None and first.next_checkpoint is None
        second = await adapter.sync_transactions(provider_context,
            SyncRequest(connection, PageRequest(2, first.next_page)))
        assert len(second.transactions) == 2 and second.next_page is None
        assert first.snapshot_ref == second.snapshot_ref
        assert first.transactions + second.transactions == (
            await adapter.sync_transactions(provider_context, SyncRequest(connection))).transactions
        other = await connected(adapter, provider_context, "second")
        with pytest.raises(ProviderError) as error:
            await adapter.sync_transactions(provider_context, SyncRequest(other, PageRequest(1, first.next_page)))
        assert error.value.code == ErrorCode.INVALID_REQUEST


async def test_missing_values_and_unavailable_enrichment_do_not_block_ingestion(provider_context):
    adapter = MockProvider(MockScenario(missing_balance=True, enrichment_unavailable=True))
    enrichment: TransactionEnrichmentProvider = adapter
    connection = await connected(adapter, provider_context)
    balances = await adapter.get_balances(provider_context, connection)
    assert all(b.value.current is None and b.value.available is None for b in balances)
    batch = await adapter.sync_transactions(provider_context, SyncRequest(connection))
    results = await enrichment.enrich_transactions(provider_context, connection, batch.transactions)
    assert results[0].enrichment.status == "unavailable"
    assert results[0].enrichment.confidence is None
    assert results[1].enrichment is batch.transactions[1].enrichment
    assert batch.transactions[0].facts.normalized().amount_minor == -120000
    assert await enrichment.get_available_categories(provider_context) == ("refund",)
    with pytest.raises(ProviderError) as error:
        await enrichment.get_profile_insights(provider_context)
    assert error.value.code == ErrorCode.UNSUPPORTED


async def test_mock_cannot_open_a_socket(monkeypatch, provider_context):
    def denied(*args, **kwargs):
        pytest.fail("Mock attempted network access")
    monkeypatch.setattr(socket, "socket", denied)
    adapter = MockProvider()
    connection = await connected(adapter, provider_context)
    await adapter.get_accounts(provider_context, connection)
    balances = await adapter.get_balances(provider_context, connection)
    assert balances[0].value.current.to_json()["amount_minor"] == "9007199254740993"
    await adapter.sync_transactions(provider_context, SyncRequest(connection))
    await adapter.disconnect(provider_context, connection)
    await adapter.delete_profile(provider_context)


async def test_revocation_and_transient_failure_are_distinct(provider_context):
    adapter = MockProvider()
    connection = await connected(adapter, provider_context)
    await adapter.revoke(provider_context, connection)
    assert (await adapter.get_connections(provider_context, PageRequest())).items[0].status == "revoked"
    with pytest.raises(ProviderError) as error:
        await adapter.get_balances(provider_context, connection)
    assert error.value.code == ErrorCode.DISCONNECTED
    unavailable = MockProvider(MockScenario(temporarily_unavailable=True))
    connection = await connected(unavailable, provider_context)
    with pytest.raises(ProviderError) as error:
        await unavailable.get_accounts(provider_context, connection)
    assert error.value.code == ErrorCode.UNAVAILABLE


async def test_discovery_paging_and_unknown_connection_fail_closed(provider_context):
    adapter = MockProvider()
    await connected(adapter, provider_context, "first")
    await connected(adapter, provider_context, "second")
    first = await adapter.get_connections(provider_context, PageRequest(1))
    second = await adapter.get_connections(provider_context, PageRequest(1, first.next_page))
    assert first.next_page is not None and second.next_page is None
    assert first.items[0].external_id != second.items[0].external_id
    with pytest.raises(ProviderError) as error:
        await adapter.get_accounts(provider_context, "unknown")
    assert error.value.code == ErrorCode.DENIED


async def test_invalid_coverage_and_freshness_are_not_normalized_as_valid(provider_context):
    from datetime import datetime, timedelta
    adapter = MockProvider()
    connection = await connected(adapter, provider_context)
    batch = await adapter.sync_transactions(provider_context, SyncRequest(connection))
    for changes in [
        {"observed_at": datetime(2026, 11, 25)},
        {"history_start": batch.history_end + timedelta(days=1)},
        {"history_end": batch.history_end - timedelta(days=1)},
        {"transactions": batch.transactions * 34},
    ]:
        with pytest.raises(ProviderError) as error:
            replace(batch, **changes)
        assert error.value.code == ErrorCode.INVALID_RESPONSE


@pytest.mark.parametrize("limit", [True, 0, 101, 1.5, "2"])
def test_paging_bounds(limit):
    with pytest.raises(ProviderError):
        PageRequest(limit)


def test_registry_fails_closed_without_live_fallback(provider_context):
    registry = ProviderRegistry()
    with pytest.raises(ProviderError) as error:
        registry.resolve(provider_context.namespace)
    assert error.value.code == ErrorCode.UNSUPPORTED
    for provider, environment in [("plaid", "sandbox"), ("mock", "production")]:
        with pytest.raises(ProviderError):
            registry.register(provider, environment, MockProvider())
    registry.register("mock", "synthetic", MockProvider())
    with pytest.raises(ProviderError):
        registry.register("mock", "synthetic", MockProvider())
