"""Bounded observed recurrence candidates; never grants or bank obligations.

The repository supplies current canonical contributions and actual per-account
history readiness. Three calendar days is an explicit matching methodology,
not a provider freshness SLA, holiday calendar or prediction confidence.
"""

import calendar
import hashlib
import json
import re
from dataclasses import asdict, dataclass
from datetime import date
from typing import Literal, cast
from uuid import UUID

from fincopilot_financial_domain.economic_contributions import Contributions
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.metric_readiness import MetricReadiness
from fincopilot_financial_domain.money import MAX_MINOR, Money

METHOD = "recurring-series-v1"
TOLERANCE_DAYS = 3
Cadence = Literal[
    "weekly", "biweekly", "semimonthly", "monthly", "quarterly", "annual", "ambiguous"
]
Kind = Literal["expense", "income", "transfer", "card_repayment", "financing"]
Direction = Literal["inflow", "outflow"]
State = Literal["inferred", "needs_review", "possibly_inactive"]


@dataclass(frozen=True, slots=True)
class DetectionRequest:
    start: date
    end_exclusive: date
    evaluated_on: date

    def __post_init__(self) -> None:
        if (
            any(
                type(value) is not date
                for value in (self.start, self.end_exclusive, self.evaluated_on)
            )
            or not 0 < (self.end_exclusive - self.start).days <= 3660
            or self.evaluated_on == date.max
        ):
            raise FinancialValidation("Invalid bounded recurrence window")


@dataclass(frozen=True, slots=True)
class SeriesCoverage:
    account_id: UUID
    start: date
    end_exclusive: date
    readiness: MetricReadiness

    def __post_init__(self) -> None:
        proof = self.readiness
        if (
            type(self.account_id) is not UUID
            or type(self.start) is not date
            or type(self.end_exclusive) is not date
            or not 0 < (self.end_exclusive - self.start).days <= 3660
            or not isinstance(proof, MetricReadiness)
            or proof.metric_id not in {"gross_spending", "economic_income", "net_cash_movement"}
            or proof.definition_version != "1"
            or proof.rule_version != "metric-readiness-v1"
            or proof.value is not None
            or proof.status not in {"ready", "ready_with_warnings", "not_ready", "unknown"}
        ):
            raise FinancialValidation("Invalid recurrence history readiness")


@dataclass(frozen=True, slots=True)
class RecurringHint:
    """One positive, current stored enrichment hint; not a verified series."""

    transaction_id: UUID
    source_revision: int
    provider: str
    rule_version: str
    reference_revision: str

    def __post_init__(self) -> None:
        if (
            type(self.transaction_id) is not UUID
            or type(self.source_revision) is not int
            or not 1 <= self.source_revision <= 2_147_483_647
            or any(
                type(value) is not str
                or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", value) is None
                for value in (self.provider, self.rule_version)
            )
            or type(self.reference_revision) is not str
            or re.fullmatch(r"[a-f0-9]{64}", self.reference_revision) is None
        ):
            raise FinancialValidation("Invalid current recurring enrichment hint")


@dataclass(frozen=True, slots=True)
class DateRange:
    start: date
    end_inclusive: date


@dataclass(frozen=True, slots=True)
class Candidate:
    key: str
    evidence_revision: str
    account_id: UUID
    workspace_id: UUID
    merchant: str
    kind: Kind
    direction: Direction
    cadence: Cadence
    typical_amount: Money
    min_amount: Money
    max_amount: Money
    variable: bool
    last_observed_date: date
    next_expected: DateRange | None
    transaction_ids: tuple[UUID, ...]
    source_revisions: tuple[int, ...]
    evidence_level: Literal["low", "moderate"]
    status: State
    missing_requirements: tuple[str, ...]
    warnings: tuple[str, ...]
    method_version: str = METHOD


@dataclass(frozen=True, slots=True)
class DetectionReport:
    candidates: tuple[Candidate, ...]
    ignored_transaction_ids: tuple[UUID, ...]
    warnings: tuple[str, ...]
    method_version: str = METHOD


@dataclass(frozen=True, slots=True)
class _Match:
    cadence: Cadence
    score: int
    nominal_next: date


def _month(value: date) -> int:
    return (value.year - 1) * 12 + value.month - 1


def _at(month: int, day: int) -> date | None:
    if not 0 <= month < 9999 * 12:
        return None
    year, index = divmod(month, 12)
    year += 1
    month_number = index + 1
    return date(year, month_number, min(day, calendar.monthrange(year, month_number)[1]))


def _shift(value: date, days: int) -> date | None:
    ordinal = value.toordinal() + days
    return date.fromordinal(ordinal) if 1 <= ordinal <= date.max.toordinal() else None


def _fixed(dates: tuple[date, ...], days: int, cadence: Cadence) -> _Match | None:
    best: _Match | None = None
    for adjustment in range(-TOLERANCE_DAYS, TOLERANCE_DAYS + 1):
        anchor = _shift(dates[0], adjustment)
        if anchor is None:
            continue
        expected = tuple(_shift(anchor, days * index) for index in range(len(dates)))
        if any(value is None for value in expected):
            continue
        gaps = tuple(
            abs((actual - nominal).days)
            for actual, nominal in zip(dates, expected, strict=True)
            if nominal is not None
        )
        next_date = _shift(anchor, days * len(dates))
        if max(gaps) <= TOLERANCE_DAYS and next_date is not None:
            value = _Match(cadence, sum(gaps), next_date)
            if best is None or (value.score, value.nominal_next) < (best.score, best.nominal_next):
                best = value
    return best


def _calendar(dates: tuple[date, ...], months: int, cadence: Cadence) -> _Match | None:
    best: _Match | None = None
    for initial_month in range(_month(dates[0]) - 1, _month(dates[0]) + 2):
        for day in range(1, 32):
            expected = tuple(
                _at(initial_month + months * index, day) for index in range(len(dates))
            )
            if any(value is None for value in expected):
                continue
            gaps = tuple(
                abs((actual - nominal).days)
                for actual, nominal in zip(dates, expected, strict=True)
                if nominal is not None
            )
            next_date = _at(initial_month + months * len(dates), day)
            if max(gaps) <= TOLERANCE_DAYS and next_date is not None:
                value = _Match(cadence, sum(gaps), next_date)
                if best is None or (value.score, value.nominal_next) < (
                    best.score,
                    best.nominal_next,
                ):
                    best = value
    return best


def _semimonthly(dates: tuple[date, ...]) -> _Match | None:
    best: _Match | None = None
    for first in range(1, 17):
        for second in range(first + 10, 32):
            for initial in range(2 * _month(dates[0]) - 2, 2 * _month(dates[0]) + 4):
                expected: list[date] = []
                for index in range(len(dates) + 1):
                    month, position = divmod(initial + index, 2)
                    point = _at(month, first if position == 0 else second)
                    if point is None:
                        break
                    expected.append(point)
                if len(expected) != len(dates) + 1:
                    continue
                gaps = tuple(
                    abs((actual - nominal).days)
                    for actual, nominal in zip(dates, expected[:-1], strict=True)
                )
                if max(gaps) <= TOLERANCE_DAYS:
                    value = _Match("semimonthly", sum(gaps), expected[-1])
                    if best is None or (value.score, value.nominal_next) < (
                        best.score,
                        best.nominal_next,
                    ):
                        best = value
    return best


def _matches(dates: tuple[date, ...]) -> tuple[_Match, ...]:
    values = (
        _fixed(dates, 7, "weekly"),
        _fixed(dates, 14, "biweekly"),
        _semimonthly(dates),
        _calendar(dates, 1, "monthly"),
        _calendar(dates, 3, "quarterly"),
        _calendar(dates, 12, "annual"),
    )
    return tuple(sorted((v for v in values if v is not None), key=lambda v: (v.score, v.cadence)))


def _json(value: object) -> str:
    if isinstance(value, UUID | date):
        return str(value)
    raise FinancialValidation("Unsupported recurrence evidence value")


def _digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(
            value, default=_json, ensure_ascii=True, sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()


def _kind(value: Contributions) -> Kind | None:
    posting = value.record.posting
    if posting.status != "posted" or len(value.parts) != 1:
        return None
    kind = value.parts[0].kind
    if kind in {"expense", "income", "financing"}:
        return cast(Kind, kind)
    if kind == "transfer":
        return "card_repayment" if posting.economic_type == "credit_card_repayment" else "transfer"
    return None


def _identity(value: Contributions, kind: Kind, merchant: str) -> tuple[str, ...]:
    posting = value.record.posting
    return (
        str(posting.workspace_id),
        str(posting.account_id),
        posting.amount.currency,
        str(posting.amount.currency_exponent),
        "outflow" if posting.amount.amount_minor < 0 else "inflow",
        kind,
        merchant,
    )


def _lanes(values: tuple[Contributions, ...]) -> tuple[tuple[tuple[Contributions, ...], str], ...]:
    """Split only overlapping repeated exact-amount streams; ambiguity persists."""
    amounts: dict[int, list[Contributions]] = {}
    for value in values:
        amounts.setdefault(value.record.posting.amount.amount_minor, []).append(value)
    repeated = [tuple(rows) for rows in amounts.values() if len(rows) >= 2]
    overlapping = any(
        max(left[0].record.posting.date, right[0].record.posting.date)
        <= min(left[-1].record.posting.date, right[-1].record.posting.date)
        for index, left in enumerate(repeated)
        for right in repeated[index + 1 :]
    )
    # Repeated prices alone do not prove independent schedules. For example,
    # alternating monthly utility amounts must not disappear into unsupported
    # bimonthly substreams merely because each exact price occurs repeatedly.
    scheduled = all(
        len({row.record.posting.date for row in rows}) == len(rows)
        and _matches(tuple(row.record.posting.date for row in rows))
        for rows in repeated
    )
    if len(repeated) >= 2 and overlapping and scheduled:
        return tuple(
            (tuple(rows), "amount:" + str(amount))
            for amount, rows in sorted(amounts.items())
            if len(rows) >= 2
        )
    return ((values, ""),)


def _coverage(
    values: tuple[SeriesCoverage, ...],
    candidate: Contributions,
    kind: Kind,
    request: DetectionRequest,
) -> tuple[bool, bool, tuple[str, ...], tuple[str, ...]]:
    posting = candidate.record.posting
    metric, basis = (
        ("gross_spending", "account_activity")
        if kind == "expense"
        else ("economic_income", "account_activity")
        if kind == "income"
        else ("net_cash_movement", "cash_movement")
    )
    proofs = tuple(
        item
        for item in values
        if item.account_id == posting.account_id and item.readiness.metric_id == metric
    )
    if len(proofs) > 1:
        raise FinancialValidation("Duplicate recurrence coverage for one account/metric")
    if not proofs:
        return False, False, ("current_history_readiness",), ()
    coverage = proofs[0]
    proof = coverage.readiness
    missing = set(proof.missing_requirements)
    warnings = set(proof.warnings)
    compatible = (
        proof.basis == basis
        and proof.currency == posting.amount.currency
        and proof.exponent == posting.amount.currency_exponent
        and proof.profile_id is not None
        and proof.profile_version is not None
        and proof.profile_revision is not None
    )
    if not compatible:
        missing.add("compatible_history_policy")
    if coverage.start > request.start or coverage.end_exclusive < request.end_exclusive:
        missing.add("complete_detection_interval")
    ready = (
        compatible
        and proof.status in {"ready", "ready_with_warnings"}
        and proof.comparison_eligible
        and not missing
    )
    if not ready:
        missing.add("current_complete_history")
    through_evaluation = coverage.end_exclusive > request.evaluated_on
    return ready, ready and through_evaluation, tuple(sorted(missing)), tuple(sorted(warnings))


def _candidate(
    values: tuple[Contributions, ...],
    identity: tuple[str, ...],
    lane: str,
    request: DetectionRequest,
    coverage: tuple[SeriesCoverage, ...],
    split: bool,
    hints: tuple[RecurringHint, ...],
) -> Candidate | None:
    dates = tuple(value.record.posting.date for value in values)
    ids = {value.record.posting.id for value in values}
    relevant_hints = tuple(hint for hint in hints if hint.transaction_id in ids)
    if len(dates) < 2 and not relevant_hints:
        return None
    warnings: set[str] = set()
    if relevant_hints:
        warnings.add("provider_recurring_hint_not_verified_series")
    duplicate_dates = len(set(dates)) != len(dates)
    matches = () if duplicate_dates or len(dates) < 2 else _matches(dates)
    if not matches:
        if not duplicate_dates and not relevant_hints:
            return None
        if duplicate_dates:
            warnings.add("same_day_multiple_observations")
    cadence: Cadence = matches[0].cadence if matches else "ambiguous"
    ambiguous = not matches or len({m.cadence for m in matches if m.score == matches[0].score}) > 1
    kind = cast(Kind, identity[5])
    if kind == "expense" and cadence == "semimonthly":
        # Two purchases at the same merchant may be two monthly subscriptions.
        ambiguous = True
        warnings.add("possible_multiple_subscriptions")
    if ambiguous:
        cadence = "ambiguous"
        warnings.add("cadence_ambiguous")
    if split:
        warnings.add("same_merchant_multiple_streams")
    if len(matches) > 1:
        warnings.add("alternative_cadence_matches")
    first = values[0]
    posting = first.record.posting
    known, through_evaluation, missing, history_warnings = _coverage(coverage, first, kind, request)
    warnings.update(history_warnings)
    enough = len(values) >= 3
    if not enough:
        warnings.add("fewer_than_three_observations")
    if cadence == "annual":
        warnings.add("annual_recurrence_tentative")
    moderate = enough and known and not ambiguous and cadence != "annual"
    status: State = "inferred" if moderate else "needs_review"
    expected: DateRange | None = None
    if matches and not ambiguous:
        nominal = matches[0].nominal_next
        start = _shift(nominal, -TOLERANCE_DAYS)
        end = _shift(nominal, TOLERANCE_DAYS)
        if start is not None and end is not None:
            expected = DateRange(start, end)
            warnings.add("next_date_is_estimate")
            if end < request.evaluated_on:
                warnings.add("expected_observation_missing")
                if moderate and through_evaluation:
                    status = "possibly_inactive"
                else:
                    warnings.add("missing_observation_not_cancellation")
    amounts = sorted(abs(value.record.posting.amount.amount_minor) for value in values)
    if amounts[-1] > MAX_MINOR:
        raise FinancialValidation("Recurring magnitude exceeds exact Money bounds")
    variable = amounts[0] != amounts[-1]
    if variable:
        warnings.add("variable_observed_amount")
    if kind in {"transfer", "card_repayment", "financing"}:
        warnings.add("not_subscription_expense")

    def money(amount: int) -> Money:
        return Money(amount, posting.amount.currency, posting.amount.currency_exponent)

    key = _digest([METHOD, *identity, lane])
    evidence = _digest(
        [
            METHOD,
            key,
            asdict(request),
            [asdict(value) for value in values],
            [asdict(hint) for hint in relevant_hints],
            [
                asdict(item)
                for item in sorted(
                    coverage, key=lambda item: (item.account_id, item.readiness.metric_id)
                )
                if item.account_id == posting.account_id
            ],
            cadence,
            status,
            sorted(warnings),
        ]
    )
    return Candidate(
        key,
        evidence,
        posting.account_id,
        posting.workspace_id,
        first.record.merchant or "",
        kind,
        cast(Direction, identity[4]),
        cadence,
        money(amounts[(len(amounts) - 1) // 2]),
        money(amounts[0]),
        money(amounts[-1]),
        variable,
        dates[-1],
        expected,
        tuple(value.record.posting.id for value in values),
        tuple(value.record.posting.source_revision for value in values),
        "moderate" if moderate else "low",
        status,
        missing,
        tuple(sorted(warnings)),
    )


def detect(
    contributions: tuple[Contributions, ...],
    request: DetectionRequest,
    coverage: tuple[SeriesCoverage, ...] = (),
    *,
    hints: tuple[RecurringHint, ...] = (),
) -> DetectionReport:
    if (
        type(contributions) is not tuple
        or len(contributions) > 100
        or any(not isinstance(value, Contributions) for value in contributions)
        or not isinstance(request, DetectionRequest)
        or type(coverage) is not tuple
        or len(coverage) > 75
        or any(not isinstance(value, SeriesCoverage) for value in coverage)
        or type(hints) is not tuple
        or len(hints) > 100
        or any(not isinstance(value, RecurringHint) for value in hints)
    ):
        raise FinancialValidation("Invalid bounded recurrence inputs")
    unique: dict[UUID, Contributions] = {}
    groups: dict[tuple[str, ...], list[Contributions]] = {}
    ignored: set[UUID] = set()
    warnings: set[str] = set()
    for value in contributions:
        posting = value.record.posting
        previous = unique.get(posting.id)
        if previous is not None:
            if previous != value:
                raise FinancialValidation("Conflicting duplicate recurrence source")
            continue
        unique[posting.id] = value
        kind = _kind(value)
        merchant = " ".join((value.record.merchant or "").casefold().split())
        if (
            kind is None
            or merchant in {"", "unknown", "unknown merchant", "uncategorized", "n/a", "other"}
            or not request.start <= posting.date < request.end_exclusive
            or posting.date > request.evaluated_on
            or posting.amount.amount_minor == 0
        ):
            ignored.add(posting.id)
            continue
        groups.setdefault(_identity(value, kind, merchant), []).append(value)
    unique_hints: dict[UUID, RecurringHint] = {}
    for hint in hints:
        hint_source = unique.get(hint.transaction_id)
        if (
            hint_source is None
            or hint.source_revision != hint_source.record.posting.source_revision
        ):
            continue
        previous_hint = unique_hints.get(hint.transaction_id)
        if previous_hint is not None and previous_hint != hint:
            raise FinancialValidation("Conflicting recurring hint for one current source")
        unique_hints[hint.transaction_id] = hint
    current_hints = tuple(sorted(unique_hints.values(), key=lambda hint: hint.transaction_id))
    candidates: list[Candidate] = []
    for identity, rows in sorted(groups.items()):
        values = tuple(
            sorted(rows, key=lambda value: (value.record.posting.date, value.record.posting.id))
        )
        lanes = _lanes(values)
        used: set[UUID] = set()
        for lane_values, lane in lanes:
            candidate = _candidate(
                lane_values, identity, lane, request, coverage, len(lanes) > 1, current_hints
            )
            if candidate is not None:
                candidates.append(candidate)
                used.update(candidate.transaction_ids)
                warnings.update(candidate.warnings)
        ignored.update(
            value.record.posting.id for value in values if value.record.posting.id not in used
        )
    return DetectionReport(
        tuple(sorted(candidates, key=lambda item: item.key)),
        tuple(sorted(ignored)),
        tuple(sorted(warnings)),
    )
