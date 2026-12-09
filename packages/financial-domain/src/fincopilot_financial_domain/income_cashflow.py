"""Exact observed income and cash movement over current authorized contributions.

The repository binds all input/evidence to the same live selection and period.
These typed observations are neither permissions nor promises of future income.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from math import gcd
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.economic_contributions import (
    Contributions,
    EconomicRecord,
    RelationshipEvidence,
    purpose_current,
)
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.metric_readiness import MetricReadiness
from fincopilot_financial_domain.money import MAX_MINOR, Money
from fincopilot_financial_domain.quality import Status
from fincopilot_financial_domain.spending_analytics import (
    DirectionalActivity,
    SpendingGroup,
    SpendingRequest,
)
from fincopilot_financial_domain.spending_analytics import (
    aggregate as spending,
)
from fincopilot_financial_domain.transfer_matching import CurrentLink, transfer_effect

RULE = "income-cashflow-v1"
INCOME_METRICS = frozenset({"economic_income", "economic_surplus"})
SPENDING_METRICS = frozenset({"gross_spending", "spending_refunds", "net_spending"})
CASH_METRICS = frozenset(
    {
        "cash_inflows",
        "cash_outflows",
        "net_cash_movement",
        "financing_inflows",
        "financing_outflows",
        "cross_context_transfers",
    }
)
IncomeKind = Literal[
    "salary", "contractor", "business", "other_confirmed", "unknown_classification"
]


@dataclass(frozen=True, slots=True)
class IncomeRequest(SpendingRequest):
    """Reuse the accepted exact period/purpose-axis selection contract."""


@dataclass(frozen=True, slots=True)
class CashRequest:
    start: date
    end_exclusive: date
    period: Literal["day", "week", "month"] = "month"

    def __post_init__(self) -> None:
        SpendingRequest(self.start, self.end_exclusive, period=self.period)


@dataclass(frozen=True, slots=True)
class ExactRational:
    numerator: int
    denominator: int
    unit: Literal["minor", "minor_squared"]
    currency: str
    currency_exponent: int

    def __post_init__(self) -> None:
        Money(0, self.currency, self.currency_exponent)
        if (
            type(self.numerator) is not int
            or type(self.denominator) is not int
            or not 1 <= self.denominator <= 10000
            or self.numerator < 0
            or self.unit not in {"minor", "minor_squared"}
            or gcd(self.numerator, self.denominator) != 1
            or self.numerator
            > (MAX_MINOR if self.unit == "minor" else MAX_MINOR**2) * self.denominator
        ):
            raise FinancialValidation("Invalid exact observed income statistic")


@dataclass(frozen=True, slots=True)
class MetricValue:
    metric_id: str
    basis: str
    observed: Money | None
    complete: Money | None
    status: Status
    missing_requirements: tuple[str, ...]
    warnings: tuple[str, ...]
    transaction_ids: tuple[UUID, ...]
    comparison_eligible: bool


@dataclass(frozen=True, slots=True)
class IncomeSource:
    key: str
    workspace_id: UUID
    account_id: UUID
    merchant: str | None
    kind: IncomeKind
    category_code: str
    amount: Money
    transaction_count: int
    allocation_count: int
    observed_dates: tuple[date, ...]
    interval_days: tuple[int, ...]
    minimum: Money
    maximum: Money
    mean: ExactRational
    variance: ExactRational
    amount_varies: bool
    interval_varies: bool
    transaction_ids: tuple[UUID, ...]


@dataclass(frozen=True, slots=True)
class IncomeGroup:
    currency: str
    currency_exponent: int
    income: MetricValue
    economic_surplus: MetricValue
    spending: SpendingGroup | None
    sources: tuple[IncomeSource, ...]
    unresolved: DirectionalActivity | None
    pending: DirectionalActivity | None
    warnings: tuple[str, ...]
    missing_requirements: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class IncomeReport:
    request: IncomeRequest
    groups: tuple[IncomeGroup, ...]
    rule_version: str = RULE


@dataclass(frozen=True, slots=True)
class CashBucket:
    key: str
    account_id: UUID | None
    workspace_id: UUID | None
    start: date | None
    end_exclusive: date | None
    inflows: Money
    outflows: Money
    net: Money
    financing_inflows: Money
    financing_outflows: Money
    transaction_count: int
    transaction_ids: tuple[UUID, ...]


@dataclass(frozen=True, slots=True)
class CrossContextLeg:
    posting_id: UUID
    relationship_source_id: UUID
    relationship_target_id: UUID
    source_workspace_id: UUID
    target_workspace_id: UUID
    amount: Money


@dataclass(frozen=True, slots=True)
class CashGroup:
    currency: str
    currency_exponent: int
    inflows: MetricValue
    outflows: MetricValue
    net: MetricValue
    financing_inflows: MetricValue
    financing_outflows: MetricValue
    cross_context_transfers: MetricValue
    transfer_activity: DirectionalActivity | None
    unresolved: DirectionalActivity | None
    pending: DirectionalActivity | None
    accounts: tuple[CashBucket, ...]
    workspaces: tuple[CashBucket, ...]
    periods: tuple[CashBucket, ...]
    cross_context_legs: tuple[CrossContextLeg, ...]
    warnings: tuple[str, ...]
    missing_requirements: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class CashflowReport:
    request: CashRequest
    groups: tuple[CashGroup, ...]
    rule_version: str = RULE


@dataclass(frozen=True, slots=True)
class _Row:
    value: Contributions
    amount: Money
    kind: str
    purpose_workspace: UUID | None = None
    purpose: str = "unknown"
    allocation: int | None = None
    reasons: tuple[str, ...] = ()


def _records(
    values: tuple[Contributions, ...], request: IncomeRequest | CashRequest
) -> tuple[Contributions, ...]:
    if (
        type(values) is not tuple
        or len(values) > 100
        or any(not isinstance(value, Contributions) for value in values)
    ):
        raise FinancialValidation("Invalid bounded cash/income source inputs")
    unique: dict[UUID, Contributions] = {}
    for value in values:
        identity = value.record.posting.id
        if identity in unique and unique[identity] != value:
            raise FinancialValidation("Conflicting canonical cash/income contribution")
        unique[identity] = value
    return tuple(
        value
        for _, value in sorted(unique.items())
        if request.start <= value.record.posting.date < request.end_exclusive
        and value.record.posting.status != "removed"
    )


def _proofs(
    values: tuple[MetricReadiness, ...], allowed: frozenset[str]
) -> dict[tuple[str, str, int], MetricReadiness]:
    if (
        type(values) is not tuple
        or len(values) > 2 * len(allowed)
        or any(not isinstance(value, MetricReadiness) for value in values)
    ):
        raise FinancialValidation("Invalid bounded income/cash readiness")
    result = {}
    for value in values:
        if (
            value.metric_id not in allowed
            or value.definition_version != "1"
            or value.value is not None
            or value.status not in {"ready", "ready_with_warnings", "not_ready", "unknown"}
        ):
            raise FinancialValidation("Incompatible income/cash readiness")
        if value.currency is None or value.exponent is None:
            if value.status in {"ready", "ready_with_warnings"}:
                raise FinancialValidation("Unscoped income/cash readiness")
            continue
        Money(0, value.currency, value.exponent)
        key = value.metric_id, value.currency, value.exponent
        if key in result:
            raise FinancialValidation("Duplicate income/cash readiness")
        result[key] = value
    return result


def _ready(proof: MetricReadiness | None, basis: str) -> bool:
    return (
        proof is not None
        and proof.basis == basis
        and proof.status in {"ready", "ready_with_warnings"}
        and proof.comparison_eligible
        and not proof.missing_requirements
        and proof.profile_id is not None
        and proof.profile_version is not None
        and proof.profile_revision is not None
    )


def _metric(
    identity: str,
    basis: str,
    amount: Money | None,
    ids: tuple[UUID, ...],
    proof: MetricReadiness | None,
    missing: set[str],
    warnings: set[str],
) -> MetricValue:
    gaps, notes = set(missing), set(warnings)
    applicable = proof is not None and proof.basis == basis
    if not applicable:
        gaps.add("metric_readiness_unavailable")
    else:
        assert proof is not None
        gaps.update(proof.missing_requirements)
        notes.update(proof.warnings)
    if amount is None:
        gaps.add("observed_value_unavailable")
    ready = _ready(proof, basis) and not gaps and amount is not None
    if not ready:
        notes.add("observed_subset_only")
    status: Status = (
        "not_ready"
        if applicable and proof is not None and proof.status == "not_ready"
        else "unknown"
        if not ready
        else "ready_with_warnings"
        if notes
        else "ready"
    )
    return MetricValue(
        identity,
        basis,
        amount,
        amount if ready else None,
        status,
        tuple(sorted(gaps)),
        tuple(sorted(notes)),
        tuple(sorted(set(ids))),
        ready and amount is not None,
    )


def _units(
    values: tuple[Contributions, ...], proofs: dict[tuple[str, str, int], MetricReadiness]
) -> list[tuple[str, int]]:
    units = {
        (value.record.posting.amount.currency, value.record.posting.amount.currency_exponent)
        for value in values
    }
    if not units:
        units.update((currency, exponent) for _, currency, exponent in proofs)
    return sorted(units)


def _activity(rows: tuple[_Row, ...], currency: str, exponent: int) -> DirectionalActivity | None:
    if not rows:
        return None
    return DirectionalActivity(
        Money(sum(max(row.amount.amount_minor, 0) for row in rows), currency, exponent),
        Money(sum(max(-row.amount.amount_minor, 0) for row in rows), currency, exponent),
        Money(sum(row.amount.amount_minor for row in rows), currency, exponent),
        len({row.value.record.posting.id for row in rows}),
        len(
            {
                (row.value.record.posting.id, row.allocation)
                for row in rows
                if row.allocation is not None
            }
        ),
        tuple(sorted({row.value.record.posting.id for row in rows})),
        tuple(sorted({reason for row in rows for reason in row.reasons})),
    )


def _selected(row: _Row, request: IncomeRequest) -> bool:
    return (
        request.purpose_workspaces is None
        or row.purpose_workspace in request.purpose_workspaces
        or (row.purpose_workspace is None and row.purpose == "unknown")
    ) and (request.purposes is None or row.purpose in request.purposes)


def _income_rows(
    value: Contributions, request: IncomeRequest
) -> tuple[tuple[_Row, ...], tuple[_Row, ...], set[str], set[str]]:
    record, posting = value.record, value.record.posting
    parts = tuple(part for part in value.parts if part.kind in {"income", "unresolved"})
    pending = posting.status == "pending"
    if not parts and not pending:
        return (), (), set(), set()
    current = purpose_current(record)
    purpose = (
        record.attribution.purpose if current and record.attribution is not None else "unknown"
    )
    known = purpose if purpose in {"personal", "business"} else "unknown"
    rows = (
        tuple(
            _Row(value, part.amount, part.kind, purpose=known, reasons=part.reasons)
            for part in parts
        )
        if not pending
        else (
            _Row(value, posting.amount, "pending", purpose=known, reasons=("pending_not_posted",)),
        )
    )
    missing: set[str] = set()
    warnings: set[str] = set()
    if request.basis == "account_activity":
        return (() if pending else rows), (rows if pending else ()), missing, warnings
    finalized = current and bool(record.allocations) and record.allocation_state == "finalized"
    single_kind = len(value.parts) == 1 and (
        pending or value.parts[0].kind in {"income", "unresolved"}
    )
    attr = record.attribution
    conflict = (
        attr is not None
        and attr.confirmed
        and not attr.needs_review
        and record.allocation_state == "finalized"
        and bool(record.allocations)
        and not current
    )
    if finalized:
        kind = "pending" if pending else value.parts[0].kind if single_kind else "unresolved"
        rows = tuple(
            _Row(
                value,
                part.amount,
                kind,
                part.workspace_id,
                part.purpose,
                ordinal,
                ("pending_not_posted",)
                if pending
                else ("purpose_kind_mapping_unknown",)
                if not single_kind
                else (),
            )
            for ordinal, part in enumerate(record.allocations)
        )
        if not single_kind and not pending:
            missing.add("purpose_kind_mapping_unknown")
    elif current and known == "personal" and not record.allocations:
        rows = tuple(
            _Row(value, row.amount, row.kind, posting.workspace_id, "personal", reasons=row.reasons)
            for row in rows
        )
    elif conflict:
        rows = (
            _Row(
                value,
                posting.amount,
                "pending" if pending else "unresolved",
                reasons=("purpose_allocation_conflict",),
            ),
        )
        missing.add("confirmed_purpose_required")
    else:
        rows = tuple(
            _Row(value, row.amount, row.kind, reasons=row.reasons + ("purpose_unknown",))
            for row in rows
        )
        missing.add("confirmed_purpose_required")
    if request.purpose_workspaces is not None:
        rows = tuple(
            _Row(
                value,
                row.amount,
                "unresolved"
                if not pending and row.purpose_workspace is None and row.purpose == "unknown"
                else row.kind,
                row.purpose_workspace,
                row.purpose,
                row.allocation,
                row.reasons
                + (("unassigned_purpose_target",) if row.purpose_workspace is None else ()),
            )
            for row in rows
        )
    selected = tuple(row for row in rows if _selected(row, request))
    if any(row.purpose == "unknown" for row in selected):
        warnings.add("purpose_unknown")
    return (() if pending else selected), (selected if pending else ()), missing, warnings


def _income_kind(record: EconomicRecord) -> tuple[IncomeKind, str]:
    category = record.category
    current = (
        category.confirmed
        and not category.needs_review
        and category.source_revision == record.posting.source_revision
        and category.taxonomy_version == 1
    )
    code = category.category_code if current else "uncategorized"
    kind: IncomeKind = (
        "salary"
        if code == "income.salary"
        else "contractor"
        if code == "income.contractor"
        else "business"
        if code == "income.business"
        else "other_confirmed"
        if code in {"income.interest", "income.other"}
        else "unknown_classification"
    )
    return kind, code


def _rational(
    numerator: int,
    denominator: int,
    unit: Literal["minor", "minor_squared"],
    currency: str,
    exponent: int,
) -> ExactRational:
    divisor = gcd(numerator, denominator)
    return ExactRational(numerator // divisor, denominator // divisor, unit, currency, exponent)


def _sources(rows: tuple[_Row, ...], currency: str, exponent: int) -> tuple[IncomeSource, ...]:
    grouped: dict[str, list[_Row]] = {}
    for row in rows:
        if row.kind != "income":
            continue
        record, posting = row.value.record, row.value.record.posting
        kind, code = _income_kind(record)
        merchant = record.merchant.strip() if record.merchant and record.merchant.strip() else None
        # Unknown merchants do not prove a shared payer/source identity.
        key = f"{posting.workspace_id}:{posting.account_id}:{kind}:{code}:" + (
            "merchant:" + merchant if merchant else "record:" + str(posting.id)
        )
        grouped.setdefault(key, []).append(row)
    result = []
    for key, values in sorted(grouped.items()):
        first = values[0].value.record
        by_id: dict[UUID, int] = {}
        days = {}
        for row in values:
            identity = row.value.record.posting.id
            by_id[identity] = by_id.get(identity, 0) + row.amount.amount_minor
            days[identity] = row.value.record.posting.date
        amounts = list(by_id.values())
        count = len(amounts)
        total = sum(amounts)
        dates = tuple(sorted(days.values()))
        intervals = tuple((b - a).days for a, b in zip(dates, dates[1:]))
        kind, code = _income_kind(first)
        result.append(
            IncomeSource(
                key,
                first.posting.workspace_id,
                first.posting.account_id,
                first.merchant.strip() if first.merchant and first.merchant.strip() else None,
                kind,
                code,
                Money(total, currency, exponent),
                count,
                len(
                    {
                        (row.value.record.posting.id, row.allocation)
                        for row in values
                        if row.allocation is not None
                    }
                ),
                dates,
                intervals,
                Money(min(amounts), currency, exponent),
                Money(max(amounts), currency, exponent),
                _rational(total, count, "minor", currency, exponent),
                _rational(
                    sum(amount * amount for amount in amounts) * count - total * total,
                    count * count,
                    "minor_squared",
                    currency,
                    exponent,
                ),
                len(set(amounts)) > 1,
                len(set(intervals)) > 1,
                tuple(sorted(by_id)),
            )
        )
    return tuple(result)


def aggregate_income(
    contributions: tuple[Contributions, ...],
    request: IncomeRequest,
    readiness: tuple[MetricReadiness, ...] = (),
) -> IncomeReport:
    if not isinstance(request, IncomeRequest):
        raise FinancialValidation("Income request required")
    values = _records(contributions, request)
    proofs = _proofs(readiness, INCOME_METRICS | SPENDING_METRICS)
    spending_report = spending(
        contributions,
        request,
        tuple(value for value in readiness if value.metric_id in SPENDING_METRICS),
    )
    spend_by_unit = {
        (group.currency, group.currency_exponent): group for group in spending_report.groups
    }
    groups = []
    for currency, exponent in _units(values, proofs):
        selected = tuple(
            value
            for value in values
            if (value.record.posting.amount.currency, value.record.posting.amount.currency_exponent)
            == (currency, exponent)
        )
        rows: list[_Row] = []
        pending: list[_Row] = []
        missing: set[str] = set()
        warnings: set[str] = set()
        for value in selected:
            actual, waiting, gaps, notes = _income_rows(value, request)
            rows.extend(actual)
            pending.extend(waiting)
            missing.update(gaps)
            warnings.update(notes)
        income_rows = tuple(row for row in rows if row.kind == "income")
        unresolved = _activity(
            tuple(row for row in rows if row.kind == "unresolved"), currency, exponent
        )
        if unresolved is not None:
            missing.add("unresolved_economic_contributions")
        posted = any(value.record.posting.status == "posted" for value in selected)
        proof = proofs.get(("economic_income", currency, exponent))
        complete_empty = _ready(proof, request.basis)
        observed = (
            Money(sum(row.amount.amount_minor for row in income_rows), currency, exponent)
            if posted or complete_empty
            else None
        )
        ids = tuple(sorted({row.value.record.posting.id for row in income_rows}))
        income = _metric("economic_income", request.basis, observed, ids, proof, missing, warnings)
        spending_group = spend_by_unit.get((currency, exponent))
        surplus = (
            observed - spending_group.observed.net
            if observed is not None
            and spending_group is not None
            and spending_group.observed is not None
            else None
        )
        surplus_missing = set(missing)
        surplus_warnings = set(warnings)
        if income.complete is None or spending_group is None or spending_group.complete is None:
            surplus_missing.add("complete_income_and_spending_required")
        own = proofs.get(("economic_surplus", currency, exponent))
        profile_ids = {
            (p.profile_id, p.profile_version, p.profile_revision)
            for p in readiness
            if p.basis == request.basis and (p.currency, p.exponent) == (currency, exponent)
        }
        if len(profile_ids) > 1:
            surplus_missing.add("readiness_profile_mismatch")
        surplus_value = _metric(
            "economic_surplus",
            request.basis,
            surplus,
            tuple(
                sorted(
                    set(ids)
                    | set(
                        spending_group.observed.transaction_ids
                        if spending_group and spending_group.observed
                        else ()
                    )
                )
            ),
            own,
            surplus_missing,
            surplus_warnings,
        )
        sources = _sources(income_rows, currency, exponent)
        if any(source.kind == "unknown_classification" for source in sources):
            warnings.add("income_classification_unknown")
        groups.append(
            IncomeGroup(
                currency,
                exponent,
                income,
                surplus_value,
                spending_group,
                sources,
                unresolved,
                _activity(tuple(pending), currency, exponent),
                tuple(sorted(warnings)),
                tuple(
                    sorted(
                        set(income.missing_requirements) | set(surplus_value.missing_requirements)
                    )
                ),
            )
        )
    return IncomeReport(request, tuple(groups))


def _period(day: date, request: CashRequest) -> tuple[date, date]:
    if request.period == "day":
        start, end = day, day + timedelta(days=1)
    elif request.period == "week":
        start = day - timedelta(days=day.weekday())
        end = date.fromordinal(min(start.toordinal() + 7, date.max.toordinal()))
    else:
        start = day.replace(day=1)
        end = (
            date.max
            if day.year == 9999 and day.month == 12
            else date(day.year + 1, 1, 1)
            if day.month == 12
            else date(day.year, day.month + 1, 1)
        )
    return max(start, request.start), min(end, request.end_exclusive)


def _cash_bucket(
    key: str,
    values: tuple[Contributions, ...],
    currency: str,
    exponent: int,
    account: UUID | None = None,
    workspace: UUID | None = None,
    start: date | None = None,
    end: date | None = None,
) -> CashBucket:
    amounts = [
        value.cash_movement.amount_minor for value in values if value.cash_movement is not None
    ]
    financing = [
        part.amount.amount_minor
        for value in values
        for part in value.parts
        if part.kind == "financing"
    ]
    return CashBucket(
        key,
        account,
        workspace,
        start,
        end,
        Money(sum(max(amount, 0) for amount in amounts), currency, exponent),
        Money(sum(max(-amount, 0) for amount in amounts), currency, exponent),
        Money(sum(amounts), currency, exponent),
        Money(sum(max(amount, 0) for amount in financing), currency, exponent),
        Money(sum(max(-amount, 0) for amount in financing), currency, exponent),
        len(values),
        tuple(sorted(value.record.posting.id for value in values)),
    )


def _cross_context(
    values: tuple[Contributions, ...], relationships: tuple[RelationshipEvidence, ...]
) -> tuple[tuple[CrossContextLeg, ...], frozenset[UUID]]:
    if (
        type(relationships) is not tuple
        or len(relationships) > 100
        or any(not isinstance(value, RelationshipEvidence) for value in relationships)
    ):
        raise FinancialValidation("Invalid bounded cross-context proof")
    unique: dict[tuple[str, UUID, UUID | None], RelationshipEvidence] = {}
    for evidence in relationships:
        link = evidence.link
        key = link.kind, link.source_id, link.target_id
        if key in unique and unique[key] != evidence:
            raise FinancialValidation("Conflicting cross-context relationship proof")
        unique[key] = evidence
    by_id = {value.record.posting.id: value for value in values}
    legs: dict[UUID, CrossContextLeg] = {}
    verified: set[UUID] = set()
    for evidence in unique.values():
        link, source, target = evidence.link, evidence.source, evidence.target
        if (
            link.kind not in {"internal_transfer", "credit_card_payment"}
            or link.state != "confirmed"
            or link.evidence_revision != link.current_evidence_revision
            or target is None
            or source.id not in by_id
            or target.id not in by_id
            or by_id[source.id].record.posting != source
            or by_id[target.id].record.posting != target
        ):
            continue
        current = CurrentLink(
            link.kind,
            link.source_id,
            link.target_id,
            link.matched,
            link.state,
            link.evidence_revision,
            link.current_evidence_revision,
            link.source_revision,
            link.target_revision,
            link.revision,
        )
        effects = tuple(
            transfer_effect(
                posting, current, source, target, selected_ids=frozenset({source.id, target.id})
            )
            for posting in (source, target)
        )
        if not all(
            effect.economic_excluded and "confirmed_paired_settlement" in effect.reasons
            for effect in effects
        ):
            continue
        if any(
            not any(
                part.kind == "transfer" and part.amount == posting.amount
                for part in by_id[posting.id].parts
            )
            for posting in (source, target)
        ):
            continue
        verified.update((source.id, target.id))
        if link.kind != "internal_transfer" or source.workspace_id == target.workspace_id:
            continue
        for posting in (source, target):
            amount = by_id[posting.id].cash_movement
            if amount is not None:
                leg = CrossContextLeg(
                    posting.id,
                    source.id,
                    target.id,
                    source.workspace_id,
                    target.workspace_id,
                    amount,
                )
                if posting.id in legs and legs[posting.id] != leg:
                    raise FinancialValidation("Overlapping cross-context relationship proof")
                legs[posting.id] = leg
    return tuple(legs[key] for key in sorted(legs)), frozenset(verified)


def aggregate_cash(
    contributions: tuple[Contributions, ...],
    request: CashRequest,
    readiness: tuple[MetricReadiness, ...] = (),
    *,
    relationships: tuple[RelationshipEvidence, ...] = (),
) -> CashflowReport:
    if not isinstance(request, CashRequest):
        raise FinancialValidation("Cash request required")
    all_values = _records(contributions, request)
    proofs = _proofs(readiness, CASH_METRICS)
    legs, verified = _cross_context(all_values, relationships)
    values = tuple(
        value
        for value in all_values
        if value.record.posting.account_type in {"checking", "savings"}
    )
    groups = []
    for currency, exponent in _units(values, proofs):
        selected = tuple(
            value
            for value in values
            if (value.record.posting.amount.currency, value.record.posting.amount.currency_exponent)
            == (currency, exponent)
        )
        posted = tuple(
            value
            for value in selected
            if value.record.posting.status == "posted" and value.cash_movement is not None
        )
        totals = _cash_bucket("all", posted, currency, exponent)
        unresolved = _activity(
            tuple(
                _Row(value, part.amount, "unresolved", reasons=part.reasons)
                for value in posted
                for part in value.parts
                if part.kind == "unresolved"
            ),
            currency,
            exponent,
        )
        waiting = _activity(
            tuple(
                _Row(value, value.record.posting.amount, "pending", reasons=("pending_not_posted",))
                for value in selected
                if value.record.posting.status == "pending"
            ),
            currency,
            exponent,
        )
        transfers = _activity(
            tuple(
                _Row(value, part.amount, "transfer", reasons=part.reasons)
                for value in posted
                for part in value.parts
                if part.kind == "transfer"
            ),
            currency,
            exponent,
        )
        warnings: set[str] = set()
        gaps: set[str] = set()
        if unresolved is not None:
            gaps.add("current_economic_interpretation_required")
        group_legs = tuple(
            leg
            for leg in legs
            if (leg.amount.currency, leg.amount.currency_exponent) == (currency, exponent)
        )
        unknown_context = any(
            value.record.posting.id not in verified
            and value.record.posting.economic_type != "credit_card_repayment"
            and any(part.kind == "transfer" for part in value.parts)
            for value in posted
        )
        cross_gaps = set(gaps)
        if unknown_context:
            cross_gaps.add("verified_cross_context_evidence_required")
        observed_values = {
            "cash_inflows": totals.inflows,
            "cash_outflows": totals.outflows,
            "net_cash_movement": totals.net,
            "financing_inflows": totals.financing_inflows,
            "financing_outflows": totals.financing_outflows,
            "cross_context_transfers": Money(
                sum(leg.amount.amount_minor for leg in group_legs), currency, exponent
            ),
        }
        metrics = {}
        for metric in sorted(CASH_METRICS):
            proof = proofs.get((metric, currency, exponent))
            complete_empty = _ready(proof, "cash_movement")
            observed = observed_values[metric] if posted or complete_empty else None
            metric_gaps = (
                set()
                if metric in {"cash_inflows", "cash_outflows", "net_cash_movement"}
                else cross_gaps
                if metric == "cross_context_transfers"
                else gaps
            )
            if metric == "cross_context_transfers" and unknown_context and not group_legs:
                observed = None
            if metric == "cross_context_transfers":
                ids = tuple(leg.posting_id for leg in group_legs)
            elif metric in {"financing_inflows", "financing_outflows"}:
                ids = tuple(
                    value.record.posting.id
                    for value in posted
                    if any(
                        part.kind == "financing"
                        and (
                            part.amount.amount_minor > 0
                            if metric == "financing_inflows"
                            else part.amount.amount_minor < 0
                        )
                        for part in value.parts
                    )
                )
            else:
                ids = tuple(
                    value.record.posting.id
                    for value in posted
                    if value.cash_movement is not None
                    and (
                        metric == "net_cash_movement"
                        or (
                            value.cash_movement.amount_minor > 0
                            if metric == "cash_inflows"
                            else value.cash_movement.amount_minor < 0
                        )
                    )
                )
            metrics[metric] = _metric(
                metric, "cash_movement", observed, ids, proof, metric_gaps, warnings
            )
        account_ids = sorted({value.record.posting.account_id for value in posted})
        workspace_ids = sorted({value.record.posting.workspace_id for value in posted})
        periods = sorted({_period(value.record.posting.date, request) for value in posted})
        accounts = tuple(
            _cash_bucket(
                str(identity),
                tuple(value for value in posted if value.record.posting.account_id == identity),
                currency,
                exponent,
                account=identity,
                workspace=next(
                    value.record.posting.workspace_id
                    for value in posted
                    if value.record.posting.account_id == identity
                ),
            )
            for identity in account_ids
        )
        workspaces = tuple(
            _cash_bucket(
                str(identity),
                tuple(value for value in posted if value.record.posting.workspace_id == identity),
                currency,
                exponent,
                workspace=identity,
            )
            for identity in workspace_ids
        )
        period_buckets = tuple(
            _cash_bucket(
                start.isoformat() + "/" + end.isoformat(),
                tuple(value for value in posted if start <= value.record.posting.date < end),
                currency,
                exponent,
                start=start,
                end=end,
            )
            for start, end in periods
        )
        groups.append(
            CashGroup(
                currency,
                exponent,
                metrics["cash_inflows"],
                metrics["cash_outflows"],
                metrics["net_cash_movement"],
                metrics["financing_inflows"],
                metrics["financing_outflows"],
                metrics["cross_context_transfers"],
                transfers,
                unresolved,
                waiting,
                accounts,
                workspaces,
                period_buckets,
                group_legs,
                tuple(sorted(warnings)),
                tuple(
                    sorted(
                        {gap for metric in metrics.values() for gap in metric.missing_requirements}
                    )
                ),
            )
        )
    return CashflowReport(request, tuple(groups))
