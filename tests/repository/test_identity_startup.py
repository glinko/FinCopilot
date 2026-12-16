"""Hosted identity fixture permissions and closed startup failure diagnostics."""

import ast
import copy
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
from unittest.mock import Mock, call, patch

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
    def test_issuer_readiness_precedes_no_dependency_api_web_gateway_start(self):
        compose = Mock()
        IDENTITY.start_identity_services(compose)
        self.assertEqual(
            compose.call_args_list,
            [
                call("up", "-d", "--wait", "--wait-timeout", "240", "keycloak", timeout=270),
                call(
                    "up",
                    "--no-deps",
                    "-d",
                    "--wait",
                    "--wait-timeout",
                    "240",
                    "api",
                    "web",
                    "gateway",
                    timeout=270,
                ),
            ],
        )

    def test_issuer_readiness_failure_prevents_dependant_start_and_preserves_original_error(self):
        for original in (
            IDENTITY.S.StackError("owned issuer readiness failed"),
            RuntimeError("private startup diagnostics"),
        ):
            with self.subTest(kind=type(original).__name__):
                compose = Mock(side_effect=original)
                with self.assertRaises(type(original)) as caught:
                    IDENTITY.start_identity_services(compose)
                self.assertIs(caught.exception, original)
                self.assertEqual(original.args, caught.exception.args)
                compose.assert_called_once_with(
                    "up", "-d", "--wait", "--wait-timeout", "240", "keycloak", timeout=270
                )

    def test_dependant_start_failure_remains_failed_and_both_steps_keep_existing_diagnostics(self):
        original = IDENTITY.S.StackError("owned dependant readiness failed")
        compose = Mock(side_effect=[None, original])
        with self.assertRaises(IDENTITY.S.StackError) as caught:
            IDENTITY.start_identity_services(compose)
        self.assertIs(caught.exception, original)
        self.assertEqual(compose.call_count, 2)
        tree = ast.parse((ROOT / "scripts/verify-tenant-identity.py").read_text())
        main = next(
            node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main"
        )
        guarded = [
            node
            for node in ast.walk(main)
            if isinstance(node, ast.Try)
            and any(
                isinstance(statement, ast.Expr)
                and isinstance(statement.value, ast.Call)
                and isinstance(statement.value.func, ast.Name)
                and statement.value.func.id == "start_identity_services"
                for statement in node.body
            )
        ]
        self.assertEqual(len(guarded), 1)
        handler = next(
            handler
            for handler in guarded[0].handlers
            if ast.unparse(handler.type) == "S.StackError"
        )
        self.assertEqual(ast.unparse(handler.body[0]), "print_startup_diagnostics(project, nonce)")
        self.assertIsInstance(handler.body[-1], ast.Raise)
        self.assertIsNone(handler.body[-1].exc)

    def parent_handlers(self, operation):
        tree = ast.parse((ROOT / "scripts/verify-tenant-identity.py").read_text())
        main = next(node for node in tree.body if isinstance(node, ast.If))
        handling = next(node for node in reversed(main.body) if isinstance(node, ast.Try))
        call = ast.parse("operation()").body
        module = ast.fix_missing_locations(
            ast.Module(
                body=[
                    ast.Try(
                        body=call,
                        handlers=copy.deepcopy(handling.handlers),
                        orelse=[],
                        finalbody=[],
                    )
                ],
                type_ignores=[],
            )
        )
        exec(
            compile(module, str(ROOT / "scripts/verify-tenant-identity.py"), "exec"),
            {
                "operation": operation,
                "S": IDENTITY.S,
                "print_parent_failure": IDENTITY.print_parent_failure,
            },
        )

    def test_parent_failure_exposes_only_exact_builtin_type_and_known_local_source_line(self):
        secret = "https://private.invalid/?token=never-print-parent-secret"
        environment = {"error": NameError(secret)}
        exec(
            compile(
                "\n" * 40 + "def fail():\n raise error\n",
                str(ROOT / "scripts/quiltt-hosted-import-carrier.py"),
                "exec",
            ),
            environment,
        )
        try:
            environment["fail"]()
        except NameError as error:
            original_args = error.args
            result = IDENTITY.closed_parent_failure(error)
            self.assertEqual(error.args, original_args)
        self.assertEqual(
            result,
            {
                "event": "identity_parent_failed",
                "exception_type": "NameError",
                "locations": [["quiltt-hosted-import-carrier.py", 42]],
            },
        )
        self.assertNotIn(secret, json.dumps(result))
        self.assertNotIn(str(ROOT), json.dumps(result))

    def test_parent_projection_never_reflects_custom_class_external_filename_message_or_notes(self):
        secret = "never-print-parent-secret"
        error = type(secret, (ValueError,), {})(secret)
        error.add_note(secret)
        namespace = {"error": error}
        exec(
            compile(
                "def fail():\n raise error", "/" + secret + "/verify-tenant-identity.py", "exec"
            ),
            namespace,
        )
        try:
            namespace["fail"]()
        except Exception as caught:
            result = IDENTITY.closed_parent_failure(caught)
        self.assertEqual(
            result, {"event": "identity_parent_failed", "exception_type": "Other", "locations": []}
        )
        self.assertNotIn(secret, json.dumps(result))

    def test_parent_known_frame_projection_is_bounded_and_retains_no_function_names(self):
        secret = "never-print-parent-secret"

        def child():
            raise ValueError(secret)

        for index in range(14):
            namespace = {"child": child}
            exec(
                compile(
                    "\n" * index + "def step():\n return child()",
                    str(ROOT / "scripts/verify-tenant-identity.py"),
                    "exec",
                ),
                namespace,
            )
            child = namespace["step"]
        try:
            child()
        except ValueError as error:
            result = IDENTITY.closed_parent_failure(error)
        self.assertEqual(result["exception_type"], "ValueError")
        self.assertEqual(len(result["locations"]), 8)
        self.assertTrue(
            all(
                name == "verify-tenant-identity.py" and type(line) is int and 1 <= line <= 100000
                for name, line in result["locations"]
            )
        )
        self.assertNotIn(secret, json.dumps(result))
        self.assertNotIn("step", json.dumps(result))

    def test_real_top_level_handlers_preserve_failed_cleanup_and_cannot_emit_success(self):
        original = ValueError("never-print-parent-secret-original")
        cleanup = RuntimeError("never-print-parent-secret-cleanup")

        def operation():
            try:
                raise original
            finally:
                raise cleanup

        output = StringIO()
        with redirect_stdout(output), self.assertRaises(SystemExit) as result:
            self.parent_handlers(operation)
        self.assertEqual(
            result.exception.code,
            "Isolated identity verification failed; credentials/diagnostics suppressed.",
        )
        self.assertIs(cleanup.__context__, original)
        self.assertEqual(json.loads(output.getvalue())["exception_type"], "RuntimeError")
        self.assertNotIn("never-print", output.getvalue())
        self.assertNotIn("passed", output.getvalue())

    def test_parent_diagnostic_output_failure_cannot_replace_failed_exit_and_stackerror_is_unchanged(
        self,
    ):
        def operation():
            raise ValueError("never-print-parent-secret")

        with (
            patch("builtins.print", side_effect=BrokenPipeError("private")),
            self.assertRaises(SystemExit) as result,
        ):
            self.parent_handlers(operation)
        self.assertEqual(
            result.exception.code,
            "Isolated identity verification failed; credentials/diagnostics suppressed.",
        )
        safe = IDENTITY.S.StackError("Known safe stack failure")

        def stack_failure():
            raise safe

        with (
            patch.object(IDENTITY, "print_parent_failure") as diagnostic,
            self.assertRaises(SystemExit) as result,
        ):
            self.parent_handlers(stack_failure)
        self.assertEqual(result.exception.code, "Known safe stack failure")
        diagnostic.assert_not_called()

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
