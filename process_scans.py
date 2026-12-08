"""Scheduled job: process queued scans into the Notion book library.

    python process_scans.py                  # normal run (use this in cron)
    python process_scans.py --dry-run        # show what would happen; no writes, no billed ISBNdb calls
    python process_scans.py --audit          # report duplicate/invalid ISBNs already in Notion; no writes
    python process_scans.py 9780441013593    # process these ISBNs instead of scanner.txt
    python process_scans.py --create-new 9780441013593
                                             # a "needs review" book really is a separate page: create it

When scanner.txt is empty the job exits at once without contacting Notion,
ISBNdb or the mail server, so a frequent cron schedule costs nothing.
"""
from __future__ import annotations

import argparse
import sys

from isbn_scanner import pipeline
from isbn_scanner.config import ConfigError, load_settings
from isbn_scanner.isbndb import ISBNdbClient
from isbn_scanner.library import LibraryIndex
from isbn_scanner.notify import send_summary
from isbn_scanner.notion_api import NotionAPI
from isbn_scanner.scan_queue import AlreadyRunning, append_record, claim, peek, requeue, run_lock


def audit(settings, notion: NotionAPI) -> int:
    schema = notion.database_schema(settings.notion_database_id)
    missing = [n for n in settings.property_names.values() if n not in schema]
    index = LibraryIndex(notion.iter_pages(settings.notion_database_id), settings.property_names)
    print(f"{len(index.pages)} pages in the library.\n")
    if missing:
        print("Columns the script expects but the database lacks (they are skipped):")
        print("  " + ", ".join(missing) + "\n")
    dupes = index.duplicate_isbns()
    print(f"ISBNs on more than one page: {len(dupes)}")
    for isbn13, pages in sorted(dupes.items()):
        print(f"  {isbn13}")
        for p in pages:
            print(f"     {p.title!r}  {p.url}")
    bad = [p for p in index.pages if p.bad_isbn_text]
    print(f"\nPages with an ISBN that fails its check digit: {len(bad)}")
    for p in bad:
        print(f"  {p.title!r}: {p.bad_isbn_text}  {p.url}")
    no_isbn = [p for p in index.pages if not p.has_isbn]
    print(f"\nPages with no ISBN (a scan can fill these in when title and author match): {len(no_isbn)}")
    print(f"\nNotion requests: {notion.requests_made}. ISBNdb requests: 0.")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("isbns", nargs="*", help="process these ISBNs instead of the scanner file")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--audit", action="store_true")
    ap.add_argument("--create-new", action="store_true",
                    help="create a new page even when an ISBN-less page has the same title")
    ap.add_argument("--no-email", action="store_true")
    args = ap.parse_args(argv)

    try:
        settings = load_settings(require_isbndb=not (args.audit or args.dry_run))
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    if args.create_new and not args.isbns:
        ap.error("--create-new needs the ISBN(s) to create")

    from_file = not args.isbns
    if from_file and not args.audit and not peek(settings.scanner_file) \
            and not (settings.data_dir / "processing.txt").is_file():
        return 0  # nothing queued: no network traffic at all

    notion = NotionAPI(settings.notion_token)
    if args.audit:
        return audit(settings, notion)

    isbndb = ISBNdbClient(settings.isbndb_api_key, settings.cache_file,
                          settings.isbndb_min_interval, settings.isbndb_cache_negative_days)

    try:
        with run_lock(settings.data_dir):
            if args.dry_run or not from_file:
                lines, processing = (peek(settings.scanner_file) if from_file else args.isbns), None
            else:
                lines, processing = claim(settings.scanner_file, settings.data_dir)
            if not lines:
                return 0

            processor = pipeline.Processor(settings, notion, isbndb, dry_run=args.dry_run)
            # If Notion is unreachable this raises, and the claimed scans stay in
            # data/processing.txt, which the next run picks up again.
            processor.load_library()
            outcomes = processor.process(lines, force_new=args.create_new)

            if not args.dry_run:
                if from_file:
                    requeue(settings.scanner_file, [o.scanned for o in outcomes if o.status == pipeline.RETRY])
                    processing.unlink(missing_ok=True)
                for o in outcomes:
                    if o.status == pipeline.INVALID:
                        append_record(settings.rejected_file, o.line())
                    elif o.status == pipeline.REVIEW:
                        append_record(settings.review_file, o.line().replace("\n", " "))
                pipeline.write_log(settings.log_file, outcomes)
    except AlreadyRunning as exc:
        print(f"Skipped: {exc}")
        return 0

    report = pipeline.summary(outcomes, isbndb, notion)
    if processor.missing_columns:
        report += "\nColumns not found in the database (skipped): " + ", ".join(processor.missing_columns)
    print(report)

    if settings.email and not args.dry_run and not args.no_email:
        counts = {s: sum(o.status == s for o in outcomes) for s, _ in pipeline.SECTIONS}
        subject = (f"Book library: {counts[pipeline.CREATED]} added, {counts[pipeline.FILLED]} completed, "
                   f"{counts[pipeline.EXISTS]} already owned, "
                   f"{counts[pipeline.REVIEW] + counts[pipeline.INVALID]} to check")
        try:
            send_summary(settings.email, subject, report)
        except Exception as exc:  # the library is already updated; don't fail the run
            print(f"Email not sent: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
