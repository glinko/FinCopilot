"""Closed owned parent wiring; no containers, credential reads or network calls."""

import ast
import copy
import hashlib
import importlib.util
import json
import logging
import os
import stat
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import Mock

import pytest

ROOT = Path(__file__).resolve().parents[2]


def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


IMPORT = module("import_carrier_unit", "quiltt-hosted-import-carrier.py")
PARENT = module("identity_import_parent_unit", "verify-tenant-identity.py")
NONCE = "a" * 32


@pytest.fixture(autouse=True)
def mocked_operator_uid_on_windows(monkeypatch):
    # Parent-operation tests use a fake privileged writer, not POSIX custody proof.
    if not hasattr(os, "getuid"):
        monkeypatch.setattr(os, "getuid", lambda: 1000, raising=False)


def ID(number):
    return "00000000-0000-4000-8000-" + str(number).zfill(12)


def privacy_source():
    tree = ast.parse((ROOT / "scripts/verify-tenant-identity.py").read_text())
    return next(
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and node.value.startswith("import json,os,secrets\n")
    )


def control(tmp_path):
    cfg = {
        "tenant_id": ID(1),
        "provider": {
            "reference": "p225_hosted",
            "api_key": "synthetic-key-" + "x" * 32,
            "environment": "sandbox",
            "api_version": "2026-04-01",
            "expected_connectivity_origin": "PLAID",
        },
        "environment_id": "env_Synthetic",
    }
    projection = [
        {
            "actor_id": ID(2),
            "workspace_id": ID(3),
            "context_id": ID(5),
            "remote_uuid": ID(7),
            "remote_id": "p_Synthetic",
        }
    ]
    row = {
        "binding_id": ID(8),
        "profile_id": ID(6),
        "context_id": ID(5),
        "remote_profile_uuid": ID(7),
        "external_profile_id": "p_Synthetic",
    }
    c = SimpleNamespace(
        nonce=NONCE,
        actor=ID(2),
        workspace=ID(3),
        configuration_id=ID(4),
        configuration=cfg,
        fixture=SimpleNamespace(
            directory=tmp_path / "deployment-records/p225-hosted" / ("quiltt-hosted-" + NONCE)
        ),
        ownership=Mock(),
        actor_identity=Mock(return_value=ID(2)),
        projection=Mock(return_value=projection),
        db=Mock(return_value=[row]),
        compose=Mock(),
    )
    runner = Mock(return_value=SimpleNamespace(returncode=0, stdout="ok\n"))
    operator = IMPORT.ImportControl(
        c, ROOT, worker_principal_id=ID(9), worker_password="c" * 64, run=runner
    )
    return c, operator, runner


@pytest.mark.parametrize("extra", [{}, {"worker_principal_id": ID(9)}])
def test_recovery_accepts_exact_old_three_or_new_four_fields(extra):
    value = {
        "subject": "opaque-owned-subject",
        "configuration_id": ID(4),
        "project": "fincopilot-p225-" + NONCE[:12],
        **extra,
    }
    assert IMPORT.runtime_metadata(value, value["project"]) == value
    for change in [
        {"worker_password": "private"},
        {"worker_principal_id": None},
        {"worker_principal_id": "private-token"},
        {"subject": "private\nvalue"},
    ]:
        with pytest.raises(
            IMPORT.CarrierFailure, match="^Owned hosted import operation unavailable$"
        ):
            IMPORT.runtime_metadata({**value, **change}, value["project"])


@pytest.mark.parametrize(
    ("uid", "gid", "mode", "readable"),
    [
        (1000, 1000, 0o600, False),
        (1000, 1000, 0o644, True),
        (10001, 1000, 0o600, True),
        (1000, 10001, 0o640, True),
        (10001, 10001, 0o044, False),
        (1000, 10001, 0o604, False),
    ],
)
def test_import_source_read_as_container_account(uid, gid, mode, readable):
    info = SimpleNamespace(st_uid=uid, st_gid=gid, st_mode=mode)
    assert IMPORT.api_can_read_source(info) is readable


def test_mount_is_explicit_lazy_readonly_and_keeps_private_network_and_limits(tmp_path):
    fixture = SimpleNamespace(nonce=NONCE, directory=tmp_path)
    services = {
        "api": {
            "command": ["python", "-c", privacy_source()],
            "environment": {},
            "volumes": [],
            "networks": ["private", "loopback"],
            "mem_limit": "256m",
        },
        "postgres": {"mem_limit": "384m"},
        "gateway": {
            "volumes": [
                str(ROOT / "infrastructure/compose/Caddyfile") + ":/etc/caddy/Caddyfile:ro"
            ],
            "ports": ["127.0.0.1::8080", "127.0.0.1::8082"],
            "networks": ["private", "loopback"],
            "mem_limit": "48m",
        },
    }
    original = copy.deepcopy(services)
    IMPORT.mount(services, fixture, ROOT)
    api = services["api"]
    assert api["environment"] == {
        "FINCOPILOT_OWNED_QUILTT_IMPORT": NONCE,
        "FINCOPILOT_QUILTT_IMPORT_CONTROL_FILE": IMPORT.API_CONTROL,
    }
    assert len(api["volumes"]) == 2 and all(item["read_only"] is True for item in api["volumes"])
    assert api["volumes"][1]["source"] == str(tmp_path / "import-native")
    assert api["networks"] == original["api"]["networks"] and api["mem_limit"] == "256m"
    assert (
        services["postgres"] == original["postgres"] and not (tmp_path / "import-native").exists()
    )
    assert services["gateway"] == {
        **original["gateway"],
        "volumes": [
            str(ROOT / "infrastructure/compose/Caddyfile.quiltt-hosted")
            + ":/etc/caddy/Caddyfile:ro"
        ],
    }
    assert api["command"][2].index("SuppressionJournal") < api["command"][2].index(
        "module.install("
    )
    compile(api["command"][2], "owned-startup", "exec")
    with pytest.raises(IMPORT.CarrierFailure):
        IMPORT.mount(services, fixture, ROOT)


@pytest.mark.parametrize("recovery", [False, True])
def test_startup_executes_exact_cli_logging_uvicorn_and_recovery_never_mounts(
    monkeypatch, recovery
):
    observed, app = [], object()

    def fake_module(name, **attributes):
        value = ModuleType(name)
        for key, item in attributes.items():
            setattr(value, key, item)
        monkeypatch.setitem(sys.modules, name, value)

    fake_module("uvicorn", run=lambda *args, **kwargs: observed.append(("uvicorn", args, kwargs)))
    fake_module("fincopilot_api.app", create_app=lambda: app)
    fake_module(
        "fincopilot_api.settings", ConfigurationError=type("ConfigurationError", (Exception,), {})
    )
    fake_module(
        "fincopilot_api.telemetry.events",
        configure_logging=lambda kind: observed.append(("logging", kind)),
    )
    fake_module(
        "logging",
        CRITICAL=logging.CRITICAL,
        getLogger=lambda name: SimpleNamespace(
            setLevel=lambda level: observed.append(("library", name, level))
        ),
    )
    loader = SimpleNamespace(
        exec_module=lambda value: setattr(
            value, "install", lambda *args, **kwargs: observed.append(("install", args, kwargs))
        )
    )
    monkeypatch.setattr(
        importlib.util, "spec_from_file_location", lambda *_: SimpleNamespace(loader=loader)
    )
    monkeypatch.setattr(importlib.util, "module_from_spec", lambda _: SimpleNamespace())
    env = {"FINCOPILOT_INSTANCE_ID": NONCE}
    if recovery:
        env["FINCOPILOT_HOSTED_PRIVACY_REQUIRED"] = "1"
    exec(IMPORT.SERVE, {"os": SimpleNamespace(environ=env), "Path": Path})
    assert observed[0] == ("logging", "api")
    assert [item[1] for item in observed if item[0] == "library"] == [
        "sqlalchemy",
        "psycopg",
        "alembic",
        "httpx",
        "httpx2",
        "httpcore",
        "httpcore2",
        "authlib",
    ]
    uvicorn = observed[-1]
    assert uvicorn == (
        "uvicorn",
        (app,),
        {
            "host": "0.0.0.0",
            "port": 8000,
            "workers": 1,
            "access_log": False,
            "proxy_headers": False,
            "server_header": False,
            "limit_concurrency": 64,
            "log_config": None,
        },
    )
    assert sum(item[0] == "install" for item in observed) == (0 if recovery else 1)


def test_role_creation_is_nonce_guarded_stdin_only_and_before_migrations():
    compose, ownership = Mock(), Mock()
    IMPORT.create_worker_role(compose, ownership, NONCE, "c" * 64)
    ownership.assert_called_once()
    args, kwargs = compose.call_args
    assert args[:7] == ("exec", "-T", "postgres", "psql", "-U", "fincopilot_admin", "-d")
    assert "c" * 64 not in repr(args) and kwargs["timeout"] == 30
    sql = kwargs["stdin"]
    assert sql.startswith("BEGIN;DO $$") and sql.endswith("COMMIT;")
    assert "instance_id='" + NONCE + "'" in sql
    assert (
        "NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT CONNECTION LIMIT 4"
        in sql
    )
    assert "GRANT SELECT ON infra.environment_guard" in sql and "app.transactions" not in sql
    main = (ROOT / "scripts/verify-tenant-identity.py").read_text().split("def main(", 1)[1]
    assert main.index("import_tools.create_worker_role(") < main.index(
        'compose("run", "--rm", "--no-deps", "migrate"'
    )


def test_role_and_private_child_failures_are_closed(tmp_path):
    bad = Mock(side_effect=RuntimeError("private-password-and-SQL"))
    with pytest.raises(IMPORT.CarrierFailure) as caught:
        IMPORT.create_worker_role(bad, Mock(), NONCE, "c" * 64)
    assert str(caught.value) == "Owned hosted import operation unavailable"
    for password in [None, "private", "c" * 64 + "'SQL"]:
        with pytest.raises(IMPORT.CarrierFailure):
            IMPORT.create_worker_role(Mock(), Mock(), NONCE, password)
    c, operator, runner = control(tmp_path)
    c.workspace = None
    with pytest.raises(IMPORT.CarrierFailure):
        operator.prepare()
    runner.assert_not_called()


def test_prepare_after_exact_owned_discovery_writes_once_api_uid_control_with_no_secret_argv(
    tmp_path,
):
    c, operator, runner = control(tmp_path)
    assert operator.prepare() == {"phase": "import_action_ready", "already_prepared": False}
    args, kwargs = runner.call_args
    assert args[0][:4] == ["sudo", "-n", "python3", "-c"] and kwargs["timeout"] == 10
    value = json.loads(kwargs["input"])
    assert value["directory"] == str(c.fixture.directory) and value["nonce"] == NONCE
    assert value["value"]["actor_id"] == c.actor and value["value"]["binding_id"] == ID(8)
    assert value["value"]["worker_principal_id"] == ID(9)
    assert "c" * 64 not in repr(args) and c.configuration["provider"]["api_key"] not in repr(args)
    assert "worker_database_url" not in repr(operator._pins) and operator._password is None
    assert operator.prepare() == {"phase": "import_action_ready", "already_prepared": True}
    runner.assert_called_once()
    assert (
        "os.O_EXCL|os.O_NOFOLLOW" in IMPORT.WRITE_CONTROL
        and "os.fchown(out.fileno(),10001,10001)" in IMPORT.WRITE_CONTROL
    )
    compile(IMPORT.WRITE_CONTROL, "owned-writer", "exec")


@pytest.mark.parametrize(
    "change", ["ambiguous_binding", "foreign_actor", "unknown_write", "missing_profile"]
)
def test_prepare_never_recreates_or_relabels_uncertain_or_foreign_scope(tmp_path, change):
    c, operator, runner = control(tmp_path)
    if change == "ambiguous_binding":
        c.db.return_value *= 2
    if change == "foreign_actor":
        c.actor_identity.return_value = ID(99)
    if change == "unknown_write":
        runner.return_value = SimpleNamespace(returncode=1, stdout="private")
    if change == "missing_profile":
        c.projection.return_value = []
    with pytest.raises(IMPORT.CarrierFailure, match="^Owned hosted import operation unavailable$"):
        operator.prepare()
    assert operator._pins is None


def test_execute_resolves_private_fixed_request_and_only_runs_owned_api_uid_once(tmp_path):
    c, operator, runner = control(tmp_path)
    operator.prepare()
    key = operator._pins["request_id"]
    c.db.return_value = [{"id": ID(20), "idempotency_key": key}]
    result = {
        "phase": "complete",
        "pages": 1,
        "duplicate_delivery_idle": True,
        "transport": "restricted_db_direct",
        "broker_tested": False,
    }
    c.compose.return_value = json.dumps(result)
    assert operator.execute() == result
    args, kwargs = c.compose.call_args
    assert args == ("exec", "-T", "--user", "10001:10001", "api", "python", IMPORT.API_MODULE)
    assert kwargs["timeout"] == 150 and json.loads(kwargs["stdin"]) == {
        "op": "execute",
        "run_id": ID(20),
    }
    with pytest.raises(IMPORT.CarrierFailure):
        operator.execute()
    c.compose.assert_called_once()
    assert (
        key in c.db.call_args.args[0] and "principal_id='" + ID(9) + "'" in c.db.call_args.args[0]
    )


def test_unknown_execute_and_secret_shaped_response_never_retry_or_escape(tmp_path):
    c, operator, _ = control(tmp_path)
    operator.prepare()
    key = operator._pins["request_id"]
    c.db.return_value = [{"id": ID(20), "idempotency_key": key}]
    c.compose.return_value = '{"phase":"complete","token":"private"}'
    with pytest.raises(IMPORT.CarrierFailure):
        operator.execute()
    with pytest.raises(IMPORT.CarrierFailure):
        operator.execute()
    c.compose.assert_called_once()


def test_fixed_operator_commands_never_accept_identity_urls_or_phase_selectors():
    for op in ["prepare_import", "execute_import", "resume_import"]:
        assert PARENT.hosted_command({"op": op}) == op
        for extra in [
            {"actor": ID(2)},
            {"url": "https://foreign.invalid"},
            {"pass": 2},
            {"checkpoint": 20},
            {"run_id": ID(20)},
            {"digest": "a" * 64},
        ]:
            with pytest.raises(PARENT.S.StackError):
                PARENT.hosted_command({"op": op, **extra})


def test_cleanup_revokes_worker_and_stops_api_before_upstream_profile_delete():
    events = []
    fixture = SimpleNamespace(
        teardown_safe=False, cleanup=lambda *_args, **_kwargs: events.append("delete") or "clean"
    )
    c = PARENT.HostedControl(
        fixture,
        SimpleNamespace(ProfileCleanupPort=lambda *_: object()),
        lambda *args, **kwargs: (
            events.append("stop_api" if args[:1] == ("stop",) and args[-1] == "api" else "other")
            or "ok"
        ),
        Mock(),
        NONCE,
        ID(2),
        ID(4),
    )
    c.configuration = {
        "tenant_id": ID(1),
        "api_key": "not-real",
        "provider": {"api_key": "not-real"},
        "environment_id": "env_Synthetic",
    }
    c.db = Mock(side_effect=[True, 0, [], 0, 0])
    c.imports = SimpleNamespace(revoke=lambda: events.append("revoke_worker"))
    assert c.cleanup()["cleanup"] == "clean"
    assert events.index("revoke_worker") < events.index("stop_api") < events.index("delete")
    assert "status='revoked'" in c.db.call_args_list[0].args[0]


def test_failed_api_stop_cannot_delete_profile():
    fixture = SimpleNamespace(teardown_safe=False, cleanup=Mock())

    def compose(*args, **_kwargs):
        if args[0] == "stop" and args[-1] == "api":
            raise RuntimeError("private")
        return "ok"

    c = PARENT.HostedControl(
        fixture, SimpleNamespace(ProfileCleanupPort=Mock()), compose, Mock(), NONCE, ID(2), ID(4)
    )
    c.configuration = {
        "tenant_id": ID(1),
        "provider": {"api_key": "not-real"},
        "environment_id": "env_Synthetic",
    }
    c.db = Mock(side_effect=[True, 0, [], 0])
    with pytest.raises(PARENT.S.StackError, match="^Owned hosted API shutdown unavailable$"):
        c.cleanup()
    fixture.cleanup.assert_not_called()


HOSTED = module("hosted_reviewed_fixture", "quiltt-hosted-fixture.py")
DIGEST = "c9e8fa059d3c2328f7a3a272e46b8e74f86e956032e58cf4966e69f62d06dac1"


def reviewed_intake(origin):
    return {
        "api_key": "synthetic-key-" + "x" * 32,
        "environment": "sandbox",
        "environment_id": "env_Synthetic",
        "connector_id": "syntheticconnector",
        "api_version": "2026-04-01",
        "expected_connectivity_origin": origin,
        "extended_history": {"MX": False, "FINICITY": False},
        "reviewed_sandbox": {
            "environment_id": "env_Synthetic",
            "connector_id": "syntheticconnector",
            "origin": origin,
            "schema_sha256": DIGEST,
            "dashboard_rechecked": True,
            "rights_confirmed": True,
            "no_charge_confirmed": True,
            "mx_enrichment": False,
        },
    }


@pytest.mark.parametrize("origin", ["MX", "FINICITY"])
@pytest.mark.parametrize(
    "key,value",
    [
        ("origin", "PLAID"),
        ("connector_id", "unreviewed"),
        ("environment_id", "env_unreviewed"),
        ("schema_sha256", "a" * 64),
        ("dashboard_rechecked", False),
        ("rights_confirmed", False),
        ("no_charge_confirmed", False),
        ("mx_enrichment", True),
        ("mx_enrichment", 0),
        ("dashboard_rechecked", 1),
        ("rights_confirmed", "true"),
        ("tenant_id", ID(1)),
        ("configuration_id", ID(4)),
        ("reference", "p230_mx"),
    ],
)
def test_no_ambiguous_or_prebound_review(origin, key, value):
    raw = reviewed_intake(origin)
    raw["reviewed_sandbox"][key] = value
    with pytest.raises(HOSTED.FixtureFailure) as error:
        HOSTED.intake(raw)
    assert raw["api_key"] not in str(error.value)


@pytest.fixture(params=["MX", "FINICITY"])
def reviewed_launch(request, tmp_path, monkeypatch):
    # Exercise the real fixture/issuer interface in memory, without POSIX custody claims.
    return reviewed_descriptor(tmp_path, monkeypatch, request.param)


def reviewed_descriptor(tmp_path, monkeypatch, origin):
    raw = reviewed_intake(origin)
    fixture = HOSTED.HostedFixture(
        tmp_path,
        {
            "phase": "prepared",
            "source_revision": "b" * 40,
            "nonce": NONCE,
            "profile": None,
            "binding": None,
            "version": 1,
            "delete_attempted": False,
        },
    )
    fixture._save = Mock()
    private = {fixture.intake_path: raw}
    monkeypatch.setattr(HOSTED, "read_private", lambda p: copy.deepcopy(private[p]))
    monkeypatch.setattr(HOSTED, "write_private", lambda p, v: private.update({p: copy.deepcopy(v)}))
    info = SimpleNamespace(st_mode=stat.S_IFREG | 0o600, st_uid=10001, st_nlink=1)
    with monkeypatch.context() as scope:
        scope.setattr(Path, "lstat", lambda p: info)
        scope.setattr(Path, "unlink", lambda p: private.pop(p))
        owner = Mock()
        c = PARENT.HostedControl(fixture, HOSTED, Mock(), Mock(), NONCE, ID(2), ID(4))
        c.db = Mock(side_effect=[0, ID(1), True])
        c.bootstrap(owner, expected_origin=origin)
    owner.assert_called_once_with(fixture.descriptor_path)
    assert fixture.intake_path not in private
    assert c.configuration == private[fixture.descriptor_path] == private[fixture.operator_path]
    return origin, c, private[fixture.operator_path]


def test_reviewed_launch_bootstraps_arms_and_imports_only_chosen_origin(reviewed_launch, tmp_path):
    from fincopilot_api.sandbox_connector import SandboxConfig

    origin, issuer, descriptor = reviewed_launch
    assert SandboxConfig.model_validate(descriptor).provider.expected_connectivity_origin == origin
    ref = "p230_" + origin.lower()
    assert descriptor["provider"]["reviewed_sandbox"] == {
        **reviewed_intake(origin)["reviewed_sandbox"],
        "tenant_id": ID(1),
        "configuration_id": ID(4),
        "reference": ref,
    }
    sql = issuer.db.call_args.args[0]
    assert f"'{ref}','disabled','{origin.lower()}'" in sql
    issuer.actor_identity = Mock(return_value=ID(2))
    issuer.db = Mock(side_effect=[[ID(3)], True])
    assert issuer.arm() == {"phase": "connect_ready", "expected_connectivity_origin": origin}
    assert f"expected_connectivity_origin='{origin.lower()}'" in issuer.db.call_args.args[0]
    c, operator, runner = control(tmp_path)
    c.configuration = descriptor
    assert operator.prepare()["phase"] == "import_action_ready"
    sql = c.db.call_args.args[0]
    assert f"b.connectivity_origin='{origin.lower()}'" in sql
    assert f"cfg.expected_connectivity_origin='{origin.lower()}'" in sql
    runner.assert_called_once()


@pytest.mark.parametrize(
    "key,value",
    [
        ("configuration_id", ID(99)),
        ("tenant_id", ID(99)),
        ("reference", "p225_hosted"),
        ("connector_id", "foreignconnector"),
        ("environment_id", "env_foreign"),
        ("rights_confirmed", False),
        ("dashboard_rechecked", False),
        ("no_charge_confirmed", False),
        ("mx_enrichment", True),
        ("schema_sha256", "0" * 64),
        ("origin", "PLAID"),
    ],
)
def test_changed_review_fails_before_discovery_or_writer(reviewed_launch, tmp_path, key, value):
    _, issuer, descriptor = reviewed_launch
    descriptor["provider"]["reviewed_sandbox"][key] = value
    with pytest.raises(HOSTED.FixtureFailure):
        issuer.fixture.operator_configuration()
    c, operator, runner = control(tmp_path)
    c.configuration = descriptor
    with pytest.raises(IMPORT.CarrierFailure):
        operator.prepare()
    c.db.assert_not_called()
    runner.assert_not_called()


@pytest.mark.parametrize("requested", ["PLAID", "MX", "FINICITY", "mx", "UNSUPPORTED"])
def test_bootstrap_wrong_requested_origin_denied_before_descriptor(requested):
    source = Mock()
    source.planned_origin.return_value = "FINICITY" if requested == "MX" else "MX"
    c = PARENT.HostedControl(source, HOSTED, Mock(), Mock(), NONCE, ID(2), ID(4))
    c.db = Mock(side_effect=[0, ID(1), True])
    with pytest.raises(PARENT.S.StackError):
        c.bootstrap(Mock(), expected_origin=requested)
    source.configure.assert_not_called()
    assert c.db.call_count <= 2


@pytest.mark.parametrize("origin", ["MX", "FINICITY"])
def test_reviewed_origin_cannot_enable_unspecified_hosted_run(origin):
    with pytest.raises(PARENT.S.StackError, match="requires an owned hosted run"):
        PARENT.main(quiltt_expected_origin=origin)


@pytest.mark.parametrize("origin", ["MX", "FINICITY"])
@pytest.mark.parametrize("confirmation", [None, False, 1, "true", "missing"])
def test_unconfirmed_cost_stops_issuer_before_startup(monkeypatch, tmp_path, origin, confirmation):
    raw = reviewed_intake(origin)
    if confirmation == "missing":
        del raw["reviewed_sandbox"]["no_charge_confirmed"]
    else:
        raw["reviewed_sandbox"]["no_charge_confirmed"] = confirmation
    directory = tmp_path / "deployment-records" / "p225-hosted" / ("quiltt-hosted-" + NONCE)
    fixture = HOSTED.HostedFixture(
        directory, {"phase": "prepared", "nonce": NONCE, "source_revision": "a" * 40}
    )
    monkeypatch.setattr(PARENT.S, "ROOT", tmp_path / "checkout")
    monkeypatch.setattr(PARENT, "hosted_module", lambda: HOSTED)
    monkeypatch.setattr(HOSTED.HostedFixture, "open", Mock(return_value=fixture))
    read = Mock(return_value=raw)
    monkeypatch.setattr(HOSTED, "read_private", read)
    revision = Mock(side_effect=[SimpleNamespace(stdout="a" * 40)])
    monkeypatch.setattr(PARENT.subprocess, "run", revision)
    startup = Mock(side_effect=AssertionError("unexpected issuer startup"))
    monkeypatch.setattr(PARENT, "start_identity_services", startup)

    with pytest.raises(HOSTED.FixtureFailure) as failure:
        PARENT.main(hosted_run_dir=directory, quiltt_expected_origin=origin)
    assert raw["api_key"] not in str(failure.value)
    read.assert_called_once_with(fixture.intake_path)
    revision.assert_called_once()
    assert revision.call_args.args[0] == ["git", "rev-parse", "HEAD"]
    startup.assert_not_called()
    assert not directory.exists()


@pytest.mark.parametrize("origin", ["MX", "FINICITY"])
@pytest.mark.parametrize(
    "settings",
    [
        None,
        {},
        {"MX": False},
        {"FINICITY": False},
        {"MX": True, "FINICITY": True},
        {"MX": True, "FINICITY": False},
        {"MX": False, "FINICITY": True},
        {"MX": 0, "FINICITY": False},
        {"MX": False, "FINICITY": "false"},
        {"MX": False, "FINICITY": False, "extra": False},
    ],
)
def test_basic_launch_rejects_unchecked_or_extended_history(origin, settings):
    raw = reviewed_intake(origin)
    if settings is None:
        del raw["extended_history"]
    else:
        raw["extended_history"] = settings
    with pytest.raises(HOSTED.FixtureFailure):
        HOSTED.intake(raw)


@pytest.mark.parametrize("origin", ["MX", "FINICITY"])
def test_extended_launch_requires_two_exact_observations_and_independent_approval(origin):
    raw = reviewed_intake(origin)
    raw["extended_history"] = {"MX": True, "FINICITY": True}
    raw["extended_history_no_charge_confirmed"] = True
    assert HOSTED.intake(raw) == raw
    for change in (False, None, 1, "true"):
        with pytest.raises(HOSTED.FixtureFailure):
            HOSTED.intake({**raw, "extended_history_no_charge_confirmed": change})
    for settings in (
        {"MX": False, "FINICITY": False},
        {"MX": True, "FINICITY": False},
        {"MX": 1, "FINICITY": True},
        {"MX": True},
    ):
        with pytest.raises(HOSTED.FixtureFailure):
            HOSTED.intake({**raw, "extended_history": settings})
    for field in (
        "no_charge_confirmed",
        "dashboard_rechecked",
        "rights_confirmed",
        "mx_enrichment",
    ):
        pin = raw["reviewed_sandbox"]
        with pytest.raises(HOSTED.FixtureFailure):
            HOSTED.intake({**raw, "reviewed_sandbox": {**pin, field: not pin[field]}})


@pytest.mark.parametrize("reason", ["db_cancelled", "rate_limited", "page_limit", "private"])
def test_interruption_is_unconfirmed_and_never_retried(tmp_path, reason):
    c, operator, _ = control(tmp_path)
    operator.prepare()
    c.db.return_value = [{"id": ID(20), "idempotency_key": operator._pins["request_id"]}]
    result = {"phase": "operation_unconfirmed", "reason": reason}
    c.compose.return_value = json.dumps(result)
    if reason == "private":
        with pytest.raises(IMPORT.CarrierFailure):
            operator.execute()
    else:
        assert operator.execute() == result
    with pytest.raises(IMPORT.CarrierFailure):
        operator.execute()
    c.compose.assert_called_once()


def test_resume_dispatches_only_to_private_resume():
    operator = Mock()
    parent = SimpleNamespace(imports=operator)
    assert (
        PARENT.HostedControl.dispatch(parent, {"op": "resume_import"})
        is operator.resume.return_value
    )
    operator.resume.assert_called_once_with()
    operator.execute.assert_not_called()
    parent.imports = None
    with pytest.raises(PARENT.S.StackError):
        PARENT.HostedControl.dispatch(parent, {"op": "resume_import"})


def prepared_delivery(tmp_path, monkeypatch, origin="MX"):
    c, operator, runner = control(tmp_path)
    if origin != "PLAID":
        _, _, c.configuration = reviewed_descriptor(tmp_path, monkeypatch, origin)
    operator.prepare()
    c.db.return_value = [{"id": ID(20), "idempotency_key": operator._pins["request_id"]}]
    value = json.loads(runner.call_args.kwargs["input"])["value"]
    digest = hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return c, operator, digest


def pause(checkpoint=20, pages=20):
    return {"phase": "paused", "pages": pages, "checkpoint": checkpoint}


def complete():
    return {
        "phase": "complete",
        "pages": 3,
        "duplicate_delivery_idle": True,
        "transport": "restricted_db_direct",
        "broker_tested": False,
    }


@pytest.mark.parametrize("proof", [True, False])
def test_mx_resumes_only_same_checkpoint_and_requires_replay_proof(tmp_path, monkeypatch, proof):
    c, operator, digest = prepared_delivery(tmp_path, monkeypatch)
    c.compose.return_value = json.dumps(pause())
    assert operator.execute() == pause()
    c.compose.return_value = json.dumps(pause(39, 19))
    assert operator.resume() == pause(39, 19)
    assert json.loads(c.compose.call_args.kwargs["stdin"]) == {
        "op": "resume",
        "run_id": ID(20),
        "checkpoint": 20,
        "digest": digest,
    }
    sql = c.db.call_args.args[0]
    assert all(
        pin in sql
        for pin in ("page_revision", "lease_id", "exhausted", "active", "error_code", ID(9))
    )
    c.compose.return_value = json.dumps(complete())
    assert operator.resume() == complete()
    assert json.loads(c.compose.call_args.kwargs["stdin"])["checkpoint"] == 39
    with pytest.raises(IMPORT.CarrierFailure):
        operator.resume()
    assert c.compose.call_count == 3
    second = [{"id": ID(21), "idempotency_key": operator._pins["replay_request_id"]}]
    c.db.side_effect = [second, second, proof]
    c.compose.return_value = json.dumps(pause())
    assert operator.execute() == pause()
    c.compose.return_value = json.dumps(complete())
    if proof:
        assert operator.resume() == complete()
    else:
        with pytest.raises(IMPORT.CarrierFailure):
            operator.resume()
    assert c.compose.call_count == 5
    assert json.loads(c.compose.call_args.kwargs["stdin"])["run_id"] == ID(21)


@pytest.mark.parametrize("origin", ["FINICITY", "PLAID"])
def test_non_mx_pause_is_invalid(tmp_path, monkeypatch, origin):
    c, operator, _ = prepared_delivery(tmp_path, monkeypatch, origin)
    c.compose.return_value = json.dumps(pause())
    with pytest.raises(IMPORT.CarrierFailure):
        operator.execute()
    with pytest.raises(IMPORT.CarrierFailure):
        operator.resume()
    c.compose.assert_called_once()


@pytest.mark.parametrize(
    "drift",
    ["run", "key", "unknown", "lost", "extra", "stale", "gap", "invalid_batch", "unconfirmed"],
)
def test_mx_resume_never_accepts_drift_or_reuses_uncertain_permission(tmp_path, monkeypatch, drift):
    c, operator, _ = prepared_delivery(tmp_path, monkeypatch)
    with pytest.raises(IMPORT.CarrierFailure):
        operator.resume()
    c.compose.return_value = json.dumps(pause())
    assert operator.execute() == pause()
    original = c.db.return_value
    if drift == "run":
        c.db.return_value = [dict(original[0], id=ID(31))]
    elif drift == "key":
        c.db.return_value = [dict(original[0], idempotency_key=operator._pins["replay_request_id"])]
    elif drift == "lost":
        c.compose.side_effect = TimeoutError()
    else:
        c.compose.return_value = json.dumps(
            {
                "unknown": {"phase": "unknown"},
                "extra": dict(pause(40), token="private"),
                "stale": pause(),
                "gap": pause(41),
                "invalid_batch": pause(38, 18),
                "unconfirmed": {"phase": "operation_unconfirmed", "reason": "page_limit"},
            }[drift]
        )
    if drift == "unconfirmed":
        assert operator.resume()["phase"] == "operation_unconfirmed"
    else:
        with pytest.raises(IMPORT.CarrierFailure):
            operator.resume()
    expected = 1 if drift in {"run", "key"} else 2
    assert c.compose.call_count == expected
    c.db.return_value = original
    c.compose.side_effect = None
    c.compose.return_value = json.dumps(complete())
    with pytest.raises(IMPORT.CarrierFailure):
        operator.resume()
    with pytest.raises(IMPORT.CarrierFailure):
        operator.execute()
    assert c.compose.call_count == expected


def test_resume_rejects_more_work_at_cumulative_mx_page_limit(tmp_path, monkeypatch):
    c, operator, _ = prepared_delivery(tmp_path, monkeypatch)
    c.compose.return_value = json.dumps(pause())
    assert operator.execute() == pause()
    for checkpoint in (40, 60):
        c.compose.return_value = json.dumps(pause(checkpoint))
        assert operator.resume() == pause(checkpoint)
    c.compose.return_value = json.dumps(pause(80))
    with pytest.raises(IMPORT.CarrierFailure):
        operator.resume()
    with pytest.raises(IMPORT.CarrierFailure):
        operator.resume()
    assert c.compose.call_count == 4


@pytest.mark.parametrize("state", ["expired", "no_active_checkpoint", "revoked", "duplicate_phase"])
def test_mx_resume_requires_unexpired_control_and_live_checkpoint(tmp_path, monkeypatch, state):
    c, operator, _ = prepared_delivery(tmp_path, monkeypatch)
    c.compose.return_value = json.dumps(pause())
    assert operator.execute() == pause()
    with pytest.raises(IMPORT.CarrierFailure):
        operator.execute()
    if state == "expired":
        monkeypatch.setattr(IMPORT, "time", SimpleNamespace(time=lambda: operator._expires))
    elif state == "revoked":
        operator.revoke()
    elif state == "duplicate_phase":
        c.compose.return_value = (
            '{"phase":"operation_unconfirmed","phase":"paused","pages":20,"checkpoint":40}'
        )
    else:
        c.db.return_value = []
    with pytest.raises(IMPORT.CarrierFailure):
        operator.resume()
    assert c.compose.call_count == (2 if state == "duplicate_phase" else 1)
