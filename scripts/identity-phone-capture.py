"""One isolated P2-43 synthetic tenant. This inbox cannot verify or issue challenges."""

import asyncio
import hmac
import ipaddress
import json
import os
import re
import socket
import sys
import time

PURPOSES = ("signup", "login", "change", "recovery", "notice")
LOCAL = ("127.0.0.1", 2527)
NETWORKS = tuple(ipaddress.ip_network(x) for x in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
DENIED = {"ok": False}


def require(condition):
    if not condition:
        raise ValueError("Private capture unavailable")


def decode(raw):
    def unique(pairs):
        data = dict(pairs)
        require(len(data) == len(pairs))
        return data

    require(0 < len(raw) <= 4096)
    data = json.loads(raw.decode("ascii"), object_pairs_hook=unique)
    require(type(data) is dict)
    return data


def frame(data):
    return json.dumps(data, separators=(",", ":")).encode("ascii") + b"\n"


def address(config):
    require(os.getuid() == 10001 and os.getgid() == 10001)
    require(os.environ.get("FINCOPILOT_APP_ENV") == "development")
    require(os.environ.get("FINCOPILOT_DATA_MODE") == "synthetic")
    require(os.environ.get("FINCOPILOT_INSTANCE_ID") == config["run"])
    host = config["bind"]
    if host == "phone-capture":
        host = socket.gethostbyname(host)
    require(type(host) is str and any(ipaddress.IPv4Address(host) in net for net in NETWORKS))
    return host


class Inbox:
    def __init__(self, config, clock=time.monotonic):
        require(set(config) == {"run", "tenant", "delivery_key", "control_key", "actors", "bind"})
        require(re.fullmatch("[a-f0-9]{32}", config["run"]))
        require(re.fullmatch("[a-z0-9-]{1,64}", config["tenant"]))
        for key in ("control_key", "delivery_key"):
            require(re.fullmatch("[a-f0-9]{64}", config[key]))
        require(config["control_key"] != config["delivery_key"])
        actors = config["actors"]
        require(type(actors) is dict and 1 <= len(actors) <= 32)
        require(len(set(actors.values())) == len(actors))
        self.recipients = {}
        for actor, phone in actors.items():
            require(re.fullmatch("[a-z0-9-]{1,64}", actor))
            require(re.fullmatch(r"\+120255501[0-9]{2}", phone))
            self.recipients[phone] = actor
        self.run = config["run"]
        self.tenant = config["tenant"]
        self.control = config["control_key"]
        self.delivery = "Bearer " + config["delivery_key"]
        self.clock = clock
        self.deadline = clock() + 600
        self.entries = {}
        self.failures = 0
        self.captured = 0
        self.stop = asyncio.Event()

    def close(self):
        self.entries.clear()
        self.recipients.clear()
        self.control = self.delivery = ""
        self.stop.set()

    def failed(self):
        self.failures += 1
        if self.failures >= 32:
            self.close()

    def purge(self):
        now = self.clock()
        if now >= self.deadline:
            self.close()
        self.entries = {key: value for key, value in self.entries.items() if value[0] > now}
        return now

    # No awaits between checking the binding and replacing or consuming the slot.
    def deliver(self, authorization, data):
        now = self.purge()
        require(not self.stop.is_set() and self.captured < 32)
        require(hmac.compare_digest(self.delivery, authorization))
        require(set(data) == {"run", "phone", "purpose", "code"} and data["run"] == self.run)
        actor = self.recipients[data["phone"]]
        purpose = data["purpose"]
        require(purpose in PURPOSES)
        code = data["code"]
        require(code == "" if purpose == "notice" else re.fullmatch("[0-9]{6}", code))
        self.captured += 1
        self.entries[actor, purpose] = (min(now + 240, self.deadline), code)

    def command(self, data):
        self.purge()
        require(not self.stop.is_set() and hmac.compare_digest(self.control, data["control_key"]))
        require(data["run"] == self.run and data["tenant"] == self.tenant)
        fields = {"run", "tenant", "control_key", "op"}
        if data["op"] == "read":
            require(set(data) == fields | {"actor", "purpose"})
            require(data["actor"] in self.recipients.values() and data["purpose"] in PURPOSES)
            item = self.entries.pop((data["actor"], data["purpose"]), None)
            return {"ok": True, "code": item[1]} if item else DENIED
        require(set(data) == fields)
        if data["op"] == "status":
            return {"ok": True, "captured": self.captured, "remaining": len(self.entries)}
        require(data["op"] == "close")
        self.close()
        return {"ok": True}


async def receive(reader, inbox):
    header = await reader.readuntil(b"\r\n\r\n")
    lines = header[:-4].decode("ascii").split("\r\n")
    require(lines[0] == "POST /deliver HTTP/1.1" and len(lines) <= 32)
    fields = {}
    for line in lines[1:]:
        name, sep, value = line.partition(":")
        name = name.lower()
        require(sep and re.fullmatch("[a-z0-9-]+", name) and name not in fields)
        fields[name] = value.strip()
    require("transfer-encoding" not in fields and "expect" not in fields)
    require(fields["content-type"].lower() == "application/json")
    require(re.fullmatch("[1-9][0-9]{0,3}", fields["content-length"]))
    size = int(fields["content-length"])
    require(size <= 1024)
    inbox.deliver(fields["authorization"], decode(await reader.readexactly(size)))


async def handle(reader, writer, inbox, local):
    try:
        try:
            async with asyncio.timeout(2):
                if local:
                    reply = frame(inbox.command(decode(await reader.readuntil(b"\n"))))
                else:
                    await receive(reader, inbox)
                    reply = b"HTTP/1.1 204 No Content\r\nConnection: close\r\n\r\n"
        except Exception:
            inbox.failed()
            reply = (
                frame(DENIED)
                if local
                else b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
            )
        writer.write(reply)
        await asyncio.wait_for(writer.drain(), 1)
    except Exception:
        pass
    finally:
        writer.close()


async def serve(config):
    inbox = Inbox(config)
    host = address(config)
    async with await asyncio.start_server(
        lambda r, w: handle(r, w, inbox, True), *LOCAL, limit=4096
    ):
        async with await asyncio.start_server(
            lambda r, w: handle(r, w, inbox, False), host, 2526, limit=4096
        ):
            while not inbox.stop.is_set():
                inbox.purge()
                try:
                    await asyncio.wait_for(inbox.stop.wait(), 1)
                except TimeoutError:
                    pass


def main():
    data = decode(sys.stdin.buffer.readline(4097))
    if sys.argv[1:] == ["control"]:
        with socket.create_connection(LOCAL, timeout=4) as control:
            control.sendall(frame(data))
            with control.makefile("rb") as incoming:
                reply = decode(incoming.readline(4097))
            sys.stdout.buffer.write(frame(reply))
    else:
        require(len(sys.argv) == 1)
        asyncio.run(serve(data))
        # The inbox is wiped and both listeners are closed. Keep PID 1 alive
        # until docker exec has returned its close acknowledgement to the
        # owner. Otherwise Docker may kill the replying helper on PID 1 exit.
        data.clear()
        import select

        if not select.select([sys.stdin.buffer], [], [], 10)[0]:
            raise SystemExit(1)
        require(sys.stdin.buffer.readline(6) == b"done\n")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        raise SystemExit("Private capture unavailable") from None
