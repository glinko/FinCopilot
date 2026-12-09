"""Presentation sentinel in the existing nonce-owned full privacy restore only."""

import asyncio
import json
import os
import sys
from pathlib import Path
from uuid import UUID

from fincopilot_api.database import create_database
from fincopilot_api.identity import Principal
from fincopilot_api.presentation import PresentationChange, preference
from fincopilot_api.settings import load_migration_settings, load_settings
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import async_sessionmaker

USER = UUID("22600000-0000-4000-8000-000000000001")
RECEIPT = Path("/tmp/p226-restore.json")


async def main(stage: str) -> None:
    settings = load_settings()
    engine = create_database(settings)
    owner = create_engine(
        load_migration_settings().migration_database_url.get_secret_value(),
        hide_parameters=True,
    )
    try:
        with owner.begin() as db:
            assert tuple(
                db.execute(
                    text(
                        "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                    )
                ).one()
            ) == ("development", "synthetic", "fincopilot-dev", settings.instance_id)
            assert db.scalar(text("SELECT current_user")) == "fincopilot_migrator"
            if stage == "prepare":
                db.execute(
                    text(
                        "INSERT INTO app.users(id,oidc_issuer,oidc_subject,created_at) VALUES(:id,:issuer,'p226-restore-only','2000-01-01T00:00:00Z')"
                    ),
                    {"id": USER, "issuer": settings.oidc_issuer},
                )
                db.execute(text("SELECT app.presentation_set_availability(true)"))
            cutover = db.scalar(
                text("SELECT first_available_at::text FROM app.presentation_rollout")
            )
        factory = async_sessionmaker(engine, expire_on_commit=False)
        principal = Principal(id=USER, email=None)
        if stage == "prepare":
            state = await preference(
                factory,
                principal,
                PresentationChange(choice="MODERN", expected_revision=0),
            )
            descriptor = os.open(RECEIPT, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, "w") as output:
                json.dump(
                    {"cutover": cutover, "state": state.model_dump(mode="json")}, output
                )
        elif stage == "verify":
            expected = json.loads(RECEIPT.read_text())
            actual = await preference(factory, principal)
            assert expected == {
                "cutover": cutover,
                "state": actual.model_dump(mode="json"),
            }
            assert (
                actual.choice == "MODERN"
                and actual.revision == 1
                and actual.default_mode == "CLASSIC"
            )
        else:
            raise ValueError("Unsupported presentation restore stage")
        print("PASS presentation full-database restore " + stage)
    finally:
        await engine.dispose()
        owner.dispose()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
