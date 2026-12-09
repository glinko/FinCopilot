"""Versioned observations from existing analytics; never advice or access grants."""

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date, timedelta
from fractions import Fraction
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.economic_contributions import Contributions
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.income_cashflow import IncomeReport
from fincopilot_financial_domain.liquidity import LiquidityReport
from fincopilot_financial_domain.metric_readiness import MetricReadiness
from fincopilot_financial_domain.money import MAX_MINOR, Money
from fincopilot_financial_domain.period_trends import TrendReport
from fincopilot_financial_domain.planning_inputs import Occurrence
from fincopilot_financial_domain.recurring_series import DetectionReport

VERSION = "insight-rules-v1"
Rule = Literal[
    "recurring_price_increase",
    "recurring_payment_discovered",
    "category_spend_increase",
    "data_quality_issue",
    "upcoming_confirmed_commitment",
    "unusual_transaction",
    "income_pattern_changed",
    "unresolved_money_movement",
    "account_usage_mismatch",
    "potential_cash_shortfall",
]
RULES = frozenset(
    {
        "recurring_price_increase",
        "recurring_payment_discovered",
        "category_spend_increase",
        "data_quality_issue",
        "upcoming_confirmed_commitment",
        "unusual_transaction",
        "income_pattern_changed",
        "unresolved_money_movement",
        "account_usage_mismatch",
        "potential_cash_shortfall",
    }
)


def _validate_facts(rule: str, facts: dict[str, str]) -> None:
    common = {"merchant", "cadence", "currency", "currency_exponent", "series_key"}
    expected = {
        "recurring_payment_discovered": common,
        "recurring_price_increase": common
        | {
            "old_amount_minor",
            "new_amount_minor",
            "change_minor",
            "previous_date",
            "observed_date",
        },
        "category_spend_increase": {
            "category",
            "currency",
            "currency_exponent",
            "old_amount_minor",
            "new_amount_minor",
            "change_minor",
            "previous_start",
            "previous_end_exclusive",
            "current_start",
            "current_end_exclusive",
        },
        "data_quality_issue": {"metric_id", "status", "reasons", "currency"},
        "upcoming_confirmed_commitment": {
            "occurrence_id",
            "kind",
            "minimum_minor",
            "maximum_minor",
            "currency",
            "currency_exponent",
            "due_start",
            "due_end",
        },
        "unusual_transaction": {
            "category",
            "amount_minor",
            "baseline_numerator",
            "baseline_denominator",
            "mad_numerator",
            "mad_denominator",
            "currency",
            "currency_exponent",
        },
        "income_pattern_changed": {
            "source_key",
            "last_date",
            "expected_date",
            "interval_days",
            "currency",
            "currency_exponent",
        },
        "unresolved_money_movement": {"reason"},
        "account_usage_mismatch": {"reason", "purpose"},
        "potential_cash_shortfall": {
            "plan_id",
            "metric_id",
            "currency",
            "currency_exponent",
            "reserve_shortfall_minor",
            "nominal_cash_shortfall_minor",
            "minimum_cash_minor",
            "minimum_headroom_date",
            "horizon_start",
            "horizon_end_exclusive",
        },
    }[rule]
    if set(facts) != expected or any(not value for value in facts.values()):
        raise FinancialValidation("Invalid closed insight facts")
    if rule == "data_quality_issue":
        if (
            facts["status"] not in {"unknown", "not_ready"}
            or re.fullmatch(r"[a-z][a-z0-9_]{0,79}", facts["metric_id"]) is None
            or re.fullmatch(r"[a-z0-9_,]{1,600}", facts["reasons"]) is None
            or facts["currency"] not in {"USD", "EUR", "unavailable"}
        ):
            raise FinancialValidation("Invalid data quality insight facts")
        return
    if rule in {"unresolved_money_movement", "account_usage_mismatch"}:
        if rule == "account_usage_mismatch" and (
            facts["reason"]
            not in {
                "business_on_personal",
                "personal_on_business",
                "possible_business_use",
                "possible_personal_use",
            }
            or facts["purpose"] not in {"personal", "business", "mixed", "unknown"}
        ):
            raise FinancialValidation("Invalid account usage review facts")
        if rule == "unresolved_money_movement" and facts["reason"] not in {
            "unresolved_relationship",
            "ambiguous_economic_flow",
        }:
            raise FinancialValidation("Invalid money movement review facts")
        return
    if facts["currency_exponent"] != "2":
        raise FinancialValidation("Invalid insight currency exponent")
    Money(0, facts["currency"], 2)
    if rule == "potential_cash_shortfall":
        try:
            UUID(facts["plan_id"])
            for key in (
                "reserve_shortfall_minor",
                "nominal_cash_shortfall_minor",
                "minimum_cash_minor",
            ):
                if re.fullmatch(r"-?(?:0|[1-9][0-9]{0,18})", facts[key]) is None:
                    raise ValueError
                Money(int(facts[key]), facts["currency"], 2)
            if (
                int(facts["reserve_shortfall_minor"])
                < max(1, int(facts["nominal_cash_shortfall_minor"]))
                or int(facts["nominal_cash_shortfall_minor"])
                != max(0, -int(facts["minimum_cash_minor"]))
                or facts["metric_id"] not in {"safe_to_spend_estimate", "business_unallocated_cash"}
                or not date.fromisoformat(facts["horizon_start"])
                <= date.fromisoformat(facts["minimum_headroom_date"])
                < date.fromisoformat(facts["horizon_end_exclusive"])
            ):
                raise ValueError
        except ValueError:
            raise FinancialValidation("Invalid verified liquidity facts") from None
    if rule == "upcoming_confirmed_commitment":
        try:
            UUID(facts["occurrence_id"])
            low, high = int(facts["minimum_minor"]), int(facts["maximum_minor"])
            if (
                any(
                    re.fullmatch(r"[1-9][0-9]{0,18}", facts[key]) is None
                    for key in ("minimum_minor", "maximum_minor")
                )
                or not 0 < low <= high <= MAX_MINOR
                or date.fromisoformat(facts["due_start"]) > date.fromisoformat(facts["due_end"])
                or facts["kind"] not in {"bill", "essential_spending", "debt_payment"}
            ):
                raise ValueError
        except ValueError:
            raise FinancialValidation("Invalid verified commitment facts") from None
    if rule == "unusual_transaction":
        if (
            any(
                re.fullmatch(r"(?:0|[1-9][0-9]{0,19})", facts[key]) is None
                for key in (
                    "amount_minor",
                    "baseline_numerator",
                    "baseline_denominator",
                    "mad_numerator",
                    "mad_denominator",
                )
            )
            or any(
                int(facts[key]) > (MAX_MINOR if key == "amount_minor" else 2 * MAX_MINOR)
                for key in ("amount_minor", "baseline_numerator", "mad_numerator")
            )
            or min(
                int(facts["amount_minor"]),
                int(facts["baseline_denominator"]),
                int(facts["mad_denominator"]),
            )
            <= 0
            or int(facts["baseline_denominator"]) not in {1, 2}
            or int(facts["mad_denominator"]) not in {1, 2}
        ):
            raise FinancialValidation("Invalid exact robust baseline")
    if rule == "income_pattern_changed":
        try:
            if (
                re.fullmatch(r"[a-f0-9]{64}", facts["source_key"]) is None
                or re.fullmatch(r"[1-9][0-9]{0,2}", facts["interval_days"]) is None
                or not 1 <= int(facts["interval_days"]) <= 366
                or not date.fromisoformat(facts["last_date"])
                < date.fromisoformat(facts["expected_date"])
                or (
                    date.fromisoformat(facts["expected_date"])
                    - date.fromisoformat(facts["last_date"])
                ).days
                != int(facts["interval_days"])
            ):
                raise ValueError
        except ValueError:
            raise FinancialValidation("Invalid income observation dates") from None
    if "series_key" in facts and (
        re.fullmatch(r"[a-f0-9]{64}", facts["series_key"]) is None
        or len(facts["merchant"]) > 200
        or facts["cadence"]
        not in {"weekly", "biweekly", "semimonthly", "monthly", "quarterly", "annual"}
    ):
        raise FinancialValidation("Invalid current recurring insight facts")
    if "change_minor" in facts:
        amounts = []
        for name in ("old_amount_minor", "new_amount_minor", "change_minor"):
            if re.fullmatch(r"(?:0|[1-9][0-9]{0,18})", facts[name]) is None:
                raise FinancialValidation("Insight amount is not an exact positive magnitude")
            amounts.append(Money(int(facts[name]), facts["currency"], 2).amount_minor)
        if not 0 < amounts[0] < amounts[1] or amounts[2] != amounts[1] - amounts[0]:
            raise FinancialValidation("Insight amounts do not reconcile")
    try:
        if rule == "recurring_price_increase" and date.fromisoformat(
            facts["previous_date"]
        ) >= date.fromisoformat(facts["observed_date"]):
            raise FinancialValidation("Insight dates are not ordered")
        if rule == "category_spend_increase" and not date.fromisoformat(
            facts["previous_start"]
        ) < date.fromisoformat(facts["previous_end_exclusive"]) <= date.fromisoformat(
            facts["current_start"]
        ) < date.fromisoformat(facts["current_end_exclusive"]):
            raise FinancialValidation("Invalid insight comparison dates")
    except ValueError:
        raise FinancialValidation("Invalid insight reporting date") from None


def _hash(*values: object) -> str:
    return hashlib.sha256(
        json.dumps(values, sort_keys=True, separators=(",", ":"), default=str).encode()
    ).hexdigest()


@dataclass(frozen=True, slots=True)
class CurrencyThreshold:
    currency: str
    currency_exponent: int
    category_absolute_minor: int
    category_relative_numerator: int
    category_relative_denominator: int
    price_absolute_minor: int

    def __post_init__(self) -> None:
        Money(0, self.currency, self.currency_exponent)
        if any(
            type(value) is not int or not 1 <= value <= MAX_MINOR
            for value in (
                self.category_absolute_minor,
                self.category_relative_numerator,
                self.category_relative_denominator,
                self.price_absolute_minor,
            )
        ):
            raise FinancialValidation("Insight thresholds require explicit positive exact integers")


@dataclass(frozen=True, slots=True)
class ObservationPolicy:
    """Explicit cohort settings; no operational defaults or universal guidance."""

    minimum_history: int
    absolute_increase_minor: int
    mad_multiplier_numerator: int
    mad_multiplier_denominator: int
    income_delay_days: int

    def __post_init__(self) -> None:
        if (
            any(
                type(value) is not int
                for value in (
                    self.minimum_history,
                    self.absolute_increase_minor,
                    self.mad_multiplier_numerator,
                    self.mad_multiplier_denominator,
                    self.income_delay_days,
                )
            )
            or not 3 <= self.minimum_history <= 99
            or not 1 <= self.absolute_increase_minor <= MAX_MINOR
            or not 1 <= self.mad_multiplier_numerator <= 1000
            or not 1 <= self.mad_multiplier_denominator <= 1000
            or not 0 <= self.income_delay_days <= 31
        ):
            raise FinancialValidation("Explicit bounded robust observation policy required")


@dataclass(frozen=True, slots=True)
class RulePolicy:
    policy_id: str
    version: int
    thresholds: tuple[CurrencyThreshold, ...]
    dashboard_limit: int = 5
    observation: "ObservationPolicy | None" = None

    def __post_init__(self) -> None:
        if (
            type(self.policy_id) is not str
            or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", self.policy_id) is None
            or type(self.version) is not int
            or not 1 <= self.version <= 2_147_483_646
            or type(self.thresholds) is not tuple
            or not 1 <= len(self.thresholds) <= 2
            or any(not isinstance(value, CurrencyThreshold) for value in self.thresholds)
            or len({value.currency for value in self.thresholds}) != len(self.thresholds)
            or type(self.dashboard_limit) is not int
            or not 1 <= self.dashboard_limit <= 25
            or (
                self.observation is not None and not isinstance(self.observation, ObservationPolicy)
            )
        ):
            raise FinancialValidation("Invalid immutable insight policy")

    @property
    def revision(self) -> str:
        return _hash(
            self.policy_id,
            self.version,
            [vars_for_threshold(value) for value in self.thresholds],
            self.dashboard_limit,
            self.observation,
        )

    def threshold(self, currency: str, exponent: int) -> CurrencyThreshold | None:
        return next(
            (
                value
                for value in self.thresholds
                if (value.currency, value.currency_exponent) == (currency, exponent)
            ),
            None,
        )


def vars_for_threshold(value: CurrencyThreshold) -> tuple[object, ...]:
    return (
        value.currency,
        value.currency_exponent,
        value.category_absolute_minor,
        value.category_relative_numerator,
        value.category_relative_denominator,
        value.price_absolute_minor,
    )


@dataclass(frozen=True, slots=True)
class Insight:
    key: str
    rule_id: Rule
    title_key: str
    body_key: str
    priority: Literal["data_integrity", "cash_shortfall", "informational"]
    facts: tuple[tuple[str, str], ...]
    evidence_refs: tuple[UUID, ...]
    facts_revision: str
    rule_version: str = VERSION

    def __post_init__(self) -> None:
        if (
            self.rule_id not in RULES
            or self.rule_version != VERSION
            or self.title_key != self.rule_id + ".title"
            or self.body_key != self.rule_id + ".body"
            or self.priority != _priority(self.rule_id)
            or type(self.key) is not str
            or re.fullmatch(r"[a-f0-9]{64}", self.key) is None
            or type(self.facts) is not tuple
            or not 1 <= len(self.facts) <= 16
            or any(
                type(pair) is not tuple
                or len(pair) != 2
                or any(type(value) is not str or len(value) > 600 for value in pair)
                for pair in self.facts
            )
            or len(dict(self.facts)) != len(self.facts)
            or type(self.evidence_refs) is not tuple
            or len(self.evidence_refs) > 100
            or any(type(value) is not UUID for value in self.evidence_refs)
            or tuple(sorted(set(self.evidence_refs))) != self.evidence_refs
            or self.facts_revision
            != _hash(self.rule_id, self.rule_version, self.facts, self.evidence_refs)
        ):
            raise FinancialValidation("Invalid verified insight template")
        _validate_facts(self.rule_id, dict(self.facts))
        if self.rule_id != "data_quality_issue" and not self.evidence_refs:
            raise FinancialValidation("Insight requires authorized source references")

    def to_json(self) -> dict[str, object]:
        return {
            "key": self.key,
            "rule_id": self.rule_id,
            "rule_version": self.rule_version,
            "title_key": self.title_key,
            "body_key": self.body_key,
            "priority": self.priority,
            "facts": dict(self.facts),
            "evidence_refs": [str(value) for value in self.evidence_refs],
            "facts_revision": self.facts_revision,
        }


@dataclass(frozen=True, slots=True)
class InsightBatch:
    items: tuple[Insight, ...]
    warnings: tuple[str, ...]
    policy_revision: str | None
    dashboard_limit: int = 5
    rule_version: str = VERSION

    @property
    def dashboard(self) -> tuple[Insight, ...]:
        return self.items[: self.dashboard_limit]


def _priority(rule: str) -> Literal["data_integrity", "cash_shortfall", "informational"]:
    return (
        "data_integrity"
        if rule == "data_quality_issue"
        else "cash_shortfall"
        if rule == "potential_cash_shortfall"
        else "informational"
    )


def _insight(
    scope: str, rule: Rule, subject: object, facts: dict[str, str], refs: tuple[UUID, ...]
) -> Insight:
    ordered = tuple(sorted(facts.items()))
    identities = tuple(sorted(set(refs)))
    return Insight(
        _hash(VERSION, rule, scope, subject),
        rule,
        rule + ".title",
        rule + ".body",
        _priority(rule),
        ordered,
        identities,
        _hash(rule, VERSION, ordered, identities),
    )


def evaluate(
    scope_key: str,
    recurring: DetectionReport,
    observations: tuple[Contributions, ...],
    *,
    trends: TrendReport | None = None,
    policy: RulePolicy | None = None,
    readiness: tuple[MetricReadiness, ...] = (),
    occurrences: tuple[Occurrence, ...] = (),
    reporting_date: date | None = None,
    income: IncomeReport | None = None,
    unresolved_refs: tuple[UUID, ...] = (),
    unresolved_evidence: tuple[tuple[UUID, ...], ...] = (),
    liquidity: LiquidityReport | None = None,
    liquidity_plan_id: UUID | None = None,
) -> InsightBatch:
    """Inputs are current internal producer results; the repository reauthorizes."""
    if (
        type(scope_key) is not str
        or re.fullmatch(r"[a-f0-9]{64}", scope_key) is None
        or not isinstance(recurring, DetectionReport)
        or len(recurring.candidates) > 100
        or type(observations) is not tuple
        or len(observations) > 100
        or any(not isinstance(value, Contributions) for value in observations)
        or len({value.record.posting.id for value in observations}) != len(observations)
        or (trends is not None and not isinstance(trends, TrendReport))
        or (policy is not None and not isinstance(policy, RulePolicy))
        or type(readiness) is not tuple
        or len(readiness) > 100
        or any(not isinstance(value, MetricReadiness) for value in readiness)
        or type(occurrences) is not tuple
        or len(occurrences) > 100
        or any(not isinstance(value, Occurrence) for value in occurrences)
        or len({value.id for value in occurrences}) != len(occurrences)
        or (reporting_date is not None and type(reporting_date) is not date)
        or (income is not None and not isinstance(income, IncomeReport))
        or (liquidity is not None and not isinstance(liquidity, LiquidityReport))
        or (liquidity_plan_id is not None and type(liquidity_plan_id) is not UUID)
        or ((liquidity is None) != (liquidity_plan_id is None))
        or type(unresolved_refs) is not tuple
        or len(unresolved_refs) > 100
        or any(type(value) is not UUID for value in unresolved_refs)
        or type(unresolved_evidence) is not tuple
        or len(unresolved_evidence) > 100
        or any(
            type(group) is not tuple
            or not 1 <= len(group) <= 2
            or any(type(identity) is not UUID for identity in group)
            or len(set(group)) != len(group)
            for group in unresolved_evidence
        )
    ):
        raise FinancialValidation("Invalid bounded current insight inputs")
    sources = {value.record.posting.id: value for value in observations}
    items: dict[str, Insight] = {}
    if (
        liquidity is not None
        and liquidity_plan_id is not None
        and liquidity.readiness == "ready"
        and not liquidity.missing_requirements
        and liquidity.primary is not None
        and liquidity.primary.reserve_shortfall.amount_minor > 0
    ):
        path = liquidity.primary
        refs = (liquidity_plan_id, *liquidity.observation_ids, *liquidity.included_commitments)
        if len(set(refs)) <= 100:
            facts = {
                "plan_id": str(liquidity_plan_id),
                "metric_id": liquidity.metric_id,
                "currency": path.reserve_shortfall.currency,
                "currency_exponent": str(path.reserve_shortfall.currency_exponent),
                "reserve_shortfall_minor": str(path.reserve_shortfall.amount_minor),
                "nominal_cash_shortfall_minor": str(path.nominal_cash_shortfall.amount_minor),
                "minimum_cash_minor": str(path.minimum_cash.amount_minor),
                "minimum_headroom_date": path.minimum_headroom_date.isoformat(),
                "horizon_start": liquidity.inputs.start.isoformat(),
                "horizon_end_exclusive": liquidity.inputs.end_exclusive.isoformat(),
            }
            item = _insight(scope_key, "potential_cash_shortfall", liquidity_plan_id, facts, refs)
            items[item.key] = item
    related: set[UUID] = set()
    for endpoints in unresolved_evidence:
        # A relationship is one review item, with every selected authorized leg.
        # Missing counterpart evidence cannot be replaced by an anchor-only claim.
        if any(
            identity not in sources or sources[identity].record.posting.status != "posted"
            for identity in endpoints
        ):
            continue
        refs = tuple(sorted(endpoints))
        related.update(refs)
        item = _insight(
            scope_key,
            "unresolved_money_movement",
            refs,
            {"reason": "unresolved_relationship"},
            refs,
        )
        items[item.key] = item
    for occurrence in occurrences:
        if (
            reporting_date is None
            or occurrence.state != "confirmed"
            or occurrence.kind == "expected_income"
            or occurrence.amount is None
            or occurrence.due is None
            or occurrence.due.start < reporting_date
        ):
            continue
        unit = occurrence.amount.minimum
        item = _insight(
            scope_key,
            "upcoming_confirmed_commitment",
            occurrence.id,
            {
                "occurrence_id": str(occurrence.id),
                "kind": occurrence.kind,
                "minimum_minor": str(unit.amount_minor),
                "maximum_minor": str(occurrence.amount.maximum.amount_minor),
                "currency": unit.currency,
                "currency_exponent": str(unit.currency_exponent),
                "due_start": occurrence.due.start.isoformat(),
                "due_end": occurrence.due.end.isoformat(),
            },
            (occurrence.id,),
        )
        items[item.key] = item
    for value in observations:
        posting = value.record.posting
        if posting.status != "posted":
            continue
        attribution = value.record.attribution
        if attribution is not None and attribution.review_state == "candidate":
            reasons = set(attribution.reasons) & {
                "business_on_personal",
                "personal_on_business",
                "possible_business_use",
                "possible_personal_use",
            }
            if (
                reasons
                and "inputs_changed" not in attribution.reasons
                and "manual_conflict" not in attribution.reasons
            ):
                item = _insight(
                    scope_key,
                    "account_usage_mismatch",
                    posting.id,
                    {"reason": sorted(reasons)[0], "purpose": attribution.purpose},
                    (posting.id,),
                )
                items[item.key] = item
        if posting.id in unresolved_refs and posting.id not in related:
            item = _insight(
                scope_key,
                "unresolved_money_movement",
                posting.id,
                {"reason": "unresolved_relationship"},
                (posting.id,),
            )
            items[item.key] = item
        elif (
            posting.id not in related
            and any(part.kind == "unresolved" for part in value.parts)
            and posting.economic_type
            in {
                "transfer",
                "credit_card_repayment",
                "owner_related",
            }
        ):
            item = _insight(
                scope_key,
                "unresolved_money_movement",
                posting.id,
                {"reason": "ambiguous_economic_flow"},
                (posting.id,),
            )
            items[item.key] = item
    settings = policy.observation if policy else None
    if settings is not None:
        for value in observations:
            posting = value.record.posting
            category = value.record.category.category_code
            if (
                policy is None
                or policy.threshold(posting.amount.currency, posting.amount.currency_exponent)
                is None
            ):
                continue
            if not any(
                proof.metric_id == "gross_spending"
                and proof.comparison_eligible
                and not proof.missing_requirements
                and (proof.currency, proof.exponent)
                == (posting.amount.currency, posting.amount.currency_exponent)
                for proof in readiness
            ):
                continue
            if (
                posting.status != "posted"
                or len(value.parts) != 1
                or value.parts[0].kind != "expense"
                or value.record.category.needs_review
                or category in {"expenses.unknown", "unknown"}
            ):
                continue
            historical = [
                other
                for other in observations
                if other.record.posting.account_id == posting.account_id
                and other.record.posting.workspace_id == posting.workspace_id
                and other.record.posting.amount.currency == posting.amount.currency
                and other.record.posting.date < posting.date
                and other.record.posting.status == "posted"
                and other.record.category.category_code == category
                and not other.record.category.needs_review
                and len(other.parts) == 1
                and other.parts[0].kind == "expense"
            ]
            if len(historical) < settings.minimum_history:
                continue
            amounts = sorted(
                Fraction(-other.record.posting.amount.amount_minor) for other in historical
            )
            median = _median(amounts)
            mad = _median(sorted(abs(amount - median) for amount in amounts))
            robust_delta = -posting.amount.amount_minor - median
            if robust_delta < settings.absolute_increase_minor or robust_delta <= mad * Fraction(
                settings.mad_multiplier_numerator, settings.mad_multiplier_denominator
            ):
                continue
            facts = {
                "category": category,
                "amount_minor": str(-posting.amount.amount_minor),
                "baseline_numerator": str(median.numerator),
                "baseline_denominator": str(median.denominator),
                "mad_numerator": str(mad.numerator),
                "mad_denominator": str(mad.denominator),
                "currency": posting.amount.currency,
                "currency_exponent": str(posting.amount.currency_exponent),
            }
            item = _insight(
                scope_key,
                "unusual_transaction",
                posting.id,
                facts,
                tuple(other.record.posting.id for other in historical) + (posting.id,),
            )
            items[item.key] = item
    if (
        settings is not None
        and income is not None
        and reporting_date is not None
        and income.request.start <= reporting_date < income.request.end_exclusive
    ):
        for income_group in income.groups:
            if (
                not income_group.income.comparison_eligible
                or income_group.income.missing_requirements
                or income_group.income.complete is None
            ):
                continue
            for source in income_group.sources:
                if (
                    source.transaction_count < settings.minimum_history
                    or len(source.interval_days) < 2
                    or len(set(source.interval_days)) != 1
                    or not source.observed_dates
                    or not 1 <= source.interval_days[0] <= 366
                    or not set(source.transaction_ids) <= sources.keys()
                ):
                    continue
                expected = max(source.observed_dates) + timedelta(days=source.interval_days[0])
                if reporting_date < expected + timedelta(days=settings.income_delay_days):
                    continue
                facts = {
                    "source_key": _hash(source.key),
                    "last_date": max(source.observed_dates).isoformat(),
                    "expected_date": expected.isoformat(),
                    "interval_days": str(source.interval_days[0]),
                    "currency": income_group.currency,
                    "currency_exponent": str(income_group.currency_exponent),
                }
                item = _insight(
                    scope_key, "income_pattern_changed", source.key, facts, source.transaction_ids
                )
                items[item.key] = item
    for candidate in recurring.candidates:
        if len(candidate.transaction_ids) != len(candidate.source_revisions) or len(
            set(candidate.transaction_ids)
        ) != len(candidate.transaction_ids):
            raise FinancialValidation("Invalid current recurring insight references")
        if (
            candidate.evidence_level != "moderate"
            or candidate.missing_requirements
            or candidate.cadence == "ambiguous"
            or candidate.status != "inferred"
        ):
            continue
        selected = tuple(sources.get(identity) for identity in candidate.transaction_ids)
        if any(value is None for value in selected):
            continue
        records = tuple(value for value in selected if value is not None)
        if len(records) < 3 or any(
            (value.record.posting.account_id, value.record.posting.workspace_id)
            != (candidate.account_id, candidate.workspace_id)
            or value.record.posting.source_revision != revision
            or value.record.posting.status != "posted"
            for value, revision in zip(records, candidate.source_revisions, strict=True)
        ):
            continue
        if (
            candidate.kind != "expense"
            or candidate.direction != "outflow"
            or any(
                len(value.parts) != 1
                or value.parts[0].kind != "expense"
                or value.record.posting.amount.amount_minor >= 0
                for value in records
            )
        ):
            continue
        merchant = " ".join(candidate.merchant.casefold().split())
        if any(
            " ".join((value.record.merchant or "").casefold().split()) != merchant
            for value in records
        ):
            raise FinancialValidation("Recurring insight merchant differs from actual observations")
        ordered = sorted(
            records, key=lambda value: (value.record.posting.date, value.record.posting.id)
        )
        refs = tuple(value.record.posting.id for value in ordered)
        # Same-day observations cannot prove an ordered price change.
        if len({value.record.posting.date for value in ordered}) != len(ordered):
            continue
        unit = ordered[-1].record.posting.amount
        if any(
            (value.record.posting.amount.currency, value.record.posting.amount.currency_exponent)
            != (unit.currency, unit.currency_exponent)
            for value in ordered
        ):
            continue
        facts = {
            "merchant": candidate.merchant,
            "cadence": candidate.cadence,
            "currency": unit.currency,
            "currency_exponent": str(unit.currency_exponent),
            "series_key": candidate.key,
        }
        item = _insight(scope_key, "recurring_payment_discovered", candidate.key, facts, refs)
        items[item.key] = item
        threshold = policy.threshold(unit.currency, unit.currency_exponent) if policy else None
        prior = tuple(-value.record.posting.amount.amount_minor for value in ordered[:-1])
        latest = -unit.amount_minor
        if (
            threshold is None
            or len(set(prior)) != 1
            or not 0 < prior[0] < latest
            or latest > MAX_MINOR
        ):
            continue
        change = latest - prior[0]
        if change < threshold.price_absolute_minor:
            continue
        facts = {
            **facts,
            "old_amount_minor": str(prior[0]),
            "new_amount_minor": str(latest),
            "change_minor": str(change),
            "previous_date": ordered[-2].record.posting.date.isoformat(),
            "observed_date": ordered[-1].record.posting.date.isoformat(),
        }
        item = _insight(scope_key, "recurring_price_increase", candidate.key, facts, refs)
        items[item.key] = item
    if trends is not None and policy is not None:
        for group in trends.groups:
            threshold = policy.threshold(group.currency, group.currency_exponent)
            if threshold is None:
                continue
            for contributor in group.contributors:
                comparison = contributor.change
                ratio = comparison.relative_change
                delta = comparison.absolute_change
                if (
                    contributor.dimension != "category"
                    or contributor.key in {"unknown", "expenses.unknown"}
                    or not comparison.comparable
                    or delta is None
                    or ratio is None
                    or comparison.current_observed is None
                    or comparison.previous_observed is None
                ):
                    continue
                if (
                    delta.amount_minor < threshold.category_absolute_minor
                    or ratio.numerator * threshold.category_relative_denominator
                    < threshold.category_relative_numerator * ratio.denominator
                ):
                    continue
                facts = {
                    "category": contributor.key,
                    "currency": group.currency,
                    "currency_exponent": str(group.currency_exponent),
                    "old_amount_minor": str(comparison.previous_observed.amount_minor),
                    "new_amount_minor": str(comparison.current_observed.amount_minor),
                    "change_minor": str(delta.amount_minor),
                    "previous_start": trends.periods.previous.start.isoformat(),
                    "previous_end_exclusive": trends.periods.previous.end_exclusive.isoformat(),
                    "current_start": trends.periods.current.start.isoformat(),
                    "current_end_exclusive": trends.periods.current.end_exclusive.isoformat(),
                }
                item = _insight(
                    scope_key,
                    "category_spend_increase",
                    (
                        contributor.key,
                        facts["previous_start"],
                        facts["current_start"],
                        facts["current_end_exclusive"],
                    ),
                    facts,
                    comparison.current_ids + comparison.previous_ids,
                )
                items[item.key] = item
    for proof in readiness:
        if proof.status not in {"unknown", "not_ready"} or not proof.missing_requirements:
            continue
        facts = {
            "metric_id": proof.metric_id,
            "status": proof.status,
            "reasons": ",".join(sorted(proof.missing_requirements)),
            "currency": proof.currency or "unavailable",
        }
        item = _insight(
            scope_key,
            "data_quality_issue",
            (proof.metric_id, proof.basis, proof.currency),
            facts,
            (),
        )
        items[item.key] = item
    result = tuple(
        sorted(
            items.values(),
            key=lambda item: (
                {"data_integrity": 0, "cash_shortfall": 1, "informational": 2}[item.priority],
                item.rule_id,
                item.key,
            ),
        )
    )
    if len(result) > 100:
        raise FinancialValidation("Insight batch exceeds bounded lifecycle")
    return InsightBatch(
        result,
        ("monetary_rule_policy_unconfigured",) if policy is None else (),
        policy.revision if policy else None,
        policy.dashboard_limit if policy else 5,
    )


def _median(values: list[Fraction]) -> Fraction:
    middle = len(values) // 2
    return values[middle] if len(values) % 2 else (values[middle - 1] + values[middle]) / 2


def render(item: Insight) -> tuple[str, str]:
    """English plain text reference templates. Future clients must render as text."""
    if not isinstance(item, Insight):
        raise FinancialValidation("Invalid insight template input")
    facts = dict(item.facts)
    if item.rule_id == "potential_cash_shortfall":
        return (
            "Known commitments may exceed protected cash",
            f"The no-future-income plan reaches a reserve shortfall of {facts['reserve_shortfall_minor']} minor units of {facts['currency']} on {facts['minimum_headroom_date']}. The nominal cash shortfall is {facts['nominal_cash_shortfall_minor']} minor units. Review cash and commitments; this is not an overdraft prediction.",
        )
    if item.rule_id == "upcoming_confirmed_commitment":
        return (
            "Confirmed upcoming commitment",
            f"Your confirmed {facts['kind']} is due {facts['due_start']} through {facts['due_end']}, between {facts['minimum_minor']} and {facts['maximum_minor']} minor units of {facts['currency']}.",
        )
    if item.rule_id == "unusual_transaction":
        return (
            "Observed purchase differs from prior activity",
            f"This {facts['category']} purchase is larger than the configured robust historical baseline. Review its evidence; this is not a fraud determination.",
        )
    if item.rule_id == "income_pattern_changed":
        return (
            "Usual income timing differs",
            f"A previously regular income stream expected around {facts['expected_date']} has not appeared in the currently covered observations. It may be delayed; no lost income is assumed.",
        )
    if item.rule_id == "unresolved_money_movement":
        return (
            "Review unresolved money movement",
            "Review this current ambiguous flow or relationship candidate to improve your reports. No transfer is automatically confirmed.",
        )
    if item.rule_id == "account_usage_mismatch":
        return (
            "Review account usage",
            f"An existing purpose review flag ({facts['reason']}) may need attention. This does not determine tax treatment or change the source transaction.",
        )
    if item.rule_id == "recurring_price_increase":
        return (
            "Observed payment increased",
            f"The latest {facts['merchant']} payment increased by {facts['change_minor']} minor units of {facts['currency']}. This does not establish a permanent price change.",
        )
    if item.rule_id == "recurring_payment_discovered":
        return (
            "Possible recurring payment",
            f"Observed {facts['merchant']} payments may recur {facts['cadence']}. Review the evidence; this is not a confirmed obligation.",
        )
    if item.rule_id == "category_spend_increase":
        return (
            "Observed category spending increased",
            f"Comparable {facts['category']} spending increased by {facts['change_minor']} minor units of {facts['currency']}.",
        )
    return (
        "Financial data needs review",
        f"The {facts['metric_id']} calculation is {facts['status']}: {facts['reasons']}. No missing amount is treated as zero.",
    )
