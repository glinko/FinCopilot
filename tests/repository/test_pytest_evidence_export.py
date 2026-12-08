"""Strict JUnit export privacy, source/counter binding and no-overwrite checks."""

import base64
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
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "pytest_evidence_export", ROOT / "scripts/pytest-evidence-export.py"
)
EXPORT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(EXPORT)
VALIDATOR = (ROOT / "scripts/ci-pytest-evidence.py").read_text()
GUARD = EXPORT.validator_namespace(VALIDATOR)
BINDING = {"source_commit": "a" * 40, "source_digest": "b" * 64}
SECRET = "synthetic-private-payload-must-not-be-exported"


class PytestEvidenceExport(unittest.TestCase):
    def setUp(self):
        self.private = tempfile.TemporaryDirectory()
        self.addCleanup(self.private.cleanup)
        self.directory = Path(self.private.name)
        self.report = self.directory / "original.xml"
        self.mock_binding = patch.object(EXPORT, "source_binding", return_value=BINDING)
        self.mock_binding.start()
        self.addCleanup(self.mock_binding.stop)

    def fixture(self, *, profile="backend-golden", omitted=False):
        if profile == "backend-golden":
            names = {GUARD["GOLDEN"]}
        else:
            names = set(GUARD["REQUIRED_INTEGRATION"])
            if omitted:
                names |= set(GUARD["BROKER_TESTS"])
            names |= {
                ("tests.backend.integration.test_export_fixture", "test_extra_" + str(i))
                for i in range(max(0, GUARD["MINIMUM_CASES"][profile] - len(names)))
            }
        suite = ET.Element(
            "testsuite",
            tests=str(len(names)),
            failures="0",
            errors="0",
            skipped="0",
            time="1.25",
            name=SECRET,
            hostname=SECRET,
        )
        properties = ET.SubElement(suite, "properties")
        ET.SubElement(properties, "property", name="private", value=SECRET)
        ET.SubElement(suite, "system-out").text = SECRET
        count = 0
        for classname, name in sorted(names):
            case = ET.SubElement(
                suite, "testcase", classname=classname, name=name, time="0.125", file=SECRET
            )
            ET.SubElement(case, "system-err").text = SECRET
            ET.SubElement(case, "properties").text = SECRET
            if omitted and (classname, name) in GUARD["BROKER_TESTS"]:
                ET.SubElement(
                    case, "skipped", type="pytest.skip", message=GUARD["WORKER_REASON"]
                ).text = SECRET
                count += 1
        suite.set("skipped", str(count))
        self.report.write_bytes(ET.tostring(suite))
        return suite

    def test_strips_all_diagnostics_and_attributes_preserving_strict_profile(self):
        original = self.fixture()
        payload = EXPORT.sanitize_report(self.report, "backend-golden", VALIDATOR)
        encoded = base64.b64decode(payload["xml"])
        self.assertNotIn(SECRET.encode(), encoded)
        self.assertNotIn(b"properties", encoded)
        self.assertNotIn(b"system-", encoded)
        clean = ET.fromstring(encoded)
        self.assertEqual(EXPORT.identities(original), EXPORT.identities(clean))
        self.assertEqual(payload["cases"], 1)
        self.assertEqual(payload["skipped"], 0)
        self.assertEqual(set(next(clean.iter("testcase")).attrib), {"classname", "name", "time"})

    def test_preserves_only_fixed_permitted_current_broker_skip(self):
        self.fixture(profile="backend-current", omitted=True)
        payload = EXPORT.sanitize_report(self.report, "backend-current", VALIDATOR)
        encoded = base64.b64decode(payload["xml"])
        self.assertNotIn(SECRET.encode(), encoded)
        self.assertEqual(payload["skipped"], len(GUARD["BROKER_TESTS"]))
        with self.assertRaises(ValueError):
            EXPORT.sanitize_report(self.report, "workers", VALIDATOR)

    def test_failure_xfail_wrong_counts_and_wrong_identity_never_export(self):
        for mode in ("failure", "xfail", "count", "identity"):
            with self.subTest(mode=mode):
                suite = self.fixture()
                case = suite.find("testcase")
                if mode == "failure":
                    ET.SubElement(case, "failure").text = SECRET
                    suite.set("failures", "1")
                elif mode == "xfail":
                    ET.SubElement(case, "skipped", type="pytest.xfail", message=SECRET)
                    suite.set("skipped", "1")
                elif mode == "count":
                    suite.set("tests", "2")
                else:
                    case.set("name", "test_wrong_case")
                self.report.write_bytes(ET.tostring(suite))
                with self.assertRaises(ValueError):
                    EXPORT.sanitize_report(self.report, "backend-golden", VALIDATOR)
        self.assertFalse((self.directory / "backend-golden.xml").exists())

    def test_malformed_xml_and_private_or_nonfinite_timing_are_rejected(self):
        for value in (SECRET, "NaN", "inf", "-1", "1e100000"):
            suite = self.fixture()
            suite.find("testcase").set("time", value)
            self.report.write_bytes(ET.tostring(suite))
            with self.subTest(value=value), self.assertRaises(ValueError):
                EXPORT.sanitize_report(self.report, "backend-golden", VALIDATOR)
        self.report.write_bytes(b"<!DOCTYPE invalid><testsuite/>")
        with self.assertRaises(ValueError):
            EXPORT.sanitize_report(self.report, "backend-golden", VALIDATOR)

    def test_saved_pair_is_private_hashed_and_overwrite_refused(self):
        self.fixture()
        run = EXPORT.EvidenceExport(ROOT, self.directory, ("backend-golden",))
        run.from_local(self.report, "backend-golden")
        xml, receipt = EXPORT.paths(self.directory, "backend-golden")
        value = EXPORT.verify_saved(ROOT, self.directory, "backend-golden")
        self.assertEqual(value["source_commit"], BINDING["source_commit"])
        self.assertEqual(value["xml_sha256"], hashlib.sha256(xml.read_bytes()).hexdigest())
        self.assertNotIn(SECRET, receipt.read_text())
        if os.name == "posix":
            self.assertEqual(
                (xml.stat().st_mode & 0o777, receipt.stat().st_mode & 0o777), (0o600, 0o600)
            )
        with self.assertRaises(ValueError):
            EXPORT.EvidenceExport(ROOT, self.directory, ("backend-golden",))
        with self.assertRaises(FileExistsError):
            run.from_local(self.report, "backend-golden")

    def test_tampered_xml_receipt_and_changed_source_are_detected(self):
        self.fixture()
        run = EXPORT.EvidenceExport(ROOT, self.directory, ("backend-golden",))
        run.from_local(self.report, "backend-golden")
        xml, receipt = EXPORT.paths(self.directory, "backend-golden")
        original_xml, original_receipt = xml.read_bytes(), receipt.read_bytes()
        xml.write_bytes(original_xml.replace(b"0.125", b"0.126"))
        with self.assertRaises(ValueError):
            EXPORT.verify_saved(ROOT, self.directory, "backend-golden")
        xml.write_bytes(original_xml)
        altered = json.loads(original_receipt)
        altered["cases"] = 2
        receipt.write_text(json.dumps(altered))
        with self.assertRaises(ValueError):
            EXPORT.verify_saved(ROOT, self.directory, "backend-golden")
        receipt.write_bytes(original_receipt)
        with patch.object(
            EXPORT, "source_binding", return_value={**BINDING, "source_commit": "c" * 40}
        ):
            with self.assertRaises(ValueError):
                EXPORT.verify_saved(ROOT, self.directory, "backend-golden")

    def test_preflight_checks_every_output_and_rejects_missing_or_public_directory(self):
        with self.assertRaises((ValueError, FileNotFoundError)):
            EXPORT.EvidenceExport(ROOT, self.directory / "missing", ("workers",))
        (self.directory / "backend-golden.receipt.json").write_text("existing")
        with self.assertRaises(ValueError):
            EXPORT.EvidenceExport(ROOT, self.directory, ("backend-current", "backend-golden"))
        self.assertFalse((self.directory / "backend-current.xml").exists())
        if os.name == "posix":
            self.directory.chmod(0o755)
            try:
                with self.assertRaises(ValueError):
                    EXPORT.EvidenceExport(ROOT, self.directory, ("workers",))
            finally:
                self.directory.chmod(0o700)

    def test_runner_transport_contains_only_revalidated_sanitized_xml(self):
        self.fixture()
        run = EXPORT.EvidenceExport(ROOT, self.directory, ("backend-golden",))
        captured = []

        def compose(*arguments, timeout):
            self.assertEqual(arguments[:5], ("exec", "-T", "runner", "python", "-c"))
            self.assertEqual(timeout, 30)
            program = (
                arguments[5]
                .replace(
                    "Path('/app/scripts/ci-pytest-evidence.py')",
                    "Path(" + repr(str(ROOT / "scripts/ci-pytest-evidence.py")) + ")",
                )
                .replace("Path('/tmp/ci-pytest.xml')", "Path(" + repr(str(self.report)) + ")")
            )
            output = StringIO()
            with redirect_stdout(output):
                exec(compile(program, "<unit-export-transport>", "exec"), {})
            captured.append(output.getvalue())
            return output.getvalue()

        run.from_runner(compose, "backend-golden")
        self.assertEqual(len(captured), 1)
        self.assertNotIn(SECRET, captured[0])
        value = EXPORT.verify_saved(ROOT, self.directory, "backend-golden")
        self.assertEqual(value["provenance"], "validated_native_harness")

    def test_transport_counter_tampering_does_not_create_export(self):
        self.fixture()
        payload = EXPORT.sanitize_report(self.report, "backend-golden", VALIDATOR)
        run = EXPORT.EvidenceExport(ROOT, self.directory, ("backend-golden",))
        for change in ({"cases": 2}, {"skipped": 1}, {"cases": True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                run._save("backend-golden", {**payload, **change}, "validated_native_harness")
            self.assertFalse((self.directory / "backend-golden.xml").exists())


if __name__ == "__main__":
    unittest.main()
