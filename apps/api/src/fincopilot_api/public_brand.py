"""Published allowlist and private authentication descriptors, never admission."""

import json
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BeforeValidator,
    ConfigDict,
    Field,
    StrictBool,
    ValidationError,
    model_validator,
)
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from fincopilot_api.contracts import ApiModel
from fincopilot_api.identity_enrollment import EnrollmentMode, IdentityMethod
from fincopilot_api.platform_management import ManagementDenied, VerifiedManagementTransaction
from fincopilot_api.tenancy import BrandSettings

Slug = Annotated[str, Field(pattern=r"^[a-z][a-z0-9-]{0,62}$")]
Revision = Annotated[int, Field(strict=True, ge=1, le=2147483647)]
Purpose = Literal["login", "register"]


def logo_revision(value: object) -> object:
    if type(value) is not int or value != 1:
        raise ValueError("Unknown immutable logo revision")
    return value


LogoRevision = Annotated[Literal[1], BeforeValidator(logo_revision)]


class BrandUnavailable(Exception):
    pass


class BrandChanged(Exception):
    pass


def contrast(first: str, second: str) -> float:
    def luminance(color: str) -> float:
        parts = [int(color[index : index + 2], 16) / 255 for index in (1, 3, 5)]
        linear = [
            part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts
        ]
        return sum(part * weight for part, weight in zip(linear, (0.2126, 0.7152, 0.0722)))

    a, b = sorted((luminance(first), luminance(second)))
    return (b + 0.05) / (a + 0.05)


class PublicBrandPayload(BrandSettings):
    logo_asset: Literal["orbit"] = "orbit"
    logo_revision: LogoRevision = 1
    terms_path: Literal["/terms"] = "/terms"
    privacy_path: Literal["/privacy"] = "/privacy"
    support_path: Literal["/support"] = "/support"
    enrollment_mode: EnrollmentMode = "invite_only"
    allowed_methods: tuple[IdentityMethod, ...] = Field(min_length=1, max_length=6)

    @model_validator(mode="after")
    def safe_tokens_and_methods(self) -> "PublicBrandPayload":
        if len(set(self.allowed_methods)) != len(self.allowed_methods):
            raise ValueError("Duplicate authentication method")
        if (
            contrast(self.text_color, self.canvas_color) < 4.5
            or contrast(self.accent_color, self.canvas_color) < 4.5
        ):
            raise ValueError("Public brand requires readable contrast")
        return self


class BrandPublish(ApiModel):
    expected_revision: int = Field(strict=True, ge=0, le=2147483646)
    request_id: UUID
    published: StrictBool
    payload: PublicBrandPayload


class PublishedMethod(ApiModel):
    method: IdentityMethod
    level: Literal["L1"]
    state: Literal["verified", "not_configured", "compatibility_unverified"]


class PublicBrandView(ApiModel):
    slug: Slug
    revision: Revision
    policy_revision: Revision
    display_name: str
    logo_asset: Literal["orbit"]
    logo_revision: LogoRevision = 1
    accent_color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    canvas_color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    text_color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    terms_path: Literal["/terms"]
    privacy_path: Literal["/privacy"]
    support_path: Literal["/support"]
    enrollment_mode: EnrollmentMode
    methods: tuple[PublishedMethod, ...] = Field(min_length=1, max_length=6)

    @model_validator(mode="after")
    def public_contract(self) -> "PublicBrandView":
        PublicBrandPayload.model_validate(
            {
                **self.model_dump(exclude={"slug", "revision", "policy_revision", "methods"}),
                "allowed_methods": [method.method for method in self.methods],
            }
        )
        if self.policy_revision != self.revision:
            raise ValueError("Publication and policy revision differ")
        for method in self.methods:
            expected = (
                "verified"
                if method.method == "username_password"
                else "compatibility_unverified"
                if method.method == "email_password"
                else "not_configured"
            )
            if method.state != expected:
                raise ValueError("Unreleased authentication method")
        return self


class PublicationView(ApiModel):
    tenant_id: UUID
    revision: Revision
    policy_revision: Revision
    published: StrictBool
    payload: PublicBrandPayload

    @model_validator(mode="after")
    def current_policy(self) -> "PublicationView":
        if self.policy_revision != self.revision:
            raise ValueError("Publication and policy revision differ")
        return self


class AuthBrandBinding(ApiModel):
    """Backend-only state descriptor. It verifies neither identity nor membership."""

    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    slug: Slug
    tenant_id: UUID
    tenant_version: Revision
    publication_revision: Revision
    policy_revision: Revision
    enrollment_mode: EnrollmentMode
    method: IdentityMethod
    purpose: Purpose

    @model_validator(mode="after")
    def supported_binding(self) -> "AuthBrandBinding":
        if self.policy_revision != self.publication_revision or self.method != "username_password":
            raise ValueError("Authentication method unavailable")
        if self.purpose == "register" and self.enrollment_mode == "closed":
            raise ValueError("Registration closed")
        return self


def require_publisher(context: VerifiedManagementTransaction, tenant_id: UUID) -> None:
    context.require_scope(context.proof)
    if (context.proof.capability, context.proof.scope_kind, context.proof.tenant_id) != (
        "configuration_publish",
        "tenant",
        tenant_id,
    ):
        raise ManagementDenied("Publication authority unavailable")


async def public_read(session: AsyncSession, slug: str) -> PublicBrandView:
    value = await session.scalar(text("SELECT app.public_brand_read(:slug)"), {"slug": slug})
    try:
        return PublicBrandView.model_validate(value)
    except ValidationError:
        raise BrandUnavailable("Public entry unavailable") from None


async def current_publication(
    context: VerifiedManagementTransaction, tenant_id: UUID
) -> PublicationView | None:
    require_publisher(context, tenant_id)
    value = await context.session.scalar(
        text("SELECT app.public_brand_manage_read(:tenant)"), {"tenant": tenant_id}
    )
    return None if value is None else PublicationView.model_validate(value)


async def publish(
    context: VerifiedManagementTransaction, tenant_id: UUID, value: BrandPublish
) -> PublicationView:
    require_publisher(context, tenant_id)
    # Revalidate copied model instances before any SQL mutation.
    value = BrandPublish.model_validate(value.model_dump())
    result = await context.session.scalar(
        text(
            "SELECT app.public_brand_publish(:tenant,:expected,:request,:published,CAST(:payload AS jsonb))"
        ),
        {
            "tenant": tenant_id,
            "expected": value.expected_revision,
            "request": value.request_id,
            "published": value.published,
            "payload": json.dumps(value.payload.model_dump(mode="json")),
        },
    )
    return PublicationView.model_validate(result)


async def resolve_auth_binding(
    session: AsyncSession, slug: str, method: IdentityMethod, purpose: Purpose
) -> AuthBrandBinding:
    if not session.in_transaction():
        raise BrandUnavailable("Authentication entry unavailable")
    try:
        value = await session.scalar(
            text("SELECT app.public_brand_auth_resolve(:slug,:method,:purpose)"),
            {"slug": slug, "method": method, "purpose": purpose},
        )
    except DBAPIError as error:
        state = getattr(error.orig, "sqlstate", None)
        if state in {"42501", "23514", "22P02"}:
            raise BrandUnavailable("Authentication entry unavailable") from None
        if state in {"40001", "40P01"}:
            raise BrandChanged("Authentication entry changed") from None
        raise
    try:
        return AuthBrandBinding.model_validate(value)
    except ValidationError:
        raise BrandUnavailable("Authentication entry unavailable") from None


async def revalidate_auth_binding(session: AsyncSession, expected: AuthBrandBinding) -> None:
    expected = AuthBrandBinding.model_validate(expected.model_dump())
    if (
        await resolve_auth_binding(session, expected.slug, expected.method, expected.purpose)
        != expected
    ):
        raise BrandChanged("Authentication entry changed")
