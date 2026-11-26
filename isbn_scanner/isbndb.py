"""ISBNdb client with a local response cache and a request spacer.

Every call here may be billed, so the client:
  * is only reached after the Notion library check finds no copy of the ISBN;
  * stores each answer (including "not found") in data/isbndb_cache.json, so a
    retry after a Notion error, or a rescan of an unknown ISBN, is free;
  * keeps at least ISBNDB_MIN_INTERVAL_SECONDS between calls (Basic: 1/sec);
  * counts the calls it actually made, for the run summary.
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import requests

API_URL = "https://api2.isbndb.com/book/{isbn}"


class ISBNdbError(RuntimeError):
    """A failure worth retrying later (network, 5xx, rate limit, auth)."""


class ISBNdbClient:
    def __init__(
        self,
        api_key: str,
        cache_file: Path,
        min_interval: float = 1.1,
        negative_cache_days: int = 30,
        session: Optional[requests.Session] = None,
    ):
        self._api_key = api_key
        self._cache_file = cache_file
        self._min_interval = min_interval
        self._negative_ttl = timedelta(days=negative_cache_days)
        self._session = session or requests.Session()
        self._last_call = 0.0
        self._cache: dict = self._load_cache()
        self.calls_made = 0
        self.cache_hits = 0

    # -- cache ---------------------------------------------------------------
    def _load_cache(self) -> dict:
        if self._cache_file.is_file():
            try:
                return json.loads(self._cache_file.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass
        return {}

    def _save_cache(self) -> None:
        tmp = self._cache_file.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._cache, indent=1, sort_keys=True), encoding="utf-8")
        tmp.replace(self._cache_file)

    def cached(self, isbn13: str) -> tuple[bool, Optional[dict]]:
        """(hit, book). A cached "not found" expires after the negative TTL."""
        entry = self._cache.get(isbn13)
        if not entry:
            return False, None
        if entry.get("book") is None:
            fetched = datetime.fromisoformat(entry["fetched_at"])
            if datetime.now(timezone.utc) - fetched > self._negative_ttl:
                return False, None
        return True, entry.get("book")

    # -- network -------------------------------------------------------------
    def lookup(self, isbn13: str) -> Optional[dict]:
        """Return ISBNdb's `book` object, or None when ISBNdb has no record."""
        hit, book = self.cached(isbn13)
        if hit:
            self.cache_hits += 1
            return book

        wait = self._min_interval - (time.monotonic() - self._last_call)
        if wait > 0:
            time.sleep(wait)
        self._last_call = time.monotonic()
        self.calls_made += 1
        try:
            response = self._session.get(
                API_URL.format(isbn=isbn13),
                headers={"Authorization": self._api_key, "Accept": "application/json"},
                timeout=20,
            )
        except requests.RequestException as exc:
            raise ISBNdbError(f"network error: {exc}") from exc

        if response.status_code == 404:
            book = None
        elif response.status_code == 200:
            book = response.json().get("book") or None
        else:
            raise ISBNdbError(f"HTTP {response.status_code}: {response.text[:200]}")

        self._cache[isbn13] = {
            "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "book": book,
        }
        self._save_cache()
        return book
