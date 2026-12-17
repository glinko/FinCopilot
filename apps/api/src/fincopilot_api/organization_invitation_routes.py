"""Isolated tenant membership invitations, delivered to a verified OIDC inbox only."""

import hashlib
import hmac
import json
import secrets
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import AwareDatetime, Field, SecretStr, field_validator
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api.browser_tenants import browser_tenant_transaction, locked_session
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.public_brand_routes import closed, generation
from fincopilot_api.tenancy import TenantAccessDenied
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1/organization-invitations",
    tags=["organization-invitations"],
    responses={n: {"model": ErrorEnvelope} for n in (400, 401, 403, 404, 409, 422, 429, 503)},
)

Revision = Annotated[int, Field(strict=True, gt=0, le=2147483647)]


class IssueOrganizationInvitation(ApiModel):
    action: Literal["issue"]
    request_id: UUID
    recipient_subject: str = Field(pattern=r"^[!-~]{1,255}$", repr=False)


class ChangeOrganizationInvitation(ApiModel):
    action: Literal["resend", "cancel"]
    request_id: UUID
    invitation_id: UUID
    expected_revision: Revision


class OrganizationInvitation(ApiModel):
    tenant_id: UUID
    invitation_id: UUID
    status: Literal["pending", "expired", "cancelled", "accepted", "invalidated"]
    revision: Revision
    expires_at: AwareDatetime
    can_resend: bool


class OrganizationInvitations(ApiModel):
    tenant_id: UUID
    items: list[OrganizationInvitation] = Field(max_length=50)


class CapturedOrganizationInvitation(ApiModel):
    tenant_id: UUID
    invitation_id: UUID
    display_name: str = Field(min_length=1, max_length=100)
    expires_at: AwareDatetime
    token: str = Field(repr=False, pattern=r"^[a-f0-9]{64}$")


class OrganizationInvitationInbox(ApiModel):
    items: list[CapturedOrganizationInvitation] = Field(max_length=50)


class AcceptOrganizationInvitation(ApiModel):
    tenant_id: UUID
    invitation_id: UUID
    token: SecretStr = Field(repr=False)

    @field_validator("token")
    @classmethod
    def check_format(cls, v: SecretStr) -> SecretStr:
        import re

        if not re.fullmatch("[a-f0-9]{64}", v.get_secret_value()):
            raise ValueError("Invalid invitation")
        return v


class AcceptedOrganization(ApiModel):
    tenant_id: UUID


def _check(request: Request, response: Response) -> None:
    settings = request.app.state.settings
    if settings.app_env != "development" or settings.data_mode != "synthetic":
        raise HTTPException(404)
    if request.query_params:
        raise HTTPException(400)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"


def _token(key: SecretStr, tenant: UUID, nonce: str) -> str:
    secret = hmac.digest(
        bytes.fromhex(key.get_secret_value()), b"organization-inbox/tenant-user/v1", "sha256"
    )
    return hmac.digest(secret, tenant.bytes + bytes.fromhex(nonce), "sha256").hex()


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode("ascii")).hexdigest()


async def _manage(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant: SelectedTenant,
    value: IssueOrganizationInvitation | ChangeOrganizationInvitation | None = None,
) -> ApiModel:
    _check(request, response)
    try:
        async with browser_tenant_transaction(request, principal, tenant) as ctx:
            cmd: dict[str, object] = value.model_dump(mode="json") if value else {"action": "list"}
            cmd.update(
                tenant_version=ctx.scope.tenant_version,
                membership_version=ctx.scope.membership_version,
            )
            if value and value.action in ("issue", "resend"):
                nonce = secrets.token_hex(32)
                token = _token(request.app.state.settings.session_encryption_key, tenant, nonce)
                cmd.update(nonce=nonce, digest=_digest(token))
            raw = await ctx.session.scalar(
                text("SELECT app.organization_invitation_manage(CAST(:command AS jsonb))"),
                {"command": json.dumps(cmd)},
            )
            result = (OrganizationInvitation if value else OrganizationInvitations).model_validate(
                raw
            )
            if result.tenant_id != tenant or (
                isinstance(result, OrganizationInvitations)
                and any(i.tenant_id != tenant for i in result.items)
            ):
                raise HTTPException(404)
            return result
    except TenantAccessDenied:
        raise HTTPException(404) from None
    except DBAPIError as exc:
        if getattr(exc.orig, "sqlstate", None) == "P0429":
            raise HTTPException(429) from None
        raise closed(exc) from None
    except ValueError:
        raise HTTPException(503) from None


@router.get(
    "", operation_id="list_organization_invitations", response_model=OrganizationInvitations
)
async def listing(
    request: Request, response: Response, principal: CurrentUser, tenant: SelectedTenant
) -> ApiModel:
    return await _manage(request, response, principal, tenant)


@router.post(
    "", operation_id="manage_organization_invitation", response_model=OrganizationInvitation
)
async def manage(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant: SelectedTenant,
    value: IssueOrganizationInvitation | ChangeOrganizationInvitation,
) -> ApiModel:
    return await _manage(request, response, principal, tenant, value)


async def _recipient(
    request: Request,
    response: Response,
    principal: CurrentUser,
    value: AcceptOrganizationInvitation | None = None,
) -> ApiModel:
    _check(request, response)
    try:
        async with locked_session(request, principal) as locked:
            generation(request, locked.data)
            cmd = {}
            if value:
                locked.store.check_csrf(request, locked.data)
                cmd = {
                    "tenant_id": str(value.tenant_id),
                    "invitation_id": str(value.invitation_id),
                    "digest": _digest(value.token.get_secret_value()),
                }
            await locked.database.execute(
                text("SELECT set_config('fincopilot.user_id',:actor,true)"),
                {"actor": str(principal.id)},
            )
            raw = await locked.database.scalar(
                text("SELECT app.organization_invitation_recipient(CAST(:command AS jsonb))"),
                {"command": json.dumps(cmd)},
            )
            if value:
                accepted = AcceptedOrganization.model_validate(raw)
                if accepted.tenant_id != value.tenant_id:
                    raise HTTPException(404)
                return accepted
            key = request.app.state.settings.session_encryption_key
            for row in raw["items"]:
                row["token"] = _token(key, UUID(row["tenant_id"]), row.pop("nonce"))
            return OrganizationInvitationInbox.model_validate(raw)
    except DBAPIError as exc:
        raise closed(exc) from None
    except ValueError:
        raise HTTPException(503) from None


@router.get(
    "/inbox",
    operation_id="organization_invitation_inbox",
    response_model=OrganizationInvitationInbox,
)
async def inbox(request: Request, response: Response, principal: CurrentUser) -> ApiModel:
    return await _recipient(request, response, principal)


@router.post(
    "/accept", operation_id="accept_organization_invitation", response_model=AcceptedOrganization
)
async def accept(
    request: Request,
    response: Response,
    principal: CurrentUser,
    value: AcceptOrganizationInvitation,
) -> ApiModel:
    return await _recipient(request, response, principal, value)
