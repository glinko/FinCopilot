"""Test-only bounded load inputs/measurements, never product provider policy."""

import asyncio
import hashlib
import json
import math
import os
import stat
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from fincopilot_api.initial_sync import BankPage
from fincopilot_api.providers.contracts import ProviderTransaction
from fincopilot_api.worker.store import TerminalFailure
from fincopilot_financial_domain.models import SourceFacts
from fincopilot_financial_domain.money import Money
from sqlalchemy import text

DAY = date(2026, 12, 1)
TARGETS = {"profile": 25000, "connections": 100, "webhooks": 1000, "aggregate": 1000000, "api": 50}
RELATIONS = ("transactions", "transaction_versions", "event_streams", "event_outbox")
MEASUREMENT_FILE = "/tmp/p125-observations.jsonl"
MEASUREMENT_LIMIT = 65536


def amount(index):
    if type(index) is not int or index < 0:
        raise ValueError("Invalid synthetic position")
    return -(100 + index % 997)


def reference_total(count, parity=None):
    """Independent closed-period arithmetic, not a sum of generated source rows."""
    if type(count) is not int or count < 0 or parity not in (None, 0, 1):
        raise ValueError("Invalid reference cardinality")
    length = count if parity is None else (count + 1 - parity) // 2
    step, start = (1, 0) if parity is None else (2, parity)
    cycles, tail = divmod(length, 997)
    residues = cycles * (996 * 997 // 2) + sum((start + step * i) % 997 for i in range(tail))
    return -(100 * length + residues)


def percentile(values, proportion):
    if not values or not 0 < proportion <= 1 or any(not math.isfinite(x) or x < 0 for x in values):
        raise ValueError("Unavailable measurement")
    return sorted(values)[math.ceil(len(values) * proportion) - 1]


@dataclass
class Measurement:
    name: str
    expected: int
    started: float = field(default_factory=time.perf_counter)
    durations: list = field(default_factory=list)
    failures: int = 0

    def add(self, duration, *, success=True):
        if not math.isfinite(duration) or duration < 0:
            raise ValueError("Invalid technical duration")
        self.durations.append(duration)
        self.failures += not success

    def record(self, **extra):
        elapsed = time.perf_counter() - self.started
        return {
            "profile": self.name,
            "target": self.expected,
            "operations": len(self.durations),
            "failures": self.failures,
            "error_rate": self.failures / len(self.durations) if self.durations else None,
            "elapsed_seconds": elapsed,
            "operations_per_second": len(self.durations) / elapsed if elapsed > 0 else None,
            "p50_seconds": percentile(self.durations, 0.5) if self.durations else None,
            "p95_seconds": percentile(self.durations, 0.95) if self.durations else None,
            "p99_seconds": percentile(self.durations, 0.99) if self.durations else None,
            **extra,
        }


def append_observation(path, value):
    """Append to the harness-created private file, never create/follow a target."""
    encoded = (
        json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n"
    ).encode()
    if type(value) is not dict or len(encoded) > MEASUREMENT_LIMIT:
        raise ValueError("Invalid bounded measurement")
    if Path(path).is_symlink():
        raise ValueError("Unsafe measurement file")
    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_APPEND | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0),
    )
    try:
        if os.name == "posix":
            import fcntl

            fcntl.flock(descriptor, fcntl.LOCK_EX)
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_size + len(encoded) > MEASUREMENT_LIMIT:
            raise ValueError("Unsafe measurement file")
        if os.name == "posix" and (
            info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o600
        ):
            raise ValueError("Unsafe measurement custody")
        if os.write(descriptor, encoded) != len(encoded):
            raise OSError("Incomplete measurement write")
    finally:
        os.close(descriptor)


def emit(value):
    # Human pytest output is diagnostic only; the parent validates structured
    # observations and exact JUnit identities after the subprocess exits.
    path = os.environ.get("FINCOPILOT_P125_MEASUREMENT_FILE")
    if path != MEASUREMENT_FILE:
        raise ValueError("Fixed harness measurement file required")
    append_observation(path, value)
    print("P125 " + json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False))


def readers(count, binding, *, page_size=50):
    if type(count) is not int or not 1 <= count <= TARGETS["profile"] or not 1 <= page_size <= 50:
        raise ValueError("Invalid bounded load input")

    @asynccontextmanager
    async def factory(claim):
        if claim.binding != binding or claim.adapter != "mock" or claim.environment != "synthetic":
            raise TerminalFailure("reader_scope_denied")
        key = hashlib.sha256(f"p125:{claim.tenant}:{binding}:{count}".encode()).hexdigest()

        class Reader:
            async def fetch(self, scope, cursor):
                if scope != claim:
                    raise TerminalFailure("reader_scope_denied")
                # Yield like an async source; no bank/network latency is invented.
                await asyncio.sleep(0)
                offset = 0
                if cursor is not None:
                    prefix, separator, position = cursor.rpartition(":")
                    if prefix != key or not separator or not position.isdecimal():
                        raise TerminalFailure("invalid_checkpoint")
                    offset = int(position)
                    if not 0 < offset < count or offset % page_size:
                        raise TerminalFailure("invalid_checkpoint")
                end = min(count, offset + page_size)
                rows = tuple(
                    ProviderTransaction(
                        scope.accounts[0].external_id, "p125-" + str(i), source_fact(i)
                    )
                    for i in range(offset, end)
                )
                return BankPage(rows, f"{key}:{end}" if end < count else None)

        yield Reader()

    return factory


def footprint(engine):
    with engine.connect() as db:
        guard = db.execute(
            text("SELECT environment,data_mode,project FROM infra.environment_guard")
        ).one()
        if tuple(guard) != ("development", "synthetic", "fincopilot-dev"):
            raise AssertionError("Owned synthetic capacity target required")
        size, lsn = db.execute(
            text("SELECT pg_database_size(current_database()),pg_current_wal_lsn()::text")
        ).one()
        relations = {}
        for name in RELATIONS:
            total, indexes = db.execute(
                text(
                    "SELECT pg_total_relation_size(CAST(:name AS regclass)),pg_indexes_size(CAST(:name AS regclass))"
                ),
                {"name": "app." + name},
            ).one()
            relations[name] = {
                "data_bytes": total - indexes,
                "index_bytes": indexes,
                "total_bytes": total,
            }
    return {"database_bytes": size, "lsn": lsn, "relations": relations}


def capacity_record(engine, before, after, elapsed, count=10000):
    with engine.connect() as db:
        wal = int(
            db.scalar(
                text("SELECT pg_wal_lsn_diff(CAST(:after AS pg_lsn),CAST(:before AS pg_lsn))"),
                {"after": after["lsn"], "before": before["lsn"]},
            )
        )
    data = sum(
        max(0, after["relations"][name]["total_bytes"] - before["relations"][name]["total_bytes"])
        for name in RELATIONS
    )
    if count != 10000 or data <= 0 or wal < 0:
        raise AssertionError("Invalid measured capacity baseline")
    scale = TARGETS["aggregate"] // count
    # A conservative planning envelope, not a mathematical filesystem bound:
    # double measured relation growth + all WAL unrecycled, plus existing DB.
    upper = before["database_bytes"] + 2 * data * scale + wal * scale
    return {
        "profile": "capacity",
        "records": count,
        "setup_seconds": elapsed,
        "fixture_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "baseline_database_bytes": before["database_bytes"],
        "database_bytes": after["database_bytes"],
        "relations_before": before["relations"],
        "relations_after": after["relations"],
        "wal_growth_bytes": wal,
        "aggregate_target": TARGETS["aggregate"],
        "projected_relation_growth_bytes": data * scale,
        "unrecycled_wal_projection_bytes": wal * scale,
        "conservative_planning_bytes": upper,
        "planning_is_guaranteed_bound": False,
    }


def seed_canonical(engine, tenant, workspace, usd_account, eur_account, count, *, batch=25):
    """Maintenance SETUP only; all constraints/triggers and source facts retained.

    This is explicitly not provider acquisition, writer throughput or E2E evidence.
    Each pair of statements is bounded and uses the existing app1500ms budget.
    """
    if type(count) is not int or not 1 <= count <= TARGETS["aggregate"] or not 1 <= batch <= 25:
        raise ValueError("Invalid fixture geometry")
    for offset in range(0, count, batch):
        with engine.begin() as db:
            db.execute(text("SET LOCAL statement_timeout='1500ms'"))
            values = {
                "tenant": tenant,
                "workspace": workspace,
                "usd": usd_account,
                "eur": eur_account,
                "start": offset,
                "end": min(count, offset + batch) - 1,
            }
            db.execute(
                text("""INSERT INTO app.transactions(id,tenant_id,account_id,provider,source_workspace_id,external_id,currency,currency_exponent)
              SELECT md5(CAST(:tenant AS text)||':p125:'||i::text)::uuid,:tenant,
              CASE WHEN i%2=0 THEN CAST(:usd AS uuid) ELSE CAST(:eur AS uuid) END,'mock',:workspace,
              'p125-load-'||i::text,CASE WHEN i%2=0 THEN 'USD' ELSE 'EUR' END,2
              FROM generate_series(CAST(:start AS integer),CAST(:end AS integer)) i"""),
                values,
            )
            db.execute(
                text("""INSERT INTO app.transaction_versions(transaction_id,tenant_id,source_workspace_id,revision,
              amount_minor,source_amount_minor,source_sign,currency,currency_exponent,transaction_date,status,merchant_name)
              SELECT md5(CAST(:tenant AS text)||':p125:'||i::text)::uuid,:tenant,:workspace,1,
              -(100+i%997),-(100+i%997),'debit_negative',CASE WHEN i%2=0 THEN 'USD' ELSE 'EUR' END,2,
              DATE '2026-12-01','posted','Synthetic load' FROM generate_series(CAST(:start AS integer),CAST(:end AS integer)) i"""),
                values,
            )


def source_fact(index):
    return SourceFacts(Money(amount(index), "USD", 2), "debit_negative", DAY)
