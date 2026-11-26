"""The scanner.txt hand-off between the listener and the cron job.

The old job read scanner.txt, worked for a while, then truncated it, so a
book scanned during a run was erased without being processed. Now the job
first *renames* the file (an atomic step), works on the renamed copy, and the
listener simply starts a new scanner.txt on the next scan. Scans that failed
for a temporary reason are appended back to scanner.txt for the next run.

A lock file stops two cron runs overlapping when a run takes longer than the
cron interval.
"""
from __future__ import annotations

import os
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator

STALE_LOCK_SECONDS = 30 * 60


class AlreadyRunning(RuntimeError):
    pass


@contextmanager
def run_lock(data_dir: Path) -> Iterator[None]:
    lock = data_dir / ".process_scans.lock"
    try:
        if time.time() - lock.stat().st_mtime > STALE_LOCK_SECONDS:
            lock.unlink()
    except FileNotFoundError:
        pass
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise AlreadyRunning(f"another run holds {lock}") from exc
    try:
        os.write(fd, str(os.getpid()).encode())
        os.close(fd)
        yield
    finally:
        lock.unlink(missing_ok=True)


def _read_lines(path: Path) -> list[str]:
    if not path.is_file():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()]


def peek(scanner_file: Path) -> list[str]:
    return _read_lines(scanner_file)


def claim(scanner_file: Path, data_dir: Path) -> tuple[list[str], Path]:
    """Move pending scans into data/processing.txt and return them.

    Lines left in processing.txt by a crashed run are picked up again.
    """
    processing = data_dir / "processing.txt"
    if scanner_file.is_file() and scanner_file.stat().st_size > 0:
        incoming = data_dir / f"incoming-{os.getpid()}.txt"
        os.replace(scanner_file, incoming)
        with processing.open("a", encoding="utf-8") as out:
            for line in _read_lines(incoming):
                out.write(line + "\n")
        incoming.unlink()
    return _read_lines(processing), processing


def requeue(scanner_file: Path, lines: list[str]) -> None:
    if not lines:
        return
    scanner_file.parent.mkdir(parents=True, exist_ok=True)
    with scanner_file.open("a", encoding="utf-8") as f:
        for line in lines:
            f.write(line + "\n")


def append_record(path: Path, text: str) -> None:
    stamp = datetime.now().isoformat(timespec="seconds")
    with path.open("a", encoding="utf-8") as f:
        f.write(f"{stamp}\t{text}\n")
