import asyncio
import time
from uuid import UUID

from fastapi import Query
from fastapi.testclient import TestClient
from fincopilot_api.app import create_app, openapi_document
from fincopilot_api.privacy_storage import PrivacyUnavailable


def test_liveness_without_database_and_explicit_unavailable_routes(settings):
    with TestClient(create_app(settings)) as client:
        assert client.get("/health").json() == {"status": "healthy"}
        assert client.get("/api/v1/meta").json() == {
            "api_version": "v1",
            "capabilities": ["foundation"],
        }
        for path in ("/api/v1/users/me", "/api/v1/workspaces"):
            response = client.get(path)
            assert response.status_code == 401
            assert response.headers["www-authenticate"] == "Bearer"
        assert client.get("/api/v1/accounts").status_code == 401


def test_privacy_transaction_failure_is_unavailable_without_private_diagnostics(
    settings,
):
    app = create_app(settings)

    @app.get("/api/v1/_test/authority-gap")
    async def unavailable():
        raise PrivacyUnavailable()

    with TestClient(app) as client:
        result = client.get("/api/v1/_test/authority-gap")
        assert result.status_code == 503 and result.json()["error"]["code"] == "not_ready"
        assert result.headers["cache-control"] == "no-store"
        assert "Privacy storage" not in result.text


def test_errors_request_ids_and_no_sensitive_validation_values(settings, caplog):
    app = create_app(settings)
    secret = "private-body-header-query-and-exception-value"

    @app.get("/_test/fail")
    async def fail():
        raise RuntimeError(secret)

    @app.get("/_test/query")
    async def query(limit: int = Query(10)):
        return limit

    with TestClient(app) as client:
        response = client.get(
            "/_test/fail?token=" + secret,
            headers={"X-Request-ID": secret, "Origin": "http://localhost:13000"},
        )
        assert response.status_code == 500
        assert response.headers["access-control-allow-origin"] == "http://localhost:13000"
        assert response.json()["error"]["request_id"] == response.headers["x-request-id"]
        assert UUID(response.headers["x-request-id"]).version == 4
        assert secret not in response.text + caplog.text
        invalid = client.get("/_test/query?limit=" + secret)
        assert invalid.status_code == 422
        assert secret not in invalid.text + caplog.text
        assert invalid.headers["x-request-id"] != response.headers["x-request-id"]
        assert client.post("/health").json()["error"]["code"] == "method_not_allowed"


def test_cors_has_explicit_origin_and_no_wildcard_credentials(settings):
    with TestClient(create_app(settings)) as client:
        headers = {
            "Origin": "http://localhost:13000",
            "Access-Control-Request-Method": "GET",
        }
        allowed = client.options("/health", headers=headers)
        assert allowed.status_code == 200
        assert allowed.headers["access-control-allow-origin"] == "http://localhost:13000"
        assert "access-control-allow-credentials" not in allowed.headers
        denied = client.options(
            "/health",
            headers={**headers, "Origin": "https://untrusted.example.invalid"},
        )
        assert denied.status_code == 400
        assert "access-control-allow-origin" not in denied.headers


def test_readiness_checks_are_bounded_and_liveness_stays_independent(settings, monkeypatch):
    settings.readiness_timeout = 0.5

    async def slow_database(*args):
        await asyncio.sleep(30)
        return True

    monkeypatch.setattr("fincopilot_api.routes.database_ready", slow_database)
    with TestClient(create_app(settings)) as client:

        async def cache_ok():
            return True

        monkeypatch.setattr(client.app.state.cache, "ping", cache_ok)
        monkeypatch.setattr(client.app.state.oidc, "available", cache_ok)
        start = time.monotonic()
        response = client.get("/ready")
        assert time.monotonic() - start < 2
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "not_ready"
        assert "postgres" not in response.text
        assert client.get("/health").status_code == 200


def test_openapi_is_offline_stable_and_does_not_invent_financial_data():
    document = openapi_document()
    assert document == openapi_document()
    assert set(document["paths"]) == {
        "/api/auth/entry",
        "/api/v1/public/tenants/{slug}",
        "/api/v1/platform-management/tenants/{tenant_id}/brand-publications/current",
        "/api/v1/platform-management/tenants/{tenant_id}/brand-publications",
        "/api/v1/customer-enrollment/documents",
        "/api/v1/customer-enrollment/status",
        "/api/v1/customer-enrollment/join",
        "/api/v1/tenants/{tenant_id}/customer-enrollment/requests",
        "/api/v1/tenants/{tenant_id}/customer-enrollment/requests/{user_id}",
        "/api/v1/tenants/{tenant_id}/customer-enrollment/invitations",
        "/api/v1/tenants/{tenant_id}/customer-enrollment/invitations/{invitation_id}/revoke",
        "/api/v1/operations/tenants/{tenant_id}/statistics",
        "/api/v1/operations/incidents",
        "/api/v1/operations/status",
        "/api/v1/operations/tenant",
        "/api/v1/dashboard-presets",
        "/api/v1/organization-invitations",
        "/api/v1/organization-invitations/inbox",
        "/api/v1/organization-invitations/accept",
        "/api/v1/organization-settings",
        "/api/v1/organization-activity",
        "/api/v1/dashboard-presets/navigation",
        "/api/v1/platform-management/tenants/{tenant_id}/configuration",
        "/api/v1/platform-management/context",
        "/api/v1/platform-management/tenants",
        "/api/v1/platform-management/tenants/{tenant_id}",
        "/api/v1/platform-management/tenants/{tenant_id}/lifecycle",
        "/api/v1/platform-management/tenants/{tenant_id}/bootstrap",
        "/api/v1/platform-management/tenants/{tenant_id}/bootstrap/revoke",
        "/api/v1/platform-management/bootstrap",
        "/api/v1/platform-management/bootstrap/{invitation_id}/accept",
        "/api/v1/platform-management/preferences",
        "/api/v1/tenants/{tenant_id}/members",
        "/api/v1/tenants/{tenant_id}/members/audit",
        "/api/v1/tenants/{tenant_id}/members/{user_id}",
        "/api/v1/staff-analysis/authority",
        "/api/v1/staff-analysis/document",
        "/api/v1/staff-analysis/agreement",
        "/api/v1/staff-analysis/source-rights",
        "/api/v1/staff-analysis/delegations",
        "/api/v1/staff-analysis/accounts/query",
        "/api/v1/staff-analysis/transactions/query",
        "/api/v1/staff-analysis/audit",
        "/api/v1/analytics/owner/plans/history",
        "/api/v1/analytics/owner/recurring/history",
        "/api/v1/analytics/owner/insights/history",
        "/api/v1/analytics/owner/plans/prepare",
        "/api/v1/analytics/owner/plans/read",
        "/api/v1/analytics/owner/plans/list",
        "/api/v1/analytics/owner/plans/write",
        "/api/v1/analytics/owner/occurrences/read",
        "/api/v1/analytics/owner/occurrences/write",
        "/api/v1/analytics/owner/occurrences/settle",
        "/api/v1/analytics/owner/plans/calendar",
        "/api/v1/analytics/owner/liquidity",
        "/api/v1/analytics/owner/recurring/page",
        "/api/v1/analytics/owner/recurring/read",
        "/api/v1/analytics/owner/recurring/review",
        "/api/v1/analytics/owner/recurring/refresh",
        "/api/v1/analytics/owner/insights/page",
        "/api/v1/analytics/owner/insights/read",
        "/api/v1/analytics/owner/insights/dismiss",
        "/api/v1/analytics/owner/insights/feedback",
        "/api/v1/analytics/owner/insights/refresh",
        "/api/v1/analytics/owner/spending",
        "/api/v1/analytics/owner/cashflow",
        "/api/v1/analytics/owner/balances",
        "/api/v1/analytics/owner/trends",
        "/api/v1/analytics/owner/readiness",
        "/api/v1/analytics/owner/evidence/page",
        "/api/v1/analytics/owner/evidence/metric",
        "/api/v1/analytics/owner/relationships/page",
        "/api/v1/analytics/owner/relationships/read",
        "/api/v1/analytics/owner/relationships/prepare",
        "/api/v1/analytics/owner/relationships/propose",
        "/api/v1/analytics/owner/relationships/review",
        "/api/v1/analytics/owner/evidence/resolve",
        "/api/v1/analytics/recipient/summary",
        "/api/v1/analytics/recipient/evidence/page",
        "/api/v1/analytics/recipient/evidence/resolve",
        "/webhooks/v1/quiltt/{endpoint_id}",
        "/health",
        "/ready",
        "/api/v1/meta",
        "/api/v1/business-projections",
        "/api/v1/business-projections/{projection_id}",
        "/api/v1/financial/categories",
        "/api/v1/financial/transactions",
        "/api/v1/financial/transactions/{identity}",
        "/api/v1/financial/transactions/{identity}/history",
        "/api/v1/financial/transactions/{identity}/category",
        "/api/v1/financial/transactions/{identity}/purpose",
        "/api/v1/financial/data-quality",
        "/api/v1/users/me",
        "/api/v1/users/me/presentation",
        "/api/v1/workspaces",
        "/api/v1/workspaces/scope",
        "/api/v1/workspaces/{workspace_id}",
        "/api/auth/login",
        "/api/auth/callback",
        "/api/auth/session",
        "/api/auth/logout",
        "/api/v1/workspaces/pair",
        "/api/v1/accounts",
        "/api/v1/manual/accounts",
        "/api/v1/manual/csv/preview",
        "/api/v1/manual/csv/confirm",
        "/api/v1/accounts/{account_id}",
        "/api/v1/accounts/{account_id}/balances",
        "/api/v1/connections",
        "/api/v1/connections/{connection_id}",
        "/api/v1/connections/{connection_id}/check",
        "/api/v1/connections/{connection_id}/disconnect",
        "/api/v1/connections/{connection_id}/refresh",
        "/api/v1/connections/{connection_id}/repair",
        "/api/v1/connections/{connection_id}/repair/{attempt_id}/complete",
        "/api/v1/connections/{connection_id}/repair/{attempt_id}/cancel",
        "/api/v1/accounts/{account_id}/designation",
        "/api/v1/account-discovery/{attempt_id}",
        "/api/v1/transactions",
        "/api/v1/transactions/{transaction_id}",
        "/api/v1/transactions/{transaction_id}/allocations",
        "/api/v1/transactions/{transaction_id}/classification",
        "/api/v1/tenants",
        "/api/v1/tenants/{tenant_id}/settings",
        "/api/auth/tenant",
        "/api/v1/demo/profiles",
        "/api/v1/demo/current",
        "/api/v1/demo/activate",
        "/api/v1/demo/reset",
        "/api/v1/summary/cash",
        "/api/v1/consents",
        "/api/v1/consents/{consent_id}/revoke",
        "/api/v1/privacy/authorize",
        "/api/v1/privacy/action",
        "/api/v1/privacy/jobs",
        "/api/v1/privacy/jobs/{job_id}",
        "/api/v1/privacy/jobs/{job_id}/download",
        "/api/v1/privacy/jobs/{job_id}/dispatch",
        "/api/v1/connectors",
        "/api/v1/connectors/{attempt_id}/complete",
        "/api/v1/connectors/{attempt_id}/status",
        "/api/v1/connectors/{attempt_id}/cancel",
        "/api/v1/connectors/quiltt",
        "/api/v1/connectors/quiltt/{attempt_id}/complete",
        "/api/v1/connectors/quiltt/{attempt_id}/status",
        "/api/v1/connectors/quiltt/{attempt_id}/cancel",
        "/api/v1/portal/projects",
        "/api/v1/portal/projects/{project}/progress",
        "/api/v1/portal/projects/{project}/notes",
        "/api/v1/portal/projects/{project}/notes/{note}",
        "/api/v1/portal/projects/{project}/notes/{note}/history",
        "/api/v1/portal/projects/{project}/notes/{note}/attachments",
        "/api/v1/portal/projects/{project}/attachments/{attachment}",
        "/api/v1/portal/projects/{project}/feedback-export",
        "/api/v1/portal/projects/{project}/members",
    }
    assert "200" in document["paths"]["/api/v1/workspaces"]["get"]["responses"]
