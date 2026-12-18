"""Encrypted cleanup capability boundaries; no external calls."""

import json
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fincopilot_api.connectors import ConnectorFailure
from fincopilot_api.providers.profile_client import UpstreamSession
from fincopilot_api.providers.quiltt import QuilttConfig
from fincopilot_api.sandbox_connector import SandboxConfig, SessionVault, load_connector_config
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


@pytest.mark.skipif(not hasattr(os, "O_NOFOLLOW"), reason="Native Linux secret-file boundary")
def test_native_secret_descriptor_permissions_symlinks_and_redacted_errors(tmp_path):
    cfg = config()
    body = cfg.model_dump(mode="json")
    body["vault_key"] = cfg.vault_key.get_secret_value()
    body["cleanup_key"] = cfg.cleanup_key.get_secret_value()
    body["provider"]["api_key"] = cfg.provider.api_key.get_secret_value()
    path = tmp_path / "synthetic-connector.private.json"
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as file:
        json.dump(body, file)
    assert load_connector_config(path) == cfg
    path.chmod(0o644)
    with pytest.raises(ConnectorFailure):
        load_connector_config(path)
    path.chmod(0o600)
    alias = tmp_path / "alias.private.json"
    alias.symlink_to(path)
    with pytest.raises(ConnectorFailure):
        load_connector_config(alias)
    path.write_text('{"vault_key":"private-validation-canary"}', encoding="utf-8")
    with pytest.raises(ValueError) as error:
        load_connector_config(path)
    assert "private-validation-canary" not in str(error.value)


@pytest.mark.parametrize("origin", ["MX", "FINICITY"])
def test_reviewed_route_bound_to_exact_private_connector_before_launch(origin):
    from fincopilot_api.providers.quiltt import SCHEMA_SHA256
    from fincopilot_api.sandbox_connector import SandboxConnector
    from pydantic import ValidationError

    data = config().model_dump()
    data["provider"].update(
        expected_connectivity_origin=origin,
        reviewed_sandbox={
            **{
                name: data[name]
                for name in ("tenant_id", "configuration_id", "connector_id", "environment_id")
            },
            "reference": "fixture",
            "origin": origin,
            "schema_sha256": SCHEMA_SHA256,
            "dashboard_rechecked": True,
            "rights_confirmed": True,
            "no_charge_confirmed": True,
            "mx_enrichment": False,
        },
    )
    approved = SandboxConfig.model_validate(data)
    for key, replacement in (
        ("connector_id", "differentfixture"),
        ("environment_id", "env_Other"),
        ("configuration_id", uuid4()),
        ("tenant_id", uuid4()),
    ):
        with pytest.raises(ValidationError):
            SandboxConfig.model_validate({**data, key: replacement})
        with pytest.raises(ValueError, match="Sandbox capability scope mismatch"):
            SandboxConnector(None, approved.model_copy(update={key: replacement}))
