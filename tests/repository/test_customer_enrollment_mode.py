"""L0 CLI and proof-dispatch checks; no native enrollment or recovery pass claimed."""

import argparse
import ast
import copy
import importlib.util
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "scripts/verify-tenant-identity.py"
SPEC = importlib.util.spec_from_file_location("customer_enrollment_mode", SOURCE)
IDENTITY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(IDENTITY)
TREE = ast.parse(SOURCE.read_text(encoding="utf-8"))


def proof():
    return {
        "passed": True,
        "scope": "owned-L1-email-signup-and-customer-enrollment",
        "email_verified": True,
        "password_set_after_verification": True,
        "signup_password_login": True,
        "immutable_identity_preserved": True,
        "enrollment": "verified-owned-fixture",
        "automatic_memberships": 0,
        "external_delivery_verified": False,
        "recovery": "not_executed",
        "revocation": "not_executed",
        "pending": ["P2-42-credential-recovery-and-revocation"],
    }


class CustomerEnrollmentMode(unittest.TestCase):
    def test_narrow_proof_has_exact_twelve_fields_and_cannot_claim_credential_recovery(self):
        value = proof()
        self.assertEqual(len(value), 12)
        self.assertEqual(IDENTITY.validated_customer_enrollment_probe(value), value)
        with self.assertRaises(IDENTITY.S.StackError):
            IDENTITY.validated_email_lifecycle_summary(value)
        for name, expected in value.items():
            missing = copy.deepcopy(value)
            del missing[name]
            with self.subTest(missing=name), self.assertRaises(IDENTITY.S.StackError):
                IDENTITY.validated_customer_enrollment_probe(missing)
            for changed in (
                None,
                1,
                "private-must-not-echo",
                True,
                False,
                0.0,
                [],
                ("P2-42-credential-recovery-and-revocation",),
            ):
                if type(changed) is type(expected) and changed == expected:
                    continue
                with self.subTest(field=name, changed_type=type(changed).__name__):
                    with self.assertRaises(IDENTITY.S.StackError) as caught:
                        IDENTITY.validated_customer_enrollment_probe({**value, name: changed})
                    self.assertNotIn("private", str(caught.exception))
        for extra in (
            {"token": "private-token"},
            {"subject": "private-subject"},
            {"whole_identity_run_passed": True},
        ):
            with self.subTest(extra=tuple(extra)), self.assertRaises(IDENTITY.S.StackError):
                IDENTITY.validated_customer_enrollment_probe({**value, **extra})
        for change in (
            {"recovery": "verified"},
            {"revocation": "verified"},
            {"pending": []},
            {"pending": ["other"]},
        ):
            with self.subTest(change=change), self.assertRaises(IDENTITY.S.StackError):
                IDENTITY.validated_customer_enrollment_probe({**value, **change})

    def test_direct_main_rejects_non_boolean_and_conflicting_modes_before_environment(self):
        calls = [{"customer_enrollment_only": value} for value in (None, 0, 1, "true", [])] + [
            {"customer_enrollment_only": True, field: value}
            for field, value in (
                ("capture_delivery", True),
                ("email_lifecycle", True),
                ("hosted_run_dir", Path("private-owned-run")),
                ("capture_delivery", 1),
                ("email_lifecycle", "true"),
            )
        ]
        with (
            patch.object(IDENTITY.subprocess, "run") as subprocess,
            patch.object(IDENTITY.S, "docker") as docker,
            patch.object(IDENTITY, "hosted_module") as hosted,
        ):
            for arguments in calls:
                with self.subTest(arguments=arguments), self.assertRaises(IDENTITY.S.StackError):
                    IDENTITY.main(**arguments)
            subprocess.assert_not_called()
            docker.assert_not_called()
            hosted.assert_not_called()

    def execute_cli(self, arguments, root):
        main, recover = Mock(), Mock()
        lock = SimpleNamespace(flock=Mock(), LOCK_EX=1, LOCK_NB=2)
        namespace = {
            "__name__": "__main__",
            "argparse": argparse,
            "HOSTED_REFERENCES": IDENTITY.HOSTED_REFERENCES,
            "Path": Path,
            "S": SimpleNamespace(ROOT=root, StackError=RuntimeError),
            "main": main,
            "hosted_recover": recover,
        }
        guard = [node for node in TREE.body if isinstance(node, ast.If)][-1]
        with (
            patch.object(sys, "argv", [str(SOURCE), *arguments]),
            patch.dict(sys.modules, {"fcntl": lock}),
        ):
            exec(compile(ast.Module(body=[guard], type_ignores=[]), str(SOURCE), "exec"), namespace)
        return main, recover, lock

    def test_expiry_evidence_is_exact_and_cannot_stand_in_for_full_recovery(self):
        evidence = dict.fromkeys(
            (
                "passed",
                "reset_expired",
                "contact_expired",
                "cross_purpose_rejected",
                "previous_contact_verified",
                "identity_preserved",
            ),
            True,
        )
        IDENTITY.validate_action_expiry(evidence)
        with self.assertRaises(IDENTITY.S.StackError):
            IDENTITY.validated_email_lifecycle_summary(evidence)
        for key in evidence:
            for value in (False, 1, None):
                with self.assertRaises(IDENTITY.S.StackError):
                    IDENTITY.validate_action_expiry({**evidence, key: value})
        with self.assertRaises(IDENTITY.S.StackError):
            IDENTITY.validate_action_expiry({**evidence, "unexpected": True})
        for flag in ("--customer-enrollment", "--email-lifecycle", "--capture-delivery"):
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as result:
                self.execute_cli(["--email-action-expiry", flag], None)
            self.assertEqual(result.exception.code, 2)

    def test_only_full_email_suite_gets_the_combined_browser_budget(self):
        for capture, lifecycle, narrow, seconds in (
            (False, False, False, 360),
            (True, False, False, 600),
            (True, True, True, 600),
            (True, True, False, 900),
        ):
            self.assertEqual(IDENTITY.browser_suite_timeout(capture, lifecycle, narrow), seconds)

    def test_cli_conflicts_fail_before_even_accessing_the_resource_lock(self):
        class NoResources:
            @property
            def parent(self):
                raise AssertionError("No resources may be accessed")

        for arguments in (
            ["--customer-enrollment", "--capture-delivery"],
            ["--customer-enrollment", "--email-lifecycle"],
            ["--customer-enrollment", "--quiltt-hosted-run-dir", "private"],
            ["--customer-enrollment", "--quiltt-hosted-cleanup", "private"],
        ):
            with self.subTest(arguments=arguments), redirect_stderr(StringIO()) as error:
                with self.assertRaises(SystemExit) as result:
                    self.execute_cli(arguments, NoResources())
                self.assertEqual(result.exception.code, 2)
                self.assertIn("exclusive owned fixture mode", error.getvalue())

    def test_cli_forwards_only_explicit_p241_mode_and_preserves_default_full_mode(self):
        with tempfile.TemporaryDirectory() as private:
            root = Path(private) / "source"
            (root.parent / "deployment-records").mkdir()
            for flags, lifecycle, narrow in (
                ([], False, False),
                (["--email-lifecycle"], True, False),
                (["--customer-enrollment"], False, True),
            ):
                with self.subTest(flags=flags):
                    main, recover, lock = self.execute_cli(flags, root)
                    main.assert_called_once_with(
                        capture_delivery=False,
                        hosted_run_dir=None,
                        quiltt_expected_origin=None,
                        email_lifecycle=lifecycle,
                        customer_enrollment_only=narrow,
                    )
                    recover.assert_not_called()
                    lock.flock.assert_called_once()

    def proof_block(self, directory, *, narrow=True, cleanup=True, logs=True):
        # Execute the actual parent emission branch, including its strict guards.
        function = next(
            node for node in TREE.body if isinstance(node, ast.FunctionDef) and node.name == "main"
        )
        blocks = [
            node
            for node in ast.walk(function)
            if isinstance(node, ast.If)
            and isinstance(node.test, ast.Name)
            and node.test.id == "capture_delivery"
            and any(
                isinstance(statement, ast.Assign)
                and any(
                    isinstance(target, ast.Name) and target.id == "evidence"
                    for target in statement.targets
                )
                for statement in node.body
            )
        ]
        self.assertEqual(len(blocks), 1)
        namespace = {
            **IDENTITY.__dict__,
            "capture_delivery": True,
            "email_lifecycle": True,
            "customer_enrollment_only": narrow,
            "capture": SimpleNamespace(cleanup_verified=cleanup, logs_verified=logs),
            "summary": {"identity_capture": proof()},
            "diagnostic_dir": Path(directory),
            "print": Mock(),
        }
        exec(compile(ast.Module(body=blocks, type_ignores=[]), str(SOURCE), "exec"), namespace)
        return namespace

    def test_narrow_dispatch_uses_distinct_receipt_prefix_and_preserves_log_cleanup_guards(self):
        with tempfile.TemporaryDirectory() as private:
            result = self.proof_block(private)
            path = Path(private) / "customer-enrollment-probe.json"
            value = json.loads(path.read_text())
            self.assertEqual(value, {**proof(), "secret_log_leak_detected": False})
            self.assertEqual(list(Path(private).iterdir()), [path])
            line = result["print"].call_args.args[0]
            self.assertTrue(line.startswith("CUSTOMER_ENROLLMENT_PROBE "))
            self.assertEqual(json.loads(line.removeprefix("CUSTOMER_ENROLLMENT_PROBE ")), value)
        for mode in ({"narrow": False}, {"cleanup": False}, {"logs": False}):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as private:
                with self.assertRaises(IDENTITY.S.StackError):
                    self.proof_block(private, **mode)
                self.assertEqual(list(Path(private).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
