"""Encrypted cleanup capability boundaries; no external calls."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fincopilot_api.connectors import ConnectorFailure
from fincopilot_api.providers.profile_client import UpstreamSession
from fincopilot_api.providers.quiltt import QuilttConfig
from fincopilot_api.sandbox_connector import SandboxConfig, SessionVault
from pydantic import SecretStr


def config(**changes):
    return SandboxConfig(
        tenant_id=uuid4(),
        configuration_id=uuid4(),
        connector_id="syntheticfixture",
        environment_id="env_Synthetic",
        provider=QuilttConfig(reference="fixture", api_key=SecretStr("synthetic-api-canary")),
        vault_key=SecretStr("e" * 64),
        cleanup_key=SecretStr("f" * 64),
        **changes,
    )


def upstream():
    expires = (datetime.now(timezone.utc) + timedelta(hours=1)).replace(microsecond=0)
    return UpstreamSession(
        token=SecretStr("synthetic-bearer-canary"),
        userId="p_Synthetic",
        userUuid=uuid4(),
        environmentId="env_Synthetic",
        expiration=int(expires.timestamp()),
        expiresAt=expires,
    )


def test_vault_is_randomized_and_bound_to_attempt_configuration_tenant_environment():
    identity = uuid4()
    cfg = config()
    vault = SessionVault(cfg)
    session = upstream()
    first = vault.seal(identity, session)
    second = vault.seal(identity, session)
    assert first != second and session.token.get_secret_value() not in first
    assert vault.open(identity, first) == session
    for wrong_vault, wrong_id, blob in (
        (vault, uuid4(), first),
        (SessionVault(config()), identity, first),
        (vault, identity, first[:-4] + "AAAA"),
    ):
        with pytest.raises(ConnectorFailure) as error:
            wrong_vault.open(wrong_id, blob)
        assert session.token.get_secret_value() not in str(error.value)
    assert cfg.vault_key.get_secret_value() not in repr(cfg)
