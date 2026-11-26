"""Small Notion REST client (no SDK), pinned to one API version.

Calling the REST API directly keeps the scripts working regardless of which
notion-client SDK release is installed on the Raspberry Pi.
"""
from __future__ import annotations

import time
from typing import Iterator, Optional

import requests

NOTION_VERSION = "2022-06-28"
BASE = "https://api.notion.com/v1"


class NotionError(RuntimeError):
    pass


class NotionAPI:
    def __init__(self, token: str, session: Optional[requests.Session] = None):
        self._session = session or requests.Session()
        self._session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Notion-Version": NOTION_VERSION,
                "Content-Type": "application/json",
            }
        )
        self.requests_made = 0

    def _request(self, method: str, path: str, json: Optional[dict] = None) -> dict:
        for attempt in range(5):
            self.requests_made += 1
            try:
                response = self._session.request(method, BASE + path, json=json, timeout=30)
            except requests.RequestException as exc:
                if attempt == 4:
                    raise NotionError(f"network error: {exc}") from exc
                time.sleep(2 ** attempt)
                continue
            if response.status_code == 429 or response.status_code >= 500:
                retry_after = float(response.headers.get("Retry-After", 2 ** attempt))
                time.sleep(min(retry_after, 30))
                continue
            if response.status_code >= 400:
                raise NotionError(f"{method} {path}: HTTP {response.status_code}: {response.text[:300]}")
            return response.json()
        raise NotionError(f"{method} {path}: gave up after repeated rate limiting or server errors")

    def database_schema(self, database_id: str) -> dict[str, dict]:
        """Property name -> property definition (includes `type`)."""
        return self._request("GET", f"/databases/{database_id}")["properties"]

    def iter_pages(self, database_id: str) -> Iterator[dict]:
        cursor = None
        while True:
            body: dict = {"page_size": 100}
            if cursor:
                body["start_cursor"] = cursor
            data = self._request("POST", f"/databases/{database_id}/query", json=body)
            yield from data["results"]
            if not data.get("has_more"):
                return
            cursor = data["next_cursor"]

    def create_page(self, database_id: str, properties: dict, children: Optional[list] = None) -> dict:
        body: dict = {"parent": {"database_id": database_id}, "properties": properties}
        if children:
            body["children"] = children
        return self._request("POST", "/pages", json=body)

    def update_page(self, page_id: str, properties: dict) -> dict:
        return self._request("PATCH", f"/pages/{page_id}", json={"properties": properties})
