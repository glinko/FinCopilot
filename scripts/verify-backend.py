#!/usr/bin/env python3
"""Real backend checks on disposable, separately labelled synthetic containers."""

import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
import re
import secrets
import socket
import sys
import tempfile
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("dev_stack", Path(__file__).with_name("dev-stack.py"))
STACK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(STACK)
EXPORT_SPEC = importlib.util.spec_from_file_location(
    "pytest_evidence_export", Path(__file__).with_name("pytest-evidence-export.py")
)
EXPORT = importlib.util.module_from_spec(EXPORT_SPEC)
EXPORT_SPEC.loader.exec_module(EXPORT)


class BackendPostgresStorage:
    """One disposable local volume; never adopt storage from an earlier run."""

    key = "backend-postgres-data"
    target = "/var/lib/postgresql/data"

    def __init__(self, docker, project, nonce, source_digest):
        if (
            not re.fullmatch(r"[a-f0-9]{32}", nonce)
            or project != "fincopilot-p003-" + nonce[:12]
            or not re.fullmatch(r"[a-f0-9]{64}", source_digest)
        ):
            raise STACK.StackError("Invalid disposable backend storage identity")
        self.docker, self.project, self.nonce = docker, project, nonce
        self.name = project + "_postgres-data"
        self.labels = {
            "com.docker.compose.project": project,
            "com.docker.compose.volume": self.key,
            "cv.fincopilot.test-run": nonce,
            "cv.fincopilot.test-source": source_digest,
            "cv.fincopilot.test-purpose": "backend-postgres-data",
        }

    def exists(self):
        return self.name in self.docker("volume", "ls", "--format", "{{.Name}}").splitlines()

    def configure(self, config):
        postgres = config["services"]["postgres"]
        mounts, temporary = postgres.get("volumes", []), postgres.get("tmpfs", [])
        if (
            config.get("name", self.project) != self.project
            or config.get("volumes")
            or not isinstance(mounts, list)
            or not isinstance(temporary, list)
            or any(
                not isinstance(item, dict) or item.get("target") == self.target for item in mounts
            )
            or any(not isinstance(item, str) for item in temporary)
            or sum(item.split(":", 1)[0] == self.target for item in temporary) != 1
        ):
            raise STACK.StackError("Disposable backend storage configuration changed")
        postgres["tmpfs"] = [item for item in temporary if item.split(":", 1)[0] != self.target]
        if not postgres["tmpfs"]:
            del postgres["tmpfs"]
        postgres["volumes"] = [
            *mounts,
            {"type": "volume", "source": self.key, "target": self.target},
        ]
        config["volumes"] = {
            self.key: {
                "name": self.name,
                "labels": {
                    key: value
                    for key, value in self.labels.items()
                    if not key.startswith("com.docker.compose.")
                },
            }
        }
        return config

    def containers(self, items):
        if not isinstance(items, list):
            raise STACK.StackError("Disposable backend container ownership unavailable")
        for item in items:
            labels = item.get("Config", {}).get("Labels") or {}
            service = labels.get("com.docker.compose.service")
            if (
                labels.get("com.docker.compose.project") != self.project
                or labels.get("cv.fincopilot.test-run") != self.nonce
                or service not in {"postgres", "redis", "runner"}
            ):
                raise STACK.StackError("Refused foreign disposable backend container")
            mounts = item.get("Mounts", [])
            if not isinstance(mounts, list):
                raise STACK.StackError("Disposable backend mounts unavailable")
            data = []
            for mount in mounts:
                if mount.get("Type") == "volume":
                    if (
                        mount.get("Name") != self.name
                        or service != "postgres"
                        or mount.get("Destination") != self.target
                        or mount.get("RW") is not True
                    ):
                        raise STACK.StackError("Refused foreign disposable backend volume mount")
                    data.append(mount)
            if service == "postgres" and len(data) != 1:
                raise STACK.StackError("Disposable PostgreSQL storage mount unavailable")

    def validate(self, *, required=False):
        try:
            scoped = self.docker(
                "volume",
                "ls",
                "--filter",
                "label=com.docker.compose.project=" + self.project,
                "--format",
                "{{.Name}}",
            ).splitlines()
            if any(name != self.name for name in scoped):
                raise ValueError
            if not self.exists():
                if required:
                    raise ValueError
                return False
            items = json.loads(self.docker("volume", "inspect", self.name))
            if not isinstance(items, list) or len(items) != 1:
                raise ValueError
            item = items[0]
            if (
                item.get("Name") != self.name
                or item.get("Driver") != "local"
                or item.get("Scope") != "local"
                or item.get("Options") not in (None, {})
                or any(
                    (item.get("Labels") or {}).get(key) != value
                    for key, value in self.labels.items()
                )
            ):
                raise ValueError
            consumers = self.docker("ps", "-aq", "--filter", "volume=" + self.name).split()
            if consumers:
                self.containers(json.loads(self.docker("inspect", *consumers)))
            return True
        except Exception:
            raise STACK.StackError("Disposable backend storage ownership unavailable") from None

    def create(self):
        if self.exists():
            raise STACK.StackError("Refused existing disposable backend storage name")
        arguments = ["volume", "create", "--driver", "local"]
        for key, value in sorted(self.labels.items()):
            arguments.extend(("--label", key + "=" + value))
        self.docker(*arguments, self.name)
        self.validate(required=True)


def cleanup_backend_resources(storage, compose, ownership, *, original_failure=False):
    try:
        ownership()
        storage.validate()
        compose("down", "--volumes", "--timeout", "15", timeout=60)
        if (
            storage.docker(
                "ps", "-aq", "--filter", "label=com.docker.compose.project=" + storage.project
            ).strip()
            or storage.exists()
        ):
            raise ValueError
    except Exception:
        try:
            print('{"event":"backend_cleanup","verified":false}', flush=True)
        except Exception:
            pass
        if not original_failure:
            raise STACK.StackError(
                "Isolated backend cleanup incomplete; inspect this run before retrying"
            ) from None
        return False
    return True


def owned_postgres_failure_state(items, project, nonce):
    """Only fixed state metadata from the exact owned PostgreSQL container."""
    if not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict):
        raise ValueError("Unavailable owned PostgreSQL state")
    item = items[0]
    labels = item.get("Config", {}).get("Labels") or {}
    if any(
        labels.get(key) != expected
        for key, expected in {
            "com.docker.compose.project": project,
            "com.docker.compose.service": "postgres",
            "cv.fincopilot.test-run": nonce,
        }.items()
    ):
        raise ValueError("Unavailable owned PostgreSQL state")
    state = item.get("State", {})
    status, exit_code, oom = state.get("Status"), state.get("ExitCode"), state.get("OOMKilled")
    if (
        status not in {"created", "running", "paused", "restarting", "removing", "exited", "dead"}
        or type(exit_code) is not int
        or not 0 <= exit_code <= 255
        or type(oom) is not bool
    ):
        raise ValueError("Unavailable owned PostgreSQL state")
    return {"state": status, "exit_code": exit_code, "oom_killed": oom}


def bounded_storage_fields(value, names):
    """Parse fixed aggregate counters, never PostgreSQL errors or paths."""
    if not isinstance(value, dict) or set(value) != set(names):
        raise ValueError("Unavailable PostgreSQL storage counters")
    if any(type(value[name]) is not int or not 0 <= value[name] < 2**63 for name in names):
        raise ValueError("Unavailable PostgreSQL storage counters")
    return value


def closed_postgres_log_categories(value):
    if not isinstance(value, str) or len(value) > 131072:
        raise ValueError("Unavailable PostgreSQL log categories")
    return {
        name: needle in value
        for name, needle in {
            "disk_full": "No space left on device",
            "connection_slots": "too many connections",
            "process_oom": "out of memory",
            "readonly_fs": "Read-only file system",
        }.items()
    }


def print_backend_failure_diagnostics(compose, project, nonce):
    """Best-effort failure-only facts; never replace the original check failure."""
    summary = {"event": "backend_failure_resources", "postgres": "unavailable"}
    try:
        identifier = compose("ps", "-aq", "postgres", timeout=10).strip()
        if not re.fullmatch(r"[a-f0-9]{12,64}", identifier):
            raise ValueError("Unavailable owned PostgreSQL state")
        items = json.loads(STACK.docker("inspect", identifier, timeout=10))
        summary["postgres"] = owned_postgres_failure_state(items, project, nonce)
        summary["log_categories"] = "unavailable"
        try:
            summary["log_categories"] = closed_postgres_log_categories(
                compose("logs", "--no-color", "--tail", "100", "postgres", timeout=10)
            )
        except Exception:
            pass
        summary["database_storage"] = "unavailable"
        summary["data_storage"] = "unavailable"
        try:
            counters = compose(
                "exec",
                "-T",
                "postgres",
                "psql",
                "-U",
                "fincopilot_admin",
                "-d",
                "fincopilot_demo",
                "-XAtqc",
                "SELECT json_build_object('database_bytes',pg_database_size(current_database()),"
                "'wal_bytes',(SELECT coalesce(sum(size),0) FROM pg_ls_waldir()))",
                timeout=10,
            )
            if len(counters) > 1024:
                raise ValueError("Unavailable PostgreSQL storage counters")
            summary["database_storage"] = bounded_storage_fields(
                json.loads(counters), ("database_bytes", "wal_bytes")
            )
        except Exception:
            pass
        try:
            storage = compose(
                "exec",
                "-T",
                "postgres",
                "stat",
                "-f",
                "-c",
                "%S %b %a",
                "/var/lib/postgresql/data",
                timeout=10,
            ).strip()
            if not re.fullmatch(r"[0-9]{1,20} [0-9]{1,20} [0-9]{1,20}", storage):
                raise ValueError("Unavailable PostgreSQL storage counters")
            block, total, available = map(int, storage.split())
            if not block or available > total:
                raise ValueError("Unavailable PostgreSQL storage counters")
            summary["data_storage"] = bounded_storage_fields(
                {"total_bytes": block * total, "available_bytes": block * available},
                ("total_bytes", "available_bytes"),
            )
        except Exception:
            pass
    except Exception:
        pass
    try:
        print(json.dumps(summary, sort_keys=True), flush=True)
    except Exception:
        pass


def main(
    isolated_only=False,
    task_checks=False,
    evidence_dir=None,
    migration_checks=False,
    contribution_checks=False,
    rebuild_checks=False,
    quiltt_origin_checks=False,
    golden_checks=False,
    entry_checks=False,
):
    if entry_checks and (
        not isolated_only
        or any(
            (
                task_checks,
                migration_checks,
                contribution_checks,
                rebuild_checks,
                quiltt_origin_checks,
                golden_checks,
            )
        )
    ):
        raise STACK.StackError(
            "--entry-checks requires --isolated-only and no other subset selector"
        )
    selected_exports = (
        ("backend-task-checks",)
        if task_checks
        else (
            "backend-current",
            "backend-golden",
            "backend-clean",
            "backend-recovery",
            "backend-privacy-restore",
        )
    )
    if migration_checks:
        selected_exports = (
            "backend-clean",
            "backend-recovery",
            "backend-privacy-restore",
        )
    if contribution_checks:
        selected_exports = ("backend-contributions",)
    if rebuild_checks:
        selected_exports = ("backend-rebuilds",)
    if quiltt_origin_checks:
        selected_exports = ("backend-quiltt-origin",)
    if golden_checks:
        selected_exports = ("backend-golden",)
    if entry_checks:
        selected_exports = ("backend-entry-checks",)
    exporter = (
        EXPORT.EvidenceExport(STACK.ROOT, evidence_dir, selected_exports)
        if evidence_dir is not None
        else None
    )
    if isolated_only:
        # No live .env, database or shared service is read in this mode. Actual
        # nonce ownership/network/cleanup checks below are identical in both modes.
        live = {
            "APP_ENV": "development",
            "DATA_MODE": "synthetic",
            "FINCOPILOT_HOSTNAME": socket.gethostname(),
            "FINCOPILOT_INSTANCE_ID": secrets.token_hex(16),
            **{key: secrets.token_hex(32) for key in STACK.PASSWORDS},
        }
        STACK.validate_values(live)
    else:
        live = STACK.load_env()
        STACK.check_ownership(live)
        STACK.verify_database_target(live)
    nonce = secrets.token_hex(16)
    project = "fincopilot-p003-" + nonce[:12]
    values = {
        **live,
        "FINCOPILOT_INSTANCE_ID": nonce,
        **{key: secrets.token_hex(32) for key in STACK.PASSWORDS},
    }
    # A separate alias enables restricted DB-only source scenarios without
    # waking the broker-only tests guarded by FINCOPILOT_WORKER_DATABASE_URL.
    values["FINCOPILOT_SCENARIO_WORKER_PASSWORD"] = secrets.token_hex(32)
    values["FINCOPILOT_SCENARIO_ANALYTICS_PASSWORD"] = secrets.token_hex(32)
    STACK.PASSWORDS = (
        *STACK.PASSWORDS,
        "FINCOPILOT_SCENARIO_WORKER_PASSWORD",
        "FINCOPILOT_SCENARIO_ANALYTICS_PASSWORD",
    )
    compose_file = STACK.ROOT / "infrastructure/compose/backend-test.yaml"
    # The test image carries the same source/locks plus test-only dependencies.
    print("Building the local backend test image from the current source.", flush=True)
    STACK.docker(
        "build",
        "-f",
        "apps/api/Dockerfile",
        "--target",
        "test",
        "-t",
        "fincopilot-api-test:dev",
        ".",
        values=values,
        timeout=1200,
    )
    profiles = [
        (
            "current",
            [
                "tests/backend/integration",
                "--ignore=tests/backend/integration/test_mock_golden.py",
            ],
        ),
        (
            "golden",
            [
                "tests/backend/integration/test_mock_golden.py::test_ten_thousand_golden_pages_replay_keeps_ids_versions_events",
                "-rP",
            ],
        ),
        (
            "clean",
            [
                "tests/backend/integration/test_database.py::test_clean_migration_idempotence_and_runtime_role"
            ],
        ),
        (
            "recovery",
            ["tests/backend/integration/prepare_recovery.py::test_checkpoint"],
        ),
        (
            "privacy-restore",
            ["tests/backend/integration/prepare_privacy_restore.py::test_checkpoint"],
        ),
    ]
    if task_checks:
        profiles = [
            (
                "task-checks",
                [
                    "tests/backend/integration/test_manual_import.py",
                    "tests/backend/integration/test_domain_events.py::test_atomic_rollback_idempotent_source_retry_and_strict_envelope",
                    "tests/backend/integration/test_domain_events.py::test_existing_financial_writers_emit_classification_allocation_balance_and_posting",
                    "tests/backend/integration/test_domain_events.py::test_dispatch_crash_windows_reclaim_fences_and_bounded_poison",
                    "tests/backend/integration/test_domain_events.py::test_competing_dispatchers_claim_once_and_reordering_suppresses_old_revision",
                    "tests/backend/integration/test_domain_events.py::test_revoke_restore_never_revives_pending_delivery",
                    "tests/backend/integration/test_domain_events.py::test_runtime_cannot_read_publish_enroll_or_cross_route",
                    "tests/backend/integration/test_domain_events.py::test_bulk_physical_deletion_keeps_atomic_tombstones_and_no_replay",
                    "tests/backend/integration/test_analytics_scope.py",
                    "tests/backend/integration/test_analytics_races.py",
                    "tests/backend/integration/test_economic_relationship_invariants.py",
                    "tests/backend/integration/test_economic_relationship_privacy.py",
                    "tests/backend/integration/test_economic_relationship_reset.py",
                    "tests/backend/integration/test_economic_relationship_reconciliation.py",
                    "tests/backend/integration/test_analytics_history_proof.py",
                    "tests/backend/integration/test_metric_readiness_scope.py",
                    "tests/backend/integration/test_metric_pending_evidence.py",
                    "tests/backend/integration/test_metric_recipient_readiness.py",
                    "tests/backend/integration/test_transfer_matching.py",
                    "tests/backend/integration/test_economic_contributions.py",
                    "tests/backend/integration/test_spending_analytics.py",
                    "tests/backend/integration/test_spending_recipient.py",
                    "tests/backend/integration/test_income_cashflow.py",
                    "tests/backend/integration/test_balance_analytics.py",
                    "tests/backend/integration/test_period_trends.py",
                    "tests/backend/integration/test_recurring_series.py",
                    "tests/backend/integration/test_recurring_demo_reset.py",
                    "tests/backend/integration/test_planning_inputs.py",
                    "tests/backend/integration/test_insight_rules.py",
                    "tests/backend/integration/test_planning_insight_demo_reset.py",
                    "tests/backend/integration/test_presentation.py",
                    "tests/backend/integration/test_liquidity.py",
                    "tests/backend/integration/test_liquidity_insights.py",
                    "tests/backend/integration/test_analytics_http.py",
                    "tests/backend/integration/test_metric_evidence_http.py",
                    "tests/backend/integration/test_relationship_http.py",
                    "tests/backend/integration/test_contribution_batches.py",
                    "tests/backend/integration/test_analytics_rebuild.py",
                    "tests/backend/integration/test_analytics_jobs.py",
                    "tests/backend/integration/test_reconciliation.py::test_scoped_reference_constraints_and_concurrent_parent_deletion",
                    "tests/backend/integration/test_analytics_authority.py",
                    "tests/backend/integration/test_contribution_source.py",
                    "tests/backend/integration/test_analytics_lifecycle_http.py",
                    "tests/backend/integration/test_analytics_lifecycle_decisions_http.py",
                    "tests/backend/integration/test_staff_analysis.py",
                    "tests/backend/integration/test_phase2_privacy_lifecycle.py",
                    "tests/backend/integration/test_tenant_member_management.py",
                    "tests/backend/integration/test_platform_management.py",
                    "tests/backend/integration/platform_management_restore_flow.py",
                    "tests/backend/integration/p125_privacy_cases.py",
                ],
            )
        ]
    if contribution_checks:
        # A strict diagnostic subset, never evidence for the complete task graph.
        profiles = [("contributions", ["tests/backend/integration/test_contribution_batches.py"])]
    if rebuild_checks:
        # Strict new-state diagnostics only; never replaces the complete task suite.
        profiles = [
            (
                "rebuilds",
                [
                    "tests/backend/integration/test_analytics_authority.py",
                    "tests/backend/integration/test_contribution_source.py",
                    "tests/backend/integration/test_analytics_rebuild.py",
                    "tests/backend/integration/test_analytics_jobs.py",
                    "tests/backend/integration/test_contribution_batches.py",
                    "tests/backend/integration/test_reconciliation.py::test_scoped_reference_constraints_and_concurrent_parent_deletion",
                ],
            )
        ]
    if migration_checks:
        profiles = profiles[2:]
    if quiltt_origin_checks:
        # Focused source-origin evidence only; never substitutes for full regression.
        profiles = [
            (
                "quiltt-origin",
                [
                    "tests/backend/integration/test_quiltt_origin.py",
                    "tests/backend/integration/test_quiltt_origin_pipeline.py",
                    "tests/backend/integration/test_quiltt_hosted_import_pipeline.py",
                    "tests/backend/integration/test_sandbox_connector.py",
                    "tests/backend/integration/test_account_setup.py",
                    "tests/backend/integration/test_connection_lifecycle.py",
                ],
            )
        ]
    if golden_checks:
        profiles = [profiles[1]]
    if entry_checks:
        # Fixed publication/enrollment diagnostics; never full regression evidence.
        profiles = [
            (
                "entry-checks",
                [
                    "tests/backend/integration/test_public_brand.py",
                    "tests/backend/integration/test_tenant_configuration.py",
                    "tests/backend/integration/test_customer_enrollment.py",
                ],
            )
        ]
        print(
            "Entry checks are a fixed diagnostic subset, not full regression evidence.", flush=True
        )
    directory = STACK.ROOT.parent / "deployment-records"
    with tempfile.TemporaryDirectory(prefix="p003-test-", dir=directory) as private:
        env_file = Path(private) / ".env"
        descriptor = os.open(env_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w") as stream:
            stream.write("".join(key + "=" + value + "\n" for key, value in values.items()))
        override = Path(private) / "scenario-worker.json"
        capacity_env = Path(private) / "capacity.env"
        runtime_config = Path(private) / "backend.private.json"
        storage = BackendPostgresStorage(
            lambda *args: STACK.docker(*args, values=values),
            project,
            nonce,
            hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        )

        def capacity(golden: bool) -> None:
            if golden:
                # Preserve the existing golden-profile memory envelope. Data
                # now uses only the separately guarded disposable run volume.
                fields = dict(
                    line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines()
                )
                if int(fields["MemAvailable"].split()[0]) < 1536 * 1024:
                    raise STACK.StackError(
                        "Golden profile needs 1.5GiB available memory for bounded temporary resources."
                    )
            descriptor = os.open(capacity_env, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(descriptor, "w") as stream:
                stream.write(
                    "FINCOPILOT_TEST_POSTGRES_MEMORY=" + ("768m" if golden else "384m") + "\n"
                )

        capacity(profiles[0][0] == "golden")
        descriptor = os.open(override, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w") as stream:
            json.dump(
                {
                    "services": {
                        "runner": {
                            "environment": {
                                "FINCOPILOT_SCENARIO_WORKER_DATABASE_URL": "postgresql+psycopg://fincopilot_worker:"
                                + values["FINCOPILOT_SCENARIO_WORKER_PASSWORD"]
                                + "@postgres:5432/fincopilot_demo",
                                "FINCOPILOT_SCENARIO_ANALYTICS_DATABASE_URL": "postgresql+psycopg://fincopilot_analytics:"
                                + values["FINCOPILOT_SCENARIO_ANALYTICS_PASSWORD"]
                                + "@postgres:5432/fincopilot_demo",
                            }
                        }
                    }
                },
                stream,
            )

        def render_runtime_config():
            rendered = STACK.docker(
                "compose",
                "--project-name",
                project,
                "--project-directory",
                str(compose_file.parent),
                "--env-file",
                str(env_file),
                "--env-file",
                str(capacity_env),
                "-f",
                str(compose_file),
                "-f",
                str(override),
                "config",
                "--format",
                "json",
                values=values,
            )
            config = storage.configure(json.loads(rendered))
            descriptor = os.open(runtime_config, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(descriptor, "w") as stream:
                json.dump(config, stream)

        render_runtime_config()

        def compose(*args, stdin=None, timeout=120):
            return STACK.docker(
                "compose",
                "--project-name",
                project,
                "--project-directory",
                str(compose_file.parent),
                "--env-file",
                str(env_file),
                "--env-file",
                str(capacity_env),
                "-f",
                str(runtime_config),
                *args,
                values=values,
                stdin=stdin,
                timeout=timeout,
            )

        def start_runner(*, worker=True, analytics=True):
            # Same least-privilege test login as verify-workers.py, on this
            # nonce-owned fresh disposable DB only. No production role is modified.
            ownership()
            if analytics:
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
                    stdin=(
                        "CREATE ROLE fincopilot_analytics LOGIN NOSUPERUSER NOCREATEDB "
                        "NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT CONNECTION LIMIT 4 PASSWORD '"
                        + values["FINCOPILOT_SCENARIO_ANALYTICS_PASSWORD"]
                        + "'; GRANT CONNECT ON DATABASE fincopilot_demo TO fincopilot_analytics; "
                        "GRANT USAGE ON SCHEMA infra TO fincopilot_analytics; "
                        "GRANT SELECT ON infra.environment_guard TO fincopilot_analytics;\n"
                    ),
                )
            if worker:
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
                    stdin=(
                        "CREATE ROLE fincopilot_worker LOGIN NOSUPERUSER NOCREATEDB "
                        "NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT CONNECTION LIMIT 4 PASSWORD '"
                        + values["FINCOPILOT_SCENARIO_WORKER_PASSWORD"]
                        + "'; GRANT CONNECT ON DATABASE fincopilot_demo TO fincopilot_worker; "
                        "GRANT USAGE ON SCHEMA infra TO fincopilot_worker; "
                        "GRANT SELECT ON infra.environment_guard TO fincopilot_worker;\n"
                    ),
                )
            compose("up", "-d", "runner")

        def ownership():
            ids = STACK.docker(
                "ps",
                "-aq",
                "--filter",
                "label=com.docker.compose.project=" + project,
                values=values,
            ).split()
            if ids:
                storage.containers(json.loads(STACK.docker("inspect", *ids, values=values)))
            storage.validate()
            names = STACK.docker(
                "network", "ls", "--format", "{{.Name}}", values=values
            ).splitlines()
            if project + "_private" in names:
                network = json.loads(
                    STACK.docker("network", "inspect", project + "_private", values=values)
                )[0]
                if (
                    network["Labels"].get("cv.fincopilot.test-run") != nonce
                    or not network["Internal"]
                ):
                    raise STACK.StackError("Refused: isolated test network ownership mismatch.")

        existing = STACK.docker(
            "ps",
            "-aq",
            "--filter",
            "label=com.docker.compose.project=" + project,
            values=values,
        ).strip()
        networks = STACK.docker(
            "network", "ls", "--format", "{{.Name}}", values=values
        ).splitlines()
        if existing or project + "_private" in networks or storage.exists():
            raise STACK.StackError("Refused: test resource name already exists.")
        storage.validate()
        try:
            storage.create()
            ownership()
            print(
                "Starting isolated test PostgreSQL and Redis with fresh secrets/disposable run storage.",
                flush=True,
            )
            compose(
                "up",
                "-d",
                "--wait",
                "--wait-timeout",
                "120",
                "postgres",
                "redis",
                timeout=150,
            )
            start_runner(
                worker=profiles[0][0]
                in {
                    "current",
                    "golden",
                    "privacy-restore",
                    "task-checks",
                    "contributions",
                    "rebuilds",
                    "quiltt-origin",
                    "entry-checks",
                },
                analytics=profiles[0][0] != "clean",
            )
            ownership()
            hashes = {
                str(path.relative_to(STACK.ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                for folder in ("tests/backend", "tests/evaluation")
                for path in (STACK.ROOT / folder).rglob("*")
                if path.is_file() and path.suffix in {".py", ".json"}
            }
            for helper in (
                "scripts/quiltt-hosted-import.py",
                "scripts/quiltt-hosted-import-carrier.py",
            ):
                hashes[helper] = hashlib.sha256((STACK.ROOT / helper).read_bytes()).hexdigest()
            audit = (
                "from pathlib import Path; import hashlib,json; expected=json.loads("
                + repr(json.dumps(hashes))
                + "); assert all(hashlib.sha256(Path('/app',name).read_bytes()).hexdigest()==digest for name,digest in expected.items()), 'Test image source drift'; print('PASS test image source hashes match current checkout')"
            )
            presentation_hashes = {
                "fincopilot_api." + name: hashlib.sha256(
                    (
                        STACK.ROOT
                        / "apps/api/src/fincopilot_api"
                        / (name.replace(".", "/") + ".py")
                    ).read_bytes()
                ).hexdigest()
                for name in (
                    "presentation",
                    "presentation_routes",
                    "analytics_job_authority",
                    "analytics_job_runner",
                    "analytics_read_context",
                    "economic_contributions",
                    "worker.analytics",
                    "tenancy",
                    "migrations.versions.p221_0048_analytics_job_authority",
                    "migrations.versions.p221_0049_analytics_collectors",
                    "migrations.versions.p222_0050_staff_withdrawal",
                    "migrations.versions.p222_0051_staff_proof_erasure",
                    "migrations.versions.p231_0052_tenant_members",
                    "migrations.versions.p238_0053_platform_management",
                    "migrations.versions.p225_0054_quiltt_origin",
                    "migrations.versions.p225_0055_demo_reset_budget",
                    "tenant_members",
                    "identity_enrollment",
                    "platform_management",
                    "management_routes",
                    "tenant_member_routes",
                )
            }
            audit += (
                "; import importlib.util; installed=json.loads("
                + repr(json.dumps(presentation_hashes))
                + "); assert all(hashlib.sha256(Path(importlib.util.find_spec(name).origin).read_bytes()).hexdigest()==digest for name,digest in installed.items()), 'Presentation source drift'"
            )
            print(
                compose("exec", "-T", "runner", "python", "-c", audit),
                end="",
                flush=True,
            )
            for index, (profile, paths) in enumerate(profiles):
                if index:
                    cleanup_backend_resources(storage, compose, ownership)
                    capacity(profile == "golden")
                    render_runtime_config()
                    storage.create()
                    ownership()
                    compose(
                        "up",
                        "-d",
                        "--wait",
                        "--wait-timeout",
                        "120",
                        "postgres",
                        "redis",
                        timeout=150,
                    )
                    # Fresh app/recovery migrations must also work without the
                    # optional worker role. Only source scenarios need its login.
                    start_runner(
                        worker=profile
                        in {
                            "current",
                            "golden",
                            "privacy-restore",
                            "task-checks",
                            "contributions",
                            "rebuilds",
                            "quiltt-origin",
                            "entry-checks",
                        }
                    )
                    ownership()
                print("Running isolated database profile: " + profile, flush=True)
                command = [
                    "python",
                    "-m",
                    "pytest",
                    "-q",
                    "--tb=short",
                    "--maxfail=0" if task_checks or rebuild_checks else "--maxfail=1",
                    "-p",
                    "no:cacheprovider",
                    "--junitxml=/tmp/ci-pytest.xml",
                    *paths,
                ]
                # Keep the first failure reason and final summary within the
                # existing sanitized command-error budget, even for verbose DDL.
                runner = """import subprocess, sys, os, re
r = subprocess.run(COMMAND, env={**os.environ, 'FINCOPILOT_TEST_SCHEMA': PROFILE, **EXTRA_ENV}, capture_output=True, text=True)
output = r.stdout + r.stderr
if r.returncode:
    # Closed structural summaries retain every failed case without SQL/values.
    import json, xml.etree.ElementTree as E
    try:
        summary = []
        for case in E.parse('/tmp/ci-pytest.xml').getroot().iter('testcase'):
            failure = case.find('failure')
            if failure is None:
                failure = case.find('error')
            if failure is None:
                continue
            detail = ''.join(failure.itertext())
            name = case.get('name', '')
            summary.append({'case': name if re.fullmatch(r'[a-zA-Z0-9_\\[\\]-]{1,160}', name) else 'parameterized',
                'classes': sorted(set(re.findall(r'psycopg\\.errors\\.([A-Za-z]+)', detail))),
                'functions': re.findall(r'PL/pgSQL function ([A-Za-z0-9_.]+)\\([^\\n]*?\\) line ([0-9]+)', detail)})
        output = 'Closed failure structure: '+json.dumps(summary)+'\\n'+output
    except Exception:
        output = 'Closed failure structure unavailable\\n'+output
if r.returncode and len(output) > 2800:
    # Preserve closed exception class names even when SQL tracebacks are long.
    # Never promote raw exception values or SQL parameters into this summary.
    classes = sorted(set(re.findall(r'(?:psycopg\\.errors|sqlalchemy\\.exc)\\.[A-Za-z]+', output)))
    output = 'Database exception classes: ' + ', '.join(classes)[:350] + '\\n' + output[:1400] + '\\n[long diagnostic trimmed]\\n' + output[-900:]
(sys.stderr if r.returncode else sys.stdout).write(output)
sys.exit(r.returncode)
""".replace("COMMAND", repr(command)).replace(
                    "PROFILE",
                    repr(
                        "current"
                        if profile
                        in {
                            "golden",
                            "privacy-restore",
                            "task-checks",
                            "contributions",
                            "rebuilds",
                            "quiltt-origin",
                            "entry-checks",
                        }
                        else profile
                    ),
                )
                runner = runner.replace(
                    "EXTRA_ENV",
                    repr({"FINCOPILOT_P125_PROFILE": "privacy"} if task_checks else {}),
                )
                try:
                    # The full current suite has grown beyond the original
                    # 519-case budget (911 cases at release verification).
                    # The 817-case prefix alone took 1778s on the review VM.
                    # Reserve 2400s for the complete current process;
                    # database, lock, pool and individual task limits stay fixed.
                    # Golden retains both 10000-row replays and bounded read
                    # pages; its whole-profile allowance includes both passes.
                    process_budget = (
                        2400
                        if profile == "current"
                        else 1200
                        if profile == "golden"
                        else 900
                        if profile == "task-checks"
                        else 600
                    )
                    output = compose(
                        "exec",
                        "-T",
                        "runner",
                        "python",
                        "-c",
                        runner,
                        timeout=process_budget,
                    )
                except STACK.StackError:
                    try:
                        ownership()
                        print_backend_failure_diagnostics(compose, project, nonce)
                    except Exception:
                        # Even ownership/diagnostic failure must preserve the
                        # original failed test; cleanup retains its own guard.
                        pass
                    # Report closed diagnostics separately, so truncation of a
                    # long traceback cannot hide later failures. No raw XML,
                    # assertion values, SQL parameters or exception messages.
                    summary = r"""import json,re,xml.etree.ElementTree as E
rows=[]
for case in E.parse('/tmp/ci-pytest.xml').getroot().iter('testcase'):
 failure=case.find('failure')
 if failure is None: failure=case.find('error')
 if failure is None: continue
 detail=''.join(failure.itertext());name=case.get('name','')
 rows.append({'case':name if re.fullmatch(r'[a-zA-Z0-9_\[\]-]{1,160}',name) else 'parameterized',
 'types':sorted(set(re.findall(r'^E\s+([A-Za-z][A-Za-z0-9_]{1,63})(?::|$)',detail,re.M))),
 'database_classes':sorted(set(re.findall(r'psycopg\.errors\.([A-Za-z]+)',detail))),
 'functions':re.findall(r'PL/pgSQL function ([A-Za-z0-9_.]+)\([^\n]*?\) line ([0-9]+)',detail),
 'job_exception':re.findall(r'"exception": "([A-Za-z_]{1,80})"',detail)[-1:],
 'job_sqlstate':re.findall(r'"sqlstate": "(unknown|[A-Z0-9]{5})"',detail)[-1:],
 'job_functions':re.findall(r'"functions": (\[(?:"[A-Za-z_][A-Za-z0-9_.]{0,100}"(?:, )?){0,8}\])',detail)[-1:],
 'job_operations':re.findall(r'"operations": (\[(?:"[a-z_]{1,100}"(?:, )?){0,8}\])',detail)[-1:],
 'captured_proof':re.findall(r'"reason": "committed_capture_proof", "active": (true|false), "evidence_equal": (true|false)',detail)[-1:],
 'locations':re.findall(r'(test_[a-z_0-9]+\.py):([0-9]+):',detail)[-4:],
 'http':re.findall(r'<Response \[([1-5][0-9]{2})\b',detail)[:8],
 'concurrent_http':re.findall(r'HTTP statuses=\[[0-9, ]{1,40}\]',detail)[:1],
 'privacy':re.findall(r'Privacy SQLSTATE=[A-Z0-9]{5}[^\n]{0,350}',detail)[:2]})
print('Closed profile failure detail: '+json.dumps(rows[:50]))
"""
                    try:
                        print(
                            compose(
                                "exec",
                                "-T",
                                "runner",
                                "python",
                                "-c",
                                summary,
                                timeout=10,
                            ),
                            end="",
                            flush=True,
                        )
                    except Exception:
                        print("Closed profile failure detail unavailable", flush=True)
                    raise
                print(STACK.redact(output, values), end="", flush=True)
                # A successful pytest process alone permits silent skips/xfails
                # and partial collection. Validate this exact profile before
                # resetting its owned database or claiming passing evidence.
                output = compose(
                    "exec",
                    "-T",
                    "runner",
                    "python",
                    "/app/scripts/ci-pytest-evidence.py",
                    "--profile",
                    "backend-" + profile,
                    "--report",
                    "/tmp/ci-pytest.xml",
                    timeout=30,
                )
                print(STACK.redact(output, values), end="", flush=True)
                if exporter is not None:
                    exporter.from_runner(compose, "backend-" + profile)
                if profile == "privacy-restore":
                    ownership()

                    def member_restore(stage):
                        print(
                            compose(
                                "exec",
                                "-T",
                                "runner",
                                "python",
                                "tests/backend/integration/tenant_member_restore_flow.py",
                                stage,
                                timeout=30,
                            ),
                            end="",
                            flush=True,
                        )

                    def management_restore(stage):
                        print(
                            compose(
                                "exec",
                                "-T",
                                "runner",
                                "python",
                                "tests/backend/integration/platform_management_restore_flow.py",
                                stage,
                                timeout=30,
                            ),
                            end="",
                            flush=True,
                        )

                    management_restore("prepare")
                    member_restore("prepare")
                    print(
                        compose(
                            "exec",
                            "-T",
                            "runner",
                            "python",
                            "tests/backend/integration/presentation_restore_flow.py",
                            "prepare",
                            timeout=30,
                        ),
                        end="",
                        flush=True,
                    )
                    # The runner's private journal/head are outside this SQL dump.
                    # Only this nonce-owned disposable DB and fixed sibling are touched.
                    compose(
                        "exec",
                        "-T",
                        "postgres",
                        "sh",
                        "-ec",
                        "umask 077; pg_dump -U fincopilot_admin -Fc -f /tmp/fincopilot-privacy.dump fincopilot_demo; chmod 600 /tmp/fincopilot-privacy.dump",
                        timeout=60,
                    )
                    member_restore("revoke")
                    management_restore("revoke")
                    output = compose(
                        "exec",
                        "-T",
                        "runner",
                        "python",
                        "tests/backend/integration/privacy_restore_flow.py",
                        "suppress",
                        timeout=120,
                    )
                    print(STACK.redact(output, values), end="", flush=True)
                    compose(
                        "exec",
                        "-T",
                        "postgres",
                        "sh",
                        "-ec",
                        "psql -U fincopilot_admin -d postgres -v ON_ERROR_STOP=1 -c 'ALTER DATABASE fincopilot_demo RENAME TO fincopilot_privacy_erased'; createdb -U fincopilot_admin -O fincopilot_migrator fincopilot_demo; pg_restore -U fincopilot_admin --exit-on-error -d fincopilot_demo /tmp/fincopilot-privacy.dump",
                        timeout=60,
                    )
                    compose(
                        "exec",
                        "-T",
                        "postgres",
                        "psql",
                        "-U",
                        "fincopilot_admin",
                        "-d",
                        "postgres",
                        "-Xq",
                        "-v",
                        "ON_ERROR_STOP=1",
                        "-c",
                        "REVOKE ALL ON DATABASE fincopilot_demo FROM PUBLIC; GRANT CONNECT ON DATABASE fincopilot_demo TO fincopilot_app,fincopilot_worker,fincopilot_analytics;",
                        timeout=30,
                    )
                    # Explicit operator reconciliation precedes admission/replay.
                    member_restore("reconcile")
                    management_restore("restored")
                    output = compose(
                        "exec",
                        "-T",
                        "runner",
                        "python",
                        "tests/backend/integration/privacy_restore_flow.py",
                        "verify",
                        timeout=120,
                    )
                    print(STACK.redact(output, values), end="", flush=True)
                    print(
                        compose(
                            "exec",
                            "-T",
                            "runner",
                            "python",
                            "tests/backend/integration/presentation_restore_flow.py",
                            "verify",
                            timeout=30,
                        ),
                        end="",
                        flush=True,
                    )
                    member_restore("verify")
                    management_restore("verify")
                if profile == "recovery":
                    ownership()
                    checkpoint = compose(
                        "exec",
                        "-T",
                        "postgres",
                        "psql",
                        "-U",
                        "fincopilot_admin",
                        "-d",
                        "fincopilot_demo",
                        "-XAtqc",
                        "SELECT version_num FROM app.alembic_version;",
                    ).strip()
                    if checkpoint != "p0cr_0006":
                        raise STACK.StackError("Refused: recovery source checkpoint mismatch.")
                    # Only this nonce-owned disposable PostgreSQL. No live DB/dump/shared volume.
                    compose(
                        "exec",
                        "-T",
                        "postgres",
                        "sh",
                        "-ec",
                        "umask 077; pg_dump -U fincopilot_admin -Fc -f /tmp/fincopilot-recovery.dump fincopilot_demo; chmod 600 /tmp/fincopilot-recovery.dump; createdb -U fincopilot_admin -O fincopilot_migrator fincopilot_restore; pg_restore -U fincopilot_admin --exit-on-error -d fincopilot_restore /tmp/fincopilot-recovery.dump",
                        timeout=60,
                    )
                    compose(
                        "exec",
                        "-T",
                        "postgres",
                        "psql",
                        "-U",
                        "fincopilot_admin",
                        "-d",
                        "postgres",
                        "-Xq",
                        "-v",
                        "ON_ERROR_STOP=1",
                        "-c",
                        "REVOKE ALL ON DATABASE fincopilot_restore FROM PUBLIC; GRANT CONNECT ON DATABASE fincopilot_restore TO fincopilot_app; "
                        "DO $$BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_analytics') THEN "
                        "GRANT CONNECT ON DATABASE fincopilot_restore TO fincopilot_analytics; END IF;END $$;",
                    )
                    output = compose(
                        "exec",
                        "-T",
                        "runner",
                        "python",
                        "tests/backend/integration/verify_restore.py",
                        timeout=60,
                    )
                    print(STACK.redact(output, values), end="", flush=True)
            print(
                "Stopping only the isolated test PostgreSQL for the database-loss scenario.",
                flush=True,
            )
            ownership()
            compose("stop", "--timeout", "15", "postgres", timeout=30)
            output = compose(
                "exec",
                "-T",
                "runner",
                "python",
                "tests/backend/integration/check_database_down.py",
                timeout=30,
            )
            print(STACK.redact(output, values), end="", flush=True)
        finally:
            if cleanup_backend_resources(
                storage, compose, ownership, original_failure=sys.exc_info()[0] is not None
            ):
                print(
                    "Removed only this run's test containers/network/data volume; live development services untouched.",
                    flush=True,
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--isolated-only",
        action="store_true",
        help="Generate test-only configuration without reading the live stack.",
    )
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument(
        "--task-checks",
        action="store_true",
        help="Exact manual/privacy/analytics scoped integration checks; requires --isolated-only.",
    )
    selection.add_argument(
        "--contribution-checks",
        action="store_true",
        help="Exact six contribution batch diagnostics only; requires --isolated-only; not full task evidence.",
    )
    selection.add_argument(
        "--migration-checks",
        action="store_true",
        help="Existing clean, upgrade/recovery and privacy-restore profiles only; requires --isolated-only.",
    )
    selection.add_argument(
        "--rebuild-checks",
        action="store_true",
        help="Exact event/rebuild diagnostics only; requires --isolated-only; not full task evidence.",
    )
    selection.add_argument(
        "--golden-checks",
        action="store_true",
        help="Exact 10000-record replay only; requires --isolated-only; not full regression evidence.",
    )
    selection.add_argument(
        "--quiltt-origin-checks",
        action="store_true",
        help="Focused Quiltt origin and connector SQL checks; requires --isolated-only; not full regression evidence.",
    )
    selection.add_argument(
        "--entry-checks",
        action="store_true",
        help="Exact published-brand and customer-enrollment SQL subset; requires --isolated-only; not full regression evidence.",
    )
    parser.add_argument(
        "--evidence-dir",
        type=Path,
        help="Opt-in successful sanitized JUnit exports to an existing private mode0700 directory.",
    )
    arguments = parser.parse_args()
    if arguments.task_checks and not arguments.isolated_only:
        parser.error("--task-checks requires --isolated-only")
    if arguments.migration_checks and not arguments.isolated_only:
        parser.error("--migration-checks requires --isolated-only")
    if arguments.contribution_checks and not arguments.isolated_only:
        parser.error("--contribution-checks requires --isolated-only")
    if arguments.rebuild_checks and not arguments.isolated_only:
        parser.error("--rebuild-checks requires --isolated-only")
    if arguments.quiltt_origin_checks and not arguments.isolated_only:
        parser.error("--quiltt-origin-checks requires --isolated-only")
    if arguments.golden_checks and not arguments.isolated_only:
        parser.error("--golden-checks requires --isolated-only")
    if arguments.entry_checks and not arguments.isolated_only:
        parser.error("--entry-checks requires --isolated-only")
    try:
        # Serialize image/tag and compact-VM resources across operator invocations.
        with (STACK.ROOT.parent / "deployment-records/backend-verification.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise STACK.StackError(
                    "Backend verification already running; wait for that run to finish."
                ) from None
            main(
                isolated_only=arguments.isolated_only,
                task_checks=arguments.task_checks,
                evidence_dir=arguments.evidence_dir,
                migration_checks=arguments.migration_checks,
                contribution_checks=arguments.contribution_checks,
                rebuild_checks=arguments.rebuild_checks,
                quiltt_origin_checks=arguments.quiltt_origin_checks,
                golden_checks=arguments.golden_checks,
                entry_checks=arguments.entry_checks,
            )
    except STACK.StackError as error:
        raise SystemExit(str(error))
    except Exception:
        raise SystemExit("Backend verification failed; sensitive diagnostics suppressed.") from None
