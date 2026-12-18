"""Closed hosted-carrier wiring; no containers, HTTP or provider credentials."""

import ast
import copy
import importlib.util
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "hosted_carrier", ROOT / "scripts/verify-tenant-identity.py"
)
CARRIER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CARRIER)
ACTOR = "10000000-0000-4000-8000-000000000001"
WORKSPACE = "10000000-0000-4000-8000-000000000002"
CONFIG = "10000000-0000-4000-8000-000000000003"
TENANT = "10000000-0000-4000-8000-000000000004"
NONCE = "a" * 32


def privacy_source():
    tree = ast.parse((ROOT / "scripts/verify-tenant-identity.py").read_text())
    return next(
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and node.value.startswith("import json,os,secrets\n")
    )


def control():
    fixture = SimpleNamespace(
        teardown_safe=False, arm=Mock(), record_profile=Mock(), cleanup=Mock(return_value="clean")
    )
    module = SimpleNamespace(ProfileCleanupPort=Mock(return_value=object()))
    compose, ownership = Mock(return_value="true"), Mock()
    value = CARRIER.HostedControl(fixture, module, compose, ownership, NONCE, ACTOR, CONFIG)
    value.configuration = {
        "tenant_id": TENANT,
        "cleanup_key": "not-real",
        "environment_id": "sandbox-fixture",
        "configuration_id": CONFIG,
        "provider": {
            "api_key": "not-real",
            "reference": "p225_hosted",
            "expected_connectivity_origin": "PLAID",
        },
    }
    return value


@pytest.mark.parametrize(
    "value",
    [
        {},
        {"op": "http"},
        {"op": "cleanup", "url": "private"},
        {"op": "arm", "actor": ACTOR},
        [],
        None,
        {"op": []},
        {"op": {}},
    ],
)
def test_only_fixed_no_argument_operator_commands(value):
    with pytest.raises(CARRIER.S.StackError, match="Invalid hosted"):
        CARRIER.hosted_command(value)


@pytest.mark.parametrize("operation", ["enroll", "arm", "status", "cleanup", "abort"])
def test_supported_commands(operation):
    assert CARRIER.hosted_command({"op": operation}) == operation


def test_overlay_retains_only_owned_sql_and_privacy_and_gives_only_api_egress(tmp_path):
    services = {
        "postgres": {
            "tmpfs": ["/var/lib/postgresql/data:size=192m"],
            "mem_limit": "384m",
            "networks": ["private"],
        },
        "redis": {"tmpfs": ["/data:size=16m"], "networks": ["private"]},
        "api": {
            "environment": {},
            "volumes": [],
            "networks": ["private"],
            "command": ["python", "-c", privacy_source()],
            "mem_limit": "256m",
        },
    }
    original = copy.deepcopy(services)
    fixture = SimpleNamespace(
        directory=tmp_path,
        postgres_data_path=tmp_path / "postgres",
        descriptor_path=tmp_path / "connector.private.json",
    )
    CARRIER.hosted_service_configuration(services, fixture)
    assert "tmpfs" not in services["postgres"]
    assert services["postgres"]["volumes"][0]["source"] == str(fixture.postgres_data_path)
    assert services["redis"] == original["redis"]
    assert services["postgres"]["networks"] == ["private"]
    assert services["api"]["networks"] == ["private", "loopback"]
    assert len(services["api"]["volumes"]) == 2
    assert services["api"]["volumes"][0]["read_only"] is True
    assert services["api"]["volumes"][1]["target"] == "/tmp/privacy-native"
    assert services["api"]["mem_limit"] == original["api"]["mem_limit"]
    assert not any("ports" in service for service in services.values())


def test_invalid_nonce_is_not_sql_authority():
    with pytest.raises(CARRIER.S.StackError, match="Invalid owned hosted nonce"):
        CARRIER.HostedControl(None, None, None, None, "'private'", ACTOR, CONFIG)


def test_database_requires_ownership_and_exact_environment_guard():
    value = control()
    assert value.db("SELECT 'true'::jsonb;") is True
    value.ownership.assert_called_once()
    sql = value.compose.call_args.kwargs["stdin"]
    assert sql.startswith("BEGIN;DO $$") and sql.endswith("COMMIT;")
    for required in (
        "environment='development'",
        "data_mode='synthetic'",
        "project='fincopilot-dev'",
        "instance_id='" + NONCE + "'",
    ):
        assert required in sql


def test_database_error_never_reflects_driver_private_content():
    value = control()
    value.compose.side_effect = RuntimeError("private-provider-key-marker")
    with pytest.raises(CARRIER.S.StackError) as error:
        value.db("SELECT 'true'::jsonb;")
    assert "private-provider-key-marker" not in str(error.value)


def test_real_canonical_actor_required_before_membership():
    value = control()
    value.db = Mock(return_value=None)
    with pytest.raises(CARRIER.S.StackError, match="genuine isolated login"):
        value.enroll()
    assert value.db.call_count == 1


def test_arm_persists_retention_before_activating_configuration():
    value = control()
    events = []
    value.actor_identity = Mock(return_value=ACTOR)
    value.fixture.arm.side_effect = lambda *args: events.append(("durable_arm", args))

    def database(statement):
        if statement.startswith("SELECT"):
            return [WORKSPACE]
        events.append(("activate", statement))
        return True

    value.db = database
    assert value.arm()["phase"] == "connect_ready"
    assert [row[0] for row in events] == ["durable_arm", "activate"]
    assert "status='disabled'" in events[1][1]


@pytest.mark.parametrize("workspaces", [[], [WORKSPACE, ACTOR], None])
def test_arm_rejects_missing_or_ambiguous_owned_workspace(workspaces):
    value = control()
    value.actor_identity = Mock(return_value=ACTOR)
    value.db = Mock(return_value=workspaces)
    with pytest.raises(CARRIER.S.StackError):
        value.arm()
    value.fixture.arm.assert_not_called()


def test_failed_durable_arm_never_enables_acquisition():
    value = control()
    value.actor_identity = Mock(return_value=ACTOR)
    value.db = Mock(return_value=[WORKSPACE])
    value.fixture.arm.side_effect = RuntimeError("private")
    with pytest.raises(RuntimeError):
        value.arm()
    assert value.db.call_count == 1


def test_no_changed_configuration_is_not_a_successful_arm():
    value = control()
    value.actor_identity = Mock(return_value=ACTOR)
    value.db = Mock(side_effect=[[WORKSPACE], False])
    with pytest.raises(CARRIER.S.StackError, match="could not be activated"):
        value.arm()
    value.fixture.arm.assert_called_once_with(ACTOR, WORKSPACE)


def test_cleanup_requires_actual_sql_session_zero_then_exact_profile_absence():
    value = control()
    value.db = Mock(side_effect=[True, 0, [], 0, 0])
    assert value.cleanup() == {"phase": "cleanup_complete", "cleanup": "clean"}
    value.fixture.cleanup.assert_called_once_with(
        value.module.ProfileCleanupPort.return_value,
        sessions_revoked=True,
        no_profile_confirmed=True,
    )
    assert "stop" in value.compose.call_args_list[0].args
    assert "status='revoked'" in value.db.call_args_list[0].args[0]


def test_session_cleanup_failure_does_not_allow_profile_delete_or_absence_claim():
    value = control()
    value.db = Mock(side_effect=[True, 0, [], 1, 0])

    def compose(*args, **_kwargs):
        if args[0] == "exec":
            raise RuntimeError("private")
        return ""

    value.compose.side_effect = compose
    assert value.cleanup()["cleanup"] == "pending"
    value.fixture.cleanup.assert_not_called()
    value.module.ProfileCleanupPort.assert_not_called()
    assert value.compose.call_args.args == ("stop", "--timeout", "15", "api")


def test_failed_sql_projection_cannot_be_translated_into_no_profile():
    value = control()
    value.db = Mock(side_effect=[True, RuntimeError("private")])
    with pytest.raises(RuntimeError):
        value.cleanup()
    value.fixture.cleanup.assert_not_called()


def test_ambiguous_profile_projection_is_not_a_delete_target():
    value = control()
    value.db = Mock(return_value=2)
    with pytest.raises(CARRIER.S.StackError, match="ambiguous"):
        value.projection()
    value.fixture.record_profile.assert_not_called()


def test_erased_scope_cannot_hide_retained_context_or_claim_no_profile():
    value = control()
    value.db = Mock(side_effect=[True, 1, [{"workspace_id": None, "remote_id": "p_synthetic"}]])
    with pytest.raises(CARRIER.S.StackError, match="scope cannot be reconciled"):
        value.cleanup()
    assert "LEFT JOIN app.provider_profile_scopes" in value.db.call_args_list[2].args[0]
    value.fixture.record_profile.assert_not_called()
    value.fixture.cleanup.assert_not_called()


def test_context_count_with_empty_join_projection_is_never_absence():
    value = control()
    value.db = Mock(side_effect=[True, 1, []])
    with pytest.raises(CARRIER.S.StackError, match="ambiguous"):
        value.cleanup()
    value.fixture.cleanup.assert_not_called()


@pytest.mark.parametrize(
    "rows",
    [
        [],
        [{"id": ACTOR, "subject": "first"}, {"id": WORKSPACE, "subject": "second"}],
        [{"id": ACTOR, "subject": "first", "private": "untrusted"}],
    ],
)
def test_first_login_cannot_choose_an_ambiguous_or_untrusted_actor(rows):
    value = control()
    value.db = Mock(return_value=rows)
    with pytest.raises(CARRIER.S.StackError, match="genuine isolated login"):
        value.enroll()
    assert value.actor is None and value.subject is None
    assert value.db.call_count == 1


def test_first_genuine_login_pins_actor_and_opaque_subject_only_after_enrollment():
    value = control()
    value.db = Mock(
        side_effect=[
            [{"id": ACTOR, "subject": "opaque-owned-subject"}],
            True,
            [{"id": ACTOR, "subject": "opaque-owned-subject"}],
        ]
    )
    assert value.enroll()["enrolled"] is True
    assert (value.actor, value.subject) == (ACTOR, "opaque-owned-subject")
    assert value.actor_identity() == ACTOR
    assert "AND id='" + ACTOR + "'" in value.db.call_args.args[0]


def test_pinned_subject_change_cannot_select_another_identity():
    value = control()
    value.actor, value.subject = ACTOR, "original-owned-subject"
    value.db = Mock(return_value=[{"id": ACTOR, "subject": "changed"}])
    with pytest.raises(CARRIER.S.StackError, match="identity binding changed"):
        value.enroll()
    assert value.subject == "original-owned-subject"


def test_existing_application_identity_denies_bootstrap_before_provider_descriptor():
    value = control()
    value.fixture.configure = Mock()
    value.db = Mock(return_value=1)
    with pytest.raises(CARRIER.S.StackError, match="no pre-enrolled"):
        value.bootstrap(Mock())
    value.fixture.configure.assert_not_called()


def test_session_cleanup_embedded_source_is_valid_python_and_closed():
    compile(CARRIER.HOSTED_SESSION_CLEANUP, "owned-session-cleanup", "exec")
    assert "settings.app_env=='development'" in CARRIER.HOSTED_SESSION_CLEANUP
    assert "settings.data_mode=='synthetic'" in CARRIER.HOSTED_SESSION_CLEANUP
    assert "await service.cleanup()" in CARRIER.HOSTED_SESSION_CLEANUP
    assert "http" not in CARRIER.HOSTED_SESSION_CLEANUP


def test_default_mode_remains_opt_in_and_does_not_load_hosted_module(monkeypatch):
    import inspect

    signature = inspect.signature(CARRIER.main)
    assert signature.parameters["capture_delivery"].default is False
    assert signature.parameters["hosted_run_dir"].default is None
    loader = Mock(side_effect=AssertionError("hosted module must remain opt-in"))
    monkeypatch.setattr(CARRIER, "hosted_module", loader)
    monkeypatch.setattr(CARRIER.subprocess, "run", Mock(return_value=SimpleNamespace(returncode=1)))
    with pytest.raises(CARRIER.S.StackError, match="syntax"):
        CARRIER.main()
    loader.assert_not_called()


def test_conflicting_modes_fail_before_any_process(monkeypatch):
    run = Mock(side_effect=AssertionError("must not run"))
    monkeypatch.setattr(CARRIER.subprocess, "run", run)
    with pytest.raises(CARRIER.S.StackError, match="separate fixture"):
        CARRIER.main(True, Path("private"))
    run.assert_not_called()


def test_privacy_startup_code_preserves_existing_head_and_requires_it_in_recovery(tmp_path):
    source = privacy_source()
    services = {
        "postgres": {},
        "api": {"environment": {}, "volumes": [], "command": ["python", "-c", source]},
    }
    fixture = SimpleNamespace(
        directory=tmp_path,
        postgres_data_path=tmp_path / "postgres",
        descriptor_path=tmp_path / "connector.private.json",
    )
    CARRIER.hosted_service_configuration(services, fixture)
    rewritten = services["api"]["command"][2]
    compile(rewritten, "owned-hosted-privacy", "exec")
    syntax = ast.parse(rewritten)
    conditional = next(node for node in syntax.body if isinstance(node, ast.If))
    assert isinstance(conditional.test, ast.UnaryOp)
    assert "initialize_for_operator" in ast.unparse(conditional.body)
    assert "initialize_for_operator" not in ast.unparse(conditional.orelse)
    assert "FINCOPILOT_HOSTED_PRIVACY_REQUIRED" in rewritten


@pytest.mark.parametrize(
    "source", ["print('changed fixture')", privacy_source() + "\nroot.mkdir(mode=0o700)\n"]
)
def test_unknown_or_duplicated_privacy_source_is_not_silently_rewritten(tmp_path, source):
    services = {
        "postgres": {},
        "api": {"environment": {}, "volumes": [], "command": ["python", "-c", source]},
    }
    fixture = SimpleNamespace(
        directory=tmp_path,
        postgres_data_path=tmp_path / "postgres",
        descriptor_path=tmp_path / "connector.private.json",
    )
    with pytest.raises(CARRIER.S.StackError, match="startup source changed"):
        CARRIER.hosted_service_configuration(services, fixture)


def test_uncertain_fixture_cannot_be_disposed(monkeypatch, tmp_path):
    process = Mock(side_effect=AssertionError("must retain files"))
    monkeypatch.setattr(CARRIER.subprocess, "run", process)
    with pytest.raises(CARRIER.S.StackError, match="must be retained"):
        CARRIER.hosted_dispose(SimpleNamespace(teardown_safe=False, directory=tmp_path))
    process.assert_not_called()


def test_disposal_refuses_arbitrary_target_before_privilege(monkeypatch, tmp_path):
    process = Mock(side_effect=AssertionError("must not delete"))
    monkeypatch.setattr(CARRIER.subprocess, "run", process)
    with pytest.raises(CARRIER.S.StackError, match="path denied"):
        CARRIER.hosted_dispose(SimpleNamespace(teardown_safe=True, directory=tmp_path, nonce=NONCE))
    process.assert_not_called()


def test_disposal_rejects_run_directly_under_shared_records_parent(monkeypatch, tmp_path):
    repository = tmp_path / "repository"
    monkeypatch.setattr(CARRIER.S, "ROOT", repository)
    directory = tmp_path / "deployment-records" / ("quiltt-hosted-" + NONCE)
    process = Mock(side_effect=AssertionError("must require private task parent"))
    monkeypatch.setattr(CARRIER.subprocess, "run", process)
    with pytest.raises(CARRIER.S.StackError, match="path denied"):
        CARRIER.hosted_dispose(
            SimpleNamespace(teardown_safe=True, directory=directory, nonce=NONCE)
        )
    process.assert_not_called()
