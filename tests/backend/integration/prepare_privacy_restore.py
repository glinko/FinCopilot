"""Run only in the mandatory owned privacy dump/restore profile."""

from privacy_restore_flow import main


async def test_checkpoint(migration_engine):
    await main("prepare")
