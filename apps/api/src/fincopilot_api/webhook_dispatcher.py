"""Explicit one-shot recoverable dispatcher. Scheduling/enablement is operator-owned."""

import asyncio

from sqlalchemy.ext.asyncio import async_sessionmaker

from fincopilot_api.database import create_database
from fincopilot_api.providers.webhooks import WebhookFailure, WebhookGateway, load_webhook_config
from fincopilot_api.settings import load_settings
from fincopilot_api.worker.webhooks import (
    NotificationPublisher,
    create_notification_worker,
    load_worker_config,
)


async def dispatch() -> None:
    settings = load_settings()
    if settings.webhook_config_file is None:
        raise WebhookFailure(503)
    config = load_webhook_config(settings.webhook_config_file)
    worker_config = load_worker_config()
    if settings.instance_id != worker_config.instance_id or settings.app_env != "development":
        raise WebhookFailure(503)
    engine = create_database(settings)
    app = create_notification_worker(worker_config)
    try:
        gateway = WebhookGateway(async_sessionmaker(engine, expire_on_commit=False), config)
        publisher = NotificationPublisher(app)
        for endpoint in config.endpoints:
            await gateway.dispatch_once(endpoint, publisher)
    finally:
        app.close()
        await engine.dispose()


def main() -> None:
    try:
        asyncio.run(dispatch())
    except Exception:
        raise SystemExit("Notification dispatch failed; inspect scoped durable state") from None


if __name__ == "__main__":
    main()
