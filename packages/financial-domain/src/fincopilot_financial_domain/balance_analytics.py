"""Qualified current balances and actual historical observations, never cash plans.

The server supplies current canonical accounts and selected-source observations
under live financial authority. These typed values are not bearer grants. Neither
credit capacity, transaction history nor a missing observation creates cash.
"""

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.metric_readiness import MetricReadiness
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.quality import Status, aware

RULE = "balance-analytics-v1"
ORIGINS = frozenset({"provider_record_instant", "mock_balance_observation_v1"})
METRICS = frozenset(
    {
        "observed_cash_current",
        "observed_cash_available",
        "observed_liabilities",
        "observed_net_position",
    }
)
CASH = frozenset({"checking", "savings"})
DEBT = frozenset({"credit_card", "loan"})


@dataclass(frozen=True, slots=True)
class BalanceObservation:
    id: UUID
    current: Money | None
    available: Money | None
    observed_at: datetime | None
    recorded_at: datetime
    origin: Literal["provider_record_instant", "mock_balance_observation_v1"] | None = None
    rule_version: Literal["balance-v1"] | None = None
    source_key: str | None = None

    def __post_init__(self) -> None:
        if (
            type(self.id) is not UUID
            or (self.current is not None and not isinstance(self.current, Money))
            or (self.available is not None and not isinstance(self.available, Money))
            or (
                self.origin is not None
                and (type(self.origin) is not str or self.origin not in ORIGINS)
            )
            or (self.rule_version is not None and self.rule_version != "balance-v1")
            or (
                self.source_key is not None
                and (
                    type(self.source_key) is not str
                    or re.fullmatch(r"[a-f0-9]{64}", self.source_key) is None
                )
            )
        ):
            raise FinancialValidation("Invalid balance observation")
        aware(self.recorded_at)
        if self.observed_at is not None:
            aware(self.observed_at)
        if self.current is not None and self.available is not None:
            self.current.compatible(self.available)


@dataclass(frozen=True, slots=True)
class AccountBalances:
    account_id: UUID
    workspace_id: UUID
    account_type: str
    currency: str
    currency_exponent: int
    observations: tuple[BalanceObservation, ...] = ()
    history_truncated: bool = False

    def __post_init__(self) -> None:
        if (
            type(self.account_id) is not UUID
            or type(self.workspace_id) is not UUID
            or type(self.account_type) is not str
            or self.account_type not in CASH | DEBT | {"other"}
            or type(self.observations) is not tuple
            or len(self.observations) > 105
            or any(not isinstance(value, BalanceObservation) for value in self.observations)
            or type(self.history_truncated) is not bool
        ):
            raise FinancialValidation("Invalid canonical balance account")
        unit = Money(0, self.currency, self.currency_exponent)
        seen: dict[UUID, BalanceObservation] = {}
        for value in self.observations:
            if value.id in seen and seen[value.id] != value:
                raise FinancialValidation("Conflicting observation identity")
            seen[value.id] = value
            for money in (value.current, value.available):
                if money is not None:
                    unit.compatible(money)
            if self.account_type in DEBT and value.available is not None:
                raise FinancialValidation("Credit availability is not available cash")


@dataclass(frozen=True, slots=True)
class BalanceRequest:
    evaluated_at: datetime
    history_start: datetime | None = None
    history_end_exclusive: datetime | None = None

    def __post_init__(self) -> None:
        aware(self.evaluated_at)
        if (self.history_start is None) != (self.history_end_exclusive is None):
            raise FinancialValidation("Historical balance bounds must be paired")
        if self.history_start is not None and self.history_end_exclusive is not None:
            aware(self.history_start)
            aware(self.history_end_exclusive)
            if (
                not timedelta(0)
                < (
                    self.history_end_exclusive.astimezone(timezone.utc)
                    - self.history_start.astimezone(timezone.utc)
                )
                <= timedelta(days=3660)
            ):
                raise FinancialValidation("Invalid historical balance interval")


@dataclass(frozen=True, slots=True)
class BalanceMetric:
    metric_id: str
    observed: Money | None
    complete: Money | None
    status: Status
    known_accounts: int
    eligible_accounts: int
    missing_account_ids: tuple[UUID, ...]
    observation_ids: tuple[UUID, ...]
    warnings: tuple[str, ...]
    missing_requirements: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class BalanceGroup:
    currency: str
    currency_exponent: int
    workspace_id: UUID | None
    account_ids: tuple[UUID, ...]
    cash_current: BalanceMetric
    cash_available: BalanceMetric
    liabilities: BalanceMetric
    net_position: BalanceMetric
    debt_overpayment: Money | None
    warnings: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class AccountBalanceResult:
    account_id: UUID
    workspace_id: UUID
    account_type: str
    currency: str
    currency_exponent: int
    latest: BalanceObservation | None
    history: tuple[BalanceObservation, ...]
    opening: BalanceObservation | None
    closing: BalanceObservation | None
    observed_delta: Money | None
    history_truncated: bool
    warnings: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class BalanceReport:
    request: BalanceRequest
    groups: tuple[BalanceGroup, ...]
    workspace_groups: tuple[BalanceGroup, ...]
    accounts: tuple[AccountBalanceResult, ...]
    rule_version: str = RULE


def _instant(value: datetime) -> datetime:
    # A provider timestamp is an instant, including either fold of a US clock
    # change. Keep the original object for display; compare absolute instants.
    return value.astimezone(timezone.utc)


def _latest(values: tuple[BalanceObservation, ...]) -> BalanceObservation | None:
    # Accepted P1 source-time ordering. Arrival time cannot replace a timed fact.
    timed = tuple(value for value in values if value.observed_at is not None)
    if timed:
        return max(
            timed,
            key=lambda value: (
                _instant(value.observed_at)
                if value.observed_at is not None
                else _instant(value.recorded_at),
                _instant(value.recorded_at),
                value.id,
            ),
        )
    return max(values, key=lambda value: (_instant(value.recorded_at), value.id), default=None)


def _trusted(value: BalanceObservation, evaluated_at: datetime) -> bool:
    return (
        value.origin in ORIGINS
        and value.observed_at is not None
        and _instant(value.observed_at) <= _instant(evaluated_at)
    )


def _account(account: AccountBalances, request: BalanceRequest) -> AccountBalanceResult:
    values = tuple({value.id: value for value in account.observations}.values())
    current = _latest(values)
    warnings: set[str] = set()
    if current is None:
        warnings.add("balance_observation_missing")
    elif not _trusted(current, request.evaluated_at):
        warnings.add("balance_clock_unknown_or_future")
    if account.account_type == "other":
        warnings.add("balance_semantics_unknown")
    if account.history_truncated:
        warnings.add("balance_history_truncated")
    history: tuple[BalanceObservation, ...] = ()
    opening = closing = None
    delta = None
    start, end = request.history_start, request.history_end_exclusive
    if start is not None and end is not None:
        eligible = tuple(
            value
            for value in values
            if value.observed_at is not None
            and _instant(value.observed_at) <= _instant(request.evaluated_at)
        )
        history = tuple(
            sorted(
                (
                    value
                    for value in eligible
                    if value.observed_at is not None
                    and _instant(start) <= _instant(value.observed_at) < _instant(end)
                ),
                key=lambda value: (
                    _instant(value.observed_at)
                    if value.observed_at is not None
                    else _instant(value.recorded_at),
                    _instant(value.recorded_at),
                    value.id,
                ),
            )
        )
        opening = _latest(
            tuple(
                value
                for value in eligible
                if value.observed_at is not None and _instant(value.observed_at) <= _instant(start)
            )
        )
        closing = _latest(
            tuple(
                value
                for value in eligible
                if value.observed_at is not None and _instant(value.observed_at) <= _instant(end)
            )
        )
        if not history:
            warnings.add("no_observed_history_points")
        if opening is None or closing is None:
            warnings.add("historical_balance_anchors_missing")
        elif (
            account.account_type in CASH
            and opening.current is not None
            and closing.current is not None
            and opening.observed_at is not None
            and closing.observed_at is not None
            and _instant(opening.observed_at) < _instant(closing.observed_at)
            and _trusted(opening, request.evaluated_at)
            and _trusted(closing, request.evaluated_at)
            and opening.source_key is not None
            and opening.source_key == closing.source_key
            and opening.origin == closing.origin
            and opening.rule_version == closing.rule_version
        ):
            delta = closing.current - opening.current
        else:
            warnings.add("historical_balance_anchors_not_comparable")
        # A plot consists of actual sparse observations. No sampling frequency or
        # interpolation is inferred from elapsed days between these points.
        warnings.add("observed_snapshots_only_no_interpolation")
    return AccountBalanceResult(
        account.account_id,
        account.workspace_id,
        account.account_type,
        account.currency,
        account.currency_exponent,
        current,
        history,
        opening,
        closing,
        delta,
        account.history_truncated,
        tuple(sorted(warnings)),
    )


def _value(
    account: AccountBalances, latest: BalanceObservation | None, metric: str
) -> tuple[int | None, tuple[str, ...]]:
    if latest is None:
        return None, ("balance_observation_missing",)
    if metric == "observed_cash_current":
        return (latest.current.amount_minor if latest.current is not None else None), ()
    if metric == "observed_cash_available":
        return (latest.available.amount_minor if latest.available is not None else None), ()
    if account.account_type in CASH:
        return (latest.current.amount_minor if latest.current is not None else None), ()
    if account.account_type not in DEBT or latest.rule_version != "balance-v1":
        return None, ("verified_debt_semantics_required",)
    if latest.current is None:
        return None, ()
    # A signed debt-positive negative is an overpayment, not negative borrowing
    # capacity. Outstanding obligation is zero, never abs(unknown raw source).
    amount = latest.current.amount_minor
    return (max(amount, 0) if metric == "observed_liabilities" else -max(amount, 0)), (
        ("debt_overpayment_excluded_from_assets",) if amount < 0 else ()
    )


def _metric(
    accounts: tuple[AccountBalances, ...],
    latest: dict[UUID, BalanceObservation | None],
    metric: str,
    proof: MetricReadiness | None,
    evaluated_at: datetime,
) -> BalanceMetric:
    if metric in {"observed_cash_current", "observed_cash_available"}:
        selected = tuple(value for value in accounts if value.account_type in CASH)
    elif metric == "observed_liabilities":
        selected = tuple(value for value in accounts if value.account_type in DEBT)
    else:
        selected = accounts
    warnings: set[str] = set()
    missing: set[str] = set()
    unknown: list[UUID] = []
    observed_ids = []
    parts = []
    for account in selected:
        actual = latest[account.account_id]
        if actual is not None and not _trusted(actual, evaluated_at):
            missing.add("trusted_current_balance_clock_required")
        value, reasons = _value(account, latest[account.account_id], metric)
        warnings.update(reasons)
        if value is None:
            unknown.append(account.account_id)
        else:
            parts.append(value)
            observation = latest[account.account_id]
            if observation is not None:
                observed_ids.append(observation.id)
    first = accounts[0]
    observed = Money(sum(parts), first.currency, first.currency_exponent) if parts else None
    if not selected:
        missing.add("eligible_balance_accounts_required")
    if unknown:
        missing.add(
            "known_available_cash_required"
            if metric == "observed_cash_available"
            else "known_balance_required"
        )
    if proof is None:
        missing.add("metric_readiness_unavailable")
    else:
        missing.update(proof.missing_requirements)
        warnings.update(proof.warnings)
        if proof.status not in {"ready", "ready_with_warnings"}:
            missing.add("current_balance_readiness_required")
        if (
            proof.profile_id is None
            or proof.profile_version is None
            or proof.profile_revision is None
        ):
            missing.add("metric_policy_unconfigured")
    if metric == "observed_net_position" and "debt_overpayment_excluded_from_assets" in warnings:
        missing.add("overpayment_asset_treatment_unavailable")
    complete = observed if not missing else None
    if complete is None:
        warnings.add("observed_subset_only")
    if len(accounts) > 1:
        warnings.add("independent_observation_times")
    status: Status = (
        "not_ready"
        if unknown or (proof is not None and proof.status == "not_ready")
        else "unknown"
        if missing
        else "ready_with_warnings"
        if warnings
        else "ready"
    )
    return BalanceMetric(
        metric,
        observed,
        complete,
        status,
        len(parts),
        len(selected),
        tuple(sorted(unknown)),
        tuple(sorted(set(observed_ids))),
        tuple(sorted(warnings)),
        tuple(sorted(missing)),
    )


def _group(
    accounts: tuple[AccountBalances, ...],
    latest: dict[UUID, BalanceObservation | None],
    workspace: UUID | None,
    proofs: dict[tuple[str, str, int], MetricReadiness],
    evaluated_at: datetime,
) -> BalanceGroup:
    first = accounts[0]
    metrics = tuple(
        _metric(
            accounts,
            latest,
            metric,
            proofs.get((metric, first.currency, first.currency_exponent)),
            evaluated_at,
        )
        for metric in (
            "observed_cash_current",
            "observed_cash_available",
            "observed_liabilities",
            "observed_net_position",
        )
    )
    overpayments = tuple(
        -value.current.amount_minor
        for account in accounts
        if account.account_type in DEBT
        and (value := latest[account.account_id]) is not None
        and value.rule_version == "balance-v1"
        and value.current is not None
        and value.current.amount_minor < 0
    )
    return BalanceGroup(
        first.currency,
        first.currency_exponent,
        workspace,
        tuple(account.account_id for account in accounts),
        metrics[0],
        metrics[1],
        metrics[2],
        metrics[3],
        Money(sum(overpayments), first.currency, first.currency_exponent) if overpayments else None,
        ("informational_observed_balances_not_spendable_pool",),
    )


def aggregate(
    accounts: tuple[AccountBalances, ...],
    request: BalanceRequest,
    readiness: tuple[MetricReadiness, ...] = (),
) -> BalanceReport:
    """Use only actual unique selected accounts; source scope is server-bound.

    Ready snapshot metrics do not require history comparison_eligible, which is
    deliberately false for P213 snapshot prerequisites. No proof clock/age is
    manufactured here. The actual root service binds these groups to current
    selection/observation identities and an explicit server MetricProfile.
    """
    if (
        type(accounts) is not tuple
        or len(accounts) > 100
        or any(not isinstance(value, AccountBalances) for value in accounts)
        or not isinstance(request, BalanceRequest)
        or type(readiness) is not tuple
        or len(readiness) > 8
        or any(not isinstance(value, MetricReadiness) for value in readiness)
    ):
        raise FinancialValidation("Invalid bounded balance calculation")
    unique: dict[UUID, AccountBalances] = {}
    for account in accounts:
        if account.account_id in unique and unique[account.account_id] != account:
            raise FinancialValidation("Conflicting canonical balance account")
        unique[account.account_id] = account
    ordered = tuple(unique[key] for key in sorted(unique))
    observations: dict[UUID, UUID] = {}
    for account in ordered:
        for observation in account.observations:
            if (
                observation.id in observations
                and observations[observation.id] != account.account_id
            ):
                raise FinancialValidation("Observation reused across canonical accounts")
            observations[observation.id] = account.account_id
    proofs: dict[tuple[str, str, int], MetricReadiness] = {}
    for proof in readiness:
        if (
            proof.metric_id not in METRICS
            or proof.definition_version != "1"
            or proof.value is not None
        ):
            raise FinancialValidation("Invalid snapshot readiness")
        if proof.basis != "account_activity":
            continue
        if proof.currency is None or proof.exponent is None:
            if proof.status in {"ready", "ready_with_warnings"}:
                raise FinancialValidation("Unscoped snapshot readiness")
            continue
        key = proof.metric_id, proof.currency, proof.exponent
        if key in proofs:
            raise FinancialValidation("Duplicate snapshot readiness")
        proofs[key] = proof
    results = tuple(_account(account, request) for account in ordered)
    latest = {value.account_id: value.latest for value in results}
    units = sorted({(value.currency, value.currency_exponent) for value in ordered})
    groups = tuple(
        _group(
            tuple(value for value in ordered if (value.currency, value.currency_exponent) == unit),
            latest,
            None,
            proofs,
            request.evaluated_at,
        )
        for unit in units
    )
    workspace_units = sorted(
        {(value.workspace_id, value.currency, value.currency_exponent) for value in ordered}
    )
    workspaces = tuple(
        _group(
            tuple(
                value
                for value in ordered
                if (value.workspace_id, value.currency, value.currency_exponent) == unit
            ),
            latest,
            unit[0],
            proofs,
            request.evaluated_at,
        )
        for unit in workspace_units
    )
    return BalanceReport(request, groups, workspaces, results)
