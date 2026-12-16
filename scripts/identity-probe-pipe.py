"""One private, serialized probe interpreter for an already attested API container.

The trusted parent supplies only its three static client sources at construction.
Request data is framed on stdin and can never select a command or supply source.
"""

import json
import os
import re
import selectors
import subprocess
import textwrap
import threading
import time

_LIMITS = {"admin": 16384, "credential": 32768, "contact": 16384}
_MAX_FRAME = 65536


class ProbePipeError(Exception):
    pass


def _source(scripts):
    if type(scripts) is not dict or scripts.keys() != _LIMITS.keys():
        raise ValueError
    functions = []
    for name in _LIMITS:
        body = scripts[name]
        if type(body) is not str or not body.strip():
            raise ValueError
        functions.append("def " + name + "():\n" + textwrap.indent(body, "    ") + "\n")
    return (
        "".join(functions)
        + r"""
import gc, io, json, sys
from contextlib import redirect_stdout

def serve(frame):
    sequence, name, payload = json.loads(frame)
    if type(sequence) is not int or type(payload) is not str:
        raise ValueError
    probe = {'admin':admin, 'credential':credential, 'contact':contact}[name]
    with io.StringIO(payload) as source, io.StringIO() as result:
        previous = sys.stdin
        try:
            sys.stdin = source
            with redirect_stdout(result):
                probe()
        finally:
            sys.stdin = previous
        value = result.getvalue()
        if len(value) > 32768 or type(json.loads(value)) is not dict:
            raise ValueError
        reply = json.dumps([sequence, value]).encode() + b'\n'
        if len(reply) > 65536:
            raise ValueError
        sys.stdout.buffer.write(reply)

try:
    if not __debug__:
        raise ValueError
    while True:
        line = sys.stdin.buffer.readline(65537)
        if not line:
            break
        if len(line) > 65536 or not line.endswith(b'\n'):
            raise ValueError
        serve(line)
        del line
        gc.collect()
except BaseException:
    raise SystemExit(1) from None
"""
    )


def _exchange(child, frame, deadline):
    with selectors.DefaultSelector() as selector:
        selector.register(child.stdin, selectors.EVENT_WRITE)
        rest = memoryview(frame)
        data = bytearray()
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not selector.select(remaining):
                raise TimeoutError
            if rest:
                count = os.write(child.stdin.fileno(), rest)
                if not count:
                    raise EOFError
                rest = rest[count:]
                if not rest:
                    selector.unregister(child.stdin)
                    selector.register(child.stdout, selectors.EVENT_READ)
            else:
                part = os.read(child.stdout.fileno(), min(8192, _MAX_FRAME + 1 - len(data)))
                if not part:
                    raise EOFError
                data.extend(part)
                if len(data) > _MAX_FRAME:
                    raise ValueError
                if b"\n" in part:
                    if not data.endswith(b"\n") or data.count(b"\n") != 1:
                        raise ValueError
                    return data


class ProbePipe:
    def __init__(self, container_id, scripts):
        self._lock = threading.Lock()
        self._child = None
        self._sequence = 0
        try:
            if not re.fullmatch("[0-9a-f]{64}", container_id):
                raise ValueError
            command = [
                "sudo",
                "-n",
                "docker",
                "--host",
                "unix:///var/run/docker.sock",
                "exec",
                "-i",
                "--user",
                "10001:10001",
                container_id,
                "python",
                "-u",
                "-c",
                _source(scripts),
            ]
            self._child = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                bufsize=0,
                env={"PATH": "/usr/local/bin:/usr/bin:/bin"},
            )
            os.set_blocking(self._child.stdin.fileno(), False)
            os.set_blocking(self._child.stdout.fileno(), False)
        except Exception:
            self.close()
            raise ProbePipeError("Private probe unavailable") from None

    def request(self, name, payload_str, timeout=20):
        with self._lock:
            try:
                if (
                    type(timeout) not in (int, float)
                    or not 0 < timeout <= 60
                    or self._child is None
                    or self._child.poll() is not None
                    or type(name) is not str
                    or type(payload_str) is not str
                    or len(payload_str.encode()) > _LIMITS[name]
                    or type(json.loads(payload_str)) is not dict
                ):
                    raise ValueError
                self._sequence += 1
                frame = json.dumps([self._sequence, name, payload_str]).encode() + b"\n"
                if len(frame) > _MAX_FRAME:
                    raise ValueError
                reply = _exchange(self._child, frame, time.monotonic() + timeout)
                sequence, value = json.loads(reply)
                if (
                    type(sequence) is not int
                    or sequence != self._sequence
                    or type(value) is not str
                    or len(value) > 32768
                    or type(json.loads(value)) is not dict
                    or self._child.poll() is not None
                ):
                    raise ValueError
                return value
            except Exception:
                self._close()
                raise ProbePipeError("Private probe failed") from None

    def _close(self):
        child, self._child = self._child, None
        if child is None:
            return
        try:
            child.stdin.close()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=3)
        except Exception:
            raise ProbePipeError("Private probe cleanup failed") from None
        finally:
            child.stdout.close()

    def close(self):
        with self._lock:
            self._close()
