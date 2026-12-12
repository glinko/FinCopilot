from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fincopilot_api import privacy_admission
from fincopilot_api.errors import RequestContextMiddleware
from fincopilot_api.telemetry.metrics import Telemetry


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/accounts",
        "/api/v1/transactions/11111111-1111-4111-8111-111111111111",
        "/api/v1/summary/cash/",
        "/api/v1/balances",
        "/api/v1/financial/transactions",
        "/api/v1/demo/reset",
        "/api/v1/privacy/exports",
        "/api/v1/consents",
        "/api/v1/connectors",
        "/api/v1/business-projections",
        "/api/v1/unknown-future-financial-route",
        "/api/v1/platform-management/context/financial",
        "/api/v1/workspaces/11111111-1111-4111-8111-111111111111/financial",
        "/webhooks/v1/quiltt/reference",
    ],
)
def test_restore_quarantine_covers_every_financial_family_and_future_route(path):
    assert privacy_admission.financial_processing(path)


@pytest.mark.parametrize(
    "path",
    [
        "/health",
        "/ready",
        "/api/auth/session",
        "/api/auth/callback",
        "/api/v1/meta",
        "/api/v1/platform-management/context",
        "/api/v1/tenants",
        "/api/v1/tenants/11111111-1111-4111-8111-111111111111/settings",
        "/api/v1/workspaces/scope",
        "/api/v1/workspaces/11111111-1111-4111-8111-111111111111",
        "/api/v1/portal/projects",
    ],
)
def test_recovery_identity_and_separate_metadata_remain_available(path):
    assert not privacy_admission.financial_processing(path)


@pytest.mark.parametrize("failure", [False, True])
def test_gap_or_unavailable_authority_denies_before_handler_without_details(monkeypatch, failure):
    app = FastAPI()
    app.state.settings = SimpleNamespace(
        privacy_control_file=Path("/private/synthetic-control"), readiness_timeout=0.5
    )
    app.state.sessions = object()
    calls = []

    async def unavailable(*args):
        if failure:
            raise RuntimeError("private-journal-key-path-sentinel")
        return False

    monkeypatch.setattr(privacy_admission, "authority_ready", unavailable)

    @app.get("/api/v1/accounts")
    async def financial():
        calls.append("handler")
        return {"private": "bank-facts-sentinel"}

    @app.get("/api/v1/meta")
    async def metadata():
        return {"metadata": True}

    app.add_middleware(privacy_admission.PrivacyAdmissionMiddleware)
    app.add_middleware(RequestContextMiddleware, telemetry=Telemetry("api"))
    with TestClient(app) as client:
        result = client.get("/api/v1/accounts")
        assert result.status_code == 503 and result.json()["error"]["code"] == "not_ready"
        assert result.headers["cache-control"] == "no-store" and not calls
        assert "sentinel" not in result.text and "private" not in result.text
        assert result.json()["error"]["request_id"] == result.headers["x-request-id"]
        assert client.get("/api/v1/meta").status_code == 200


def test_disabled_feature_or_verified_authority_preserves_normal_handler(monkeypatch):
    app = FastAPI()
    app.state.settings = SimpleNamespace(privacy_control_file=None, readiness_timeout=0.5)
    app.state.sessions = object()
    calls = []

    async def verified(*args):
        calls.append("verify")
        return True

    monkeypatch.setattr(privacy_admission, "authority_ready", verified)

    @app.get("/api/v1/accounts")
    async def financial():
        return {"authorized_handler": True}

    app.add_middleware(privacy_admission.PrivacyAdmissionMiddleware)
    app.add_middleware(RequestContextMiddleware, telemetry=Telemetry("api"))
    with TestClient(app) as client:
        assert client.get("/api/v1/accounts").status_code == 200 and not calls
        app.state.settings.privacy_control_file = Path("/private/synthetic-control")
        assert client.get("/api/v1/accounts").status_code == 200 and calls == ["verify"]
