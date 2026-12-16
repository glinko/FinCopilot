from datetime import datetime, timezone
from typing import Annotated, Any, Literal
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from starlette.responses import RedirectResponse

from fincopilot_api.browser_tenants import (
    ActiveTenant,
    TenantSelection,
    authority,
    generation_matches,
    locked_session,
    revalidate,
)
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.database import session_scope
from fincopilot_api.identity import Principal, principal_for_identity
from fincopilot_api.oidc import CLIENT_ID, OIDC, AuthenticationFailure, ProviderUnavailable
from fincopilot_api.public_brand import (
    AuthBrandBinding,
    BrandChanged,
    BrandUnavailable,
    PublicBrandView,
    public_read,
    resolve_auth_binding,
    revalidate_auth_binding,
)
from fincopilot_api.sessions import (
    SAFE_RETURNS,
    SESSION_COOKIE,
    TRANSACTION_COOKIE,
    Sessions,
    opaque_value,
    require_principal,
)
from fincopilot_api.telemetry.events import emit_current
from fincopilot_api.tenancy import TenantAccessDenied, tenant_context

auth = APIRouter(
    prefix="/api/auth",
    tags=["identity"],
    responses={
        400: {"model": ErrorEnvelope},
        401: {"model": ErrorEnvelope},
        403: {"model": ErrorEnvelope},
        429: {"model": ErrorEnvelope},
        503: {"model": ErrorEnvelope},
    },
)


class BrowserSession(ApiModel):
    user: Principal
    csrf_token: str
    expires_at: datetime
    session_generation: str
    active_tenant: ActiveTenant | None


class LogoutResponse(ApiModel):
    logout_url: str


class BrowserEntry(ApiModel):
    brand: PublicBrandView
    tenant: ActiveTenant | None
    contact_verified: bool
    session_generation: str


def browser_navigation(request: Request) -> bool:
    return (
        request.headers.get("sec-fetch-mode") == "navigate"
        and request.headers.get("sec-fetch-dest") in {"document", "iframe"}
        and any(
            item.split(";", 1)[0].strip().lower() == "text/html"
            for item in request.headers.get("accept", "").split(",")
        )
    )


def set_cookie(
    response: RedirectResponse, request: Request, name: str, value: str, ttl: int
) -> None:
    response.set_cookie(
        name,
        value,
        max_age=ttl,
        httponly=True,
        secure=request.app.state.settings.secure_cookies,
        samesite="lax",
        path="/",
    )


@auth.get("/login", response_class=RedirectResponse, operation_id="oidc_login")
async def login(
    request: Request,
    mode: Annotated[Literal["login", "register"], Query()] = "login",
    return_to: Annotated[str, Query(max_length=100)] = "/today",
    tenant: Annotated[str | None, Query(pattern=r"^[a-z][a-z0-9-]{0,62}$")] = None,
) -> RedirectResponse:
    if return_to not in SAFE_RETURNS:
        raise HTTPException(400)
    store: Sessions = request.app.state.sessions_store
    oidc: OIDC = request.app.state.oidc
    try:
        binding = None
        if request.app.state.settings.sandbox_phone:
            # The private issuer has exactly one closed registration policy.
            # It cannot be used to satisfy a public brand's password policy.
            authority(request)
            if request.query_params.multi_items() != [("tenant", "fincopilot")]:
                raise HTTPException(404)
        elif tenant is not None:
            authority(request)
            # Caller supplies only a public slug. Authority, lifecycle and policy
            # are resolved server-side and remain private in encrypted state.
            async with session_scope(request.app.state.sessions) as database, database.begin():
                binding = await resolve_auth_binding(database, tenant, "username_password", mode)
        state, nonce, verifier, browser = await store.begin(
            return_to,
            request.client.host if request.client else "private-bff",
            **({"auth_brand": binding} if binding is not None else {}),
        )
        await oidc.available()
        location = await oidc.authorization_url(state, nonce, verifier, mode == "register")
        response = RedirectResponse(location, status_code=302)
        set_cookie(response, request, TRANSACTION_COOKIE, browser, 300)
        return response
    except HTTPException:
        raise
    except (BrandUnavailable, BrandChanged) as error:
        if tenant is not None and browser_navigation(request):
            return RedirectResponse(
                request.app.state.settings.app_origin + f"/t/{tenant}/error",
                status_code=303,
                headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
            )
        raise HTTPException(404 if isinstance(error, BrandUnavailable) else 409) from None
    except Exception:
        raise HTTPException(503) from None


@auth.get("/callback", response_class=RedirectResponse, operation_id="oidc_callback")
async def callback(
    request: Request,
    state: Annotated[str, Query(max_length=128)] = "",
    code: Annotated[str, Query(max_length=2048)] = "",
) -> RedirectResponse:
    store: Sessions = request.app.state.sessions_store
    oidc: OIDC = request.app.state.oidc
    binding = None
    try:
        pending = await store.consume(state, request.cookies.get(TRANSACTION_COOKIE))
        if "auth_brand" in pending:
            authority(request)
            binding = AuthBrandBinding.model_validate(pending["auth_brand"])
        if not code:
            raise AuthenticationFailure
        tokens = await oidc.exchange(code, pending["verifier"])
        access_token, id_token = tokens.get("access_token"), tokens.get("id_token")
        if not isinstance(access_token, str) or not isinstance(id_token, str):
            raise AuthenticationFailure
        identity = await oidc.access(access_token)
        if "privacy_action" in pending:
            from fincopilot_api.privacy_stepup import Challenge, complete
            from fincopilot_api.privacy_storage import load_control

            challenge = Challenge.model_validate(pending["privacy_action"])
            await oidc.id_token(
                id_token,
                pending["nonce"],
                access_token,
                identity,
                authenticated_after=challenge.started,
            )
            settings = request.app.state.settings
            if settings.privacy_control_file is None:
                raise ProviderUnavailable
            control = load_control(
                settings.privacy_control_file,
                forbidden_keys=(
                    settings.session_encryption_key.get_secret_value(),
                    settings.oidc_client_secret.get_secret_value(),
                ),
            )
            await complete(request, challenge, identity, control)
            response = RedirectResponse(settings.app_origin + "/settings/privacy", status_code=303)
            response.delete_cookie(
                TRANSACTION_COOKIE,
                path="/",
                httponly=True,
                secure=settings.secure_cookies,
                samesite="lax",
            )
            return response
        if binding is not None and request.app.state.settings.sandbox_social:
            await oidc.id_token(
                id_token, pending["nonce"], access_token, identity, require_local_password=True
            )
        else:
            await oidc.id_token(id_token, pending["nonce"], access_token, identity)
        async with session_scope(request.app.state.sessions) as database:
            await principal_for_identity(
                database, identity.issuer, identity.subject, identity.email
            )
        # Refresh/ID tokens are deliberately discarded; no token enters the URL/browser.
        if binding is not None:
            async with session_scope(request.app.state.sessions) as database, database.begin():
                await revalidate_auth_binding(database, binding)
                cookie, ttl = await store.create(access_token, identity, auth_brand=binding)
        else:
            cookie, ttl = await store.create(access_token, identity)
        destination = f"/t/{binding.slug}/continue" if binding is not None else pending["return_to"]
        response = RedirectResponse(
            request.app.state.settings.app_origin + destination,
            status_code=303,
            headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
        )
        set_cookie(response, request, SESSION_COOKIE, cookie, ttl)
        response.delete_cookie(
            TRANSACTION_COOKIE,
            path="/",
            httponly=True,
            secure=request.app.state.settings.secure_cookies,
            samesite="lax",
        )
        return response
    except (AuthenticationFailure, BrandUnavailable, BrandChanged):
        emit_current("identity", "auth_rejected")
        if browser_navigation(request):
            # An unsuccessful callback is one-use. Send the browser to a fixed
            # fresh-start page, without reflecting any issuer query or replaying
            # the authorization code. API callers retain their JSON401 contract.
            response = RedirectResponse(
                request.app.state.settings.app_origin
                + (f"/t/{binding.slug}/error" if binding is not None else "/login?auth=retry"),
                status_code=303,
                headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
            )
            response.delete_cookie(
                TRANSACTION_COOKIE,
                path="/",
                httponly=True,
                secure=request.app.state.settings.secure_cookies,
                samesite="lax",
            )
            return response
        raise HTTPException(401) from None
    except ProviderUnavailable:
        raise HTTPException(503) from None
    except Exception:
        raise HTTPException(503) from None


@auth.get("/entry", response_model=BrowserEntry, operation_id="browser_authentication_entry")
async def browser_entry(
    request: Request, principal: Annotated[Principal, Depends(require_principal)]
) -> BrowserEntry:
    try:
        async with locked_session(request, principal) as locked:
            value = locked.data.get("auth_brand")
            if value is None:
                raise HTTPException(404)
            binding = AuthBrandBinding.model_validate(value)
            await revalidate_auth_binding(locked.database, binding)
            brand = await public_read(locked.database, binding.slug)
            tenant = None
            # A branded identity transaction never supplies membership. Even a
            # session-bound tenant ID must pass the ordinary current checks.
            try:
                async with locked.database.begin_nested():
                    async with tenant_context(
                        locked.database, principal, binding.tenant_id
                    ) as context:
                        tenant = ActiveTenant.from_scope(context.scope)
            except TenantAccessDenied:
                pass
            return BrowserEntry(
                brand=brand,
                tenant=tenant,
                contact_verified=request.state.auth_identity.email is not None,
                session_generation=locked.data["generation"],
            )
    except (ValueError, BrandUnavailable):
        raise HTTPException(404) from None
    except BrandChanged:
        raise HTTPException(409) from None


@auth.get("/session", response_model=BrowserSession, operation_id="browser_session")
async def browser_session(
    request: Request, principal: Annotated[Principal, Depends(require_principal)]
) -> BrowserSession:
    async with locked_session(request, principal) as locked:
        active = await revalidate(locked, principal)
        return session_view(principal, locked.data, active)


def session_view(
    principal: Principal, data: dict[str, Any], active: ActiveTenant | None
) -> BrowserSession:
    return BrowserSession(
        user=principal,
        csrf_token=data["csrf"],
        active_tenant=active,
        session_generation=data["generation"],
        expires_at=datetime.fromtimestamp(data["expires_at"], timezone.utc),
    )


@auth.post(
    "/tenant",
    response_model=BrowserSession,
    operation_id="select_browser_tenant",
    responses={
        404: {"model": ErrorEnvelope},
        409: {"model": ErrorEnvelope},
        422: {"model": ErrorEnvelope},
    },
)
async def select_tenant(
    request: Request,
    value: TenantSelection,
    principal: Annotated[Principal, Depends(require_principal)],
) -> BrowserSession:
    async with locked_session(request, principal) as locked:
        locked.store.check_csrf(request, locked.data)
        generation_matches(locked.data, value.session_generation)
        generations = request.headers.getlist("x-session-generation")
        if generations and generations != [value.session_generation]:
            raise HTTPException(409)
        selectors = request.headers.getlist("x-tenant-id")
        if selectors and selectors != [str(value.tenant_id)]:
            raise HTTPException(404)
        active = None
        if value.tenant_id is not None:
            try:
                async with tenant_context(locked.database, principal, value.tenant_id) as context:
                    active = ActiveTenant.from_scope(context.scope)
            except TenantAccessDenied:
                raise HTTPException(404) from None
        await locked.change(active)
        return session_view(principal, locked.data, active)


@auth.post("/logout", response_model=LogoutResponse, operation_id="browser_logout")
async def logout(request: Request, response: Response) -> LogoutResponse:
    store: Sessions = request.app.state.sessions_store
    cookie = request.cookies.get(SESSION_COOKIE)
    try:
        if not opaque_value(cookie):
            raise HTTPException(401)
        async with locked_session(request) as locked:
            store.check_csrf(request, locked.data)
            await locked.withdraw_connectors()
            await store.logout(str(cookie), locked.data)
        for name in (SESSION_COOKIE, TRANSACTION_COOKIE):
            response.delete_cookie(
                name,
                path="/",
                httponly=True,
                secure=request.app.state.settings.secure_cookies,
                samesite="lax",
            )
        url = (
            request.app.state.settings.oidc_issuer
            + "/protocol/openid-connect/logout?"
            + urlencode(
                {
                    "client_id": CLIENT_ID,
                    "post_logout_redirect_uri": request.app.state.settings.app_origin + "/login",
                }
            )
        )
        return LogoutResponse(logout_url=url)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503) from None
