import pytest
from fincopilot_api.finance_contracts import ClassificationWrite, MoneyValue
from pydantic import ValidationError


@pytest.mark.parametrize("minor",[0.1,True,100,"01","-0","1.1","9223372036854775808","-9223372036854775809"])
def test_json_money_requires_exact_bounded_string(minor):
    with pytest.raises(ValidationError):
        MoneyValue(amount_minor=minor,currency="USD",currency_exponent=2)


@pytest.mark.parametrize("exponent",[2.0,True,"2",3])
def test_json_exponent_is_an_explicit_integer(exponent):
    with pytest.raises(ValidationError):
        MoneyValue(amount_minor="1",currency="USD",currency_exponent=exponent)


def test_large_money_and_user_classification_authority():
    assert MoneyValue(amount_minor="9007199254740993",currency="USD",currency_exponent=2).model_dump()["amount_minor"]=="9007199254740993"
    with pytest.raises(ValidationError):
        ClassificationWrite.model_validate({"source_revision":1,"classification_revision":0,"provenance":"accountant_reviewed"})
