"""Closed public projection, publication authority and server-only auth descriptors."""

from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fincopilot_api import public_brand as brand
from fincopilot_api import public_brand_routes as routes
from fincopilot_api.identity_enrollment import ManagementProof
from fincopilot_api.platform_management import ManagementDenied, VerifiedManagementTransaction
from fincopilot_api.platform_management import _Lifetime as ManagementLifetime
from pydantic import ValidationError
from sqlalchemy.exc import DBAPIError


def payload(**changes):
    return {
        "display_name": "Synthetic Harbor",
        "logo_asset": "orbit",
        "accent_color": "#245cbd",
        "canvas_color": "#f6f8fb",
        "text_color": "#16283f",
        "terms_path": "/terms",
        "privacy_path": "/privacy",
        "support_path": "/support",
        "enrollment_mode": "invite_only",
        "allowed_methods": ["username_password", "email_password"],
        **changes,
    }


def public(**changes):
    source = payload()
    source.pop("allowed_methods")
    return {
        **source,
        "slug": "harbor",
        "revision": 1,
        "policy_revision": 1,
        "methods": [
            {"method": "username_password", "level": "L1", "state": "verified"},
            {"method": "email_password", "level": "L1", "state": "compatibility_unverified"},
        ],
        **changes,
    }


def binding(**changes):
    return {
        "slug": "harbor",
        "tenant_id": uuid4(),
        "tenant_version": 1,
        "publication_revision": 1,
        "policy_revision": 1,
        "enrollment_mode": "invite_only",
        "method": "username_password",
        "purpose": "login",
        **changes,
    }


@pytest.mark.parametrize(
    "changes",
    [
        {"display_name": "<script>"},
        {"display_name": "Hidden\u202ename"},
        {"display_name": "\x00"},
        {"logo_asset": "https://foreign.invalid/pixel.svg"},
        {"logo_asset": None},
        {"logo_revision": True},
        {"logo_revision": 1.0},
        {"logo_revision": "1"},
        {"logo_revision": 0},
        {"logo_revision": 2},
        {"accent_color": "var(--foreign)"},
        {"canvas_color": "red"},
        {"text_color": "#f6f8fb"},
        {"accent_color": "#f6f8fb"},
        {"terms_path": "//foreign.invalid"},
        {"privacy_path": "javascript:alert(1)"},
        {"support_path": "/settings/privacy"},
        {"allowed_methods": []},
        {"allowed_methods": ["username_password", "username_password"]},
        {"allowed_methods": ["magic_provider"]},
        {"enrollment_mode": "admin_open"},
        {"provider_active": True},
        {"global_mode": "MODERN"},
        {"issuer": "https://foreign.invalid"},
    ],
)
def test_publication_rejects_hostile_tokens_assets_and_activation_fields(changes):
    with pytest.raises(ValidationError):
        brand.PublicBrandPayload.model_validate(payload(**changes))


def test_publication_supports_two_readable_brands_without_mode_override():
    first = brand.PublicBrandPayload.model_validate(payload())
    second = brand.PublicBrandPayload.model_validate(
        payload(display_name="Synthetic Orchard", accent_color="#14532d")
    )
    assert first.display_name != second.display_name
    assert first.logo_revision == second.logo_revision == 1
    assert brand.contrast("#000000", "#ffffff") == 21
    assert brand.contrast(first.accent_color, first.canvas_color) >= 4.5


@pytest.mark.parametrize(
    "field", ["tenant_id", "actor_id", "members", "draft", "settings", "api_key"]
)
async def test_public_reader_rejects_private_projection_fields(field):
    session = SimpleNamespace(scalar=AsyncMock(return_value=public(**{field: "private"})))
    with pytest.raises(brand.BrandUnavailable):
        await brand.public_read(session, "harbor")


def test_public_method_configuration_does_not_certify_unreleased_methods():
    assert (
        brand.PublicBrandView.model_validate(public()).methods[1].state
        == "compatibility_unverified"
    )
    for method in ("email_password", "phone", "google", "apple", "facebook"):
        with pytest.raises(ValidationError):
            brand.PublicBrandView.model_validate(
                public(methods=[{"method": method, "level": "L1", "state": "verified"}])
            )


def test_closed_policy_retains_branded_login_and_denies_registration():
    login = brand.AuthBrandBinding.model_validate(binding(enrollment_mode="closed"))
    assert login.purpose == "login"
    with pytest.raises(ValidationError):
        brand.AuthBrandBinding.model_validate(binding(enrollment_mode="closed", purpose="register"))


@pytest.mark.parametrize(
    "changes",
    [
        {"method": "email_password"},
        {"method": "phone"},
        {"policy_revision": 2},
        {"purpose": "join"},
        {"issuer": "foreign"},
    ],
)
def test_private_binding_is_not_arbitrary_method_or_issuer_authority(changes):
    with pytest.raises(ValidationError):
        brand.AuthBrandBinding.model_validate(binding(**changes))


async def test_private_binding_revalidation_compares_every_current_root():
    expected = brand.AuthBrandBinding.model_validate(binding())
    session = SimpleNamespace(
        in_transaction=lambda: True, scalar=AsyncMock(return_value=expected.model_dump())
    )
    await brand.revalidate_auth_binding(session, expected)
    for changes in (
        {"tenant_version": 2},
        {"publication_revision": 2, "policy_revision": 2},
        {"tenant_id": uuid4()},
        {"enrollment_mode": "approval_required"},
    ):
        session.scalar.return_value = {**expected.model_dump(), **changes}
        with pytest.raises(brand.BrandChanged):
            await brand.revalidate_auth_binding(session, expected)
    session.in_transaction = lambda: False
    with pytest.raises(brand.BrandUnavailable):
        await brand.resolve_auth_binding(session, "harbor", "username_password", "login")


async def test_invalid_copied_publication_is_revalidated_before_sql():
    tenant = uuid4()
    proof = ManagementProof(
        grant_id=uuid4(),
        capability="configuration_publish",
        scope_kind="tenant",
        tenant_id=tenant,
        revision=1,
    )
    session = SimpleNamespace(scalar=AsyncMock())
    context = VerifiedManagementTransaction(session, proof, ManagementLifetime())
    session.in_transaction = lambda: True
    value = brand.BrandPublish(
        expected_revision=0, request_id=uuid4(), published=True, payload=payload()
    )
    corrupted = value.model_copy(
        update={"payload": value.payload.model_copy(update={"logo_asset": "foreign"})}
    )
    with pytest.raises(ValidationError):
        await brand.publish(context, tenant, corrupted)
    session.scalar.assert_not_awaited()
    for scope in (
        proof.model_copy(update={"capability": "registry_read"}),
        proof.model_copy(update={"scope_kind": "platform", "tenant_id": None}),
        proof.model_copy(update={"tenant_id": uuid4()}),
    ):
        with pytest.raises(ManagementDenied):
            await brand.publish(
                VerifiedManagementTransaction(session, scope, ManagementLifetime()), tenant, value
            )
    session.scalar.assert_not_awaited()


@pytest.mark.parametrize(
    "state,kind",
    [
        ("42501", brand.BrandUnavailable),
        ("23514", brand.BrandUnavailable),
        ("40001", brand.BrandChanged),
    ],
)
async def test_private_auth_errors_are_closed(state, kind):
    error = DBAPIError("private SQL", {"token": "private-value"}, SimpleNamespace(sqlstate=state))
    session = SimpleNamespace(in_transaction=lambda: True, scalar=AsyncMock(side_effect=error))
    with pytest.raises(kind) as caught:
        await brand.resolve_auth_binding(session, "harbor", "username_password", "login")
    assert "private" not in str(caught.value).lower()


def test_anonymous_public_route_requires_canonical_host_and_has_no_query_redirects(monkeypatch):
    app = FastAPI()
    app.state.settings = SimpleNamespace(app_env="development")
    app.state.sessions = object()
    app.include_router(routes.router)
    calls = []

    @asynccontextmanager
    async def transaction():
        yield

    @asynccontextmanager
    async def scope(factory):
        calls.append(factory)
        yield SimpleNamespace(begin=transaction)

    monkeypatch.setattr(routes, "session_scope", scope)
    reader = AsyncMock(return_value=brand.PublicBrandView.model_validate(public()))
    monkeypatch.setattr(brand, "public_read", reader)
    with TestClient(app, base_url="http://localhost:13000") as client:
        assert (
            client.get(
                "/api/v1/public/tenants/harbor", headers={"host": "foreign.invalid"}
            ).status_code
            == 400
        )
        assert client.get("/api/v1/public/tenants/harbor?issuer=foreign").status_code == 400
        assert calls == []
        result = client.get("/api/v1/public/tenants/harbor")
    assert result.status_code == 200
    assert result.json() == brand.PublicBrandView.model_validate(public()).model_dump(mode="json")
    assert "tenant_id" not in result.json()
