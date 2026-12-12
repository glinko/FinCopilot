"""Approved identity/enrollment contracts; descriptors never grant admission or finance."""

from datetime import datetime, timedelta
from typing import Literal, Protocol, Self
from uuid import UUID

from pydantic import ConfigDict, Field, SecretStr, StrictBool, model_validator

from fincopilot_api.contracts import ApiModel, UtcDatetime

IdentityMethod = Literal[
    "username_password", "email_password", "phone", "google", "apple", "facebook"
]
EvidenceLevel = Literal["L0", "L1", "L2", "L3"]
ReadinessState = Literal["verified", "not_configured", "compatibility_unverified", "unsupported"]
EnrollmentMode = Literal["closed", "invite_only", "approval_required", "open_customer"]
DeliveryMode = Literal["capture", "real"]
DeliveryPurpose = Literal[
    "email_verification",
    "password_recovery",
    "phone_verification",
    "phone_recovery",
    "contact_change",
    "tenant_invitation",
    "first_admin_invitation",
    "security_notice",
]
ManagementCapability = Literal[
    "registry_read", "tenant_lifecycle", "first_admin_bootstrap", "configuration_publish"
]
ManagementScopeKind = Literal["platform", "tenant"]


class IdentityMethodReadiness(ApiModel):
    """Evidence scope is explicit; a contract fixture is not a hosted-provider pass."""

    method: IdentityMethod
    level: EvidenceLevel
    state: ReadinessState
    evidence_ref: str | None = Field(default=None, pattern=r"^[A-Za-z0-9._:/-]{1,160}$")

    @model_validator(mode="after")
    def attributed_evidence(self) -> Self:
        if self.state in {"verified", "unsupported"} and self.evidence_ref is None:
            raise ValueError("Observed readiness requires scoped evidence")
        return self


class EnrollmentPolicy(ApiModel):
    tenant_id: UUID
    revision: int = Field(ge=1, le=2147483647, strict=True)
    mode: EnrollmentMode = "invite_only"
    published: StrictBool = False


class BoundAuthIntent(ApiModel):
    """Internal server-bound proposal; no caller-selected issuer, callback or new OTP."""

    id: UUID
    tenant_id: UUID
    policy_revision: int = Field(ge=1, le=2147483647, strict=True)
    attempt_id: UUID
    method: IdentityMethod
    browser_binding: str = Field(pattern=r"^[a-f0-9]{64}$", repr=False)
    issued_at: UtcDatetime
    expires_at: UtcDatetime

    @model_validator(mode="after")
    def bounded_lifetime(self) -> Self:
        if not timedelta(0) < self.expires_at - self.issued_at <= timedelta(minutes=10):
            raise ValueError("Invalid authentication intent lifetime")
        return self

    def is_current(self, policy: EnrollmentPolicy, browser_binding: str, *, now: datetime) -> bool:
        # This checks only the intent binding, never verification or join authority.
        import hmac

        return (
            now.tzinfo is not None
            and policy.published
            and policy.mode != "closed"
            and policy.tenant_id == self.tenant_id
            and policy.revision == self.policy_revision
            and self.issued_at <= now < self.expires_at
            and len(browser_binding) == 64
            and all(character in "0123456789abcdef" for character in browser_binding)
            and hmac.compare_digest(self.browser_binding, browser_binding)
        )


class DeliveryRequest(ApiModel):
    """Minimized metadata. Actual address and action secrets use a separate private port."""

    request_id: UUID
    tenant_id: UUID
    run_id: UUID
    attempt_id: UUID
    recipient_ref: UUID
    purpose: DeliveryPurpose
    template_revision: int = Field(default=1, ge=1, le=2147483647, strict=True)
    mode: DeliveryMode
    idempotency_key: UUID
    issued_at: UtcDatetime
    expires_at: UtcDatetime

    @model_validator(mode="after")
    def bounded_lifetime(self) -> Self:
        if not timedelta(0) < self.expires_at - self.issued_at <= timedelta(minutes=10):
            raise ValueError("Invalid delivery capture lifetime")
        return self


class DeliveryResult(ApiModel):
    request_id: UUID
    mode: DeliveryMode
    outcome: Literal["captured", "accepted", "rejected", "rate_limited", "unknown", "unavailable"]
    retry_after_seconds: int | None = Field(default=None, ge=1, le=3600, strict=True)

    @model_validator(mode="after")
    def truthful_mode(self) -> Self:
        if (self.mode == "real" and self.outcome == "captured") or (
            self.mode == "capture" and self.outcome == "accepted"
        ):
            raise ValueError("Delivery result contradicts its mode")
        if self.retry_after_seconds is not None and self.outcome not in {
            "rate_limited",
            "unknown",
            "unavailable",
        }:
            raise ValueError("Retry interval requires a retryable outcome")
        return self


class DeliveryPort(Protocol):
    async def send(
        self, request: DeliveryRequest, *, recipient: SecretStr, content: SecretStr
    ) -> DeliveryResult: ...


class DeliveryUnavailable(Exception):
    pass


def select_delivery_port(
    mode: DeliveryMode, *, capture: DeliveryPort | None, real: DeliveryPort | None
) -> DeliveryPort:
    selected = capture if mode == "capture" else real if mode == "real" else None
    if selected is None:
        raise DeliveryUnavailable("Selected delivery adapter is unavailable")
    return selected


def validate_delivery_result(request: DeliveryRequest, result: DeliveryResult) -> None:
    if request.request_id != result.request_id or request.mode != result.mode:
        raise DeliveryUnavailable("Delivery result does not match its attempt")


class ManagementScope(ApiModel):
    model_config = ConfigDict(frozen=True)

    capability: ManagementCapability
    scope_kind: ManagementScopeKind
    tenant_id: UUID | None = None

    @model_validator(mode="after")
    def exact_scope(self) -> Self:
        if (self.scope_kind == "platform") != (self.tenant_id is None):
            raise ValueError("Management scope requires an exact target")
        return self


class ManagementProof(ManagementScope):
    """Current metadata, not a bearer credential or financial TenantScope."""

    grant_id: UUID
    revision: int = Field(ge=1, le=2147483647, strict=True)
