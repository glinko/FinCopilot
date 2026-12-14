"""Exercise native glibc provenance checks without Docker or loading native code."""

import ast
import importlib.util
import unittest
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "api_native_provenance", ROOT / "scripts/verify-api-native.py"
)
NATIVE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(NATIVE)


class LibcProvenance(unittest.TestCase):
    def fixture(self, *, maps=None, owner="libc6:amd64", versions=None, abi=b"2.41"):
        maps = (
            maps
            if maps is not None
            else "1-2 r-xp 0 00:00 1 /usr/lib/x86_64-linux-gnu/libc.so.6\n2-3 r--p 0 00:00 1 /usr/lib/x86_64-linux-gnu/libc.so.6"
        )
        versions = (
            versions
            if versions is not None
            else {"libc6": "2.41-12+deb13u6", "libc-bin": "2.41-12+deb13u6"}
        )

        class FixturePath(PurePosixPath):
            def resolve(self):
                return self

            def read_text(self):
                if str(self) != "/proc/self/maps":
                    raise AssertionError("Unexpected filesystem read")
                return maps

        def output(arguments, *, text, timeout):
            self.assertIs(text, True)
            self.assertEqual(timeout, 5)
            if arguments[:2] == ["dpkg-query", "-S"]:
                return owner + ": " + arguments[2]
            self.assertEqual(arguments[:3], ["dpkg-query", "-W", "-f=${Version}"])
            return versions[arguments[3]]

        version = Mock(return_value=abi)
        libc = SimpleNamespace(gnu_get_libc_version=version)
        ctypes = SimpleNamespace(CDLL=Mock(return_value=libc), c_char_p=object())
        subprocess = SimpleNamespace(check_output=Mock(side_effect=output))
        tree = ast.parse(NATIVE.PROBE)
        definitions = [
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name in {"require", "system_libc"}
        ]
        self.assertEqual(len(definitions), 2)
        environment = {"Path": FixturePath, "ctypes": ctypes, "subprocess": subprocess}
        exec(
            compile(ast.Module(body=definitions, type_ignores=[]), "native-libc-fixture", "exec"),
            environment,
        )
        return environment["system_libc"], ctypes, subprocess

    def test_attests_actual_mapped_libc_owner_exact_security_pair_and_abi(self):
        check, ctypes, subprocess = self.fixture()
        result = check()
        self.assertEqual(
            result,
            {
                "provenance": "debian_system_libc",
                "version": "2.41",
                "path": "/usr/lib/x86_64-linux-gnu/libc.so.6",
                "packages": {"libc6": "2.41-12+deb13u6", "libc-bin": "2.41-12+deb13u6"},
            },
        )
        ctypes.CDLL.assert_called_once_with(None)
        self.assertEqual(subprocess.check_output.call_count, 3)

    def test_missing_ambiguous_or_non_system_mapping_is_denied_before_package_query(self):
        cases = [
            "",
            "1-2 r-xp 0 0 0 /opt/private/libc.so.6",
            "1-2 r-xp 0 0 0 /usr/lib/x86_64-linux-gnu/libc.so.6\n2-3 r-xp 0 0 0 /usr/lib/other/libc.so.6",
        ]
        for maps in cases:
            with self.subTest(maps=maps):
                check, ctypes, subprocess = self.fixture(maps=maps)
                with self.assertRaisesRegex(RuntimeError, "Native contract failed"):
                    check()
                subprocess.check_output.assert_not_called()
                ctypes.CDLL.assert_not_called()

    def test_unowned_library_is_denied_before_version_or_native_execution(self):
        check, ctypes, subprocess = self.fixture(owner="private-libc")
        with self.assertRaisesRegex(RuntimeError, "Native contract failed"):
            check()
        self.assertEqual(subprocess.check_output.call_count, 1)
        ctypes.CDLL.assert_not_called()

    def test_either_old_or_mixed_companion_package_is_denied(self):
        for package in ("libc6", "libc-bin"):
            versions = {"libc6": "2.41-12+deb13u6", "libc-bin": "2.41-12+deb13u6"}
            versions[package] = "2.41-12+deb13u5"
            with self.subTest(package=package):
                check, ctypes, _ = self.fixture(versions=versions)
                with self.assertRaisesRegex(RuntimeError, "Native contract failed"):
                    check()
                ctypes.CDLL.assert_not_called()

    def test_different_loaded_abi_cannot_pass_package_metadata_alone(self):
        check, _, _ = self.fixture(abi=b"2.42")
        with self.assertRaisesRegex(RuntimeError, "Native contract failed"):
            check()

    def test_native_stage_is_recognized_and_complete_probe_compiles(self):
        self.assertIn("system_libc", NATIVE.CHECKS)
        compile(NATIVE.PROBE, "native-probe", "exec")


if __name__ == "__main__":
    unittest.main()
