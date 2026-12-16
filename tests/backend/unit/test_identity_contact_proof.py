"""Strict order, identity and real persistence are required across the mutation."""

import importlib.util
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

import pytest

ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location(
    "contact_proof", ROOT / "scripts/identity-contact-proof.py"
)
PROOF = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROOF)
PREPARE, BEGIN, FINISH = (
    "contact_offline_prepare",
    "contact_membership_begin",
    "contact_membership_finish",
)


@pytest.fixture
def fixture():
    run, actor, tenant, subject, user = (str(uuid4()) for _ in range(5))
    h = Mock(
        root=ROOT,
        nonce=uuid4().hex,
        _run=run,
        _started=True,
        _finished=False,
        _email_lifecycle=True,
        _capture_aliases={"test"},
    )
    row = {
        "actor_handle": actor,
        "recipient": "test",
        "binding": {
            "run_id": run,
            "actor_id": actor,
            "tenant_id": tenant,
            "purpose": "security_notice",
        },
    }
    h._issuer_state.return_value = {
        "ok": True,
        "subject": subject,
        "local_user_id": user,
        "memberships": 0,
        "email_verified": True,
    }
    h._compose.side_effect = ["0", "1", "123:1\nP242_BEGIN_OK", "0", "P242_FINISH_OK", "0"]
    return PROOF.ContactProof(h), h, row


def test_exact_subject_and_persistent_session_lifecycle(fixture):
    proof, h, row = fixture
    assert proof.advance(PREPARE, row) == {"ok": True}
    assert proof.advance(BEGIN, row) == {"ok": True}
    h._issuer_state.return_value["memberships"] = 1
    assert proof.advance(FINISH, row) == {"ok": True}
    proof.close()
    assert proof.after_restart() is True
    assert [c.kwargs["enabled"] for c in h._admin.call_args_list] == [True, False]
    assert h._compose.call_count == 6
    with pytest.raises(ValueError):
        proof.after_restart()


@pytest.mark.parametrize(
    "fault",
    [
        "run",
        "purpose",
        "alias",
        "omit",
        "replay",
        "missing",
        "duplicate",
        "scope",
        "drift",
        "survives",
        "returns",
    ],
)
def test_incomplete_or_misattributed_proof_fails(fixture, fault):
    proof, h, row = fixture
    if fault == "run":
        row["binding"]["run_id"] = str(uuid4())
    if fault == "purpose":
        row["binding"]["purpose"] = "contact_change"
    if fault == "alias":
        h._capture_aliases.clear()
    if fault in {"missing", "duplicate", "survives", "returns"}:
        rows = list(h._compose.side_effect)
        rows[{"missing": 1, "duplicate": 1, "survives": 3, "returns": 5}[fault]] = {
            "missing": "",
            "duplicate": "2",
            "survives": "1",
            "returns": "1",
        }[fault]
        h._compose.side_effect = rows
    with pytest.raises(ValueError):
        if fault != "omit":
            proof.advance(PREPARE, row)
        if fault == "replay":
            proof.advance(PREPARE, row)
        if fault == "scope":
            h._issuer_state.return_value["subject"] = str(uuid4())
        proof.advance(BEGIN, row)
        h._issuer_state.return_value["memberships"] = int(fault != "drift")
        proof.advance(FINISH, row)
        proof.after_restart()
