"""Current Owner recurrence and protected reviews, without public transport/jobs."""

import json
from dataclasses import asdict, dataclass, replace
from datetime import date, datetime, timedelta
from typing import Any, Literal, cast
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialValidation
from fincopilot_financial_domain.metric_readiness import MetricProfile
from fincopilot_financial_domain.quality import aware
from fincopilot_financial_domain.recurring_series import (
    Candidate,
    DetectionReport,
    DetectionRequest,
    RecurringHint,
    SeriesCoverage,
    detect,
)
from pydantic import Field, StrictBool, model_validator

from fincopilot_api import economic_contributions, income_cashflow
from fincopilot_api.analytics_read_context import AnalyticsReadContext, reader_scalar
from fincopilot_api.analytics_scope import (
    OwnerSelection,
    current_owner,
    digest,
    scalar,
    select_owner,
)
from fincopilot_api.contracts import ApiModel, UtcDatetime
from fincopilot_api.tenancy import VerifiedTenantTransaction

Cadence = Literal["weekly", "biweekly", "semimonthly", "monthly", "quarterly", "annual"]
State = Literal[
    "inferred", "needs_review", "possibly_inactive", "confirmed", "paused", "dismissed", "ended"
]


class SeriesView(ApiModel):
    id: UUID
    tenant_id: UUID
    workspace_id: UUID
    account_id: UUID
    key: str
    state: State
    effective_state: State
    revision: int
    evidence_revision: str
    current_evidence_revision: str
    candidate: dict[str, Any]
    override: dict[str, Any]
    created_at: UtcDatetime
    updated_at: UtcDatetime


class SeriesReview(ApiModel):
    expected_revision: int = Field(strict=True, ge=1, le=2_147_483_645)
    evidence_revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    request_id: UUID
    state: Literal["confirmed", "paused", "dismissed", "ended"]
    confirmed: StrictBool = True
    cadence: Cadence | None = None
    amount_minor: str | None = Field(default=None, pattern=r"^[1-9][0-9]{0,18}$")
    expected_start: date | None = None
    expected_end: date | None = None

    @model_validator(mode="after")
    def bounded(self) -> "SeriesReview":
        if (
            self.amount_minor is not None
            and int(self.amount_minor) > 9_223_372_036_854_775_807
            or (self.expected_start is None) != (self.expected_end is None)
            or (
                self.expected_start is not None
                and self.expected_end is not None
                and self.expected_start > self.expected_end
            )
        ):
            raise ValueError("Invalid recurring review range")
        return self

    def decision(self) -> dict[str, Any]:
        value = self.model_dump(mode="json", exclude_none=True)
        patch = {
            key: value.pop(key)
            for key in ("cadence", "amount_minor", "expected_start", "expected_end")
            if key in value
        }
        return {**value, "override": patch}


class HistoryPage(ApiModel):
    items: list[dict[str, Any]]
    next_revision: int | None
    coverage: Literal["current_authorized", "source_incompatible"] = "current_authorized"


class SeriesPage(ApiModel):
    items: list[SeriesView]
    next_cursor: UUID | None


@dataclass(frozen=True, slots=True)
class OwnerRecurring:
    detection: DetectionReport
    items: tuple[SeriesView, ...]
    scope_key: str
    authority_revision: str
    revision: str
    evaluated_at: datetime
    truncated: bool


def _params(selection: OwnerSelection) -> dict[str, object]:
    return {"workspaces": list(selection.query.workspace_ids)}


async def _selected(context: AnalyticsReadContext, selection: OwnerSelection) -> OwnerSelection:
    selection = await current_owner(context, selection)
    if not 1 <= len(selection.account_ids) <= 25 or selection.query.basis != "account_activity":
        raise FinancialValidation("Select a bounded account-activity recurrence scope")
    return selection


def _visible(selection: OwnerSelection, value: SeriesView) -> SeriesView:
    if (
        value.account_id not in selection.account_ids
        or value.workspace_id not in selection.query.workspace_ids
    ):
        raise FinancialAccessDenied("Recurring series outside selected accounts")
    return value


async def snapshot(
    context: AnalyticsReadContext,
    selection: OwnerSelection,
    account: UUID,
    transactions: tuple[UUID, ...],
) -> dict[str, Any]:
    selection = await _selected(context, selection)
    if account not in selection.account_ids:
        raise FinancialAccessDenied("Recurring source outside selected accounts")
    value = await reader_scalar(
        context,
        "SELECT app.recurring_snapshot(CAST(:workspaces AS uuid[]),:account,CAST(:transactions AS uuid[]))",
        {**_params(selection), "account": account, "transactions": list(transactions)},
    )
    if not isinstance(value, dict):
        raise FinancialValidation("Invalid recurring source response")
    return value


def _candidate(value: Candidate, request: DetectionRequest) -> dict[str, Any]:
    raw = asdict(value)
    for field in ("typical_amount", "min_amount", "max_amount"):
        raw[field] = getattr(value, field).to_json()
    raw["period"] = {"start": request.start, "end_exclusive": request.end_exclusive}
    raw["evaluated_on"] = request.evaluated_on
    return cast(dict[str, Any], json.loads(json.dumps(raw, default=str)))


async def refresh(
    context: AnalyticsReadContext,
    selection: OwnerSelection,
    evaluated_at: datetime,
    *,
    profile: MetricProfile | None = None,
    reporting_date: date | None = None,
) -> OwnerRecurring:
    selection = await _selected(context, selection)
    aware(evaluated_at)
    if profile is not None and not isinstance(profile, MetricProfile):
        raise FinancialValidation("Invalid recurrence metric policy")
    if reporting_date is not None and type(reporting_date) is not date:
        raise FinancialValidation("Invalid trusted reporting date")
    window = await economic_contributions.contributions(context, selection)
    q = selection.query
    coverage = []
    for account in selection.account_ids:
        current = await select_owner(context, q.model_copy(update={"account_ids": (account,)}))
        values = tuple(
            value for value in window.items if value.record.posting.account_id == account
        )
        proofs, _ = await income_cashflow._readiness(
            context,
            current,
            evaluated_at,
            profile,
            values,
            window.truncated,
            ("gross_spending", "economic_income"),
        )
        for proof in proofs:
            coverage.append(SeriesCoverage(account, q.start, q.end_exclusive, proof))
        if values and values[0].record.posting.account_type in {"checking", "savings"}:
            proofs, _ = await income_cashflow._readiness(
                context,
                current,
                evaluated_at,
                profile,
                values,
                window.truncated,
                ("net_cash_movement",),
                cash_accounts=(account,),
            )
            coverage.extend(
                SeriesCoverage(account, q.start, q.end_exclusive, proof) for proof in proofs
            )
    # No workspace timezone is adopted implicitly. Without an explicit trusted
    # reporting date, use only an observed historical anchor and withhold any
    # elapsed-time inactivity assessment.
    anchor = max((value.record.posting.date for value in window.items), default=q.start)
    request = DetectionRequest(
        q.start,
        q.end_exclusive,
        reporting_date
        if reporting_date is not None
        else min(anchor, q.end_exclusive - timedelta(days=1)),
    )
    hints = []
    for value in window.items:
        raw_hint = await reader_scalar(
            context, "SELECT app.recurring_hint(:target)", {"target": value.record.posting.id}
        )
        if raw_hint is not None:
            hints.append(
                RecurringHint(
                    UUID(raw_hint["transaction_id"]),
                    raw_hint["source_revision"],
                    raw_hint["provider"],
                    raw_hint["rule_version"],
                    raw_hint["reference_revision"],
                )
            )
    detection = detect(window.items, request, tuple(coverage), hints=tuple(hints))
    if reporting_date is None:
        warnings = ("reporting_date_unconfigured", "inactive_assessment_withheld")
        detection = replace(
            detection,
            candidates=tuple(
                replace(
                    candidate,
                    evidence_revision=digest(candidate.evidence_revision, warnings),
                    status="needs_review"
                    if candidate.status == "possibly_inactive"
                    else candidate.status,
                    warnings=tuple(sorted(set(candidate.warnings + warnings))),
                )
                for candidate in detection.candidates
            ),
            warnings=tuple(sorted(set(detection.warnings + warnings))),
        )
    items = []
    for candidate in detection.candidates:
        source_proof = await snapshot(
            context, selection, candidate.account_id, candidate.transaction_ids
        )
        raw = await reader_scalar(
            context,
            "SELECT app.recurring_put(CAST(:workspaces AS uuid[]),:account,CAST(:transactions AS uuid[]),CAST(:candidate AS jsonb),:evidence)",
            {
                **_params(selection),
                "account": candidate.account_id,
                "transactions": list(candidate.transaction_ids),
                "candidate": json.dumps(_candidate(candidate, request)),
                "evidence": source_proof["evidence_revision"],
            },
        )
        captured = _visible(selection, SeriesView.model_validate(raw))
        # Only this fresh, fully re-evaluated response can present an automatic
        # current detection state. Later get/list calls return captured evidence.
        if (
            captured.state in {"inferred", "possibly_inactive"}
            and captured.evidence_revision == captured.current_evidence_revision
        ):
            captured = captured.model_copy(update={"effective_state": captured.state})
        items.append(captured)
    await current_owner(context, selection)
    return OwnerRecurring(
        detection,
        tuple(items),
        selection.scope_key,
        selection.authority_revision,
        digest(
            "recurring-owner-v1",
            selection.scope_key,
            selection.authority_revision,
            window.revision,
            [asdict(value) for value in coverage],
            [value.model_dump(mode="json") for value in items],
        ),
        evaluated_at,
        window.truncated,
    )


async def get(
    context: VerifiedTenantTransaction, selection: OwnerSelection, identity: UUID
) -> SeriesView:
    selection = await _selected(context, selection)
    raw = await scalar(
        context,
        "SELECT app.recurring_read(CAST(:workspaces AS uuid[]),:id)",
        {**_params(selection), "id": identity},
    )
    return _visible(selection, SeriesView.model_validate(raw))


async def review(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    identity: UUID,
    decision: SeriesReview,
) -> SeriesView:
    selection = await _selected(context, selection)
    await get(context, selection, identity)
    if not isinstance(decision, SeriesReview) or not decision.confirmed:
        raise FinancialValidation("Explicit recurring decision required")
    raw = await scalar(
        context,
        "SELECT app.recurring_review(CAST(:workspaces AS uuid[]),:id,CAST(:decision AS jsonb))",
        {**_params(selection), "id": identity, "decision": json.dumps(decision.decision())},
    )
    return _visible(selection, SeriesView.model_validate(raw))


async def history(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    identity: UUID,
    after_revision: int = 0,
    limit: int = 25,
) -> HistoryPage:
    selection = await _selected(context, selection)
    await get(context, selection, identity)
    if (
        type(after_revision) is not int
        or after_revision < 0
        or type(limit) is not int
        or not 1 <= limit <= 25
    ):
        raise FinancialValidation("Invalid recurring history window")
    raw = await scalar(
        context,
        "SELECT app.recurring_history(CAST(:workspaces AS uuid[]),:id,:after,:limit)",
        {**_params(selection), "id": identity, "after": after_revision, "limit": limit},
    )
    return HistoryPage.model_validate(raw)


async def list_series(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    limit: int = 25,
    cursor: UUID | None = None,
) -> SeriesPage:
    selection = await _selected(context, selection)
    if (
        type(limit) is not int
        or not 1 <= limit <= 25
        or (cursor is not None and type(cursor) is not UUID)
    ):
        raise FinancialValidation("Invalid recurring series window")
    raw = await scalar(
        context,
        "SELECT app.recurring_list(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),:limit,:cursor)",
        {
            **_params(selection),
            "accounts": list(selection.account_ids),
            "limit": limit,
            "cursor": cursor,
        },
    )
    page = SeriesPage.model_validate(raw)
    for value in page.items:
        _visible(selection, value)
    return page
