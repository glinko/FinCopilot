"""One production-input fingerprint shared by tests and review promotion."""
import hashlib
import json
import subprocess
from pathlib import Path


def image_fingerprint(root: Path, kind: str) -> str:
    if kind not in {"api","web"}:
        raise ValueError("Unknown review image")
    names=subprocess.check_output(["git","ls-files","-z","--cached","--others","--exclude-standard"],cwd=root).decode().split("\0")
    prefixes=("apps/api/","packages/financial-domain/") if kind=="api" else (
        "apps/web/","packages/ui/","packages/api-client/")
    roots={"pyproject.toml","uv.lock","package.json","pnpm-lock.yaml","pnpm-workspace.yaml",".npmrc",".dockerignore"}
    selected=sorted({n for n in names if n and (n in roots or n.startswith(prefixes))
                     and not n.endswith(".md") and not n.startswith("apps/web/tests/")})
    return hashlib.sha256(json.dumps({n:hashlib.sha256((root/n).read_bytes()).hexdigest()
                                    for n in selected},sort_keys=True).encode()).hexdigest()
