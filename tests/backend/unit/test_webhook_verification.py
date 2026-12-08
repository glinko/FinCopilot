"""Static independent HMAC vectors plus raw ASGI/privacy/format boundaries."""

import base64
import hmac
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx2 as httpx
import pytest
from fincopilot_api.app import create_app
from fincopilot_api.providers.webhooks import (
    MAX_BYTES,
    WebhookConfig,
    WebhookEndpoint,
    WebhookFailure,
    load_webhook_config,
    parse_verified,
    verify,
)
from pydantic import SecretStr

FIXTURE = json.loads(
    (Path(__file__).parents[1] / "fixtures/quiltt_webhook_v1.json").read_text(encoding="utf-8")
)
NOW = datetime.fromtimestamp(int(FIXTURE["vectors"][0]["timestamp"]), timezone.utc)


def endpoint(**changes):
    return WebhookEndpoint.model_validate(
        {
            "id": uuid4(),
            "tenant_id": uuid4(),
            "configuration_id": uuid4(),
            "generation": 1,
            "environment_id": "env_synthetic",
            "keys": [
                {
                    "secret": FIXTURE["key"],
                    "not_before": NOW - timedelta(days=2),
                    "not_after": NOW + timedelta(days=2),
                }
            ],
            **changes,
        }
    )


def sign(body, timestamp, key=FIXTURE["key"]):
    return base64.b64encode(
        hmac.digest(key.encode(), b"1" + timestamp.encode() + body, "sha256")
    ).decode()


def payload(**changes):
    value = json.loads(FIXTURE["vectors"][0]["body"])
    value.update(changes)
    return json.dumps(value).encode()


@pytest.mark.parametrize("vector", FIXTURE["vectors"])
def test_independent_node_openssl_raw_byte_vectors(vector):
    verify(endpoint(), vector["body"].encode(), vector["timestamp"], vector["signature"], NOW)
    with pytest.raises(WebhookFailure):
        verify(
            endpoint(),
            vector["body"].encode() + b" ",
            vector["timestamp"],
            vector["signature"],
            NOW,
        )
    assert parse_verified(endpoint(), vector["body"].encode())[0].profile_id == "p_synthetic"


@pytest.mark.parametrize(
    "offset,valid", [(-301, False), (-300, True), (0, True), (300, True), (301, False)]
)
def test_replay_and_future_window(offset, valid):
    vector = FIXTURE["vectors"][0]
    if valid:
        verify(
            endpoint(),
            vector["body"].encode(),
            vector["timestamp"],
            vector["signature"],
            NOW + timedelta(seconds=offset),
        )
    else:
        with pytest.raises(WebhookFailure):
            verify(
                endpoint(),
                vector["body"].encode(),
                vector["timestamp"],
                vector["signature"],
                NOW + timedelta(seconds=offset),
            )


@pytest.mark.parametrize(
    "timestamp",
    ["", "01796558400", "1796558400.0", "+1796558400", " 1796558400", "1e10", "nan", "9" * 200],
)
def test_invalid_timestamp(timestamp):
    with pytest.raises(WebhookFailure):
        verify(endpoint(), b"{}", timestamp, sign(b"{}", timestamp), NOW)


@pytest.mark.parametrize("signature", ["", "A" * 44, "A" * 43 + "=", "../", "\n", "x" * 4096])
def test_bad_signature(signature):
    with pytest.raises(WebhookFailure):
        verify(endpoint(), b"{}", str(int(NOW.timestamp())), signature, NOW)


def test_rotation_old_key_expires_at_verification_time():
    first = endpoint()
    new_key = first.keys[0].model_copy(
        update={"secret": SecretStr("another_synthetic_subscription_secret")}
    )
    old = first.keys[0].model_copy(update={"not_after": NOW + timedelta(seconds=30)})
    rotated = first.model_copy(update={"keys": (new_key, old)})
    vector = FIXTURE["vectors"][0]
    verify(rotated, vector["body"].encode(), vector["timestamp"], vector["signature"], NOW)
    with pytest.raises(WebhookFailure):
        verify(
            rotated,
            vector["body"].encode(),
            vector["timestamp"],
            vector["signature"],
            NOW + timedelta(seconds=31),
        )


def test_notice_minimization_and_semantic_duplicate_digest():
    raw = json.loads(payload())
    before = parse_verified(endpoint(), json.dumps(raw).encode())[0]
    raw["tenant_id"] = str(uuid4())
    raw["events"][0]["record"].update(
        amount=999999, status="DISCONNECTED", bankNumber="ignored_private_marker"
    )
    raw["events"][0]["profile"]["metadata"] = {"owner": "not_authority"}
    after = parse_verified(endpoint(), json.dumps(raw, indent=2).encode())[0]
    assert before.digest() == after.digest()
    assert "amount" not in after.model_dump_json() and "ignored_private_marker" not in str(after)
    assert "p_synthetic" not in repr(after)
    assert after.occurred_at.tzinfo == timezone.utc


@pytest.mark.parametrize(
    "change",
    [
        "environment",
        "mode",
        "empty",
        "huge",
        "type",
        "profile_wide",
        "timestamp",
        "range",
        "types",
        "unknown_ref",
    ],
)
def test_invalid_or_unscoped_payloads(change):
    raw = json.loads(payload())
    event = raw["events"][0]
    if change == "environment":
        raw["environment"]["id"] = "env_other"
    if change == "mode":
        raw["environment"]["mode"] = "PRODUCTION"
    if change == "empty":
        raw["events"] = []
    if change == "huge":
        raw["events"] *= 101
    if change == "type":
        event["type"] = "connection.synced.successful.attacker"
    if change == "profile_wide":
        event["type"] = "profile.ready"
    if change == "timestamp":
        event["at"] = "2026-12-06"
    if change == "range":
        event["metadata"] = {"startDate": "2026-12-07", "endDate": "2026-12-06"}
    if change == "types":
        raw["eventTypes"] = ["connection.created"]
    if change == "unknown_ref":
        event["record"]["id"] = "../bad"
    with pytest.raises(WebhookFailure):
        parse_verified(endpoint(), json.dumps(raw).encode())


@pytest.mark.parametrize(
    "raw", [b"{", b"[]", b'{"events":[],"events":[]}', b"\xff", b"[" * 2000 + b"]" * 2000]
)
def test_strict_json(raw):
    with pytest.raises(WebhookFailure):
        parse_verified(endpoint(), raw)


async def test_http_verify_before_parse_commit_before_ack_default_off_and_private_errors(settings):
    app = create_app(settings)
    now = datetime.now(timezone.utc)
    # HTTP uses the actual route clock; independent static vectors keep NOW.
    selected = endpoint(
        keys=[
            {
                "secret": FIXTURE["key"],
                "not_before": now - timedelta(hours=1),
                "not_after": now + timedelta(hours=1),
            }
        ]
    )
    receive = AsyncMock()

    class Gateway:
        endpoints = {selected.id: selected}

    gateway = Gateway()
    gateway.receive = receive
    raw = payload()
    timestamp = str(int(datetime.now(timezone.utc).timestamp()))
    headers = {
        "content-type": "application/json",
        "quiltt-timestamp": timestamp,
        "quiltt-signature": sign(raw, timestamp),
    }
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        path = "/webhooks/v1/quiltt/" + str(selected.id)
        assert (await client.post(path, content=raw, headers=headers)).status_code == 404
        app.state.webhook_gateway = gateway
        assert (await client.post(path, content=raw, headers=headers)).status_code == 204
        receive.assert_awaited_once()
        receive.reset_mock()
        response = await client.post(path, content=b"{broken_private_payload", headers=headers)
        assert response.status_code == 401 and "private_payload" not in response.text
        receive.assert_not_awaited()
        response = await client.post(
            path, content=raw, headers=[*headers.items(), ("Quiltt-Timestamp", timestamp)]
        )
        assert response.status_code == 400
        assert (
            await client.post(path, content=b"x" * (MAX_BYTES + 1), headers=headers)
        ).status_code == 413
        receive.side_effect = WebhookFailure(503)
        assert (await client.post(path, content=raw, headers=headers)).status_code == 503
        receive.side_effect = WebhookFailure(409)
        assert (await client.post(path, content=raw, headers=headers)).status_code == 409


def test_protected_loader_and_diagnostics(tmp_path):
    selected = endpoint()
    config = WebhookConfig(endpoints=(selected,))
    assert FIXTURE["key"] not in repr(config) and "env_synthetic" not in str(config)
    target = tmp_path / "webhook.json"
    data = config.model_dump(mode="json")
    data["endpoints"][0]["keys"][0]["secret"] = FIXTURE["key"]
    target.write_text(json.dumps(data))
    if hasattr(os, "O_NOFOLLOW"):
        target.chmod(0o600)
        assert load_webhook_config(target) == config
        target.chmod(0o644)
    with pytest.raises(WebhookFailure):
        load_webhook_config(target)
