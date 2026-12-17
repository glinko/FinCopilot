"""Strict, non-enumerating isolated tenant invitation contracts."""

import secrets
from uuid import uuid4

import pytest
from fincopilot_api.organization_invitation_routes import (
    AcceptOrganizationInvitation,
    CapturedOrganizationInvitation,
    ChangeOrganizationInvitation,
    IssueOrganizationInvitation,
    _digest,
    _token,
)
from pydantic import SecretStr, ValidationError


@pytest.mark.parametrize("subject", ["", " ", "a b", "bad\n", "x" * 256, None, True, 123])
def test_invalid_subject(subject):
    with pytest.raises(ValidationError):
        IssueOrganizationInvitation.model_validate(
            {"action": "issue", "request_id": uuid4(), "recipient_subject": subject}
        )


@pytest.mark.parametrize(
    "field", ["tenant_id", "role", "token", "nonce", "digest", "workspace_id", "email"]
)
def test_sender_cannot_provide_control_fields(field):
    body = dict(action="issue", request_id=uuid4(), recipient_subject="synthetic-actor")
    with pytest.raises(ValidationError):
        IssueOrganizationInvitation.model_validate({**body, field: "fake"})


@pytest.mark.parametrize("revision", [0, -1, "1", True, 1.25, 2147483648])
def test_invalid_change_revision(revision):
    with pytest.raises(ValidationError):
        ChangeOrganizationInvitation.model_validate(
            {
                "action": "resend",
                "request_id": uuid4(),
                "invitation_id": uuid4(),
                "expected_revision": revision,
            }
        )


@pytest.mark.parametrize("token", ["short", "G" * 64, "0" * 63, "0" * 65, None, False])
def test_reject_malformed_capture(token):
    with pytest.raises(ValidationError):
        AcceptOrganizationInvitation.model_validate(
            {"tenant_id": uuid4(), "invitation_id": uuid4(), "token": token}
        )


def test_capture_is_domain_bound_and_not_rendered_in_model_reprs():
    key = SecretStr(secrets.token_hex(32))
    tenant = uuid4()
    nonce = secrets.token_hex(32)
    token = _token(key, tenant, nonce)
    assert _token(key, tenant, nonce) == token
    assert _digest(token) != token
    assert _token(key, uuid4(), nonce) != token
    assert _token(key, tenant, secrets.token_hex(32)) != token
    assert _token(SecretStr(secrets.token_hex(32)), tenant, nonce) != token
    values = dict(tenant_id=tenant, invitation_id=uuid4(), token=token)
    assert token not in repr(AcceptOrganizationInvitation.model_validate(values))
    assert token not in repr(
        CapturedOrganizationInvitation.model_validate(
            {**values, "display_name": "Synthetic", "expires_at": "2026-12-19T00:00:00Z"}
        )
    )
