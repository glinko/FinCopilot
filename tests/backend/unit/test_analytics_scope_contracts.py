"""P2-02 closed transport-free scope/reference/projection contracts."""

import copy
from datetime import date
from uuid import UUID

import pytest
from fincopilot_api.analytics_scope import (
    AnalyticsQuery,
    EvidenceRef,
    RecipientQuery,
    recipient_data,
)
from fincopilot_financial_domain.errors import FinancialValidation
from pydantic import ValidationError


def owner_query(**changes):
    return AnalyticsQuery(
        **{
            "view": "personal",
            "workspace_ids": (UUID(int=1),),
            "start": date(2026, 11, 1),
            "end_exclusive": date(2026, 12, 1),
            **changes,
        }
    )


def ready_data():
    item = {
        "id": str(UUID(int=2)),
        "business_id": str(UUID(int=1)),
        "amount_minor": "-12000",
        "currency": "USD",
        "currency_exponent": 2,
        "date": "2026-11-25",
        "merchant": "Synthetic store",
        "purpose": "business",
    }
    total = {
        "business_id": str(UUID(int=1)),
        "amount_minor": "12000",
        "currency": "USD",
        "currency_exponent": 2,
        "count": 1,
    }
    return {
        "status": "ready",
        "reason": None,
        "metric": "granted_business_expenses_v1",
        "coverage": "selected_grants_only",
        "revision": "a" * 64,
        "items": [item],
        "totals": [total],
        "groups": [{**total, "date": item["date"], "merchant": item["merchant"]}],
    }


def test_scope_dtos_normalize_repeated_ids_without_creating_authority():
    result = owner_query(
        workspace_ids=(UUID(int=1), UUID(int=1)),
        account_ids=(UUID(int=3), UUID(int=2), UUID(int=3)),
    )
    assert result.workspace_ids == (UUID(int=1),)
    assert result.account_ids == (UUID(int=2), UUID(int=3))
    assert result.include_pending is False
    assert result.basis == "account_activity"
    recipient = RecipientQuery(
        business_id=UUID(int=1), projection_ids=(UUID(int=3), UUID(int=2), UUID(int=3))
    )
    assert recipient.projection_ids == (UUID(int=2), UUID(int=3))
    with pytest.raises(ValidationError):
        recipient.business_id = UUID(int=4)


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"workspace_ids": ()}, id="empty-workspaces"),
        pytest.param(
            {"workspace_ids": (UUID(int=1), UUID(int=2))}, id="multiple-personal-contexts"
        ),
        pytest.param({"end_exclusive": date(2026, 11, 1)}, id="empty-period"),
        pytest.param({"include_pending": 1}, id="boolean-coercion-denied"),
        pytest.param({"currency": "JPY"}, id="unsupported-currency"),
        pytest.param({"source_account": UUID(int=4)}, id="unrecognized-field"),
    ],
)
def test_scope_dtos_reject_invalid_or_unrecognized_inputs(changes):
    with pytest.raises(ValidationError):
        owner_query(**changes)


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param({"kind": "source"}, id="unrecognized-kind"),
        pytest.param({"scope_key": "g" * 64}, id="nonhex-scope"),
        pytest.param({"revision": True}, id="boolean-revision"),
    ],
)
def test_evidence_dto_has_only_opaque_bounded_reference_fields(changes):
    values = {
        "kind": "recipient",
        "object_id": UUID(int=2),
        "scope_key": "a" * 64,
        "revision": "b" * 64,
    }
    assert set(EvidenceRef(**values).model_dump()) == {"kind", "object_id", "scope_key", "revision"}
    with pytest.raises(ValidationError):
        EvidenceRef(**{**values, **changes})


def test_closed_recipient_shape_preserves_negative_items_and_qualified_positive_total():
    value = ready_data()
    assert recipient_data(value) == value
    withheld = {
        **copy.deepcopy(value),
        "status": "withheld",
        "reason": "unproven_overlap",
        "totals": [],
        "groups": [],
    }
    assert recipient_data(withheld) == withheld
    assert value["items"][0]["amount_minor"] == "-12000"
    assert value["totals"][0]["amount_minor"] == "12000"


@pytest.mark.parametrize(
    "collection,key,value",
    [
        pytest.param("items", "amount_minor", "12000", id="positive-issued-expense-denied"),
        pytest.param("items", "amount_minor", "0", id="zero-issued-expense-denied"),
        pytest.param("totals", "amount_minor", "-12000", id="negative-expense-total-denied"),
        pytest.param(
            "totals", "amount_minor", "9223372036854775808", id="bounded-money-overflow-denied"
        ),
        pytest.param("totals", "count", True, id="boolean-total-count-denied"),
        pytest.param("groups", "count", 1.0, id="float-group-count-denied"),
        pytest.param("items", "currency_exponent", True, id="boolean-currency-exponent-denied"),
    ],
)
def test_recipient_projection_rejects_invalid_financial_or_count_types(collection, key, value):
    result = ready_data()
    result[collection][0][key] = value
    with pytest.raises(FinancialValidation):
        recipient_data(result)


@pytest.mark.parametrize("collection", ["items", "totals", "groups"])
def test_hidden_source_fields_are_rejected_from_every_recipient_collection(collection):
    value = ready_data()
    value[collection][0]["source_account"] = "synthetic-private-source"
    with pytest.raises(FinancialValidation):
        recipient_data(value)


def test_withheld_or_malformed_summary_cannot_advertise_an_available_total():
    value = {**ready_data(), "status": "withheld", "reason": "unproven_overlap"}
    with pytest.raises(FinancialValidation):
        recipient_data(value)
    for key in ("private_payload", "category"):
        with pytest.raises(FinancialValidation):
            recipient_data({**ready_data(), key: "synthetic-private-value"})
