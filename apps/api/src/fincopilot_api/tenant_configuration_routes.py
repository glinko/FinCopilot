"""Private configuration workflow. Public reads stay on the P2-40 allowlist."""

import json
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import AwareDatetime, Field, StrictBool, ValidationError, model_validator
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api import platform_management
from fincopilot_api.browser_tenants import locked_session
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.customer_enrollment import EnrollmentDocuments, documents
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.identity_enrollment import ManagementScope
from fincopilot_api.public_brand import PublicBrandPayload, Revision
from fincopilot_api.public_brand_routes import closed, generation

router = APIRouter(
    prefix="/api/v1/platform-management/tenants",
    tags=["tenant-configuration"],
    responses={n: {"model": ErrorEnvelope} for n in (400, 401, 403, 404, 409, 422, 503)},
)
Counter = Annotated[int, Field(strict=True, ge=0, le=2147483647)]
Proof = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class TenantCapabilities(ApiModel):
    customer_registration: StrictBool
    dashboard_analytics: StrictBool


class ConfigurationSnapshot(ApiModel):
    brand: PublicBrandPayload
    capabilities: TenantCapabilities


class ConfigurationPublication(ApiModel):
    revision: Revision
    published: StrictBool
    at: AwareDatetime
    reason: Literal["branding", "policy", "recovery", "legacy", "withdrawn"]
    snapshot: ConfigurationSnapshot


class PublicationConfiguration(ApiModel):
    tenant_id: UUID
    tenant_revision: Revision
    proof: Proof
    publication_revision: Counter
    draft_revision: Counter
    catalog_version: Literal[1]
    ceiling: TenantCapabilities
    draft: ConfigurationSnapshot | None
    current: ConfigurationSnapshot | None
    history: list[ConfigurationPublication] = Field(max_length=25)
    documents: EnrollmentDocuments


class ConfigurationChange(ApiModel):
    action: Literal["save", "preview", "publish", "restore"]
    request_id: UUID
    expected_revision: Counter
    draft_revision: Counter
    tenant_revision: Revision
    proof: Proof
    reason: Literal["branding", "policy", "recovery"]
    snapshot: ConfigurationSnapshot | None = None
    restore_revision: Revision | None = None

    @model_validator(mode="after")
    def exact(self) -> "ConfigurationChange":
        if (self.action in ("save", "preview")) != (self.snapshot is not None) or (
            self.action == "restore"
        ) != (self.restore_revision is not None):
            raise ValueError("Unexpected publication fields")
        if self.action == "restore" and self.reason != "recovery":
            raise ValueError("Recovery reason required")
        if self.snapshot:
            brand = self.snapshot.brand
            if brand.allowed_methods != ("username_password",):
                raise ValueError("Authentication method unavailable")
            if (
                not self.snapshot.capabilities.customer_registration
                and brand.enrollment_mode != "closed"
            ):
                raise ValueError("Registration is disabled")
        return self


class ConfigurationResult(ApiModel):
    revision: Counter
    draft_revision: Counter
    preview: ConfigurationSnapshot | None
    expires_at: AwareDatetime | None


async def operation(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant_id: UUID,
    change: ConfigurationChange | None,
) -> dict[str, object]:
    settings = request.app.state.settings
    if settings.app_env != "development" or settings.data_mode != "synthetic":
        raise HTTPException(404)
    if request.query_params:
        raise HTTPException(400)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    try:
        async with locked_session(request, principal) as locked:
            generation(request, locked.data)
            if change:
                locked.store.check_csrf(request, locked.data)
            scope = ManagementScope(
                capability="configuration_publish", scope_kind="tenant", tenant_id=tenant_id
            )
            async with platform_management.management_context(locked.database, principal, scope):
                # Lock and compare the live immutable document contract before
                # every mutation too. An old client cannot publish during a
                # rolling deployment with a different agreement catalogue.
                statement = text("SELECT app.tenant_configuration(:tenant,CAST(:payload AS jsonb))")
                value = await locked.database.scalar(
                    statement, {"tenant": tenant_id, "payload": "{}"}
                )
                evidence = documents()
                stamp = {
                    doc.kind: {"version": doc.version, "digest": doc.digest}
                    for doc in (evidence.terms, evidence.privacy)
                }
                if (
                    not isinstance(value, dict)
                    or value.get("documents") != stamp
                    or value.get("tenant_id") != str(tenant_id)
                ):
                    raise HTTPException(503)
                if change:
                    cmd = change.model_dump(mode="json", exclude_none=True)
                    result = await locked.database.scalar(
                        statement, {"tenant": tenant_id, "payload": json.dumps(cmd)}
                    )
                    return ConfigurationResult.model_validate(result).model_dump()
                return PublicationConfiguration.model_validate(
                    {**value, "documents": evidence}
                ).model_dump()
    except ValidationError:
        raise HTTPException(503) from None
    except (
        DBAPIError,
        platform_management.ManagementDenied,
        platform_management.ManagementConflict,
    ) as error:
        raise closed(error) from None


@router.get(
    "/{tenant_id}/configuration",
    response_model=PublicationConfiguration,
    operation_id="read_tenant_configuration",
)
async def read(
    request: Request, response: Response, principal: CurrentUser, tenant_id: UUID
) -> dict[str, object]:
    return await operation(request, response, principal, tenant_id, None)


@router.post(
    "/{tenant_id}/configuration",
    response_model=ConfigurationResult,
    operation_id="change_tenant_configuration",
)
async def write(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant_id: UUID,
    value: ConfigurationChange,
) -> dict[str, object]:
    return await operation(request, response, principal, tenant_id, value)
