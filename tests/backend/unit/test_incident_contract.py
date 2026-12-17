"""No free text, identity, source truth, or naive reminder timestamps."""

from uuid import uuid4

import pytest
from fincopilot_api.incident_routes import IncidentChange
from pydantic import ValidationError


def body(**fields):
    return {
        "action": "acknowledge",
        "proof": "b" * 64,
        "expected_revision": 0,
        "tenant_id": str(uuid4()),
        "code": "tenant_availability",
        **fields,
    }


@pytest.mark.parametrize(
    "fields",
    [
        {"action": "repair"},
        {"action": "note", "note": "private@example.invalid"},
        {"action": "assign"},
        {"action": "remind", "due_at": "2026-12-17T00:00:00"},
        {"action": "remind", "due_at": 1840000000},
        {"action": "note", "note": "SELECT *"},
        {"action": "cancel", "due_at": "2026-12-17T00:00:00Z"},
        {"code": "restore_review"},
        {"tenant_id": None},
        {"expected_revision": False},
        {"proof": "not-a-proof"},
        {"source": "healthy"},
        {"actor_id": str(uuid4())},
        {"action": "start", "assignee_id": str(uuid4())},
    ],
)
def test_rejects_untrusted_evidence_and_wrong_scope(fields):
    with pytest.raises(ValidationError):
        IncidentChange.model_validate(body(**fields))


@pytest.mark.parametrize(
    "fields",
    [
        {"action": "remind", "due_at": "2026-12-17T08:00:00-05:00"},
        {"action": "note", "note": "reviewed"},
        {"action": "assign", "assignee_id": str(uuid4())},
        {"action": "resolve", "code": "restore_review", "tenant_id": None},
    ],
)
def test_valid_change_reaches_authorization_only(fields):
    command = IncidentChange.model_validate(body(**fields))
    assert command.action == fields["action"]
