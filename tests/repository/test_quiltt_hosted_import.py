"""L0 fixture-authority and real-executor orchestration; no provider/VM proof."""

import importlib.util
import json
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import httpx2
import pytest
from fastapi import FastAPI, HTTPException

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "owned_quiltt_import", ROOT / "scripts/quiltt-hosted-import.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
NONCE = "a" * 32


def uid(index):
    return "00000000-0000-4000-8000-" + str(index).zfill(12)


def config():
    return {
        "schema_version": 1,
        "nonce": NONCE,
        "tenant_id": uid(1),
        "actor_id": uid(2),
        "workspace_id": uid(3),
        "configuration_id": uid(4),
        "context_id": uid(5),
        "profile_id": uid(6),
        "remote_profile_uuid": uid(7),
        "external_profile_id": "p_Synthetic",
        "binding_id": uid(8),
        "worker_principal_id": uid(9),
        "request_id": uid(10),
        "replay_request_id": uid(11),
        "provider": {
            "reference": "p225_hosted",
            "api_key": "synthetic-key-" + "x" * 32,
            "environment": "sandbox",
            "api_version": "2026-04-01",
            "expected_connectivity_origin": "PLAID",
        },
        "environment_id": "env_Synthetic",
        "cursor_key": "b" * 64,
        "worker_database_url": "postgresql+psycopg://fincopilot_worker:"
        + "c" * 64
        + "@postgres:5432/fincopilot_demo",
        "expires_at": int(time.time()) + 300,
    }


def settings():
    return SimpleNamespace(
        app_env="development",
        data_mode="synthetic",
        instance_id=NONCE,
        app_origin="http://localhost:13000",
    )


@pytest.fixture
def enabled(monkeypatch):
    for key, value in {
        "FINCOPILOT_OWNED_QUILTT_IMPORT": NONCE,
        "FINCOPILOT_INSTANCE_ID": NONCE,
        "FINCOPILOT_APP_ENV": "development",
        "FINCOPILOT_DATA_MODE": "synthetic",
    }.items():
        monkeypatch.setenv(key, value)


def test_control_is_exact_private_scope_and_copies_mutable_input():
    value = config()
    result = MODULE.validate_control(value, NONCE)
    value["provider"]["api_key"] = "changed"
    assert result["provider"]["api_key"] != "changed"
    assert "api_key" not in repr(MODULE.HostedImport(SimpleNamespace(), Path("/private"), NONCE))


@pytest.mark.parametrize(
    "change",
    [
        {"schema_version": True},
        {"nonce": "d" * 32},
        {"actor_id": "not-a-principal"},
        {"expires_at": 0},
        {"expires_at": int(time.time()) + 10000},
        {"expires_at": True},
        {"cursor_key": "unknown"},
        {"environment_id": "production"},
        {
            "worker_database_url": "postgresql+psycopg://fincopilot_migrator:private@postgres/fincopilot_demo"
        },
        {
            "worker_database_url": "postgresql+psycopg://fincopilot_worker:"
            + "c" * 64
            + "@foreign.invalid/fincopilot_demo"
        },
        {"worker_database_url": config()["worker_database_url"] + "?options=private"},
        {"external_profile_id": "private-other-provider"},
        {"request_id": uid(11)},
        {"arbitrary_sql": "private"},
    ],
)
def test_untrusted_scope_and_transport_inputs_fail_without_reflection(change):
    with pytest.raises(MODULE.ImportUnavailable, match="^Owned Sandbox import unavailable$"):
        MODULE.validate_control({**config(), **change}, NONCE)


@pytest.mark.parametrize(
    "change",
    [
        {"expected_connectivity_origin": "MOCK"},
        {"environment": "production"},
        {"api_version": "latest"},
        {"host": "https://foreign.invalid"},
    ],
)
def test_provider_configuration_cannot_select_other_origin_or_host(change):
    value = config()
    value["provider"].update(change)
    with pytest.raises(MODULE.ImportUnavailable):
        MODULE.validate_control(value, NONCE)


def test_private_file_custody_and_json_parser_are_fail_closed(tmp_path):
    path = tmp_path / "quiltt-import.private.json"
    value = config()
    path.write_text(json.dumps(value), encoding="utf-8")
    path.chmod(0o600)
    if not hasattr(os, "O_NOFOLLOW"):
        with pytest.raises(MODULE.ImportUnavailable):
            MODULE.load_control(path, NONCE)
        return
    assert MODULE.load_control(path, NONCE)[0] == value
    for content in [
        '{"nonce":"private","nonce":"private"}',
        '{"expires_at":NaN}',
        "x" * (MODULE.MAX_BYTES + 1),
    ]:
        path.write_text(content, encoding="utf-8")
        with pytest.raises(MODULE.ImportUnavailable):
            MODULE.load_control(path, NONCE)
    path.write_text(json.dumps(config()), encoding="utf-8")
    path.chmod(0o644)
    with pytest.raises(MODULE.ImportUnavailable):
        MODULE.load_control(path, NONCE)


def test_private_control_rejects_hardlink_and_postread_rewrite(tmp_path, monkeypatch):
    path = tmp_path / "quiltt-import.private.json"
    raw = json.dumps(config())
    path.write_text(raw, encoding="utf-8")
    path.chmod(0o600)
    alias = tmp_path / "alias.private.json"
    os.link(path, alias)
    with pytest.raises(MODULE.ImportUnavailable):
        MODULE.load_control(path, NONCE)
    alias.unlink()
    original = MODULE.os.fdopen
    observed = []

    def changing(*args, **kwargs):
        stream = original(*args, **kwargs)

        class Changed:
            def __enter__(self):
                return self

            def __exit__(self, *_):
                stream.close()

            def read(self, limit):
                value = stream.read(limit)
                path.write_text(raw + " ", encoding="utf-8")
                observed.append(True)
                return value

        return Changed()

    monkeypatch.setattr(MODULE.os, "fdopen", changing)
    with pytest.raises(MODULE.ImportUnavailable):
        MODULE.load_control(path, NONCE)
    if hasattr(os, "O_NOFOLLOW"):
        assert observed == [True]


@pytest.mark.parametrize(
    "name,value",
    [
        ("app_env", "review"),
        ("app_env", "production"),
        ("data_mode", "real"),
        ("instance_id", "d" * 32),
        ("app_origin", "https://foreign.invalid"),
    ],
)
def test_mounting_refuses_other_environment_before_adding_routes(enabled, name, value):
    app = FastAPI()
    app.state.settings = settings()
    setattr(app.state.settings, name, value)
    count = len(app.routes)
    with pytest.raises(MODULE.ImportUnavailable):
        MODULE.install(
            app, control_path=Path("/private/quiltt-import.private.json"), expected_nonce=NONCE
        )
    assert len(app.routes) == count


def test_default_app_and_missing_explicit_optin_do_not_gain_import_surface(monkeypatch):
    app = FastAPI()
    app.state.settings = settings()
    monkeypatch.delenv("FINCOPILOT_OWNED_QUILTT_IMPORT", raising=False)
    with pytest.raises(MODULE.ImportUnavailable):
        MODULE.install(
            app, control_path=Path("/private/quiltt-import.private.json"), expected_nonce=NONCE
        )
    assert not any(getattr(route, "path", "").startswith(MODULE.PREFIX) for route in app.routes)


@pytest.mark.asyncio
async def test_fixture_mount_is_lazy_not_in_openapi_and_uses_real_auth_dependency(enabled):
    app = FastAPI()
    app.state.settings = settings()
    app.state.sessions_store = SimpleNamespace()
    app.state.oidc = SimpleNamespace()
    MODULE.install(
        app, control_path=Path("/nonexistent/quiltt-import.private.json"), expected_nonce=NONCE
    )
    assert app.openapi()["paths"] == {}
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app), base_url="http://localhost:13000"
    ) as client:
        for path, method in [
            ("", "GET"),
            ("/client.js", "GET"),
            ("/initial", "POST"),
            ("/replay", "POST"),
            ("/status", "GET"),
        ]:
            response = await client.request(
                method, MODULE.PREFIX + path, json={} if method == "POST" else None
            )
            assert response.status_code == 401


@pytest.fixture
def owner_flow(monkeypatch, enabled):
    from fincopilot_api import balance_sync, browser_tenants, initial_sync
    from fincopilot_api.identity import Principal
    from fincopilot_api.provider_usage import OwnerMeter
    from fincopilot_api.sessions import require_principal

    value, app = config(), FastAPI()
    app.state.settings = settings()
    app.state.sessions = object()
    flow = SimpleNamespace(
        depth=0,
        calls=[],
        stale=False,
        wrong_guard=False,
        states={},
        receipts={},
        rows=[
            (
                UUID(uid(40)),
                1,
                -12345,
                -12345,
                "debit_negative",
                "USD",
                2,
                "2026-12-01",
                "posted",
                None,
                None,
            )
        ],
    )
    principal = Principal(id=UUID(value["actor_id"]), email=None)
    monkeypatch.setattr(
        MODULE, "load_control", lambda *_: (MODULE.validate_control(value, NONCE), b"fixed-digest")
    )
    context = SimpleNamespace(
        scope=SimpleNamespace(user_id=principal.id, tenant_id=UUID(value["tenant_id"]))
    )
    context.require_scope = lambda scope: (
        (_ for _ in ()).throw(AssertionError("Inactive context"))
        if flow.depth != 1 or scope is not context.scope
        else None
    )

    async def execute(query, parameters=None):
        sql = str(query)
        if "infra.environment_guard" in sql:
            return SimpleNamespace(
                one=lambda: ("development", "synthetic", "fincopilot-dev", NONCE)
            )
        raise AssertionError("unexpected unstreamed query")

    async def stream(query, parameters):
        sql = str(query)
        assert query.get_execution_options()["yield_per"] == 64
        assert "ORDER BY" not in sql
        assert "WITH verified_accounts AS MATERIALIZED" in sql
        assert "headers AS MATERIALIZED" in sql
        assert "SELECT account_id FROM verified_accounts" in sql
        assert "t.tenant_id=:tenant AND t.source_workspace_id=:workspace" in sql
        assert "tenant_id=:tenant AND workspace_id=:workspace" in sql
        assert "AND binding_id=:binding" in sql
        assert "v.source_workspace_id=t.source_workspace_id" in sql
        assert "v.transaction_id=t.id AND v.revision=t.source_revision" in sql
        assert sql.index("LIMIT :limit") < sql.index("LEFT JOIN LATERAL")
        assert parameters == {
            "tenant": UUID(value["tenant_id"]),
            "workspace": UUID(value["workspace_id"]),
            "binding": UUID(value["binding_id"]),
            "limit": MODULE.MAX_ROWS + 1,
        }

        class Rows:
            async def __aiter__(self):
                for row in flow.rows:
                    yield row
                if getattr(flow, "interrupt_stream", False):
                    raise RuntimeError("private read failed")

            async def close(self):
                flow.stream_closed = True

        flow.stream_closed = False
        return Rows()

    async def scalar(query, parameters):
        sql = str(query)
        if "app.profile_resolve" in sql:
            flow.calls.append("guard")
            if flow.wrong_guard:
                return None
            return {
                "state": "active",
                "id": value["context_id"],
                "tenant_id": value["tenant_id"],
                "actor_user_id": value["actor_id"],
                "configuration_id": value["configuration_id"],
                "profile_id": value["profile_id"],
                "remote_uuid": value["remote_profile_uuid"],
                "external_id": value["external_profile_id"],
                "adapter": "quiltt",
                "environment": "sandbox",
                "configuration_ref": value["provider"]["reference"],
            }
        if "SELECT EXISTS" in sql:
            number = 1 if parameters["key"] == UUID(value["request_id"]) else 2
            return UUID(uid(50 + number)) in flow.states
        assert "FROM app.provider_source_bindings" in sql
        return UUID(value["binding_id"])

    context.session = SimpleNamespace(execute=execute, scalar=scalar, stream=stream)

    @asynccontextmanager
    async def browser(request, actual_principal, tenant):
        assert actual_principal is principal and tenant == UUID(value["tenant_id"])
        if flow.stale:
            raise HTTPException(409)
        flow.depth += 1
        try:
            yield context
        finally:
            flow.depth -= 1

    async def prepare(actual_context, binding):
        assert (
            actual_context is context and flow.depth == 1 and binding == UUID(value["binding_id"])
        )
        flow.calls.append("balance_prepare")
        return SimpleNamespace(
            tenant=UUID(value["tenant_id"]),
            binding=binding,
            profile_id=value["external_profile_id"],
            connectivity_origin="plaid",
            adapter="quiltt",
            environment="sandbox",
            configuration_ref=value["provider"]["reference"],
            proof={"revision": 1},
        )

    async def schedule(actual_context, binding, worker, kind, key):
        assert (
            actual_context is context
            and flow.depth == 1
            and worker == UUID(value["worker_principal_id"])
        )
        assert binding == UUID(value["binding_id"]) and kind == "initial"
        number = 1 if key == UUID(value["request_id"]) else 2
        assert key == UUID(value["request_id" if number == 1 else "replay_request_id"])
        run = UUID(uid(50 + number))
        flow.states.setdefault(run, "pending")
        flow.calls.append("schedule" + str(number))
        return run

    async def state(actual_context, run):
        assert actual_context is context and flow.depth == 1
        return {
            "stage": flow.states[run],
            "pages": 1,
            "accepted": 1,
            "created": int(run == UUID(uid(51))),
            "issues": 0,
            "available_pages_exhausted": True,
            **flow.receipts.get(run, {}),
        }

    async def commit(actual_context, scope, rows, retrieved):
        assert actual_context is context and flow.depth == 1 and retrieved.tzinfo is not None
        assert rows == ("private-provider-observation",)
        flow.calls.append("balance_commit")
        return (UUID(uid(60)),)

    async def meter(*_):
        return SimpleNamespace()

    @asynccontextmanager
    async def reader(scope):
        assert flow.depth == 0
        flow.calls.append("reader_open")

        async def fetch(actual_scope):
            assert scope is actual_scope and flow.depth == 0
            flow.calls.append("provider_read")
            if getattr(flow, "read_failure", False):
                raise RuntimeError("private-provider-payload")
            if getattr(flow, "after_read", None):
                flow.after_read()
            return ("private-provider-observation",)

        try:
            yield SimpleNamespace(fetch=fetch)
        finally:
            flow.calls.append("reader_closed")

    monkeypatch.setattr(browser_tenants, "browser_tenant_transaction", browser)
    monkeypatch.setattr(balance_sync, "prepare", prepare)
    monkeypatch.setattr(balance_sync, "commit", commit)
    monkeypatch.setattr(initial_sync, "schedule", schedule)
    monkeypatch.setattr(initial_sync, "status", state)
    monkeypatch.setattr(OwnerMeter, "for_binding", meter)
    monkeypatch.setattr(MODULE, "runtime", lambda _: SimpleNamespace(balance_reader=reader))

    async def authenticated():
        return principal

    app.dependency_overrides[require_principal] = authenticated
    controller = MODULE.install(
        app, control_path=Path("/private/quiltt-import.private.json"), expected_nonce=NONCE
    )
    flow.app, flow.controller, flow.value, flow.principal = app, controller, value, principal
    flow.context = context
    return flow


@pytest.mark.asyncio
async def test_real_endpoint_orchestrates_owner_schedule_and_balance_fetch_between_fresh_contexts(
    owner_flow,
):
    flow = owner_flow
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(flow.app), base_url="http://localhost:13000"
    ) as client:
        response = await client.post(MODULE.PREFIX + "/initial", json={})
        assert response.status_code == 200
        assert response.json() == {"phase": "scheduled", "pass": 1, "balance_observations": 1}
        assert response.headers["cache-control"] == "no-store"
        calls = list(flow.calls)
        assert await client.post(MODULE.PREFIX + "/initial", json={}) is not None
        assert flow.calls == calls + [
            "guard",
            "balance_prepare",
        ]  # Fresh source proof; no GET or reschedule.
    assert (
        flow.calls.index("schedule1")
        < flow.calls.index("provider_read")
        < flow.calls.index("balance_commit")
    )
    assert (
        flow.calls.count("guard") == 3
        and flow.calls.count("reader_closed") == 1
        and flow.depth == 0
    )


@pytest.mark.asyncio
async def test_explicit_second_read_uses_second_fixed_key_and_preserves_private_canonical_fingerprint(
    owner_flow,
):
    flow = owner_flow
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(flow.app), base_url="http://localhost:13000"
    ) as client:
        assert (await client.post(MODULE.PREFIX + "/replay", json={})).status_code == 409
        assert (await client.post(MODULE.PREFIX + "/initial", json={})).status_code == 200
        assert (await client.post(MODULE.PREFIX + "/replay", json={})).status_code == 409
        flow.states[UUID(uid(51))] = "complete"
        first = (await client.get(MODULE.PREFIX + "/status")).json()
        assert first["canonical_count"] == 1 and not first["canonical_second_read_unchanged"]
        assert (await client.post(MODULE.PREFIX + "/replay", json={})).status_code == 200
        flow.states[UUID(uid(52))] = "complete"
        second = (await client.get(MODULE.PREFIX + "/status")).json()
        assert second["canonical_second_read_unchanged"] and not second["broker_tested"]
        text = json.dumps(second)
        for private in [
            flow.value["actor_id"],
            flow.value["external_profile_id"],
            "12345",
            "fingerprint",
            "api_key",
        ]:
            assert private not in text
        flow.rows = [
            (
                UUID(uid(40)),
                2,
                -12346,
                -12346,
                "debit_negative",
                "USD",
                2,
                "2026-12-01",
                "posted",
                None,
                None,
            )
        ]
        assert not (await client.get(MODULE.PREFIX + "/status")).json()[
            "canonical_second_read_unchanged"
        ]


@pytest.mark.asyncio
@pytest.mark.parametrize("invalid", ["missing_version", "overflow"])
async def test_partial_canonical_snapshot_cannot_authorize_replay(owner_flow, invalid):
    flow = owner_flow
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(flow.app), base_url="http://localhost:13000"
    ) as client:
        assert (await client.post(MODULE.PREFIX + "/initial", json={})).status_code == 200
        flow.states[UUID(uid(51))] = "complete"
        if invalid == "missing_version":
            flow.rows.append((UUID(uid(41)), 1, *([None] * 9)))
        else:
            flow.rows *= MODULE.MAX_ROWS + 1
        assert (await client.get(MODULE.PREFIX + "/status")).status_code == 404
        assert (await client.post(MODULE.PREFIX + "/replay", json={})).status_code == 409
        assert flow.calls.count("provider_read") == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "partial",
    [
        {"issues": 1},
        {"pages": 0},
        {"available_pages_exhausted": False},
        {"accepted": 0},
        {"accepted": 1, "created": 2},
    ],
)
async def test_incomplete_first_receipt_is_visible_but_cannot_authorize_replay(owner_flow, partial):
    flow = owner_flow
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(flow.app), base_url="http://localhost:13000"
    ) as client:
        assert (await client.post(MODULE.PREFIX + "/initial", json={})).status_code == 200
        flow.states[UUID(uid(51))] = "complete"
        flow.receipts[UUID(uid(51))] = partial
        status = (await client.get(MODULE.PREFIX + "/status")).json()
        assert status["canonical_count"] == 1
        assert partial.items() <= status["runs"][0].items()
        assert (await client.post(MODULE.PREFIX + "/replay", json={})).status_code == 409
        assert flow.calls.count("provider_read") == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "replay",
    [{"accepted": 1}, {"accepted": 3}, {"issues": 1}, {"available_pages_exhausted": False}],
)
async def test_retained_history_cannot_mask_different_replay_coverage(owner_flow, replay):
    flow = owner_flow
    flow.rows.append((UUID(uid(41)), *flow.rows[0][1:]))
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(flow.app), base_url="http://localhost:13000"
    ) as client:
        assert (await client.post(MODULE.PREFIX + "/initial", json={})).status_code == 200
        flow.states[UUID(uid(51))] = "complete"
        flow.receipts[UUID(uid(51))] = {"accepted": 2, "created": 2}
        assert (await client.get(MODULE.PREFIX + "/status")).json()["canonical_count"] == 2
        assert (await client.post(MODULE.PREFIX + "/replay", json={})).status_code == 200
        flow.states[UUID(uid(52))] = "complete"
        flow.receipts[UUID(uid(52))] = {"accepted": 2, **replay}
        status = (await client.get(MODULE.PREFIX + "/status")).json()
        assert status["canonical_count"] == 2
        assert not status["canonical_second_read_unchanged"]


@pytest.mark.asyncio
@pytest.mark.parametrize("before_action", [True, False])
async def test_first_receipt_must_still_match_the_original_baseline(owner_flow, before_action):
    flow = owner_flow
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(flow.app), base_url="http://localhost:13000"
    ) as client:
        assert (await client.post(MODULE.PREFIX + "/initial", json={})).status_code == 200
        flow.states[UUID(uid(51))] = "complete"
        assert (await client.get(MODULE.PREFIX + "/status")).status_code == 200
        if before_action:
            flow.receipts[UUID(uid(51))] = {"available_pages_exhausted": False}
            assert (await client.post(MODULE.PREFIX + "/replay", json={})).status_code == 409
            assert flow.calls.count("provider_read") == 1
        else:
            assert (await client.post(MODULE.PREFIX + "/replay", json={})).status_code == 200
            flow.states[UUID(uid(52))] = "complete"
            for run in flow.states:
                flow.receipts[run] = {"accepted": 2}
            status = (await client.get(MODULE.PREFIX + "/status")).json()
            assert not status["canonical_second_read_unchanged"]


@pytest.mark.asyncio
async def test_foreign_actor_stale_session_mapping_and_nonempty_body_do_not_schedule_or_fetch(
    owner_flow,
):
    flow = owner_flow
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(flow.app), base_url="http://localhost:13000"
    ) as client:
        for body in [
            {"actor_id": flow.value["actor_id"]},
            {"request_id": uid(100)},
            {"sql": "private"},
        ]:
            assert (await client.post(MODULE.PREFIX + "/initial", json=body)).status_code == 409
        assert (
            await client.post(
                MODULE.PREFIX + "/initial",
                content=b"x" * 129,
                headers={"content-type": "application/json"},
            )
        ).status_code == 409
        flow.stale = True
        assert (await client.post(MODULE.PREFIX + "/initial", json={})).status_code == 409
        flow.stale = False
        flow.wrong_guard = True
        assert (await client.post(MODULE.PREFIX + "/initial", json={})).status_code == 409
        flow.wrong_guard = False
        flow.principal.id = UUID(uid(101))
        assert (await client.post(MODULE.PREFIX + "/initial", json={})).status_code == 409
    assert not any(call.startswith("schedule") or call == "provider_read" for call in flow.calls)


@pytest.mark.asyncio
async def test_unknown_read_never_blindly_retries_and_closes_reader(owner_flow):
    flow = owner_flow
    flow.read_failure = True
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(flow.app), base_url="http://localhost:13000"
    ) as client:
        assert (await client.post(MODULE.PREFIX + "/initial", json={})).status_code == 503
        assert (await client.post(MODULE.PREFIX + "/initial", json={})).status_code == 409
    assert flow.calls.count("provider_read") == flow.calls.count("reader_closed") == 1
    assert "balance_commit" not in flow.calls and flow.depth == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("failed_pass", [1, 2])
async def test_worker_completion_cannot_certify_an_unknown_balance_outcome(owner_flow, failed_pass):
    flow = owner_flow
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(flow.app), base_url="http://localhost:13000"
    ) as client:
        for number, name in enumerate(("initial", "replay"), 1):
            flow.read_failure = number == failed_pass
            result = await client.post(MODULE.PREFIX + "/" + name, json={})
            assert result.status_code == (503 if flow.read_failure else 200)
            # The transaction schedule can already be durable when balance acquisition fails.
            flow.states[UUID(uid(50 + number))] = "complete"
            status = await client.get(MODULE.PREFIX + "/status")
            assert status.status_code == 200
            assert status.json()["runs"][-1]["stage"] == "complete"
            assert not status.json()["canonical_second_read_unchanged"]
            if flow.read_failure:
                break
        flow.read_failure = False
        assert (await client.post(MODULE.PREFIX + "/replay", json={})).status_code == 409
        assert flow.calls.count("provider_read") == failed_pass
        assert flow.calls.count("balance_commit") == failed_pass - 1


@pytest.mark.asyncio
async def test_fresh_controller_refuses_durable_prior_schedule_before_balance_reacquisition(
    owner_flow,
):
    flow = owner_flow
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(flow.app), base_url="http://localhost:13000"
    ) as client:
        assert (await client.post(MODULE.PREFIX + "/initial", json={})).status_code == 200
        pending = (await client.get(MODULE.PREFIX + "/status")).json()
        assert pending["runs"][0]["stage"] == "pending"
    before = flow.calls.count("provider_read")
    fresh = MODULE.HostedImport(flow.app, Path("/private/quiltt-import.private.json"), NONCE)
    with pytest.raises(MODULE.ImportUnavailable):
        await fresh.action(SimpleNamespace(app=flow.app), flow.principal, 1)
    assert flow.calls.count("provider_read") == before
    assert flow.calls.count("schedule1") == 1


@pytest.mark.asyncio
async def test_session_change_during_read_blocks_balance_commit_and_never_retries(owner_flow):
    flow = owner_flow
    flow.after_read = lambda: setattr(flow, "stale", True)
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(flow.app), base_url="http://localhost:13000"
    ) as client:
        assert (await client.post(MODULE.PREFIX + "/initial", json={})).status_code == 409
        flow.stale = False
        assert (await client.post(MODULE.PREFIX + "/initial", json={})).status_code == 409
    assert "balance_commit" not in flow.calls and flow.depth == 0
    assert flow.calls.count("reader_closed") == flow.calls.count("provider_read") == 1


@pytest.mark.asyncio
async def test_helper_page_and_external_script_are_guarded_private_metadata_only(
    owner_flow, monkeypatch
):
    from fincopilot_api import browser_tenants, tenancy

    flow = owner_flow

    @asynccontextmanager
    async def locked(request, principal):
        assert principal is flow.principal
        yield SimpleNamespace(database=flow.context.session)

    async def active(*_):
        return SimpleNamespace(tenant_id=UUID(flow.value["tenant_id"]))

    @asynccontextmanager
    async def tenant(database, principal, tenant_id):
        assert database is flow.context.session and principal is flow.principal
        assert tenant_id == UUID(flow.value["tenant_id"])
        flow.depth += 1
        try:
            yield flow.context
        finally:
            flow.depth -= 1

    monkeypatch.setattr(browser_tenants, "locked_session", locked)
    monkeypatch.setattr(browser_tenants, "revalidate", active)
    monkeypatch.setattr(tenancy, "tenant_context", tenant)
    # install captures its guards when mounted, so use a new explicit mount.
    app = FastAPI()
    app.state.settings = settings()
    app.state.sessions = object()
    app.dependency_overrides.update(flow.app.dependency_overrides)
    MODULE.install(
        app, control_path=Path("/private/quiltt-import.private.json"), expected_nonce=NONCE
    )
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(app), base_url="http://localhost:13000"
    ) as client:
        for path, media in [("", "text/html"), ("/client.js", "application/javascript")]:
            response = await client.get(MODULE.PREFIX + path)
            assert response.status_code == 200 and media in response.headers["content-type"]
            assert response.headers["cache-control"] == "no-store"
            assert "script-src 'self'" in response.headers["content-security-policy"]
            for private in [flow.value["actor_id"], flow.value["provider"]["api_key"], "12345"]:
                assert private not in response.text


def private_failure(kind):
    private = "private-secret-input-https://private.invalid/?token=" + uid(2)
    if kind == "database":
        from sqlalchemy.exc import DBAPIError

        original = type("PrivateDatabaseError", (Exception,), {"sqlstate": "42501"})(private)
        return DBAPIError("SELECT '" + private + "'", {"private": private}, original)
    if kind == "model":
        from pydantic import BaseModel, ValidationError

        class Input(BaseModel):
            value: int

        try:
            Input.model_validate({"value": private})
        except ValidationError as error:
            return error
    return type("PrivateSecretExceptionName", (RuntimeError,), {})(private)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kind,category,state",
    [
        ("database", "DBAPIError", "42501"),
        ("model", "model_validation", None),
        ("custom", "unexpected", None),
    ],
)
@pytest.mark.parametrize(
    "method,path,status,operation",
    [
        ("GET", "", 500, "html"),
        ("GET", "/client.js", 500, "script"),
        ("POST", "/initial", 503, "initial"),
        ("POST", "/replay", 503, "replay"),
        ("GET", "/status", 503, "status"),
    ],
)
async def test_unexpected_route_failure_emits_only_closed_private_diagnostic_and_never_retries(
    owner_flow, monkeypatch, capsys, kind, category, state, method, path, status, operation
):
    flow, original = owner_flow, private_failure(kind)
    original_args = original.args

    def fail():
        raise original

    monkeypatch.setattr(flow.controller, "config", fail)
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(flow.app), base_url="http://localhost:13000"
    ) as client:
        response = await client.request(
            method, MODULE.PREFIX + path, json={} if method == "POST" else None
        )
    assert response.status_code == status
    diagnostic = json.loads(capsys.readouterr().out)
    assert set(diagnostic) == {"event", "operation", "category", "sqlstate", "source", "lines"}
    assert diagnostic["event"] == "owned_import_failure" and diagnostic["operation"] == operation
    assert diagnostic["category"] == category and diagnostic["sqlstate"] == state
    assert diagnostic["source"] == "quiltt-hosted-import.py"
    assert 1 <= len(diagnostic["lines"]) <= 4
    assert all(type(line) is int and 1 <= line <= 100000 for line in diagnostic["lines"])
    rendered = json.dumps(diagnostic) + response.text
    for value in (
        "private-secret",
        "PrivateSecretExceptionName",
        "PrivateDatabaseError",
        "SELECT",
        "https://",
        uid(2),
        str(ROOT),
    ):
        assert value not in rendered
    assert original.args == original_args
    assert flow.calls == [] and flow.controller._actions == {}  # No acquisition or automatic retry.


@pytest.mark.asyncio
@pytest.mark.parametrize("known", ["http", "scope"])
async def test_known_http_and_scope_denials_remain_unchanged_without_failure_diagnostic(
    owner_flow, monkeypatch, capsys, known
):
    def fail():
        if known == "http":
            raise HTTPException(403)
        raise MODULE.ImportUnavailable()

    monkeypatch.setattr(owner_flow.controller, "config", fail)
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(owner_flow.app), base_url="http://localhost:13000"
    ) as client:
        for method, path, status in [
            ("GET", "", 404),
            ("GET", "/client.js", 404),
            ("POST", "/initial", 409),
            ("POST", "/replay", 409),
            ("GET", "/status", 404),
        ]:
            response = await client.request(
                method, MODULE.PREFIX + path, json={} if method == "POST" else None
            )
            assert response.status_code == (403 if known == "http" else status)
    assert capsys.readouterr().out == "" and owner_flow.calls == []


def test_diagnostic_bounds_source_lines_and_denies_unknown_sqlstate_or_operation():
    original = private_failure("database")
    original.orig.sqlstate = "private-secret-sqlstate"

    def child():
        raise original

    for index in range(12):
        namespace = {"child": child}
        exec(
            compile(
                "\n" * index + "def step():\n return child()",
                str(ROOT / "scripts/quiltt-hosted-import.py"),
                "exec",
            ),
            namespace,
        )
        child = namespace["step"]
    try:
        child()
    except Exception as error:
        result = MODULE.helper_failure_diagnostic("html", error)
    assert result["sqlstate"] is None and len(result["lines"]) == 4
    assert all(type(line) is int and 1 <= line <= 100000 for line in result["lines"])
    assert "private-secret" not in json.dumps(result)
    with pytest.raises(MODULE.ImportUnavailable):
        MODULE.helper_failure_diagnostic("private-secret-operation", original)


@pytest.mark.asyncio
async def test_diagnostic_output_failure_does_not_mask_or_authorize_handler_failure(
    owner_flow, monkeypatch
):
    def fail():
        raise RuntimeError("private-secret")

    monkeypatch.setattr(owner_flow.controller, "config", fail)
    with monkeypatch.context() as output:
        output.setattr(
            "builtins.print",
            lambda *_args, **_kwargs: (_ for _ in ()).throw(BrokenPipeError("private")),
        )
        async with httpx2.AsyncClient(
            transport=httpx2.ASGITransport(owner_flow.app), base_url="http://localhost:13000"
        ) as client:
            response = await client.get(MODULE.PREFIX)
    assert response.status_code == 500 and "private" not in response.text
    assert owner_flow.calls == []


@pytest.mark.asyncio
async def test_changed_control_or_closed_controller_never_reactivates(owner_flow, monkeypatch):
    flow = owner_flow
    flow.controller.config()
    monkeypatch.setattr(MODULE, "load_control", lambda *_: (flow.value, b"changed"))
    with pytest.raises(MODULE.ImportUnavailable):
        flow.controller.config()
    await flow.controller.close()
    await flow.controller.close()
    with pytest.raises(MODULE.ImportUnavailable):
        flow.controller.config()
    assert flow.controller._runs == {} and flow.controller._baseline is None


@pytest.mark.asyncio
async def test_worker_uses_actual_restricted_config_real_claim_pins_bounded_executor_and_duplicate_idle(
    monkeypatch, enabled
):
    from fincopilot_api import initial_sync
    from fincopilot_api import settings as settings_module
    from fincopilot_api.worker import store

    value, seen = config(), []
    monkeypatch.setattr(settings_module, "load_settings", settings)
    monkeypatch.setattr(MODULE, "load_control", lambda *_: (value, b"fixed"))
    role = ("fincopilot_worker", False, False, False, False, False, False)

    class Engine:
        def connect(self):
            return self

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def execute(self, query):
            assert "pg_roles" in str(query)
            return SimpleNamespace(one=lambda: role)

        def dispose(self):
            seen.append("disposed")

    def database(worker):
        assert worker.database_url == value["worker_database_url"] and worker.principal_id == UUID(
            value["worker_principal_id"]
        )
        return Engine()

    monkeypatch.setattr(store, "database", database)

    @asynccontextmanager
    async def actual_reader(claim):
        seen.append("reader_open")
        try:
            yield "native-reader-port"
        finally:
            seen.append("reader_closed")

    source = SimpleNamespace(reader=actual_reader, vault=lambda: "private-cursor-vault")
    monkeypatch.setattr(MODULE, "runtime", lambda _: source)
    claim = SimpleNamespace(
        tenant=UUID(value["tenant_id"]),
        binding=UUID(value["binding_id"]),
        workspace=UUID(value["workspace_id"]),
        profile_uuid=UUID(value["remote_profile_uuid"]),
        adapter="quiltt",
        environment="sandbox",
        connectivity_origin="plaid",
        configuration_ref=value["provider"]["reference"],
        profile_id=value["external_profile_id"],
    )

    async def execute(worker, hint, vault, readers):
        assert (
            hint.run_id == UUID(uid(51))
            and hint.kind == "initial"
            and vault == "private-cursor-vault"
        )
        seen.append("delivery")
        if seen.count("delivery") == 3:
            return "idle"
        async with readers(claim) as port:
            assert port == "native-reader-port"
        return "more" if seen.count("delivery") == 1 else "complete"

    monkeypatch.setattr(initial_sync, "execute_page", execute)
    result = await MODULE.execute_import(
        Path("/private/quiltt-import.private.json"), NONCE, uid(51)
    )
    assert result == {
        "phase": "complete",
        "pages": 2,
        "duplicate_delivery_idle": True,
        "transport": "restricted_db_direct",
        "broker_tested": False,
    }
    assert seen.count("reader_closed") == 2 and seen.count("disposed") == 1
    claim.profile_id = "p_Foreign"
    with pytest.raises(MODULE.ImportUnavailable):
        MODULE.check_claim(claim, value)


@pytest.fixture
def worker_fixture(monkeypatch, enabled):
    from fincopilot_api import settings as settings_module
    from fincopilot_api.worker import store

    value = config()
    monkeypatch.setattr(settings_module, "load_settings", settings)
    monkeypatch.setattr(MODULE, "load_control", lambda *_: (value, b"fixed"))

    class Engine:
        def connect(self):
            return self

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def execute(self, _):
            return SimpleNamespace(
                one=lambda: ("fincopilot_worker", False, False, False, False, False, False)
            )

        def dispose(self):
            pass

    monkeypatch.setattr(store, "database", lambda _: Engine())
    monkeypatch.setattr(MODULE, "runtime", lambda _: SimpleNamespace(vault=lambda: object()))
    return value


@pytest.mark.asyncio
async def test_worker_page_limit_and_foreign_claim_fail_without_fallback(
    monkeypatch, worker_fixture
):
    from fincopilot_api import initial_sync

    calls = []

    async def more(*_):
        calls.append("page")
        return "more"

    monkeypatch.setattr(initial_sync, "execute_page", more)
    with pytest.raises(MODULE.ImportUnavailable):
        await MODULE.execute_import(Path("/private/quiltt-import.private.json"), NONCE, uid(51))
    assert len(calls) == MODULE.MAX_PAGES


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "scenario, expected_calls, expected_waits",
    [
        ("resume", 4, [7]),
        ("second_failure", 3, [7]),
        ("changed", 2, [7]),
        ("expired", 2, [7]),
        ("unconfirmed", 2, []),
        ("too_late", 2, []),
        ("page_limit", 20, [7]),
        ("last_attempt", 20, []),
        ("idle_failure", 3, []),
    ],
)
async def test_worker_only_retries_one_explicit_temporary_page_with_current_control(
    monkeypatch, worker_fixture, scenario, expected_calls, expected_waits
):
    from fincopilot_api import initial_sync

    calls, waits = [], []
    now = time.time()
    monkeypatch.setattr(MODULE, "time", SimpleNamespace(time=lambda: now))

    async def wait(delay):
        nonlocal now
        waits.append(delay)
        if scenario == "changed":
            monkeypatch.setattr(MODULE, "load_control", lambda *_: (worker_fixture, b"changed"))
        if scenario == "expired":
            now = worker_fixture["expires_at"]

    async def execute(worker, hint, vault, readers):
        calls.append((worker, hint))
        index = len(calls)
        if scenario == "last_attempt" and index < 20:
            return "more"
        if scenario == "idle_failure":
            if index < 3:
                return "more" if index == 1 else "complete"
            raise initial_sync.SyncTemporaryFailure(7)
        if index == 1:
            return "more"
        if scenario == "unconfirmed":
            raise RuntimeError("unknown outcome")
        if index == 2 or scenario in {"second_failure", "last_attempt"}:
            raise initial_sync.SyncTemporaryFailure(120 if scenario == "too_late" else 7)
        if scenario == "page_limit":
            return "more"
        return "complete" if index == 3 else "idle"

    monkeypatch.setattr(MODULE.asyncio, "sleep", wait)
    monkeypatch.setattr(initial_sync, "execute_page", execute)
    execution = MODULE.execute_import(Path("/private/quiltt-import.private.json"), NONCE, uid(51))
    if scenario == "resume":
        result = await execution
        assert result["pages"] == 2 and result["duplicate_delivery_idle"]
    else:
        with pytest.raises(MODULE.ImportUnavailable) as raised:
            await execution
        if scenario in {"second_failure", "too_late", "last_attempt"}:
            assert raised.value.reason == "temporary"
        elif scenario == "page_limit":
            assert raised.value.reason == "page_limit"
    assert len(calls) == expected_calls and waits == expected_waits
    assert all(worker is calls[0][0] and hint is calls[0][1] for worker, hint in calls)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "role",
    [
        ("fincopilot_app", False, False, False, False, False, False),
        ("fincopilot_worker", True, False, False, False, False, False),
        ("fincopilot_worker", False, True, False, False, False, False),
        ("fincopilot_worker", False, False, False, False, False, True),
    ],
)
async def test_real_login_role_contract_is_checked_before_provider_or_executor(
    monkeypatch, enabled, role
):
    from fincopilot_api import settings as settings_module
    from fincopilot_api.worker import store

    disposed = []
    monkeypatch.setattr(settings_module, "load_settings", settings)
    monkeypatch.setattr(MODULE, "load_control", lambda *_: (config(), b"fixed"))

    class Engine:
        def connect(self):
            return self

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def execute(self, _):
            return SimpleNamespace(one=lambda: role)

        def dispose(self):
            disposed.append(True)

    monkeypatch.setattr(store, "database", lambda _: Engine())
    monkeypatch.setattr(
        MODULE, "runtime", lambda _: pytest.fail("Denied role constructed a provider runtime")
    )
    with pytest.raises(MODULE.ImportUnavailable, match="^Owned Sandbox import unavailable$"):
        await MODULE.execute_import(Path("/private/quiltt-import.private.json"), NONCE, uid(51))
    assert disposed == [True]


def test_explicit_helper_is_external_self_script_without_cookie_token_or_profile_controls():
    assert (
        "Import Sandbox transactions" in MODULE.HTML
        and "not the product import interface" in MODULE.HTML
    )
    assert '<script src="/api/__owned/p225/import/client.js" defer>' in MODULE.HTML
    assert "addEventListener('click'" in MODULE.JAVASCRIPT
    assert "X-CSRF-Token" in MODULE.JAVASCRIPT and "X-Session-Generation" in MODULE.JAVASCRIPT
    for forbidden in [
        "document.cookie",
        "localStorage",
        "sessionStorage",
        "console.",
        "Authorization",
        "password",
        "api_key",
    ]:
        assert forbidden not in MODULE.JAVASCRIPT


@pytest.mark.asyncio
@pytest.mark.parametrize("drift", [False, True])
async def test_mx_spaces_page_claims_and_rechecks_descriptor(monkeypatch, worker_fixture, drift):
    from fincopilot_api import initial_sync

    worker_fixture["provider"]["expected_connectivity_origin"] = "MX"
    calls, waits = [], []

    async def wait(delay):
        waits.append(delay)
        if drift:
            monkeypatch.setattr(MODULE, "load_control", lambda *_: (worker_fixture, b"changed"))

    async def execute(worker, hint, vault, readers):
        calls.append(hint)
        return ("more", "complete", "idle")[len(calls) - 1]

    monkeypatch.setattr(MODULE.asyncio, "sleep", wait)
    monkeypatch.setattr(initial_sync, "execute_page", execute)
    job = MODULE.execute_import(Path("/private/quiltt-import.private.json"), NONCE, uid(51))
    if drift:
        with pytest.raises(MODULE.ImportUnavailable):
            await job
        assert len(calls) == 1
    else:
        assert (await job)["pages"] == 2 and len(calls) == 3
    assert len(waits) == 1 and 0 < waits[0] <= 5


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "variant", ["ok", "revision", "run", "cursor", "digest", "origin", "expired", "limit"]
)
async def test_resume_requires_exact_mx_cursor_and_bound_claim(
    monkeypatch, worker_fixture, variant
):
    from fincopilot_api import initial_sync

    config = worker_fixture
    config["provider"]["expected_connectivity_origin"] = "FINICITY" if variant == "origin" else "MX"
    calls = []

    @asynccontextmanager
    async def reader(claim):
        calls.append(claim.revision)
        yield object()

    monkeypatch.setattr(
        MODULE, "runtime", lambda _: SimpleNamespace(reader=reader, vault=lambda: object())
    )

    async def wait(delay):
        if variant == "expired":
            config["expires_at"] = 0

    monkeypatch.setattr(MODULE.asyncio, "sleep", wait)

    async def execute(worker, hint, vault, readers):
        if calls:
            return "idle"
        claim = SimpleNamespace(
            tenant=UUID(config["tenant_id"]),
            binding=UUID(config["binding_id"]),
            workspace=UUID(config["workspace_id"]),
            profile_uuid=UUID(config["remote_profile_uuid"]),
            adapter="quiltt",
            environment="sandbox",
            connectivity_origin="mx",
            configuration_ref=config["provider"]["reference"],
            profile_id=config["external_profile_id"],
            id=UUID(uid(52)) if variant == "run" else hint.run_id,
            revision=21 if variant == "revision" else 20,
            cursor=None if variant == "cursor" else "sealed",
        )
        async with readers(claim):
            return "complete"

    monkeypatch.setattr(initial_sync, "execute_page", execute)
    job = MODULE.execute_import(
        Path("/private/quiltt-import.private.json"),
        NONCE,
        uid(51),
        checkpoint=80 if variant == "limit" else 20,
        expected_digest=None if variant == "digest" else b"fixed".hex(),
    )
    if variant == "ok":
        assert (await job)["duplicate_delivery_idle"] and calls == [20]
    else:
        with pytest.raises(MODULE.ImportUnavailable):
            await job
        assert calls == []


@pytest.mark.asyncio
async def test_mx_pause_and_total_limit_do_not_grant_another_claim(monkeypatch, worker_fixture):
    from fincopilot_api import initial_sync

    worker_fixture["provider"]["expected_connectivity_origin"] = "MX"
    calls = []

    async def wait(delay):
        pass

    async def more(*args):
        calls.append(1)
        return "more"

    monkeypatch.setattr(MODULE.asyncio, "sleep", wait)
    monkeypatch.setattr(initial_sync, "execute_page", more)
    path = Path("/private/quiltt-import.private.json")
    assert await MODULE.execute_import(path, NONCE, uid(51)) == {
        "phase": "paused",
        "pages": 20,
        "checkpoint": 20,
    }
    assert len(calls) == 20
    with pytest.raises(MODULE.ImportInterrupted) as error:
        await MODULE.execute_import(
            path, NONCE, uid(51), checkpoint=79, expected_digest=b"fixed".hex()
        )
    assert error.value.reason == "page_limit" and len(calls) == 21


@pytest.mark.asyncio
async def test_bounded_status_ignores_database_order_but_rejects_broken_stream(owner_flow):
    flow = owner_flow
    flow.rows.append((UUID(uid(41)), *flow.rows[0][1:]))
    async with httpx2.AsyncClient(
        transport=httpx2.ASGITransport(flow.app), base_url="http://localhost:13000"
    ) as client:
        assert (await client.post(MODULE.PREFIX + "/initial", json={})).status_code == 200
        flow.states[UUID(uid(51))] = "complete"
        flow.receipts[UUID(uid(51))] = {"accepted": 2, "created": 2}
        flow.interrupt_stream = True
        assert (await client.get(MODULE.PREFIX + "/status")).status_code == 503
        assert flow.stream_closed
        assert (await client.post(MODULE.PREFIX + "/replay", json={})).status_code == 409
        flow.interrupt_stream = False
        assert (await client.get(MODULE.PREFIX + "/status")).json()["canonical_count"] == 2
        assert (await client.post(MODULE.PREFIX + "/replay", json={})).status_code == 200
        flow.states[UUID(uid(52))] = "complete"
        flow.receipts[UUID(uid(52))] = {"accepted": 2, "created": 0}
        flow.rows.reverse()
        assert (await client.get(MODULE.PREFIX + "/status")).json()[
            "canonical_second_read_unchanged"
        ]
        assert flow.stream_closed
