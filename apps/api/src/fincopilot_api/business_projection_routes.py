"""ADR-022 recipient reads; fixed ADR-021 grants do not grant source access."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated, Literal, Self
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from fincopilot_financial_domain.money import Money
from pydantic import Field, field_validator, model_validator
from sqlalchemy.exc import DBAPIError

from fincopilot_api import attribution
from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1/business-projections",
    tags=["limited-business-disclosure"],
    responses={status: {"model": ErrorEnvelope} for status in (401, 403, 404, 409, 422, 503)},
)


class BusinessProjection(ApiModel):
    id: UUID
    business_id: UUID
    amount_minor: str = Field(pattern=r"^(?:0|-?[1-9][0-9]*)$", min_length=1, max_length=20)
    currency: Literal["USD", "EUR"]
    currency_exponent: Literal[2]
    date: date
    merchant: str | None = Field(max_length=255)
    purpose: Literal["business"]

    @field_validator("currency_exponent", mode="before")
    @classmethod
    def exact_exponent(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("Integer currency exponent required")
        return value

    @model_validator(mode="after")
    def exact_money(self) -> Self:
        Money(int(self.amount_minor), self.currency, self.currency_exponent)
        return self


class BusinessProjectionPage(ApiModel):
    items: list[BusinessProjection]
    next_offset: int | None


@asynccontextmanager
async def recipient_operation(
    request: Request,
    principal: CurrentUser,
    tenant: UUID,
) -> AsyncIterator[VerifiedTenantTransaction]:
    try:
        # Intentionally no source-Owner resolve_scope or identity substitution.
        async with browser_tenant_transaction(request, principal, tenant) as context:
            yield context
    except DBAPIError as error:
        code = getattr(error.orig, "sqlstate", None)
        if code == "42501":
            raise HTTPException(404) from None
        if code == "40001":
            raise HTTPException(409) from None
        raise


@router.get(
    "", response_model=BusinessProjectionPage, operation_id="list_visible_business_projections"
)
async def listing(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    business_id: UUID,
    limit: Annotated[int, Query(ge=1, le=25)] = 25,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> BusinessProjectionPage:
    async with recipient_operation(request, principal, tenant) as context:
        rows = await attribution.projections(context, business_id, limit + 1, offset)
        return BusinessProjectionPage(
            items=[BusinessProjection.model_validate(row) for row in rows[:limit]],
            next_offset=offset + limit if len(rows) > limit and offset + limit <= 10000 else None,
        )


@router.get(
    "/{projection_id}",
    response_model=BusinessProjection,
    operation_id="read_visible_business_projection",
)
async def reading(
    request: Request,
    principal: CurrentUser,
    tenant: SelectedTenant,
    projection_id: UUID,
) -> BusinessProjection:
    async with recipient_operation(request, principal, tenant) as context:
        return BusinessProjection.model_validate(
            await attribution.projection(context, projection_id)
        )
