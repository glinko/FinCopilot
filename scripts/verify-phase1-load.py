#!/usr/bin/env python3
"""Explicit isolated P1-25 load profiles; no live configuration or automatic 1M run.

See docs/operations/PHASE1_LOAD_VERIFICATION.md. Process budgets do not change
SQL, lock, pool, task or retry deadlines. All receipts are private technical data.
"""

import argparse
import ast
import hashlib
import importlib.util
import inspect
import json
import math
import os
import re
import secrets
import signal
import socket
import stat
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MIB = 1024 * 1024
BUDGET_SPEC = importlib.util.spec_from_file_location(
    "p125_capacity_budget", ROOT / "tests/backend/integration/p125_capacity_budget.py"
)
CAPACITY_BUDGET = importlib.util.module_from_spec(BUDGET_SPEC)
BUDGET_SPEC.loader.exec_module(CAPACITY_BUDGET)
RELATIONS = {"transactions", "transaction_versions", "event_streams", "event_outbox"}
CASE_NAMES = {
    "capacity": "test_capacity_ten_thousand_before_million",
    "profile": "test_profile_twenty_five_thousand_actual_writer_replay",
    "connections": "test_hundred_logical_connections_use_bounded_actual_sync",
    "webhooks": "test_thousand_signed_webhook_events_real_broker_handoff",
    "api": "test_fifty_authenticated_api_clients_preserve_local_reads",
    "aggregate": "test_million_aggregate_exact_scoped_currency_results",
}
BUDGETS = {
    "capacity": 900,
    "profile": 1800,
    "connections": 900,
    "webhooks": 900,
    "api": 900,
    "aggregate": 10800,
}
CAPACITY_FIELDS = {
    "profile",
    "records",
    "setup_seconds",
    "fixture_sha256",
    "baseline_database_bytes",
    "database_bytes",
    "relations_before",
    "relations_after",
    "wal_growth_bytes",
    "aggregate_target",
    "projected_relation_growth_bytes",
    "unrecycled_wal_projection_bytes",
    "conservative_planning_bytes",
    "planning_is_guaranteed_bound",
    "protected_plan",
}
MEASUREMENT_FILE = "/tmp/p125-observations.jsonl"


def read_observations(path):
    """Read only the bounded private descriptor created for this pytest run."""
    if path.is_symlink():
        raise ValueError("Unsafe measurement file")
    descriptor = os.open(
        path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    )
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= 65536:
            raise ValueError("Invalid bounded measurements")
        if os.name == "posix" and (
            info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o600
        ):
            raise ValueError("Unsafe measurement custody")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            raw = stream.read(65537)
        if len(raw) != info.st_size or not raw.endswith(b"\n"):
            raise ValueError("Incomplete bounded measurements")
        rows = [json.loads(line) for line in raw.decode("utf-8", errors="strict").splitlines()]
        if not 1 <= len(rows) <= 2 or any(type(row) is not dict for row in rows):
            raise ValueError("Invalid measurement records")
        return rows
    finally:
        os.close(descriptor)


def measurement_program(command):
    """Fixed private channel; pytest's captured human output is never evidence."""
    return (
        "import json,os,stat,subprocess;from pathlib import Path\n"
        + inspect.getsource(read_observations)
        + "\npath="
        + repr(MEASUREMENT_FILE)
        + "\n"
        + "fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)\n"
        + "result=subprocess.run("
        + repr(command)
        + ",capture_output=True,text=True,env={**os.environ,'FINCOPILOT_P125_MEASUREMENT_FILE':path})\n"
        + "observations=read_observations(Path(path))\n"
        + "fd=os.open('/tmp/p125-result.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)\n"
        + "with os.fdopen(fd,'w') as stream: json.dump({'exit_code':result.returncode,'observations':observations},stream,allow_nan=False)\n"
        + "print('Captured bounded load result; pytest diagnostics remain private')\n"
    )


PLAN_NODES = frozenset(
    {
        "Limit",
        "Sort",
        "Incremental Sort",
        "Nested Loop",
        "Hash Join",
        "Merge Join",
        "Seq Scan",
        "Index Scan",
        "Index Only Scan",
        "Bitmap Heap Scan",
        "Bitmap Index Scan",
        "BitmapAnd",
        "BitmapOr",
        "Hash",
        "Materialize",
        "Memoize",
        "Result",
        "Subquery Scan",
        "CTE Scan",
        "Function Scan",
        "Values Scan",
        "Aggregate",
        "Unique",
        "Append",
        "Merge Append",
        "Gather",
        "Gather Merge",
        "WindowAgg",
        "ProjectSet",
        "SetOp",
        "Recursive Union",
        "WorkTable Scan",
        "LockRows",
        "Tid Scan",
        "Tid Range Scan",
    }
)


def validate_plan(value):
    if type(value) is not dict or set(value) != {
        "scope",
        "node_types",
        "estimated_rows",
        "estimated_cost",
    }:
        raise ValueError("Only closed protected plan summaries are permitted")
    if value["scope"] != "authorized_owner_rls":
        raise ValueError("Unexpected plan authority label")
    nodes = value["node_types"]
    if (
        type(nodes) is not list
        or not 1 <= len(nodes) <= len(PLAN_NODES)
        or any(type(node) is not str or node not in PLAN_NODES for node in nodes)
        or nodes != sorted(set(nodes))
    ):
        raise ValueError("Unexpected plan node labels")
    integer(value["estimated_rows"])
    if value["estimated_rows"] > 2**63 - 1:
        raise ValueError("Unbounded estimated cardinality")
    cost = value["estimated_cost"]
    if type(cost) not in {int, float} or not math.isfinite(cost) or cost < 0:
        raise ValueError("Invalid estimated plan cost")
    return value


def module(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), ROOT / "scripts" / (name + ".py")
    )
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def integer(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError("Invalid technical counter")
    return value


def private_read(path):
    info = path.lstat()
    if path.is_symlink() or not stat.S_ISREG(info.st_mode) or info.st_size > 65536:
        raise ValueError("Unsafe receipt")
    if os.name == "posix" and (info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o600):
        raise ValueError("Unsafe receipt custody")
    return json.loads(path.read_bytes())


def validate_target(path):
    if path.exists() or path.is_symlink():
        raise FileExistsError("Refuse to overwrite a previous run")
    if not path.is_absolute() or path.resolve() != path or path.parent.is_symlink():
        raise ValueError("Direct receipt path required")
    if not path.parent.is_dir():
        raise ValueError("Existing private receipt directory required")
    info = path.parent.stat()
    if os.name == "posix" and (info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) & 0o077):
        raise ValueError("Private receipt directory required")


def write_new(path, value):
    validate_target(path)
    encoded = json.dumps(value, sort_keys=True, allow_nan=False).encode()
    if len(encoded) > 65536:
        raise ValueError("Receipt exceeds bound")
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(encoded)
        stream.flush()
        os.fsync(stream.fileno())


def validate_capacity(value, fixture_sha256):
    if set(value) != CAPACITY_FIELDS or value["profile"] != "capacity":
        raise ValueError("Unexpected capacity receipt")
    if (
        value["fixture_sha256"] != fixture_sha256
        or value["planning_is_guaranteed_bound"] is not False
    ):
        raise ValueError("Capacity fixture mismatch")
    if value["records"] != 10000 or value["aggregate_target"] != 1000000:
        raise ValueError("Capacity geometry mismatch")
    for field in CAPACITY_FIELDS - {
        "profile",
        "fixture_sha256",
        "relations_before",
        "relations_after",
        "planning_is_guaranteed_bound",
        "setup_seconds",
        "protected_plan",
    }:
        integer(value[field])
    if (
        type(value["setup_seconds"]) not in {float, int}
        or not math.isfinite(value["setup_seconds"])
        or value["setup_seconds"] < 0
    ):
        raise ValueError("Invalid capacity timing")
    for field in ("relations_before", "relations_after"):
        if set(value[field]) != RELATIONS:
            raise ValueError("Unexpected measured relations")
        for relation in value[field].values():
            if set(relation) != {"data_bytes", "total_bytes", "index_bytes"}:
                raise ValueError("Unexpected footprint fields")
            integer(relation["data_bytes"])
            integer(relation["total_bytes"])
            integer(relation["index_bytes"])
    if not value["conservative_planning_bytes"] > value["database_bytes"] > 0:
        raise ValueError("Invalid measured planning estimate")
    validate_plan(value["protected_plan"])
    return value


def postgres_cpu_budget(profile, cpus, logical_cpus=None, load_average=None):
    """An explicit aggregate-only quota within the existing host, not new capacity."""
    if type(cpus) is not float or cpus not in (0.5, 1.0):
        raise ValueError("PostgreSQL CPU quota must be 0.5 or 1.0")
    if cpus == 0.5:
        return {}  # Preserve the existing Compose quota for every default run.
    if profile != "aggregate":
        raise ValueError("One PostgreSQL CPU requires aggregate profile")
    if type(logical_cpus) is not int or logical_cpus < 4:
        raise ValueError("One PostgreSQL CPU requires four existing logical CPUs")
    if (
        type(load_average) not in (int, float)
        or not math.isfinite(load_average)
        or load_average < 0
        or load_average >= logical_cpus - 1
    ):
        raise ValueError("One PostgreSQL CPU exceeds current host load headroom")
    return {"cpus": cpus}


def verify_postgres_cpu(cpus, actual_nano_cpus):
    expected = {0.5: 500_000_000, 1.0: 1_000_000_000}
    if (
        type(cpus) is not float
        or cpus not in expected
        or type(actual_nano_cpus) is not int
        or actual_nano_cpus != expected[cpus]
    ):
        raise ValueError("Actual owned PostgreSQL CPU quota differs from selection")
    return actual_nano_cpus


def capacity_budget(arguments, available, fixture_sha256, source_digest):
    """Never provision aggregate resources before measured evidence and a budget."""
    model = arguments.budget_model
    if model not in CAPACITY_BUDGET.MODELS:
        raise ValueError("Unknown test capacity model")
    CAPACITY_BUDGET.owned_postgres_command(arguments.profile, model)
    if arguments.profile != "aggregate":
        if arguments.capacity_receipt:
            raise ValueError("Capacity receipt requires aggregate profile")
        if arguments.profile == "profile":
            if bool(arguments.postgres_memory_mib) != bool(arguments.tmpfs_mib):
                raise ValueError("Explicit profile memory and tmpfs must be supplied together")
            memory = integer(
                arguments.postgres_memory_mib
                if arguments.postgres_memory_mib is not None
                else 1280,
                768,
            )
            tmpfs = integer(arguments.tmpfs_mib if arguments.tmpfs_mib is not None else 1024, 512)
            if memory < tmpfs + 256 or available < (memory + 768) * MIB:
                raise ValueError("Profile budget exceeds current available memory or headroom")
            return memory, tmpfs, None
        if arguments.postgres_memory_mib is not None or arguments.tmpfs_mib is not None:
            raise ValueError("Explicit budget requires aggregate or large profile")
        if available < 1536 * MIB:
            raise ValueError("Load profile requires 1.5GiB available memory")
        return 768, 512, None
    if (
        not arguments.capacity_receipt
        or not arguments.postgres_memory_mib
        or not arguments.tmpfs_mib
    ):
        raise ValueError(
            "Aggregate requires prior measured receipt and explicit memory/tmpfs budget"
        )
    receipt = private_read(arguments.capacity_receipt)
    if (
        receipt.get("schema_version") != 1
        or receipt.get("profile") != "capacity"
        or receipt.get("status") != "passed"
        or receipt.get("cleanup_verified") is not True
        or receipt.get("database_loss_verified") is not True
        or receipt.get("cases") != 1
        or receipt.get("skipped") != 0
        or not re.fullmatch("[a-f0-9]{40}", receipt.get("source_commit", ""))
        or not re.fullmatch("[a-f0-9]{64}", receipt.get("source_digest", ""))
    ):
        raise ValueError("Verified completed capacity run required")
    if receipt["source_digest"] != source_digest:
        raise ValueError("Capacity run belongs to different validation source")
    measured = validate_capacity(receipt["capacity"], fixture_sha256)
    minimum = CAPACITY_BUDGET.minimum_volume_bytes(measured, model)
    memory = integer(arguments.postgres_memory_mib, 768)
    tmpfs = integer(arguments.tmpfs_mib, 512)
    if tmpfs * MIB < minimum or memory < tmpfs + 256:
        raise ValueError("Explicit budget is below selected measured planning envelope")
    if (memory + 1024) * MIB > available:
        raise ValueError("Explicit aggregate budget exceeds currently available memory")
    return memory, tmpfs, measured


def api_session_count(profile, selected):
    if profile != "api":
        if selected is not None:
            raise ValueError("Session-count control requires API profile")
        return None
    if selected is None:
        return 1
    if type(selected) is not int or selected not in (1, 50):
        raise ValueError("API session count must be one or fifty")
    return selected


def validate_api_diagnostics(row, operations, failures):
    statuses = row.get("http_status_counts")
    status_keys = {"200", "400", "401", "403", "404", "409", "422", "429", "500", "503", "other"}
    stages = row.get("api_stage_counts")
    stage_keys = {
        "admission_attempts",
        "admission_ok",
        "admission_denied",
        "journal_acquire_unavailable",
        "history_page_entered",
        "history_page_completed",
    }
    if (
        operations != 50
        or type(statuses) is not dict
        or set(statuses) != status_keys
        or type(stages) is not dict
        or set(stages) != stage_keys
    ):
        raise ValueError("Unexpected API diagnostic schema or workload count")
    if (
        type(row.get("selected_session_count")) is not int
        or row["selected_session_count"] not in (1, 50)
        or type(row.get("distinct_session_count")) is not int
        or row["distinct_session_count"] != row["selected_session_count"]
        or type(row.get("session_setup_seconds")) not in (int, float)
        or not math.isfinite(row["session_setup_seconds"])
        or row["session_setup_seconds"] < 0
    ):
        raise ValueError("Invalid selected or actual API session geometry")
    if (
        type(row.get("post_burst_http_status")) is not int
        or not 100 <= row["post_burst_http_status"] <= 599
        or type(row.get("post_burst_seconds")) not in (int, float)
        or not math.isfinite(row["post_burst_seconds"])
        or row["post_burst_seconds"] < 0
    ):
        raise ValueError("Invalid independent post-burst diagnostic")
    for counters in (statuses, stages):
        if any(
            type(value) is not int or not 0 <= value <= operations for value in counters.values()
        ):
            raise ValueError("Invalid API diagnostic counter")
    if (
        sum(statuses.values()) != operations
        or statuses["200"] != operations - failures
        or stages["admission_attempts"] != operations
        or stages["admission_ok"] + stages["admission_denied"] != operations
        or stages["admission_denied"] > failures
        or stages["history_page_entered"] > stages["admission_ok"]
        or stages["history_page_completed"] > stages["history_page_entered"]
        or statuses["200"] > stages["history_page_completed"]
    ):
        raise ValueError("API diagnostic counters disagree with observed outcomes")


def validate_observations(profile, rows, fixture_sha256):
    if type(rows) is not list or len(rows) != (2 if profile == "profile" else 1):
        raise ValueError("Incomplete load measurements")
    if profile == "capacity":
        return [validate_capacity(rows[0], fixture_sha256)]
    numeric = {
        "target",
        "operations",
        "failures",
        "elapsed_seconds",
        "operations_per_second",
        "p50_seconds",
        "p95_seconds",
        "p99_seconds",
        "setup_seconds",
        "replay",
        "bank_page_size",
        "offered_logical_connections",
        "peak_executions",
        "currency_groups",
        "dataset_rows",
        "offered_clients",
        "api_target_p95_seconds",
        "events",
        "requests",
        "events_per_request",
        "ack_target_p95_seconds",
        "notification_completion_p95_seconds",
        "error_rate",
        "provider_acquisition_attempts",
        "minimum_volume_bytes",
    }
    flags = {
        "preserved_identities",
        "physical_db_limit_unchanged",
        "setup_is_ingestion_evidence",
        "zero_provider_calls",
        "processing_start_exactly_measured",
        "budget_config_verified",
    }
    closed = {
        "profile": {profile},
        "budget_model": CAPACITY_BUDGET.MODELS,
        "history_coverage": {"unknown"},
        "aggregate_operation": {"bounded_current_authorized_reference_fold"},
        "transport": {"asgi_in_process_real_pg_bff", "signed_asgi_then_actual_rabbitmq_cli"},
    }
    for row in rows:
        if type(row) is not dict or set(row) - numeric - flags - set(closed) - {
            "footprint",
            "protected_plan",
            "actual_postgres_settings",
            "http_status_counts",
            "api_stage_counts",
            "post_burst_http_status",
            "post_burst_seconds",
            "selected_session_count",
            "distinct_session_count",
            "session_setup_seconds",
        }:
            raise ValueError("Unexpected load observation fields")
        if row.get("profile") != profile or integer(row.get("operations"), 1) < 1:
            raise ValueError("Unsuccessful load observations")
        if profile == "aggregate":
            if not {"budget_model", "minimum_volume_bytes", "actual_postgres_settings"} <= set(row):
                raise ValueError("Aggregate budget/config measurements missing")
            model = row["budget_model"]
            if model not in CAPACITY_BUDGET.MODELS:
                raise ValueError("Unknown test capacity model")
            expected = CAPACITY_BUDGET.expected_postgres_settings(model)
            actual = row["actual_postgres_settings"]
            if (
                type(actual) is not dict
                or set(actual) != set(expected)
                or any(
                    type(actual[key]) is not type(value) or actual[key] != value
                    for key, value in expected.items()
                )
            ):
                raise ValueError("Actual owned PostgreSQL settings differ from selected model")
            integer(row["minimum_volume_bytes"], 1)
        elif any(
            key in row
            for key in (
                "budget_model",
                "minimum_volume_bytes",
                "actual_postgres_settings",
                "budget_config_verified",
            )
        ):
            raise ValueError("Aggregate configuration fields in a different profile")
        operations = integer(row["operations"], 1)
        failures = integer(row.get("failures"))
        if failures > operations:
            raise ValueError("Invalid failed operation count")
        if profile == "api":
            validate_api_diagnostics(row, operations, failures)
        elif any(
            key in row
            for key in (
                "http_status_counts",
                "api_stage_counts",
                "post_burst_http_status",
                "post_burst_seconds",
                "selected_session_count",
                "distinct_session_count",
                "session_setup_seconds",
            )
        ):
            raise ValueError("API diagnostics in a different profile")
        if "error_rate" in row and (
            type(row["error_rate"]) not in {int, float}
            or not math.isfinite(row["error_rate"])
            or row["error_rate"] != failures / operations
        ):
            raise ValueError("Error rate disagrees with observed attempts")
        if "provider_acquisition_attempts" in row:
            integer(row["provider_acquisition_attempts"])
        for key, value in row.items():
            if key in numeric:
                if type(value) not in {int, float} or not math.isfinite(value) or value < 0:
                    raise ValueError("Invalid load measurement")
            elif key in flags:
                if type(value) is not bool:
                    raise ValueError("Invalid load flag")
            elif key in closed:
                if value not in closed[key]:
                    raise ValueError("Unexpected observation label")
            elif key == "actual_postgres_settings":
                # Exact keys/types/values were checked against the selected closed model.
                if type(value) is not dict:
                    raise ValueError("Invalid actual PostgreSQL setting summary")
            elif key in {
                "http_status_counts",
                "api_stage_counts",
                "post_burst_http_status",
                "post_burst_seconds",
                "selected_session_count",
                "distinct_session_count",
                "session_setup_seconds",
            }:
                # Exact private technical keys/types/counts were checked above.
                pass
            elif key == "protected_plan":
                validate_plan(value)
            elif key == "footprint":
                if set(value) != RELATIONS:
                    raise ValueError("Unexpected measured relations")
                for relation in value.values():
                    if set(relation) != {"data_bytes", "index_bytes", "total_bytes"}:
                        raise ValueError("Unexpected relation footprint")
                    for count in relation.values():
                        integer(count)
    return rows


def source_binding():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

    revision = git("rev-parse", "HEAD")
    if not re.fullmatch("[a-f0-9]{40}", revision) or git("status", "--porcelain"):
        raise ValueError("Clean committed validation source required")
    hashes = {}
    for folder in (
        "apps/api/src",
        "packages/financial-domain/src",
        "tests/backend",
        "tests/evaluation",
    ):
        for path in (ROOT / folder).rglob("*"):
            if path.is_file() and path.suffix in {".py", ".json"}:
                if path.is_symlink():
                    raise ValueError("Direct source files required")
                hashes[str(path.relative_to(ROOT)).replace("\\", "/")] = hashlib.sha256(
                    path.read_bytes()
                ).hexdigest()
    for name in (
        "apps/api/Dockerfile",
        "pyproject.toml",
        "uv.lock",
        "scripts/ci-pytest-evidence.py",
        "scripts/verify-phase1-load.py",
        "infrastructure/compose/backend-test.yaml",
        "infrastructure/compose/workers-test.yaml",
    ):
        hashes[name] = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
    digest = hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
    return revision, digest, hashes


def installed_audit(hashes):
    test_files = {name: digest for name, digest in hashes.items() if name.startswith("tests/")}
    packages = {}
    for prefix, package in (
        ("apps/api/src/fincopilot_api/", "fincopilot_api"),
        (
            "packages/financial-domain/src/fincopilot_financial_domain/",
            "fincopilot_financial_domain",
        ),
    ):
        packages[package] = {
            name.removeprefix(prefix): digest
            for name, digest in hashes.items()
            if name.startswith(prefix)
        }
    return (
        "import importlib.util,hashlib,json;from pathlib import Path;"
        + "files=json.loads("
        + repr(json.dumps(test_files))
        + ");"
        + "assert all(hashlib.sha256(Path('/app',n).read_bytes()).hexdigest()==d for n,d in files.items());"
        + "packages=json.loads("
        + repr(json.dumps(packages))
        + ");"
        + "exec("
        + repr(
            "for package,files in packages.items():\n root=Path(next(iter(importlib.util.find_spec(package).submodule_search_locations)))\n assert all(hashlib.sha256((root/n).read_bytes()).hexdigest()==d for n,d in files.items())"
        )
        + ");"
        + "print('PASS exact installed API/domain/test sources')"
    )


def literal_validation_reasons(source):
    """Only literal ValueError messages in this trusted source may be retained."""
    reasons = set()
    for node in ast.walk(ast.parse(source)):
        if (
            isinstance(node, ast.Raise)
            and isinstance(node.exc, ast.Call)
            and isinstance(node.exc.func, ast.Name)
            and node.exc.func.id == "ValueError"
            and len(node.exc.args) == 1
            and isinstance(node.exc.args[0], ast.Constant)
            and type(node.exc.args[0].value) is str
        ):
            reasons.add(node.exc.args[0].value)
    return frozenset(reasons)


def closed_exception(error, reasons):
    types = {
        "ValueError",
        "TypeError",
        "KeyError",
        "AssertionError",
        "JSONDecodeError",
        "OSError",
        "FileNotFoundError",
        "PermissionError",
        "RuntimeError",
        "StackError",
        "InterruptedError",
        "OverflowError",
        "TimeoutExpired",
        "CalledProcessError",
    }
    kind = type(error).__name__
    reason = "unclassified"
    if (
        type(error) is ValueError
        and len(error.args) == 1
        and type(error.args[0]) is str
        and error.args[0] in reasons
    ):
        reason = error.args[0]
    frames = []
    trace = error.__traceback__
    while trace is not None and len(frames) < 6:
        name = trace.tb_frame.f_code.co_name
        frames.append(
            {
                "function": name
                if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", name)
                else "module",
                "line": trace.tb_lineno,
            }
        )
        trace = trace.tb_next
    return {
        "exception_type": kind if kind in types else "other",
        "validator_reason": reason,
        "frames": frames,
    }


def evidence_program(source, profile):
    """Run the identical strict validator, returning only closed diagnostics."""
    prefix = (
        "import json,re;from pathlib import Path;namespace={'__name__':'source_bound_validator'};"
        + "exec(compile("
        + repr(source)
        + ",'<source-bound-evidence>','exec'),namespace);"
        + "reasons=frozenset("
        + repr(tuple(sorted(literal_validation_reasons(source))))
        + ");\n"
    )
    return (
        prefix
        + """try:
 total,skipped=namespace['validate'](Path('/tmp/p125-junit.xml'),PROFILE)
 result={'valid':True,'cases':total,'skipped':skipped}
except Exception as error:
 reason='unclassified'
 if type(error) is ValueError and len(error.args)==1 and type(error.args[0]) is str and error.args[0] in reasons: reason=error.args[0]
 name=type(error).__name__
 result={'valid':False,'exception_type':name if name in {'ValueError','OSError','FileNotFoundError','PermissionError'} else 'other','validator_reason':reason}
print(json.dumps(result))
""".replace("PROFILE", repr("phase1-load-" + profile))
    )


def execute(arguments):
    stack = module("dev-stack")
    revision, digest, hashes = source_binding()
    fields = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
    available = int(fields["MemAvailable"].split()[0]) * 1024
    selected_sessions = api_session_count(arguments.profile, arguments.api_session_count)
    cpu_override = postgres_cpu_budget(
        arguments.profile,
        arguments.postgres_cpus,
        os.cpu_count() if arguments.postgres_cpus == 1.0 else None,
        os.getloadavg()[0] if arguments.postgres_cpus == 1.0 else None,
    )
    fixture_hash = hashes["tests/backend/integration/p125_load_support.py"]
    memory, tmpfs, capacity = capacity_budget(arguments, available, fixture_hash, digest)
    if arguments.profile == "webhooks" and available < 1792 * MIB:
        raise ValueError("Broker load requires 1.75GiB available memory")
    budget = arguments.process_seconds or BUDGETS[arguments.profile]
    if not 60 <= budget <= 14400:
        raise ValueError("Process budget must be between60 and14400 seconds")
    nonce = secrets.token_hex(16)
    project = "fincopilot-p125-" + nonce[:12]
    values = {
        "APP_ENV": "development",
        "DATA_MODE": "synthetic",
        "FINCOPILOT_HOSTNAME": socket.gethostname(),
        "FINCOPILOT_INSTANCE_ID": nonce,
        **{key: secrets.token_hex(32) for key in stack.PASSWORDS},
    }
    stack.validate_values(values)
    values["FINCOPILOT_WORKER_PASSWORD"] = secrets.token_hex(32)
    stack.PASSWORDS = (*stack.PASSWORDS, "FINCOPILOT_WORKER_PASSWORD")
    receipt = {
        "schema_version": 1,
        "profile": arguments.profile,
        "source_commit": revision,
        "source_digest": digest,
        "status": "failed",
        "cases": 0,
        "skipped": 0,
        "cleanup_verified": False,
        "database_loss_verified": False,
        "postgres_memory_mib": memory,
        "postgres_cpus": arguments.postgres_cpus,
        "tmpfs_mib": tmpfs,
        "process_seconds": budget,
        "runner_lifetime_seconds": budget + 180,
    }
    stage = "image"
    if selected_sessions is not None:
        receipt["selected_session_count"] = selected_sessions
    if arguments.profile == "aggregate":
        receipt.update(
            budget_model=arguments.budget_model,
            minimum_volume_bytes=CAPACITY_BUDGET.minimum_volume_bytes(
                capacity, arguments.budget_model
            ),
            expected_postgres_settings=CAPACITY_BUDGET.expected_postgres_settings(
                arguments.budget_model
            ),
            planning_is_guaranteed_bound=False,
        )
    image = arguments.image
    if image is not None and not re.fullmatch("sha256:[a-f0-9]{64}", image):
        raise ValueError("Existing image must be an immutable sha256 identity")
    if image is None:
        image = project + ":test"
        stack.docker(
            "build",
            "-f",
            "apps/api/Dockerfile",
            "--target",
            "test",
            "-t",
            image,
            ".",
            values=values,
            timeout=1200,
        )
    receipt["image"] = json.loads(stack.docker("image", "inspect", image, values=values))[0]["Id"]
    base = ROOT / "infrastructure/compose"
    records = ROOT.parent / "deployment-records"
    with tempfile.TemporaryDirectory(prefix="p125-load-", dir=records) as private:
        env = Path(private) / ".env"
        with os.fdopen(os.open(env, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
            stream.write("".join(k + "=" + v + "\n" for k, v in values.items()))
            stream.write(
                f"FINCOPILOT_TEST_POSTGRES_MEMORY={memory}m\nFINCOPILOT_TEST_POSTGRES_TMPFS={tmpfs}m\n"
            )
        runner_env = {
            "FINCOPILOT_P125_PROFILE": arguments.profile,
            "FINCOPILOT_TEST_SCHEMA": "current",
            "FINCOPILOT_SCENARIO_WORKER_DATABASE_URL": "postgresql+psycopg://fincopilot_worker:"
            + values["FINCOPILOT_WORKER_PASSWORD"]
            + "@postgres:5432/fincopilot_demo",
        }
        if selected_sessions is not None:
            runner_env["FINCOPILOT_P125_API_SESSION_COUNT"] = str(selected_sessions)
        if capacity is not None:
            runner_env["FINCOPILOT_P125_BUDGET_MODEL"] = arguments.budget_model
            runner_env.update(
                FINCOPILOT_P125_CAPACITY_RECEIPT="/tmp/p125-capacity-input.json",
                FINCOPILOT_P125_VOLUME_LIMIT_BYTES=str(tmpfs * MIB),
            )
        postgres_command = CAPACITY_BUDGET.owned_postgres_command(
            arguments.profile, arguments.budget_model
        )
        postgres_settings = dict(cpu_override)
        if postgres_command is not None:
            postgres_settings["command"] = postgres_command
        postgres_override = {"postgres": postgres_settings} if postgres_settings else {}
        override = Path(private) / "load.json"
        with os.fdopen(
            os.open(override, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
        ) as stream:
            json.dump(
                {
                    "services": {
                        **postgres_override,
                        "runner": {
                            "image": receipt["image"],
                            "environment": runner_env,
                            "command": ["python", "-c", f"import time;time.sleep({budget + 180})"],
                        },
                    }
                },
                stream,
            )

        def compose(*args, stdin=None, timeout=120):
            config = ["-f", str(base / "backend-test.yaml")]
            if arguments.profile == "webhooks":
                config += ["-f", str(base / "workers-test.yaml")]
            return stack.docker(
                "compose",
                "--project-name",
                project,
                "--project-directory",
                str(base),
                "--env-file",
                str(env),
                *config,
                "-f",
                str(override),
                *args,
                values=values,
                stdin=stdin,
                timeout=timeout,
            )

        def owned():
            ids = stack.docker(
                "ps",
                "-aq",
                "--filter",
                "label=com.docker.compose.project=" + project,
                values=values,
            ).split()
            for item in json.loads(stack.docker("inspect", *ids, values=values)) if ids else []:
                if item["Config"]["Labels"].get("cv.fincopilot.test-run") != nonce:
                    raise ValueError("Load container ownership mismatch")
            names = stack.docker(
                "network", "ls", "--format", "{{.Name}}", values=values
            ).splitlines()
            network_name = project + "_private"
            if network_name in names:
                network = json.loads(
                    stack.docker("network", "inspect", network_name, values=values)
                )[0]
                if (
                    network["Labels"].get("cv.fincopilot.test-run") != nonce
                    or not network["Internal"]
                ):
                    raise ValueError("Load network ownership mismatch")
            return ids, network_name in names

        if any(owned()):
            raise ValueError("Load resource name already exists")
        completed = False
        try:
            stage = "startup"
            services = ["postgres", "redis"] + (
                ["rabbitmq"] if arguments.profile == "webhooks" else []
            )
            compose("up", "-d", "--wait", "--wait-timeout", "150", *services, timeout=180)
            owned()
            postgres_ids = compose("ps", "-q", "postgres").split()
            if len(postgres_ids) != 1:
                raise ValueError("One owned PostgreSQL container required for CPU evidence")
            receipt["postgres_nano_cpus"] = verify_postgres_cpu(
                arguments.postgres_cpus,
                json.loads(
                    stack.docker(
                        "inspect",
                        "--format",
                        "{{json .HostConfig.NanoCpus}}",
                        postgres_ids[0],
                        values=values,
                    )
                ),
            )
            sql = (
                "CREATE ROLE fincopilot_worker LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT CONNECTION LIMIT 4 PASSWORD '"
                + values["FINCOPILOT_WORKER_PASSWORD"]
                + "';GRANT CONNECT ON DATABASE fincopilot_demo TO fincopilot_worker;GRANT USAGE ON SCHEMA infra TO fincopilot_worker;GRANT SELECT ON infra.environment_guard TO fincopilot_worker;"
            )
            compose(
                "exec",
                "-T",
                "postgres",
                "psql",
                "-U",
                "fincopilot_admin",
                "-d",
                "fincopilot_demo",
                "-Xq",
                "-v",
                "ON_ERROR_STOP=1",
                stdin=sql,
            )
            compose("up", "-d", "runner")
            owned()
            stage = "installed_source"
            compose("exec", "-T", "runner", "python", "-c", installed_audit(hashes), timeout=30)
            if capacity is not None:
                payload = (
                    "import json,os;from pathlib import Path;v=json.loads("
                    + repr(json.dumps(capacity))
                    + ");f=os.open('/tmp/p125-capacity-input.json',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.write(f,json.dumps(v).encode());os.close(f)"
                )
                compose("exec", "-T", "runner", "python", "-c", payload, timeout=10)
            command = [
                "python",
                "-m",
                "pytest",
                "-q",
                "-rP",
                "--tb=short",
                "-o",
                "xfail_strict=true",
                "--maxfail=1",
                "-p",
                "no:cacheprovider",
                "--junitxml=/tmp/p125-junit.xml",
                "tests/backend/integration/p125_load_cases.py::" + CASE_NAMES[arguments.profile],
            ]
            process = measurement_program(command)
            stage = "pytest"
            compose("exec", "-T", "runner", "python", "-c", process, timeout=budget)
            stage = "evidence"
            evidence_source = (ROOT / "scripts/ci-pytest-evidence.py").read_text()
            evidence = evidence_program(evidence_source, arguments.profile)
            result = json.loads(
                compose(
                    "exec",
                    "-T",
                    "runner",
                    "python",
                    "-c",
                    "from pathlib import Path;p=Path('/tmp/p125-result.json');assert p.stat().st_size<=65536;print(p.read_text())",
                    timeout=10,
                )
            )
            exit_code = result["exit_code"]
            if type(exit_code) is not int or not -255 <= exit_code <= 255:
                raise ValueError("Invalid pytest exit code")
            receipt["pytest_exit_code"] = exit_code
            receipt["observations_count"] = (
                len(result["observations"]) if type(result["observations"]) is list else None
            )
            stage = "observation_validation"
            observations = validate_observations(
                arguments.profile, result["observations"], fixture_hash
            )
            receipt["observations"] = observations
            if (
                arguments.profile == "api"
                and observations[0]["selected_session_count"] != selected_sessions
            ):
                raise ValueError("Observed API sessions differ from explicit selection")
            if arguments.profile == "aggregate" and (
                observations[0]["budget_model"] != arguments.budget_model
                or observations[0]["minimum_volume_bytes"] != receipt["minimum_volume_bytes"]
            ):
                raise ValueError("Observed aggregate budget differs from explicit selection")
            stage = "junit_validation"
            validated = json.loads(
                compose("exec", "-T", "runner", "python", "-c", evidence, timeout=30)
            )
            receipt["evidence_validator"] = validated
            if validated["valid"] is not True:
                # Only the trusted literal whitelist may leave this boundary.
                reason = validated.get("validator_reason")
                if reason in literal_validation_reasons(evidence_source):
                    raise ValueError(reason)
                raise ValueError("JUnit validator rejected evidence")
            if (
                result["exit_code"] != 0
                or not observations
                or any(row.get("failures", 0) for row in observations)
            ):
                raise ValueError("Load pytest did not complete")
            receipt.update(cases=1, status="pending_cleanup")
            if arguments.profile == "capacity":
                stage = "capacity_validation"
                measured = json.loads(
                    compose(
                        "exec",
                        "-T",
                        "runner",
                        "python",
                        "-c",
                        "from pathlib import Path;p=Path('/tmp/p125-capacity.json');assert p.stat().st_size<=65536;print(p.read_text())",
                        timeout=10,
                    )
                )
                receipt["capacity"] = validate_capacity(measured, fixture_hash)
            # Copy validated numeric/technical observations before tmpfs cleanup.
            write_new(arguments.output, receipt)
            compose("stop", "--timeout", "15", "postgres", timeout=30)
            compose(
                "exec",
                "-T",
                "runner",
                "python",
                "tests/backend/integration/check_database_down.py",
                timeout=30,
            )
            receipt["database_loss_verified"] = True
            completed = True
        except Exception as error:
            receipt["status"] = "failed"
            reasons = literal_validation_reasons(
                Path(__file__).read_text()
            ) | literal_validation_reasons((ROOT / "scripts/ci-pytest-evidence.py").read_text())
            receipt["diagnostic"] = closed_exception(error, reasons)
            receipt["failure_stage"] = stage
            if stage in {
                "pytest",
                "evidence",
                "observation_validation",
                "junit_validation",
                "capacity_validation",
            }:
                summary = r"""import json,re,xml.etree.ElementTree as E
rows=[]
try:
 for case in E.parse('/tmp/p125-junit.xml').getroot().iter('testcase'):
  for tag in ('failure','error','skipped'):
   for problem in case.findall(tag):
    detail=''.join(problem.itertext())
    rows.append({'kind':tag,'types':sorted(set(re.findall(r'psycopg\.errors\.([A-Za-z]+)',detail))),
     'case':case.get('name','') if re.fullmatch(r'test_[a-z_0-9]{1,120}',case.get('name','')) else 'parameterized',
     'locations':re.findall(r'(p125_load_cases\.py|p125_load_support\.py):([0-9]+):',detail)[-8:],
     'functions':re.findall(r'PL/pgSQL function ([A-Za-z0-9_.]+)\([^\n]*?\) line ([0-9]+)',detail)[-8:],
     'statement_timeout':'due to statement timeout' in detail})
except Exception: pass
print(json.dumps({'problems':rows[:10]}))
"""
                try:
                    receipt["closed_diagnostics"] = json.loads(
                        compose("exec", "-T", "runner", "python", "-c", summary, timeout=10)
                    )
                except Exception:
                    receipt["closed_diagnostics"] = {"problems": []}
            raise
        finally:
            owned()
            compose("down", "--timeout", "15", timeout=60)
            if any(owned()):
                raise ValueError("Load cleanup incomplete")
            receipt["cleanup_verified"] = True
            if not completed:
                # Preserve closed failures before this run's tmpfs evidence vanishes.
                if arguments.output.exists():
                    previous = private_read(arguments.output)
                    if (
                        previous["source_digest"] != digest
                        or previous["status"] != "pending_cleanup"
                    ):
                        raise ValueError("Receipt changed during failed cleanup")
                    temporary = arguments.output.with_name(
                        arguments.output.name + ".failure-" + nonce
                    )
                    write_new(temporary, receipt)
                    os.replace(temporary, arguments.output)
                else:
                    write_new(arguments.output, receipt)
        receipt["status"] = "passed"
        # Finalize only this run's already-owned private receipt after cleanup.
        previous = private_read(arguments.output)
        if previous["source_digest"] != digest or previous["status"] != "pending_cleanup":
            raise ValueError("Receipt changed during cleanup")
        temporary = arguments.output.with_name(arguments.output.name + ".final-" + nonce)
        write_new(temporary, receipt)
        os.replace(temporary, arguments.output)
    print(
        json.dumps(
            {
                "profile": arguments.profile,
                "status": "passed",
                "cases": 1,
                "skipped": 0,
                "cleanup_verified": True,
                "source_commit": revision,
            }
        )
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, choices=sorted(CASE_NAMES))
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--image", help="Optional immutable test image; installed source still verified."
    )
    parser.add_argument("--process-seconds", type=int)
    parser.add_argument("--capacity-receipt", type=Path)
    parser.add_argument(
        "--budget-model",
        choices=sorted(CAPACITY_BUDGET.MODELS),
        default="conservative",
        help="Aggregate-only explicit capacity model; conservative remains the default.",
    )
    parser.add_argument("--postgres-memory-mib", type=int)
    parser.add_argument("--tmpfs-mib", type=int)
    parser.add_argument(
        "--api-session-count",
        type=int,
        choices=(1, 50),
        help="API-only separate session control; default one shared BFF session.",
    )
    parser.add_argument(
        "--postgres-cpus",
        type=float,
        choices=(0.5, 1.0),
        default=0.5,
        help="Existing owned PostgreSQL quota; 1.0 is aggregate-only with host headroom.",
    )
    arguments = parser.parse_args()
    validate_target(arguments.output)
    import fcntl

    for signum in (signal.SIGTERM, signal.SIGINT):
        signal.signal(signum, lambda *_: (_ for _ in ()).throw(InterruptedError()))
    with (ROOT.parent / "deployment-records/backend-verification.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        execute(arguments)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        raise SystemExit(
            "Phase1 load verification failed; protected diagnostics suppressed; inspect private receipt and owned cleanup before retry."
        ) from None
