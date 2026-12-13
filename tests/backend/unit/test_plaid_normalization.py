"""Direct Plaid source facts stay exact, scoped and separate from derived decisions."""

from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal, localcontext
from uuid import uuid4

import pytest
from fincopilot_api.providers.plaid import VERSION, RemovedTransaction, Transaction
from fincopilot_api.providers.plaid_normalization import normalize_plaid
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.normalization import (
    RULE_VERSION,
    IssueCode,
    NormalizationContext,
    SourceScope,
)


def context(currency="USD"):
    return NormalizationContext(
        SourceScope(
            uuid4(),
            uuid4(),
            uuid4(),
            uuid4(),
            uuid4(),
            "plaid",
            "sandbox",
            "owned_test",
            "account-test",
        ),
        currency,
        2,
        datetime(2026, 12, 13, 12, tzinfo=timezone.utc),
    )


def bank(**changes):
    return {
        "transaction_id": "transaction-test",
        "account_id": "account-test",
        "amount": Decimal("85.01"),
        "iso_currency_code": "USD",
        "unofficial_currency_code": None,
        "date": "2026-12-10",
        "authorized_date": "2026-12-09",
        "datetime": "2026-12-10T15:00:00-05:00",
        "authorized_datetime": "2026-12-09T14:30:00-05:00",
        "pending": False,
        "pending_transaction_id": "prior-pending-test",
        "name": "SYNTHETIC BANK DESCRIPTION",
        **changes,
    }


@pytest.mark.parametrize(
    "amount,source_minor,canonical_minor,direction",
    [
        (Decimal("85.01"), 8501, -8501, "debit"),
        (Decimal("-85.01"), -8501, 8501, "credit"),
        (0, 0, 0, None),
        (Decimal("-0.00"), 0, 0, None),
        (Decimal("90071992547409.93"), 9007199254740993, -9007199254740993, "debit"),
    ],
)
@pytest.mark.parametrize("currency", ["USD", "EUR"])
def test_golden_exact_debit_positive_money_without_rounding(
    amount, source_minor, canonical_minor, direction, currency
):
    source = context(currency)
    with localcontext() as decimal_context:
        decimal_context.prec = 2
        result = normalize_plaid(source, [bank(amount=amount, iso_currency_code=currency)])
    assert not result.quarantine
    (item,) = result.accepted
    assert item.facts.source_sign == "debit_positive"
    assert item.facts.source_amount.to_json() == {
        "amount_minor": str(source_minor),
        "currency": currency,
        "currency_exponent": 2,
    }
    assert item.facts.normalized().amount_minor == canonical_minor
    assert item.entry_type == direction
    assert item.source_schema_version == f"plaid/{VERSION}/transactions-sync-v1"
    assert item.rule_version == RULE_VERSION and item.upstream_provider == "PLAID"
    assert item.facts.merchant_name is item.facts.provider_category is None


@pytest.mark.parametrize(
    "amount",
    [
        1.25,
        "1.25",
        True,
        None,
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("0.001"),
        Decimal("92233720368547758.08"),
        Decimal("1E100"),
        1 << 300,
    ],
)
def test_invalid_or_inexact_wire_amount_is_quarantined(amount):
    result = normalize_plaid(context(), [bank(amount=amount)])
    assert not result.accepted
    assert result.quarantine[0].reason == IssueCode.INVALID_AMOUNT


@pytest.mark.parametrize(
    "changes,reason",
    [
        ({"iso_currency_code": None}, IssueCode.MISSING_CURRENCY),
        ({"iso_currency_code": "JPY"}, IssueCode.UNSUPPORTED_CURRENCY),
        ({"iso_currency_code": "usd"}, IssueCode.UNSUPPORTED_CURRENCY),
        ({"iso_currency_code": True}, IssueCode.UNSUPPORTED_CURRENCY),
        ({"unofficial_currency_code": "BTC"}, IssueCode.UNSUPPORTED_CURRENCY),
        ({"unofficial_currency_code": "USD"}, IssueCode.UNSUPPORTED_CURRENCY),
        ({"unofficial_currency_code": ""}, IssueCode.UNSUPPORTED_CURRENCY),
        ({"account_id": "another-account"}, IssueCode.ACCOUNT_MISMATCH),
        ({"transaction_id": ""}, IssueCode.INVALID_REFERENCE),
        ({"pending": None}, IssueCode.INVALID_STATUS),
        ({"pending": "false"}, IssueCode.INVALID_STATUS),
        ({"pending": 0}, IssueCode.INVALID_STATUS),
        ({"date": "2026-12-10T00:00:00Z"}, IssueCode.INVALID_DATE),
        ({"authorized_date": "2026-02-30"}, IssueCode.INVALID_DATE),
        ({"datetime": "2026-12-10T12:00:00"}, IssueCode.INVALID_TIMESTAMP),
        ({"authorized_datetime": "invalid"}, IssueCode.INVALID_TIMESTAMP),
    ],
)
def test_bad_source_fields_are_explicitly_quarantined_without_account_fallback(changes, reason):
    result = normalize_plaid(context(), [bank(**changes)])
    assert not result.accepted and result.quarantine[0].reason == reason


def test_authorization_posting_and_observation_times_are_distinct_source_fields():
    source = context()
    (item,) = normalize_plaid(source, [bank()]).accepted
    assert item.facts.transaction_date == date(2026, 12, 10)
    assert item.times.authorized_date == date(2026, 12, 9)
    assert item.times.posted_date == date(2026, 12, 10)
    assert item.times.authorized_at == datetime(2026, 12, 9, 19, 30, tzinfo=timezone.utc)
    assert item.times.posted_at == datetime(2026, 12, 10, 20, tzinfo=timezone.utc)
    assert item.times.ingested_at == source.retrieved_at
    assert item.times.provider_updated_at is None
    (pending,) = normalize_plaid(source, [bank(pending=True)]).accepted
    assert pending.facts.status == "pending" and pending.facts.transaction_date == date(
        2026, 12, 10
    )
    assert pending.times.posted_date is pending.times.posted_at is None
    (unknown_authorization,) = normalize_plaid(
        source, [bank(authorized_date=None, authorized_datetime=None)]
    ).accepted
    assert (
        unknown_authorization.times.authorized_date
        is unknown_authorization.times.authorized_at
        is None
    )


def test_enrichment_merchant_and_manual_decisions_never_supply_bank_facts():
    source = context()
    row = bank()
    original = dict(row)
    enriched = bank(
        merchant_name="ENRICHED MERCHANT",
        category=["NOT A BANK CATEGORY"],
        personal_finance_category={"primary": "INCOME"},
        remoteData={"fingoal": {"category": "derived"}},
        user_confirmed_category="manual expense",
        business_purpose="manual",
        ownership="individual",
    )
    assert normalize_plaid(source, [row]) == normalize_plaid(source, [enriched])
    assert row == original
    (item,) = normalize_plaid(source, [enriched]).accepted
    assert item.description == "SYNTHETIC BANK DESCRIPTION"
    assert item.facts.merchant_name is item.facts.provider_category is None
    assert not hasattr(item, "ownership") and not hasattr(item, "tax_treatment")


def test_typed_and_raw_transport_match_and_pending_reference_is_only_a_candidate():
    source = context()
    row = bank()
    typed = Transaction.model_validate(row)
    assert normalize_plaid(source, [typed]) == normalize_plaid(source, [row])
    assert typed.pending_transaction_id == "prior-pending-test"
    (item,) = normalize_plaid(source, [typed]).accepted
    assert item.external_id == "transaction-test"
    assert item.external_id != typed.pending_transaction_id
    unofficial = Transaction.model_validate(
        bank(iso_currency_code=None, unofficial_currency_code="BTC")
    )
    assert (
        normalize_plaid(source, [unofficial]).quarantine[0].reason == IssueCode.UNSUPPORTED_CURRENCY
    )


def test_namespaces_and_canonical_accounts_are_not_heuristically_merged():
    source = context()
    variants = [source] + [
        replace(source, source=replace(source.source, **{field: uuid4()}))
        for field in ("tenant_id", "namespace_id", "connection_id", "account_id")
    ]
    variants.append(
        replace(source, source=replace(source.source, configuration_ref="other_config"))
    )
    assert len({normalize_plaid(value, [bank()]).accepted[0].scoped_key for value in variants}) == 6
    for adapter, environment in [
        ("quiltt", "sandbox"),
        ("mock", "synthetic"),
        ("plaid", "synthetic"),
    ]:
        with pytest.raises(FinancialValidation, match="scope mismatch"):
            normalize_plaid(
                replace(
                    source, source=replace(source.source, adapter=adapter, environment=environment)
                ),
                [],
            )


def test_bounded_chunks_do_not_prove_complete_history_or_delete_missing_records():
    source = context()
    for rows in [None, iter([bank()]), [bank(transaction_id=f"tx-{n}") for n in range(101)]]:
        result = normalize_plaid(source, rows)
        assert not result.accepted and result.quarantine[0].reason == IssueCode.PAYLOAD_BOUNDS
    duplicate = normalize_plaid(source, [bank(), bank(amount=Decimal("1")), None])
    assert not duplicate.accepted
    assert [item.reason for item in duplicate.quarantine] == [
        IssueCode.DUPLICATE_REFERENCE,
        IssueCode.DUPLICATE_REFERENCE,
        IssueCode.INVALID_RECORD,
    ]
    assert normalize_plaid(source, []).history_coverage == "unknown"
    assert normalize_plaid(source, [bank()]).history_coverage == "unknown"
    removal = RemovedTransaction(transaction_id="transaction-test", account_id="account-test")
    assert normalize_plaid(source, [removal]).quarantine[0].reason == IssueCode.INVALID_RECORD


def test_unknown_account_currency_and_private_repr_do_not_invent_facts_or_leak_payload():
    source = context()
    unknown = replace(source, account_currency=None, account_exponent=None)
    result = normalize_plaid(unknown, [bank(name="PRIVATE-DESCRIPTION-CANARY")])
    assert not result.accepted and result.quarantine[0].reason == IssueCode.ACCOUNT_CURRENCY_UNKNOWN
    assert "PRIVATE-DESCRIPTION-CANARY" not in repr(result)
    assert "account-test" not in repr(source)
    assert (
        normalize_plaid(context("EUR"), [bank()]).quarantine[0].reason
        == IssueCode.CURRENCY_MISMATCH
    )
