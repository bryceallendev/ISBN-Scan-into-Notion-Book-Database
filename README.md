# ISBN Scan into Notion Book Database

Scan a book's barcode with a USB barcode scanner, and the book is added to your
Notion book-library database with details looked up from [ISBNdb](https://isbndb.com).

It is built to run unattended on a Raspberry Pi as two pieces:

| Piece | What it does | How it runs |
|---|---|---|
| `scan_listener.py` | Receives each scan, checks the ISBN, adds it to `data/scanner.txt` | Left running in IDLE or a terminal |
| `process_scans.py` | Takes the queued ISBNs, checks your library, looks up new books, writes to Notion | A cron job every 1–5 minutes |

## What happens to each scan

1. **Check digit.** Mis-scans and typos fail the ISBN check digit and are
   rejected on the spot (with a beep in the listener). They never reach Notion
   or ISBNdb. ISBN-10s are converted to ISBN-13.
2. **Already in your library?** The ISBN is compared with every ISBN in the
   database (hyphens and ISBN-10/13 form don't matter). If the book is there,
   it is left alone, and **no ISBNdb request is made**.
3. **ISBNdb lookup.** Only for books not yet in the library. Answers are cached
   in `data/isbndb_cache.json`, so a retry or a rescan never pays twice.
4. **A page with no ISBN, same title and author?** If exactly one such page
   exists (for example, one you typed in by hand), the scan fills in its
   **empty** fields only. Nothing you already entered is changed.
5. **Otherwise** a new page is created (Status "Ready to Start", Number of
   Copies 1, For Future Review checked, cover image).

The script never overwrites a page that already has a different ISBN (a
different edition), and never treats "Dune" and "Dune Messiah" as the same
book. When it isn't sure, it writes nothing and lists the book in
`data/needs_review.txt` and in the summary email.

## Setup

Requires Python 3.9+.

```bash
git clone https://github.com/bryceallendev/ISBN-Scan-into-Notion-Book-Database.git
cd ISBN-Scan-into-Notion-Book-Database
python3 -m pip install -r requirements.txt
cp .env.example .env
```

Then fill in `.env`:

* `NOTION_TOKEN`: create an internal integration at
  <https://www.notion.so/profile/integrations>, then open your book database in
  Notion → `•••` → *Connections* → add the integration.
* `NOTION_DATABASE_ID`: the 32-character ID in the database's URL.
* `ISBNDB_API_KEY`: from your ISBNdb account.
* Optional: `SMTP_*` and `EMAIL_*` for a summary email after each run that
  processed scans (for Gmail, use an App Password).

`.env` is ignored by git. Never commit real keys.

### Notion database columns

The script expects these columns by default. Any that are missing are skipped,
and their types are read from the database, so a text column instead of a
multi-select still works:

`Name`, `Author(s)`, `ISBN 13`, `ISBN 10`, `Publisher(s)`, `Genre(s)`,
`Type(s)`, `Page Count`, `Edition`, `Publication Date`, `MSRP`,
`For Future Review`, `Status`, `Number of Copies`

To use different column names, copy `property_map.example.json` to
`property_map.json`, edit the right-hand names, and set
`NOTION_PROPERTY_MAP=property_map.json` in `.env`.

## Running it

Start the listener (in IDLE: open `scan_listener.py` and press F5):

```bash
python3 scan_listener.py
```

Schedule the processor. Example cron entry, every 2 minutes (`crontab -e`):

```
*/2 * * * * cd /home/pi/ISBN-Scan-into-Notion-Book-Database && /usr/bin/python3 process_scans.py >> data/cron.log 2>&1
```

When nothing is queued, the job exits immediately without contacting Notion,
ISBNdb or the mail server.

### Useful commands

```bash
python3 process_scans.py --dry-run                    # preview; writes nothing, makes no billed ISBNdb calls
python3 process_scans.py --audit                      # find duplicate or invalid ISBNs already in Notion
python3 process_scans.py 9780441013593                # process specific ISBNs
python3 process_scans.py --create-new 9780441013593   # a "needs review" book really is a separate page
python3 -m pytest                                     # run the tests (pip install -r requirements-dev.txt)
```

## Files in `data/` (not committed)

| File | Contents |
|---|---|
| `scanner.txt` | Scans waiting to be processed |
| `processing.txt` | Scans claimed by a run in progress (picked up again if a run crashes) |
| `isbndb_cache.json` | Saved ISBNdb answers, so no ISBN is paid for twice |
| `needs_review.txt` | Books the script would not decide on its own |
| `rejected_scans.txt` | Scans that failed the check digit |
| `scan_log.jsonl` | One line per processed scan |

## Costs

ISBNdb bills per request. This script makes at most one request per *new*
ISBN: owned books, repeats, typos and retries cost nothing. Each summary
reports how many billed requests the run made. Calls are spaced 1.1 s apart
for ISBNdb Basic's one-call-per-second limit (`ISBNDB_MIN_INTERVAL_SECONDS`).

## Legacy

`legacy/` holds the original Pipedream workflow steps and the earlier
single-file script, for reference only.

## License

This project is licensed under the [MIT License](LICENSE). You may use, copy,
modify, distribute, and use the software commercially, subject to the terms
of that license.

Third-party dependencies and services remain subject to their own licenses
and terms.
