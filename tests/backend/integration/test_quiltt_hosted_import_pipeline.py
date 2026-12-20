"""Real BFF/Redis/RLS/worker import; only upstream HTTPS is a synthetic fixture.

Uses the existing signed-JWT BFF test issuer fixture, not a native hosted issuer.
No tenant context, source guard, canonical writer or worker claim is mocked.
"""

import importlib.util
import json
import time
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import httpx2
import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import connection_lifecycle, finance, privacy
from fincopilot_api.providers import quiltt, sync_runtime
from fincopilot_api.settings import load_settings
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import ledger as ledger
from test_mock_scenarios import service as service
from test_privacy import privacy_http as privacy_http
from test_quiltt_origin import discover, verified
from test_quiltt_origin_pipeline import pipeline_cleanup as pipeline_cleanup
from test_sandbox_connector import sandbox as sandbox

pytestmark = [
    pytest.mark.integration,
    pytest.mark.parametrize("sandbox", ["PLAID", "MX", "FINICITY"], indirect=True),
]
ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location(
    "owned_quiltt_import_pg", ROOT / "scripts/quiltt-hosted-import.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
PARENT_SPEC = importlib.util.spec_from_file_location(
    "owned_quiltt_import_parent_pg", ROOT / "scripts/quiltt-hosted-import-carrier.py"
)
IMPORT = importlib.util.module_from_spec(PARENT_SPEC)
PARENT_SPEC.loader.exec_module(IMPORT)


@pytest.fixture
async def balance_cleanup(pipeline_cleanup, migration_engine, ledger):
    try:
        yield
    finally:
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "DELETE FROM app.balance_snapshots WHERE tenant_id=:tenant AND binding_id IS NOT NULL"
                ),
                {"tenant": ledger[3].tenant_id},
            )


@pytest.mark.parametrize("transition", ["stable", "consent_revoked_before_commit"])
async def test_explicit_owned_import_real_bff_worker_canonical_balances_and_current_consent(
    ledger,
    sandbox,
    service,
    privacy_http,
    migration_engine,
    balance_cleanup,
    monkeypatch,
    tmp_path,
    transition,
):
    origin = sandbox[2].origin
    # Cross the real 500-row MX delivery boundary on both reads.
    batch_pages = 20
    pages = batch_pages + 16 if origin == "MX" and transition == "stable" else 1
    page_size = 25 if pages > 1 else 1
    expected_rows = pages * page_size
    account_count, active_count = (8, 5) if pages > 1 else (1, 1)
    account_ids = tuple(f"acct_Synthetic{i}" for i in range(account_count))
    sandbox[2].account_ids = account_ids
    value, attempt = await verified(ledger, sandbox)
    imported = await discover(ledger, value, attempt)
    assert len(imported.items) == account_count
    account = imported.items[0].account_id
    factory, actor, stranger, workspace, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        pins = (
            await context.session.execute(
                text(
                    "SELECT b.id AS binding,b.connection_id,b.profile_id,c.id AS context,c.remote_uuid "
                    "FROM app.provider_source_bindings b "
                    "JOIN app.provider_profile_contexts c ON c.tenant_id=b.tenant_id AND c.profile_id=b.profile_id "
                    "JOIN app.account_external_refs a ON a.tenant_id=b.tenant_id AND a.binding_id=b.id WHERE a.account_id=:account"
                ),
                {"account": account},
            )
        ).one()
        profile = await context.session.scalar(
            text("SELECT app.profile_resolve(:context,:workspace)"),
            {"context": pins.context, "workspace": workspace.id},
        )
        pins = SimpleNamespace(**pins._mapping, external_id=profile["external_id"])
        lifecycle = await connection_lifecycle.current(context, pins.connection_id)
        assert lifecycle.connectivity == "unknown" and not lifecycle.acquisition_enabled
        assert lifecycle.provider_observed_at is None
        consent = await context.session.scalar(
            text(
                "SELECT id FROM app.consents WHERE workspace_id=:workspace AND purpose='financial_data' AND revoked_at IS NULL"
            ),
            {"workspace": workspace.id},
        )
    settings = load_settings()
    config = {
        "schema_version": 1,
        "nonce": settings.instance_id,
        "tenant_id": str(workspace.tenant_id),
        "actor_id": str(actor.id),
        "workspace_id": str(workspace.id),
        "configuration_id": str(sandbox[0].config.configuration_id),
        "context_id": str(pins.context),
        "profile_id": str(pins.profile_id),
        "remote_profile_uuid": str(pins.remote_uuid),
        "external_profile_id": pins.external_id,
        "binding_id": str(pins.binding),
        "worker_principal_id": str(service[0].principal_id),
        "request_id": str(uuid4()),
        "replay_request_id": str(uuid4()),
        "provider": {
            "reference": sandbox[0].config.provider.reference,
            "api_key": sandbox[0].config.provider.api_key.get_secret_value(),
            "environment": "sandbox",
            "api_version": quiltt.VERSION,
            "expected_connectivity_origin": origin,
        },
        "environment_id": sandbox[0].config.environment_id,
        "cursor_key": "a" * 64,
        "worker_database_url": service[0].database_url,
        "expires_at": int(time.time()) + 600,
    }
    if origin in {"MX", "FINICITY"}:
        config["provider"]["reviewed_sandbox"] = sandbox[
            0
        ].config.provider.reviewed_sandbox.model_dump(mode="json")
    path = tmp_path / "quiltt-import.private.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    path.chmod(0o600)
    monkeypatch.setenv("FINCOPILOT_OWNED_QUILTT_IMPORT", settings.instance_id)
    calls = []
    bank_pages = []

    async def respond(request):
        calls.append((request.url.host, request.url.path))
        if (request.url.host, request.url.path) == ("auth.quiltt.io", "/v1/introspect/api_key"):
            return httpx2.Response(
                200,
                headers={"Quiltt-Version": quiltt.VERSION},
                json={
                    "apiVersion": quiltt.VERSION,
                    "environment": {"id": config["environment_id"], "mode": "SANDBOX"},
                },
            )
        assert request.url.host == "api.quiltt.io" and request.url.path == "/v1/graphql"
        query = json.loads(request.content)["query"]
        if query == quiltt.CONNECTOR:
            data = {
                "profile": {"id": pins.external_id},
                "connections": [
                    {"id": "conn_Synthetic", "provider": origin, "status": "SYNCED", "at": None}
                ],
                "accounts": [
                    {
                        "id": account_id,
                        "kind": "DEPOSITORY",
                        "currencyCode": "USD",
                        "provider": origin,
                        "connection": {"id": "conn_Synthetic"},
                    }
                    for account_id in account_ids
                ],
            }
        elif query == quiltt.ACCOUNTS:
            data = {
                "profile": {"id": pins.external_id},
                "accounts": [
                    {
                        "id": account_id,
                        "kind": "DEPOSITORY",
                        "currencyCode": "USD",
                        "provider": origin,
                        "balance": {
                            "id": f"bal_Synthetic{i}",
                            "at": None,
                            "source": "SYNC",
                            "current": "EXACT_BALANCE",
                            "available": None,
                            "limit": None,
                        },
                    }
                    for i, account_id in enumerate(account_ids)
                ],
            }
        else:
            assert query == quiltt.BANK_TRANSACTIONS
            after = json.loads(request.content)["variables"]["after"]
            page_index = int(after) if after is not None else 0
            assert 0 <= page_index < pages
            bank_pages.append(page_index)
            more = page_index + 1 < pages
            if transition == "consent_revoked_before_commit":
                async with tenant_transaction(factory, actor) as context:
                    await privacy.revoke(context, consent)
            data = {
                "profile": {"id": pins.external_id},
                "transactions": {
                    "edges": [
                        {
                            "node": {
                                "id": f"txn_SyntheticOwnedImport{page_index * page_size + offset}",
                                "account": {"id": account_ids[offset % active_count]},
                                "amount": "EXACT_AMOUNT",
                                "currencyCode": "USD",
                                "date": "2026-12-01",
                                "description": "Synthetic bank source",
                                "entryType": "DEBIT",
                                "status": "POSTED",
                                "provider": origin,
                            }
                        }
                        for offset in range(page_size)
                    ],
                    "pageInfo": {
                        "hasNextPage": more,
                        "endCursor": str(page_index + 1) if more else None,
                    },
                },
            }
        raw = (
            json.dumps({"data": data})
            .replace('"EXACT_BALANCE"', "321.09")
            .replace('"EXACT_AMOUNT"', "-123.45")
        )
        return httpx2.Response(
            200, headers={"Quiltt-Version": quiltt.VERSION}, content=raw.encode()
        )

    client_type, profile_type = sync_runtime.QuilttClient, sync_runtime.QuilttProfileClient
    monkeypatch.setattr(
        sync_runtime,
        "QuilttClient",
        lambda provider: client_type(provider, httpx2.MockTransport(respond)),
    )
    monkeypatch.setattr(
        sync_runtime,
        "QuilttProfileClient",
        lambda provider, environment: profile_type(
            provider, environment, httpx2.MockTransport(respond)
        ),
    )
    client, login, *_ = privacy_http
    app = client._transport.app
    metadata_reader = quiltt.QuilttClient(sandbox[0].config.provider, httpx2.MockTransport(respond))
    monkeypatch.setattr(sandbox[0], "reader", metadata_reader)
    monkeypatch.setattr(app.state, "sandbox_connector", sandbox[0])
    controller = MODULE.install(app, control_path=path, expected_nonce=settings.instance_id)
    check_path = "/api/v1/connections/" + str(pins.connection_id) + "/check"
    try:
        if transition == "stable":
            assert (await client.get(MODULE.PREFIX)).status_code == 401
        foreign_headers = await login(stranger)
        assert (await client.post(check_path, headers=foreign_headers)).status_code == 404
        if transition == "stable":
            for suffix in ("", "/client.js"):
                assert (await client.get(MODULE.PREFIX + suffix)).status_code == 404
        assert (
            await client.post(MODULE.PREFIX + "/initial", headers=foreign_headers, json={})
        ).status_code == 409
        assert calls == []
        headers = await login(actor)
        assert (
            await client.post(
                check_path, headers={k: v for k, v in headers.items() if k != "X-CSRF-Token"}
            )
        ).status_code == 403
        assert (
            await client.post(check_path, headers={**headers, "X-Session-Generation": "f" * 64})
        ).status_code == 409
        assert calls == []
        issued_before_metadata = sandbox[1].issues
        checked = await client.post(check_path, headers=headers)
        assert checked.status_code == 200
        assert checked.json()["connectivity"] == "active" and checked.json()["acquisition_enabled"]
        assert checked.json()["provider_observed_at"] is None
        assert (
            sandbox[1].issues == issued_before_metadata
        )  # Metadata read never issues browser authority.
        assert ("api.quiltt.io", "/v1/graphql") in calls
        async with tenant_transaction(factory, actor) as context:
            observed = await connection_lifecycle.current(context, pins.connection_id)
            assert observed.connectivity == "active" and observed.acquisition_enabled
            assert observed.provider_observed_at is None
            assert (
                observed.generation == lifecycle.generation
                and observed.revision > lifecycle.revision
            )
            assert observed.coverage == observed.enrichment == "unknown"
            assert (
                await context.session.scalar(
                    text("SELECT count(*) FROM app.transactions WHERE account_id=:account"),
                    {"account": account},
                )
                == 0
            )
        metadata_calls = list(calls)
        # Real browser navigation and its external self script carry the
        # cookie, without caller-built tenant/generation/Origin/CSRF headers.
        # Exercise real locked_session/revalidate/tenant_context + SQL/RLS.
        for suffix, media in (("", "text/html"), ("/client.js", "application/javascript")):
            page = await client.get(MODULE.PREFIX + suffix, headers={"Accept": media})
            assert page.status_code == 200
            assert media in page.headers["content-type"]
            assert page.headers["cache-control"] == "no-store"
            assert "script-src 'self'" in page.headers["content-security-policy"]
            assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
            for private in (
                config["actor_id"],
                config["workspace_id"],
                config["binding_id"],
                config["provider"]["api_key"],
                config["external_profile_id"],
            ):
                assert private not in page.text
        assert calls == metadata_calls  # Serving the carrier cannot acquire provider data.
        assert (
            await client.post(
                MODULE.PREFIX + "/initial",
                headers={k: v for k, v in headers.items() if k != "X-CSRF-Token"},
                json={},
            )
        ).status_code == 403
        async with tenant_transaction(factory, actor) as context:
            with pytest.raises((MODULE.ImportUnavailable, DBAPIError)):
                await controller.guard(context, {**config, "workspace_id": str(ledger[6].id)})
        if origin in {"MX", "FINICITY"}:
            # A different approved upstream cannot take over this existing SQL binding.
            alternate = "MX" if origin == "FINICITY" else "FINICITY"
            wrong_provider = dict(
                config["provider"],
                expected_connectivity_origin=alternate,
                reviewed_sandbox=dict(config["provider"]["reviewed_sandbox"], origin=alternate),
            )
            async with tenant_transaction(factory, actor) as context:
                with pytest.raises(MODULE.ImportUnavailable):
                    await controller.guard(context, {**config, "provider": wrong_provider})
            # A self-consistent control with a foreign configuration cannot
            # take over an existing local Profile even on the same route.
            foreign_id = str(uuid4())
            other_config = dict(
                config,
                configuration_id=foreign_id,
                provider=dict(
                    config["provider"],
                    reviewed_sandbox=dict(
                        config["provider"]["reviewed_sandbox"], configuration_id=foreign_id
                    ),
                ),
            )
            async with tenant_transaction(factory, actor) as context:
                with pytest.raises(MODULE.ImportUnavailable):
                    await controller.guard(context, other_config)
            assert calls == metadata_calls
        response = await client.post(MODULE.PREFIX + "/initial", headers=headers, json={})
        assert (
            response.status_code == 200 and response.json()["balance_observations"] == account_count
        )
        count_after_first = len(calls)
        assert (
            await client.post(MODULE.PREFIX + "/initial", headers=headers, json={})
        ).status_code == 200
        assert len(calls) == count_after_first
        with migration_engine.connect() as db:
            run = db.scalar(
                text(
                    "SELECT id FROM app.sync_runs WHERE tenant_id=:tenant AND binding_id=:binding AND idempotency_key=:key"
                ),
                {
                    "tenant": workspace.tenant_id,
                    "binding": pins.binding,
                    "key": UUID(config["request_id"]),
                },
            )
        assert isinstance(run, UUID)
        if transition != "stable":
            with pytest.raises(MODULE.ImportUnavailable):
                await MODULE.execute_import(path, settings.instance_id, str(run))
            async with tenant_transaction(factory, actor) as context:
                assert (
                    await context.session.scalar(
                        text("SELECT count(*) FROM app.transactions WHERE account_id=:account"),
                        {"account": account},
                    )
                    == 0
                )
            return

        async def read_all(run_id, *, replay):
            prior = list(range(pages)) if replay else []
            digest = MODULE.load_control(path, settings.instance_id)[1].hex()
            result = await MODULE.execute_import(path, settings.instance_id, str(run_id))
            if pages > 1:
                assert result == {
                    "phase": "paused",
                    "pages": batch_pages,
                    "checkpoint": batch_pages,
                }
                assert bank_pages == prior + list(range(batch_pages))
                partial = await client.get(MODULE.PREFIX + "/status", headers=headers)
                assert partial.status_code == 200
                snapshot = partial.json()
                assert not snapshot["canonical_second_read_unchanged"]
                assert snapshot["canonical_count"] == (
                    expected_rows if replay else batch_pages * page_size
                )
                current = snapshot["runs"][-1]
                assert (
                    current["pages"] == batch_pages
                    and current["accepted"] == batch_pages * page_size
                )
                assert current["created"] == (0 if replay else batch_pages * page_size)
                assert current["issues"] == 0 and not current["available_pages_exhausted"]
                with migration_engine.connect() as db:
                    principal = config["worker_principal_id"]
                    key = config["replay_request_id" if replay else "request_id"]
                    assert db.scalar(text(IMPORT.delivery_sql(config, principal, batch_pages))) == [
                        {"id": str(run_id), "idempotency_key": key}
                    ]
                    assert (
                        db.scalar(text(IMPORT.delivery_sql(config, principal, batch_pages + 1)))
                        == []
                    )
                with pytest.raises(MODULE.ImportUnavailable):
                    await MODULE.execute_import(
                        path,
                        settings.instance_id,
                        str(run_id),
                        checkpoint=batch_pages,
                        expected_digest="0" * 64,
                    )
                assert bank_pages == prior + list(range(batch_pages))
                result = await MODULE.execute_import(
                    path,
                    settings.instance_id,
                    str(run_id),
                    checkpoint=batch_pages,
                    expected_digest=digest,
                )
            assert bank_pages == prior + list(range(pages))
            return result

        first = await read_all(run, replay=False)
        assert (
            first["phase"] == "complete"
            and first["pages"] == (16 if pages > 1 else 1)
            and first["duplicate_delivery_idle"]
            and not first["broker_tested"]
        )
        if pages > 1:
            headers = await login(actor)
        status = await client.get(MODULE.PREFIX + "/status", headers=headers)
        assert status.status_code == 200 and status.json()["canonical_count"] == expected_rows
        assert not status.json()["canonical_second_read_unchanged"]
        async with tenant_transaction(factory, actor) as context:
            scope = await resolve_scope(context, "unified", None)
            transaction, active = (
                await context.session.execute(
                    text(
                        "SELECT min(id::text)::uuid, count(DISTINCT account_id) FROM app.transactions "
                        "WHERE tenant_id=:tenant AND source_workspace_id=:workspace"
                    ),
                    {"tenant": workspace.tenant_id, "workspace": workspace.id},
                )
            ).one()
            assert active == active_count
            actual = await finance.get_transaction(context, scope, transaction)
            assert (
                actual.facts.source_amount == actual.facts.normalized() == Money(-12345, "USD", 2)
            )
            balances = (
                await context.session.execute(
                    text(
                        "SELECT current_minor,observed_at,raw_values,timestamp_source FROM app.balance_snapshots WHERE binding_id=:binding"
                    ),
                    {"binding": pins.binding},
                )
            ).all()
            assert len(balances) == account_count
            for balance in balances:
                assert balance.current_minor is balance.observed_at is None
                assert (
                    balance.raw_values["current"] == "32109"
                    and balance.timestamp_source == "unknown"
                )
        assert (
            await client.post(MODULE.PREFIX + "/replay", headers=headers, json={})
        ).status_code == 200
        with migration_engine.connect() as db:
            second_run = db.scalar(
                text(
                    "SELECT id FROM app.sync_runs WHERE tenant_id=:tenant AND binding_id=:binding AND idempotency_key=:key"
                ),
                {
                    "tenant": workspace.tenant_id,
                    "binding": pins.binding,
                    "key": UUID(config["replay_request_id"]),
                },
            )
        assert isinstance(second_run, UUID) and second_run != run
        second = await read_all(second_run, replay=True)
        assert second["phase"] == "complete" and second["duplicate_delivery_idle"]
        assert second["pages"] == first["pages"]
        if pages > 1:
            headers = await login(actor)
        final = await client.get(MODULE.PREFIX + "/status", headers=headers)
        assert final.status_code == 200 and final.json()["canonical_second_read_unchanged"]
        assert final.json()["canonical_count"] == expected_rows
        for index, result in enumerate(final.json()["runs"]):
            assert result["pages"] == pages and result["accepted"] == expected_rows
            assert result["created"] == (0 if index else expected_rows)
            assert result["issues"] == 0 and result["available_pages_exhausted"]
        with migration_engine.connect() as db:
            assert (
                db.scalar(
                    text(
                        IMPORT.replay_proof_sql(
                            str(workspace.tenant_id), str(pins.binding), str(run), str(second_run)
                        )
                    )
                )
                is True
            )
            assert tuple(
                db.execute(
                    text(
                        "SELECT count(*),min(amount_minor),max(revision) FROM app.transaction_versions WHERE transaction_id=:transaction"
                    ),
                    {"transaction": transaction},
                ).one()
            ) == (1, -12345, 1)
    finally:
        await controller.close()
        await metadata_reader.aclose()


@pytest.mark.parametrize("transition", ["consent_revoked", "disconnect"])
async def test_quiltt_lifecycle_metadata_revalidates_real_owner_consent_and_current_revision(
    ledger, sandbox, privacy_http, migration_engine, pipeline_cleanup, monkeypatch, transition
):
    origin = sandbox[2].origin
    value, attempt = await verified(ledger, sandbox)
    imported = await discover(ledger, value, attempt)
    account = imported.items[0].account_id
    factory, actor, _, workspace, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        connection, remote_uuid = (
            await context.session.execute(
                text(
                    "SELECT b.connection_id,c.remote_uuid FROM app.provider_source_bindings b "
                    "JOIN app.provider_profile_contexts c ON c.tenant_id=b.tenant_id AND c.profile_id=b.profile_id "
                    "JOIN app.account_external_refs r ON r.tenant_id=b.tenant_id AND r.binding_id=b.id "
                    "WHERE r.account_id=:account"
                ),
                {"account": account},
            )
        ).one()
        before = await connection_lifecycle.current(context, connection)
        assert before.connectivity == "unknown" and not before.acquisition_enabled
        assert before.provider_observed_at is None
        consent = await context.session.scalar(
            text(
                "SELECT id FROM app.consents WHERE workspace_id=:workspace AND purpose='financial_data' AND revoked_at IS NULL"
            ),
            {"workspace": workspace.id},
        )
    profile = sandbox[1].created[remote_uuid]
    calls, mutations = [], []

    async def respond(request):
        assert (
            request.method == "POST"
            and request.url.host == "api.quiltt.io"
            and request.url.path == "/v1/graphql"
        )
        assert json.loads(request.content)["query"] == quiltt.CONNECTOR
        calls.append("connector_metadata")
        assert mutations == []  # One bounded metadata attempt, never a retry.
        async with tenant_transaction(factory, actor) as context:
            if transition == "consent_revoked":
                await privacy.revoke(context, consent)
            else:
                current = await connection_lifecycle.current(context, connection)
                await connection_lifecycle.disconnect(
                    context,
                    connection,
                    connection_lifecycle.LifecycleAction(
                        expected_revision=current.revision, request_id=uuid4()
                    ),
                )
        mutations.append(transition)
        return httpx2.Response(
            200,
            headers={"Quiltt-Version": quiltt.VERSION},
            json={
                "data": {
                    "profile": {"id": profile.id},
                    "connections": [
                        {
                            "id": "conn_Synthetic",
                            "provider": origin,
                            "status": "SYNCED",
                            "at": None,
                        }
                    ],
                    "accounts": [
                        {
                            "id": "acct_Synthetic",
                            "kind": "DEPOSITORY",
                            "currencyCode": "USD",
                            "provider": origin,
                            "connection": {"id": "conn_Synthetic"},
                        }
                    ],
                }
            },
        )

    reader = quiltt.QuilttClient(sandbox[0].config.provider, httpx2.MockTransport(respond))
    client, login, *_ = privacy_http
    monkeypatch.setattr(sandbox[0], "reader", reader)
    monkeypatch.setattr(client._transport.app.state, "sandbox_connector", sandbox[0])
    try:
        headers = await login(actor)
        issued = sandbox[1].issues
        response = await client.post(
            "/api/v1/connections/" + str(connection) + "/check", headers=headers
        )
        assert response.status_code in {404, 409}
        assert calls == ["connector_metadata"] and mutations == [transition]
        assert sandbox[1].issues == issued
        with migration_engine.connect() as db:
            state = db.execute(
                text(
                    "SELECT raw_status,provider_observed_at,connectivity,control FROM app.connection_lifecycle WHERE tenant_id=:tenant AND connection_id=:connection"
                ),
                {"tenant": workspace.tenant_id, "connection": connection},
            ).one_or_none()
            if state is not None:
                assert state.raw_status is None and state.provider_observed_at is None
                assert state.connectivity != "active"
                if transition == "disconnect":
                    assert state.control == "disconnected"
            assert (
                db.scalar(
                    text(
                        "SELECT count(*) FROM app.transactions WHERE tenant_id=:tenant AND account_id=:account"
                    ),
                    {"tenant": workspace.tenant_id, "account": account},
                )
                == 0
            )
    finally:
        await reader.aclose()


async def test_quiltt_lifecycle_denies_hidden_secondary_profile_scope_before_metadata_read(
    ledger, sandbox, privacy_http, migration_engine, pipeline_cleanup, monkeypatch
):
    origin = sandbox[2].origin
    value, attempt = await verified(ledger, sandbox)
    imported = await discover(ledger, value, attempt)
    account = imported.items[0].account_id
    factory, actor, _, workspace, secondary, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        connection, profile_context, remote_uuid = (
            await context.session.execute(
                text(
                    "SELECT b.connection_id,c.id,c.remote_uuid FROM app.provider_source_bindings b "
                    "JOIN app.provider_profile_contexts c ON c.tenant_id=b.tenant_id AND c.profile_id=b.profile_id "
                    "JOIN app.account_external_refs r ON r.tenant_id=b.tenant_id AND r.binding_id=b.id "
                    "WHERE r.account_id=:account"
                ),
                {"account": account},
            )
        ).one()
        secondary_consent = await privacy.grant(
            context, secondary.id, "financial_data", privacy.POLICY_VERSION
        )
    # Legitimate existing Owner/consent workflow; no direct scope INSERT/grant.
    await sandbox[0].profiles.authorize_workspace(
        actor, workspace.tenant_id, profile_context, secondary.id
    )
    scope_query = text(
        "SELECT workspace_id FROM app.provider_profile_scopes WHERE tenant_id=:tenant AND context_id=:context ORDER BY workspace_id"
    )
    parameters = {"tenant": workspace.tenant_id, "context": profile_context}
    async with tenant_transaction(factory, actor) as context:
        assert set((await context.session.execute(scope_query, parameters)).scalars().all()) == {
            workspace.id,
            secondary.id,
        }
        await privacy.revoke(context, secondary_consent.id)
    with migration_engine.connect() as db:
        assert set(db.execute(scope_query, parameters).scalars().all()) == {
            workspace.id,
            secondary.id,
        }
    async with tenant_transaction(factory, actor) as context:
        # B remains globally bound but is hidden by real consent-sensitive RLS.
        assert (await context.session.execute(scope_query, parameters)).scalars().all() == [
            workspace.id
        ]
        profile = await context.session.scalar(
            text("SELECT app.profile_resolve(:context,:workspace)"),
            {"context": profile_context, "workspace": workspace.id},
        )
        assert (
            profile["state"] == "active"
            and profile["external_id"] == sandbox[1].created[remote_uuid].id
        )
        before = await connection_lifecycle.current(context, connection)
        assert before.connectivity == "unknown" and not before.acquisition_enabled
    calls = []

    async def respond(request):
        calls.append("connector_metadata")
        assert request.url.host == "api.quiltt.io" and request.url.path == "/v1/graphql"
        assert json.loads(request.content)["query"] == quiltt.CONNECTOR
        # Even a syntactically valid A-only observation cannot prove that the
        # entire Profile is safe: B's invisible binding must deny before HTTP.
        return httpx2.Response(
            200,
            headers={"Quiltt-Version": quiltt.VERSION},
            json={
                "data": {
                    "profile": {"id": profile["external_id"]},
                    "connections": [
                        {
                            "id": "conn_Synthetic",
                            "provider": origin,
                            "status": "SYNCED",
                            "at": None,
                        }
                    ],
                    "accounts": [
                        {
                            "id": "acct_Synthetic",
                            "kind": "DEPOSITORY",
                            "currencyCode": "USD",
                            "provider": origin,
                            "connection": {"id": "conn_Synthetic"},
                        }
                    ],
                }
            },
        )

    reader = quiltt.QuilttClient(sandbox[0].config.provider, httpx2.MockTransport(respond))
    client, login, *_ = privacy_http
    monkeypatch.setattr(sandbox[0], "reader", reader)
    monkeypatch.setattr(client._transport.app.state, "sandbox_connector", sandbox[0])
    try:
        headers = await login(actor)
        issued = sandbox[1].issues
        response = await client.post(
            "/api/v1/connections/" + str(connection) + "/check", headers=headers
        )
        assert response.status_code == 409
        assert calls == [] and sandbox[1].issues == issued
        async with tenant_transaction(factory, actor) as context:
            after = await connection_lifecycle.current(context, connection)
            assert after.generation == before.generation and after.revision == before.revision
            assert after.connectivity == "unknown" and not after.acquisition_enabled
            assert after.provider_observed_at is None
            assert (
                await context.session.scalar(
                    text("SELECT count(*) FROM app.transactions WHERE account_id=:account"),
                    {"account": account},
                )
                == 0
            )
    finally:
        await reader.aclose()
