"""Actual runtime role/RLS and source-generation checks; synthetic sources only."""

import asyncio
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import connection_lifecycle as lifecycle
from fincopilot_api import finance, privacy
from fincopilot_api.connectors import ConnectorFailure
from fincopilot_api.providers.contracts import ProviderError
from fincopilot_api.providers.quiltt import ConnectorSnapshot
from fincopilot_api.sandbox_connector import SandboxConnector
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_account_setup import remove_imports
from test_finance import facts
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_privacy import privacy_http as privacy_http
from test_provider_gateway import connect, gateway
from test_sandbox_connector import GENERATION, callback, intent, launch
from test_sandbox_connector import sandbox as sandbox

pytestmark = pytest.mark.integration


def action(revision):
    return lifecycle.LifecycleAction(expected_revision=revision, request_id=uuid4())


def repair(revision, sandbox=False):
    return lifecycle.RepairStart(
        expected_revision=revision,
        request_id=uuid4(),
        nonce=uuid4().hex * 2,
        confirmed=True,
        consent_version="sandbox-repair-v1" if sandbox else "lifecycle-synthetic-v1",
    )


async def test_dimensions_unknown_status_and_no_freshness_or_coverage_inference(
    ledger, migration_engine
):
    factory, actor, _, _, _, _, _, connection, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        first = await lifecycle.current(context, connection.id)
        assert (
            first.connectivity
            == first.authorization
            == first.coverage
            == first.enrichment
            == "unknown"
        )
        current = await lifecycle.mock_check(context, connection.id)
        assert current.connectivity == "active" and current.provider_observed_at is None
        assert current.authorization == current.coverage == current.enrichment == "unknown"
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.connection_lifecycle SET mock_status='FUTURE_STATUS' WHERE connection_id=:id"
            ),
            {"id": connection.id},
        )
    async with tenant_transaction(factory, actor) as context:
        current = await lifecycle.mock_check(context, connection.id)
        assert current.connectivity == "unknown" and not current.acquisition_enabled


async def test_local_disconnect_persists_blocks_writes_and_old_callbacks_preserves_history(ledger):
    factory, actor, _, personal, _, _, _, connection, cash, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        transaction = await finance.import_transaction(
            context, scope, cash.id, "lifecycle-fact", facts()
        )
        before = await lifecycle.mock_check(context, connection.id)
    intent = action(before.revision)
    async with tenant_transaction(factory, actor) as context:
        receipt = await lifecycle.disconnect(context, connection.id, intent)
        assert receipt.local_disconnected and receipt.upstream_authorization == "unconfirmed"
    async with tenant_transaction(factory, actor) as context:
        assert await lifecycle.disconnect(context, connection.id, intent) == receipt
        after = await lifecycle.current(context, connection.id)
        assert (
            not after.acquisition_enabled
            and after.control == "disconnected"
            and after.authorization == "unknown"
        )
        assert not (
            await context.session.execute(
                text("SELECT app.lifecycle_observe(:id,:gen,:revision,'SYNCED',NULL)"),
                {"id": connection.id, "gen": before.generation, "revision": before.revision},
            )
        ).scalar_one()
        scope = await resolve_scope(context, "unified", None)
        assert (await finance.get_transaction(context, scope, transaction.id)).facts == facts()
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(factory, actor) as context:
            scope = await resolve_scope(context, "unified", None)
            await finance.import_transaction(context, scope, cash.id, "after-disconnect", facts())


async def test_mock_repair_is_explicit_revision_nonce_scoped_and_does_not_complete_history(ledger):
    factory, actor, _, _, _, _, _, connection, *_ = ledger
    value = repair(0)
    async with tenant_transaction(factory, actor) as context:
        started = await lifecycle.mock_start(context, connection.id, value, GENERATION)
        assert started.state == "open"
        assert not (await lifecycle.current(context, connection.id)).acquisition_enabled
    async with tenant_transaction(factory, actor) as context:
        assert await lifecycle.mock_start(context, connection.id, value, GENERATION) == started
        done = await lifecycle.mock_finish(
            context, connection.id, started.id, value.nonce, GENERATION
        )
        assert done.state == "verified"
        view = await lifecycle.current(context, connection.id)
        assert view.connectivity == "syncing" and view.acquisition_enabled
        assert view.coverage == view.enrichment == view.authorization == "unknown"
    with pytest.raises(ConnectorFailure):
        async with tenant_transaction(factory, actor) as context:
            await lifecycle.mock_finish(context, connection.id, started.id, value.nonce, GENERATION)


async def test_first_disconnect_serializes_against_an_inflight_financial_writer(ledger):
    factory, actor, _, _, _, _, _, connection, cash, *_ = ledger
    entered = asyncio.Event()

    async def writer():
        entered.set()
        async with tenant_transaction(factory, actor) as context:
            scope = await resolve_scope(context, "unified", None)
            await finance.import_transaction(context, scope, cash.id, "disconnect-race", facts())

    task = None
    try:
        async with tenant_transaction(factory, actor) as context:
            # No prior lifecycle row exists. The uncommitted first disconnect
            # must still exclude a writer on a separate database connection.
            await lifecycle.disconnect(context, connection.id, action(0))
            task = asyncio.create_task(writer())
            await entered.wait()
            await asyncio.sleep(0.05)
            assert not task.done()
        with pytest.raises(FinancialAccessDenied):
            await asyncio.wait_for(task, timeout=5)
        async with tenant_transaction(factory, actor) as context:
            assert not (
                await context.session.execute(
                    text("SELECT id FROM app.transactions WHERE account_id=:id"), {"id": cash.id}
                )
            ).all()
    finally:
        if task is not None and not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)


async def test_refresh_is_unsupported_idempotent_and_cooldown_is_real(ledger):
    factory, actor, _, _, _, _, _, connection, *_ = ledger
    value = action(0)
    async with tenant_transaction(factory, actor) as context:
        result = await lifecycle.refresh(context, connection.id, value)
        assert result.status == "unsupported" and result.next_action_at is not None
    async with tenant_transaction(factory, actor) as context:
        assert await lifecycle.refresh(context, connection.id, value) == result
        view = await lifecycle.current(context, connection.id)
        assert view.provider_observed_at is None and view.connectivity == "unknown"
    with pytest.raises(ConnectorFailure) as error:
        async with tenant_transaction(factory, actor) as context:
            await lifecycle.refresh(context, connection.id, action(view.revision))
    assert error.value.status == 429
    # Disconnect is never blocked by a refresh/repair cooldown.
    async with tenant_transaction(factory, actor) as context:
        assert (
            await lifecycle.disconnect(context, connection.id, action(view.revision))
        ).local_disconnected


@pytest.mark.parametrize("change", ["nonce", "browser", "actor", "tenant", "consent", "disconnect"])
async def test_repair_denies_stale_or_forged_proof(ledger, second_tenant, change):
    factory, actor, stranger, personal, _, _, _, connection, *_ = ledger
    value = repair(0)
    async with tenant_transaction(factory, actor) as context:
        start = await lifecycle.mock_start(context, connection.id, value, GENERATION)
    selected, user, nonce, browser = factory, actor, value.nonce, GENERATION
    if change == "nonce":
        nonce = "f" * 64
    if change == "browser":
        browser = "f" * 64
    if change == "actor":
        user = stranger
    if change == "tenant":
        selected = second_tenant[0]
    if change in {"consent", "disconnect"}:
        async with tenant_transaction(factory, actor) as context:
            if change == "consent":
                for consent in await privacy.list_consents(context, limit=100):
                    if consent.purpose == "financial_data" and consent.workspace_id == personal.id:
                        await privacy.revoke(context, consent.id)
            else:
                view = await lifecycle.current(context, connection.id)
                await lifecycle.disconnect(context, connection.id, action(view.revision))
    with pytest.raises(ConnectorFailure):
        async with tenant_transaction(selected, user) as context:
            await lifecycle.mock_finish(context, connection.id, start.id, nonce, browser)


async def test_newer_observation_wins_and_revoked_authorization_cannot_be_overridden(
    ledger, migration_engine
):
    factory, actor, _, _, _, _, _, connection, *_ = ledger
    now = datetime.now(timezone.utc)
    async with tenant_transaction(factory, actor) as context:
        await lifecycle.mock_check(context, connection.id)
        view = await lifecycle.current(context, connection.id)
        assert (
            await context.session.execute(
                text("SELECT app.lifecycle_observe(:id,:gen,:revision,'ERROR_REPAIRABLE',:at)"),
                {"id": connection.id, "gen": view.generation, "revision": view.revision, "at": now},
            )
        ).scalar_one()
        view = await lifecycle.current(context, connection.id)
        assert not (
            await context.session.execute(
                text("SELECT app.lifecycle_observe(:id,:gen,:revision,'SYNCED',:at)"),
                {
                    "id": connection.id,
                    "gen": view.generation,
                    "revision": view.revision,
                    "at": now - timedelta(seconds=1),
                },
            )
        ).scalar_one()
        assert (await lifecycle.current(context, connection.id)).connectivity == "needs_repair"
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.connection_lifecycle SET source_authorization='revoked' WHERE connection_id=:id"
            ),
            {"id": connection.id},
        )
    async with tenant_transaction(factory, actor) as context:
        view = await lifecycle.current(context, connection.id)
        assert not (
            await context.session.execute(
                text("SELECT app.lifecycle_observe(:id,:gen,:revision,'SYNCED',:at)"),
                {
                    "id": connection.id,
                    "gen": view.generation,
                    "revision": view.revision,
                    "at": now + timedelta(seconds=1),
                },
            )
        ).scalar_one()
        assert not (await lifecycle.current(context, connection.id)).acquisition_enabled


async def test_gateway_rechecks_before_provider_call_after_local_disconnect(ledger):
    service = gateway()
    connection = await connect(service, ledger)
    factory, actor, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        await lifecycle.disconnect(context, connection.id, action(0))
    with pytest.raises(ProviderError):
        async with tenant_transaction(factory, actor) as context:
            scope = await resolve_scope(context, "unified", None)
            await service.sync_page(context, scope, connection.id)


async def test_runtime_dml_cross_tenant_reads_and_private_helpers_denied(ledger, second_tenant):
    factory, actor, stranger, _, _, _, _, connection, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        await lifecycle.mock_check(context, connection.id)
    for selected, user in ((factory, stranger), (second_tenant[0], actor)):
        async with tenant_transaction(selected, user) as context:
            assert not (
                await context.session.execute(text("SELECT * FROM app.connection_lifecycle"))
            ).all()
            with pytest.raises(ConnectorFailure):
                await lifecycle.current(context, connection.id)
    for query in (
        "DELETE FROM app.connection_lifecycle",
        "UPDATE app.connection_lifecycle SET control='enabled'",
        "SELECT app.lifecycle_source(NULL)",
    ):
        with pytest.raises(DBAPIError):
            async with tenant_transaction(factory, actor) as context:
                await context.session.execute(text(query))


@pytest.fixture
async def source(ledger, sandbox, migration_engine, monkeypatch):
    from fincopilot_api import account_setup

    original = sandbox[2].connector_snapshot

    async def snapshot(session):
        data = (await original(session)).model_dump(by_alias=True)
        for account in data["accounts"]:
            account["currencyCode"] = "USD"
        return ConnectorSnapshot.model_validate(data)

    monkeypatch.setattr(sandbox[2], "connector_snapshot", snapshot)
    value, attempt = await launch(ledger, sandbox, intent(ledger[3], origin=sandbox[2].origin))
    sandbox[2].connected = True
    factory, actor, _, workspace, *_ = ledger
    await sandbox[0].complete(
        actor, workspace.tenant_id, attempt.id, callback(value, attempt), GENERATION
    )
    await sandbox[0].tick()
    async with tenant_transaction(factory, actor) as context:
        imported = await account_setup.discover(
            context,
            attempt.id,
            account_setup.DiscoverAccounts(issuer="quiltt", nonce=value.nonce),
            GENERATION,
        )
        connection = (
            await context.session.execute(
                text("SELECT connection_id FROM app.accounts WHERE id=:id"),
                {"id": imported.items[0].account_id},
            )
        ).scalar_one()
    try:
        yield connection, imported.items[0].account_id
    finally:
        remove_imports(migration_engine, workspace.tenant_id)


@pytest.mark.parametrize("sandbox", ["MOCK", "MX", "FINICITY"], indirect=True)
async def test_sandbox_repair_reuses_exact_ids_and_escrow_cleanup_without_profile_revocation(
    ledger, sandbox, source
):
    factory, actor, _, workspace, *_ = ledger
    connection, account = source
    value = repair(0, True)
    try:
        launch = await sandbox[0].start(
            actor, workspace.tenant_id, value, GENERATION, repair_connection=connection
        )
    except ConnectorFailure as error:
        origin = error.__context__
        if isinstance(origin, DBAPIError):
            error.add_note(
                f"Repair SQLSTATE {getattr(origin.orig, 'sqlstate', 'unknown')}; closed status {error.status}"
            )
        raise
    assert launch.expected_connectivity_origin == sandbox[2].origin
    assert launch.connection_id == connection and launch.source_connection_id == "conn_Synthetic"
    assert launch.session_token and launch.session_token not in repr(launch)
    async with tenant_transaction(factory, actor) as context:
        assert (
            await context.session.execute(
                text(
                    "SELECT expires_at-created_at FROM app.sandbox_connector_attempts WHERE id=:id"
                ),
                {"id": launch.id},
            )
        ).scalar_one() == timedelta(minutes=5)
    # Recovery uses the durable attempt and encrypted escrow, never a second mint.
    restarted = SandboxConnector(
        sandbox[0].factory, sandbox[0].config, port=sandbox[1], reader=sandbox[2]
    )
    await restarted.tick()
    result = await restarted.complete(
        actor,
        workspace.tenant_id,
        launch.id,
        callback(value, launch),
        GENERATION,
        repair_connection=connection,
    )
    assert result.state == "verified"
    await sandbox[0].tick()
    async with tenant_transaction(factory, actor) as context:
        current = await lifecycle.current(context, connection)
        assert (
            current.connectivity == "syncing"
            and current.coverage == current.enrichment == "unknown"
        )
        assert (
            await context.session.execute(
                text("SELECT id FROM app.accounts WHERE id=:id"), {"id": account}
            )
        ).scalar_one() == account
    assert sandbox[1].creations == 1 and sandbox[1].revocations == 2


@pytest.mark.parametrize(
    "change", ["replacement", "disconnect", "consent", "configuration", "namespace"]
)
@pytest.mark.parametrize("sandbox", ["MOCK", "MX", "FINICITY"], indirect=True)
async def test_sandbox_repair_rechecks_identity_and_authority_before_finish(
    ledger, sandbox, source, migration_engine, change
):
    factory, actor, _, workspace, *_ = ledger
    connection, _ = source
    value = repair(0, True)
    started = await sandbox[0].start(
        actor, workspace.tenant_id, value, GENERATION, repair_connection=connection
    )
    proof = callback(value, started)
    if change == "replacement":
        proof = callback(value, started, connection_id="conn_Replacement")
    elif change in {"configuration", "namespace"}:
        with migration_engine.begin() as db:
            if change == "configuration":
                db.execute(
                    text(
                        "UPDATE app.provider_configurations SET generation=generation+1 WHERE id=:id"
                    ),
                    {"id": sandbox[0].config.configuration_id},
                )
            else:
                db.execute(
                    text(
                        "UPDATE app.provider_namespaces SET status='revoked' WHERE id=(SELECT provider_namespace_id FROM app.connections WHERE id=:id)"
                    ),
                    {"id": connection},
                )
    else:
        async with tenant_transaction(factory, actor) as context:
            if change == "disconnect":
                current = await lifecycle.current(context, connection)
                await lifecycle.disconnect(context, connection, action(current.revision))
            else:
                for consent in await privacy.list_consents(context, limit=100):
                    if consent.purpose == "financial_data" and consent.workspace_id == workspace.id:
                        await privacy.revoke(context, consent.id)
    with pytest.raises(ConnectorFailure):
        await sandbox[0].complete(
            actor, workspace.tenant_id, started.id, proof, GENERATION, repair_connection=connection
        )
    # The cleanup capability is independent of withdrawn financial consent.
    await sandbox[0].tick()
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT state FROM app.sandbox_connector_attempts WHERE id=:id"),
                {"id": started.id},
            ).scalar_one()
            != "verified"
        )


async def test_sandbox_cancel_retains_populated_profile_and_source_history(ledger, sandbox, source):
    factory, actor, _, workspace, *_ = ledger
    connection, account = source
    value = repair(0, True)
    launch = await sandbox[0].start(
        actor, workspace.tenant_id, value, GENERATION, repair_connection=connection
    )
    await sandbox[0].cancel(actor, workspace.tenant_id, launch.id, value.nonce, GENERATION)
    await sandbox[0].tick()
    async with tenant_transaction(factory, actor) as context:
        assert (
            await context.session.execute(
                text("SELECT count(*) FROM app.provider_source_bindings WHERE connection_id=:id"),
                {"id": connection},
            )
        ).scalar_one() == 1
        assert (
            await context.session.execute(
                text("SELECT id FROM app.accounts WHERE id=:id"), {"id": account}
            )
        ).scalar_one() == account
        assert (
            await context.session.execute(
                text("SELECT state FROM app.provider_profile_contexts WHERE tenant_id=:tenant"),
                {"tenant": workspace.tenant_id},
            )
        ).scalar_one() == "active"


async def test_full_profile_proof_denies_extra_or_unmapped_accounts_before_browser_token(
    ledger, sandbox, source, monkeypatch
):
    _, actor, _, workspace, *_ = ledger
    connection, _ = source
    original = sandbox[2].connector_snapshot

    async def extra(session):
        data = (await original(session)).model_dump(by_alias=True)
        other = dict(data["accounts"][0])
        other["id"] = "acct_Unmapped"
        data["accounts"] = [*data["accounts"], other]
        return ConnectorSnapshot.model_validate(data)

    monkeypatch.setattr(sandbox[2], "connector_snapshot", extra)
    with pytest.raises(ConnectorFailure):
        await sandbox[0].start(
            actor, workspace.tenant_id, repair(0, True), GENERATION, repair_connection=connection
        )
    await sandbox[0].tick()
    assert sandbox[1].revocations == 2


async def test_bff_lifecycle_confirmation_csrf_scope_and_revision(privacy_http):
    client, login, actor, _, workspace, _ = privacy_http
    headers = await login(actor)
    response = await client.get("/api/v1/connections", headers=headers)
    assert response.status_code == 200 and response.json()
    identity = response.json()[0]["id"]
    path = f"/api/v1/connections/{identity}"
    value = {"request_id": str(uuid4()), "expected_revision": 0}
    assert (
        await client.post(
            path + "/disconnect",
            json=value,
            headers={k: v for k, v in headers.items() if k != "X-CSRF-Token"},
        )
    ).status_code == 403
    done = await client.post(path + "/disconnect", json=value, headers=headers)
    assert done.status_code == 200 and done.json()["local_disconnected"]
    current = (await client.get(path, headers=headers)).json()
    assert not current["acquisition_enabled"]
    request = repair(current["revision"]).model_dump(mode="json")
    assert (
        await client.post(path + "/repair", json={**request, "confirmed": False}, headers=headers)
    ).status_code == 422
    started = await client.post(path + "/repair", json=request, headers=headers)
    assert started.status_code == 200 and started.json()["state"] == "open"
    finish = await client.post(
        path + f"/repair/{started.json()['id']}/complete",
        json={"nonce": request["nonce"]},
        headers=headers,
    )
    assert finish.status_code == 200 and finish.json()["state"] == "verified"
    current = (await client.get(path, headers=headers)).json()
    assert current["acquisition_enabled"] and current["connectivity"] == "syncing"
    assert current["coverage"] == current["enrichment"] == "unknown"
