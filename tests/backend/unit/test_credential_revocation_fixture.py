"""Pure private bearer custody oracles; no Docker, sockets or issuer calls."""

import importlib.util
from pathlib import Path
from uuid import UUID

import pytest

ROOT = Path(__file__).resolve().parents[3]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


FIXTURE = load("credential_fixture_test", "credential-revocation-fixture.py")
HARNESS = load("credential_harness_test", "identity-capture-harness.py")
ACTOR = "00000000-0000-4000-8000-000000000001"
SUBJECT = "00000000-0000-4000-8000-000000000002"
USER = "00000000-0000-4000-8000-000000000003"
COOKIE = "a" * 64
TOKEN = "a" * 24 + "." + "b" * 24 + "." + "c" * 24


@pytest.fixture
def custody(monkeypatch):
    wall, monotonic, requests = [1000], [10], []
    monkeypatch.setattr(FIXTURE.time, "time", lambda: wall[0])

    def execute(command):
        requests.append(command)
        if command["op"] == "snapshot":
            return {
                "ok": True,
                "token": TOKEN + str(len(requests)),
                "subject": SUBJECT,
                "local_user_id": USER,
                "expires_at": 1200,
            }
        return {"ok": True, "bearer_status": 401, "subject_matches": True, "expiry_valid": True}

    return (
        FIXTURE.RevocationSnapshots(execute, clock=lambda: monotonic[0]),
        wall,
        monotonic,
        requests,
    )


def test_snapshot_keeps_token_in_private_executor_memory_not_receipt_or_repr(custody):
    store, _, _, requests = custody
    result = store.snapshot(ACTOR, COOKIE, SUBJECT, USER)
    assert set(result) == {"ok", "credential_handle"}
    assert str(UUID(result["credential_handle"])) == result["credential_handle"]
    assert TOKEN not in str(result) + repr(store)
    proof = store.probe(result["credential_handle"])
    assert proof == {
        "ok": True,
        "bearer_status": 401,
        "subject_matches": True,
        "expiry_valid": True,
    }
    assert requests[-1]["token"] == TOKEN + "1" and requests[-1]["expires_at"] == 1200


@pytest.mark.parametrize("clock", ["wall", "monotonic"])
def test_expired_or_nearly_expired_bearer_cannot_fake_revocation(custody, clock):
    store, wall, monotonic, requests = custody
    handle = store.snapshot(ACTOR, COOKIE, SUBJECT, USER)["credential_handle"]
    (wall if clock == "wall" else monotonic)[0] += 171
    with pytest.raises(
        FIXTURE.RevocationFixtureError, match="^Owned credential revocation check unavailable$"
    ):
        store.probe(handle)
    assert len(requests) == 1


def test_expiry_advancing_during_actual_request_is_not_a_pass(custody):
    store, wall, _, _ = custody
    handle = store.snapshot(ACTOR, COOKIE, SUBJECT, USER)["credential_handle"]

    def execute(command):
        wall[0] = 1171
        return {"ok": True, "bearer_status": 401, "subject_matches": True, "expiry_valid": True}

    store._execute = execute
    with pytest.raises(FIXTURE.RevocationFixtureError):
        store.probe(handle)


def test_clear_discards_all_credentials_but_never_replenishes_lifetime_budget(custody):
    store, _, _, _ = custody
    handles = [store.snapshot(ACTOR, COOKIE, SUBJECT, USER)["credential_handle"] for _ in range(6)]
    store.clear()
    assert not store._records
    for handle in handles:
        with pytest.raises(FIXTURE.RevocationFixtureError):
            store.probe(handle)
    with pytest.raises(FIXTURE.RevocationFixtureError):
        store.snapshot(ACTOR, COOKIE, SUBJECT, USER)


def test_two_browser_snapshots_cannot_bless_the_same_bearer_twice(custody):
    store, _, _, _ = custody
    store.snapshot(ACTOR, COOKIE, SUBJECT, USER)
    store._execute = lambda command: {
        "ok": True,
        "token": TOKEN + "1",
        "subject": SUBJECT,
        "local_user_id": USER,
        "expires_at": 1200,
    }
    with pytest.raises(FIXTURE.RevocationFixtureError):
        store.snapshot(ACTOR, "b" * 64, SUBJECT, USER)
    assert len(store._records) == 1


@pytest.mark.parametrize(
    "change",
    [
        {"subject": ACTOR},
        {"local_user_id": ACTOR},
        {"expires_at": 1301},
        {"expires_at": True},
        {"raw": "private-marker"},
        {"token": "private-marker"},
        {"ok": 1},
    ],
)
def test_snapshot_rejects_mismatched_or_malformed_private_child_result(custody, change):
    store, _, _, _ = custody
    original = store._execute
    store._execute = lambda command: {**original(command), **change}
    with pytest.raises(
        FIXTURE.RevocationFixtureError, match="^Owned credential revocation check unavailable$"
    ):
        store.snapshot(ACTOR, COOKIE, SUBJECT, USER)
    assert not store._records


@pytest.mark.parametrize(
    "change",
    [
        {"bearer_status": 503},
        {"bearer_status": True},
        {"bearer_status": "401"},
        {"subject_matches": False},
        {"expiry_valid": 1},
        {"expiry_valid": False},
        {"raw": "private-marker"},
    ],
)
def test_probe_failure_cannot_be_coerced_into_closed_success(custody, change):
    store, _, _, _ = custody
    handle = store.snapshot(ACTOR, COOKIE, SUBJECT, USER)["credential_handle"]
    original = store._execute
    store._execute = lambda command: {**original(command), **change}
    with pytest.raises(
        FIXTURE.RevocationFixtureError, match="^Owned credential revocation check unavailable$"
    ):
        store.probe(handle)


def test_private_exception_is_never_reflected(custody):
    store, _, _, _ = custody

    def execute(command):
        raise RuntimeError(TOKEN)

    store._execute = execute
    with pytest.raises(FIXTURE.RevocationFixtureError) as failure:
        store.snapshot(ACTOR, COOKIE, SUBJECT, USER)
    assert TOKEN not in str(failure.value) and failure.value.__suppress_context__


@pytest.mark.parametrize(
    "command",
    [
        {"op": "revocation_snapshot", "actor_handle": ACTOR, "cookie": COOKIE},
        {"op": "revocation_probe", "credential_handle": ACTOR},
    ],
)
def test_commands_exist_only_in_explicit_email_lifecycle_mode(command):
    assert HARNESS.validate_command(command, email_lifecycle=True) == command
    with pytest.raises(HARNESS.CaptureHarnessError):
        HARNESS.validate_command(command)
    with pytest.raises(HARNESS.CaptureHarnessError):
        HARNESS.validate_command({**command, "url": "private-marker"}, email_lifecycle=True)


@pytest.mark.parametrize("value", [None, [], 1, "private-marker", "b" * 63, "A" * 64])
def test_cookie_input_is_exact_opaque_fixed_length(value):
    with pytest.raises(HARNESS.CaptureHarnessError):
        HARNESS.validate_command(
            {"op": "revocation_snapshot", "actor_handle": ACTOR, "cookie": value},
            email_lifecycle=True,
        )


def test_private_client_is_syntactically_valid_and_has_no_cli_effect_on_import():
    compile(FIXTURE.CLIENT, "<owned-credential-probe>", "exec")
    assert not hasattr(FIXTURE, "main")


@pytest.mark.parametrize(
    "fault", ["none", "expired", "restored", "outage", "lost", "different", "error"]
)
def test_restart_requires_same_identity_live_control_and_irreversible_denial(custody, fault):
    store, wall, _, _ = custody
    for _ in range(6):
        store.snapshot(ACTOR, COOKIE, SUBJECT, USER)
    store.retain_restart_pair()
    assert len(store._records) == 2
    old, current = store._records
    if fault == "different":
        row = store._records[current]
        store._records[current] = (row[0], ACTOR, *row[2:])
    old_token = store._records[old][0]
    phases = []

    def execute(command):
        if command["op"] == "outage":
            assert phases == ["down"] and command["token"] != old_token
            status = 200 if fault == "outage" else 503
        elif command["token"] == old_token:
            status = 200 if phases and fault == "restored" else 401
        else:
            status = 401 if phases and fault == "lost" else 200
        return {"ok": True, "bearer_status": status, "subject_matches": True, "expiry_valid": True}

    def restart(callback):
        phases.append("down")
        result = callback()
        if fault == "error":
            raise RuntimeError("private")
        if fault == "expired":
            wall[0] = 1199
        phases.append("up")
        return result

    store._execute = execute
    if fault == "none":
        assert store.verify_restart(restart) == {
            "before": [401, 200],
            "unavailable": 503,
            "after": [401, 200],
        }
        assert phases == ["down", "up"]
    else:
        with pytest.raises(FIXTURE.RevocationFixtureError):
            store.verify_restart(restart)
    assert not store._records
