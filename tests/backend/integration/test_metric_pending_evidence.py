"""Actual pending collection is distinct from unavailable source coverage."""

from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import timedelta

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_readiness, analytics_scope, data_quality, finance
from fincopilot_api.initial_sync import BankPage
from fincopilot_api.providers.contracts import ProviderTransaction
from fincopilot_api.providers.mock import DAY, OBSERVED
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.metric_readiness import ClockRule, MetricProfile, MetricRule
from fincopilot_financial_domain.quality import Request
from test_analytics_history_proof import complete
from test_analytics_history_proof import trusted_history_source as trusted_history_source
from test_finance import facts
from test_finance import ledger as ledger
from test_initial_sync import execute_page, start

pytestmark = pytest.mark.integration
POLICY = MetricProfile(
    "independent-pending-synthetic",
    "test-v1",
    (
        MetricRule(
            "pending_activity",
            history=ClockRule(timedelta(hours=2), frozenset({"mock-bounded-snapshot-v1"})),
        ),
    ),
)


async def select(ledger, account, *, pending):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await analytics_scope.select_owner(
            context,
            analytics_scope.AnalyticsQuery(
                view="personal",
                workspace_ids=(ledger[3].id,),
                account_ids=(account.id,),
                start=DAY,
                end_exclusive=DAY + timedelta(days=1),
                basis="account_activity",
                currency="USD",
                include_pending=pending,
            ),
        )


async def evaluate(ledger, selected):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await analytics_readiness.evaluate_owner(
            context, selected, "pending_activity", OBSERVED + timedelta(minutes=1), profile=POLICY
        )


async def collected(ledger, selected, *, pending):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "workspace", [ledger[3].id])
        return await data_quality._collect(
            context,
            scope,
            Request(DAY, DAY, OBSERVED + timedelta(minutes=1), "account_overview"),
            trusted_history=True,
            selected_accounts=selected.account_ids,
            currency="USD",
            include_pending=pending,
        )


async def test_actual_complete_source_proves_known_empty_pending_window_only_when_selected(
    ledger, trusted_history_source
):
    _, _, accounts = trusted_history_source
    await complete(ledger, trusted_history_source)
    included = await select(ledger, accounts["cash"], pending=True)
    inputs = await collected(ledger, included, pending=True)
    assert len(inputs.groups) == 1
    assert inputs.groups[0].pending_records == ()
    assert len(inputs.groups[0].records) == 2
    result = await evaluate(ledger, included)
    assert result.status == "ready" and result.value is None
    assert result.groups[0].comparison_eligible is True
    assert "pending_evidence_unavailable" not in result.groups[0].missing_requirements
    excluded = await select(ledger, accounts["cash"], pending=False)
    uncollected = await collected(ledger, excluded, pending=False)
    assert uncollected.groups[0].pending_records is None
    hidden = await evaluate(ledger, excluded)
    assert hidden.status == "not_ready" and hidden.value is None
    assert "pending_not_selected" in hidden.groups[0].missing_requirements
    assert hidden.groups[0].comparison_eligible is False


async def test_actual_pending_rows_are_collected_without_fabricating_complete_source_proof(
    ledger, trusted_history_source
):
    selected, _, accounts = trusted_history_source

    @asynccontextmanager
    async def observations(_claim):
        class Reader:
            async def fetch(self, claim, cursor):
                assert cursor is None
                # Actual restricted commit/normalizer, explicitly UNATTESTED
                # synthetic source. Pending observations are not a new issuer.
                return BankPage(
                    (
                        ProviderTransaction(
                            "cash",
                            "metric-selected-pending",
                            replace(facts(-300), status="pending"),
                        ),
                        ProviderTransaction("cash", "metric-selected-posted", facts(-1000)),
                    ),
                    None,
                )

        yield Reader()

    hint = await start(ledger, selected)
    assert await execute_page(selected[1], hint, selected[2], observations) == "complete"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "workspace", [ledger[3].id])
        await finance.import_transaction(
            context,
            scope,
            ledger[9].id,
            "metric-unselected-pending",
            replace(facts(-700), status="pending"),
        )
    included = await select(ledger, accounts["cash"], pending=True)
    inputs = await collected(ledger, included, pending=True)
    assert len(inputs.groups) == 1
    assert len(inputs.groups[0].records) == 1  # Legacy posted collection retained.
    assert len(inputs.groups[0].pending_records) == 1  # Unselected card omitted.
    assert inputs.groups[0].accounts[0].evidence.history_status == "unknown"
    result = await evaluate(ledger, included)
    assert result.status == "unknown" and result.value is None
    assert "pending_evidence_unavailable" not in result.groups[0].missing_requirements
    assert "qualified_period_history" in result.groups[0].missing_requirements
    assert result.groups[0].observed_subset_available is True
    assert result.groups[0].comparison_eligible is False
    excluded = await select(ledger, accounts["cash"], pending=False)
    old = await collected(ledger, excluded, pending=False)
    assert len(old.groups[0].records) == 1 and old.groups[0].pending_records is None
    assert (await evaluate(ledger, excluded)).status == "not_ready"
