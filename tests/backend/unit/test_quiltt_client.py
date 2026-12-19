import asyncio
import copy
import json
import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from email.utils import format_datetime
from uuid import uuid4

import httpx2 as httpx
import pytest
from fincopilot_api.providers import quiltt as q
from fincopilot_api.providers.contracts import ErrorCode, Support
from pydantic import SecretStr, ValidationError


def config():
    return q.QuilttConfig(reference="fixture", api_key=SecretStr("synthetic-server-secret"))


def session(**change):
    return q.ProfileSession(
        configuration_ref="fixture",
        profile_id="p_syntheticA",
        token=SecretStr("synthetic-session-secret"),
        **change,
    )


def reply(data, **options):
    return httpx.Response(
        200, headers={"Quiltt-Version": q.VERSION}, json={"data": data}, **options
    )


def transaction(identifier="txn_synthetic"):
    return {
        "id": identifier,
        "amount": -1,
        "currencyCode": "USD",
        "date": "2026-01-01",
        "entryType": "DEBIT",
        "status": "POSTED",
        "provider": "MOCK",
        "account": {"id": "acct_synthetic"},
        "remoteData": {
            "fingoal": {
                "enrichment": {
                    "timestamp": "2026-01-02T00:00:00Z",
                    "response": {"category": None, "isRecurring": None, "transactionTags": None},
                }
            }
        },
    }


def page(identifier="txn_synthetic", count=1, more=False, cursor=None):
    return {
        "profile": {"id": "p_syntheticA"},
        "transactions": {
            "count": count,
            "edges": [{"node": transaction(identifier)}] if identifier else [],
            "pageInfo": {"hasNextPage": more, "endCursor": cursor},
        },
    }


def schema():
    def scalar(name):
        return {"kind": "SCALAR", "name": name}

    return {
        "transaction": {
            "fields": [
                {"name": "timestamp", "type": {"kind": "NON_NULL", "ofType": scalar("DateTime")}},
                {
                    "name": "response",
                    "type": {"kind": "OBJECT", "name": "RemoteDataFingoalEnrichedTransaction"},
                },
            ]
        },
        "response": {
            "fields": [
                {"name": "category", "type": scalar("String")},
                {"name": "isRecurring", "type": scalar("Boolean")},
                {
                    "name": "transactionTags",
                    "type": {
                        "kind": "LIST",
                        "ofType": {"kind": "NON_NULL", "ofType": scalar("String")},
                    },
                },
            ]
        },
    }


async def test_actual_shape_schema_and_precision_unknowns():
    data = page()
    data["transactions"]["edges"][0]["node"]["future_field"] = "ignored"
    raw = json.dumps({"data": data}).replace('"amount": -1', '"amount": -9007199254740993.01')
    client = q.QuilttClient(
        config(),
        httpx.MockTransport(
            lambda request: httpx.Response(200, headers={"Quiltt-Version": q.VERSION}, content=raw)
        ),
    )
    rows = await client.transactions(session())
    assert rows[0].amount == Decimal("-9007199254740993.01")
    assert rows[0].remote_data.fingoal.enrichment.response.recurring is None
    assert rows[0].remote_data.fingoal.enrichment.response.category is None
    assert "future_field" not in rows[0].model_dump()
    await client.aclose()
    client = q.QuilttClient(config(), httpx.MockTransport(lambda _: reply(schema())))
    await client.verify_schema()
    await client.aclose()


async def test_rest_and_session_headers_are_separate_and_not_logged(caplog):
    identity = uuid4()
    calls = []

    def respond(request):
        calls.append(request)
        assert request.url.host == "api.quiltt.io" and request.url.scheme == "https"
        assert request.headers["Quiltt-Version"] == q.VERSION
        if request.method == "GET":
            assert request.headers["Authorization"] == "Bearer synthetic-server-secret"
            return httpx.Response(
                200,
                headers={"Quiltt-Version": q.VERSION},
                json={"id": "p_syntheticA", "uuid": str(identity)},
            )
        assert request.headers["Authorization"] == "Bearer synthetic-session-secret"
        return reply({"profile": {"id": "p_syntheticA"}, "accounts": []})

    caplog.set_level(logging.INFO)
    client = q.QuilttClient(config(), httpx.MockTransport(respond))
    assert (await client.get_profile(identity)).uuid == identity
    assert await client.accounts(session()) == ()
    text = repr(client) + repr(config()) + repr(session()) + caplog.text
    for private in [
        str(identity),
        "synthetic-server-secret",
        "synthetic-session-secret",
        "p_syntheticA",
    ]:
        assert private not in text
    assert len(calls) == 2
    await client.aclose()


async def test_null_and_zero_balance_are_distinct():
    data = {
        "profile": {"id": "p_syntheticA"},
        "accounts": [
            {
                "id": "acct_synthetic",
                "kind": "DEPOSITORY",
                "currencyCode": None,
                "provider": "MOCK",
                "balance": {"at": None, "available": None, "current": 0, "limit": None},
            }
        ],
    }
    client = q.QuilttClient(config(), httpx.MockTransport(lambda _: reply(data)))
    (row,) = await client.accounts(session())
    assert row.balance.current == Decimal(0) and row.balance.available is None
    assert row.currency_code is None and row.balance.at is None
    await client.aclose()


@pytest.mark.parametrize("code", [401, 403, 404, 410, 302])
async def test_nonretry_denial_and_redirect_never_forward_credentials(code):
    calls = []

    def respond(request):
        calls.append(request)
        return httpx.Response(
            code,
            headers={"Location": "https://evil.invalid/secret"},
            content=b"private-upstream-message",
        )

    client = q.QuilttClient(config(), httpx.MockTransport(respond))
    with pytest.raises(q.QuilttFailure) as error:
        await client.get_profile(uuid4())
    assert len(calls) == 1
    assert "private" not in str(error.value)
    await client.aclose()


async def test_partial_graphql_errors_never_return_partial_data():
    client = q.QuilttClient(
        config(),
        httpx.MockTransport(
            lambda _: httpx.Response(
                200,
                headers={"Quiltt-Version": q.VERSION},
                json={
                    "data": {"profile": {"id": "p_syntheticA"}, "accounts": []},
                    "errors": [{"message": "private-response-value"}],
                },
            )
        ),
    )
    with pytest.raises(q.QuilttFailure) as error:
        await client.accounts(session())
    assert error.value.code == ErrorCode.INVALID_RESPONSE
    assert "private-response" not in str(error.value)
    await client.aclose()


async def test_configuration_and_profile_scope_fail_closed_before_return():
    calls = []
    client = q.QuilttClient(
        config(),
        httpx.MockTransport(
            lambda request: (
                calls.append(request) or reply({"profile": {"id": "p_other"}, "accounts": []})
            )
        ),
    )
    foreign = session().model_copy(update={"configuration_ref": "other"})
    with pytest.raises(q.QuilttFailure) as error:
        await client.accounts(foreign)
    assert error.value.code == ErrorCode.DENIED and not calls
    with pytest.raises(q.QuilttFailure) as error:
        await client.accounts(session())
    assert error.value.code == ErrorCode.DENIED and len(calls) == 1
    await client.aclose()


@pytest.mark.parametrize("after", ["1", None])
async def test_rate_limit_retries_are_bounded_and_retry_after_respected(after):
    calls, sleeps = [], []

    def respond(request):
        calls.append(request)
        if len(calls) == 1:
            return httpx.Response(429, headers={} if after is None else {"Retry-After": after})
        return reply(page(None, count=0))

    async def sleep(delay):
        sleeps.append(delay)

    client = q.QuilttClient(config(), httpx.MockTransport(respond), sleep)
    assert await client.transactions(session()) == ()
    assert sleeps == [1 if after else 0.1] and len(calls) == 2
    await client.aclose()


@pytest.mark.parametrize("header", ["300", "invalid-private-header", "9999999999999999999"])
@pytest.mark.parametrize("status", [429, 503])
async def test_long_or_unknown_rate_delay_is_returned_without_immediate_retry(header, status):
    calls = []
    client = q.QuilttClient(
        config(),
        httpx.MockTransport(
            lambda request: (
                calls.append(request) or httpx.Response(status, headers={"Retry-After": header})
            )
        ),
    )
    with pytest.raises(q.QuilttFailure) as error:
        await client.accounts(session())
    assert error.value.code == ErrorCode.UNAVAILABLE and len(calls) == 1
    assert error.value.retry_after_seconds == (300 if header == "300" else None)
    assert error.value.transient_reason is (
        q.QuilttTransientReason.RATE_LIMITED
        if status == 429
        else q.QuilttTransientReason.SERVICE_UNAVAILABLE
    )
    assert str(error.value) == ErrorCode.UNAVAILABLE.value
    await client.aclose()


def test_http_date_retry_hint_is_bounded_and_not_rounded_down():
    header = format_datetime(datetime.now(timezone.utc) + timedelta(seconds=2), usegmt=True)
    assert q.retry_after(header) in {1, 2}
    assert q.retry_after("-1") is None


async def test_network_retry_bound_and_sanitization():
    calls = []

    def respond(request):
        calls.append(request)
        raise httpx.ConnectError("private-network-detail", request=request)

    async def sleep(_):
        pass

    client = q.QuilttClient(config(), httpx.MockTransport(respond), sleep)
    with pytest.raises(q.QuilttFailure) as error:
        await client.accounts(session())
    assert len(calls) == 3 and error.value.code == ErrorCode.UNAVAILABLE
    assert error.value.transient_reason is q.QuilttTransientReason.TRANSPORT_ERROR
    assert "private-network" not in str(error.value)
    await client.aclose()


async def test_whole_operation_deadline_includes_slow_stream(monkeypatch):
    real_timeout = asyncio.timeout
    monkeypatch.setattr(q.asyncio, "timeout", lambda _: real_timeout(0.01))

    async def respond(_):
        await asyncio.sleep(1)
        return reply({})

    client = q.QuilttClient(config(), httpx.MockTransport(respond))
    with pytest.raises(q.QuilttFailure) as error:
        await client.accounts(session())
    assert error.value.code == ErrorCode.UNAVAILABLE
    assert error.value.transient_reason is q.QuilttTransientReason.REQUEST_DEADLINE
    await client.aclose()


@pytest.mark.parametrize("last", [502, "timeout"])
async def test_final_failed_read_keeps_only_a_closed_reason(last):
    calls = []

    def respond(request):
        calls.append(request)
        if len(calls) < 3:
            return httpx.Response(429)
        if last == "timeout":
            raise httpx.ReadTimeout("private-timeout-detail", request=request)
        return httpx.Response(last, text="private-response")

    async def sleep(_):
        pass

    client = q.QuilttClient(config(), httpx.MockTransport(respond), sleep)
    with pytest.raises(q.QuilttFailure) as error:
        await client.accounts(session())
    assert len(calls) == 3
    assert error.value.transient_reason is (
        q.QuilttTransientReason.TRANSPORT_TIMEOUT
        if last == "timeout"
        else q.QuilttTransientReason.SERVICE_UNAVAILABLE
    )
    assert str(error.value) == ErrorCode.UNAVAILABLE.value
    assert "private" not in repr(vars(error.value))
    await client.aclose()


@pytest.mark.parametrize("change", ["count", "duplicate", "cursor"])
async def test_pagination_drift_duplicates_and_cycles_fail(change):
    pages = [
        page("first", count=3, more=True, cursor="opaque"),
        page("second", count=3, more=True, cursor="opaque"),
    ]
    if change == "count":
        pages[1]["transactions"]["count"] = 4
    if change == "duplicate":
        pages[1]["transactions"]["edges"][0]["node"]["id"] = "first"
    client = q.QuilttClient(config(), httpx.MockTransport(lambda _: reply(pages.pop(0))))
    with pytest.raises(q.QuilttFailure) as error:
        await client.transactions(session())
    assert error.value.code == ErrorCode.INVALID_RESPONSE
    await client.aclose()


async def test_pagination_completion_and_limit_never_return_incomplete_history():
    data = [page("first", count=2, more=True, cursor="opaque"), page("second", count=2)]
    client = q.QuilttClient(config(), httpx.MockTransport(lambda _: reply(data.pop(0))))
    assert [r.id for r in await client.transactions(session())] == ["first", "second"]
    await client.aclose()
    client = q.QuilttClient(
        config(), httpx.MockTransport(lambda _: reply(page(more=True, cursor="x")))
    )
    with pytest.raises(q.QuilttFailure) as error:
        await client.transactions(session(), max_pages=1)
    assert error.value.code == ErrorCode.UNAVAILABLE
    await client.aclose()


@pytest.mark.parametrize(
    "body,version",
    [
        ('{"data":{},"data":{}}', q.VERSION),
        ('{"data":NaN}', q.VERSION),
        ("[]", q.VERSION),
        ("not-json", q.VERSION),
        ("{}", "wrong"),
    ],
)
async def test_version_and_invalid_json_fail_closed(body, version):
    client = q.QuilttClient(
        config(),
        httpx.MockTransport(
            lambda _: httpx.Response(200, headers={"Quiltt-Version": version}, content=body)
        ),
    )
    with pytest.raises(q.QuilttFailure):
        await client.accounts(session())
    await client.aclose()


async def test_response_size_is_bounded():
    client = q.QuilttClient(
        config(),
        httpx.MockTransport(
            lambda _: httpx.Response(
                200, headers={"Quiltt-Version": q.VERSION}, content=b"x" * (q.MAX_BYTES + 1)
            )
        ),
    )
    with pytest.raises(q.QuilttFailure) as error:
        await client.accounts(session())
    assert error.value.code == ErrorCode.INVALID_RESPONSE
    await client.aclose()


async def test_schema_type_drift_and_invalid_financial_input_are_not_coerced():
    changed = schema()
    changed["response"]["fields"][1]["type"]["name"] = "String"
    client = q.QuilttClient(config(), httpx.MockTransport(lambda _: reply(changed)))
    with pytest.raises(q.QuilttFailure):
        await client.verify_schema()
    await client.aclose()
    for field, value in [
        ("amount", -1.01),
        ("amount", True),
        ("entryType", "CREDIT"),
        ("status", "NEW_STATUS"),
    ]:
        row = copy.deepcopy(transaction())
        row[field] = value
        with pytest.raises(ValidationError):
            q.Transaction.model_validate(row)


async def test_no_arbitrary_host_query_mutation_or_unsupported_operation():
    with pytest.raises(ValidationError):
        q.QuilttConfig(
            reference="fixture", api_key="synthetic-server-key", environment="production"
        )
    calls = []
    client = q.QuilttClient(config(), httpx.MockTransport(lambda request: calls.append(request)))
    for method, path, payload in [
        ("DELETE", "/v1/profiles/x", None),
        ("GET", "https://evil.invalid", None),
        ("POST", "/v1/graphql", {"query": "mutation { deleteProfile }"}),
        ("POST", "/v1/graphql", {"query": "mutation { balanceRefresh }"}),
        ("POST", "/v1/graphql", {"query": "mutation { transactionsRefresh }"}),
    ]:
        with pytest.raises(q.QuilttFailure):
            await client._request(method, path, config().api_key, payload)
    assert not calls
    assert client.capability("transactions_refresh") == Support.UNSUPPORTED
    assert client.capability("future_operation") == Support.UNKNOWN
    await client.aclose()


async def test_temporary_server_errors_retry_only_known_reads():
    calls = []

    def respond(request):
        calls.append(request)
        return httpx.Response(503) if len(calls) < 3 else reply(page(None, count=0))

    async def sleep(_):
        pass

    client = q.QuilttClient(config(), httpx.MockTransport(respond), sleep)
    assert await client.transactions(session()) == ()
    assert len(calls) == 3
    await client.aclose()


async def test_nested_data_is_immutable_and_large_import_uses_paged_api():
    data = page()
    data["transactions"]["edges"][0]["node"]["remoteData"]["fingoal"]["enrichment"]["response"][
        "transactionTags"
    ] = ["synthetic"]
    client = q.QuilttClient(config(), httpx.MockTransport(lambda _: reply(data)))
    result = await client.transaction_page(session())
    assert isinstance(result.edges, tuple)
    assert result.edges[0].node.remote_data.fingoal.enrichment.response.tags == ("synthetic",)
    with pytest.raises(ValidationError):
        result.edges[0].node.amount = Decimal(0)
    with pytest.raises(q.QuilttFailure) as error:
        await client.transactions(session(), max_pages=81)
    assert error.value.code == ErrorCode.INVALID_REQUEST
    await client.aclose()


def origin_payload(operation, provider):
    profile = {"id": "p_syntheticA"}
    if operation == "connector":
        return {
            "profile": profile,
            "connections": [{"id": "conn_synthetic", "provider": provider, "status": "SYNCED"}],
            "accounts": [
                {
                    "id": "acct_synthetic",
                    "kind": "CHECKING",
                    "currencyCode": "USD",
                    "provider": provider,
                    "connection": {"id": "conn_synthetic"},
                }
            ],
        }
    if operation == "accounts":
        return {
            "profile": profile,
            "accounts": [
                {
                    "id": "acct_synthetic",
                    "kind": "CHECKING",
                    "currencyCode": "USD",
                    "provider": provider,
                    "balance": None,
                }
            ],
        }
    row = transaction()
    row["provider"] = provider
    if operation == "enrichment":
        return {"profile": profile, "transaction": row}
    result = page()
    result["transactions"]["edges"] = [{"node": row}]
    return result


async def origin_read(client, operation):
    if operation == "connector":
        return await client.connector_snapshot(session())
    if operation == "accounts":
        return await client.accounts(session())
    if operation == "bank":
        return await client.bank_transaction_page(session())
    if operation == "transactions":
        return await client.transaction_page(session())
    await client.verify_schema()
    return await client.enrichment_transaction(session(), "txn_synthetic")


def approval(origin, tenant=None, reference="fixture"):
    from uuid import uuid4

    if origin not in ("MX", "FINICITY"):
        return None
    return dict(
        tenant_id=tenant or uuid4(),
        configuration_id=uuid4(),
        reference=reference,
        environment_id="env_synthetic",
        connector_id="synthetic",
        origin=origin,
        schema_sha256=q.SCHEMA_SHA256,
        dashboard_rechecked=True,
        rights_confirmed=True,
        no_charge_confirmed=True,
        mx_enrichment=False,
    )


def origin_client(expected, data):
    def respond(request):
        query = json.loads(request.content)["query"]
        return reply(schema() if query == q.SCHEMA else data)

    return q.QuilttClient(
        q.QuilttConfig(
            reference="fixture",
            api_key=SecretStr("synthetic-server-secret"),
            expected_connectivity_origin=expected,
            reviewed_sandbox=approval(expected),
        ),
        httpx.MockTransport(respond),
    )


def test_connectivity_origin_is_a_protected_closed_configuration_with_mock_default():
    assert config().expected_connectivity_origin == "MOCK"
    assert (
        q.QuilttConfig(
            reference="fixture",
            api_key=SecretStr("synthetic-server-secret"),
            expected_connectivity_origin="PLAID",
        ).expected_connectivity_origin
        == "PLAID"
    )
    for value in ("plaid", "mock", "FOREIGN", "", None, True, ["MOCK", "PLAID"]):
        with pytest.raises(ValidationError):
            q.QuilttConfig(
                reference="fixture",
                api_key=SecretStr("synthetic-server-secret"),
                expected_connectivity_origin=value,
            )
    with pytest.raises(ValidationError):
        q.QuilttClient(config().model_copy(update={"expected_connectivity_origin": "FOREIGN"}))


@pytest.mark.parametrize("expected", ["MOCK", "PLAID", "MX", "FINICITY"])
@pytest.mark.parametrize(
    "operation", ["connector", "accounts", "bank", "transactions", "enrichment"]
)
async def test_each_financial_reader_accepts_only_its_explicit_configured_origin(
    expected, operation
):
    client = origin_client(expected, origin_payload(operation, expected))
    try:
        result = await origin_read(client, operation)
        assert result is not None
    finally:
        await client.aclose()


@pytest.mark.parametrize(
    "expected,wire",
    [
        ("MOCK", "PLAID"),
        ("PLAID", "MOCK"),
        ("PLAID", "UNKNOWN"),
        ("MOCK", None),
        ("MX", "FINICITY"),
        ("FINICITY", "MX"),
        ("MX", "MOCK"),
        ("FINICITY", "PLAID"),
    ],
)
@pytest.mark.parametrize(
    "operation", ["connector", "accounts", "bank", "transactions", "enrichment"]
)
async def test_foreign_or_unknown_origin_never_reaches_any_reader(expected, wire, operation):
    client = origin_client(expected, origin_payload(operation, wire))
    try:
        with pytest.raises(q.QuilttFailure) as error:
            await origin_read(client, operation)
        assert error.value.code in {ErrorCode.DENIED, ErrorCode.INVALID_RESPONSE}
        assert "synthetic" not in str(error.value)
        assert "PLAID" not in str(error.value) and "MOCK" not in str(error.value)
    finally:
        await client.aclose()


@pytest.mark.parametrize(
    "operation", ["connector_connection", "connector_account", "accounts", "bank", "transactions"]
)
async def test_mixed_whole_profile_results_are_rejected_before_returning_financial_data(operation):
    method = "connector" if operation.startswith("connector") else operation
    data = origin_payload(method, "PLAID")
    if method == "connector":
        collection = data["connections" if operation == "connector_connection" else "accounts"]
        foreign = copy.deepcopy(collection[0])
        foreign["id"] += "Other"
    elif method == "accounts":
        collection = data["accounts"]
        foreign = copy.deepcopy(collection[0])
        foreign["id"] += "Other"
    else:
        collection = data["transactions"]["edges"]
        foreign = copy.deepcopy(collection[0])
        foreign["node"]["id"] += "Other"
    (foreign["node"] if "node" in foreign else foreign)["provider"] = "MOCK"
    collection.append(foreign)
    client = origin_client("PLAID", data)
    try:
        with pytest.raises(q.QuilttFailure):
            await origin_read(client, method)
    finally:
        await client.aclose()


async def test_raw_bank_origin_check_does_not_import_or_validate_embedded_enrichment():
    data = origin_payload("bank", "PLAID")
    data["transactions"]["edges"][0]["node"]["remoteData"] = {"fingoal": "malformed"}
    client = origin_client("PLAID", data)
    try:
        result = await client.bank_transaction_page(session())
        assert result.rows[0]["provider"] == "PLAID"
    finally:
        await client.aclose()
