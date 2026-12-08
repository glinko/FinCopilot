"""Load evidence/resource negatives; no Docker, live environment or provisioning."""

import ast
import asyncio
import copy
import hashlib
import importlib.util
import json
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]


def load(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), ROOT / "scripts" / (name + ".py")
    )
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


HARNESS = load("verify-phase1-load")
GUARD = load("ci-pytest-evidence")
FIXTURE = hashlib.sha256(
    (ROOT / "tests/backend/integration/p125_load_support.py").read_bytes()
).hexdigest()


def plan():
    return {
        "scope": "authorized_owner_rls",
        "node_types": ["Index Scan", "Limit", "Nested Loop"],
        "estimated_rows": 250,
        "estimated_cost": 123.45,
    }


def capacity():
    relations = {
        name: {"data_bytes": 512, "index_bytes": 512, "total_bytes": 1024}
        for name in HARNESS.RELATIONS
    }
    return dict(
        profile="capacity",
        records=10000,
        setup_seconds=1.25,
        fixture_sha256=FIXTURE,
        baseline_database_bytes=10000,
        database_bytes=20000,
        relations_before=copy.deepcopy(relations),
        relations_after=relations,
        wal_growth_bytes=2000,
        aggregate_target=1000000,
        projected_relation_growth_bytes=400000,
        unrecycled_wal_projection_bytes=200000,
        conservative_planning_bytes=1024 * 1024 * 1024,
        planning_is_guaranteed_bound=False,
        protected_plan=plan(),
    )


def api_diagnostics(failures=0):
    statuses = dict.fromkeys(
        ("200", "400", "401", "403", "404", "409", "422", "429", "500", "503", "other"), 0
    )
    statuses.update({"200": 50 - failures, "503": failures})
    return {
        "http_status_counts": statuses,
        "api_stage_counts": {
            "admission_attempts": 50,
            "admission_ok": 50 - failures,
            "admission_denied": failures,
            "journal_acquire_unavailable": failures,
            "history_page_entered": 50 - failures,
            "history_page_completed": 50 - failures,
        },
        "post_burst_http_status": 200,
        "post_burst_seconds": 0.25,
        "selected_session_count": 1,
        "distinct_session_count": 1,
        "session_setup_seconds": 0.1,
    }


class Phase1LoadHarness(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "receipt.json"

    def options(self, profile="capacity", **changes):
        values = dict(
            profile=profile,
            capacity_receipt=None,
            postgres_memory_mib=None,
            tmpfs_mib=None,
            budget_model="conservative",
        )
        return SimpleNamespace(**{**values, **changes})

    def receipt(self, **changes):
        value = dict(
            schema_version=1,
            profile="capacity",
            source_commit="a" * 40,
            source_digest="b" * 64,
            status="passed",
            cleanup_verified=True,
            database_loss_verified=True,
            cases=1,
            skipped=0,
            capacity=capacity(),
        )
        HARNESS.write_new(self.path, {**value, **changes})

    def test_default_cpu_keeps_every_existing_profile_override_unchanged(self):
        for profile in HARNESS.CASE_NAMES:
            with self.subTest(profile=profile):
                self.assertEqual(HARNESS.postgres_cpu_budget(profile, 0.5), {})
                self.assertEqual(HARNESS.verify_postgres_cpu(0.5, 500_000_000), 500_000_000)
        source = (ROOT / "infrastructure/compose/backend-test.yaml").read_text()
        self.assertIn("    cpus: 0.50", source)

    def test_one_cpu_is_explicit_aggregate_only_with_existing_host_headroom(self):
        self.assertEqual(HARNESS.postgres_cpu_budget("aggregate", 1.0, 4, 2.999), {"cpus": 1.0})
        for profile in set(HARNESS.CASE_NAMES) - {"aggregate"}:
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                HARNESS.postgres_cpu_budget(profile, 1.0, 4, 0.0)
        for count, load_average in (
            (None, 0.0),
            (True, 0.0),
            (3, 0.0),
            (4, None),
            (4, True),
            (4, -0.01),
            (4, 3.0),
            (4, float("inf")),
            (4, float("nan")),
        ):
            with self.subTest(count=count, load_average=load_average):
                with self.assertRaises(ValueError):
                    HARNESS.postgres_cpu_budget("aggregate", 1.0, count, load_average)
        for value in (True, 1, "1.0", 0.75, 2.0, float("nan")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                HARNESS.postgres_cpu_budget("aggregate", value, 4, 0.0)

    def test_actual_cpu_evidence_rejects_unlimited_mismatched_or_untyped_quota(self):
        self.assertEqual(HARNESS.verify_postgres_cpu(1.0, 1_000_000_000), 1_000_000_000)
        for cpus, actual in (
            (1.0, 500_000_000),
            (0.5, 1_000_000_000),
            (1.0, 0),
            (1.0, None),
            (1.0, True),
            (1.0, "1000000000"),
            (1.0, 1_000_000_000.0),
            (1, 1_000_000_000),
        ):
            with self.subTest(cpus=cpus, actual=actual), self.assertRaises(ValueError):
                HARNESS.verify_postgres_cpu(cpus, actual)

    def test_cpu_preflight_precedes_image_work_and_inspection_selects_only_quota(self):
        execute = next(
            node
            for node in ast.parse((ROOT / "scripts/verify-phase1-load.py").read_text()).body
            if isinstance(node, ast.FunctionDef) and node.name == "execute"
        )
        calls = list(ast.walk(execute))
        preflight = next(
            node.lineno
            for node in calls
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "postgres_cpu_budget"
        )
        image_work = next(
            node.lineno
            for node in calls
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "docker"
            and any(isinstance(arg, ast.Constant) and arg.value == "build" for arg in node.args)
        )
        self.assertLess(preflight, image_work)
        quota_inspection = next(
            node
            for node in calls
            if isinstance(node, ast.Call)
            and any(
                isinstance(arg, ast.Constant) and arg.value == "{{json .HostConfig.NanoCpus}}"
                for arg in node.args
            )
        )
        self.assertEqual(ast.unparse(quota_inspection.args[-1]), "postgres_ids[0]")
        self.assertNotIn("Config.Env", ast.unparse(quota_inspection))

    def test_capacity_uses_existing_golden_geometry_and_exact_preflight(self):
        self.assertEqual(
            HARNESS.capacity_budget(self.options(), 1536 * HARNESS.MIB, FIXTURE, "b" * 64),
            (768, 512, None),
        )
        with self.assertRaises(ValueError):
            HARNESS.capacity_budget(self.options(), 1536 * HARNESS.MIB - 1, FIXTURE, "b" * 64)
        with self.assertRaises(ValueError):
            HARNESS.capacity_budget(
                self.options(tmpfs_mib=2048), 8192 * HARNESS.MIB, FIXTURE, "b" * 64
            )

    def test_million_requires_measured_receipt_and_explicit_budget(self):
        with self.assertRaises(ValueError):
            HARNESS.capacity_budget(
                self.options("aggregate"), 16384 * HARNESS.MIB, FIXTURE, "b" * 64
            )
        self.receipt()
        options = self.options(
            "aggregate", capacity_receipt=self.path, postgres_memory_mib=1536, tmpfs_mib=1024
        )
        memory, tmpfs, measured = HARNESS.capacity_budget(
            options, 2560 * HARNESS.MIB, FIXTURE, "b" * 64
        )
        self.assertEqual((memory, tmpfs, measured["records"]), (1536, 1024, 10000))
        for changed in (dict(tmpfs_mib=1023), dict(postgres_memory_mib=1024)):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                HARNESS.capacity_budget(
                    SimpleNamespace(**{**vars(options), **changed}),
                    8192 * HARNESS.MIB,
                    FIXTURE,
                    "b" * 64,
                )
        with self.assertRaises(ValueError):
            HARNESS.capacity_budget(options, 2560 * HARNESS.MIB - 1, FIXTURE, "b" * 64)
        with self.assertRaises(ValueError):
            HARNESS.capacity_budget(options, 8192 * HARNESS.MIB, FIXTURE, "c" * 64)

    def test_checkpoint_trial_respects_selected_floor_source_and_current_memory(self):
        self.receipt(
            capacity={
                **capacity(),
                "projected_relation_growth_bytes": 2_400_000_001,
                "conservative_planning_bytes": 10_000_000_000,
            }
        )
        options = self.options(
            "aggregate",
            capacity_receipt=self.path,
            budget_model="checkpoint-bounded",
            postgres_memory_mib=3256,
            tmpfs_mib=3000,
        )
        memory, tmpfs, measured = HARNESS.capacity_budget(
            options, 4335 * HARNESS.MIB, FIXTURE, "b" * 64
        )
        self.assertEqual((memory, tmpfs), (3256, 3000))
        self.assertTrue(
            HARNESS.CAPACITY_BUDGET.minimum_volume_bytes(measured, options.budget_model)
            <= tmpfs * HARNESS.MIB
        )
        for changes in (
            {"budget_model": "conservative"},
            {"budget_model": "unknown"},
            {"tmpfs_mib": 1024},
            {"postgres_memory_mib": 3255},
        ):
            with self.subTest(changes=list(changes)), self.assertRaises(ValueError):
                HARNESS.capacity_budget(
                    SimpleNamespace(**{**vars(options), **changes}),
                    4335 * HARNESS.MIB,
                    FIXTURE,
                    "b" * 64,
                )
        with self.assertRaises(ValueError):
            HARNESS.capacity_budget(options, 4280 * HARNESS.MIB - 1, FIXTURE, "b" * 64)
        with self.assertRaises(ValueError):
            HARNESS.capacity_budget(options, 4335 * HARNESS.MIB, FIXTURE, "c" * 64)
        for profile in ("capacity", "profile", "connections", "webhooks", "api"):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                HARNESS.capacity_budget(
                    self.options(profile, budget_model="checkpoint-bounded"),
                    8192 * HARNESS.MIB,
                    FIXTURE,
                    "b" * 64,
                )

    def test_large_profile_budget_is_explicitly_bounded_and_other_defaults_unchanged(self):
        self.assertEqual(
            HARNESS.capacity_budget(self.options("profile"), 2048 * HARNESS.MIB, FIXTURE, "b" * 64),
            (1280, 1024, None),
        )
        with self.assertRaises(ValueError):
            HARNESS.capacity_budget(
                self.options("profile"), 2048 * HARNESS.MIB - 1, FIXTURE, "b" * 64
            )
        for changes in (
            {"postgres_memory_mib": 1280},
            {"postgres_memory_mib": 1100, "tmpfs_mib": 1024},
        ):
            with self.assertRaises(ValueError):
                HARNESS.capacity_budget(
                    self.options("profile", **changes), 8192 * HARNESS.MIB, FIXTURE, "b" * 64
                )
        self.assertEqual(
            HARNESS.capacity_budget(self.options("api"), 1536 * HARNESS.MIB, FIXTURE, "b" * 64),
            (768, 512, None),
        )
        self.assertIsNone(HARNESS.CAPACITY_BUDGET.owned_postgres_command("api", "conservative"))

    def test_actual_checkpoint_settings_are_required_without_claiming_expected_as_actual(self):
        actual = HARNESS.CAPACITY_BUDGET.expected_postgres_settings("checkpoint-bounded")
        row = {
            "profile": "aggregate",
            "operations": 1,
            "failures": 0,
            "error_rate": 0.0,
            "budget_model": "checkpoint-bounded",
            "minimum_volume_bytes": 3000 * HARNESS.MIB,
            "actual_postgres_settings": actual,
        }
        self.assertEqual(HARNESS.validate_observations("aggregate", [row], FIXTURE), [row])
        for changes in (
            {"fsync": "off"},
            {"full_page_writes": "off"},
            {"max_wal_size": "1GB"},
            {"archive_mode": "on"},
            {"replication_slots": 1},
            {"replication_slots": False},
            {"private_identifier": "forbidden"},
        ):
            with self.subTest(changes=list(changes)), self.assertRaises(ValueError):
                HARNESS.validate_observations(
                    "aggregate",
                    [{**row, "actual_postgres_settings": {**actual, **changes}}],
                    FIXTURE,
                )
        with self.assertRaises(ValueError):
            HARNESS.validate_observations("api", [{**row, "profile": "api"}], FIXTURE)
        for field in ("budget_model", "minimum_volume_bytes", "actual_postgres_settings"):
            reduced = {key: value for key, value in row.items() if key != field}
            with self.subTest(field=field), self.assertRaises(ValueError):
                HARNESS.validate_observations("aggregate", [reduced], FIXTURE)

    def test_partial_failed_or_unverified_capacity_cannot_authorize_million(self):
        for change in (
            dict(status="pending_cleanup"),
            dict(status="failed"),
            dict(cleanup_verified=False),
            dict(database_loss_verified=False),
            dict(cases=0),
            dict(skipped=1),
        ):
            with self.subTest(change=change):
                self.receipt(**change)
                try:
                    options = self.options(
                        "aggregate",
                        capacity_receipt=self.path,
                        postgres_memory_mib=1536,
                        tmpfs_mib=1024,
                    )
                    with self.assertRaises(ValueError):
                        HARNESS.capacity_budget(options, 8192 * HARNESS.MIB, FIXTURE, "b" * 64)
                finally:
                    self.path.unlink()

    def test_capacity_rejects_extra_sensitive_fields_wrong_fixture_and_nonfinite_numbers(self):
        self.assertEqual(HARNESS.validate_capacity(capacity(), FIXTURE)["records"], 10000)
        for change in (
            dict(provider_token="forbidden"),
            dict(records=True),
            dict(setup_seconds=float("nan")),
            dict(fixture_sha256="c" * 64),
            dict(planning_is_guaranteed_bound=True),
        ):
            with self.subTest(keys=list(change)), self.assertRaises(ValueError):
                HARNESS.validate_capacity({**capacity(), **change}, FIXTURE)

    def test_receipts_are_private_and_previous_run_cannot_be_overwritten(self):
        HARNESS.write_new(self.path, {"technical_counter": 1})
        self.assertEqual(HARNESS.private_read(self.path), {"technical_counter": 1})
        if os.name == "posix":
            self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        with self.assertRaises(FileExistsError):
            HARNESS.write_new(self.path, {"technical_counter": 2})

    def test_exact_profile_case_names_exist_in_current_source_and_evidence(self):
        tree = ast.parse((ROOT / "tests/backend/integration/p125_load_cases.py").read_text())
        names = {node.name for node in tree.body if isinstance(node, ast.AsyncFunctionDef)}
        self.assertEqual(set(HARNESS.CASE_NAMES), set(GUARD.LOAD_CASES))
        self.assertEqual(HARNESS.CASE_NAMES, GUARD.LOAD_CASES)
        self.assertTrue(set(HARNESS.CASE_NAMES.values()) <= names)
        # Adding exact load profiles never changes the full current/worker gates.
        self.assertEqual(
            (GUARD.MINIMUM_CASES["workers"], GUARD.MINIMUM_CASES["backend-current"]), (128, 128)
        )

    def xml(self, profile, *, name=None, problem=None, extra=False):
        classname, expected = GUARD.LOAD_IDENTITIES["phase1-load-" + profile]
        suite = ET.Element(
            "testsuite",
            tests="2" if extra else "1",
            errors="0",
            failures="0",
            skipped="1" if problem else "0",
        )
        row = ET.SubElement(suite, "testcase", classname=classname, name=name or expected)
        if problem:
            ET.SubElement(row, "skipped", type=problem, message="not permitted")
        if extra:
            ET.SubElement(suite, "testcase", classname=classname, name="test_unselected")
        self.path.write_bytes(ET.tostring(suite))
        return self.path

    def test_load_evidence_requires_exact_identity_and_zero_skips_xfails(self):
        for profile in HARNESS.CASE_NAMES:
            evidence = "phase1-load-" + profile
            self.assertEqual(GUARD.validate(self.xml(profile), evidence), (1, 0))
            for arguments in (
                dict(name="test_other_profile"),
                dict(extra=True),
                dict(problem="pytest.skip"),
                dict(problem="pytest.xfail"),
            ):
                with (
                    self.subTest(profile=profile, arguments=arguments),
                    self.assertRaises(ValueError),
                ):
                    GUARD.validate(self.xml(profile, **arguments), evidence)

    def test_output_preflight_rejects_missing_parent_before_native_work(self):
        with self.assertRaises(ValueError):
            HARNESS.validate_target(self.path.parent / "missing" / "receipt.json")
        with self.assertRaises(ValueError):
            HARNESS.validate_target(Path("relative-receipt.json"))
        if os.name == "posix":
            self.path.parent.chmod(0o755)
            try:
                with self.assertRaises(ValueError):
                    HARNESS.validate_target(self.path)
            finally:
                self.path.parent.chmod(0o700)

    def test_observations_reject_payload_fields_nonfinite_and_unbounded_labels(self):
        value = {
            "profile": "api",
            "operations": 50,
            "failures": 0,
            "p95_seconds": 0.6,
            "transport": "asgi_in_process_real_pg_bff",
            **api_diagnostics(),
        }
        # Numeric failed-performance evidence remains available; JUnit still
        # prevents it from becoming a passing profile receipt.
        self.assertEqual(HARNESS.validate_observations("api", [value], FIXTURE), [value])
        for changes in (
            {"csv_text": "forbidden"},
            {"transport": "external-or-private-id"},
            {"p95_seconds": float("inf")},
            {"operations": True},
        ):
            with self.subTest(changes=list(changes)), self.assertRaises(ValueError):
                HARNESS.validate_observations("api", [{**value, **changes}], FIXTURE)
        with self.assertRaises(ValueError):
            HARNESS.validate_observations("api", [value, value], FIXTURE)

    def test_actual_plan_summary_accepts_only_closed_nodes_and_finite_estimates(self):
        self.assertEqual(HARNESS.validate_plan(plan()), plan())
        changes = [
            {"Filter": "forbidden raw predicate"},
            {"Plans": []},
            {"scope": "different"},
            {"node_types": ["private-account-identifier"]},
            {"node_types": ["Limit", "Limit"]},
            {"node_types": []},
            {"estimated_rows": True},
            {"estimated_rows": -1},
            {"estimated_cost": float("nan")},
            {"estimated_cost": float("inf")},
            {"estimated_cost": "123.45"},
        ]
        for change in changes:
            with self.subTest(keys=list(change)), self.assertRaises(ValueError):
                HARNESS.validate_plan({**plan(), **change})
        with self.assertRaises(ValueError):
            HARNESS.validate_capacity(
                {**capacity(), "protected_plan": {**plan(), "Filter": "raw"}}, FIXTURE
            )

    def test_current_error_rate_and_provider_attempt_counters_are_numeric_and_consistent(self):
        row = {
            "profile": "api",
            "operations": 50,
            "failures": 2,
            "error_rate": 0.04,
            "provider_acquisition_attempts": 0,
            **api_diagnostics(2),
        }
        self.assertEqual(HARNESS.validate_observations("api", [row], FIXTURE), [row])
        for changes in (
            {"error_rate": 2},
            {"error_rate": 0.0},
            {"error_rate": float("nan")},
            {"provider_acquisition_attempts": True},
            {"provider_acquisition_attempts": -1},
        ):
            with self.subTest(changes=list(changes)), self.assertRaises(ValueError):
                HARNESS.validate_observations("api", [{**row, **changes}], FIXTURE)
        profile = {
            "profile": "profile",
            "operations": 500,
            "failures": 0,
            "error_rate": 0.0,
            "protected_plan": plan(),
        }
        self.assertEqual(
            len(HARNESS.validate_observations("profile", [profile, profile], FIXTURE)), 2
        )

    def test_api_diagnostics_retain_failures_without_accepting_payload_or_inconsistent_counts(self):
        row = {
            "profile": "api",
            "operations": 50,
            "failures": 48,
            "error_rate": 0.96,
            **api_diagnostics(48),
        }
        self.assertEqual(HARNESS.validate_observations("api", [row], FIXTURE), [row])
        for field in ("http_status_counts", "api_stage_counts"):
            for changes in (
                {"private_payload": "forbidden"},
                {next(iter(row[field])): True},
                {next(iter(row[field])): 1.0},
                {next(iter(row[field])): -1},
                {next(iter(row[field])): 51},
            ):
                candidate = {**row, field: {**row[field], **changes}}
                with self.subTest(field=field, keys=list(changes)), self.assertRaises(ValueError):
                    HARNESS.validate_observations("api", [candidate], FIXTURE)
            missing = {key: value for key, value in row.items() if key != field}
            with self.subTest(missing=field), self.assertRaises(ValueError):
                HARNESS.validate_observations("api", [missing], FIXTURE)
        for field, changes in (
            ("http_status_counts", {"503": 47}),
            ("http_status_counts", {"200": 3, "503": 47}),
            ("api_stage_counts", {"admission_attempts": 49}),
            ("api_stage_counts", {"admission_ok": 3}),
            ("api_stage_counts", {"history_page_entered": 3}),
            ("api_stage_counts", {"history_page_completed": 3}),
            ("api_stage_counts", {"history_page_completed": 1}),
        ):
            with self.subTest(field=field, changes=changes), self.assertRaises(ValueError):
                HARNESS.validate_observations(
                    "api", [{**row, field: {**row[field], **changes}}], FIXTURE
                )
        with self.assertRaises(ValueError):
            HARNESS.validate_observations(
                "connections", [{**row, "profile": "connections"}], FIXTURE
            )
        with self.assertRaises(ValueError):
            HARNESS.validate_observations("api", [{**row, "operations": 49}], FIXTURE)
        for changes in (
            {"post_burst_http_status": True},
            {"post_burst_http_status": 200.0},
            {"post_burst_http_status": 99},
            {"post_burst_http_status": 600},
            {"post_burst_http_status": "private body"},
            {"post_burst_seconds": True},
            {"post_burst_seconds": float("inf")},
            {"post_burst_seconds": -0.1},
        ):
            with self.subTest(fields=list(changes)), self.assertRaises(ValueError):
                HARNESS.validate_observations("api", [{**row, **changes}], FIXTURE)
        # Recovery failure is retained as diagnostic evidence, never promoted
        # to a passing strict JUnit profile by the observation parser.
        failed_recovery = {**row, "post_burst_http_status": 503}
        self.assertEqual(
            HARNESS.validate_observations("api", [failed_recovery], FIXTURE), [failed_recovery]
        )

    def test_actual_api_spies_delegate_arguments_results_and_original_failures(self):
        tree = ast.parse((ROOT / "tests/backend/integration/p125_load_cases.py").read_text())
        case = next(
            node
            for node in tree.body
            if isinstance(node, ast.AsyncFunctionDef)
            and node.name == "test_fifty_authenticated_api_clients_preserve_local_reads"
        )
        names = {"measured_admission", "measured_acquire", "measured_page"}
        spies = [
            node
            for node in case.body
            if isinstance(node, ast.AsyncFunctionDef) and node.name in names
        ]
        self.assertEqual({node.name for node in spies}, names)
        counters = dict.fromkeys(api_diagnostics()["api_stage_counts"], 0)
        calls = []
        marker, lease, payload = object(), object(), object()
        unavailable = type("PrivacyUnavailable", (Exception,), {})
        failure = unavailable()
        admission_results = iter((True, False, failure))
        acquire_results = iter((lease, failure))
        page_results = iter((payload, failure))

        async def delegate(kind, values, *args, **kwargs):
            calls.append((kind, args, kwargs))
            result = next(values)
            if isinstance(result, BaseException):
                raise result
            return result

        async def admission(*args, **kwargs):
            return await delegate("admission", admission_results, *args, **kwargs)

        async def acquire(*args, **kwargs):
            return await delegate("acquire", acquire_results, *args, **kwargs)

        async def page(*args, **kwargs):
            return await delegate("page", page_results, *args, **kwargs)

        namespace = {
            "stages": counters,
            "PrivacyUnavailable": unavailable,
            "original_admission": admission,
            "original_acquire": acquire,
            "original_page": page,
        }
        exec(
            compile(ast.Module(body=spies, type_ignores=[]), "<actual-api-spies>", "exec"),
            namespace,
        )

        async def exercise():
            self.assertIs(await namespace["measured_admission"](marker, value=2), True)
            self.assertIs(await namespace["measured_admission"](marker, value=2), False)
            self.assertIs(await namespace["measured_acquire"](marker, wait_seconds=2.0), lease)
            self.assertIs(await namespace["measured_page"](marker, limit=25), payload)
            for spy, kwargs in (
                ("measured_admission", {"value": 2}),
                ("measured_acquire", {"wait_seconds": 2.0}),
                ("measured_page", {"limit": 25}),
            ):
                with self.assertRaises(unavailable) as caught:
                    await namespace[spy](marker, **kwargs)
                self.assertIs(caught.exception, failure)

        asyncio.run(exercise())
        self.assertEqual(
            counters,
            {
                "admission_attempts": 3,
                "admission_ok": 1,
                "admission_denied": 2,
                "journal_acquire_unavailable": 1,
                "history_page_entered": 2,
                "history_page_completed": 1,
            },
        )
        self.assertEqual(len(calls), 7)
        for kind, args, kwargs in calls:
            self.assertEqual(args, (marker,))
            self.assertEqual(
                kwargs,
                {
                    "admission": {"value": 2},
                    "acquire": {"wait_seconds": 2.0},
                    "page": {"limit": 25},
                }[kind],
            )

    def test_api_session_control_is_explicit_bounded_and_rejects_other_profiles(self):
        self.assertEqual(HARNESS.api_session_count("api", None), 1)
        self.assertEqual(HARNESS.api_session_count("api", 1), 1)
        self.assertEqual(HARNESS.api_session_count("api", 50), 50)
        for value in (True, "50", 1.0, 0, 2, 51):
            with self.subTest(value=value), self.assertRaises(ValueError):
                HARNESS.api_session_count("api", value)
        for profile in set(HARNESS.CASE_NAMES) - {"api"}:
            self.assertIsNone(HARNESS.api_session_count(profile, None))
            for value in (1, 50):
                with self.subTest(profile=profile, value=value), self.assertRaises(ValueError):
                    HARNESS.api_session_count(profile, value)
        row = {"profile": "api", "operations": 50, "failures": 0, **api_diagnostics()}
        distinct = {**row, "selected_session_count": 50, "distinct_session_count": 50}
        self.assertEqual(HARNESS.validate_observations("api", [distinct], FIXTURE), [distinct])
        for changes in (
            {"selected_session_count": True},
            {"selected_session_count": 2},
            {"distinct_session_count": 1},
            {"distinct_session_count": 50.0},
            {"session_setup_seconds": True},
            {"session_setup_seconds": -1},
            {"session_setup_seconds": float("nan")},
        ):
            with self.subTest(fields=list(changes)), self.assertRaises(ValueError):
                HARNESS.validate_observations("api", [{**distinct, **changes}], FIXTURE)
        for field in ("selected_session_count", "distinct_session_count", "session_setup_seconds"):
            reduced = {key: value for key, value in distinct.items() if key != field}
            with self.subTest(missing=field), self.assertRaises(ValueError):
                HARNESS.validate_observations("api", [reduced], FIXTURE)

    def test_actual_api_session_setup_retains_matching_pairs_before_timing_or_spies(self):
        tree = ast.parse((ROOT / "tests/backend/integration/p125_load_cases.py").read_text())
        case = next(
            node
            for node in tree.body
            if isinstance(node, ast.AsyncFunctionDef)
            and node.name == "test_fifty_authenticated_api_clients_preserve_local_reads"
        )
        prepare = next(
            node
            for node in case.body
            if isinstance(node, ast.AsyncFunctionDef) and node.name == "prepare_sessions"
        )
        calls = [node for node in ast.walk(case) if isinstance(node, ast.Call)]
        prepare_line = next(
            node.lineno
            for node in calls
            if isinstance(node.func, ast.Name) and node.func.id == "prepare_sessions"
        )
        measured_line = next(
            node.lineno
            for node in calls
            if isinstance(node.func, ast.Name) and node.func.id == "Measurement"
        )
        spy_line = min(
            node.lineno
            for node in calls
            if isinstance(node.func, ast.Attribute) and node.func.attr == "setattr"
        )
        self.assertLess(prepare_line, measured_line)
        self.assertLess(prepare_line, spy_line)
        for count in (1, 50):
            cookie_jar = SimpleNamespace(value=None)
            cookies = SimpleNamespace(get=lambda name: cookie_jar.value)
            issued_headers = []

            async def login():
                current = {"synthetic-generation": object()}
                issued_headers.append(current)
                cookie_jar.value = "synthetic-cookie-" + str(len(issued_headers))
                return current

            namespace = {"fixture_client": SimpleNamespace(cookies=cookies), "login": login}
            exec(
                compile(
                    ast.Module(body=[prepare], type_ignores=[]), "<actual-api-sessions>", "exec"
                ),
                namespace,
            )
            pairs, actual = asyncio.run(namespace["prepare_sessions"](count))
            self.assertEqual((len(pairs), actual, len(issued_headers)), (count, count, count))
            for index, (cookie, headers) in enumerate(pairs):
                self.assertEqual(cookie, "synthetic-cookie-" + str(index + 1))
                self.assertIs(headers, issued_headers[index])

        async def repeated_login():
            return {}

        namespace = {
            "fixture_client": SimpleNamespace(
                cookies=SimpleNamespace(get=lambda name: "synthetic-repeat")
            ),
            "login": repeated_login,
        }
        exec(
            compile(ast.Module(body=[prepare], type_ignores=[]), "<actual-api-sessions>", "exec"),
            namespace,
        )
        with self.assertRaises(AssertionError) as caught:
            asyncio.run(namespace["prepare_sessions"](50))
        self.assertEqual(
            str(caught.exception), "Distinct fixture session count disagrees with selection"
        )

    def test_actual_api_request_uses_each_session_headers(self):
        tree = ast.parse((ROOT / "tests/backend/integration/p125_load_cases.py").read_text())
        case = next(
            node
            for node in tree.body
            if isinstance(node, ast.AsyncFunctionDef)
            and node.name == "test_fifty_authenticated_api_clients_preserve_local_reads"
        )
        request = next(
            node
            for node in ast.walk(case)
            if isinstance(node, ast.AsyncFunctionDef) and node.name == "request"
        )
        calls, timings = [], []

        async def ready():
            return None

        async def get(path, **kwargs):
            calls.append((path, kwargs))
            return SimpleNamespace(
                status_code=200,
                json=lambda: {
                    "provider_calls": 0,
                    "items": [None] * 25,
                    "coverage": "bounded_local_window",
                },
            )

        import time

        namespace = {
            "barrier": SimpleNamespace(wait=ready),
            "time": time,
            "measurement": SimpleNamespace(add=lambda duration, **kwargs: timings.append(kwargs)),
            "ledger": [None, None, None, SimpleNamespace(id="synthetic-workspace")],
        }
        exec(
            compile(ast.Module(body=[request], type_ignores=[]), "<actual-api-request>", "exec"),
            namespace,
        )
        for headers in ({"synthetic-generation": object()}, {"synthetic-generation": object()}):
            self.assertEqual(
                asyncio.run(namespace["request"](SimpleNamespace(get=get), headers)), 200
            )
            self.assertIs(calls[-1][1]["headers"], headers)
        self.assertEqual(timings, [{"success": True}, {"success": True}])

    def test_diagnostics_retain_only_literal_trusted_validation_reasons(self):
        source = "def validate():\n raise ValueError('Closed safe reason')\n"
        reasons = HARNESS.literal_validation_reasons(source)
        self.assertEqual(reasons, frozenset({"Closed safe reason"}))
        accepted = HARNESS.closed_exception(ValueError("Closed safe reason"), reasons)
        rejected = HARNESS.closed_exception(
            ValueError("private SQL/parameters/token must stay hidden"), reasons
        )
        self.assertEqual(accepted["validator_reason"], "Closed safe reason")
        self.assertEqual(rejected["validator_reason"], "unclassified")
        self.assertNotIn("private SQL", json.dumps(rejected))
        dynamic = "def validate(value):\n raise ValueError(value)\n"
        self.assertEqual(HARNESS.literal_validation_reasons(dynamic), frozenset())

    def test_actual_junit_rejection_returns_precise_closed_reason(self):
        self.xml("capacity", name="test_wrong_case")
        source = (ROOT / "scripts/ci-pytest-evidence.py").read_text()
        program = HARNESS.evidence_program(source, "capacity")
        program = program.replace(
            "Path('/tmp/p125-junit.xml')", "Path(" + repr(str(self.path)) + ")"
        )
        output = StringIO()
        with redirect_stdout(output):
            exec(compile(program, "<unit-evidence>", "exec"), {})
        value = json.loads(output.getvalue())
        self.assertEqual(
            value,
            {
                "valid": False,
                "exception_type": "ValueError",
                "validator_reason": "Unexpected Phase1 load collection",
            },
        )
        self.xml("capacity")
        output = StringIO()
        with redirect_stdout(output):
            exec(compile(program, "<unit-evidence>", "exec"), {})
        self.assertEqual(json.loads(output.getvalue()), {"valid": True, "cases": 1, "skipped": 0})

    def test_installed_audit_program_is_valid_python_not_shell_interpolation(self):
        hashes = {
            "scripts/ci-pytest-evidence.py": "a" * 64,
            "tests/backend/example.py": "b" * 64,
            "apps/api/src/fincopilot_api/example.py": "c" * 64,
            "packages/financial-domain/src/fincopilot_financial_domain/example.py": "d" * 64,
        }
        program = HARNESS.installed_audit(hashes)
        ast.parse(program)
        # Both package paths use installed locations and tests use image /app.
        self.assertIn("submodule_search_locations", program)
        self.assertIn("Path('/app',n)", program)
        for node in ast.walk(ast.parse(program)):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "exec"
            ):
                ast.parse(ast.literal_eval(node.args[0]))

    def test_structured_measurements_accept_one_or_two_rows_and_reject_bad_artifacts(self):
        self.path.write_bytes(b'{"operations":1}\n')
        self.path.chmod(0o600)
        self.assertEqual(HARNESS.read_observations(self.path), [{"operations": 1}])
        self.path.write_bytes(b'{"operations":1}\n{"operations":2}\n')
        self.assertEqual(len(HARNESS.read_observations(self.path)), 2)
        for raw in (b"", b"malformed\n", b"[]\n", b"{}", b"{}\n" * 3, b"x" * 65537):
            with self.subTest(size=len(raw)), self.assertRaises((ValueError, UnicodeError)):
                self.path.write_bytes(raw)
                HARNESS.read_observations(self.path)
        if os.name == "posix":
            self.path.write_bytes(b"{}\n")
            self.path.chmod(0o644)
            with self.assertRaises(ValueError):
                HARNESS.read_observations(self.path)
            self.path.chmod(0o600)
            link = self.path.with_name("link.jsonl")
            link.symlink_to(self.path)
            with self.assertRaises(ValueError):
                HARNESS.read_observations(link)

    def test_subprocess_measurements_ignore_human_output_and_precreate_private_channel(self):
        program = HARNESS.measurement_program(["python", "-m", "pytest"])
        ast.parse(program)
        # Run the actual wrapper with a child that emits deceptive human output
        # and writes a different structured record through the supplied channel.
        child = (
            "import os,json;print('P125 '+json.dumps({'operations':999}));"
            "print('pytest prefix P125 {not valid JSON}');"
            "p=os.environ['FINCOPILOT_P125_MEASUREMENT_FILE'];"
            "assert os.path.isfile(p) and os.path.getsize(p)==0;"
            "f=open(p,'a');f.write(json.dumps({'operations':7})+'\\n');f.close()"
        )
        import subprocess
        import sys

        program = HARNESS.measurement_program([sys.executable, "-c", child])
        channel = self.path.with_name("observations.jsonl")
        result_path = self.path.with_name("result.json")
        program = program.replace(repr(HARNESS.MEASUREMENT_FILE), repr(str(channel))).replace(
            "'/tmp/p125-result.json'", repr(str(result_path))
        )
        result = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            HARNESS.private_read(result_path),
            {"exit_code": 0, "observations": [{"operations": 7}]},
        )
        self.assertNotIn("not valid JSON", result.stdout)
        # O_EXCL prevents another wrapper from consuming or overwriting this run.
        again = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True)
        self.assertNotEqual(again.returncode, 0)


if __name__ == "__main__":
    unittest.main()
