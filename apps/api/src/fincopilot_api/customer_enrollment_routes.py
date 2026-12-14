"""Explicit browser admission and selected-tenant administration, no public inbox."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import ValidationError
from sqlalchemy.exc import DBAPIError

from fincopilot_api import customer_enrollment as enrollment
from fincopilot_api.browser_tenants import authority, locked_session
from fincopilot_api.contracts import ErrorEnvelope
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.public_brand import AuthBrandBinding, BrandChanged, BrandUnavailable
from fincopilot_api.public_brand_routes import closed, generation
from fincopilot_api.tenant_member_routes import member_operation

router = APIRouter(
    tags=["customer-enrollment"],
    responses={code: {"model": ErrorEnvelope} for code in (400, 401, 404, 409, 422, 503)},
)


def service(request: Request) -> enrollment.EnrollmentService:
    value = getattr(request.app.state, "customer_enrollment", None)
    if not isinstance(value, enrollment.EnrollmentService):
        raise HTTPException(503)
    return value


def canonical(request: Request, response: Response, *, allow_offset: bool = False) -> None:
    authority(request)
    if request.query_params and (
        not allow_offset
        or set(request.query_params) != {"offset"}
        or len(request.query_params.getlist("offset")) != 1
    ):
        raise HTTPException(400)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"


@router.get(
    "/api/v1/customer-enrollment/documents",
    response_model=enrollment.EnrollmentDocuments,
    operation_id="read_customer_enrollment_documents",
)
async def documents(request: Request, response: Response) -> enrollment.EnrollmentDocuments:
    canonical(request, response)
    return enrollment.documents()


@router.get(
    "/api/v1/customer-enrollment/status",
    response_model=enrollment.EnrollmentView | None,
    operation_id="read_customer_enrollment_status",
)
async def status(
    request: Request, response: Response, principal: CurrentUser
) -> enrollment.EnrollmentView | None:
    canonical(request, response)
    selected = service(request)
    try:
        async with locked_session(request, principal) as locked:
            generation(request, locked.data)
            binding = AuthBrandBinding.model_validate(locked.data.get("auth_brand"))
            return await selected.status(
                locked.database, principal, request.state.auth_identity, binding
            )
    except enrollment.EnrollmentUnavailable:
        raise HTTPException(404) from None
    except ValidationError:
        raise HTTPException(404) from None
    except (DBAPIError, BrandChanged, BrandUnavailable) as error:
        raise closed(error) from None


@router.post(
    "/api/v1/customer-enrollment/join",
    response_model=enrollment.EnrollmentView,
    operation_id="join_customer_tenant",
)
async def join(
    request: Request, response: Response, principal: CurrentUser, value: enrollment.JoinRequest
) -> enrollment.EnrollmentView:
    canonical(request, response)
    selected = service(request)
    try:
        async with locked_session(request, principal) as locked:
            generation(request, locked.data)
            locked.store.check_csrf(request, locked.data)
            binding = AuthBrandBinding.model_validate(locked.data.get("auth_brand"))
            return await selected.join(
                locked.database, principal, request.state.auth_identity, binding, value
            )
    except enrollment.EnrollmentUnavailable:
        raise HTTPException(404) from None
    except ValidationError:
        raise HTTPException(404) from None
    except (DBAPIError, BrandChanged, BrandUnavailable) as error:
        raise closed(error) from None


@router.get(
    "/api/v1/tenants/{tenant_id}/customer-enrollment/requests",
    response_model=enrollment.ReviewPage,
    operation_id="list_customer_enrollment_requests",
)
async def requests(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant_id: UUID,
    offset: Annotated[int, Query(ge=0, le=10000)] = 0,
) -> enrollment.ReviewPage:
    canonical(request, response, allow_offset=True)
    async with member_operation(request, principal, tenant_id) as context:
        return await enrollment.review_page(context, offset=offset)


@router.post(
    "/api/v1/tenants/{tenant_id}/customer-enrollment/requests/{user_id}",
    response_model=enrollment.ReviewItem,
    operation_id="review_customer_enrollment_request",
)
async def review(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant_id: UUID,
    user_id: UUID,
    value: enrollment.ReviewDecision,
) -> enrollment.ReviewItem:
    canonical(request, response)
    async with member_operation(request, principal, tenant_id, write=True) as context:
        return await enrollment.review(context, user_id, value)


@router.post(
    "/api/v1/tenants/{tenant_id}/customer-enrollment/invitations",
    response_model=enrollment.InvitationView,
    operation_id="issue_customer_invitation",
)
async def invitation(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant_id: UUID,
    value: enrollment.InvitationIssue,
) -> enrollment.InvitationView:
    canonical(request, response)
    selected = service(request)
    try:
        async with member_operation(request, principal, tenant_id, write=True) as context:
            return await selected.issue_invitation(context, value)
    except enrollment.EnrollmentUnavailable:
        raise HTTPException(404) from None


@router.post(
    "/api/v1/tenants/{tenant_id}/customer-enrollment/invitations/{invitation_id}/revoke",
    response_model=enrollment.InvitationView,
    operation_id="revoke_customer_invitation",
)
async def revoke_invitation(
    request: Request,
    response: Response,
    principal: CurrentUser,
    tenant_id: UUID,
    invitation_id: UUID,
    value: enrollment.InvitationRevoke,
) -> enrollment.InvitationView:
    canonical(request, response)
    async with member_operation(request, principal, tenant_id, write=True) as context:
        return await enrollment.revoke_invitation(context, invitation_id, value)
