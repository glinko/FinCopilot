#!/usr/bin/env python3
"""Pull main as data; installed code publishes only the curated roadmap projection.

No fetched Python, workflow, hooks, package manager, report text or shell command
is executed. Install this program and review-sync.py from an accepted revision;
never point its executable or Python environment at the moving source mirror.
"""

import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

REPOSITORY = "git@github.com:glinko/FinCopilot.git"
REF = "refs/heads/main"
MAX_FILES = 6000
MAX_BYTES = 64 * 1024 * 1024
SPEC = importlib.util.spec_from_file_location(
    "installed_review_sync", Path(__file__).with_name("review-sync.py")
)
SYNC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SYNC)


@dataclass(frozen=True)
class Settings:
    state: Path
    progress: Path
    operation_lock: Path
    identity: Path
    known_hosts: Path

    def validate(self):
        for path in (
            self.state,
            self.progress,
            self.operation_lock,
            self.identity,
            self.known_hosts,
        ):
            if not path.is_absolute() or path.resolve() != path or path.is_symlink():
                raise ValueError("Publisher requires direct absolute operator paths")
        for path in (self.identity, self.known_hosts):
            if not path.is_file():
                raise ValueError("Dedicated repository identity and pinned host key required")
        if self.identity.stat().st_mode & 0o077:
            raise ValueError("Repository private identity must have mode0600 or stricter")
        if self.state.exists() and (
            not self.state.is_dir()
            or self.state.stat().st_mode & 0o077
            or self.state.stat().st_uid != os.getuid()
        ):
            raise ValueError("Publisher state must be operator-owned and mode0700")
        if not self.progress.is_dir() or not self.operation_lock.is_file():
            raise ValueError("Existing review metadata and operation lock required")
        if (
            self.state == self.progress
            or self.state.is_relative_to(self.progress)
            or self.progress.is_relative_to(self.state)
        ):
            raise ValueError("Publisher state must be separate from served progress")


def git(settings, *args, cwd=None, check=True):
    # Ignore ambient Git config/agents/askpass; never inherit a deploy token.
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("GIT_", "SSH_")) and k not in {"GH_TOKEN", "GITHUB_TOKEN"}
    }
    env.update(
        {
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_LFS_SKIP_SMUDGE": "1",
        }
    )
    # Paths are passed through Git's ssh command parser, so shell metacharacters
    # are deliberately unsupported in this fixed operator installation.
    for path in (settings.identity, settings.known_hosts):
        if not re.fullmatch(r"/[A-Za-z0-9_./-]+", str(path)):
            raise ValueError("Unsupported repository credential path")
    env["GIT_SSH_COMMAND"] = (
        "ssh -F /dev/null -o BatchMode=yes -o IdentitiesOnly=yes -o IdentityAgent=none "
        "-o StrictHostKeyChecking=yes -o ConnectTimeout=10 "
        f"-o UserKnownHostsFile={settings.known_hosts} -i {settings.identity}"
    )
    result = subprocess.run(
        ["git", "-c", "core.hooksPath=/dev/null", "-c", "protocol.file.allow=always", *args],
        cwd=cwd,
        env=env,
        capture_output=True,
        timeout=90,
        check=False,
    )
    if check and result.returncode:
        raise ValueError("Repository synchronization refused; details suppressed")
    return result


def validate_tree(settings, mirror, revision):
    entries = git(settings, "--git-dir", str(mirror), "ls-tree", "-rlz", revision).stdout.split(
        b"\0"
    )
    count = total = 0
    for entry in filter(None, entries):
        metadata, name = entry.split(b"\t", 1)
        mode, kind, _oid, size = metadata.split()
        if mode not in {b"100644", b"100755"} or kind != b"blob":
            raise ValueError("Links, submodules and special source entries are forbidden")
        decoded = name.decode("utf-8")
        if "\\" in decoded or ":" in decoded or any(ord(c) < 32 for c in decoded):
            raise ValueError("Unsafe repository source path")
        path = PurePosixPath(decoded)
        if path.is_absolute() or any(part in {".", "..", ".git"} for part in path.parts):
            raise ValueError("Unsafe repository source path")
        if path.name.startswith(".env") and path.name != ".env.example":
            raise ValueError("Private environment file in incoming source")
        count += 1
        total += int(size)
        if count > MAX_FILES or total > MAX_BYTES:
            raise ValueError("Incoming source exceeds bounded metadata export budget")
    if not count:
        raise ValueError("Empty source tree")


def markers(progress):
    result = {}
    for name in ("release.json", "deployment.json"):
        path = progress / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 2_000_000:
            raise ValueError("Existing runtime markers required")
        result[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def publish(settings, source, revision, mirror):
    import fcntl

    snapshot = SYNC.generate(source, revision)
    raw = snapshot.model_dump_json().encode()
    if len(raw) > 2_000_000:
        raise ValueError("Public snapshot exceeds the deployed reader's size limit")
    with settings.operation_lock.open("a") as operation:
        fcntl.flock(operation, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with (settings.progress / ".sync.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            before_markers = markers(settings.progress)
            before = {}
            for name in ("progress.json", "sync-state.json"):
                path = settings.progress / name
                if path.is_symlink() or (path.exists() and path.stat().st_size > 2_000_000):
                    raise ValueError("Unsafe existing snapshot file")
                before[name] = path.read_bytes() if path.exists() else None
            if before["progress.json"] is None:
                raise ValueError("First publication requires the existing reviewed snapshot")
            previous = SYNC.ProgressSnapshot.model_validate_json(before["progress.json"])
            previous.validate_consistency()
            # A force-push/rollback cannot silently replace the accepted history.
            git(
                settings,
                "--git-dir",
                str(mirror),
                "merge-base",
                "--is-ancestor",
                previous.source_commit,
                revision,
            )
            archive = settings.state / "previous"
            archive.mkdir(mode=0o700, exist_ok=True)
            if archive.is_symlink():
                raise ValueError("Unsafe publisher recovery directory")
            for name, content in before.items():
                if content is not None:
                    SYNC.atomic(archive / name, content)
                    (archive / name).chmod(0o600)
            receipt_path = settings.state / "receipt.json"
            if receipt_path.is_symlink() or (
                receipt_path.exists() and receipt_path.stat().st_size > 4096
            ):
                raise ValueError("Unsafe publisher receipt")
            previous_receipt = receipt_path.read_bytes() if receipt_path.exists() else None
            try:
                SYNC.atomic(settings.progress / "progress.json", raw)
                SYNC.atomic(
                    settings.progress / "sync-state.json",
                    json.dumps(
                        {
                            "last_attempt_ok": True,
                            "attempted_at": datetime.now(timezone.utc).isoformat(),
                        }
                    ).encode(),
                )
                # Validate with the installed contract, never candidate code.
                validated = SYNC.ProgressSnapshot.model_validate_json(
                    (settings.progress / "progress.json").read_bytes()
                )
                validated.validate_consistency()
                if (
                    validated.source_commit != revision
                    or markers(settings.progress) != before_markers
                ):
                    raise ValueError("Publication verification failed")
                receipt = {
                    "source_commit": revision,
                    "previous_source_commit": previous.source_commit,
                    "published_at": snapshot.generated_at,
                    "application_deployed": False,
                    "runtime_markers_unchanged": True,
                }
                SYNC.atomic(receipt_path, json.dumps(receipt).encode())
                receipt_path.chmod(0o600)
                return receipt
            except Exception:
                for name, content in before.items():
                    if content is not None:
                        SYNC.atomic(settings.progress / name, content)
                    else:
                        (settings.progress / name).unlink(missing_ok=True)
                if previous_receipt is not None:
                    SYNC.atomic(receipt_path, previous_receipt)
                    receipt_path.chmod(0o600)
                else:
                    receipt_path.unlink(missing_ok=True)
                raise


def run(settings):
    import fcntl

    settings.validate()
    settings.state.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (settings.state / "pull.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        mirror = settings.state / "repository.git"
        if not mirror.exists():
            git(settings, "init", "--bare", str(mirror))
        if mirror.is_symlink():
            raise ValueError("Unsafe repository mirror")
        git(
            settings,
            "--git-dir",
            str(mirror),
            "fetch",
            "--no-tags",
            REPOSITORY,
            f"+{REF}:refs/remotes/publisher/main",
        )
        revision = (
            git(settings, "--git-dir", str(mirror), "rev-parse", "refs/remotes/publisher/main")
            .stdout.decode()
            .strip()
        )
        if not re.fullmatch("[a-f0-9]{40}", revision):
            raise ValueError("Invalid main revision")
        validate_tree(settings, mirror, revision)
        with tempfile.TemporaryDirectory(prefix="source-", dir=settings.state) as directory:
            candidate = Path(directory) / "checkout"
            git(settings, "clone", "--shared", "--no-checkout", str(mirror), str(candidate))
            git(settings, "checkout", "--detach", revision, cwd=candidate)
            return publish(settings, candidate, revision, mirror)


def record_failure(settings):
    """Only flag freshness; failed fetch/validation never replaces public data."""
    import fcntl

    settings.validate()
    with settings.operation_lock.open("a") as operation:
        fcntl.flock(operation, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with (settings.progress / ".sync.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            SYNC.atomic(
                settings.progress / "sync-state.json",
                json.dumps(
                    {
                        "last_attempt_ok": False,
                        "attempted_at": datetime.now(timezone.utc).isoformat(),
                    }
                ).encode(),
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--progress", type=Path, required=True)
    parser.add_argument("--operation-lock", type=Path, required=True)
    parser.add_argument("--identity", type=Path, required=True)
    parser.add_argument("--known-hosts", type=Path, required=True)
    args = parser.parse_args()
    settings = Settings(**vars(args))
    try:
        print(json.dumps(run(settings)))
    except BlockingIOError:
        print(json.dumps({"skipped": "another_owned_operation"}))
    except Exception:
        try:
            record_failure(settings)
        except Exception:
            # A busy deployment owns the lock; do not compete or touch its files.
            pass
        raise SystemExit(
            "Roadmap pull/publication refused; previous valid snapshot retained; inspect protected operator state."
        ) from None


if __name__ == "__main__":
    main()
