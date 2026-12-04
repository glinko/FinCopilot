"""Test-only process: inject loss after real commit, before Celery acknowledges.

This file is copied only into the Docker test target, never runtime images.
"""
import os
import signal
from pathlib import Path
from uuid import UUID

from fincopilot_api.worker import app as transport
from fincopilot_api.worker.contracts import WorkerConfig
from fincopilot_api.worker.store import TransientFailure

config = WorkerConfig(os.environ["FINCOPILOT_WORKER_BROKER_URL"],
    os.environ["FINCOPILOT_WORKER_DATABASE_URL"],
    UUID(os.environ["FINCOPILOT_WORKER_PRINCIPAL_ID"]),
    os.environ["FINCOPILOT_WORKER_INSTANCE_ID"])
original = transport.execute
marker = Path(os.environ["P012_TEST_MARKER"])
mode = os.environ.get("P012_TEST_MODE", "normal")


def observed(*args, **kwargs):
    try:
        result = original(*args, **kwargs)
    except TransientFailure:
        marker.with_suffix('.retry').touch()
        raise
    if mode == "crash" and result == "completed":
        try:
            descriptor = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            pass
        else:
            os.close(descriptor)
            os.kill(os.getpid(), signal.SIGKILL)
    if result == "duplicate":
        marker.with_suffix('.duplicate').touch()
    return result


transport.execute = observed
transport.create_worker(config, telemetry_runtime=True).start(["--quiet", "worker", "--loglevel=INFO",
    "--queues="+transport.QUEUE, "--concurrency=1", "--without-gossip",
    "--without-mingle", "--without-heartbeat"])
