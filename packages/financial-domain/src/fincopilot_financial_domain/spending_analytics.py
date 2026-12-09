"""Exact, qualified spending over current authorized economic contributions.

This module neither recognizes financial meaning nor grants source access. The
server supplies P206 contributions and P213 readiness for the same live selection
and period. It must reauthorize before delivery; these objects are not permits.
"""

from dataclasses import dataclass, replace
from datetime import date, timedelta
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.economic_contributions import (
    Contributions,
)
from fincopilot_financial_domain.economic_contributions import (
    purpose_current as current_purpose,
)
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.metric_readiness import MetricReadiness
from fincopilot_financial_domain.models import validate_allocations
from fincopilot_financial_domain.money import MAX_MINOR, Money
from fincopilot_financial_domain.quality import Status
from fincopilot_financial_domain.taxonomy import CATEGORIES

RULE = "spending-analytics-v1"
METRICS = frozenset({"gross_spending", "spending_refunds", "net_spending"})
PURPOSES = frozenset({"personal", "business", "unknown"})
Basis = Literal["account_activity", "economic_purpose"]
Dimension = Literal["category", "subcategory", "merchant", "period", "source_workspace", "purpose"]


@dataclass(frozen=True, slots=True)
class SpendingRequest:
    start: date
    end_exclusive: date
    basis: Basis = "account_activity"
    period: Literal["day", "week", "month"] = "month"
    purpose_workspaces: tuple[UUID, ...] | None = None
    purposes: tuple[Literal["personal", "business", "unknown"], ...] | None = None

    def __post_init__(self) -> None:
        if (
            type(self.start) is not date
            or type(self.end_exclusive) is not date
            or not 0 < (self.end_exclusive - self.start).days <= 3660
            or type(self.basis) is not str
            or self.basis not in {"account_activity", "economic_purpose"}
            or type(self.period) is not str
            or self.period not in {"day", "week", "month"}
        ):
            raise FinancialValidation("Invalid spending request")
        for values, kind in ((self.purpose_workspaces, UUID), (self.purposes, str)):
            if values is not None and (
                type(values) is not tuple
                or not 1 <= len(values) <= 100
                or any(type(value) is not kind for value in values)
                or len(set(values)) != len(values)
            ):
                raise FinancialValidation("Invalid spending purpose selection")
        if self.purposes is not None and any(p not in PURPOSES for p in self.purposes):
            raise FinancialValidation("Invalid spending purpose")
        if self.basis != "economic_purpose" and (
            self.purpose_workspaces is not None or self.purposes is not None
        ):
            raise FinancialValidation("Purpose filters require the purpose basis")


@dataclass(frozen=True, slots=True)
class ExactMedian:
    """Minor-unit median as a reduced rational, with no implicit rounding."""

    numerator_minor: int
    denominator: Literal[1, 2]
    currency: str
    currency_exponent: int

    def __post_init__(self) -> None:
        Money(0, self.currency, self.currency_exponent)
        if (
            type(self.numerator_minor) is not int
            or type(self.denominator) is not int
            or self.denominator not in {1, 2}
            or not 0 <= self.numerator_minor <= MAX_MINOR * self.denominator
            or (self.denominator == 2 and self.numerator_minor % 2 == 0)
        ):
            raise FinancialValidation("Invalid exact spending median")


@dataclass(frozen=True, slots=True)
class SpendingAmounts:
    gross: Money
    refunds: Money
    net: Money
    transaction_count: int
    allocation_count: int
    purchase_count: int
    refund_count: int
    typical_gross: ExactMedian | None
    transaction_ids: tuple[UUID, ...]


@dataclass(frozen=True, slots=True)
class DirectionalActivity:
    inflows: Money
    outflows: Money
    signed: Money
    transaction_count: int
    allocation_count: int
    transaction_ids: tuple[UUID, ...]
    reasons: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class SpendingBucket:
    dimension: Dimension
    key: str
    amounts: SpendingAmounts
    unresolved: DirectionalActivity | None
    workspace_id: UUID | None = None
    purpose: str | None = None
    start: date | None = None
    end_exclusive: date | None = None


@dataclass(frozen=True, slots=True)
class SpendingGroup:
    currency: str
    currency_exponent: int
    status: Status
    observed: SpendingAmounts | None
    complete: SpendingAmounts | None
    buckets: tuple[SpendingBucket, ...]
    unresolved: DirectionalActivity | None
    pending: DirectionalActivity | None
    warnings: tuple[str, ...]
    missing_requirements: tuple[str, ...]
    comparison_eligible: bool
    coverage: Literal["observed_subset", "complete_selected_period"]


@dataclass(frozen=True, slots=True)
class SpendingReport:
    request: SpendingRequest
    groups: tuple[SpendingGroup, ...]
    rule_version: str = RULE


@dataclass(frozen=True, slots=True)
class _Row:
    identity: UUID
    amount: Money
    kind: str
    category: str
    merchant: str | None
    day: date
    source_workspace: UUID
    purpose_workspace: UUID | None
    purpose: str
    allocation: int | None = None
    reasons: tuple[str, ...] = ()


def _median(values: list[int], currency: str, exponent: int) -> ExactMedian | None:
    if not values:
        return None
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ExactMedian(ordered[middle], 1, currency, exponent)
    numerator = ordered[middle - 1] + ordered[middle]
    return (
        ExactMedian(numerator // 2, 1, currency, exponent)
        if numerator % 2 == 0
        else ExactMedian(numerator, 2, currency, exponent)
    )


def _amounts(rows: tuple[_Row, ...], currency: str, exponent: int) -> SpendingAmounts:
    expenses: dict[UUID, int] = {}
    refunds: dict[UUID, int] = {}
    for row in rows:
        if row.kind == "expense":
            expenses[row.identity] = expenses.get(row.identity, 0) - row.amount.amount_minor
        elif row.kind == "refund":
            refunds[row.identity] = refunds.get(row.identity, 0) + row.amount.amount_minor
    gross, returned = (
        Money(sum(expenses.values()), currency, exponent),
        Money(sum(refunds.values()), currency, exponent),
    )
    identities = tuple(sorted({row.identity for row in rows}))
    return SpendingAmounts(
        gross,
        returned,
        gross - returned,
        len(identities),
        len({(row.identity, row.allocation) for row in rows if row.allocation is not None}),
        len(expenses),
        len(refunds),
        _median(list(expenses.values()), currency, exponent),
        identities,
    )


def _directional(
    rows: tuple[_Row, ...], currency: str, exponent: int
) -> DirectionalActivity | None:
    if not rows:
        return None
    identities = tuple(sorted({row.identity for row in rows}))
    return DirectionalActivity(
        Money(sum(max(row.amount.amount_minor, 0) for row in rows), currency, exponent),
        Money(sum(max(-row.amount.amount_minor, 0) for row in rows), currency, exponent),
        Money(sum(row.amount.amount_minor for row in rows), currency, exponent),
        len(identities),
        len({(row.identity, row.allocation) for row in rows if row.allocation is not None}),
        identities,
        tuple(sorted({reason for row in rows for reason in row.reasons})),
    )


def _period(day: date, request: SpendingRequest) -> tuple[date, date]:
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


def _category(record: Contributions) -> tuple[str, tuple[str, ...]]:
    value = record.record.category
    if value.category_code not in CATEGORIES or value.category_code == "activity":
        raise FinancialValidation("Unknown spending category identity")
    if (
        value.confirmed
        and not value.needs_review
        and value.source_revision == record.record.posting.source_revision
        and value.taxonomy_version == 1
    ):
        return value.category_code, (
            () if value.category_code != "uncategorized" else ("category_unknown",)
        )
    return "uncategorized", ("category_unknown",)


def _selected(row: _Row, request: SpendingRequest) -> bool:
    return (
        request.purpose_workspaces is None
        or row.purpose_workspace in request.purpose_workspaces
        or (row.purpose_workspace is None and row.purpose == "unknown")
    ) and (request.purposes is None or row.purpose in request.purposes)


def _rows(
    value: Contributions, request: SpendingRequest
) -> tuple[tuple[_Row, ...], tuple[_Row, ...], tuple[str, ...], tuple[str, ...]]:
    record = value.record
    posting = record.posting
    if not request.start <= posting.date < request.end_exclusive or posting.status == "removed":
        return (), (), (), ()
    category, category_warnings = _category(value)
    merchant = record.merchant if record.merchant is not None and record.merchant.strip() else None
    warnings = set(category_warnings)
    if merchant is None:
        warnings.add("merchant_unknown")
    attribution = record.attribution
    purpose_current = current_purpose(record)
    purpose_conflict = (
        attribution is not None
        and attribution.confirmed
        and not attribution.needs_review
        and attribution.purpose in {"personal", "business", "mixed"}
        and record.allocation_state == "finalized"
        and record.allocation_revision > 0
        and bool(record.allocations)
        and not purpose_current
    )
    local_purpose = (
        attribution.purpose
        if purpose_current and attribution is not None and attribution.purpose != "mixed"
        else "unknown"
    )

    def row(
        amount: Money,
        kind: str,
        *,
        workspace: UUID | None = None,
        purpose: str = local_purpose,
        allocation: int | None = None,
        reasons: tuple[str, ...] = (),
    ) -> _Row:
        return _Row(
            posting.id,
            amount,
            kind,
            category,
            merchant,
            posting.date,
            posting.workspace_id,
            workspace,
            purpose,
            allocation,
            reasons,
        )

    allocations_current = (
        purpose_current
        and record.allocation_state == "finalized"
        and record.allocation_revision > 0
        and bool(record.allocations)
    )
    if posting.status == "pending":
        waiting: tuple[_Row, ...]
        if request.basis == "account_activity":
            waiting = (row(posting.amount, "pending", reasons=("pending_not_posted",)),)
        elif allocations_current:
            validate_allocations(posting.amount, record.allocations)
            waiting = tuple(
                row(
                    part.amount,
                    "pending",
                    workspace=part.workspace_id,
                    purpose=part.purpose,
                    allocation=ordinal,
                    reasons=("pending_not_posted",)
                    + (("pending_purpose_unknown",) if part.purpose == "unknown" else ()),
                )
                for ordinal, part in enumerate(record.allocations)
            )
        elif purpose_current and local_purpose == "personal" and not record.allocations:
            waiting = (
                row(
                    posting.amount,
                    "pending",
                    workspace=posting.workspace_id,
                    purpose="personal",
                    reasons=("pending_not_posted",),
                ),
            )
        else:
            waiting = (
                row(
                    posting.amount,
                    "pending",
                    purpose="unknown",
                    reasons=("pending_not_posted", "pending_purpose_unknown")
                    + (("purpose_allocation_conflict",) if purpose_conflict else ())
                    + (
                        ("unassigned_purpose_target",)
                        if request.purpose_workspaces is not None
                        else ()
                    ),
                ),
            )
        return (
            (),
            tuple(
                item
                for item in waiting
                if request.basis == "account_activity" or _selected(item, request)
            ),
            (),
            (),
        )
    relevant = tuple(
        part for part in value.parts if part.kind in {"expense", "refund", "unresolved"}
    )
    if not relevant:
        return (), (), (), ()
    if local_purpose == "unknown":
        warnings.add("purpose_unknown")
    if purpose_conflict:
        warnings.add("purpose_allocation_conflict")
    if request.basis == "account_activity":
        return (
            tuple(row(part.amount, part.kind, reasons=part.reasons) for part in relevant),
            (),
            tuple(sorted(warnings)),
            (),
        )
    missing: set[str] = set()
    projected: tuple[_Row, ...]
    if purpose_conflict:
        # Legacy classification and allocation writers may leave individually
        # current but contradictory decisions. Neither wins automatically.
        projected = (
            row(
                posting.amount,
                "unresolved",
                purpose="unknown",
                reasons=("purpose_allocation_conflict",),
            ),
        )
        missing.add("confirmed_purpose_required")
    elif allocations_current:
        validate_allocations(posting.amount, record.allocations)
        single_kind = (
            len({part.kind for part in value.parts}) == 1
            and value.parts[0].kind in {"expense", "refund", "unresolved"}
            and sum(part.amount.amount_minor for part in value.parts) == posting.amount.amount_minor
        )
        kind = value.parts[0].kind if single_kind else "unresolved"
        if not single_kind:
            missing.add("purpose_kind_mapping_unknown")
            warnings.add("purpose_kind_mapping_unknown")
        projected = tuple(
            row(
                part.amount,
                kind,
                workspace=part.workspace_id,
                purpose=part.purpose,
                allocation=ordinal,
                reasons=tuple(
                    sorted(
                        {reason for p in value.parts for reason in p.reasons}
                        | ({"purpose_kind_mapping_unknown"} if not single_kind else set())
                    )
                ),
            )
            for ordinal, part in enumerate(record.allocations)
        )
        if any(part.purpose == "unknown" for part in record.allocations):
            warnings.add("purpose_unknown")
            missing.add("confirmed_purpose_required")
    elif purpose_current and local_purpose == "personal" and not record.allocations:
        projected = tuple(
            row(
                part.amount,
                part.kind,
                workspace=posting.workspace_id,
                purpose="personal",
                reasons=part.reasons,
            )
            for part in relevant
        )
    else:
        # Existing stale/unconfirmed allocations do not authorize a purpose. Keep
        # the exact supported source slice in an explicitly unknown bucket.
        projected = tuple(
            row(part.amount, part.kind, purpose="unknown", reasons=part.reasons)
            for part in relevant
        )
        warnings.add("purpose_unknown")
        missing.add("confirmed_purpose_required")
    if request.purpose_workspaces is not None:
        # A target filter is not evidence that an unassigned source belongs to
        # that business. Preserve its exact amount visibly as unassigned activity
        # rather than dropping it or counting it as the target's known spending.
        projected = tuple(
            replace(
                item,
                kind="unresolved",
                reasons=tuple(sorted(set(item.reasons) | {"unassigned_purpose_target"})),
            )
            if item.purpose_workspace is None and item.purpose == "unknown"
            else item
            for item in projected
        )
    return (
        tuple(item for item in projected if _selected(item, request)),
        (),
        tuple(sorted(warnings)),
        tuple(sorted(missing)),
    )


def _buckets(
    rows: tuple[_Row, ...], request: SpendingRequest, currency: str, exponent: int
) -> tuple[SpendingBucket, ...]:
    grouped: dict[tuple[Dimension, str], list[_Row]] = {}
    metadata: dict[
        tuple[Dimension, str], tuple[UUID | None, str | None, date | None, date | None]
    ] = {}
    for row in rows:
        category = ".".join(row.category.split(".")[:2])
        start, end = _period(row.day, request)
        keys: list[tuple[Dimension, str, UUID | None, str | None, date | None, date | None]] = [
            ("category", category, None, None, None, None),
            ("subcategory", row.category, None, None, None, None),
            (
                "merchant",
                "unknown" if row.merchant is None else "merchant:" + row.merchant,
                None,
                None,
                None,
                None,
            ),
            ("period", start.isoformat() + "/" + end.isoformat(), None, None, start, end),
            ("source_workspace", str(row.source_workspace), row.source_workspace, None, None, None),
        ]
        if request.basis == "economic_purpose":
            keys.append(
                (
                    "purpose",
                    (str(row.purpose_workspace) if row.purpose_workspace else "unknown")
                    + ":"
                    + row.purpose,
                    row.purpose_workspace,
                    row.purpose,
                    None,
                    None,
                )
            )
        for dimension, key, workspace, purpose, begin, finish in keys:
            identity = dimension, key
            grouped.setdefault(identity, []).append(row)
            metadata[identity] = workspace, purpose, begin, finish
    result = []
    for (dimension, key), values in sorted(grouped.items()):
        workspace, purpose, bucket_start, bucket_end = metadata[dimension, key]
        result.append(
            SpendingBucket(
                dimension,
                key,
                _amounts(tuple(values), currency, exponent),
                _directional(
                    tuple(row for row in values if row.kind == "unresolved"), currency, exponent
                ),
                workspace,
                purpose,
                bucket_start,
                bucket_end,
            )
        )
    return tuple(result)


def aggregate(
    contributions: tuple[Contributions, ...],
    request: SpendingRequest,
    readiness: tuple[MetricReadiness, ...] = (),
) -> SpendingReport:
    """Return recognized observed subsets; require actual P213 proof for completeness.

    Identical repeated canonical IDs count once. Conflicting revisions/evidence
    fail instead of picking one. Root binds the supplied readiness to this exact
    period/current scope; no external caller may supply these internal objects.
    """
    if (
        type(contributions) is not tuple
        or len(contributions) > 100
        or any(not isinstance(c, Contributions) for c in contributions)
        or not isinstance(request, SpendingRequest)
        or type(readiness) is not tuple
        or len(readiness) > 6
        or any(not isinstance(r, MetricReadiness) for r in readiness)
    ):
        raise FinancialValidation("Invalid bounded spending input")
    unique: dict[UUID, Contributions] = {}
    for contribution in contributions:
        identity = contribution.record.posting.id
        if identity in unique and unique[identity] != contribution:
            raise FinancialValidation("Conflicting canonical spending contribution")
        unique[identity] = contribution
    proofs: dict[tuple[str, str, int], MetricReadiness] = {}
    for value in readiness:
        if (
            value.metric_id not in METRICS
            or value.definition_version != "1"
            or value.value is not None
            or value.status not in {"ready", "ready_with_warnings", "not_ready", "unknown"}
        ):
            raise FinancialValidation("Incompatible spending readiness")
        if value.basis != request.basis:
            # Unrelated readiness does not erase valid recognized observations.
            continue
        if value.currency is None or value.exponent is None:
            if value.status in {"ready", "ready_with_warnings"}:
                raise FinancialValidation("Unscoped spending readiness")
            continue
        Money(0, value.currency, value.exponent)
        key = value.metric_id, value.currency, value.exponent
        if key in proofs:
            raise FinancialValidation("Duplicate spending readiness")
        proofs[key] = value
    units = {
        (c.record.posting.amount.currency, c.record.posting.amount.currency_exponent)
        for c in unique.values()
        if request.start <= c.record.posting.date < request.end_exclusive
        and c.record.posting.status != "removed"
    }
    if not units:
        # Actual complete-empty evidence can establish a zero when this selected
        # source window has no records. With observed records, an unrelated unit's
        # proof cannot invent an additional financial group. An empty EUR account
        # can be queried explicitly rather than inferred from a USD-only window.
        units.update((currency, exponent) for _, currency, exponent in proofs)
    result = []
    for currency, exponent in sorted(units):
        rows: list[_Row] = []
        pending: list[_Row] = []
        warnings: set[str] = set()
        missing: set[str] = set()
        relevant = tuple(
            c
            for c in unique.values()
            if (c.record.posting.amount.currency, c.record.posting.amount.currency_exponent)
            == (currency, exponent)
            and request.start <= c.record.posting.date < request.end_exclusive
            and c.record.posting.status != "removed"
        )
        for contribution in relevant:
            observed, waiting, reasons, gaps = _rows(contribution, request)
            rows.extend(observed)
            pending.extend(waiting)
            warnings.update(reasons)
            missing.update(gaps)
        actual = tuple(
            proofs[metric, currency, exponent]
            for metric in sorted(METRICS)
            if (metric, currency, exponent) in proofs
        )
        if len(actual) != 3:
            missing.add("metric_readiness_unavailable")
        for proof in actual:
            missing.update(proof.missing_requirements)
            warnings.update(proof.warnings)
            if proof.status == "ready_with_warnings":
                warnings.add("metric_readiness_warnings")
        if (
            len(actual) == 3
            and len({(p.profile_id, p.profile_version, p.profile_revision) for p in actual}) != 1
        ):
            missing.add("readiness_profile_mismatch")
        proof_ready = (
            len(actual) == 3
            and all(
                p.status in {"ready", "ready_with_warnings"}
                and p.comparison_eligible
                and p.profile_id is not None
                and p.profile_version is not None
                and p.profile_revision is not None
                for p in actual
            )
            and "readiness_profile_mismatch" not in missing
        )
        unresolved = _directional(
            tuple(row for row in rows if row.kind == "unresolved"), currency, exponent
        )
        if unresolved is not None:
            missing.add("unresolved_economic_contributions")
        ready = proof_ready and not missing
        posted_observed = any(c.record.posting.status == "posted" for c in relevant)
        totals = _amounts(tuple(rows), currency, exponent) if posted_observed or ready else None
        if not ready:
            warnings.add("observed_subset_only")
        status: Status = (
            "not_ready"
            if unresolved is not None
            or any(p.status == "not_ready" for p in actual)
            or bool(missing & {"confirmed_purpose_required", "purpose_kind_mapping_unknown"})
            else "unknown"
            if not ready
            else "ready_with_warnings"
            if warnings
            else "ready"
        )
        result.append(
            SpendingGroup(
                currency,
                exponent,
                status,
                totals,
                totals if ready else None,
                _buckets(tuple(rows), request, currency, exponent),
                unresolved,
                _directional(tuple(pending), currency, exponent),
                tuple(sorted(warnings)),
                tuple(sorted(missing)),
                ready,
                "complete_selected_period" if ready else "observed_subset",
            )
        )
    return SpendingReport(request, tuple(result))
