"""Bounded transfer suggestions and settlement exclusions, never access grants.

The database supplies current authorized canonical snapshots. These pure carriers
are not source attestations or reusable authorization. Unaffected postings retain
their facts; general income/spending interpretation belongs to its own policy.
"""

import re
from dataclasses import dataclass
from datetime import date as Date
from typing import Literal
from uuid import UUID

from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.models import AccountType, EconomicType
from fincopilot_financial_domain.money import Money

RULE = "transfer-matching-v1"
CASH = frozenset({"checking", "savings"})
KINDS = frozenset({"internal_transfer", "credit_card_payment"})
STATES = frozenset({"candidate", "confirmed", "rejected", "invalidated", "needs_review"})
ECONOMIC_TYPES = frozenset(
    {
        "income",
        "expense",
        "transfer",
        "refund",
        "financing",
        "credit_card_repayment",
        "owner_related",
        "unknown",
    }
)
Kind = Literal["internal_transfer", "credit_card_payment"]
Treatment = Literal["excluded", "unresolved", "not_transfer"]


def _revision(value: int) -> None:
    if type(value) is not int or not 1 <= value <= 2_147_483_647:
        raise FinancialValidation("Invalid source revision")


@dataclass(frozen=True, slots=True)
class Posting:
    id: UUID
    account_id: UUID
    workspace_id: UUID
    amount: Money
    date: Date
    account_type: AccountType
    status: Literal["pending", "posted", "removed"] = "posted"
    economic_type: EconomicType = "unknown"
    classification_confirmed: bool = False
    source_revision: int = 1

    def __post_init__(self) -> None:
        if (
            any(type(value) is not UUID for value in (self.id, self.account_id, self.workspace_id))
            or not isinstance(self.amount, Money)
            or type(self.date) is not Date
            or type(self.account_type) is not str
            or self.account_type not in CASH | {"credit_card", "loan", "other"}
            or type(self.status) is not str
            or self.status not in {"pending", "posted", "removed"}
            or type(self.economic_type) is not str
            or self.economic_type not in ECONOMIC_TYPES
            or type(self.classification_confirmed) is not bool
        ):
            raise FinancialValidation("Invalid transfer posting")
        _revision(self.source_revision)


@dataclass(frozen=True, slots=True)
class MatchPolicy:
    version: str
    max_days: int

    def __post_init__(self) -> None:
        if (
            type(self.version) is not str
            or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", self.version) is None
            or type(self.max_days) is not int
            or not 0 <= self.max_days <= 31
        ):
            raise FinancialValidation("Explicit bounded calendar-day matching policy required")


@dataclass(frozen=True, slots=True)
class Candidate:
    kind: Kind
    source_id: UUID
    target_id: UUID
    reasons: tuple[str, ...]
    auto_confirm_eligible: Literal[False] = False

    def __post_init__(self) -> None:
        if (
            type(self.kind) is not str
            or self.kind not in KINDS
            or type(self.source_id) is not UUID
            or type(self.target_id) is not UUID
            or self.source_id == self.target_id
            or type(self.reasons) is not tuple
            or any(type(value) is not str for value in self.reasons)
            or self.auto_confirm_eligible is not False
        ):
            raise FinancialValidation("Invalid review-only transfer candidate")


@dataclass(frozen=True, slots=True)
class CandidateSet:
    candidates: tuple[Candidate, ...]
    ambiguous: bool
    truncated: bool
    reasons: tuple[str, ...]
    rule_version: str = RULE


def _pair_kind(source: Posting, target: Posting) -> Kind | None:
    if (
        source.id == target.id
        or source.account_id == target.account_id
        or source.status != "posted"
        or target.status != "posted"
        or source.amount.amount_minor >= 0
        or target.amount.amount_minor <= 0
        or source.amount.currency != target.amount.currency
        or source.amount.currency_exponent != target.amount.currency_exponent
        or -source.amount.amount_minor != target.amount.amount_minor
    ):
        return None
    if source.account_type in CASH and target.account_type in CASH:
        return "internal_transfer"
    if source.account_type in CASH and target.account_type == "credit_card":
        return "credit_card_payment"
    return None


def detect(
    anchor: Posting,
    others: tuple[Posting, ...],
    policy: MatchPolicy,
    *,
    truncated: bool = False,
) -> CandidateSet:
    """Verify a bounded indexed-search page; never scan all history or confirm.

    UUID order agrees with the database keyset. Amount/date/account similarity
    produces a review suggestion only, including when there is just one match.
    Calendar days are explicit: this function invents no banking holiday calendar.
    """
    if (
        not isinstance(anchor, Posting)
        or not isinstance(policy, MatchPolicy)
        or type(others) is not tuple
        or len(others) > 25
        or any(not isinstance(row, Posting) for row in others)
        or len({row.id for row in others}) != len(others)
        or type(truncated) is not bool
    ):
        raise FinancialValidation("Invalid bounded transfer candidate input")
    candidates = []
    for row in sorted(others, key=lambda value: value.id.int):
        source, target = (anchor, row) if anchor.amount.amount_minor < 0 else (row, anchor)
        kind = _pair_kind(source, target)
        if kind is None or abs((anchor.date - row.date).days) > policy.max_days:
            continue
        candidates.append(
            Candidate(
                kind,
                source.id,
                target.id,
                (
                    "opposite_exact_amount",
                    "same_currency",
                    "distinct_canonical_accounts",
                    "compatible_account_types",
                    "explicit_calendar_day_window",
                    "heuristic_review_only",
                ),
            )
        )
    reasons = []
    if not candidates:
        reasons.append("no_visible_counterpart")
    if len(candidates) > 1 or truncated:
        reasons.append("ambiguous_counterparts")
    if truncated:
        reasons.append("candidate_window_truncated")
    if candidates:
        reasons.append("review_required")
    return CandidateSet(
        tuple(candidates), len(candidates) > 1 or truncated, truncated, tuple(reasons)
    )


@dataclass(frozen=True, slots=True)
class CurrentLink:
    kind: Kind
    source_id: UUID
    target_id: UUID | None
    matched: Money
    state: Literal["candidate", "confirmed", "rejected", "invalidated", "needs_review"]
    evidence_revision: str
    current_evidence_revision: str
    source_revision: int
    target_revision: int | None = None
    revision: int = 1

    def __post_init__(self) -> None:
        if (
            type(self.kind) is not str
            or self.kind not in KINDS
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
            raise FinancialValidation("Invalid current relationship carrier")
        _revision(self.source_revision)
        if self.target_revision is not None:
            _revision(self.target_revision)


@dataclass(frozen=True, slots=True)
class TransferEffect:
    posting_id: UUID
    cash_movement: Money | None
    treatment: Treatment
    reasons: tuple[str, ...]
    economic_excluded: bool
    counterparty_selected: bool
    rule_version: str = RULE


def transfer_effect(
    posting: Posting,
    link: CurrentLink | None,
    source: Posting | None = None,
    target: Posting | None = None,
    *,
    selected_ids: frozenset[UUID],
) -> TransferEffect:
    """Qualify one selected posting without totals or an invented counterpart.

    ``not_transfer`` means unaffected by this policy, not proven income/expense.
    Cash is the exact signed posted movement for checking/savings. ``None`` plus
    its reason distinguishes known non-cash accounts from unknown semantics.
    Current rights and complete snapshots must come from the actual DB service;
    matching digests alone never supply authority.
    """
    if (
        not isinstance(posting, Posting)
        or (link is not None and not isinstance(link, CurrentLink))
        or (source is not None and not isinstance(source, Posting))
        or (target is not None and not isinstance(target, Posting))
        or type(selected_ids) is not frozenset
        or not 1 <= len(selected_ids) <= 25
        or any(type(value) is not UUID for value in selected_ids)
        or posting.id not in selected_ids
    ):
        raise FinancialValidation("Invalid selected transfer effect input")
    reasons: list[str] = []
    cash = posting.amount if posting.account_type in CASH and posting.status == "posted" else None
    if posting.status != "posted":
        reasons.append("posting_not_posted")
    elif posting.account_type in {"credit_card", "loan"}:
        reasons.append("non_cash_account")
    elif posting.account_type == "other":
        reasons.append("cash_semantics_unknown")

    def result(treatment: Treatment, reason: str, other_selected: bool = False) -> TransferEffect:
        return TransferEffect(
            posting.id,
            cash,
            treatment,
            tuple(reasons + [reason]),
            treatment == "excluded",
            other_selected,
        )

    if posting.status != "posted":
        return result("unresolved", "current_posted_relationship_required")

    def local_only() -> TransferEffect:
        if posting.classification_confirmed and posting.economic_type in {
            "transfer",
            "credit_card_repayment",
        }:
            compatible = (
                posting.account_type in CASH and posting.amount.amount_minor != 0
                if posting.economic_type == "transfer"
                else (posting.account_type in CASH and posting.amount.amount_minor < 0)
                or (posting.account_type == "credit_card" and posting.amount.amount_minor > 0)
            )
            if compatible:
                return result("excluded", "confirmed_one_sided_classification")
            return result("unresolved", "unsupported_account_settlement_semantics")
        if posting.economic_type in {"transfer", "credit_card_repayment", "owner_related"}:
            return result("unresolved", "no_current_relationship")
        return result("not_transfer", "unaffected_by_transfer_policy")

    def unusable_link(reason: str) -> TransferEffect:
        # An unsuccessful suggestion or stale relationship is not a new
        # confirmed decision and cannot erase the posting's current manual one.
        local = local_only()
        if posting.classification_confirmed and posting.economic_type not in {
            "unknown",
            "owner_related",
        }:
            return local
        return result("unresolved", reason)

    if link is None:
        return local_only()
    if posting.id not in {link.source_id, link.target_id}:
        return unusable_link("relationship_does_not_reference_posting")
    if link.target_id is not None and not {link.source_id, link.target_id} <= selected_ids:
        # Do not inspect or infer any amount, account or decision on an
        # unselected leg. The same local evidence remains usable without it.
        return unusable_link("selected_relationship_evidence_required")
    if link.state != "confirmed":
        return unusable_link("relationship_not_confirmed")
    if link.evidence_revision != link.current_evidence_revision:
        return unusable_link("relationship_evidence_changed")
    source = source or (posting if posting.id == link.source_id else None)
    target = target or (posting if posting.id == link.target_id else None)
    if source is None or source.id != link.source_id:
        return unusable_link("current_source_snapshot_required")
    if posting.id == source.id and posting != source:
        return result("unresolved", "posting_snapshot_changed")
    if source.status != "posted" or source.source_revision != link.source_revision:
        return unusable_link("relationship_source_changed")
    if (
        source.amount.currency != link.matched.currency
        or source.amount.currency_exponent != link.matched.currency_exponent
        or abs(source.amount.amount_minor) != link.matched.amount_minor
    ):
        return unusable_link("matched_amount_or_currency_changed")
    expected = "transfer" if link.kind == "internal_transfer" else "credit_card_repayment"
    allowed = {"unknown", "transfer"} | (
        {"credit_card_repayment"} if link.kind == "credit_card_payment" else set()
    )
    if source.classification_confirmed and source.economic_type not in allowed:
        return result("unresolved", "protected_classification_conflict")
    if link.target_id is None:
        if target is not None:
            return result("unresolved", "unexpected_counterparty_snapshot")
        if not source.classification_confirmed or source.economic_type != expected:
            return result("unresolved", "confirmed_one_sided_type_required")
        compatible = (
            source.account_type in CASH
            if link.kind == "internal_transfer"
            else (source.account_type in CASH and source.amount.amount_minor < 0)
            or (source.account_type == "credit_card" and source.amount.amount_minor > 0)
        )
        if not compatible:
            return result("unresolved", "unsupported_account_settlement_semantics")
        return result("excluded", "confirmed_one_sided_settlement")
    if target is None or target.id != link.target_id:
        return unusable_link("current_counterparty_snapshot_required")
    if posting.id == target.id and posting != target:
        return result("unresolved", "posting_snapshot_changed")
    if target.source_revision != link.target_revision or target.status != "posted":
        return unusable_link("relationship_target_changed")
    negative, positive = (source, target) if source.amount.amount_minor < 0 else (target, source)
    if _pair_kind(negative, positive) != link.kind:
        return result("unresolved", "unsupported_account_settlement_semantics")
    if target.classification_confirmed and target.economic_type not in allowed:
        return result("unresolved", "protected_classification_conflict")
    return result("excluded", "confirmed_paired_settlement", True)
