"""L0 private lease and real JWT/HTTP contract checks; no native issuer started."""

import base64
import hashlib
import importlib.util
import json
import time
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from urllib.parse import parse_qs, urlencode, urlsplit
from uuid import uuid4

import httpx2 as httpx
import jwt
import pytest
from fincopilot_api.oidc import CLIENT_ID, OIDC, AuthenticationFailure, ProviderUnavailable
from fincopilot_api.settings import Settings
from test_identity import claims, provider
from test_identity import signing as signing

SPEC = importlib.util.spec_from_file_location(
    "identity_revocation_leases",
    Path(__file__).resolve().parents[3] / "scripts/identity-revocation-leases.py",
)
H = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(H)


def callback(begin, **changes):
    query = parse_qs(urlsplit(begin["authorization_url"]).query)
    return (
        H.CALLBACK
        + "?"
        + urlencode(
            {"code": "actual-private-code", "state": query["state"][0], "iss": H.ISSUER, **changes}
        )
    )


def private_result(clock, **changes):
    return {
        "ok": True,
        "outcome": "issued",
        "access_token": "a" * 32 + "." + "b" * 32 + "." + "c" * 32,
        "refresh_token": "d" * 32 + "." + "e" * 32 + "." + "f" * 32,
        "expires_at": 1200,
        "api_status": 200,
        "subject_matches": True,
        "expiry_valid": True,
        "request_started": clock.value,
        "request_finished": clock.value + 0.1,
        **changes,
    }


def lease_fixture(execute=None):
    clock = SimpleNamespace(value=100.0, wall=1000.0)
    execute = execute or Mock(side_effect=lambda p: private_result(clock))
    leases = H.RevocationLeases(
        execute, access_code_lifespan=60, clock=lambda: clock.value, wall_clock=lambda: clock.wall
    )
    return leases, clock, execute


def begin(leases):
    return leases.begin(*(str(uuid4()) for _ in range(3)))


@pytest.mark.parametrize("lifespan", [None, True, 2, 0, -1, 86401, 60.0, "60"])
def test_authorization_code_lifetime_is_mandatory_and_not_coerced(lifespan):
    with pytest.raises(H.LeaseFailure):
        H.RevocationLeases(Mock(), access_code_lifespan=lifespan)


def test_authorization_code_expiry_bound_is_separate_from_private_lease_lifetime():
    leases, clock, execute = lease_fixture()
    started = begin(leases)
    handle = started["lease_handle"]
    # The actual realm TTL is attested as60. The proof reserves2seconds and
    # caps its code window at30 from BEFORE authorization, not from callback.
    clock.value = 130.0
    with pytest.raises(H.LeaseFailure):
        leases.finish(handle, callback(started))
    execute.assert_not_called()
    assert leases._leases[handle]["deadline"] == 400.0
    assert leases.finish_diagnostic() == (1, "expired_before_exchange")
    assert leases._leases[handle]["finished"] is True
    with pytest.raises(H.LeaseFailure):
        leases.finish(handle, callback(started))
    execute.assert_not_called()


@pytest.mark.parametrize("outcome", ["invalid_grant", "issued"])
def test_code_validity_is_rechecked_after_exchange_before_any_result_is_evidence(outcome):
    leases, clock, execute = lease_fixture()
    started = begin(leases)

    def delayed(_payload):
        clock.value = 130.0
        return (
            {
                "ok": True,
                "outcome": "invalid_grant",
                "request_started": 129.0,
                "request_finished": 130.0,
            }
            if outcome == "invalid_grant"
            else private_result(clock)
        )

    execute.side_effect = delayed
    with pytest.raises(H.LeaseFailure):
        leases.finish(started["lease_handle"], callback(started))
    assert execute.call_count == 1
    assert leases.finish_diagnostic() == (1, "expired_after_exchange")
    record = leases._leases[started["lease_handle"]]
    assert record["finished"] is True and record["tokens"] == [] and record["refresh_token"] is None


def test_shorter_observed_code_ttl_reduces_the_window_without_extending_native_policy():
    clock = SimpleNamespace(value=100.0)
    execute = Mock()
    leases = H.RevocationLeases(execute, access_code_lifespan=5, clock=lambda: clock.value)
    started = begin(leases)
    clock.value = 103.0
    with pytest.raises(H.LeaseFailure):
        leases.finish(started["lease_handle"], callback(started))
    execute.assert_not_called()


def test_native_invalid_grant_within_conservative_code_window_remains_distinct():
    leases, clock, execute = lease_fixture()
    started = begin(leases)
    clock.value = 129.0
    execute.return_value = None
    execute.side_effect = lambda payload: {
        "ok": True,
        "outcome": "invalid_grant",
        "request_started": 129.0,
        "request_finished": 129.1,
    }
    assert leases.finish(started["lease_handle"], callback(started)) == {
        "ok": True,
        "outcome": "invalid_grant",
    }
    assert leases.finish_diagnostic() == (1, "invalid_grant")


def test_finish_diagnostic_preserves_only_validated_outcomes_across_cleanup():
    leases, clock, execute = lease_fixture()
    assert leases.finish_diagnostic() == (0, "none")
    started = begin(leases)
    execute.side_effect = lambda _: private_result(clock, outcome="private-untrusted-error")
    with pytest.raises(H.LeaseFailure):
        leases.finish(started["lease_handle"], callback(started))
    assert leases.finish_diagnostic() == (1, "result_validation")
    second = begin(leases)
    execute.side_effect = lambda _: private_result(
        clock, outcome="issued_api_denied", api_status=401
    )
    leases.finish(second["lease_handle"], callback(second))
    leases.clear()
    assert leases.finish_diagnostic() == (2, "issued_api_denied")


def test_pkce_is_real_private_s256_and_lifetime_capacity_is_not_reset():
    leases, clock, execute = lease_fixture()
    started = begin(leases)
    fields = parse_qs(urlsplit(started["authorization_url"]).query)
    assert fields["redirect_uri"] == [H.CALLBACK]
    assert fields["client_id"] == [CLIENT_ID]
    assert fields["scope"] == ["openid email"] and fields["response_type"] == ["code"]
    assert fields["code_challenge_method"] == ["S256"]
    execute.assert_not_called()
    result = leases.finish(started["lease_handle"], callback(started))
    private = execute.call_args.args[0]
    expected = (
        base64.urlsafe_b64encode(hashlib.sha256(private["verifier"].encode()).digest())
        .decode()
        .rstrip("=")
    )
    assert fields["code_challenge"] == [expected]
    assert private["nonce"] == fields["nonce"][0]
    assert set(result) == {"ok", "outcome", "api_status", "subject_matches", "expiry_valid"}
    assert all(
        secret not in json.dumps(result) + repr(leases)
        for secret in (private["verifier"], private["code"], private["nonce"])
    )
    begin(leases)
    with pytest.raises(H.LeaseFailure):
        begin(leases)
    leases.clear()
    assert not leases._leases and leases._issued == 2
    with pytest.raises(H.LeaseFailure):
        begin(leases)


@pytest.mark.parametrize(
    "attack",
    ["host", "scheme", "fragment", "duplicate", "state", "issuer", "unknown", "missing-issuer"],
)
def test_callback_attack_never_exchanges_or_allows_reuse(attack):
    leases, _, execute = lease_fixture()
    started = begin(leases)
    value = callback(started)
    if attack == "host":
        value = value.replace("localhost:13000", "foreign.invalid")
    if attack == "scheme":
        value = value.replace("http:", "https:", 1)
    if attack == "fragment":
        value += "#private"
    if attack == "duplicate":
        value += "&code=another"
    if attack == "state":
        value = callback(started, state="0" * 64)
    if attack == "issuer":
        value = callback(started, iss="https://foreign.invalid")
    if attack == "unknown":
        value += "&redirect_uri=https%3A%2F%2Fforeign.invalid"
    if attack == "missing-issuer":
        value = value.split("&iss=", 1)[0]
    with pytest.raises(H.LeaseFailure):
        leases.finish(started["lease_handle"], value)
    with pytest.raises(H.LeaseFailure):
        leases.finish(started["lease_handle"], callback(started))
    execute.assert_not_called()


def test_unknown_exchange_never_retries_and_refresh_budget_survives_errors():
    leases, clock, execute = lease_fixture()
    started = begin(leases)
    execute.side_effect = RuntimeError("private-token-marker")
    with pytest.raises(H.LeaseFailure) as caught:
        leases.finish(started["lease_handle"], callback(started))
    assert (
        caught.value.args == ("Owned credential lease unavailable",)
        and caught.value.__cause__ is None
    )
    with pytest.raises(H.LeaseFailure):
        leases.finish(started["lease_handle"], callback(started))
    assert execute.call_count == 1
    second = begin(leases)
    execute.side_effect = lambda p: private_result(clock)
    leases.finish(second["lease_handle"], callback(second))
    execute.side_effect = RuntimeError("private-token-marker")
    for _ in range(3):
        with pytest.raises(H.LeaseFailure):
            leases.refresh(second["lease_handle"])
    assert execute.call_count == 4  # one unknown exchange, one success, exactly two refreshes


def test_issued_api_denial_is_distinct_from_native_invalid_grant_and_tokens_are_private():
    leases, clock, execute = lease_fixture()
    started = begin(leases)
    execute.side_effect = lambda p: private_result(
        clock, outcome="issued_api_denied", api_status=401
    )
    assert (
        leases.finish(started["lease_handle"], callback(started))["outcome"] == "issued_api_denied"
    )
    execute.side_effect = lambda p: {
        "ok": True,
        "outcome": "invalid_grant",
        "request_started": 101.0,
        "request_finished": 101.2,
    }
    assert leases.refresh(started["lease_handle"]) == {"ok": True, "outcome": "invalid_grant"}
    assert leases.intervals(started["lease_handle"]) == ((101.0, 101.2),)
    execute.side_effect = lambda p: {
        "ok": True,
        "api_status": 401,
        "subject_matches": True,
        "expiry_valid": True,
    }
    assert leases.probe(started["lease_handle"]) == {
        "ok": True,
        "statuses": [401],
        "subject_matches": True,
        "expiry_valid": True,
    }


@pytest.mark.parametrize(
    "change",
    [
        {"expiry_valid": False},
        {"api_status": True},
        {"subject_matches": False},
        {"expires_at": 1030},
        {"private": "no-reflection"},
        {"request_started": float("nan")},
    ],
)
def test_malformed_private_result_never_establishes_authority(change):
    leases, clock, execute = lease_fixture()
    started = begin(leases)
    execute.side_effect = lambda p: private_result(clock, **change)
    with pytest.raises(H.LeaseFailure):
        leases.finish(started["lease_handle"], callback(started))


def test_expiry_and_post_probe_expiry_cannot_pass_as_revocation():
    leases, clock, execute = lease_fixture()
    started = begin(leases)
    leases.finish(started["lease_handle"], callback(started))
    clock.wall = 1169.0

    def finish_probe(payload):
        clock.wall += 2
        return {"ok": True, "api_status": 401, "subject_matches": True, "expiry_valid": True}

    execute.side_effect = finish_probe
    with pytest.raises(H.LeaseFailure):
        leases.probe(started["lease_handle"])
    clock.value = 401
    with pytest.raises(H.LeaseFailure):
        leases.refresh(started["lease_handle"])
    assert len(leases._leases) == 0


def test_clock_rollback_disposes_private_material_and_cannot_revive():
    leases, clock, _ = lease_fixture()
    started = begin(leases)
    leases.finish(started["lease_handle"], callback(started))
    clock.value = 99
    with pytest.raises(H.LeaseFailure):
        leases.probe(started["lease_handle"])
    assert leases._leases == {}
    clock.value = 102
    with pytest.raises(H.LeaseFailure):
        begin(leases)


def test_clear_during_exchange_does_not_retain_or_revive_its_result():
    leases, clock, execute = lease_fixture()
    started = begin(leases)
    entered, release = Event(), Event()

    def pending(_payload):
        entered.set()
        assert release.wait(2)
        return private_result(clock)

    execute.side_effect = pending
    with ThreadPoolExecutor(max_workers=1) as pool:
        result = pool.submit(leases.finish, started["lease_handle"], callback(started))
        try:
            assert entered.wait(2)
            leases.clear()
        finally:
            release.set()
        with pytest.raises(H.LeaseFailure):
            result.result(timeout=2)
    assert leases._leases == {} and execute.call_count == 1


def test_concurrent_refresh_reserves_exactly_two_attempts_before_io():
    leases, clock, execute = lease_fixture()
    started = begin(leases)
    leases.finish(started["lease_handle"], callback(started))
    entered, release = Event(), Event()
    arrivals = []

    def pending(_payload):
        arrivals.append(True)
        if len(arrivals) == 2:
            entered.set()
        assert release.wait(2)
        return private_result(clock)

    execute.side_effect = pending
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = [pool.submit(leases.refresh, started["lease_handle"]) for _ in range(2)]
        try:
            assert entered.wait(2)
            with pytest.raises(H.LeaseFailure):
                leases.refresh(started["lease_handle"])
        finally:
            release.set()
        assert all(result.result(timeout=2)["outcome"] == "issued" for result in results)
    assert execute.call_count == 3
    assert len(leases.intervals(started["lease_handle"])) == 2


@pytest.fixture
def wire(settings, signing):
    settings = Settings(**{**settings.model_dump(), "sandbox_credential_revocation": True})
    subject, user = str(uuid4()), str(uuid4())
    nonce = "a" * 64

    def encode(**changes):
        return jwt.encode(
            claims(settings, **{"sub": subject, "aud": ["fincopilot-api", CLIENT_ID], **changes}),
            signing,
            algorithm="RS256",
            headers={"kid": "test-key"},
        )

    body = {
        "access_token": encode(),
        "refresh_token": encode(typ="Refresh"),
        "id_token": encode(aud=CLIENT_ID, nonce=nonce, typ="ID"),
        "expires_in": 300,
        "token_type": "Bearer",
    }
    fallback = provider(settings, signing, [])
    requests = []
    state = SimpleNamespace(body=body, status=200, api_status=200, raw=None)

    async def transport(request):
        requests.append(request)
        if request.url.path.endswith("/token"):
            if isinstance(state.raw, Exception):
                raise state.raw
            if state.raw is not None:
                return httpx.Response(
                    state.status, content=state.raw, headers={"content-type": "application/json"}
                )
            return httpx.Response(state.status, json=state.body)
        if request.url.host == "api":
            return httpx.Response(state.api_status, json={"items": []})
        return await fallback.handle_async_request(request)

    oidc = OIDC(settings, httpx.MockTransport(transport))
    payload = {
        "op": "exchange",
        "subject": subject,
        "local_user_id": user,
        "instance_id": settings.instance_id,
        "code": "genuine-code-fixture",
        "verifier": "b" * 64,
        "nonce": nonce,
    }
    return SimpleNamespace(
        settings=settings,
        subject=subject,
        user=user,
        nonce=nonce,
        encode=encode,
        state=state,
        oidc=oidc,
        payload=payload,
        requests=requests,
        guard=AsyncMock(return_value=True),
        transport=transport,
    )


async def perform(wire, **changes):
    return await H.native_operation(
        {**wire.payload, **changes}, settings=wire.settings, oidc=wire.oidc, verify_actor=wire.guard
    )


async def test_actual_code_post_and_signed_id_nonce_validation_use_fixed_private_client(wire):
    try:
        result = await perform(wire)
        assert result["outcome"] == "issued" and result["api_status"] == 200
        wire.guard.assert_awaited_once_with(wire.subject, wire.user)
        post = next(r for r in wire.requests if r.method == "POST")
        assert str(post.url) == wire.settings.internal_issuer + "/protocol/openid-connect/token"
        form = parse_qs(post.content.decode())
        assert form == {
            "grant_type": ["authorization_code"],
            "code": [wire.payload["code"]],
            "code_verifier": [wire.payload["verifier"]],
            "redirect_uri": [H.CALLBACK],
        }
        assert base64.b64decode(post.headers["authorization"][6:]).decode() == (
            CLIENT_ID + ":" + wire.settings.oidc_client_secret.get_secret_value()
        )
        get = next(r for r in wire.requests if r.url.host == "api")
        assert get.headers["authorization"] == "Bearer " + wire.state.body["access_token"]
        assert result["request_started"] <= result["request_finished"]
    finally:
        await wire.oidc.close()


async def test_actual_refresh_uses_native_refresh_grant_and_api_denial_stays_distinct(wire):
    try:
        wire.state.api_status = 401
        payload = {k: v for k, v in wire.payload.items() if k not in {"code", "verifier"}}
        payload.update(op="refresh", refresh_token=wire.state.body["refresh_token"])
        result = await H.native_operation(
            payload, settings=wire.settings, oidc=wire.oidc, verify_actor=wire.guard
        )
        assert result["outcome"] == "issued_api_denied" and result["api_status"] == 401
        post = next(r for r in wire.requests if r.method == "POST")
        assert parse_qs(post.content.decode()) == {
            "grant_type": ["refresh_token"],
            "refresh_token": [wire.state.body["refresh_token"]],
        }
    finally:
        await wire.oidc.close()


@pytest.mark.parametrize(
    "status,error",
    [
        (400, "invalid_grant"),
        (400, "invalid_request"),
        (401, "invalid_grant"),
        (307, "invalid_grant"),
        (500, "invalid_grant"),
    ],
)
async def test_only_actual_oauth_invalid_grant_is_classified_as_such(wire, status, error):
    try:
        wire.state.status = status
        wire.state.body = {"error": error, "error_description": "private-provider-message"}
        if (status, error) == (400, "invalid_grant"):
            value = await perform(wire)
            assert set(value) == {"ok", "outcome", "request_started", "request_finished"}
            assert value["outcome"] == "invalid_grant"
        else:
            with pytest.raises(H.LeaseFailure):
                await perform(wire)
        assert len(wire.requests) == 1
    finally:
        await wire.oidc.close()


@pytest.mark.parametrize(
    "attack", ["sub", "aud", "azp", "expiry", "signature", "id-nonce", "id-sub"]
)
async def test_signed_token_or_nonce_mismatch_never_reaches_positive_api_authority(wire, attack):
    try:
        if attack == "sub":
            wire.state.body["access_token"] = wire.encode(sub=str(uuid4()))
        if attack == "aud":
            wire.state.body["access_token"] = wire.encode(aud="foreign")
        if attack == "azp":
            wire.state.body["access_token"] = wire.encode(azp="foreign")
        if attack == "expiry":
            wire.state.body["access_token"] = wire.encode(exp=int(time.time()) + 30)
        if attack == "signature":
            value = wire.state.body["access_token"].split(".")
            value[2] = ("A" if value[2][0] != "A" else "B") + value[2][1:]
            wire.state.body["access_token"] = ".".join(value)
        if attack == "id-nonce":
            wire.state.body["id_token"] = wire.encode(aud=CLIENT_ID, nonce="c" * 64)
        if attack == "id-sub":
            wire.state.body["id_token"] = wire.encode(
                aud=CLIENT_ID, nonce=wire.nonce, sub=str(uuid4())
            )
        with pytest.raises((H.LeaseFailure, AuthenticationFailure)):
            await perform(wire)
        assert not any(r.url.host == "api" for r in wire.requests)
    finally:
        await wire.oidc.close()


@pytest.mark.parametrize(
    "raw",
    [
        b'{"error":"invalid_grant","error":"invalid_request"}',
        b'{"error":"invalid_grant","x":NaN}',
        b"[]",
        b"secret" * 3000,
        httpx.ReadTimeout("private"),
    ],
)
async def test_malformed_oversized_and_unavailable_token_reply_is_not_native_grant_denial(
    wire, raw
):
    try:
        wire.state.raw = raw
        with pytest.raises((H.LeaseFailure, ProviderUnavailable, httpx.ReadTimeout)):
            await perform(wire)
        assert len(wire.requests) == 1
    finally:
        await wire.oidc.close()


@pytest.mark.parametrize(
    "change",
    [{"op": "password"}, {"instance_id": "0" * 32}, {"redirect_uri": "https://foreign.invalid"}],
)
async def test_wrong_scope_or_arbitrary_operation_denies_before_database_or_network(wire, change):
    try:
        with pytest.raises(H.LeaseFailure):
            await perform(wire, **change)
        assert wire.requests == []
        wire.guard.assert_not_awaited()
    finally:
        await wire.oidc.close()


async def test_disabled_candidate_and_unverified_canonical_actor_fail_closed(wire):
    try:
        wire.settings.sandbox_credential_revocation = False
        with pytest.raises(H.LeaseFailure):
            await perform(wire)
        wire.settings.sandbox_credential_revocation = True
        wire.guard.return_value = False
        with pytest.raises(H.LeaseFailure):
            await perform(wire)
        assert wire.requests == []
    finally:
        await wire.oidc.close()


async def test_native_probe_rechecks_unexpired_authority_after_actual_api_response(
    wire, monkeypatch
):
    expires = int(time.time()) + 31
    wire.state.body["access_token"] = wire.encode(exp=expires)

    async def expire_during_response(request):
        response = await wire.transport(request)
        if request.url.host == "api":
            monkeypatch.setattr(H.time, "time", lambda: expires - 29)
        return response

    await wire.oidc.http.aclose()
    wire.oidc.http = httpx.AsyncClient(
        transport=httpx.MockTransport(expire_during_response),
        trust_env=False,
        follow_redirects=False,
    )
    try:
        with pytest.raises(H.LeaseFailure):
            await perform(wire)
        assert sum(request.url.host == "api" for request in wire.requests) == 1
    finally:
        await wire.oidc.close()


def test_embedded_client_refuses_non_owned_environment_before_any_database(capsys):
    settings = SimpleNamespace(app_env="production", data_mode="synthetic")
    stdin = SimpleNamespace(buffer=BytesIO(b'{"private":"must-not-be-reflected"}'))
    with (
        patch("sys.stdin", stdin),
        patch("fincopilot_api.settings.load_settings", return_value=settings),
        patch("fincopilot_api.database.create_database") as create,
        pytest.raises(SystemExit, match="^Owned credential lease unavailable$"),
    ):
        exec(compile(H.CLIENT, "owned-identity-revocation-client", "exec"), {})
    create.assert_not_called()
    assert capsys.readouterr().out == ""


def test_embedded_actual_client_compiles_without_resource_operations():
    compile(H.CLIENT, "owned-identity-revocation-client", "exec")


@pytest.mark.parametrize(
    "change",
    ["valid", "sid", "at_hash", "azp", "sub", "nonce", "exchange", "blank", "oversize", "control"],
)
async def test_refresh_without_nonce_requires_signed_session_and_access_binding(wire, change):
    try:
        sid = {"blank": "", "oversize": "a" * 129, "control": "private\nvalue"}.get(
            change, "opaque-" + uuid4().hex
        )
        access = wire.encode(sid=sid)
        digest = base64.urlsafe_b64encode(hashlib.sha256(access.encode()).digest()[:16])
        fields = dict(aud=CLIENT_ID, typ="ID", sid=sid, at_hash=digest.decode().rstrip("="))
        if change not in {"valid", "exchange", "blank", "oversize", "control"}:
            fields[change] = "wrong"
        wire.state.body.update(access_token=access, id_token=wire.encode(**fields))
        if change == "exchange":
            with pytest.raises(AuthenticationFailure):
                await perform(wire)
        else:
            payload = {k: v for k, v in wire.payload.items() if k not in {"code", "verifier"}}
            payload.update(op="refresh", refresh_token=wire.state.body["refresh_token"])
            operation = H.native_operation(
                payload, settings=wire.settings, oidc=wire.oidc, verify_actor=wire.guard
            )
            if change == "valid":
                assert (await operation)["outcome"] == "issued"
                return
            with pytest.raises((H.LeaseFailure, AuthenticationFailure)):
                await operation
        assert not any(r.url.host == "api" for r in wire.requests)
    finally:
        await wire.oidc.close()
