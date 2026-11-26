"""ISBN cleaning, checksum validation and ISBN-10/ISBN-13 conversion.

Everything here is local and free: a scan that fails these checks is rejected
before any Notion or ISBNdb request is made, so a mis-scan or a typo never
costs an ISBNdb lookup and never matches the wrong library record.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

_STRIP = re.compile(r"[\s\-‐‑‒–—.]")


@dataclass(frozen=True)
class ParsedISBN:
    """A validated ISBN, always carrying its ISBN-13 form."""

    raw: str
    isbn13: str
    isbn10: Optional[str]  # None for 979- ISBNs, which have no ISBN-10 form

    @property
    def variants(self) -> set[str]:
        return {v for v in (self.isbn13, self.isbn10) if v}


class InvalidISBN(ValueError):
    pass


def clean(raw: str) -> str:
    """Strip spaces, hyphens and dots; upper-case a trailing x."""
    return _STRIP.sub("", raw or "").upper()


def isbn10_checksum_ok(isbn10: str) -> bool:
    if not re.fullmatch(r"\d{9}[\dX]", isbn10):
        return False
    total = 0
    for i, ch in enumerate(isbn10):
        value = 10 if ch == "X" else int(ch)
        total += value * (10 - i)
    return total % 11 == 0


def isbn13_checksum_ok(isbn13: str) -> bool:
    if not re.fullmatch(r"\d{13}", isbn13):
        return False
    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(isbn13))
    return total % 10 == 0


def isbn10_to_13(isbn10: str) -> str:
    body = "978" + isbn10[:9]
    total = sum(int(d) * (1 if i % 2 == 0 else 3) for i, d in enumerate(body))
    return body + str((10 - total % 10) % 10)


def isbn13_to_10(isbn13: str) -> Optional[str]:
    if not isbn13.startswith("978"):
        return None
    body = isbn13[3:12]
    total = sum(int(d) * (10 - i) for i, d in enumerate(body))
    check = (11 - total % 11) % 11
    return body + ("X" if check == 10 else str(check))


def parse(raw: str) -> ParsedISBN:
    """Validate a scanned or typed value and return both ISBN forms.

    Accepts ISBN-13 (978/979), ISBN-10, and EAN-13 barcodes that a scanner
    reported together with a 2- or 5-digit price add-on (15 or 18 digits).
    Raises InvalidISBN with a human-readable reason otherwise.
    """
    value = clean(raw)
    if not value:
        raise InvalidISBN("empty line")

    # Scanners configured to read the price add-on append 2 or 5 digits.
    if re.fullmatch(r"97[89]\d{12}(\d{3})?", value) and len(value) in (15, 18):
        value = value[:13]

    if len(value) == 13:
        if not value.isdigit():
            raise InvalidISBN(f"{raw!r}: ISBN-13 must be digits only")
        if not value.startswith(("978", "979")):
            raise InvalidISBN(f"{raw!r}: a 13-digit barcode that is not a book (must start 978 or 979)")
        if not isbn13_checksum_ok(value):
            raise InvalidISBN(f"{raw!r}: ISBN-13 check digit is wrong (likely a mis-scan or typo)")
        return ParsedISBN(raw=raw, isbn13=value, isbn10=isbn13_to_10(value))

    if len(value) == 10:
        if not isbn10_checksum_ok(value):
            raise InvalidISBN(f"{raw!r}: ISBN-10 check digit is wrong (likely a mis-scan or typo)")
        return ParsedISBN(raw=raw, isbn13=isbn10_to_13(value), isbn10=value)

    raise InvalidISBN(f"{raw!r}: expected 10 or 13 characters, got {len(value)}")


def try_parse(raw: Optional[str]) -> Optional[ParsedISBN]:
    try:
        return parse(raw or "")
    except InvalidISBN:
        return None
