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

pytestmark = [pytest.mark.integration, pytest.mark.parametrize("sandbox", ["PLAID"], indirect=True)]
ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location(
    "owned_quiltt_import_pg", ROOT / "scripts/quiltt-hosted-import.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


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
    value, attempt = await verified(ledger, sandbox)
    imported = await discover(ledger, value, attempt)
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
        assert await context.session.scalar(
            text("SELECT app.lifecycle_observe(:id,:generation,:revision,'SYNCED',NULL)"),
            {
                "id": pins.connection_id,
                "generation": lifecycle.generation,
                "revision": lifecycle.revision,
            },
        )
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
            "expected_connectivity_origin": "PLAID",
        },
        "environment_id": sandbox[0].config.environment_id,
        "cursor_key": "a" * 64,
        "worker_database_url": service[0].database_url,
        "expires_at": int(time.time()) + 600,
    }
    path = tmp_path / "quiltt-import.private.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    path.chmod(0o600)
    monkeypatch.setenv("FINCOPILOT_OWNED_QUILTT_IMPORT", settings.instance_id)
    calls = []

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
                "connections": [{"id": "conn_Synthetic", "provider": "PLAID", "status": "SYNCED"}],
                "accounts": [
                    {
                        "id": "acct_Synthetic",
                        "kind": "DEPOSITORY",
                        "currencyCode": "USD",
                        "provider": "PLAID",
                        "connection": {"id": "conn_Synthetic"},
                    }
                ],
            }
        elif query == quiltt.ACCOUNTS:
            data = {
                "profile": {"id": pins.external_id},
                "accounts": [
                    {
                        "id": "acct_Synthetic",
                        "kind": "DEPOSITORY",
                        "currencyCode": "USD",
                        "provider": "PLAID",
                        "balance": {
                            "id": "bal_Synthetic",
                            "at": None,
                            "source": "SYNC",
                            "current": "EXACT_BALANCE",
                            "available": None,
                            "limit": None,
                        },
                    }
                ],
            }
        else:
            assert query == quiltt.BANK_TRANSACTIONS
            if transition == "consent_revoked_before_commit":
                async with tenant_transaction(factory, actor) as context:
                    await privacy.revoke(context, consent)
            data = {
                "profile": {"id": pins.external_id},
                "transactions": {
                    "edges": [
                        {
                            "node": {
                                "id": "txn_SyntheticOwnedImport",
                                "account": {"id": "acct_Synthetic"},
                                "amount": "EXACT_AMOUNT",
                                "currencyCode": "USD",
                                "date": "2026-12-01",
                                "description": "Synthetic bank source",
                                "entryType": "DEBIT",
                                "status": "POSTED",
                                "provider": "PLAID",
                            }
                        }
                    ],
                    "pageInfo": {"hasNextPage": False, "endCursor": None},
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
    controller = MODULE.install(app, control_path=path, expected_nonce=settings.instance_id)
    try:
        if transition == "stable":
            assert (await client.get(MODULE.PREFIX)).status_code == 401
        foreign_headers = await login(stranger)
        if transition == "stable":
            for suffix in ("", "/client.js"):
                assert (await client.get(MODULE.PREFIX + suffix)).status_code == 404
        assert (
            await client.post(MODULE.PREFIX + "/initial", headers=foreign_headers, json={})
        ).status_code == 409
        assert calls == []
        headers = await login(actor)
        if transition == "stable":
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
            assert calls == []  # Serving the carrier cannot acquire provider data.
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
        response = await client.post(MODULE.PREFIX + "/initial", headers=headers, json={})
        assert response.status_code == 200 and response.json()["balance_observations"] == 1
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
        first = await MODULE.execute_import(path, settings.instance_id, str(run))
        assert (
            first["phase"] == "complete"
            and first["duplicate_delivery_idle"]
            and not first["broker_tested"]
        )
        status = await client.get(MODULE.PREFIX + "/status", headers=headers)
        assert status.status_code == 200 and status.json()["canonical_count"] == 1
        assert not status.json()["canonical_second_read_unchanged"]
        async with tenant_transaction(factory, actor) as context:
            scope = await resolve_scope(context, "unified", None)
            transaction = await context.session.scalar(
                text("SELECT id FROM app.transactions WHERE account_id=:account"),
                {"account": account},
            )
            actual = await finance.get_transaction(context, scope, transaction)
            assert (
                actual.facts.source_amount == actual.facts.normalized() == Money(-12345, "USD", 2)
            )
            balance = (
                await context.session.execute(
                    text(
                        "SELECT current_minor,observed_at,raw_values,timestamp_source FROM app.balance_snapshots WHERE binding_id=:binding"
                    ),
                    {"binding": pins.binding},
                )
            ).one()
            assert balance.current_minor is balance.observed_at is None
            assert (
                balance.raw_values["current"] == "32109" and balance.timestamp_source == "unknown"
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
        second = await MODULE.execute_import(path, settings.instance_id, str(second_run))
        assert second["phase"] == "complete" and second["duplicate_delivery_idle"]
        final = await client.get(MODULE.PREFIX + "/status", headers=headers)
        assert final.status_code == 200 and final.json()["canonical_second_read_unchanged"]
        with migration_engine.connect() as db:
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
