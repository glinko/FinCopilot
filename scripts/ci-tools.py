#!/usr/bin/env python3
"""Install reviewed, checksum-pinned Linux scanner binaries without shell installers."""

import hashlib
import json
import os
import platform
import tarfile
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def install(root: Path = ROOT) -> None:
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise RuntimeError("Scanner installer requires Linux x86_64")
    pins = json.loads((root / ".github/ci-tools.json").read_text())
    destination = root / "artifacts/ci-tools"
    destination.mkdir(parents=True, exist_ok=True, mode=0o700)
    for name in ("gitleaks", "grype"):
        spec = pins[name]
        with urllib.request.urlopen(spec["url"], timeout=60) as response:
            payload = response.read(150 * 1024**2 + 1)
        if len(payload) > 150 * 1024**2:
            raise RuntimeError("Scanner archive size limit exceeded")
        if hashlib.sha256(payload).hexdigest() != spec["sha256"]:
            raise RuntimeError("Scanner archive checksum mismatch")
        with tempfile.TemporaryFile() as archive_file:
            archive_file.write(payload)
            archive_file.seek(0)
            with tarfile.open(fileobj=archive_file, mode="r:gz") as archive:
                member = archive.getmember(name)
                if not member.isfile() or member.size > 150 * 1024**2:
                    raise RuntimeError("Unexpected scanner archive member")
                stream = archive.extractfile(member)
                if stream is None:
                    raise RuntimeError("Missing scanner executable")
                binary = stream.read()
        target = destination / name
        descriptor = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o700)
        with os.fdopen(descriptor, "wb") as output:
            output.write(binary)
        target.chmod(0o700)
        print(f"Installed checksum-verified {name} {spec['version']}")


if __name__ == "__main__":
    install()
