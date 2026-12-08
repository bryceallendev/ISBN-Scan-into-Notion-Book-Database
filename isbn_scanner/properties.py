"""Turn an ISBNdb `book` into Notion property values.

Values are shaped to whatever type each property actually has in the
database (read once per run), so renaming a column or changing its type
in a redesign does not break the script, and a column that does not exist is
skipped instead of causing a failed request.
"""
from __future__ import annotations

import re
from typing import Any, Optional

from .isbn import try_parse
from .library import is_empty

_SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "phd", "md", "esq"}
_FULL_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")


def format_author(name: str, style: str) -> str:
    name = " ".join(name.split())
    if style == "first_last" and name.count(",") == 1:
        last, first = (part.strip() for part in name.split(","))
        if last and first and first.lower().strip(".") not in _SUFFIXES:
            return f"{first} {last}"
    return name


def option_name(value: Any) -> str:
    """Notion select/multi-select options may not contain commas; max 100 chars."""
    text = " ".join(str(value).replace(",", "").split())
    return text[:100]


def _dedupe(values: list[str]) -> list[str]:
    seen, out = set(), []
    for v in values:
        if v and v.lower() not in seen:
            seen.add(v.lower())
            out.append(v)
    return out


def book_values(book: dict, author_style: str) -> dict[str, Any]:
    """Logical values (keys as in config.DEFAULT_PROPERTY_NAMES); None = unknown."""
    isbn13 = try_parse(book.get("isbn13") or "")
    isbn10 = try_parse(book.get("isbn10") or book.get("isbn") or "")

    msrp: Optional[float] = None
    try:
        msrp = float(book.get("msrp") or 0) or None
    except (TypeError, ValueError):
        pass

    pages = book.get("pages")
    try:
        pages = int(pages) if pages else None
    except (TypeError, ValueError):
        pages = None

    edition = book.get("edition")
    published = str(book.get("date_published") or "")
    date_match = _FULL_DATE.match(published)

    subjects = book.get("subjects") or []
    if isinstance(subjects, str):
        subjects = [subjects]

    return {
        "title": (book.get("title_long") or book.get("title") or "").strip() or None,
        "authors": _dedupe([format_author(a, author_style) for a in book.get("authors") or [] if a]) or None,
        "isbn13": isbn13.isbn13 if isbn13 else None,
        "isbn10": (isbn10.isbn10 if isbn10 else None) or (isbn13.isbn10 if isbn13 else None),
        "publishers": [book["publisher"].strip()] if (book.get("publisher") or "").strip() else None,
        "genres": _dedupe([str(s).strip() for s in subjects if str(s).strip()]) or None,
        "formats": [book["binding"].strip()] if (book.get("binding") or "").strip() else None,
        "pages": pages,
        "edition": str(edition).strip() if edition not in (None, "") else None,
        # Year-only or year-month dates are skipped, as before: Notion needs a full date.
        "published": "-".join(date_match.groups()) if date_match else None,
        "msrp": msrp,
    }


def to_notion(prop_type: str, value: Any) -> Optional[dict]:
    """Shape one value for a property of the given Notion type, or None."""
    if value is None:
        return None
    items = value if isinstance(value, list) else [value]
    text = ", ".join(str(v) for v in items)
    if prop_type == "title":
        return {"title": [{"text": {"content": text[:2000]}}]}
    if prop_type == "rich_text":
        return {"rich_text": [{"text": {"content": text[:2000]}}]}
    if prop_type == "multi_select":
        return {"multi_select": [{"name": option_name(v)} for v in items if option_name(v)]}
    if prop_type == "select":
        return {"select": {"name": option_name(items[0])}}
    if prop_type == "status":
        return {"status": {"name": str(items[0])}}
    if prop_type == "number":
        try:
            return {"number": float(items[0]) if "." in str(items[0]) else int(items[0])}
        except (TypeError, ValueError):
            return None
    if prop_type == "checkbox":
        return {"checkbox": bool(items[0])}
    if prop_type == "date":
        return {"date": {"start": str(items[0])}} if _FULL_DATE.match(str(items[0])) else None
    if prop_type == "url":
        return {"url": str(items[0])}
    return None  # people, relation, formula, rollup, files...: never written


def build_properties(
    values: dict[str, Any],
    schema: dict[str, dict],
    names: dict[str, str],
    existing: Optional[dict] = None,
) -> dict:
    """Notion `properties` payload.

    With `existing` (the page's current properties), only properties that are
    currently empty are included: an update fills gaps and never replaces
    something already in the library.
    """
    payload = {}
    for key, value in values.items():
        name = names.get(key)
        if not name or name not in schema:
            continue
        if existing is not None and not is_empty(existing.get(name)):
            continue
        shaped = to_notion(schema[name]["type"], value)
        if shaped is not None:
            payload[name] = shaped
    return payload


def new_page_values(values: dict[str, Any], status: Optional[str]) -> dict[str, Any]:
    extra = {"review_flag": True, "copies": 1}
    if status:
        extra["status"] = status
    return {**values, **extra}


def cover_block(book: dict) -> Optional[list]:
    url = book.get("image")
    if not url:
        return None
    return [{"object": "block", "type": "image", "image": {"type": "external", "external": {"url": url}}}]
