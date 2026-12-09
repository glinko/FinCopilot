"""Deterministic short-horizon cash planning, separate from predicted income."""

from dataclasses import dataclass
from datetime import date
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.planning_inputs import Occurrence, PlanningInput, prepare

VERSION = "baseline-liquidity-v1"


@dataclass(frozen=True, slots=True)
class CashAccount:
    """Current internal collector evidence; never an input from an HTTP caller."""

    account_id: UUID
    workspace_id: UUID
    available: Money | None
    observation_id: UUID | None
    missing_requirements: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if (
            type(self.account_id) is not UUID
            or type(self.workspace_id) is not UUID
            or (self.available is not None and not isinstance(self.available, Money))
            or (self.observation_id is not None and type(self.observation_id) is not UUID)
            or type(self.missing_requirements) is not tuple
            or any(type(value) is not str or not value for value in self.missing_requirements)
        ):
            raise FinancialValidation("Invalid current available-cash evidence")


@dataclass(frozen=True, slots=True)
class CashPath:
    estimate: Money
    reserve_shortfall: Money
    nominal_cash_shortfall: Money
    minimum_cash: Money
    minimum_headroom: Money
    minimum_headroom_date: date
    ending_cash: Money
    daily_allowance: Money
    income_assumptions: tuple[tuple[UUID, date, Money], ...] = ()


@dataclass(frozen=True, slots=True)
class LiquidityReport:
    inputs: PlanningInput
    metric_id: Literal["safe_to_spend_estimate", "business_unallocated_cash"]
    readiness: Literal["ready", "not_ready"]
    primary: CashPath | None
    conditional: CashPath | None
    starting_cash: Money | None
    reserve: Money | None
    missing_requirements: tuple[str, ...]
    conditional_missing: tuple[str, ...]
    observation_ids: tuple[UUID, ...]
    included_commitments: tuple[UUID, ...]
    excluded_accounts: tuple[UUID, ...]
    pending_policy: str = "available_cash_includes_reflected_holds_no_second_adjustment"
    rule_version: str = VERSION


def estimate(
    inputs: PlanningInput,
    occurrences: tuple[Occurrence, ...],
    cash: tuple[CashAccount, ...],
    evaluated_on: date,
    *,
    context_kind: Literal["personal", "household", "business"],
    include_confirmed_income: bool = False,
    missing_requirements: tuple[str, ...] = (),
) -> LiquidityReport:
    """Maximum outflow/earliest date; optional minimum inflow/latest date.

    Every event boundary, including the initial reserve floor, participates.
    Date-only input cannot establish intra-day ordering: outflows run first.
    """
    if (
        context_kind not in {"personal", "household", "business"}
        or type(include_confirmed_income) is not bool
    ):
        raise FinancialValidation("Select a single explicit liquidity context")
    prepared = prepare(inputs, occurrences, evaluated_on)
    if (
        type(cash) is not tuple
        or len(cash) > 25
        or any(not isinstance(value, CashAccount) for value in cash)
        or len({value.account_id for value in cash}) != len(cash)
        or {value.account_id for value in cash} != set(inputs.account_ids)
        or any(value.workspace_id != inputs.workspace_id for value in cash)
        or type(missing_requirements) is not tuple
        or any(type(value) is not str or not value for value in missing_requirements)
    ):
        raise FinancialValidation("Cash evidence must exactly match the planning scope")
    unit = Money(0, inputs.currency, inputs.currency_exponent)
    missing = set(prepared.missing_requirements + missing_requirements)
    starting = unit
    refs: list[UUID] = []
    excluded: list[UUID] = []
    for value in cash:
        if value.available is not None:
            unit.compatible(value.available)
        missing.update(value.missing_requirements)
        if value.available is None or value.observation_id is None:
            missing.add("known_available_cash_required")
        if value.missing_requirements or value.available is None or value.observation_id is None:
            excluded.append(value.account_id)
        else:
            starting += value.available
            refs.append(value.observation_id)
    if len(set(refs)) != len(refs):
        raise FinancialValidation("One balance observation cannot fund two cash accounts")
    # The stored owner decision cannot attest actual bank reserve reflection.
    if any(value.mode == "already_excluded" for value in inputs.reserves or ()):
        missing.add("excluded_reserve_reflection_unverified")
    reserve = (
        prepared.reserve_floor + prepared.incremental_reserve
        if prepared.reserve_floor is not None and prepared.incremental_reserve is not None
        else None
    )
    metric: Literal["safe_to_spend_estimate", "business_unallocated_cash"] = (
        "business_unallocated_cash" if context_kind == "business" else "safe_to_spend_estimate"
    )
    if missing or reserve is None:
        return LiquidityReport(
            inputs,
            metric,
            "not_ready",
            None,
            None,
            None,
            reserve,
            tuple(sorted(missing)),
            prepared.conditional_missing,
            tuple(sorted(refs)),
            tuple(value.id for value in prepared.outflows),
            tuple(sorted(excluded)),
        )

    def path(with_income: bool) -> CashPath:
        balance = starting
        minimum_cash = balance
        headroom = balance - reserve
        minimum_date = inputs.start
        events = []
        assumptions = []
        for value in prepared.outflows:
            assert value.amount is not None and value.due is not None
            events.append(
                (max(inputs.start, value.due.start), 0, value.id, unit - value.amount.maximum)
            )
        if with_income:
            for value in prepared.conditional_income:
                assert value.amount is not None and value.due is not None
                events.append((value.due.end, 1, value.id, value.amount.minimum))
                assumptions.append((value.id, value.due.end, value.amount.minimum))
        for day, _, _, amount in sorted(events):
            balance += amount
            if balance.amount_minor < minimum_cash.amount_minor:
                minimum_cash = balance
            current = balance - reserve
            if current.amount_minor < headroom.amount_minor:
                headroom, minimum_date = current, day

        def money(value: int) -> Money:
            return Money(value, unit.currency, unit.currency_exponent)

        available = max(0, headroom.amount_minor)
        return CashPath(
            money(available),
            money(max(0, -headroom.amount_minor)),
            money(max(0, -minimum_cash.amount_minor)),
            minimum_cash,
            headroom,
            minimum_date,
            balance,
            money(available // (inputs.end_exclusive - inputs.start).days),
            tuple(sorted(assumptions)),
        )

    return LiquidityReport(
        inputs,
        metric,
        "ready",
        path(False),
        path(True) if include_confirmed_income and not prepared.conditional_missing else None,
        starting,
        reserve,
        (),
        prepared.conditional_missing,
        tuple(sorted(refs)),
        tuple(value.id for value in prepared.outflows),
        (),
    )
