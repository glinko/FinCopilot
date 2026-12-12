"""Approved L0 identity/intent/delivery contracts, without claiming a live adapter."""

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fincopilot_api.identity_enrollment import (
    BoundAuthIntent,
    DeliveryRequest,
    DeliveryResult,
    DeliveryUnavailable,
    EnrollmentPolicy,
    IdentityMethodReadiness,
    ManagementProof,
    ManagementScope,
    select_delivery_port,
    validate_delivery_result,
)
from pydantic import SecretStr, ValidationError

NOW = datetime(2026, 12, 12, 12, tzinfo=timezone.utc)


def policy(**values):
    return EnrollmentPolicy(tenant_id=uuid4(), revision=1, **values)


def intent(current, **values):
    return BoundAuthIntent.model_validate(
        {
            "id": uuid4(),
            "tenant_id": current.tenant_id,
            "policy_revision": current.revision,
            "attempt_id": uuid4(),
            "method": "email_password",
            "browser_binding": "a" * 64,
            "issued_at": NOW,
            "expires_at": NOW + timedelta(minutes=5),
            **values,
        }
    )


def delivery(**values):
    return DeliveryRequest.model_validate(
        {
            "request_id": uuid4(),
            "tenant_id": uuid4(),
            "run_id": uuid4(),
            "attempt_id": uuid4(),
            "recipient_ref": uuid4(),
            "purpose": "email_verification",
            "mode": "capture",
            "idempotency_key": uuid4(),
            "issued_at": NOW,
            "expires_at": NOW + timedelta(minutes=5),
            **values,
        }
    )


@pytest.mark.parametrize("state", ["verified", "unsupported"])
def test_observed_readiness_requires_attributed_level_specific_evidence(state):
    with pytest.raises(ValidationError):
        IdentityMethodReadiness(method="phone", level="L1", state=state)
    actual = IdentityMethodReadiness(
        method="phone", level="L1", state=state, evidence_ref="owned/reconciliation.json"
    )
    assert actual.level == "L1" and actual.evidence_ref == "owned/reconciliation.json"
    assert (
        IdentityMethodReadiness(method="apple", level="L2", state="not_configured").state
        != "verified"
    )


def test_default_enrollment_is_unpublished_invite_only_and_intent_is_only_a_binding():
    current = policy()
    captured = intent(current)
    assert current.mode == "invite_only" and current.published is False
    assert captured.is_current(current, "a" * 64, now=NOW) is False
    published = current.model_copy(update={"published": True})
    assert captured.is_current(published, "a" * 64, now=NOW)
    assert set(current.model_dump()) == {"tenant_id", "revision", "mode", "published"}
    # A valid intent does not carry a new member, role, consent or bank grant.
    assert (
        not {"role", "verified_contact", "financial_consent", "membership"}
        & captured.model_dump().keys()
    )


def test_intent_checks_exact_tenant_policy_browser_lifetime_and_closed_policy():
    current = policy(published=True)
    captured = intent(current)
    assert captured.is_current(current, "a" * 64, now=NOW)
    for changed in (
        current.model_copy(update={"tenant_id": uuid4()}),
        current.model_copy(update={"revision": 2}),
        current.model_copy(update={"published": False}),
        current.model_copy(update={"mode": "closed"}),
    ):
        assert captured.is_current(changed, "a" * 64, now=NOW) is False
    assert captured.is_current(current, "b" * 64, now=NOW) is False
    assert captured.is_current(current, "a" * 64, now=NOW - timedelta(microseconds=1)) is False
    assert captured.is_current(current, "a" * 64, now=captured.expires_at) is False
    assert captured.is_current(current, "a" * 64, now=NOW.replace(tzinfo=None)) is False


@pytest.mark.parametrize("seconds", [0, -1, 601])
def test_intent_and_delivery_reject_nonpositive_or_unbounded_lifetime(seconds):
    with pytest.raises(ValidationError):
        intent(policy(), expires_at=NOW + timedelta(seconds=seconds))
    with pytest.raises(ValidationError):
        delivery(expires_at=NOW + timedelta(seconds=seconds))


@pytest.mark.parametrize(
    "extra",
    [
        {"issuer": "https://other.example.invalid"},
        {"callback": "https://other.example.invalid/callback"},
        {"role": "tenant_admin"},
        {"financial_consent": True},
    ],
)
def test_untrusted_intent_cannot_select_issuer_callback_or_authority(extra):
    with pytest.raises(ValidationError):
        intent(policy(), **extra)


@pytest.mark.parametrize(
    "extra",
    [
        {"recipient": "synthetic@example.invalid"},
        {"otp": "synthetic-private-code"},
        {"action_url": "https://example.invalid/private-token"},
        {"provider_token": "synthetic-private-token"},
    ],
)
def test_delivery_metadata_rejects_contacts_codes_and_action_secrets(extra):
    with pytest.raises(ValidationError) as error:
        delivery(**extra)
    assert "synthetic-private" not in str(error.value)


@pytest.mark.parametrize(
    ("mode", "outcome", "retry"),
    [
        ("real", "captured", None),
        ("capture", "accepted", None),
        ("real", "accepted", 1),
        ("capture", "captured", 1),
    ],
)
def test_delivery_outcome_never_invents_capture_real_acceptance_or_retry(mode, outcome, retry):
    with pytest.raises(ValidationError):
        DeliveryResult(request_id=uuid4(), mode=mode, outcome=outcome, retry_after_seconds=retry)


async def test_delivery_adapter_is_explicit_and_real_failure_never_selects_capture():
    class Port:
        def __init__(self, *, failing=False):
            self.calls = 0
            self.failing = failing

        async def send(self, request, *, recipient, content):
            self.calls += 1
            assert isinstance(recipient, SecretStr) and isinstance(content, SecretStr)
            if self.failing:
                raise DeliveryUnavailable("Owned adapter unavailable")
            return DeliveryResult(
                request_id=request.request_id, mode=request.mode, outcome="captured"
            )

    capture, real = Port(), Port(failing=True)
    assert select_delivery_port("capture", capture=capture, real=real) is capture
    with pytest.raises(DeliveryUnavailable):
        select_delivery_port("real", capture=capture, real=None)
    with pytest.raises(DeliveryUnavailable):
        await select_delivery_port("real", capture=capture, real=real).send(
            delivery(mode="real"),
            recipient=SecretStr("synthetic@example.invalid"),
            content=SecretStr("synthetic-private-code"),
        )
    assert real.calls == 1 and capture.calls == 0


@pytest.mark.parametrize("wrong", ["attempt", "mode"])
def test_delivery_result_must_match_its_actual_requested_attempt_and_mode(wrong):
    request = delivery()
    result = DeliveryResult(
        request_id=uuid4() if wrong == "attempt" else request.request_id,
        mode="real" if wrong == "mode" else "capture",
        outcome="unknown",
    )
    with pytest.raises(DeliveryUnavailable):
        validate_delivery_result(request, result)


def test_management_scope_is_exact_and_proof_is_not_a_tenant_or_financial_context():
    for capability in (
        "registry_read",
        "tenant_lifecycle",
        "first_admin_bootstrap",
        "configuration_publish",
    ):
        for kind, tenant in (("platform", None), ("tenant", uuid4())):
            scope = ManagementScope(capability=capability, scope_kind=kind, tenant_id=tenant)
            proof = ManagementProof(**scope.model_dump(), grant_id=uuid4(), revision=1)
            assert proof.capability == capability and proof.scope_kind == kind
            assert (
                not {"user_id", "membership_version", "accounts", "bank_consent"}
                & proof.model_dump().keys()
            )


@pytest.mark.parametrize(
    "changed",
    [
        {"scope_kind": "tenant", "tenant_id": None},
        {"scope_kind": "platform", "tenant_id": uuid4()},
        {"capability": "financial_read"},
        {"role": "platform_admin"},
        {"tenant_id": "private-invalid-tenant"},
    ],
)
def test_management_scope_rejects_wildcards_arbitrary_roles_and_bad_targets(changed):
    with pytest.raises(ValidationError):
        ManagementScope.model_validate(
            {"capability": "registry_read", "scope_kind": "platform", "tenant_id": None, **changed}
        )
