#!/usr/bin/env python3
"""Supplier scan.

Reads suppliers.json (a list of candidate makers, importers and forwarders).
For each company it reads the public ImportKey page and reports:
  - the months of 2026 with shipments, compared with 2025
  - the newest records (buyer, goods, ports, bill of lading)
  - a correlation score for each record (see correlate.py)
  - a "signal" value: how unusual the 2026 season activity is

Output: data/SUPPLIER_SCAN.md and data/supplier_scan.json.
New records also go into data/shipments.jsonl.

Access rules (round 56):
  - One request at most for each company in one run, and no redirect. The scan does not guess a page name.
    The page name comes from the first of these sources that has one (see page_slug):
    suppliers.json, an earlier scan, the company directory of the site, the name scheme of the site.
  - One request at most for each address in one run. If 2 entries of the list have one page name, the second
    entry uses the answer of the first entry.
  - No request in the window of the scheduled poll (10:05 to 11:12 and 22:05 to 23:12 UTC). The scan tests the
    time directly before each request, and it waits. It also waits in the 3 seconds before the window, because
    tracker.fetch can wait for that time (the host delay) before the request starts.
  - --after-poll: the scheduled poll starts the scan directly after tracker.py is complete. No other reader runs
    then, and the scan does not wait. The scan first reads data/health.json. If the poll stopped its requests to
    importkey.com less than 2 hours ago (a refusal, or the stop rule), the scan makes no request.

Usage:
  python3 scan_suppliers.py                # scan each company not scanned in the last 20 hours
  python3 scan_suppliers.py --all          # scan all
  python3 scan_suppliers.py --after-poll   # no wait for the poll window (only for the scheduled poll)
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import re
import sys
import time
import zlib
from pathlib import Path

import correlate
import tracker

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
LIST = ROOT / "suppliers.json"
OUT_JSON = DATA / "supplier_scan.json"
OUT_MD = DATA / "SUPPLIER_SCAN.md"
HIDDEN = set()
SEASON = ["Aug 2026", "Sep 2026", "Oct 2026", "Nov 2026", "Dec 2026", "Jan 2027"]
PREV = ["Aug 2025", "Sep 2025", "Oct 2025", "Nov 2025", "Dec 2025", "Jan 2026"]


DIRECTORY = DATA / "directory"            # directory_<date>.jsonl.gz: the rows of the company directory of the site
SLUG_RX = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")      # the form of a page name. Use with fullmatch.
NAME_MAX = 35                             # the site cuts each name and each page name at 35 characters
POLL_STARTS = (10 * 60 + 17, 22 * 60 + 17)      # the minute of the day (UTC) at which a scheduled poll starts
HOST = "importkey.com"                    # the one host of the scan
POLL_SOURCE = "importkey_companies"       # the id of the source in sources.json that reads the company pages in the poll
POLL_STOP_AGE = dt.timedelta(hours=2)     # a stop of the poll that is older does not stop the scan (see poll_stop)
_directories: dict[str, dict] = {}        # path of a directory file -> its table (see load_directory)


def name_key(name: str) -> str:
    """The strict key that compares a list name with a directory name: upper case, each sequence of other
    characters is one space, cut at 35 characters (the directory names have this form and this cut)."""
    return re.sub(r"[^A-Z0-9]+", " ", name.upper()).strip()[:NAME_MAX].strip()


def scheme_slug(name: str) -> str:
    """The page name that the published scheme of the site gives for a name: lower case, each sequence of other
    characters is "-", cut at 35 characters, no "-" at the two ends. Each of the 37,052 directory rows of
    2026-12-10 agrees with this scheme."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower())[:NAME_MAX].strip("-")


def load_directory(folder: Path | None = None) -> dict:
    """name_key -> page name, from the newest file directory_*.jsonl.gz in data/directory. Empty if there is no file.
    If 2 or more rows with different page names have one key, the row with the newest "updated" date counts
    (equal dates: the first row of the file). The function makes no request. It reads each file one time.
    The function reads the full file before it uses a row. A file with a read fault (cut file, damaged data, bad
    checksum) gives an empty table: a part of a damaged file can hold a page name that the site did not publish.
    The scan then uses the other sources. A line that is not a row (not UTF-8, not JSON, no name) is not used."""
    files = sorted(Path(folder or DIRECTORY).glob("directory_*.jsonl.gz"))
    if not files:
        return {}
    path = str(files[-1])               # the date is in the file name: the last name is the newest file
    if path not in _directories:
        best: dict[str, tuple[str, str]] = {}       # key -> (updated, page name)
        try:
            with gzip.open(path, "rb") as f:
                data = f.read()                     # gzip tests the checksum at the end of the data
        except (OSError, EOFError, zlib.error) as e:
            print(f"directory file not read ({type(e).__name__}): {files[-1].name}. The scan uses no directory row.", flush=True)
            data = b""
        for raw in data.split(b"\n"):
            try:
                row = json.loads(raw.decode("utf-8"))
                slug, key, upd = row["slug"], name_key(row["name"]), str(row.get("updated") or "")
            except Exception:
                continue                            # a line that is not a row
            if key and isinstance(slug, str) and SLUG_RX.fullmatch(slug) and (key not in best or upd > best[key][0]):
                best[key] = (upd, slug)
        _directories[path] = {k: v[1] for k, v in best.items()}
    return _directories[path]


def page_slug(name: str, given: str = "", earlier: str = "", directory: dict | None = None) -> tuple[str, str]:
    """The one page name for a company, and the source of it. ("", "") if no source has one.
    The sequence of the sources:
      "given"      the value of importkey_slug in suppliers.json
      "earlier"    the page name that an earlier scan found for this name (data/supplier_scan.json)
      "directory"  the page name that the company directory of the site gives for this name (name_key)
      "scheme"     the one page name that the scheme of the site gives (scheme_slug). No other variant.
    A value that does not have the form of a page name is not used.
    directory: the table of load_directory(). None = the function reads the newest file."""
    for slug, source in ((given, "given"), (earlier, "earlier")):
        if isinstance(slug, str) and SLUG_RX.fullmatch(slug):
            return slug, source
    table = load_directory() if directory is None else directory
    slug = table.get(name_key(name), "")
    if isinstance(slug, str) and SLUG_RX.fullmatch(slug):
        return slug, "directory"
    slug = scheme_slug(name)
    return (slug, "scheme") if slug else ("", "")


def slug_variants(name: str, given: str = "", earlier: str = "", directory: dict | None = None) -> list[str]:
    """The old name of page_slug(). The list has 0 items or 1 item: the scan makes no variants (round 56)."""
    slug = page_slug(name, given, earlier, directory)[0]
    return [slug] if slug else []


def read_page(slug: str, wait=None) -> dict:
    """The one request for one page name, and no redirect. wait: see scan_one().
    The result has the data of the page ("rows", "chart", "latest_cartons"), or it has the cause of no data:
    "error" (the scan must stop: a refusal, or the stop rule), "fault" (no page answer: an HTTP 3xx answer that the
    scan did not follow, a server fault, an answer with no content), or no key (the site has no page with this name)."""
    page: dict = {}
    if wait:
        wait()
    r = tracker.fetch(f"https://importkey.com/i/{slug}", redirect=False)
    if r.blocked:
        page["error"] = f"blocked HTTP {r.status}"
        return page
    if 300 <= r.status < 400:
        page["fault"] = f"redirect not followed HTTP {r.status}"
    elif r.status and not r.ok and r.status not in (404, 410):
        page["fault"] = f"no page answer HTTP {r.status}"
    if "importkey.com" in tracker._host_stopped:
        # No answer (timeout, reset, cut answer) or 3 redirects: tracker.py makes no more request to the host in this run.
        # Without this stop, the scan records each next company as "not found".
        page["error"] = "no more request to importkey.com in this run (" + tracker._host_stopped["importkey.com"][:120] + ")"
        return page
    if page.get("fault") or not r.ok or "No data found" in r.text:
        return page
    rows, chart = tracker._importkey_parse(r.text)
    if not rows and not chart:
        return page
    # the page header gives the carton count of the newest shipment ("Latest Cargo N CTN")
    m = re.search(r'Latest Cargo</div>\s*<div class="value">\s*([\d,]+)\s*CTN', r.text)
    page.update({"rows": rows, "chart": chart, "latest_cartons": int(m.group(1).replace(",", "")) if m else None})
    return page


def scan_one(c: dict, prof: dict, ts: str, earlier: str = "", directory: dict | None = None, wait=None,
             pages: dict | None = None) -> dict:
    """One company: one request at most, and no redirect.
    earlier, directory: see page_slug(). wait: a function with no parameter. The scan calls it directly before the
    request (main() gives wait_for_poll).
    pages: page name -> the result of read_page() in this run. main() gives one table for the full run: if 2 entries
    of the list have one page name, the second entry gets no request. It uses the answer of the first entry, and its
    result has the key "same_page_as" (the name of the first entry).
    Keys of the result: "slug_source" (the source of the page name), "asked_slug" (the page name of the request).
    "fault": the site gave no page answer (an HTTP 3xx answer that the scan did not follow, a server fault). A fault
    does not stop the scan, and it is not "no page". "error": the scan must stop (a refusal, or the stop rule)."""
    res = {"name": c["name"], "role": c.get("role", ""), "country": c.get("country", ""),
           "products": c.get("products", ""), "scanned": ts, "found": False,
           "given_slug": c.get("importkey_slug", "")}
    slug, res["slug_source"] = page_slug(c["name"], c.get("importkey_slug", ""), earlier, directory)
    if not slug:
        return res
    res["asked_slug"] = slug
    page = pages.get(slug) if pages else None
    if page is None:
        page = dict(read_page(slug, wait), name=c["name"])
        if pages is not None:
            pages[slug] = page
    else:
        res["same_page_as"] = page["name"]
    res.update({k: page[k] for k in ("fault", "error") if k in page})
    if "chart" not in page:
        return res
    rows, chart = page["rows"], page["chart"]
    res.update({"found": True, "slug": slug, "url": f"https://importkey.com/i/{slug}", "chart": chart})
    res["latest_cartons"] = page["latest_cartons"]
    season = sum(int(chart.get(m, 0) or 0) for m in SEASON)
    prev = sum(int(chart.get(m, 0) or 0) for m in PREV)
    all2026 = {m: v for m, v in chart.items() if m.endswith("2026")}
    res.update({"season_2026": season, "season_2025": prev, "months_2026": all2026})
    recs = []
    for row in rows:
        rec = dict(row, source="importkey", source_url=res["url"], page_role=c.get("role", ""), first_seen=ts)
        sc = correlate.score(rec, prof)
        recs.append({"rec": rec, "score": sc})
    res["records"] = recs
    best = max((x["score"]["combined"] for x in recs if x["score"]["in_window"]), default=0)
    hidden = sum(1 for x in recs if x["score"]["in_window"] and
                 (x["rec"]["consignee"] or "").strip().lower() in prof["hidden_markers"])
    # signal: new season activity, activity where there was none last year, hidden buyers, high scores
    sig = 0
    if season and not prev:
        sig += 30
    elif season > prev * 1.5 and season - prev >= 2:
        sig += 15
    if season:
        sig += 10
    sig += min(30, hidden * 15)
    sig += best // 2
    if hidden and (res["latest_cartons"] or 0) >= 600:
        sig += 15                           # a large newest lot and a hidden buyer in the season
    if c.get("role") in ("us_importer", "forwarder", "distributor") and season > 50:
        sig = min(sig, best // 2 + 10)      # a large importer always has activity
    res["signal"] = min(100, sig)
    res["best_score"] = best
    res["hidden_buyers"] = hidden
    return res


def in_poll_window(n: dt.datetime) -> bool:
    """True in the window of a scheduled poll: from 12 minutes before its start to 55 minutes after its start.
    This is 10:05 to 11:12 and 22:05 to 23:12 UTC. The start minute is in the window, the end minute is not.
    The poll reads the same site from 10:17 and 22:17 UTC, and it can take approximately 45 minutes."""
    if n.tzinfo:
        n = n.astimezone(dt.timezone.utc)
    m = n.hour * 60 + n.minute
    return any(s - 12 <= m < s + 55 for s in POLL_STARTS)


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def wait_for_poll(clock=None, sleep=None) -> None:
    """Two readers at the same time would halve the gap between requests, so the scan waits while the window of the
    scheduled poll is open. The scan calls this directly before each request.
    After this function, tracker.fetch can wait for the host delay (3 seconds at most) before the request starts.
    Thus the function also waits if the time after the host delay is in the window.
    clock: a function that gives the time (UTC). sleep: a function that waits for a count of seconds. A test gives its
    own functions, thus it has no real wait."""
    clock = clock or utc_now
    sleep = sleep or time.sleep
    delay = dt.timedelta(seconds=tracker.HOST_DELAYS.get(HOST, tracker.HOST_DELAY_S))
    told = False
    while in_poll_window(clock()) or in_poll_window(clock() + delay):
        if not told:
            print("the window of the scheduled poll is open: the scan waits (no request)", flush=True)
            told = True
        sleep(60)


def poll_stop(clock=None) -> str:
    """The cause, if the last scheduled poll stopped its requests to importkey.com less than 2 hours ago. "" if not.
    The function reads data/health.json (the file that tracker.py writes). It makes no request.
    A stop is: the record of the company pages has the status "blocked", or its note starts with "STOPPED at"
    (a refusal, a bot check, no answer, or 3 redirects). The record of a different page of the host counts also: the
    status "blocked", or a note that says that the run stopped for the host.
    The scan is a new process. Without this test it does not know of the stop, and it makes 1 to 3 requests more.
    No file, no record or no time in a record: the function gives "" (the scan runs, as before round 56)."""
    try:
        health = json.loads(tracker.HEALTH.read_text())
        items = sorted(health.items()) if isinstance(health, dict) else []
    except Exception:
        return ""
    n = (clock or utc_now)()
    if n.tzinfo is None:
        n = n.replace(tzinfo=dt.timezone.utc)
    for sid, h in items:
        try:
            if sid != POLL_SOURCE and not str(h.get("url") or "").startswith(f"https://{HOST}/"):
                continue
            note, ts = str(h.get("note") or ""), dt.datetime.strptime(h["ts"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
        except Exception:
            continue                    # not a record of the tracker
        if (h.get("status") == "blocked" or note.startswith("STOPPED at") or f"the run stopped for {HOST}" in note) \
                and abs(n - ts) < POLL_STOP_AGE:
            return f"{sid}, {h['ts']}: {h.get('status')}: {note[:160]}"
    return ""


def main(argv: list | None = None, clock=None, sleep=None) -> int:
    """argv: the command line (None = the command line of the process). clock, sleep: see wait_for_poll()."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--after-poll", action="store_true",
                    help="no wait for the poll window: the scheduled poll starts the scan after tracker.py is complete")
    a = ap.parse_args(argv)
    if a.after_poll:
        cause = poll_stop(clock)
        if cause:
            # The scan changes no file. The next scan asks for these companies.
            print(f"no request: the scheduled poll stopped its requests to {HOST} ({cause}). The scan does not run.", flush=True)
            return 0
    wait = None if a.after_poll else (lambda: wait_for_poll(clock, sleep))
    companies = json.loads(LIST.read_text())["companies"]
    prof = correlate.load_profile()
    global HIDDEN
    HIDDEN = set(prof["hidden_markers"])
    old = {x["name"]: x for x in (json.loads(OUT_JSON.read_text()) if OUT_JSON.exists() else [])}
    ts = tracker.now()
    cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
    seen_keys = set()
    ship = DATA / "shipments.jsonl"
    if ship.exists():
        for line in ship.read_text().splitlines():
            try:
                r = json.loads(line)
                seen_keys.add((r.get("bol"), r.get("arrival_date"), (r.get("description") or "")[:40]))
            except Exception:
                pass
    results = []
    pages: dict[str, dict] = {}     # page name -> the answer of this run (see scan_one): one request for one address
    for i, c in enumerate(companies):
        prev = old.get(c["name"])
        renamed = (prev and not prev.get("found") and c.get("importkey_slug")
                   and prev.get("given_slug", "") != c["importkey_slug"])   # a corrected page name
        tried = max(prev.get("scanned", ""), (prev.get("last_try") or {}).get("scanned", "")) if prev else ""
        if prev and not a.all and not renamed and tried > cutoff:
            results.append(prev)
            continue
        was = prev if prev and prev.get("found") and prev.get("slug") else None
        res = scan_one(c, prof, ts, was["slug"] if was else "", None, wait, pages)
        if was and not res["found"] and (res.get("fault") or res.get("error") or res.get("asked_slug") != was["slug"]):
            # The page that the earlier scan found got no page answer, or the scan asked for a different page name
            # that has no page. This does not show that the found page is gone: the earlier result stays.
            results.append(dict(was, last_try={k: res[k] for k in ("scanned", "slug_source", "asked_slug", "same_page_as", "fault", "error")
                                               if k in res}))
        else:
            results.append(res)
        for x in res.get("records", []):
            r = x["rec"]
            k = (r.get("bol"), r.get("arrival_date"), (r.get("description") or "")[:40])
            if k not in seen_keys:
                seen_keys.add(k)
                with ship.open("a") as f:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"[{i + 1}/{len(companies)}] {'ok ' if res['found'] else '!! ' if res.get('fault') else '-- '} signal={res.get('signal', 0):3} "
              f"season26={res.get('season_2026', '')!s:4} season25={res.get('season_2025', '')!s:4} {c['name'][:50]}",
              flush=True)
        if res.get("error"):
            print("stopped:", res["error"])
            break
        if (i + 1) % 20 == 0:       # save the progress, so that a stop does not lose the work
            part = {r["name"] for r in results}
            OUT_JSON.write_text(json.dumps(results + [old[n] for n in old if n not in part],
                                           indent=1, ensure_ascii=False))
    done = {r["name"] for r in results}
    results += [old[n] for n in old if n not in done]
    OUT_JSON.write_text(json.dumps(results, indent=1, ensure_ascii=False))
    found = [r for r in results if r.get("found")]
    found.sort(key=lambda r: -r.get("signal", 0))
    L = ["# Supplier scan", "", f"Made (UTC): {ts}", "",
         f"Companies in the list: {len(results)}. Companies with a public import-record page: {len(found)}.", "",
         "**Signal** is high when a company has shipments to the US in Aug 2026 to Jan 2027 that it did not "
         "have one year before, when the buyer is hidden, or when a record agrees with AndyMark's pattern.", "",
         "| Signal | Company | Role | Aug-Jan 2026/27 | Aug-Jan 2025/26 | Hidden buyers | Best record score | Cartons of the newest lot | Months of 2026 |",
         "|---|---|---|---|---|---|---|---|---|"]
    for r in found:
        months = ", ".join(f"{m.split()[0]}:{v}" for m, v in sorted(
            r.get("months_2026", {}).items(), key=lambda kv: dt.datetime.strptime(kv[0], "%b %Y")))
        L.append(f"| {r.get('signal', 0)} | [{r['name'][:44]}]({r['url']}) | {r.get('role', '')} | {r.get('season_2026', 0)} | "
                 f"{r.get('season_2025', 0)} | {r.get('hidden_buyers', 0)} | {r.get('best_score', 0)} | "
                 f"{r.get('latest_cartons') or ''} | {months} |")
    L += ["", "## Newest records of the 25 companies with the highest signal", ""]
    for r in found[:25]:
        L.append(f"### {r['name']} (signal {r.get('signal', 0)})")
        L.append(f"{r.get('products', '')}")
        for x in r.get("records", []):
            rec, sc = x["rec"], x["score"]
            L.append(f"- {rec['arrival_date']} | buyer: {rec['consignee'] if (rec['consignee'] or '').strip().lower() not in HIDDEN else '(hidden)'} | {rec['description'][:90]} | "
                     f"{rec['origin_port'][:20]} > {rec['us_port'][:20]} | {rec['bol']} | score {sc['combined']}")
        L.append("")
    cause = {r["name"]: (r.get("last_try") or r).get("fault") or (r.get("last_try") or r).get("error") or "" for r in results}
    missing = [r["name"] for r in results if not r.get("found") and not cause[r["name"]]]
    L += ["## Companies with no public import-record page", "",
          "No page was found under the one page name that the scan asked for. This does not prove that the company has "
          "no US shipments: the name in the customs data can be different.", "",
          ", ".join(missing) or "None."]
    L += ["", "## Companies with no page answer in the last scan", "",
          "The site gave no page answer for these companies (a redirect that the scan does not follow, a server fault, "
          "or a stop of the scan). This is not \"no page\". A result of an earlier scan stays in the table. "
          "A later scan asks again.", "",
          ", ".join(f"{n} ({c})" for n, c in cause.items() if c) or "None."]
    stale = [f"{r['name']} (asked: {r['last_try'].get('asked_slug', '')}, found earlier: {r['slug']})" for r in results
             if r.get("found") and r.get("last_try") and not cause[r["name"]]]
    L += ["", "## Companies with a wrong page name in suppliers.json", "",
          "The page name of importkey_slug has no page. An earlier scan found a page with a different name. That result "
          "stays in the table, but the scan does not read that page again. Correct importkey_slug in suppliers.json.", "",
          "; ".join(stale) or "None."]
    OUT_MD.write_text("\n".join(L) + "\n")
    correlate.write_report()
    print(f"\nReport: {OUT_MD}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
