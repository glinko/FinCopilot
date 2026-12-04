import json
import logging
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from fincopilot_api.app import create_app
from fincopilot_api.settings import load_settings
from fincopilot_api.telemetry.events import SafeJsonFormatter, trace_key
from fincopilot_api.telemetry.server import MetricsConfig
from fincopilot_api.worker.app import publish
from prometheus_client.parser import text_string_to_metric_families
from sqlalchemy import text
from test_finance import ledger as ledger
from test_workers import service as service
from test_workers import until

pytestmark = pytest.mark.integration


def scrape():
    with urllib.request.urlopen('http://127.0.0.1:9101/metrics', timeout=2) as response:
        return response.read().decode()


def contains(fragment):
    try:
        return fragment in scrape()
    except urllib.error.URLError:
        return False


def test_actual_api_to_prefork_worker_correlation_and_private_metrics(service, migration_engine, tmp_path, caplog):
    _, envelope, producer, start, stop, count, _ = service
    caplog.set_level(logging.INFO)
    process, _ = start('runtime')
    until(lambda: contains('dependency="worker",service="worker"} 1.0'))
    api = create_app(load_settings(), MetricsConfig(True, '127.0.0.1', 0))

    @api.post('/_test/scoped-demo')
    async def queue_demo():
        publish(producer, envelope)
        return {'queued': True}

    with TestClient(api) as client:
        response = client.post('/_test/scoped-demo?token=synthetic-private-token',
            headers={'X-Request-ID': str(uuid4()), 'Authorization': 'Bearer synthetic-private-token'})
        assert response.status_code == 200
        request_id = response.headers['x-request-id']
        until(lambda: count() == 1)
        with migration_engine.connect() as db:
            stored = db.execute(text('SELECT correlation_id FROM worker.executions WHERE tenant_id=:tenant AND scope_ref=:scope'),
                {'tenant': envelope.tenant_id, 'scope': envelope.scope_ref}).scalar_one()
        assert str(stored) == request_id
        key = trace_key(UUID(request_id))
        until(lambda: contains('operation="task",outcome="success",service="worker"} 1.0'))
        worker_metrics = scrape()
        view = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[3]/'scripts/telemetry-view.py'),
            '--api', f'http://127.0.0.1:{api.state.metrics_server.server.server_port}/metrics',
            '--worker', 'http://127.0.0.1:9101/metrics'], capture_output=True, text=True, timeout=10, check=True)
        status = json.loads(view.stdout)
        assert status['api']['reachable'] and status['worker']['reachable']
        assert status['worker']['observed_attempts'] == 1
        labels = [sample.labels for family in text_string_to_metric_families(worker_metrics) for sample in family.samples]
        assert all(set(item) <= {'service','operation','outcome','dependency','queue','le'} for item in labels)
        for forbidden in (str(envelope.tenant_id), str(envelope.scope_ref), str(envelope.operation_id), request_id, key,
                          'synthetic-private-token', 'pid='):
            assert forbidden not in worker_metrics
        assert client.get('/metrics').status_code == 404
        formatter = SafeJsonFormatter('api')
        api_events = [json.loads(formatter.format(record)) for record in caplog.records]
        assert any(row['operation'] == 'task_publish' and row['correlation_id'] == key for row in api_events)
        until(lambda: any(key in path.read_text() for path in tmp_path.glob('*.log')))
        worker_events = [json.loads(line) for path in tmp_path.glob('*.log') for line in path.read_text().splitlines() if line.startswith('{')]
        assert any(row['operation'] == 'task' and row['correlation_id'] == key and row['request_id'] is None for row in worker_events)
    stop(process)
    with pytest.raises(urllib.error.URLError):
        scrape()


def test_duplicate_delivery_prefork_metrics_are_attempts_not_financial_effects(service):
    _, envelope, producer, start, _, count, _ = service
    start('runtime')
    until(lambda: contains('dependency="worker",service="worker"} 1.0'))
    publish(producer, envelope)
    publish(producer, envelope)
    until(lambda: contains('operation="task",outcome="duplicate",service="worker"} 1.0'))
    assert count() == 1
    assert 'operation="task",outcome="success",service="worker"} 1.0' in scrape()
