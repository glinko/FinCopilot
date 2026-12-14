"""Pure CI image compatibility and failure diagnostics; no Docker or database."""

import ast
import json
import re
import unittest
from contextlib import asynccontextmanager, redirect_stdout
from dataclasses import dataclass
from dataclasses import field as data_field
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

ROOT = Path(__file__).resolve().parents[2]


def functions(path, names, environment):
    environment["__file__"] = str(ROOT / path)
    tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
    selected = [
        node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names
    ]
    assert len(selected) == len(names)
    exec(compile(ast.Module(body=selected, type_ignores=[]), path, "exec"), environment)
    return SimpleNamespace(**{name: environment[name] for name in names})


class ImageCompatibility(unittest.TestCase):
    def fixture(self, image):
        def docker(*args, **_kwargs):
            if args[:3] == ("image", "ls", "-q"):
                return "owned-image\n"
            if args[:2] == ("image", "inspect"):
                # Docker28.0/API1.48: an inspect platform flag is unsupported.
                if "--platform" in args:
                    raise RuntimeError("unsupported inspect flag")
                return json.dumps([image])
            if args[0] == "build":
                return ""
            raise AssertionError("Unexpected Docker operation")

        stack = SimpleNamespace(ROOT=ROOT, docker=Mock(side_effect=docker))
        source = SimpleNamespace(image_fingerprint=lambda root, kind: "current-production-inputs")
        util = SimpleNamespace(
            spec_from_file_location=lambda *_: SimpleNamespace(
                loader=SimpleNamespace(exec_module=lambda _module: None)
            ),
            module_from_spec=lambda _: source,
        )
        module = functions(
            "scripts/verify-tenant-identity.py",
            {"build_review_image"},
            {"S": stack, "Path": Path, "json": json, "importlib": SimpleNamespace(util=util)},
        )
        return module, stack

    def image(self):
        return {
            "Os": "linux",
            "Architecture": "amd64",
            "Config": {"Labels": {"cv.fincopilot.review-source": "current-production-inputs"}},
        }

    def test_matching_current_native_image_reuses_without_platform_inspect(self):
        module, stack = self.fixture(self.image())
        with redirect_stdout(StringIO()) as output:
            module.build_review_image("web", {})
        self.assertIn("production source fingerprint matches", output.getvalue())
        self.assertEqual(stack.docker.call_count, 2)
        self.assertEqual(
            stack.docker.call_args.args,
            ("image", "inspect", "fincopilot-web-tenant-test:dev"),
        )

    def test_foreign_platform_missing_metadata_and_old_source_cannot_reuse(self):
        variants = [
            {"Os": "windows"},
            {"Architecture": "arm64"},
            {"Architecture": None},
            {"Config": None},
            {"Config": {"Labels": None}},
            {"Config": {"Labels": {"cv.fincopilot.review-source": "old-source"}}},
        ]
        for change in variants:
            module, stack = self.fixture({**self.image(), **change})
            with self.subTest(change=change), redirect_stdout(StringIO()) as output:
                module.build_review_image("web", {})
                self.assertNotIn("Reused", output.getvalue())
                builds = [call for call in stack.docker.call_args_list if call.args[0] == "build"]
                self.assertEqual(len(builds), 1)
                self.assertIn(
                    "cv.fincopilot.review-source=current-production-inputs", builds[0].args
                )

    def test_inspect_failure_never_claims_reuse_or_build_success(self):
        module, stack = self.fixture(self.image())
        original = RuntimeError("private Docker diagnostic")
        stack.docker.side_effect = ["owned-image\n", original]
        with redirect_stdout(StringIO()) as output, self.assertRaises(RuntimeError) as caught:
            module.build_review_image("web", {})
        self.assertIs(caught.exception, original)
        self.assertEqual(output.getvalue(), "")
        self.assertEqual(stack.docker.call_count, 2)


class ActivationDiagnostics(unittest.TestCase):
    def setUp(self):
        self.module = functions(
            "tests/backend/integration/test_synthetic_demo.py",
            {"closed_activation_failure"},
            {"re": re},
        )

    def test_suppressed_cause_yields_only_sqlstate_and_static_function_names(self):
        database = RuntimeError("private SQL parameters and financial row")
        database.orig = SimpleNamespace(
            sqlstate="53100",
            diag=SimpleNamespace(
                context='SQL statement "private rows"\n'
                "PL/pgSQL function app.demo_begin(uuid,text,jsonb,text) line 7 at SQL statement\n"
                'SQL statement "private recipient@example.invalid"'
            ),
        )
        domain = RuntimeError("Demo operation unavailable")
        domain.__context__ = database
        domain.__suppress_context__ = True
        before = (domain.__context__, database.orig, database.args)
        result = self.module.closed_activation_failure(domain)
        self.assertEqual(result, [{"sqlstate": "53100", "functions": ["app.demo_begin"]}])
        self.assertEqual((domain.__context__, database.orig, database.args), before)
        self.assertNotIn("private", json.dumps(result))

    def test_invalid_codes_context_and_cycles_remain_bounded_and_nonreflective(self):
        first = RuntimeError("private")
        second = RuntimeError("private")
        first.__cause__ = second
        second.__context__ = first
        for state in ("private-state", 53100, None):
            first.orig = SimpleNamespace(sqlstate=state)
            with self.subTest(state=state):
                self.assertEqual(self.module.closed_activation_failure(first), [])
        first.orig = SimpleNamespace(
            sqlstate="57014",
            diag=SimpleNamespace(context="PL/pgSQL function app.demo_begin()\n" * 40),
        )
        result = self.module.closed_activation_failure(first)
        self.assertEqual(result, [{"sqlstate": "57014", "functions": ["app.demo_begin"] * 8}])

    def test_sql_literals_and_unknown_function_names_never_become_diagnostic_labels(self):
        error = RuntimeError("private")
        error.orig = SimpleNamespace(
            sqlstate="53100",
            diag=SimpleNamespace(
                context=(
                    'SQL statement "PL/pgSQL function app.demo_begin(private)"\n'
                    "PL/pgSQL function app.private_financial_label()\n"
                    "PL/pgSQL function worker.private_financial_label()\n"
                )
            ),
        )
        self.assertEqual(
            self.module.closed_activation_failure(error), [{"sqlstate": "53100", "functions": []}]
        )


class ActivationFailurePreservation(unittest.IsolatedAsyncioTestCase):
    async def test_create_preserves_original_failure_and_attaches_only_closed_note(self):
        await self.check_failure()

    async def test_diagnostic_helper_failure_preserves_original(self):
        await self.check_failure(helper_error=True)

    async def test_note_failure_preserves_original(self):
        await self.check_failure(note_error=True)

    async def check_failure(self, helper_error=False, note_error=False):
        class ValidationFailure(Exception):
            def add_note(self, note):
                if note_error:
                    raise RuntimeError("private note failure")
                super().add_note(note)

        error = ValidationFailure("original private args")
        cause, context = RuntimeError("private cause"), RuntimeError("private context")
        error.__cause__, error.__context__ = cause, context
        error.orig = SimpleNamespace(
            sqlstate="53100",
            diag=SimpleNamespace(
                context=('PL/pgSQL function app.demo_begin(uuid) line 1\nSQL statement "private"')
            ),
        )
        finished = []

        @asynccontextmanager
        async def transaction(_factory, _actor):
            try:
                yield SimpleNamespace()
            finally:
                finished.append(True)

        diagnostic = functions(
            "tests/backend/integration/test_synthetic_demo.py",
            {"closed_activation_failure"},
            {"re": re},
        ).closed_activation_failure
        tree = ast.parse((ROOT / "tests/backend/integration/test_synthetic_demo.py").read_text())
        node = next(
            node
            for node in tree.body
            if isinstance(node, ast.ClassDef) and node.name == "Activations"
        )
        activate = AsyncMock(side_effect=error)
        environment = {
            "dataclass": dataclass,
            "field": data_field,
            "json": json,
            "tenant_transaction": transaction,
            "activate": activate,
            "load_settings": lambda: SimpleNamespace(instance_id="owned-instance"),
            "DBAPIError": ValidationFailure,
            "FinancialAccessDenied": ValidationFailure,
            "FinancialConflict": ValidationFailure,
            "FinancialValidation": ValidationFailure,
            "closed_activation_failure": Mock(side_effect=RuntimeError("private diagnostic"))
            if helper_error
            else diagnostic,
        }
        exec(
            compile(ast.Module(body=[node], type_ignores=[]), "actual-activation-tracker", "exec"),
            environment,
        )
        tracker = environment["Activations"](object())
        with self.assertRaises(ValidationFailure) as caught:
            await tracker.create(object(), object())
        self.assertIs(caught.exception, error)
        self.assertEqual(type(caught.exception), ValidationFailure)
        self.assertEqual(error.args, ("original private args",))
        self.assertIs(error.__cause__, cause)
        self.assertIs(error.__context__, context)
        self.assertEqual(finished, [True])
        self.assertEqual(tracker.pending, {})
        activate.assert_awaited_once()
        if helper_error or note_error:
            self.assertFalse(hasattr(error, "__notes__"))
        else:
            self.assertEqual(
                error.__notes__,
                [
                    'Synthetic activation failed: [{"sqlstate": "53100", "functions": ["app.demo_begin"]}]'
                ],
            )


class BackendResourceDiagnostics(unittest.TestCase):
    def setUp(self):
        self.stack = SimpleNamespace(docker=Mock())
        self.module = functions(
            "scripts/verify-backend.py",
            {
                "owned_postgres_failure_state",
                "bounded_storage_fields",
                "closed_postgres_log_categories",
                "print_backend_failure_diagnostics",
            },
            {"STACK": self.stack, "json": json, "re": re},
        )

    def fixture(self):
        return {
            "Config": {
                "Labels": {
                    "com.docker.compose.project": "owned-project",
                    "com.docker.compose.service": "postgres",
                    "cv.fincopilot.test-run": "owned-nonce",
                },
                "Env": ["PRIVATE_PASSWORD=never-reflect-this"],
            },
            "State": {
                "Status": "exited",
                "ExitCode": 137,
                "OOMKilled": True,
                "Error": "never-reflect-this",
                "Health": {"Log": [{"Output": "never-reflect-this"}]},
            },
        }

    def test_exact_owner_state_projects_only_closed_fields(self):
        result = self.module.owned_postgres_failure_state(
            [self.fixture()], "owned-project", "owned-nonce"
        )
        self.assertEqual(result, {"state": "exited", "exit_code": 137, "oom_killed": True})
        self.assertNotIn("never-reflect-this", json.dumps(result))

    def test_foreign_ownership_and_untrusted_state_refuse(self):
        for field in (
            "com.docker.compose.project",
            "com.docker.compose.service",
            "cv.fincopilot.test-run",
        ):
            value = self.fixture()
            value["Config"]["Labels"][field] = "foreign"
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.module.owned_postgres_failure_state([value], "owned-project", "owned-nonce")
        for key, invalid in (
            ("Status", "secret"),
            ("ExitCode", True),
            ("ExitCode", 256),
            ("OOMKilled", 1),
        ):
            value = self.fixture()
            value["State"][key] = invalid
            with self.subTest(field=key, value=invalid), self.assertRaises(ValueError):
                self.module.owned_postgres_failure_state([value], "owned-project", "owned-nonce")
        for items in ([], [self.fixture(), self.fixture()], {}):
            with self.subTest(count=len(items)), self.assertRaises(ValueError):
                self.module.owned_postgres_failure_state(items, "owned-project", "owned-nonce")

    def test_storage_fields_reject_extra_keys_booleans_negative_and_overflow(self):
        for value in (
            {"bytes": True},
            {"bytes": -1},
            {"bytes": 2**63},
            {"bytes": "private"},
            {"bytes": 1, "private": "never-reflect-this"},
        ):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.module.bounded_storage_fields(value, ("bytes",))
        self.assertEqual(self.module.bounded_storage_fields({"bytes": 0}, ("bytes",)), {"bytes": 0})

    def test_log_projection_is_bounded_fixed_booleans_without_raw_lines(self):
        value = "private secret No space left on device; too many connections; out of memory; Read-only file system"
        result = self.module.closed_postgres_log_categories(value)
        self.assertEqual(
            result,
            {
                "disk_full": True,
                "connection_slots": True,
                "process_oom": True,
                "readonly_fs": True,
            },
        )
        self.assertNotIn("private", json.dumps(result))
        for invalid in (None, "x" * 131073):
            with self.subTest(kind=type(invalid).__name__), self.assertRaises(ValueError):
                self.module.closed_postgres_log_categories(invalid)

    def compose(self, *args, **_kwargs):
        if args == ("ps", "-aq", "postgres"):
            return "a" * 64
        if args == ("logs", "--no-color", "--tail", "100", "postgres"):
            return "owned postgres: No space left on device private row\n"
        if args[:5] == ("exec", "-T", "postgres", "psql", "-U"):
            return '{"database_bytes":100,"wal_bytes":50}'
        if args[:4] == ("exec", "-T", "postgres", "stat"):
            return "4096 49152 0\n"
        raise AssertionError("Unexpected diagnostic operation")

    def test_actual_closed_counters_and_oom_print_without_raw_inspect(self):
        self.stack.docker.return_value = json.dumps([self.fixture()])
        with redirect_stdout(StringIO()) as output:
            self.module.print_backend_failure_diagnostics(
                self.compose, "owned-project", "owned-nonce"
            )
        result = json.loads(output.getvalue())
        self.assertEqual(result["postgres"]["oom_killed"], True)
        self.assertEqual(result["log_categories"]["disk_full"], True)
        self.assertEqual(result["database_storage"], {"database_bytes": 100, "wal_bytes": 50})
        self.assertEqual(result["data_storage"], {"total_bytes": 201326592, "available_bytes": 0})
        self.assertNotIn("never-reflect-this", output.getvalue())

    def test_foreign_container_cannot_trigger_storage_commands(self):
        foreign = self.fixture()
        foreign["Config"]["Labels"]["cv.fincopilot.test-run"] = "foreign"
        self.stack.docker.return_value = json.dumps([foreign])
        compose = Mock(side_effect=self.compose)
        with redirect_stdout(StringIO()) as output:
            self.module.print_backend_failure_diagnostics(compose, "owned-project", "owned-nonce")
        self.assertEqual(compose.call_count, 1)
        self.assertEqual(
            json.loads(output.getvalue()),
            {"event": "backend_failure_resources", "postgres": "unavailable"},
        )

    def test_database_error_still_reports_filesystem_evidence_without_raw_error(self):
        self.stack.docker.return_value = json.dumps([self.fixture()])

        def compose(*args, **kwargs):
            if "psql" in args:
                raise RuntimeError("never-reflect-this SQL values")
            return self.compose(*args, **kwargs)

        with redirect_stdout(StringIO()) as output:
            self.module.print_backend_failure_diagnostics(compose, "owned-project", "owned-nonce")
        result = json.loads(output.getvalue())
        self.assertEqual(result["database_storage"], "unavailable")
        self.assertEqual(result["data_storage"]["available_bytes"], 0)
        self.assertTrue(result["postgres"]["oom_killed"])
        self.assertNotIn("never-reflect-this", output.getvalue())

    def test_invalid_filesystem_values_are_not_reported_as_capacity_proof(self):
        self.stack.docker.return_value = json.dumps([self.fixture()])
        for storage in ("private volume path", "4096 10 11", "0 10 1", "99999999999999999999 10 1"):

            def compose(*args, **kwargs):
                if "stat" in args:
                    return storage
                return self.compose(*args, **kwargs)

            with self.subTest(storage=storage), redirect_stdout(StringIO()) as output:
                self.module.print_backend_failure_diagnostics(
                    compose, "owned-project", "owned-nonce"
                )
                result = json.loads(output.getvalue())
                self.assertEqual(result["data_storage"], "unavailable")
                self.assertEqual(result["database_storage"]["database_bytes"], 100)
                self.assertNotIn(storage, output.getvalue())

    def test_failed_counters_and_output_cannot_replace_original_exception(self):
        original = RuntimeError("original private failure")
        self.stack.docker.side_effect = RuntimeError("private Docker failure")
        with self.assertRaises(RuntimeError) as caught:
            try:
                raise original
            except RuntimeError:
                with patch("builtins.print", side_effect=BrokenPipeError("private pipe")):
                    self.module.print_backend_failure_diagnostics(
                        self.compose, "owned-project", "owned-nonce"
                    )
                raise
        self.assertIs(caught.exception, original)


if __name__ == "__main__":
    unittest.main()
