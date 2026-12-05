"""Exercise actual frozen uv profile selection without installing native packages."""

import os
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UV = os.environ.get("UV_BIN") or shutil.which("uv")


@unittest.skipUnless(UV, "Pinned uv is required for dependency-profile export")
class PsycopgProfiles(unittest.TestCase):
    def export(self, *arguments):
        result = subprocess.run(
            [UV, "export", "--frozen", "--offline", "--no-hashes", *arguments],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        return {
            line.split("==", 1)[0]
            for line in result.stdout.splitlines()
            if "==" in line and not line.startswith("#")
        }

    def test_runtime_uses_c_and_omits_operator_binary_and_test_tools(self):
        names = self.export(
            "--no-default-groups", "--group", "runtime", "--package", "fincopilot-api"
        )
        self.assertTrue({"psycopg", "psycopg-c"}.issubset(names))
        self.assertTrue({"psycopg-binary", "pytest", "mypy"}.isdisjoint(names))

    def test_docker_tests_keep_c_when_common_checks_are_added(self):
        names = self.export(
            "--no-default-groups", "--group", "runtime", "--group", "checks", "--all-packages"
        )
        self.assertTrue({"psycopg", "psycopg-c", "pytest", "mypy"}.issubset(names))
        self.assertNotIn("psycopg-binary", names)

    def test_operator_profile_keeps_existing_host_bootstrap_without_native_compiler(self):
        names = self.export("--all-packages")
        self.assertTrue({"psycopg", "psycopg-binary", "pytest", "mypy"}.issubset(names))
        self.assertNotIn("psycopg-c", names)


if __name__ == "__main__":
    unittest.main()
