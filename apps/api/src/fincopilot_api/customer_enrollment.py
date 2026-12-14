"""Explicit customer admission; verified identity and membership remain separate."""

import hashlib
import hmac
import json
import re
import secrets
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pydantic import Field, SecretStr, StrictBool, model_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fincopilot_api.browser_tenants import ActiveTenant
from fincopilot_api.contracts import ApiModel, UtcDatetime
from fincopilot_api.database import session_scope
from fincopilot_api.enrollment_documents import EnrollmentDocument, document
from fincopilot_api.identity import Principal
from fincopilot_api.identity_enrollment import (
    DeliveryPort,
    DeliveryRequest,
    DeliveryResult,
    DeliveryUnavailable,
    select_delivery_port,
    validate_delivery_result,
)
from fincopilot_api.oidc import AccessIdentity
from fincopilot_api.public_brand import AuthBrandBinding
from fincopilot_api.tenancy import VerifiedTenantTransaction, tenant_context
from fincopilot_api.workspaces import WorkspaceCreate, create_workspace

Revision = Annotated[int, Field(strict=True, ge=1, le=2147483647)]
Expected = Annotated[int, Field(strict=True, ge=0, le=2147483646)]
State = Literal["pending", "approved", "rejected", "joining", "completed", "revoked", "expired"]


class EnrollmentUnavailable(Exception):
    pass


class DocumentAcceptance(ApiModel):
    kind: Literal["terms", "privacy"]
    version: int = Field(strict=True, ge=1, le=2147483647)
    digest: str = Field(pattern=r"^[a-f0-9]{64}$")


class EnrollmentDocuments(ApiModel):
    terms: EnrollmentDocument
    privacy: EnrollmentDocument


def documents() -> EnrollmentDocuments:
    return EnrollmentDocuments(terms=document("terms"), privacy=document("privacy"))


class JoinRequest(ApiModel):
    request_id: UUID
    expected_revision: Expected = 0
    confirmed: StrictBool
    terms: DocumentAcceptance
    privacy: DocumentAcceptance
    invitation_token: SecretStr | None = Field(default=None, repr=False, exclude=True)

    @model_validator(mode="after")
    def explicit_current_documents(self) -> "JoinRequest":
        if not self.confirmed:
            raise ValueError("Explicit enrollment confirmation required")
        for kind in ("terms", "privacy"):
            actual = getattr(self, kind)
            expected = document(kind)
            if (actual.kind, actual.version, actual.digest) != (
                expected.kind,
                expected.version,
                expected.digest,
            ):
                raise ValueError("Enrollment document changed")
        if self.invitation_token is not None and not re.fullmatch(
            r"[a-f0-9]{64}", self.invitation_token.get_secret_value()
        ):
            raise ValueError("Invalid invitation")
        return self


class EnrollmentView(ApiModel):
    request_id: UUID
    revision: Revision
    state: State
    tenant_id: UUID
    policy_revision: Revision
    workspace_id: UUID | None
    expires_at: UtcDatetime | None

    @model_validator(mode="after")
    def receipt_state(self) -> "EnrollmentView":
        if (self.state == "completed") != (self.workspace_id is not None):
            raise ValueError("Enrollment receipt incomplete")
        if self.state in {"pending", "approved", "expired"} and self.expires_at is None:
            raise ValueError("Enrollment deadline unavailable")
        return self


class ReviewItem(EnrollmentView):
    user_id: UUID


class ReviewPage(ApiModel):
    items: list[ReviewItem] = Field(max_length=25)
    has_more: StrictBool
    offset: int = Field(strict=True, ge=0, le=10000)
    limit: Literal[25] = 25


class ReviewDecision(ApiModel):
    request_id: UUID
    expected_revision: Revision
    decision: Literal["approve", "reject", "revoke"]


class InvitationIssue(ApiModel):
    request_id: UUID
    recipient: SecretStr = Field(repr=False, exclude=True)

    @model_validator(mode="after")
    def bounded_recipient(self) -> "InvitationIssue":
        try:
            contact(self.recipient.get_secret_value())
        except EnrollmentUnavailable:
            raise ValueError("Invalid invitation recipient") from None
        return self


class InvitationRevoke(ApiModel):
    request_id: UUID
    expected_revision: Revision


class InvitationView(ApiModel):
    invitation_id: UUID
    revision: Revision
    state: Literal["pending", "consumed", "revoked", "expired"]
    expires_at: UtcDatetime
    delivery_state: Literal[
        "pending", "sending", "captured", "rejected", "rate_limited", "unknown", "unavailable"
    ]


def contact(value: str) -> str:
    # Exact verified claim comparison, not email-based identity merging.
    if not isinstance(value, str) or not re.fullmatch(
        r"[^\s<>@\x00-\x1f\x7f]{1,128}@[^\s<>@\x00-\x1f\x7f]{1,125}", value
    ):
        raise EnrollmentUnavailable("Verified contact unavailable")
    return value


def _json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


async def _call(session: AsyncSession, name: str, value: dict[str, object]) -> object:
    # Names are fixed by this module, never supplied by a request.
    return await session.scalar(
        text(f"SELECT app.customer_enrollment_{name}(CAST(:value AS jsonb))"),
        {"value": _json(value)},
    )


def _admin(context: VerifiedTenantTransaction, **values: object) -> dict[str, object]:
    context.require_scope(context.scope)
    return {
        "tenant_version": context.scope.tenant_version,
        "membership_version": context.scope.membership_version,
        **values,
    }


class EnrollmentService:
    def __init__(
        self,
        master_key: SecretStr,
        run_id: UUID,
        app_origin: Literal[
            "http://localhost:13000", "https://localhost:13000", "https://fincopilot.rootnode.cv"
        ],
        capture: DeliveryPort | None = None,
    ) -> None:
        raw = master_key.get_secret_value()
        if not re.fullmatch(r"[a-f0-9]{64}", raw) or app_origin not in {
            "http://localhost:13000",
            "https://localhost:13000",
            "https://fincopilot.rootnode.cv",
        }:
            raise EnrollmentUnavailable("Enrollment configuration unavailable")
        self._contact_key = hmac.digest(
            bytes.fromhex(raw), b"customer-enrollment/contact/v1", "sha256"
        )
        self._outbox = AESGCM(
            hmac.digest(bytes.fromhex(raw), b"customer-enrollment/outbox/v1", "sha256")
        )
        self._run_id = run_id
        self._origin = app_origin
        self._capture = capture

    def contact_digest(self, email: str) -> str:
        return hmac.new(self._contact_key, contact(email).encode("utf-8"), "sha256").hexdigest()

    def _seal(
        self, tenant: UUID, invitation: UUID, recipient: SecretStr, content: SecretStr
    ) -> str:
        nonce = secrets.token_bytes(12)
        aad = f"customer-enrollment/tenant-invitation/v1/{tenant}/{invitation}".encode()
        payload = _json(
            {
                "recipient": contact(recipient.get_secret_value()),
                "content": content.get_secret_value(),
            }
        ).encode()
        return (nonce + self._outbox.encrypt(nonce, payload, aad)).hex()

    def _open(self, tenant: UUID, invitation: UUID, ciphertext: str) -> tuple[SecretStr, SecretStr]:
        try:
            raw = bytes.fromhex(ciphertext)
            aad = f"customer-enrollment/tenant-invitation/v1/{tenant}/{invitation}".encode()
            payload = json.loads(self._outbox.decrypt(raw[:12], raw[12:], aad))
            if set(payload) != {"recipient", "content"} or not isinstance(payload["content"], str):
                raise ValueError
            return SecretStr(contact(payload["recipient"])), SecretStr(payload["content"])
        except (ValueError, TypeError, KeyError, InvalidTag):
            raise EnrollmentUnavailable("Invitation delivery unavailable") from None

    @asynccontextmanager
    async def _identity(
        self,
        session: AsyncSession,
        principal: Principal,
        identity: AccessIdentity,
        binding: AuthBrandBinding,
    ) -> AsyncIterator[None]:
        if (
            not session.in_transaction()
            or not isinstance(identity, AccessIdentity)
            or type(identity.expires_at) is not int
            or not time.time() < identity.expires_at <= time.time() + 315
            or identity.email is None
        ):
            raise EnrollmentUnavailable("Verified contact unavailable")
        binding = AuthBrandBinding.model_validate(binding.model_dump())
        # Savepoint ensures an exception cannot commit a leftover transient identity
        # or a half-created membership even if the caller handles the exception.
        async with session.begin_nested():
            await session.execute(
                text("SELECT set_config('fincopilot.user_id',:actor,true)"),
                {"actor": str(principal.id)},
            )
            await _call(
                session,
                "bind",
                {
                    "issuer": identity.issuer,
                    "subject": identity.subject,
                    "contact_digest": self.contact_digest(identity.email),
                    "expires_at": identity.expires_at,
                    "binding": binding.model_dump(mode="json"),
                },
            )
            yield
            await _call(session, "release", {})

    async def status(
        self,
        session: AsyncSession,
        principal: Principal,
        identity: AccessIdentity,
        binding: AuthBrandBinding,
    ) -> EnrollmentView | None:
        async with self._identity(session, principal, identity, binding):
            value = await _call(session, "status", {})
            return None if value is None else EnrollmentView.model_validate(value)

    async def join(
        self,
        session: AsyncSession,
        principal: Principal,
        identity: AccessIdentity,
        binding: AuthBrandBinding,
        value: JoinRequest,
    ) -> EnrollmentView:
        # Revalidate copied/mutated models without dropping the private capability.
        value = JoinRequest.model_validate(
            {**value.model_dump(), "invitation_token": value.invitation_token}
        )
        async with self._identity(session, principal, identity, binding):
            payload = value.model_dump(mode="json")
            payload["invitation_digest"] = (
                hashlib.sha256(value.invitation_token.get_secret_value().encode()).hexdigest()
                if value.invitation_token
                else None
            )
            view = EnrollmentView.model_validate(await _call(session, "join", payload))
            if view.state == "joining":
                async with tenant_context(session, principal, binding.tenant_id) as context:
                    workspace = await create_workspace(
                        context, WorkspaceCreate(name="My finances", type="personal")
                    )
                view = EnrollmentView.model_validate(
                    await _call(session, "complete", {"workspace_id": str(workspace.id)})
                )
            return view

    async def issue_invitation(
        self, context: VerifiedTenantTransaction, value: InvitationIssue
    ) -> InvitationView:
        value = InvitationIssue.model_validate({**value.model_dump(), "recipient": value.recipient})
        invitation = uuid4()
        token = secrets.token_hex(32)
        # The slug comes from protected current publication, never the caller.
        details = await _call(context.session, "admin", _admin(context, action="descriptor"))
        if not isinstance(details, dict) or not re.fullmatch(
            r"[a-z][a-z0-9-]{0,62}", str(details.get("slug", ""))
        ):
            raise EnrollmentUnavailable("Invitation unavailable")
        link = SecretStr(f"{self._origin}/join/{details['slug']}#invitation={token}")
        encrypted = self._seal(context.scope.tenant_id, invitation, value.recipient, link)
        return InvitationView.model_validate(
            await _call(
                context.session,
                "admin",
                _admin(
                    context,
                    action="issue",
                    request_id=str(value.request_id),
                    invitation_id=str(invitation),
                    contact_digest=self.contact_digest(value.recipient.get_secret_value()),
                    token_digest=hashlib.sha256(token.encode()).hexdigest(),
                    ciphertext=encrypted,
                ),
            )
        )

    @asynccontextmanager
    async def _delivery_context(
        self, factory: async_sessionmaker[AsyncSession], principal: Principal, active: ActiveTenant
    ) -> AsyncIterator[VerifiedTenantTransaction]:
        active = ActiveTenant.model_validate(active.model_dump())
        async with session_scope(factory) as session, session.begin():
            await session.execute(
                text("SELECT set_config('fincopilot.user_id',:actor,true)"),
                {"actor": str(principal.id)},
            )
            await session.execute(
                text("SELECT app.tenant_members_write_lock(CAST(:value AS jsonb))"),
                {"value": _json(active.model_dump(mode="json"))},
            )
            async with tenant_context(session, principal, active.tenant_id) as context:
                yield context

    async def deliver(
        self,
        factory: async_sessionmaker[AsyncSession],
        principal: Principal,
        active: ActiveTenant,
        invitation_id: UUID,
    ) -> DeliveryResult:
        # Private owned-harness seam, never an HTTP inbox. Commit the claim before
        # transport: a crash/unknown outcome cannot return it to pending.
        async with self._delivery_context(factory, principal, active) as context:
            raw = await _call(
                context.session,
                "admin",
                _admin(context, action="delivery_claim", invitation_id=str(invitation_id)),
            )
        if not isinstance(raw, dict):
            raise DeliveryUnavailable("Invitation delivery unavailable")
        request = DeliveryRequest(
            request_id=invitation_id,
            tenant_id=active.tenant_id,
            run_id=self._run_id,
            attempt_id=invitation_id,
            recipient_ref=invitation_id,
            purpose="tenant_invitation",
            mode="capture",
            idempotency_key=invitation_id,
            issued_at=datetime.fromisoformat(str(raw["issued_at"])),
            expires_at=datetime.fromisoformat(str(raw["expires_at"])),
        )
        try:
            recipient, content = self._open(active.tenant_id, invitation_id, str(raw["ciphertext"]))
            port = select_delivery_port("capture", capture=self._capture, real=None)
        except (EnrollmentUnavailable, DeliveryUnavailable):
            result = DeliveryResult(request_id=invitation_id, mode="capture", outcome="unavailable")
        else:
            try:
                result = await port.send(request, recipient=recipient, content=content)
                result = DeliveryResult.model_validate(result.model_dump())
                validate_delivery_result(request, result)
            except Exception:
                result = DeliveryResult(request_id=invitation_id, mode="capture", outcome="unknown")
        async with self._delivery_context(factory, principal, active) as context:
            await _call(
                context.session,
                "admin",
                _admin(
                    context,
                    action="delivery_result",
                    invitation_id=str(invitation_id),
                    outcome=result.outcome,
                ),
            )
        return result


async def review_page(context: VerifiedTenantTransaction, offset: int = 0) -> ReviewPage:
    if type(offset) is not int or not 0 <= offset <= 10000:
        raise ValueError("Invalid enrollment page")
    return ReviewPage.model_validate(
        await _call(
            context.session, "admin", _admin(context, action="list_requests", offset=offset)
        )
    )


async def review(
    context: VerifiedTenantTransaction, user_id: UUID, value: ReviewDecision
) -> ReviewItem:
    value = ReviewDecision.model_validate(value.model_dump())
    return ReviewItem.model_validate(
        await _call(
            context.session,
            "admin",
            _admin(context, action="review", user_id=str(user_id), **value.model_dump(mode="json")),
        )
    )


async def revoke_invitation(
    context: VerifiedTenantTransaction, invitation_id: UUID, value: InvitationRevoke
) -> InvitationView:
    value = InvitationRevoke.model_validate(value.model_dump())
    return InvitationView.model_validate(
        await _call(
            context.session,
            "admin",
            _admin(
                context,
                action="revoke_invitation",
                invitation_id=str(invitation_id),
                **value.model_dump(mode="json"),
            ),
        )
    )


async def dispose_expired(context: VerifiedTenantTransaction) -> int:
    """Explicit private maintenance, not a GET or an automatic erasure SLA."""
    value = await _call(context.session, "admin", _admin(context, action="dispose_expired"))
    if (
        not isinstance(value, dict)
        or set(value) != {"disposed"}
        or type(value["disposed"]) is not int
        or not 0 <= value["disposed"] <= 32
    ):
        raise EnrollmentUnavailable("Outbox disposal unavailable")
    return value["disposed"]
