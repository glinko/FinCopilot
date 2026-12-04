"""Closed Phase0 consent policy and sanitized public permission receipts."""
from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fincopilot_api import privacy
from fincopilot_api.privacy import POLICY_VERSION, Consent, database_error, validate_grant
from fincopilot_api.tenancy import TenantAccessDenied
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from pydantic import ValidationError
from sqlalchemy.exc import DBAPIError


@pytest.mark.parametrize("purpose", ["financial_data", "synthetic_demo"])
def test_only_explicit_synthetic_policy_purposes_are_supported(purpose):
    assert POLICY_VERSION == "phase0-synthetic-v1"
    validate_grant(purpose, POLICY_VERSION)


@pytest.mark.parametrize("purpose,version", [
    ("external_ai", "phase0-synthetic-v1"),
    ("money_movement", "phase0-synthetic-v1"),
    ("financial_data", "unknown"),
    ("financial_data", ""),
    (None, "phase0-synthetic-v1"),
    ("financial_data", None),
])
def test_unknown_purposes_and_policy_versions_fail_closed(purpose, version):
    with pytest.raises(FinancialValidation):
        validate_grant(purpose, version)


def receipt():
    return {"tenant_id": uuid4(), "id": uuid4(), "workspace_id": uuid4(),
        "purpose": "financial_data", "policy_version": POLICY_VERSION,
        "revision": 1, "granted_at": datetime(2026, 12, 4, tzinfo=UTC), "revoked_at": None}


def test_public_consent_receipt_contains_no_grantor_or_financial_payload():
    fields = receipt()
    encoded = Consent.model_validate(fields).model_dump(mode="json")
    assert set(encoded) == set(fields)
    assert encoded["revoked_at"] is None and encoded["revision"] == 1
    assert encoded["granted_at"].endswith("Z")
    for forbidden in ("grantor_user_id", "account_number", "amount_minor", "raw_payload"):
        with pytest.raises(ValidationError):
            Consent.model_validate({**fields, forbidden: "synthetic-private"})


@pytest.mark.parametrize("state,expected", [
    ("42501", FinancialAccessDenied), ("55P03", FinancialConflict),
    ("57014", FinancialConflict), ("23514", FinancialValidation),
    (None, FinancialValidation),
])
def test_database_failure_mapping_never_exposes_tokens_amounts_or_sql(state, expected):
    private = "synthetic-token-amount-9007199254740993"
    original = RuntimeError(private)
    original.sqlstate = state
    error = DBAPIError("SELECT " + private, {"payload": private}, original, hide_parameters=True)
    public = database_error(error)
    assert isinstance(public, expected)
    assert private not in str(public)
    assert "SELECT" not in str(public) and "payload" not in str(public)


@pytest.mark.parametrize("limit,offset", [(0, 0), (101, 0), (True, 0), (50, -1), (50, 10001), (50, False)])
async def test_invalid_pagination_is_rejected_before_any_database_read(limit, offset):
    class NoDatabase:
        async def execute(self, *args, **kwargs):
            pytest.fail("Invalid pagination reached the database")
    context = SimpleNamespace(scope=object(), require_scope=lambda _: None, session=NoDatabase())
    with pytest.raises(FinancialValidation):
        await privacy.list_consents(context, limit=limit, offset=offset)


@pytest.mark.parametrize("operation", ["list", "grant", "revoke", "require"])
async def test_expired_context_is_rejected_before_grant_read_or_revocation(operation):
    def expired(_):
        raise TenantAccessDenied("synthetic-private-expired-context")
    context = SimpleNamespace(scope=object(), require_scope=expired)
    with pytest.raises(FinancialAccessDenied) as error:
        if operation == "list":
            await privacy.list_consents(context)
        elif operation == "grant":
            await privacy.grant(context, uuid4(), "financial_data", POLICY_VERSION)
        elif operation == "revoke":
            await privacy.revoke(context, uuid4())
        else:
            await privacy.require_consent(context, uuid4())
    assert "synthetic-private" not in str(error.value)
