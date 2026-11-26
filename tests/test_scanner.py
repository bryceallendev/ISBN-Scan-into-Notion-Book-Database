"""Offline tests: no Notion, ISBNdb or email traffic.

Run with:  python -m pytest
"""
from __future__ import annotations

import uuid

import pytest

from isbn_scanner import pipeline
from isbn_scanner.config import DEFAULT_PROPERTY_NAMES, Settings
from isbn_scanner.isbn import InvalidISBN, parse
from isbn_scanner.isbndb import ISBNdbClient
from isbn_scanner.library import authors_overlap, title_key
from isbn_scanner.properties import format_author
from isbn_scanner.scan_queue import claim, requeue

DUNE_13 = "9780441013593"
DUNE_10 = "0441013597"
MESSIAH_13 = "9780593098233"

SCHEMA = {
    "Name": {"type": "title"}, "Author(s)": {"type": "multi_select"},
    "ISBN 13": {"type": "rich_text"}, "ISBN 10": {"type": "rich_text"},
    "Publisher(s)": {"type": "multi_select"}, "Genre(s)": {"type": "multi_select"},
    "Type(s)": {"type": "multi_select"}, "Page Count": {"type": "number"},
    "Edition": {"type": "rich_text"}, "Publication Date": {"type": "date"},
    "MSRP": {"type": "number"}, "For Future Review": {"type": "checkbox"},
    "Status": {"type": "status"}, "Number of Copies": {"type": "number"},
}

DUNE_BOOK = {
    "title": "Dune", "title_long": "Dune (Dune Chronicles, Book 1)",
    "authors": ["Herbert, Frank"], "isbn13": DUNE_13, "isbn10": DUNE_10,
    "publisher": "Ace Books, Inc.", "subjects": ["Fiction", "Science Fiction"],
    "binding": "Mass Market Paperback", "pages": 896, "date_published": "2005-08-02",
    "msrp": "10.99", "image": "https://images.example/dune.jpg",
}


# ------------------------------------------------------------------ fakes
def _text(kind, value):
    return {"type": kind, kind: [{"plain_text": value, "text": {"content": value}}] if value else []}


def notion_page(title, authors=(), isbn13="", isbn10="", status=None):
    props = {
        "Name": _text("title", title),
        "Author(s)": {"type": "multi_select", "multi_select": [{"name": a} for a in authors]},
        "ISBN 13": _text("rich_text", isbn13),
        "ISBN 10": _text("rich_text", isbn10),
        "Page Count": {"type": "number", "number": None},
        "For Future Review": {"type": "checkbox", "checkbox": False},
        "Status": {"type": "status", "status": {"name": status} if status else None},
    }
    pid = str(uuid.uuid4())
    return {"id": pid, "url": f"https://notion.example/{pid}", "properties": props}


class FakeNotion:
    def __init__(self, pages):
        self.pages = list(pages)
        self.created, self.updated = [], []
        self.requests_made = 0

    def database_schema(self, _):
        return SCHEMA

    def iter_pages(self, _):
        return iter(self.pages)

    def create_page(self, _db, properties, children=None):
        self.created.append((properties, children))
        page = {"id": str(uuid.uuid4()), "url": "https://notion.example/new", "properties": {
            k: ({"type": next(iter(v)), **v}) for k, v in properties.items()}}
        # add plain_text, as Notion does, so the index can read it back
        for v in page["properties"].values():
            if v["type"] in ("title", "rich_text"):
                for part in v[v["type"]]:
                    part["plain_text"] = part["text"]["content"]
        return page

    def update_page(self, page_id, properties):
        self.updated.append((page_id, properties))
        return {}


class FakeResponse:
    def __init__(self, status, body=None):
        self.status_code, self._body, self.text = status, body or {}, str(body)

    def json(self):
        return self._body


class FakeSession:
    def __init__(self, books, status=None):
        self.books, self.status, self.calls = books, status, []

    def get(self, url, headers=None, timeout=None):
        isbn = url.rsplit("/", 1)[1]
        self.calls.append(isbn)
        if self.status:
            return FakeResponse(self.status)
        if isbn in self.books:
            return FakeResponse(200, {"book": self.books[isbn]})
        return FakeResponse(404)


@pytest.fixture
def settings(tmp_path):
    return Settings(notion_token="x", notion_database_id="db", isbndb_api_key="k",
                    data_dir=tmp_path, scanner_file=tmp_path / "scanner.txt",
                    property_names=dict(DEFAULT_PROPERTY_NAMES), isbndb_min_interval=0)


def run(settings, pages, lines, books=None, status=None, **kw):
    notion = FakeNotion(pages)
    session = FakeSession(books or {DUNE_13: DUNE_BOOK}, status)
    isbndb = ISBNdbClient("k", settings.cache_file, 0, session=session)
    proc = pipeline.Processor(settings, notion, isbndb)
    proc.load_library()
    return proc.process(lines, **kw), notion, session


# ------------------------------------------------------------- ISBN rules
@pytest.mark.parametrize("raw", [DUNE_13, "978-0-441-01359-3", " 9780441013593\n", DUNE_10, "0-441-01359-7"])
def test_valid_isbns_normalise_to_same_isbn13(raw):
    assert parse(raw).isbn13 == DUNE_13


def test_isbn10_with_x_check_digit():
    assert parse("080442957x").isbn13 == "9780804429573"


def test_price_add_on_is_dropped():
    assert parse(DUNE_13 + "51099").isbn13 == DUNE_13


@pytest.mark.parametrize("raw", ["9780441013594", "0441013598", "12345", "4006381333931", "abcdefghij"])
def test_typos_and_non_books_are_rejected(raw):
    with pytest.raises(InvalidISBN):
        parse(raw)


def test_979_isbn_has_no_isbn10():
    assert parse("9791032305690").isbn10 is None


# --------------------------------------------------------- name matching
def test_title_key_requires_equal_main_title():
    assert title_key("Dune") == title_key("Dune (Dune Chronicles, Book 1)")
    assert title_key("The Hobbit: or There and Back Again") == title_key("Hobbit")
    assert title_key("Dune") != title_key("Dune Messiah")


def test_author_forms_match():
    assert authors_overlap(["Herbert, Frank"], ["Herbert_ Frank"])
    assert authors_overlap(["Herbert, Frank"], ["Frank Herbert"])
    assert not authors_overlap(["Herbert, Frank"], ["Herbert, Brian"])


def test_author_format():
    assert format_author("Herbert, Frank", "first_last") == "Frank Herbert"
    assert format_author("King, Jr., Martin Luther", "first_last") == "King, Jr., Martin Luther"
    assert format_author("Herbert, Frank", "as_is") == "Herbert, Frank"


# -------------------------------------------------- the overwrite fixes
def test_existing_isbn_is_skipped_without_isbndb_call(settings):
    page = notion_page("Dune", ["Frank Herbert"], isbn13="978-0-441-01359-3")
    outcomes, notion, session = run(settings, [page], [DUNE_10])
    assert outcomes[0].status == pipeline.EXISTS
    assert session.calls == [] and notion.updated == [] and notion.created == []


def test_empty_isbn_fields_never_match_everything(settings):
    # Old bug: `"ISBN 10" contains ""` matched this unrelated page and overwrote it.
    other = notion_page("Some Other Book", ["Someone Else"])
    outcomes, notion, _ = run(settings, [other], [DUNE_13])
    assert outcomes[0].status == pipeline.CREATED
    assert notion.updated == []


def test_similar_title_is_not_overwritten(settings):
    messiah = notion_page("Dune Messiah", ["Frank Herbert"])
    outcomes, notion, _ = run(settings, [messiah], [DUNE_13])
    assert outcomes[0].status == pipeline.CREATED
    assert notion.updated == []


def test_isbnless_page_is_filled_in_without_overwriting(settings):
    page = notion_page("Dune", ["Herbert_ Frank"], status="Finished")
    outcomes, notion, _ = run(settings, [page], [DUNE_13])
    assert outcomes[0].status == pipeline.FILLED
    (page_id, payload), = notion.updated
    assert page_id == page["id"]
    assert "Name" not in payload and "Author(s)" not in payload and "Status" not in payload
    assert payload["ISBN 13"]["rich_text"][0]["text"]["content"] == DUNE_13
    assert payload["Page Count"] == {"number": 896}


def test_other_edition_is_never_overwritten(settings):
    hardcover = notion_page("Dune", ["Frank Herbert"], isbn13="9780399128967")
    outcomes, notion, _ = run(settings, [hardcover], [DUNE_13])
    assert outcomes[0].status == pipeline.CREATED
    assert notion.updated == []


def test_ambiguous_title_match_goes_to_review(settings):
    pages = [notion_page("Dune", ["Frank Herbert"]), notion_page("Dune", ["Frank Herbert"])]
    outcomes, notion, _ = run(settings, pages, [DUNE_13])
    assert outcomes[0].status == pipeline.REVIEW
    assert notion.updated == [] and notion.created == []


def test_create_new_overrides_review(settings):
    pages = [notion_page("Dune", ["Frank Herbert"]), notion_page("Dune", ["Frank Herbert"])]
    outcomes, notion, _ = run(settings, pages, [DUNE_13], force_new=True)
    assert outcomes[0].status == pipeline.CREATED


def test_duplicate_isbn_pages_go_to_review(settings):
    pages = [notion_page("Dune", isbn13=DUNE_13), notion_page("Dune", isbn10=DUNE_10)]
    outcomes, notion, session = run(settings, pages, [DUNE_13])
    assert outcomes[0].status == pipeline.REVIEW and session.calls == []


def test_new_book_payload(settings):
    outcomes, notion, _ = run(settings, [], [DUNE_13])
    (payload, children), = notion.created
    assert payload["Name"]["title"][0]["text"]["content"] == "Dune (Dune Chronicles, Book 1)"
    assert payload["Author(s)"] == {"multi_select": [{"name": "Frank Herbert"}]}
    assert payload["Publisher(s)"] == {"multi_select": [{"name": "Ace Books Inc."}]}
    assert payload["Status"] == {"status": {"name": "Ready to Start"}}
    assert payload["Number of Copies"] == {"number": 1}
    assert payload["MSRP"] == {"number": 10.99}
    assert children[0]["image"]["external"]["url"].endswith("dune.jpg")


def test_same_book_twice_in_batch_creates_once(settings):
    outcomes, notion, session = run(settings, [], [DUNE_13, DUNE_10])
    assert [o.status for o in outcomes] == [pipeline.CREATED, pipeline.REPEAT]
    assert len(notion.created) == 1 and len(session.calls) == 1


def test_typo_costs_nothing(settings):
    outcomes, notion, session = run(settings, [], ["9780441013594"])
    assert outcomes[0].status == pipeline.INVALID and session.calls == []


def test_isbndb_answers_are_cached(settings):
    run(settings, [], [DUNE_13])
    outcomes, _, session = run(settings, [], [DUNE_13])
    assert outcomes[0].status == pipeline.CREATED and session.calls == []


def test_isbndb_outage_is_retried_later(settings):
    outcomes, notion, _ = run(settings, [], [DUNE_13], status=503)
    assert outcomes[0].status == pipeline.RETRY and notion.created == []


def test_unknown_isbn_goes_to_review(settings):
    outcomes, notion, _ = run(settings, [], [MESSIAH_13], books={})
    assert outcomes[0].status == pipeline.REVIEW and notion.created == []


# ------------------------------------------------------------ the queue
def test_claim_keeps_scans_that_arrive_during_a_run(tmp_path):
    scanner = tmp_path / "scanner.txt"
    requeue(scanner, [DUNE_13])
    lines, processing = claim(scanner, tmp_path)
    assert lines == [DUNE_13] and not scanner.exists()
    requeue(scanner, [MESSIAH_13])  # scanned while the job is running
    assert scanner.read_text().split() == [MESSIAH_13]
    assert processing.read_text().split() == [DUNE_13]


# ------------------------------------------------------ the cron entry point
def test_process_scans_end_to_end(tmp_path, monkeypatch):
    import process_scans

    for key, value in {"NOTION_TOKEN": "x", "NOTION_DATABASE_ID": "db", "ISBNDB_API_KEY": "k",
                       "DATA_DIR": str(tmp_path), "SCANNER_FILE": str(tmp_path / "scanner.txt"),
                       "SMTP_HOST": "", "ISBNDB_MIN_INTERVAL_SECONDS": "0"}.items():
        monkeypatch.setenv(key, value)
    owned = notion_page("Dune", ["Frank Herbert"], isbn13=DUNE_13)
    notion = FakeNotion([owned])
    session = FakeSession({}, status=None)
    monkeypatch.setattr(process_scans, "NotionAPI", lambda token: notion)
    monkeypatch.setattr(process_scans, "ISBNdbClient",
                        lambda key, cache, *a: ISBNdbClient(key, cache, 0, session=session))

    requeue(tmp_path / "scanner.txt", [DUNE_13, "9780441013594", MESSIAH_13])
    assert process_scans.main([]) == 0

    assert session.calls == [MESSIAH_13]           # owned book and typo cost nothing
    assert notion.created == [] and notion.updated == []
    assert not (tmp_path / "scanner.txt").exists()  # nothing to retry
    assert not (tmp_path / "processing.txt").exists()
    assert MESSIAH_13 in (tmp_path / "needs_review.txt").read_text()
    assert "9780441013594" in (tmp_path / "rejected_scans.txt").read_text()
