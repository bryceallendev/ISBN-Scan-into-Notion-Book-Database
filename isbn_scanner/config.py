"""Settings, read from environment variables or a local `.env` file.

No credential or personal identifier is stored in source code. Copy
`.env.example` to `.env` (which git ignores) and fill it in, or export the
variables in the environment the cron job runs in.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

REPO_ROOT = Path(__file__).resolve().parent.parent

# Notion property names the scripts read and write. Override any of them with
# a JSON file named by NOTION_PROPERTY_MAP (for a redesigned database or
# someone else's library). A property missing from the database is skipped,
# never invented.
DEFAULT_PROPERTY_NAMES: dict[str, str] = {
    "title": "Name",
    "authors": "Author(s)",
    "isbn13": "ISBN 13",
    "isbn10": "ISBN 10",
    "publishers": "Publisher(s)",
    "genres": "Genre(s)",
    "formats": "Type(s)",
    "pages": "Page Count",
    "edition": "Edition",
    "published": "Publication Date",
    "msrp": "MSRP",
    "review_flag": "For Future Review",
    "status": "Status",
    "copies": "Number of Copies",
}


class ConfigError(RuntimeError):
    pass


def load_dotenv(path: Path) -> None:
    """Minimal .env reader: KEY=VALUE lines; real environment wins."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        os.environ.setdefault(key, value)


def _env(name: str, default: Optional[str] = None) -> Optional[str]:
    value = os.environ.get(name, "").strip()
    return value or default


def _path(value: str) -> Path:
    p = Path(value).expanduser()
    return p if p.is_absolute() else REPO_ROOT / p


@dataclass
class EmailSettings:
    host: str
    port: int
    username: str
    password: str
    sender: str
    recipient: str


@dataclass
class Settings:
    notion_token: str
    notion_database_id: str
    isbndb_api_key: str
    data_dir: Path
    scanner_file: Path
    property_names: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_PROPERTY_NAMES))
    new_book_status: Optional[str] = "Ready to Start"
    author_format: str = "first_last"  # or "as_is"
    isbndb_min_interval: float = 1.1  # seconds between calls; Basic allows 1/sec
    isbndb_cache_negative_days: int = 30
    email: Optional[EmailSettings] = None

    @property
    def cache_file(self) -> Path:
        return self.data_dir / "isbndb_cache.json"

    @property
    def review_file(self) -> Path:
        return self.data_dir / "needs_review.txt"

    @property
    def rejected_file(self) -> Path:
        return self.data_dir / "rejected_scans.txt"

    @property
    def log_file(self) -> Path:
        return self.data_dir / "scan_log.jsonl"


def load_settings(require_isbndb: bool = True) -> Settings:
    load_dotenv(REPO_ROOT / ".env")

    missing = [n for n in ("NOTION_TOKEN", "NOTION_DATABASE_ID") if not _env(n)]
    if require_isbndb and not _env("ISBNDB_API_KEY"):
        missing.append("ISBNDB_API_KEY")
    if missing:
        raise ConfigError(
            "Missing settings: " + ", ".join(missing)
            + ". Copy .env.example to .env and fill them in."
        )

    data_dir = _path(_env("DATA_DIR", "data"))
    data_dir.mkdir(parents=True, exist_ok=True)

    names = dict(DEFAULT_PROPERTY_NAMES)
    map_file = _env("NOTION_PROPERTY_MAP")
    if map_file:
        overrides = json.loads(_path(map_file).read_text(encoding="utf-8"))
        unknown = set(overrides) - set(names)
        if unknown:
            raise ConfigError(f"Unknown keys in {map_file}: {sorted(unknown)}")
        names.update(overrides)

    email = None
    if _env("SMTP_HOST") and _env("EMAIL_TO"):
        username = _env("SMTP_USERNAME", "")
        email = EmailSettings(
            host=_env("SMTP_HOST"),
            port=int(_env("SMTP_PORT", "587")),
            username=username,
            password=_env("SMTP_PASSWORD", ""),
            sender=_env("EMAIL_FROM", username),
            recipient=_env("EMAIL_TO"),
        )

    author_format = _env("AUTHOR_NAME_FORMAT", "first_last")
    if author_format not in ("first_last", "as_is"):
        raise ConfigError("AUTHOR_NAME_FORMAT must be first_last or as_is")

    status = _env("NEW_BOOK_STATUS", "Ready to Start")

    return Settings(
        notion_token=_env("NOTION_TOKEN", ""),
        notion_database_id=_env("NOTION_DATABASE_ID", ""),
        isbndb_api_key=_env("ISBNDB_API_KEY", ""),
        data_dir=data_dir,
        scanner_file=_path(_env("SCANNER_FILE", "data/scanner.txt")),
        property_names=names,
        new_book_status=None if status.lower() == "none" else status,
        author_format=author_format,
        isbndb_min_interval=float(_env("ISBNDB_MIN_INTERVAL_SECONDS", "1.1")),
        isbndb_cache_negative_days=int(_env("ISBNDB_NOT_FOUND_CACHE_DAYS", "30")),
        email=email,
    )

