import os
from uuid import UUID

from fincopilot_api.worker.app import QUEUE, create_worker
from fincopilot_api.worker.contracts import WorkerConfig


def main() -> None:
    try:
        config = WorkerConfig(os.environ["FINCOPILOT_WORKER_BROKER_URL"],
            os.environ["FINCOPILOT_WORKER_DATABASE_URL"],
            UUID(os.environ["FINCOPILOT_WORKER_PRINCIPAL_ID"]),
            os.environ["FINCOPILOT_WORKER_INSTANCE_ID"])
    except (KeyError, ValueError):
        raise SystemExit("Worker configuration invalid; values suppressed") from None
    create_worker(config).start(["--quiet", "worker", "--loglevel=WARNING",
        "--queues=" + QUEUE, "--concurrency=1", "--without-gossip", "--without-mingle",
        "--without-heartbeat"])


if __name__ == "__main__":
    main()
