"""P2-51 release negatives and delivery contract. No issuer startup or external adapter."""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fincopilot_api.identity_capture import CaptureConfig
from fincopilot_api.identity_enrollment import (
    DeliveryRequest,
    DeliveryResult,
    DeliveryUnavailable,
    select_delivery_port,
    validate_delivery_result,
)
from fincopilot_api.settings import Settings
from pydantic import SecretStr, ValidationError


def review(settings):
    origin = "https://fincopilot.rootnode.cv"
    return Settings(
        **{
            **settings.model_dump(),
            "app_env": "review",
            "app_origin": origin,
            "cors_origins": (origin,),
            "oidc_issuer": origin + "/identity/realms/fincopilot-review",
            "database_url": settings.database_url.get_secret_value().replace(
                "/fincopilot_demo", "/fincopilot_review"
            ),
        }
    )


def test_release_has_no_supported_test_issuer_or_inbox(settings):
    # Hold every other setting valid, including the issuer and generated keys.
    for valid in (settings, review(settings)):
        with pytest.raises(ValidationError) as error:
            Settings(**{**valid.model_dump(), "app_env": "production"})
        assert [e["loc"] for e in error.value.errors()] == [("app_env",)]

    valid_capture = CaptureConfig(
        app_env="development",
        data_mode="synthetic",
        mode="capture",
        run_id=uuid4(),
        instance_nonce=uuid4().hex,
        fixture_authorized=True,
    )
    for environment in ("review", "production"):
        with pytest.raises(ValidationError) as error:
            CaptureConfig(**{**valid_capture.model_dump(), "app_env": environment})
        assert [e["loc"] for e in error.value.errors()] == [("app_env",)]


@pytest.mark.parametrize(
    "override",
    [
        {"oidc_issuer": "http://localhost:18080/realms/fincopilot-dev"},
        {"sandbox_credential_revocation": True},
        {"sandbox_credential_revocation": True, "sandbox_phone": True},
        {"sandbox_credential_revocation": True, "sandbox_social": True},
        {"oidc_client_secret": ""},
        {"session_encryption_key": ""},
    ],
)
def test_review_refuses_test_issuer_modules_or_missing_keys(settings, override):
    valid = review(settings)
    with pytest.raises(ValidationError):
        Settings(**{**valid.model_dump(), **override})


@pytest.mark.parametrize("mode", ["capture", "real"])
@pytest.mark.parametrize("outcome", ["unknown", "unavailable", "rate_limited", "rejected"])
async def test_delivery_failure_preserves_mode_attempt_and_outcome(mode, outcome):
    # Protocol doubles only. Sending a real message is outside Phase 2.
    now = datetime(2026, 12, 17, tzinfo=timezone.utc)
    attempt = DeliveryRequest(
        request_id=uuid4(),
        tenant_id=uuid4(),
        run_id=uuid4(),
        attempt_id=uuid4(),
        recipient_ref=uuid4(),
        purpose="email_verification",
        mode=mode,
        idempotency_key=uuid4(),
        issued_at=now,
        expires_at=now + timedelta(minutes=5),
    )
    ports = {"capture": AsyncMock(), "real": AsyncMock()}
    other = "real" if mode == "capture" else "capture"
    selected = select_delivery_port(mode, **ports)
    selected.send.return_value = DeliveryResult(
        request_id=attempt.request_id, mode=mode, outcome=outcome
    )
    response = await selected.send(
        attempt, recipient=SecretStr("synthetic@example.invalid"), content=SecretStr("fixture")
    )
    validate_delivery_result(attempt, response)
    assert response.outcome == outcome
    ports[mode].send.assert_awaited_once()
    ports[other].send.assert_not_called()
    with pytest.raises(DeliveryUnavailable):
        validate_delivery_result(attempt, response.model_copy(update={"mode": other}))
    with pytest.raises(DeliveryUnavailable):
        select_delivery_port(mode, **{**ports, mode: None})
