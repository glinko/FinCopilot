from uuid import uuid4

import pytest
from fincopilot_api.business_projection_routes import BusinessProjection
from pydantic import ValidationError


def payload():
    return dict(
        id=uuid4(),
        business_id=uuid4(),
        amount_minor="-9007199254740993",
        currency="USD",
        currency_exponent=2,
        date="2026-12-08",
        merchant=None,
        purpose="business",
    )


def test_projection_has_only_the_approved_eight_fields_and_exact_money():
    value = BusinessProjection.model_validate(payload()).model_dump(mode="json")
    assert set(value) == {
        "id",
        "business_id",
        "amount_minor",
        "currency",
        "currency_exponent",
        "date",
        "merchant",
        "purpose",
    }
    assert value["amount_minor"] == "-9007199254740993" and value["merchant"] is None


@pytest.mark.parametrize(
    "extra",
    [
        "account_id",
        "transaction_id",
        "source_amount",
        "personal_remainder",
        "category",
        "tenant_id",
    ],
)
def test_projection_rejects_extra_source_or_metadata_fields(extra):
    with pytest.raises(ValidationError):
        BusinessProjection.model_validate({**payload(), extra: "must-not-be-disclosed"})


@pytest.mark.parametrize(
    "patch",
    [
        {"amount_minor": 0.1},
        {"amount_minor": "1.1"},
        {"amount_minor": "9223372036854775808"},
        {"currency_exponent": 2.0},
        {"purpose": "personal"},
    ],
)
def test_projection_rejects_inexact_or_invalid_values(patch):
    with pytest.raises((ValidationError, ValueError)):
        BusinessProjection.model_validate({**payload(), **patch})
