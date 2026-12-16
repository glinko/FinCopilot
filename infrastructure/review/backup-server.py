#!/usr/bin/env python3
"""Scoped Proxmox SFTP repository provisioning, invoked by authorized root operator."""

import argparse
import json
import os
import pwd
import re
import stat
import subprocess
from pathlib import Path

BASE = Path("/mnt/backups/vzdump/fincopilot-review")
USER = "fincopilot-backup"
CONFIG = Path("/etc/ssh/sshd_config.d/60-fincopilot-review-backup.conf")
KEYS = Path("/etc/ssh/authorized_keys/fincopilot-backup")
MARKER = "Managed INFRA-REVIEW-01; review backups only"


def install(public_key: str) -> dict[str, object]:
    if os.getuid() != 0 or not re.fullmatch(
        r"ssh-ed25519 [A-Za-z0-9+/=]+(?: [A-Za-z0-9@._-]+)?", public_key
    ):
        raise ValueError("Expected authorized root operation and bounded public key")
    # Revalidate the discovered storage; never put backups on an assumed mount.
    config = json.loads(
        subprocess.check_output(["pvesh", "get", "/storage/BackupDir", "--output-format", "json"])
    )
    if config.get("path") != str(BASE.parent) or config.get("type") != "dir":
        raise ValueError("Backup storage changed; rediscovery required")
    for ancestor in [BASE.parent, *BASE.parent.parents]:
        info = ancestor.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError("Unsafe chroot ancestor; no unrelated permission changes")
    for path in [CONFIG, KEYS]:
        if path.exists() and (path.is_symlink() or MARKER not in path.read_text()):
            raise ValueError("Refusing foreign configuration")
    try:
        account = pwd.getpwnam(USER)
        if account.pw_gecos != MARKER:
            raise ValueError("Existing account is not managed by this item")
    except KeyError:
        subprocess.run(
            [
                "useradd",
                "--system",
                "--no-create-home",
                "--home-dir",
                "/data",
                "--shell",
                "/bin/sh",
                "--comment",
                MARKER,
                USER,
            ],
            check=True,
        )
        account = pwd.getpwnam(USER)
    if BASE.exists() and not (BASE / ".owner").exists():
        raise ValueError("Refusing foreign backup directory")
    BASE.mkdir(mode=0o755, exist_ok=True)
    (BASE / ".owner").write_text(MARKER + "\n")
    data = BASE / "data"
    data.mkdir(mode=0o700, exist_ok=True)
    os.chown(data, account.pw_uid, account.pw_gid)
    KEYS.parent.mkdir(mode=0o755, exist_ok=True)
    KEYS.write_text("# " + MARKER + '\nrestrict,from="192.168.88.56" ' + public_key + "\n")
    # Public key must be readable during sshd's user-context authorized-key check.
    KEYS.chmod(0o644)
    candidate = (
        "# " + MARKER + "\nMatch User " + USER + "\n"
        "    ChrootDirectory " + str(BASE) + "\n"
        "    ForceCommand internal-sftp -d /data -u 0077\n"
        "    AuthorizedKeysFile " + str(KEYS) + "\n"
        "    AuthenticationMethods publickey\n    PasswordAuthentication no\n"
        "    KbdInteractiveAuthentication no\n    PermitTTY no\n"
        "    AllowTcpForwarding no\n    AllowAgentForwarding no\n"
        "    X11Forwarding no\nMatch all\n"
    )
    old = CONFIG.read_bytes() if CONFIG.exists() else None
    if old != candidate.encode():
        CONFIG.write_text(candidate)
        CONFIG.chmod(0o600)
        try:
            subprocess.run(["sshd", "-t"], check=True, capture_output=True)
            subprocess.run(["systemctl", "reload", "ssh"], check=True, capture_output=True)
        except Exception:
            if old is None:
                CONFIG.unlink()
            else:
                CONFIG.write_bytes(old)
            raise
    effective = subprocess.check_output(
        ["sshd", "-T", "-C", "user=" + USER + ",host=review,addr=192.168.88.56"], text=True
    )
    if (
        "forcecommand internal-sftp" not in effective
        or "chrootdirectory " + str(BASE) not in effective
    ):
        raise ValueError("Effective confinement not verified")
    return {
        "configured": True,
        "user": USER,
        "storage": "BackupDir",
        "shell_access": False,
        "source_restricted": True,
        "new_public_port": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--public-key-file", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(install(args.public_key_file.read_text().strip())))
