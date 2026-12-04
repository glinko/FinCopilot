import argparse
import json
import logging
import sys
from pathlib import Path

import uvicorn

from fincopilot_api.app import create_app
from fincopilot_api.migrate import migrate
from fincopilot_api.settings import ConfigurationError, load_migration_settings
from fincopilot_api.telemetry.events import configure_logging


def main() -> int:
    parser = argparse.ArgumentParser(description="Synthetic FinCopilot backend")
    parser.add_argument("action", choices=("serve", "migrate"))
    parser.add_argument("--workspace-tenant-map", type=Path)
    parser.add_argument("--financial-namespace-map", type=Path)
    parser.add_argument("--target", choices=("head", "p0cr_0005", "p0cr_0006"), default="head")
    args = parser.parse_args()
    if args.action != "migrate" and (args.workspace_tenant_map or args.financial_namespace_map or args.target != "head"):
        parser.error("Migration options require migrate")
    # No SQL statement/parameter/connection logging or exception traceback output.
    configure_logging("api")
    for name in ("sqlalchemy", "psycopg", "alembic", "httpx", "httpx2", "httpcore", "httpcore2", "authlib"):
        logging.getLogger(name).setLevel(logging.CRITICAL)
    try:
        if args.action == "migrate":
            mapping = None
            if args.workspace_tenant_map:
                if args.workspace_tenant_map.is_symlink() or args.workspace_tenant_map.stat().st_size > 1048576:
                    raise ConfigurationError("Invalid reviewed mapping file.")
                mapping = json.loads(args.workspace_tenant_map.read_text(encoding="utf-8"))
                if not isinstance(mapping, list):
                    raise ConfigurationError("Invalid reviewed mapping file.")
            financial = None
            if args.financial_namespace_map:
                if args.financial_namespace_map.is_symlink() or args.financial_namespace_map.stat().st_size > 1048576:
                    raise ConfigurationError("Invalid reviewed mapping file.")
                financial = json.loads(args.financial_namespace_map.read_text(encoding="utf-8"))
                if not isinstance(financial, list):
                    raise ConfigurationError("Invalid reviewed mapping file.")
            migrate(load_migration_settings(), workspace_tenant_mapping=mapping,
                    financial_namespace_mapping=financial, target=args.target)
            print("Requested migration target applied to the verified synthetic database.")
        else:
            app = create_app()
            uvicorn.run(
                app, host="0.0.0.0", port=8000, workers=1, access_log=False,
                proxy_headers=False, server_header=False, limit_concurrency=64,
                log_config=None,
            )
    except ConfigurationError as error:
        print(str(error), file=sys.stderr)
        return 2
    except Exception:
        print("Backend operation failed; sensitive diagnostics suppressed.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
