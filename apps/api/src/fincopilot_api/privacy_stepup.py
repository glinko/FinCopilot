"""Same-actor real OIDC action authentication; proofs stay in encrypted BFF state."""

import hashlib
import hmac
import time
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import HTTPException, Request
from pydantic import Field

from fincopilot_api.browser_tenants import generation_matches, locked_session, revalidate
from fincopilot_api.identity import Principal
from fincopilot_api.oidc import AccessIdentity, AuthenticationFailure
from fincopilot_api.privacy_lifecycle_contracts import PrivacyAction
from fincopilot_api.privacy_storage import PrivacyControl, PrivateModel, canonical
from fincopilot_api.sessions import SESSION_COOKIE, Sessions, opaque_value, require_principal


class Challenge(PrivateModel):
    action: PrivacyAction
    actor: UUID
    tenant: UUID
    generation: str = Field(pattern=r"^[a-f0-9]{64}$")
    started: int = Field(ge=1, strict=True)


def action_digest(value: PrivacyAction) -> str:
    return hashlib.sha256(canonical(value.model_dump(mode="json"))).hexdigest()


async def begin(request: Request, principal: Principal, tenant: UUID, value: PrivacyAction) -> str:
    """Caller holds the existing browser_tenant_transaction and scope authority."""
    store: Sessions = request.app.state.sessions_store
    raw, data = await current_record(request)
    data.pop("privacy_proof", None)
    if not await store.replace(str(request.cookies[SESSION_COOKIE]), raw, data):
        raise HTTPException(409)
    now = int(time.time())
    state, nonce, verifier, browser = await store.begin(
        "/settings/privacy", request.client.host if request.client else "private-bff"
    )
    pending = await store.get("login", state)
    if not pending:
        raise AuthenticationFailure
    pending["privacy_action"] = Challenge(
        action=value, actor=principal.id, tenant=tenant, generation=data["generation"], started=now
    ).model_dump(mode="json")
    await store.put("login", state, pending, 300)
    oidc = request.app.state.oidc
    await oidc.available()
    location = await oidc.authorization_url(state, nonce, verifier, False, reauthenticate=True)
    # The redirect sets only the existing OIDC transaction cookie, never an action proof.
    request.state.privacy_browser_transaction = browser
    return str(location)


async def complete(
    request: Request, challenge_value: object, identity: AccessIdentity, control: PrivacyControl
) -> None:
    try:
        challenge = Challenge.model_validate(challenge_value)
        principal = await require_principal(request)
        original: AccessIdentity = request.state.auth_identity
        if (
            principal.id != challenge.actor
            or identity.issuer != original.issuer
            or identity.subject != original.subject
        ):
            raise AuthenticationFailure
        async with locked_session(request, principal) as locked:
            generation_matches(locked.data, challenge.generation)
            active = await revalidate(locked, principal)
            if not active or active.tenant_id != challenge.tenant:
                raise AuthenticationFailure
            now = int(time.time())
            expires = min(
                now + control.proof_seconds, int(locked.data["expires_at"]), identity.expires_at
            )
            if expires <= now or not 0 <= now - challenge.started <= 300:
                raise AuthenticationFailure
            updated = {
                **locked.data,
                "privacy_proof": {
                    "action": challenge.action.model_dump(mode="json"),
                    "actor": str(challenge.actor),
                    "tenant": str(challenge.tenant),
                    "generation": challenge.generation,
                    "digest": action_digest(challenge.action),
                    "expires": expires,
                },
            }
            if not await locked.store.replace(locked.cookie, locked.encrypted, updated):
                raise AuthenticationFailure
    except (HTTPException, ValueError, TypeError):
        raise AuthenticationFailure from None


async def current_record(request: Request) -> tuple[bytes, dict[str, Any]]:
    store: Sessions = request.app.state.sessions_store
    cookie = request.cookies.get(SESSION_COOKIE)
    if not opaque_value(cookie):
        raise HTTPException(401)
    raw = await store.cache.get(store.key("session", str(cookie)))
    if not isinstance(raw, bytes):
        raise HTTPException(401)
    data = store.decode(raw)
    if not data or type(data.get("expires_at")) is not int or data["expires_at"] <= time.time():
        raise HTTPException(401)
    return raw, data


async def ready(
    request: Request, principal: Principal, tenant: UUID
) -> tuple[PrivacyAction, datetime]:
    _, data = await current_record(request)
    proof = data.get("privacy_proof")
    if (
        not isinstance(proof, dict)
        or set(proof) != {"action", "actor", "tenant", "generation", "digest", "expires"}
        or proof["actor"] != str(principal.id)
        or proof["tenant"] != str(tenant)
        or proof["generation"] != data["generation"]
        or type(proof["expires"]) is not int
        or not time.time() < proof["expires"] <= data["expires_at"]
    ):
        raise HTTPException(404)
    action = PrivacyAction.model_validate(proof["action"])
    if not hmac.compare_digest(action_digest(action), str(proof["digest"])):
        raise HTTPException(404)
    return action, datetime.fromtimestamp(proof["expires"], UTC)


async def consume(
    request: Request, principal: Principal, tenant: UUID, value: PrivacyAction
) -> None:
    current, _ = await ready(request, principal, tenant)
    if not hmac.compare_digest(action_digest(current), action_digest(value)):
        raise HTTPException(404)
    raw, data = await current_record(request)
    # Existing PG browser-session lock serializes action consumption with scope
    # switch/logout/revalidation. Redis CAS cannot revive a removed session.
    data.pop("privacy_proof", None)
    store: Sessions = request.app.state.sessions_store
    if not await store.replace(str(request.cookies[SESSION_COOKIE]), raw, data):
        raise HTTPException(409)
