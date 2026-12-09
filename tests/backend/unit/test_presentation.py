from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fincopilot_api.identity import Principal
from fincopilot_api.presentation import PresentationChange, resolve_preference
from fincopilot_api.presentation_routes import router
from fincopilot_api.privacy_admission import financial_processing
from fincopilot_api.sessions import require_principal
from httpx2 import ASGITransport, AsyncClient
from pydantic import ValidationError

DAY = datetime(2026, 12, 9, tzinfo=timezone.utc)
USER = uuid4()


@pytest.mark.parametrize(
    "created,cutover,available,choice,default,effective,fallback",
    [
        (DAY, None, False, None, "CLASSIC", "CLASSIC", None),
        (DAY, DAY + timedelta(days=1), True, None, "CLASSIC", "CLASSIC", None),
        (DAY, DAY, True, None, "MODERN", "MODERN", None),
        (DAY, DAY - timedelta(days=1), True, "CLASSIC", "MODERN", "CLASSIC", None),
        (DAY, DAY + timedelta(days=1), True, "MODERN", "CLASSIC", "MODERN", None),
        (DAY, DAY, False, "MODERN", "MODERN", "CLASSIC", "modern_unavailable"),
        (DAY, DAY, False, None, "MODERN", "CLASSIC", "modern_unavailable"),
    ],
)
def test_cutover_and_explicit_choice(
    created, cutover, available, choice, default, effective, fallback
):
    state = resolve_preference(
        principal_id=USER,
        choice=choice,
        revision=7,
        updated_at=DAY,
        principal_created_at=created,
        modern_available=available,
        first_available_at=cutover,
        rollout_revision=2,
    )
    assert (state.default_mode, state.effective_mode, state.fallback_reason) == (
        default,
        effective,
        fallback,
    )
    assert state.choice == choice and state.revision == 7


@pytest.mark.parametrize("revision", [-1, True, "1", 1.5, 2147483646])
def test_strict_cas_revision(revision):
    with pytest.raises(ValidationError):
        PresentationChange(choice="CLASSIC", expected_revision=revision)


def test_no_tenant_override_or_arbitrary_principal_in_body():
    for extra in ({"tenant_id": str(uuid4())}, {"principal_id": str(uuid4())}):
        with pytest.raises(ValidationError):
            PresentationChange(choice="CLASSIC", expected_revision=0, **extra)
    with pytest.raises(ValidationError):
        PresentationChange(choice="PROFESSIONAL", expected_revision=0)
    assert not financial_processing("/api/v1/users/me/presentation")
    assert financial_processing("/api/v1/users/me/presentation/unknown")


async def test_http_rejects_account_switch_before_persistence(monkeypatch):
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[require_principal] = lambda: Principal(id=USER, email=None)

    async def forbidden(*args, **kwargs):
        pytest.fail("Mismatched principal must not reach persistence")

    monkeypatch.setattr("fincopilot_api.presentation_routes.preference", forbidden)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        result = await client.patch(
            "/api/v1/users/me/presentation",
            headers={"X-Preference-Principal": str(uuid4())},
            json={"choice": "CLASSIC", "expected_revision": 0},
        )
    assert result.status_code == 409


async def test_http_requires_authentication_and_csrf(settings):
    from fincopilot_api.app import create_app
    from fincopilot_api.sessions import Sessions

    app = create_app(settings)
    # The browser session is deliberately invalid; never override its actual guard.
    app.state.sessions_store = Sessions(settings, None)
    app.state.oidc = object()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        assert (await client.get("/api/v1/users/me/presentation")).status_code == 401
    session = Sessions(settings, None)
    from fastapi import HTTPException
    from starlette.requests import Request

    request = Request(
        {"type": "http", "headers": [(b"origin", b"https://foreign.invalid")]}
    )
    with pytest.raises(HTTPException) as error:
        session.check_csrf(request, {"csrf": "a" * 64})
    assert error.value.status_code == 403
