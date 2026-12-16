"""P2-42 L0 readiness checks. No issuer starts and no private endpoint is used."""

import ast
import importlib.util
from pathlib import Path
from unittest.mock import Mock, call

import pytest

ROOT = Path(__file__).resolve().parents[2]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PARENT = load("verify-tenant-identity")
CAPTURE = load("identity-capture-harness")


def operator(**policy):
    capture = Mock()
    capture._admin.side_effect = [
        {
            "ok": True,
            "policy_version": "owned-credential-revocation-v1",
            "password_policy": "length(12)",
            "before_remove_faults": 0,
            "after_remove_faults": 0,
            "fault_mode": None,
            **policy,
        },
        {"ok": True, "access_code_lifespan": 60},
    ]
    return capture


def assert_denied(capture):
    with pytest.raises(
        PARENT.S.StackError, match="^Owned revocation issuer preflight failed$"
    ) as caught:
        PARENT.preflight_credential_revocation(capture, CAPTURE)
    assert caught.value.__suppress_context__
    assert caught.value.__cause__ is None


def test_preflight_checks_ownership_then_exact_read_only_policies():
    capture = operator()
    PARENT.preflight_credential_revocation(capture, CAPTURE)
    assert capture.mock_calls == [
        call._guard(),
        call._admin("revocation_policy", mode="observe"),
        call._admin("lease_policy"),
    ]


def test_ownership_error_never_starts_admin_calls():
    capture = operator()
    capture._guard.side_effect = RuntimeError("private-marker")
    assert_denied(capture)
    capture._admin.assert_not_called()


@pytest.mark.parametrize(
    "change",
    [
        {"ok": 1},
        {"policy_version": "stale"},
        {"password_policy": ""},
        {"before_remove_faults": 1},
        {"after_remove_faults": 1},
        {"fault_mode": "before_remove"},
        {"fault_mode": "after_remove"},
        {"private": "marker"},
    ],
)
def test_foreign_stale_or_faulted_issuer_cannot_arm_browser(change):
    capture = operator(**change)
    assert_denied(capture)
    capture._admin.assert_called_once_with("revocation_policy", mode="observe")


@pytest.mark.parametrize(
    "reply",
    [
        None,
        TimeoutError("private-marker"),
        {},
        {"ok": False, "access_code_lifespan": 60},
        {"ok": True, "access_code_lifespan": 2},
        {"ok": True, "access_code_lifespan": 86401},
        {"ok": True, "access_code_lifespan": 60.0},
        {"ok": True, "access_code_lifespan": 60, "extra": "marker"},
    ],
)
def test_missing_or_unsafe_code_policy_fails_before_browser(reply):
    capture = operator()
    capture._admin.side_effect = [next(capture._admin.side_effect), reply]
    assert_denied(capture)
    assert capture._admin.call_count == 2


def test_only_full_lifecycle_preflights_before_supervisor_and_browser():
    tree = ast.parse(Path(PARENT.__file__).read_text(encoding="utf-8"))
    main = next(
        node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main"
    )
    blocks = [
        node
        for node in ast.walk(main)
        if isinstance(node, ast.If)
        and any(
            isinstance(stmt, ast.Expr)
            and isinstance(stmt.value, ast.Call)
            and ast.unparse(stmt.value.func) == "preflight_credential_revocation"
            for stmt in node.body
        )
    ]
    guard, recovery = sorted(blocks, key=lambda node: node.lineno)
    assert ast.unparse(recovery.test) == "result.returncode == 0"
    (lifecycle,) = [
        node for node in ast.walk(main) if isinstance(node, ast.If) and recovery in node.body
    ]
    assert ast.unparse(lifecycle.test) == "email_lifecycle and (not customer_enrollment_only)"

    def line(name):
        (number,) = [
            node.lineno
            for node in ast.walk(recovery)
            if isinstance(node, ast.Call) and ast.unparse(node.func) == name
        ]
        return number

    assert (
        line("capture.verify_restart")
        < line("preflight_credential_revocation")
        < line("browser_run")
    )
    assert ast.unparse(guard.test) == "email_lifecycle and (not customer_enrollment_only)"
    (supervisor,) = [
        node.lineno
        for node in ast.walk(main)
        if isinstance(node, ast.Call) and ast.unparse(node.func) == "capture.start_supervisor"
    ]
    (browser,) = [
        node.lineno
        for node in ast.walk(main)
        if isinstance(node, ast.List)
        and len(node.elts) == 2
        and all(isinstance(part, ast.Constant) for part in node.elts)
        and [part.value for part in node.elts] == ["node", "apps/web/tests/tenant-identity.mjs"]
    ]
    assert guard.lineno < supervisor < browser
