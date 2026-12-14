#!/usr/bin/env python3
"""Real PG/RabbitMQ workers on owned tmpfs resources; never reads live .env."""

import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
import secrets
import socket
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


def main(evidence_dir=None, task_checks=False):
    profile = "workers-task-checks" if task_checks else "workers"
    exporter = (
        EXPORT.EvidenceExport(STACK.ROOT, evidence_dir, (profile,))
        if evidence_dir is not None
        else None
    )
    nonce = secrets.token_hex(16)
    project = "fincopilot-p012-" + nonce[:12]
    values = {
        "APP_ENV": "development",
        "DATA_MODE": "synthetic",
        "FINCOPILOT_HOSTNAME": socket.gethostname(),
        "FINCOPILOT_INSTANCE_ID": nonce,
        **{key: secrets.token_hex(32) for key in STACK.PASSWORDS},
    }
    STACK.validate_values(values)
    values["FINCOPILOT_WORKER_PASSWORD"] = secrets.token_hex(32)
    values["FINCOPILOT_ANALYTICS_PASSWORD"] = secrets.token_hex(32)
    STACK.PASSWORDS = (
        *STACK.PASSWORDS,
        "FINCOPILOT_WORKER_PASSWORD",
        "FINCOPILOT_ANALYTICS_PASSWORD",
    )
    print("Building test-only image; shared application images untouched.", flush=True)
    STACK.docker(
        "build",
        "-f",
        "apps/api/Dockerfile",
        "--target",
        "test",
        "-t",
        "fincopilot-worker-test:dev",
        ".",
        values=values,
        timeout=1200,
    )
    base = STACK.ROOT / "infrastructure/compose"
    with tempfile.TemporaryDirectory(
        prefix="p012-test-", dir=STACK.ROOT.parent / "deployment-records"
    ) as private:
        env_file = Path(private) / ".env"
        fd = os.open(env_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as stream:
            stream.write("".join(k + "=" + v + "\n" for k, v in values.items()))
        image_override = Path(private) / "image.json"
        image_override.write_text(
            json.dumps({"services": {"runner": {"image": "fincopilot-worker-test:dev"}}})
        )
        STACK.docker(
            "compose",
            "--project-name",
            project,
            "--env-file",
            str(env_file),
            "-f",
            str(STACK.ROOT / "compose.yaml"),
            "--profile",
            "worker",
            "config",
            "--quiet",
            values=values,
        )

        def compose(*args, stdin=None, timeout=120):
            return STACK.docker(
                "compose",
                "--project-name",
                project,
                "--project-directory",
                str(base),
                "--env-file",
                str(env_file),
                "-f",
                str(base / "backend-test.yaml"),
                "-f",
                str(base / "workers-test.yaml"),
                "-f",
                str(image_override),
                *args,
                values=values,
                stdin=stdin,
                timeout=timeout,
            )

        def ownership():
            ids = STACK.docker(
                "ps",
                "-aq",
                "--filter",
                "label=com.docker.compose.project=" + project,
                values=values,
            ).split()
            for item in json.loads(STACK.docker("inspect", *ids, values=values)) if ids else []:
                if item["Config"]["Labels"].get("cv.fincopilot.test-run") != nonce:
                    raise STACK.StackError("Worker test ownership mismatch")
            networks = STACK.docker(
                "network", "ls", "--format", "{{.Name}}", values=values
            ).splitlines()
            if project + "_private" in networks:
                network = json.loads(
                    STACK.docker("network", "inspect", project + "_private", values=values)
                )[0]
                if (
                    network["Labels"].get("cv.fincopilot.test-run") != nonce
                    or not network["Internal"]
                ):
                    raise STACK.StackError("Worker test network mismatch")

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
        if existing or project + "_private" in networks:
            raise STACK.StackError("Worker test resources already exist")
        try:
            compose(
                "up",
                "-d",
                "--wait",
                "--wait-timeout",
                "150",
                "postgres",
                "redis",
                "rabbitmq",
                timeout=180,
            )
            ownership()
            sql = (
                "CREATE ROLE fincopilot_worker LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS NOINHERIT CONNECTION LIMIT 4 PASSWORD '"
                + values["FINCOPILOT_WORKER_PASSWORD"]
                + "';\n"
            )
            sql += "GRANT CONNECT ON DATABASE fincopilot_demo TO fincopilot_worker; GRANT USAGE ON SCHEMA infra TO fincopilot_worker; GRANT SELECT ON infra.environment_guard TO fincopilot_worker;\n"
            sql += (
                "CREATE ROLE fincopilot_analytics LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE "
                "NOREPLICATION NOBYPASSRLS NOINHERIT CONNECTION LIMIT 4 PASSWORD '"
                + values["FINCOPILOT_ANALYTICS_PASSWORD"]
                + "'; GRANT CONNECT ON DATABASE fincopilot_demo TO fincopilot_analytics; "
                "GRANT USAGE ON SCHEMA infra TO fincopilot_analytics; "
                "GRANT SELECT ON infra.environment_guard TO fincopilot_analytics;\n"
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
            ownership()
            hashes = {
                "fincopilot_api." + package + "." + path.stem: hashlib.sha256(
                    path.read_bytes()
                ).hexdigest()
                for package in ("worker", "telemetry")
                for path in (STACK.ROOT / "apps/api/src/fincopilot_api" / package).glob("*.py")
            }
            for name in (
                "initial_sync",
                "incremental_sync",
                "reconciliation",
                "balance_sync",
                "enrichment",
                "taxonomy",
                "attribution",
                "domain_events",
                "analytics_invalidation",
                "analytics_rebuild",
                "analytics_job_authority",
                "analytics_job_runner",
                "analytics_read_context",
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
                "data_quality",
                "analytics_scope",
                "economic_relationships",
                "analytics_history",
                "analytics_readiness",
                "transfer_matching",
                "economic_contributions",
                "spending_analytics",
                "income_cashflow",
                "balance_analytics",
                "period_trends",
                "recurring_series",
                "planning_inputs",
                "insight_rules",
                "presentation",
                "presentation_routes",
                "synthetic.service",
                "finance",
                "providers.quiltt",
                "providers.normalization",
                "providers.sync_pages",
                "providers.sync_runtime",
                "providers.mock_history",
                "providers.mock",
            ):
                path = STACK.ROOT / "apps/api/src/fincopilot_api" / (name.replace(".", "/") + ".py")
                hashes["fincopilot_api." + name] = hashlib.sha256(path.read_bytes()).hexdigest()
            hashes["fincopilot_financial_domain.taxonomy"] = hashlib.sha256(
                (
                    STACK.ROOT
                    / "packages/financial-domain/src/fincopilot_financial_domain/taxonomy.py"
                ).read_bytes()
            ).hexdigest()
            hashes["fincopilot_financial_domain.attribution"] = hashlib.sha256(
                (
                    STACK.ROOT
                    / "packages/financial-domain/src/fincopilot_financial_domain/attribution.py"
                ).read_bytes()
            ).hexdigest()
            hashes["fincopilot_financial_domain.quality"] = hashlib.sha256(
                (
                    STACK.ROOT
                    / "packages/financial-domain/src/fincopilot_financial_domain/quality.py"
                ).read_bytes()
            ).hexdigest()
            hashes["fincopilot_financial_domain.history_coverage"] = hashlib.sha256(
                (
                    STACK.ROOT
                    / "packages/financial-domain/src/fincopilot_financial_domain/history_coverage.py"
                ).read_bytes()
            ).hexdigest()
            hashes["fincopilot_financial_domain.metric_readiness"] = hashlib.sha256(
                (
                    STACK.ROOT
                    / "packages/financial-domain/src/fincopilot_financial_domain/metric_readiness.py"
                ).read_bytes()
            ).hexdigest()
            hashes["fincopilot_financial_domain.transfer_matching"] = hashlib.sha256(
                (
                    STACK.ROOT
                    / "packages/financial-domain/src/fincopilot_financial_domain/transfer_matching.py"
                ).read_bytes()
            ).hexdigest()
            for name in (
                "economic_contributions",
                "spending_analytics",
                "income_cashflow",
                "balance_analytics",
                "period_trends",
                "recurring_series",
                "planning_inputs",
                "insight_rules",
            ):
                hashes["fincopilot_financial_domain." + name] = hashlib.sha256(
                    (
                        STACK.ROOT
                        / "packages/financial-domain/src/fincopilot_financial_domain"
                        / (name + ".py")
                    ).read_bytes()
                ).hexdigest()
            audit = (
                "import importlib.util,hashlib,json; from pathlib import Path; expected=json.loads("
                + repr(json.dumps(hashes))
                + "); assert all(hashlib.sha256(Path(importlib.util.find_spec(name).origin).read_bytes()).hexdigest()==digest for name,digest in expected.items()); print('PASS installed worker and telemetry source matches validation checkout')"
            )
            test_hashes = {
                name: hashlib.sha256((STACK.ROOT / name).read_bytes()).hexdigest()
                for name in (
                    "tests/backend/integration/test_analytics_jobs.py",
                    "tests/backend/integration/test_analytics_jobs_workers.py",
                    "tests/backend/integration/test_phase2_privacy_lifecycle.py",
                    "tests/backend/integration/test_tenant_member_management.py",
                    "tests/backend/integration/test_platform_management.py",
                    "tests/backend/integration/financial_fixture.py",
                )
            }
            audit += (
                "; test_expected=json.loads("
                + repr(json.dumps(test_hashes))
                + "); assert all(hashlib.sha256(Path('/app',name).read_bytes()).hexdigest()==digest for name,digest in test_expected.items()); print('PASS analytics job test source matches validation checkout')"
            )
            print(
                compose("exec", "-T", "runner", "python", "-c", audit),
                end="",
                flush=True,
            )
            command = [
                "python",
                "-m",
                "pytest",
                "-q",
                "--tb=short",
                "--maxfail=0" if task_checks else "--maxfail=1",
                "-p",
                "no:cacheprovider",
                "--junitxml=/tmp/ci-pytest.xml",
                "tests/backend/integration",
                # Mandatory exact10k DB profile is executed by verify-backend;
                # keep actual broker evidence exhaustive for the other cases.
                "--ignore=tests/backend/integration/test_mock_golden.py",
            ]
            if task_checks:
                command = command[: command.index("tests/backend/integration")] + [
                    "tests/backend/integration/test_manual_import.py",
                    "tests/backend/integration/test_domain_events.py",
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
                    "tests/backend/integration/test_analytics_jobs_workers.py",
                    "tests/backend/integration/test_analytics_authority.py",
                    "tests/backend/integration/test_contribution_source.py",
                    "tests/backend/integration/test_analytics_lifecycle_http.py",
                    "tests/backend/integration/test_analytics_lifecycle_decisions_http.py",
                    "tests/backend/integration/test_staff_analysis.py",
                    "tests/backend/integration/test_attribution.py",
                    "tests/backend/integration/test_data_quality.py",
                    "tests/backend/integration/test_initial_sync.py",
                    "tests/backend/integration/test_incremental_sync.py",
                    "tests/backend/integration/test_reconciliation.py",
                    "tests/backend/integration/test_privacy_lifecycle.py",
                    "tests/backend/integration/test_phase2_privacy_lifecycle.py",
                    "tests/backend/integration/test_tenant_member_management.py",
                    "tests/backend/integration/test_platform_management.py",
                    # This deliberate authority-rollback fault must run last.
                    "tests/backend/integration/p125_privacy_cases.py",
                ]
            runner = r"""import json,os,re,subprocess,sys
from pathlib import Path
process=subprocess.Popen(COMMAND,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1,env={**os.environ,**EXTRA_ENV})
output=[]
for line in process.stdout:
 output.append(line)
 progress=re.fullmatch(r'[.sFExX]+\s+\[\s*([0-9]{1,3})%\]\s*',line)
 if progress and 0<=int(progress[1])<=100:
  Path('/tmp/ci-progress.json').write_text(json.dumps({'percent':int(progress[1])}))
code=process.wait()
(sys.stderr if code else sys.stdout).write(''.join(output))
sys.exit(code)
""".replace("COMMAND", repr(command)).replace(
                "EXTRA_ENV",
                repr({"FINCOPILOT_P125_PROFILE": "privacy"} if task_checks else {}),
            )
            print(
                "Running actual PostgreSQL and broker/worker failure scenarios.",
                flush=True,
            )
            # Full Phase0 integration now includes six maximum-history demos,
            # consent races and real worker failures; per-SQL/task limits stay fixed.
            print(
                STACK.redact(
                    # The scoped profile now adds31 actual SQL cases and one
                    # worker-process case. R8's432 cases took1273.69s; the new
                    # diagnostic grew from180.35s to342.31s. Bound the aggregate
                    # suite at30min; individual SQL/task/retry limits stay fixed.
                    compose("exec", "-T", "runner", "python", "-c", runner, timeout=1800),
                    values,
                ),
                end="",
                flush=True,
            )
            print(
                STACK.redact(
                    compose(
                        "exec",
                        "-T",
                        "runner",
                        "python",
                        "/app/scripts/ci-pytest-evidence.py",
                        "--profile",
                        profile,
                        "--report",
                        "/tmp/ci-pytest.xml",
                        timeout=30,
                    ),
                    values,
                ),
                end="",
                flush=True,
            )
            if exporter is not None:
                exporter.from_runner(compose, profile)
        except STACK.StackError:
            # Retain closed failure evidence before removing the owned runner.
            # No raw XML, exception messages, financial values or SQL parameters.
            summary = r"""import json,re,xml.etree.ElementTree as E
rows=[]
tables={'transactions','transaction_versions','economic_relationships','tenants','tenant_memberships','workspaces','memberships','consents','tenant_settings'}
for case in E.parse('/tmp/ci-pytest.xml').getroot().iter('testcase'):
 failure=case.find('failure')
 if failure is None: failure=case.find('error')
 if failure is None: continue
 detail=''.join(failure.itertext());name=case.get('name','');state=[]
 for raw in re.findall(r'P221_REFERENCE_FAILURE_STATE (\{[^\n]{0,5000}\})',detail)[-1:]:
  try:
   value=json.loads(raw)
   if value=={'status':'unavailable'}: state.append(value);continue
   assert set(value)=={'status','tables'} and value['status']=='available' and len(value['tables'])==9
   assert {item['table'] for item in value['tables']}==tables
   assert all(set(item)=={'table','n_live_tup','n_dead_tup','n_mod_since_analyze','relation_bytes'} and all(type(item[key]) is int and 0<=item[key]<2**64 for key in item if key!='table') for item in value['tables'])
   state.append(value)
  except Exception: pass
 rows.append({'case':name if re.fullmatch(r'[a-zA-Z0-9_\[\]-]{1,180}',name) else 'parameterized',
 'database_classes':sorted(set(re.findall(r'psycopg\.errors\.([A-Za-z]+)',detail))),
 'functions':re.findall(r'PL/pgSQL function ([A-Za-z0-9_.]+)\([^\n]*?\) line ([0-9]+)',detail),
 'locations':re.findall(r'(test_[a-z_0-9]+\.py):([0-9]+):',detail)[-4:],
 'job_exception':re.findall(r'"exception": "([A-Za-z_]{1,80})"',detail)[-1:],
 'job_sqlstate':re.findall(r'"sqlstate": "(unknown|[A-Z0-9]{5})"',detail)[-1:],
 'job_functions':re.findall(r'"functions": (\[(?:"[A-Za-z_][A-Za-z0-9_.]{0,100}"(?:, )?){0,8}\])',detail)[-1:],
 'job_operations':re.findall(r'"operations": (\[(?:"[a-z_]{1,100}"(?:, )?){0,8}\])',detail)[-1:],
 'reference':re.findall(r'Legacy reference SQLSTATE=([A-Z0-9]{5}) functions=([A-Za-z0-9_.,]{0,800}) selected_count=([0-9]{1,4}) reference_elapsed_ms=([0-9]{1,8})',detail)[-1:],
 'reference_state':state})
print('Closed worker failure detail: '+json.dumps({'failure_count':len(rows),'cases':rows[:50]}))
"""
            try:
                print(
                    compose("exec", "-T", "runner", "python", "-c", summary, timeout=10),
                    end="",
                    flush=True,
                )
            except Exception:
                print("Closed worker failure detail unavailable", flush=True)
            try:
                diagnostics = compose("logs", "--no-color", "--tail", "60", "rabbitmq", timeout=20)
                print(STACK.redact(diagnostics[-12000:], values), end="", flush=True)
            except STACK.StackError:
                pass
            raise
        finally:
            ownership()
            compose("down", "--timeout", "15", timeout=60)
            if STACK.docker(
                "ps",
                "-aq",
                "--filter",
                "label=com.docker.compose.project=" + project,
                values=values,
            ).strip():
                raise STACK.StackError("Worker test cleanup incomplete")
            print(
                "Removed only nonce-owned worker test resources; live review stack untouched.",
                flush=True,
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--evidence-dir",
        type=Path,
        help="Opt-in successful sanitized JUnit export to an existing private mode0700 directory.",
    )
    parser.add_argument(
        "--task-checks",
        action="store_true",
        help="Run exact analytics/attribution/sync/privacy cases on the same owned real PG/broker; no load profiles.",
    )
    arguments = parser.parse_args()
    try:
        with (STACK.ROOT.parent / "deployment-records/backend-verification.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise STACK.StackError("Another backend verification owns the compact VM") from None
            main(evidence_dir=arguments.evidence_dir, task_checks=arguments.task_checks)
    except STACK.StackError as error:
        raise SystemExit(str(error)) from None
    except Exception:
        raise SystemExit("Worker verification failed; sensitive diagnostics suppressed") from None
