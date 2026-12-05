"""Format debt is bounded by content; changed files cannot inherit exemptions."""

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("ci_check", ROOT / "scripts/ci-check.py")
CI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CI)
VENV_PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


class CIControls(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        subprocess.run(["git", "init", "--quiet", str(self.root)], check=True, capture_output=True)
        (self.root / ".github").mkdir()
        self.legacy = self.root / "legacy.py"
        self.legacy.write_text("def sample():\n return 1\n")
        self.migration = self.root / CI.MIGRATIONS / "0001_accepted.py"
        self.migration.parent.mkdir(parents=True)
        self.migration.write_text("value = 1\n")
        self.baseline = {
            "schema_version": 1,
            "base_revision": "a" * 40,
            "files": {"legacy.py": self.digest(self.legacy)},
            "immutable_migrations": {
                self.migration.relative_to(self.root).as_posix(): self.digest(self.migration)
            },
        }
        (self.root / ".github/format-baseline.json").write_text(json.dumps(self.baseline))
        subprocess.run(["git", "add", "."], cwd=self.root, check=True, capture_output=True)

    def digest(self, path):
        return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()

    def format_with_real_ruff(self, arguments, *, root):
        # Exercise the actual locked formatter, even when repository unittest is
        # launched from the CI bootstrap interpreter rather than the workspace.
        subprocess.run(
            [str(VENV_PYTHON), "-m", "ruff", "format", *arguments[6:]],
            cwd=root,
            capture_output=True,
            check=True,
            timeout=30,
        )

    def test_only_unchanged_legacy_content_is_exempt(self):
        with patch.object(CI, "run", side_effect=self.format_with_real_ruff):
            CI.check_format(self.root)
            self.legacy.write_text("def sample():\n return 2\n")
            with self.assertRaises(subprocess.CalledProcessError):
                CI.check_format(self.root)

    def test_new_files_and_new_migrations_cannot_inherit_format_debt(self):
        for name in ("new.py", CI.MIGRATIONS + "0002_new.py"):
            path = self.root / name
            path.write_text("def added():\n return 2\n")
            with (
                patch.object(CI, "run", side_effect=self.format_with_real_ruff),
                self.assertRaises(subprocess.CalledProcessError),
            ):
                CI.check_format(self.root)
            path.unlink()

    def test_accepted_migration_cannot_be_modified_or_removed_from_git(self):
        self.migration.write_text("value = 2\n")
        with self.assertRaises(RuntimeError):
            CI.check_format(self.root)
        subprocess.run(
            ["git", "rm", "--quiet", "--force", str(self.migration)],
            cwd=self.root,
            check=True,
            capture_output=True,
        )
        with self.assertRaises(RuntimeError):
            CI.check_format(self.root)

    def test_scanner_failure_does_not_echo_detected_values(self):
        private = "synthetic-fixture-value-never-echo"
        command = [sys.executable, "-c", f"import sys; print({private!r}); sys.exit(17)"]
        with self.assertRaises(RuntimeError) as raised:
            CI.scan(command, stage="api-image")
        self.assertNotIn(private, str(raised.exception))
        self.assertIn("api-image failed (exit 17)", str(raised.exception))
        CI.scan(command, expected=17)

    def test_insufficient_archive_headroom_refuses_before_save_or_archive_creation(self):
        self.addCleanup(os.umask, os.umask(0o077))
        image_size = 100_000_000
        with (
            patch.object(CI, "ROOT", self.root),
            patch.object(CI, "verify_secret_scanner"),
            patch.object(CI, "scan"),
            patch.object(CI, "verify_inventory"),
            patch.object(CI.subprocess, "check_output", return_value=str(image_size).encode()),
            patch.object(
                CI.shutil,
                "disk_usage",
                return_value=SimpleNamespace(free=image_size + 512 * 1024**2 - 1),
            ),
            patch.object(CI.subprocess, "run") as save,
            redirect_stdout(StringIO()),
            self.assertRaisesRegex(RuntimeError, "headroom"),
        ):
            CI.security_checks()
        save.assert_not_called()
        self.assertEqual(list((self.root / "artifacts/ci-security").glob("*.tar")), [])

    def test_failed_docker_save_removes_only_its_partial_archive(self):
        self.addCleanup(os.umask, os.umask(0o077))
        destination = self.root / "artifacts/ci-security"
        destination.mkdir(parents=True)
        preserved = destination / "unrelated.tar"
        preserved.write_bytes(b"Unrelated local artifact")
        observed_partial = []

        def interrupted(arguments, **options):
            self.assertIn("save", arguments)
            options["stdout"].write(b"Synthetic partial archive")
            options["stdout"].flush()
            observed_partial.append((destination / "api.tar").is_file())
            raise subprocess.CalledProcessError(1, arguments)

        with (
            patch.object(CI, "ROOT", self.root),
            patch.object(CI, "verify_secret_scanner"),
            patch.object(CI, "scan"),
            patch.object(CI, "verify_inventory"),
            patch.object(CI.subprocess, "check_output", return_value=b"100000000"),
            patch.object(CI.shutil, "disk_usage", return_value=SimpleNamespace(free=10 * 1024**3)),
            patch.object(CI.subprocess, "run", side_effect=interrupted),
            redirect_stdout(StringIO()),
            self.assertRaises(subprocess.CalledProcessError),
        ):
            CI.security_checks()
        self.assertEqual(observed_partial, [True])
        self.assertFalse((destination / "api.tar").exists())
        self.assertFalse((destination / "web.tar").exists())
        self.assertEqual(preserved.read_bytes(), b"Unrelated local artifact")

    def installed_metadata(self, name, version):
        folder = self.root / ".venv/lib/python3.12/site-packages" / f"{name}-{version}.dist-info"
        folder.mkdir(parents=True)
        (folder / "METADATA").write_text(
            f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n"
        )

    def inventory(self, *purls):
        report = self.root / "inventory.cdx.json"
        report.write_text(
            json.dumps(
                {
                    "bomFormat": "CycloneDX",
                    "specVersion": "1.6",
                    "version": 1,
                    "components": [{"type": "library", "purl": purl} for purl in purls],
                }
            )
        )
        return report

    def test_empty_python_inventory_does_not_count_as_a_clean_scan(self):
        self.installed_metadata("Example_Package", "1.2.3")
        with self.assertRaises(RuntimeError):
            CI.verify_inventory(self.inventory(), "python", root=self.root)

    def test_python_inventory_must_cover_every_installed_distribution_and_exact_version(self):
        self.installed_metadata("Example_Package", "1.2.3")
        self.installed_metadata("Second.Package", "4.5.6")
        for purls in (
            ("pkg:pypi/example-package@1.2.3",),
            ("pkg:pypi/example-package@1.2.3", "pkg:pypi/second-package@4.5.7"),
            ("pkg:npm/example-package@1.2.3", "pkg:pypi/second-package@4.5.6"),
        ):
            with self.subTest(purls=purls), self.assertRaises(RuntimeError):
                CI.verify_inventory(self.inventory(*purls), "python", root=self.root)

    def test_complete_python_inventory_normalizes_names_and_never_executes_package_code(self):
        self.installed_metadata("Example_Pkg.Name", "1.2.3+local")
        self.installed_metadata("SECOND-package", "4.5.6")
        sentinel = self.root / "must-not-execute"
        site = self.root / ".venv/lib/python3.12/site-packages"
        (site / "trap.pth").write_text(f"import pathlib; pathlib.Path({str(sentinel)!r}).touch()\n")
        (site / "example_pkg.py").write_text(
            "raise RuntimeError('Package code must not be imported')\n"
        )
        report = self.inventory(
            "pkg:pypi/example-pkg-name@1.2.3%2Blocal", "pkg:pypi/second_package@4.5.6"
        )
        with redirect_stdout(StringIO()):
            CI.verify_inventory(report, "python", root=self.root)
        self.assertFalse(sentinel.exists())

    def test_python_inventory_cannot_fall_back_to_global_interpreter_packages(self):
        with self.assertRaises(RuntimeError):
            CI.verify_inventory(self.inventory("pkg:pypi/fastapi@1.0.0"), "python", root=self.root)

    def test_empty_or_incomplete_container_inventory_is_rejected(self):
        sentinels = {
            "api": [
                "fastapi",
                "pydantic",
                "sqlalchemy",
                "psycopg",
                "psycopg-c",
                "cryptography",
                "celery",
            ],
            "web": ["next", "react", "react-dom"],
        }
        for kind, names in sentinels.items():
            prefix = "pkg:pypi/" if kind == "api" else "pkg:npm/"
            for subset in ([], names[:-1]):
                with self.subTest(kind=kind, subset=subset), self.assertRaises(RuntimeError):
                    CI.verify_inventory(
                        self.inventory(*(prefix + name + "@1.0.0" for name in subset)),
                        kind,
                        root=self.root,
                    )

    def test_api_inventory_requires_c_driver_and_rejects_binary_even_if_c_is_present(self):
        names = ["fastapi", "pydantic", "sqlalchemy", "psycopg", "cryptography", "celery"]
        purls = ["pkg:pypi/" + name + "@1.0.0" for name in names]
        with self.assertRaises(RuntimeError):
            CI.verify_inventory(self.inventory(*purls), "api", root=self.root)
        purls.append("pkg:pypi/psycopg-c@3.3.9")
        with redirect_stdout(StringIO()):
            CI.verify_inventory(self.inventory(*purls), "api", root=self.root)
        with self.assertRaises(RuntimeError):
            CI.verify_inventory(
                self.inventory(*purls, "pkg:pypi/psycopg-binary@3.3.9"), "api", root=self.root
            )


if __name__ == "__main__":
    unittest.main()
