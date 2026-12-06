"""Real non-bypass PostgreSQL/BFF with an explicit synthetic Quiltt port."""

from uuid import UUID, uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import privacy
from fincopilot_api.connectors import ConnectorFailure
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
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

    async def connector_snapshot(self, session):
        self.calls += 1
        assert session.token.get_secret_value() == CANARY
        connection = "conn_Wrong" if self.wrong_connection else "conn_Synthetic"
        return ConnectorSnapshot.model_validate(
            {
                "connections": [{"id": "conn_Synthetic", "provider": "MOCK", "status": "SYNCING"}]
                if self.connected
                else [],
                "accounts": [
                    {
                        "id": "acct_Synthetic",
                        "kind": "DEPOSITORY",
                        "currencyCode": None,
                        "provider": "MOCK",
                        "connection": {"id": connection},
                    }
                ]
                if self.connected
                else [],
            }
        )


@pytest.fixture
async def sandbox(ledger, migration_engine):
    factory, _, _, workspace, *_ = ledger
    cfg = SandboxConfig(
        tenant_id=workspace.tenant_id,
        configuration_id=uuid4(),
        connector_id="syntheticfixture",
        environment_id="env_Synthetic",
        provider=QuilttConfig(
            reference="sandbox_fixture", api_key=SecretStr("synthetic-api-key-never-for-network")
        ),
        vault_key=SecretStr("e" * 64),
    )
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.provider_configurations(id,tenant_id,adapter,environment,configuration_ref,status) "
                "VALUES(:id,:tenant,'quiltt','sandbox','sandbox_fixture','active')"
            ),
            {"id": cfg.configuration_id, "tenant": cfg.tenant_id},
        )
    port = Port()
    reader = Reader(cfg.provider)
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


def intent(workspace):
    return SandboxStart(
        workspace_id=workspace.id,
        request_id=uuid4(),
        nonce=uuid4().hex * 2,
        confirmed=True,
        consent_version="sandbox-connect-v1",
    )


async def launch(ledger, sandbox, value=None):
    _, actor, _, workspace, *_ = ledger
    value = value or intent(workspace)
    return value, await sandbox[0].start(actor, workspace.tenant_id, value, GENERATION)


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


async def test_bff_opt_in_default_off_and_rotation_withdraws_capability(
    privacy_http, sandbox, migration_engine
):
    client, login, actor, _, workspace, _ = privacy_http
    headers = await login(actor)
    path = "/api/v1/connectors/quiltt"
    assert (await client.get(path, headers=headers)).json() == {"enabled": False}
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
