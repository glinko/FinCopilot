"""Real SQL origin custody; provider responses are explicit synthetic fixtures only."""

import asyncio
import json

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from financial_fixture import tenant_transaction
from fincopilot_api import account_setup
from fincopilot_api.connectors import ConnectorFailure, digest
from fincopilot_api.migrations.versions import p229_0070_quiltt_origins as origins
from fincopilot_api.sandbox_connector import SandboxConnector
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_account_setup import remove_imports
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_privacy import privacy_http as privacy_http
from test_sandbox_connector import GENERATION, callback, intent, launch
from test_sandbox_connector import sandbox as sandbox

pytestmark = [
    pytest.mark.integration,
    pytest.mark.parametrize("sandbox", ["MOCK", "PLAID", "MX", "FINICITY"], indirect=True),
]


def different(origin):
    return {"MOCK": "PLAID", "PLAID": "MOCK", "MX": "FINICITY", "FINICITY": "MX"}[origin]


@pytest.fixture(autouse=True)
async def origin_import_cleanup(sandbox, ledger, migration_engine):
    yield
    remove_imports(migration_engine, ledger[3].tenant_id)


async def issued(ledger, sandbox):
    origin = sandbox[0].config.provider.expected_connectivity_origin
    return await launch(ledger, sandbox, intent(ledger[3], origin=origin))


async def verified(ledger, sandbox):
    value, attempt = await issued(ledger, sandbox)
    sandbox[2].connected = True
    sandbox[2].currency = "USD"
    result = await sandbox[0].complete(
        ledger[1], ledger[3].tenant_id, attempt.id, callback(value, attempt), GENERATION
    )
    assert result.expected_connectivity_origin == sandbox[2].origin
    return value, attempt


async def discover(ledger, value, attempt, *, actor=None, generation=GENERATION):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await account_setup.discover(
            context,
            attempt.id,
            account_setup.DiscoverAccounts(issuer="quiltt", nonce=value.nonce),
            generation,
        )


def source_count(engine, tenant):
    with engine.connect() as db:
        return db.execute(
            text("SELECT count(*) FROM app.provider_source_bindings WHERE tenant_id=:tenant"),
            {"tenant": tenant},
        ).scalar_one()


async def test_origin_survives_complete_discover_parallel_replay_without_financial_import(
    ledger, sandbox, migration_engine, monkeypatch
):
    value, attempt = await verified(ledger, sandbox)
    origin = sandbox[2].origin.lower()
    assert attempt.expected_connectivity_origin == origin.upper()
    results = await asyncio.gather(
        discover(ledger, value, attempt), discover(ledger, value, attempt)
    )
    assert results[0] == results[1]
    assert len(results[0].items) == 1 and results[0].items[0].state == "imported"
    assert await discover(ledger, value, attempt) == results[0]
    with migration_engine.connect() as db:
        row = db.execute(
            text("""SELECT b.connectivity_origin,b.configuration_id,b.external_connection_id,
                c.provider AS connection_provider,a.provider AS account_provider,
                a.source_workspace_id,a.currency,a.ownership,a.usage,r.external_id,
                cfg.adapter,cfg.environment,cfg.expected_connectivity_origin,
                s.expected_connectivity_origin AS receipt_origin
                FROM app.provider_source_bindings b
                JOIN app.connections c ON c.id=b.connection_id
                JOIN app.account_external_refs r ON r.binding_id=b.id
                JOIN app.accounts a ON a.id=r.account_id
                JOIN app.provider_configurations cfg ON cfg.id=b.configuration_id
                JOIN app.sandbox_connector_attempts s ON s.id=:attempt
                WHERE b.tenant_id=:tenant"""),
            {"tenant": ledger[3].tenant_id, "attempt": attempt.id},
        ).one()
        assert (
            row.connectivity_origin
            == row.expected_connectivity_origin
            == row.receipt_origin
            == origin
        )
        assert row.configuration_id == sandbox[0].config.configuration_id
        assert (
            row.external_connection_id == "conn_Synthetic" and row.external_id == "acct_Synthetic"
        )
        assert row.adapter == row.connection_provider == row.account_provider == "quiltt"
        assert row.environment == "sandbox" and row.source_workspace_id == ledger[3].id
        assert row.currency == "USD" and row.ownership == row.usage == "unknown"
        for table in ("transactions", "balance_snapshots"):
            assert (
                db.execute(
                    text(f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": ledger[3].tenant_id},
                ).scalar_one()
                == 0
            )

    if origin in {"mock", "plaid"}:
        replay_upgrade(migration_engine, ledger[3].tenant_id, monkeypatch)
        assert await discover(ledger, value, attempt) == results[0]


def replay_upgrade(engine, tenant, monkeypatch):
    # Restore previous pin constraints. Reapply readers in place to verify ACLs.
    # Roll back DDL after testing the actual upgrade with populated receipts.
    tables = ("provider_configurations", "sandbox_connector_attempts")

    def snapshot(db):
        return [
            db.execute(
                text(
                    f"SELECT id, expected_connectivity_origin FROM app.{table} WHERE tenant_id=:tenant ORDER BY id"
                ),
                {"tenant": tenant},
            ).all()
            for table in tables
        ]

    def reader_permissions(db):
        return db.execute(
            text("""
            SELECT oid,proowner,proacl::text FROM pg_proc WHERE oid IN (
              'app.balance_prepare(uuid)'::regprocedure,
              'app.enrichment_prepare(uuid,uuid)'::regprocedure,
              'worker.sync_claim(uuid,uuid,uuid)'::regprocedure
            ) ORDER BY oid
        """)
        ).all()

    with engine.connect() as db:
        assert db.scalar(text("SELECT version_num FROM app.alembic_version")) == origins.revision
        acl = reader_permissions(db)
        assert len(acl) == 3
        before = snapshot(db)
        assert all(before)
        for table in tables:
            check = f"{table}_expected_connectivity_origin_check"
            db.execute(
                text(
                    f"ALTER TABLE app.{table} DROP CONSTRAINT {check}, ADD CONSTRAINT {check} CHECK (expected_connectivity_origin IN ('mock','plaid'))"
                )
            )
        with monkeypatch.context() as patch:
            patch.setattr(origins, "op", Operations(MigrationContext.configure(db)))
            origins.upgrade()
        assert snapshot(db) == before
        assert reader_permissions(db) == acl
        assert not db.scalar(
            text("""
            SELECT EXISTS(SELECT 1 FROM pg_roles WHERE rolname IN ('fincopilot_app','fincopilot_worker')
                AND has_function_privilege(oid,'app.provider_reader_pin(uuid,uuid)','EXECUTE'))
        """)
        )
        for table in tables:
            assert db.scalar(
                text(
                    f"SELECT relrowsecurity AND relforcerowsecurity FROM pg_class WHERE oid='app.{table}'::regclass"
                )
            )
        for adapter, env, origin in (
            ("quiltt", "sandbox", "unknown"),
            ("quiltt", "sandbox", "MX"),
            ("mock", "synthetic", "mx"),
            ("other", "sandbox", "finicity"),
        ):
            with pytest.raises(DBAPIError) as err, db.begin_nested():
                db.execute(
                    text(
                        "INSERT INTO app.provider_configurations(tenant_id,adapter,environment,configuration_ref,expected_connectivity_origin) VALUES(:tenant,:adapter,:env,'rejected_origin',:origin)"
                    ),
                    dict(tenant=tenant, adapter=adapter, env=env, origin=origin),
                )
            assert err.value.orig.sqlstate == "23514"


async def test_display_origin_mismatch_is_rejected_before_any_profile_or_session(ledger, sandbox):
    opposite = different(sandbox[2].origin)
    with pytest.raises(ConnectorFailure):
        await launch(ledger, sandbox, intent(ledger[3], origin=opposite))
    assert sandbox[1].creations == sandbox[1].issues == sandbox[2].calls == 0


async def test_availability_exposes_only_configured_origin_and_bff_rejects_different_consent(
    privacy_http, sandbox
):
    client, login, actor, _, workspace, _ = privacy_http
    headers = await login(actor)
    client._transport.app.state.sandbox_connector = sandbox[0]
    path = "/api/v1/connectors/quiltt"
    origin = sandbox[2].origin
    response = await client.get(path, headers=headers)
    assert response.status_code == 200
    assert response.json() == {"enabled": True, "expected_connectivity_origin": origin}
    opposite = different(origin)
    response = await client.post(
        path, headers=headers, json=intent(workspace, origin=opposite).model_dump(mode="json")
    )
    assert response.status_code == 409
    assert sandbox[1].creations == sandbox[1].issues == 0


async def test_protected_config_cannot_reinterpret_existing_database_configuration(ledger, sandbox):
    service, port, reader = sandbox
    opposite = different(reader.origin)
    provider = service.config.provider.model_dump()
    provider["expected_connectivity_origin"] = opposite
    if provider["reviewed_sandbox"] is not None:
        # A valid protected attestation for a different origin must still fail
        # against the database pin, even with an identical scope.
        provider["reviewed_sandbox"]["origin"] = opposite
    config = type(service.config).model_validate(
        {**service.config.model_dump(), "provider": provider}
    )
    incompatible = SandboxConnector(service.factory, config, port=port, reader=reader)
    await incompatible.tick()
    with pytest.raises(ConnectorFailure):
        await incompatible.start(
            ledger[1], ledger[3].tenant_id, intent(ledger[3], origin=opposite), GENERATION
        )
    assert port.creations == port.issues == 0


@pytest.mark.parametrize("target", ["connection", "account", "both"])
async def test_backend_wrong_origin_cannot_stage_or_bind_account(
    ledger, sandbox, migration_engine, target
):
    value, attempt = await issued(ledger, sandbox)
    reader = sandbox[2]
    reader.connected = True
    reader.currency = "USD"
    original = reader.origin
    if original in ("MX", "FINICITY") and target == "both":
        reader.status = "CONNECTED"
        with pytest.raises(ConnectorFailure):
            await sandbox[0].complete(
                ledger[1], ledger[3].tenant_id, attempt.id, callback(value, attempt), GENERATION
            )
        reader.status = "SYNCING"
    opposite = different(original)
    if target in {"connection", "both"}:
        reader.origin = opposite
    reader.account_origin = opposite if target in {"account", "both"} else original
    with pytest.raises(ConnectorFailure):
        await sandbox[0].complete(
            ledger[1], ledger[3].tenant_id, attempt.id, callback(value, attempt), GENERATION
        )
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.sandbox_connector_accounts WHERE attempt_id=:id"),
                {"id": attempt.id},
            ).scalar_one()
            == 0
        )
    assert source_count(migration_engine, ledger[3].tenant_id) == 0


@pytest.mark.parametrize("stage", ["issued", "verified"])
async def test_config_generation_change_invalidates_receipt_before_canonical_import(
    ledger, sandbox, migration_engine, stage
):
    value, attempt = await (
        verified(ledger, sandbox) if stage == "verified" else issued(ledger, sandbox)
    )
    with migration_engine.begin() as db:
        db.execute(
            text("UPDATE app.provider_configurations SET generation=generation+1 WHERE id=:id"),
            {"id": sandbox[0].config.configuration_id},
        )
    with pytest.raises(ConnectorFailure):
        if stage == "verified":
            await discover(ledger, value, attempt)
        else:
            sandbox[2].connected = True
            await sandbox[0].complete(
                ledger[1], ledger[3].tenant_id, attempt.id, callback(value, attempt), GENERATION
            )
    assert source_count(migration_engine, ledger[3].tenant_id) == 0


async def test_configuration_and_bound_origin_are_immutable_even_for_maintenance(
    ledger, sandbox, migration_engine
):
    value, attempt = await verified(ledger, sandbox)
    await discover(ledger, value, attempt)
    opposite = different(sandbox[2].origin).lower()
    for table in ("provider_configurations", "provider_source_bindings"):
        column = (
            "expected_connectivity_origin"
            if table == "provider_configurations"
            else "connectivity_origin"
        )
        with pytest.raises(DBAPIError) as failure:
            with migration_engine.begin() as db:
                db.execute(
                    text(
                        f"UPDATE app.{table} SET {column}=:origin,generation=generation+1 WHERE tenant_id=:tenant"
                    ),
                    {"origin": opposite, "tenant": ledger[3].tenant_id},
                )
        assert failure.value.orig.sqlstate == "23514"
    assert await discover(ledger, value, attempt)


@pytest.mark.parametrize("legacy", [False, True])
async def test_sql_finish_cannot_forge_origin_and_legacy_overload_stays_mock_only(
    ledger, sandbox, migration_engine, legacy
):
    value, attempt = await issued(ledger, sandbox)
    origin = sandbox[2].origin.lower()
    params = {
        "id": attempt.id,
        "nonce": digest(value.nonce, "nonce"),
        "browser": digest(GENERATION, "browser"),
        "accounts": json.dumps([{"id": "acct_Synthetic", "kind": "DEPOSITORY", "currency": "USD"}]),
        "origin": different(origin.upper()).lower(),
    }
    sql = "SELECT app.sandbox_connector_finish(:id,:nonce,:browser,'conn_Synthetic',CAST(:accounts AS jsonb)"
    sql += ")" if legacy else ",:origin)"
    if legacy and origin == "mock":
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await context.session.execute(text(sql), params)
        assert len((await discover(ledger, value, attempt)).items) == 1
    else:
        with pytest.raises(DBAPIError) as failure:
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                await context.session.execute(text(sql), params)
        assert failure.value.orig.sqlstate == "42501"
        assert source_count(migration_engine, ledger[3].tenant_id) == 0


@pytest.mark.parametrize("change", ["actor", "browser", "nonce", "tenant"])
async def test_origin_receipt_remains_actor_browser_nonce_and_tenant_scoped(
    ledger, sandbox, second_tenant, migration_engine, change
):
    value, attempt = await verified(ledger, sandbox)
    selected = ledger
    actor, generation = ledger[1], GENERATION
    if change == "actor":
        actor = ledger[2]
    elif change == "browser":
        generation = "f" * 64
    elif change == "nonce":
        value = value.model_copy(update={"nonce": "f" * 64})
    else:
        selected = (second_tenant[0], *ledger[1:])
    with pytest.raises(ConnectorFailure):
        await discover(selected, value, attempt, actor=actor, generation=generation)
    assert source_count(migration_engine, ledger[3].tenant_id) == 0
