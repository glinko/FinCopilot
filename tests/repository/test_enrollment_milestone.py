"""Closed independent-step evidence; never hide a later identity-run failure."""

import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "milestone_identity", ROOT / "scripts/verify-tenant-identity.py"
)
IDENTITY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(IDENTITY)


def proof():
    return {
        **{
            name: True
            for name in (
                "passed",
                "closed_denied",
                "open_customer_join",
                "invitation_captured",
                "capture_alone_unenrolled",
                "invitation_prefetch_unconsumed",
                "approval_requires_customer_confirmation",
                "exactly_once_workspace",
                "customer_admin_denied",
                "existing_member_not_rejoined",
                "browser_get_without_origin",
                "financial_isolation",
                "fixture_cleanup",
            )
        },
        "scope": "owned-L1-customer-enrollment",
        "automatic_financial_grants": 0,
        "external_delivery_verified": False,
    }


class MilestoneEvidence(unittest.TestCase):
    def test_customer_milestone_is_closed_without_identifiers_or_a_whole_run_pass_claim(self):
        value = proof()
        self.assertEqual(IDENTITY.validated_customer_enrollment_summary(value), value)
        for change in (
            {"fixture_cleanup": False},
            {"passed": 1},
            {"financial_isolation": "true"},
            {"automatic_financial_grants": False},
            {"automatic_financial_grants": 0.0},
            {"external_delivery_verified": True},
            {"whole_identity_run_passed": True},
            {"token": "private-must-not-echo"},
            {"scope": "complete-P2-42"},
        ):
            with self.subTest(change=change), self.assertRaises(IDENTITY.S.StackError) as result:
                IDENTITY.validated_customer_enrollment_summary({**value, **change})
            self.assertNotIn("private", str(result.exception))


@unittest.skipUnless(os.name == "posix", "Native milestone custody uses Linux permissions")
class NativeMilestoneCustody(unittest.TestCase):
    def directory(self):
        value = tempfile.TemporaryDirectory()
        self.addCleanup(value.cleanup)
        return Path(value.name)

    def prepare(self, tmp_path, raw=None):
        directory = tmp_path / "owned"
        directory.mkdir(mode=0o700)
        path = directory / "customer-enrollment.json"
        path.write_text(json.dumps(proof()) if raw is None else raw, encoding="utf-8")
        path.chmod(0o600)
        return directory, path

    def test_actual_private_file_reads_the_exact_closed_proof(self):
        _, path = self.prepare(self.directory())
        assert IDENTITY.read_customer_enrollment_milestone(path) == proof()

    def test_unsafe_custody_is_not_successful_evidence(self):
        for change in ("public_parent", "public_file", "symlink", "hardlink", "wrong_name"):
            with self.subTest(change=change):
                self.unsafe_custody(change)

    def unsafe_custody(self, change):
        directory, path = self.prepare(self.directory())
        if change == "public_parent":
            directory.chmod(0o750)
        elif change == "public_file":
            path.chmod(0o640)
        elif change == "symlink":
            target = directory / "target"
            path.rename(target)
            path.symlink_to(target)
        elif change == "hardlink":
            os.link(path, directory / "other")
        else:
            target = directory / "other.json"
            path.rename(target)
            path = target
        with self.assertRaisesRegex(
            IDENTITY.S.StackError, "^Customer enrollment milestone unavailable$"
        ):
            IDENTITY.read_customer_enrollment_milestone(path)

    def test_untrusted_private_payload_is_rejected_without_rendering_it(self):
        for kind in ("duplicate", "nonfinite", "oversized", "incomplete"):
            with self.subTest(kind=kind):
                self.unsafe_payload(kind)

    def unsafe_payload(self, kind):
        valid = json.dumps(proof())
        raw = {
            "duplicate": valid[:-1] + ',"passed":true}',
            "nonfinite": valid.replace(
                '"automatic_financial_grants": 0', '"automatic_financial_grants": NaN'
            ),
            "oversized": "private-must-not-echo" * 1000,
            "incomplete": '{"token":"private-must-not-echo"',
        }[kind]
        _, path = self.prepare(self.directory(), raw)
        with self.assertRaises(IDENTITY.S.StackError) as result:
            IDENTITY.read_customer_enrollment_milestone(path)
        self.assertNotIn("private", str(result.exception))

    def test_link_added_during_read_cannot_pass_the_final_fd_guard(self):
        directory, path = self.prepare(self.directory())
        real_read = os.read

        def changed_read(descriptor, count):
            raw = real_read(descriptor, count)
            os.link(path, directory / "late-link")
            return raw

        with (
            patch.object(IDENTITY.os, "read", changed_read),
            self.assertRaises(IDENTITY.S.StackError),
        ):
            IDENTITY.read_customer_enrollment_milestone(path)
