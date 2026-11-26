"""Run this continuously (in IDLE or a terminal) with the barcode scanner
plugged in. Each scan is checked on the spot and appended to scanner.txt for
the scheduled job (process_scans.py) to pick up.

A scan with a bad check digit is NOT queued: you get a warning and a beep so
you can rescan, and the mistake never reaches ISBNdb or Notion.

Type `q` and press Enter to stop.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from isbn_scanner.config import REPO_ROOT, load_dotenv
from isbn_scanner.isbn import InvalidISBN, parse
from isbn_scanner.scan_queue import requeue


def scanner_path() -> Path:
    load_dotenv(REPO_ROOT / ".env")
    value = os.environ.get("SCANNER_FILE", "data/scanner.txt").strip() or "data/scanner.txt"
    path = Path(value).expanduser()
    return path if path.is_absolute() else REPO_ROOT / path


def main() -> None:
    path = scanner_path()
    print(f"Writing scans to {path}\nScan a barcode (or type an ISBN and press Enter). Type q to quit.")
    session = set()
    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if line.lower() in ("q", "quit", "exit"):
            break
        if not line:
            continue
        try:
            isbn = parse(line)
        except InvalidISBN as exc:
            sys.stdout.write("\a")  # terminal bell
            print(f"  !! NOT QUEUED: {exc}. Please rescan.")
            continue
        note = "  (already scanned this session)" if isbn.isbn13 in session else ""
        session.add(isbn.isbn13)
        # Open, append, close on every scan, so the processing job can safely
        # rename scanner.txt between scans.
        requeue(path, [isbn.isbn13])
        print(f"  queued {isbn.isbn13}{note}")


if __name__ == "__main__":
    main()
