"""Real quarantined content checks; clean publication is operator-only."""
import io
import json
import socket
import struct
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image
from pypdf import PdfReader
from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject

MIMES = {"image/png": "PNG", "image/jpeg": "JPEG", "image/webp": "WEBP"}


def validate_content(data: bytes, media_type: str) -> None:
    if not 0 < len(data) <= 20_000_000:
        raise ValueError("Invalid content size")
    if data.startswith((b"MZ", b"\x7fELF", b"PK\x03\x04", b"#!")):
        raise ValueError("Executable or archive content rejected")
    if media_type in MIMES:
        Image.MAX_IMAGE_PIXELS = 10_000_000
        with Image.open(io.BytesIO(data)) as image:
            if image.format != MIMES[media_type] or image.width * image.height > 10_000_000 or getattr(image, "n_frames", 1) != 1:
                raise ValueError("Unsupported image")
            image.verify()
        with Image.open(io.BytesIO(data)) as image:
            image.load()
        return
    if media_type == "text/plain":
        content = data.decode("utf-8")
        if any(ord(c) < 32 and c not in "\r\n\t" for c in content):
            raise ValueError("Binary content is not text")
        if any(c in content.lower() for c in ["<html", "<script", "<svg", "<!doctype", "<?xml"]):
            raise ValueError("Active web content rejected")
        return
    if media_type == "application/pdf":
        if not data.startswith(b"%PDF-"):
            raise ValueError("Invalid PDF")
        reader = PdfReader(io.BytesIO(data), strict=True)
        if reader.is_encrypted or len(reader.pages) > 100:
            raise ValueError("Unsupported PDF")
        seen: set[int] = set()
        visited = 0
        def walk(value: Any, depth: int = 0) -> None:
            nonlocal visited
            visited += 1
            if depth > 100 or visited > 50000:
                raise ValueError("Complex PDF rejected")
            if isinstance(value, IndirectObject):
                if value.idnum in seen:
                    return
                seen.add(value.idnum)
                walk(value.get_object(), depth + 1)
            elif isinstance(value, DictionaryObject):
                forbidden = {"/JS", "/JavaScript", "/AA", "/OpenAction", "/AcroForm", "/XFA", "/EmbeddedFiles", "/EF", "/RichMedia", "/Launch", "/SubmitForm", "/URI", "/GoToR"}
                if forbidden.intersection(str(k) for k in value):
                    raise ValueError("Active PDF rejected")
                for item in value.values():
                    walk(item, depth + 1)
            elif isinstance(value, ArrayObject):
                for item in value:
                    walk(item, depth + 1)
        walk(reader.trailer)
        return
    raise ValueError("Unsupported content")


def scan_clamd(path: Path, data: bytes) -> str:
    def command(payload: bytes) -> bytes:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as channel:
            channel.settimeout(15)
            channel.connect(str(path))
            channel.sendall(payload)
            result = bytearray()
            while len(result) <= 1024:
                chunk = channel.recv(1024)
                if not chunk:
                    break
                result.extend(chunk)
                if b"\0" in result:
                    break
            if len(result) > 1024:
                raise ValueError("Invalid scanner response")
            return bytes(result).rstrip(b"\0\r\n")
    version = command(b"zVERSION\0").decode("ascii")
    if not version.startswith("ClamAV ") or len(version) > 200:
        raise ValueError("Unavailable scanner")
    date = datetime.strptime(version.rsplit("/", 1)[1], "%a %b %d %H:%M:%S %Y").replace(tzinfo=timezone.utc)
    age = (datetime.now(timezone.utc) - date).total_seconds()
    if not 0 <= age <= 172800:
        raise ValueError("Scanner definitions stale")
    payload = bytearray(b"zINSTREAM\0")
    for start in range(0, len(data), 65536):
        chunk = data[start:start + 65536]
        payload.extend(struct.pack("!I", len(chunk)))
        payload.extend(chunk)
    payload.extend(b"\0\0\0\0")
    result = command(bytes(payload))
    if result.endswith(b" FOUND"):
        raise RuntimeError("Malware rejected")
    if result != b"stream: OK":
        raise ValueError("Unavailable scanner")
    return version


if __name__ == "__main__":
    # Parsing untrusted files in a child: bounded CPU/address-space/output, no exec.
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
    try:
        validate_content(sys.stdin.buffer.read(20_000_001), sys.argv[1])
        print(json.dumps({"valid": True}))
    except Exception:
        print(json.dumps({"valid": False}))
        raise SystemExit(1) from None
