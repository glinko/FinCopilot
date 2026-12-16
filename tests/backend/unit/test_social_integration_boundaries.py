"""P2-45/46/47 preparation. Test existing BFF boundaries, never emulate a verified adapter."""

from uuid import uuid4

import pytest
from fincopilot_api.customer_enrollment import EnrollmentUnavailable
from fincopilot_api.identity import Principal
from fincopilot_api.oidc import OIDC, AuthenticationFailure
from fincopilot_api.public_brand import PublicBrandView
from pydantic import ValidationError
from test_customer_enrollment_contracts import Session, binding, service
from test_identity import provider, token
from test_identity import signing as signing
from test_public_brand_contracts import public

METHODS = ("google", "apple", "facebook")


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("purpose", ["login", "register"])
def test_unreleased_method_is_neither_a_public_switch_nor_an_auth_binding(method, purpose):
    method_view = {"method": method, "level": "L1", "state": "not_configured"}
    assert PublicBrandView.model_validate(public(methods=[method_view])).methods[0].method == method
    with pytest.raises(ValidationError):
        PublicBrandView.model_validate(public(methods=[{**method_view, "state": "verified"}]))
    with pytest.raises(ValidationError):
        binding(method=method, purpose=purpose)


@pytest.mark.parametrize(
    "issuer,subject",
    [
        ("https://accounts.google.com", "0009007199254740993"),
        ("https://appleid.apple.com", "000042.opaque-fixture.0001"),
    ],
)
async def test_even_a_trusted_test_signature_does_not_make_an_upstream_issuer_local(
    settings, signing, issuer, subject
):
    # Isolate issuer validation by keeping the local signing key and audience.
    oidc = OIDC(settings, provider(settings, signing, []))
    try:
        with pytest.raises(AuthenticationFailure):
            await oidc.access(token(signing, settings, iss=issuer, sub=subject))
    finally:
        await oidc.close()


async def test_facebook_opaque_credential_is_not_a_bff_bearer(settings, signing):
    requests = []
    oidc = OIDC(settings, provider(settings, signing, requests))
    try:
        with pytest.raises(AuthenticationFailure):
            await oidc.access("synthetic-opaque-provider-value")
        assert not requests
    finally:
        await oidc.close()


@pytest.mark.parametrize(
    "hints",
    [
        {"hd": "organization.invalid", "email": "same@example.invalid", "email_verified": False},
        {"is_private_email": "true", "email_verified": "true", "email": "relay@example.invalid"},
        {"id": "0009007199254740993", "granted_scopes": ["public_profile"]},
        {},
    ],
    ids=["hosted-domain", "relay-hint", "partial-permissions", "repeat-no-contact"],
)
async def test_provider_hints_cannot_replace_current_verified_local_contact(
    settings, signing, hints
):
    # These are ignored hints on a *local* token, never upstream verification.
    oidc = OIDC(settings, provider(settings, signing, []))
    try:
        identity = await oidc.access(token(signing, settings, **hints))
        assert identity.subject == "synthetic-subject" and identity.email is None
        principal = Principal(id=uuid4(), email="same@example.invalid")
        database = Session()
        with pytest.raises(EnrollmentUnavailable):
            await service().status(database, principal, identity, binding())
        database.execute.assert_not_called()
        database.scalar.assert_not_called()
    finally:
        await oidc.close()


async def test_equal_verified_contacts_do_not_collapse_distinct_local_subjects(settings, signing):
    oidc = OIDC(settings, provider(settings, signing, []))
    try:
        first, second = [
            await oidc.access(
                token(
                    signing,
                    settings,
                    sub=subject,
                    email="same@example.invalid",
                    email_verified=True,
                )
            )
            for subject in ("local-one", "local-two")
        ]
        assert first.email == second.email == "same@example.invalid"
        assert (first.issuer, first.subject) != (second.issuer, second.subject)
    finally:
        await oidc.close()
