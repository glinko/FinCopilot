"""Current Owner period comparisons; no HTTP, cache or caller completeness proof."""

from dataclasses import asdict, dataclass
from datetime import datetime
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialConflict, FinancialValidation
from fincopilot_financial_domain.metric_readiness import MetricProfile
from fincopilot_financial_domain.period_trends import (
    PeriodPair,
    PeriodSnapshot,
    TrendReport,
    compare,
)
from fincopilot_financial_domain.quality import aware
from fincopilot_financial_domain.spending_analytics import SpendingReport

from fincopilot_api import analytics_history, income_cashflow
from fincopilot_api.analytics_read_context import AnalyticsReadContext, require_reader
from fincopilot_api.analytics_scope import (
    AnalyticsQuery,
    OwnerSelection,
    current_owner,
    digest,
    select_owner,
)


@dataclass(frozen=True, slots=True)
class OwnerTrends:
    report: TrendReport
    scope_key: str
    authority_revision: str
    revision: str
    current_revision: str
    previous_revision: str
    evaluated_at: datetime
    current_source_revision: str
    previous_source_revision: str
    previous_scope_key: str
    previous_query: AnalyticsQuery
    rule_version: str = "period-trends-v1"


async def _snapshot(
    context: AnalyticsReadContext,
    selected: OwnerSelection,
    result: income_cashflow.OwnerCashflow,
) -> PeriodSnapshot:
    proofs = []
    for identity in selected.account_ids:
        actual = await analytics_history.current(context, identity)
        proofs.append((identity, actual.revision))
    # Income already invokes the identical P207 spending aggregator on the SAME
    # contributions, filters and actual readiness. Do not re-query or recalculate
    # a parallel authoritative spending engine for the comparison.
    spending = SpendingReport(
        result.income.request,
        tuple(group.spending for group in result.income.groups if group.spending is not None),
    )
    return PeriodSnapshot(
        spending,
        result.income,
        result.cash,
        selected.account_ids,
        tuple(proofs),
    )


async def owner(
    context: AnalyticsReadContext,
    selection: OwnerSelection,
    periods: PeriodPair,
    evaluated_at: datetime,
    *,
    profile: MetricProfile | None = None,
    purposes: frozenset[str] | None = None,
    purpose_workspaces: tuple[UUID, ...] | None = None,
) -> OwnerTrends:
    selection = await current_owner(context, selection)
    aware(evaluated_at)
    if not isinstance(periods, PeriodPair):
        raise FinancialValidation("Invalid comparison windows")
    q = selection.query
    if (q.start, q.end_exclusive) != (
        periods.current.start,
        periods.current.end_exclusive,
    ):
        raise FinancialValidation("Selected current period does not match comparison")
    previous_query = AnalyticsQuery.model_validate(
        {
            **q.model_dump(),
            "start": periods.previous.start,
            "end_exclusive": periods.previous.end_exclusive,
            # Pin the SAME current authorized canonical inventory, not whichever
            # accounts happen to have rows in the older window.
            "account_ids": selection.account_ids or None,
        }
    )
    previous_selection = await select_owner(context, previous_query)
    if (
        previous_selection.account_ids != selection.account_ids
        or previous_selection.authority_revision != selection.authority_revision
    ):
        raise FinancialConflict("Current comparison inventory changed")
    current_result = await income_cashflow.owner(
        context,
        selection,
        evaluated_at,
        profile=profile,
        purposes=purposes,
        purpose_workspaces=purpose_workspaces,
    )
    previous_result = await income_cashflow.owner(
        context,
        previous_selection,
        evaluated_at,
        profile=profile,
        purposes=purposes,
        purpose_workspaces=purpose_workspaces,
    )
    report = compare(
        await _snapshot(context, selection, current_result),
        await _snapshot(context, previous_selection, previous_result),
        periods,
    )
    await current_owner(context, selection)
    require_reader(context, selection.tenant)
    return OwnerTrends(
        report,
        selection.scope_key,
        selection.authority_revision,
        digest(
            "owner-period-trends-v1",
            selection.scope_key,
            selection.authority_revision,
            current_result.revision,
            previous_result.revision,
            profile.revision if profile else None,
            evaluated_at,
            asdict(report),
        ),
        current_result.revision,
        previous_result.revision,
        evaluated_at,
        current_result.source_revision,
        previous_result.source_revision,
        previous_selection.scope_key,
        previous_selection.query,
    )
