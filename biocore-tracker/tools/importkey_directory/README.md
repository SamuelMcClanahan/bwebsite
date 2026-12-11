# ImportKey company directory (round 56, 2026-12-10)

These scripts are a record of the round 56 job. They are stored as they ran, with one exception: `dir_scan.py` has
2 changes that the repair of `scan_suppliers.py` made necessary (see "Changes after the run"). The folder constant
`BASE` in each script points to the scratch folder of the session that ran them. Change `BASE` (and `REPO`) before a
new run.

## What the directory is

The `robots.txt` of importkey.com names site maps. One site map lists directory pages:
`https://importkey.com/companies/<country>/<letter>/<n>/page/<p>`. Each page is a table of 100 firms with the
company name, the exact address of the company page (`/i/<name>`), the total shipments and a "Last Updated" date.

- The directory is a part list. A firm with fewer than 4 shipments is not listed. It lists approximately 15% of
  the Taiwan pages that exist, 34% of the India pages and 28% of the Pakistan pages (measured with the supplier list).
- Names and addresses are cut at 35 characters. One firm can have many rows (one for each name form).
- "Last Updated" is not always the date of the newest row on the company page.

## Scripts

| File | Function | Network |
|---|---|---|
| `rk.py` | Access rules for all readers: one reader at a time (lock), a stop file that stays between runs, no request in the poll windows, one try for each address (journal), 4 s between requests, limits. | no |
| `dir_fetch.py` | Reads the directory pages that the site map lists. | yes |
| `sm_fetch.py` | Reads site map files that `robots.txt` or a saved site map index names. | yes |
| `dir_scan.py` | Reads the company page of each firm of a selection file. Each address must be in the directory. Uses `tracker.fetch`, `scan_suppliers.scan_one` and `correlate.score`. No redirect is followed. | yes |
| `dir_parse.py` | Parses the saved directory pages into `directory.jsonl`. | no |
| `dir_siblings.py` | Finds directory rows that are another name form of a firm in `suppliers.json`. | no |
| `dir_select.py` | Makes the selection files (`sel_*.json`) for `dir_scan.py`. | no |
| `dir_triage.py` | Triage of the page results (`dir_scan.jsonl`): season rows with a hidden buyer and goods words. | no |

Start the readers with `python3 -I -B <script> ...`. The saved pages are untrusted data.

## Checks

Two review passes by independent agents (round 56). Pass 1 found 6 high defects in the first versions. Pass 2 tested
the new versions offline with a fake `curl` (962 calls, 0 real requests) and gave replacement files that pass all its
tests (answer matrix 66 of 66). `rk.py`, `dir_fetch.py` and `dir_scan.py` are these replacement files.
`sm_fetch.py` has the same fixes but was not tested by an agent.

## Changes after the run

`dir_scan.py` uses `scan_suppliers.scan_one`. The repair of round 56 changed that function. `dir_scan.py` got 2 changes
to keep its rules:

1. `scan_one` gets its page name from `scan_suppliers.page_slug`. `dir_scan.py` puts its own function in that place:
   the page name is the name of the selection row, with no change. The request goes to the address that the journal
   has. The row has `slug_source` = `directory`. (Before the repair, `dir_scan.py` put its function in the place of
   `slug_variants`. `scan_one` does not call that function now.)
2. `scan_one` sets the key `fault` for an HTTP 200 answer with no content. That answer can be a soft block.
   `dir_scan.py` stops the host for it, as it did before. Only a page that the parser cannot read (an exception) is
   an exception from the stop "HTTP 200 with no records".

These 2 changes have tests with a stub in the place of curl (no request). `dir_scan.py` did not run on the network
after these changes.

## Data

`data/directory/directory_2026-12-10.jsonl.gz`: the directory rows read on 2026-12-10 (Taiwan, India and Pakistan
complete; Hong Kong and China in part at that time).
