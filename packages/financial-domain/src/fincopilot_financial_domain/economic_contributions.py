"""Current economic meaning over exact source facts, independent of persistence.

Inputs come from current authorized repositories, never caller attestations. A
relationship reference is evidence only: it contributes no second bank record,
permission, inherited merchant/category or replacement reporting date.
"""

import re
from dataclasses import dataclass
from typing import Literal, cast
from uuid import UUID

from fincopilot_financial_domain.attribution import Attribution
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.models import Allocation, text_value, validate_allocations
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.taxonomy import CATEGORIES, CategoryProjection
from fincopilot_financial_domain.transfer_matching import (
    CurrentLink,
    Posting,
    transfer_effect,
)

RULE = "economic-contributions-v1"
Kind = Literal[
    "expense", "income", "refund", "financing", "transfer", "unresolved", "pending", "removed"
]
LinkKind = Literal[
    "internal_transfer",
    "credit_card_payment",
    "refund",
    "reversal",
    "financing",
    "owner_transfer_candidate",
    "reimbursement_candidate",
]
State = Literal["candidate", "confirmed", "rejected", "invalidated", "needs_review"]
KINDS = frozenset(
    {"expense", "income", "refund", "financing", "transfer", "unresolved", "pending", "removed"}
)
LINK_KINDS = frozenset(
    {
        "internal_transfer",
        "credit_card_payment",
        "refund",
        "reversal",
        "financing",
        "owner_transfer_candidate",
        "reimbursement_candidate",
    }
)
STATES = frozenset({"candidate", "confirmed", "rejected", "invalidated", "needs_review"})


def _revision(value: int, *, allow_zero: bool = False) -> None:
    if type(value) is not int or not (0 if allow_zero else 1) <= value <= 2_147_483_647:
        raise FinancialValidation("Invalid economic input revision")


@dataclass(frozen=True, slots=True)
class EconomicRecord:
    posting: Posting
    category: CategoryProjection
    merchant: str | None
    attribution: Attribution | None
    allocations: tuple[Allocation, ...] = ()
    classification_revision: int = 0
    allocation_revision: int = 0
    allocation_state: Literal["unresolved", "finalized", "needs_review"] = "unresolved"

    def __post_init__(self) -> None:
        if (
            not isinstance(self.posting, Posting)
            or not isinstance(self.category, CategoryProjection)
            or self.category.source_revision != self.posting.source_revision
            or type(self.category.category_code) is not str
            or self.category.category_code not in CATEGORIES
            or self.category.category_code == "activity"
            or (self.attribution is not None and not isinstance(self.attribution, Attribution))
            or type(self.allocations) is not tuple
            or len(self.allocations) > 100
            or any(not isinstance(value, Allocation) for value in self.allocations)
            or type(self.allocation_state) is not str
            or self.allocation_state not in {"unresolved", "finalized", "needs_review"}
        ):
            raise FinancialValidation("Invalid economic record")
        if self.attribution is not None and (
            self.attribution.source_revision != self.posting.source_revision
            or type(self.attribution.purpose) is not str
            or self.attribution.purpose
            not in {"personal", "business", "mixed", "transfer", "unknown"}
            or type(self.attribution.confirmed) is not bool
            or type(self.attribution.needs_review) is not bool
        ):
            raise FinancialValidation("Invalid current purpose projection")
        text_value(self.merchant, 200, True)
        _revision(self.classification_revision, allow_zero=True)
        _revision(self.allocation_revision, allow_zero=True)
        if self.allocation_state == "finalized":
            validate_allocations(self.posting.amount, self.allocations)


def purpose_current(record: EconomicRecord) -> bool:
    """Require current purpose and compatible exact allocation semantics.

    Legacy classification and allocation writers can be used independently; a
    confirmed personal/business label alone does not prove that their current
    combination agrees. This qualifies derived reads without rewriting either
    decision. Workspace-type/authority verification remains the repository's
    responsibility: an Allocation contains no such proof.
    """
    if not isinstance(record, EconomicRecord):
        raise FinancialValidation("Invalid economic purpose input")
    purpose = record.attribution
    if (
        purpose is None
        or not purpose.confirmed
        or purpose.needs_review
        or purpose.source_revision != record.posting.source_revision
        or record.allocation_state == "needs_review"
    ):
        return False
    if not record.allocations:
        return purpose.purpose == "personal"
    if record.allocation_state != "finalized" or record.allocation_revision <= 0:
        return False
    try:
        validate_allocations(record.posting.amount, record.allocations)
    except FinancialValidation:
        return False
    expected = {
        "personal": {"personal"},
        "business": {"business"},
        "mixed": {"personal", "business"},
    }.get(purpose.purpose)
    return expected is not None and {part.purpose for part in record.allocations} == expected


@dataclass(frozen=True, slots=True)
class EconomicLink:
    kind: LinkKind
    state: State
    source_id: UUID
    target_id: UUID | None
    matched: Money
    evidence_revision: str
    current_evidence_revision: str
    source_revision: int
    target_revision: int | None = None
    revision: int = 1

    def __post_init__(self) -> None:
        if (
            type(self.kind) is not str
            or self.kind not in LINK_KINDS
            or type(self.state) is not str
            or self.state not in STATES
            or type(self.source_id) is not UUID
            or (self.target_id is not None and type(self.target_id) is not UUID)
            or self.source_id == self.target_id
            or not isinstance(self.matched, Money)
            or self.matched.amount_minor <= 0
            or (self.target_id is None) != (self.target_revision is None)
            or any(
                type(value) is not str or re.fullmatch(r"[a-f0-9]{64}", value) is None
                for value in (self.evidence_revision, self.current_evidence_revision)
            )
            or type(self.revision) is not int
            or not 1 <= self.revision <= 2_147_483_646
        ):
            raise FinancialValidation("Invalid economic relationship carrier")
        _revision(self.source_revision)
        if self.target_revision is not None:
            _revision(self.target_revision)


@dataclass(frozen=True, slots=True)
class RelationshipEvidence:
    link: EconomicLink
    source: Posting
    target: Posting | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.link, EconomicLink)
            or not isinstance(self.source, Posting)
            or (self.target is not None and not isinstance(self.target, Posting))
        ):
            raise FinancialValidation("Invalid economic relationship snapshots")


@dataclass(frozen=True, slots=True)
class ContributionPart:
    kind: Kind
    amount: Money
    reasons: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if (
            type(self.kind) is not str
            or self.kind not in KINDS
            or not isinstance(self.amount, Money)
            or type(self.reasons) is not tuple
            or any(type(reason) is not str or not reason for reason in self.reasons)
            or (self.kind == "expense" and self.amount.amount_minor >= 0)
            or (self.kind in {"income", "refund"} and self.amount.amount_minor <= 0)
            or (self.kind in {"financing", "transfer"} and self.amount.amount_minor == 0)
        ):
            raise FinancialValidation("Invalid signed economic contribution")


@dataclass(frozen=True, slots=True)
class Contributions:
    record: EconomicRecord
    parts: tuple[ContributionPart, ...]
    cash_movement: Money | None
    reasons: tuple[str, ...] = ()
    rule_version: str = RULE

    def __post_init__(self) -> None:
        if (
            not isinstance(self.record, EconomicRecord)
            or type(self.parts) is not tuple
            or not 1 <= len(self.parts) <= len(KINDS)
            or any(not isinstance(part, ContributionPart) for part in self.parts)
            or len({part.kind for part in self.parts}) != len(self.parts)
            or (self.cash_movement is not None and not isinstance(self.cash_movement, Money))
            or type(self.reasons) is not tuple
            or any(type(reason) is not str or not reason for reason in self.reasons)
            or self.rule_version != RULE
        ):
            raise FinancialValidation("Invalid economic contribution set")
        source = self.record.posting.amount
        for part in self.parts:
            source.compatible(part.amount)
            if source.amount_minor != 0 and (
                part.amount.amount_minor == 0
                or (part.amount.amount_minor < 0) != (source.amount_minor < 0)
            ):
                raise FinancialValidation("Economic parts must preserve source direction")
        if sum(part.amount.amount_minor for part in self.parts) != source.amount_minor:
            raise FinancialValidation("Economic parts must conserve source amount")
        cash = transfer_effect(
            self.record.posting, None, selected_ids=frozenset({self.record.posting.id})
        ).cash_movement
        if self.cash_movement != cash:
            raise FinancialValidation("Cash movement must retain the literal eligible source")


def _manual_kind(posting: Posting) -> Kind | None:
    if not posting.classification_confirmed:
        return None
    kind = posting.economic_type
    if kind == "expense" and posting.amount.amount_minor < 0:
        return "expense"
    if kind in {"income", "refund"} and posting.amount.amount_minor > 0:
        return cast(Kind, kind)
    if kind == "financing" and posting.amount.amount_minor != 0:
        return "financing"
    if kind in {"transfer", "credit_card_repayment"}:
        local = transfer_effect(posting, None, selected_ids=frozenset({posting.id}))
        return "transfer" if local.economic_excluded else None
    return None


def _protected_conflict(posting: Posting, expected: frozenset[str]) -> bool:
    return posting.classification_confirmed and posting.economic_type not in expected | {"unknown"}


def _current(evidence: RelationshipEvidence, posting: Posting) -> bool:
    link, source, target = evidence.link, evidence.source, evidence.target
    if (
        link.state != "confirmed"
        or link.evidence_revision != link.current_evidence_revision
        or posting.id not in {link.source_id, link.target_id}
        or source.id != link.source_id
        or source.source_revision != link.source_revision
        or source.status != "posted"
        or source.amount.currency != link.matched.currency
        or source.amount.currency_exponent != link.matched.currency_exponent
        or not 0 < link.matched.amount_minor <= abs(source.amount.amount_minor)
    ):
        return False
    if link.target_id is None:
        return target is None
    return (
        target is not None
        and target.id == link.target_id
        and target.source_revision == link.target_revision
        and target.status == "posted"
        and target.amount.currency == link.matched.currency
        and target.amount.currency_exponent == link.matched.currency_exponent
        and 0 < link.matched.amount_minor <= abs(target.amount.amount_minor)
        and (source.amount.amount_minor < 0) != (target.amount.amount_minor < 0)
    )


def evaluate(
    record: EconomicRecord,
    relationships: tuple[RelationshipEvidence, ...] = (),
    *,
    selected_ids: frozenset[UUID],
) -> Contributions:
    """Classify only supported meaning; signed parts reconcile exactly to source.

    Original refund references may be outside the reporting period, after the
    repository independently verifies their currently selected account/source
    authority. Only ``record`` is a contribution, always on its own source date.
    Transfer/financing pairs retain the requested-set boundaries. No historical
    origin category, purpose, merchant or amount is copied onto a refund.
    """
    if (
        not isinstance(record, EconomicRecord)
        or type(relationships) is not tuple
        or len(relationships) > 100
        or any(not isinstance(value, RelationshipEvidence) for value in relationships)
        or len({(v.link.kind, v.link.source_id, v.link.target_id) for v in relationships})
        != len(relationships)
        or type(selected_ids) is not frozenset
        or not 1 <= len(selected_ids) <= 100
        or any(type(value) is not UUID for value in selected_ids)
        or record.posting.id not in selected_ids
    ):
        raise FinancialValidation("Invalid bounded economic input")
    posting = record.posting
    cash = transfer_effect(posting, None, selected_ids=frozenset({posting.id})).cash_movement
    reasons: set[str] = set()
    if record.category.needs_review:
        reasons.add("category_needs_review")
    if (
        record.attribution is None
        or not record.attribution.confirmed
        or record.attribution.needs_review
    ):
        reasons.add("purpose_not_currently_confirmed")
    if record.allocation_state != "finalized":
        reasons.add("allocation_not_finalized")

    def whole(kind: Kind, reason: str) -> Contributions:
        return Contributions(
            record,
            (ContributionPart(kind, posting.amount, (reason,)),),
            cash,
            tuple(sorted(reasons)),
        )

    if posting.status in {"pending", "removed"}:
        return whole(cast(Kind, posting.status), "outside_posted_economic_activity")
    manual = _manual_kind(posting)
    if posting.classification_confirmed and posting.economic_type not in {
        "unknown",
        "owner_related",
    }:
        if manual is None:
            return whole("unresolved", "unsupported_confirmed_type_or_direction")
    supported: dict[Kind, int] = {}
    conflict = False
    snapshot_conflict = False
    current_capacity = 0
    for evidence in relationships:
        link, source, target = evidence.link, evidence.source, evidence.target
        if not _current(evidence, posting):
            continue
        own = source if posting.id == source.id else target
        if own != posting:
            snapshot_conflict = True
            continue
        current_capacity += link.matched.amount_minor
        if link.kind in {"owner_transfer_candidate", "reimbursement_candidate"}:
            conflict = True
            continue
        if link.kind == "reversal":
            reasons.add("reversal_requires_independent_meaning")
            continue
        kind: Kind
        if link.kind == "refund":
            if target is None or source.amount.amount_minor >= 0 or target.amount.amount_minor <= 0:
                continue
            if _protected_conflict(source, frozenset({"expense"})) or _protected_conflict(
                target, frozenset({"refund"})
            ):
                conflict = True
                continue
            kind = "expense" if posting.id == source.id else "refund"
        elif link.kind == "financing":
            if target is not None and not {source.id, target.id} <= selected_ids:
                continue
            if target is None and not (
                source.classification_confirmed and source.economic_type == "financing"
            ):
                continue
            if _protected_conflict(source, frozenset({"financing"})) or (
                target is not None and _protected_conflict(target, frozenset({"financing"}))
            ):
                conflict = True
                continue
            kind = "financing"
        else:
            relevant = frozenset(
                value
                for value in (posting.id, source.id, target.id if target else None)
                if value is not None and value in selected_ids
            )
            effect = transfer_effect(
                posting,
                CurrentLink(
                    cast(Literal["internal_transfer", "credit_card_payment"], link.kind),
                    link.source_id,
                    link.target_id,
                    link.matched,
                    link.state,
                    link.evidence_revision,
                    link.current_evidence_revision,
                    link.source_revision,
                    link.target_revision,
                    link.revision,
                ),
                source,
                target,
                selected_ids=relevant,
            )
            if "protected_classification_conflict" in effect.reasons:
                conflict = True
            if not effect.economic_excluded:
                continue
            kind = "transfer"
        if manual is not None and kind != manual:
            conflict = True
            continue
        supported[kind] = supported.get(kind, 0) + link.matched.amount_minor
    if current_capacity > abs(posting.amount.amount_minor):
        raise FinancialValidation("Current relationships exceed source capacity")
    if snapshot_conflict:
        return whole("unresolved", "current_source_snapshot_conflict")
    if conflict:
        return whole("unresolved", "current_confirmed_meaning_conflict")
    if manual is not None:
        return whole(manual, "current_manual_classification")
    consumed = sum(supported.values())
    if not supported:
        return whole("unresolved", "economic_meaning_unconfirmed")
    sign = -1 if posting.amount.amount_minor < 0 else 1
    parts = [
        ContributionPart(
            kind,
            Money(sign * amount, posting.amount.currency, posting.amount.currency_exponent),
            ("current_confirmed_relationship",),
        )
        for kind, amount in sorted(supported.items())
    ]
    remaining = abs(posting.amount.amount_minor) - consumed
    if remaining:
        parts.append(
            ContributionPart(
                "unresolved",
                Money(sign * remaining, posting.amount.currency, posting.amount.currency_exponent),
                ("unproven_relationship_remainder",),
            )
        )
    return Contributions(record, tuple(parts), cash, tuple(sorted(reasons)))
