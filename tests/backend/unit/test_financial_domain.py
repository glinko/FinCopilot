from dataclasses import FrozenInstanceError
from datetime import date, datetime
from decimal import Decimal, localcontext
from uuid import uuid4

import pytest
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.models import (
    Allocation,
    BalanceInput,
    SourceFacts,
    validate_allocations,
    validate_confidence,
)
from fincopilot_financial_domain.money import MAX_MINOR, MIN_MINOR, Money


def test_exact_arithmetic_does_not_depend_on_decimal_context():
    with localcontext() as context:
        context.prec=2
        assert (Money.from_major("0.10","USD",2)+Money.from_major(Decimal("0.20"),"USD",2)).amount_minor==30
        assert Money.from_major("123456789012345.6700","USD",2).amount_minor==12345678901234567
    assert Money(MIN_MINOR,"USD",2).to_json()["amount_minor"]==str(MIN_MINOR)
    assert Money(MAX_MINOR,"USD",2).to_json()["amount_minor"]==str(MAX_MINOR)


@pytest.mark.parametrize("value",[0.1,True,Decimal("1"),"1",None,MAX_MINOR+1,MIN_MINOR-1])
def test_minor_units_reject_inexact_or_unbounded_input(value):
    with pytest.raises(FinancialValidation):
        Money(value,"USD",2)


@pytest.mark.parametrize("value",[0.1,True,"0.001","1e3","NaN",Decimal("Infinity"),Decimal("NaN"),"-0.009",Decimal("1E+99")])
def test_major_input_is_exact_and_never_silently_rounded(value):
    with pytest.raises(FinancialValidation):
        Money.from_major(value,"USD",2)


@pytest.mark.parametrize("currency,exponent",[("USD",3),("EUR",0),("usd",2),("JPY",0),("USD",True)])
def test_unsupported_pairs_are_explicit(currency,exponent):
    with pytest.raises(FinancialValidation):
        Money(1,currency,exponent)


def test_currency_and_integer_overflow_rejected():
    with pytest.raises(FinancialValidation):
        Money(10,"USD",2)+Money(10,"EUR",2)
    with pytest.raises(FinancialValidation):
        Money(MAX_MINOR,"USD",2)+Money(1,"USD",2)
    with pytest.raises(FinancialValidation):
        Money(MIN_MINOR,"USD",2)-Money(1,"USD",2)
    value=Money(1,"USD",2)
    with pytest.raises(FrozenInstanceError):
        value.amount_minor=2


def test_source_sign_and_classification_are_independent():
    facts=SourceFacts(Money(120000,"USD",2),"debit_positive",date(2026,11,25))
    assert facts.normalized()==Money(-120000,"USD",2)
    assert facts.to_json()["source_amount_minor"]=="120000"
    with pytest.raises(FinancialValidation):
        SourceFacts(Money(MIN_MINOR,"USD",2),"debit_positive",date(2026,11,25))


@pytest.mark.parametrize("amounts",[[-90000,-40000],[-130000,10000],[-120000,0],[]])
def test_allocation_amounts_must_conserve_with_compatible_sign(amounts):
    with pytest.raises(FinancialValidation):
        validate_allocations(Money(-120000,"USD",2),tuple(Allocation(uuid4(),Money(value,"USD",2)) for value in amounts))


def test_valid_exact_allocation_and_zero_semantics():
    validate_allocations(Money(-120000,"USD",2),(Allocation(uuid4(),Money(-90000,"USD",2)),Allocation(uuid4(),Money(-30000,"USD",2))))
    validate_allocations(Money(0,"USD",2),(Allocation(uuid4(),Money(0,"USD",2)),))
    with pytest.raises(FinancialValidation):
        validate_allocations(Money(-1,"USD",2),(Allocation(uuid4(),Money(-1,"EUR",2)),))


@pytest.mark.parametrize("confidence",[0.5,True,Decimal("1.1"),Decimal("NaN"),Decimal("0.0000001")])
def test_confidence_cannot_be_fabricated_or_rounded(confidence):
    with pytest.raises(FinancialValidation):
        validate_confidence(confidence)


def test_unknown_balances_and_observation_stay_unknown():
    value=BalanceInput(Money(100,"USD",2),None)
    assert value.available is None and value.observed_at is None
    validate_confidence(None)
    with pytest.raises(FinancialValidation):
        BalanceInput(None,None,observed_at=datetime(2026,1,1))
