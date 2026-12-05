"""Owner-scoped synthetic demo commands behind the existing BFF transaction."""

from datetime import date
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from pydantic import Field
from sqlalchemy import text

from fincopilot_api.browser_tenants import browser_tenant_transaction
from fincopilot_api.contracts import ApiModel, ErrorEnvelope
from fincopilot_api.identity import Principal
from fincopilot_api.sessions import require_principal
from fincopilot_api.synthetic.contracts import PERSONA_KEYS, DatasetConfig
from fincopilot_api.synthetic.service import DemoReceipt, activate, reset
from fincopilot_api.workspace_routes import SelectedTenant

router = APIRouter(
    prefix="/api/v1/demo",
    tags=["synthetic-demo"],
    responses={code: {"model": ErrorEnvelope} for code in (400, 401, 403, 404, 409, 422, 500, 503)},
)
CurrentUser = Annotated[Principal, Depends(require_principal)]


class DemoConfig(ApiModel):
    consent_version: Literal["phase0-synthetic-v1"]
    persona: Literal[
        "salaried",
        "family",
        "freelancer",
        "small_business",
        "financial_stress",
        "multiple_businesses",
    ]
    months: int = Field(ge=1, le=24, strict=True)
    seed: int = Field(ge=0, le=2147483647, strict=True)
    reference_date: date
    version: Literal["synthetic-v1"] = "synthetic-v1"
    income_minor: int = Field(default=400000, ge=1000, le=10000000, strict=True)
    expense_minor: int = Field(default=200000, ge=1000, le=10000000, strict=True)

    def domain(self) -> DatasetConfig:
        return DatasetConfig(**self.model_dump(exclude={"consent_version"}))


class DemoReset(ApiModel):
    dataset_id: UUID


class DemoCurrent(ApiModel):
    dataset_id: UUID | None


class DemoProfile(ApiModel):
    key: Literal[
        "salaried",
        "family",
        "freelancer",
        "small_business",
        "financial_stress",
        "multiple_businesses",
    ]
    label: str


PROFILE_LABELS = (
    "Salaried",
    "Family",
    "Freelancer",
    "Small business",
    "Financial stress",
    "Multiple businesses",
)


@router.get(
    "/profiles", response_model=list[DemoProfile], operation_id="list_synthetic_demo_profiles"
)
async def profiles(
    request: Request, principal: CurrentUser, tenant: SelectedTenant
) -> list[DemoProfile]:
    async with browser_tenant_transaction(request, principal, tenant):
        return [
            DemoProfile.model_validate({"key": key, "label": label})
            for key, label in zip(PERSONA_KEYS, PROFILE_LABELS, strict=True)
        ]


@router.get("/current", response_model=DemoCurrent, operation_id="get_current_synthetic_demo")
async def current(request: Request, principal: CurrentUser, tenant: SelectedTenant) -> DemoCurrent:
    async with browser_tenant_transaction(request, principal, tenant) as context:
        identity = (
            await context.session.execute(
                text(
                    "SELECT id FROM app.demo_datasets WHERE tenant_id=:tenant AND owner_user_id=:owner AND status='active'"
                ),
                {"tenant": context.scope.tenant_id, "owner": context.scope.user_id},
            )
        ).scalar_one_or_none()
        return DemoCurrent(dataset_id=identity)


@router.post("/activate", response_model=DemoReceipt, operation_id="activate_synthetic_demo")
async def activation(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: DemoConfig
) -> DemoReceipt:
    try:
        config = value.domain()
        async with browser_tenant_transaction(request, principal, tenant) as context:
            return await activate(
                context, config, request.app.state.settings.instance_id, value.consent_version
            )
    except FinancialAccessDenied:
        raise HTTPException(404) from None
    except FinancialConflict:
        raise HTTPException(409) from None
    except (FinancialValidation, ValueError):
        raise HTTPException(422) from None


@router.post(
    "/reset", status_code=204, response_class=Response, operation_id="reset_synthetic_demo"
)
async def resetting(
    request: Request, principal: CurrentUser, tenant: SelectedTenant, value: DemoReset
) -> Response:
    try:
        async with browser_tenant_transaction(request, principal, tenant) as context:
            await reset(context, value.dataset_id, request.app.state.settings.instance_id)
        return Response(status_code=204)
    except FinancialAccessDenied:
        raise HTTPException(404) from None
    except FinancialConflict:
        raise HTTPException(409) from None
    except FinancialValidation:
        raise HTTPException(422) from None
