"""Private dispatch and actual embedded-client execution; no native fixture launched."""

import copy
import importlib.util
import io
import json
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlencode, urlsplit
from uuid import uuid4

import pytest
from fincopilot_api import database as database_module
from fincopilot_api import oidc as oidc_module
from fincopilot_api import settings as settings_module
from test_identity_revocation_leases import signing as signing
from test_identity_revocation_leases import wire as wire
from test_revocation_native_controls import issuer as issuer

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location(
    "identity_revocation_lease_harness", ROOT / "scripts/identity-capture-harness.py"
)
H = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(H)
LEASE_SPEC = importlib.util.spec_from_file_location(
    "identity_revocation_lease_client", ROOT / "scripts/identity-revocation-leases.py"
)
L = importlib.util.module_from_spec(LEASE_SPEC)
LEASE_SPEC.loader.exec_module(L)
CLOSED = {"ok": False, "error": "capture_unavailable"}


def callback(started, **changes):
    state = parse_qs(urlsplit(started["authorization_url"]).query)["state"][0]
    return (
        L.CALLBACK
        + "?"
        + urlencode({"code": "synthetic-private-code", "state": state, "iss": L.ISSUER, **changes})
    )


@pytest.fixture
def supervisor(tmp_path):
    value = H.CaptureHarness(
        root=ROOT,
        private=tmp_path,
        project="fincopilot-p005-" + "a" * 12,
        nonce="a" * 32,
        image_id="sha256:" + "b" * 64,
        fingerprint="c" * 64,
        values={},
        compose_file=tmp_path / "compose.json",
        env_file=tmp_path / "env",
        docker=lambda *args, **kwargs: pytest.fail("No native resources in L0"),
        ownership=lambda: None,
        email_lifecycle=True,
    )
    actor, subject, user = (str(uuid4()) for _ in range(3))
    value._started = True
    value._actors[actor] = {
        "binding": {"run_id": value._run},
        "username": "capture-" + "a" * 32,
        "recipient": "owned-" + "a" * 32 + "@example.invalid",
    }
    value._capture_aliases.add(value._actors[actor]["recipient"])
    state = SimpleNamespace(
        actor=actor,
        subject=subject,
        user=user,
        email_verified=True,
        memberships=0,
        commands=[],
        guards=0,
        fail_execute=False,
        api_status=200,
        policy={"ok": True, "access_code_lifespan": 60},
    )

    def guard():
        state.guards += 1

    def admin(operation, **fields):
        if operation == "lease_policy":
            assert fields == {}
            return state.policy
        assert operation == "observe"
        assert fields == {"username": value._actors[actor]["username"]}
        return {"ok": True, "subject": state.subject, "email_verified": state.email_verified}

    def compose(*args, stdin, **_kwargs):
        if args[:4] == ("exec", "-T", "postgres", "psql"):
            return json.dumps({"local_user_id": state.user, "memberships": state.memberships})
        assert args == ("exec", "-T", "--user", "10001:10001", "api", "python", "-c", L.CLIENT)
        command = json.loads(stdin)
        assert command["instance_id"] == value.nonce
        assert command["subject"] == state.subject and command["local_user_id"] == state.user
        state.commands.append(command)
        if state.fail_execute:
            raise RuntimeError("private-native-error")
        if command["op"] == "probe":
            return json.dumps(
                {
                    "ok": True,
                    "api_status": state.api_status,
                    "subject_matches": True,
                    "expiry_valid": True,
                }
            )
        return json.dumps(
            {
                "ok": True,
                "outcome": "issued" if state.api_status == 200 else "issued_api_denied",
                "access_token": "a" * 32 + "." + "b" * 32 + "." + "c" * 32,
                "refresh_token": "d" * 32 + "." + "e" * 32 + "." + "f" * 32,
                "expires_at": int(time.time()) + 250,
                "api_status": state.api_status,
                "subject_matches": True,
                "expiry_valid": True,
                "request_started": 10.0,
                "request_finished": 10.1,
            }
        )

    value._guard, value._admin, value._compose = guard, admin, compose
    return value, state


@pytest.mark.parametrize(
    "policy",
    [
        {"ok": True},
        {"ok": False, "access_code_lifespan": 60},
        {"ok": True, "access_code_lifespan": True},
        {"ok": True, "access_code_lifespan": 2},
        {"ok": True, "access_code_lifespan": "60"},
        {"ok": True, "access_code_lifespan": 60.0},
        {"ok": True, "access_code_lifespan": 60, "secret": "private-no-reflection"},
    ],
)
def test_lease_store_never_guesses_policy_or_accepts_browser_supplied_ttl(supervisor, policy):
    value, state = supervisor
    state.policy = policy
    assert value.dispatch({"op": "lease_begin", "actor_handle": state.actor}) == CLOSED
    assert value._leases is None and state.commands == []
    assert (
        value.dispatch(
            {"op": "lease_begin", "actor_handle": state.actor, "access_code_lifespan": 60}
        )
        == CLOSED
    )


def run_policy(monkeypatch, capsys, settings, **extra):
    monkeypatch.setattr(
        sys,
        "stdin",
        io.StringIO(
            json.dumps(
                {
                    "op": "lease_policy",
                    "instance_id": settings.instance_id,
                    "password": "7" * 64,
                    **extra,
                }
            )
        ),
    )
    exec(compile(H.ADMIN_CLIENT, "<private-lease-policy>", "exec"), {})
    output = capsys.readouterr()
    assert output.err == ""
    assert settings.instance_id not in output.out and "7" * 64 not in output.out
    return json.loads(output.out)


def test_actual_private_policy_reads_native_lifespan_without_mutating_any_realm_or_client(
    issuer, settings, monkeypatch, capsys
):
    state, _ = issuer
    state["realm"]["accessCodeLifespan"] = 60
    before = copy.deepcopy((state["realm"], state["client"]))
    assert run_policy(monkeypatch, capsys, settings) == {"ok": True, "access_code_lifespan": 60}
    assert state["puts"] == [] and (state["realm"], state["client"]) == before
    assert "/admin/serverinfo" in [path for _, path in state["requests"]]


@pytest.mark.parametrize(
    "failure",
    [
        "missing_ttl",
        "boolean_ttl",
        "float_ttl",
        "short_ttl",
        "realm",
        "instance",
        "client_pkce",
        "client_offline",
        "provider_version",
        "disabled",
        "caller_ttl",
    ],
)
def test_actual_policy_denies_unknown_ttl_or_foreign_instance_and_client_before_leasing(
    issuer, settings, monkeypatch, capsys, failure
):
    state, _ = issuer
    state["realm"]["accessCodeLifespan"] = 60
    extra = {}
    if failure == "missing_ttl":
        state["realm"].pop("accessCodeLifespan")
    if failure == "boolean_ttl":
        state["realm"]["accessCodeLifespan"] = True
    if failure == "float_ttl":
        state["realm"]["accessCodeLifespan"] = 60.0
    if failure == "short_ttl":
        state["realm"]["accessCodeLifespan"] = 2
    if failure == "realm":
        state["realm"]["id"] = "fc-" + "f" * 32
    if failure == "instance":
        state["realm"]["attributes"]["fincopilot.capture.instance"] = "f" * 32
    if failure == "client_pkce":
        state["client"]["attributes"]["pkce.code.challenge.method"] = "plain"
    if failure == "client_offline":
        state["client"]["optionalClientScopes"] = ["offline_access"]
    if failure == "provider_version":
        state["info"]["systemInfo"]["version"] = "unapproved"
    if failure == "disabled":
        monkeypatch.setattr(settings_module, "load_settings", lambda: settings)
    if failure == "caller_ttl":
        extra["access_code_lifespan"] = 600
    with pytest.raises(SystemExit, match="^Owned capture issuer operation unavailable$"):
        run_policy(monkeypatch, capsys, settings, **extra)
    assert state["puts"] == []
    assert capsys.readouterr().out == ""
    if failure in {"disabled", "caller_ttl"}:
        assert state["requests"] == []


@pytest.mark.parametrize("op", ["lease_begin", "lease_finish", "lease_refresh", "lease_probe"])
def test_lease_commands_are_default_off_and_have_exact_fields(op):
    command = (
        {"op": op, "actor_handle": str(uuid4())}
        if op == "lease_begin"
        else {"op": op, "lease_handle": str(uuid4())}
    )
    if op == "lease_finish":
        command["callback_url"] = "http://localhost:13000/api/auth/callback"
    assert H.validate_command(command, email_lifecycle=True) == command
    for attempt, mode in ((command, False), ({**command, "subject": str(uuid4())}, True)):
        with pytest.raises(H.CaptureHarnessError):
            H.validate_command(attempt, email_lifecycle=mode)
    for field in tuple(command):
        with pytest.raises(H.CaptureHarnessError):
            H.validate_command(
                {k: v for k, v in command.items() if k != field}, email_lifecycle=True
            )


@pytest.mark.parametrize("callback_url", [None, [], "", "x" * 8193])
def test_callback_length_and_type_are_bounded_before_dispatch(callback_url):
    with pytest.raises(H.CaptureHarnessError):
        H.validate_command(
            {"op": "lease_finish", "lease_handle": str(uuid4()), "callback_url": callback_url},
            email_lifecycle=True,
        )


@pytest.mark.parametrize("field", ["actor_handle", "lease_handle"])
def test_lease_identifiers_are_canonical_uuids(field):
    op = "lease_begin" if field == "actor_handle" else "lease_probe"
    for value in (None, 1, "not-a-uuid", str(uuid4()).upper()):
        with pytest.raises(H.CaptureHarnessError):
            H.validate_command({"op": op, field: value}, email_lifecycle=True)


@pytest.mark.parametrize(
    "change",
    [
        "disabled",
        "not_started",
        "finished",
        "unknown_actor",
        "foreign_run",
        "foreign_alias",
        "unverified",
        "no_subject",
        "no_local",
        "member",
        "bool_memberships",
    ],
)
def test_begin_requires_actual_owned_verified_canonical_actor_without_membership(
    supervisor, change
):
    value, state = supervisor
    actor = state.actor
    if change == "disabled":
        value._email_lifecycle = False
    if change == "not_started":
        value._started = False
    if change == "finished":
        value._finished = True
    if change == "unknown_actor":
        actor = str(uuid4())
    if change == "foreign_run":
        value._actors[actor]["binding"]["run_id"] = str(uuid4())
    if change == "foreign_alias":
        value._capture_aliases.clear()
    if change == "unverified":
        state.email_verified = False
    if change == "no_subject":
        state.subject, state.email_verified = None, None
    if change == "no_local":
        state.user = None
    if change == "member":
        state.memberships = 1
    if change == "bool_memberships":
        state.memberships = False
    assert value.dispatch({"op": "lease_begin", "actor_handle": actor}) == CLOSED
    assert value._leases is None and state.commands == []


def test_finish_diagnostic_is_private_and_closed(supervisor):
    value, _ = supervisor
    assert value.dispatch({"op": "lease_finish_diagnostic"}) == CLOSED
    assert value.lease_finish_diagnostic() == {"attempt": 0, "stage": "none"}
    for diagnostic in [(True, "issued"), (3, "issued"), (1, "none"), (0, "issued"), (1, "private")]:
        value._leases = SimpleNamespace(finish_diagnostic=lambda d=diagnostic: d)
        with pytest.raises(H.CaptureHarnessError):
            value.lease_finish_diagnostic()
    value._leases = None
    value._email_lifecycle = False
    with pytest.raises(H.CaptureHarnessError):
        value.lease_finish_diagnostic()


def test_real_lease_dispatch_private_uid_instance_pkce_quotas_and_closed_results(supervisor):
    value, state = supervisor
    begun = value.dispatch({"op": "lease_begin", "actor_handle": state.actor})
    assert set(begun) == {"ok", "lease_handle", "authorization_url"}
    assert begun["ok"] is True and state.commands == []
    lease = begun["lease_handle"]
    finished = value.dispatch(
        {"op": "lease_finish", "lease_handle": lease, "callback_url": callback(begun)}
    )
    assert finished == {
        "ok": True,
        "outcome": "issued",
        "api_status": 200,
        "subject_matches": True,
        "expiry_valid": True,
    }
    assert set(state.commands[0]) == {
        "op",
        "subject",
        "local_user_id",
        "code",
        "verifier",
        "nonce",
        "instance_id",
    }
    assert (
        value.dispatch(
            {"op": "lease_finish", "lease_handle": lease, "callback_url": callback(begun)}
        )
        == CLOSED
    )
    for _ in range(2):
        assert value.dispatch({"op": "lease_refresh", "lease_handle": lease}) == finished
    assert value.dispatch({"op": "lease_refresh", "lease_handle": lease}) == CLOSED
    assert len(state.commands) == 3
    state.api_status = 401
    assert value.dispatch({"op": "lease_probe", "lease_handle": lease}) == {
        "ok": True,
        "statuses": [401, 401, 401],
        "subject_matches": True,
        "expiry_valid": True,
    }
    assert len(state.commands) == 6 and state.guards >= 10
    assert value.lease_finish_diagnostic() == {"attempt": 1, "stage": "issued"}
    assert value._leases.intervals(lease) == ((10.0, 10.1), (10.0, 10.1))
    assert "token" not in json.dumps(finished) and "interval" not in json.dumps(finished)
    assert value.dispatch({"op": "lease_begin", "actor_handle": state.actor})["ok"] is True
    assert value.dispatch({"op": "lease_begin", "actor_handle": state.actor}) == CLOSED
    assert value._leases._issued == 2


def test_unknown_exchange_is_not_retried_and_arbitrary_callback_never_executes(supervisor):
    value, state = supervisor
    started = value.dispatch({"op": "lease_begin", "actor_handle": state.actor})
    handle = started["lease_handle"]
    state.fail_execute = True
    command = {"op": "lease_finish", "lease_handle": handle, "callback_url": callback(started)}
    assert value.dispatch(command) == value.dispatch(command) == CLOSED
    assert value.lease_finish_diagnostic() == {"attempt": 1, "stage": "private_exchange"}
    assert len(state.commands) == 1
    another = value.dispatch({"op": "lease_begin", "actor_handle": state.actor})
    assert (
        value.dispatch(
            {
                "op": "lease_finish",
                "lease_handle": another["lease_handle"],
                "callback_url": "https://foreign.invalid/?code=private",
            }
        )
        == CLOSED
    )
    assert len(state.commands) == 1
    assert value.lease_finish_diagnostic() == {"attempt": 2, "stage": "callback_validation"}


@pytest.mark.parametrize("phase", ["finish_success", "finish_failure", "close_failure"])
def test_finish_or_close_clears_lease_secrets_without_restarting_budgets(supervisor, phase):
    value, state = supervisor
    started = value.dispatch({"op": "lease_begin", "actor_handle": state.actor})
    assert (
        value.dispatch(
            {
                "op": "lease_finish",
                "lease_handle": started["lease_handle"],
                "callback_url": callback(started),
            }
        )["ok"]
        is True
    )
    store = value._leases
    value._disarm_policy = lambda: None
    value._finish_capture = (
        (lambda: {"ok": True, "cleanup_verified": True})
        if phase == "finish_success"
        else lambda: (_ for _ in ()).throw(RuntimeError("private-finish-failure"))
    )
    if phase == "finish_success":
        assert value.finish()["ok"] is True
    else:
        with pytest.raises(H.CaptureHarnessError):
            value.close() if phase == "close_failure" else value.finish()
    assert value._leases is store and store._leases == {} and store._issued == 1
    assert value.dispatch({"op": "lease_begin", "actor_handle": state.actor}) == CLOSED
    assert value.dispatch({"op": "lease_probe", "lease_handle": started["lease_handle"]}) == CLOSED


@pytest.mark.parametrize("op", ["lease_finish", "lease_refresh", "lease_probe"])
def test_unknown_handle_does_not_create_store_or_execute(supervisor, op):
    value, state = supervisor
    command = {"op": op, "lease_handle": str(uuid4())}
    if op == "lease_finish":
        command["callback_url"] = "http://localhost:13000/api/auth/callback"
    assert value.dispatch(command) == CLOSED
    assert value._leases is None and state.commands == []


def test_actual_embedded_client_executes_owned_instance_db_guard_and_real_oidc(
    monkeypatch, capsys, wire
):
    calls, disposed = [], []

    class Connection:
        async def execute(self, statement, parameters=None):
            calls.append((str(statement), parameters))
            if "infra.environment_guard" in str(statement):
                row = ("development", "synthetic", "fincopilot-dev", wire.settings.instance_id)
            elif "set_config" in str(statement):
                row = None
            else:
                assert parameters == {
                    "user": wire.user,
                    "issuer": wire.settings.oidc_issuer,
                    "subject": wire.subject,
                }
                row = SimpleNamespace(id=wire.user)
            return SimpleNamespace(one=lambda: row)

    class Database:
        @asynccontextmanager
        async def begin(self):
            yield Connection()

        async def dispose(self):
            disposed.append(True)

    monkeypatch.setattr(settings_module, "load_settings", lambda: wire.settings)
    monkeypatch.setattr(database_module, "create_database", lambda settings: Database())
    monkeypatch.setattr(oidc_module, "OIDC", lambda settings: wire.oidc)
    monkeypatch.setattr(
        sys, "stdin", SimpleNamespace(buffer=io.BytesIO(json.dumps(wire.payload).encode()))
    )
    exec(compile(L.CLIENT, "<private-lease-client>", "exec"), {})
    result = json.loads(capsys.readouterr().out)
    assert result["ok"] is True and result["outcome"] == "issued" and result["api_status"] == 200
    assert len(calls) == 3 and disposed == [True]
    assert any(request.method == "POST" for request in wire.requests)


@pytest.mark.parametrize(
    "change", ["default_off", "instance", "environment_guard", "canonical_subject"]
)
def test_actual_embedded_client_unknown_scope_fails_closed_without_grant(
    monkeypatch, capsys, wire, change
):
    calls, disposed = [], []
    settings = (
        wire.settings.model_copy(update={"sandbox_credential_revocation": False})
        if change == "default_off"
        else wire.settings
    )
    payload = {**wire.payload, **({"instance_id": "0" * 32} if change == "instance" else {})}

    class Database:
        @asynccontextmanager
        async def begin(self):
            class Connection:
                async def execute(self, statement, parameters=None):
                    calls.append(str(statement))
                    if "infra.environment_guard" in str(statement):
                        row = (
                            "development",
                            "synthetic",
                            "fincopilot-dev",
                            "0" * 32 if change == "environment_guard" else settings.instance_id,
                        )
                    else:
                        row = SimpleNamespace(id=str(uuid4()))
                    return SimpleNamespace(one=lambda: row)

            yield Connection()

        async def dispose(self):
            disposed.append(True)

    def database(settings):
        assert change != "default_off"
        return Database()

    monkeypatch.setattr(settings_module, "load_settings", lambda: settings)
    monkeypatch.setattr(database_module, "create_database", database)
    monkeypatch.setattr(oidc_module, "OIDC", lambda settings: wire.oidc)
    monkeypatch.setattr(
        sys, "stdin", SimpleNamespace(buffer=io.BytesIO(json.dumps(payload).encode()))
    )
    with pytest.raises(SystemExit, match="^Owned credential lease unavailable$"):
        exec(compile(L.CLIENT, "<private-lease-client>", "exec"), {})
    assert capsys.readouterr().out == "" and wire.requests == []
    assert disposed == ([] if change == "default_off" else [True])
    assert calls == [] if change in {"default_off", "instance"} else calls
