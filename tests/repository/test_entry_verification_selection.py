"""Execute the fixed entry selector with fake Docker; no integration pass is simulated."""

import argparse
import ast
import hashlib
import json
import os
import secrets
import socket
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "scripts/verify-backend.py"
TREE = ast.parse(SOURCE.read_text(encoding="utf-8"))
ENTRY_PATHS = [
    "tests/backend/integration/test_public_brand.py",
    "tests/backend/integration/test_tenant_configuration.py",
    "tests/backend/integration/test_customer_enrollment.py",
]


class EntrySelection(unittest.TestCase):
    def execute_cli(self, arguments, root):
        stack = SimpleNamespace(ROOT=root, StackError=RuntimeError, docker=Mock())
        main = Mock()
        flock = Mock(LOCK_EX=1, LOCK_NB=2)
        namespace = {
            "__name__": "__main__",
            "argparse": argparse,
            "Path": Path,
            "sys": sys,
            "STACK": stack,
            "fcntl": flock,
            "main": main,
        }
        guard = [node for node in TREE.body if isinstance(node, ast.If)][-1]
        with patch.object(sys, "argv", [str(SOURCE), *arguments]):
            exec(compile(ast.Module(body=[guard], type_ignores=[]), str(SOURCE), "exec"), namespace)
        return main, stack, flock

    def test_missing_isolation_or_combined_subset_fails_before_lock_or_docker(self):
        class NoEnvironment:
            @property
            def parent(self):
                raise AssertionError("No environment or lock may be touched")

        for flags in (
            ["--entry-checks"],
            *(
                ["--isolated-only", "--entry-checks", other]
                for other in (
                    "--task-checks",
                    "--contribution-checks",
                    "--migration-checks",
                    "--rebuild-checks",
                    "--golden-checks",
                    "--quiltt-origin-checks",
                )
            ),
        ):
            with self.subTest(flags=flags), redirect_stderr(StringIO()) as error:
                with self.assertRaises(SystemExit) as failure:
                    self.execute_cli(flags, NoEnvironment())
                self.assertEqual(failure.exception.code, 2)
                self.assertTrue(
                    "requires --isolated-only" in error.getvalue()
                    or "not allowed with" in error.getvalue()
                )

    def test_cli_forwards_exact_opt_in_and_preserves_default(self):
        with tempfile.TemporaryDirectory() as private:
            root = Path(private) / "source"
            (root.parent / "deployment-records").mkdir()
            for flags, expected in (([], False), (["--isolated-only", "--entry-checks"], True)):
                with self.subTest(flags=flags):
                    main, stack, flock = self.execute_cli(flags, root)
                    main.assert_called_once_with(
                        isolated_only=expected,
                        task_checks=False,
                        evidence_dir=None,
                        migration_checks=False,
                        contribution_checks=False,
                        rebuild_checks=False,
                        quiltt_origin_checks=False,
                        golden_checks=False,
                        entry_checks=expected,
                    )
                    stack.docker.assert_not_called()
                    flock.flock.assert_called_once()

    def backend(self, *, failed=False):
        storage = Mock(
            exists=Mock(return_value=False), configure=Mock(side_effect=lambda value: value)
        )
        operations, runners, validations, exports = [], [], [], []

        def docker(*arguments, **options):
            operations.append((arguments, options))
            if arguments[0] in {"ps", "network", "build"}:
                return ""
            self.assertEqual(arguments[0], "compose")
            if "config" in arguments:
                return json.dumps({"services": {"postgres": {}}})
            if "-c" in arguments:
                script = arguments[-1]
                if script.startswith("import subprocess, sys, os, re"):
                    tree = ast.parse(script)
                    invocation = tree.body[1].value
                    command = ast.literal_eval(invocation.args[0])
                    env = next(item.value for item in invocation.keywords if item.arg == "env")
                    literal = dict(
                        zip(
                            [ast.literal_eval(key) for key in env.keys if key],
                            [
                                ast.literal_eval(value)
                                for key, value in zip(env.keys, env.values)
                                if key
                            ],
                        )
                    )
                    runners.append((command, literal, options["timeout"]))
                    if failed:
                        raise RuntimeError("Closed test-run failure")
                return ""
            if "/app/scripts/ci-pytest-evidence.py" in arguments:
                validations.append(arguments[arguments.index("--profile") + 1])
            return ""

        stack = SimpleNamespace(
            ROOT=ROOT,
            StackError=RuntimeError,
            docker=Mock(side_effect=docker),
            PASSWORDS=("SYNTHETIC_TEST_PASSWORD",),
            validate_values=Mock(),
            load_env=Mock(side_effect=AssertionError("No shared configuration")),
            check_ownership=Mock(side_effect=AssertionError("No shared ownership")),
            verify_database_target=Mock(side_effect=AssertionError("No shared database")),
            redact=lambda output, values: output,
        )
        exporter = Mock(
            from_runner=Mock(side_effect=lambda compose, profile: exports.append(profile))
        )
        export = SimpleNamespace(EvidenceExport=Mock(return_value=exporter))
        namespace = {
            "__file__": str(SOURCE),
            "STACK": stack,
            "EXPORT": export,
            "BackendPostgresStorage": Mock(return_value=storage),
            "cleanup_backend_resources": Mock(return_value=True),
            "print_backend_failure_diagnostics": Mock(),
            "Path": Path,
            "os": os,
            "sys": sys,
            "hashlib": hashlib,
            "json": json,
            "secrets": secrets,
            "socket": socket,
            "tempfile": tempfile,
        }
        function = next(
            node for node in TREE.body if isinstance(node, ast.FunctionDef) and node.name == "main"
        )
        exec(compile(ast.Module(body=[function], type_ignores=[]), str(SOURCE), "exec"), namespace)
        return SimpleNamespace(
            namespace=namespace,
            main=namespace["main"],
            stack=stack,
            storage=storage,
            operations=operations,
            runners=runners,
            validations=validations,
            exports=exports,
            exporter=export,
        )

    def test_entry_main_rejects_unsafe_direct_call_before_export_or_environment(self):
        for flags in (
            {},
            *(
                {"isolated_only": True, name: True}
                for name in (
                    "task_checks",
                    "migration_checks",
                    "contribution_checks",
                    "rebuild_checks",
                    "quiltt_origin_checks",
                    "golden_checks",
                )
            ),
        ):
            with self.subTest(flags=flags):
                native = self.backend()
                with self.assertRaisesRegex(RuntimeError, "requires --isolated-only"):
                    native.main(entry_checks=True, **flags)
                native.stack.docker.assert_not_called()
                native.stack.validate_values.assert_not_called()
                native.namespace["EXPORT"].EvidenceExport.assert_not_called()

    def run_entry(self, native, private):
        original = tempfile.TemporaryDirectory

        def directory(*, prefix, dir):
            self.assertEqual(prefix, "p003-test-")
            self.assertEqual(dir, ROOT.parent / "deployment-records")
            return original(prefix=prefix, dir=private)

        with (
            patch.object(tempfile, "TemporaryDirectory", directory),
            redirect_stdout(StringIO()) as output,
        ):
            native.main(isolated_only=True, entry_checks=True, evidence_dir=Path(private))
        return output.getvalue()

    def test_positive_main_runs_only_two_modules_current_schema_strict_subset_and_cleanup(self):
        native = self.backend()
        with tempfile.TemporaryDirectory() as private:
            output = self.run_entry(native, private)
        self.assertIn("diagnostic subset, not full regression evidence", output)
        self.assertEqual(len(native.runners), 1)
        command, environment, timeout = native.runners[0]
        self.assertEqual(
            command,
            [
                "python",
                "-m",
                "pytest",
                "-q",
                "--tb=short",
                "--maxfail=1",
                "-p",
                "no:cacheprovider",
                "--junitxml=/tmp/ci-pytest.xml",
                *ENTRY_PATHS,
            ],
        )
        self.assertEqual(environment, {"FINCOPILOT_TEST_SCHEMA": "current"})
        self.assertEqual(timeout, 600)
        self.assertEqual(native.validations, ["backend-entry-checks"])
        self.assertEqual(native.exports, ["backend-entry-checks"])
        self.assertEqual(
            native.exporter.EvidenceExport.call_args.args[2], ("backend-entry-checks",)
        )
        native.stack.load_env.assert_not_called()
        native.storage.create.assert_called_once()
        native.namespace["cleanup_backend_resources"].assert_called_once()
        for path in ENTRY_PATHS:
            self.assertTrue((ROOT / path).is_file())

    def test_failed_entry_run_keeps_failure_cleanup_and_never_exports_passing_subset(self):
        native = self.backend(failed=True)
        with tempfile.TemporaryDirectory() as private:
            with self.assertRaisesRegex(RuntimeError, "Closed test-run failure"):
                self.run_entry(native, private)
        self.assertEqual(native.exports, [])
        self.assertEqual(native.validations, [])
        self.assertEqual(len(native.runners), 1)
        cleanup = native.namespace["cleanup_backend_resources"]
        cleanup.assert_called_once()
        self.assertTrue(cleanup.call_args.kwargs["original_failure"])


if __name__ == "__main__":
    unittest.main()
