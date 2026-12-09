"""Literal spending/axis oracles; pure readiness fixtures grant no source access."""

import json
from dataclasses import replace
from datetime import date
from pathlib import Path
from uuid import UUID

import pytest
from fincopilot_financial_domain.attribution import Attribution
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.metric_readiness import MetricReadiness
from fincopilot_financial_domain.models import Allocation
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.spending_analytics import SpendingRequest, aggregate
from fincopilot_financial_domain.taxonomy import CATEGORIES, CategoryProjection
from test_economic_contributions_invariants import contribution, record, relationship

START, END = date(2026, 11, 1), date(2026, 12, 1)
PERSONAL, BUSINESS = UUID(int=1000), UUID(int=2000)
GOLDEN = json.loads(
    (
        Path(__file__).resolve().parents[3] / "tests/evaluation/phase2_metric_golden_v1.json"
    ).read_text(encoding="utf-8")
)


def category(code="expenses.equipment", **changes):
    values = {
        "state": "confirmed",
        "category_code": code,
        "category_label": CATEGORIES[code].label,
        "taxonomy_version": 1,
        "source": "user_confirmed",
        "source_revision": 1,
        "confirmed": True,
        "needs_review": False,
        **changes,
    }
    return CategoryProjection(**values)


def typed(identity, minor, *, kind="expense", code="expenses.equipment", **changes):
    return record(
        identity,
        minor,
        economic_type=kind,
        confirmed=True,
        **{"category": category(code), **changes},
    )


def purpose(value, allocations, *, name="mixed"):
    return replace(
        value,
        attribution=Attribution(
            name, True, False, "confirmed", (), value.posting.source_revision, 1, "a" * 64
        ),
        allocations=tuple(allocations),
        allocation_revision=1,
        allocation_state="finalized",
    )


def ready(*, basis="account_activity", currency="USD", status="ready", **changes):
    """Named consumer-only fixture; real DB readiness is tested by root separately."""
    return tuple(
        MetricReadiness(
            **{
                "metric_id": metric,
                "definition_version": "1",
                "basis": basis,
                "currency": currency,
                "exponent": 2,
                "status": status,
                "missing_requirements": (),
                "warnings": (),
                "value": None,
                "observed_subset_available": True,
                "comparison_eligible": status == "ready",
                "profile_id": "independent-pure-completeness",
                "profile_version": "test-v1",
                "profile_revision": "a" * 64,
                **changes,
            }
        )
        for metric in ("gross_spending", "spending_refunds", "net_spending")
    )


def request(**changes):
    return SpendingRequest(**{"start": START, "end_exclusive": END, **changes})


def observed(result):
    assert len(result.groups) == 1 and result.groups[0].observed is not None
    return result.groups[0], result.groups[0].observed


def bucket(group, dimension, key):
    return next(
        value for value in group.buckets if value.dimension == dimension and value.key == key
    )


def test_accepted_historical_golden_spending_and_separate_axes_reconcile_exactly():
    fixture = GOLDEN["historical"]
    account_ids = {name: UUID(int=100 + n) for n, name in enumerate(fixture["accounts"], 1)}
    result = []
    for identity, row in enumerate(fixture["records"], 1):
        workspace = (
            PERSONAL if fixture["accounts"][row["account"]]["context"] == "personal" else BUSINESS
        )
        code = "expenses.food.groceries" if row["id"] == "groceries" else "expenses.equipment"
        value = typed(identity, int(row["amount_minor"]), kind=row["economic_type"], code=code)
        value = replace(
            value,
            posting=replace(
                value.posting,
                account_id=account_ids[row["account"]],
                workspace_id=workspace,
                account_type="checking"
                if fixture["accounts"][row["account"]]["cash_asset"]
                else "credit_card",
                date=date.fromisoformat(row["date"]),
            ),
        )
        if row["economic_type"] in {"expense", "refund"}:
            target = BUSINESS if row["purpose"] == "business" else PERSONAL
            value = purpose(
                value,
                (Allocation(target, value.posting.amount, row["purpose"]),),
                name=row["purpose"],
            )
        result.append(contribution(value))
    group, values = observed(aggregate(tuple(result), request()))
    assert (values.gross.amount_minor, values.refunds.amount_minor, values.net.amount_minor) == (
        135000,
        20000,
        115000,
    )
    assert (values.transaction_count, values.purchase_count, values.refund_count) == (3, 2, 1)
    assert bucket(group, "source_workspace", str(PERSONAL)).amounts.net.amount_minor == 100000
    assert bucket(group, "source_workspace", str(BUSINESS)).amounts.net.amount_minor == 15000
    purpose_report = aggregate(tuple(result), request(basis="economic_purpose"))
    by_purpose = purpose_report.groups[0]
    businesses = [
        b
        for b in by_purpose.buckets
        if b.dimension == "purpose" and b.workspace_id == BUSINESS and b.purpose == "business"
    ]
    personal = [
        b
        for b in by_purpose.buckets
        if b.dimension == "purpose" and b.workspace_id == PERSONAL and b.purpose == "personal"
    ]
    assert len(businesses) == len(personal) == 1
    assert businesses[0].amounts.net.amount_minor == 100000
    assert personal[0].amounts.net.amount_minor == 15000


def test_refund_only_month_is_negative_net_without_mutating_the_prior_purchase_period():
    purchase = typed(1, -120000)
    purchase = replace(purchase, posting=replace(purchase.posting, date=date(2026, 11, 30)))
    refund = typed(2, 20000, kind="refund")
    refund = replace(refund, posting=replace(refund.posting, date=date(2026, 12, 1)))
    values = (contribution(purchase), contribution(refund))
    _, november = observed(aggregate(values, request()))
    _, december = observed(aggregate(values, request(start=END, end_exclusive=date(2027, 1, 1))))
    assert (
        november.gross.amount_minor,
        november.refunds.amount_minor,
        november.net.amount_minor,
    ) == (120000, 0, 120000)
    assert (
        december.gross.amount_minor,
        december.refunds.amount_minor,
        december.net.amount_minor,
    ) == (0, 20000, -20000)
    assert december.purchase_count == 0 and december.refund_count == 1
    assert values[0].record.posting.date == date(2026, 11, 30)


def test_refunds_exceeding_current_gross_keep_negative_net_in_the_same_category():
    values = contribution(typed(1, -1000)), contribution(typed(2, 3000, kind="refund"))
    group, totals = observed(aggregate(values, request()))
    assert (totals.gross.amount_minor, totals.refunds.amount_minor, totals.net.amount_minor) == (
        1000,
        3000,
        -2000,
    )
    assert bucket(group, "category", "expenses.equipment").amounts.net.amount_minor == -2000


def test_current_manual_category_is_used_and_unconfirmed_provider_mapping_is_not_promoted():
    manual = typed(1, -1000, code="expenses.equipment")
    provider = typed(
        2,
        -2000,
        category=category(
            "expenses.software",
            state="suggested",
            source="mock",
            confirmed=False,
            needs_review=True,
        ),
    )
    group, totals = observed(aggregate((contribution(manual), contribution(provider)), request()))
    assert totals.gross.amount_minor == 3000
    assert bucket(group, "category", "expenses.equipment").amounts.gross.amount_minor == 1000
    assert bucket(group, "category", "uncategorized").amounts.gross.amount_minor == 2000
    assert all(
        b.key != "expenses.software"
        for b in group.buckets
        if b.dimension in {"category", "subcategory"}
    )


def test_category_and_subcategory_rollups_use_the_same_canonical_spending_set():
    values = (
        contribution(typed(1, -1000, code="expenses.food.groceries")),
        contribution(typed(2, -3000, code="expenses.food.dining")),
    )
    group, totals = observed(aggregate(values, request()))
    assert totals.gross.amount_minor == 4000 and totals.transaction_count == 2
    assert bucket(group, "category", "expenses.food").amounts.gross.amount_minor == 4000
    assert (
        bucket(group, "subcategory", "expenses.food.groceries").amounts.gross.amount_minor == 1000
    )
    assert bucket(group, "subcategory", "expenses.food.dining").amounts.gross.amount_minor == 3000


def test_identical_canonical_delivery_is_deduplicated_but_identical_distinct_purchases_are_not():
    first = contribution(typed(1, -1000))
    second = contribution(typed(2, -1000))
    _, result = observed(aggregate((first, first, second), request()))
    assert result.gross.amount_minor == 2000 and result.transaction_count == 2
    assert set(result.transaction_ids) == {first.record.posting.id, second.record.posting.id}


def test_conflicting_versions_for_one_canonical_identity_fail_instead_of_guessing_a_winner():
    first = typed(1, -1000)
    changed = replace(first, posting=replace(first.posting, amount=Money(-1001, "USD", 2)))
    with pytest.raises(FinancialValidation):
        aggregate((contribution(first), contribution(changed)), request())


def test_mixed_allocation_is_exact_once_and_business_filter_never_includes_personal_remainder():
    value = purpose(
        typed(1, -10000),
        (
            Allocation(BUSINESS, Money(-7000, "USD", 2), "business"),
            Allocation(PERSONAL, Money(-3000, "USD", 2), "personal"),
        ),
    )
    rows = (contribution(value),)
    _, account = observed(aggregate(rows, request()))
    _, both = observed(aggregate(rows, request(basis="economic_purpose")))
    _, business = observed(
        aggregate(
            rows,
            request(
                basis="economic_purpose", purpose_workspaces=(BUSINESS,), purposes=("business",)
            ),
        )
    )
    assert account.gross.amount_minor == both.gross.amount_minor == 10000
    assert business.gross.amount_minor == 7000
    assert account.transaction_count == both.transaction_count == business.transaction_count == 1
    assert both.allocation_count == 2 and business.allocation_count == 1


def test_partial_refund_and_unknown_remainder_are_not_prorated_across_purpose_allocations():
    purchase = record(1, -10000)
    refund = purpose(
        record(2, 5000),
        (
            Allocation(BUSINESS, Money(2000, "USD", 2), "business"),
            Allocation(PERSONAL, Money(3000, "USD", 2), "personal"),
        ),
    )
    mixed = contribution(refund, relationship(purchase, refund, matched=3000))
    _, account = observed(aggregate((mixed,), request()))
    assert account.refunds.amount_minor == 3000
    business_group, business = observed(
        aggregate(
            (mixed,),
            request(
                basis="economic_purpose", purpose_workspaces=(BUSINESS,), purposes=("business",)
            ),
        )
    )
    assert business.refunds.amount_minor == 0
    assert business_group.unresolved.inflows.amount_minor == 2000
    assert business_group.complete is None


def test_fully_supported_same_kind_slices_can_use_actual_exact_allocations():
    purchase = purpose(
        record(1, -10000),
        (
            Allocation(BUSINESS, Money(-6000, "USD", 2), "business"),
            Allocation(PERSONAL, Money(-4000, "USD", 2), "personal"),
        ),
    )
    first, second = record(2, 3000), record(3, 7000)
    actual = contribution(
        purchase,
        relationship(purchase, first, matched=3000),
        relationship(purchase, second, matched=7000),
    )
    group, values = observed(
        aggregate(
            (actual,),
            request(
                basis="economic_purpose", purpose_workspaces=(BUSINESS,), purposes=("business",)
            ),
        )
    )
    assert values.gross.amount_minor == values.net.amount_minor == 6000
    assert values.transaction_count == values.allocation_count == 1
    assert group.unresolved is None


def test_unknown_economic_activity_keeps_both_signed_directions_and_blocks_complete_totals():
    rows = (
        contribution(typed(1, -1000)),
        contribution(record(2, -800)),
        contribution(record(3, 400)),
    )
    group, values = observed(aggregate(rows, request(), ready()))
    assert values.gross.amount_minor == 1000
    assert group.unresolved.inflows.amount_minor == 400
    assert group.unresolved.outflows.amount_minor == 800
    assert group.unresolved.signed.amount_minor == -400 and group.unresolved.transaction_count == 2
    assert group.complete is None and group.comparison_eligible is False
    assert group.status == "not_ready"


def test_pending_and_removed_do_not_inflate_posted_spending():
    expense = typed(1, -1000)
    pending = typed(
        2,
        -500,
        posting=replace(
            expense.posting, id=UUID(int=2), amount=Money(-500, "USD", 2), status="pending"
        ),
    )
    removed = typed(
        3,
        -9000,
        posting=replace(
            expense.posting, id=UUID(int=3), amount=Money(-9000, "USD", 2), status="removed"
        ),
    )
    group, totals = observed(
        aggregate(tuple(contribution(v) for v in (expense, pending, removed)), request())
    )
    assert totals.gross.amount_minor == 1000 and totals.transaction_count == 1
    assert group.pending.outflows.amount_minor == 500 and group.pending.transaction_count == 1
    assert group.unresolved is None


def test_currency_groups_remain_separate_and_large_money_never_uses_float():
    dollar = typed(1, -9007199254740993)
    euro = typed(2, -10000)
    euro = replace(euro, posting=replace(euro.posting, amount=Money(-10000, "EUR", 2)))
    report = aggregate((contribution(dollar), contribution(euro)), request())
    values = {g.currency: g.observed for g in report.groups}
    assert set(values) == {"USD", "EUR"}
    assert values["USD"].gross.to_json()["amount_minor"] == "9007199254740993"
    assert values["EUR"].gross.to_json()["amount_minor"] == "10000"


def test_minor_unit_overflow_is_an_error_not_clipped_or_binary_floating_spending():
    one = contribution(typed(1, -9223372036854775807))
    two = contribution(typed(2, -1))
    with pytest.raises(FinancialValidation):
        aggregate((one, two), request())


def test_typical_purchase_amount_has_an_exact_unrounded_half_minor_median():
    values = contribution(typed(1, -101)), contribution(typed(2, -102))
    _, totals = observed(aggregate(values, request()))
    median = totals.typical_gross
    assert median.numerator_minor == 203 and median.denominator == 2
    assert median.currency == "USD" and median.currency_exponent == 2


def test_date_only_period_is_half_open_and_does_not_shift_midnight_between_timezones():
    dates = date(2026, 10, 31), START, date(2026, 11, 30), END
    values = tuple(
        contribution(typed(i, -100, posting=replace(typed(i, -100).posting, date=day)))
        for i, day in enumerate(dates, 1)
    )
    _, totals = observed(aggregate(values, request()))
    assert totals.gross.amount_minor == 200 and totals.transaction_count == 2


def test_missing_or_partial_readiness_retains_observed_subset_without_complete_claim():
    rows = (contribution(typed(1, -1000)),)
    unknown, _ = observed(aggregate(rows, request()))
    assert (
        unknown.status == "unknown" and unknown.complete is None and not unknown.comparison_eligible
    )
    partial, _ = observed(
        aggregate(
            rows,
            request(),
            ready(status="not_ready", missing_requirements=("qualified_period_history",)),
        )
    )
    assert (
        partial.status == "not_ready"
        and partial.complete is None
        and not partial.comparison_eligible
    )
    assert partial.observed.gross.amount_minor == 1000


def test_account_activity_can_be_complete_without_unrelated_purpose_confirmation():
    value = typed(1, -1000)
    assert value.attribution is None
    group, totals = observed(aggregate((contribution(value),), request(), ready()))
    assert (
        group.complete is not None
        and group.complete.gross.amount_minor == totals.gross.amount_minor == 1000
    )
    assert group.comparison_eligible is True


@pytest.mark.parametrize("change", ["basis", "currency", "missing_metric", "profile"])
def test_inapplicable_or_mismatched_readiness_never_proves_complete_spending(change):
    evidence = ready()
    if change == "basis":
        evidence = ready(basis="economic_purpose")
    elif change == "currency":
        evidence = ready(currency="EUR")
    elif change == "missing_metric":
        evidence = evidence[:-1]
    else:
        evidence = (*evidence[:2], replace(evidence[2], profile_revision="b" * 64))
    group, _ = observed(aggregate((contribution(typed(1, -1000)),), request(), evidence))
    assert group.complete is None and group.comparison_eligible is False


def test_empty_unqualified_input_does_not_invent_currency_or_complete_zero():
    result = aggregate((), request())
    assert result.groups == ()


def test_empty_complete_zero_requires_the_explicit_applicable_readiness_triple():
    group, values = observed(aggregate((), request(), ready()))
    assert group.currency == "USD" and group.complete is not None
    assert values.gross.amount_minor == values.refunds.amount_minor == values.net.amount_minor == 0
    assert group.complete.gross.amount_minor == 0 and group.comparison_eligible is True
    assert values.transaction_count == 0


@pytest.mark.parametrize("kind", ["unknown", "expense"])
def test_unassigned_amount_is_not_dropped_or_assigned_under_purpose_workspace_filters(kind):
    value = typed(1, -1000) if kind == "expense" else record(1, -1000)
    group, values = observed(
        aggregate(
            (contribution(value),),
            request(basis="economic_purpose", purpose_workspaces=(BUSINESS,)),
        )
    )
    assert values.gross.amount_minor == 0
    assert group.unresolved.outflows.amount_minor == 1000
    assert group.unresolved.transaction_ids == (value.posting.id,)
    assert group.complete is None
    assert any(row.dimension == "purpose" and row.workspace_id is None for row in group.buckets)


def test_current_personal_pending_keeps_its_actual_scope_and_never_inflates_posted_spending():
    value = typed(1, -500)
    value = replace(
        value,
        posting=replace(value.posting, status="pending"),
        attribution=Attribution("personal", True, False, "confirmed", (), 1, 1, "a" * 64),
    )
    result = aggregate(
        (contribution(value),),
        request(basis="economic_purpose", purpose_workspaces=(PERSONAL,), purposes=("personal",)),
    )
    actual = result.groups[0]
    assert actual.observed is None and actual.complete is None
    assert actual.pending.outflows.amount_minor == 500 and actual.pending.transaction_count == 1
    assert actual.pending.allocation_count == 0
    foreign = aggregate(
        (contribution(value),), request(basis="economic_purpose", purpose_workspaces=(BUSINESS,))
    )
    assert all(group.pending is None for group in foreign.groups)


def test_pending_mixed_allocation_uses_real_signed_parts_without_proportional_guessing():
    value = purpose(
        typed(1, -1000),
        (
            Allocation(BUSINESS, Money(-700, "USD", 2), "business"),
            Allocation(PERSONAL, Money(-300, "USD", 2), "personal"),
        ),
    )
    value = replace(value, posting=replace(value.posting, status="pending"))
    rows = (contribution(value),)
    both = aggregate(rows, request(basis="economic_purpose")).groups[0]
    assert both.pending.outflows.amount_minor == 1000
    assert both.pending.transaction_count == 1 and both.pending.allocation_count == 2
    business = aggregate(
        rows,
        request(basis="economic_purpose", purpose_workspaces=(BUSINESS,), purposes=("business",)),
    ).groups[0]
    assert business.pending.outflows.amount_minor == 700 and business.pending.allocation_count == 1
    assert business.observed is None and business.complete is None


def test_pending_unknown_scope_is_explicit_under_target_filters():
    value = record(1, -500)
    value = replace(value, posting=replace(value.posting, status="pending"))
    result = aggregate(
        (contribution(value),), request(basis="economic_purpose", purpose_workspaces=(BUSINESS,))
    ).groups[0]
    assert result.pending.outflows.amount_minor == 500
    assert {"pending_purpose_unknown", "unassigned_purpose_target"} <= set(result.pending.reasons)
    assert result.pending.allocation_count == 0 and result.complete is None


@pytest.mark.parametrize(
    "declared,allocated",
    [("personal", "business"), ("business", "personal"), ("mixed", "business")],
)
def test_conflicting_current_legacy_purpose_and_allocation_never_become_supported_business_totals(
    declared, allocated
):
    target = BUSINESS if allocated == "business" else PERSONAL
    value = purpose(
        typed(1, -1000), (Allocation(target, Money(-1000, "USD", 2), allocated),), name=declared
    )
    rows = (contribution(value),)
    actual, totals = observed(
        aggregate(
            rows,
            request(basis="economic_purpose", purpose_workspaces=(BUSINESS,)),
            ready(basis="economic_purpose"),
        )
    )
    assert totals.gross.amount_minor == 0
    assert actual.unresolved.outflows.amount_minor == 1000
    assert actual.complete is None and not actual.comparison_eligible
    assert any(row.dimension == "purpose" and row.workspace_id is None for row in actual.buckets)
    assert observed(aggregate(rows, request()))[1].gross.amount_minor == 1000


def test_invalidated_empty_allocations_do_not_restore_an_old_personal_purpose():
    value = replace(
        typed(1, -1000),
        attribution=Attribution("personal", True, False, "confirmed", (), 1, 1, "a" * 64),
        allocation_state="needs_review",
    )
    rows = (contribution(value),)
    unassigned, source = observed(aggregate(rows, request(basis="economic_purpose")))
    assert source.gross.amount_minor == 1000 and unassigned.complete is None
    assert any(
        row.dimension == "purpose" and row.purpose == "unknown" for row in unassigned.buckets
    )
    assert not any(
        row.dimension == "purpose" and row.purpose == "personal" for row in unassigned.buckets
    )
    actual, totals = observed(
        aggregate(rows, request(basis="economic_purpose", purpose_workspaces=(PERSONAL,)))
    )
    assert totals.gross.amount_minor == 0
    assert actual.unresolved.outflows.amount_minor == 1000
    assert actual.complete is None
