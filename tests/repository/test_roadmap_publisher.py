"""Publisher trust boundaries; Linux exercises real locks, Git and export code."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "review_progress_pull", ROOT / "scripts/review-progress-pull.py"
)
PULL = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = PULL
SPEC.loader.exec_module(PULL)


class PublisherTransport(unittest.TestCase):
    def test_git_strips_ambient_tokens_agents_hooks_and_enforces_pinned_host(self):
        settings = SimpleNamespace(
            identity=PurePosixPath("/run/publisher/key"),
            known_hosts=PurePosixPath("/run/publisher/hosts"),
        )
        result = SimpleNamespace(returncode=0, stdout=b"")
        with (
            patch.dict(
                os.environ,
                {
                    "GH_TOKEN": "fixture-hidden",
                    "GITHUB_TOKEN": "fixture-hidden",
                    "GIT_CONFIG_COUNT": "9",
                    "GIT_SSH_COMMAND": "unsafe-command",
                    "SSH_AUTH_SOCK": "/unsafe-agent",
                },
            ),
            patch.object(PULL.subprocess, "run", return_value=result) as run,
        ):
            PULL.git(settings, "status")
        arguments, options = run.call_args
        self.assertEqual(arguments[0][:4], ["git", "-c", "core.hooksPath=/dev/null", "-c"])
        self.assertFalse(options["check"])
        self.assertEqual(options["timeout"], 90)
        environment = options["env"]
        self.assertNotIn("GH_TOKEN", environment)
        self.assertNotIn("GITHUB_TOKEN", environment)
        self.assertNotIn("GIT_CONFIG_COUNT", environment)
        self.assertNotIn("SSH_AUTH_SOCK", environment)
        self.assertEqual(environment["GIT_CONFIG_GLOBAL"], os.devnull)
        command = environment["GIT_SSH_COMMAND"]
        self.assertIn("StrictHostKeyChecking=yes", command)
        self.assertIn("IdentityAgent=none", command)
        self.assertIn("IdentitiesOnly=yes", command)

    def test_credential_path_shell_metacharacters_and_failed_transport_are_closed(self):
        settings = SimpleNamespace(
            identity=PurePosixPath("/run/key;echo-bad"), known_hosts=PurePosixPath("/run/hosts")
        )
        with patch.object(PULL.subprocess, "run") as run, self.assertRaises(ValueError):
            PULL.git(settings, "status")
        run.assert_not_called()
        settings.identity = PurePosixPath("/run/key")
        private = "fixture-secret-diagnostic"
        with (
            patch.object(
                PULL.subprocess,
                "run",
                return_value=SimpleNamespace(returncode=1, stderr=private.encode()),
            ),
            self.assertRaises(ValueError) as raised,
        ):
            PULL.git(settings, "status")
        self.assertNotIn(private, str(raised.exception))

    def test_incoming_links_private_files_traversal_and_budget_fail_closed(self):
        invalid = [
            (b"120000", b"blob", b"symlink"),
            (b"160000", b"commit", b"submodule"),
            (b"100644", b"blob", b".env.local"),
            (b"100644", b"blob", b"../outside"),
            (b"100644", b"blob", b"/absolute"),
            (b"100644", b"blob", b".git/config"),
        ]
        for mode, kind, name in invalid:
            with self.subTest(name=name):
                record = mode + b" " + kind + b" " + b"a" * 40 + b" 5\t" + name + b"\0"
                with (
                    patch.object(PULL, "git", return_value=SimpleNamespace(stdout=record)),
                    self.assertRaises(ValueError),
                ):
                    PULL.validate_tree(None, None, "a" * 40)
        record = b"100644 blob " + b"a" * 40 + b" 5\tsafe.md\0"
        with patch.object(PULL, "git", return_value=SimpleNamespace(stdout=record)):
            PULL.validate_tree(None, None, "a" * 40)
            with patch.object(PULL, "MAX_BYTES", 4), self.assertRaises(ValueError):
                PULL.validate_tree(None, None, "a" * 40)
            with patch.object(PULL, "MAX_FILES", 0), self.assertRaises(ValueError):
                PULL.validate_tree(None, None, "a" * 40)


@unittest.skipIf(
    os.name == "nt", "Real Linux fcntl/file-mode publication boundary runs on the verification host"
)
class PublisherPublication(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        root = Path(self.directory.name).resolve()
        self.source = root / "source"
        self.source.mkdir()
        self.settings = PULL.Settings(
            root / "state",
            root / "progress",
            root / "operation.lock",
            root / "identity",
            root / "known-hosts",
        )
        for path in (self.settings.state, self.settings.progress):
            path.mkdir(mode=0o700)
        for path in (
            self.settings.operation_lock,
            self.settings.identity,
            self.settings.known_hosts,
        ):
            path.touch(mode=0o600)
        self.settings.validate()
        self.git("init", "--quiet", str(self.source))
        (self.source / "ROADMAP.md").write_text(
            "\n".join(
                f"| {number} | Phase {number} | {'none' if number == 0 else '0'} | `specified` | proposed |"
                for number in range(9)
            )
        )
        self.public = {
            "public_pack_phases": [0],
            "project": "Synthetic fixture",
            "description": "Synthetic planning metadata",
            "phase_descriptions": {str(number): ["Scope", "Outcome"] for number in range(9)},
            "task_descriptions": {"P0-01": "Fixture task"},
            "acceptance": {},
            "report_summaries": {},
            "tests": {},
            "limitations": {},
            "changes": [],
            "changelog": [],
        }
        (self.source / "docs/product").mkdir(parents=True)
        self.base = self.source / "docs/implementation/phase-00"
        self.base.mkdir(parents=True)
        (self.base / "task.md").write_text("Synthetic task specification")
        (self.base / "report.md").write_text("Independent fixture acceptance receipt")
        self.manifest = {
            "schema_version": 1,
            "phase": 0,
            "tasks": [
                {
                    "id": "P0-01",
                    "name": "Fixture",
                    "status": "pending",
                    "specification": "task.md",
                    "report": "report.md",
                    "dependencies": [],
                }
            ],
        }
        self.write_metadata()
        self.previous = self.commit()
        self.git("branch", "-M", "main", cwd=self.source)
        snapshot = PULL.SYNC.generate(self.source, self.previous)
        (self.settings.progress / "progress.json").write_text(snapshot.model_dump_json())
        (self.settings.progress / "sync-state.json").write_text('{"last_attempt_ok": true}')
        for name in ("release.json", "deployment.json"):
            (self.settings.progress / name).write_text('{"immutable_runtime": true}')
        self.before = {
            name: (self.settings.progress / name).read_bytes()
            for name in ("progress.json", "sync-state.json", "release.json", "deployment.json")
        }

    def git(self, *arguments, cwd=None):
        return subprocess.run(
            ["git", "-c", "core.hooksPath=/dev/null", *arguments],
            cwd=cwd,
            capture_output=True,
            check=True,
        )

    def local_transport(self, _settings, *arguments, cwd=None, check=True):
        # The publication tests require no network/credential access: only real
        # ancestry operations on the synthetic local repository are permitted.
        self.assertIn("merge-base", arguments)
        return self.git(*arguments, cwd=cwd)

    def write_metadata(self):
        (self.source / "docs/product/progress-public.json").write_text(json.dumps(self.public))
        (self.base / "implementation.yaml").write_text(json.dumps(self.manifest))

    def commit(self):
        self.git("add", ".", cwd=self.source)
        self.git(
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "--quiet",
            "-m",
            "Synthetic fixture",
            cwd=self.source,
        )
        return self.git("rev-parse", "HEAD", cwd=self.source).stdout.decode().strip()

    def accepted_candidate(self):
        self.manifest["tasks"][0]["status"] = "completed"
        self.public["acceptance"]["P0-01"] = {
            "accepted": True,
            "evidence": "synthetic-independent-receipt",
            "revision": self.previous,
        }
        self.write_metadata()
        return self.commit()

    def publish(self, revision):
        with patch.object(PULL, "git", side_effect=self.local_transport):
            return PULL.publish(self.settings, self.source, revision, self.source / ".git")

    def assert_preserved(self):
        for name, content in self.before.items():
            self.assertEqual((self.settings.progress / name).read_bytes(), content)

    def test_accepted_metadata_publishes_without_executing_fetched_code_or_changing_runtime(self):
        sentinel = self.source.parent / "must-not-exist"
        (self.source / "setup.py").write_text(f"raise RuntimeError({str(sentinel)!r})")
        revision = self.accepted_candidate()
        receipt = self.publish(revision)
        self.assertFalse(sentinel.exists())
        self.assertFalse(receipt["application_deployed"])
        observed = PULL.SYNC.ProgressSnapshot.model_validate_json(
            (self.settings.progress / "progress.json").read_bytes()
        )
        self.assertEqual(observed.phases[0].accepted, 1)
        self.assertEqual(observed.source_commit, revision)
        self.assertEqual(observed.current_phase, 0)
        for name in ("release.json", "deployment.json"):
            self.assertEqual((self.settings.progress / name).read_bytes(), self.before[name])
        self.assertEqual(
            (self.settings.state / "previous/progress.json").read_bytes(),
            self.before["progress.json"],
        )

    def test_missing_human_receipt_and_dirty_source_preserve_snapshot(self):
        self.manifest["tasks"][0]["status"] = "completed"
        self.write_metadata()
        revision = self.commit()
        with self.assertRaises(ValueError):
            self.publish(revision)
        self.assert_preserved()
        revision = self.accepted_candidate()
        (self.base / "task.md").write_text("Uncommitted contract drift")
        with self.assertRaises(ValueError):
            self.publish(revision)
        self.assert_preserved()

    def test_write_failure_restores_last_valid_metadata(self):
        revision = self.accepted_candidate()
        atomic = PULL.SYNC.atomic
        failed = False

        def interrupted(path, content):
            nonlocal failed
            if path == self.settings.progress / "sync-state.json" and not failed:
                failed = True
                raise OSError("Synthetic interrupted state write")
            atomic(path, content)

        with patch.object(PULL.SYNC, "atomic", side_effect=interrupted), self.assertRaises(OSError):
            self.publish(revision)
        self.assert_preserved()

    def test_receipt_write_failure_restores_public_pair_and_previous_receipt(self):
        revision = self.accepted_candidate()
        receipt = self.settings.state / "receipt.json"
        previous = b'{"source_commit":"synthetic-previous-publication"}'
        receipt.write_bytes(previous)
        receipt.chmod(0o600)
        atomic = PULL.SYNC.atomic
        failed = False

        def interrupted(path, content):
            nonlocal failed
            if path == receipt and not failed:
                failed = True
                raise OSError("Synthetic interrupted receipt write")
            atomic(path, content)

        with patch.object(PULL.SYNC, "atomic", side_effect=interrupted), self.assertRaises(OSError):
            self.publish(revision)
        self.assertTrue(failed)
        self.assert_preserved()
        self.assertEqual(receipt.read_bytes(), previous)
        self.assertEqual(receipt.stat().st_mode & 0o777, 0o600)

    def test_receipt_chmod_failure_after_write_restores_previous_metadata_and_mode(self):
        revision = self.accepted_candidate()
        receipt = self.settings.state / "receipt.json"
        previous = b'{"source_commit":"synthetic-previous-publication"}'
        receipt.write_bytes(previous)
        receipt.chmod(0o600)
        chmod = Path.chmod
        failed = False

        def interrupted(path, mode, **options):
            nonlocal failed
            if path == receipt and not failed:
                failed = True
                raise OSError("Synthetic interrupted receipt chmod")
            chmod(path, mode, **options)

        with patch.object(Path, "chmod", new=interrupted), self.assertRaises(OSError):
            self.publish(revision)
        self.assertTrue(failed)
        self.assert_preserved()
        self.assertEqual(receipt.read_bytes(), previous)
        self.assertEqual(receipt.stat().st_mode & 0o777, 0o600)

    def test_acceptance_report_cannot_point_outside_incoming_source(self):
        outside = self.source.parent / "unrelated-report.md"
        outside.write_text("Unrelated operator file, never acceptance evidence")
        self.manifest["tasks"][0]["report"] = str(outside)
        revision = self.accepted_candidate()
        with self.assertRaises(ValueError):
            self.publish(revision)
        self.assert_preserved()

    def test_oversized_public_projection_is_rejected_before_publication(self):
        self.public["project"] = "S" * 2_000_001
        revision = self.accepted_candidate()
        with self.assertRaisesRegex(ValueError, "deployed reader's size limit"):
            self.publish(revision)
        self.assert_preserved()
        self.assertFalse((self.settings.state / "receipt.json").exists())
        self.assertFalse((self.settings.state / "previous").exists())

    def test_backward_source_revision_cannot_replace_newer_publication(self):
        revision = self.accepted_candidate()
        self.publish(revision)
        after = (self.settings.progress / "progress.json").read_bytes()
        self.git("checkout", "--quiet", "--detach", self.previous, cwd=self.source)
        with self.assertRaises(subprocess.CalledProcessError):
            self.publish(self.previous)
        self.assertEqual((self.settings.progress / "progress.json").read_bytes(), after)

    def test_symlinked_operator_state_is_rejected(self):
        linked = self.settings.state.parent / "linked"
        linked.symlink_to(self.settings.state, target_is_directory=True)
        settings = PULL.Settings(
            linked,
            self.settings.progress,
            self.settings.operation_lock,
            self.settings.identity,
            self.settings.known_hosts,
        )
        with self.assertRaises(ValueError):
            settings.validate()

    def test_full_pull_uses_real_bare_mirror_and_only_local_fixed_main_transport(self):
        revision = self.accepted_candidate()
        original = PULL.git

        def fixed_local_repository(settings, *arguments, **options):
            arguments = tuple(
                str(self.source) if argument == PULL.REPOSITORY else argument
                for argument in arguments
            )
            return original(settings, *arguments, **options)

        with patch.object(PULL, "git", side_effect=fixed_local_repository):
            receipt = PULL.run(self.settings)
        self.assertEqual(receipt["source_commit"], revision)
        self.assertTrue((self.settings.state / "repository.git/objects").is_dir())
        self.assertEqual(list(self.settings.state.glob("source-*")), [])
        self.assertEqual(
            (self.settings.progress / "release.json").read_bytes(), self.before["release.json"]
        )

    def test_failed_pull_flags_staleness_without_replacing_progress_or_runtime(self):
        PULL.record_failure(self.settings)
        self.assertFalse(
            json.loads((self.settings.progress / "sync-state.json").read_bytes())["last_attempt_ok"]
        )
        for name in ("progress.json", "release.json", "deployment.json"):
            self.assertEqual((self.settings.progress / name).read_bytes(), self.before[name])

    def test_busy_deployment_lock_prevents_publication_and_failure_marker(self):
        import fcntl

        revision = self.accepted_candidate()
        with self.settings.operation_lock.open("a") as locked:
            fcntl.flock(locked, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaises(BlockingIOError):
                self.publish(revision)
            with self.assertRaises(BlockingIOError):
                PULL.record_failure(self.settings)
        self.assert_preserved()

    def test_draft_phase_pack_has_no_public_task_denominator_or_dispatch_effect(self):
        draft = self.source / "docs/implementation/phase-01"
        draft.mkdir()
        (draft / "implementation.yaml").write_text(
            json.dumps(
                {
                    "schema_version": 1,
                    "phase": 1,
                    "tasks": [
                        {
                            "id": "P1-01",
                            "name": "Unapproved planning task",
                            "status": "pending",
                            "specification": "draft.md",
                            "report": "not-started.md",
                            "dependencies": [],
                        }
                    ],
                }
            )
        )
        (draft / "draft.md").write_text(
            "Draft only; no public description or accepted report exists"
        )
        revision = self.commit()
        observed = PULL.SYNC.generate(self.source, revision)
        self.assertEqual(observed.current_phase, 0)
        self.assertEqual(observed.phases[1].tasks, [])
        self.assertIsNone(observed.phases[1].mandatory)
        self.assertIsNone(observed.phases[1].progress)
        self.assertEqual(observed.phases[1].status, "not_started")

    def test_invalid_public_pack_inventory_cannot_silently_approve_a_phase(self):
        for inventory in ([False], [0, 0], [0, 9], ["0"], [], [1]):
            with self.subTest(inventory=inventory):
                self.public["public_pack_phases"] = inventory
                self.write_metadata()
                with self.assertRaisesRegex(ValueError, "public pack inventory"):
                    PULL.SYNC.generate(self.source)
        self.assert_preserved()


if __name__ == "__main__":
    unittest.main()
