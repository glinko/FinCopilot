from uuid import uuid4

import pytest
from fastapi import HTTPException
from fincopilot_api.authorization import (
    AuthorizedScope,
    TenantTransaction,
    authorize_source,
    permits,
)
from fincopilot_api.workspaces import WorkspaceCreate, WorkspacePatch
from pydantic import ValidationError


@pytest.mark.parametrize("value", [
    {"name": "", "type": "personal"}, {"name": "  ", "type": "personal"},
    {"name": "x\nsecret", "type": "business"}, {"name": "x"*101, "type": "business"},
    {"name": "x", "type": "unified"}, {"name": "x", "type": "personal", "role": "Owner"},
    {"name": "x", "type": "personal", "owner_user_id": str(uuid4())},
    {"name": "x", "type": "personal", "tenant_id": str(uuid4())},
    {"name": "x", "type": "personal", "business": {}},
    {"name": "x", "type": "business", "business": {"ein": "synthetic"}},
    {"name": "x", "type": "business", "business": {"verification_status": "verified"}},
])
def test_create_inputs_are_bounded_and_do_not_assign_roles(value):
    with pytest.raises(ValidationError):
        WorkspaceCreate.model_validate(value)


@pytest.mark.parametrize("value", [
    {"version": 1}, {"version": True, "name": "x"}, {"version": 1, "name": None},
    {"version": 1, "business": None}, {"version": 1, "type": "household"},
    {"version": 1, "role": "Admin"}, {"version": 1, "business": {}},
    {"version": 1, "business": {"entity_type": None}},
])
def test_patch_requires_changes_and_cannot_transfer_ownership(value):
    with pytest.raises(ValidationError):
        WorkspacePatch.model_validate(value)


def test_owner_only_matrix_unknown_actions_and_source_boundary():
    assert permits("Owner", "manage_settings")
    for role in ["Admin", "Member", "Accountant", "Viewer", "unknown"]:
        assert not permits(role, "read_source")
    assert not permits("Owner", "manage_memberships")
    first, second = uuid4(), uuid4()
    scope = AuthorizedScope(uuid4(), "workspace", (first,))
    context = TenantTransaction(None, scope.user_id)
    authorize_source(context, scope, first)
    with pytest.raises(HTTPException) as error:
        authorize_source(context, scope, second)
    assert error.value.status_code == 404
    with pytest.raises(HTTPException):
        authorize_source(TenantTransaction(None, uuid4()), scope, first)
