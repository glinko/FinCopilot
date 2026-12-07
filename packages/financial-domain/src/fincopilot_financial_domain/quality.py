"""Qualified readiness over authorized evidence, never a financial calculation."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, localcontext
from typing import Literal

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.money import Money

Status = Literal["ready", "ready_with_warnings", "not_ready", "unknown"]
CAPABILITIES = frozenset(
    {
        "account_overview",
        "spending_breakdown",
        "safe_to_spend",
        "cashflow_forecast",
        "subscription_detection",
        "business_expense_review",
        "tax_readiness",
        "financial_health_score",
    }
)


def aware(value: datetime) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise FinancialValidation("Quality requires an explicit timezone")


@dataclass(frozen=True, slots=True)
class Policy:
    version: str
    balance_max_age: timedelta
    transaction_max_age: timedelta

    def __post_init__(self) -> None:
        if (
            not self.version
            or len(self.version) > 64
            or any(not (c.isalnum() or c in "-_.") for c in self.version)
        ):
            raise FinancialValidation("Invalid quality policy")
        for age in (self.balance_max_age, self.transaction_max_age):
            if not isinstance(age, timedelta) or not timedelta(0) < age <= timedelta(days=366):
                raise FinancialValidation("Invalid quality age policy")


@dataclass(frozen=True, slots=True)
class Request:
    start: date
    end: date
    evaluated_at: datetime
    capability: str
    purpose: str = "financial_data"

    def __post_init__(self) -> None:
        aware(self.evaluated_at)
        if (
            type(self.start) is not date
            or type(self.end) is not date
            or self.end < self.start
            or (self.end - self.start).days > 3660
        ):
            raise FinancialValidation("Invalid quality period")
        if self.capability not in CAPABILITIES or self.purpose != "financial_data":
            raise FinancialValidation("Unsupported quality capability or purpose")


def freshness(observed: datetime | None, at: datetime, maximum: timedelta) -> str:
    aware(at)
    if observed is None:
        return "unknown"
    aware(observed)
    if observed > at:
        return "unknown"
    return "recent" if at - observed <= maximum else "stale"


@dataclass(frozen=True, slots=True)
class AccountEvidence:
    currency: str
    exponent: int
    balance_present: bool = False
    balance_as_of: datetime | None = None
    balance_time_trusted: bool = False
    source_synced_at: datetime | None = None
    local_ingestion_at: datetime | None = None
    last_transaction_date: date | None = None
    history_status: Literal["complete", "partial", "unknown"] = "unknown"
    history_start: date | None = None
    history_end: date | None = None
    history_generation_verified: bool = False
    connection_state: str = "unknown"
    balance_kind: Literal["cash", "debt", "other"] = "other"
    available_cash_present: bool = False

    def __post_init__(self) -> None:
        Money(0, self.currency, self.exponent)
        if self.balance_kind not in {"cash", "debt", "other"} or (
            self.available_cash_present and self.balance_kind != "cash"
        ):
            raise FinancialValidation("Credit or unknown balance is not available cash")
        for value in (self.balance_as_of, self.source_synced_at, self.local_ingestion_at):
            if value is not None:
                aware(value)
        if self.history_status not in {"complete", "partial", "unknown"}:
            raise FinancialValidation("Invalid history evidence")
        if self.history_start and self.history_end and self.history_start > self.history_end:
            raise FinancialValidation("Invalid history bounds")


@dataclass(frozen=True, slots=True)
class RecordEvidence:
    categorized: bool | None = False
    category_suggested: bool | None = False
    enrichment_observed: bool | None = None
    enrichment_aligned: bool | None = None
    attributed: bool = False
    allocated: bool = False


@dataclass(frozen=True, slots=True)
class Metric:
    numerator: int
    denominator: int | None
    basis: str

    def __post_init__(self) -> None:
        if (
            type(self.numerator) is not int
            or self.numerator < 0
            or (
                self.denominator is not None
                and (type(self.denominator) is not int or self.denominator < self.numerator)
            )
        ):
            raise FinancialValidation("Invalid quality denominator")

    @property
    def ratio(self) -> Decimal | None:
        if not self.denominator:
            return None
        with localcontext() as context:
            context.prec = 40
            return (Decimal(self.numerator) / Decimal(self.denominator)).quantize(
                Decimal("0.000001"), rounding=ROUND_HALF_UP
            )


@dataclass(frozen=True, slots=True)
class Dimension:
    name: str
    status: str
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class GroupReadiness:
    currency: str
    exponent: int
    capability: str
    purpose: str
    status: Status
    missing_requirements: tuple[str, ...]
    warnings: tuple[str, ...]
    dimensions: tuple[Dimension, ...]
    metrics: tuple[tuple[str, Metric], ...]
    start: date
    end: date
    evaluated_at: datetime
    policy_version: str
    rule_version: str = "quality-v1"


def assess(
    accounts: tuple[AccountEvidence, ...],
    records: tuple[RecordEvidence, ...],
    request: Request,
    policy: Policy,
    *,
    truncated: bool = False,
) -> GroupReadiness:
    if not accounts or len(accounts) > 25 or len(records) > 250:
        raise FinancialValidation("Quality evidence exceeds bounds")
    units = {(a.currency, a.exponent) for a in accounts}
    if len(units) != 1:
        raise FinancialValidation("Evaluate currencies separately")
    currency, exponent = next(iter(units))
    balance_states = [
        freshness(
            a.balance_as_of if a.balance_time_trusted else None,
            request.evaluated_at,
            policy.balance_max_age,
        )
        for a in accounts
    ]
    history = []
    for account in accounts:
        if not account.history_generation_verified or account.history_status == "unknown":
            history.append("unknown")
        elif (
            account.history_status != "complete"
            or account.history_start is None
            or account.history_end is None
            or account.history_start > request.start
            or account.history_end < request.end
        ):
            history.append("missing")
        elif request.end > request.evaluated_at.date():
            history.append("unknown")
        else:
            state = freshness(
                account.source_synced_at, request.evaluated_at, policy.transaction_max_age
            )
            history.append(
                "satisfied" if state == "recent" else "missing" if state == "stale" else "unknown"
            )
    history_state = (
        "missing" if "missing" in history else "unknown" if "unknown" in history else "satisfied"
    )
    metrics: list[tuple[str, Metric]] = []
    for name, count in (
        ("categorized", sum(r.categorized is True for r in records)),
        ("category_suggested", sum(r.category_suggested is True for r in records)),
        ("enrichment_observed", sum(r.enrichment_observed is True for r in records)),
        ("attributed", sum(r.attributed for r in records)),
        ("allocated", sum(r.allocated for r in records)),
        ("canonical_records", len(records)),
    ):
        known = name not in {"categorized", "category_suggested", "enrichment_observed"} or all(
            getattr(r, name) is not None for r in records
        )
        metrics.append(
            (
                name,
                Metric(
                    count,
                    len(records) if known else None,
                    "authorized_current_posted_records_in_period_sample",
                ),
            )
        )
    aligned_known = bool(records) and all(r.enrichment_aligned is not None for r in records)
    metrics.append(
        (
            "enrichment_aligned",
            Metric(
                sum(r.enrichment_aligned is True for r in records),
                len(records) if aligned_known else None,
                "verified_source_alignment_only",
            ),
        )
    )
    metrics.append(
        (
            "recent_balances",
            Metric(
                sum(
                    s == "recent" and a.balance_present
                    for s, a in zip(balance_states, accounts, strict=True)
                ),
                len(accounts),
                "selected_authorized_canonical_accounts",
            ),
        )
    )
    metrics.append(
        (
            "accounts_with_balance",
            Metric(
                sum(a.balance_present for a in accounts),
                len(accounts),
                "selected_authorized_canonical_accounts",
            ),
        )
    )
    cash_accounts = tuple(a for a in accounts if a.balance_kind == "cash")
    cash_available = bool(cash_accounts) and all(a.available_cash_present for a in cash_accounts)
    metrics.append(
        (
            "known_available_cash",
            Metric(
                sum(a.available_cash_present for a in cash_accounts),
                len(cash_accounts),
                "selected_authorized_cash_accounts_only",
            ),
        )
    )
    balance_state = (
        "missing"
        if any(not a.balance_present for a in accounts)
        else "missing"
        if "stale" in balance_states
        else "unknown"
        if "unknown" in balance_states
        else "satisfied"
    )
    dimensions = (
        Dimension("authorization", "satisfied"),
        Dimension(
            "account_coverage",
            "unknown" if truncated else "satisfied",
            ("selected_authorized_scope_only",),
        ),
        Dimension("balance_freshness", balance_state),
        Dimension("cash_availability", "satisfied" if cash_available else "unknown"),
        Dimension("history_freshness_and_coverage", history_state),
        Dimension(
            "structural_consistency", "satisfied", ("persisted_constraints_current_sample_only",)
        ),
        Dimension("uniqueness", "unknown", ("canonical_ids_do_not_prove_bank_uniqueness",)),
        Dimension(
            "reconciliation",
            "unknown",
            ("confirmed_aliases_excluded_not_a_complete_reconciliation_claim",),
        ),
        Dimension(
            "categorization",
            "satisfied"
            if records and all(r.categorized for r in records)
            else "unknown"
            if not records or any(r.categorized is None for r in records)
            else "warning",
        ),
        Dimension(
            "enrichment",
            "satisfied"
            if aligned_known and all(r.enrichment_aligned for r in records)
            else "unknown",
        ),
        Dimension(
            "attribution",
            "satisfied"
            if records and all(r.attributed for r in records)
            else "unknown"
            if not records
            else "warning",
        ),
    )
    missing: list[str] = []
    warnings: list[str] = []
    unknown = truncated
    blocked = False
    if truncated:
        missing.append("complete_selected_scope")
    if request.capability == "account_overview":
        if balance_state != "satisfied":
            warnings.append("balance_" + balance_state)
            unknown |= balance_state == "unknown"
    else:
        if history_state != "satisfied":
            missing.append("qualified_period_history")
            blocked |= history_state == "missing"
            unknown |= history_state == "unknown"
        if not records:
            missing.append("eligible_records")
            unknown = True
        if any(r.categorized is False for r in records):
            warnings.append("categorization_incomplete")
        if any(r.categorized is None for r in records):
            warnings.append("categorization_evidence_unknown")
        if any(not r.attributed for r in records):
            warnings.append("attribution_incomplete")
    if (
        request.capability == "business_expense_review"
        and records
        and any(not r.attributed for r in records)
    ):
        blocked = True
        missing.append("confirmed_business_purpose_and_allocations")
    future = {
        "safe_to_spend": "known_obligations_and_calculation_policy",
        "cashflow_forecast": "forecast_methodology_and_future_income",
        "subscription_detection": "recurrence_methodology",
        "tax_readiness": "supporting_evidence_and_professionally_validated_tax_rules",
        "financial_health_score": "approved_health_methodology",
    }
    if request.capability in future:
        unknown = True
        missing.append(future[request.capability])
        if (
            request.capability in {"safe_to_spend", "cashflow_forecast"}
            and balance_state != "satisfied"
        ):
            missing.append("fresh_known_balances")
            blocked |= balance_state == "missing"
        if request.capability == "safe_to_spend" and not cash_available:
            blocked = True
            missing.append("known_available_cash_not_credit")
    if any(a.connection_state not in {"unknown", "active", "synthetic"} for a in accounts):
        warnings.append("provider_unavailable_stored_facts_retained")
    if request.capability != "account_overview" and not aligned_known:
        warnings.append("enrichment_alignment_unknown")
    status: Status = (
        "not_ready"
        if blocked
        else "unknown"
        if unknown
        else "ready_with_warnings"
        if warnings
        else "ready"
    )
    return GroupReadiness(
        currency,
        exponent,
        request.capability,
        request.purpose,
        status,
        tuple(missing),
        tuple(warnings),
        dimensions,
        tuple(metrics),
        request.start,
        request.end,
        request.evaluated_at,
        policy.version,
    )
