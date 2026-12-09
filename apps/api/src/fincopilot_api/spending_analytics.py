"""Authorized source-bound spending; no HTTP, provider I/O, storage or access grant."""

from dataclasses import asdict, dataclass, replace
from datetime import datetime, timedelta
from typing import Literal, cast
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.metric_readiness import MetricProfile, MetricRequest, assess_metric
from fincopilot_financial_domain.quality import Request, aware
from fincopilot_financial_domain.spending_analytics import (
    SpendingReport,
    SpendingRequest,
    aggregate,
)

from fincopilot_api import data_quality, economic_contributions
from fincopilot_api.analytics_scope import (
    OwnerSelection,
    RecipientSelection,
    RecipientSummary,
    current_owner,
    digest,
    recipient_summary,
)
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_authorization import resolve_scope


@dataclass(frozen=True, slots=True)
class OwnerSpending:
    report: SpendingReport
    scope_key: str
    authority_revision: str
    revision: str
    source_revision: str
    evaluated_at: datetime
    rule_version: str = "spending-analytics-v1"


async def owner(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    evaluated_at: datetime,
    *,
    profile: MetricProfile | None = None,
    purposes: frozenset[str] | None = None,
    purpose_workspaces: tuple[UUID, ...] | None = None,
    period: Literal["day", "week", "month"] = "month",
) -> OwnerSpending:
    selection = await current_owner(context, selection)
    aware(evaluated_at)
    q = selection.query
    if q.basis not in {"account_activity", "economic_purpose"}:
        raise FinancialValidation("Spending requires an economic or account basis")
    if profile is not None and not isinstance(profile, MetricProfile):
        raise FinancialValidation("Invalid metric profile")
    if purposes is not None and (
        type(purposes) is not frozenset
        or not purposes
        or not purposes <= {"personal", "business", "unknown"}
    ):
        raise FinancialValidation("Invalid spending purpose filter")
    if purpose_workspaces is not None and (
        type(purpose_workspaces) is not tuple
        or not purpose_workspaces
        or any(type(value) is not UUID for value in purpose_workspaces)
        or len(set(purpose_workspaces)) != len(purpose_workspaces)
        or not set(purpose_workspaces) <= set(q.workspace_ids)
    ):
        raise FinancialValidation("Purpose targets must be selected Owner workspaces")
    request = SpendingRequest(
        q.start,
        q.end_exclusive,
        q.basis,
        period,
        (purpose_workspaces or q.workspace_ids)
        if q.basis == "economic_purpose"
        else purpose_workspaces,
        cast(tuple[Literal["personal", "business", "unknown"], ...], tuple(sorted(purposes)))
        if purposes
        else None,
    )
    # Current authority takes the existing reconciliation mutex and source locks.
    # Both producers run in the SAME verified tenant transaction and selection;
    # no caller-supplied completeness, age, history range or readiness is accepted.
    economic = await economic_contributions.contributions(context, selection)
    inputs = await data_quality._collect(
        context,
        await resolve_scope(context, "unified", list(q.workspace_ids)),
        Request(q.start, q.end_exclusive - timedelta(days=1), evaluated_at, "account_overview"),
        trusted_history=True,
        selected_accounts=selection.account_ids,
        currency=q.currency,
        include_pending=q.include_pending,
    )
    readiness = []
    for window in inputs.groups:
        first = window.accounts[0].evidence
        values = tuple(
            value
            for value in economic.items
            if value.record.posting.status == "posted"
            and (
                value.record.posting.amount.currency,
                value.record.posting.amount.currency_exponent,
            )
            == (first.currency, first.exponent)
        )
        bound = replace(
            window,
            economic_contributions=values,
            records_truncated=window.records_truncated or economic.truncated,
        )
        for metric in ("gross_spending", "spending_refunds", "net_spending"):
            readiness.append(
                assess_metric(
                    bound,
                    MetricRequest(metric, q.basis, q.start, q.end_exclusive, evaluated_at),
                    profile,
                )
            )
    report = aggregate(economic.items, request, tuple(readiness))
    context.require_scope(selection.tenant)
    return OwnerSpending(
        report,
        selection.scope_key,
        selection.authority_revision,
        digest(
            "owner-spending-v1",
            selection.scope_key,
            selection.authority_revision,
            economic.revision,
            inputs.revision,
            profile.revision if profile else None,
            evaluated_at,
            asdict(report),
        ),
        economic.revision,
        evaluated_at,
    )


async def recipient(
    context: VerifiedTenantTransaction,
    selection: RecipientSelection,
) -> RecipientSummary:
    """Current eight-field grants only; no Owner collection or inferred category."""
    return await recipient_summary(context, selection)
