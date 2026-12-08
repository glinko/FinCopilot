import asyncio
import importlib.util
import json
import logging
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from uuid import UUID, uuid4

import httpx2 as httpx
import pytest
import yaml
from fastapi.testclient import TestClient
from fincopilot_api.app import create_app, openapi_document
from fincopilot_api.telemetry.events import CURRENT, SafeJsonFormatter, emit, span, trace_key
from fincopilot_api.telemetry.metrics import Telemetry
from fincopilot_api.telemetry.server import MetricsConfig, MetricsServer


def formatted(caplog):
    formatter = SafeJsonFormatter("api")
    return [json.loads(formatter.format(record)) for record in caplog.records]


def test_untrusted_library_messages_names_extras_and_tracebacks_are_ignored():
    secret = "synthetic-secret-bank-payload"
    record = logging.LogRecord(secret, logging.ERROR, secret, 10, secret + " %s", (secret,), None)
    record.user_id = secret
    record.safe_code = secret
    try:
        raise ValueError(secret)
    except ValueError:
        record.exc_info = sys.exc_info()
        value = SafeJsonFormatter("api").format(record)
    assert secret not in value
    event = json.loads(value)
    assert set(event) == {
        "timestamp",
        "service",
        "severity",
        "operation",
        "error_code",
        "outcome",
        "request_id",
        "correlation_id",
        "span_id",
    }
    assert event["error_code"] == "internal_event" and event["correlation_id"] is None


def test_context_is_snapshotted_and_reset_after_exception(caplog):
    caplog.set_level(logging.INFO)
    t, correlation = Telemetry("api"), uuid4()
    with pytest.raises(RuntimeError):
        with span(t, correlation, correlation):
            emit("api", "request")
            raise RuntimeError("synthetic-private")
    assert CURRENT.get() is None
    emit("api", "collector")
    rows = formatted(caplog)
    assert rows[-2]["correlation_id"] == trace_key(correlation)
    assert rows[-2]["request_id"] == str(correlation)
    assert rows[-1]["correlation_id"] is None
    assert str(correlation) not in rows[-2]["correlation_id"]


async def test_concurrent_requests_have_independent_server_context(settings, caplog):
    caplog.set_level(logging.INFO)
    app = create_app(settings)

    @app.get("/_test/concurrent")
    async def endpoint():
        await asyncio.sleep(0.005)
        return {"ok": True}

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://unit"
    ) as client:
        responses = await asyncio.gather(
            *[
                client.get(
                    "/_test/concurrent",
                    headers={
                        "X-Request-ID": "synthetic-private",
                        "Authorization": "Bearer synthetic-secret",
                    },
                )
                for _ in range(10)
            ]
        )
    request_ids = {r.headers["x-request-id"] for r in responses}
    assert len(request_ids) == 10 and CURRENT.get() is None
    rows = [r for r in formatted(caplog) if r["operation"] == "request"]
    assert {r["request_id"] for r in rows} == request_ids
    assert {r["correlation_id"] for r in rows} == {trace_key(UUID(i)) for i in request_ids}
    assert "synthetic-private" not in json.dumps(rows) and "synthetic-secret" not in json.dumps(
        rows
    )


def test_metric_cardinality_stays_constant_for_many_caller_ids(settings):
    app = create_app(settings)

    def keys():
        return {
            (sample.name, tuple(sorted(sample.labels.items())))
            for family in app.state.telemetry.registry.collect()
            for sample in family.samples
        }

    with TestClient(app) as client:
        client.get("/not-found/initial")
        initial = keys()
        identifiers = [str(uuid4()) for _ in range(50)]
        for identifier in identifiers:
            client.get(
                "/not-found/" + identifier + "?merchant=" + identifier,
                headers={"X-Request-ID": identifier},
            )
        assert keys() == initial
        text = app.state.telemetry.render().decode()
        assert not any(identifier in text for identifier in identifiers)
        assert all(
            set(sample.labels) <= {"service", "operation", "outcome", "dependency", "queue", "le"}
            for family in app.state.telemetry.registry.collect()
            for sample in family.samples
        )
        assert "python_info" not in text and "process_" not in text


def test_metrics_reject_unbounded_labels_and_invalid_observations():
    t = Telemetry("api")
    for operation, outcome, duration in [
        ("private-user", "success", 1),
        ("request", "merchant", 1),
        ("request", "success", float("nan")),
    ]:
        with pytest.raises(ValueError):
            t.observe(operation, outcome, duration)
    with pytest.raises(ValueError):
        t.health("private-account", 1)
    with pytest.raises(ValueError):
        t.queue("private-tenant", 0)


def test_private_listener_separate_from_api_and_sanitizes_failure(settings, monkeypatch, caplog):
    app = create_app(settings, MetricsConfig(True, "127.0.0.1", 0))
    with TestClient(app) as client:
        client.get("/health")
        assert client.get("/metrics").status_code == 404
        server = app.state.metrics_server.server
        url = f"http://127.0.0.1:{server.server_port}/metrics"
        content = urllib.request.urlopen(url, timeout=2).read().decode()
        assert "fincopilot_operations_total" in content
        assert "/metrics" not in openapi_document()["paths"]
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(url + "?secret=synthetic-private", timeout=2)
        assert error.value.code == 404

        def fail():
            raise RuntimeError("synthetic-private-bank-transaction")

        monkeypatch.setattr(app.state.telemetry.registry, "collect", fail)
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(url, timeout=2)
        assert error.value.code == 503
    assert "synthetic-private" not in json.dumps(formatted(caplog))
    with pytest.raises(urllib.error.URLError):
        urllib.request.urlopen(url, timeout=1)


def test_no_external_exporter_and_disabled_listener(monkeypatch):
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "https://synthetic-private.invalid")
    t = Telemetry("api")
    server = MetricsServer(t, MetricsConfig())
    server.start()
    assert server.server is None
    server.close()
    for changes in [{"bind": "8.8.8.8"}, {"port": -1}, {"port": True}, {"enabled": "true"}]:
        with pytest.raises(ValueError):
            MetricsConfig(**changes)


def test_local_view_rejects_external_urls_without_network_and_collects_private_metrics(monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "telemetry_view", Path(__file__).resolve().parents[3] / "scripts/telemetry-view.py"
    )
    view = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(view)
    calls = []

    def unexpected(*args, **kwargs):
        calls.append(True)
        raise AssertionError("Network must not be called")

    with monkeypatch.context() as patch:
        patch.setattr(view.urllib.request, "build_opener", unexpected)
        for url in [
            "https://127.0.0.1:19001/metrics",
            "http://example.com:9001/metrics",
            "http://secret@127.0.0.1:19001/metrics",
            "http://127.0.0.1:19001/metrics?secret=x",
            "http://127.0.0.1:19001/metrics#private",
            "http://127.0.0.1:19001/private",
        ]:
            result = view.read(url)
            assert result["reachable"] is False and result["observed_attempts"] is None
    assert not calls
    telemetry = Telemetry("api")
    telemetry.observe("request", "success", 0.25)
    server = MetricsServer(telemetry, MetricsConfig(True, "127.0.0.1", 0))
    server.start()
    try:
        result = view.read(f"http://127.0.0.1:{server.server.server_port}/metrics")
        assert result["reachable"] and result["observed_attempts"] == 1
        assert result["mean_duration_seconds"] == 0.25 and result["health"]["database"] == -1
    finally:
        server.close()


def test_failed_collector_cannot_change_business_response(settings, monkeypatch, caplog):
    app = create_app(settings)

    def fail(*args):
        raise RuntimeError("synthetic-secret-and-transaction-12345")

    monkeypatch.setattr(app.state.telemetry.operations, "labels", fail)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
    assert "synthetic-secret-and-transaction" not in json.dumps(formatted(caplog))


def test_monitoring_configs_have_only_private_fixed_targets_and_no_host_metrics_port():
    root = Path(__file__).resolve().parents[3]
    compose = yaml.safe_load((root / "compose.yaml").read_text())
    assert compose["networks"]["private"]["internal"]
    for name in ("api", "worker"):
        service = compose["services"][name]
        assert service["networks"] == ["private"]
        assert not service.get("ports")
    monitoring = root / "infrastructure/monitoring"
    collector = yaml.safe_load((monitoring / "prometheus.yaml").read_text())
    assert {
        target
        for job in collector["scrape_configs"]
        for group in job["static_configs"]
        for target in group["targets"]
    } == {"api:9001", "worker:9001"}
    assert "remote_write" not in collector and "remote_read" not in collector
    alerts = yaml.safe_load((monitoring / "alerts.yaml").read_text())
    assert {rule["alert"] for rule in alerts["groups"][0]["rules"]} == {
        "FinCopilotTargetUnavailable",
        "FinCopilotDependencyUnavailable",
        "FinCopilotReadinessStale",
        "FinCopilotWorkerBacklog",
        "FinCopilotRecurringTaskFailure",
        "FinCopilotProviderBudgetReached",
        "FinCopilotProviderRecurringFailure",
        "FinCopilotPrivacyQueueUnconsumed",
        "FinCopilotUnscopedFinancialAttempt",
    }
    dashboard = json.loads((monitoring / "grafana-dashboard.json").read_text())
    assert {p["id"] for p in dashboard["panels"]} == set(range(1, 13)) and not dashboard[
        "templating"
    ]["list"]


def test_readiness_telemetry_distinguishes_unknown_and_failure(settings, monkeypatch):
    app = create_app(settings)
    assert 'dependency="database",service="api"} -1.0' in app.state.telemetry.render().decode()

    async def down(*args):
        raise RuntimeError("synthetic-private-database")

    monkeypatch.setattr("fincopilot_api.routes.database_ready", down)
    with TestClient(app) as client:
        response = client.get("/ready")
        assert response.status_code == 503
        assert 'dependency="database",service="api"} 0.0' in app.state.telemetry.render().decode()
        assert client.get("/health").status_code == 200


@pytest.mark.skipif(sys.platform != "linux", reason="Actual prefork storage uses Linux-owned tmpfs")
def test_multiprocess_counter_aggregation_and_safe_directory_ownership(tmp_path):
    path = tmp_path / "metrics"
    code = """
import os,subprocess,sys
from pathlib import Path
from fincopilot_api.telemetry.server import MultiprocessOwner
from fincopilot_api.telemetry.metrics import Telemetry
from prometheus_client import CollectorRegistry,generate_latest,multiprocess
owner=MultiprocessOwner(Path(os.environ['PROMETHEUS_MULTIPROC_DIR']))
t=Telemetry('worker'); t.observe('task','success',.1)
child="from fincopilot_api.telemetry.metrics import Telemetry; t=Telemetry('worker'); t.observe('task','success',.2)"
subprocess.run([sys.executable,'-c',child],check=True)
registry=CollectorRegistry(); multiprocess.MultiProcessCollector(registry)
data=generate_latest(registry).decode()
assert 'outcome="success",service="worker"} 2.0' in data
assert 'pid=' not in data
unexpected=Path(os.environ['PROMETHEUS_MULTIPROC_DIR']).with_name('unexpected')
unexpected.mkdir(mode=0o700); (unexpected/'do-not-delete.txt').write_text('private')
try: MultiprocessOwner(unexpected)
except ValueError: pass
else: raise AssertionError('Unknown files were accepted')
assert (unexpected/'do-not-delete.txt').read_text()=='private'
linked=unexpected.with_name('linked'); linked.symlink_to(unexpected, target_is_directory=True)
try: MultiprocessOwner(linked)
except ValueError: pass
else: raise AssertionError('Linked directory was accepted')
try: MultiprocessOwner(Path(os.environ['PROMETHEUS_MULTIPROC_DIR']))
except ValueError: pass
else: raise AssertionError('Concurrent parent acquired directory')
print('PASS actual multiprocess metrics; exclusive owner; no pid labels')
"""
    result = subprocess.run(
        [sys.executable, "-c", code],
        env={**os.environ, "PROMETHEUS_MULTIPROC_DIR": str(path)},
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0, result.stderr
