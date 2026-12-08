"""One processing run: scans -> library check -> (maybe) ISBNdb -> Notion.

Order of checks for each scanned line, cheapest first:

 1. Validate the ISBN checksum locally.     Typos/mis-scans stop here (free).
 2. Skip repeats within the same batch.
 3. Look the ISBN up in the Notion library. Already there -> skip. No ISBNdb call.
 4. ISBNdb lookup (from the local cache when it has the answer).
 5. Re-check Notion with ISBNdb's own ISBN-13/ISBN-10, if they differ.
 6. Look for one ISBN-less page with the same title and author:
      exactly one  -> fill in its *empty* properties only;
      several, or title-only matches -> leave Notion alone, list for review;
      none         -> create a new page.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from . import properties as props
from .config import Settings
from .isbn import InvalidISBN, ParsedISBN, parse
from .isbndb import ISBNdbClient, ISBNdbError
from .library import LibraryIndex, match_by_title_author
from .notion_api import NotionAPI, NotionError

CREATED = "created"
FILLED = "filled_in_existing_page"
EXISTS = "already_in_library"
REVIEW = "needs_review"
INVALID = "invalid_isbn"
REPEAT = "repeated_in_batch"
RETRY = "will_retry"
DRY = "dry_run"


@dataclass
class Outcome:
    scanned: str
    status: str
    detail: str = ""
    isbn13: Optional[str] = None
    title: Optional[str] = None
    author: Optional[str] = None
    urls: list[str] = field(default_factory=list)

    def line(self) -> str:
        who = f"{self.title} by {self.author}" if self.title and self.author else (self.title or "")
        parts = [p for p in (who, f"({self.isbn13 or self.scanned})", self.detail) if p]
        text = " ".join(parts)
        if self.urls:
            text += "\n     " + "\n     ".join(self.urls)
        return text


class Processor:
    def __init__(self, settings: Settings, notion: NotionAPI, isbndb: Optional[ISBNdbClient], dry_run: bool = False):
        self.s = settings
        self.notion = notion
        self.isbndb = isbndb
        self.dry_run = dry_run
        self.schema: dict = {}
        self.index: Optional[LibraryIndex] = None
        self.missing_columns: list[str] = []

    def load_library(self) -> None:
        self.schema = self.notion.database_schema(self.s.notion_database_id)
        self.missing_columns = [n for n in self.s.property_names.values() if n not in self.schema]
        self.index = LibraryIndex(self.notion.iter_pages(self.s.notion_database_id), self.s.property_names)

    # ------------------------------------------------------------------ run
    def process(self, lines: list[str], force_new: bool = False) -> list[Outcome]:
        outcomes: list[Outcome] = []
        seen: set[str] = set()
        for raw in lines:
            try:
                isbn = parse(raw)
            except InvalidISBN as exc:
                outcomes.append(Outcome(raw, INVALID, str(exc)))
                continue
            if isbn.isbn13 in seen:
                outcomes.append(Outcome(raw, REPEAT, isbn13=isbn.isbn13))
                continue
            seen.add(isbn.isbn13)
            try:
                outcomes.append(self._one(isbn, force_new))
            except (ISBNdbError, NotionError) as exc:
                outcomes.append(Outcome(raw, RETRY, str(exc), isbn13=isbn.isbn13))
        return outcomes

    def _one(self, isbn: ParsedISBN, force_new: bool) -> Outcome:
        assert self.index is not None
        hits = self.index.by_isbn(isbn)
        if hits:
            return self._existing(isbn, hits)

        if self.dry_run:
            hit, book = self.isbndb.cached(isbn.isbn13) if self.isbndb else (False, None)
            if not hit:
                return Outcome(isbn.raw, DRY, "not in library; would call ISBNdb (1 billed request)", isbn13=isbn.isbn13)
        else:
            book = self.isbndb.lookup(isbn.isbn13)

        if book is None:
            return Outcome(isbn.raw, REVIEW, "ISBNdb has no record of this ISBN; add it by hand", isbn13=isbn.isbn13)

        values = props.book_values(book, self.s.author_format)
        title = values["title"]
        author = (values["authors"] or [None])[0]

        # ISBNdb may report a different (but equivalent) ISBN; check those too.
        for candidate in (values["isbn13"], values["isbn10"]):
            parsed = None
            if candidate:
                try:
                    parsed = parse(candidate)
                except InvalidISBN:
                    pass
            if parsed and parsed.isbn13 != isbn.isbn13 and self.index.by_isbn(parsed):
                return self._existing(parsed, self.index.by_isbn(parsed), book_title=title)

        # The scanned ISBN is authoritative for the record we write.
        values["isbn13"] = isbn.isbn13
        values["isbn10"] = isbn.isbn10

        match = match_by_title_author(self.index, book)
        note = ""
        if match.other_editions:
            note = f"(other edition(s) already in library: {len(match.other_editions)})"

        if match.enrich and not force_new:
            page = match.enrich
            payload = props.build_properties({**values, "review_flag": True}, self.schema,
                                             self.s.property_names, existing=page.raw)
            if self.dry_run:
                return Outcome(isbn.raw, DRY, f"would fill in {sorted(payload)} on existing page",
                               isbn.isbn13, title, author, [page.url])
            self.notion.update_page(page.id, payload)
            self.index.register_isbn(page, isbn.isbn13)
            filled = ", ".join(sorted(payload)) or "nothing new"
            return Outcome(isbn.raw, FILLED, f"filled empty fields: {filled}", isbn.isbn13, title, author, [page.url])

        if match.ambiguous and not force_new:
            return Outcome(
                isbn.raw, REVIEW,
                "title matches page(s) without an ISBN but the match is not certain; "
                "add the ISBN to the right page, or rerun with --create-new " + isbn.isbn13,
                isbn.isbn13, title, author, [p.url for p in match.ambiguous],
            )

        payload = props.build_properties(props.new_page_values(values, self.s.new_book_status),
                                         self.schema, self.s.property_names)
        if self.dry_run:
            return Outcome(isbn.raw, DRY, f"would create a new page {note}".strip(), isbn.isbn13, title, author)
        page = self.notion.create_page(self.s.notion_database_id, payload, props.cover_block(book))
        self.index.add(page)
        return Outcome(isbn.raw, CREATED, note, isbn.isbn13, title, author, [page.get("url", "")])

    def _existing(self, isbn: ParsedISBN, hits: list, book_title: Optional[str] = None) -> Outcome:
        if len(hits) > 1:
            return Outcome(isbn.raw, REVIEW, f"{len(hits)} library pages share this ISBN; merge or fix them",
                           isbn.isbn13, book_title or hits[0].title, None, [p.url for p in hits])
        page = hits[0]
        return Outcome(isbn.raw, EXISTS, "skipped, no ISBNdb request", isbn.isbn13,
                       page.title or book_title, (page.authors or [None])[0], [page.url])


# ---------------------------------------------------------------- reporting
SECTIONS = [
    (CREATED, "New books added"),
    (FILLED, "Existing pages completed (only empty fields were filled)"),
    (EXISTS, "Already in the library (not changed)"),
    (REVIEW, "Need your review (nothing was written)"),
    (INVALID, "Rejected scans (bad check digit or not an ISBN; rescan these)"),
    (RETRY, "Temporary errors (queued again for the next run)"),
    (DRY, "Dry run (nothing was written)"),
    (REPEAT, "Scanned more than once in this batch (processed once)"),
]


def summary(outcomes: list[Outcome], isbndb: Optional[ISBNdbClient], notion: NotionAPI) -> str:
    out = []
    for status, heading in SECTIONS:
        items = [o for o in outcomes if o.status == status]
        if items:
            out.append(f"{heading}: {len(items)}")
            out.extend(f"  - {o.line()}" for o in items)
            out.append("")
    if isbndb:
        out.append(f"ISBNdb: {isbndb.calls_made} billed request(s), {isbndb.cache_hits} answered from cache.")
    out.append(f"Notion: {notion.requests_made} request(s).")
    return "\n".join(out)


def write_log(path, outcomes: list[Outcome]) -> None:
    stamp = datetime.now().isoformat(timespec="seconds")
    with path.open("a", encoding="utf-8") as f:
        for o in outcomes:
            f.write(json.dumps({"at": stamp, **o.__dict__}) + "\n")
