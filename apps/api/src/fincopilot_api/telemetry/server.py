import os
import re
import stat
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, generate_latest, multiprocess

from fincopilot_api.telemetry.events import emit
from fincopilot_api.telemetry.metrics import Telemetry


@dataclass(frozen=True)
class MetricsConfig:
    enabled: bool = False
    bind: str = "127.0.0.1"
    port: int = 9001
    directory: Path | None = None

    def __post_init__(self) -> None:
        if type(self.enabled) is not bool or self.bind not in {"127.0.0.1", "0.0.0.0"} or type(self.port) is not int or not 0 <= self.port <= 65535:
            raise ValueError("Metrics configuration invalid; values suppressed")

    @classmethod
    def environment(cls) -> "MetricsConfig":
        try:
            enabled = os.environ.get("FINCOPILOT_METRICS_ENABLED", "0")
            if enabled not in {"0", "1"}:
                raise ValueError
            directory = os.environ.get("PROMETHEUS_MULTIPROC_DIR")
            return cls(enabled == "1", os.environ.get("FINCOPILOT_METRICS_BIND", "127.0.0.1"),
                int(os.environ.get("FINCOPILOT_METRICS_PORT", "9001")), Path(directory) if directory else None)
        except (ValueError, TypeError):
            raise ValueError("Metrics configuration invalid; values suppressed") from None


class MultiprocessOwner:
    """Own one ephemeral directory for one worker parent; never blind rm -r."""
    def __init__(self, path: Path):
        import fcntl
        if not path.is_absolute() or not str(path).startswith("/tmp/") or path.resolve() != path:
            raise ValueError("Private metrics directory required")
        path.mkdir(mode=0o700, parents=False, exist_ok=True)
        info = path.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
            raise ValueError("Private metrics directory required")
        fd = os.open(path/'.owner.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        self.lock = os.fdopen(fd, 'a')
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            for item in path.iterdir():
                if item.name == '.owner.lock':
                    continue
                info = item.lstat()
                if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                        or not re.fullmatch(r"(?:counter|histogram|gauge_[a-z]+)_\d+\.db", item.name)):
                    raise ValueError("Unexpected metrics artifact; cleanup refused")
            for item in path.glob('*.db'):
                item.unlink()
        except Exception:
            self.lock.close()
            raise ValueError("Metrics directory unavailable; cleanup refused") from None


class MetricsServer:
    def __init__(self, telemetry: Telemetry, config: MetricsConfig, poll: Callable[[], None] | None = None):
        self.telemetry, self.config, self.poll = telemetry, config, poll
        self.stop_event = threading.Event()
        self.server: HTTPServer | None = None
        self.threads: list[threading.Thread] = []

    def start(self) -> None:
        if not self.config.enabled:
            return
        registry = self.telemetry.registry
        if self.config.directory is not None:
            registry = CollectorRegistry()
            multiprocess.MultiProcessCollector(registry, path=str(self.config.directory))  # type: ignore[no-untyped-call]
        telemetry = self.telemetry

        class Handler(BaseHTTPRequestHandler):
            def setup(self) -> None:
                super().setup()
                self.connection.settimeout(2)

            def log_message(self, format: str, *args: Any) -> None:
                pass  # No IP/path/query/header capture by the private listener.

            def do_GET(self) -> None:
                if self.path != '/metrics':
                    self.send_response(404)
                    self.end_headers()
                    return
                try:
                    data = generate_latest(registry)
                    if len(data) > 1048576:
                        raise ValueError
                except Exception:
                    emit(telemetry.service, 'collector', 'collector_unavailable', 'server_error')
                    self.send_response(503)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header('Content-Type', CONTENT_TYPE_LATEST)
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_POST(self) -> None:
                self.send_response(405)
                self.end_headers()

        class PrivateServer(HTTPServer):
            def handle_error(self, request: Any, client_address: Any) -> None:
                emit(telemetry.service, 'collector', 'collector_unavailable', 'server_error')

        self.server = PrivateServer((self.config.bind, self.config.port), Handler)
        self.threads.append(threading.Thread(target=self.server.serve_forever,
                                            kwargs={'poll_interval': .2}, daemon=True))

        def heartbeat() -> None:
            tick = 0
            while not self.stop_event.is_set():
                try:
                    telemetry.heartbeat.labels(telemetry.service).set(time.time())
                    if self.poll and tick % 5 == 0:
                        self.poll()
                except Exception:
                    emit(telemetry.service, 'collector', 'collector_unavailable', 'server_error')
                tick += 1
                self.stop_event.wait(1)

        self.threads.append(threading.Thread(target=heartbeat, daemon=True))
        for thread in self.threads:
            thread.start()

    def close(self) -> None:
        self.stop_event.set()
        if self.server:
            self.server.shutdown()
            self.server.server_close()
        for thread in self.threads:
            thread.join(timeout=2)
