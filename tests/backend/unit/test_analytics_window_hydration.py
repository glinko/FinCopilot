"""Bounded header pruning only; PostgreSQL authorization remains integration-tested."""

from dataclasses import replace
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from fincopilot_api import analytics_scope as analytics
from fincopilot_api import economic_contributions
from fincopilot_api.finance_contracts import MoneyValue
from fincopilot_api.tenancy import TenantScope, VerifiedTenantTransaction, _Lifetime
from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialConflict
from test_financial_history import record

TENANT = UUID(int=200)
WORKSPACE = UUID(int=100)
ACCOUNT = UUID(int=42)
PROOF = "a" * 64


def header(identity=1, **patch):
    return {
        "id": UUID(int=identity),
        "tenant_id": TENANT,
        "account_id": ACCOUNT,
        "source_workspace_id": WORKSPACE,
        "source_revision": 1,
        "classification_revision": 0,
        "allocation_revision": 0,
        "allocation_state": "unresolved",
        "current_version_id": UUID(int=identity),
        "transaction_date": date(2026, 12, 7),
        "status": "posted",
        "currency": "USD",
        "currency_exponent": 2,
        **patch,
    }


def financial(row):
    value = record()
    amount = MoneyValue(
        amount_minor="-9007199254740993", currency=row["currency"], currency_exponent=2
    )
    return value.model_copy(
        update={
            "transaction": value.transaction.model_copy(
                update={
                    "tenant_id": TENANT,
                    "id": row["id"],
                    "account_id": row["account_id"],
                    "source_workspace_id": row["source_workspace_id"],
                    "transaction_date": row["transaction_date"],
                    "status": row["status"],
                    "amount": amount,
                    "source_amount": amount,
                }
            ),
            "enrichment_access": "unavailable",
            "enrichment_status": "unknown",
        }
    )


@pytest.fixture
def arrange(monkeypatch):
    def setup(rows, **query_patch):
        scope = TenantScope(UUID(int=300), TENANT, 1, 1, "tenant_user")
        query = analytics.AnalyticsQuery(
            view="unified",
            workspace_ids=(WORKSPACE,),
            start=date(2026, 12, 1),
            end_exclusive=date(2027, 1, 1),
            **query_patch,
        )
        selection = analytics.OwnerSelection(query, scope, (ACCOUNT,), PROOF, PROOF)

        async def execute(statement, params):
            after = params["cursor"]
            selected = [row for row in rows if after is None or row["id"] > after][
                : params["limit"]
            ]
            return SimpleNamespace(mappings=lambda: SimpleNamespace(all=lambda: selected))

        session = SimpleNamespace(
            execute=AsyncMock(side_effect=execute), in_transaction=lambda: True
        )
        context = VerifiedTenantTransaction(session, scope, _Lifetime())
        current = AsyncMock(return_value=selection)
        monkeypatch.setattr(analytics, "current_owner", current)
        monkeypatch.setattr(economic_contributions, "current_owner", current)
        hydrate = AsyncMock(
            side_effect=lambda _context, _scope, identity: financial(
                next(row for row in rows if row["id"] == identity)
            )
        )
        monkeypatch.setattr(analytics.financial_history, "record", hydrate)
        return context, selection, hydrate

    return setup


@pytest.mark.parametrize(
    "patch,query_patch,eligible",
    [
        ({"transaction_date": date(2026, 12, 1)}, {}, True),
        ({"transaction_date": date(2026, 11, 30)}, {}, False),
        ({"transaction_date": date(2027, 1, 1)}, {}, False),
        ({"currency": "EUR"}, {"currency": "USD"}, False),
        ({"currency": "EUR"}, {}, True),
        ({"status": "pending"}, {}, False),
        ({"status": "pending"}, {"include_pending": True}, True),
        ({"status": "removed"}, {"include_pending": True}, False),
        ({"account_id": UUID(int=43)}, {}, False),
    ],
)
async def test_only_exactly_eligible_current_headers_are_hydrated(
    arrange, patch, query_patch, eligible
):
    context, selection, hydrate = arrange([header(**patch)], **query_patch)
    window = await analytics.owner_records(context, selection)
    assert hydrate.await_count == int(eligible)
    assert len(window.items) == len(window.evidence) == int(eligible)
    if eligible:
        assert window.items[0].transaction.amount.amount_minor == "-9007199254740993"
        assert window.items[0].purpose.purpose == "unknown"
        assert window.items[0].enrichment_access == "unavailable"


async def test_missing_current_version_fails_closed_before_hydration(arrange):
    context, selection, hydrate = arrange([header(current_version_id=None)])
    with pytest.raises(FinancialAccessDenied):
        await analytics.owner_records(context, selection)
    hydrate.assert_not_awaited()


async def test_filtered_empty_page_keeps_header_cursor_and_source_scope(arrange):
    rows = [header(index, transaction_date=date(2026, 11, 1)) for index in range(1, 27)]
    context, selection, hydrate = arrange(rows)
    window = await analytics.owner_records(context, selection)
    assert window.items == window.evidence == ()
    assert window.next_cursor == UUID(int=25)
    assert window.coverage == "bounded_local_window"
    hydrate.assert_not_awaited()
    statement, params = context.session.execute.call_args.args
    assert params["limit"] == 26
    assert params["workspaces"] == [WORKSPACE]
    assert params["accounts"] == [ACCOUNT]
    assert "app.reconciliation_excluded" in str(statement)
    assert "v.revision=h.source_revision" in str(statement)
    assert "v.source_workspace_id=h.source_workspace_id" in str(statement)
    assert "SECURITY DEFINER" not in str(statement)


async def test_contribution_scan_still_stops_at_four_header_pages(arrange):
    rows = [header(index, transaction_date=date(2026, 11, 1)) for index in range(1, 102)]
    context, selection, hydrate = arrange(rows)
    window = await economic_contributions.contributions(context, selection)
    assert window.items == ()
    assert window.truncated is True
    assert context.session.execute.await_count == 4
    assert [call.args[1]["cursor"] for call in context.session.execute.await_args_list] == [
        None,
        UUID(int=25),
        UUID(int=50),
        UUID(int=75),
    ]
    hydrate.assert_not_awaited()


async def test_hydrated_current_facts_are_rechecked_after_header_pruning(arrange):
    row = header()
    context, selection, hydrate = arrange([row])
    changed = financial({**row, "status": "removed"})
    hydrate.side_effect = None
    hydrate.return_value = changed
    window = await analytics.owner_records(context, selection)
    hydrate.assert_awaited_once()
    assert window.items == window.evidence == ()


@pytest.mark.parametrize(
    "field", ["source_revision", "classification_revision", "allocation_revision"]
)
async def test_excluded_header_revision_changes_invalidate_window_cache(arrange, field):
    row = header(transaction_date=date(2026, 11, 1))
    context, selection, hydrate = arrange([row])
    saved = await analytics.owner_records(context, selection)
    row[field] += 1
    fresh = await analytics.owner_records(context, selection)
    assert fresh.revision != saved.revision
    assert fresh.cache_key != saved.cache_key
    with pytest.raises(FinancialConflict):
        await analytics.validate_owner_cache(context, selection, saved)
    hydrate.assert_not_awaited()


async def test_old_window_digest_cannot_be_delivered_as_current_cache(arrange):
    context, selection, _ = arrange([header()])
    current = await analytics.owner_records(context, selection)
    old_revision = analytics.digest(
        "owner-window-v1",
        selection.scope_key,
        None,
        25,
        [item.model_dump(mode="json") for item in current.items],
        None,
    )
    old = replace(
        current,
        revision=old_revision,
        cache_key=analytics.digest("owner-cache-v1", selection.scope_key, old_revision, None, 25),
    )
    with pytest.raises(FinancialConflict):
        await analytics.validate_owner_cache(context, selection, old)
