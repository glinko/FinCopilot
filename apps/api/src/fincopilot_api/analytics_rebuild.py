"""Current-Owner canonical rebuilds and opaque, generation-bound checkpoints.

This coordinator requires an actual application authorization transaction. An
event hint or a stored checkpoint cannot construct one or authorize a worker.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from hmac import compare_digest
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialConflict, FinancialValidation
from fincopilot_financial_domain.insight_rules import RulePolicy
from fincopilot_financial_domain.metric_readiness import MetricProfile
from fincopilot_financial_domain.period_trends import PeriodPair
from fincopilot_financial_domain.quality import aware
from pydantic import ConfigDict, Field, model_validator

from fincopilot_api import analytics_invalidation as invalidation
from fincopilot_api import insight_rules
from fincopilot_api.analytics_scope import (
    AnalyticsQuery,
    OwnerSelection,
    current_owner,
    digest,
    require,
    select_owner,
)
from fincopilot_api.balance_analytics import ReportingCalendar
from fincopilot_api.contracts import ApiModel
from fincopilot_api.tenancy import VerifiedTenantTransaction


class RebuildRequest(ApiModel):
    """An optimistic request, never a reusable source or processing grant."""

    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    request_id: UUID
    query: AnalyticsQuery
    expected_generation: str = Field(pattern=r"^[a-f0-9]{64}$", strict=True)
    expected_authority_revision: str = Field(pattern=r"^[a-f0-9]{64}$", strict=True)

    @model_validator(mode="after")
    def account_activity(self) -> RebuildRequest:
        if self.query.basis != "account_activity":
            raise ValueError("Rebuild requires account activity")
        return self


@dataclass(frozen=True, slots=True)
class TrustedRebuildPolicy:
    """Server-owned inputs; no policy age, reporting date or timezone is inferred.

    The exact evaluation clock belongs to one attempt. A retry must reuse that
    captured clock and policy, rather than silently obtain a different result
    under the same request identity. A later HTTP/job adapter must persist its
    server-issued attempt metadata rather than accept a caller-supplied clock.
    """

    evaluated_at: datetime
    profile: MetricProfile | None = None
    reporting_date: date | None = None
    rules: RulePolicy | None = None
    periods: PeriodPair | None = None
    plan_id: UUID | None = None
    calendar: ReportingCalendar | None = None

    def __post_init__(self) -> None:
        aware(self.evaluated_at)
        if (
            (self.profile is not None and not isinstance(self.profile, MetricProfile))
            or (self.reporting_date is not None and type(self.reporting_date) is not date)
            or (self.rules is not None and not isinstance(self.rules, RulePolicy))
            or (self.periods is not None and not isinstance(self.periods, PeriodPair))
            or (self.plan_id is not None and type(self.plan_id) is not UUID)
            or (self.calendar is not None and not isinstance(self.calendar, ReportingCalendar))
            or (self.plan_id is not None and self.reporting_date is None)
        ):
            raise FinancialValidation("Invalid trusted rebuild policy")

    @property
    def revision(self) -> str:
        calendar = (
            {
                "version": self.calendar.version,
                "zone": str(self.calendar.zone),
                "workspaces": sorted(self.calendar.workspace_ids),
            }
            if self.calendar is not None
            else None
        )
        return digest(
            "owner-rebuild-policy-v1",
            self.evaluated_at.astimezone(timezone.utc).isoformat(),
            self.profile.revision if self.profile is not None else None,
            self.reporting_date,
            self.rules.revision if self.rules is not None else None,
            asdict(self.periods) if self.periods is not None else None,
            self.plan_id,
            calendar,
        )


@dataclass(frozen=True, slots=True)
class RebuildResult:
    """Fresh completed insights, or duplicate metadata with no financial payload."""

    request_id: UUID
    query_key: str
    scope_key: str
    authority_revision: str
    generation: str
    revision: str
    status: Literal["completed", "duplicate"]
    insights: insight_rules.OwnerInsights | None
    receipt: invalidation.InvalidationReceipt


async def _selected(context: VerifiedTenantTransaction, query: AnalyticsQuery) -> OwnerSelection:
    require(context)
    selected = await select_owner(context, query)
    if selected.query.basis != "account_activity" or not 1 <= len(selected.account_ids) <= 25:
        raise FinancialValidation("Select bounded account activity for rebuild")
    return selected


async def _snapshot(
    context: VerifiedTenantTransaction, selection: OwnerSelection
) -> invalidation.InvalidationSnapshot:
    value = await invalidation.snapshot_owner(context, selection.query.workspace_ids)
    if (
        value.tenant_id != selection.tenant.tenant_id
        or value.actor_id != selection.tenant.user_id
        or len(value.workspaces) != len(selection.query.workspace_ids)
        or {item.workspace_id for item in value.workspaces} != set(selection.query.workspace_ids)
        or not compare_digest(value.authority_revision, selection.authority_revision)
    ):
        raise FinancialConflict("Rebuild authority changed")
    return value


async def prepare(
    context: VerifiedTenantTransaction, query: AnalyticsQuery, request_id: UUID
) -> RebuildRequest:
    """Capture current optimistic bounds without granting or scheduling work."""
    if not isinstance(query, AnalyticsQuery) or type(request_id) is not UUID:
        raise FinancialValidation("Explicit rebuild query and request identity required")
    require(context)
    async with context.session.begin_nested():
        selected = await _selected(context, query)
        snapshot = await _snapshot(context, selected)
        await current_owner(context, selected)
        return RebuildRequest(
            request_id=request_id,
            query=selected.query,
            expected_generation=snapshot.revision,
            expected_authority_revision=selected.authority_revision,
        )


def _receipt(
    receipt: invalidation.InvalidationReceipt,
    request: RebuildRequest,
    selection: OwnerSelection,
    query_key: str,
) -> None:
    if (
        receipt.tenant_id != selection.tenant.tenant_id
        or receipt.actor_id != selection.tenant.user_id
        or receipt.request_id != request.request_id
        or not compare_digest(receipt.query_key, query_key)
        or not compare_digest(receipt.generation, request.expected_generation)
    ):
        raise FinancialValidation("Invalid rebuild checkpoint")


async def rebuild(
    context: VerifiedTenantTransaction,
    request: RebuildRequest,
    *,
    policy: TrustedRebuildPolicy,
) -> RebuildResult:
    """Refresh canonical derivations and publish only an exact current checkpoint.

    Metrics stay query-first. Only existing recurring/insight stores are changed;
    no money, source snapshots or saved response DTO enter the metadata receipt.
    The savepoint includes every derived write and checkpoint, so a late source,
    authority or generation failure cannot leave partially refreshed derivations.
    """
    if not isinstance(request, RebuildRequest) or not isinstance(policy, TrustedRebuildPolicy):
        raise FinancialValidation("Explicit rebuild request and trusted policy required")
    require(context)
    async with context.session.begin_nested():
        selected = await _selected(context, request.query)
        if policy.periods is not None and (
            policy.periods.current.start != selected.query.start
            or policy.periods.current.end_exclusive != selected.query.end_exclusive
        ):
            raise FinancialValidation("Rebuild comparison period differs from selected query")
        if policy.calendar is not None and not set(policy.calendar.workspace_ids) <= set(
            selected.query.workspace_ids
        ):
            raise FinancialValidation("Reporting calendar outside rebuild selection")
        snapshot = await _snapshot(context, selected)
        if not compare_digest(
            request.expected_authority_revision, selected.authority_revision
        ) or not compare_digest(request.expected_generation, snapshot.revision):
            raise FinancialConflict("Rebuild state changed")
        query_key = digest(
            "owner-rebuild-query-v1",
            selected.scope_key,
            selected.query.model_dump(mode="json"),
            policy.revision,
        )
        receipt = await invalidation.lookup_owner(
            context,
            selected.query.workspace_ids,
            query_key,
            snapshot.revision,
            request.request_id,
        )
        if receipt is not None and receipt.status != "duplicate":
            raise FinancialValidation("Invalid duplicate rebuild checkpoint")
        insights = None
        if receipt is None:
            # The canonical insight producer already invokes recurring refresh.
            # Calling it again would duplicate expensive source collection and
            # could mix independently captured candidate evidence.
            insights = await insight_rules.refresh(
                context,
                selected,
                policy.evaluated_at,
                profile=policy.profile,
                reporting_date=policy.reporting_date,
                policy=policy.rules,
                periods=policy.periods,
                plan_id=policy.plan_id,
                liquidity_calendar=policy.calendar,
            )
            if (
                insights.scope_key != selected.scope_key
                or insights.authority_revision != selected.authority_revision
                or insights.evaluated_at != policy.evaluated_at
            ):
                raise FinancialConflict("Rebuild evidence changed")
            await current_owner(context, selected)
            after = await _snapshot(context, selected)
            if not compare_digest(after.revision, snapshot.revision):
                raise FinancialConflict("Rebuild generation changed")
            revision = digest(
                "owner-rebuild-result-v1", query_key, snapshot.revision, insights.revision
            )
            receipt = await invalidation.complete_owner(
                context,
                selected.query.workspace_ids,
                query_key,
                snapshot.revision,
                revision,
                request.request_id,
            )
            if not compare_digest(receipt.revision, revision):
                raise FinancialConflict("Rebuild checkpoint changed")
        _receipt(receipt, request, selected, query_key)
        await current_owner(context, selected)
        final = await _snapshot(context, selected)
        if not compare_digest(final.revision, request.expected_generation):
            raise FinancialConflict("Rebuild generation changed")
        return RebuildResult(
            request.request_id,
            query_key,
            selected.scope_key,
            selected.authority_revision,
            snapshot.revision,
            receipt.revision,
            receipt.status,
            insights if receipt.status == "completed" else None,
            receipt,
        )
