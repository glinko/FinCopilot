"""Selected FinGoal contract, unknowns, source correlation and read-only transport."""

from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import httpx2 as httpx
import pytest
from fincopilot_api.enrichment import (
    EnrichmentResult,
    EnrichmentScope,
    observed,
    profile_insights,
    validate_result,
)
from fincopilot_api.providers import quiltt as q
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.sync_pages import QuilttEnrichmentReader
from fincopilot_api.worker.store import TerminalFailure
from fincopilot_financial_domain.errors import FinancialConflict, FinancialValidation
from test_quiltt_client import config, reply, schema, transaction


def scope():
    return EnrichmentScope(
        tenant=uuid4(),
        binding=uuid4(),
        adapter="quiltt",
        environment="sandbox",
        configuration_ref="fixture",
        profile_id="p_syntheticA",
        external_id="txn_synthetic",
        external_account_id="acct_synthetic",
        transaction=uuid4(),
        canonical=uuid4(),
        source_revision=1,
        canonical_revision=1,
        route_revision=1,
        facts={
            "amount_minor": "-100",
            "currency": "USD",
            "currency_exponent": 2,
            "transaction_date": "2026-01-01",
            "status": "posted",
        },
        inventory=({"connection": "conn_synthetic", "account": "acct_synthetic"},),
        proof={},
    )


@pytest.mark.parametrize(
    "recurring,tags,expected",
    [(None, None, "partial"), (False, [], "complete"), (True, ["synthetic tag"], "complete")],
)
def test_selected_fields_and_false_vs_unknown(recurring, tags, expected):
    row = transaction()
    response = row["remoteData"]["fingoal"]["enrichment"]["response"]
    response.update(
        category="Synthetic category",
        isRecurring=recurring,
        transactionTags=tags,
        confidence=1,
        merchantName="unselected",
    )
    result = observed(scope(), q.Transaction.model_validate(row))
    assert result.status == expected and result.recurring is recurring
    assert "confidence" not in result.model_dump() and "merchantName" not in result.model_dump()


@pytest.mark.parametrize("missing", ["record", "remote", "wrapper", "response"])
def test_pending_keeps_unknowns_and_actual_wrapper_time(missing):
    row = transaction()
    if missing == "remote":
        row["remoteData"] = None
    if missing == "wrapper":
        row["remoteData"]["fingoal"] = None
    if missing == "response":
        row["remoteData"]["fingoal"]["enrichment"]["response"] = None
    result = observed(scope(), None if missing == "record" else q.Transaction.model_validate(row))
    assert result.status == "pending" and result.tags is result.category is result.recurring is None
    assert (result.observed_at is not None) == (missing == "response")


@pytest.mark.parametrize("change", ["amount", "date", "currency", "account", "identity"])
def test_source_bank_correlation(change):
    row = transaction()
    if change == "amount":
        row["amount"] = Decimal("-2")
    if change == "date":
        row["date"] = "2026-01-02"
    if change == "currency":
        row["currencyCode"] = "EUR"
    if change == "account":
        row["account"]["id"] = "acct_foreign"
    if change == "identity":
        row["id"] = "txn_foreign"
    with pytest.raises(FinancialConflict):
        observed(scope(), q.Transaction.model_validate(row))


@pytest.mark.parametrize(
    "result",
    [
        EnrichmentResult(status="complete", category="x"),
        EnrichmentResult(status="failed", category="x"),
        EnrichmentResult(
            status="partial", category="bad\ntext", observed_at=datetime.now(timezone.utc)
        ),
        EnrichmentResult(
            status="partial",
            category="x",
            recurring=False,
            tags=(),
            observed_at=datetime.now(timezone.utc),
        ),
    ],
)
def test_invalid_or_fabricated_coverage_rejects(result):
    with pytest.raises(FinancialValidation):
        validate_result(result)


@pytest.mark.parametrize("mode", ["available", "unsupported", "expanded", "malformed"])
async def test_actual_selected_read_contract_and_profile_fence(mode):
    selected = scope()
    queries = []

    def respond(request):
        import json

        payload = json.loads(request.content)
        query = payload["query"]
        queries.append(query)
        assert request.method == "POST" and str(request.url) == "https://api.quiltt.io/v1/graphql"
        if query == q.CONNECTOR:
            assert request.headers["Authorization"].startswith("Basic ")
            data = {
                "profile": {"id": selected.profile_id},
                "connections": [{"id": "conn_synthetic", "provider": "MOCK", "status": "SYNCED"}],
                "accounts": [
                    {
                        "id": "acct_foreign" if mode == "expanded" else "acct_synthetic",
                        "kind": "DEPOSITORY",
                        "currencyCode": "USD",
                        "provider": "MOCK",
                        "connection": {"id": "conn_synthetic"},
                    }
                ],
            }
        elif query == q.SCHEMA:
            assert request.headers["Authorization"].startswith("Bearer ")
            if mode == "malformed":
                return httpx.Response(200, headers={"Quiltt-Version": q.VERSION}, content=b"{")
            data = schema() if mode != "unsupported" else {"transaction": None, "response": None}
        else:
            assert query == q.ENRICHMENT_TRANSACTION and payload["variables"] == {
                "id": selected.external_id
            }
            assert (
                "profile {id}" in query
                and "insights" not in query.lower()
                and "confidence" not in query.lower()
            )
            assert request.headers["Authorization"].startswith("Basic ")
            data = {"profile": {"id": selected.profile_id}, "transaction": transaction()}
        return reply(data)

    client = q.QuilttClient(config(), httpx.MockTransport(respond))
    try:
        reader = QuilttEnrichmentReader(
            client, q.ServerProfile(configuration_ref="fixture", profile_id=selected.profile_id)
        )
        if mode == "expanded":
            with pytest.raises(TerminalFailure):
                await reader.fetch(selected)
            assert queries == [q.CONNECTOR]
        elif mode == "malformed":
            with pytest.raises(ProviderError) as invalid:
                await reader.fetch(selected)
            assert invalid.value.code == ErrorCode.INVALID_RESPONSE
            assert queries == [q.CONNECTOR, q.SCHEMA]
        elif mode == "unsupported":
            result = await reader.fetch(selected)
            assert result.status == "unsupported" and queries == [q.CONNECTOR, q.SCHEMA]
        else:
            row = await reader.fetch(selected)
            assert isinstance(row, q.Transaction) and observed(selected, row).status == "partial"
            assert queries == [q.CONNECTOR, q.SCHEMA, q.ENRICHMENT_TRANSACTION]
    finally:
        await client.aclose()


def test_profile_insights_have_no_unverified_collection_path():
    with pytest.raises(ProviderError):
        profile_insights()


@pytest.mark.parametrize(
    "mode",
    [
        "not_found",
        "outage",
        "wrong_path",
        "missing_key",
        "foreign_profile",
        "mixed",
        "partial_data",
    ],
)
async def test_only_exact_scoped_not_found_is_denial(mode):
    selected = scope()

    def respond(request):
        import json

        if json.loads(request.content)["query"] == q.SCHEMA:
            return reply(schema())
        error = {"path": ["transaction"], "extensions": {"code": "NOT_FOUND"}}
        data = {"profile": {"id": selected.profile_id}, "transaction": None}
        errors = [error]
        if mode == "outage":
            error["extensions"]["code"] = "UNAVAILABLE"
        if mode == "wrong_path":
            error["path"] = ["profile"]
        if mode == "missing_key":
            data.pop("transaction")
        if mode == "foreign_profile":
            data["profile"]["id"] = "p_foreign"
        if mode == "mixed":
            errors.append({"path": ["transaction"], "extensions": {"code": "UNAVAILABLE"}})
        if mode == "partial_data":
            data["transaction"] = transaction()
        return httpx.Response(
            200, headers={"Quiltt-Version": q.VERSION}, json={"data": data, "errors": errors}
        )

    client = q.QuilttClient(config(), httpx.MockTransport(respond))
    try:
        await client.verify_schema()
        with pytest.raises(ProviderError) as failure:
            await client.enrichment_transaction(
                q.ServerProfile(configuration_ref="fixture", profile_id=selected.profile_id),
                selected.external_id,
            )
        assert failure.value.code == (
            ErrorCode.DENIED if mode == "not_found" else ErrorCode.INVALID_RESPONSE
        )
    finally:
        await client.aclose()
