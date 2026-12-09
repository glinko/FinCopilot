"""Planning transport rejects forged state and preserves exact explicit decisions."""

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from fincopilot_api.planning_inputs import (
    AmountInput,
    CoverageInput,
    DueInput,
    MoneyInput,
    OccurrenceInput,
    PlanInput,
    ReserveInput,
    SettlementDecision,
    _json,
)
from fincopilot_financial_domain import planning_inputs as domain
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.money import Money
from pydantic import ValidationError

START = date(2026, 12, 9)


def money(value: str = "10000") -> MoneyInput:
    return MoneyInput(amount_minor=value, currency="USD", currency_exponent=2)


def occurrence(**changes):
    values = {
        "id": uuid4(),
        "account_id": uuid4(),
        "kind": "bill",
        "amount": AmountInput(minimum=money(), maximum=money()),
        "due": DueInput(start=START, end=START),
    }
    return OccurrenceInput(**(values | changes))


@pytest.mark.parametrize("state", ["settled", "matched_pending", "inferred", "needs_review"])
def test_public_decision_cannot_forge_a_bank_settlement(state):
    with pytest.raises(ValidationError):
        occurrence(state=state)


@pytest.mark.parametrize("value", ["1.5", "-1", "01", "9223372036854775808"])
def test_money_input_rejects_nonminor_or_overflow(value):
    with pytest.raises((ValidationError, FinancialValidation)):
        money(value)


def test_reserved_purpose_is_preserved_neutrally_and_raw_modes_are_retained():
    reserve = ReserveInput(id=uuid4(), amount=money(), mode="already_excluded", purpose="tax")
    plan = PlanInput(
        workspace_id=uuid4(),
        account_ids=(uuid4(),),
        currency="USD",
        start=START,
        end_exclusive=START + timedelta(days=30),
        reserves=(reserve,),
        coverage=CoverageInput(accounts=True, obligations=True, essential_spending=True),
    )
    assert plan.domain().reserves[0].purpose == "tax"
    assert plan.model_dump(mode="json")["reserves"][0]["mode"] == "already_excluded"
    assert plan.domain().reserves[0].amount == Money(10000, "USD", 2)


@pytest.mark.parametrize("field", ["start", "end"])
def test_occurrence_dates_do_not_convert_timestamps_to_dates(field):
    values = {"start": START, "end": START}
    values[field] = datetime(2026, 12, 9, tzinfo=timezone.utc)
    with pytest.raises(ValidationError):
        DueInput(**values)


def test_large_exact_minor_units_serialize_as_string_not_float():
    value = Money(9007199254740993, "USD", 2)
    assert _json(domain.AmountRange(value, value)) == {
        "minimum": {"amount_minor": "9007199254740993", "currency": "USD", "currency_exponent": 2},
        "maximum": {"amount_minor": "9007199254740993", "currency": "USD", "currency_exponent": 2},
    }


def test_recurring_origin_requires_an_actual_series_reference():
    with pytest.raises((ValidationError, FinancialValidation)):
        occurrence(origin="recurring")
    with pytest.raises((ValidationError, FinancialValidation)):
        occurrence(series_id=uuid4())


def test_settlement_requires_source_revision_and_does_not_accept_reflected_flag():
    common = {"expected_revision": 1, "request_id": uuid4(), "evidence_revision": "a" * 64}
    with pytest.raises(ValidationError):
        SettlementDecision(**common, transaction_id=uuid4())
    with pytest.raises(ValidationError):
        SettlementDecision(**common, transaction_id=None, reflected=True)
    assert SettlementDecision(**common, transaction_id=None).source_revision is None


def test_conditional_income_that_may_arrive_after_horizon_is_not_counted():
    account = uuid4()
    inputs = domain.PlanningInput(
        uuid4(),
        (account,),
        "USD",
        2,
        START,
        START + timedelta(days=10),
        (),
        domain.Coverage(True, True, True),
    )
    income = domain.Occurrence(
        uuid4(),
        account,
        "expected_income",
        domain.AmountRange(Money(100, "USD", 2), Money(100, "USD", 2)),
        domain.DateRange(START + timedelta(days=9), START + timedelta(days=10)),
    )
    result = domain.prepare(inputs, (income,), START)
    assert result.readiness == "ready"
    assert result.conditional_income == ()
    assert result.conditional_missing == ("income_date_range_crosses_horizon",)
    assert result.estimate is None


def test_overdue_unreceived_income_is_not_a_future_conditional_inflow():
    account = uuid4()
    inputs = domain.PlanningInput(
        uuid4(),
        (account,),
        "USD",
        2,
        START,
        START + timedelta(days=10),
        (),
        domain.Coverage(True, True, True),
    )
    income = domain.Occurrence(
        uuid4(),
        account,
        "expected_income",
        domain.AmountRange(Money(100, "USD", 2), Money(100, "USD", 2)),
        domain.DateRange(START - timedelta(days=2), START - timedelta(days=1)),
    )
    result = domain.prepare(inputs, (income,), START)
    assert result.readiness == "ready"
    assert result.conditional_income == ()
    assert result.conditional_missing == ("income_date_requires_review",)
    assert result.calendar[0].presentation == "overdue_unmatched"
    assert result.estimate is None


@pytest.mark.parametrize(
    "value",
    [
        int(datetime(2026, 12, 9, tzinfo=timezone.utc).timestamp()),
        float(datetime(2026, 12, 9, tzinfo=timezone.utc).timestamp()),
        True,
        False,
        Decimal(str(int(datetime(2026, 12, 9, tzinfo=timezone.utc).timestamp()))),
        datetime(2026, 12, 9),
        datetime(2026, 12, 9, tzinfo=timezone.utc),
    ],
    ids=[
        "epoch_integer",
        "epoch_float",
        "true",
        "false",
        "decimal_epoch",
        "naive_timestamp",
        "aware_timestamp",
    ],
)
@pytest.mark.parametrize("field", ["due_start", "due_end", "plan_start", "plan_end"])
def test_date_only_constructors_reject_implicit_epoch_or_timestamp_conversion(value, field):
    with pytest.raises(ValidationError):
        if field.startswith("due_"):
            values = {"start": START - timedelta(days=1), "end": START + timedelta(days=1)}
            values["start" if field == "due_start" else "end"] = value
            DueInput(**values)
        else:
            values = {
                "workspace_id": uuid4(),
                "account_ids": (uuid4(),),
                "currency": "USD",
                "start": START - timedelta(days=1),
                "end_exclusive": START + timedelta(days=1),
                "reserves": (),
                "coverage": CoverageInput(accounts=True, obligations=True, essential_spending=True),
            }
            values["start" if field == "plan_start" else "end_exclusive"] = value
            PlanInput(**values)


def test_date_only_constructors_preserve_explicit_dates_and_iso_strings():
    assert DueInput(start=START, end="2026-12-09").domain() == domain.DateRange(START, START)
    plan = PlanInput(
        workspace_id=uuid4(),
        account_ids=(uuid4(),),
        currency="USD",
        start="2026-12-09",
        end_exclusive=START + timedelta(days=1),
        reserves=(),
        coverage=CoverageInput(accounts=True, obligations=True, essential_spending=True),
    )
    assert plan.start == START and plan.end_exclusive == START + timedelta(days=1)
