"""Boundary tests for the disposable P2-44 verification command."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

SPEC = importlib.util.spec_from_file_location(
    "broker_parent", Path(__file__).resolve().parents[2] / "scripts/verify-tenant-identity.py"
)
PARENT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PARENT)


@pytest.mark.parametrize(
    "options",
    [
        {"phone_lifecycle": True},
        {"capture_delivery": True},
        {"email_lifecycle": True},
        {"customer_enrollment_only": True},
        {"hosted_run_dir": Path(".")},
        {"broker_lifecycle": 1},
    ],
)
def test_broker_modes_are_exclusive_before_provisioning(options, monkeypatch):
    launch = Mock(side_effect=AssertionError)
    monkeypatch.setattr(PARENT.subprocess, "run", launch)
    with pytest.raises(PARENT.S.StackError):
        PARENT.main(**{"broker_lifecycle": True, **options})
    launch.assert_not_called()


@pytest.mark.parametrize("unexpected", ["omitted", "failed", "numeric", "additional", "stderr"])
def test_browser_proof_is_closed_and_private(unexpected, monkeypatch, capsys):
    proof = dict.fromkeys(
        "passed local_login same_email_unlinked cancellation_denied wrong_proof_denied missing_email_linked old_sessions_denied conflict_denied unlink_verified last_method_preserved stable_identity automatic_membership_absent race_one_winner stale_unlink_denied".split(),
        True,
    )
    if unexpected == "omitted":
        del proof["race_one_winner"]
    elif unexpected == "failed":
        proof["conflict_denied"] = False
    elif unexpected == "numeric":
        proof["passed"] = 1
    elif unexpected == "additional":
        proof["unapproved"] = "private-sentinel"
    call = Mock(
        return_value=SimpleNamespace(
            returncode=int(unexpected == "stderr"),
            stdout=json.dumps(proof),
            stderr="private-sentinel",
        )
    )
    monkeypatch.setattr(PARENT.subprocess, "run", call)
    with pytest.raises(PARENT.S.StackError):
        PARENT.broker_browser(["127.0.0.1:49000", "127.0.0.1:49001"], {"local": "private-sentinel"})
    assert "private-sentinel" not in repr(call.call_args.args)
    assert "private-sentinel" not in str(capsys.readouterr())


@pytest.mark.parametrize(
    "options",
    [
        {"social": "apple-live"},
        {"social": "apple", "phone_lifecycle": True},
        {"social": "google", "broker_lifecycle": True},
        {"social": "google", "hosted_run_dir": Path(".")},
        {"social": "facebook", "phone_lifecycle": True},
        {"social": "facebook", "capture_delivery": True},
        {"social": "google", "customer_enrollment_only": True},
    ],
)
def test_social_modes_reject_mixing_before_launch(options, monkeypatch):
    launch = Mock(side_effect=AssertionError)
    monkeypatch.setattr(PARENT.subprocess, "run", launch)
    with pytest.raises(PARENT.S.StackError):
        PARENT.main(**options)
    launch.assert_not_called()


@pytest.mark.parametrize("fault", ["none", "unexpected", "missing", "denied", "numeric"])
def test_separate_social_admission_evidence(fault, monkeypatch):
    proof = {"passed": True, "method_denied": True, "explicit_join": True}
    if fault == "unexpected":
        proof["email"] = "redacted"
    if fault == "missing":
        del proof["method_denied"]
    if fault == "denied":
        proof["explicit_join"] = False
    if fault == "numeric":
        proof["passed"] = 1
    run = Mock(return_value=SimpleNamespace(returncode=0, stdout=json.dumps(proof)))
    monkeypatch.setattr(PARENT.subprocess, "run", run)
    args = (
        ["127.0.0.1:49000", "127.0.0.1:49001"],
        {"local": "private-sentinel"},
        "google",
        {"minimal": "private-actor"},
        {"tenants": []},
        "minimal",
    )
    if fault == "none":
        assert PARENT.broker_browser(*args) == proof
    else:
        with pytest.raises(PARENT.S.StackError):
            PARENT.broker_browser(*args)
    assert "private-" not in repr(run.call_args.args)
    assert json.loads(run.call_args.kwargs["input"])["admissionActor"] == "minimal"
