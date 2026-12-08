"""Boundary semantics of the public local-history projection."""

from datetime import date
from uuid import uuid4

import pytest
from fincopilot_api.finance_contracts import MoneyValue, TransactionDetail
from fincopilot_api.financial_history import (
    CategoryView,
    FinancialRecord,
    HistoryFilter,
    PurposeView,
    matches,
)
from fincopilot_api.financial_history_routes import CategoryConfirmation, PurposeConfirmation
from pydantic import ValidationError


def record():
    return FinancialRecord(
        transaction=TransactionDetail(
            tenant_id=uuid4(),
            id=uuid4(),
            account_id=uuid4(),
            source_workspace_id=uuid4(),
            source_revision=1,
            allocation_revision=0,
            classification_revision=0,
            allocation_state="unresolved",
            amount=MoneyValue(
                amount_minor="-9007199254740993", currency="USD", currency_exponent=2
            ),
            source_amount=MoneyValue(
                amount_minor="-9007199254740993", currency="USD", currency_exponent=2
            ),
            source_sign="debit_negative",
            transaction_date=date(2026, 12, 7),
            status="posted",
            merchant_name="Synthetic 100%_Store",
            provider_category=None,
            classification=None,
            active_allocations=None,
        ),
        category=CategoryView(
            code="expenses.software",
            label="Software",
            state="mapped",
            source="provider",
            confirmed=False,
            needs_review=True,
            reason=None,
            source_alignment="unknown",
        ),
        category_revision=0,
        purpose=PurposeView(
            purpose="unknown",
            confirmed=False,
            needs_review=True,
            review_state="candidate",
            reasons=[],
            review_revision=0,
            input_token="a" * 64,
        ),
        enrichment_access="available",
    )


def test_filters_are_literal_and_suggestions_are_not_confirmations():
    value = record()
    assert matches(
        value, HistoryFilter(search="100%_sTORE", needs_review=True, category_state="suggested")
    )
    assert not matches(value, HistoryFilter(search="100%anything"))
    assert not matches(value, HistoryFilter(category_state="confirmed"))
    assert not matches(value, HistoryFilter(start=date(2026, 12, 8)))
    assert not matches(value, HistoryFilter(bank_status="removed"))
    assert not matches(value, HistoryFilter(account_id=uuid4()))
    assert (
        value.model_dump(mode="json")["transaction"]["amount"]["amount_minor"]
        == "-9007199254740993"
    )


@pytest.mark.parametrize(
    "field,value",
    [("amount_minor", "1"), ("provider_url", "https://untrusted.invalid"), ("purpose", "business")],
)
def test_category_write_cannot_smuggle_bank_or_other_decisions(field, value):
    with pytest.raises(ValidationError):
        CategoryConfirmation.model_validate(
            dict(
                source_revision=1,
                classification_revision=0,
                category_revision=0,
                category_code="expenses.software",
                request_id=uuid4(),
                **{field: value},
            )
        )


def test_review_fence_and_allocations_require_exact_inputs():
    body = dict(input_token="a" * 64, review_revision=0, purpose="personal", request_id=uuid4())
    assert PurposeConfirmation.model_validate(body).entries is None
    for patch in (
        {"input_token": "bad"},
        {"review_revision": True},
        {"entries": []},
        {"source_amount": "-100"},
    ):
        with pytest.raises(ValidationError):
            PurposeConfirmation.model_validate({**body, **patch})
