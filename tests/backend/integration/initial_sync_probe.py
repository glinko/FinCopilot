"""Synthetic-only real worker process; optional crash after page commit/before ACK."""

import os
from contextlib import asynccontextmanager
from decimal import Decimal
from pathlib import Path

from fincopilot_api.initial_sync import BankPage, CursorVault
from fincopilot_api.worker import initial_sync as transport
from fincopilot_api.worker.webhooks import load_worker_config


@asynccontextmanager
async def reader(claim):
    class Reader:
        async def fetch(self, scope, cursor):
            item = {
                "id": "synthetic_broker_first" if cursor is None else "synthetic_broker_second",
                "account": {"id": scope.accounts[0].external_id},
                "amount": Decimal("-1.00"),
                "currencyCode": "USD",
                "date": "2026-12-01",
                "entryType": "DEBIT",
                "status": "POSTED",
                "provider": "MOCK",
            }
            return BankPage((item,), "synthetic_broker_next" if cursor is None else None)

    yield Reader()


original = transport.execute_page


async def crash_after_commit(*args, **kwargs):
    value = await original(*args, **kwargs)
    if value == "more" and os.environ.get("P111_TEST_CRASH") == "1":
        marker = Path(os.environ["P111_TEST_MARKER"])
        if not marker.exists():
            descriptor = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(descriptor)
            os._exit(17)
    return value


if __name__ == "__main__":
    kind = os.environ.get("P111_TEST_KIND", "historical")
    if kind not in transport.QUEUES:
        raise ValueError("Invalid synthetic test queue")
    transport.execute_page = crash_after_commit
    app = transport.create_sync_worker(
        load_worker_config(), CursorVault(bytes(range(32))), reader, kind=kind
    )
    app.start(
        [
            "--quiet",
            "worker",
            "--loglevel=WARNING",
            "--queues=" + transport.QUEUES[kind],
            "--concurrency=1",
            "--without-gossip",
            "--without-mingle",
            "--without-heartbeat",
        ]
    )
