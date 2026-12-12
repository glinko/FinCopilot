"""Browser-bound metadata management with tenant-first mutation locking."""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from fincopilot_api import tenant_members
from fincopilot_api.browser_tenants import (
    ActiveTenant,
    browser_tenant_transaction,
    generation_matches,
    locked_session,
    revalidate,
)
from fincopilot_api.contracts import ErrorEnvelope
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.tenancy import TenantAccessDenied, VerifiedTenantTransaction, tenant_context
from fincopilot_api.tenant_members import (
    TenantMember,
    TenantMemberAuditPage,
    TenantMemberPage,
    TenantMemberUpdate,
)

router = APIRouter(
    prefix="/api/v1/tenants/{tenant_id}/members",
    tags=["tenant-members"],
    responses={status: {"model": ErrorEnvelope} for status in (401, 404, 409, 422, 500, 503)},
)
Limit = Annotated[int, Query(ge=1, le=25)]
Offset = Annotated[int, Query(ge=0, le=10000)]


@asynccontextmanager
async def member_operation(
    request: Request, principal: CurrentUser, tenant: UUID, *, write: bool = False
) -> AsyncIterator[VerifiedTenantTransaction]:
    try:
        if not write:
            async with browser_tenant_transaction(request, principal, tenant) as context:
                yield context
            return
        # Lock ordering differs deliberately from a read transaction: taking a
        # tenant SHARE lock first would deadlock two concurrent admin mutations
        # when both upgrade to UPDATE. No table UPDATE grant is given to the app.
        async with locked_session(request, principal) as locked:
            generations = request.headers.getlist("x-session-generation")
            selectors = request.headers.getlist("x-tenant-id")
            if len(generations) != 1 or len(selectors) != 1 or selectors[0] != str(tenant):
                raise HTTPException(404)
            generation_matches(locked.data, generations[0])
            locked.store.check_csrf(request, locked.data)
            try:
                active = ActiveTenant.model_validate(locked.data["active_tenant"])
            except ValueError:
                raise HTTPException(404) from None
            if active.tenant_id != tenant:
                raise HTTPException(404)
            await locked.database.execute(
                text("SELECT set_config('fincopilot.user_id',:id,true)"),
                {"id": str(principal.id)},
            )
            await locked.database.execute(
                text("SELECT app.tenant_members_write_lock(CAST(:value AS jsonb))"),
                {"value": json.dumps(active.model_dump(mode="json"))},
            )
            current = await revalidate(locked, principal)
            if current is None or current.tenant_id != tenant:
                raise HTTPException(404)
            async with tenant_context(locked.database, principal, tenant) as context:
                yield context
            # Self-demotion/deactivation invalidates the active browser snapshot.
            # Existing generation/CSRF rotation and connector withdrawal are reused.
            await revalidate(locked, principal)
    except (TenantAccessDenied, FinancialAccessDenied):
        raise HTTPException(404) from None
    except FinancialConflict:
        raise HTTPException(409) from None
    except FinancialValidation:
        raise HTTPException(422) from None
    except DBAPIError as error:
        state = getattr(error.orig, "sqlstate", None)
        if state == "42501":
            raise HTTPException(404) from None
        if state in {"40001", "23505", "40P01"}:
            raise HTTPException(409) from None
        if state in {"55P03", "57014"}:
            raise HTTPException(503) from None
        if state in {"23514", "23502", "22P02", "22003"}:
            raise HTTPException(422) from None
        raise


@router.get("", response_model=TenantMemberPage, operation_id="list_tenant_members")
async def members(
    request: Request, principal: CurrentUser, tenant_id: UUID, limit: Limit = 25, offset: Offset = 0
) -> TenantMemberPage:
    async with member_operation(request, principal, tenant_id) as context:
        return await tenant_members.read_members(context, limit=limit, offset=offset)


@router.get(
    "/audit", response_model=TenantMemberAuditPage, operation_id="list_tenant_member_changes"
)
async def audit(
    request: Request, principal: CurrentUser, tenant_id: UUID, limit: Limit = 25, offset: Offset = 0
) -> TenantMemberAuditPage:
    async with member_operation(request, principal, tenant_id) as context:
        return await tenant_members.read_audit(context, limit=limit, offset=offset)


@router.get("/{user_id}", response_model=TenantMember, operation_id="get_tenant_member")
async def member(
    request: Request, principal: CurrentUser, tenant_id: UUID, user_id: UUID
) -> TenantMember:
    async with member_operation(request, principal, tenant_id) as context:
        return await tenant_members.read_member(context, user_id)


@router.post("/{user_id}", response_model=TenantMember, operation_id="update_tenant_member")
async def update_member(
    request: Request,
    principal: CurrentUser,
    tenant_id: UUID,
    user_id: UUID,
    body: TenantMemberUpdate,
) -> TenantMember:
    async with member_operation(request, principal, tenant_id, write=True) as context:
        return await tenant_members.change_member(context, user_id, body)
