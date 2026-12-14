"""Hosted identity fixture permissions and closed startup failure diagnostics."""

import ast
import importlib.util
import json
import os
import re
import stat
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "identity_startup", ROOT / "scripts/verify-tenant-identity.py"
)
IDENTITY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(IDENTITY)


@unittest.skipUnless(os.name == "posix", "Realm bind uses Linux UID and POSIX permissions")
class RealmPermissions(unittest.TestCase):
    def test_different_container_uid_can_read_without_opening_the_host_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            private = Path(directory)
            private.chmod(0o700)
            original = os.umask(0o077)
            try:
                path = IDENTITY.write_realm_fixture(private, {"synthetic": True})
            finally:
                os.umask(original)
            self.assertEqual(stat.S_IMODE(private.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o644)
            self.assertEqual(path.stat().st_uid, os.getuid())
            # A file bind is accessed with container credentials, not its host
            # parent's owner. Other UIDs need read, never write/execute access.
            self.assertTrue(path.stat().st_mode & stat.S_IROTH)
            self.assertFalse(path.stat().st_mode & (stat.S_IWOTH | stat.S_IXOTH))
            self.assertEqual(json.loads(path.read_text()), {"synthetic": True})
            with self.assertRaises(FileExistsError):
                IDENTITY.write_realm_fixture(private, {"replace": True})
            self.assertEqual(json.loads(path.read_text()), {"synthetic": True})

    def test_public_directory_is_rejected_before_creating_realm(self):
        with tempfile.TemporaryDirectory() as directory:
            private = Path(directory)
            private.chmod(0o755)
            with self.assertRaises(IDENTITY.S.StackError):
                IDENTITY.write_realm_fixture(private, {"synthetic": True})
            self.assertFalse((private / "realm.json").exists())

    def test_directory_symlink_is_rejected_before_creating_realm(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            private = root / "private"
            private.mkdir(mode=0o700)
            link = root / "alias"
            link.symlink_to(private, target_is_directory=True)
            with self.assertRaises(IDENTITY.S.StackError):
                IDENTITY.write_realm_fixture(link, {"synthetic": True})
            self.assertFalse((private / "realm.json").exists())


class EmailLifecycleRealm(unittest.TestCase):
    def test_native_required_action_order_verifies_contact_before_setting_password(self):
        template = json.loads(
            (ROOT / "infrastructure/compose/fincopilot-dev-realm.json").read_text()
        )
        original = json.loads(json.dumps(template))
        IDENTITY.configure_email_lifecycle_realm(template)
        ordered = sorted(template["requiredActions"], key=lambda action: action["priority"])
        self.assertEqual(
            [action["alias"] for action in ordered],
            ["VERIFY_EMAIL", "UPDATE_PASSWORD", "UPDATE_EMAIL"],
        )
        self.assertTrue(all(action["enabled"] is True for action in ordered))
        self.assertTrue(all(action["defaultAction"] is False for action in ordered))
        self.assertTrue(all(action["alias"] == action["providerId"] for action in ordered))
        self.assertEqual(template["passwordPolicy"], "length(12)")
        self.assertIs(template["resetPasswordAllowed"], True)
        for key in set(original) - {"resetPasswordAllowed", "requiredActions", "passwordPolicy"}:
            self.assertEqual(template[key], original[key])
        # The canonical default-off file and its users/clients stay unchanged.
        self.assertEqual(
            json.loads((ROOT / "infrastructure/compose/fincopilot-dev-realm.json").read_text()),
            original,
        )
        self.assertIs(original["resetPasswordAllowed"], False)


class StartupDiagnostics(unittest.TestCase):
    def test_browser_fatal_fallback_emits_only_closed_types_and_known_source_lines(self):
        private = (
            "TypeError: https://private.invalid/?code=secret-token\n"
            " at file:///owned/apps/web/tests/credential-revocation.mjs:145:13\n"
            " at file:///owned/apps/web/tests/credential-revocation.mjs:145:13\n"
            " at file:///owned/foreign-credential.mjs:20:3\nERR_MODULE_NOT_FOUND"
        )
        result = IDENTITY.closed_browser_failure(private, 1)
        self.assertEqual(
            result,
            {
                "category": "browser_process_failed",
                "exit_code": 1,
                "error_types": ["TypeError"],
                "node_codes": ["ERR_MODULE_NOT_FOUND"],
                "locations": [["credential-revocation.mjs", 145]],
            },
        )
        self.assertNotIn("private", json.dumps(result))
        self.assertNotIn("secret", json.dumps(result))
        self.assertNotIn("foreign", json.dumps(result))

    def test_browser_fatal_fallback_never_coerces_unbounded_or_untrusted_fields(self):
        for value in (None, {}, "x" * 524289):
            self.assertEqual(
                IDENTITY.closed_browser_failure(value, 1), {"category": "diagnostic_unavailable"}
            )
        self.assertIsNone(IDENTITY.closed_browser_failure("", True)["exit_code"])

    def test_control_failure_exposes_only_category_or_sqlstate(self):
        outer = ast.parse((ROOT / "scripts/verify-tenant-identity.py").read_text())
        template = next(
            node.value
            for node in ast.walk(outer)
            if isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and node.value.startswith("import sys,json,re,hashlib,importlib.util")
        )
        generated = ast.parse(template)
        function = next(
            node
            for node in generated.body
            if isinstance(node, ast.FunctionDef) and node.name == "safe_failure"
        )
        for error, expected in (
            (IDENTITY.S.StackError("ERROR: 23505\nprivate fixture payload"), "sql-23505"),
            (IDENTITY.S.StackError("private command/URL/token payload"), "command"),
            (AssertionError("private ownership metadata"), "guard"),
            (ValueError("private untrusted metadata"), "control"),
        ):
            with self.subTest(category=expected):
                stream = StringIO()
                env = {"re": re, "s": IDENTITY.S, "sys": SimpleNamespace(stderr=stream)}
                exec(
                    compile(
                        ast.Module(body=[function], type_ignores=[]), "generated-failure", "exec"
                    ),
                    env,
                )
                env["safe_failure"](type(error), error, None)
                self.assertEqual(stream.getvalue(), "fixture-control-" + expected + "\n")

    def fixture(self, service="keycloak"):
        return {
            "Config": {
                "Labels": {
                    "com.docker.compose.project": "owned-project",
                    "com.docker.compose.service": service,
                    "cv.fincopilot.test-run": "owned-nonce",
                },
                "Env": ["SYNTHETIC_SECRET=never-print-this-fixture"],
            },
            "State": {
                "Status": "running",
                "Health": {
                    "Status": "unhealthy",
                    "Log": [{"Output": "never-print-this-fixture"}],
                },
                "Error": "never-print-this-fixture",
                "ExitCode": 0,
                "OOMKilled": False,
            },
        }

    def test_only_fixed_state_fields_survive_raw_inspect_and_absence_is_explicit(self):
        summary = IDENTITY.startup_summary([self.fixture()], "owned-project", "owned-nonce")
        self.assertNotIn("never-print-this-fixture", json.dumps(summary))
        self.assertEqual(len(summary["services"]), 6)
        keycloak = next(item for item in summary["services"] if item["service"] == "keycloak")
        self.assertEqual(
            keycloak,
            {
                "service": "keycloak",
                "state": "running",
                "health": "unhealthy",
                "exit_code": 0,
                "oom_killed": False,
            },
        )
        api = next(item for item in summary["services"] if item["service"] == "api")
        self.assertEqual(api["state"], "absent")
        self.assertIsNone(api["exit_code"])

    def test_foreign_nonce_unknown_service_and_untrusted_state_fail_closed(self):
        changes = (
            ("cv.fincopilot.test-run", "foreign"),
            ("com.docker.compose.project", "foreign"),
            ("com.docker.compose.service", "never-print-this-fixture"),
        )
        for key, value in changes:
            item = self.fixture()
            item["Config"]["Labels"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                IDENTITY.startup_summary([item], "owned-project", "owned-nonce")
        for key, value in (("Status", "never-print-this-fixture"), ("ExitCode", True)):
            item = self.fixture()
            item["State"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                IDENTITY.startup_summary([item], "owned-project", "owned-nonce")

    def test_diagnostics_failure_is_suppressed_and_cannot_replace_original_error(self):
        output = StringIO()
        original = IDENTITY.S.StackError("original-startup-failure")
        with (
            patch.object(
                IDENTITY.S, "docker", side_effect=RuntimeError("never-print-this-fixture")
            ),
            redirect_stdout(output),
            self.assertRaises(IDENTITY.S.StackError) as caught,
        ):
            try:
                raise original
            except IDENTITY.S.StackError:
                IDENTITY.print_startup_diagnostics("owned-project", "owned-nonce")
                raise
        self.assertIs(caught.exception, original)
        self.assertEqual(
            json.loads(output.getvalue()),
            {"event": "identity_startup_failed", "services": "unavailable"},
        )

    def test_diagnostic_print_errors_cannot_replace_original_startup_error(self):
        for error in (OSError("synthetic-output-failure"), BrokenPipeError("synthetic-pipe")):
            original = IDENTITY.S.StackError("original-startup-failure")
            with (
                self.subTest(error=type(error).__name__),
                patch.object(IDENTITY.S, "docker", return_value=""),
                patch("builtins.print", side_effect=error),
                self.assertRaises(IDENTITY.S.StackError) as caught,
            ):
                try:
                    raise original
                except IDENTITY.S.StackError:
                    IDENTITY.print_startup_diagnostics("owned-project", "owned-nonce")
                    raise
            self.assertIs(caught.exception, original)

    def test_diagnostic_flush_failure_cannot_replace_original_startup_error(self):
        class BrokenFlush(StringIO):
            def flush(self):
                raise BrokenPipeError("synthetic-flush")

        original = IDENTITY.S.StackError("original-startup-failure")
        with (
            patch.object(IDENTITY.S, "docker", return_value=""),
            redirect_stdout(BrokenFlush()),
            self.assertRaises(IDENTITY.S.StackError) as caught,
        ):
            try:
                raise original
            except IDENTITY.S.StackError:
                IDENTITY.print_startup_diagnostics("owned-project", "owned-nonce")
                raise
        self.assertIs(caught.exception, original)


if __name__ == "__main__":
    unittest.main()
