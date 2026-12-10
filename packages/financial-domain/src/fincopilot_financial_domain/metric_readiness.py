"""Explicit metric prerequisites; no calculators, defaults, access grants or caches."""

import hashlib
import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from types import MappingProxyType

from fincopilot_financial_domain.economic_contributions import Contributions, purpose_current
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.history_coverage import MOCK_ORIGIN
from fincopilot_financial_domain.liquidity import LiquidityReport
from fincopilot_financial_domain.metric_catalog import METRICS, metric_definition
from fincopilot_financial_domain.quality import (
    AccountEvidence,
    Policy,
    RecordEvidence,
    Status,
    aware,
    freshness,
)

BALANCE_ORIGINS = frozenset({"provider_record_instant", "mock_balance_observation_v1"})
HISTORY_ORIGINS = frozenset({MOCK_ORIGIN})
_BALANCE = frozenset(
    {
        "observed_cash_current",
        "observed_cash_available",
        "observed_liabilities",
        "observed_net_position",
        "safe_to_spend_estimate",
        "business_unallocated_cash",
    }
)
_PLANNING = frozenset({"safe_to_spend_estimate", "business_unallocated_cash"})
_AVAILABLE = _PLANNING | {"observed_cash_available"}
_CASH_HISTORY = frozenset(
    {
        "cash_inflows",
        "cash_outflows",
        "net_cash_movement",
        "financing_inflows",
        "financing_outflows",
    }
)
_ECONOMIC = frozenset(
    {
        "economic_income",
        "gross_spending",
        "spending_refunds",
        "net_spending",
        "economic_surplus",
        "financing_inflows",
        "financing_outflows",
        "cross_context_transfers",
    }
)


@dataclass(frozen=True, slots=True)
class Applicability:
    balance: bool
    history: bool


METRIC_APPLICABILITY = MappingProxyType(
    {
        key: Applicability(
            key in _BALANCE, key not in _BALANCE and key != "granted_business_expenses"
        )
        for key in METRICS
    }
)


def _version(value: str) -> None:
    if (
        type(value) is not str
        or not value
        or len(value) > 64
        or any(not (c.isalnum() or c in "-_.") for c in value)
    ):
        raise FinancialValidation("Invalid metric policy version")


@dataclass(frozen=True, slots=True)
class ClockRule:
    max_age: timedelta | None
    origins: frozenset[str]

    def __post_init__(self) -> None:
        if (
            type(self.origins) is not frozenset
            or not self.origins <= BALANCE_ORIGINS | HISTORY_ORIGINS
        ):
            raise FinancialValidation("Invalid metric evidence origin")
        if self.max_age is not None:
            # Validate the actual supplied age through the accepted Policy bound.
            # This temporary validation creates no fallback/not-applicable clock.
            Policy("metric-clock-v1", self.max_age, self.max_age)
            if not self.origins:
                raise FinancialValidation("Configured clock needs an explicit origin")


@dataclass(frozen=True, slots=True)
class MetricRule:
    metric_id: str
    balance: ClockRule | None = None
    history: ClockRule | None = None

    def __post_init__(self) -> None:
        metric_definition(self.metric_id)
        applicable = METRIC_APPLICABILITY[self.metric_id]
        for rule, enabled, origins in (
            (self.balance, applicable.balance, BALANCE_ORIGINS),
            (self.history, applicable.history, HISTORY_ORIGINS),
        ):
            if rule is not None and (
                not isinstance(rule, ClockRule) or not enabled or not rule.origins <= origins
            ):
                raise FinancialValidation("Clock is not applicable to this metric")


@dataclass(frozen=True, slots=True)
class MetricProfile:
    profile_id: str
    version: str
    rules: tuple[MetricRule, ...]

    def __post_init__(self) -> None:
        _version(self.profile_id)
        _version(self.version)
        if (
            type(self.rules) is not tuple
            or len(self.rules) > len(METRICS)
            or any(not isinstance(r, MetricRule) for r in self.rules)
            or len({r.metric_id for r in self.rules}) != len(self.rules)
        ):
            raise FinancialValidation("Invalid metric policy entries")

    def rule(self, metric_id: str) -> MetricRule | None:
        metric_definition(metric_id)
        return next((rule for rule in self.rules if rule.metric_id == metric_id), None)

    @property
    def revision(self) -> str:
        def clock(value: ClockRule | None) -> object:
            if value is None:
                return None
            age = value.max_age
            micros = (
                None
                if age is None
                else (age.days * 86400 + age.seconds) * 1000000 + age.microseconds
            )
            return [micros, sorted(value.origins)]

        value = [
            self.profile_id,
            self.version,
            [
                [r.metric_id, clock(r.balance), clock(r.history)]
                for r in sorted(self.rules, key=lambda r: r.metric_id)
            ],
        ]
        return hashlib.sha256(
            json.dumps(value, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        ).hexdigest()


@dataclass(frozen=True, slots=True)
class MetricAccount:
    evidence: AccountEvidence
    balance_origin: str | None = None
    history_origin: str | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.evidence, AccountEvidence)
            or (self.balance_origin is not None and self.balance_origin not in BALANCE_ORIGINS)
            or (self.history_origin is not None and self.history_origin not in HISTORY_ORIGINS)
        ):
            raise FinancialValidation("Invalid metric account evidence")


@dataclass(frozen=True, slots=True)
class MetricWindow:
    accounts: tuple[MetricAccount, ...]
    records: tuple[RecordEvidence, ...] = ()
    accounts_truncated: bool = False
    records_truncated: bool = False
    pending_records: tuple[RecordEvidence, ...] | None = None
    economic_contributions: tuple[Contributions, ...] | None = None
    planning_report: LiquidityReport | None = None

    def __post_init__(self) -> None:
        if (
            type(self.accounts) is not tuple
            or len(self.accounts) > 25
            or any(not isinstance(a, MetricAccount) for a in self.accounts)
            or type(self.records) is not tuple
            or len(self.records) > 250
            or any(not isinstance(r, RecordEvidence) for r in self.records)
            or (
                self.pending_records is not None
                and (
                    type(self.pending_records) is not tuple
                    or len(self.pending_records) > 250
                    or any(not isinstance(r, RecordEvidence) for r in self.pending_records)
                )
            )
            or type(self.accounts_truncated) is not bool
            or type(self.records_truncated) is not bool
            or (
                self.planning_report is not None
                and not isinstance(self.planning_report, LiquidityReport)
            )
        ):
            raise FinancialValidation("Invalid metric evidence window")
        if len({(a.evidence.currency, a.evidence.exponent) for a in self.accounts}) > 1:
            raise FinancialValidation("Evaluate metric currencies separately")
        if (
            self.planning_report is not None
            and self.accounts
            and (
                self.planning_report.inputs.currency,
                self.planning_report.inputs.currency_exponent,
            )
            != (self.accounts[0].evidence.currency, self.accounts[0].evidence.exponent)
        ):
            raise FinancialValidation("Planning evidence currency differs from current cash")
        values = self.economic_contributions
        if values is not None and (
            type(values) is not tuple
            or len(values) > 100
            or any(not isinstance(value, Contributions) for value in values)
            or len({value.record.posting.id for value in values}) != len(values)
            or any(value.record.posting.status != "posted" for value in values)
            or (
                self.accounts
                and any(
                    (
                        value.record.posting.amount.currency,
                        value.record.posting.amount.currency_exponent,
                    )
                    != (self.accounts[0].evidence.currency, self.accounts[0].evidence.exponent)
                    for value in values
                )
            )
        ):
            raise FinancialValidation("Invalid current economic readiness inputs")


@dataclass(frozen=True, slots=True)
class MetricRequest:
    metric_id: str
    basis: str
    start: date
    end_exclusive: date
    evaluated_at: datetime

    def __post_init__(self) -> None:
        metric_definition(self.metric_id, basis=self.basis)
        aware(self.evaluated_at)
        if (
            type(self.start) is not date
            or type(self.end_exclusive) is not date
            or not 0 < (self.end_exclusive - self.start).days <= 3660
        ):
            raise FinancialValidation("Invalid metric readiness period")


@dataclass(frozen=True, slots=True)
class MetricReadiness:
    metric_id: str
    definition_version: str
    basis: str
    currency: str | None
    exponent: int | None
    status: Status
    missing_requirements: tuple[str, ...]
    warnings: tuple[str, ...]
    value: None
    observed_subset_available: bool
    comparison_eligible: bool
    profile_id: str | None
    profile_version: str | None
    profile_revision: str | None
    rule_version: str = "metric-readiness-v1"


def assess_metric(
    window: MetricWindow, request: MetricRequest, profile: MetricProfile | None
) -> MetricReadiness:
    if (
        not isinstance(window, MetricWindow)
        or not isinstance(request, MetricRequest)
        or (profile is not None and not isinstance(profile, MetricProfile))
    ):
        raise FinancialValidation("Invalid metric readiness input")
    missing: set[str] = set()
    warnings: set[str] = set()
    blocked = False
    unknown = False
    applicable = METRIC_APPLICABILITY[request.metric_id]
    rule = profile.rule(request.metric_id) if profile else None
    accounts = window.accounts
    observed = bool(accounts or window.records)
    if not accounts:
        missing.add("authorized_accounts")
        unknown = True
    if window.accounts_truncated or (applicable.history and window.records_truncated):
        missing.add("complete_selected_scope")
        unknown = True
    if rule is None:
        missing.add("metric_policy_unconfigured")
        unknown = True
    else:
        if applicable.balance:
            clock = rule.balance
            if clock is None or clock.max_age is None:
                missing.add("balance_age_unconfigured")
                unknown = True
            if request.metric_id == "observed_liabilities":
                relevant = tuple(a for a in accounts if a.evidence.balance_kind == "debt")
            elif request.metric_id == "observed_net_position":
                relevant = tuple(a for a in accounts if a.evidence.balance_kind in {"cash", "debt"})
            else:
                relevant = tuple(a for a in accounts if a.evidence.balance_kind == "cash")
            if not relevant or (
                request.metric_id == "observed_net_position" and len(relevant) != len(accounts)
            ):
                missing.add("eligible_balance_semantics")
                unknown = True
            for a in relevant:
                evidence = a.evidence
                present = (
                    evidence.available_cash_present
                    if request.metric_id in _AVAILABLE
                    else evidence.balance_present
                )
                if not present:
                    missing.add(
                        "known_available_cash_required"
                        if request.metric_id in _AVAILABLE
                        else "known_balance_required"
                    )
                    blocked = True
                if clock is not None and clock.max_age is not None:
                    state = freshness(
                        evidence.balance_as_of
                        if evidence.balance_time_trusted and a.balance_origin in clock.origins
                        else None,
                        request.evaluated_at,
                        clock.max_age,
                    )
                    if state == "stale":
                        missing.add("fresh_balance_required")
                        blocked = True
                    elif state == "unknown":
                        missing.add("trusted_balance_clock")
                        unknown = True
        if applicable.history:
            clock = rule.history
            if clock is None or clock.max_age is None:
                missing.add("history_age_unconfigured")
                unknown = True
            for a in accounts:
                evidence = a.evidence
                if not evidence.history_generation_verified or evidence.history_status == "unknown":
                    missing.add("qualified_period_history")
                    unknown = True
                elif (
                    evidence.history_status != "complete"
                    or evidence.history_start is None
                    or evidence.history_end is None
                    or evidence.history_start > request.start
                    or evidence.history_end < request.end_exclusive - timedelta(days=1)
                ):
                    missing.add("qualified_period_history")
                    warnings.add("partial_history")
                    blocked = True
                if request.end_exclusive - timedelta(days=1) > request.evaluated_at.date():
                    missing.add("qualified_period_history")
                    unknown = True
                if clock is not None and clock.max_age is not None:
                    state = freshness(
                        evidence.source_synced_at if a.history_origin in clock.origins else None,
                        request.evaluated_at,
                        clock.max_age,
                    )
                    if state == "stale":
                        missing.add("fresh_history_required")
                        blocked = True
                    elif state == "unknown":
                        missing.add("trusted_history_clock")
                        unknown = True
            if request.metric_id in _CASH_HISTORY and any(
                a.evidence.balance_kind != "cash" for a in accounts
            ):
                missing.add("eligible_cash_account_semantics")
                unknown = True
        if request.metric_id in _ECONOMIC:
            # Only the server collector can bind these typed current results to
            # this exact authorized source window. P1 flags alone remain unknown.
            values = window.economic_contributions
            if values is None:
                missing.add("economic_interpretation_unavailable")
                unknown = True
            elif len(values) != len(window.records) or any(
                not request.start <= value.record.posting.date < request.end_exclusive
                or any(part.kind in {"unresolved", "pending", "removed"} for part in value.parts)
                for value in values
            ):
                missing.add("current_economic_interpretation_required")
                unknown = True
        purpose_records = (
            window.pending_records if request.metric_id == "pending_activity" else window.records
        )
        if request.basis == "economic_purpose":
            values = window.economic_contributions
            if values is not None and request.metric_id != "pending_activity":
                # Current personal purpose needs no fictitious allocation row.
                # Spending does not require purpose for independently proven
                # non-spending meaning, which contributes no spending slice.
                relevant_kinds = {
                    "gross_spending": {"expense", "refund", "unresolved"},
                    "spending_refunds": {"expense", "refund", "unresolved"},
                    "net_spending": {"expense", "refund", "unresolved"},
                    "economic_income": {"income", "unresolved"},
                    "economic_surplus": {"income", "expense", "refund", "unresolved"},
                }.get(request.metric_id)
                applicable_values = tuple(
                    value
                    for value in values
                    if relevant_kinds is None
                    or any(part.kind in relevant_kinds for part in value.parts)
                )
                purpose_missing = any(
                    not purpose_current(value.record) for value in applicable_values
                )
            else:
                purpose_missing = purpose_records is not None and any(
                    not r.attributed or not r.allocated for r in purpose_records
                )
            if purpose_missing:
                missing.add("confirmed_purpose_allocations_required")
                blocked = True
        if request.metric_id in _PLANNING:
            plan = window.planning_report
            if plan is None:
                missing.add("planning_inputs_unavailable")
                unknown = True
            elif (
                plan.metric_id != request.metric_id
                or plan.inputs.start != request.start
                or plan.inputs.end_exclusive != request.end_exclusive
            ):
                missing.add("current_matching_planning_inputs_required")
                blocked = True
            elif plan.readiness != "ready" or plan.primary is None or plan.missing_requirements:
                missing.update(plan.missing_requirements or ("planning_inputs_unavailable",))
                blocked = True
        if request.metric_id == "recurring_commitments":
            missing.add("recurrence_inputs_unavailable")
            unknown = True
        if request.metric_id == "pending_activity" and window.pending_records is None:
            missing.add("pending_evidence_unavailable")
            unknown = True
        if request.metric_id == "granted_business_expenses":
            missing.add("recipient_evidence_unavailable")
            unknown = True
    if any(a.evidence.connection_state not in {"unknown", "active", "synthetic"} for a in accounts):
        warnings.add("provider_unavailable_stored_facts_retained")
    if missing and observed:
        warnings.add("observed_subset_only")
    status: Status = (
        "not_ready"
        if blocked
        else "unknown"
        if unknown
        else "ready_with_warnings"
        if warnings
        else "ready"
    )
    first = accounts[0].evidence if accounts else None
    return MetricReadiness(
        request.metric_id,
        metric_definition(request.metric_id).definition_version,
        request.basis,
        first.currency if first else None,
        first.exponent if first else None,
        status,
        tuple(sorted(missing)),
        tuple(sorted(warnings)),
        None,
        observed,
        applicable.history and status in {"ready", "ready_with_warnings"},
        profile.profile_id if profile else None,
        profile.version if profile else None,
        profile.revision if profile else None,
    )
