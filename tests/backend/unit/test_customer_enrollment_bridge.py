"""L0 bridge admission/custody states; no actual Docker, OIDC or SQL claims."""

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4, uuid5

import pytest

SOURCE = Path(__file__).resolve().parents[3] / "scripts/customer-enrollment-bridge.py"
SPEC = importlib.util.spec_from_file_location("customer_enrollment_bridge", SOURCE)
BRIDGE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BRIDGE)
POSIX = pytest.mark.skipif(
    os.name != "posix",
    reason="Actual private POSIX file/flock state required; pure bridge guards run on Windows",
)


def configured(tmp_path):
    return BRIDGE.configuration(
        tmp_path,
        tmp_path / "root",
        "fincopilot-p005-" + "1" * 12,
        "1" * 32,
        str(uuid4()),
        str(uuid4()),
        "sha256:" + "2" * 64,
        "3" * 64,
        tmp_path / "synthetic.env",
        tmp_path / "compose.json",
        tmp_path / "capture-control.py",
    )


def customer(config):
    return {
        "run_id": config["run_id"],
        "subject": str(uuid4()),
        "local_user_id": str(uuid4()),
        "recipient": "owned-" + "4" * 32 + "@example.invalid",
        "password": "5" * 64,
    }


def resources(config):
    items = [
        {
            "Image": config["api_image_id"],
            "Config": {
                "User": "10001:10001",
                "Labels": {
                    "com.docker.compose.project": config["project"],
                    "com.docker.compose.service": name,
                    "cv.fincopilot.test-run": config["nonce"],
                },
            },
        }
        for name in ("api", "postgres", "redis", "web", "gateway", "keycloak")
    ]
    image = {
        "Id": config["api_image_id"],
        "Config": {"Labels": {"cv.fincopilot.review-source": config["api_fingerprint"]}},
    }
    return items, image


def test_resource_set_requires_exact_nonce_services_api_uid_image_and_source(tmp_path):
    config = configured(tmp_path)
    items, image = resources(config)
    BRIDGE.validate_resources(items, image, config)
    for mutation in (
        lambda rows: rows.pop(),
        lambda rows: rows.append(copy.deepcopy(rows[0])),
        lambda rows: rows[0]["Config"]["Labels"].update({"cv.fincopilot.test-run": "f" * 32}),
        lambda rows: rows[0].update({"Image": "sha256:" + "f" * 64}),
        lambda rows: rows[0]["Config"].update({"User": "0:0"}),
        lambda rows: rows[1]["Config"]["Labels"].update({"com.docker.compose.service": "foreign"}),
    ):
        changed = copy.deepcopy(items)
        mutation(changed)
        with pytest.raises(BRIDGE.BridgeFailure):
            BRIDGE.validate_resources(changed, image, config)
    wrong = copy.deepcopy(image)
    wrong["Config"]["Labels"]["cv.fincopilot.review-source"] = "f" * 64
    with pytest.raises(BRIDGE.BridgeFailure):
        BRIDGE.validate_resources(items, wrong, config)


def test_caller_cannot_supply_custody_or_replace_owned_contact_or_issuer_actor(tmp_path):
    config = configured(tmp_path)
    value = {"op": "begin", "customer": customer(config), "actor_handle": str(uuid4())}
    assert BRIDGE.command(value, config) == value
    for change in ({"custody_closed": True}, {"op": "erase"}, {"actor_handle": "foreign"}):
        with pytest.raises(BRIDGE.BridgeFailure):
            BRIDGE.command({**value, **change}, config)
    for change in (
        {"recipient": "real@example.com"},
        {"subject": config["admin_subject"]},
        {"run_id": str(uuid4())},
        {"password": True},
    ):
        with pytest.raises(BRIDGE.BridgeFailure):
            BRIDGE.command({**value, "customer": {**value["customer"], **change}}, config)


def test_capture_is_bound_to_fixed_invite_tenant_and_customer_digest_excludes_password(tmp_path):
    config = configured(tmp_path)
    value = {
        "op": "capture",
        "customer": customer(config),
        "actor_handle": str(uuid4()),
        "admin_cookie": "6" * 64,
        "customer_cookie": "7" * 64,
        "session_generation": "8" * 64,
        "invitation_id": str(uuid4()),
        "tenant_id": str(uuid5(UUID(config["nonce"]), "customer-enrollment/v1/invite_only")),
    }
    BRIDGE.command(value, config)
    assert BRIDGE.customer_digest(value) == BRIDGE.customer_digest(
        {**value, "customer": {**value["customer"], "password": "9" * 64}}
    )
    assert BRIDGE.customer_digest(value) != BRIDGE.customer_digest(
        {**value, "actor_handle": str(uuid4())}
    )
    with pytest.raises(BRIDGE.BridgeFailure):
        BRIDGE.command({**value, "tenant_id": str(uuid4())}, config)


@pytest.fixture
def private_bridge(tmp_path, monkeypatch):
    if os.name != "posix":
        pytest.skip(
            "Actual private POSIX file/flock state required; pure bridge guards run on Windows"
        )
    tmp_path.chmod(0o700)
    config = configured(tmp_path)
    root = Path(config["root"])
    (root / "scripts").mkdir(parents=True)
    for name in (
        "dev-stack.py",
        "review-source.py",
        "customer-enrollment-control.py",
        "customer-enrollment-fixture.py",
    ):
        (root / "scripts" / name).write_text("# L0 fixture\n")
    config["source_hashes"] = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (root / "scripts").iterdir()
    }
    for key in ("capture_control", "env_file", "compose_file"):
        BRIDGE._write(Path(config[key]), b"# L0 private metadata\n")
    config["capture_control_hash"] = hashlib.sha256(
        Path(config["capture_control"]).read_bytes()
    ).hexdigest()
    BRIDGE._write(tmp_path / "customer-enrollment-bridge.lock", b"")
    BRIDGE._write(
        tmp_path / "customer-enrollment-state.private.json",
        json.dumps(
            {
                "version": 1,
                "phase": "unstarted",
                "capture": "not_attempted",
                "customer_digest": None,
            }
        ).encode(),
    )
    value = {"op": "begin", "customer": customer(config), "actor_handle": str(uuid4())}
    state = {"memberships": 0, "capture_fails": False, "operator": [], "capture_calls": 0}
    items, image = resources(config)

    def docker(*args, **kwargs):
        if args[0] == "ps":
            return " ".join(str(i) for i in range(6))
        if args[0] == "inspect":
            return json.dumps(items)
        if args[:2] == ("image", "inspect"):
            return json.dumps([image])
        assert args[0] == "compose"
        state["capture_calls"] += 1
        if state["capture_fails"]:
            raise RuntimeError("private-pipe-canary")
        return json.dumps({"ok": True, "capture_closed": True, "invitation_token": "a" * 64})

    def operation(phase, **kwargs):
        state["operator"].append(phase)
        if phase == "end":
            assert kwargs["custody_closed"] is True
        return {"ok": True}

    def load(path, name):
        if path.name == "dev-stack.py":
            return SimpleNamespace(docker=docker)
        if path.name == "review-source.py":
            return SimpleNamespace(image_fingerprint=lambda *args: config["api_fingerprint"])
        if path.name == "customer-enrollment-control.py":
            return SimpleNamespace(main=operation)
        raise AssertionError("Unexpected module")

    monkeypatch.setattr(BRIDGE, "_load", load)
    monkeypatch.setattr(
        BRIDGE.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0,
            stdout=json.dumps(
                {
                    "ok": True,
                    "subject": value["customer"]["subject"],
                    "local_user_id": value["customer"]["local_user_id"],
                    "email_verified": True,
                    "memberships": state["memberships"],
                }
            ),
        ),
    )
    return config, value, state


def capture_command(config, value):
    return {
        **value,
        "op": "capture",
        "admin_cookie": "b" * 64,
        "customer_cookie": "c" * 64,
        "session_generation": "d" * 64,
        "invitation_id": str(uuid4()),
        "tenant_id": str(uuid5(UUID(config["nonce"]), "customer-enrollment/v1/invite_only")),
    }


def test_interrupted_capture_records_unknown_and_cannot_self_attest_end(private_bridge):
    config, value, state = private_bridge
    BRIDGE.execute(config, value)
    state.update(memberships=1, capture_fails=True)
    with pytest.raises(BRIDGE.BridgeFailure):
        BRIDGE.execute(config, capture_command(config, value))
    journal = BRIDGE._state(Path(config["private"]) / "customer-enrollment-state.private.json")
    assert journal["capture"] == "unknown"
    for command in (
        {**value, "op": "end"},
        {**value, "op": "end", "custody_closed": True},
        capture_command(config, value),
    ):
        with pytest.raises(BRIDGE.BridgeFailure):
            BRIDGE.execute(config, command)
    assert state["operator"] == ["begin"] and state["capture_calls"] == 1


def test_closed_capture_receipt_updates_only_minimal_durable_state(private_bridge):
    config, value, state = private_bridge
    BRIDGE.execute(config, value)
    state["memberships"] = 1
    receipt = BRIDGE.execute(config, capture_command(config, value))
    assert receipt["capture_closed"] is True
    path = Path(config["private"]) / "customer-enrollment-state.private.json"
    raw = path.read_text()
    assert BRIDGE._state(path)["capture"] == "closed"
    for secret in (
        "a" * 64,
        "b" * 64,
        "c" * 64,
        "d" * 64,
        value["customer"]["password"],
        value["customer"]["recipient"],
    ):
        assert secret not in raw
    state["memberships"] = 3
    BRIDGE.execute(config, {**value, "op": "end"})
    assert BRIDGE._state(path)["phase"] == "ended" and state["operator"] == ["begin", "end"]
