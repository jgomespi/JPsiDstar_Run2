"""Publish JSON atomically and synchronize regular logs, including on AFS."""
import io
import json
import os
from pathlib import Path
import stat
import uuid


def atomic_json(path, payload, *, indent=2):
    path = Path(path)
    temporary = path.with_name('.' + path.name + '.' + uuid.uuid4().hex + '.tmp')
    previous_mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else None
    try:
        # Exclusive creation respects the caller's umask, as a normal output does.
        with temporary.open('x', encoding='utf-8') as handle:
            if previous_mode is not None:
                os.fchmod(handle.fileno(), previous_mode)
            json.dump(payload, handle, indent=indent, ensure_ascii=False)
            handle.write('\n')
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def sync_regular_files(*handles):
    """Flush regular output files; terminals, pipes and in-memory streams need no fsync."""
    seen = set()
    for handle in handles:
        if handle is None:
            continue
        try:
            descriptor = handle.fileno()
        except (AttributeError, io.UnsupportedOperation, ValueError):
            continue
        info = os.fstat(descriptor)
        identity = (info.st_dev, info.st_ino)
        if not stat.S_ISREG(info.st_mode) or identity in seen:
            continue
        seen.add(identity)
        handle.flush()
        os.fsync(descriptor)
