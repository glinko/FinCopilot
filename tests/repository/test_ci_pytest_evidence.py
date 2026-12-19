"""Negative evidence cases: green pytest exit alone must not hide lost invariants."""

import importlib.util
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "ci_pytest_evidence", ROOT / "scripts/ci-pytest-evidence.py"
)
GUARD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GUARD)


class PytestEvidence(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.report = Path(self.directory.name) / "junit.xml"

    def fixture(self, profile, skips=False):
        required = (
            GUARD.REQUIRED_INTEGRATION
            if profile in {"backend-current", "workers"}
            else (
                {GUARD.MIGRATION}
                if profile == "backend-clean"
                else {GUARD.RECOVERY}
                if profile == "backend-recovery"
                else {GUARD.GOLDEN}
                if profile == "backend-golden"
                else {GUARD.PRIVACY_RESTORE}
                if profile == "backend-privacy-restore"
                else set()
            )
        )
        if profile == "backend-task-checks":
            required = GUARD.TASK_CHECK_IDENTITIES
        if profile == "workers-task-checks":
            required = GUARD.WORKER_TASK_CHECK_IDENTITIES
        if profile == "backend-contributions":
            required = GUARD.CONTRIBUTION_BATCH_IDENTITIES
        if profile == "backend-rebuilds":
            required = GUARD.REBUILD_DIAGNOSTIC_IDENTITIES
        if profile == "backend-quiltt-origin":
            required = GUARD.QUILTT_ORIGIN_IDENTITIES
        if profile == "backend-entry-checks":
            required = GUARD.ENTRY_IDENTITIES
        prefix = (
            "tests.backend.unit.test_fixture"
            if profile == "unit"
            else "tests.backend.integration.test_fixture"
        )
        identities = sorted(required)
        identities += [
            (prefix, f"test_additional_{number}")
            for number in range(GUARD.MINIMUM_CASES[profile] - len(identities))
        ]
        suite = ET.Element(
            "testsuite", tests=str(len(identities)), errors="0", failures="0", skipped="0"
        )
        omitted = 0
        for classname, name in identities:
            case = ET.SubElement(suite, "testcase", classname=classname, name=name)
            if skips and (classname, name) in GUARD.BROKER_TESTS:
                ET.SubElement(case, "skipped", type="pytest.skip", message=GUARD.WORKER_REASON)
                omitted += 1
        suite.set("skipped", str(omitted))
        return suite

    def write(self, suite):
        self.report.write_bytes(ET.tostring(suite))

    def test_task_checks_require_exact_current_manual_and_recovery_cases(self):
        profile = "backend-task-checks"
        self.write(self.fixture(profile))
        self.assertEqual(GUARD.validate(self.report, profile), (366, 0))
        for kind in ("missing", "extra", "substituted", "skipped"):
            with self.subTest(kind=kind):
                suite = self.fixture(profile)
                if kind == "missing":
                    suite.remove(suite[-1])
                    suite.set("tests", str(len(suite)))
                elif kind == "extra":
                    ET.SubElement(
                        suite,
                        "testcase",
                        classname="tests.backend.integration.test_fixture",
                        name="test_unrelated",
                    )
                    suite.set("tests", str(len(suite)))
                elif kind == "substituted":
                    suite[0].set("name", "test_unrelated")
                else:
                    ET.SubElement(
                        suite[0], "skipped", type="pytest.skip", message=GUARD.WORKER_REASON
                    )
                    suite.set("skipped", "1")
                self.write(suite)
                with self.assertRaises(ValueError):
                    GUARD.validate(self.report, profile)

    def test_contribution_diagnostics_are_exact_and_cannot_stand_in_for_full_tasks(self):
        profile = "backend-contributions"
        self.write(self.fixture(profile))
        self.assertEqual(GUARD.validate(self.report, profile), (6, 0))
        with self.assertRaises(ValueError):
            GUARD.validate(self.report, "backend-task-checks")
        for kind in ("missing", "extra", "substituted", "skipped"):
            with self.subTest(kind=kind):
                suite = self.fixture(profile)
                if kind == "missing":
                    suite.remove(suite[-1])
                    suite.set("tests", str(len(suite)))
                elif kind == "extra":
                    ET.SubElement(
                        suite,
                        "testcase",
                        classname="tests.backend.integration.test_fixture",
                        name="test_unrelated",
                    )
                    suite.set("tests", str(len(suite)))
                elif kind == "substituted":
                    suite[0].set("name", "test_unrelated")
                else:
                    ET.SubElement(
                        suite[0], "skipped", type="pytest.skip", message=GUARD.WORKER_REASON
                    )
                    suite.set("skipped", "1")
                self.write(suite)
                with self.assertRaises(ValueError):
                    GUARD.validate(self.report, profile)

    def test_worker_task_checks_require_exact_broker_regression_cases(self):
        profile = "workers-task-checks"
        self.write(self.fixture(profile))
        self.assertEqual(GUARD.validate(self.report, profile), (485, 0))
        for kind in ("missing", "extra", "substituted", "skipped"):
            with self.subTest(kind=kind):
                suite = self.fixture(profile)
                if kind == "missing":
                    suite.remove(suite[-1])
                elif kind == "extra":
                    ET.SubElement(
                        suite,
                        "testcase",
                        classname="tests.backend.integration.test_fixture",
                        name="test_unrelated",
                    )
                elif kind == "substituted":
                    suite[0].set("name", "test_unrelated")
                else:
                    ET.SubElement(
                        suite[0], "skipped", type="pytest.skip", message=GUARD.WORKER_REASON
                    )
                    suite.set("skipped", "1")
                suite.set("tests", str(len(suite)))
                self.write(suite)
                with self.assertRaises(ValueError):
                    GUARD.validate(self.report, profile)

    def test_rebuild_diagnostics_cannot_hide_missing_restore_or_replace_full_task_evidence(self):
        profile = "backend-rebuilds"
        self.write(self.fixture(profile))
        self.assertEqual(GUARD.validate(self.report, profile), (61, 0))
        for full_profile in ("backend-task-checks", "workers-task-checks"):
            with self.assertRaises(ValueError):
                GUARD.validate(self.report, full_profile)
        for mode in ("missing", "substituted", "skipped", "extra"):
            with self.subTest(mode=mode):
                suite = self.fixture(profile)
                restore = next(row for row in suite if "restore" in row.get("name", ""))
                if mode == "missing":
                    suite.remove(restore)
                elif mode == "substituted":
                    restore.set("name", "test_unrelated_success")
                elif mode == "skipped":
                    ET.SubElement(restore, "skipped", type="pytest.skip", message="not available")
                    suite.set("skipped", "1")
                else:
                    ET.SubElement(
                        suite,
                        "testcase",
                        classname="tests.backend.integration.test_fixture",
                        name="test_extra",
                    )
                suite.set("tests", str(len(suite)))
                self.write(suite)
                with self.assertRaises(ValueError):
                    GUARD.validate(self.report, profile)

    def test_quiltt_origin_profile_requires_all_real_sql_cases_with_no_omissions(self):
        profile = "backend-quiltt-origin"
        self.write(self.fixture(profile))
        self.assertEqual(GUARD.validate(self.report, profile), (101, 0))
        with self.assertRaises(ValueError):
            GUARD.validate(self.report, "backend-current")
        for kind in ("missing", "substituted", "skipped", "failed"):
            with self.subTest(kind=kind):
                suite = self.fixture(profile)
                if kind == "missing":
                    suite.remove(suite[-1])
                elif kind == "substituted":
                    suite[0].set("name", "test_unrelated")
                elif kind == "skipped":
                    ET.SubElement(
                        suite[0], "skipped", type="pytest.skip", message=GUARD.WORKER_REASON
                    )
                    suite.set("skipped", "1")
                else:
                    ET.SubElement(suite[0], "failure")
                    suite.set("failures", "1")
                suite.set("tests", str(len(suite)))
                self.write(suite)
                with self.assertRaises(ValueError):
                    GUARD.validate(self.report, profile)

    def test_entry_subset_requires_every_exact_case_and_cannot_claim_full_evidence(self):
        profile = "backend-entry-checks"
        self.write(self.fixture(profile))
        self.assertEqual(GUARD.validate(self.report, profile), (54, 0))
        with self.assertRaises(ValueError):
            GUARD.validate(self.report, "backend-current")
        for mode in ("missing", "extra", "renamed", "skipped", "failure"):
            with self.subTest(mode=mode):
                suite = self.fixture(profile)
                if mode == "missing":
                    suite.remove(suite[-1])
                elif mode == "extra":
                    ET.SubElement(
                        suite,
                        "testcase",
                        classname="tests.backend.integration.test_public_brand",
                        name="test_other",
                    )
                elif mode == "renamed":
                    suite[0].set("name", "test_other")
                else:
                    ET.SubElement(suite[0], "skipped" if mode == "skipped" else "failure")
                    suite.set("skipped" if mode == "skipped" else "failures", "1")
                suite.set("tests", str(len(suite)))
                self.write(suite)
                with self.assertRaises(ValueError):
                    GUARD.validate(self.report, profile)

    def test_entry_cases_cannot_be_omitted_from_complete_backend_or_workers(self):
        for profile in ("backend-current", "workers"):
            for missing in GUARD.ENTRY_IDENTITIES:
                with self.subTest(profile=profile, missing=missing):
                    suite = self.fixture(profile)
                    for row in list(suite):
                        if (row.get("classname"), row.get("name")) == missing:
                            suite.remove(row)
                    suite.set("tests", str(len(suite)))
                    self.write(suite)
                    with self.assertRaisesRegex(ValueError, "Required invariant evidence missing"):
                        GUARD.validate(self.report, profile)

    def test_presentation_cases_cannot_be_omitted_from_full_profile(self):
        self.assertEqual(len(GUARD.PRESENTATION_IDENTITIES), 5)
        for missing in GUARD.PRESENTATION_IDENTITIES:
            suite = self.fixture("workers")
            for row in list(suite):
                if (row.get("classname"), row.get("name")) == missing:
                    suite.remove(row)
            suite.set("tests", str(len(suite)))
            self.write(suite)
            with self.assertRaisesRegex(ValueError, "Required invariant evidence missing"):
                GUARD.validate(self.report, "workers")

    def test_each_phase_two_persona_is_mandatory_on_both_database_runs(self):
        self.assertEqual(len(GUARD.DEMO_PERSONA_IDENTITIES), 6)
        for profile in ("backend-current", "workers"):
            for identity in GUARD.DEMO_PERSONA_IDENTITIES:
                with self.subTest(profile=profile, identity=identity):
                    suite = self.fixture(profile)
                    row = next(
                        item
                        for item in suite
                        if (item.get("classname"), item.get("name")) == identity
                    )
                    # Preserve counts so only the omitted scenario can fail validation.
                    row.set("name", "test_unrelated_case")
                    self.write(suite)
                    with self.assertRaisesRegex(ValueError, "Required invariant evidence missing"):
                        GUARD.validate(self.report, profile)

    def test_backend_allows_only_enumerated_worker_omissions(self):
        self.write(self.fixture("backend-current", skips=True))
        self.assertEqual(
            GUARD.validate(self.report, "backend-current"),
            (max(128, len(GUARD.REQUIRED_INTEGRATION)), 83),
        )

    def test_full_worker_suite_and_migration_recovery_require_real_cases(self):
        for profile in (
            "workers",
            "backend-clean",
            "backend-recovery",
            "backend-golden",
            "backend-privacy-restore",
            "unit",
        ):
            with self.subTest(profile=profile):
                self.write(self.fixture(profile))
                self.assertEqual(
                    GUARD.validate(self.report, profile),
                    (
                        max(GUARD.MINIMUM_CASES[profile], len(GUARD.REQUIRED_INTEGRATION))
                        if profile == "workers"
                        else GUARD.MINIMUM_CASES[profile],
                        0,
                    ),
                )

    def test_privacy_restore_cannot_be_replaced_or_silently_skipped(self):
        suite = self.fixture("backend-privacy-restore")
        suite[0].set("name", "test_unrelated_head_simulation")
        self.write(suite)
        with self.assertRaisesRegex(ValueError, "Required invariant"):
            GUARD.validate(self.report, "backend-privacy-restore")
        suite = self.fixture("backend-privacy-restore")
        ET.SubElement(suite[0], "skipped", type="pytest.skip", message=GUARD.WORKER_REASON)
        suite.set("skipped", "1")
        self.write(suite)
        with self.assertRaisesRegex(ValueError, "Unexpected skipped"):
            GUARD.validate(self.report, "backend-privacy-restore")

    def test_exact_golden_cannot_be_replaced_by_small_unrelated_green_case(self):
        suite = self.fixture("backend-golden")
        suite[0].set("name", "test_smaller_fixture")
        self.write(suite)
        with self.assertRaisesRegex(ValueError, "Required invariant"):
            GUARD.validate(self.report, "backend-golden")

    def test_golden_rejects_skip_and_extra_collection(self):
        suite = self.fixture("backend-golden")
        ET.SubElement(suite[0], "skipped", type="pytest.skip", message=GUARD.WORKER_REASON)
        suite.set("skipped", "1")
        self.write(suite)
        with self.assertRaisesRegex(ValueError, "Unexpected skipped"):
            GUARD.validate(self.report, "backend-golden")
        suite = self.fixture("backend-golden")
        ET.SubElement(suite, "testcase", classname=GUARD.GOLDEN[0], name="test_other")
        suite.set("tests", "2")
        self.write(suite)
        with self.assertRaisesRegex(ValueError, "Unexpected golden"):
            GUARD.validate(self.report, "backend-golden")

    def test_worker_profile_rejects_same_permitted_backend_skip(self):
        self.write(self.fixture("workers", skips=True))
        with self.assertRaisesRegex(ValueError, "Unexpected skipped"):
            GUARD.validate(self.report, "workers")

    def test_nonworker_skip_with_worker_reason_is_rejected(self):
        suite = self.fixture("backend-current")
        case = next(
            row
            for row in suite
            if (row.get("classname"), row.get("name")) not in GUARD.BROKER_TESTS
        )
        ET.SubElement(case, "skipped", type="pytest.skip", message=GUARD.WORKER_REASON)
        suite.set("skipped", "1")
        self.write(suite)
        with self.assertRaisesRegex(ValueError, "Unexpected skipped"):
            GUARD.validate(self.report, "backend-current")

    def test_expected_case_cannot_hide_xfail_or_other_skip_reason(self):
        for attribute, replacement in (
            ("type", "pytest.xfail"),
            ("message", "unavailable credentials"),
        ):
            with self.subTest(attribute=attribute):
                suite = self.fixture("backend-current", skips=True)
                next(suite.iter("skipped")).set(attribute, replacement)
                self.write(suite)
                with self.assertRaisesRegex(ValueError, "Unexpected skipped"):
                    GUARD.validate(self.report, "backend-current")

    def test_missing_required_test_cannot_be_replaced_with_extra_green_case(self):
        suite = self.fixture("workers")
        row = next(
            row for row in suite if (row.get("classname"), row.get("name")) == GUARD.MIGRATION
        )
        row.set("name", "test_unrelated_green")
        self.write(suite)
        with self.assertRaisesRegex(ValueError, "Required invariant"):
            GUARD.validate(self.report, "workers")

    def test_batch_financial_privacy_cases_cannot_be_replaced_with_green_tests(self):
        for identity in (
            GUARD.BATCH_INVARIANTS
            | GUARD.PHASE2_PRIVACY_IDENTITIES
            | GUARD.TENANT_MEMBER_IDENTITIES
            | GUARD.PLATFORM_MANAGEMENT_IDENTITIES
        ):
            with self.subTest(identity=identity):
                suite = self.fixture("workers")
                case = next(
                    row for row in suite if (row.get("classname"), row.get("name")) == identity
                )
                case.set("name", "test_unrelated_green_replacement")
                self.write(suite)
                with self.assertRaisesRegex(ValueError, "Required invariant"):
                    GUARD.validate(self.report, "workers")

    def test_partial_collection_and_duplicate_cases_are_rejected(self):
        suite = self.fixture("unit")
        suite.remove(suite[-1])
        suite.set("tests", str(len(suite)))
        self.write(suite)
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            GUARD.validate(self.report, "unit")
        suite = self.fixture("unit")
        suite[-1].set("name", suite[0].get("name"))
        self.write(suite)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            GUARD.validate(self.report, "unit")

    def test_failed_and_setup_error_evidence_fails_without_diagnostic_echo(self):
        private = "private-fixture-value-never-log"
        for tag, counter in (("failure", "failures"), ("error", "errors")):
            with self.subTest(tag=tag):
                suite = self.fixture("unit")
                ET.SubElement(suite[0], tag, message=private).text = private
                suite.set(counter, "1")
                self.write(suite)
                result = subprocess.run(
                    [
                        sys.executable,
                        str(ROOT / "scripts/ci-pytest-evidence.py"),
                        "--profile",
                        "unit",
                        "--report",
                        str(self.report),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                self.assertEqual(result.returncode, 1)
                self.assertNotIn(private, result.stdout + result.stderr)
                self.assertNotIn(str(self.report), result.stdout + result.stderr)

    def test_empty_malformed_and_counter_tampering_fail_closed(self):
        for payload in (
            b"",
            b"<testsuites />",
            b"<!DOCTYPE x [<!ENTITY a 'x'>]><testsuites />",
            b"<broken",
        ):
            with self.subTest(payload=payload):
                self.report.write_bytes(payload)
                with self.assertRaises(ValueError):
                    GUARD.validate(self.report, "unit")
        suite = self.fixture("unit")
        suite.set("skipped", "1")
        self.write(suite)
        with self.assertRaisesRegex(ValueError, "counters"):
            GUARD.validate(self.report, "unit")

    def test_unknown_profile_and_missing_file_are_rejected(self):
        with self.assertRaises(ValueError):
            GUARD.validate(self.report, "unrestricted")
        with self.assertRaises(ValueError):
            GUARD.validate(self.report, "unit")


if __name__ == "__main__":
    unittest.main()
