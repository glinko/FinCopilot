"""Independent transfer/settlement oracles; matching never proves bank identity."""

from dataclasses import asdict, replace
from datetime import date, timedelta
from uuid import UUID

import pytest
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.transfer_matching import (
    CurrentLink,
    MatchPolicy,
    Posting,
    detect,
    transfer_effect,
)

DAY = date(2026, 11, 27)  # Friday: a Monday is three calendar days later.
POLICY = MatchPolicy("independent-synthetic-calendar-v1", 3)


def posting(identity, minor, *, account_type="checking", **changes):
    values = {
        "id": UUID(int=identity),
        "account_id": UUID(int=100 + identity),
        "workspace_id": UUID(int=1000),
        "amount": Money(minor, "USD", 2),
        "date": DAY,
        "account_type": account_type,
        **changes,
    }
    return Posting(**values)


def link(source, target=None, *, kind="internal_transfer", **changes):
    return CurrentLink(
        kind=kind,
        source_id=source.id,
        target_id=target.id if target else None,
        matched=Money(abs(source.amount.amount_minor), "USD", 2),
        state="confirmed",
        evidence_revision="a" * 64,
        current_evidence_revision="a" * 64,
        source_revision=source.source_revision,
        target_revision=target.source_revision if target else None,
        revision=1,
        **changes,
    )


def effect(value, relationship, source=None, target=None, *, selected=None):
    if selected is None:
        selected = frozenset({p.id for p in (value, source, target) if p is not None})
    return transfer_effect(
        value,
        relationship,
        source,
        target,
        selected_ids=selected,
    )


def test_opposite_cash_candidates_are_canonical_review_only_and_preserve_source_facts():
    debit, credit = posting(1, -20000), posting(2, 20000)
    before = (asdict(debit), asdict(credit))
    found = detect(debit, (credit,), POLICY)
    assert len(found.candidates) == 1
    pair = found.candidates[0]
    assert (pair.kind, pair.source_id, pair.target_id) == (
        "internal_transfer",
        debit.id,
        credit.id,
    )
    assert pair.auto_confirm_eligible is False
    assert found.ambiguous is False and found.truncated is False
    assert (asdict(debit), asdict(credit)) == before


def test_reverse_anchor_keeps_the_same_negative_to_positive_relationship_identity():
    debit, credit = posting(1, -20000), posting(2, 20000)
    forward = detect(debit, (credit,), POLICY).candidates
    reverse = detect(credit, (debit,), POLICY).candidates
    assert [(p.kind, p.source_id, p.target_id) for p in reverse] == [
        (p.kind, p.source_id, p.target_id) for p in forward
    ]


def test_equal_amount_ambiguity_is_retained_without_an_automatic_winner():
    debit = posting(1, -20000)
    first, second = posting(2, 20000), posting(3, 20000)
    found = detect(debit, (second, first), POLICY)
    assert [p.target_id for p in found.candidates] == [first.id, second.id]
    assert found.ambiguous is True
    assert all(p.auto_confirm_eligible is False for p in found.candidates)
    limited = detect(debit, (first,), POLICY, truncated=True)
    assert limited.truncated is True and len(limited.candidates) == 1
    assert limited.candidates[0].auto_confirm_eligible is False


@pytest.mark.parametrize(
    "other",
    [
        pytest.param(posting(2, -20000), id="same-direction-purchases"),
        pytest.param(posting(2, 19999), id="fee-or-partial-not-forced-to-pair"),
        pytest.param(posting(2, 20000, amount=Money(20000, "EUR", 2)), id="no-implicit-fx"),
        pytest.param(posting(2, 20000, account_id=UUID(int=101)), id="same-account"),
        pytest.param(posting(2, 20000, account_type="loan"), id="loan-is-not-cash-transfer"),
        pytest.param(posting(2, 20000, status="pending"), id="pending"),
        pytest.param(posting(2, 20000, status="removed"), id="removed"),
    ],
)
def test_incompatible_or_uncertain_other_records_are_not_matches(other):
    assert detect(posting(1, -20000), (other,), POLICY).candidates == ()


def test_card_repayment_candidate_requires_cash_debit_and_card_credit():
    paying, card_receipt = posting(1, -12500), posting(2, 12500, account_type="credit_card")
    pair = detect(paying, (card_receipt,), POLICY).candidates
    assert len(pair) == 1 and pair[0].kind == "credit_card_payment"
    assert pair[0].auto_confirm_eligible is False
    cash_credit = posting(3, 12500)
    card_purchase = posting(4, -12500, account_type="credit_card")
    assert detect(card_purchase, (cash_credit,), POLICY).candidates == ()


def test_explicit_date_window_counts_calendar_days_without_a_weekend_default():
    debit = posting(1, -20000)
    monday = posting(2, 20000, date=DAY + timedelta(days=3))
    assert len(detect(debit, (monday,), MatchPolicy("test-three-calendar", 3)).candidates) == 1
    assert detect(debit, (monday,), MatchPolicy("test-one-calendar", 1)).candidates == ()
    outside = replace(monday, date=DAY + timedelta(days=4))
    assert detect(debit, (outside,), POLICY).candidates == ()
    assert len(detect(debit, (posting(2, 20000),), MatchPolicy("test-same-day", 0)).candidates) == 1


@pytest.mark.parametrize("days", [True, -1, 32, 1.0, "3"])
def test_matching_window_is_explicit_typed_and_bounded(days):
    with pytest.raises(FinancialValidation):
        MatchPolicy("test-window-bound", days)


def test_bounded_candidate_input_cannot_become_a_quadratic_history_scan():
    debit = posting(1, -20000)
    with pytest.raises(FinancialValidation):
        detect(debit, tuple(posting(i, 20000) for i in range(2, 28)), POLICY)


def test_large_exact_amount_matches_and_signed_minimum_does_not_extend_positive_money():
    exact = 9007199254740993
    pair = detect(posting(1, -exact), (posting(2, exact),), POLICY).candidates
    assert len(pair) == 1 and pair[0].auto_confirm_eligible is False
    maximum = 9223372036854775807
    assert len(detect(posting(1, -maximum), (posting(2, maximum),), POLICY).candidates) == 1
    assert detect(posting(1, -9223372036854775808), (posting(2, maximum),), POLICY).candidates == ()


def test_confirmed_card_settlement_keeps_one_purchase_and_actual_cash_payment():
    purchase = posting(
        1,
        -12500,
        account_type="credit_card",
        economic_type="expense",
        classification_confirmed=True,
    )
    paying = posting(2, -12500)
    receipt = posting(3, 12500, account_type="credit_card")
    relationship = link(paying, receipt, kind="credit_card_payment")
    selected = frozenset({purchase.id, paying.id, receipt.id})
    purchase_effect = effect(purchase, None, selected=selected)
    paying_effect = effect(paying, relationship, paying, receipt, selected=selected)
    receipt_effect = effect(receipt, relationship, paying, receipt, selected=selected)
    assert purchase_effect.economic_excluded is False
    assert paying_effect.economic_excluded is True and receipt_effect.economic_excluded is True
    assert paying_effect.cash_movement == Money(-12500, "USD", 2)
    assert purchase_effect.cash_movement is None and receipt_effect.cash_movement is None
    # Independent literal fixture oracle, not a future spending calculator.
    eligible = [(purchase, purchase_effect), (paying, paying_effect), (receipt, receipt_effect)]
    assert (
        sum(
            -row.amount.amount_minor
            for row, result in eligible
            if row.amount.amount_minor < 0 and not result.economic_excluded
        )
        == 12500
    )
    assert (
        sum(
            result.cash_movement.amount_minor
            for _, result in eligible
            if result.cash_movement is not None
        )
        == -12500
    )


def test_confirmed_cross_context_transfer_retains_each_selected_cash_leg():
    personal = posting(1, -20000)
    business = posting(2, 20000, workspace_id=UUID(int=2000), account_type="savings")
    relationship = link(personal, business)
    selected = frozenset({personal.id, business.id})
    left = effect(personal, relationship, personal, business, selected=selected)
    right = effect(business, relationship, personal, business, selected=selected)
    assert left.economic_excluded is True and right.economic_excluded is True
    assert left.cash_movement == Money(-20000, "USD", 2)
    assert right.cash_movement == Money(20000, "USD", 2)
    assert left.cash_movement.amount_minor + right.cash_movement.amount_minor == 0
    only_personal = effect(
        personal, relationship, personal, business, selected=frozenset({personal.id})
    )
    assert only_personal.cash_movement == Money(-20000, "USD", 2)
    assert only_personal.counterparty_selected is False
    assert only_personal.economic_excluded is False


@pytest.mark.parametrize("state", ["candidate", "needs_review", "rejected", "invalidated"])
def test_nonconfirmed_relationships_never_suppress_a_cash_posting(state):
    debit, credit = posting(1, -20000), posting(2, 20000)
    relationship = replace(link(debit, credit), state=state)
    result = effect(debit, relationship, debit, credit)
    assert result.economic_excluded is False
    assert result.cash_movement == Money(-20000, "USD", 2)


@pytest.mark.parametrize("state", ["candidate", "needs_review", "rejected", "invalidated"])
@pytest.mark.parametrize("economic_type", ["expense", "credit_card_repayment"])
def test_unconfirmed_link_never_downgrades_a_current_protected_manual_decision(
    state, economic_type
):
    paying = posting(1, -12500, economic_type=economic_type, classification_confirmed=True)
    receipt = posting(2, 12500, account_type="credit_card")
    heuristic = replace(link(paying, receipt, kind="credit_card_payment"), state=state)
    result = effect(paying, heuristic, paying, receipt)
    assert result.treatment == (
        "excluded" if economic_type == "credit_card_repayment" else "not_transfer"
    )
    assert result.economic_excluded is (economic_type == "credit_card_repayment")
    assert result.cash_movement == Money(-12500, "USD", 2)


@pytest.mark.parametrize("economic_type", ["expense", "credit_card_repayment"])
@pytest.mark.parametrize(
    "change", [{"current_evidence_revision": "b" * 64}, {"source_revision": 2}]
)
def test_stale_relationship_evidence_does_not_undo_independent_current_manual_confirmation(
    economic_type, change
):
    paying = posting(1, -12500, economic_type=economic_type, classification_confirmed=True)
    receipt = posting(2, 12500, account_type="credit_card")
    stale = replace(link(paying, receipt, kind="credit_card_payment"), **change)
    result = effect(paying, stale, paying, receipt)
    assert result.treatment == (
        "excluded" if economic_type == "credit_card_repayment" else "not_transfer"
    )
    assert result.economic_excluded is (economic_type == "credit_card_repayment")
    assert result.cash_movement == Money(-12500, "USD", 2)


@pytest.mark.parametrize(
    "change",
    [
        pytest.param({"current_evidence_revision": "b" * 64}, id="changed-evidence"),
        pytest.param({"source_revision": 2}, id="stale-source-revision"),
        pytest.param({"target_revision": 2}, id="stale-target-revision"),
        pytest.param({"matched": Money(19999, "USD", 2)}, id="partial-transfer"),
        pytest.param({"matched": Money(20000, "EUR", 2)}, id="mismatched-currency"),
    ],
)
def test_stale_or_incompatible_confirmed_proof_never_excludes_economic_activity(change):
    debit, credit = posting(1, -20000), posting(2, 20000)
    result = effect(debit, replace(link(debit, credit), **change), debit, credit)
    assert result.economic_excluded is False and result.treatment == "unresolved"
    assert result.cash_movement == Money(-20000, "USD", 2)


def test_confirmed_expense_classification_is_not_overwritten_by_a_transfer_link():
    debit = posting(1, -20000, economic_type="expense", classification_confirmed=True)
    credit = posting(2, 20000)
    result = effect(debit, link(debit, credit), debit, credit)
    assert result.treatment == "unresolved" and result.economic_excluded is False
    assert debit.economic_type == "expense" and debit.classification_confirmed is True


def test_unknown_account_semantics_do_not_fabricate_zero_cash():
    unknown = posting(1, -20000, account_type="other")
    result = effect(unknown, None)
    assert result.cash_movement is None and result.economic_excluded is False


def test_missing_counterpart_does_not_fabricate_an_opposite_record_or_cash_leg():
    debit = posting(1, -20000, economic_type="transfer", classification_confirmed=False)
    result = effect(debit, None)
    assert result.treatment == "unresolved" and result.economic_excluded is False
    assert result.cash_movement == Money(-20000, "USD", 2)
    assert result.counterparty_selected is False


def test_current_manual_one_sided_transfer_keeps_its_literal_cash_leg_only():
    debit = posting(1, -20000, economic_type="transfer", classification_confirmed=True)
    result = effect(debit, None)
    assert result.treatment == "excluded" and result.economic_excluded is True
    assert result.cash_movement == Money(-20000, "USD", 2)
    assert result.counterparty_selected is False


def test_valid_legacy_positive_first_relationship_is_not_an_unrecognized_second_pair():
    debit, credit = posting(1, -20000), posting(2, 20000)
    legacy = link(credit, debit)
    left = effect(debit, legacy, credit, debit)
    right = effect(credit, legacy, credit, debit)
    assert left.economic_excluded is True and right.economic_excluded is True
    assert left.cash_movement == Money(-20000, "USD", 2)
    assert right.cash_movement == Money(20000, "USD", 2)


def test_current_manual_one_sided_card_settlement_needs_no_duplicate_confirmation():
    paying = posting(
        1, -12500, economic_type="credit_card_repayment", classification_confirmed=True
    )
    result = effect(paying, None)
    assert result.treatment == "excluded" and result.economic_excluded is True
    assert result.cash_movement == Money(-12500, "USD", 2)
    assert result.counterparty_selected is False
    assert result.posting_id == paying.id


def test_one_sided_unconfirmed_or_wrong_direction_type_is_not_a_settlement_proof():
    unconfirmed = posting(1, -12500, economic_type="credit_card_repayment")
    wrong_direction = posting(
        2, 12500, economic_type="credit_card_repayment", classification_confirmed=True
    )
    for value in (unconfirmed, wrong_direction):
        result = effect(value, None)
        assert result.economic_excluded is False and result.treatment == "unresolved"
        assert result.counterparty_selected is False
        assert result.cash_movement == value.amount


def test_persisted_relationship_does_not_override_unsupported_account_semantics():
    debit, loan = posting(1, -20000), posting(2, 20000, account_type="loan")
    result = effect(debit, link(debit, loan), debit, loan)
    assert result.economic_excluded is False and result.treatment == "unresolved"
    assert result.cash_movement == Money(-20000, "USD", 2)


def test_transfer_effect_requires_the_actual_posting_in_a_bounded_selection():
    value = posting(1, -20000)
    for selected in (
        frozenset(),
        frozenset({UUID(int=2)}),
        frozenset(UUID(int=i) for i in range(1, 27)),
    ):
        with pytest.raises(FinancialValidation):
            transfer_effect(value, None, selected_ids=selected)
