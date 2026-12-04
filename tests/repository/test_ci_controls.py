"""Format debt is bounded by content; changed files cannot inherit exemptions."""

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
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
            CI.scan(command)
        self.assertNotIn(private, str(raised.exception))
        CI.scan(command, expected=17)


if __name__ == "__main__":
    unittest.main()
