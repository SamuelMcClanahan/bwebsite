#!/usr/bin/env python3
"""Census watch: find hidden game piece imports in free US trade statistics.

Why: AndyMark's name is hidden on bills of lading (manifest confidentiality).
The US Census Bureau publishes import totals for each month by product code
(HS6), country of origin and state of destination. Confidentiality does not
hide these totals. The 2026 piece (FUEL) shows clearly in them:
  New Hampshire (FIRST) from Taiwan, code 950300: 0 kg in each month of 2025,
  then 19,308 kg in November 2025.
  Indiana (AndyMark) from Taiwan, code 950300: 23,517 kg in November 2025,
  22,547 kg in January 2026, 21,548 kg in February 2026.

What this script does:
  1. It downloads each new monthly file "State Imports: HS6" from census.gov
     (published list: https://www.census.gov/foreign-trade/data/dataproducts.html).
  2. It keeps the rows for Indiana and New Hampshire in data/census/state_in_nh.csv.gz.
  3. It writes data/CENSUS.md: the control lines, and the product lines that are
     new in the last months compared with all earlier months.
  4. Round 39: it keeps the India rows of 3 codes (950662, 950669, 950300) for all
     states in data/census/state_india.csv.gz, from month 202609. It gives an alert
     for an India row of Indiana or New Hampshire by sea, and it writes the reading
     rule for the November 2026 file (the rule is in census_detail.py).

Usage:
    python3 census_watch.py                    # get new months, write the report
    python3 census_watch.py --report           # write the report only
    python3 census_watch.py --backfill-india   # read old months again for the all-states India store

The data is approximately 5 weeks behind. Example: the November 2026 file
comes in the first half of January 2027.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import gzip
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import census_detail as detail   # the reading rule and the 10-digit lines

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "data" / "census"
STORE = OUT_DIR / "state_in_nh.csv.gz"
REPORT = ROOT / "data" / "CENSUS.md"
UA = "biocore-tracker/1.0 (automated hobby script; two polls per day)"
URL = "https://www.census.gov/trade/downloads/20{yy}/state_imp/hs6_m/ISTHSM{yy}{mm}.ZIP"
STATES = ("IN", "NH")
STATE_NAME = {"IN": "Indiana (AndyMark)", "NH": "New Hampshire (FIRST)"}
# Round 24: Ohio has 2 buyers that are alternatives to AndyMark. Net World Sports (London, Ohio) brings rugby balls
# from India through Norfolk. Sports Imports (Columbus area) is the probable buyer of the Sporting King lot from Taiwan.
# Only the codes below are kept for Ohio, in a second store. Ohio lines are not in the "new lines" table.
EXTRA_STORE = OUT_DIR / "state_oh.csv.gz"
EXTRA_STATES = {"OH": ("9503", "9506", "5608")}
# Round 39 (G6): India rows of the ball codes and the toy code for ALL states. With them the script can name the state
# of a lot that is not Indiana's or New Hampshire's. The file is small (approximately 100 rows for each month).
INDIA_STORE = OUT_DIR / "state_india.csv.gz"
INDIA_CODES = (b"950662", b"950669", b"950300")
INDIA_FIRST_MONTH = "202609"
REQUEST_DELAY_S = 1.5   # wait between 2 requests to census.gov (the same value as HOST_DELAY_S in tracker.py)
COUNTRY = {"5830": "Taiwan", "5700": "China", "5820": "Hong Kong", "5520": "Vietnam", "5490": "Thailand",
           "5570": "Malaysia", "5600": "Indonesia", "5350": "Pakistan", "5330": "India", "5800": "South Korea",
           "5880": "Japan", "5550": "Cambodia", "5650": "Philippines", "5380": "Bangladesh", "5420": "Sri Lanka"}
# Product codes (first 4 digits) that agree with a light game piece. Each has a short name.
PIECE_CODES = {
    "9503": "toys (the 2026 FUEL ball used 9503.00)", "9506": "sport and game equipment, balls",
    "9505": "festive and party articles", "9504": "game articles", "3926": "other plastic articles (includes inflatable articles)",
    "3921": "plastic foam sheets", "3924": "plastic household articles", "3923": "plastic packing articles",
    "4016": "rubber articles (includes inflatable articles)", "4014": "rubber hygiene articles", "4008": "rubber foam sheets and shapes",
    "6306": "tents and pneumatic (air) mattresses", "6307": "other textile articles", "6304": "textile furnishing articles",
    "5601": "wadding articles", "5609": "articles of yarn, rope", "4202": "bags and cases", "4421": "other wood articles",
    "4823": "other paper articles", "6702": "artificial flowers, leaves and fruit", "9404": "cushions and stuffed articles",
    "9403": "furniture", "7616": "other aluminium articles", "3925": "plastic building articles", "6116": "gloves",
}
# 6-digit codes inside a watched 4-digit group that are not a light game piece (round 20).
HS6_NAME = {"950619": "snow-ski equipment (not a ball)", "950611": "snow-skis (not a ball)", "950612": "ski bindings (not a ball)"}
# Lines that were examined and are not the piece. The text goes into the report and the score goes down.
KNOWN = {("IN", "5830", "950669"): "examined in round 20: a repeated product of one Indiana importer (July 2026: 1,680 pieces, "
                                   "August 2026: 6,720 pieces, 14.60 USD each, code 9506696020 = balls that are not inflatable). Not the piece (2%, GUESS)",
         ("IN", "5330", "950619"): "examined in round 20: 132 units of approximately 121 kg each (code 9506198080, snow-ski equipment class). Not a ball"}
FIRST_NEW_MONTH = "202607"   # lines are "new" if they start in or after this month
FUEL_KG_PER_CONTAINER = 4935


def month_add(m: str, n: int = 1) -> str:
    y, mo = int(m[:4]), int(m[4:]) + n
    while mo > 12:
        y, mo = y + 1, mo - 12
    return f"{y}{mo:02d}"


def load() -> dict:
    """{(state, country, hs6, yyyymm): {val, air_val, air_kg, ves_val, ves_kg}}"""
    d: dict = {}
    for store in (STORE, EXTRA_STORE, INDIA_STORE):
        if not store.exists():
            continue
        with gzip.open(store, "rt") as f:
            for line in f:
                p = line.rstrip("\n").split(",")
                if len(p) != 9 or p[0] == "hs6":
                    continue
                d[(p[2], p[1], p[0], p[3])] = dict(val=int(p[4]), air_val=int(p[5]), air_kg=int(p[6]),
                                                   ves_val=int(p[7]), ves_kg=int(p[8]))
    return d


def row_text(raw: bytes):
    """One fixed-width row of the Census file -> csv text, or None if the row has year-to-date numbers only."""
    s = raw.decode("latin1")
    n = lambda a, b: int(s[a:b].strip() or 0)
    val, air_val, air_kg, ves_val, ves_kg = n(18, 33), n(48, 63), n(63, 78), n(78, 93), n(93, 108)
    if not (val or air_val or ves_val or ves_kg or air_kg):
        return None
    return f"{s[0:6]},{s[6:10]},{s[10:12]},{s[12:18]},{val},{air_val},{air_kg},{ves_val},{ves_kg}\n"


def parse_line(raw: bytes):
    """One row of the Census file -> ("main" or "extra", csv text), or None."""
    st = raw[10:12].decode("latin1")
    extra = st in EXTRA_STATES and raw[0:4].decode("latin1") in EXTRA_STATES[st]
    if st not in STATES and not extra:
        return None
    text = row_text(raw)
    return ("extra" if extra else "main", text) if text else None


def ingest(month: str, only: str = "") -> str:
    """Download one monthly file. Return 'ok', 'not published' or an error text.
    only: "extra" or "india" = fill only that store (to read an old month again for a store that started later)."""
    url = URL.format(yy=month[2:4], mm=month[4:6])
    with tempfile.TemporaryDirectory() as tmp:
        z = Path(tmp) / "m.zip"
        p = subprocess.run(["curl", "-sS", "-L", "-m", "900", "-A", UA, "-o", str(z), "-w", "%{http_code}", url],
                           capture_output=True, text=True)
        code = p.stdout.strip()
        if code == "404":
            return "not published"
        if code != "200" or not z.exists() or z.stat().st_size < 1_000_000:
            return f"HTTP {code} {p.stderr.strip()[:100]}"
        un = subprocess.Popen(["unzip", "-p", str(z)], stdout=subprocess.PIPE)
        rows, extra, india = [], [], []
        for raw in un.stdout:
            if raw[12:18].decode("latin1") != month:
                continue
            if raw[6:10] == b"5330" and raw[0:6] in INDIA_CODES:
                india.append(row_text(raw) or "")
            r = parse_line(raw)
            if r:
                (extra if r[0] == "extra" else rows).append(r[1])
        un.wait()
    if not rows:
        return "no rows for this month in the file"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    marker = f"hs6,cty,st,{month},0,0,0,0,0\n"   # the marker line says: this month was read
    if not only:
        with gzip.open(STORE, "at") as f:   # a new gzip member for each month
            f.writelines(rows)
    if only != "india":
        with gzip.open(EXTRA_STORE, "at") as f:
            f.writelines(extra or [marker])
    if only != "extra" and month >= INDIA_FIRST_MONTH:
        with gzip.open(INDIA_STORE, "at") as f:
            f.writelines([marker] + india)
    return "ok"


def extra_months(store: Path = EXTRA_STORE) -> set:
    out = set()
    if store.exists():
        with gzip.open(store, "rt") as f:
            for line in f:
                p = line.split(",")
                if len(p) == 9:
                    out.add(p[3])
    return out


def find_new_lines(d: dict, months: list[str]) -> list[dict]:
    """Lines with vessel or air freight in the new months that did not exist before at that size."""
    old = [m for m in months if m < FIRST_NEW_MONTH]
    new = [m for m in months if m >= FIRST_NEW_MONTH]
    keys = {(s, c, h) for (s, c, h, _m) in d}
    out = []
    for s, c, h in keys:
        if c not in COUNTRY or s not in STATES:      # Ohio lines have their own table (section 1c)
            continue
        get = lambda m, f: d.get((s, c, h, m), {}).get(f, 0)
        best_old_kg = max([get(m, "ves_kg") for m in old] or [0])
        best_old_val = max([get(m, "val") for m in old] or [0])
        for m in new:
            kg, val, air_val, air_kg = get(m, "ves_kg"), get(m, "val"), get(m, "air_val"), get(m, "air_kg")
            sea_new = kg >= 1500 and kg >= 4 * max(best_old_kg, 1)
            air_new = air_val >= 2000 and val >= 4 * max(best_old_val, 1) and h[:4] in PIECE_CODES
            # "other mode" = truck or rail from Canada or Mexico, or a lot with no weight in the file
            other = val - air_val - get(m, "ves_val")
            best_old_other = max([get(x, "val") - get(x, "air_val") - get(x, "ves_val") for x in old] or [0])
            other_new = other >= 50000 and other >= 4 * max(best_old_other, 1) and h[:4] in PIECE_CODES
            if not (sea_new or air_new or other_new):
                continue
            score, why = 0, []
            if other_new and not sea_new:
                why.append(f"value by other mode (not sea, not air): {other:,} USD")
            if c == "5830":
                score += 30; why.append("origin Taiwan, as in 2026")
            elif c == "5700":
                score += 12; why.append("origin China")
            elif c == "5330" and h in ("950662", "950669"):
                score += 40; why.append("origin India and a ball code: the 2027 lead is a rugby ball from India")
            if h in HS6_NAME:
                score -= 30; why.append(HS6_NAME[h])
            elif h[:4] in PIECE_CODES:
                score += 25; why.append("product code agrees with a light game piece")
            if h == "950300":
                score += 20; why.append("same product code as the 2026 FUEL ball")
            if s == "NH":
                score += 15; why.append("New Hampshire is a small state: few other importers")
            if best_old_kg == 0 and best_old_val == 0:
                score += 10; why.append("the line did not exist before")
            usd_kg = val / kg if kg else 0
            if sea_new and 3 <= usd_kg <= 25:
                score += 10; why.append(f"value {usd_kg:.1f} USD per kg (FUEL: 8.7)")
            if sea_new and kg and min(kg % FUEL_KG_PER_CONTAINER, FUEL_KG_PER_CONTAINER - kg % FUEL_KG_PER_CONTAINER) < 250 and kg > 4000:
                score += 10; why.append("weight is near a multiple of one FUEL container (4,935 kg)")
            if (s, c, h) in KNOWN:
                score -= 40; why.append(KNOWN[(s, c, h)])
            out.append(dict(state=s, country=c, hs6=h, month=m, kg=kg, val=val, air_val=air_val, air_kg=air_kg,
                            best_old_kg=best_old_kg, score=max(0, min(score, 100)), why=why, mode="sea" if sea_new else ("air" if air_new else "other")))
    out.sort(key=lambda r: (-r["score"], -r["kg"], r["state"], r["country"], r["hs6"], r["month"]))
    return out


def india_alerts(st: list[dict], months: set, month: str) -> list[str]:
    """Round 39 (G1): absolute alert for an India row of Indiana or New Hampshire by sea, for a month from 202611.
    The old rule (4 times the largest earlier month) did not see a lot of approximately 6,000 kg. The limits are in census_detail.py."""
    out = []
    for s in detail.state_signals(st, months, month):
        limit = "limit 2,000 kg" if s["ball"] else f"limit: the median of the earlier months ({s['base']:,.0f} kg) plus 4,000 kg; a toy row is information only"
        out.append(f"{STATE_NAME[s['state']]}, India {s['hs6']}, month {month}: {s['ves_kg']:,} kg by sea, {s['ves_val']:,} USD by sea ({limit})")
    return out


def write_report(d: dict, state: tuple | None = None) -> list[dict]:
    """state: what detail.state_rows() gives (India rows of the state stores, months, months of the all-states store)."""
    months = sorted({k[3] for k in d})
    if not months:
        REPORT.write_text("# Census watch\n\nNo data yet. Run `python3 census_watch.py`.\n")
        return []
    last12 = months[-14:]
    st, st_months, im = state or detail.state_rows()
    res = detail.classify(detail.load(), st, st_months, im)
    L = ["# Census watch: hidden imports in US trade statistics", "",
         f"Made (UTC): {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M}", "",
         f"Data: US Census Bureau, State Imports by HS6, months {months[0]} to {months[-1]}. "
         f"The next file ({month_add(months[-1])}) comes approximately 5 weeks after the end of that month.", "",
         "Manifest confidentiality hides names on bills of lading. It does not hide these totals.", ""] + detail.rule_lines(res) + [
         "## 1. Control lines: product code 950300 (toys) from Taiwan", "",
         "The 2026 FUEL ball used this code. A new weight of some thousand kg here is a new lot of a toy-class piece.", "",
         "| State | " + " | ".join(m[2:4] + "-" + m[4:] for m in last12) + " |", "|---|" + "---|" * len(last12)]
    for s in STATES:
        L.append(f"| {STATE_NAME[s]}, sea kg | " + " | ".join(f"{d.get((s, '5830', '950300', m), {}).get('ves_kg', 0):,}" for m in last12) + " |")
        L.append(f"| {STATE_NAME[s]}, air USD | " + " | ".join(f"{d.get((s, '5830', '950300', m), {}).get('air_val', 0):,}" for m in last12) + " |")
    L += ["", "## 1b. Lead lines: balls from India (codes 950662 inflatable balls, 950669 other balls)", "",
          "An Indian maker (Sporting Syndicate International) sent a rugby ball marked ANDYMARK/FIRST to AndyMark by air on 2025-12-09. "
          "A container of its rugby balls (681 cartons) came to AndyMark's forwarder at Norfolk on 2026-11-09. "
          "That container must show here in the November or December 2026 month, for Indiana or New Hampshire. "
          "Round 20: a lot with AndyMark's name on the bill can be counted under New Hampshire (the Boston FUEL lot of November 2025 was). Read the two states. "
          "The district of entry is not a proof: approximately 70% of the India value that is unladed at Norfolk is entered at Norfolk. The state line decides.", "",
          "| Line | " + " | ".join(m[2:4] + "-" + m[4:] for m in last12) + " |", "|---|" + "---|" * len(last12)]
    for s in STATES:
        for h in ("950662", "950669"):
            g = lambda m, f: d.get((s, "5330", h, m), {}).get(f, 0)
            L.append(f"| {s} from India {h}, sea kg | " + " | ".join(f"{g(m, 'ves_kg'):,}" for m in last12) + " |")
            L.append(f"| {s} from India {h}, all modes USD | " + " | ".join(f"{g(m, 'val'):,}" for m in last12) + " |")
    xm = extra_months()
    L += ["", "## 1c. Ohio lines: buyers that are alternatives to AndyMark", "",
          "Net World Sports (London, Ohio) brings rugby balls from India (maker Wintex) through Norfolk in its own name. "
          "Sports Imports (Columbus area, Ohio) is the probable buyer of the Sporting King lot of 2026-11-18 from Taiwan (nets, code group 5608; sports goods). "
          "Reading for the November 2026 file: if the India ball weight at Norfolk shows here and not under Indiana or New Hampshire, "
          "the Norfolk container (681 cartons) belongs to an Ohio buyer and not to AndyMark. "
          "The Ohio line for sports goods from Taiwan (950699) has approximately 2,000 to 58,000 kg in each month, thus a lot of 12,659 kg "
          "(the Sporting King lot) is usual there: the line agrees with an Ohio buyer, but it cannot prove one. "
          f"Months with Ohio data: {min(xm) if xm else 'none'} to {max(xm) if xm else 'none'}.", "",
          "| Line | " + " | ".join(m[2:4] + "-" + m[4:] for m in last12) + " |", "|---|" + "---|" * len(last12)]
    for cty, h in (("5330", "950662"), ("5330", "950669"), ("5350", "950662"), ("5830", "560811"), ("5830", "560819"),
                   ("5830", "950699"), ("5830", "950669"), ("5830", "950300")):
        g = lambda m, f: d.get(("OH", cty, h, m), {}).get(f, 0)
        if not any(g(m, "val") for m in last12):
            continue
        L.append(f"| OH from {COUNTRY[cty]} {h}, sea kg | " + " | ".join(f"{g(m, 'ves_kg'):,}" if m in xm else "?" for m in last12) + " |")
        L.append(f"| OH from {COUNTRY[cty]} {h}, all modes USD | " + " | ".join(f"{g(m, 'val'):,}" if m in xm else "?" for m in last12) + " |")
    alerts = [a for m in months if m >= detail.RULE_MONTH for a in india_alerts(st, st_months, m)]
    L += ["", "## 1d. India ball rows of all states, and the absolute alert for Indiana and New Hampshire", "",
          "Alert rule from November 2026: an India row of Indiana or New Hampshire with code 950662 or 950669 and 2,000 kg or more by sea. "
          "For code 950300 (toys): the median of the earlier months plus 4,000 kg, or more. The rule has no factor of an old maximum.", ""]
    L += ["- ALERT: " + a for a in alerts] or ["No alert (no month from November 2026 is in the store, or no row is above the limit)."]
    L += ["", f"India rows of all states with a ball code and 1,000 kg or more by sea. Months in this store: {min(im) if im else 'none'} to {max(im) if im else 'none'}. "
          "With these rows the reading rule can name the state of a lot that is not Indiana's or New Hampshire's.", "",
          "| Month | State | Code | kg by sea | USD by sea | USD all modes |", "|---|---|---|---|---|---|"]
    big = [(k, v) for k, v in d.items() if k[1] == "5330" and k[2] in detail.BALL6 and k[3] in im and v["ves_kg"] >= 1000]
    for (s, _c, h, m), v in sorted(big, key=lambda kv: (kv[0][3], -kv[1]["ves_kg"], kv[0])):
        L.append(f"| {m[:4]}-{m[4:]} | {s} | {h} | {v['ves_kg']:,} | {v['ves_val']:,} | {v['val']:,} |")
    new = find_new_lines(d, months)
    L += ["", f"## 2. Lines that are new from {FIRST_NEW_MONTH[:4]}-{FIRST_NEW_MONTH[4:]}", "",
          "Rule for sea freight: 1,500 kg or more in one month, and 4 times the best earlier month or more. "
          "Rule for air freight: 2,000 USD or more, 4 times the best earlier month, and a product code that agrees with a game piece. "
          "The score is a correlation. It is not a proof. Other importers in the same state can cause a line.", "",
          f"| Score | State | Origin | Code | Product class | Month | Mode | kg | USD | Largest sea kg in a month before {FIRST_NEW_MONTH[:4]}-{FIRST_NEW_MONTH[4:]} | Why |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in new[:60]:
        L.append(f"| {r['score']} | {r['state']} | {COUNTRY[r['country']]} | {r['hs6']} | {HS6_NAME.get(r['hs6']) or PIECE_CODES.get(r['hs6'][:4], '')} | "
                 f"{r['month'][:4]}-{r['month'][4:]} | {r['mode']} | {r['kg'] or r['air_kg']:,} | {r['val']:,} | {r['best_old_kg']:,} | {'; '.join(r['why'])} |")
    L += ["", f"Lines found: {len(new)}. The table shows the 60 with the highest score.", "",
          "## 3. Lines that were examined and are not the piece", "",
          "| State | Origin | Code | Month | USD | Result |", "|---|---|---|---|---|---|"]
    for r in sorted(new, key=lambda r: r["month"]):
        if (r["state"], r["country"], r["hs6"]) in KNOWN:
            L.append(f"| {r['state']} | {COUNTRY[r['country']]} | {r['hs6']} | {r['month'][:4]}-{r['month'][4:]} | {r['val']:,} | {KNOWN[(r['state'], r['country'], r['hs6'])]} |")
    L.append("")
    REPORT.write_text("\n".join(L) + "\n")
    return new


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true", help="write the report only")
    ap.add_argument("--backfill-extra", action="store_true", help="read the old months again for the extra states (Ohio)")
    ap.add_argument("--backfill-india", action="store_true", help=f"read the months from {INDIA_FIRST_MONTH} again for the India rows of all states")
    a = ap.parse_args()
    d = load()
    got = []
    if a.backfill_extra:
        have = extra_months()
        for m in sorted({k[3] for k in d if k[0] in STATES} - have):
            print(f"census {m} (Ohio rows): {ingest(m, only='extra')}", flush=True)
        d = load()
    if a.backfill_india:
        for m in sorted({k[3] for k in d if k[0] in STATES and k[3] >= INDIA_FIRST_MONTH} - extra_months(INDIA_STORE)):
            r = ingest(m, only="india")
            print(f"census {m} (India rows of all states): {r}", flush=True)
            if r != "ok":
                break   # stop at the first refusal
            time.sleep(REQUEST_DELAY_S)
        d = load()
    if not a.report:
        months = sorted({k[3] for k in d})
        nxt = month_add(months[-1]) if months else "202501"
        this_month = f"{dt.date.today():%Y%m}"
        while nxt < this_month:
            r = ingest(nxt)
            print(f"census {nxt}: {r}")
            if r != "ok":
                break
            got.append(nxt)
            nxt = month_add(nxt)
        if got:
            d = load()
    st, st_months, im = state = detail.state_rows()   # read the state stores one time, after the ingest
    new = write_report(d, state)
    res = detail.classify(detail.load(), st, st_months, im)
    for m in got:
        for text in india_alerts(st, st_months, m):
            print(f"ALERT census: {text}. Read the reading rule in data/CENSUS.md.")
        for cty, h in (("5330", "950662"), ("5330", "950669"), ("5830", "560811"), ("5830", "560819"), ("5830", "950699")):
            x = d.get(("OH", cty, h, m), {})
            old_kg = max([v["ves_kg"] for k, v in d.items() if k[:3] == ("OH", cty, h) and k[3] < m] or [0])
            if x.get("ves_kg", 0) >= 4000 and x["ves_kg"] >= 2 * max(old_kg, 1):
                print(f"ALERT census: Ohio line {COUNTRY[cty]} {h} in {m}: {x['ves_kg']:,} kg by sea, {x['val']:,} USD "
                      f"(largest earlier month {old_kg:,} kg). An Ohio buyer, not AndyMark. Read data/CENSUS.md section 1c.")
        hits = [r for r in new if r["month"] == m and r["score"] >= 50]
        print(f"ALERT census: new month {m} is in. {len(hits)} new lines with a score of 50 or more. Read data/CENSUS.md.")
        for r in hits[:10]:
            print(f"  {r['score']} {r['state']} {COUNTRY[r['country']]} {r['hs6']} {r['mode']} {r['kg'] or r['air_kg']} kg {r['val']} USD")
    print(("ALERT census: reading rule: " if detail.RULE_MONTH in got else "Reading rule: ") + res["top"])
    for e in res["evidence"]:
        print("  " + e)
    print(f"Report: {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
