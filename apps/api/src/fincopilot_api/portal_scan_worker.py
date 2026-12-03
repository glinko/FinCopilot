#!/usr/bin/env python3
"""Guarded review-only operator worker; app cannot declare uploads clean."""
import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, text

from fincopilot_api.portal_scan import scan_clamd
from fincopilot_api.portal_storage import LocalBlobStorage
from fincopilot_api.settings import load_migration_settings


def process(root: Path, scanner: Path) -> dict[str, int]:
    settings = load_migration_settings()
    if settings.app_env != "review":
        raise ValueError("Only owned review storage may be processed")
    storage = LocalBlobStorage(root)
    engine = create_engine(settings.migration_database_url.get_secret_value(), hide_parameters=True)
    counts = {"clean": 0, "rejected": 0, "quarantined": 0}
    try:
        for _ in range(20):
            with engine.begin() as db:
                guard = db.execute(text("SELECT environment,data_mode,project,instance_id FROM infra.environment_guard")).one()
                if tuple(guard) != ("review", "synthetic", "fincopilot-review", settings.instance_id):
                    raise ValueError("Foreign database")
                role = db.execute(text("SELECT current_user,rolsuper,rolbypassrls FROM pg_roles WHERE rolname=current_user")).one()
                if tuple(role) != ("fincopilot_migrator", False, False):
                    raise ValueError("Unsafe operator role")
                row = db.execute(text("SELECT * FROM app.portal_attachments WHERE state='quarantined' ORDER BY created_at,id FOR UPDATE SKIP LOCKED LIMIT 1")).mappings().one_or_none()
                if not row:
                    break
                state = "quarantined"
                version = None
                try:
                    data = storage.read(row["id"], row["sha256"], 20_000_000)
                    parsed = subprocess.run([sys.executable, "-m", "fincopilot_api.portal_scan", row["media_type"]],
                        input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=8)
                    if parsed.returncode:
                        state = "rejected"
                    else:
                        version = scan_clamd(scanner, data)
                        state = "clean"
                except RuntimeError:
                    state = "rejected"
                except (OSError, ValueError, subprocess.TimeoutExpired):
                    pass
                if state == "quarantined":
                    counts[state] += 1
                    break  # fail closed; avoid busy retry on missing/stale scanner
                db.execute(text("UPDATE app.portal_attachments SET state=:state,scanner_version=:scanner,version=version+1,updated_at=now() WHERE id=:id AND sha256=:sha"),
                           {"state": state, "scanner": version, "id": row["id"], "sha": hashlib.sha256(data).hexdigest()})
                counts[state] += 1
    finally:
        engine.dispose()
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--storage", type=Path, required=True)
    parser.add_argument("--scanner-socket", type=Path, required=True)
    args = parser.parse_args()
    # Aggregate states only; no filenames, contents, credentials or scanner payloads.
    try:
        print(process(args.storage, args.scanner_socket))
    except Exception:
        raise SystemExit("Upload processing failed; files remain unavailable and private diagnostics are suppressed.") from None
