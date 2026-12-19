"""Real non-bypass PostgreSQL/BFF with an explicit synthetic Quiltt port."""

import asyncio
import hashlib
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import privacy
from fincopilot_api.connectors import ConnectorFailure
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.profile_client import SessionInvalid
from fincopilot_api.providers.quiltt import ConnectorSnapshot, QuilttClient, QuilttConfig
from fincopilot_api.sandbox_connector import (
    SandboxCallback,
    SandboxConfig,
    SandboxConnector,
    SandboxStart,
)
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_privacy import privacy_http as privacy_http
from test_profile_management import SyntheticPort

pytestmark = pytest.mark.integration
GENERATION = "b" * 64
CANARY = "synthetic-profile-session-canary"


class Port(SyntheticPort):
    fail_issue = False

    def configuration(self):
        return "quiltt", "sandbox", "sandbox_fixture"

    async def issue(self, receipt):
        if self.fail_issue:
            self.issues += 1
            raise ProviderError(ErrorCode.UNAVAILABLE)
        return await super().issue(receipt)


class Reader(QuilttClient):
    connected = False
    wrong_connection = False
    calls = 0
    origin = "MOCK"
    status = "SYNCING"
    account_origin = None
    account_ids = ("acct_Synthetic",)
    currency = None

    async def connector_snapshot(self, session):
        self.calls += 1
        assert session.token.get_secret_value() == CANARY
        connection = "conn_Wrong" if self.wrong_connection else "conn_Synthetic"
        return ConnectorSnapshot.model_validate(
            {
                "connections": [
                    {"id": "conn_Synthetic", "provider": self.origin, "status": self.status}
                ]
                if self.connected
                else [],
                "accounts": [
                    {
                        "id": account_id,
                        "kind": "DEPOSITORY",
                        "currencyCode": self.currency,
                        "provider": self.account_origin or self.origin,
                        "connection": {"id": connection},
                    }
                    for account_id in self.account_ids
                ]
                if self.connected
                else [],
            }
        )


@pytest.fixture
async def sandbox(ledger, migration_engine, request):
    factory, _, _, workspace, *_ = ledger
    origin = getattr(request, "param", "MOCK")
    from fincopilot_api.providers.quiltt import SCHEMA_SHA256, ReviewedSandbox

    assert origin in {"MOCK", "PLAID", "MX", "FINICITY"}
    configuration = uuid4()
    reviewed = (
        ReviewedSandbox(
            tenant_id=workspace.tenant_id,
            configuration_id=configuration,
            reference="sandbox_fixture",
            environment_id="env_Synthetic",
            connector_id="syntheticfixture",
            origin=origin,
            schema_sha256=SCHEMA_SHA256,
            dashboard_rechecked=True,
            rights_confirmed=True,
            no_charge_confirmed=True,
            mx_enrichment=False,
        )
        if origin in ("MX", "FINICITY")
        else None
    )
    cfg = SandboxConfig(
        tenant_id=workspace.tenant_id,
        configuration_id=configuration,
        connector_id="syntheticfixture",
        environment_id="env_Synthetic",
        provider=QuilttConfig(
            reference="sandbox_fixture",
            api_key=SecretStr("synthetic-api-key-never-for-network"),
            expected_connectivity_origin=origin,
            reviewed_sandbox=reviewed,
        ),
        vault_key=SecretStr("e" * 64),
        cleanup_key=SecretStr("f" * 64),
    )
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.provider_configurations(id,tenant_id,adapter,environment,configuration_ref,status,expected_connectivity_origin) "
                "VALUES(:id,:tenant,'quiltt','sandbox','sandbox_fixture','active',:origin)"
            ),
            {"id": cfg.configuration_id, "tenant": cfg.tenant_id, "origin": origin.lower()},
        )
    port = Port()
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.sandbox_connector_controls(tenant_id,configuration_id,capability_digest) VALUES(:tenant,:cfg,:digest)"
            ),
            {
                "tenant": cfg.tenant_id,
                "cfg": cfg.configuration_id,
                "digest": hashlib.sha256(cfg.cleanup_key.get_secret_value().encode()).hexdigest(),
            },
        )
    reader = Reader(cfg.provider)
    reader.origin = origin
    service = SandboxConnector(factory, cfg, port=port, reader=reader)
    await service.tick()
    try:
        yield service, port, reader
    finally:
        await reader.aclose()
        with migration_engine.begin() as db:
            for table in (
                "sandbox_connector_events",
                "sandbox_connector_accounts",
                "sandbox_connector_sessions",
            ):
                if table == "sandbox_connector_sessions":
                    db.execute(
                        text(
                            "DELETE FROM app.sandbox_connector_sessions WHERE attempt_id IN "
                            "(SELECT id FROM app.sandbox_connector_attempts WHERE tenant_id=:tenant)"
                        ),
                        {"tenant": cfg.tenant_id},
                    )
                else:
                    db.execute(
                        text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"),
                        {"tenant": cfg.tenant_id},
                    )
            for table in (
                "sandbox_connector_attempts",
                "sandbox_connector_controls",
                "provider_profile_leases",
                "provider_profile_scopes",
                "provider_profile_contexts",
                "provider_profiles",
                "provider_configurations",
            ):
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": cfg.tenant_id},
                )


def intent(workspace, *, origin="MOCK"):
    return SandboxStart(
        workspace_id=workspace.id,
        request_id=uuid4(),
        nonce=uuid4().hex * 2,
        confirmed=True,
        consent_version="sandbox-connect-v1",
        expected_connectivity_origin=origin,
    )


async def launch(ledger, sandbox, value=None):
    _, actor, _, workspace, *_ = ledger
    value = value or intent(workspace)
    try:
        return value, await sandbox[0].start(actor, workspace.tenant_id, value, GENERATION)
    except ConnectorFailure as error:
        # Only a driver code and structural identifiers, never SQL parameters,
        # provider responses or raw financial payloads, belong in test output.
        origin = error.__context__
        if isinstance(origin, DBAPIError):
            import re

            state = getattr(origin.orig, "sqlstate", "unknown")
            # Identify only the static local function, never the SQL arguments
            # or driver context. This helps distinguish bounded query timeouts.
            operation = re.match(r"SELECT app\.(sandbox_[a-z_]{1,64})\(", origin.statement or "")
            if operation:
                error.add_note("Connector function " + operation.group(1))
            context = getattr(getattr(origin.orig, "diag", None), "context", "") or ""
            functions = re.findall(
                r'(?:PL/pgSQL|SQL) function "?([A-Za-z_][A-Za-z0-9_.]{0,100})', context
            )
            if functions:
                error.add_note("Connector function stack " + " -> ".join(functions[:8]))
            message = getattr(getattr(origin.orig, "diag", None), "message_primary", "") or ""
            if state.startswith("42") and re.fullmatch(r'[A-Za-z0-9_ ."():,\-]+', message):
                error.add_note(f"Connector schema failure {state}: {message}")
            else:
                error.add_note(f"Connector SQLSTATE {state}; closed status {error.status}")
        raise


def callback(value, launch, **changes):
    return SandboxCallback(
        nonce=value.nonce,
        issuer="quiltt",
        connector_id=launch.connector_id,
        profile_id=launch.profile_id,
        connection_id="conn_Synthetic",
    ).model_copy(update=changes)


async def test_durable_single_issuance_encrypted_escrow_and_restart_finish_cleanup(
    ledger, sandbox, migration_engine
):
    service, port, reader = sandbox
    value, result = await launch(ledger, sandbox)
    assert result.session_token == CANARY and CANARY not in repr(result)
    _, retry = await launch(ledger, sandbox, value)
    assert retry.id == result.id and port.issues == port.creations == 1
    with migration_engine.connect() as db:
        cipher = db.execute(
            text("SELECT ciphertext FROM app.sandbox_connector_sessions WHERE attempt_id=:id"),
            {"id": result.id},
        ).scalar_one()
        assert CANARY not in cipher and len(cipher) > 100
    restarted = SandboxConnector(service.factory, service.config, port=port, reader=reader)
    await restarted.tick()
    reader.connected = True
    _, actor, _, workspace, *_ = ledger
    verified = await restarted.complete(
        actor, workspace.tenant_id, result.id, callback(value, result), GENERATION
    )
    assert verified.state == "verified" and len(verified.accounts) == 1
    assert verified.accounts[0].currency is None
    assert "session_token" not in verified.model_dump()
    await restarted.tick()
    assert port.revocations == 1
    with migration_engine.connect() as db:
        row = db.execute(
            text(
                "SELECT ciphertext,cleanup_outcome FROM app.sandbox_connector_sessions WHERE attempt_id=:id"
            ),
            {"id": result.id},
        ).one()
        assert row.ciphertext is None and row.cleanup_outcome == "revoked"


@pytest.mark.parametrize(
    "changes",
    [
        {"nonce": "f" * 64},
        {"connector_id": "differentfixture"},
        {"profile_id": "p_Other"},
        {"connection_id": "conn_Other"},
    ],
)
async def test_untrusted_callbacks_cannot_select_profile_connection_or_scope(
    ledger, sandbox, changes
):
    value, result = await launch(ledger, sandbox)
    service, _, reader = sandbox
    reader.connected = True
    _, actor, _, workspace, *_ = ledger
    with pytest.raises(ConnectorFailure):
        await service.complete(
            actor, workspace.tenant_id, result.id, callback(value, result, **changes), GENERATION
        )
    assert (
        await service.complete(
            actor, workspace.tenant_id, result.id, callback(value, result), GENERATION
        )
    ).state == "verified"
    with pytest.raises(ConnectorFailure):
        await service.complete(
            actor, workspace.tenant_id, result.id, callback(value, result), GENERATION
        )


async def test_account_connection_is_verified_not_just_success_callback(ledger, sandbox):
    value, result = await launch(ledger, sandbox)
    service, _, reader = sandbox
    reader.connected = reader.wrong_connection = True
    _, actor, _, workspace, *_ = ledger
    with pytest.raises(ConnectorFailure):
        await service.complete(
            actor, workspace.tenant_id, result.id, callback(value, result), GENERATION
        )


async def test_revoked_consent_hides_source_and_cleanup_needs_no_impersonation(
    ledger, sandbox, migration_engine
):
    value, result = await launch(ledger, sandbox)
    service, port, _ = sandbox
    factory, actor, _, workspace, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        for grant in await privacy.list_consents(context, limit=100):
            if grant.workspace_id == workspace.id and grant.purpose == "financial_data":
                await privacy.revoke(context, grant.id)
    with pytest.raises(ConnectorFailure):
        await service.status(actor, workspace.tenant_id, result.id, value.nonce, GENERATION)
    await service.tick()
    assert port.revocations == 1
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text(
                    "SELECT actor_kind FROM app.sandbox_connector_events WHERE attempt_id=:id AND action='revoked'"
                ),
                {"id": result.id},
            ).scalar_one()
            == "cleanup"
        )


async def test_ambiguous_issuance_is_not_retried_or_claimed_cleaned(
    ledger, sandbox, migration_engine
):
    service, port, _ = sandbox
    port.fail_issue = True
    value = intent(ledger[3])
    with pytest.raises(ProviderError):
        await launch(ledger, sandbox, value)
    with pytest.raises(ConnectorFailure):
        await launch(ledger, sandbox)
    await service.tick()
    assert port.issues == 1 and port.revocations == 0
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text(
                    "SELECT count(*) FROM app.sandbox_connector_sessions WHERE ciphertext IS NULL AND cleanup_outcome IS NULL"
                )
            ).scalar_one()
            == 1
        )


async def test_cleanup_failure_blocks_new_issuance_and_survives_retry(
    ledger, sandbox, migration_engine
):
    value, result = await launch(ledger, sandbox)
    service, port, _ = sandbox
    _, actor, _, workspace, *_ = ledger
    await service.cancel(actor, workspace.tenant_id, result.id, value.nonce, GENERATION)
    port.fail_revoke = True
    await service.tick()
    assert not service.cleanup_healthy
    with pytest.raises(ConnectorFailure):
        await launch(ledger, sandbox)
    port.fail_revoke = False
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.sandbox_connector_sessions SET cleanup_claimed_at=NULL WHERE attempt_id=:id"
            ),
            {"id": result.id},
        )
    await service.tick()
    assert service.cleanup_healthy and port.revocations == 2


async def test_partial_profile_stale_generation_actor_and_tenant_cannot_obtain_token(
    ledger, sandbox, second_tenant
):
    value, result = await launch(ledger, sandbox)
    service, port, _ = sandbox
    factory, actor, stranger, workspace, business, *_ = ledger
    other, *_ = second_tenant
    for principal, tenant, generation in (
        (actor, workspace.tenant_id, "f" * 64),
        (stranger, workspace.tenant_id, GENERATION),
        (actor, other.kw["info"]["tenant_id"], GENERATION),
    ):
        with pytest.raises(ConnectorFailure):
            await service.status(principal, tenant, result.id, value.nonce, generation)
    async with tenant_transaction(factory, actor) as context:
        await privacy.grant(context, business.id, "financial_data", privacy.POLICY_VERSION)
        identity = (
            await context.session.execute(
                text("SELECT context_id FROM app.sandbox_connector_attempts WHERE id=:id"),
                {"id": result.id},
            )
        ).scalar_one()
        await context.session.execute(
            text("SELECT app.profile_scope(:id,:ws)"), {"id": identity, "ws": business.id}
        )
    with pytest.raises(ConnectorFailure):
        await launch(ledger, sandbox, value)
    await service.tick()
    assert port.issues == 1 and port.revocations == 1


async def test_runtime_cannot_read_ciphertext_or_forge_staging(ledger, sandbox):
    await launch(ledger, sandbox)
    factory, actor, *_ = ledger
    for sql in (
        "SELECT * FROM app.sandbox_connector_sessions",
        "DELETE FROM app.sandbox_connector_attempts",
        "INSERT INTO app.sandbox_connector_accounts SELECT * FROM app.sandbox_connector_accounts",
    ):
        with pytest.raises(DBAPIError) as error:
            async with tenant_transaction(factory, actor) as context:
                await context.session.execute(text(sql))
        assert error.value.orig.sqlstate == "42501"


async def test_cleanup_control_cannot_be_forged_by_runtime_or_another_configuration(
    ledger, sandbox
):
    service, _, _ = sandbox
    value, result = await launch(ledger, sandbox)
    await service.cancel(ledger[1], ledger[3].tenant_id, result.id, value.nonce, GENERATION)
    with pytest.raises(DBAPIError) as error:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await context.session.execute(
                text("SELECT app.sandbox_connector_cleanup(:tenant,:cfg,:key)"),
                {
                    "tenant": service.config.tenant_id,
                    "cfg": service.config.configuration_id,
                    "key": "a" * 64,
                },
            )
    assert error.value.orig.sqlstate == "42501"
    await service.tick()
    assert sandbox[1].revocations == 1


async def test_existing_remote_data_prevents_first_browser_token_release(
    ledger, sandbox, migration_engine
):
    service, port, reader = sandbox
    reader.connected = True
    with pytest.raises(ConnectorFailure):
        await launch(ledger, sandbox)
    await service.tick()
    assert port.issues == 1 and port.revocations == 1
    with migration_engine.connect() as db:
        assert (
            db.execute(text("SELECT count(*) FROM app.sandbox_connector_accounts")).scalar_one()
            == 0
        )
        assert (
            db.execute(
                text("SELECT empty_verified_at FROM app.sandbox_connector_attempts")
            ).scalar_one()
            is None
        )


async def test_local_attempt_expiry_revokes_instead_of_assuming_provider_expiry(
    ledger, sandbox, migration_engine
):
    _, result = await launch(ledger, sandbox)
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.sandbox_connector_attempts SET created_at=created_at-interval '10 minutes', "
                "expires_at=expires_at-interval '10 minutes' WHERE id=:id"
            ),
            {"id": result.id},
        )
    await sandbox[0].tick()
    assert sandbox[1].revocations == 1
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text(
                    "SELECT cleanup_outcome FROM app.sandbox_connector_sessions WHERE attempt_id=:id"
                ),
                {"id": result.id},
            ).scalar_one()
            == "revoked"
        )


async def test_cipher_and_provider_expiry_must_agree_before_forgetting_token(
    ledger, sandbox, migration_engine
):
    value, result = await launch(ledger, sandbox)
    service, port, _ = sandbox
    await service.cancel(ledger[1], ledger[3].tenant_id, result.id, value.nonce, GENERATION)
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.sandbox_connector_sessions SET provider_expires_at=clock_timestamp()-interval '1 minute' WHERE attempt_id=:id"
            ),
            {"id": result.id},
        )
    await service.tick()
    assert not service.cleanup_healthy and port.revocations == 0
    with migration_engine.connect() as db:
        assert db.execute(
            text(
                "SELECT ciphertext IS NOT NULL AND cleanup_outcome IS NULL FROM app.sandbox_connector_sessions WHERE attempt_id=:id"
            ),
            {"id": result.id},
        ).scalar_one()


async def test_actual_expired_sealed_session_clears_with_expiry_outcome(
    ledger, sandbox, migration_engine
):
    value, result = await launch(ledger, sandbox)
    service, port, _ = sandbox
    await service.cancel(ledger[1], ledger[3].tenant_id, result.id, value.nonce, GENERATION)
    with migration_engine.begin() as db:
        cipher = db.execute(
            text("SELECT ciphertext FROM app.sandbox_connector_sessions WHERE attempt_id=:id"),
            {"id": result.id},
        ).scalar_one()
        session = service.vault.open(result.id, cipher)
        expired = (datetime.now(timezone.utc) - timedelta(minutes=1)).replace(microsecond=0)
        session = session.model_copy(
            update={"expires_at": expired, "expiration": int(expired.timestamp())}
        )
        db.execute(
            text(
                "UPDATE app.sandbox_connector_sessions SET ciphertext=:cipher,provider_expires_at=:expiry WHERE attempt_id=:id"
            ),
            {"id": result.id, "cipher": service.vault.seal(result.id, session), "expiry": expired},
        )
    await service.tick()
    assert port.revocations == 0
    with migration_engine.connect() as db:
        row = db.execute(
            text(
                "SELECT ciphertext,cleanup_outcome FROM app.sandbox_connector_sessions WHERE attempt_id=:id"
            ),
            {"id": result.id},
        ).one()
        assert row.ciphertext is None and row.cleanup_outcome == "provider_expired"


async def test_same_intent_concurrency_never_mints_two_sessions(ledger, sandbox):
    value = intent(ledger[3])
    results = await asyncio.gather(
        launch(ledger, sandbox, value), launch(ledger, sandbox, value), return_exceptions=True
    )
    assert any(not isinstance(v, Exception) for v in results)
    assert sandbox[1].issues == sandbox[1].creations == 1


async def test_restart_after_lost_revoke_receipt_records_invalidated_not_deleted(
    ledger, sandbox, migration_engine, monkeypatch
):
    value, result = await launch(ledger, sandbox)
    service, port, _ = sandbox
    await service.cancel(ledger[1], ledger[3].tenant_id, result.id, value.nonce, GENERATION)

    async def already_invalid(session):
        raise SessionInvalid()

    monkeypatch.setattr(port, "revoke", already_invalid)
    await service.tick()
    assert service.cleanup_healthy
    with migration_engine.connect() as db:
        row = db.execute(
            text(
                "SELECT ciphertext,cleanup_outcome FROM app.sandbox_connector_sessions WHERE attempt_id=:id"
            ),
            {"id": result.id},
        ).one()
        assert row.ciphertext is None and row.cleanup_outcome == "invalidated"


async def test_bff_opt_in_default_off_and_rotation_withdraws_capability(
    privacy_http, sandbox, migration_engine
):
    client, login, actor, _, workspace, _ = privacy_http
    headers = await login(actor)
    path = "/api/v1/connectors/quiltt"
    assert (await client.get(path, headers=headers)).json() == {
        "enabled": False,
        "expected_connectivity_origin": "MOCK",
    }
    client._transport.app.state.sandbox_connector = sandbox[0]
    body = intent(workspace).model_dump(mode="json")
    for changed in (
        {"confirmed": False},
        {"consent_version": "phase0-synthetic-v1"},
        {"token": "secret-canary"},
    ):
        response = await client.post(path, headers=headers, json={**body, **changed})
        assert response.status_code == 422 and "secret-canary" not in response.text
    response = await client.post(path, headers=headers, json=body)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["session_token"] == CANARY
    response = await client.post(
        "/api/auth/tenant",
        headers=headers,
        json={
            "tenant_id": str(workspace.tenant_id),
            "session_generation": headers["X-Session-Generation"],
        },
    )
    assert response.status_code == 200
    await sandbox[0].tick()
    assert sandbox[1].revocations == 1
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT state FROM app.sandbox_connector_attempts WHERE id=:id"),
                {"id": UUID(result["id"])},
            ).scalar_one()
            == "cancelled"
        )


async def test_bff_guard_survives_network_wait_without_changing_financial_timeouts(
    privacy_http, sandbox, monkeypatch
):
    client, login, actor, _, workspace, _ = privacy_http
    headers = await login(actor)
    client._transport.app.state.sandbox_connector = sandbox[0]
    original = sandbox[2].connector_snapshot

    async def slow(session):
        await asyncio.sleep(6)
        return await original(session)

    monkeypatch.setattr(sandbox[2], "connector_snapshot", slow)
    response = await client.post(
        "/api/v1/connectors/quiltt", headers=headers, json=intent(workspace).model_dump(mode="json")
    )
    assert response.status_code == 200, response.text
    async with tenant_transaction(sandbox[0].factory, actor) as context:
        assert (
            await context.session.execute(text("SHOW idle_in_transaction_session_timeout"))
        ).scalar_one() == "5s"


@pytest.mark.parametrize("change", ["tenant_member", "workspace", "owner_membership"])
async def test_source_generations_cannot_revive_a_browser_token(
    ledger, sandbox, migration_engine, change
):
    value, result = await launch(ledger, sandbox)
    service, port, _ = sandbox
    with migration_engine.begin() as db:
        params = {"tenant": ledger[3].tenant_id, "actor": ledger[1].id, "workspace": ledger[3].id}
        if change == "tenant_member":
            db.execute(
                text(
                    "UPDATE app.tenant_memberships SET version=version+1 WHERE tenant_id=:tenant AND user_id=:actor"
                ),
                params,
            )
        elif change == "workspace":
            db.execute(
                text(
                    "UPDATE app.workspaces SET version=version+1 WHERE tenant_id=:tenant AND id=:workspace"
                ),
                params,
            )
        else:
            db.execute(
                text(
                    "UPDATE app.memberships SET id=gen_random_uuid() WHERE tenant_id=:tenant AND workspace_id=:workspace AND user_id=:actor"
                ),
                params,
            )
    with pytest.raises(ConnectorFailure):
        await service.status(ledger[1], ledger[3].tenant_id, result.id, value.nonce, GENERATION)
    await service.tick()
    assert port.revocations == 1
