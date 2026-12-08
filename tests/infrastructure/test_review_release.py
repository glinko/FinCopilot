"""Security boundaries for source selection and immutable applied migrations."""

import importlib.util
import json
import socket
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


SOURCE = module("review-source")
REVIEW = module("review-stack")
BACKUP = module("review-backup")


class SourceBoundary(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.git("init", "-q")
        self.git("config", "core.autocrlf", "false")
        (self.root / "README.md").write_bytes(b"Approved documentation\n")
        (self.root / "operator.py").write_bytes(b"print('approved operator')\n")
        self.git("add", ".")
        self.git(
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-qm",
            "Synthetic release",
        )
        self.commit = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True)

    def test_committed_source_and_transport_line_endings(self):
        digest = SOURCE.verified_source_digest(self.root, self.commit)
        (self.root / "README.md").write_bytes(b"Approved documentation\r\n")
        self.assertEqual(SOURCE.verified_source_digest(self.root, self.commit), digest)

    def test_operator_or_documentation_drift_cannot_use_old_approval(self):
        for name in ["operator.py", "README.md"]:
            with self.subTest(name=name):
                path = self.root / name
                before = path.read_bytes()
                path.write_bytes(before + b"unreviewed change\n")
                with self.assertRaises(ValueError):
                    SOURCE.verified_source_digest(self.root, self.commit)
                path.write_bytes(before)

    def test_binary_reference_bytes_are_verified_without_text_normalization(self):
        path = self.root / "reference.png"
        original = b"\x89PNG\r\n\x1a\n\0synthetic\r\n"
        path.write_bytes(original)
        self.git("add", "reference.png")
        self.git(
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-qm",
            "Synthetic binary reference",
        )
        commit = self.git("rev-parse", "HEAD").strip()
        digest = SOURCE.verified_source_digest(self.root, commit)
        self.assertEqual(SOURCE.verified_source_digest(self.root, commit), digest)
        path.write_bytes(original.replace(b"\r\n", b"\n"))
        with self.assertRaises(ValueError):
            SOURCE.verified_source_digest(self.root, commit)

    def test_untracked_operator_is_not_invisible_to_release_gate(self):
        (self.root / "unexpected.py").write_text("print('unapproved')\n")
        with self.assertRaises(ValueError):
            SOURCE.verified_source_digest(self.root, self.commit)

    def test_secret_named_source_is_rejected(self):
        (self.root / ".env.private").write_text("SYNTHETIC_ONLY=yes\n")
        with self.assertRaisesRegex(ValueError, "Unsafe release source"):
            SOURCE.verified_source_digest(self.root, self.commit)


class AppliedMigrationBoundary(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.versions = self.root / "apps/api/src/fincopilot_api/migrations/versions"
        self.versions.mkdir(parents=True)
        self.applied = self.versions / "0001.py"
        self.applied.write_text("revision = '0001'\n")
        self.base = self.root / "private"
        self.base.mkdir(mode=0o700)
        self.root_patch = patch.object(REVIEW.S, "ROOT", self.root)
        self.base_patch = patch.object(REVIEW, "BASE", self.base)
        self.root_patch.start()
        self.base_patch.start()
        self.addCleanup(self.root_patch.stop)
        self.addCleanup(self.base_patch.stop)
        self.receipt = self.base / "migration-history.private.json"
        self.receipt.write_text(
            json.dumps(
                {
                    "instance_id": "owned",
                    "applied_head": "0001",
                    "migrations": REVIEW.migration_sources(),
                }
            )
        )
        self.receipt.chmod(0o600)
        self.values = {"FINCOPILOT_INSTANCE_ID": "owned"}

    def test_append_is_allowed_but_applied_rewrite_is_not(self):
        (self.versions / "0002.py").write_text("revision = '0002'\n")
        REVIEW.verify_migration_history(self.values, "0001")
        self.applied.write_text("revision = 'rewritten'\n")
        with self.assertRaises(REVIEW.S.StackError):
            REVIEW.verify_migration_history(self.values, "0001")

    def test_foreign_instance_or_actual_head_requires_reconciliation(self):
        for values, head in [
            ({"FINCOPILOT_INSTANCE_ID": "foreign"}, "0001"),
            (self.values, "different"),
        ]:
            with self.subTest(head=head), self.assertRaises(REVIEW.S.StackError):
                REVIEW.verify_migration_history(values, head)

    def test_publicly_readable_history_is_not_an_approval(self):
        self.receipt.chmod(0o644)
        with self.assertRaises(REVIEW.S.StackError):
            REVIEW.verify_migration_history(self.values, "0001")


class FinancialRecoveryScope(unittest.TestCase):
    fixture = {
        "tenant_id": "00000000-0000-4000-8000-000000000001",
        "accounts": {"review-administrator": {"user_id": "00000000-0000-4000-8000-000000000002"}},
    }

    def test_grown_inventory_keeps_exact_scoped_identity_fingerprint(self):
        def compose(*args):
            self.assertIn("SET LOCAL ROLE fincopilot_app", args[-1])
            self.assertIn("jsonb_agg(id ORDER BY id)", args[-1])
            return "owned=5:" + "a" * 64 + "\nforeign=0\n"

        self.assertEqual(
            BACKUP.financial_scope_proof(compose, self.fixture),
            {"owned": "owned=5:" + "a" * 64, "foreign": 0},
        )

    def test_foreign_visibility_or_missing_owned_proof_fails_closed(self):
        for response in [
            "owned=5:" + "a" * 64 + "\nforeign=1\n",
            "foreign=0\n",
            "owned=5:invalid\nforeign=0\n",
        ]:
            with self.subTest(response=response), self.assertRaises(ValueError):
                BACKUP.financial_scope_proof(lambda *args: response, self.fixture)

    def test_untrusted_fixture_identifier_never_reaches_sql(self):
        with self.assertRaises(ValueError):
            BACKUP.financial_scope_proof(
                lambda *args: self.fail("Unexpected SQL"),
                {**self.fixture, "tenant_id": "'; SELECT 1; --"},
            )


class DailyRetentionBoundary(unittest.TestCase):
    def snapshot(self, identifier, tags=None):
        return {
            "id": identifier,
            "hostname": socket.gethostname(),
            "tags": tags if tags is not None else ["fincopilot-review", "daily"],
        }

    def test_only_daily_removals_from_verified_plan_are_executed(self):
        new, old = "a" * 64, "b" * 64
        plan = [{"keep": [self.snapshot(new)], "remove": [self.snapshot(old)]}]
        with patch.object(BACKUP, "run_restic", side_effect=[json.dumps(plan), ""]) as run:
            proof = BACKUP.retain_daily(new)
        self.assertEqual(proof["daily_snapshots_removed"], 1)
        self.assertEqual(run.call_args_list[1].args, ("forget", "--prune", old))
        self.assertIn("host,tags", run.call_args_list[0].args)

    def test_manual_or_foreign_points_cannot_be_removed(self):
        new, old = "a" * 64, "b" * 64
        manual = self.snapshot(old, ["fincopilot-review", "review"])
        foreign = {**self.snapshot(old), "hostname": "foreign"}
        for selected in [manual, foreign]:
            plan = [{"keep": [self.snapshot(new)], "remove": [selected]}]
            with (
                self.subTest(selected=selected),
                patch.object(BACKUP, "run_restic", return_value=json.dumps(plan)) as run,
            ):
                with self.assertRaises(ValueError):
                    BACKUP.retain_daily(new)
                self.assertEqual(run.call_count, 1)

    def test_new_recovery_point_must_survive_and_bad_plans_fail_closed(self):
        new = "a" * 64
        for plan in [
            [],
            [{"keep": [], "remove": [self.snapshot(new)]}],
            [{"keep": [self.snapshot(new)], "remove": [self.snapshot(new)]}],
        ]:
            with (
                self.subTest(plan=plan),
                patch.object(BACKUP, "run_restic", return_value=json.dumps(plan)) as run,
            ):
                with self.assertRaises(ValueError):
                    BACKUP.retain_daily(new)
                self.assertEqual(run.call_count, 1)
