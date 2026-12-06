"""Synthetic bank cases; source/enrichment independence and exact boundary failures."""

import json
from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal, localcontext
from pathlib import Path
from uuid import uuid4

import pytest
from fincopilot_api.providers import quiltt as q
from fincopilot_api.providers.contracts import Enrichment, ProviderTransaction
from fincopilot_api.providers.normalization import normalize_mock, normalize_quiltt
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.models import SourceFacts
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.normalization import (
    RULE_VERSION,
    IssueCode,
    NormalizationContext,
    RawTransaction,
    SourceScope,
    normalize_page,
)
from pydantic import ValidationError

GOLDEN = json.loads(
    (Path(__file__).parents[1] / "fixtures/normalization_v1.json").read_text(),
    parse_float=Decimal,
)["cases"]


def context(currency="USD", *, adapter="quiltt", environment="sandbox"):
    return NormalizationContext(
        SourceScope(
            uuid4(),
            uuid4(),
            uuid4(),
            uuid4(),
            uuid4(),
            adapter,
            environment,
            "synthetic_fixture",
            "acct_synthetic",
        ),
        currency,
        2,
        datetime(2026, 12, 6, 12, tzinfo=timezone.utc),
    )


def bank(**change):
    return {
        "id": "txn_synthetic",
        "account": {"id": "acct_synthetic"},
        "amount": Decimal("-85.00"),
        "currencyCode": "USD",
        "date": "2026-11-28",
        "status": "POSTED",
        "entryType": "DEBIT",
        "provider": "MOCK",
        "description": "SYNTHETIC BANK DESCRIPTION",
        **change,
    }


def raw(**change):
    return RawTransaction(
        **{
            "external_id": "txn_synthetic",
            "external_account_id": "acct_synthetic",
            "amount": Decimal("-85.00"),
            "currency": "USD",
            "transaction_date": "2026-11-28",
            "status": "posted",
            "source_sign": "debit_negative",
            "amount_unit": "major",
            "schema_version": "fixture/v1",
            "entry_type": "debit",
            **change,
        }
    )


@pytest.mark.parametrize("case", GOLDEN, ids=lambda c: c["scenario"])
def test_golden_quiltt_sign_currency_and_exact_amounts(case):
    source = context(case["currency"])
    result = normalize_quiltt(
        source,
        [
            bank(
                amount=case["amount"],
                currencyCode=case["currency"],
                entryType=case["entryType"],
                status=case["status"],
            )
        ],
    )
    assert not result.has_coverage_gap and result.history_coverage == "unknown"
    (item,) = result.accepted
    assert item.facts.normalized().to_json() == {
        "amount_minor": case["expected_minor"],
        "currency": case["currency"],
        "currency_exponent": 2,
    }
    assert item.facts.source_sign == "debit_negative"
    assert item.facts.source_amount == item.facts.normalized()
    assert item.source_schema_version == f"quiltt/{q.VERSION}" and item.rule_version == RULE_VERSION
    assert item.upstream_provider == "MOCK" and item.description == "SYNTHETIC BANK DESCRIPTION"
    assert item.facts.merchant_name is item.facts.provider_category is None
    assert (
        item.times.authorized_at is item.times.posted_at is item.times.provider_updated_at is None
    )
    # Scenario/account type are fixture explanations, not classification signals.
    assert not hasattr(item, "economic_type") and not hasattr(item, "tax_review_status")


@pytest.mark.parametrize(
    "value",
    [
        Decimal("-0.001"),
        Decimal("92233720368547758.08"),
        Decimal("-92233720368547758.09"),
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("1e1000"),
        1.25,
        True,
        None,
        "-85.00",
        [],
        10**1000,
    ],
)
def test_quiltt_bad_amount_is_quarantined_not_rounded_or_coerced(value):
    result = normalize_quiltt(context(), [bank(amount=value)])
    assert not result.accepted and result.has_coverage_gap
    assert result.quarantine[0].reason == IssueCode.INVALID_AMOUNT


@pytest.mark.parametrize(
    "change,reason",
    [
        ({"currencyCode": None}, IssueCode.MISSING_CURRENCY),
        ({"currencyCode": "JPY"}, IssueCode.UNSUPPORTED_CURRENCY),
        ({"currencyCode": "usd"}, IssueCode.UNSUPPORTED_CURRENCY),
        ({"currencyCode": "EUR"}, IssueCode.CURRENCY_MISMATCH),
        ({"currencyCode": []}, IssueCode.UNSUPPORTED_CURRENCY),
        ({"account": {"id": "another_account"}}, IssueCode.ACCOUNT_MISMATCH),
        ({"account": None}, IssueCode.INVALID_REFERENCE),
        ({"id": "x" * 129}, IssueCode.INVALID_REFERENCE),
        ({"date": "2026-11-28T00:00:00Z"}, IssueCode.INVALID_DATE),
        ({"date": datetime(2026, 11, 28)}, IssueCode.INVALID_DATE),
        ({"date": None}, IssueCode.INVALID_DATE),
        ({"date": "2025-02-29"}, IssueCode.INVALID_DATE),
        ({"date": "20261128"}, IssueCode.INVALID_DATE),
        ({"entryType": "CREDIT"}, IssueCode.INVALID_DIRECTION),
        ({"entryType": "unknown"}, IssueCode.INVALID_DIRECTION),
        ({"status": "REMOVED"}, IssueCode.INVALID_STATUS),
        ({"description": "x" * 2001}, IssueCode.INVALID_TEXT),
        ({"description": "synthetic\ncontrol"}, IssueCode.INVALID_TEXT),
    ],
)
def test_bad_fields_preserve_gap_without_source_facts(change, reason):
    result = normalize_quiltt(context(), [bank(**change)])
    assert not result.accepted and result.quarantine[0].reason == reason


def test_decimal_context_never_rounds_money_or_mutates_original():
    row = bank(amount=Decimal("-9007199254740993.01"))
    with localcontext() as decimal_context:
        decimal_context.prec = 1
        (item,) = normalize_quiltt(context(), [row]).accepted
    assert item.facts.normalized().amount_minor == -900719925474099301
    assert row["amount"] == Decimal("-9007199254740993.01")


def test_temporal_precision_and_nulls_stay_separate():
    value = raw(
        authorized_date="2026-11-01",
        authorized_at="2026-11-01T01:30:00-04:00",
        posted_date="2026-11-02",
        posted_at="2026-11-02T01:00:00+02:00",
        provider_updated_at="2026-11-03T12:34:56.123456Z",
    )
    (item,) = normalize_page(context(), [value]).accepted
    assert type(item.facts.transaction_date) is date
    assert item.times.authorized_date == date(2026, 11, 1)
    assert item.times.authorized_at == datetime(2026, 11, 1, 5, 30, tzinfo=timezone.utc)
    assert item.times.posted_date == date(2026, 11, 2)
    assert item.times.posted_at == datetime(2026, 11, 1, 23, tzinfo=timezone.utc)
    assert item.times.provider_updated_at.microsecond == 123456
    assert item.times.ingested_at != item.times.posted_at
    (absent,) = normalize_page(context(), [raw()]).accepted
    assert absent.times.authorized_date is absent.times.posted_date is None
    assert absent.times.authorized_at is absent.times.posted_at is None


@pytest.mark.parametrize(
    "change,reason",
    [
        ({"authorized_at": "2026-01-01"}, IssueCode.INVALID_TIMESTAMP),
        ({"posted_at": datetime(2026, 1, 1)}, IssueCode.INVALID_TIMESTAMP),
        ({"provider_updated_at": 0}, IssueCode.INVALID_TIMESTAMP),
        ({"authorized_date": "2026-01-01T00:00:00Z"}, IssueCode.INVALID_DATE),
        ({"currency_exponent": 0}, IssueCode.EXPONENT_MISMATCH),
        ({"currency_exponent": True}, IssueCode.EXPONENT_MISMATCH),
        ({"source_sign": None}, IssueCode.INVALID_FORMAT),
        ({"amount_unit": "unknown"}, IssueCode.INVALID_FORMAT),
    ],
)
def test_common_boundary_keeps_invalid_metadata_quarantined(change, reason):
    result = normalize_page(context(), [raw(**change)])
    assert not result.accepted and result.quarantine[0].reason == reason


def test_mock_preserves_minor_units_original_sign_and_bank_category():
    facts = SourceFacts(
        Money(8500, "USD", 2),
        "debit_positive",
        date(2026, 11, 28),
        merchant_name="Synthetic source merchant",
        provider_category="bank category",
    )
    row = ProviderTransaction(
        "acct_synthetic",
        "txn_synthetic",
        facts,
        Enrichment("available", "fingoal", "derived category"),
    )
    (item,) = normalize_mock(context(adapter="mock", environment="synthetic"), [row]).accepted
    assert item.facts == facts and item.facts.normalized().amount_minor == -8500
    assert item.facts.source_amount.amount_minor == 8500
    assert item.facts.provider_category == "bank category"


def test_enrichment_shape_does_not_change_bank_facts_or_fail_the_core():
    source = context()
    base = normalize_quiltt(source, [bank()])
    enriched = normalize_quiltt(
        source,
        [
            bank(
                remoteData={"fingoal": {"enrichment": {"response": {"category": "derived"}}}},
                normalized_category="not a bank category",
                economic_type="income",
            )
        ],
    )
    assert base == enriched and enriched.accepted[0].facts.provider_category is None


def test_scoped_keys_are_not_cross_account_tenant_or_provider_merges():
    a = context()
    b = replace(a, source=replace(a.source, tenant_id=uuid4()))
    c = replace(a, source=replace(a.source, account_id=uuid4()))
    d = replace(a, source=replace(a.source, configuration_ref="another_config"))
    keys = {normalize_quiltt(value, [bank()]).accepted[0].scoped_key for value in (a, b, c, d)}
    assert len(keys) == 4
    with pytest.raises(FinancialValidation):
        normalize_mock(a, [])
    with pytest.raises(FinancialValidation):
        normalize_quiltt(context(adapter="mock", environment="synthetic"), [])


def test_duplicates_invalid_record_and_oversized_page_never_silently_truncate():
    source = context()
    result = normalize_quiltt(source, [bank(), bank(amount=-99), bank(id="txn_other"), None])
    assert [v.external_id for v in result.accepted] == ["txn_other"]
    assert [v.reason for v in result.quarantine] == [
        IssueCode.DUPLICATE_REFERENCE,
        IssueCode.DUPLICATE_REFERENCE,
        IssueCode.INVALID_RECORD,
    ]
    large = normalize_quiltt(source, [bank(id=f"txn_{n}") for n in range(101)])
    assert not large.accepted and large.quarantine[0].reason == IssueCode.PAYLOAD_BOUNDS
    assert large.has_coverage_gap and large.history_coverage == "unknown"
    assert normalize_quiltt(source, []).history_coverage == "unknown"


def test_unknown_account_currency_and_suppressed_diagnostics():
    source = replace(context(), account_currency=None, account_exponent=None)
    row = bank(description="synthetic-description-canary")
    result = normalize_quiltt(source, [row])
    assert result.quarantine[0].reason == IssueCode.ACCOUNT_CURRENCY_UNKNOWN
    assert "synthetic-description-canary" not in repr(result)
    assert "acct_synthetic" not in repr(source)
    with pytest.raises(FinancialValidation):
        replace(source, retrieved_at=datetime(2026, 1, 1))


@pytest.mark.parametrize("value", ["2026-01-01T00:00:00Z", datetime(2026, 1, 1), 0, True])
def test_transport_never_silently_coerces_a_timestamp_to_date(value):
    with pytest.raises(ValidationError):
        q.Transaction.model_validate(bank(date=value, remoteData=None))


def test_typed_transport_and_raw_bank_adapters_agree():
    source = context()
    value = bank(remoteData=None)
    assert normalize_quiltt(source, [value]) == normalize_quiltt(
        source, [q.Transaction.model_validate(value)]
    )
    assert (
        normalize_page(source, [raw(amount="-85.00")]).accepted[0].facts.normalized().amount_minor
        == -8500
    )
    assert normalize_page(source, [raw(amount=Money(-8500, "USD", 2))]).has_coverage_gap
