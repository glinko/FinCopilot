"""Local purpose review and uncertain transfer candidates, without bank mutations."""

from dataclasses import dataclass
from datetime import date
from typing import Any

from fincopilot_financial_domain.errors import FinancialValidation

RULE = "attribution-v1"


@dataclass(frozen=True, slots=True)
class Attribution:
    purpose: str
    confirmed: bool
    needs_review: bool
    review_state: str
    reasons: tuple[str, ...]
    source_revision: int
    review_revision: int
    input_token: str
    rule_version: str = RULE


def assess(row: dict[str, Any], category: str = "uncategorized") -> Attribution:
    """A category/usage mismatch is a hint, never a purpose or tax determination."""
    legacy, decision, latest = row.get("legacy"), row.get("decision"), row.get("review")
    purpose, confirmed, stale = "unknown", False, False
    reasons = []
    if decision:
        if decision["legacy_digest"] != row["legacy_digest"]:
            reasons.append("manual_conflict")
            stale = True
        else:
            purpose, confirmed = decision["purpose"], True
            stale = (
                decision["source_revision"] != row["source_revision"]
                or decision["allocation_revision"] != row["allocation_revision"]
            )
    elif legacy and legacy["provenance"] in {"user_confirmed", "accountant_reviewed"}:
        purpose, confirmed = legacy["purpose"], True
        stale = legacy["source_revision"] != row["source_revision"]
    if row.get("allocation_state") == "needs_review":
        stale = True
        reasons.append("allocation_needs_review")
    if stale:
        reasons.append("inputs_changed")
    usage = row["usage"]
    if usage == "personal" and purpose in {"business", "mixed"}:
        reasons.append("business_on_personal")
    if usage == "business" and purpose in {"personal", "mixed"}:
        reasons.append("personal_on_business")
    missing_allocation = (
        purpose in {"business", "mixed"} and row.get("allocation_state") != "finalized"
    )
    if missing_allocation:
        reasons.append("allocation_required")
    if purpose == "unknown":
        if usage == "personal" and category in {
            "expenses.software",
            "expenses.equipment",
            "expenses.professional_services",
            "expenses.office",
            "expenses.marketing",
        }:
            reasons.append("possible_business_use")
        if usage == "business" and category in {
            "expenses.food.groceries",
            "expenses.entertainment",
        }:
            reasons.append("possible_personal_use")
    current_review = bool(
        latest
        and latest["source_revision"] == row["source_revision"]
        and latest["allocation_revision"] == row["allocation_revision"]
        and latest["legacy_digest"] == row["legacy_digest"]
    )
    state = (
        "needs_review" if stale else latest["state"] if current_review and latest else "candidate"
    )
    needs_review = (
        stale
        or missing_allocation
        or (not current_review and (purpose == "unknown" or bool(reasons)))
    )
    return Attribution(
        purpose,
        confirmed and not stale and purpose != "unknown",
        needs_review,
        state,
        tuple(reasons),
        row["source_revision"],
        row["review_revision"],
        row["input_token"],
    )


@dataclass(frozen=True, slots=True)
class TransferCandidate:
    key: str
    left: str
    right: str | None
    state: str
    eligible: bool
    reasons: tuple[str, ...]
    left_token: str
    right_token: str | None
    revision: int = 0
    rule_version: str = RULE


def transfer_eligible(left: dict[str, Any], right: dict[str, Any] | None) -> bool:
    if left["status"] == "removed" or int(left["amount_minor"]) == 0:
        return False
    if right is None:
        view = assess(left)
        legacy = left.get("legacy")
        return (view.confirmed and view.purpose == "transfer") or bool(
            legacy
            and legacy["provenance"] in {"user_confirmed", "accountant_reviewed"}
            and legacy["source_revision"] == left["source_revision"]
            and legacy["economic_type"] in {"transfer", "credit_card_repayment", "owner_related"}
        )
    return (
        right["status"] != "removed"
        and left["account_id"] != right["account_id"]
        and left["currency"] == right["currency"]
        and left["currency_exponent"] == right["currency_exponent"]
        and int(left["amount_minor"]) == -int(right["amount_minor"])
        and abs((date.fromisoformat(left["date"]) - date.fromisoformat(right["date"])).days) <= 3
    )


def transfer_candidates(
    rows: list[dict[str, Any]],
    reviews: list[dict[str, Any]],
) -> tuple[TransferCandidate, ...]:
    if len(rows) > 100 or len(reviews) > 5050 or len({r["id"] for r in rows}) != len(rows):
        raise FinancialValidation("Invalid transfer candidate window")
    by_id = {r["id"]: r for r in rows}
    pairs: dict[tuple[str, str | None], bool] = {}
    ordered = sorted(rows, key=lambda r: r["id"])
    for index, left in enumerate(ordered):
        for right in ordered[index + 1 :]:
            if transfer_eligible(left, right):
                pairs[left["id"], right["id"]] = True
    paired = {identity for pair in pairs for identity in pair}
    for row in ordered:
        if row["id"] not in paired and transfer_eligible(row, None):
            pairs[row["id"], None] = True
    latest = {(r["left_id"], r["right_id"]): r for r in reviews}
    for pair in latest:
        if pair[0] in by_id and (pair[1] is None or pair[1] in by_id):
            pairs.setdefault(pair, transfer_eligible(by_id[pair[0]], by_id.get(pair[1] or "")))
    result = []
    for (a, b), eligible in sorted(pairs.items(), key=lambda p: (p[0][0], p[0][1] or "")):
        left, partner = by_id[a], by_id.get(b or "")
        old = latest.get((a, b))
        unchanged = (
            old
            and old["left_token"] == left["input_token"]
            and old["right_token"] == (partner["input_token"] if partner else None)
        )
        state = old["state"] if unchanged and old else "needs_review" if old else "candidate"
        reason = (
            "inputs_changed"
            if old and not unchanged
            else "evidence_no_longer_matches"
            if not eligible
            else "opposite_equal_amount"
            if b
            else "counterparty_not_observed"
        )
        result.append(
            TransferCandidate(
                a + ":" + (b or ""),
                a,
                b,
                state,
                eligible,
                (reason,),
                left["input_token"],
                partner["input_token"] if partner else None,
                old["revision"] if old else 0,
            )
        )
    return tuple(result)
