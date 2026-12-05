"""Bounds and ownership guards for the optional read-only CVE collector."""

import hashlib
import importlib.util
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "cve_audit", ROOT / "scripts/audit-api-cve-applicability.py"
)
assert SPEC and SPEC.loader
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


def elf_fixture() -> bytes:
    strings = b"\0gss_init_sec_context\0local_export\0libpq.so.5\0"
    symbols = (
        bytes(24)
        + struct.pack("<IBBHQQ", 1, 18, 0, 0, 0, 0)
        + struct.pack("<IBBHQQ", 22, 18, 0, 1, 256, 12)
    )
    dynamic = struct.pack("<qQ", 1, strings.index(b"libpq")) + bytes(16)
    header = bytearray(64)
    header[:6] = b"\x7fELF\x02\x01"
    struct.pack_into("<Q", header, 40, 64)
    struct.pack_into("<HH", header, 58, 64, 4)
    offset = 64 + 4 * 64
    sections = bytes(64)
    for kind, payload, link, size in (
        (3, strings, 0, 0),
        (11, symbols, 1, 24),
        (6, dynamic, 1, 16),
    ):
        sections += struct.pack(
            "<IIQQQQIIQQ", 0, kind, 0, 0, offset, len(payload), link, 0, 1, size
        )
        offset += len(payload)
    return bytes(header) + sections + strings + symbols + dynamic


class ElfEvidenceTests(unittest.TestCase):
    def test_imports_are_distinct_from_exports_and_needed(self):
        facts = AUDIT.elf_facts(elf_fixture())
        self.assertEqual(facts["imports"], ["gss_init_sec_context"])
        self.assertEqual(facts["exports"], ["local_export"])
        self.assertEqual(facts["needed"], ["libpq.so.5"])

    def test_truncated_or_wrong_architecture_is_not_negative_evidence(self):
        for data in (b"", elf_fixture()[:150], b"\x7fELF\x01\x01" + bytes(100)):
            with self.subTest(length=len(data)), self.assertRaises(ValueError):
                AUDIT.elf_facts(data)

    def test_section_data_cannot_read_past_file(self):
        data = bytearray(elf_fixture())
        struct.pack_into("<Q", data, 64 + 64 + 32, len(data) + 1)
        with self.assertRaises(ValueError):
            AUDIT.elf_facts(bytes(data))

    def test_bad_symbol_string_is_not_silently_absent(self):
        data = bytearray(elf_fixture())
        struct.pack_into("<I", data, 64 + 4 * 64 + 43 + 24, 0xFFFFFFFF)
        with self.assertRaises(ValueError):
            AUDIT.elf_facts(bytes(data))


class FrozenProbeTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.scan = Path(self.directory.name) / "scan.json"
        self.scan.write_text(
            json.dumps(
                {
                    "source": {"target": {"layers": [{"digest": "layer"}]}},
                    "matches": [{"vulnerability": {"id": "CVE-test", "severity": "High"}}],
                }
            )
        )
        self.digest = hashlib.sha256(self.scan.read_bytes()).hexdigest()
        self.image = {
            "Id": AUDIT.IMAGE_ID,
            "Config": {"User": "10001:10001"},
            "RootFS": {"Layers": ["layer"]},
        }

    def test_changed_scan_is_rejected_before_docker(self):
        with patch.object(AUDIT, "docker") as docker, self.assertRaises(ValueError):
            AUDIT.run(self.scan)
        docker.assert_not_called()

    def test_image_layers_and_user_are_required(self):
        for key in ("user", "layers"):
            image = json.loads(json.dumps(self.image))
            if key == "user":
                image["Config"]["User"] = "0"
            else:
                image["RootFS"]["Layers"] = ["other-layer"]
            with (
                self.subTest(key=key),
                patch.object(AUDIT, "SCAN_SHA", self.digest),
                patch.object(AUDIT, "docker", return_value=json.dumps([image])) as docker,
                self.assertRaises(ValueError),
            ):
                AUDIT.run(self.scan)
            self.assertEqual(docker.call_count, 1)

    def test_probe_is_isolated_and_pinned(self):
        def docker(*args, **kwargs):
            if args[0] == "image":
                return json.dumps([self.image])
            if args[0] == "ps":
                return ""
            self.assertEqual(args[0], "run")
            for flag in (
                "--network=none",
                "--read-only",
                "--pull=never",
                "--cap-drop=ALL",
                "--security-opt=no-new-privileges:true",
                "--pids-limit=64",
                "--memory=256m",
                "--cpus=0.75",
                AUDIT.IMAGE_ID,
            ):
                self.assertIn(flag, args)
            self.assertFalse(
                any(arg in ("--env-file", "--mount", "--volume", "-v") for arg in args)
            )
            return '{"status":"collected"}'

        with (
            patch.object(AUDIT, "SCAN_SHA", self.digest),
            patch.object(AUDIT, "docker", docker),
        ):
            result = AUDIT.run(self.scan)
        self.assertEqual(result["high_matches"], 1)
        self.assertEqual(result["high_cves"], ["CVE-test"])

    def test_cleanup_refuses_foreign_container_after_probe_failure(self):
        calls, lookups = [], 0

        def docker(*args, **kwargs):
            nonlocal lookups
            calls.append(args)
            if args[0] == "image":
                return json.dumps([self.image])
            if args[0] == "ps":
                lookups += 1
                return "" if lookups == 1 else "foreign-id"
            if args[0] == "run":
                raise RuntimeError("probe failed")
            if args[0] == "inspect":
                return json.dumps([{"Config": {"Labels": {AUDIT.LABEL: "foreign"}}}])
            raise AssertionError("Must not delete a foreign container")

        with (
            patch.object(AUDIT, "SCAN_SHA", self.digest),
            patch.object(AUDIT, "docker", docker),
            self.assertRaisesRegex(ValueError, "unowned"),
        ):
            AUDIT.run(self.scan)
        self.assertFalse(any(args[0] == "rm" for args in calls))


if __name__ == "__main__":
    unittest.main()
