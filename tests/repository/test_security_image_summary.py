"""Image audit diagnostics disclose bounded package facts, never scanner payloads."""

import copy
import importlib.util
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("security_image_ci", ROOT / "scripts/ci-check.py")
CI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CI)


def finding(severity="High", cve="CVE-2026-84243"):
    return {
        "artifact": {"name": "libc6", "version": "2.41-12+deb13u5"},
        "vulnerability": {
            "id": cve,
            "severity": severity,
            "fix": {"versions": ["2.41-12+deb13u6"]},
        },
    }


class ImageSummary(unittest.TestCase):
    def test_projects_only_fixed_fields_and_counts_all_six_severities(self):
        value = {
            "matches": [
                finding(name)
                for name in ("Critical", "High", "Medium", "Low", "Negligible", "Unknown")
            ]
        }
        result = CI.security_image_summary(value)
        self.assertEqual(
            result["severity_counts"],
            dict.fromkeys(("Critical", "High", "Medium", "Low", "Negligible", "Unknown"), 1),
        )
        self.assertEqual(len(result["findings"]), 2)
        self.assertEqual(set(result), {"severity_counts", "findings", "omitted_findings"})
        self.assertEqual(
            set(result["findings"][0]),
            {"severity", "cve", "package", "installed_version", "fixed_versions", "matches"},
        )

    def test_repeated_package_cve_is_aggregated_without_hiding_match_count(self):
        value = finding()
        result = CI.security_image_summary({"matches": [value, copy.deepcopy(value)]})
        self.assertEqual(result["severity_counts"]["High"], 2)
        self.assertEqual(len(result["findings"]), 1)
        self.assertEqual(result["findings"][0]["matches"], 2)

    def test_bounds_output_at_100_and_reports_omitted_findings(self):
        result = CI.security_image_summary(
            {"matches": [finding(cve=f"CVE-2026-{10000 + index}") for index in range(101)]}
        )
        self.assertEqual(result["severity_counts"]["High"], 101)
        self.assertEqual(len(result["findings"]), 100)
        self.assertEqual(result["omitted_findings"], 1)

    def test_extra_raw_payload_location_url_and_credentials_never_leave_projection(self):
        marker = "private-marker-DO-NOT-PRINT"
        value = finding()
        value["artifact"].update(locations=[{"path": marker}], metadata={"password": marker})
        value["vulnerability"].update(
            description=marker, dataSource="https://private.example.invalid/" + marker
        )
        value["vulnerability"]["fix"]["private"] = marker
        value["raw"] = marker
        source = {
            "matches": [value],
            "stdout": marker,
            "stderr": marker,
            "descriptor": {"configuration": {"credential": marker}},
        }
        result = CI.security_image_summary(source)
        serialized = json.dumps(result)
        self.assertNotIn(marker, serialized)
        self.assertNotIn("https://", serialized)
        self.assertNotIn("locations", serialized)

    def test_malicious_or_unknown_public_fields_are_rejected(self):
        mutations = [
            ("package", "libc6\nprivate-marker"),
            ("package", "https://private.example.invalid"),
            ("package", "'; SELECT private_marker;--"),
            ("package", "gho_" + "x" * 36),
            ("package", "a" * 64),
            ("package", "../private"),
            ("package", "x" * 129),
            ("installed", "private-marker"),
            ("installed", "1.0\nprivate-marker"),
            ("installed", "1." + "x" * 96),
            ("cve", "CVE-2026-84243 private-marker"),
            ("cve", "https://private.example.invalid"),
            ("severity", "High\nprivate-marker"),
            ("severity", []),
            ("fixed", ["https://private.example.invalid"]),
            ("fixed", ["1.0\nprivate-marker"]),
            ("fixed", ["1.0"] * 11),
            ("fixed", "private-marker"),
        ]
        for field, content in mutations:
            with self.subTest(field=field, content=content):
                value = finding()
                if field == "package":
                    value["artifact"]["name"] = content
                elif field == "installed":
                    value["artifact"]["version"] = content
                elif field == "fixed":
                    value["vulnerability"]["fix"]["versions"] = content
                else:
                    value["vulnerability"]["id" if field == "cve" else "severity"] = content
                with self.assertRaisesRegex(ValueError, "Invalid image summary"):
                    CI.security_image_summary({"matches": [value]})

    def test_scoped_npm_and_debian_names_are_accepted_without_allowing_urls(self):
        for package, version in (
            ("@next/env", "16.4.6"),
            ("libstdc++6", "14.2.0-19"),
            ("login", "1:4.16.0-2+really2.41.5-0+deb13u1"),
        ):
            with self.subTest(package=package):
                value = finding()
                value["artifact"] = {"name": package, "version": version}
                value["vulnerability"]["fix"]["versions"] = []
                result = CI.security_image_summary({"matches": [value]})
                self.assertEqual(result["findings"][0]["package"], package)
                self.assertEqual(result["findings"][0]["fixed_versions"], [])

    def test_missing_wrong_typed_or_oversized_match_sets_are_rejected(self):
        for value in (
            None,
            [],
            {},
            {"matches": {}},
            {"matches": [None]},
            {"matches": [{}]},
            {"matches": [finding()] * 10001},
        ):
            with self.subTest(kind=type(value).__name__), self.assertRaises(ValueError):
                CI.security_image_summary(value)


class FailedImageGate(unittest.TestCase):
    def test_failure_emits_one_closed_summary_and_preserves_original_failure(self):
        result = SimpleNamespace(returncode=2, stdout=b"private-stdout", stderr=b"private-stderr")
        output = StringIO()
        with (
            patch.object(CI.subprocess, "run", return_value=result),
            patch.object(CI, "read_security_image_report", return_value={"matches": [finding()]}),
            redirect_stdout(output),
        ):
            with self.assertRaisesRegex(
                RuntimeError, "Security check api-image failed \\(exit 2\\)"
            ):
                CI.scan(["grype"], stage="api-image", image_report=Path("private.json"))
        lines = output.getvalue().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("SECURITY_IMAGE_SUMMARY "))
        summary = json.loads(lines[0].removeprefix("SECURITY_IMAGE_SUMMARY "))
        self.assertEqual(summary["stage"], "api-image")
        self.assertEqual(summary["severity_counts"]["High"], 1)
        self.assertNotIn("private-stdout", output.getvalue())
        self.assertNotIn("private-stderr", output.getvalue())

    def test_missing_bad_json_private_payload_and_log_failure_never_mask_original(self):
        errors = (
            FileNotFoundError("private-marker"),
            json.JSONDecodeError("private-marker", "private-marker", 0),
            ValueError("private-marker"),
        )
        for error in errors:
            output = StringIO()
            with (
                self.subTest(error=type(error).__name__),
                patch.object(CI.subprocess, "run", return_value=SimpleNamespace(returncode=2)),
                patch.object(CI, "read_security_image_report", side_effect=error),
                redirect_stdout(output),
            ):
                with self.assertRaisesRegex(
                    RuntimeError, "Security check api-image failed \\(exit 2\\)"
                ) as caught:
                    CI.scan(["grype"], stage="api-image", image_report=Path("private.json"))
                self.assertNotIn("private-marker", str(caught.exception))
            self.assertEqual(output.getvalue(), "")
        with (
            patch.object(CI.subprocess, "run", return_value=SimpleNamespace(returncode=17)),
            patch.object(CI, "read_security_image_report", return_value={"matches": [finding()]}),
            patch("builtins.print", side_effect=OSError("private-marker")),
        ):
            with self.assertRaisesRegex(
                RuntimeError, "Security check web-image failed \\(exit 17\\)"
            ):
                CI.scan(["grype"], stage="web-image", image_report=Path("private.json"))

    def test_invalid_selected_field_emits_nothing_but_original_gate_still_fails(self):
        value = finding()
        value["artifact"]["name"] = "private-marker\nraw-payload"
        output = StringIO()
        with (
            patch.object(CI.subprocess, "run", return_value=SimpleNamespace(returncode=2)),
            patch.object(CI, "read_security_image_report", return_value={"matches": [value]}),
            redirect_stdout(output),
        ):
            with self.assertRaisesRegex(RuntimeError, "exit 2"):
                CI.scan(["grype"], stage="api-image", image_report=Path("private.json"))
        self.assertEqual(output.getvalue(), "")

    def test_secret_dependency_and_expected_failure_calls_do_not_opt_in(self):
        for stage, result, expected in (
            ("gitleaks-history", 1, 0),
            ("python-dependencies", 2, 0),
            ("security", 17, 17),
            ("api-image", 0, 0),
        ):
            with (
                self.subTest(stage=stage, result=result),
                patch.object(CI.subprocess, "run", return_value=SimpleNamespace(returncode=result)),
                patch.object(CI, "emit_security_image_summary") as emit,
            ):
                if result == expected:
                    CI.scan(["scanner"], stage=stage, expected=expected)
                else:
                    with self.assertRaises(RuntimeError):
                        CI.scan(["scanner"], stage=stage, expected=expected)
                emit.assert_not_called()

    def test_unknown_stage_cannot_emit_a_summary_even_with_image_path(self):
        with (
            patch.object(CI, "read_security_image_report") as read,
            redirect_stdout(StringIO()) as output,
        ):
            self.assertFalse(CI.emit_security_image_summary(Path("private.json"), "private-marker"))
        read.assert_not_called()
        self.assertEqual(output.getvalue(), "")


@unittest.skipUnless(os.name == "posix", "Private scanner files use native POSIX ownership")
class PrivateReport(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "image.json"
        self.path.write_text(json.dumps({"matches": [finding()]}))
        self.path.chmod(0o600)

    def test_real_private_report_is_read_and_projected(self):
        self.assertEqual(
            CI.security_image_summary(CI.read_security_image_report(self.path))["severity_counts"][
                "High"
            ],
            1,
        )

    def test_public_symlink_and_oversized_files_are_not_read(self):
        self.path.chmod(0o644)
        with self.assertRaises(ValueError):
            CI.read_security_image_report(self.path)

        self.path.chmod(0o600)
        linked = self.path.with_name("linked.json")
        linked.symlink_to(self.path)
        with self.assertRaises(OSError):
            CI.read_security_image_report(linked)
        fifo = self.path.with_name("fifo.json")
        os.mkfifo(fifo, mode=0o600)
        with self.assertRaises(ValueError):
            CI.read_security_image_report(fifo)
        with self.path.open("r+b") as stream:
            stream.truncate(16 * 1024**2 + 1)
        with self.assertRaises(ValueError):
            CI.read_security_image_report(self.path)

    def test_duplicate_json_fields_are_not_a_trusted_report(self):
        self.path.write_text('{"matches":[],"matches":[]}')
        with self.assertRaises(ValueError):
            CI.read_security_image_report(self.path)


class SyntheticReviewGate(unittest.TestCase):
    def setUp(self):
        self.today = CI.dt.date(2026, 12, 21)
        self.match = finding("Critical", "CVE-2026-151128")
        self.match["artifact"] = {"type": "deb", "name": "perl-base", "version": "5.40.1-6+deb13u1"}
        self.match["vulnerability"]["fix"] = {"versions": [], "state": "wont-fix"}

    def test_review_checks_exact_scope_and_expiry(self):
        doc = {"matches": [self.match]}
        self.assertTrue(CI.review_debian_exception(doc, self.today))
        self.assertFalse(CI.review_debian_exception(doc, CI.dt.date(2027, 1, 22)))
        self.assertFalse(CI.review_debian_exception({"matches": []}, self.today))
        self.assertFalse(CI.review_debian_exception({"matches": [self.match] * 2}, self.today))
        for field, changes in [
            ("artifact", {"type": "npm"}),
            ("artifact", {"name": "other"}),
            ("artifact", {"version": "5.40.2"}),
            ("vulnerability", {"severity": "High"}),
            ("vulnerability", {"id": "CVE-2026-99999"}),
            ("vulnerability", {"fix": {"versions": ["5.41"], "state": "wont-fix"}}),
            ("vulnerability", {"fix": {"versions": [], "state": "unknown"}}),
            ("vulnerability", {"fix": {"versions": [], "state": "fixed"}}),
            ("vulnerability", {"fix": {"versions": []}}),
        ]:
            item = copy.deepcopy(self.match)
            item[field].update(changes)
            with self.subTest(field=field, changes=changes):
                self.assertFalse(CI.review_debian_exception({"matches": [item]}, self.today))
        self.assertFalse(
            CI.review_debian_exception({"matches": [self.match, finding()]}, self.today)
        )

    def test_only_explicit_api_review_warns_and_raw_output_stays_private(self):
        for stage, status, review, allowed in [
            ("api-image", 2, True, True),
            ("api-image", 2, False, False),
            ("web-image", 2, True, False),
            ("api-image", 1, True, False),
            ("python-dependencies", 2, True, False),
        ]:
            with (
                self.subTest(stage=stage, status=status, review=review),
                patch.object(CI.dt, "datetime") as clock,
                patch.object(CI.subprocess, "run", return_value=SimpleNamespace(returncode=status)),
                patch.object(
                    CI,
                    "read_security_image_report",
                    return_value={"matches": [self.match], "other": "private-marker"},
                ) as read,
                redirect_stdout(StringIO()) as output,
            ):
                clock.now.return_value.date.return_value = self.today

                def invoke():
                    CI.scan(
                        ["grype"],
                        stage=stage,
                        image_report=Path("private.json"),
                        review_synthetic=review,
                    )

                if allowed:
                    invoke()
                    read.assert_called_once()
                else:
                    with self.assertRaises(RuntimeError):
                        invoke()
                self.assertEqual("::warning::" in output.getvalue(), allowed)
                self.assertNotIn("private-marker", output.getvalue())

    def test_all_review_image_inventories_remain_required(self):
        self.addCleanup(os.umask, os.umask(0o077))
        with (
            tempfile.TemporaryDirectory() as temp,
            patch.object(CI, "ROOT", Path(temp)),
            patch.object(CI, "verify_secret_scanner"),
            patch.object(CI, "scan") as scan,
            patch.object(CI, "verify_inventory") as verify,
            patch.object(CI.subprocess, "check_output", return_value=b"100"),
            patch.object(CI.shutil, "disk_usage", return_value=SimpleNamespace(free=2**31)),
            patch.object(CI.subprocess, "run"),
            redirect_stdout(StringIO()),
        ):
            CI.security_checks(review_synthetic=True)
            self.assertEqual([c.args[1] for c in verify.call_args_list], ["python", "api", "web"])
            self.assertEqual(
                [
                    c.kwargs["stage"]
                    for c in scan.call_args_list
                    if c.kwargs.get("review_synthetic")
                ],
                ["api-image"],
            )
            for call in scan.call_args_list[-2:]:
                command = call.args[0]
                self.assertEqual(command[command.index("--fail-on") + 1], "high")

    def test_review_rejects_a_missing_or_malformed_report(self):
        for doc in (None, {}, {"matches": [None]}, {"matches": []}):
            with (
                self.subTest(doc=doc),
                patch.object(CI.subprocess, "run", return_value=SimpleNamespace(returncode=2)),
                patch.object(CI, "read_security_image_report", return_value=doc),
                redirect_stdout(StringIO()) as output,
                self.assertRaises(RuntimeError),
            ):
                CI.scan(
                    ["grype"],
                    stage="api-image",
                    image_report=Path("private.json"),
                    review_synthetic=True,
                )
            self.assertNotIn("::warning::", output.getvalue())

    def test_baseline_matches_all_recorded_rows_and_never_accepts_a_new_one(self):
        rows = (ROOT / ".github/review-debian-findings.txt").read_text().splitlines()
        matches = []
        for line in rows:
            severity, cve, package, version = line.split()
            item = finding(severity, cve)
            item["artifact"] = {"name": package, "version": version, "type": "deb"}
            item["vulnerability"]["fix"] = {"state": "not-fixed", "versions": []}
            matches.append(item)
        self.assertEqual(len(matches), 84)
        self.assertEqual(
            {line for line in rows if "CVE-2026-120664" in line},
            {
                f"High CVE-2026-120664 {package} 3.5.10-1~deb13u1"
                for package in ("libssl3t64", "openssl", "openssl-provider-legacy")
            },
        )
        self.assertTrue(CI.review_debian_exception({"matches": matches}, self.today))
        matches[-1]["vulnerability"]["id"] = "CVE-2026-9999999"
        self.assertFalse(CI.review_debian_exception({"matches": matches}, self.today))


if __name__ == "__main__":
    unittest.main()
