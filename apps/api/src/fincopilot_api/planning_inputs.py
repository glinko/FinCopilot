"""Current Owner planning decisions and calendar, without public transport."""

import re
from dataclasses import fields, is_dataclass, replace
from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID

from fincopilot_financial_domain import planning_inputs as domain
from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialValidation
from fincopilot_financial_domain.money import Money
from pydantic import Field, StrictBool, field_validator, model_validator

from fincopilot_api.analytics_read_context import AnalyticsReadContext, reader_scalar
from fincopilot_api.analytics_scope import OwnerSelection, current_owner, scalar
from fincopilot_api.contracts import ApiModel, UtcDatetime
from fincopilot_api.tenancy import VerifiedTenantTransaction


class MoneyInput(ApiModel):
    amount_minor: str = Field(pattern=r"^(0|[1-9][0-9]{0,18})$")
    currency: Literal["USD", "EUR"]
    currency_exponent: Literal[2] = 2

    def domain(self) -> Money:
        return Money(int(self.amount_minor), self.currency, self.currency_exponent)

    @model_validator(mode="after")
    def valid(self) -> "MoneyInput":
        self.domain()
        return self


class AmountInput(ApiModel):
    minimum: MoneyInput
    maximum: MoneyInput

    def domain(self) -> domain.AmountRange:
        return domain.AmountRange(self.minimum.domain(), self.maximum.domain())


class DueInput(ApiModel):
    start: date
    end: date

    @field_validator("start", "end", mode="before")
    @classmethod
    def date_only(cls, value: Any) -> Any:
        if type(value) is not date and (
            type(value) is not str or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value) is None
        ):
            raise ValueError("Explicit date-only occurrence bounds required")
        return value

    def domain(self) -> domain.DateRange:
        return domain.DateRange(self.start, self.end)


class CoverageInput(ApiModel):
    accounts: StrictBool | None
    obligations: StrictBool | None
    essential_spending: StrictBool | None

    def domain(self) -> domain.Coverage:
        return domain.Coverage(self.accounts, self.obligations, self.essential_spending)


class ReserveInput(ApiModel):
    id: UUID
    amount: MoneyInput
    mode: Literal["minimum_floor", "incremental", "already_excluded"]
    covers: tuple[UUID, ...] = Field(default=(), max_length=100)
    purpose: Literal["emergency", "operating", "tax", "goal", "other"] = "other"

    def domain(self) -> domain.Reserve:
        return domain.Reserve(self.id, self.amount.domain(), self.mode, self.covers, self.purpose)


class PlanInput(ApiModel):
    workspace_id: UUID
    account_ids: tuple[UUID, ...] = Field(min_length=1, max_length=25)
    currency: Literal["USD", "EUR"]
    currency_exponent: Literal[2] = 2
    start: date
    end_exclusive: date
    reserves: tuple[ReserveInput, ...] | None = Field(default=None, max_length=25)
    coverage: CoverageInput

    @field_validator("start", "end_exclusive", mode="before")
    @classmethod
    def date_only(cls, value: Any) -> Any:
        if type(value) is not date and (
            type(value) is not str or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value) is None
        ):
            raise ValueError("Explicit date-only planning bounds required")
        return value

    def domain(self) -> domain.PlanningInput:
        return domain.PlanningInput(
            self.workspace_id,
            self.account_ids,
            self.currency,
            self.currency_exponent,
            self.start,
            self.end_exclusive,
            None if self.reserves is None else tuple(item.domain() for item in self.reserves),
            self.coverage.domain(),
        )

    @model_validator(mode="after")
    def valid(self) -> "PlanInput":
        self.domain()
        return self


class WriteDecision(ApiModel):
    expected_revision: int = Field(strict=True, ge=0, le=2_147_483_645)
    request_id: UUID
    evidence_revision: str = Field(pattern=r"^[a-f0-9]{64}$")
    confirmed: StrictBool = True


class PlanDecision(WriteDecision):
    id: UUID


class SettlementDecision(WriteDecision):
    transaction_id: UUID | None
    source_revision: int | None = Field(default=None, strict=True, ge=1)

    @model_validator(mode="after")
    def paired(self) -> "SettlementDecision":
        if (self.transaction_id is None) != (self.source_revision is None):
            raise ValueError("Source revision must accompany a settlement reference")
        return self


class OccurrenceInput(ApiModel):
    id: UUID
    account_id: UUID
    kind: Literal["bill", "essential_spending", "debt_payment", "expected_income"]
    amount: AmountInput | None
    due: DueInput | None
    state: Literal["confirmed", "dismissed"] = "confirmed"
    origin: Literal["manual", "recurring"] = "manual"
    series_id: UUID | None = None

    def domain(self, state: domain.State | None = None) -> domain.Occurrence:
        return domain.Occurrence(
            self.id,
            self.account_id,
            self.kind,
            None if self.amount is None else self.amount.domain(),
            None if self.due is None else self.due.domain(),
            self.state if state is None else state,
            self.origin,
            self.series_id,
        )

    @model_validator(mode="after")
    def valid(self) -> "OccurrenceInput":
        self.domain()
        return self


class PlanView(ApiModel):
    id: UUID
    tenant_id: UUID
    workspace_id: UUID
    owner_id: UUID
    account_ids: tuple[UUID, ...]
    currency: str
    inputs: PlanInput
    revision: int
    effective_state: Literal["confirmed", "needs_review"]
    current_evidence_revision: str
    created_at: UtcDatetime
    updated_at: UtcDatetime


class OccurrenceView(OccurrenceInput):
    tenant_id: UUID
    plan_id: UUID
    workspace_id: UUID
    revision: int
    effective_state: domain.State
    series_revision: int | None
    settlement_id: UUID | None
    settlement: dict[str, Any] | None
    reason: str | None
    current_evidence_revision: str
    created_at: UtcDatetime
    updated_at: UtcDatetime


class OccurrencePage(ApiModel):
    items: list[OccurrenceView]
    next_cursor: UUID | None


class CalendarView(ApiModel):
    inputs: PlanInput
    items: list[OccurrenceView]
    prepared: dict[str, Any]
    plan_revision: int
    evidence_revision: str
    truncated: bool


def _json(value: Any) -> Any:
    if isinstance(value, Money):
        return value.to_json()
    if isinstance(value, (date, datetime, UUID)):
        return str(value)
    if is_dataclass(value) and not isinstance(value, type):
        return {field.name: _json(getattr(value, field.name)) for field in fields(value)}
    if isinstance(value, (tuple, list)):
        return [_json(item) for item in value]
    return value


async def _selected(context: AnalyticsReadContext, selection: OwnerSelection) -> OwnerSelection:
    selection = await current_owner(context, selection)
    if len(selection.query.workspace_ids) != 1:
        raise FinancialValidation("Select one planning context")
    return selection


def _visible(selection: OwnerSelection, value: PlanInput) -> None:
    if value.workspace_id != selection.query.workspace_ids[0] or not set(value.account_ids) <= set(
        selection.account_ids
    ):
        raise FinancialAccessDenied("Planning context outside selected scope")


async def scope_revision(
    context: VerifiedTenantTransaction, selection: OwnerSelection, data: PlanInput
) -> str:
    selection = await _selected(context, selection)
    _visible(selection, data)
    value = await scalar(
        context,
        "SELECT app.planning_scope(:workspace,CAST(:accounts AS uuid[]),:currency)",
        {
            "workspace": data.workspace_id,
            "accounts": list(data.account_ids),
            "currency": data.currency,
        },
    )
    if not isinstance(value, str):
        raise FinancialValidation("Invalid planning authority response")
    return value


async def get_plan(
    context: AnalyticsReadContext, selection: OwnerSelection, identity: UUID
) -> PlanView:
    selection = await _selected(context, selection)
    raw = await reader_scalar(
        context,
        "SELECT app.planning_plan_read(:workspace,:id)",
        {"workspace": selection.query.workspace_ids[0], "id": identity},
    )
    value = PlanView.model_validate(raw)
    _visible(selection, value.inputs)
    return value


async def list_plans(
    context: VerifiedTenantTransaction, selection: OwnerSelection
) -> tuple[PlanView, ...]:
    selection = await _selected(context, selection)
    rows = await scalar(
        context,
        "SELECT coalesce(jsonb_agg(value ORDER BY value->>'id'),'[]'::jsonb) "
        "FROM app.planning_plan_list(:workspace) AS plans(value)",
        {"workspace": selection.query.workspace_ids[0]},
    )
    if not isinstance(rows, list):
        raise FinancialValidation("Invalid planning collection")
    result = []
    for raw in rows:
        value = PlanView.model_validate(raw)
        # An account/currency-filtered dashboard never receives another plan's body.
        if set(value.account_ids).issubset(selection.account_ids) and (
            selection.query.currency is None or value.currency == selection.query.currency
        ):
            _visible(selection, value.inputs)
            result.append(value)
    return tuple(result)


async def put_plan(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    data: PlanInput,
    decision: PlanDecision,
) -> PlanView:
    selection = await _selected(context, selection)
    _visible(selection, data)
    if not decision.confirmed:
        raise FinancialValidation("Explicit planning confirmation required")
    raw = await scalar(
        context,
        "SELECT app.planning_plan_put(:workspace,CAST(:data AS jsonb),CAST(:decision AS jsonb))",
        {
            "workspace": data.workspace_id,
            "data": data.model_dump_json(),
            "decision": decision.model_dump_json(),
        },
    )
    return PlanView.model_validate(raw)


async def get_occurrence(
    context: VerifiedTenantTransaction, selection: OwnerSelection, identity: UUID
) -> OccurrenceView:
    selection = await _selected(context, selection)
    raw = await scalar(
        context,
        "SELECT app.planning_occurrence_read(:workspace,:id)",
        {"workspace": selection.query.workspace_ids[0], "id": identity},
    )
    value = OccurrenceView.model_validate(raw)
    await get_plan(context, selection, value.plan_id)
    return value


async def put_occurrence(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    plan_id: UUID,
    data: OccurrenceInput,
    decision: WriteDecision,
) -> OccurrenceView:
    plan = await get_plan(context, selection, plan_id)
    if data.account_id not in plan.account_ids or not decision.confirmed:
        raise FinancialValidation("Explicit eligible occurrence required")
    raw = await scalar(
        context,
        "SELECT app.planning_occurrence_put(:workspace,:plan,CAST(:data AS jsonb),CAST(:decision AS jsonb))",
        {
            "workspace": plan.workspace_id,
            "plan": plan_id,
            "data": data.model_dump_json(),
            "decision": decision.model_dump_json(),
        },
    )
    return OccurrenceView.model_validate(raw)


async def settle(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    identity: UUID,
    decision: SettlementDecision,
) -> OccurrenceView:
    value = await get_occurrence(context, selection, identity)
    if not decision.confirmed:
        raise FinancialValidation("Explicit settlement review required")
    raw = await scalar(
        context,
        "SELECT app.planning_settle(:workspace,:id,CAST(:decision AS jsonb))",
        {"workspace": value.workspace_id, "id": identity, "decision": decision.model_dump_json()},
    )
    return OccurrenceView.model_validate(raw)


async def calendar(
    context: AnalyticsReadContext,
    selection: OwnerSelection,
    plan_id: UUID,
    evaluated_on: date,
) -> CalendarView:
    plan = await get_plan(context, selection, plan_id)
    values: list[OccurrenceView] = []
    cursor = None
    for _ in range(4):
        raw = await reader_scalar(
            context,
            "SELECT app.planning_list(:workspace,:plan,:limit,:cursor)",
            {"workspace": plan.workspace_id, "plan": plan_id, "limit": 25, "cursor": cursor},
        )
        page = OccurrencePage.model_validate(raw)
        values.extend(page.items)
        cursor = page.next_cursor
        if cursor is None:
            break
    prepared = domain.prepare(
        plan.inputs.domain(),
        tuple(value.domain(value.effective_state) for value in values),
        evaluated_on,
    )
    if cursor is not None or plan.effective_state != "confirmed":
        missing = set(prepared.missing_requirements)
        missing.add(
            "planning_occurrences_truncated" if cursor is not None else "planning_scope_changed"
        )
        prepared = replace(
            prepared, missing_requirements=tuple(sorted(missing)), readiness="not_ready"
        )
    return CalendarView(
        inputs=plan.inputs,
        items=values,
        prepared=_json(prepared),
        plan_revision=plan.revision,
        evidence_revision=plan.current_evidence_revision,
        truncated=cursor is not None,
    )


async def history(
    context: VerifiedTenantTransaction,
    selection: OwnerSelection,
    plan_id: UUID,
    after_revision: int = 0,
    limit: int = 25,
) -> dict[str, Any]:
    plan = await get_plan(context, selection, plan_id)
    if (
        type(after_revision) is not int
        or after_revision < 0
        or type(limit) is not int
        or not 1 <= limit <= 25
    ):
        raise FinancialValidation("Invalid planning history window")
    raw = await scalar(
        context,
        "SELECT app.planning_history(:workspace,:plan,:after,:limit)",
        {"workspace": plan.workspace_id, "plan": plan_id, "after": after_revision, "limit": limit},
    )
    if not isinstance(raw, dict):
        raise FinancialValidation("Invalid planning history response")
    return raw
