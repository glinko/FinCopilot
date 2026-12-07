"""Deterministic uncertainty, dimensions and bounded transfer hints."""

from copy import deepcopy

import pytest
from fincopilot_financial_domain.attribution import assess, transfer_candidates
from fincopilot_financial_domain.errors import FinancialValidation


def row(identity="a", amount="-120000", **values):
    return {
        "id": identity,
        "account_id": identity,
        "source_revision": 1,
        "allocation_revision": 0,
        "allocation_state": "unresolved",
        "review_revision": 0,
        "legacy_digest": "manual-v1",
        "legacy": None,
        "decision": None,
        "review": None,
        "usage": "personal",
        "input_token": identity,
        "status": "posted",
        "amount_minor": amount,
        "currency": "USD",
        "currency_exponent": 2,
        "date": "2026-12-01",
        **values,
    }


def decision(purpose="business", **values):
    return {
        "purpose": purpose,
        "source_revision": 1,
        "allocation_revision": 0,
        "legacy_digest": "manual-v1",
        "state": "confirmed",
        **values,
    }


def test_category_hint_is_never_confirmed_purpose_or_tax_fact():
    source = row()
    before = deepcopy(source)
    result = assess(source, "expenses.equipment")
    assert result.purpose == "unknown" and not result.confirmed and result.needs_review
    assert result.reasons == ("possible_business_use",) and source == before
    assert not hasattr(result, "tax_review_status")


def test_owner_confirmation_acknowledges_discrepancy_without_changing_usage():
    source = row(
        decision=decision(), review=decision(), review_revision=1, allocation_state="finalized"
    )
    result = assess(source, "expenses.food.groceries")
    assert result.purpose == "business" and result.confirmed and not result.needs_review
    assert result.reasons == ("business_on_personal",) and source["usage"] == "personal"


@pytest.mark.parametrize("change", ["source", "allocation", "manual", "allocation_state"])
def test_changed_inputs_require_review_and_never_reconfirm_old_dimensions(change):
    source = row(decision=decision(), review=decision(), review_revision=1)
    if change == "source":
        source["source_revision"] = 2
    elif change == "allocation":
        source["allocation_revision"] = 1
    elif change == "manual":
        source["legacy_digest"] = "new-manual"
    else:
        source["allocation_state"] = "needs_review"
    result = assess(source)
    assert result.needs_review and not result.confirmed and result.review_state == "needs_review"
    assert result.purpose == ("unknown" if change == "manual" else "business")


def test_rejection_preserves_prior_confirmed_purpose():
    result = assess(
        row(decision=decision("personal"), review=decision(state="rejected"), review_revision=2)
    )
    assert result.purpose == "personal" and result.confirmed and result.review_state == "rejected"


@pytest.mark.parametrize("provenance", ["user_confirmed", "accountant_reviewed"])
def test_legacy_confirmations_win_over_category_hints(provenance):
    source = row(legacy={"purpose": "personal", "provenance": provenance, "source_revision": 1})
    assert assess(source, "expenses.software").purpose == "personal"


def test_equal_opposite_amounts_remain_ambiguous_candidates_not_deduplication():
    rows = [row("a", "-100"), row("b", "100"), row("c", "100")]
    before = deepcopy(rows)
    result = transfer_candidates(rows, [])
    assert len(result) == 2 and all(r.state == "candidate" for r in result)
    assert rows == before and sum(int(r["amount_minor"]) for r in rows) == 100


@pytest.mark.parametrize(
    "changes",
    [
        {"currency": "EUR"},
        {"currency_exponent": 3},
        {"date": "2026-12-05"},
        {"status": "removed"},
        {"account_id": "a"},
        {"amount_minor": "99"},
    ],
)
def test_pair_guards_do_not_guess_currency_fees_dates_or_counterparty(changes):
    assert transfer_candidates([row("a", "-100"), row("b", "100", **changes)], []) == ()


def test_one_sided_transfer_never_invents_a_counterparty():
    source = row(decision=decision("transfer"))
    result = transfer_candidates([source], [])
    assert len(result) == 1 and result[0].right is None and result[0].state == "candidate"
    assert result[0].reasons == ("counterparty_not_observed",)


def test_confirmed_transfer_review_is_qualified_after_source_change():
    rows = [row("a", "-100"), row("b", "100")]
    review = {
        "left_id": "a",
        "right_id": "b",
        "left_token": "a",
        "right_token": "b",
        "revision": 1,
        "state": "confirmed",
    }
    assert transfer_candidates(rows, [review])[0].state == "confirmed"
    rows[1]["amount_minor"] = "110"
    rows[1]["input_token"] = "changed"
    result = transfer_candidates(rows, [review])[0]
    assert result.state == "needs_review" and not result.eligible and result.revision == 1


def test_window_overflow_and_duplicate_id_fail_closed():
    for rows in [[row()] * 2, [row(str(i)) for i in range(101)]]:
        with pytest.raises(FinancialValidation):
            transfer_candidates(rows, [])


def test_legacy_business_purpose_without_allocation_stays_in_review_queue():
    source = row(
        usage="business",
        legacy={"purpose": "business", "provenance": "user_confirmed", "source_revision": 1},
    )
    view = assess(source)
    assert view.purpose == "business" and view.confirmed and view.needs_review
    assert "allocation_required" in view.reasons


def test_rejected_nonqualifying_history_does_not_claim_current_opposite_amounts():
    rows = [row("a", "-100"), row("b", "110")]
    old = {
        "left_id": "a",
        "right_id": "b",
        "left_token": "a",
        "right_token": "b",
        "revision": 2,
        "state": "rejected",
    }
    view = transfer_candidates(rows, [old])[0]
    assert view.state == "rejected" and not view.eligible
    assert view.reasons == ("evidence_no_longer_matches",)
