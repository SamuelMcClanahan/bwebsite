#!/usr/bin/env python3
"""Census detail watch (10-digit import file, "IMDB").

The monthly US Census file IMDBYYMM.ZIP gives one line for each
10-digit code x country x district of entry x district of unlading.
Each line has the number of entries ("cards"), the quantity (pieces),
the value and the weight. A lot with 1 card is one customs entry.

Control (CONFIRMED): each AndyMark FUEL lot of 2025 is one line:
Taiwan, code 9503.00.00.71, entry Chicago (39), unlading Los Angeles (27),
1 card, 39,480 balls, 78,960 USD, 9,870 kg.

What this script looks for: the India rugby ball lot that arrived at
Norfolk on 2026-11-09 (681 cartons). It must show as a line from India,
code 9506.62 or 9506.69, unlading district Norfolk (14).
The line gives the number of balls and the value for each ball.

Round 39: classify() applies the reading rule for the November 2026 file
(outcomes O1, O1b, O2, O3, O0). It uses the 10-digit lines of this script and
the state rows of census_watch.py. The two reports show the result at the top.

Access: public bulk files only. No key. No login.
  https://www.census.gov/trade/downloads/20YY/Merch/im_m/IMDBYYMM.ZIP

Usage:
    python3 census_detail.py            # get each new month, write the report
    python3 census_detail.py --report   # write the report only
    python3 census_detail.py --seed DIR # load local files DIR/fYYMM.txt (already filtered)
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import itertools
import statistics
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT_DIR = ROOT / "data" / "census"
STORE = OUT_DIR / "imdb_watch.csv.gz"
REPORT = ROOT / "data" / "CENSUS_DETAIL.md"
UA = "biocore-tracker/1.0 (automated hobby script; two polls per day)"
URL = "https://www.census.gov/trade/downloads/20{yy}/Merch/im_m/IMDB{yy}{mm}.ZIP"
COUNTRY = {"5330": "India", "5830": "Taiwan", "5700": "China", "5350": "Pakistan"}
DIST = {"01": "Portland ME", "04": "Boston", "10": "New York", "11": "Philadelphia", "13": "Baltimore",
        "14": "Norfolk", "16": "Charleston", "17": "Savannah", "27": "Los Angeles", "30": "Seattle (with Tacoma)", "39": "Chicago",
        "41": "Cleveland (with Indianapolis)", "53": "Houston", "35": "Minneapolis (with Omaha, Des Moines)", "45": "St. Louis (with Kansas City)",
        "20": "New Orleans (with Memphis)"}
HS_NAME = {"9506624040": "footballs (CBP ruling NY G86598: a rugby ball is a football; duty free)", "9506624080": "soccer balls", "9506628020": "basketballs",
           "9506628040": "volleyballs", "9506628060": "inflatable balls, other",
           "9506696020": "balls, other (not inflatable)", "9506694000": "hollow balls, not inflatable",
           "9503000071": "toys (FUEL code 1)", "9503000090": "toys (FUEL code 2)", "9503000073": "toys"}
# AndyMark pairs (entry, unlading) and FIRST pairs
PAIRS = {("39", "27"), ("41", "27"), ("39", "14"), ("41", "14"), ("14", "14"), ("04", "04"),
         ("10", "10"), ("01", "01"), ("39", "10"), ("41", "10"), ("04", "10"),
         ("41", "41"), ("39", "39"),   # round 19: Taiwan ball line with entry and unlading Indianapolis (41/41), August 2026
         ("27", "27"), ("30", "30")}   # round 39 (G8): a lot that is entered at the port of arrival (Los Angeles, Seattle or Tacoma)
# qty and val are general imports. Round 39 (G7): con_qty and con_val are imports for consumption, rp is the rate provision.
# The positions agree with the Census layout file IMP_DETL.lay and with raw rows of October 2026.
FIELDS = ["hs", "cty", "de", "du", "ym", "cards", "qty", "val", "air_val", "air_kg", "ves_val", "ves_kg", "con_qty", "con_val", "rp"]
FIRST_MONTH = "202506"

# ---- Round 39: reading rule for the November 2026 file (all values are GUESS, round 39 judge) ----
RULE_MONTH = "202611"
KICKOFF = dt.date(2027, 1, 9)
BALL6, TOY6 = ("950662", "950669"), "950300"
HOME = ("IN", "NH")              # Indiana = AndyMark, New Hampshire = FIRST
LOT_PIECES = 8000                # a container lot has 8,000 pieces or more
JUMP_PIECES = 5000               # a second lot in a regular line shows as a jump of this size
TOY_JUMP_MAX = 40000             # a lot (8,000 to 32,000 pieces) cannot be seen in a larger jump of a toy line
BALL_KG = (0.25, 0.8)            # shipping weight for each piece of a ball candidate, kg
STATE_BALL_KG = 2000             # G1: an India ball row of Indiana or New Hampshire by sea is a signal from this weight
STATE_TOY_STEP_KG = 4000         # G1: a toy row is a signal from the median of the earlier months plus this weight
CONTROL_PIECES = 10000           # the Savi lot of 2026-11-19 at Savannah has 14,510 pieces on the bill
CONTROL_CODE = "9506624040"      # the 4 stored months with 10,000 pieces or more at Savannah have this code there (11,130 to 18,782 pieces)
# Regular importers (round 39 lane report, sections 3.3 and 4.1): (code, entry, unlading) -> (name, usual pieces, usual USD for each piece).
REGULAR = {("9506624080", "39", "14"): ("Champro type", 12000, 2.75), ("9506624080", "39", "10"): ("Champro type", 12000, 2.75),
           ("9506624080", "14", "14"): ("Net World Sports type", 1000, 9.15),
           ("9503000071", "41", "14"): ("regular India toy line (1.15 kg for each piece)", 13500, 3.00)}
RULE = {  # outcome: (what the file shows, likelihood ratio for B, new B, new A)
    "O1": ("an India ball lot line with unlading Norfolk, and an Indiana or New Hampshire India row by sea that agrees with it", "10.4 (7.4 to 11.6)", "0.83", "0.94"),
    "O1b": ("an Indiana or New Hampshire India ball row by sea, and no Norfolk lot line", "1.1 (0.7 to 1.4)", "0.34", "0.94"),
    "O2": ("a Norfolk lot line, and no Indiana or New Hampshire row (a strong minus, not a refutation)", "0.25 (0.15 to 0.49)", "0.10", "0.35"),
    "O3": ("no lot line, or only lines at the level of the regular importers", "0.93 (0.74 to 1.07)", "0.31", "0.49"),
    "O0": ("the file is not published before kickoff, or the control fails", "1", "0.32 (no change)", "0.56 (no change)"),
}


def num(b: bytes) -> int:
    b = b.strip()
    return int(b) if b else 0


def keep(raw: bytes):
    """Return a csv row for a line that we want, else None."""
    if len(raw) < 343:
        return None
    hs = raw[0:10].decode("latin1")
    cty = raw[10:14].decode("latin1")
    de, du = raw[16:18].decode("latin1"), raw[18:20].decode("latin1")
    if cty == "5330":
        if hs[:4] != "9506" and hs[:6] not in ("950300", "401695", "392690"):
            return None
    elif cty in ("5830", "5700", "5350"):
        if hs[:4] not in ("9503", "9506") or (de, du) not in PAIRS:
            return None
    else:
        return None
    cards = num(raw[28:43])
    if cards == 0:
        return None
    return [hs, cty, de, du, raw[22:28].decode("latin1"), cards, num(raw[148:163]), num(raw[178:193]),
            num(raw[223:238]), num(raw[238:253]), num(raw[268:283]), num(raw[283:298]),
            num(raw[43:58]), num(raw[73:88]), raw[20:22].decode("latin1")]


def load() -> list[dict]:
    if not STORE.exists():
        return []
    out = []
    with gzip.open(STORE, "rt") as f:
        for r in csv.reader(f):
            d = dict(zip(FIELDS, r))   # a row of the old format has no con_qty, con_val and rp
            for k in FIELDS[5:14]:
                if k in d:
                    d[k] = int(d[k])
            out.append(d)
    return out


def append(rows: list[list]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with gzip.open(STORE, "at", newline="") as f:
        csv.writer(f).writerows(rows)


# Publication days of the US Census monthly files (FT-900 calendar). Before that day the file
# does not exist, thus the script makes no request (www.census.gov gave HTTP 429 on 2026-12-10).
RELEASE = {"202611": "2027-01-07", "202612": "2027-02-04"}


def before_release(month: str) -> bool:
    day = RELEASE.get(month)
    return bool(day) and dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d") < day


def local_copy(url: str) -> Path | None | bool:
    """A file that a person downloaded. Set the variable CENSUS_LOCAL_DIR to the folder with the ZIP files.
    Return the path of the local copy, False if the variable is set and the file is not there (then make no request),
    or None if the variable is not set."""
    folder = os.environ.get("CENSUS_LOCAL_DIR")
    if not folder:
        return None
    z = Path(folder) / url.rsplit("/", 1)[1]
    return z if z.is_file() else False


def ingest(month: str) -> str:
    url = URL.format(yy=month[2:4], mm=month[4:6])
    local = local_copy(url)
    if local is False:
        return "no local copy"
    if local is None and before_release(month):
        return "not published"
    with tempfile.TemporaryDirectory() as tmp:
        z = local or Path(tmp) / "m.zip"
        if not local:
            p = subprocess.run(["curl", "-sS", "-L", "-m", "1800", "-A", UA, "-o", str(z), "-w", "%{http_code}", url],
                               capture_output=True, text=True)
            code = p.stdout.strip()
            if code == "404":
                return "not published"
            if code != "200" or not z.exists() or z.stat().st_size < 1_000_000:
                return f"HTTP {code} {p.stderr.strip()[:100]}"
        names = subprocess.run(["unzip", "-Z1", str(z)], capture_output=True, text=True).stdout.split()
        inner = next((n for n in names if n.lower().endswith("imp_detl.txt")), None)
        if not inner:
            return "no IMP_DETL.TXT in the file"
        un = subprocess.Popen(["unzip", "-p", str(z), inner], stdout=subprocess.PIPE)
        rows = [r for r in (keep(raw) for raw in un.stdout) if r and r[4] == month]
        un.wait()
    if not rows:
        return "no rows for this month in the file"
    append(rows)
    return "ok"


def seed(folder: Path) -> None:
    have = {r["ym"] for r in load()}
    for p in sorted(folder.glob("f????.txt")):
        month = "20" + p.stem[1:]
        if month in have:
            continue
        with open(p, "rb") as f:
            rows = [r for r in (keep(raw) for raw in f) if r and r[4] == month]
        append(rows)
        print(f"seed {month}: {len(rows)} rows")


def per(a: int, b: int, nd: int = 2) -> str:
    return f"{a / b:.{nd}f}" if b else "-"


def unit(r: dict) -> float:
    return r["val"] / r["qty"] if r["qty"] else 0.0


def kg_each(r: dict) -> float:
    return (r["ves_kg"] + r["air_kg"]) / r["qty"] if r["qty"] else 0.0


def line_text(r: dict) -> str:
    return (f"{r['hs']}, entry {DIST.get(r['de'], r['de'])}, unlading {DIST.get(r['du'], r['du'])}, {r['cards']} {'entry' if r['cards'] == 1 else 'entries'}, {r['qty']:,} pieces, "
            f"{r['val']:,} USD ({unit(r):.2f} each), {r['ves_kg']:,} kg by sea ({kg_each(r):.3f} kg each)")


def history(rows: list[dict]) -> dict:
    """{(code, entry, unlading): the India lines of this key}"""
    h: dict = {}
    for r in rows:
        if r["cty"] == "5330":
            h.setdefault((r["hs"], r["de"], r["du"]), []).append(r)
    return h


def assess(r: dict, hist: dict) -> dict:
    """Compare one India line with the usual level of its key (code, entry, unlading) in the earlier months.
    usual: median pieces of the key (None = not a regular line). regular: a regular importer at its usual price.
    lot: the line (or its part above the usual level) has the size of a container lot. lot_kg: sea kg of that part.
    lot_kgs: lot_kg, and the same with the regular lot of each earlier month in place of the median."""
    key = (r["hs"], r["de"], r["du"])
    old = [x for x in hist.get(key, ()) if x["ym"] < r["ym"] and x["qty"]]
    name, pieces, price = REGULAR.get(key, ("", 0, 0.0))
    a = dict(unit=unit(r), kg=kg_each(r), name=name, usual=None, price=price, usual_kg=0)
    if len({x["ym"] for x in old}) >= 2:   # Census adds all lots with the same code and districts into 1 line
        a.update(usual=statistics.median(x["qty"] for x in old), price=statistics.median(unit(x) for x in old),
                 usual_kg=statistics.median(x["ves_kg"] for x in old),
                 name=name or "the same code and districts were in 2 or more earlier months")
    elif name:
        a["usual"] = pieces   # a known importer type with too little stored history
    a["jump"] = r["qty"] - (a["usual"] or 0)
    # G4: a regular importer keeps its price. The price of a known type counts too (the stored history can be short).
    same = [p for p in (a["price"], price) if p and abs(a["unit"] / p - 1) <= 0.15]
    a["regular"] = a["usual"] is not None and bool(same)
    a["price"] = same[0] if same else a["price"]
    a["ball_kg"] = BALL_KG[0] <= a["kg"] <= BALL_KG[1] if a["kg"] else None   # None: no weight in the line
    if a["regular"]:
        a["lot"] = False
    elif r["hs"][:6] == TOY6:
        # G2: a jump of lot size, or a line of lot size, at any number of entries. A lot cannot be seen in a larger line.
        a["lot"] = JUMP_PIECES <= a["jump"] <= TOY_JUMP_MAX or LOT_PIECES <= r["qty"] <= TOY_JUMP_MAX
    else:
        a["lot"] = r["qty"] >= LOT_PIECES or (a["usual"] is not None and a["jump"] >= JUMP_PIECES)
    merged = a["usual"] and a["jump"] >= JUMP_PIECES   # the lot is in one line with a regular lot
    a["lot_kg"] = r["ves_kg"] - (a["usual_kg"] if merged else 0)
    # The regular lot in a merged line does not have the median size each month (Champro type: 3,716 and 5,209 kg).
    a["lot_kgs"] = sorted({a["lot_kg"]} | {r["ves_kg"] - x["ves_kg"] for x in old
                                           if merged and a["price"] and abs(unit(x) / a["price"] - 1) <= 0.15})
    return a


def flags(rows: list[dict], first: str = "202610", agree: list[dict] | None = None) -> list[dict]:
    """India ball lots that can be the Norfolk rugby ball lot. Lines of the month `first` and later get a score.
    agree: the Norfolk lines that agree with an Indiana or New Hampshire row (from classify())."""
    out, hist = [], history(rows)
    for r in rows:
        if r["cty"] != "5330" or r["hs"][:6] not in BALL6 + (TOY6,) or r["ym"] < first:
            continue
        toy = r["hs"][:6] == TOY6
        a = assess(r, hist)
        if toy and not (r["du"] == "14" and a["lot"]):
            continue   # toy code: only a lot-size jump at Norfolk is of interest (G2: at any number of entries)
        score, why = 0, []
        if toy:
            score -= 30
            why.append("toy code: AndyMark's broker used toy codes (9503) for the 2026 foam ball; a rugby ball has code 9506624040 in CBP ruling NY G86598, thus this code is less likely (approximately 20%, GUESS). "
                       "Regular toy imports at Norfolk give such jumps often: this line is information only, the reading rule does not count it")
        if a["usual"] is not None:
            score -= 30
            why.append(f"regular line ({a['name']})")
            if a["regular"]:   # G4: no bonus for more lots of the same importer
                why.append(f"regular importer{', more lots' if a['jump'] >= JUMP_PIECES else ''}: the price for each piece is within 15% of the usual price (${a['price']:.2f})")
            elif a["jump"] >= JUMP_PIECES or (r["qty"] >= 5000 and a["unit"] >= 1.5 * a["price"]):
                score += 45
                why.append(f"jump above the regular level (usual {a['usual']:,.0f} pieces at ${a['price']:.2f}): possibly a second lot is in this line")
        if r["du"] == "14":
            score += 40
            why.append("unlading Norfolk")
        if r["de"] in ("39", "41"):
            score += 20
            why.append("entry " + DIST.get(r["de"], r["de"]) + ": agrees with AndyMark (weak: the entry district does not separate the buyers, the state row decides)")
        elif r["de"] in ("14", "16", "17") and r["du"] == "14":
            score += 10
            why.append("entry " + DIST.get(r["de"], r["de"]) + ": the usual entry for Norfolk goods (approximately 70% of the value); the state row decides (section 4)")
        elif r["de"] in ("35", "45") and r["du"] == "14":
            score += 10
            why.append("entry " + DIST.get(r["de"], r["de"]) + ": a buyer near Omaha or Kansas City, against AndyMark")
        if r["de"] == "04":
            score += 25
            why.append("entry Boston: a kit lot of the 2026 piece entered at Boston in November 2025 (counted under New Hampshire); pieces divided by approximately 3,700 teams gives the kit count")
        if r["du"] == "17" and r["hs"][:6] == "950662":
            score -= 20
            why.append("unlading Savannah: most likely a Savi lot for World Rugby Shop (the control of the reading rule), not the Norfolk lot")
        if r["qty"] >= LOT_PIECES and not a["regular"]:   # G5: the number of entries is information, not a condition
            score += 30
            why.append(f"8,000 pieces or more (lot size); {r['cards']} entries (information: 1 or 2 entries = one model, as FUEL; the Savi container had 15)")
        if r["hs"] in ("9506628060", "9506624040"):
            score += 15
            why.append("code for rugby or football shape balls")
        if r["hs"] == "9506624040" and r["du"] == "14":
            score += 20
            why.append("football code at Norfolk: not seen from June 2025 to October 2026")
        if r["ves_kg"] >= 4000:
            score += 10
            why.append("4,000 kg or more by sea")
        if a["ball_kg"] is False:   # G3
            score -= 40
            why.append(f"weight for each piece ({a['kg']:.2f} kg) is not a ball weight ({BALL_KG[0]} to {BALL_KG[1]} kg; a midi or mini ball has less)")
        if agree and r in agree:   # the state row decides, also for a line at the price of a regular importer
            score += 45
            why.append("an Indiana or New Hampshire India ball row agrees with this line (reading rule): the state row decides the buyer")
        if r.get("con_qty", r["qty"]) != r["qty"]:   # G7
            why.append(f"imports for consumption: {r['con_qty']:,} pieces (general imports: {r['qty']:,}): a warehouse or zone entry is possible")
        if score >= 50:
            out.append(dict(r, score=score, why="; ".join(why)))
    return sorted(out, key=lambda r: -r["score"])


def write_report(rows: list[dict], res: dict | None = None, st: list[dict] | None = None) -> list[dict]:
    """res: the result of classify(). st: the state rows. Without them the function reads the state stores itself."""
    months = sorted({r["ym"] for r in rows})
    res = res or classify(rows, *state_rows())
    fl = flags(rows, agree=res.get("agree"))
    L = ["# Census detail watch (10-digit import file)", "",
         f"Written: {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC. Months in the store: {months[0] if months else '-'} to {months[-1] if months else '-'}.",
         "", "One line is one 10-digit code, one country, one district of entry and one district of unlading. \"Entries\" is the number of customs entries in the line.",
         ""] + rule_lines(res) + ["## 1. Possible rugby ball lot (India, from October 2026)", "",
         "The score is a help to find lines. The reading rule above decides. A line with a toy code (9503) is information only.", ""]
    if fl:
        L += ["| Score | Month | Code | Entry | Unlading | Entries | Pieces | Value USD | USD for each | kg by sea | kg for each | Why |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in fl:
            L.append(f"| {r['score']} | {r['ym']} | {r['hs']} {HS_NAME.get(r['hs'], '')} | {DIST.get(r['de'], r['de'])} | {DIST.get(r['du'], r['du'])} | {r['cards']} | {r['qty']:,} | {r['val']:,} | {per(r['val'], r['qty'])} | {r['ves_kg']:,} | {per(r['ves_kg'], r['qty'], 3)} | {r['why']} |")
    else:
        L.append("No line with a score of 50 or more. The Norfolk lot arrived on 2026-11-09. It will be in the file of November or December 2026.")
    L += ["", "How to read a line here (round 6 judge, 2026-12-09; corrected in round 39):", "",
          "- Round 39: the entry district, the number of entries and the price for each piece do not decide the buyer. Only the state row does (reading rule above). Read the notes below as weak signs.",
          "- Code 9506624040 (footballs), unlading Norfolk, 8,000 to 47,000 pieces: this is most likely the Norfolk lot. No such line from India was at Norfolk from June 2025 to October 2026. Entry Chicago or Cleveland agrees with AndyMark, but it is not a proof.",
          "- Corrected in round 13: the code is not safe. One importer of rugby balls (Net World Sports) most likely uses code 9506624080 (soccer balls). Read the codes 9506624080 and 9506628060 with unlading Norfolk too. A lot under 9506624080 with entry Chicago goes into the regular Champro line: look for a jump of 5,000 pieces or more, or a higher price for each ball.",
          "- In September 2026 a buyer in the Minneapolis district (with Omaha) entered 1,011 India balls of code 9506628060 through Norfolk at $15.89 each. A large line with these districts is a buyer near Omaha, not AndyMark.",
          "- The same code with entry Norfolk, Charleston or Savannah: possibly a buyer at the east coast. A weak sign against AndyMark (approximately 35% of AndyMark's cases have entry Norfolk, GUESS).",
          "- A small India ball line with entry Norfolk and unlading Norfolk (500 to 1,200 balls each month): most likely Net World Sports (maker Wintex Exports). It is not the lot.",
          "- The same code with entry Minneapolis (with Omaha) or St. Louis (with Kansas City): a buyer near Omaha. Against AndyMark.",
          "- Code 9506624080 (soccer balls), entry Chicago, unlading Norfolk, approximately 10,000 to 13,000 pieces at $2.75 for each ball: this is a regular importer (most likely Champro Sports). At the usual price it is not the lot, also with 2 lots in one month (\"regular importer, more lots\").",
          "- Code 9503000071 (toys), entry Cleveland, unlading Norfolk, 12,000 to 15,000 pieces at $3.00 and 1.15 kg for each piece: a regular importer of toys outside Indiana. It is not the lot.",
          "- A ball candidate has approximately 0.25 to 0.8 kg for each piece (shipping weight). Outside this range the score goes down by 40.",
          "- A ball code with entry Boston and 8,000 pieces or more in 1 or 2 entries: possibly FIRST's own lot for the kits (in November 2025 a lot of 40,000 FUEL entered at Boston and was counted under New Hampshire; the bill of that lot shows AndyMark as consignee, and the kit of 10 is confirmed by AndyMark's listing, not by this line). Pieces divided by 3,700 gives the kit count.",
          "- Pieces divided by 681 cartons gives the balls in each carton. Value divided by pieces gives the price for each ball.",
          "- Kilograms divided by pieces gives the size class of the maker's catalog: approximately 0.50 to 0.55 kg = size 5, approximately 0.23 kg = midi, approximately 0.14 kg = mini (shipping weight, 1.16 times the ball weight)."]
    L += ["", "## 2. Control: FUEL lots of AndyMark and FIRST (Taiwan, code 9503, 1 entry)", "",
          "| Month | Code | Entry | Unlading | Entries | Pieces | Value USD | kg by sea |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["cty"] == "5830" and r["hs"][:6] == "950300" and r["cards"] == 1 and r["qty"] in (39480, 40000):
            L.append(f"| {r['ym']} | {r['hs']} | {DIST.get(r['de'], r['de'])} | {DIST.get(r['du'], r['du'])} | 1 | {r['qty']:,} | {r['val']:,} | {r['ves_kg']:,} |")
    L += ["", "## 3. India ball lines with unlading at Norfolk, or entry at Chicago or Cleveland, and India toy lines of 5,000 pieces or more at Norfolk, newest 6 months", "",
          "| Month | Code | Entry | Unlading | Entries | Pieces | Value USD | USD for each | kg air | kg sea |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: (r["ym"], r["hs"], r["de"], r["du"])):
        if r["cty"] == "5330" and r["ym"] in months[-6:] and (
                (r["hs"][:6] in ("950662", "950669") and (r["du"] == "14" or r["de"] in ("39", "41", "14")))
                or (r["hs"][:6] == "950300" and r["du"] == "14" and r["qty"] >= 5000)):
            L.append(f"| {r['ym']} | {r['hs']} {HS_NAME.get(r['hs'], '')} | {DIST.get(r['de'], r['de'])} | {DIST.get(r['du'], r['du'])} | {r['cards']} | {r['qty']:,} | {r['val']:,} | {per(r['val'], r['qty'])} | {r['air_kg']:,} | {r['ves_kg']:,} |")
    L += ["", "## 4. State match: India ball rows of Indiana and New Hampshire, matched to the 10-digit lines by value", "",
          "The state decides the buyer: Indiana = AndyMark, New Hampshire = FIRST (a lot with AndyMark on the bill can be counted there too). "
          "A lot-size India ball line at Norfolk that matches no row of the two states has a different buyer. "
          "A toy row (950300) is information only. A line with a different unlading district is not the Norfolk container.", ""] + state_match(rows, st)
    L += ["", "Known lines that are not the piece (round 20): Taiwan 9506696020 with entry Cleveland at 14.60 USD each (July and August 2026, one Indiana importer); "
          "Taiwan 9506992800 (lacrosse sticks) with entry and unlading Cleveland, mode other."]
    L += ["", "Round 39: the store has the imports for consumption (pieces and value) and the rate provision of each line. A line whose general imports and imports for consumption differ gets a note in section 1 (warehouse or zone entry). "
          "The district pairs Los Angeles/Los Angeles and Seattle/Seattle (with Tacoma) are in the store for Taiwan, China and Pakistan."]
    L += ["", "Limits: the file has no importer name and no state. Informal and courier entries are not in the file (thus an air sample does not show). The quantity unit can be a carton or a set: divide the kg by the quantity before you read a value for each piece. A line with mode \"other\" has no weight. The month is the month of the customs entry, which can be 1 to 5 weeks after the arrival of the ship.", ""]
    REPORT.write_text("\n".join(L), encoding="utf8")
    return fl


def state_rows() -> tuple[list[dict], set, set]:
    """India rows of the 3 watched codes in the state stores of census_watch.py.
    Return (rows, months in the Indiana and New Hampshire store, months in the all-states store)."""
    got, months, all_months = {}, set(), set()
    # the second store has the Ohio rows (round 24), the third store has the India rows of all states (round 39, G6)
    for i, name in enumerate(("state_in_nh.csv.gz", "state_oh.csv.gz", "state_india.csv.gz")):
        one = ROOT / "data" / "census" / name
        if not one.exists():
            continue
        with gzip.open(one, "rt") as f:
            for r in csv.reader(f):
                if len(r) != 9 or not r[3].isdigit():
                    continue
                if i != 1:
                    (all_months if i else months).add(r[3])
                if r[1] == "5330" and r[0] in BALL6 + (TOY6,):
                    got[(r[2], r[0], r[3])] = dict(hs6=r[0], state=r[2], ym=r[3], val=int(r[4]), air_val=int(r[5]), ves_val=int(r[7]), ves_kg=int(r[8]))
    return list(got.values()), months, all_months


def state_signals(st: list[dict], months: set, month: str) -> list[dict]:
    """G1: India rows of Indiana and New Hampshire by sea that stand above the base, for a month from 202611.
    Ball codes: 2,000 kg or more. Toy code: the median of the earlier months plus 4,000 kg, or more."""
    out = []
    for a in st:
        if a["ym"] != month or month < RULE_MONTH or a["state"] not in HOME:
            continue
        base = 0
        if a["hs6"] == TOY6:
            old = {x["ym"]: x["ves_kg"] for x in st if x["state"] == a["state"] and x["hs6"] == TOY6}
            base = statistics.median([old.get(m, 0) for m in months if m < month] or [0])
        if a["ves_kg"] >= (STATE_BALL_KG if a["hs6"] in BALL6 else base + STATE_TOY_STEP_KG):
            out.append(dict(a, ball=a["hs6"] in BALL6, base=base))
    return sorted(out, key=lambda a: (not a["ball"], a["state"], a["hs6"]))


def match_lines(a: dict, rows: list[dict]) -> list[list[dict]]:
    """The 10-digit India lines of the month that give the state row a: one line with the same value,
    or (G6, ball codes) 2 to 4 lines whose sea value and sea kg add up to the row."""
    lines = [r for r in rows if r["cty"] == "5330" and r["ym"] == a["ym"] and r["hs"][:6] == a["hs6"]]
    one = [[r] for r in lines if r["val"] == a["val"] or (a["ves_val"] and r["ves_val"] == a["ves_val"])]
    if one or a["hs6"] not in BALL6 or not a["ves_val"]:
        return one
    sea = [r for r in lines if 0 < r["ves_val"] <= a["ves_val"]]
    for n in (2, 3, 4):
        hit = [list(c) for c in itertools.combinations(sea, n)
               if sum(r["ves_val"] for r in c) == a["ves_val"] and sum(r["ves_kg"] for r in c) == a["ves_kg"]]
        if hit:
            return hit
    return []


def state_match(rows: list[dict], st: list[dict] | None = None) -> list[str]:
    """Round 20: the state file gives the state, this file gives pieces and districts.
    Match India ball rows of Indiana, New Hampshire and Ohio (from October 2026) to the 10-digit lines by exact value."""
    if st is None:
        if not (ROOT / "data" / "census" / "state_in_nh.csv.gz").exists():
            return ["The state file store is not there. Run `python3 census_watch.py` first."]
        st = state_rows()[0]
    st = [a for a in st if a["ym"] >= "202610" and a["state"] in HOME + ("OH",)]
    if not st:
        return ["No India ball row for Indiana, New Hampshire or Ohio from October 2026 in the state store (the November 2026 file comes approximately 2027-01-07)."]
    L = ["| Month | State | Code (6 digits) | State value USD | State kg by sea | 10-digit line with the same value | Pieces | USD for each | kg for each | Reading |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    who = {"IN": "AndyMark's lot (Indiana)", "NH": "FIRST's kit lot (New Hampshire); pieces / 3,700 teams = kit count",
           "OH": "a buyer in Ohio (Net World Sports), NOT AndyMark"}
    for a in sorted(st, key=lambda a: (a["ym"], a["state"], a["hs6"])):
        cand = match_lines(a, rows)
        if not cand:
            L.append(f"| {a['ym']} | {a['state']} | {a['hs6']} | {a['val']:,} | {a['ves_kg']:,} | no single line{' and no sum of 2 to 4 lines' if a['hs6'] in BALL6 else ''} (the state row is a sum of lines) | - | - | - | read section 3 for the month |")
        for c in cand:
            # G5: the label uses the pieces only. The number of entries and the price are information.
            pieces, at_norfolk = sum(r["qty"] for r in c), any(r["du"] == "14" for r in c)
            if a["hs6"] == TOY6:   # the rule does not count toy rows: regular toy lines of 8,000 pieces or more are usual
                read = "toy code: information only, the reading rule does not count toy rows" + (
                    ". The line has 8,000 pieces or more and unlading Norfolk: read it by hand" if pieces >= LOT_PIECES and at_norfolk else "")
            elif pieces < LOT_PIECES:
                read = "fewer than 8,000 pieces: not a container lot"
            elif a["state"] in HOME and not at_norfolk:
                read = "8,000 pieces or more, but the unlading is not Norfolk: this is not the Norfolk container. It is a different India ball lot of this state: read it by hand"
            else:
                read = who[a["state"]] + ": LIKELY"
            if len(c) > 1:
                read = f"the state row is the sum of {len(c)} lines ({sum(r['qty'] for r in c):,} pieces): " + read
            for r in c:
                L.append(f"| {a['ym']} | {a['state']} | {a['hs6']} | {a['val']:,} | {a['ves_kg']:,} | {r['hs']} {HS_NAME.get(r['hs'], '')}, entry {DIST.get(r['de'], r['de'])}, unlading {DIST.get(r['du'], r['du'])}, {r['cards']} entries | "
                         f"{r['qty']:,} | {per(r['val'], r['qty'])} | {per(r['ves_kg'], r['qty'], 3)} | {read}. Information only: number of entries {r['cards']}, {per(r['val'], r['qty'])} USD each |")
    return L


def classify(rows: list[dict], st: list[dict], months: set, all_months: set, month: str = RULE_MONTH, today: dt.date | None = None) -> dict:
    """Round 39 reading rule. rows: 10-digit lines. st, months, all_months: as state_rows() gives them.
    Return dict(outcome = "O1", "O1b", "O2", "O3", "O0" or None (no outcome yet), top = one line, evidence = lines).
    With an outcome from the file there are also: pattern (the outcome without the control), control, mixed (a lot line
    and a state row that do not agree), agree (the Norfolk lines that agree with an Indiana or New Hampshire row)."""
    name = dt.date(int(month[:4]), int(month[4:]), 1).strftime("%B %Y") + " file"
    india = [r for r in rows if r["cty"] == "5330" and r["ym"] == month]
    have_lines, have_state = any(r["ym"] == month for r in rows), month in months
    if not have_lines and not have_state:
        if (today or dt.date.today()) >= KICKOFF:
            return dict(outcome="O0", top=f"{name}: not published before kickoff. Outcome O0: no change (A 0.56, B 0.32).", evidence=[])
        return dict(outcome=None, top=f"{name}: not published yet", evidence=[])
    if not (have_lines and have_state):
        return dict(outcome=None, evidence=[], top=f"{name}: only the {'10-digit' if have_lines else 'state'} file is in the store. No outcome yet. "
                                                    f"Run `python3 census_watch.py` and `python3 census_detail.py` again.")
    ev, hist = [], history(rows)
    # Control: the Savi lot (arrival Savannah 2026-11-19, 14,510 pieces) must be in the file.
    # Only the football code counts: the earlier Savi lots have this code. Other codes at Savannah have other importers (volleyballs, February 2026).
    sav = sorted((r for r in india if r["hs"][:6] == "950662" and r["du"] == "17"), key=lambda r: -r["qty"])
    foot = [r for r in sav if r["hs"] == CONTROL_CODE]
    control = sum(r["qty"] for r in foot) >= CONTROL_PIECES
    rest = sum(r["qty"] for r in sav) - sum(r["qty"] for r in foot)
    ev.append(f"Control {'OK' if control else 'MISSING'}: India lines with the football code {CONTROL_CODE} and unlading Savannah have {sum(r['qty'] for r in foot):,} pieces "
              f"(the rule needs {CONTROL_PIECES:,} or more)." + (" Largest line: " + line_text(foot[0]) + "." if foot else "")
              + (f" The other 9506.62 codes at Savannah have {rest:,} pieces. The control does not count them: read them by hand." if rest and not control else ""))
    # India ball lines with unlading Norfolk. Toy lines are information only.
    # cands: the lines (or one group of lines) that a state row can agree with. lot: a lot line.
    # hidden: a regular line with a jump (a lot at the same price can be in it: only a state row can show it).
    cands, small = [], []
    for r in sorted(india, key=lambda r: -r["qty"]):
        if r["du"] != "14" or r["hs"][:6] not in BALL6 + (TOY6,):
            continue
        a = assess(r, hist)
        if r["hs"][:6] == TOY6:
            if a["lot"] and a["ball_kg"]:
                ev.append("Information (toy code, the rule does not count it): " + line_text(r) + ".")
        elif a["regular"]:
            hidden = a["jump"] >= JUMP_PIECES
            ev.append(f"Regular importer{', more lots' if hidden else ''} ({a['name']}). It is not a lot line, unless a state row below agrees with it: " + line_text(r) + ".")
            cands.append(dict(lines=[r], kgs=a["lot_kgs"] if hidden else [], lot=False, hidden=hidden))
        elif a["lot"]:
            cands.append(dict(lines=[r], kgs=a["lot_kgs"], lot=True, hidden=False))
            ev.append("Norfolk lot line: " + line_text(r) + (f". Part above the usual level: approximately "
                      f"{' to '.join(f'{k:,.0f}' for k in sorted({a['lot_kgs'][0], a['lot_kgs'][-1]}))} kg" if a["lot_kg"] != r["ves_kg"] else "") + ".")
        else:
            small.append(r)
            ev.append("Small Norfolk line (fewer than 8,000 pieces), not a lot line: " + line_text(r) + ".")
    if sum(r["qty"] for r in small) >= LOT_PIECES:   # one lot in 2 or more lines (2 codes, or 2 entry districts)
        cands.append(dict(lines=small, kgs=[sum(r["ves_kg"] for r in small)], lot=True, hidden=False))
        ev.append(f"Norfolk lot line, split: the {len(small)} small Norfolk lines above have {sum(r['qty'] for r in small):,} pieces and "
                  f"{sum(r['ves_kg'] for r in small):,} kg by sea together. Read them as one lot (2 or more codes, or 2 or more entry districts). "
                  "Check by hand that the lines can have one buyer. From June 2025 to October 2026 the small Norfolk lines of one month had 2,435 pieces together at most.")
    else:
        cands += [dict(lines=[r], kgs=[r["ves_kg"]], lot=False, hidden=False) for r in small]
    lots = [c for c in cands if c["lot"]]

    def kg_agree(s: dict, c: dict) -> bool:
        same = [r for r in c["lines"] if r["hs"][:6] == s["hs6"]]
        kgs = c["kgs"] if len(c["lines"]) == 1 else [sum(r["ves_kg"] for r in same)]
        return bool(same) and any(kg > 0 and abs(s["ves_kg"] - kg) <= 0.2 * kg for kg in kgs)

    # State rows of Indiana and New Hampshire
    sig = state_signals(st, months, month)
    agree, agree_lines = [], []   # the candidates that give O1, and their lines
    equal = {i: [r for c in match_lines(s, rows) for r in c] for i, s in enumerate(sig) if s["ball"]}
    home = [r for ex in equal.values() for r in ex]   # each line that equals an Indiana or New Hampshire ball row, or is a part of its sum
    for i, s in enumerate(sig):
        text = f"{s['state']} row India {s['hs6']}: {s['ves_kg']:,} kg by sea, {s['ves_val']:,} USD by sea"
        if not s["ball"]:
            ev.append(f"Information (toy row, the rule does not count it): {text}; the median of the earlier months is {s['base']:,.0f} kg.")
            continue
        exact = equal[i]
        if exact:   # the row equals a line or a sum of lines: only these lines count, there is no weight test
            hit = [c for c in cands if any(r in exact for r in c["lines"])]
        else:
            hit = [c for c in cands if kg_agree(s, c)]
        # O1 needs a lot line: a lot line, a regular line with a jump, or 8,000 pieces or more that equal the row.
        # A split lot: the lines of it that equal the Indiana and New Hampshire rows must have the lot size together.
        same = lambda c: sum(r["qty"] for r in c["lines"] if r in home)
        strong = [c for c in hit if same(c) >= LOT_PIECES or ((c["lot"] or c["hidden"]) and not (exact and len(c["lines"]) > 1))]
        agree += [c for c in strong if c not in agree]
        found = [r for c in (strong or hit) for r in c["lines"] if not exact or r in exact]
        agree_lines += found if strong else []
        shown = "; ".join(line_text(r) for r in found)
        if strong:
            text += ". It agrees with the Norfolk line " + shown
            if not any(c["lot"] for c in strong):
                text += (". The price is the price of a regular importer, but " + ("the row equals the line" if exact else "the sea kg agree with the part above the usual level")
                         + ": read the line as the lot line of this state")
        elif hit:
            text += (f". A Norfolk line that is not a lot line (fewer than 8,000 pieces) {'equals the row, or it is a part of the sum that equals the row' if exact else 'is within 20% of its sea kg'}: {shown}. "
                     "This does not give O1: check the line by hand")
        elif exact:
            text += ". It equals a line that is not at Norfolk (another India ball lot of this state): " + "; ".join(line_text(r) for r in exact)
        else:
            text += ". No Norfolk line agrees with it"
        ev.append(f"State signal: {text}.")
    balls = [s for s in sig if s["ball"]]
    if not balls:
        ev.append("No India ball row of 2,000 kg or more by sea for Indiana or New Hampshire.")
    # G6: name the state of a lot that is not Indiana's or New Hampshire's
    named = []
    for c in lots:
        if c in agree:
            continue
        codes, val = {r["hs"][:6] for r in c["lines"]}, sum(r["ves_val"] for r in c["lines"])
        other = [x for x in st if x["ym"] == month and x["state"] not in HOME and x["hs6"] in codes and x["ves_kg"]]
        near = [x for x in other if x["ves_val"] == val]   # the same sea value: this is the state of the lot
        how = "equal the sea value of"
        if not near:   # sea kg within 20%, and the row does not equal a different line
            near, how = [x for x in other if kg_agree(x, c) and not match_lines(x, rows)], "are within 20% of the sea kg of"
        named += near
        what = f"the lot line {c['lines'][0]['hs']}" if len(c["lines"]) == 1 else f"the split lot ({len(c['lines'])} lines)"
        ev.append(f"State rows that {how} {what} ({sum(r['ves_kg'] for r in c['lines']):,} kg): "
                  + (", ".join(f"{x['state']} ({x['ves_kg']:,} kg, {x['ves_val']:,} USD by sea)" for x in near) or
                     ("none" if month in all_months else "not known, the all-states store does not have this month")) + ".")
    for x in st:
        if x["ym"] == month and x["state"] == "OH" and x["hs6"] in BALL6 and x["ves_kg"] and x not in named:
            ev.append(f"Ohio row India {x['hs6']}: {x['ves_kg']:,} kg by sea. It agrees with no lot line. Net World Sports (Ohio) had a lot at Norfolk on 2026-11-07: a regular importer, not the lot.")
    pattern = "O1" if agree else "O1b" if balls else "O2" if lots else "O3"
    mixed = pattern == "O1b" and bool(lots)
    if mixed:
        ev.append("Mixed case: a Norfolk lot line is there, but it does not agree with the state row. The rule has no value for this case. "
                  "Read it by hand: B is between the O2 value and the O1b value, A is as in O1b.")
    out = pattern if control else "O0"
    what, lr, b, a_new = RULE[out]
    top = f"{name}: outcome {out} ({what}). Likelihood ratio for B: {lr}. B goes to {b}, A goes to {a_new}."
    if mixed:   # the O1b text says "no Norfolk lot line": that is false here
        top = (f"{name}: outcome O1b, mixed case (an Indiana or New Hampshire India ball row by sea, and a Norfolk lot line that does not agree with it). "
               f"The rule has no value for this case. Read the evidence by hand: B is between {RULE['O2'][2]} (O2) and {RULE['O1b'][2]} (O1b), A goes to {RULE['O1b'][3]} (as O1b).")
    if not control:
        top = (f"{name}: outcome O0, because the control is missing (the Savi lot at Savannah). No change: B stays 0.32, A stays 0.56. "
               f"Without the control the lines show pattern {pattern}{' (mixed case)' if mixed else ''}: read the evidence by hand.")
    return dict(outcome=out, pattern=pattern, control=control, mixed=mixed, top=top, evidence=ev,
                agree=agree_lines)


# Round 39 inputs of the rule: the chance of each outcome in the 3 states (B; A and not B; not A).
# O1b is the rest (1 minus the sum of the 3 other outcomes). All values are GUESS.
RULE_P = {"O1": (0.518, 0.092, 0.027), "O1b": (0.107, 0.251, 0.014), "O2": (0.153, 0.474, 0.691), "O3": (0.222, 0.183, 0.268)}
NOW_A, NOW_B = 0.571, 0.349     # FINDINGS.md section 0.43 (the first paragraph gives 0.57 and 0.35)


def rule_now(a: float = NOW_A, b: float = NOW_B) -> dict:
    """The reading rule from given start values. Return for each outcome: (chance of the outcome, new B, new A)."""
    states = (b, a - b, 1 - a)
    out = {}
    for k, like in RULE_P.items():
        parts = [x * y for x, y in zip(states, like)]
        tot = sum(parts)
        out[k] = (tot, parts[0] / tot, (parts[0] + parts[1]) / tot)
    return out


def rule_lines(res: dict) -> list[str]:
    """The report section for the reading rule (the same text in CENSUS.md and CENSUS_DETAIL.md)."""
    L = ["## Reading rule for the November 2026 file", "", f"**{res['top']}**", ""]
    L += ["- " + e for e in res["evidence"]] + ([""] if res["evidence"] else [])
    L += ["The rule is from round 39 (judge). All values are GUESS. A = the piece is the rugby-shape ball of Sporting Syndicate International (start 0.56). "
          "B = the Norfolk container of 2026-11-09 is AndyMark's (start 0.32). Apply the rule one time. "
          "If A or B changed before (for example after the box post), use the likelihood ratio and not the new values.", "",
          "| Outcome | What the file shows | Likelihood ratio for B | New B | New A |", "|---|---|---|---|---|"]
    L += [f"| {k} | {v[0]} | {v[1]} | {v[2]} | {v[3]} |" for k, v in RULE.items()]
    L += ["", f"The table above starts from the values of round 39. The present estimates are A = {NOW_A:.2f} and B = {NOW_B:.2f} (FINDINGS.md, first paragraph, after round 43). "
          "From the present estimates the same rule gives:", "", "| Outcome | Chance of this outcome | New B | New A |", "|---|---|---|---|"]
    L += [f"| {k} | {p_o:.2f} | {b_:.2f} | {a_:.2f} |" for k, (p_o, b_, a_) in rule_now().items()]
    L += [f"| O0 | | {NOW_B:.2f} (no change) | {NOW_A:.2f} (no change) |"]
    L += ["",
          "- Lot line: an India ball line (code 9506.62 or 9506.69) with unlading Norfolk and 8,000 pieces or more, or a jump of 5,000 pieces or more in a regular line at a different price. "
          "Small Norfolk lines that have 8,000 pieces or more together are one lot line (a lot split over codes or entry districts). "
          "A regular importer at its usual price is not a lot line (Champro type: 9506624080, entry Chicago, approximately 2.75 USD each; Net World Sports type: 9506624080, entry and unlading Norfolk, 400 to 2,000 pieces). "
          "Exception: a line of 8,000 pieces or more that equals an Indiana or New Hampshire row is a lot line at any price, because the state row decides.",
          "- State row: an India ball row of Indiana or New Hampshire with 2,000 kg or more by sea. It agrees with a Norfolk line if the row equals the line, or a sum of 2 to 4 lines with this line. "
          "If the row equals no line and no sum, it agrees if the sea kg are within 20% of the line (for a regular line with a jump: of the part above a regular lot). "
          "A row that equals a line at a different port does not agree. A Norfolk line of fewer than 8,000 pieces does not give O1.",
          "- Mixed case: a Norfolk lot line and an Indiana or New Hampshire row that does not agree with it. The report shows O1b with the words \"mixed case\". B is then between the O2 value and the O1b value.",
          "- Only the state row separates B from not-B. The entry district alone does not.",
          "- Control: the Savi lot that arrived at Savannah on 2026-11-19 (14,510 pieces) must show as an India 9506.62 line at Savannah. If it is missing, read the file as O0. "
          f"The script counts the football code {CONTROL_CODE} only: {CONTROL_PIECES:,} pieces or more. The earlier Savi lots have this code (11,130 to 18,782 pieces in 4 stored months).",
          "- Net World Sports (Ohio) had a lot at Norfolk on 2026-11-07. A small Norfolk line or an Ohio row from it is a regular importer. It is not the lot.",
          "- The price for each piece and the number of entries are information only. They are never a pass or fail condition (FUEL was 2.00 USD for each piece; the Savi container had 15 entries).",
          "- Toy lines (code 9503) and toy rows are information only: regular toy imports hide a lot of this size. If the lot has a toy code, the outcome is most likely O3.",
          "- The chance that the lot is in the November file, if B is true: 0.85 (0.75 to 0.95).", ""]
    return L


def month_add(m: str, n: int = 1) -> str:
    y, mo = int(m[:4]), int(m[4:]) + n
    y += (mo - 1) // 12
    return f"{y}{(mo - 1) % 12 + 1:02d}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--seed", default="")
    a = ap.parse_args()
    if a.seed:
        seed(Path(a.seed))
    rows = load()
    got = []
    if not a.report and not a.seed:
        months = sorted({r["ym"] for r in rows})
        nxt = month_add(months[-1]) if months else FIRST_MONTH
        this_month = f"{dt.date.today():%Y%m}"
        while nxt < this_month:
            r = ingest(nxt)
            print(f"census detail {nxt}: {r}")
            if r != "ok":
                break
            got.append(nxt)
            nxt = month_add(nxt)
        if got:
            rows = load()
    st, st_months, all_months = state_rows()   # read the state stores one time
    res = classify(rows, st, st_months, all_months)
    fl = write_report(rows, res, st if st_months else None)
    for m in got:
        hits = [r for r in fl if r["ym"] == m]
        toys = sum(r["hs"][:6] == TOY6 for r in hits)
        print(f"ALERT census detail: new month {m} is in. {len(hits) - toys} possible rugby ball lots with a ball code, {toys} lines with a toy code (information only). Read data/CENSUS_DETAIL.md.")
        for r in hits[:5]:
            print(f"  {r['score']} {r['hs']} {r['qty']} pieces {r['val']} USD {r['ves_kg']} kg: {r['why']}")
    print(("ALERT census detail: reading rule: " if RULE_MONTH in got else "Reading rule: ") + res["top"])
    for e in res["evidence"]:
        print("  " + e)
    if got:   # the reading rule in data/CENSUS.md uses the 10-digit lines too: write that report again
        subprocess.run([sys.executable, str(ROOT / "census_watch.py"), "--report"], stdout=subprocess.DEVNULL)
    print(f"Report: {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
