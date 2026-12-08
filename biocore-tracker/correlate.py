#!/usr/bin/env python3
"""Correlation engine.

Problem: AndyMark's name is hidden in US import records made after about
February 2026. The other parts of each record stay public: the goods
description, the ports, the dates, the weight, the bill of lading number, and
frequently the supplier name.

This program gives each shipment record two scores from 0 to 100:

  andymark   = how well the record agrees with AndyMark's known shipping pattern
  game_piece = how well the goods agree with a game piece (not routine parts)

and one combined score. It also gives the cause of each point, so that a person
can check the logic.

Input:
  data/shipments.jsonl        records that tracker.py collected
  data/manual/*.csv|*.tsv|*.txt   records that you copied from a site in your browser
                              (first line = column names; see README)
Pattern:
  andymark_profile.json

Usage:
  python3 correlate.py            # write data/CORRELATION.md
  python3 correlate.py --min 30   # show only records with a combined score of 30 or more
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
SHIPMENTS = DATA / "shipments.jsonl"
MANUAL = DATA / "manual"
OUT = DATA / "CORRELATION.md"
PROFILE = ROOT / "andymark_profile.json"

FIELDS = ["arrival_date", "shipper", "consignee", "notify_party", "description", "origin_port",
          "us_port", "destination", "weight_kg", "quantity", "bol", "container", "vessel",
          "hs_code", "source", "source_url"]

# Column names that sites use, mapped to our field names.
ALIASES = {
    "arrival_date": ["date", "arrival date", "arrival", "actual arrival date", "eta", "shipment date"],
    "shipper": ["shipper", "supplier", "shipper name", "supplier name", "exporter", "seller"],
    "consignee": ["consignee", "buyer", "importer", "consignee name", "customer", "company"],
    "notify_party": ["notify", "notify party", "notify party name"],
    "description": ["description", "product description", "details", "cargo description", "goods", "product", "commodity"],
    "origin_port": ["origin", "port of lading", "foreign port", "foreign port of lading", "loading port", "pol", "origin port"],
    "us_port": ["port of unlading", "us port", "discharge port", "pod", "port of discharge", "destination port", "unlading port"],
    "destination": ["destination", "place of receipt", "place of delivery", "final destination", "consignee address", "address"],
    "weight_kg": ["weight", "weight (kg)", "weight kg", "gross weight", "kg", "weight in kg"],
    "quantity": ["quantity", "qty", "cartons", "pieces", "packages", "manifest quantity", "quantity unit"],
    "bol": ["bol", "bill of lading", "bill of lading number", "b/l", "master bill of lading", "house bill of lading", "bl number"],
    "container": ["container", "container number", "containers"],
    "vessel": ["vessel", "vessel name", "ship"],
    "hs_code": ["hs", "hs code", "hts", "hs codes", "hts code"],
}


def _find(words: dict, text: str) -> list[tuple[str, int]]:
    out = []
    for w, pts in words.items():
        if w.startswith("re:"):
            if re.search(w[3:], text, re.I):
                out.append((w[3:], pts))
        elif w.lower() in text:
            out.append((w, pts))
    return out


def _num(v) -> float | None:
    if v in (None, ""):
        return None
    m = re.search(r"[\d,]+(\.\d+)?", str(v))
    return float(m.group(0).replace(",", "")) if m else None


def _date(v) -> dt.date | None:
    s = str(v or "").strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d", "%b %d, %Y", "%B %d, %Y", "%d-%b-%Y"):
        try:
            return dt.datetime.strptime(s[:20].strip(), fmt).date()
        except ValueError:
            pass
    m = re.search(r"(20\d\d)-(\d\d)-(\d\d)", s)
    return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def score(rec: dict, prof: dict) -> dict:
    """Return {'andymark': n, 'game_piece': n, 'combined': n, 'label': s, 'why': [..]}."""
    why: list[str] = []
    am = gp = 0
    cons = (rec.get("consignee") or "").strip().lower()
    ship = (rec.get("shipper") or "").strip().lower()
    desc = (rec.get("description") or "").lower()
    notify = (rec.get("notify_party") or "").lower()
    origin = (rec.get("origin_port") or "").lower()
    usport = (rec.get("us_port") or "").lower()
    dest = (rec.get("destination") or "").lower()
    bol = (rec.get("bol") or "").upper()
    alltext = " ".join([desc, notify, dest])

    direct = any(n in cons for n in prof["consignee_names"]) or any(n in notify for n in prof["consignee_names"])
    hidden = cons in prof["hidden_markers"]
    if direct:
        am = 100
        why.append("AM +100: the record names AndyMark")
    else:
        if hidden:
            am += 10
            why.append("AM +10: the buyer name is hidden or blank (this agrees with AndyMark's confidential status)")
        elif any(f in cons for f in prof["forwarders"]):
            why.append("AM +0: the named buyer is a freight forwarder that AndyMark uses (master bill; the true buyer is not shown)")
        elif cons:
            am -= 45
            why.append(f"AM -45: the record names a different buyer ({rec.get('consignee')})")
        for name, info in prof["suppliers"].items():
            if name in ship:
                am += info["points"]
                why.append(f"AM +{info['points']}: supplier is a known AndyMark supplier ({name})")
                break
        for name, pts in prof["forwarders"].items():
            if name in notify or name in cons or name in ship:
                am += pts
                why.append(f"AM +{pts}: forwarder is one that AndyMark used ({name})")
        for w, pts in _find(prof["desc_andymark"], alltext):
            am += pts
            why.append(f"AM +{pts}: text contains '{w}'")
        for w, pts in _find(prof["destinations"], dest + " " + notify):
            am += pts
            why.append(f"AM +{pts}: destination text contains '{w}'")
        for w, pts in _find(prof["origin_ports"], origin):
            am += pts
            why.append(f"AM +{pts}: origin port {w}")
            break
        for w, pts in _find(prof["us_ports"], usport):
            am += pts
            why.append(f"AM +{pts}: US port {w}")
            break
        for pre, pts in prof["bol_prefixes"].items():
            if bol.startswith(pre):
                am += pts
                why.append(f"AM +{pts}: bill of lading series {pre} (same carrier office as the 2026 FUEL shipments)")
        vessel = str(rec.get("vessel") or "").lower()
        for w, pts in _find(prof.get("vessels", {}), vessel):
            am += pts
            why.append(f"AM +{pts}: vessel {w.upper()} is in the service that carried the 2026 FUEL shipments")
            break

    d = _date(rec.get("arrival_date"))
    in_window = False
    if d:
        ws, we = _date(prof["window"]["start"]), _date(prof["window"]["end"])
        in_window = ws <= d <= we
        if in_window:
            gp += 20
            why.append("GP +20: arrival date is in the 2027-season window")
            if d.month in prof["season_months"]:
                gp += 10
                why.append("GP +10: arrival month is one in which game pieces arrived in past years")
        else:
            gp -= 60
            why.append("GP -60: arrival date is outside the 2027-season window")

    for name, info in prof["suppliers"].items():
        if name in ship and info.get("game_piece"):
            gp += info["game_piece"]
            why.append(f"GP {info['game_piece']:+d}: supplier {name} ({info.get('note', '')[:60]})")
            break
    hits = _find(prof["desc_game_piece"], desc)
    if hits:
        best = sorted(hits, key=lambda x: -x[1])[:3]
        for w, pts in best:
            gp += pts
            why.append(f"GP +{pts}: description contains '{w}'")
    for w, pts in sorted(_find(prof["desc_routine"], desc), key=lambda x: x[1])[:2]:
        gp += pts
        why.append(f"GP {pts}: description contains routine part word '{w}'")
    if any(p in origin for p in prof["taiwan_ports"]):
        gp += 10
        why.append("GP +10: origin is Taiwan (the 2026 piece came from Taiwan)")
    kg = _num(rec.get("weight_kg"))
    if kg:
        lo, hi = prof["game_piece_weight_kg"]
        if lo <= kg <= hi:
            gp += 10
            why.append(f"GP +10: weight {kg:.0f} kg is in the estimated range {lo} to {hi} kg")
        elif kg < lo / 5:
            gp -= 15
            why.append(f"GP -15: weight {kg:.0f} kg is too small for a full game-piece shipment")

    am = max(0, min(100, am))
    gp = max(0, min(100, gp))
    combined = round((am * gp) ** 0.5) if am and gp else 0
    label = ("VERY LIKELY" if combined >= 75 else "LIKELY" if combined >= 55 else
             "POSSIBLE" if combined >= 35 else "WEAK")
    return {"andymark": am, "game_piece": gp, "combined": combined, "label": label,
            "direct": direct, "in_window": in_window, "why": why}


def load_profile() -> dict:
    return json.loads(PROFILE.read_text())


def read_shipments() -> list[dict]:
    recs = []
    if SHIPMENTS.exists():
        for line in SHIPMENTS.read_text().splitlines():
            try:
                recs.append(json.loads(line))
            except Exception:
                pass
    if MANUAL.exists():
        for f in sorted(MANUAL.iterdir()):
            if f.suffix.lower() not in (".csv", ".tsv", ".txt"):
                continue
            text = f.read_text(errors="replace")
            first = text.splitlines()[0] if text.strip() else ""
            delim = "\t" if first.count("\t") >= first.count(",") and "\t" in first else ","
            rows = list(csv.reader(text.splitlines(), delimiter=delim))
            if len(rows) < 2:
                continue
            head = [h.strip().lower() for h in rows[0]]
            colmap = {}
            for field, names in ALIASES.items():
                for i, h in enumerate(head):
                    if h == field or h in names:
                        colmap.setdefault(field, i)
            for row in rows[1:]:
                if not any(c.strip() for c in row):
                    continue
                rec = {fld: (row[i].strip() if i < len(row) else "") for fld, i in colmap.items()}
                rec["source"] = f"manual:{f.name}"
                recs.append(rec)
    # one record per (bol, date, description); keep the record with the most fields
    best: dict[tuple, dict] = {}
    for r in recs:
        k = ((r.get("bol") or "").upper() or id(r), r.get("arrival_date", ""), (r.get("description") or "")[:40])
        if k not in best or sum(bool(v) for v in r.values()) > sum(bool(v) for v in best[k].values()):
            best[k] = r
    return list(best.values())


def write_report(min_score: int = 0) -> list[tuple[dict, dict]]:
    prof = load_profile()
    scored = [(r, score(r, prof)) for r in read_shipments()]
    scored.sort(key=lambda x: (-x[1]["combined"], x[0].get("arrival_date", "")))
    L = ["# Shipment correlation report", "",
         f"Made (UTC): {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M}", "",
         f"Records compared: {len(scored)}", "",
         "Each record has 2 scores. **AM** = agreement with AndyMark's shipping pattern. "
         "**GP** = agreement with a game piece. **Combined** = the geometric mean of the two.", "",
         "A high score is a correlation. It is not a proof.", "",
         "| Combined | Label | AM | GP | Date | Supplier | Buyer | Description | Route | BOL | Source |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    shown = [x for x in scored if x[1]["combined"] >= min_score]
    for r, s in shown[:200]:
        L.append("| {c} | {l} | {a} | {g} | {d} | {sh} | {co} | {de} | {ro} | {b} | {so} |".format(
            c=s["combined"], l=s["label"], a=s["andymark"], g=s["game_piece"], d=r.get("arrival_date", ""),
            sh=(r.get("shipper") or "")[:34], co=(r.get("consignee") or "(hidden)")[:24],
            de=(r.get("description") or "").replace("|", "/")[:60],
            ro=f"{(r.get('origin_port') or '')[:18]} > {(r.get('us_port') or '')[:16]}",
            b=r.get("bol", ""), so=(r.get("source") or "")[:22]))
    L += ["", "## Cause of each score (top 25 records)", ""]
    for r, s in shown[:25]:
        L.append(f"### {s['combined']} {s['label']}: {r.get('arrival_date', '?')} {r.get('shipper') or '(no supplier)'} / "
                 f"{(r.get('description') or '')[:70]}")
        L += [f"- {w}" for w in s["why"]]
        if r.get("source_url"):
            L.append(f"- Source: <{r['source_url']}>")
        L.append("")
    OUT.write_text("\n".join(L) + "\n")
    return scored


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--min", type=int, default=0)
    a = ap.parse_args()
    res = write_report(a.min)
    print(f"{len(res)} records compared. Report: {OUT}")
    for r, s in res[:10]:
        print(f"  {s['combined']:3} {s['label']:11} AM={s['andymark']:3} GP={s['game_piece']:3} "
              f"{r.get('arrival_date', ''):10} {(r.get('shipper') or '')[:30]:30} {(r.get('description') or '')[:40]}")
