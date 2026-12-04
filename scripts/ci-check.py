#!/usr/bin/env python3
"""Local/CI parity commands. Synthetic checks only; no acceptance or deployment."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIGRATIONS = "apps/api/src/fincopilot_api/migrations/versions/"


def run(arguments: list[str], *, root: Path = ROOT, timeout: int = 1200) -> None:
    subprocess.run(arguments, cwd=root, check=True, timeout=timeout)


def check_format(root: Path = ROOT) -> None:
    """Freeze existing formatting debt by content, never by an exempt directory."""
    baseline = json.loads((root / ".github/format-baseline.json").read_text())
    if baseline.get("schema_version") != 1 or not isinstance(baseline.get("files"), dict):
        raise RuntimeError("Invalid formatting baseline")
    names = (
        subprocess.check_output(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root
        )
        .decode()
        .split("\0")
    )
    immutable = baseline.get("immutable_migrations", {})
    if not isinstance(immutable, dict) or not set(immutable).issubset(names):
        raise RuntimeError("An accepted migration is missing or its baseline is invalid")
    changed = []
    preserved = 0
    for name in sorted(set(names)):
        if not name.endswith(".py"):
            continue
        path = root / name
        if (
            path.is_symlink()
            or not path.is_file()
            or not path.resolve().is_relative_to(root.resolve())
        ):
            raise RuntimeError("Unsafe formatting input")
        digest = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        if name in immutable:
            if digest != immutable[name]:
                raise RuntimeError("An accepted migration was modified; use a new revision")
            continue
        if baseline["files"].get(name) == digest:
            preserved += 1
        else:
            changed.append(name)
    if changed:
        run(
            [
                "uv",
                "run",
                "--frozen",
                "--no-sync",
                "ruff",
                "format",
                "--check",
                "--output-format",
                "concise",
                *changed,
            ],
            root=root,
        )
    print(
        f"PASS format: {len(changed)} files checked; {preserved} unchanged legacy debt files; applied migrations immutable"
    )


def python_checks() -> None:
    run([sys.executable, "scripts/check_repository.py", "--syntax"])
    run(["uv", "lock", "--check", "--offline"])
    run(
        [
            "uv",
            "run",
            "--frozen",
            "--no-sync",
            "ruff",
            "check",
            "apps/api/src",
            "packages/financial-domain/src",
            "tests/backend",
        ]
    )
    check_format()
    run(["uv", "run", "--frozen", "--no-sync", "mypy"])
    for folder, pattern in (
        ("tests/repository", "test_*.py"),
        ("infrastructure/proxmox", "test_bootstrap.py"),
        ("tests/infrastructure", "test_*.py"),
    ):
        run([sys.executable, "-m", "unittest", "discover", "-s", folder, "-p", pattern, "-v"])
    report = ROOT / "artifacts/ci-unit.xml"
    report.parent.mkdir(exist_ok=True)
    run(
        [
            "uv",
            "run",
            "--frozen",
            "--no-sync",
            "pytest",
            "-q",
            "tests/backend/unit",
            f"--junitxml={report}",
        ]
    )
    run(
        [
            sys.executable,
            "scripts/ci-pytest-evidence.py",
            "--profile",
            "unit",
            "--report",
            str(report),
        ]
    )


def web_checks() -> None:
    run(["pnpm", "install", "--frozen-lockfile", "--offline", "--ignore-scripts"])
    for package, command in (
        ("web", "lint"),
        ("api-client", "typecheck"),
        ("web", "typecheck"),
        ("web", "test"),
    ):
        run(["pnpm", "--filter", f"@fincopilot/{package}", "run", command])
    run(["uv", "run", "--frozen", "--no-sync", "python", "scripts/export-openapi.py", "--check"])
    run(["pnpm", "--filter", "@fincopilot/api-client", "run", "check:generated"])
    run(["pnpm", "--filter", "@fincopilot/web", "run", "build"])


def isolated_checks(browser: bool = False) -> None:
    # The existing harnesses create nonce-labelled resources and acquire their
    # common lock. Their parents must exist before the first lock is opened.
    (ROOT.parent / "deployment-records").mkdir(mode=0o700, exist_ok=True)
    scripts = (
        [("verify-tenant-identity.py", []), ("verify-tenant-frontend.py", [])]
        if browser
        else [
            ("verify-backend.py", ["--isolated-only"]),
            ("verify-rabbitmq-health.py", []),
            ("verify-workers.py", []),
        ]
    )
    for script, options in scripts:
        run([sys.executable, f"scripts/{script}", *options], timeout=2400)


def build_images() -> None:
    for kind in ("api", "web"):
        run(
            [
                "sudo",
                "-n",
                "docker",
                "--host",
                "unix:///var/run/docker.sock",
                "build",
                "-f",
                f"apps/{kind}/Dockerfile",
                "--target",
                "runtime",
                "-t",
                f"fincopilot-ci-{kind}:local",
                ".",
            ]
        )


def scan(arguments: list[str], *, expected: int = 0, report: Path | None = None) -> None:
    # Scanner diagnostics may contain detected values. Never echo raw output or
    # publish reports as workflow artifacts; the exit code is sufficient for CI.
    result = subprocess.run(arguments, cwd=ROOT, capture_output=True, timeout=900)
    if report is not None:
        descriptor = os.open(report, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(result.stdout)
    if result.returncode != expected:
        raise RuntimeError(
            f"Security check failed (exit {result.returncode}); inspect restricted local reports, never paste detected values"
        )


def security_checks() -> None:
    os.umask(0o077)
    destination = ROOT / "artifacts/ci-security"
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    gitleaks = str(ROOT / "artifacts/ci-tools/gitleaks")
    grype = str(ROOT / "artifacts/ci-tools/grype")
    with tempfile.TemporaryDirectory(prefix="ci-secret-canary-") as private:
        # Entirely invented, never issued by a service; generated only in tmpfs/
        # operator temp storage, not a committed or reported credential.
        Path(private, "fixture.txt").write_text("FINCOPILOT_" + "TEST_SECRET_" + "X" * 32)
        scan(
            [
                gitleaks,
                "dir",
                "--config",
                str(ROOT / ".gitleaks.toml"),
                "--redact=100",
                "--no-banner",
                "--exit-code",
                "17",
                private,
            ],
            expected=17,
        )
    print("PASS secret scanner rejects the synthetic canary")
    scan(
        [
            gitleaks,
            "git",
            "--redact=100",
            "--no-banner",
            "--log-opts=--all",
            "--report-format",
            "json",
            "--report-path",
            str(destination / "secrets.json"),
            ".",
        ]
    )
    print("PASS full fetched Git history secret scan")
    # pnpm audits all dependency groups. Grype catalogs installed Python package
    # metadata in the frozen workspace; no lockfile format inference is needed.
    scan(
        ["pnpm", "audit", "--audit-level", "high", "--json"],
        report=destination / "javascript.json",
    )
    scan(
        [
            grype,
            "dir:.venv",
            "--fail-on",
            "high",
            "--output",
            "json",
            "--file",
            str(destination / "python.json"),
        ]
    )
    print("PASS JavaScript and Python dependency audits (high/critical threshold)")
    for kind in ("api", "web"):
        archive = destination / f"{kind}.tar"
        # Docker writes to stdout opened by this process, preserving user-owned
        # 0600 archives even when the Docker CLI itself requires sudo.
        with archive.open("wb") as stream:
            subprocess.run(
                [
                    "sudo",
                    "-n",
                    "docker",
                    "--host",
                    "unix:///var/run/docker.sock",
                    "save",
                    f"fincopilot-ci-{kind}:local",
                ],
                cwd=ROOT,
                stdout=stream,
                check=True,
                timeout=120,
            )
        try:
            scan(
                [
                    grype,
                    f"docker-archive:{archive}",
                    "--fail-on",
                    "high",
                    "--output",
                    "json",
                    "--file",
                    str(destination / f"{kind}.json"),
                ]
            )
        finally:
            archive.unlink(missing_ok=True)
    print("PASS API/web runtime container audits (high/critical threshold)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage", choices=("python", "web", "format", "integration", "browser", "build", "scans")
    )
    arguments = parser.parse_args()
    stages = {
        "python": python_checks,
        "web": web_checks,
        "format": check_format,
        "integration": isolated_checks,
        "browser": lambda: isolated_checks(browser=True),
        "build": build_images,
        "scans": security_checks,
    }
    try:
        stages[arguments.stage]()
    except (
        RuntimeError,
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
        OSError,
    ) as error:
        if isinstance(error, RuntimeError):
            print(str(error), file=sys.stderr)
        else:
            print("CI stage failed; see preceding sanitized check summary", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
