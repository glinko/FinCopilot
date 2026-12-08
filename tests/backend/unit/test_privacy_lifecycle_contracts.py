"""Privacy receipts cannot turn local success or membership into broad authority."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fincopilot_api.privacy_lifecycle_contracts import (
    PrivacyAction,
    PrivacyJob,
    StageReceipt,
    deletion_status,
)
from pydantic import ValidationError


def stages(**patch):
    return tuple(
        StageReceipt(name=name, state=patch.get(name, "confirmed"), reason="verified")
        for name in ("processing", "local", "external", "backup")
    )


@pytest.mark.parametrize("state", ["pending", "running", "manual_action"])
def test_local_erasure_is_not_external_confirmation(state):
    assert deletion_status(stages(external=state)) == "waiting_external"


@pytest.mark.parametrize("state", ["pending", "running", "manual_action"])
def test_backup_expiry_or_suppression_is_not_invented(state):
    assert deletion_status(stages(backup=state)) == "waiting_backup"


def test_completion_requires_every_stage_to_be_explicitly_verified():
    assert deletion_status(stages()) == "completed"
    assert deletion_status(stages(external="not_applicable")) == "completed"
    assert deletion_status(stages(local="running")) == "running"
    assert deletion_status(stages(local="failed")) == "failed"
    with pytest.raises(ValueError):
        deletion_status(stages()[:3])


def test_recipient_projection_is_export_only_and_accepts_no_source_selector():
    value = {
        "kind": "export",
        "request_id": uuid4(),
        "scope": {"kind": "business_projection", "projection_id": uuid4()},
    }
    assert PrivacyAction.model_validate(value).scope.kind == "business_projection"
    with pytest.raises(ValidationError):
        PrivacyAction.model_validate({**value, "kind": "delete"})
    with pytest.raises(ValidationError):
        PrivacyAction.model_validate(
            {**value, "scope": {**value["scope"], "workspace_id": uuid4()}}
        )


def test_source_scope_is_exact_workspace_not_an_account_or_tenant_wide_selector():
    value = {
        "kind": "delete",
        "request_id": uuid4(),
        "scope": {"kind": "workspace", "workspace_id": uuid4()},
    }
    assert PrivacyAction.model_validate(value).scope.kind == "workspace"
    for patch in (
        {"account_ids": [str(uuid4())]},
        {"tenant_wide": True},
        {"include_other_owners": True},
    ):
        with pytest.raises(ValidationError):
            PrivacyAction.model_validate({**value, "scope": {**value["scope"], **patch}})


def test_job_receipt_has_no_artifact_key_path_financial_payload_or_requester_identity():
    now = datetime.now(UTC)
    value = dict(
        id=uuid4(),
        tenant_id=uuid4(),
        kind="delete",
        scope={"kind": "workspace", "workspace_id": uuid4()},
        revision=1,
        status="waiting_external",
        stages=stages(external="manual_action"),
        created_at=now,
        updated_at=now,
        expires_at=None,
    )
    assert PrivacyJob.model_validate(value).status == "waiting_external"
    for key in ("artifact_key", "download_url", "storage_path", "source_amount", "requester_id"):
        with pytest.raises(ValidationError):
            PrivacyJob.model_validate({**value, key: "must-not-leak"})
    with pytest.raises(ValidationError):
        PrivacyJob.model_validate({**value, "stages": [stages()[0]] * 4})
    for stamp in ("2026-12-08T12:00:00", 1000, 1000.0):
        with pytest.raises(ValidationError):
            PrivacyJob.model_validate({**value, "created_at": stamp})
