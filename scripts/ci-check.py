#!/usr/bin/env python3
"""Local/CI parity commands. Synthetic checks only; no acceptance or deployment."""

import argparse
import datetime as dt
import hashlib
import importlib.metadata
import json
import os
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote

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
    run(
        [
            "uv",
            "run",
            "--frozen",
            "--no-sync",
            "pytest",
            "-q",
            "tests/repository/test_quiltt_hosted_carrier.py",
            "tests/repository/test_quiltt_hosted_import.py",
            "tests/repository/test_quiltt_hosted_import_carrier.py",
            "tests/repository/test_keycloak_revocation.py",
        ]
    )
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
    run(["node", "--test", "tests/browser-contracts/tenant-progress.test.mjs"])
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
        # The complete backend also runs golden and restore profiles after its
        # 2400s current suite. The workflow covers the sequential harness budgets.
        run(
            [sys.executable, f"scripts/{script}", *options],
            timeout=3600 if script == "verify-backend.py" else 2400,
        )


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
        if kind == "api":
            run([sys.executable, "scripts/verify-api-native.py"])


def security_image_summary(value: object) -> dict:
    """Project untrusted scanner JSON into a small public diagnostic vocabulary."""
    severities = ("Critical", "High", "Medium", "Low", "Negligible", "Unknown")
    if not isinstance(value, dict) or not isinstance(value.get("matches"), list):
        raise ValueError("Invalid image summary")
    matches = value["matches"]
    if len(matches) > 10000:
        raise ValueError("Invalid image summary")
    counts = dict.fromkeys(severities, 0)
    findings = {}
    package_pattern = r"(?:@[a-z0-9][a-z0-9._-]{0,63}/)?[A-Za-z0-9][A-Za-z0-9+._-]{0,127}"
    version_pattern = r"[0-9]{1,9}(?:[.:][A-Za-z0-9.+:~_-]{1,86})?(?:[-+~][A-Za-z0-9.+:~_-]{1,32})?"
    for match in matches:
        if not isinstance(match, dict) or not isinstance(match.get("vulnerability"), dict):
            raise ValueError("Invalid image summary")
        vulnerability = match["vulnerability"]
        severity = vulnerability.get("severity")
        if not isinstance(severity, str) or severity not in counts:
            raise ValueError("Invalid image summary")
        counts[severity] += 1
        if severity not in ("Critical", "High"):
            continue
        artifact, fix = match.get("artifact"), vulnerability.get("fix")
        if not isinstance(artifact, dict) or not isinstance(fix, dict):
            raise ValueError("Invalid image summary")
        cve, package, installed = (
            vulnerability.get("id"),
            artifact.get("name"),
            artifact.get("version"),
        )
        versions = fix.get("versions")
        if (
            not isinstance(cve, str)
            or re.fullmatch(r"CVE-(?:1999|20[0-9]{2})-[0-9]{4,10}", cve) is None
            or not isinstance(package, str)
            or re.fullmatch(package_pattern, package) is None
            or re.match(
                r"(?:gh[pousr]_|github_pat_|sk[-_]|xox[baprs]-|AKIA|ASIA|AIza|eyJ)",
                package,
                re.IGNORECASE,
            )
            or re.fullmatch(r"[a-fA-F0-9]{32,}", package)
            or not isinstance(installed, str)
            or len(installed) > 96
            or re.fullmatch(version_pattern, installed) is None
            or not isinstance(versions, list)
            or len(versions) > 10
            or any(
                not isinstance(item, str)
                or len(item) > 96
                or re.fullmatch(version_pattern, item) is None
                for item in versions
            )
        ):
            raise ValueError("Invalid image summary")
        key = (severity, cve, package, installed, tuple(sorted(set(versions))))
        findings[key] = findings.get(key, 0) + 1
    ordered = sorted(findings)
    return {
        "severity_counts": counts,
        "findings": [
            {
                "severity": key[0],
                "cve": key[1],
                "package": key[2],
                "installed_version": key[3],
                "fixed_versions": list(key[4]),
                "matches": findings[key],
            }
            for key in ordered[:100]
        ],
        "omitted_findings": max(0, len(ordered) - 100),
    }


def read_security_image_report(report: Path) -> object:
    if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "getuid"):
        raise ValueError("Private image report unavailable")
    descriptor = os.open(report, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o600
            or info.st_nlink != 1
            or not 0 < info.st_size <= 16 * 1024**2
        ):
            raise ValueError("Private image report unavailable")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            payload = stream.read(16 * 1024**2 + 1)
        if len(payload) > 16 * 1024**2:
            raise ValueError("Private image report unavailable")

        def unique_object(pairs):
            value = {}
            for key, item in pairs:
                if key in value:
                    raise ValueError("Private image report unavailable")
                value[key] = item
            return value

        return json.loads(payload, object_pairs_hook=unique_object)
    finally:
        os.close(descriptor)


def emit_security_image_summary(
    report: Path, stage: str, *, review_synthetic: bool = False
) -> bool:
    """Publish a bounded diagnostic and return whether this exact report qualifies."""
    if stage not in ("api-image", "web-image"):
        return False
    try:
        value = read_security_image_report(report)
        summary = security_image_summary(value)
        print(
            "SECURITY_IMAGE_SUMMARY " + json.dumps({"stage": stage, **summary}, sort_keys=True),
            flush=True,
        )
        return (
            review_synthetic
            and stage == "api-image"
            and review_debian_exception(value, dt.datetime.now(dt.UTC).date())
        )
    except Exception:
        # Diagnostics are best effort. Never reflect malformed content or replace
        # the original scanner failure with a parsing/permission/logging error.
        return False


def review_debian_exception(value: object, today: dt.date) -> bool:
    """Match the frozen API review inventory. A database update can only narrow it."""
    if today >= dt.date(2027, 1, 22):
        return False
    summary = security_image_summary(value)
    if summary["omitted_findings"] or not summary["findings"]:
        return False
    allowed = set((ROOT / ".github/review-debian-findings.txt").read_text().splitlines())
    for row in summary["findings"]:
        key = " ".join(row[k] for k in ("severity", "cve", "package", "installed_version"))
        if key not in allowed or row["matches"] != 1 or row["fixed_versions"]:
            return False
    assert isinstance(value, dict)
    return all(
        item["artifact"].get("type") == "deb"
        and item["vulnerability"]["fix"].get("state") in ("wont-fix", "not-fixed")
        for item in value["matches"]
        if item["vulnerability"]["severity"] in ("Critical", "High")
    )


def scan(
    arguments: list[str],
    *,
    expected: int = 0,
    report: Path | None = None,
    root: Path = ROOT,
    stage: str = "security",
    image_report: Path | None = None,
    review_synthetic: bool = False,
) -> None:
    # Scanner diagnostics may contain detected values. Never echo raw output or
    # publish reports as workflow artifacts. Only image scans opt into the closed
    # field projection, never raw stdout/stderr or secret-detector reports.
    result = subprocess.run(arguments, cwd=root, capture_output=True, timeout=900)
    if report is not None:
        descriptor = os.open(report, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(result.stdout)
    if result.returncode != expected:
        if image_report is not None:
            if emit_security_image_summary(
                image_report,
                stage,
                review_synthetic=review_synthetic and expected == 0 and result.returncode == 2,
            ):
                print(
                    "::warning::Review/synthetic API image has known Debian High/Critical "
                    "findings without fixes. Exception expires 2027-01-22 UTC. "
                    "Strict release scan remains required.",
                    flush=True,
                )
                return
        raise RuntimeError(
            f"Security check {stage} failed (exit {result.returncode}); inspect restricted local reports, never paste detected values"
        )


def verify_secret_scanner(gitleaks: str) -> None:
    """Verify the default detector beside an allowed public hash, without value output."""
    public = json.loads((ROOT / ".github/format-baseline.json").read_text())["files"]
    with tempfile.TemporaryDirectory(prefix="ci-secret-canary-") as private:
        fixture_root = Path(private, "fixture")
        fixture_root.joinpath(".github").mkdir(parents=True)
        fixture = fixture_root / ".github/format-baseline.json"
        values = {
            "apps/api/src/fincopilot_api/auth_routes.py": public[
                "apps/api/src/fincopilot_api/auth_routes.py"
            ]
        }
        fixture.write_text(json.dumps(values, indent=2) + "\n")
        # The redacted report stays outside the scanned fixture directory and is
        # deleted with its 0700 parent. Its contents never enter a log/artifact.
        report = Path(private, "evidence.json")
        descriptor = os.open(report, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(descriptor)
        arguments = [
            gitleaks,
            "dir",
            "--config",
            str(ROOT / ".gitleaks.toml"),
            "--redact=100",
            "--no-banner",
            "--exit-code",
            "17",
            "--report-format",
            "json",
            "--report-path",
            str(report),
            ".",
        ]
        scan(arguments, root=fixture_root)
        # Entirely invented during execution, never issued by a service. Both
        # markers are neighbours of the allowlisted hash in the exact same file.
        values["api_key"] = secrets.token_hex(32)
        values["verification_marker"] = "FINCOPILOT_" + "TEST_SECRET_" + "X" * 32
        fixture.write_text(json.dumps(values, indent=2) + "\n")
        scan(arguments, expected=17, root=fixture_root)
        try:
            if not report.is_file() or report.stat().st_size > 1024**2:
                raise ValueError
            findings = json.loads(report.read_text())
            if (
                not isinstance(findings, list)
                or len(findings) != 2
                or {item["RuleID"] for item in findings}
                != {"generic-api-key", "fincopilot-synthetic-canary"}
                or any(
                    item["File"].replace("\\", "/").removeprefix("./")
                    != ".github/format-baseline.json"
                    for item in findings
                )
            ):
                raise ValueError
        except (OSError, ValueError, TypeError, KeyError):
            raise RuntimeError(
                "Secret scanner self-test did not prove both scoped detections"
            ) from None
    print(
        "PASS secret scanner: public hash allowed; adjacent generic key and synthetic canary rejected"
    )


def verify_inventory(report: Path, kind: str, *, root: Path = ROOT) -> None:
    """Reject clean-looking scans that omitted the installed dependency inventory."""
    try:
        if report.is_symlink() or not report.is_file() or report.stat().st_size > 16 * 1024**2:
            raise ValueError
        document = json.loads(report.read_bytes())
        components = document.get("components")
        if (
            document.get("bomFormat") != "CycloneDX"
            or not isinstance(components, list)
            or not components
        ):
            raise ValueError
        packages: dict[str, set[tuple[str, str]]] = {"pypi": set(), "npm": set()}
        for component in components:
            purl = component.get("purl", "")
            if not isinstance(purl, str):
                raise ValueError
            for ecosystem in packages:
                prefix = f"pkg:{ecosystem}/"
                if not purl.startswith(prefix):
                    continue
                identity = purl[len(prefix) :].split("#", 1)[0].split("?", 1)[0]
                name, separator, version = identity.rpartition("@")
                if not separator or not name or not version:
                    raise ValueError
                name, version = unquote(name), unquote(version)
                if ecosystem == "pypi":
                    name = re.sub(r"[-_.]+", "-", name).lower()
                packages[ecosystem].add((name, version))
        if kind == "python":
            site_packages = sorted((root / ".venv/lib").glob("python3.*/site-packages"))
            if not site_packages:
                raise ValueError
            # Explicit paths prevent the scanner's base/global interpreter from
            # supplying a different environment's packages. Metadata is read;
            # package code, entry points and fetched modules are never imported.
            expected = {
                (
                    re.sub(r"[-_.]+", "-", distribution.metadata["Name"]).lower(),
                    distribution.version,
                )
                for distribution in importlib.metadata.distributions(
                    path=[str(directory) for directory in site_packages]
                )
            }
            if not expected or not expected.issubset(packages["pypi"]):
                raise ValueError
            print(
                f"PASS Python scan inventory covers all {len(expected)} installed package/version pairs"
            )
        elif kind in {"api", "web"}:
            ecosystem, sentinels = (
                (
                    "pypi",
                    {
                        "fastapi",
                        "pydantic",
                        "sqlalchemy",
                        "psycopg",
                        "psycopg-c",
                        "cryptography",
                        "celery",
                    },
                )
                if kind == "api"
                else ("npm", {"next", "react", "react-dom"})
            )
            if not sentinels.issubset({name for name, _ in packages[ecosystem]}):
                raise ValueError
            if kind == "api" and "psycopg-binary" in {name for name, _ in packages["pypi"]}:
                raise ValueError
            print(
                f"PASS {kind} container inventory: {len(components)} components and runtime sentinels"
            )
        else:
            raise ValueError
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        raise RuntimeError(
            "Dependency inventory missing, invalid or incomplete for the selected scan"
        ) from None


def security_checks(*, review_synthetic: bool = False) -> None:
    os.umask(0o077)
    destination = ROOT / "artifacts/ci-security"
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    gitleaks = str(ROOT / "artifacts/ci-tools/gitleaks")
    grype = str(ROOT / "artifacts/ci-tools/grype")
    verify_secret_scanner(gitleaks)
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
        ],
        stage="gitleaks-history",
    )
    print("PASS full fetched Git history secret scan", flush=True)
    # pnpm audits all dependency groups. Grype catalogs installed Python package
    # metadata in the frozen workspace; no lockfile format inference is needed.
    scan(
        ["pnpm", "audit", "--audit-level", "high", "--json"],
        report=destination / "javascript.json",
        stage="javascript-dependencies",
    )
    for name in ("python.json", "python-inventory.json"):
        (destination / name).unlink(missing_ok=True)
    scan(
        [
            grype,
            "dir:.venv",
            "--fail-on",
            "high",
            "--output",
            "json=" + str(destination / "python.json"),
            "--output",
            "cyclonedx-json=" + str(destination / "python-inventory.json"),
        ],
        stage="python-dependencies",
    )
    verify_inventory(destination / "python-inventory.json", "python")
    print("PASS JavaScript and Python dependency audits (high/critical threshold)", flush=True)
    for kind in ("api", "web"):
        archive = destination / f"{kind}.tar"
        image_size = int(
            subprocess.check_output(
                [
                    "sudo",
                    "-n",
                    "docker",
                    "--host",
                    "unix:///var/run/docker.sock",
                    "image",
                    "inspect",
                    "--format",
                    "{{.Size}}",
                    f"fincopilot-ci-{kind}:local",
                ],
                cwd=ROOT,
                timeout=30,
            )
        )
        if shutil.disk_usage(destination).free < image_size + 512 * 1024**2:
            raise RuntimeError("Insufficient scanner archive headroom; keep512MiB free")
        # Docker writes to stdout opened by this process, preserving user-owned
        # 0600 archives even when the Docker CLI itself requires sudo.
        try:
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
            for name in (f"{kind}.json", f"{kind}-inventory.json"):
                (destination / name).unlink(missing_ok=True)
            scan(
                [
                    grype,
                    f"docker-archive:{archive}",
                    "--fail-on",
                    "high",
                    "--output",
                    "json=" + str(destination / f"{kind}.json"),
                    "--output",
                    "cyclonedx-json=" + str(destination / f"{kind}-inventory.json"),
                ],
                stage=f"{kind}-image",
                review_synthetic=review_synthetic and kind == "api",
                image_report=destination / f"{kind}.json",
            )
            verify_inventory(destination / f"{kind}-inventory.json", kind)
        finally:
            archive.unlink(missing_ok=True)
    if review_synthetic:
        print("Review/synthetic API and web checks complete. No release clearance.")
    else:
        print("PASS API/web runtime container audits (high/critical threshold)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage",
        choices=(
            "python",
            "web",
            "format",
            "integration",
            "browser",
            "build",
            "scans",
            "review-scans",
        ),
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
        "review-scans": lambda: security_checks(review_synthetic=True),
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
