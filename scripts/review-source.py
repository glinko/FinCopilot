"""One production-input fingerprint shared by tests and review promotion."""

import hashlib
import json
import subprocess
from pathlib import Path


def verified_source_digest(root: Path, commit: str) -> str:
    """Verify all source, including operator code/docs, against the selected tree."""
    names = (
        subprocess.check_output(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root
        )
        .decode()
        .split("\0")
    )
    hashes = {}
    blobs = {}
    for name in sorted(set(n for n in names if n)):
        path = root / name
        if (
            path.is_symlink()
            or not path.is_file()
            or (path.name.startswith(".env") and path.name != ".env.example")
        ):
            raise ValueError("Unsafe release source")
        data = path.read_bytes()
        if b"\0" not in data:
            data = data.replace(b"\r\n", b"\n")
        hashes[name] = hashlib.sha256(data).hexdigest()
        blobs[name] = hashlib.sha1(
            b"blob " + str(len(data)).encode() + b"\0" + data, usedforsecurity=False
        ).hexdigest()
    tree = subprocess.check_output(["git", "ls-tree", "-r", "-z", commit], cwd=root)
    expected = {}
    for row in tree.split(b"\0"):
        if not row:
            continue
        metadata, name = row.split(b"\t", 1)
        mode, kind, identifier = metadata.decode().split()
        if mode not in {"100644", "100755"} or kind != "blob":
            raise ValueError("Unsafe release tree")
        expected[name.decode()] = identifier
    if expected != blobs:
        raise ValueError("Selected commit differs from current operator/application source")
    return hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()


def image_fingerprint(root: Path, kind: str) -> str:
    if kind not in {"api", "web"}:
        raise ValueError("Unknown review image")
    names = (
        subprocess.check_output(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], cwd=root
        )
        .decode()
        .split("\0")
    )
    prefixes = (
        ("apps/api/", "packages/financial-domain/")
        if kind == "api"
        else ("apps/web/", "packages/ui/", "packages/api-client/")
    )
    roots = {
        "pyproject.toml",
        "uv.lock",
        "package.json",
        "pnpm-lock.yaml",
        "pnpm-workspace.yaml",
        ".npmrc",
        ".dockerignore",
    }
    selected = sorted(
        {
            n
            for n in names
            if n
            and (n in roots or n.startswith(prefixes))
            and not n.endswith(".md")
            and not n.startswith("apps/web/tests/")
        }
    )
    return hashlib.sha256(
        json.dumps(
            {n: hashlib.sha256((root / n).read_bytes()).hexdigest() for n in selected},
            sort_keys=True,
        ).encode()
    ).hexdigest()
