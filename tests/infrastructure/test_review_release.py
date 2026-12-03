"""Security boundaries for source selection and immutable applied migrations."""
import importlib.util
import json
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
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-qm", "Synthetic release")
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
        self.receipt.write_text(json.dumps({"instance_id": "owned", "applied_head": "0001",
                                          "migrations": REVIEW.migration_sources()}))
        self.receipt.chmod(0o600)
        self.values = {"FINCOPILOT_INSTANCE_ID": "owned"}

    def test_append_is_allowed_but_applied_rewrite_is_not(self):
        (self.versions / "0002.py").write_text("revision = '0002'\n")
        REVIEW.verify_migration_history(self.values, "0001")
        self.applied.write_text("revision = 'rewritten'\n")
        with self.assertRaises(REVIEW.S.StackError):
            REVIEW.verify_migration_history(self.values, "0001")

    def test_foreign_instance_or_actual_head_requires_reconciliation(self):
        for values, head in [({"FINCOPILOT_INSTANCE_ID": "foreign"}, "0001"),
                             (self.values, "different")]:
            with self.subTest(head=head), self.assertRaises(REVIEW.S.StackError):
                REVIEW.verify_migration_history(values, head)

    def test_publicly_readable_history_is_not_an_approval(self):
        self.receipt.chmod(0o644)
        with self.assertRaises(REVIEW.S.StackError):
            REVIEW.verify_migration_history(self.values, "0001")
