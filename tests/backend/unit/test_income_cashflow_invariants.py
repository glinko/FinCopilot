"""Literal P208 income/cash oracles, independent of source authorization flags."""

from dataclasses import replace
from datetime import date
from uuid import UUID

import pytest
from fincopilot_financial_domain.attribution import Attribution
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.income_cashflow import (
    CashRequest,
    IncomeRequest,
    aggregate_cash,
    aggregate_income,
)
from fincopilot_financial_domain.metric_readiness import MetricReadiness
from fincopilot_financial_domain.models import Allocation
from fincopilot_financial_domain.money import MAX_MINOR, Money
from test_economic_contributions_invariants import contribution, record, relationship
from test_spending_analytics_invariants import category

START, END = date(2026, 11, 1), date(2026, 12, 1)
PERSONAL, BUSINESS = UUID(int=1000), UUID(int=2000)
INCOME_METRICS = (
    "economic_income",
    "economic_surplus",
    "gross_spending",
    "spending_refunds",
    "net_spending",
)
CASH_METRICS = (
    "cash_inflows",
    "cash_outflows",
    "net_cash_movement",
    "financing_inflows",
    "financing_outflows",
    "cross_context_transfers",
)


def typed(
    identity,
    minor,
    *,
    kind="income",
    code="income.salary",
    workspace=PERSONAL,
    account=None,
    account_type="checking",
    merchant="Synthetic payer",
    day=date(2026, 11, 25),
    currency="USD",
    **changes,
):
    value = record(
        identity,
        minor,
        economic_type=kind,
        confirmed=True,
        **{"category": category(code), "merchant": merchant, **changes},
    )
    return replace(
        value,
        posting=replace(
            value.posting,
            workspace_id=workspace,
            account_id=account or UUID(int=100 + identity),
            account_type=account_type,
            date=day,
            amount=Money(minor, currency, 2),
        ),
    )


def purpose(value, entries=(), *, name="personal", state="unresolved", revision=0):
    return replace(
        value,
        attribution=Attribution(
            name, True, False, "confirmed", (), value.posting.source_revision, 1, "a" * 64
        ),
        allocations=tuple(entries),
        allocation_state=state,
        allocation_revision=revision,
    )


def ready(
    metrics=INCOME_METRICS, *, basis="account_activity", currency="USD", status="ready", **changes
):
    """Consumer-only named fixtures; actual PG proof comes from current producers."""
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
                "profile_id": "independent-income-cash",
                "profile_version": "fixture-v1",
                "profile_revision": "c" * 64,
                **changes,
            }
        )
        for metric in metrics
    )


def income(values, **options):
    proofs = options.pop("readiness", ())
    return aggregate_income(tuple(values), IncomeRequest(START, END, **options), proofs)


def cash(values, **options):
    proofs = options.pop("readiness", ())
    links = options.pop("relationships", ())
    return aggregate_cash(
        tuple(values), CashRequest(START, END, **options), proofs, relationships=links
    )


def one(report):
    assert len(report.groups) == 1
    return report.groups[0]


def golden():
    ids = {
        "personal_cash": UUID(int=101),
        "business_cash": UUID(int=102),
        "personal_card": UUID(int=103),
        "business_card": UUID(int=104),
    }
    specs = (
        (1, 480000, "income", "income.salary", PERSONAL, "personal_cash", "personal"),
        (2, 700000, "income", "income.business", BUSINESS, "business_cash", "business"),
        (3, -100000, "transfer", "transfers.internal", PERSONAL, "personal_cash", None),
        (4, 100000, "transfer", "transfers.internal", BUSINESS, "business_cash", None),
        (5, -120000, "expense", "expenses.equipment", PERSONAL, "personal_card", "business"),
        (6, -15000, "expense", "expenses.food.groceries", BUSINESS, "business_card", "personal"),
        (
            7,
            -50000,
            "credit_card_repayment",
            "transfers.card_payment",
            BUSINESS,
            "business_cash",
            None,
        ),
        (
            8,
            50000,
            "credit_card_repayment",
            "transfers.card_payment",
            BUSINESS,
            "business_card",
            None,
        ),
        (9, 20000, "refund", "expenses.equipment", PERSONAL, "personal_card", "business"),
        (10, 200000, "financing", "financing.loan_proceeds", BUSINESS, "business_cash", None),
    )
    values = []
    for identity, minor, kind, code, workspace, account, name in specs:
        row = typed(
            identity,
            minor,
            kind=kind,
            code=code,
            workspace=workspace,
            account=ids[account],
            account_type="credit_card" if account.endswith("card") else "checking",
        )
        if name:
            target = PERSONAL if name == "personal" else BUSINESS
            row = purpose(
                row,
                (Allocation(target, row.posting.amount, name),),
                name=name,
                state="finalized",
                revision=1,
            )
        values.append(row)
    return tuple(contribution(row) for row in values), values


def test_literal_golden_income_surplus_and_cash_keep_distinct_financial_bases():
    values, _ = golden()
    economic = one(income(values))
    assert economic.income.observed == Money(1180000, "USD", 2)
    assert economic.economic_surplus.observed == Money(1065000, "USD", 2)
    observed = one(cash(values))
    assert (
        observed.inflows.observed.amount_minor,
        observed.outflows.observed.amount_minor,
        observed.net.observed.amount_minor,
    ) == (1480000, 150000, 1330000)
    assert observed.financing_inflows.observed == Money(200000, "USD", 2)
    assert observed.financing_outflows.observed == Money(0, "USD", 2)
    by_account = {row.account_id: row.net.amount_minor for row in observed.accounts}
    assert by_account == {UUID(int=101): 380000, UUID(int=102): 950000}
    assert len(observed.net.transaction_ids) == 6
    assert economic.income.complete is None and observed.net.complete is None


def test_income_purpose_parts_conserve_once_and_cash_keeps_the_source_account():
    source = typed(1, 10000)
    mixed = purpose(
        source,
        (
            Allocation(BUSINESS, Money(6000, "USD", 2), "business"),
            Allocation(PERSONAL, Money(4000, "USD", 2), "personal"),
        ),
        name="mixed",
        state="finalized",
        revision=1,
    )
    row = contribution(mixed)
    target = one(
        income(
            (row,), basis="economic_purpose", purpose_workspaces=(BUSINESS,), purposes=("business",)
        )
    )
    assert target.income.observed == Money(6000, "USD", 2)
    assert len(target.income.transaction_ids) == 1
    assert sum(s.amount.amount_minor for s in target.sources) == 6000
    assert sum(s.allocation_count for s in target.sources) == 1
    assert one(cash((row,))).net.observed == Money(10000, "USD", 2)
    assert one(income((row,))).income.observed == Money(10000, "USD", 2)


def test_manual_income_without_confirmed_category_stays_income_but_not_guessed_salary():
    value = typed(
        1,
        10000,
        category=category(
            "uncategorized", confirmed=False, needs_review=True, state="unknown", source="unknown"
        ),
    )
    actual = one(income((contribution(value),)))
    assert actual.income.observed == Money(10000, "USD", 2)
    assert [item.kind for item in actual.sources] == ["unknown_classification"]


def test_category_salary_and_positive_sign_do_not_turn_an_unknown_p2p_into_income():
    unknown = record(1, 10000, category=category("income.salary"))
    actual = one(income((contribution(unknown),)))
    assert actual.income.observed == Money(0, "USD", 2)
    assert actual.unresolved.inflows == Money(10000, "USD", 2)
    assert actual.income.complete is None
    assert one(cash((contribution(unknown),))).net.observed == Money(10000, "USD", 2)


def test_refunds_financing_and_settlements_are_not_income_but_actual_cash_survives():
    values = tuple(
        contribution(typed(i, minor, kind=kind, code="uncategorized"))
        for i, minor, kind in (
            (1, 3000, "refund"),
            (2, 5000, "financing"),
            (3, -2000, "financing"),
            (4, 1000, "transfer"),
        )
    )
    result = one(income(values))
    assert result.income.observed == Money(0, "USD", 2)
    literal = one(cash(values))
    assert literal.net.observed == Money(7000, "USD", 2)
    assert literal.financing_inflows.observed == Money(5000, "USD", 2)
    assert literal.financing_outflows.observed == Money(2000, "USD", 2)


def test_current_card_purchase_and_settlement_are_economic_expense_once_cash_once():
    purchase = typed(1, -12500, kind="expense", code="expenses.food", account_type="credit_card")
    payer = typed(2, -12500, kind="credit_card_repayment", code="transfers.card_payment")
    card = typed(
        3,
        12500,
        kind="credit_card_repayment",
        code="transfers.card_payment",
        account_type="credit_card",
    )
    values = tuple(contribution(row) for row in (purchase, payer, card))
    assert one(income(values)).economic_surplus.observed == Money(-12500, "USD", 2)
    actual = one(cash(values))
    assert actual.inflows.observed == Money(0, "USD", 2)
    assert actual.outflows.observed == Money(12500, "USD", 2)
    assert actual.net.transaction_ids == (payer.posting.id,)


def test_observed_source_statistics_are_exact_not_income_predictions():
    common = UUID(int=80)
    rows = tuple(
        contribution(typed(i, minor, account=common, day=day))
        for i, minor, day in ((1, 100, date(2026, 11, 1)), (2, 101, date(2026, 11, 15)))
    )
    result = one(income(rows))
    assert len(result.sources) == 1
    source = result.sources[0]
    assert source.kind == "salary" and source.amount == Money(201, "USD", 2)
    assert (
        source.transaction_count == 2
        and source.minimum == Money(100, "USD", 2)
        and source.maximum == Money(101, "USD", 2)
    )
    assert source.observed_dates == (date(2026, 11, 1), date(2026, 11, 15))
    assert source.interval_days == (14,) and source.amount_varies and not source.interval_varies
    assert (source.mean.numerator, source.mean.denominator, source.mean.unit) == (201, 2, "minor")
    assert (source.variance.numerator, source.variance.denominator, source.variance.unit) == (
        1,
        4,
        "minor_squared",
    )
    assert not hasattr(source, "next_payment") and not hasattr(source, "predicted_income")


def test_identical_canonical_delivery_counts_once_distinct_same_amounts_count_twice():
    first = contribution(typed(1, 1000))
    second = contribution(typed(2, 1000))
    assert one(income((first, first, second))).income.observed == Money(2000, "USD", 2)
    assert one(cash((first, first, second))).net.observed == Money(2000, "USD", 2)
    changed = contribution(typed(1, 1001))
    for consumer in (income, cash):
        with pytest.raises(FinancialValidation):
            consumer((first, changed))


def test_pending_and_removed_records_do_not_become_posted_income_or_cash():
    waiting = typed(1, 5000)
    waiting = replace(waiting, posting=replace(waiting.posting, status="pending"))
    removed = typed(2, 6000)
    removed = replace(removed, posting=replace(removed.posting, status="removed"))
    values = (contribution(waiting), contribution(removed))
    economic = one(income(values))
    literal = one(cash(values))
    assert economic.income.observed is None and literal.net.observed is None
    assert economic.pending.inflows == Money(5000, "USD", 2)
    assert literal.pending.inflows == Money(5000, "USD", 2)
    assert removed.posting.id not in literal.pending.transaction_ids


def test_actual_complete_metric_is_independent_of_other_unconfigured_metrics():
    row = contribution(typed(1, 1000))
    complete = one(income((row,), readiness=ready(("economic_income",))))
    assert complete.income.complete == Money(1000, "USD", 2)
    assert complete.economic_surplus.complete is None
    all_ready = one(income((row,), readiness=ready()))
    assert all_ready.economic_surplus.complete == Money(1000, "USD", 2)


@pytest.mark.parametrize("change", ["basis", "currency", "profile", "partial"])
def test_inapplicable_or_partial_proof_never_proves_an_income_total(change):
    proofs = ready()
    if change == "basis":
        proofs = ready(basis="economic_purpose")
    elif change == "currency":
        proofs = ready(currency="EUR")
    elif change == "profile":
        proofs = proofs[:-1] + (replace(proofs[-1], profile_revision="d" * 64),)
    else:
        proofs = ready(status="not_ready", missing_requirements=("qualified_period_history",))
    result = one(income((contribution(typed(1, 1000)),), readiness=proofs))
    if change != "profile":
        assert result.income.complete is None
    assert result.economic_surplus.complete is None
    assert result.income.observed == Money(1000, "USD", 2)


def test_cash_complete_evidence_does_not_require_economic_type_for_literal_movements():
    row = contribution(record(1, -1000))
    result = one(cash((row,), readiness=ready(CASH_METRICS, basis="cash_movement")))
    assert result.net.observed == Money(-1000, "USD", 2)
    assert result.net.complete == Money(-1000, "USD", 2)
    assert result.unresolved.outflows == Money(1000, "USD", 2)
    assert result.financing_inflows.complete is None


def test_cross_context_transfer_requires_both_selected_current_relationship_legs():
    debit = typed(1, -100000, kind="transfer", code="transfers.internal")
    credit = typed(2, 100000, kind="transfer", code="transfers.internal", workspace=BUSINESS)
    proof = relationship(debit, credit, kind="internal_transfer", matched=100000)
    selected = frozenset({debit.posting.id, credit.posting.id})
    rows = (
        contribution(debit, proof, selected=selected),
        contribution(credit, proof, selected=selected),
    )
    both = one(cash(rows, relationships=(proof,)))
    assert both.cross_context_transfers.observed == Money(0, "USD", 2)
    assert len(both.cross_context_legs) == 2
    assert {leg.amount.amount_minor for leg in both.cross_context_legs} == {-100000, 100000}
    single = one(cash((rows[0],), relationships=(proof,)))
    assert single.net.observed == Money(-100000, "USD", 2)
    assert single.cross_context_transfers.observed is None and single.cross_context_legs == ()
    assert single.transfer_activity.outflows == Money(100000, "USD", 2)


def test_stale_relationship_does_not_supply_cross_context_proof():
    a = typed(1, -1000, kind="transfer", code="transfers.internal")
    b = typed(2, 1000, kind="transfer", code="transfers.internal", workspace=BUSINESS)
    link = relationship(
        a, b, kind="internal_transfer", matched=1000, current_evidence_revision="e" * 64
    )
    result = one(cash((contribution(a), contribution(b)), relationships=(link,)))
    assert result.cross_context_transfers.observed is None and result.cross_context_legs == ()
    assert result.net.observed == Money(0, "USD", 2)


def test_currencies_and_large_integer_minor_units_are_never_blended_or_rounded():
    usd = contribution(typed(1, 9007199254740993))
    eur = contribution(typed(2, 10000, currency="EUR"))
    for consumer, field in ((income, "income"), (cash, "net")):
        result = consumer((usd, eur))
        assert {g.currency for g in result.groups} == {"USD", "EUR"}
        groups = {g.currency: getattr(g, field).observed for g in result.groups}
        assert groups["USD"].to_json()["amount_minor"] == "9007199254740993"
        assert groups["EUR"] == Money(10000, "EUR", 2)


@pytest.mark.parametrize("consumer", [income, cash])
def test_sum_overflow_is_rejected_without_clipping_or_float(consumer):
    values = (contribution(typed(1, MAX_MINOR)), contribution(typed(2, 1)))
    with pytest.raises(FinancialValidation):
        consumer(values)


def test_empty_unknown_inputs_do_not_invent_income_or_cash_currency_and_zero():
    assert income(()).groups == () and cash(()).groups == ()


def test_half_open_date_only_period_keeps_postings_in_their_actual_day():
    rows = tuple(
        contribution(typed(i, 100, day=day))
        for i, day in enumerate((date(2026, 10, 31), START, date(2026, 11, 30), END), 1)
    )
    assert one(income(rows)).income.observed == Money(200, "USD", 2)
    assert one(cash(rows)).net.observed == Money(200, "USD", 2)
