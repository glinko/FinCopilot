"""Versioned observations from existing analytics; never advice or access grants."""

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.economic_contributions import Contributions
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.metric_readiness import MetricReadiness
from fincopilot_financial_domain.money import MAX_MINOR, Money
from fincopilot_financial_domain.period_trends import TrendReport
from fincopilot_financial_domain.recurring_series import DetectionReport

VERSION = "insight-rules-v1"
Rule = Literal[
    "recurring_price_increase",
    "recurring_payment_discovered",
    "category_spend_increase",
    "data_quality_issue",
]
RULES = frozenset(
    {
        "recurring_price_increase",
        "recurring_payment_discovered",
        "category_spend_increase",
        "data_quality_issue",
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
    if facts["currency_exponent"] != "2":
        raise FinancialValidation("Invalid insight currency exponent")
    Money(0, facts["currency"], 2)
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
class RulePolicy:
    policy_id: str
    version: int
    thresholds: tuple[CurrencyThreshold, ...]
    dashboard_limit: int = 5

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
        ):
            raise FinancialValidation("Invalid immutable insight policy")

    @property
    def revision(self) -> str:
        return _hash(
            self.policy_id,
            self.version,
            [vars_for_threshold(value) for value in self.thresholds],
            self.dashboard_limit,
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
    priority: Literal["data_integrity", "informational"]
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
            or self.priority
            != ("data_integrity" if self.rule_id == "data_quality_issue" else "informational")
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
        "data_integrity" if rule == "data_quality_issue" else "informational",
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
    ):
        raise FinancialValidation("Invalid bounded current insight inputs")
    sources = {value.record.posting.id: value for value in observations}
    items: dict[str, Insight] = {}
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
            key=lambda item: (item.priority != "data_integrity", item.rule_id, item.key),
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


def render(item: Insight) -> tuple[str, str]:
    """English plain text reference templates. Future clients must render as text."""
    if not isinstance(item, Insight):
        raise FinancialValidation("Invalid insight template input")
    facts = dict(item.facts)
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
