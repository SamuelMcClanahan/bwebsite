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

Usage:
  python3 scan_suppliers.py            # scan each company not scanned in the last 20 hours
  python3 scan_suppliers.py --all      # scan all
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import time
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


def slug_variants(name: str, given: str = "") -> list[str]:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    out = [given] if given else []
    for s in (base, base[:35].strip("-"), base[:34].strip("-"),
              re.sub(r"-(co-ltd|co-ltd-|ltd|inc|corp|corporation|company|llc)$", "", base)):
        if s and s not in out:
            out.append(s)
    return out


def scan_one(c: dict, prof: dict, ts: str) -> dict:
    res = {"name": c["name"], "role": c.get("role", ""), "country": c.get("country", ""),
           "products": c.get("products", ""), "scanned": ts, "found": False,
           "given_slug": c.get("importkey_slug", "")}
    for slug in slug_variants(c["name"], c.get("importkey_slug", "")):
        r = tracker.fetch(f"https://importkey.com/i/{slug}")
        if r.blocked:
            res["error"] = f"blocked HTTP {r.status}"
            return res
        if "importkey.com" in tracker._host_stopped:
            # No answer (timeout, reset, cut answer): tracker.py makes no more request to the host in this run.
            # Without this stop, the scan records each next company as "not found".
            res["error"] = "no more request to importkey.com in this run (" + tracker._host_stopped["importkey.com"][:120] + ")"
            return res
        if not r.ok or "No data found" in r.text:
            continue
        rows, chart = tracker._importkey_parse(r.text)
        if not rows and not chart:
            continue
        res.update({"found": True, "slug": slug, "url": f"https://importkey.com/i/{slug}", "chart": chart})
        # the page header gives the carton count of the newest shipment ("Latest Cargo N CTN")
        m = re.search(r'Latest Cargo</div>\s*<div class="value">\s*([\d,]+)\s*CTN', r.text)
        res["latest_cartons"] = int(m.group(1).replace(",", "")) if m else None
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
    return res


def wait_for_poll() -> None:
    """The scheduled poll reads the same site at 10:17 and 22:17 UTC. Two readers at the same time
    would halve the gap between requests, so the scan stops while the poll runs."""
    while True:
        n = dt.datetime.now(dt.timezone.utc)
        if n.hour in (10, 22) and 12 <= n.minute < 32:
            time.sleep(60)
        else:
            return


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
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
    for i, c in enumerate(companies):
        prev = old.get(c["name"])
        renamed = (prev and not prev.get("found") and c.get("importkey_slug")
                   and prev.get("given_slug", "") != c["importkey_slug"])   # a corrected page name
        if prev and not a.all and not renamed and prev.get("scanned", "") > cutoff:
            results.append(prev)
            continue
        wait_for_poll()
        res = scan_one(c, prof, ts)
        results.append(res)
        for x in res.get("records", []):
            r = x["rec"]
            k = (r.get("bol"), r.get("arrival_date"), (r.get("description") or "")[:40])
            if k not in seen_keys:
                seen_keys.add(k)
                with ship.open("a") as f:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"[{i + 1}/{len(companies)}] {'ok ' if res['found'] else '-- '} signal={res.get('signal', 0):3} "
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
    missing = [r["name"] for r in results if not r.get("found")]
    L += ["## Companies with no public import-record page", "",
          "No page was found under the names that the scan tried. This does not prove that the company has "
          "no US shipments: the name in the customs data can be different.", "",
          ", ".join(missing) or "None."]
    OUT_MD.write_text("\n".join(L) + "\n")
    correlate.write_report()
    print(f"\nReport: {OUT_MD}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
