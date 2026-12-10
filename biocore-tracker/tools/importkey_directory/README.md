# ImportKey company directory (round 56, 2026-12-10)

These scripts are a record of the round 56 job. They are stored as they ran. The folder constant `BASE` in each
script points to the scratch folder of the session that ran them. Change `BASE` (and `REPO`) before a new run.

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

## Data

`data/directory/directory_2026-12-10.jsonl.gz`: the directory rows read on 2026-12-10 (Taiwan, India and Pakistan
complete; Hong Kong and China in part at that time).
