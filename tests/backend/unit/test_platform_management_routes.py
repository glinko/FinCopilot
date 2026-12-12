"""Minimal management read HTTP shape and transaction-lifetime invariants."""

from contextlib import asynccontextmanager
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from fincopilot_api import management_routes as routes
from fincopilot_api import platform_management as authority
from fincopilot_api.app import create_app
from fincopilot_api.identity import Principal
from fincopilot_api.identity_enrollment import ManagementProof, ManagementScope
from fincopilot_api.sessions import require_principal
from fincopilot_api.tenancy import VerifiedTenantTransaction

BASE = "/api/v1/platform-management/context"


@pytest.fixture
def management_http(settings, monkeypatch):
    principal = Principal(id=uuid4(), email=None)
    proof = ManagementProof(
        grant_id=uuid4(),
        capability="registry_read",
        scope_kind="platform",
        tenant_id=None,
        revision=4,
    )
    calls, database, context = [], object(), object()

    @asynccontextmanager
    async def locked(request, actor):
        assert actor == principal
        calls.append("browser")
        yield SimpleNamespace(data={"generation": "a" * 64}, database=database)

    @asynccontextmanager
    async def verified(session, actor, scope):
        assert session is database and actor == principal
        assert scope == ManagementScope(capability="registry_read", scope_kind="platform")
        calls.append("management")
        yield context

    def read(current):
        assert current is context
        calls.append("read")
        return proof

    monkeypatch.setattr(routes, "locked_session", locked)
    monkeypatch.setattr(authority, "management_context", verified)
    monkeypatch.setattr(authority, "read_context", read)
    app = create_app(settings)
    app.dependency_overrides[require_principal] = lambda: principal
    with TestClient(app) as client:
        yield SimpleNamespace(
            client=client,
            calls=calls,
            proof=proof,
            headers={"X-Session-Generation": "a" * 64},
            query={"capability": "registry_read", "scope_kind": "platform"},
        )


def test_management_http_reads_own_proof_without_selected_financial_tenant(management_http):
    fixture = management_http
    response = fixture.client.get(BASE, headers=fixture.headers, params=fixture.query)
    assert response.status_code == 200, response.text
    assert response.json() == fixture.proof.model_dump(mode="json")
    assert response.headers["cache-control"] == "no-store"
    assert fixture.calls == ["browser", "management", "read"]


@pytest.mark.parametrize(
    "changed",
    [
        {"capability": "financial_read"},
        {"scope_kind": "tenant"},
        {"tenant_id": str(uuid4())},
        {"user_id": str(uuid4())},
        {"role": "platform_admin"},
        {"revision": "4"},
    ],
)
def test_management_query_cannot_substitute_authority_target_or_proof(management_http, changed):
    fixture = management_http
    response = fixture.client.get(
        BASE, headers=fixture.headers, params={**fixture.query, **changed}
    )
    assert response.status_code == 422 and fixture.calls == []


@pytest.mark.parametrize(
    ("headers", "status"), [({}, 404), ({"X-Session-Generation": "b" * 64}, 409)]
)
def test_management_http_requires_current_browser_generation(management_http, headers, status):
    fixture = management_http
    response = fixture.client.get(BASE, headers=headers, params=fixture.query)
    assert response.status_code == status and fixture.calls == ["browser"]


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (authority.ManagementDenied("private-operator-coordinate"), 404),
        (authority.ManagementConflict("private-operator-coordinate"), 409),
    ],
)
def test_management_http_error_cannot_disclose_private_authority(
    management_http, monkeypatch, error, status
):
    @asynccontextmanager
    async def denied(*args):
        raise error
        yield

    monkeypatch.setattr(authority, "management_context", denied)
    fixture = management_http
    response = fixture.client.get(BASE, headers=fixture.headers, params=fixture.query)
    assert response.status_code == status and "private-operator" not in response.text


class Session:
    """Unit-only transaction transport; real function authorization uses PG tests."""

    def __init__(self, rows, *, active=True):
        self.rows, self.active = list(rows), active
        self.calls = []

    def in_transaction(self):
        return self.active

    async def execute(self, query, values):
        self.calls.append((str(query), values))

    async def scalar(self, query, values):
        self.calls.append((str(query), values))
        return self.rows.pop(0)


async def test_management_lifetime_rechecks_exact_proof_and_expires_after_transaction():
    scope = ManagementScope(capability="registry_read", scope_kind="platform")
    principal = Principal(id=uuid4(), email=None)
    proof = ManagementProof(**scope.model_dump(), grant_id=uuid4(), revision=1)
    session = Session([proof.model_dump(mode="json"), proof.model_dump(mode="json")])
    async with authority.management_context(session, principal, scope) as current:
        assert authority.read_context(current) == proof
        assert not isinstance(current, VerifiedTenantTransaction) and not hasattr(current, "scope")
        with pytest.raises(authority.ManagementDenied):
            current.require_scope(proof.model_copy(update={"revision": 2}))
    with pytest.raises(authority.ManagementDenied):
        authority.read_context(current)
    assert len(session.calls) == 3 and session.rows == []


async def test_management_context_requires_owned_transaction_before_database_work():
    session = Session([], active=False)
    with pytest.raises(authority.ManagementDenied):
        async with authority.management_context(
            session,
            Principal(id=uuid4(), email=None),
            ManagementScope(capability="registry_read", scope_kind="platform"),
        ):
            pytest.fail("Management context escaped its transaction")
    assert session.calls == []


async def test_management_revalidation_rejects_changed_revision_before_successful_exit():
    scope = ManagementScope(capability="registry_read", scope_kind="platform")
    proof = ManagementProof(**scope.model_dump(), grant_id=uuid4(), revision=1)
    session = Session(
        [
            proof.model_dump(mode="json"),
            proof.model_copy(update={"revision": 2}).model_dump(mode="json"),
        ]
    )
    with pytest.raises(authority.ManagementConflict):
        async with authority.management_context(
            session, Principal(id=uuid4(), email=None), scope
        ) as current:
            assert authority.read_context(current) == proof
    with pytest.raises(authority.ManagementDenied):
        authority.read_context(current)


def test_management_http_surface_is_only_own_context_without_enrollment_or_writer():
    from fastapi import FastAPI

    app = FastAPI()
    app.include_router(routes.router)
    schema = app.openapi()
    assert set(schema["paths"]) == {BASE} and set(schema["paths"][BASE]) == {"get"}
    assert set(schema["components"]["schemas"]["ManagementProof"]["properties"]) == {
        "grant_id",
        "capability",
        "scope_kind",
        "tenant_id",
        "revision",
    }
