"""Explicit short-horizon planning inputs; no balance or spending estimate."""

from dataclasses import dataclass
from datetime import date
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.money import Money

Kind = Literal["bill", "essential_spending", "debt_payment", "expected_income"]
State = Literal["confirmed", "dismissed", "matched_pending", "settled", "needs_review"]


def _date(value: object) -> None:
    if type(value) is not date:
        raise FinancialValidation("Planning requires explicit date-only values")


def _ids(values: tuple[UUID, ...], minimum: int, maximum: int) -> None:
    if (
        type(values) is not tuple
        or not minimum <= len(values) <= maximum
        or any(type(value) is not UUID for value in values)
        or len(set(values)) != len(values)
    ):
        raise FinancialValidation("Invalid bounded planning identities")


@dataclass(frozen=True, slots=True)
class AmountRange:
    minimum: Money
    maximum: Money

    def __post_init__(self) -> None:
        if not isinstance(self.minimum, Money) or not isinstance(self.maximum, Money):
            raise FinancialValidation("Planning requires exact money")
        self.minimum.compatible(self.maximum)
        if not 0 < self.minimum.amount_minor <= self.maximum.amount_minor:
            raise FinancialValidation("Invalid positive planning amount range")


@dataclass(frozen=True, slots=True)
class DateRange:
    start: date
    end: date

    def __post_init__(self) -> None:
        _date(self.start)
        _date(self.end)
        if self.start > self.end:
            raise FinancialValidation("Invalid inclusive occurrence date range")


@dataclass(frozen=True, slots=True)
class Coverage:
    accounts: bool | None
    obligations: bool | None
    essential_spending: bool | None

    def __post_init__(self) -> None:
        for value in (self.accounts, self.obligations, self.essential_spending):
            if value is not None and type(value) is not bool:
                raise FinancialValidation("Coverage requires an explicit answer or unknown")


@dataclass(frozen=True, slots=True)
class Reserve:
    id: UUID
    amount: Money
    mode: Literal["minimum_floor", "incremental", "already_excluded"]
    covers: tuple[UUID, ...] = ()
    purpose: Literal["emergency", "operating", "tax", "goal", "other"] = "other"

    def __post_init__(self) -> None:
        if (
            type(self.id) is not UUID
            or not isinstance(self.amount, Money)
            or self.amount.amount_minor < 0
            or self.mode not in {"minimum_floor", "incremental", "already_excluded"}
            or self.purpose not in {"emergency", "operating", "tax", "goal", "other"}
        ):
            raise FinancialValidation("Invalid explicitly typed reserve")
        _ids(self.covers, 0, 100)
        if self.mode != "incremental" and self.covers:
            raise FinancialValidation("Only incremental reserves may cover obligations")


@dataclass(frozen=True, slots=True)
class PlanningInput:
    workspace_id: UUID
    account_ids: tuple[UUID, ...]
    currency: str
    currency_exponent: int
    start: date
    end_exclusive: date
    reserves: tuple[Reserve, ...] | None
    coverage: Coverage

    def __post_init__(self) -> None:
        if type(self.workspace_id) is not UUID or not isinstance(self.coverage, Coverage):
            raise FinancialValidation("Invalid planning context")
        _ids(self.account_ids, 1, 25)
        Money(0, self.currency, self.currency_exponent)
        _date(self.start)
        _date(self.end_exclusive)
        if not 1 <= (self.end_exclusive - self.start).days <= 30:
            raise FinancialValidation("Select a planning horizon of one to thirty days")
        if self.reserves is not None:
            if (
                type(self.reserves) is not tuple
                or len(self.reserves) > 25
                or any(not isinstance(item, Reserve) for item in self.reserves)
                or len({item.id for item in self.reserves}) != len(self.reserves)
                or sum(item.mode == "minimum_floor" for item in self.reserves) > 1
            ):
                raise FinancialValidation("Duplicate or conflicting reserve identities")
            for reserve in self.reserves:
                Money(0, self.currency, self.currency_exponent).compatible(reserve.amount)


@dataclass(frozen=True, slots=True)
class Occurrence:
    id: UUID
    account_id: UUID
    kind: Kind
    amount: AmountRange | None
    due: DateRange | None
    state: State = "confirmed"
    origin: Literal["manual", "recurring"] = "manual"
    series_id: UUID | None = None

    def __post_init__(self) -> None:
        if (
            type(self.id) is not UUID
            or type(self.account_id) is not UUID
            or self.kind not in {"bill", "essential_spending", "debt_payment", "expected_income"}
            or self.state
            not in {"confirmed", "dismissed", "matched_pending", "settled", "needs_review"}
            or self.origin not in {"manual", "recurring"}
            or (self.amount is not None and not isinstance(self.amount, AmountRange))
            or (self.due is not None and not isinstance(self.due, DateRange))
            or (self.origin == "recurring") != (self.series_id is not None)
            or (self.series_id is not None and type(self.series_id) is not UUID)
        ):
            raise FinancialValidation("Invalid explicitly confirmed occurrence")


@dataclass(frozen=True, slots=True)
class CalendarEntry:
    occurrence: Occurrence
    presentation: Literal[
        "confirmed_upcoming", "overdue_unmatched", "matched_pending", "settled", "needs_review"
    ]


@dataclass(frozen=True, slots=True)
class PreparedPlan:
    outflows: tuple[Occurrence, ...]
    conditional_income: tuple[Occurrence, ...]
    calendar: tuple[CalendarEntry, ...]
    reserve_floor: Money | None
    incremental_reserve: Money | None
    missing_requirements: tuple[str, ...]
    readiness: Literal["ready", "not_ready"]
    conditional_missing: tuple[str, ...] = ()
    estimate: None = None


def prepare(
    inputs: PlanningInput, occurrences: tuple[Occurrence, ...], evaluated_on: date
) -> PreparedPlan:
    """Prepare current explicit inputs without pretending to know starting cash.

    A matched bank posting is not proof it is reflected in available cash.
    Such occurrences are not scheduled a second time, and liquidity remains
    withheld until the later balance/timing consumer supplies actual evidence.
    """
    if not isinstance(inputs, PlanningInput):
        raise FinancialValidation("Explicit planning inputs required")
    _date(evaluated_on)
    if (
        type(occurrences) is not tuple
        or len(occurrences) > 100
        or any(not isinstance(item, Occurrence) for item in occurrences)
        or len({item.id for item in occurrences}) != len(occurrences)
    ):
        raise FinancialValidation("Invalid bounded occurrence collection")
    unit = Money(0, inputs.currency, inputs.currency_exponent)
    missing: set[str] = set()
    conditional_missing: set[str] = set()
    if evaluated_on != inputs.start:
        missing.add("planning_date_requires_review")
    for key in ("accounts", "obligations", "essential_spending"):
        if getattr(inputs.coverage, key) is not True:
            missing.add(key + "_coverage_unconfirmed")
    if inputs.reserves is None:
        missing.add("reserve_semantics_unknown")
    outflows: list[Occurrence] = []
    income: list[Occurrence] = []
    calendar: list[CalendarEntry] = []
    by_id = {item.id: item for item in occurrences}
    for item in occurrences:
        if item.account_id not in inputs.account_ids:
            raise FinancialValidation("Occurrence outside selected eligible accounts")
        if item.amount is not None:
            unit.compatible(item.amount.minimum)
        if item.state == "dismissed":
            continue
        if item.due is not None and item.due.start >= inputs.end_exclusive:
            continue
        if item.state in {"matched_pending", "settled"}:
            calendar.append(CalendarEntry(item, item.state))
            if item.kind != "expected_income":
                missing.add("cash_reflection_unverified")
            continue
        if item.state == "needs_review":
            (conditional_missing if item.kind == "expected_income" else missing).add(
                "occurrence_requires_review"
            )
            calendar.append(CalendarEntry(item, "needs_review"))
            continue
        target_missing = conditional_missing if item.kind == "expected_income" else missing
        if item.amount is None:
            target_missing.add("occurrence_amount_unknown")
        if item.due is None:
            target_missing.add("occurrence_date_unknown")
        if item.amount is None or item.due is None:
            calendar.append(CalendarEntry(item, "needs_review"))
            continue
        if item.kind == "expected_income":
            if item.due.end < evaluated_on:
                conditional_missing.add("income_date_requires_review")
            elif item.due.end < inputs.end_exclusive:
                income.append(item)
            else:
                conditional_missing.add("income_date_range_crosses_horizon")
        else:
            outflows.append(item)
        calendar.append(
            CalendarEntry(
                item,
                "overdue_unmatched" if item.due.end < evaluated_on else "confirmed_upcoming",
            )
        )
    floor = unit
    incremental = unit
    covered: set[UUID] = set()
    for reserve in inputs.reserves or ():
        if reserve.mode == "already_excluded":
            continue
        if reserve.mode == "minimum_floor":
            floor = reserve.amount
            continue
        overlap = unit
        for identity in reserve.covers:
            covered_item = by_id.get(identity)
            if identity in covered:
                missing.add("reserve_overlap_unresolved")
            covered.add(identity)
            if (
                covered_item is None
                or covered_item.kind == "expected_income"
                or covered_item.state != "confirmed"
                or covered_item.amount is None
                or covered_item.due is None
                or covered_item.due.start >= inputs.end_exclusive
            ):
                missing.add("reserve_overlap_unresolved")
                continue
            overlap += covered_item.amount.maximum
        incremental += Money(
            max(0, reserve.amount.amount_minor - overlap.amount_minor),
            unit.currency,
            unit.currency_exponent,
        )
    reserve_missing = inputs.reserves is None or "reserve_overlap_unresolved" in missing
    return PreparedPlan(
        tuple(outflows),
        tuple(income),
        tuple(
            sorted(
                calendar,
                key=lambda item: (
                    item.occurrence.due.start if item.occurrence.due else date.min,
                    item.occurrence.id,
                ),
            )
        ),
        None if reserve_missing else floor,
        None if reserve_missing else incremental,
        tuple(sorted(missing)),
        "not_ready" if missing else "ready",
        tuple(sorted(conditional_missing)),
    )
