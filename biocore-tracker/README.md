# BIOCORE game-piece tracker

This folder holds a script that polls public sources each day. Its job is to find
the game piece ("scoring element", AndyMark SKU am-5901) of the 2027 FIRST
Robotics Competition game BIOCORE before the kickoff on 2027-01-09.

## Files

| File | Function |
|---|---|
| `tracker.py` | Polls each source in `sources.json`. Saves what it sees. Writes `data/REPORT.md`. |
| `sources.json` | The list of sources and the watch words with their points. |
| `correlate.py` | Gives each import record a score for "is this AndyMark?" and "is this a game piece?". Writes `data/CORRELATION.md`. |
| `andymark_profile.json` | AndyMark's known shipping pattern (suppliers, forwarder, ports, bill of lading series, words). |
| `scan_suppliers.py` | Checks a list of candidate makers on ImportKey for 2026 shipments. Writes `data/SUPPLIER_SCAN.md`. |
| `suppliers.json` | The list of candidate makers, importers and forwarders. |
| `india_stats.py` | Reads the India government export statistics (balls to the USA, by month). Writes `data/INDIA_STATS.md`. No exporter names. |
| `models/` | 3D models (STEP, STL) and dimension tables of the candidate ball classes. Estimates only. |
| `FINDINGS.md` | The current analysis: facts, logic, candidates, manual checks. |
| `data/` | Saved state, snapshots, events and reports. |

## How to run

```bash
python3 tracker.py
```

```bash
python3 correlate.py
```

```bash
python3 scan_suppliers.py
```

The scripts use only Python 3 and `curl`. No packages are necessary.

### Supplier scan

`scan_suppliers.py` makes one request at most for each company in one run. It does not guess a page name.
The page name comes from the first of these sources that has one:

1. The value of `importkey_slug` in `suppliers.json`.
2. The page name that an earlier scan found for this name (`data/supplier_scan.json`).
3. The page name that the company directory of the site gives for this name
   (the newest file `data/directory/directory_*.jsonl.gz`).
4. The one page name that the name scheme of the site gives: lower case, each sequence of other characters
   is `-`, cut at 35 characters.

The result of each company has the key `slug_source` (`given`, `earlier`, `directory` or `scheme`).

If the newest directory file has a read fault (a cut file or damaged data), the scan uses no row of it. It then
uses the other 3 sources.

The scan makes one request at most for each address in one run. If 2 entries of `suppliers.json` have one page
name, the second entry uses the answer of the first entry. Its result has the key `same_page_as`.

The scan makes no request in the window of the scheduled poll (10:05 to 11:12 and 22:05 to 23:12 UTC). It tests
the time before each request, and it waits. It also waits in the 3 seconds before the window, because the
request can start 3 seconds after the test (the wait between 2 requests to one host). The scheduled poll starts
the scan after `tracker.py` is complete, with the switch `--after-poll`. With this switch the scan does not wait.
Use the switch only if no other reader of importkey.com runs.

With `--after-poll` the scan first reads `data/health.json`. If the poll stopped its requests to importkey.com
less than 2 hours ago (a refusal, a bot check, no answer, or 3 redirects), the scan makes no request. It prints
the cause, changes no file, and ends with exit code 0.

```bash
python3 scan_suppliers.py --after-poll
```

## What the tracker watches

1. **AndyMark store data.** The product file
   `andymark.com/products/biocore-frc-scoring-element-pre-order.json` gives the
   weight, images, text and variants of am-5901. The tracker reports each field
   that changes. It also reads the full catalog (`/products.json`) and reports
   each new product. In 2026 the real product page became public at kickoff, and
   in 2015 a listing became public one month early.
2. **FIRST pages and feeds.** Blog feeds, the Kit of Parts page (the box size
   and weight are "tbd" now), the Season Materials page, the Playing Field page,
   and the YouTube channels. The tracker also reads each new Team Blast email
   (2 at most for each poll). It gives an ALERT for the words pump, needle,
   inflate, deflate, bladder and for the item number of the piece. The results
   are in section 8 of `data/REPORT.md`.
3. **Chief Delphi.** Searches, the 2027 threads, new topics, and the Rumor Mill.
4. **Import records.** ImportKey company pages of AndyMark, its known
   suppliers, its forwarder, and FIRST. Each new record gets a correlation score.
5. **Distributors.** The Mexico distributor page for am-5901.

## How the scores work

`tracker.py` gives each change a score. The score is the sum of the points of
the watch words in the text, plus points for the type of change. A score of 40
or more is an alert. Alerts are at the top of `data/REPORT.md`.

`correlate.py` is for the case where AndyMark's name is hidden in the record.
It adds points for each part of the record that agrees with AndyMark's pattern
(known supplier, known forwarder, bill of lading series, ports, words in the
description). It gives a second score for "game piece" (foam, ball, toy words,
Taiwan origin, weight, date). The combined score is the geometric mean. The
report gives the cause of each point.

## How to add records by hand

Some sites do not let a script read them (ImportYeti, ImportGenius, Panjiva
search). You can read them in your browser. To give those records to the
correlation engine:

1. Copy the table rows into a file in `data/manual/`, for example
   `data/manual/importyeti_2026-12-09.csv`.
2. Make the first line the column names. These names are known:
   `date, shipper, consignee, notify, description, origin, port of unlading, destination, weight, quantity, bol, container, vessel, hs`.
3. Run `python3 correlate.py`.

## Rules the scripts obey

- Ordinary requests only. The user agent says that the client is a script.
- If a site gives a bot check or a login wall, the source goes into the manual
  checklist in `data/REPORT.md`. The scripts do not try to get around the block.
- The scripts wait between requests to the same host.
- The scripts follow no redirect for importkey.com. An HTTP 3xx answer is a fault for that address
  ("redirect not followed"). It gets no second try, and it is not "no page". After 3 such answers in one run
  the scripts make no more request to importkey.com in that run. The status of the source is then "error", not
  "blocked": a redirect is not a refusal.
- The poll records each such answer of a company page with the page name and the status. The record is an
  output line (`NOTE importkey.com <page name>: HTTP <status> redirect not followed`), an item of the key
  `redirects` in `data/state/importkey_companies.json` (the last 20 items), and the start of the health note
  (`redirects not followed: <page name> <status>`).
- The scripts do not guess the addresses of files that the owner has not published.

## Vessel watch

`sources.json` has a source `vessel_watch` (type `vessels`). It reads the public
vesselfinder.com pages of the 8 Yang Ming "YM U..." ships. These ships are in the
one weekly service (Kaohsiung to Los Angeles) that carried all known 2026 game
piece shipments. The result is in `data/VESSELS.md` and `data/vessel_log.jsonl`.

- An arrival in Los Angeles gives an event. US import records become public
  about 4 to 7 days after the arrival. Look for new records then.
- A record that names one of these ships gets 10 more points in `correlate.py`.

## Census watch (correlation when the names are hidden)

`census_watch.py` reads free US Census Bureau files: import totals for each month by product code, country of origin and state of destination. Manifest confidentiality does not hide these totals.

- Control: the 2026 FUEL ball shows as code 950300 (toys) from Taiwan. New Hampshire (FIRST): 0 kg in each month of 2025, then 19,308 kg in November 2025. Indiana (AndyMark): 23,517 kg in November 2025.
- The script keeps the rows for Indiana and New Hampshire in `data/census/state_in_nh.csv.gz`.
- It writes `data/CENSUS.md`: the control lines, and each product line that is new in the last months.
- The data is approximately 5 weeks behind. The November 2026 file comes in the first half of January 2027.

```bash
python3 census_watch.py
```

## Census detail watch

`census_detail.py` reads the 10-digit US Census import file (one file each month, free, no key). Each line gives the number of customs entries, the pieces, the value and the weight for one code, one country and one pair of districts. The control is correct: each AndyMark FUEL lot of 2025 is one line with 39,480 balls. The script looks for the India rugby ball lot (unlading district Norfolk). It writes `data/CENSUS_DETAIL.md`. The November 2026 file comes on 2027-01-07.

```bash
python3 census_detail.py
```
