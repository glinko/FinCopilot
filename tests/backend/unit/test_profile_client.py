"""Offline contracts; no real Profile or token is created by these tests."""

import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx2 as httpx
import pytest
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.profile_client import QuilttProfileClient, SessionInvalid
from fincopilot_api.providers.profiles import ProfileRegistry
from fincopilot_api.providers.quiltt import VERSION, ProfileReceipt, QuilttConfig
from pydantic import SecretStr

KEY = "synthetic-api-canary-123456789"
TOKEN = "synthetic-session-canary-987654321"
ENV = "env_Synthetic"


async def test_real_auth_header_contract_missing_header_allowed_conflict_denied():
    async def missing(request):
        return httpx.Response(200, json=environment())

    port = client(missing)
    await port.verify_environment()
    await port.aclose()


async def test_known_session_http401_is_invalidity_proof_not_successful_profile_deletion():
    receipt = ProfileReceipt(id="p_Synthetic", uuid=uuid4())

    def handler(request):
        return httpx.Response(401)

    port = client(handler)
    session = port._session(token(receipt), receipt)
    with pytest.raises(SessionInvalid):
        await port.revoke(session)
    await port.aclose()


async def test_auth_conflicting_header_is_rejected_even_with_expected_body():
    async def conflicting(request):
        return httpx.Response(200, json=environment(), headers={"Quiltt-Version": "2025-01-01"})

    port = client(conflicting)
    with pytest.raises(ProviderError):
        await port.verify_environment()
    await port.aclose()


def reply(value, status=200):
    return httpx.Response(status, json=value, headers={"Quiltt-Version": VERSION})


def environment(mode="SANDBOX", identity=ENV):
    return {"apiVersion": VERSION, "environment": {"id": identity, "mode": mode}}


def token(receipt, **changes):
    expires = (datetime.now(timezone.utc) + timedelta(hours=1)).replace(microsecond=0)
    return {
        "token": TOKEN,
        "userId": receipt.id,
        "userUuid": str(receipt.uuid),
        "environmentId": ENV,
        "expiration": int(expires.timestamp()),
        "expiresAt": expires.isoformat(),
        **changes,
    }


def client(handler):
    return QuilttProfileClient(
        QuilttConfig(reference="profile_fixture", api_key=SecretStr(KEY)),
        ENV,
        httpx.MockTransport(handler),
    )


async def test_exact_identity_minimal_creation_and_explicit_session(caplog):
    receipt = ProfileReceipt(id="p_Synthetic", uuid=uuid4())
    calls = []
    session_value = token(receipt)

    def handler(request):
        calls.append(request)
        assert request.url.scheme == "https"
        assert request.headers["Quiltt-Version"] == VERSION
        if request.url.path == "/v1/introspect/api_key":
            return reply(environment())
        if request.url.path == "/v1/profiles":
            assert json.loads(request.content) == {"uuid": str(receipt.uuid)}
            return reply({"id": receipt.id, "uuid": str(receipt.uuid), "added": True}, 201)
        if request.url.path.startswith("/v1/profiles/"):
            return reply({"id": receipt.id, "uuid": str(receipt.uuid)})
        if request.url.path == "/v1/users/sessions":
            assert json.loads(request.content) == {"userId": receipt.id}
            return reply(session_value, 201)
        if request.url.path == "/v1/introspect/session_token":
            assert request.headers["Authorization"] == "Bearer " + TOKEN
            return reply(session_value)
        assert request.method == "DELETE" and request.url.path == "/v1/users/session"
        return httpx.Response(204)

    port = client(handler)
    assert await port.create(receipt.uuid) == receipt
    assert await port.get(receipt.uuid) == receipt
    session = await port.issue(receipt)
    await port.check(session)
    await port.revoke(session)
    assert session.expires_at.timestamp() == session.expiration
    assert TOKEN not in str(session) + repr(session)
    assert KEY not in repr(port) + repr(port.config)
    assert all(value not in caplog.text for value in (KEY, TOKEN, receipt.id, str(receipt.uuid)))
    assert sum(r.url.path == "/v1/profiles" for r in calls) == 1
    await port.aclose()


@pytest.mark.parametrize(
    "mode,identity", [("PRODUCTION", ENV), ("SANDBOX", "env_Other"), (None, ENV)]
)
async def test_environment_mismatch_prevents_mutation(mode, identity):
    calls = []

    def handler(request):
        calls.append(request)
        return reply(environment(mode, identity))

    with pytest.raises(ProviderError) as failed:
        await client(handler).create(uuid4())
    assert failed.value.code == ErrorCode.DENIED
    assert len(calls) == 1 and calls[0].url.path == "/v1/introspect/api_key"


@pytest.mark.parametrize("status", [301, 401, 403, 404, 410, 429, 500, 503])
async def test_failed_creation_has_one_attempt_and_closed_error(status):
    posts = []

    def handler(request):
        if request.url.path == "/v1/introspect/api_key":
            return reply(environment())
        posts.append(request)
        return httpx.Response(
            status,
            text=KEY + TOKEN,
            headers={"Retry-After": "3", "Location": "https://other.invalid"},
        )

    with pytest.raises(ProviderError) as failed:
        await client(handler).create(uuid4())
    assert len(posts) == 1
    assert KEY not in str(failed.value) and TOKEN not in repr(failed.value)
    if status == 429:
        assert failed.value.retry_after_seconds == 3


async def test_timeout_does_not_retry_creation():
    count = 0

    def handler(request):
        nonlocal count
        if request.url.path == "/v1/introspect/api_key":
            return reply(environment())
        count += 1
        raise httpx.ReadTimeout("sensitive payload suppressed")

    with pytest.raises(ProviderError) as failed:
        await client(handler).create(uuid4())
    assert failed.value.code == ErrorCode.UNAVAILABLE and count == 1


@pytest.mark.parametrize(
    "change",
    [
        {"userId": "p_Other"},
        {"userUuid": str(uuid4())},
        {"environmentId": "env_Other"},
        {"expiration": 0},
        {"expiresAt": "2020-01-01T00:00:00Z"},
    ],
)
async def test_invalid_issued_session_is_rejected_and_revoked(change):
    receipt = ProfileReceipt(id="p_Synthetic", uuid=uuid4())
    deleted = []

    def handler(request):
        if request.url.path == "/v1/introspect/api_key":
            return reply(environment())
        if request.method == "DELETE":
            deleted.append(request)
            return httpx.Response(204)
        return reply(token(receipt, **change), 201)

    with pytest.raises(ProviderError):
        await client(handler).issue(receipt)
    assert len(deleted) == 1


@pytest.mark.parametrize("body", [b'{"id":1,"id":2}', b'{"v":NaN}', b"[]", b"x" * 65537])
async def test_untrusted_responses_fail_closed(body):
    def handler(request):
        return httpx.Response(200, content=body, headers={"Quiltt-Version": VERSION})

    with pytest.raises(ProviderError):
        await client(handler).verify_environment()


def test_registry_cannot_relabel_environment_or_configuration():
    registry = ProfileRegistry()
    port = client(lambda request: reply(environment()))
    tenant, configuration = uuid4(), uuid4()
    for adapter, mode, reference in (
        ("mock", "synthetic", "profile_fixture"),
        ("quiltt", "sandbox", "other_configuration"),
        ("quiltt", "production", "profile_fixture"),
    ):
        with pytest.raises(ProviderError):
            registry.register(tenant, configuration, adapter, mode, reference, port)
    registry.register(tenant, configuration, "quiltt", "sandbox", "profile_fixture", port)
    row = {
        "tenant_id": str(tenant),
        "configuration_id": str(configuration),
        "adapter": "quiltt",
        "environment": "sandbox",
        "configuration_ref": "profile_fixture",
    }
    assert registry.resolve(row) is port
    with pytest.raises(ProviderError):
        registry.resolve({**row, "tenant_id": str(uuid4())})
    with pytest.raises(ProviderError):
        registry.resolve({**row, "configuration_ref": "other_configuration"})
    port.config = QuilttConfig(reference="other_configuration", api_key=SecretStr(KEY))
    with pytest.raises(ProviderError):
        registry.resolve(row)


@pytest.mark.parametrize("wrong", ["uuid", "id"])
async def test_wrong_profile_receipt_cannot_become_a_binding(wrong):
    identity = uuid4()

    def handler(request):
        if request.url.path == "/v1/introspect/api_key":
            return reply(environment())
        return reply(
            {
                "uuid": str(uuid4()) if wrong == "uuid" else str(identity),
                "id": "p_bad\nidentifier" if wrong == "id" else "p_Synthetic",
            }
        )

    with pytest.raises(ProviderError):
        await client(handler).get(identity)


@pytest.mark.parametrize(
    "status,reason", [(429, "profile_rate_limited"), (503, "profile_service_unavailable")]
)
async def test_environment_check_preserves_closed_failure_and_wait(status, reason):
    from fincopilot_api.initial_sync import SyncTemporaryFailure

    port = client(lambda request: httpx.Response(status, headers={"Retry-After": "17"}, text=KEY))
    try:
        with pytest.raises(ProviderError) as error:
            await port.verify_environment()
        assert error.value.retry_after_seconds == 17
        assert SyncTemporaryFailure(cause=error.value).reason == reason
        assert KEY not in repr(error.value)
    finally:
        await port.aclose()
