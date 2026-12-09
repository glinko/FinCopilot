"""Real finite synthetic source data, independent of database coverage proofs."""

from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fincopilot_api.provider_namespace import NamespaceIdentity
from fincopilot_api.providers.contracts import (
    PageRequest,
    ProviderContext,
    ProviderTransaction,
    SyncRequest,
)
from fincopilot_api.providers.mock import DAY, MockDataset, MockProvider
from fincopilot_api.providers.mock_history import MockHistoryReader
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.models import SourceFacts
from fincopilot_financial_domain.money import Money


def dataset():
    rows = tuple(
        ProviderTransaction(
            "cash",
            f"monthly-{month}",
            SourceFacts(
                Money(-1599, "USD", 2),
                "debit_negative",
                date(2026, month, 15),
                merchant_name="Synthetic service",
            ),
        )
        for month in (8, 9, 10)
    )
    return MockDataset(
        rows, date(2026, 8, 1), date(2026, 11, 1), datetime(2026, 11, 1, 12, tzinfo=timezone.utc)
    )


async def connection(provider):
    context = ProviderContext(
        NamespaceIdentity(uuid4(), uuid4(), "mock", "synthetic", "finite"), uuid4()
    )
    await provider.create_profile(context)
    row = await provider.create_connection_session(context, "finite")
    return context, row.connection.external_id


async def test_default_mock_remains_same_three_record_one_day_source():
    provider = MockProvider()
    context, identifier = await connection(provider)
    result = await provider.sync_transactions(context, SyncRequest(identifier))
    assert len(result.transactions) == 3
    assert result.history_start == result.history_end == DAY
    assert result.snapshot_ref == "mock-snapshot-v1"


async def test_declared_finite_source_pages_and_attestation_bind_actual_source_interval():
    source = dataset()
    provider = MockProvider(dataset=source)
    context, identifier = await connection(provider)
    full = await provider.sync_transactions(context, SyncRequest(identifier, PageRequest(100)))
    first = await provider.sync_transactions(context, SyncRequest(identifier, PageRequest(2)))
    second = await provider.sync_transactions(
        context, SyncRequest(identifier, PageRequest(2, first.next_page))
    )
    assert first.transactions + second.transactions == source.transactions == full.transactions
    assert full.history_start == source.start
    assert full.history_end == source.end_exclusive - timedelta(days=1)
    assert full.observed_at == source.observed_at
    accounts = await provider.get_accounts(context, identifier)
    proof = MockHistoryReader.attest(full, first, accounts)
    assert proof is not None and proof.start == source.start
    assert proof.end_exclusive == source.end_exclusive
    assert [(x.external_id, x.records) for x in proof.account_counts] == [("cash", 3), ("euro", 0)]


def test_snapshot_identity_changes_with_declared_interval_clock_or_actual_record():
    source = dataset()
    different = replace(source.transactions[0], external_id="different")
    assert (
        len(
            {
                source.snapshot_ref,
                replace(source, start=date(2026, 7, 1)).snapshot_ref,
                replace(source, observed_at=source.observed_at + timedelta(hours=1)).snapshot_ref,
                replace(source, transactions=(different,) + source.transactions[1:]).snapshot_ref,
            }
        )
        == 4
    )


@pytest.mark.parametrize(
    "change", ["duplicate", "outside", "unknown_account", "currency", "too_many", "naive"]
)
def test_finite_source_rejects_invalid_inventory_bounds_or_clock(change):
    source = dataset()
    row = source.transactions[0]
    with pytest.raises(FinancialValidation):
        if change == "duplicate":
            replace(source, transactions=(row, row))
        elif change == "outside":
            replace(source, start=date(2026, 9, 1))
        elif change == "unknown_account":
            replace(source, transactions=(replace(row, account_id="unknown"),))
        elif change == "currency":
            replace(source, transactions=(replace(row, account_id="euro"),))
        elif change == "too_many":
            replace(
                source, transactions=tuple(replace(row, external_id=str(i)) for i in range(101))
            )
        else:
            replace(source, observed_at=source.observed_at.replace(tzinfo=None))
