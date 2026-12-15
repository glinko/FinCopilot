"""L0 ownership/configuration oracles; no Docker resource or issuer is contacted."""

import copy
import importlib.util
import inspect
import io
import json
import stat
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location(
    "identity_capture_harness_unit", ROOT / "scripts/identity-capture-harness.py"
)
HARNESS = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = HARNESS
SPEC.loader.exec_module(HARNESS)
IDENTITY_SPEC = importlib.util.spec_from_file_location(
    "identity_capture_parent_unit", ROOT / "scripts/verify-tenant-identity.py"
)
IDENTITY = importlib.util.module_from_spec(IDENTITY_SPEC)
sys.modules[IDENTITY_SPEC.name] = IDENTITY
IDENTITY_SPEC.loader.exec_module(IDENTITY)

NONCE = "a" * 32
PROJECT = "fincopilot-p005-" + NONCE[:12]
IMAGE = "sha256:" + "b" * 64


def inspected():
    return {
        "Image": IMAGE,
        "Config": {
            "Image": IMAGE,
            "User": "10001:10001",
            "Labels": {
                "com.docker.compose.project": PROJECT,
                "com.docker.compose.service": "capture",
                "cv.fincopilot.test-run": NONCE,
            },
            "Env": [
                "PATH=/opt/venv/bin:/usr/bin",
                "FINCOPILOT_APP_ENV=development",
                "FINCOPILOT_DATA_MODE=synthetic",
                "FINCOPILOT_INSTANCE_ID=" + NONCE,
            ],
        },
        "HostConfig": {
            "Memory": 64 * 1024**2,
            "NanoCpus": 250000000,
            "PidsLimit": 32,
            "ReadonlyRootfs": True,
            "Privileged": False,
            "CapDrop": ["ALL"],
            "SecurityOpt": ["no-new-privileges:true"],
            "Binds": None,
            "PortBindings": {},
            "LogConfig": {"Type": "none"},
        },
        "NetworkSettings": {
            "Networks": {PROJECT + "_private": {}},
            # The pinned API image exposes 8000 as image metadata only. A null
            # binding is not a host listener; any populated binding is denied.
            "Ports": {"8000/tcp": None},
        },
    }


def validate(item, **changes):
    HARNESS.validate_capture_container(
        item, **{"project": PROJECT, "nonce": NONCE, "image_id": IMAGE, **changes}
    )


def test_capture_service_uses_only_the_approved_private_bounded_resource():
    service = HARNESS.capture_service(IMAGE, NONCE)
    assert service["image"] == IMAGE
    assert service["user"] == "10001:10001"
    assert service["networks"] == ["private"]
    assert service.get("ports", []) == [] and not service.get("volumes")
    assert service["read_only"] is True and service["pids_limit"] == 32
    assert service["mem_limit"] in ("64m", 64 * 1024**2)
    assert float(service["cpus"]) == 0.25
    assert service["cap_drop"] == ["ALL"]
    assert service["logging"]["driver"] == "none"
    assert set(service["environment"]) == {
        "FINCOPILOT_APP_ENV",
        "FINCOPILOT_DATA_MODE",
        "FINCOPILOT_INSTANCE_ID",
    }
    assert service["environment"]["FINCOPILOT_INSTANCE_ID"] == NONCE
    assert service["labels"]["cv.fincopilot.test-run"] == NONCE
    assert service.get("profiles"), "The optional component must not join the default service set"


@pytest.mark.parametrize(
    ("image", "nonce"),
    [
        ("fincopilot-api-tenant-test:dev", NONCE),
        ("sha256:" + "B" * 64, NONCE),
        ("sha256:" + "b" * 63, NONCE),
        (IMAGE, "a" * 31),
        (IMAGE, "A" * 32),
        (IMAGE, "g" * 32),
    ],
)
def test_service_requires_an_immutable_image_and_exact_owned_nonce(image, nonce):
    with pytest.raises(HARNESS.CaptureHarnessError):
        HARNESS.capture_service(image, nonce)


def test_actual_inspection_accepts_only_exact_owned_image_environment_and_private_network():
    validate(inspected())
    for project in ("fincopilot-review", "fincopilot-p005-" + "b" * 12):
        item = inspected()
        item["Config"]["Labels"]["com.docker.compose.project"] = project
        item["NetworkSettings"]["Networks"] = {project + "_private": {}}
        with pytest.raises(HARNESS.CaptureHarnessError):
            validate(item, project=project)


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("Image",), "sha256:" + "c" * 64),
        (("Config", "User"), "0:0"),
        (("Config", "Labels", "cv.fincopilot.test-run"), "c" * 32),
        (("Config", "Labels", "com.docker.compose.service"), "api"),
        (("Config", "Labels", "com.docker.compose.project"), "fincopilot-review"),
        (("HostConfig", "Memory"), 0),
        (("HostConfig", "Memory"), 64 * 1024**2 + 1),
        (("HostConfig", "NanoCpus"), 0),
        (("HostConfig", "NanoCpus"), 250000001),
        (("HostConfig", "PidsLimit"), 0),
        (("HostConfig", "PidsLimit"), 33),
        (("HostConfig", "ReadonlyRootfs"), False),
        (("HostConfig", "Privileged"), True),
        (("HostConfig", "CapDrop"), []),
        (("HostConfig", "SecurityOpt"), []),
        (("HostConfig", "Binds"), ["/srv/fincopilot/review:/shared"]),
        (
            ("HostConfig", "PortBindings"),
            {"2525/tcp": [{"HostIp": "127.0.0.1", "HostPort": "2525"}]},
        ),
        (("HostConfig", "LogConfig", "Type"), "json-file"),
        (("NetworkSettings", "Networks"), {PROJECT + "_private": {}, PROJECT + "_loopback": {}}),
        (("NetworkSettings", "Ports"), {"2525/tcp": [{"HostIp": "0.0.0.0", "HostPort": "2525"}]}),
    ],
)
def test_container_ownership_or_resource_mismatch_prevents_adoption_or_cleanup(path, value):
    item = inspected()
    target = item
    for component in path[:-1]:
        target = target[component]
    target[path[-1]] = value
    with pytest.raises(HARNESS.CaptureHarnessError):
        validate(item)


@pytest.mark.parametrize(
    "environment",
    [
        [
            "FINCOPILOT_APP_ENV=review",
            "FINCOPILOT_DATA_MODE=synthetic",
            "FINCOPILOT_INSTANCE_ID=" + NONCE,
        ],
        [
            "FINCOPILOT_APP_ENV=development",
            "FINCOPILOT_DATA_MODE=real",
            "FINCOPILOT_INSTANCE_ID=" + NONCE,
        ],
        [
            "FINCOPILOT_APP_ENV=development",
            "FINCOPILOT_DATA_MODE=synthetic",
            "FINCOPILOT_INSTANCE_ID=" + "c" * 32,
        ],
        ["FINCOPILOT_APP_ENV=development", "FINCOPILOT_INSTANCE_ID=" + NONCE],
    ],
)
def test_capture_inspection_refuses_shared_real_missing_or_foreign_instance_environment(
    environment,
):
    item = inspected()
    item["Config"]["Env"] = environment
    with pytest.raises(HARNESS.CaptureHarnessError):
        validate(item)


@pytest.mark.parametrize("operation", ["begin", "transport_checks", "remaining_checks", "finish"])
def test_only_closed_parameterless_lifecycle_operations_are_accepted(operation):
    value = {"op": operation}
    assert HARNESS.validate_command(value) == value
    with pytest.raises(HARNESS.CaptureHarnessError):
        HARNESS.validate_command({**value, "project": "fincopilot-review"})


@pytest.mark.parametrize("mode", ["normal", "expiry"])
def test_issuer_profile_selection_is_a_fixed_case_not_arbitrary_configuration(mode):
    value = {"op": "profile", "mode": mode}
    assert HARNESS.validate_command(value) == value


@pytest.mark.parametrize(
    "payload",
    [
        {"op": "exec", "command": "arbitrary"},
        {"op": "set_email_verified", "value": True},
        {"op": "profile", "mode": "production"},
        {"op": "profile", "mode": "normal", "ttl": 3600},
        {"op": "remaining_checks", "kind": "capture"},
        {"op": "remaining_checks", "attempt_budget": 1000},
        {"op": "simulate", "kind": "drop"},
        {"op": "stats"},
        {"op": "begin", "host": "https://other.example.invalid"},
        {"op": "finish", "argv": ["--all"]},
        {"op": "register", "actor_handle": "../../other", "purpose": "email_verification"},
        {"op": "register", "actor_handle": str(uuid4()), "purpose": "password_recovery"},
        {"op": "read", "actor_handle": str(uuid4()), "request_id": "not-a-uuid"},
        {"op": "read", "actor_handle": str(uuid4()), "request_id": str(uuid4()), "consume": 1},
        {"op": "issuer_state", "actor_handle": str(uuid4()), "username": "review-administrator"},
        [],
    ],
)
def test_private_commands_cannot_choose_shell_host_issuer_scope_or_unbounded_values(payload):
    with pytest.raises(HARNESS.CaptureHarnessError):
        HARNESS.validate_command(copy.deepcopy(payload))


def test_command_validation_never_includes_the_untrusted_payload_in_failure_text():
    marker = "private-unit-action-content"
    with pytest.raises(HARNESS.CaptureHarnessError) as error:
        HARNESS.validate_command({"op": "execute", "action_url": marker})
    reflected = marker in str(error.value)
    assert not reflected, "Private control failure reflected input"
    # Only minimized lifecycle metadata can be serialized by this L0 oracle.
    assert json.loads(json.dumps(HARNESS.validate_command({"op": "finish"}))) == {"op": "finish"}


def instance(tmp_path, *, docker=None, ownership=None):
    return HARNESS.CaptureHarness(
        root=ROOT,
        private=tmp_path,
        project=PROJECT,
        nonce=NONCE,
        image_id=IMAGE,
        fingerprint="e" * 64,
        values={"KEYCLOAK_ADMIN_PASSWORD": "f" * 64},
        compose_file=tmp_path / "compose.json",
        env_file=tmp_path / "synthetic.env",
        docker=docker or (lambda *args, **kwargs: ""),
        ownership=ownership or (lambda: None),
    )


def minimized(reply):
    matches = reply == {"ok": False, "error": "capture_unavailable"}
    assert matches, "Untrusted fixture operation did not return a minimized denial"


def test_constructor_and_invalid_dispatch_start_no_process_network_or_private_files(
    tmp_path, monkeypatch
):
    calls = []

    def forbidden(*args, **kwargs):
        calls.append(True)
        raise AssertionError("Constructor attempted a resource operation")

    monkeypatch.setattr(HARNESS.subprocess, "Popen", forbidden)
    before = set(tmp_path.iterdir())
    current = instance(tmp_path, docker=forbidden, ownership=forbidden)
    assert current.process is None and current.server is None
    minimized(current.dispatch({"op": "execute", "command": "arbitrary"}))
    assert calls == [] and set(tmp_path.iterdir()) == before


def test_private_docker_and_ownership_failures_do_not_escape_with_sensitive_details(tmp_path):
    marker = "private-unit-action-url-or-password"

    def unavailable(*args, **kwargs):
        raise RuntimeError(marker)

    current = instance(tmp_path, docker=unavailable)
    with pytest.raises(HARNESS.CaptureHarnessError) as error:
        current._docker("inspect", "owned-unit-container")
    reflected = marker in str(error.value)
    assert not reflected, "Private Docker failure reflected sensitive details"
    current = instance(tmp_path, ownership=unavailable)
    minimized(current.dispatch({"op": "begin"}))


def test_partial_begin_journals_issuer_state_before_configure_and_cleans_after_failure(
    tmp_path, monkeypatch
):
    calls, admin_calls = [], []

    class PrivateInput:
        def __init__(self):
            self.value = ""
            self.closed = False

        def write(self, value):
            self.value += value

        def close(self):
            self.closed = True

    private_input = PrivateInput()
    process = SimpleNamespace(stdin=private_input, poll=lambda: None, wait=lambda timeout: 0)

    def fake_process(argv, **kwargs):
        calls.append((argv, kwargs))
        return process

    monkeypatch.setattr(HARNESS.subprocess, "Popen", fake_process)
    current = instance(tmp_path)
    monkeypatch.setattr(current, "_guard", lambda: None)
    monkeypatch.setattr(
        current, "_control", lambda command: {"ok": False, "error": "capture_unavailable"}
    )
    original = {"verify_email": False, "ttl_seconds": 900}

    def admin(operation, **fields):
        admin_calls.append(operation)
        if operation == "snapshot":
            return {"ok": True, "original": original}
        if operation == "configure":
            assert current._original == original
            raise RuntimeError("private-configure-response-failed")
        if operation == "restore":
            assert fields == {"original": original}
            return {"ok": True, "restored": True}
        raise AssertionError("Unexpected issuer operation")

    monkeypatch.setattr(current, "_admin", admin)
    minimized(current.dispatch({"op": "begin"}))
    assert admin_calls == ["snapshot", "configure"]
    assert len(calls) == 1 and private_input.closed and process.stdin is None
    argv, options = calls[0]
    encoded_arguments = json.dumps(argv)
    credential_leak = any(
        value in encoded_arguments
        for value in (current._authority, current._smtp_user, current._smtp_password)
    )
    assert not credential_leak, "Capture credentials reached process arguments"
    assert options["stdin"] is HARNESS.subprocess.PIPE
    assert options["stdout"] is HARNESS.subprocess.DEVNULL
    assert options["stderr"] is HARNESS.subprocess.DEVNULL
    assert set(options["env"]) <= {"HOME", "PATH", "TERM"}
    delivered = json.loads(private_input.value)
    assert delivered["capture"]["instance_nonce"] == NONCE
    assert delivered["capture"]["app_env"] == "development"
    assert current.close()["cleanup_verified"] is True
    assert admin_calls == ["snapshot", "configure", "restore"]
    assert not list(tmp_path.iterdir()), "Pure begin persisted private content or credentials"


@pytest.mark.parametrize("failure", ["finish", "replaced_inode"])
def test_local_cleanup_runs_after_failure_and_never_unlinks_a_replacement_inode(
    tmp_path, monkeypatch, failure
):
    current = instance(tmp_path)
    kept = tmp_path / "capture-supervisor.key"
    own = tmp_path / "capture-control.py"
    kept.write_text("owned-or-replaced-unit-metadata")
    own.write_text("owned-unit-wrapper")
    current._private_inodes = {
        kept: kept.stat().st_ino - (1 if failure == "replaced_inode" else 0),
        own: own.stat().st_ino,
    }
    operations = []
    current.server = SimpleNamespace(
        shutdown=lambda: operations.append("shutdown"),
        server_close=lambda: operations.append("server_close"),
    )
    current.thread = SimpleNamespace(
        join=lambda timeout: operations.append("join"), is_alive=lambda: False
    )
    monkeypatch.setattr(HARNESS, "_private", lambda path, mode: path.stat())

    def finish():
        if failure == "finish":
            raise RuntimeError("private-finish-failure")
        return {"ok": True, "cleanup_verified": True}

    monkeypatch.setattr(current, "finish", finish)
    with pytest.raises(HARNESS.CaptureHarnessError):
        current.close()
    assert set(operations) == {"shutdown", "server_close", "join"}
    assert not own.exists()
    assert kept.exists() is (failure == "replaced_inode")


@pytest.mark.parametrize(
    ("uid", "mode", "symlink"),
    [(10002, 0o600, False), (10001, 0o644, False), (10001, 0o600, True)],
)
def test_private_control_paths_require_exact_owner_permissions_and_no_symlinks(
    monkeypatch, uid, mode, symlink
):
    monkeypatch.setattr(HARNESS.os, "getuid", lambda: 10001, raising=False)
    path = SimpleNamespace(
        lstat=lambda: SimpleNamespace(st_uid=uid, st_mode=stat.S_IFREG | mode),
        is_symlink=lambda: symlink,
    )
    with pytest.raises(HARNESS.CaptureHarnessError):
        HARNESS._private(path, 0o600)


def summary():
    return {
        "passed": True,
        "observations": {
            "capture_alone": "unverified_and_unenrolled",
            "wrong_capture_scope": "denied",
            "tampered_action": "rejected_without_verification",
            "normal_verification": "email_verified_without_membership",
            "primary_action_email_verified": True,
            "primary_action_local_admission": False,
            "primary_action_page": "issuer_confirmation",
            "reused_action": "already_verified_without_new_membership",
            "resend_cooldown": "new_message_denied",
            "old_action_after_resend": "verified",
            "another_browser": "confirmation_then_verified",
            "expired_action": "rejected_without_verification",
        },
        "transport_checks": {
            key: True
            for key in (
                "wrong_authority_denied",
                "smtp_wrong_password_denied",
                "unknown_alias_denied",
                "oversized_message_denied",
                "smtp_capture_sent",
                "wrong_scope_denied",
                "smtp_capture_roundtrip",
                "expired_capture_denied",
                "internal_only",
                "no_host_ports",
            )
        },
        "remaining_checks": {
            key: True
            for key in (
                "delay_bounded",
                "drop_unknown_no_capture",
                "failure_unavailable_no_capture",
                "rate_limit_bounded",
                "unknown_bounded_no_capture",
                "aggregate_attempt_budget_enforced",
                "concurrent_issue_bounded",
                "guess_budget_across_connections",
                "production_config_rejected_before_bind",
                "real_mode_unavailable_without_fallback",
            )
        },
    }


def test_default_identity_carrier_is_opt_in_and_minimized_observations_preserve_native_results():
    assert inspect.signature(IDENTITY.main).parameters["capture_delivery"].default is False
    value = summary()
    actual = IDENTITY.validated_capture_summary(value)
    # A native old token still working is a recorded observation, never silently
    # rewritten into a passed issuer-invalidation guarantee.
    assert actual["observations"]["old_action_after_resend"] == "verified"
    assert actual["observations"]["another_browser"] == "confirmation_then_verified"
    # Contact verification does not itself require fresh-principal app admission.
    assert actual["observations"]["primary_action_local_admission"] is False


@pytest.mark.parametrize("capture_delivery", [False, True])
def test_issuer_event_logging_override_is_fixed_and_only_present_for_explicit_capture(
    capture_delivery,
):
    expected = (
        {"KC_LOG_LEVEL": "INFO,org.keycloak.events:OFF,org.keycloak.services:OFF"}
        if capture_delivery
        else {}
    )
    assert IDENTITY.issuer_logging_environment(capture_delivery) == expected
    assert IDENTITY.issuer_logging_environment() == {}


@pytest.mark.parametrize(
    "mutation",
    [
        "private_top_level",
        "private_observation",
        "unknown_outcome",
        "unknown_transport",
        "missing",
        "truthy_int",
        "transport_int",
        "remaining_private",
        "remaining_missing",
        "remaining_false",
        "remaining_int",
        "primary_bool_int",
        "primary_bool_string",
        "primary_page",
        "future_signup_gate",
        "primary_missing",
        "primary_unverified",
    ],
)
def test_only_complete_closed_primitive_capture_evidence_can_leave_private_pipes(mutation):
    value = summary()
    marker = "private-unit-action-url-or-content"
    if mutation == "private_top_level":
        value["action_url"] = marker
    elif mutation == "private_observation":
        value["observations"]["content"] = marker
    elif mutation == "unknown_outcome":
        value["observations"]["old_action_after_resend"] = marker
    elif mutation == "unknown_transport":
        value["transport_checks"]["smtp_password"] = marker
    elif mutation == "missing":
        del value["observations"]["expired_action"]
    elif mutation == "truthy_int":
        value["passed"] = 1
    elif mutation == "transport_int":
        value["transport_checks"]["no_host_ports"] = 1
    elif mutation == "remaining_private":
        value["remaining_checks"]["smtp_password"] = marker
    elif mutation == "remaining_missing":
        del value["remaining_checks"]["concurrent_issue_bounded"]
    elif mutation == "remaining_false":
        value["remaining_checks"]["concurrent_issue_bounded"] = False
    elif mutation == "remaining_int":
        value["remaining_checks"]["concurrent_issue_bounded"] = 1
    elif mutation == "primary_bool_int":
        value["observations"]["primary_action_email_verified"] = 1
    elif mutation == "primary_bool_string":
        value["observations"]["primary_action_local_admission"] = "false"
    elif mutation == "primary_page":
        value["observations"]["primary_action_page"] = marker
    elif mutation == "future_signup_gate":
        value["observations"]["password_credential_present"] = True
    elif mutation == "primary_missing":
        del value["observations"]["primary_action_email_verified"]
    else:
        value["observations"]["primary_action_email_verified"] = False
    with pytest.raises(IDENTITY.S.StackError) as error:
        IDENTITY.validated_capture_summary(value)
    reflected = marker in str(error.value)
    assert not reflected, "Minimized evidence failure reflected private content"


@pytest.mark.parametrize("subject_state", ["present", "absent"])
def test_embedded_issuer_observation_never_reads_or_mutates_user_credentials(
    monkeypatch, capsys, subject_state
):
    import urllib.request

    from fincopilot_api import settings

    subject = str(uuid4())
    username = "capture-" + uuid4().hex
    marker = "private-unit-unprojected-issuer-detail"
    observed = []

    class Response:
        def __init__(self, value):
            self.content = json.dumps(value).encode()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, size):
            return self.content[:size]

    class Opener:
        def open(self, request, *, timeout):
            assert timeout == 5
            method, url = request.get_method(), request.full_url
            assert url.startswith("http://keycloak:8080/")
            observed.append((method, url.split("?", 1)[0]))
            if url.endswith("/realms/master/protocol/openid-connect/token"):
                assert method == "POST"
                return Response({"access_token": "private-unit-admin-access-token"})
            assert method == "GET", "Issuer observation attempted an administrative mutation"
            if url.endswith("/admin/realms/fincopilot-dev"):
                return Response({"realm": "fincopilot-dev", "enabled": True})
            if url.endswith("/authentication/required-actions/VERIFY_EMAIL"):
                return Response({"config": {}})
            if "/users?" in url:
                return Response(
                    []
                    if subject_state == "absent"
                    else [
                        {
                            "id": subject,
                            "username": username,
                            "emailVerified": False,
                            "detail": marker,
                        }
                    ]
                )
            raise AssertionError("Issuer observation requested an unapproved path")

    monkeypatch.setattr(urllib.request, "build_opener", lambda *handlers: Opener())
    monkeypatch.setattr(
        settings,
        "load_settings",
        lambda: SimpleNamespace(app_env="development", data_mode="synthetic", instance_id=NONCE),
    )
    monkeypatch.setattr(
        sys,
        "stdin",
        io.StringIO(
            json.dumps(
                {
                    "op": "observe",
                    "instance_id": NONCE,
                    "password": "f" * 64,
                    "username": username,
                }
            )
        ),
    )
    exec(compile(HARNESS.ADMIN_CLIENT, "<owned-issuer-observation>", "exec"), {})
    output = capsys.readouterr()
    reflected = marker in output.out or marker in output.err
    assert not reflected, "Unprojected issuer data escaped the private response"
    result = json.loads(output.out)
    assert result == {
        "ok": True,
        "subject": None if subject_state == "absent" else subject,
        "email_verified": None if subject_state == "absent" else False,
    }
    assert output.err == ""
    assert len(observed) == 4
    assert not any("/credentials" in url for method, url in observed)


@pytest.mark.parametrize("state_kind", ["valid", "extra_secret", "integer", "null", "absent_bool"])
def test_private_issuer_state_refuses_unprojected_or_inconsistently_typed_verification_state(
    tmp_path, monkeypatch, state_kind
):
    current = instance(tmp_path)
    actor, subject = str(uuid4()), str(uuid4())
    username = "capture-" + uuid4().hex
    current._started = True
    current._actors = {actor: {"username": username, "binding": {}}}
    state = {
        "ok": True,
        "subject": subject,
        "email_verified": True,
    }
    if state_kind == "extra_secret":
        state["detail"] = "private-unit-unprojected-issuer-detail"
    elif state_kind == "integer":
        state["email_verified"] = 1
    elif state_kind == "null":
        state["email_verified"] = None
    elif state_kind == "absent_bool":
        state["subject"] = None

    def admin(operation, **fields):
        assert operation == "observe" and fields == {"username": username}
        return state

    monkeypatch.setattr(current, "_guard", lambda: None)
    monkeypatch.setattr(current, "_admin", admin)
    monkeypatch.setattr(
        current, "_compose", lambda *args, **kwargs: '{"local_user_id":null,"memberships":0}'
    )
    reply = current.dispatch({"op": "issuer_state", "actor_handle": actor})
    if state_kind == "valid":
        assert reply == {**state, "local_user_id": None, "memberships": 0}
    else:
        minimized(reply)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("malformed", [None, "private", "missing", "false", "integer"])
def test_remaining_native_probe_uses_fixed_owned_targets_private_stdin_and_closed_results(
    tmp_path, monkeypatch, malformed
):
    current = instance(tmp_path)
    current._actors = {str(uuid4()): {"binding": {"tenant_id": str(uuid4())}}}
    checks = summary()["remaining_checks"]
    release_names = {
        "production_config_rejected_before_bind",
        "real_mode_unavailable_without_fallback",
    }
    release = {name: checks[name] for name in release_names}
    outcomes = {name: value for name, value in checks.items() if name not in release_names}
    if malformed == "private":
        outcomes["content"] = "private-unit-action-content"
    elif malformed == "missing":
        del outcomes["concurrent_issue_bounded"]
    elif malformed == "false":
        outcomes["concurrent_issue_bounded"] = False
    elif malformed == "integer":
        outcomes["concurrent_issue_bounded"] = 1
    calls, inspections = [], []

    def capture_id():
        inspections.append(True)
        return "owned-unit-capture"

    def compose(*args, **kwargs):
        assert args == ("exec", "-T", "api", "python", "-c", HARNESS.CONFIG_GUARD_CLIENT)
        assert kwargs["timeout"] == 12
        private = json.loads(kwargs["stdin"])
        assert set(private) == {"instance_id", "config"}
        assert private["instance_id"] == NONCE
        calls.append("guard")
        return json.dumps(release)

    def docker(*args, **kwargs):
        assert args == (
            "exec",
            "-i",
            "owned-unit-capture",
            "python",
            "-c",
            HARNESS.REMAINING_CLIENT,
        )
        assert kwargs["timeout"] == 25
        private = json.loads(kwargs["stdin"])
        assert private["instance_id"] == NONCE
        assert set(private) == {
            "instance_id",
            "authority",
            "user",
            "password",
            "binding",
            "alias",
            "next_binding",
            "next_alias",
        }
        assert private["next_binding"]["attempt_id"] != private["binding"]["attempt_id"]
        assert private["next_binding"]["actor_id"] == private["binding"]["actor_id"]
        calls.append("probe")
        return json.dumps(outcomes)

    monkeypatch.setattr(current, "_compose", compose)
    monkeypatch.setattr(current, "_docker", docker)
    monkeypatch.setattr(current, "_capture_id", capture_id)
    if malformed is None:
        assert current._remaining_checks() == {"ok": True, **checks}
        assert len(inspections) == 2
    else:
        with pytest.raises(HARNESS.CaptureHarnessError) as error:
            current._remaining_checks()
        assert "private-unit-action-content" not in str(error.value)
    assert calls == ["guard", "probe"]
    assert set(tmp_path.iterdir()) == set()


def private_client_paths(monkeypatch, key):
    class LocalPath:
        def __init__(self, text):
            self.text = text

        def __str__(self):
            return self.text

        def read_text(self):
            return key

    parent = LocalPath("/owned-unit-run")
    socket_path = LocalPath("/owned-unit-run/capture-supervisor.sock")
    socket_path.parent = parent
    authority_file = LocalPath("/owned-unit-run/capture-supervisor.key")

    def owned(path, mode):
        if path is parent:
            assert mode == 0o700
            kind = stat.S_IFDIR
        else:
            assert mode == 0o600 and path in (socket_path, authority_file)
            kind = stat.S_IFSOCK if path is socket_path else stat.S_IFREG
        return SimpleNamespace(st_mode=kind | mode)

    monkeypatch.setattr(HARNESS, "_private", owned)
    return socket_path, authority_file


@pytest.mark.parametrize("oversized", [False, True])
def test_control_client_uses_only_a_private_unix_pipe_and_bounds_the_reply(
    tmp_path, monkeypatch, oversized
):
    current = instance(tmp_path)
    socket_path, authority_file = private_client_paths(monkeypatch, current._key)
    sent = bytearray()
    reply = bytearray(b"x" * 262145 if oversized else b'{"ok":true}\n')
    observed = []

    class PrivateConnection:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            observed.append("closed")

        def settimeout(self, seconds):
            assert 0 < seconds <= 45

        def connect(self, address):
            assert address == str(socket_path)

        def sendall(self, value):
            sent.extend(value)

        def recv(self, limit):
            assert 1 <= limit <= 8192
            part = bytes(reply[:limit])
            del reply[:limit]
            return part

    def private_socket(family, kind):
        assert family == HARNESS.socket.AF_UNIX and kind == HARNESS.socket.SOCK_STREAM
        return PrivateConnection()

    if not hasattr(HARNESS.socket, "AF_UNIX"):
        # Windows lacks this Linux-only transport. Install a sentinel solely
        # for the fake socket; no platform skip or real listener is involved.
        monkeypatch.setattr(HARNESS.socket, "AF_UNIX", object(), raising=False)
    monkeypatch.setattr(HARNESS.socket, "socket", private_socket)
    if oversized:
        with pytest.raises(HARNESS.CaptureHarnessError):
            HARNESS.client(socket_path, authority_file, {"op": "finish"})
    else:
        assert HARNESS.client(socket_path, authority_file, {"op": "finish"}) == {"ok": True}
    supplied = json.loads(sent)
    assert supplied["command"] == {"op": "finish"}
    valid_key = supplied["key"] == current._key
    assert valid_key, "Private command did not use its owned run capability"
    assert observed == ["closed"]


def test_control_client_rejects_an_unknown_operation_before_opening_the_private_pipe(
    tmp_path, monkeypatch
):
    current = instance(tmp_path)
    socket_path, authority_file = private_client_paths(monkeypatch, current._key)

    def forbidden(*args, **kwargs):
        raise AssertionError("Untrusted operation reached a control socket")

    monkeypatch.setattr(HARNESS.socket, "socket", forbidden)
    with pytest.raises(HARNESS.CaptureHarnessError):
        HARNESS.client(socket_path, authority_file, {"op": "exec", "command": "arbitrary"})


def test_log_guard_checks_only_the_capture_window_in_memory_without_creating_artifacts(
    tmp_path, monkeypatch, capsys
):
    current = instance(tmp_path)
    current._capture_started_at = "2026-12-12T12:00:00+00:00"
    arguments = []

    def logs(*args, **kwargs):
        arguments.append(args)
        return "bounded closed synthetic readiness event"

    monkeypatch.setattr(current, "_compose", logs)
    current._check_secret_logs()
    assert current.logs_verified is True
    assert arguments == [
        (
            "logs",
            "--no-color",
            "--since",
            current._capture_started_at,
            "--tail",
            "1000",
            "api",
            "keycloak",
            "web",
            "gateway",
        )
    ]
    assert not list(tmp_path.iterdir())
    output = capsys.readouterr()
    assert output.out == output.err == ""


@pytest.mark.parametrize("kind", ["authority", "recipient", "jwt", "action_url", "oversized"])
def test_log_guard_rejects_private_material_without_printing_or_saving_matches(
    tmp_path, monkeypatch, capsys, kind
):
    current = instance(tmp_path)
    current._capture_started_at = "2026-12-12T12:00:00+00:00"
    current._capture_aliases = {"owned-private-unit@example.invalid"}
    logs = {
        "authority": current._authority,
        "recipient": "owned-private-unit@example.invalid",
        "jwt": "eyJhbGciOiJSUzI1NiJ9.eyJ0eXAiOiJ1bml0In0.c2lnbmF0dXJl",
        "action_url": "http://localhost:18080/realms/fincopilot-dev/login-actions/action-token?key=private-unit",
        "oversized": "x" * 1000001,
    }[kind]
    monkeypatch.setattr(current, "_compose", lambda *args, **kwargs: logs)
    with pytest.raises(HARNESS.CaptureHarnessError) as error:
        current._check_secret_logs()
    assert current.logs_verified is False
    reflected = logs in str(error.value)
    assert not reflected, "Log guard reflected its rejected private material"
    assert not list(tmp_path.iterdir())
    output = capsys.readouterr()
    assert output.out == output.err == ""


def log_findings(current):
    value = current.log_findings()
    assert isinstance(value, list) and len(value) <= 25
    services = {"api", "keycloak", "web", "gateway", "unknown"}
    kinds = {"authority", "smtp_credential", "recipient_alias", "signed_token", "action_route"}
    assert all(set(item) == {"service", "kind"} for item in value)
    assert all(item["service"] in services and item["kind"] in kinds for item in value)
    assert len({(item["service"], item["kind"]) for item in value}) == len(value)
    return value


@pytest.mark.parametrize(
    ("source", "expected_kind"),
    [
        ("authority", "authority"),
        ("supervisor", "authority"),
        ("username", "smtp_credential"),
        ("password", "smtp_credential"),
        ("recipient", "recipient_alias"),
        ("jwt", "signed_token"),
        ("query", "action_route"),
        ("encoded_query", "action_route"),
        ("path_token", "action_route"),
    ],
)
def test_log_findings_classify_private_material_without_retaining_raw_matches(
    tmp_path, monkeypatch, capsys, source, expected_kind
):
    current = instance(tmp_path)
    current._capture_started_at = "2026-12-12T12:00:00+00:00"
    alias = "owned-private-unit@example.invalid"
    current._capture_aliases.add(alias)
    payload = {
        "authority": current._authority,
        "supervisor": current._key,
        "username": current._smtp_user,
        "password": current._smtp_password,
        "recipient": alias,
        "jwt": "eyJhbGciOiJSUzI1NiJ9.eyJ0eXAiOiJ1bml0In0.c2lnbmF0dXJl",
        "query": "/login-actions/action-token?key=private-unit-content",
        "encoded_query": "/login-actions/action-token%3Fkey%3Dprivate-unit-content",
        "path_token": "/login-actions/action-token/private-unit-content",
    }[source]
    monkeypatch.setattr(
        current, "_compose", lambda *args, **kwargs: PROJECT + "-keycloak-1 | " + payload
    )
    with pytest.raises(HARNESS.CaptureHarnessError):
        current._check_secret_logs()
    findings = log_findings(current)
    assert findings == [{"service": "keycloak", "kind": expected_kind}]
    reflected = payload in json.dumps(findings)
    assert not reflected, "Log findings reflected private matched material"
    assert current.logs_verified is False and current.log_failure_category == "secret_material"
    assert not list(tmp_path.iterdir())
    output = capsys.readouterr()
    assert output.out == output.err == ""


@pytest.mark.parametrize(
    "route",
    [
        "/login-actions/action-token",
        "http://keycloak:8080/realms/fincopilot-dev/login-actions/action-token",
        'route="/login-actions/action-token"',
        "/login-actions/action-token?",
    ],
)
def test_bare_action_route_without_query_or_path_token_is_not_secret_material(
    tmp_path, monkeypatch, route
):
    current = instance(tmp_path)
    current._capture_started_at = "2026-12-12T12:00:00+00:00"
    monkeypatch.setattr(current, "_compose", lambda *args, **kwargs: "web-1 | " + route)
    current._check_secret_logs()
    assert current.logs_verified is True and current.log_failure_category == "none"
    assert log_findings(current) == []


def test_log_findings_are_deduplicated_and_bounded_to_closed_service_kind_pairs(
    tmp_path, monkeypatch
):
    current = instance(tmp_path)
    current._capture_started_at = "2026-12-12T12:00:00+00:00"
    alias = "owned-private-unit@example.invalid"
    current._capture_aliases.add(alias)
    payload = " ".join(
        [
            current._authority,
            current._smtp_password,
            alias,
            "eyJhbGciOiJSUzI1NiJ9.eyJ0eXAiOiJ1bml0In0.c2lnbmF0dXJl",
            "/login-actions/action-token?key=private-unit-content",
        ]
    )
    prefixes = [PROJECT + "-api-1", "keycloak_2", "web", "gateway-1", "unrelated-service-1"]
    logs = "\n".join([prefix + " | " + payload for prefix in prefixes] * 3)
    monkeypatch.setattr(current, "_compose", lambda *args, **kwargs: logs)
    with pytest.raises(HARNESS.CaptureHarnessError):
        current._check_secret_logs()
    findings = log_findings(current)
    assert len(findings) == 25
    assert {item["service"] for item in findings} == {
        "api",
        "keycloak",
        "web",
        "gateway",
        "unknown",
    }


def test_secret_log_failure_still_restores_issuer_and_cleans_the_owned_process(
    tmp_path, monkeypatch
):
    current = instance(tmp_path)
    current._started = True
    current._capture_started_at = "2026-12-12T12:00:00+00:00"
    current._original = {"verify_email": False, "ttl_seconds": 900}
    events = []
    monkeypatch.setattr(current, "_guard", lambda: None)
    monkeypatch.setattr(current, "_compose", lambda *args, **kwargs: current._authority)
    monkeypatch.setattr(current, "_admin", lambda operation, **fields: events.append(operation))
    monkeypatch.setattr(current, "_control", lambda command: events.append(command["op"]))
    current.process = SimpleNamespace(wait=lambda timeout: events.append("process_wait"))
    with pytest.raises(HARNESS.CaptureHarnessError):
        current.finish()
    assert events == ["restore", "close", "process_wait"]
    assert current._finished is True and current.cleanup_verified is True
    assert current.logs_verified is False


def lifecycle(current):
    value = current.lifecycle_proof()
    assert set(value) == {
        "capture_started",
        "cleanup_verified",
        "logs_verified",
        "log_failure_category",
    }
    assert all(type(value[key]) is bool for key in value if key != "log_failure_category")
    assert value["log_failure_category"] in {"none", "secret_material", "scan_unavailable"}
    serialized = json.dumps(value)
    leaked = any(
        secret in serialized
        for secret in (current._authority, current._smtp_password, current._key)
    )
    assert not leaked, "Lifecycle proof exposed private capability material"
    return value


@pytest.mark.parametrize("scan", ["safe", "secret", "oversized", "unavailable"])
def test_lifecycle_evidence_preserves_log_failure_across_successful_repeated_cleanup(
    tmp_path, monkeypatch, capsys, scan
):
    current = instance(tmp_path)
    assert lifecycle(current) == {
        "capture_started": False,
        "cleanup_verified": False,
        "logs_verified": False,
        "log_failure_category": "none",
    }
    current._started = True
    current._capture_started_at = "2026-12-12T12:00:00+00:00"
    current._original = {"verify_email": False, "ttl_seconds": 900}
    assert lifecycle(current)["log_failure_category"] == "scan_unavailable"

    def logs(*args, **kwargs):
        if scan == "unavailable":
            raise RuntimeError("private-unit-action-content")
        return {
            "safe": "bounded synthetic readiness event",
            "secret": current._authority,
            "oversized": "x" * 1000001,
        }[scan]

    events = []
    monkeypatch.setattr(current, "_guard", lambda: None)
    monkeypatch.setattr(current, "_compose", logs)
    monkeypatch.setattr(current, "_admin", lambda op, **fields: events.append(op))
    monkeypatch.setattr(current, "_control", lambda cmd: events.append(cmd["op"]))
    current.process = SimpleNamespace(wait=lambda timeout: events.append("process_wait"))
    if scan == "safe":
        current.finish()
    else:
        with pytest.raises(HARNESS.CaptureHarnessError) as error:
            current.finish()
        assert "private-unit-action-content" not in str(error.value)
    assert events == ["restore", "close", "process_wait"]
    assert lifecycle(current)["cleanup_verified"] is False
    current.close()
    expected = {
        "capture_started": True,
        "cleanup_verified": True,
        "logs_verified": scan == "safe",
        "log_failure_category": (
            "none"
            if scan == "safe"
            else "secret_material"
            if scan == "secret"
            else "scan_unavailable"
        ),
    }
    assert lifecycle(current) == expected
    current.close()
    assert lifecycle(current) == expected
    assert not list(tmp_path.iterdir())
    output = capsys.readouterr()
    assert output.out == output.err == ""


def test_finished_component_cannot_claim_lifecycle_cleanup_while_controller_thread_survives(
    tmp_path, monkeypatch
):
    current = instance(tmp_path)
    current._started = current._finished = current.cleanup_verified = current.logs_verified = True
    current.server = SimpleNamespace(shutdown=lambda: None, server_close=lambda: None)
    current.thread = SimpleNamespace(join=lambda timeout: None, is_alive=lambda: True)
    with pytest.raises(HARNESS.CaptureHarnessError):
        current.close()
    assert lifecycle(current) == {
        "capture_started": True,
        "cleanup_verified": False,
        "logs_verified": True,
        "log_failure_category": "none",
    }


def test_repeated_close_failure_cannot_reuse_a_previous_controller_cleanup_success(tmp_path):
    current = instance(tmp_path)
    current._started = current._finished = current.cleanup_verified = current.logs_verified = True
    current.close()
    assert lifecycle(current)["cleanup_verified"] is True

    def unavailable():
        raise RuntimeError("private-unit-controller-close-content")

    current.server = SimpleNamespace(shutdown=unavailable)
    with pytest.raises(Exception):
        current.close()
    proof = lifecycle(current)
    assert proof["cleanup_verified"] is False
    assert "private-unit-controller-close-content" not in json.dumps(proof)
