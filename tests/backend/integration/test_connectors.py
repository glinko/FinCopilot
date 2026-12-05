"""Actual PostgreSQL/runtime RLS and Redis-backed BFF; no remote bank calls."""

import asyncio
from uuid import UUID, uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import connectors, privacy
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_privacy import privacy_http as privacy_http

pytestmark = pytest.mark.integration
GENERATION = "b" * 64


def intent(workspace):
    return connectors.Start(
        workspace_id=workspace.id,
        request_id=uuid4(),
        nonce=uuid4().hex * 2,
        confirmed=True,
        consent_version="phase0-synthetic-v1",
    )


@pytest.fixture(autouse=True)
async def cleanup(ledger, migration_engine):
    yield
    tenant = ledger[3].tenant_id
    with migration_engine.begin() as db:
        for table in (
            "connector_verified_accounts",
            "connector_attempts",
            "provider_profile_leases",
            "provider_profile_scopes",
            "provider_profile_contexts",
            "provider_profiles",
            "provider_configurations",
        ):
            db.execute(text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"), {"tenant": tenant})


async def begin(ledger, value=None):
    factory, actor, _, workspace, *_ = ledger
    value = value or intent(workspace)
    async with tenant_transaction(factory, actor) as context:
        result = await connectors.start(context, value, GENERATION)
    return value, result


async def finish(ledger, value, attempt, **changes):
    factory, actor, *_ = ledger
    callback = connectors.Callback(
        nonce=value.nonce, issuer="mock", connection_id=attempt.connection_hint
    )
    callback = callback.model_copy(update=changes)
    async with tenant_transaction(factory, actor) as context:
        return await connectors.complete(context, attempt.id, callback, GENERATION)


async def test_explicit_intent_idempotency_and_server_verified_ids_without_financial_import(ledger):
    value, attempt = await begin(ledger)
    assert attempt.state == "open" and not attempt.accounts
    _, retried = await begin(ledger, value)
    assert retried == attempt
    result = await finish(ledger, value, attempt)
    assert result.state == "verified" and result.connection_hint is None
    assert {item.kind for item in result.accounts} == {"checking", "credit_card"}
    assert all(item.currency == "USD" for item in result.accounts)
    factory, actor, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        assert (
            await context.session.execute(text("SELECT count(*) FROM app.accounts"))
        ).scalar_one() == 2
        assert (
            await context.session.execute(text("SELECT count(*) FROM app.transactions"))
        ).scalar_one() == 0
        events = (
            (
                await context.session.execute(
                    text(
                        "SELECT action FROM app.security_audit_events "
                        "WHERE action LIKE 'connector_%'"
                    )
                )
            )
            .scalars()
            .all()
        )
        assert events.count("connector_attempt_changed") == 2
        assert events.count("connector_account_staged") == 2


@pytest.mark.parametrize(
    "change", [{"nonce": "f" * 64}, {"issuer": "quiltt"}, {"connection_id": "mock-" + "f" * 32}]
)
async def test_callback_substitution_has_no_effect(ledger, change):
    value, attempt = await begin(ledger)
    with pytest.raises(connectors.ConnectorFailure) as error:
        await finish(ledger, value, attempt, **change)
    assert error.value.status == 404
    assert (await finish(ledger, value, attempt)).state == "verified"


async def test_profile_identity_mismatch_is_not_a_provider_receipt(ledger, monkeypatch):
    value, attempt = await begin(ledger)

    async def absent(*args):
        return None

    monkeypatch.setattr(connectors.MockConnector, "verify", absent)
    with pytest.raises(connectors.ConnectorFailure):
        await finish(ledger, value, attempt)


async def test_replay_and_changed_idempotency_proof_denied(ledger):
    value, attempt = await begin(ledger)
    with pytest.raises(connectors.ConnectorFailure) as error:
        await begin(ledger, value.model_copy(update={"nonce": "f" * 64}))
    assert error.value.status == 409
    await finish(ledger, value, attempt)
    with pytest.raises(connectors.ConnectorFailure) as error:
        await finish(ledger, value, attempt)
    assert error.value.status == 409


async def test_cancel_idempotent_and_late_callback_denied(ledger):
    value, attempt = await begin(ledger)
    factory, actor, *_ = ledger
    for _ in range(2):
        async with tenant_transaction(factory, actor) as context:
            await connectors.cancel(context, attempt.id, value.nonce, GENERATION)
    with pytest.raises(connectors.ConnectorFailure):
        await finish(ledger, value, attempt)


async def test_cancel_remains_possible_after_consent_revocation(ledger):
    value, attempt = await begin(ledger)
    factory, actor, _, workspace, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        for grant in await privacy.list_consents(context, limit=100):
            if grant.workspace_id == workspace.id and grant.purpose == "financial_data":
                await privacy.revoke(context, grant.id)
    with pytest.raises(connectors.ConnectorFailure):
        await finish(ledger, value, attempt)
    async with tenant_transaction(factory, actor) as context:
        assert not (
            await context.session.execute(text("SELECT * FROM app.connector_attempts"))
        ).all()
        await connectors.cancel(context, attempt.id, value.nonce, GENERATION)


async def test_stale_browser_generation_cross_actor_and_cross_tenant_denied(ledger, second_tenant):
    value, attempt = await begin(ledger)
    factory, actor, stranger, *_ = ledger
    other, *_ = second_tenant
    for selected, user, generation in (
        (factory, actor, "f" * 64),
        (factory, stranger, GENERATION),
        (other, actor, GENERATION),
    ):
        with pytest.raises(connectors.ConnectorFailure) as error:
            async with tenant_transaction(selected, user) as context:
                await connectors.current(context, attempt.id, value.nonce, generation)
        assert error.value.status == 404


async def test_expiry_and_configuration_generation_loss_denied(ledger, migration_engine):
    value, attempt = await begin(ledger)
    with migration_engine.begin() as db:
        db.execute(text("ALTER TABLE app.connector_attempts DISABLE TRIGGER connector_identity"))
        try:
            db.execute(
                text(
                    "UPDATE app.connector_attempts SET created_at=created_at-interval '10 minutes', "
                    "expires_at=expires_at-interval '10 minutes' WHERE id=:id"
                ),
                {"id": attempt.id},
            )
        finally:
            db.execute(text("ALTER TABLE app.connector_attempts ENABLE TRIGGER connector_identity"))
    with pytest.raises(connectors.ConnectorFailure):
        await finish(ledger, value, attempt)
    value, attempt = await begin(ledger)
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.provider_configurations SET status='revoked',generation=generation+1 "
                "WHERE tenant_id=:tenant"
            ),
            {"tenant": ledger[3].tenant_id},
        )
    with pytest.raises(connectors.ConnectorFailure):
        await finish(ledger, value, attempt)
    with pytest.raises(connectors.ConnectorFailure):
        await begin(ledger)


async def test_runtime_cannot_forge_or_mutate_staging_rows(ledger):
    value, attempt = await begin(ledger)
    factory, actor, *_ = ledger
    for sql in (
        "UPDATE app.connector_attempts SET state='verified' WHERE id=:id",
        "DELETE FROM app.connector_attempts WHERE id=:id",
        "INSERT INTO app.connector_verified_accounts SELECT * FROM app.connector_verified_accounts",
    ):
        with pytest.raises(DBAPIError) as error:
            async with tenant_transaction(factory, actor) as context:
                await context.session.execute(text(sql), {"id": attempt.id})
        assert error.value.orig.sqlstate == "42501"
    assert (await finish(ledger, value, attempt)).state == "verified"


async def test_finish_cancel_race_has_one_terminal_state_no_partial_staging(
    ledger, migration_engine
):
    value, attempt = await begin(ledger)
    factory, actor, *_ = ledger

    async def cancel():
        async with tenant_transaction(factory, actor) as context:
            await connectors.cancel(context, attempt.id, value.nonce, GENERATION)

    results = await asyncio.gather(finish(ledger, value, attempt), cancel(), return_exceptions=True)
    assert sum(isinstance(result, connectors.ConnectorFailure) for result in results) == 1
    with migration_engine.connect() as db:
        state = db.execute(
            text("SELECT state FROM app.connector_attempts WHERE id=:id"), {"id": attempt.id}
        ).scalar_one()
        count = db.execute(
            text("SELECT count(*) FROM app.connector_verified_accounts WHERE attempt_id=:id"),
            {"id": attempt.id},
        ).scalar_one()
        assert (state, count) in {("verified", 2), ("cancelled", 0)}


async def test_bff_explicit_confirmation_csrf_generation_validation_and_scope(privacy_http):
    client, login, actor, stranger, workspace, _ = privacy_http
    body = intent(workspace).model_dump(mode="json")
    assert (await client.post("/api/v1/connectors", json=body)).status_code == 401
    headers = await login(actor)
    for omission in ("Origin", "X-CSRF-Token"):
        assert (
            await client.post(
                "/api/v1/connectors",
                json=body,
                headers={k: v for k, v in headers.items() if k != omission},
            )
        ).status_code == 403
    for change in (
        {"confirmed": False},
        {"confirmed": "true"},
        {"issuer": "quiltt"},
        {"token": "secret-canary"},
    ):
        response = await client.post("/api/v1/connectors", json={**body, **change}, headers=headers)
        assert response.status_code == 422 and "secret-canary" not in response.text
    response = await client.post("/api/v1/connectors", json=body, headers=headers)
    assert response.status_code == 200, response.text
    attempt = response.json()
    assert "token" not in attempt and "context_id" not in attempt
    path = "/api/v1/connectors/" + attempt["id"] + "/complete"
    callback = {
        "nonce": body["nonce"],
        "issuer": "mock",
        "connection_id": attempt["connection_hint"],
    }
    assert (
        await client.post(
            path, json=callback, headers={**headers, "X-Session-Generation": "f" * 64}
        )
    ).status_code == 409
    denied = await login(stranger)
    assert (await client.post(path, json=callback, headers=denied)).status_code == 404
    assert (await client.post("/api/v1/connectors", json=body, headers=denied)).status_code == 404
    # A new BFF session cannot consume an attempt from the previous generation.
    fresh = await login(actor)
    assert (await client.post(path, json=callback, headers=fresh)).status_code == 404
    body["request_id"] = str(uuid4())
    attempt = (await client.post("/api/v1/connectors", json=body, headers=fresh)).json()
    callback["connection_id"] = attempt["connection_hint"]
    completed = await client.post(
        "/api/v1/connectors/" + attempt["id"] + "/complete", json=callback, headers=fresh
    )
    assert completed.status_code == 200 and len(completed.json()["accounts"]) == 2
    assert UUID(completed.json()["id"]) == UUID(attempt["id"])
