"""In-memory index of the Notion library, and the rules for matching a scan.

The whole library is read once per run (one Notion query per 100 books; Notion
requests are free). Matching then happens locally, which allows exact,
normalized comparisons that Notion's `contains` filter cannot do:

  * ISBNs match on the normalized ISBN-13, so "0-441-01359-7", "0441013597"
    and "9780441013593" are all the same book, and an empty ISBN never matches.
  * Titles match only when the normalized main title is *equal*, so "Dune"
    no longer matches "Dune Messiah".
  * A page that already has a different ISBN is a different edition and is
    never overwritten by a title/author match.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Iterable, Optional

from .isbn import ParsedISBN, try_parse

_SPLIT_ISBN_FIELD = re.compile(r"[,;/|\n]+")
_PUNCT = re.compile(r"[^\w\s]")
_SPACES = re.compile(r"\s+")
_BRACKETS = re.compile(r"[\(\[\{][^\)\]\}]*[\)\]\}]")
_ARTICLES = ("the ", "a ", "an ")


# ---------------------------------------------------------------- normalizing
def _ascii_fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c))


def title_key(title: Optional[str]) -> str:
    """Main title only: no subtitle, series note, punctuation, case or article."""
    if not title:
        return ""
    t = _ascii_fold(title).lower()
    t = _BRACKETS.sub(" ", t)
    t = re.split(r"[:;]| - | — ", t, maxsplit=1)[0]
    t = t.replace("&", " and ")
    t = _PUNCT.sub(" ", t)
    t = _SPACES.sub(" ", t).strip()
    for article in _ARTICLES:
        if t.startswith(article):
            t = t[len(article):]
            break
    return t


def author_key(name: Optional[str]) -> frozenset[str]:
    """Order-free name tokens: "Herbert, Frank", "Herbert_ Frank" and
    "Frank Herbert" all give {"frank", "herbert"}."""
    if not name:
        return frozenset()
    n = _ascii_fold(name).lower().replace("_", " ").replace(".", " ")
    n = _PUNCT.sub(" ", n)
    return frozenset(tok for tok in n.split() if tok)


def authors_overlap(a: Iterable[str], b: Iterable[str]) -> bool:
    keys_a = [k for k in map(author_key, a) if k]
    keys_b = [k for k in map(author_key, b) if k]
    return any(x <= y or y <= x for x in keys_a for y in keys_b)


# ----------------------------------------------------------- reading a page
def plain_value(prop: Optional[dict]):
    """Notion property -> plain Python value (str, list, number, bool, None)."""
    if not prop:
        return None
    kind = prop.get("type")
    value = prop.get(kind)
    if kind in ("title", "rich_text"):
        return "".join(part.get("plain_text", "") for part in value or []).strip()
    if kind == "multi_select":
        return [opt["name"] for opt in value or []]
    if kind in ("select", "status"):
        return value["name"] if value else None
    if kind == "date":
        return value["start"] if value else None
    if kind == "formula":
        return (value or {}).get((value or {}).get("type"))
    return value  # number, checkbox, url, email, phone_number


def is_empty(prop: Optional[dict]) -> bool:
    value = plain_value(prop)
    return value in (None, "", [], False)


def parse_isbn_field(text: Optional[str]) -> tuple[list[ParsedISBN], list[str]]:
    """A Notion ISBN cell -> (valid ISBNs, unparseable fragments)."""
    valid, invalid = [], []
    for fragment in _SPLIT_ISBN_FIELD.split(text or ""):
        fragment = fragment.strip()
        if not fragment:
            continue
        parsed = try_parse(fragment)
        (valid.append(parsed) if parsed else invalid.append(fragment))
    return valid, invalid


@dataclass
class LibraryPage:
    id: str
    url: str
    title: str
    authors: list[str]
    isbn13s: set[str] = field(default_factory=set)  # normalized ISBN-13 keys
    bad_isbn_text: list[str] = field(default_factory=list)
    raw: dict = field(default_factory=dict)

    @property
    def has_isbn(self) -> bool:
        return bool(self.isbn13s or self.bad_isbn_text)


class LibraryIndex:
    def __init__(self, pages: Iterable[dict], names: dict[str, str]):
        self.names = names
        self.pages: list[LibraryPage] = []
        self._by_isbn: dict[str, list[LibraryPage]] = {}
        for raw in pages:
            self.add(raw)

    def add(self, raw: dict) -> LibraryPage:
        props = raw.get("properties", {})
        authors_value = plain_value(props.get(self.names["authors"]))
        if isinstance(authors_value, str):
            # A text Authors column: split loosely; author_key's token-subset
            # comparison still matches "Herbert, Frank" split into two parts.
            authors = [a.strip() for a in re.split(r"[,;&\n]", authors_value) if a.strip()]
        else:
            authors = list(authors_value or [])
        page = LibraryPage(
            id=raw["id"],
            url=raw.get("url", ""),
            title=plain_value(props.get(self.names["title"])) or "",
            authors=authors,
            raw=props,
        )
        for key in ("isbn13", "isbn10"):
            valid, invalid = parse_isbn_field(plain_value(props.get(self.names[key])) or "")
            page.isbn13s.update(p.isbn13 for p in valid)
            page.bad_isbn_text.extend(invalid)
        self.pages.append(page)
        for isbn13 in page.isbn13s:
            self._by_isbn.setdefault(isbn13, []).append(page)
        return page

    def register_isbn(self, page: LibraryPage, isbn13: str) -> None:
        page.isbn13s.add(isbn13)
        self._by_isbn.setdefault(isbn13, []).append(page)

    def by_isbn(self, isbn: ParsedISBN) -> list[LibraryPage]:
        return list(self._by_isbn.get(isbn.isbn13, []))

    def title_matches(self, titles: Iterable[str]) -> list[LibraryPage]:
        keys = {title_key(t) for t in titles if t} - {""}
        return [p for p in self.pages if title_key(p.title) in keys] if keys else []

    def duplicate_isbns(self) -> dict[str, list[LibraryPage]]:
        return {k: v for k, v in self._by_isbn.items() if len(v) > 1}


# ------------------------------------------------------------ the decision
@dataclass
class TitleMatch:
    """Outcome of looking for an ISBN-less page that this book belongs to."""

    enrich: Optional[LibraryPage] = None  # exactly one safe page to fill in
    ambiguous: list[LibraryPage] = field(default_factory=list)  # needs a human
    other_editions: list[LibraryPage] = field(default_factory=list)  # info only


def match_by_title_author(index: LibraryIndex, book: dict) -> TitleMatch:
    titles = [book.get("title"), book.get("title_long")]
    authors = book.get("authors") or []
    result = TitleMatch()
    strong, weak = [], []
    for page in index.title_matches(titles):
        if page.has_isbn:
            # Same title but already carries an ISBN: another edition or
            # another copy. Never overwrite it.
            result.other_editions.append(page)
        elif authors and page.authors:
            if authors_overlap(authors, page.authors):
                strong.append(page)
            # Same title, different author: a different book. Ignore.
        else:
            weak.append(page)  # title matches but authors cannot be compared
    if len(strong) == 1:
        result.enrich = strong[0]
    elif strong or weak:
        result.ambiguous = strong + weak
    return result
