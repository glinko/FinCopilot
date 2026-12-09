"""Independent signed contribution oracles, without provider or authority claims."""

from dataclasses import asdict, replace
from datetime import date
from uuid import UUID

import pytest
from fincopilot_financial_domain.economic_contributions import (
    EconomicLink,
    EconomicRecord,
    RelationshipEvidence,
    evaluate,
)
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.taxonomy import CategoryProjection
from fincopilot_financial_domain.transfer_matching import Posting

DAY = date(2026, 11, 25)


def record(identity, minor, *, economic_type="unknown", confirmed=False, **changes):
    posting = Posting(
        UUID(int=identity),
        UUID(int=100 + identity),
        UUID(int=1000),
        Money(minor, "USD", 2),
        DAY,
        "checking",
        economic_type=economic_type,
        classification_confirmed=confirmed,
    )
    projection = CategoryProjection("unknown", "uncategorized", "Uncategorized", 1, "unknown", 1)
    return EconomicRecord(
        **{
            "posting": posting,
            "category": projection,
            "merchant": "Synthetic contribution merchant",
            "attribution": None,
            "classification_revision": 1 if confirmed else 0,
            **changes,
        }
    )


def relationship(source, target=None, *, kind="refund", matched=None, **changes):
    value = EconomicLink(
        kind=kind,
        state="confirmed",
        source_id=source.posting.id,
        target_id=target.posting.id if target else None,
        matched=Money(matched or abs(source.posting.amount.amount_minor), "USD", 2),
        evidence_revision="a" * 64,
        current_evidence_revision="a" * 64,
        source_revision=source.posting.source_revision,
        target_revision=target.posting.source_revision if target else None,
    )
    return RelationshipEvidence(
        replace(value, **changes), source.posting, target.posting if target else None
    )


def contribution(value, *proofs, selected=None):
    return evaluate(value, tuple(proofs), selected_ids=selected or frozenset({value.posting.id}))


def amounts(result):
    return {
        kind: sum(part.amount.amount_minor for part in result.parts if part.kind == kind)
        for kind in {part.kind for part in result.parts}
    }


@pytest.mark.parametrize("minor", [500000, -10000])
def test_confirmed_financing_never_becomes_earned_income_or_spending(minor):
    value = record(1, minor, economic_type="financing", confirmed=True)
    result = contribution(value)
    assert amounts(result) == {"financing": minor}
    assert result.cash_movement == Money(minor, "USD", 2)
    assert sum(part.amount.amount_minor for part in result.parts) == minor


def test_separately_confirmed_interest_is_an_expense_without_splitting_principal():
    principal = record(1, -10000, economic_type="financing", confirmed=True)
    interest = record(2, -1250, economic_type="expense", confirmed=True)
    assert amounts(contribution(principal)) == {"financing": -10000}
    assert amounts(contribution(interest)) == {"expense": -1250}
    assert principal.posting.amount == Money(-10000, "USD", 2)


def test_current_confirmed_refund_in_december_does_not_rewrite_november_purchase():
    purchase = record(1, -10000, economic_type="expense", confirmed=True)
    refund = record(2, 3000)
    refund = replace(refund, posting=replace(refund.posting, date=date(2026, 12, 2)))
    proof = relationship(purchase, refund, matched=3000)
    before = (asdict(purchase), asdict(refund))
    original = contribution(purchase, proof)
    later = contribution(refund, proof)  # Original is reference-only, outside selected IDs.
    assert amounts(original) == {"expense": -10000}
    assert amounts(later) == {"refund": 3000}
    assert later.record.posting.date == date(2026, 12, 2)
    assert original.record.posting.date == DAY
    assert (asdict(purchase), asdict(refund)) == before


def test_partial_refund_preserves_unresolved_remainder_and_never_counts_full_receipt_twice():
    purchase, refund = record(1, -10000), record(2, 3500)
    proof = relationship(purchase, refund, matched=3000)
    result = contribution(refund, proof)
    assert amounts(result) == {"refund": 3000, "unresolved": 500}
    assert sum(part.amount.amount_minor for part in result.parts) == 3500
    assert result.cash_movement == Money(3500, "USD", 2)
    original = contribution(purchase, proof)
    assert amounts(original) == {"expense": -3000, "unresolved": -7000}
    assert original.record.posting.date == DAY


def test_multiple_current_refund_links_preserve_the_original_purchase_capacity():
    purchase, first, second = record(1, -10000), record(2, 3000), record(3, 2000)
    proofs = (
        relationship(purchase, first, matched=3000),
        relationship(purchase, second, matched=2000),
    )
    result = contribution(purchase, *proofs)
    assert amounts(result) == {"expense": -5000, "unresolved": -5000}
    assert sum(part.amount.amount_minor for part in result.parts) == -10000
    assert amounts(contribution(first, proofs[0])) == {"refund": 3000}
    assert amounts(contribution(second, proofs[1])) == {"refund": 2000}


def test_overconsumed_relationship_input_fails_instead_of_clipping_or_losing_money():
    purchase, first, second = record(1, -10000), record(2, 6000), record(3, 6000)
    proofs = (
        relationship(purchase, first, matched=6000),
        relationship(purchase, second, matched=6000),
    )
    with pytest.raises(FinancialValidation):
        contribution(purchase, *proofs)


def test_manual_whole_refund_is_recognized_once_when_a_partial_link_also_exists():
    purchase = record(1, -10000)
    refund = record(2, 3500, economic_type="refund", confirmed=True)
    result = contribution(refund, relationship(purchase, refund, matched=3000))
    assert amounts(result) == {"refund": 3500}
    assert sum(part.amount.amount_minor for part in result.parts) == 3500


@pytest.mark.parametrize("state", ["candidate", "needs_review", "rejected", "invalidated"])
def test_unconfirmed_relationships_cannot_erase_current_manual_interpretation(state):
    purchase = record(1, -10000, economic_type="expense", confirmed=True)
    refund = record(2, 3000)
    proof = relationship(purchase, refund, matched=3000, state=state)
    assert amounts(contribution(purchase, proof)) == {"expense": -10000}
    assert amounts(contribution(refund, proof)) == {"unresolved": 3000}


@pytest.mark.parametrize(
    "change",
    [
        {"current_evidence_revision": "b" * 64},
        {"source_revision": 2},
        {"target_revision": 2},
    ],
)
def test_stale_refund_evidence_does_not_supply_a_new_refund_or_override_a_manual_fact(change):
    purchase = record(1, -10000, economic_type="expense", confirmed=True)
    refund = record(2, 3000)
    proof = relationship(purchase, refund, matched=3000, **change)
    assert amounts(contribution(purchase, proof)) == {"expense": -10000}
    assert amounts(contribution(refund, proof)) == {"unresolved": 3000}


def test_current_manual_income_and_current_refund_proof_conflict_is_visible_unresolved():
    purchase = record(1, -10000)
    receipt = record(2, 3000, economic_type="income", confirmed=True)
    result = contribution(receipt, relationship(purchase, receipt, matched=3000))
    assert amounts(result) == {"unresolved": 3000}
    assert result.reasons or any(part.reasons for part in result.parts)


@pytest.mark.parametrize("kind", ["unknown", "owner_related"])
@pytest.mark.parametrize("minor", [-800, 400])
def test_unknown_and_unsupported_owner_related_activity_retains_its_signed_amount(kind, minor):
    value = record(1, minor, economic_type=kind, confirmed=kind == "owner_related")
    result = contribution(value)
    assert amounts(result) == {"unresolved": minor}
    assert result.cash_movement == Money(minor, "USD", 2)


def test_category_alone_is_not_economic_type_or_financing_proof():
    category = CategoryProjection(
        "confirmed", "expenses.equipment", "Equipment", 1, "user_confirmed", 1, True, False
    )
    value = record(1, -10000, category=category)
    assert amounts(contribution(value)) == {"unresolved": -10000}


@pytest.mark.parametrize("status", ["pending", "removed"])
def test_pending_and_removed_are_separate_parts_not_posted_spending(status):
    value = record(1, -500, economic_type="expense", confirmed=True)
    value = replace(value, posting=replace(value.posting, status=status))
    result = contribution(value)
    assert amounts(result) == {status: -500}
    assert result.cash_movement is None


@pytest.mark.parametrize("minor", [-9223372036854775808, 9007199254740993])
def test_signed_source_extremes_are_exact_and_do_not_become_float_or_clamped_zero(minor):
    value = record(1, minor)
    result = contribution(value)
    assert amounts(result) == {"unresolved": minor}
    assert result.record.posting.amount.to_json()["amount_minor"] == str(minor)
    assert sum(part.amount.amount_minor for part in result.parts) == minor


def test_financing_relationship_matches_only_its_supported_signed_slice():
    receipt, repayment = record(1, 10000), record(2, -10000)
    result = contribution(
        receipt,
        relationship(receipt, repayment, kind="financing", matched=7500),
        selected=frozenset({receipt.posting.id, repayment.posting.id}),
    )
    assert amounts(result) == {"financing": 7500, "unresolved": 2500}
    assert sum(part.amount.amount_minor for part in result.parts) == 10000


def test_unsupported_unknown_single_sided_financing_does_not_fabricate_a_valid_confirmation():
    receipt = record(1, 10000)
    result = contribution(receipt, relationship(receipt, kind="financing", matched=7500))
    assert amounts(result) == {"unresolved": 10000}


def test_reimbursement_candidate_never_becomes_supported_income_or_negative_spending():
    receipt = record(1, 3000)
    proof = relationship(receipt, kind="reimbursement_candidate", matched=3000)
    assert amounts(contribution(receipt, proof)) == {"unresolved": 3000}


def test_contribution_requires_the_record_in_the_actual_bounded_selection():
    value = record(1, -10000)
    for ids in (
        frozenset(),
        frozenset({UUID(int=2)}),
        frozenset(UUID(int=i) for i in range(1, 102)),
    ):
        with pytest.raises(FinancialValidation):
            evaluate(value, selected_ids=ids)
