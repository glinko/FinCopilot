"""Current Owner insight production and protected lifecycle, without transport."""

import json
from dataclasses import dataclass, replace
from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialValidation
from fincopilot_financial_domain.insight_rules import InsightBatch, RulePolicy, evaluate
from fincopilot_financial_domain.metric_readiness import MetricProfile
from fincopilot_financial_domain.period_trends import PeriodPair
from fincopilot_financial_domain.quality import aware
from pydantic import Field, StrictBool

from fincopilot_api import (
    economic_contributions,
    income_cashflow,
    liquidity,
    period_trends,
    planning_inputs,
    recurring_series,
)
from fincopilot_api.analytics_read_context import AnalyticsReadContext, reader_scalar
from fincopilot_api.analytics_scope import OwnerSelection, current_owner, digest, scalar
from fincopilot_api.balance_analytics import ReportingCalendar
from fincopilot_api.contracts import ApiModel, UtcDatetime
from fincopilot_api.telemetry.events import CURRENT
from fincopilot_api.tenancy import VerifiedTenantTransaction


class InsightView(ApiModel):
    id: UUID
    tenant_id: UUID
    workspace_ids: tuple[UUID, ...]
    account_ids: tuple[UUID, ...]
    scope_key: str
    key: str
    rule_id: str
    state: Literal["active", "dismissed", "resolved"]
    effective_state: Literal["active", "dismissed", "resolved", "invalidated"]
    revision: int
    facts_revision: str
    evidence_revision: str
    current_evidence_revision: str
    period_start: date
    period_end_exclusive: date
    content: dict[str, Any]
    created_at: UtcDatetime
    updated_at: UtcDatetime
    feedback: Literal["helpful", "not_helpful"] | None = None
    reviewed: bool = False


class InsightDismiss(ApiModel):
    expected_revision: int = Field(strict=True, ge=1, le=2_147_483_645)
    evidence_revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    request_id: UUID
    confirmed: StrictBool = True


class InsightPage(ApiModel):
    items: list[InsightView]
    next_cursor: UUID | None


class InsightFeedback(InsightDismiss):
    action: Literal["helpful", "not_helpful", "reviewed"]


class InsightHistory(ApiModel):
    items: list[dict[str, Any]]
    next_revision: int | None
    coverage: Literal["current_authorized", "source_incompatible", "captured_requires_refresh"]


@dataclass(frozen=True, slots=True)
class OwnerInsights:
    batch: InsightBatch
    items: tuple[InsightView, ...]
    scope_key: str
    authority_revision: str
    revision: str
    evaluated_at: datetime
    truncated: bool


def _params(selection: OwnerSelection) -> dict[str, object]:
    return {
        "workspaces": list(selection.query.workspace_ids),
        "accounts": list(selection.account_ids),
    }


def _identity_scope(selection: OwnerSelection) -> str:
    """Stable financial grouping, never the current authorization/cache token."""
    query = selection.query
    return digest(
        "insight-financial-identity-v1",
        selection.tenant.tenant_id,
        selection.tenant.user_id,
        query.view,
        query.workspace_ids,
        selection.account_ids,
        query.basis,
        query.currency,
        query.include_pending,
    )


async def _selected(context: AnalyticsReadContext, selection: OwnerSelection) -> OwnerSelection:
    selected = await current_owner(context, selection)
    if selected.query.basis != "account_activity" or not 1 <= len(selected.account_ids) <= 25:
        raise FinancialValidation("Select bounded account activity for insight evidence")
    return selected


def _visible(selection: OwnerSelection, raw: object) -> InsightView:
    value = InsightView.model_validate(raw)
    if (
        value.scope_key != _identity_scope(selection)
        or not set(value.account_ids) <= set(selection.account_ids)
        or not set(value.workspace_ids) <= set(selection.query.workspace_ids)
    ):
        raise FinancialAccessDenied("Insight outside selected financial scope")
    return value


async def _scope(
    context: AnalyticsReadContext,
    selection: OwnerSelection,
    start: date,
    end_exclusive: date,
) -> dict[str, Any]:
    raw = await reader_scalar(
        context,
        "SELECT app.insight_scope(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),:start,:end)",
        {**_params(selection), "start": start, "end": end_exclusive},
    )
    if not isinstance(raw, dict):
        raise FinancialValidation("Invalid current insight source proof")
    return raw


async def refresh(
    context: AnalyticsReadContext,
    selection: OwnerSelection,
    evaluated_at: datetime,
    *,
    profile: MetricProfile | None = None,
    reporting_date: date | None = None,
    policy: RulePolicy | None = None,
    periods: PeriodPair | None = None,
    plan_id: UUID | None = None,
    liquidity_calendar: ReportingCalendar | None = None,
) -> OwnerInsights:
    selection = await _selected(context, selection)
    aware(evaluated_at)
    if policy is not None and not isinstance(policy, RulePolicy):
        raise FinancialValidation("Invalid trusted insight policy")
    if plan_id is not None and (type(plan_id) is not UUID or reporting_date is None):
        raise FinancialValidation("Planning insights require an explicit plan and reporting date")
    calendar = (
        await planning_inputs.calendar(context, selection, plan_id, reporting_date)
        if plan_id is not None and reporting_date is not None
        else None
    )
    cash_plan = (
        await liquidity.owner(
            context, selection, plan_id, evaluated_at, profile=profile, calendar=liquidity_calendar
        )
        if plan_id is not None
        else None
    )
    income = (
        await income_cashflow.owner(context, selection, evaluated_at, profile=profile)
        if policy is not None and policy.observation is not None
        else None
    )
    # The canonical producer supplies actual facts and current source/history
    # evidence. No HTTP model or a saved insight can attest completeness.
    recurring = await recurring_series.refresh(
        context, selection, evaluated_at, profile=profile, reporting_date=reporting_date
    )
    window = await economic_contributions.contributions(context, selection)
    views = {value.key: value for value in recurring.items}
    detection = replace(
        recurring.detection,
        candidates=tuple(
            value
            for value in recurring.detection.candidates
            if value.key in views and views[value.key].effective_state in {"inferred", "confirmed"}
        ),
    )
    readiness, _ = await income_cashflow._readiness(
        context,
        selection,
        evaluated_at,
        profile,
        window.items,
        window.truncated,
        ("gross_spending",),
    )
    trend = (
        await period_trends.owner(context, selection, periods, evaluated_at, profile=profile)
        if periods is not None
        else None
    )
    start = min(selection.query.start, periods.previous.start) if periods else selection.query.start
    end = (
        max(selection.query.end_exclusive, periods.current.end_exclusive)
        if periods
        else selection.query.end_exclusive
    )
    proof = await _scope(context, selection, start, end)
    truncated = window.truncated or recurring.truncated or bool(proof["truncated"])
    batch = evaluate(
        _identity_scope(selection),
        replace(detection, candidates=()) if truncated else detection,
        () if truncated else window.items,
        trends=trend.report if trend is not None and not truncated else None,
        policy=policy,
        readiness=readiness,
        occurrences=tuple(
            item.domain(item.effective_state)
            for item in calendar.items
            if str(item.id)
            in {entry["occurrence"]["id"] for entry in calendar.prepared["calendar"]}
        )
        if calendar is not None
        and not calendar.truncated
        and "planning_scope_changed" not in calendar.prepared["missing_requirements"]
        else (),
        reporting_date=reporting_date,
        income=income.income if income is not None and not truncated else None,
        unresolved_evidence=tuple(
            tuple(UUID(value) for value in group) for group in proof.get("unresolved_evidence", ())
        )
        if not truncated
        else (),
        liquidity=cash_plan.report if cash_plan is not None else None,
        liquidity_plan_id=cash_plan.plan_id if cash_plan is not None else None,
    )
    # A previously confirmed series is no longer a newly discovered candidate.
    batch = replace(
        batch,
        items=tuple(
            value
            for value in batch.items
            if not (
                value.rule_id == "recurring_payment_discovered"
                and views[dict(value.facts)["series_key"]].state == "confirmed"
            )
        ),
    )
    if truncated:
        batch = replace(
            batch,
            warnings=tuple(sorted(set(batch.warnings + ("insight_evidence_scope_truncated",)))),
        )
    if (
        cash_plan is not None
        and len(
            set(
                (
                    cash_plan.plan_id,
                    *cash_plan.report.observation_ids,
                    *cash_plan.report.included_commitments,
                )
            )
        )
        > 100
    ):
        batch = replace(batch, warnings=(*batch.warnings, "liquidity_evidence_scope_truncated"))
    items = []
    for item in batch.items:
        content = {
            **item.to_json(),
            "profile_revision": profile.revision if profile else None,
            "policy_revision": batch.policy_revision,
            "evaluated_at": evaluated_at.isoformat(),
        }
        raw = await reader_scalar(
            context,
            "SELECT app.insight_put(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),:start,:end,:scope,CAST(:content AS jsonb),:evidence)",
            {
                **_params(selection),
                "start": start,
                "end": end,
                "scope": _identity_scope(selection),
                "content": json.dumps(content),
                "evidence": proof["evidence_revision"],
            },
        )
        items.append(_visible(selection, raw))
    await reader_scalar(
        context,
        "SELECT app.insight_finish(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),:scope,CAST(:keys AS text[]),:start,:end,:evidence)",
        {
            **_params(selection),
            "scope": _identity_scope(selection),
            "keys": [value.key for value in batch.items],
            "start": start,
            "end": end,
            "evidence": proof["evidence_revision"],
        },
    )
    await current_owner(context, selection)
    return OwnerInsights(
        batch,
        tuple(items),
        selection.scope_key,
        selection.authority_revision,
        digest(
            "owner-insights-v1",
            selection.scope_key,
            proof["evidence_revision"],
            [value.model_dump(mode="json") for value in items],
            batch.policy_revision,
            evaluated_at,
        ),
        evaluated_at,
        truncated,
    )


async def _deliver(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    value: InsightView,
    evaluated_at: datetime | None,
    profile: MetricProfile | None,
) -> InsightView:
    if profile is not None and not isinstance(profile, MetricProfile):
        raise FinancialValidation("Invalid current insight readiness profile")
    if value.effective_state == "invalidated" or not value.content:
        return value
    # A saved calculation is not a current readiness assertion. Exact captured
    # facts are delivered only after the caller supplies its trusted evaluation
    # instant/profile and the actual readiness producer is re-executed.
    if value.rule_id != "data_quality_issue":
        # Revalidating one readiness window cannot establish a current two-period
        # comparison or per-account recurring inference. Refresh runs their real
        # complete producers; a captured read deliberately withholds the facts.
        return value.model_copy(update={"effective_state": "invalidated", "content": {}})
    valid = evaluated_at is not None and value.content.get("profile_revision") == (
        profile.revision if profile else None
    )
    age_seconds = None
    if evaluated_at is not None:
        aware(evaluated_at)
        captured_at = datetime.fromisoformat(value.content["evaluated_at"])
        valid = valid and evaluated_at >= captured_at
        if valid:
            age_seconds = (evaluated_at - captured_at).total_seconds()
    if valid and evaluated_at is not None:
        window = await economic_contributions.contributions(context, selection)
        readiness, _ = await income_cashflow._readiness(
            context,
            selection,
            evaluated_at,
            profile,
            window.items,
            window.truncated,
            ("gross_spending",),
        )
        if value.rule_id == "data_quality_issue":
            facts = value.content.get("facts", {})
            valid = any(
                proof.metric_id == facts.get("metric_id")
                and proof.status == facts.get("status")
                and ",".join(sorted(proof.missing_requirements)) == facts.get("reasons")
                and (proof.currency or "unavailable") == facts.get("currency")
                for proof in readiness
            )
        else:
            valid = bool(readiness) and all(
                proof.comparison_eligible and not proof.missing_requirements for proof in readiness
            )
    if valid and age_seconds is not None and (span := CURRENT.get()) is not None:
        span.telemetry.projections.observe_age(age_seconds)
    return (
        value
        if valid
        else value.model_copy(update={"effective_state": "invalidated", "content": {}})
    )


async def get(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    identity: UUID,
    *,
    evaluated_at: datetime | None = None,
    profile: MetricProfile | None = None,
) -> InsightView:
    selection = await _selected(context, selection)
    raw = await scalar(
        context,
        "SELECT app.insight_read(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),:id)",
        {**_params(selection), "id": identity},
    )
    return await _deliver(context, selection, _visible(selection, raw), evaluated_at, profile)


async def dismiss(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    identity: UUID,
    decision: InsightDismiss,
    *,
    evaluated_at: datetime | None = None,
    profile: MetricProfile | None = None,
) -> InsightView:
    selection = await _selected(context, selection)
    if not isinstance(decision, InsightDismiss) or not decision.confirmed:
        raise FinancialValidation("Explicit insight dismissal required")
    raw = await scalar(
        context,
        "SELECT app.insight_dismiss(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),:id,CAST(:decision AS jsonb))",
        {
            **_params(selection),
            "id": identity,
            "decision": json.dumps(decision.model_dump(mode="json")),
        },
    )
    return await _deliver(context, selection, _visible(selection, raw), evaluated_at, profile)


async def feedback(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    identity: UUID,
    decision: InsightFeedback,
    *,
    evaluated_at: datetime | None = None,
    profile: MetricProfile | None = None,
) -> InsightView:
    selection = await _selected(context, selection)
    if not isinstance(decision, InsightFeedback) or not decision.confirmed:
        raise FinancialValidation("Explicit insight feedback required")
    raw = await scalar(
        context,
        "SELECT app.insight_feedback(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),:id,CAST(:decision AS jsonb))",
        {**_params(selection), "id": identity, "decision": decision.model_dump_json()},
    )
    return await _deliver(context, selection, _visible(selection, raw), evaluated_at, profile)


async def list_insights(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    limit: int = 25,
    cursor: UUID | None = None,
    *,
    evaluated_at: datetime | None = None,
    profile: MetricProfile | None = None,
) -> InsightPage:
    selection = await _selected(context, selection)
    if (
        type(limit) is not int
        or not 1 <= limit <= 25
        or (cursor is not None and type(cursor) is not UUID)
    ):
        raise FinancialValidation("Invalid bounded insight page")
    raw = await scalar(
        context,
        "SELECT app.insight_list(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),:scope,:limit,:cursor)",
        {
            **_params(selection),
            "scope": _identity_scope(selection),
            "limit": limit,
            "cursor": cursor,
        },
    )
    page = InsightPage.model_validate(raw)
    items = [
        await _deliver(
            context, selection, _visible(selection, value.model_dump()), evaluated_at, profile
        )
        for value in page.items
    ]
    return page.model_copy(update={"items": items})


async def history(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    identity: UUID,
    after_revision: int = 0,
    limit: int = 25,
    *,
    evaluated_at: datetime | None = None,
    profile: MetricProfile | None = None,
) -> InsightHistory:
    value = await get(context, selection, identity, evaluated_at=evaluated_at, profile=profile)
    if (
        type(after_revision) is not int
        or after_revision < 0
        or type(limit) is not int
        or not 1 <= limit <= 25
    ):
        raise FinancialValidation("Invalid bounded insight history")
    if value.effective_state == "invalidated":
        return InsightHistory(
            items=[],
            next_revision=None,
            coverage="source_incompatible"
            if value.evidence_revision != value.current_evidence_revision
            else "captured_requires_refresh",
        )
    raw = await scalar(
        context,
        "SELECT app.insight_history(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),:id,:after,:limit)",
        {**_params(selection), "id": identity, "after": after_revision, "limit": limit},
    )
    return InsightHistory.model_validate(raw)
