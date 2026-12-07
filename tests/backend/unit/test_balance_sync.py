"""Golden exact balance semantics; source record time never means ingestion time."""

from datetime import datetime, timezone
from decimal import Decimal, localcontext
from uuid import uuid4

import pytest
from fincopilot_api.balance_sync import BalanceScope, normalize
from fincopilot_api.providers.contracts import ProviderBalance
from fincopilot_api.providers.quiltt import Account
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.models import BalanceInput
from fincopilot_financial_domain.money import Money


def scope(kind="checking", currency="USD", exponent=2, adapter="quiltt"):
    return BalanceScope(
        tenant=uuid4(),
        binding=uuid4(),
        adapter=adapter,
        environment="sandbox" if adapter == "quiltt" else "synthetic",
        configuration_ref="synthetic",
        profile_id="p_synthetic",
        proof={},
        inventory=({"connection": "conn_synthetic", "account": "acct_synthetic"},),
        accounts=(
            {
                "id": uuid4(),
                "external_id": "acct_synthetic",
                "currency": currency,
                "exponent": exponent,
                "account_type": kind,
            },
        ),
    )


def account(
    kind="DEPOSITORY",
    current="123.45",
    available=None,
    limit=None,
    at=None,
    currency="USD",
    identity="bal_synthetic",
):
    return Account.model_validate(
        {
            "id": "acct_synthetic",
            "kind": kind,
            "currencyCode": currency,
            "provider": "MOCK",
            "balance": {
                "id": identity,
                "source": "REFRESH",
                "at": at,
                "current": Decimal(current) if current is not None else None,
                "available": Decimal(available) if available is not None else None,
                "limit": Decimal(limit) if limit is not None else None,
            },
        }
    )


@pytest.mark.parametrize("kind,wire", [("credit_card", "CREDIT"), ("loan", "LOAN")])
@pytest.mark.parametrize(
    "value,expected", [("-2134.34", "213434"), ("15.05", "-1505"), ("0", "0"), (None, None)]
)
def test_debt_positive_overpayment_and_unknown(kind, wire, value, expected):
    (row,) = normalize(scope(kind), (account(wire, value, "12665.66", "-15000"),))
    assert row["current_minor"] == expected
    assert row["available_minor"] is None
    assert row["available_credit_minor"] == ("1266566" if kind == "credit_card" else None)
    assert row["credit_limit_minor"] == ("1500000" if kind == "credit_card" else None)
    assert (
        row["raw_values"]["current"] == str(int(Decimal(value) * 100))
        if value is not None
        else row["raw_values"]["current"] is None
    )


def test_exact_large_eur_and_decimal_context_independent():
    with localcontext() as context:
        context.prec = 3
        (row,) = normalize(
            scope(currency="EUR"),
            (account(current="90071992547409.93", available="0", currency="EUR"),),
        )
    assert row["current_minor"] == "9007199254740993" and row["available_minor"] == "0"
    assert row["observed_at"] is None


def test_timestamp_record_identity_and_fingerprint_without_bank_id():
    selected = scope()
    observed = datetime(2026, 12, 1, tzinfo=timezone.utc)
    (a,) = normalize(selected, (account(at=observed, identity=None),))
    (b,) = normalize(selected, (account(at=observed, identity=None),))
    assert a == b and a["observed_at"] == observed.isoformat()
    assert normalize(selected, ())[0:] == []


@pytest.mark.parametrize(
    "selected,row",
    [
        (scope(), account(current="1.001")),
        (scope(), account(currency="EUR")),
        (scope(exponent=3), account()),
        (scope(kind="credit_card"), account()),
        (scope(kind="credit_card"), account("CREDIT", current="-92233720368547758.08")),
    ],
)
def test_unverified_or_inexact_facts_fail_closed(selected, row):
    with pytest.raises(FinancialValidation):
        normalize(selected, (row,))


def test_missing_balance_does_not_become_zero_and_duplicates_reject():
    row = account().model_copy(update={"balance": None})
    (data,) = normalize(scope(), (row,))
    assert data["current_minor"] is data["available_minor"] is data["observed_at"] is None
    with pytest.raises(FinancialValidation):
        normalize(scope(), (row, row))


def test_mock_is_minor_units_not_scaled_twice():
    (row,) = normalize(
        scope(adapter="mock"),
        (
            ProviderBalance(
                "acct_synthetic", "synthetic", BalanceInput(Money(9007199254740993, "USD", 2), None)
            ),
        ),
    )
    assert row["current_minor"] == "9007199254740993" and row["observed_at"] is None


def test_unknown_canonical_type_preserves_raw_without_inventing_cash_or_debt():
    (row,) = normalize(
        scope(kind="other"), (account("FUTURE_KIND", current="123.45", available="1", limit="5"),)
    )
    assert all(
        row[key] is None
        for key in (
            "current_minor",
            "available_minor",
            "credit_limit_minor",
            "available_credit_minor",
        )
    )
    assert row["raw_values"] == {"current": "12345", "available": "100", "limit": "500"}


@pytest.mark.parametrize("limit", ["15000", "-15000", "0", None])
def test_credit_capacity_magnitude_preserves_original_sign(limit):
    (row,) = normalize(scope("credit_card"), (account("CREDIT", limit=limit),))
    assert row["credit_limit_minor"] == (
        str(abs(int(Decimal(limit) * 100))) if limit is not None else None
    )
    assert row["raw_values"]["limit"] == (
        str(int(Decimal(limit) * 100)) if limit is not None else None
    )


@pytest.mark.parametrize("expanded", [False, True])
async def test_server_balance_reader_exact_fields_and_inventory_before_facts(expanded):
    import json

    import httpx2 as httpx
    from fincopilot_api.providers import quiltt as q
    from fincopilot_api.providers.sync_pages import QuilttBalanceReader
    from fincopilot_api.worker.store import TerminalFailure
    from pydantic import SecretStr

    selected = scope()
    queries = []

    def respond(request):
        assert request.headers["Authorization"].startswith("Basic ")
        query = json.loads(request.content)["query"]
        queries.append(query)
        if query == q.CONNECTOR:
            data = {
                "profile": {"id": selected.profile_id},
                "connections": [{"id": "conn_synthetic", "provider": "MOCK", "status": "SYNCED"}],
                "accounts": [
                    {
                        "id": "acct_other" if expanded else "acct_synthetic",
                        "kind": "DEPOSITORY",
                        "currencyCode": "USD",
                        "provider": "MOCK",
                        "connection": {"id": "conn_synthetic"},
                    }
                ],
            }
        else:
            assert query == q.ACCOUNTS and "remoteData" not in query
            data = {
                "profile": {"id": selected.profile_id},
                "accounts": [
                    {
                        "id": "acct_synthetic",
                        "kind": "DEPOSITORY",
                        "currencyCode": "USD",
                        "provider": "MOCK",
                        "balance": {
                            "id": "bal_synthetic",
                            "source": "SYNC",
                            "at": None,
                            "current": 123.45,
                            "available": None,
                            "limit": None,
                        },
                    }
                ],
            }
        return httpx.Response(200, headers={"Quiltt-Version": q.VERSION}, json={"data": data})

    client = q.QuilttClient(
        q.QuilttConfig(reference="synthetic", api_key=SecretStr("synthetic-server-secret")),
        httpx.MockTransport(respond),
    )
    try:
        reader = QuilttBalanceReader(
            client, q.ServerProfile(configuration_ref="synthetic", profile_id=selected.profile_id)
        )
        if expanded:
            with pytest.raises(TerminalFailure):
                await reader.fetch(selected)
            assert queries == [q.CONNECTOR]
        else:
            rows = await reader.fetch(selected)
            assert normalize(selected, rows)[0]["current_minor"] == "12345" and queries == [
                q.CONNECTOR,
                q.ACCOUNTS,
            ]
    finally:
        await client.aclose()
