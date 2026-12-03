"""Protected blob adapter. No caller paths; only UUIDs issued by the service."""
import hashlib
import os
import shutil
import stat
from pathlib import Path
from typing import Protocol
from uuid import UUID


class BlobStorage(Protocol):
    def put(self, identifier: UUID, content: bytes) -> None: ...
    def read(self, identifier: UUID, digest: str, maximum: int) -> bytes: ...
    def delete(self, identifier: UUID) -> None: ...


class LocalBlobStorage:
    def __init__(self, root: Path) -> None:
        if not root.is_absolute() or root.is_symlink() or not root.is_dir():
            raise ValueError("Protected storage unavailable")
        self.root = root

    def path(self, identifier: UUID) -> Path:
        return self.root / identifier.hex

    def put(self, identifier: UUID, content: bytes) -> None:
        if shutil.disk_usage(self.root).free - len(content) < 4_000_000_000:
            raise ValueError("Storage reserve reached")
        fd = os.open(self.path(identifier), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
        except Exception:
            self.delete(identifier)
            raise

    def read(self, identifier: UUID, digest: str, maximum: int) -> bytes:
        fd = os.open(self.path(identifier), os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= maximum:
                raise ValueError("Invalid blob")
            data = stream.read(maximum + 1)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("Blob integrity mismatch")
        return data

    def delete(self, identifier: UUID) -> None:
        self.path(identifier).unlink(missing_ok=True)
