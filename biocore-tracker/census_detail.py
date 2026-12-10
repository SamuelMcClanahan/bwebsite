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

Round 47: classify() applies the reading rule for the November 2026 file
(outcomes N1, N1f, N2, N3, N4a, N4b, N0). The rule looks for the weight of the lot
(7,831.5 kg gross, 681 cartons). It uses the 10-digit lines of this script and
the state rows of census_watch.py. The two reports show the result at the top.
The rule of round 39 (outcomes O1, O1b, O2, O3, O0) is kept as classify_old(), for information only.
Round 48: the lot can hold a light custom ball (approximately 30,000 to 34,000 balls of 0.23 to 0.26 kg gross each).
The script takes 38 to 50 balls for each carton as a light ball (approximately 26,000 to 34,000 balls, 0.23 to 0.30 kg gross each).
A key line has 0.20 to 0.8 kg for each piece.
Round 49: a line of the regular code in the merged window is a merged key if its price is above the regular price,
or if it has less than 0.33 kg for each piece (a light lot can be inside). In each other case it is not a key.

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

# ---- Round 47: reading rule for the November 2026 file (N-table). The rule looks for the weight of the lot. All values are GUESS. ----
RULE_MONTH = "202611"
LATE_MONTH = "202612"            # the lot can be in the December file if the entry date was late
KICKOFF = dt.date(2027, 1, 9)
LOT_KG, LOT_CTN = 7831.5, 681    # the Norfolk lot of 2026-11-09 (container FSCU8311034): gross weight and cartons of the bill
KEY_KG = (6890, 8223)            # strong window: gross minus 12% for a broker who declares net weight, gross plus 5%
WEAK_KG = (6657, 8600)           # weak window: minus 15%, plus approximately 10%
KEY_USD = 4.0                    # a line with code 9506624080 is a key from 4 USD for each piece (exceptions: the light line and the merged key)
CHAMPRO_CODE = "9506624080"      # the code of the regular importer (Champro type): entry Chicago, approximately 2.75 USD for each piece, Illinois
CHAMPRO_KG, CHAMPRO_USD = (3700, 5300), (2.34, 3.16)   # the regular Champro-type lot that is subtracted from a merged line
CHAMPRO_KG_EACH = (0.35, 0.46)   # sea kg for each piece of the Champro type (the stored lines with entry Chicago have 0.357 to 0.455)
CHAMPRO_MIN_KG_EACH = 0.30       # round 48, limit of the script: a line of the Champro code below this weight for each piece is not a regular importer
MERGED_KG = (KEY_KG[0] + CHAMPRO_KG[0], KEY_KG[1] + CHAMPRO_KG[1])   # a line with the lot and a regular lot: 10,590 to 13,523 kg
# Round 49: a line in the merged window with less than this sea weight for each piece can have a light lot inside.
# 2 or 3 regular lots keep 0.35 kg or more. A light lot of 30,000 to 34,050 pieces (7,831.5 kg) and one regular lot
# (3,700 to 5,300 kg, 0.35 to 0.46 kg each) give 0.258 to 0.316 kg for each piece.
MERGED_LIGHT_KG_EACH = 0.33
# The smallest light lot that is below the limit with each regular lot (the heavy one: 5,300 kg at 0.46 kg each): 28,271 pieces (41.5 for each carton)
MERGED_LIGHT_PIECES = (LOT_KG + CHAMPRO_KG[1]) / MERGED_LIGHT_KG_EACH - CHAMPRO_KG[1] / CHAMPRO_KG_EACH[1]
# Round 48 (FINDINGS.md section 0.48): the lot can hold a ball of normal mass (case 1: approximately 16,500 balls, 21 to 28 for each carton)
# or a light custom ball (case 2: approximately 30,000 to 34,000 balls, 44 to 50 for each carton, 0.23 to 0.26 kg gross for each piece).
CTN_BALLS = (21, 50)             # expected balls for each carton: pieces / 681
CTN_NORMAL, CTN_LIGHT = (21, 28), (38, 50)   # balls for each carton: a ball of normal mass, a light custom ball
CTN_CASE2 = (44, 50)             # case 2 of section 0.48. CTN_LIGHT starts at 38 = 11.5 kg for each carton / 0.30 kg for each piece
KEY_BALL_KG = (0.20, 0.8)        # sea weight for each piece of a line of a key, kg (BALL_KG is for the old rule and the score)
STATE_TOY_STEP_N4A = 6500        # N4a: an Indiana toy row is a signal from the median of the earlier months plus this weight
NOW_A, NOW_B = 0.760, 0.638      # FINDINGS.md section 0.47 (the first paragraph gives 0.76 and 0.64)
# The chance of each outcome in the 3 states (B; A and not B; not A). All values are GUESS
# (round 47 judge, not-B columns corrected for the buyer mix after the Chicago fact). Each column sums to 1.
RULE_N = {"N1": (0.565, 0.078, 0.080), "N1f": (0.003, 0.029, 0.001), "N2": (0.090, 0.495, 0.510),
          "N3": (0.029, 0.087, 0.090), "N4a": (0.155, 0.049, 0.050), "N4b": (0.158, 0.262, 0.269)}
RULE_TEXT = {  # outcome: what the file shows
    "N1": "a key line (India ball line, unlading Norfolk, the weight of the lot) and an Indiana India ball row by sea that agrees with it",
    "N1f": "a key line and a New Hampshire India ball row by sea that agrees with it (no Indiana row)",
    "N2": "a key line, and a row of a different state (for example Illinois) agrees with it",
    "N3": "a key line, and no single state row agrees with it",
    "N4a": "no key line, but an Indiana India ball row of 2,000 kg or more by sea, or an Indiana toy row that is 6,500 kg or more above its median",
    "N4b": "no key line and no Indiana jump",
    "N0": "the file is not published before kickoff, or the control fails",
}
# ---- Round 39: values of the old rule and of the score in flags() (all values are GUESS, round 39 judge) ----
BALL6, TOY6 = ("950662", "950669"), "950300"
HOME = ("IN", "NH")              # Indiana = AndyMark, New Hampshire = FIRST
UNKNOWN_STATE = "XX"             # a row of the state files with no known state: it is not "a different state"
LOT_PIECES = 8000                # a container lot has 8,000 pieces or more
JUMP_PIECES = 5000               # a second lot in a regular line shows as a jump of this size
TOY_JUMP_MAX = 40000             # a lot (8,000 to 32,000 pieces) cannot be seen in a larger jump of a toy line
BALL_KG = (0.25, 0.8)            # shipping weight for each piece of a ball candidate, kg (old rule assess() and score flags(); the N-rule uses KEY_BALL_KG)
STATE_BALL_KG = 2000             # G1: an India ball row of Indiana or New Hampshire by sea is a signal from this weight
STATE_TOY_STEP_KG = 4000         # G1: a toy row is a signal from the median of the earlier months plus this weight (alert of census_watch.py)
CONTROL_PIECES = 10000           # the Savi lot of 2026-11-19 at Savannah has 14,510 pieces on the bill
CONTROL_CODE = "9506624040"      # the 4 stored months with 10,000 pieces or more at Savannah have this code there (11,130 to 18,782 pieces)
# Regular importers (round 39 lane report, sections 3.3 and 4.1): (code, entry, unlading) -> (name, usual pieces, usual USD for each piece).
REGULAR = {("9506624080", "39", "14"): ("Champro type", 12000, 2.75), ("9506624080", "39", "10"): ("Champro type", 12000, 2.75),
           ("9506624080", "14", "14"): ("Net World Sports type", 1000, 9.15),
           ("9503000071", "41", "14"): ("regular India toy line (1.15 kg for each piece)", 13500, 3.00)}
# Round 39, replaced in round 47. The report shows this table as information only.
OLD_RULE = {  # outcome: (what the file shows, likelihood ratio for B, new B, new A), start values A 0.56 and B 0.32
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
            f"{r['val']:,} USD ({usd_text(unit(r))} each), {r['ves_kg']:,} kg by sea ({kg_text(kg_each(r))} kg each)")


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


def key_notes(fl: list[dict], res: dict) -> list[dict]:
    """Round 49: the rows of flags() with a note for each row that is a line of a key of the reading rule (the November result and the December result).
    The old score can name a light key line a regular importer: the note says that the reading rule decides. flags() does not change."""
    same = lambda r: tuple(r.get(f) for f in FIELDS)
    kinds = {same(x): k["kind"] for part in (res, res.get("december") or {}) for k in part.get("keys", []) for x in k["lines"]}
    out = []
    for r in fl:
        kind = kinds.get(same(r))
        if kind:
            if kind == "weak merged":   # a merged line holds a regular lot of the Champro type too
                note = f"Key line of the reading rule ({kind}): the line can hold a regular lot and the lot"
                if "regular importer" in r["why"]:
                    note += ". The words \"regular line\" and \"regular importer\" in this cell are from the old score: they are true for a part of the line only"
            else:
                note = f"Key line of the reading rule ({kind})" + (": a light ball at a low price, not the Champro type" if light_low(r) else "")
                if "regular importer" in r["why"]:
                    note += ". The words \"regular line\" and \"regular importer\" in this cell are from the old score: ignore them"
            r = dict(r, why=note + ". Old score: " + r["why"])
        out.append(r)
    return out


def write_report(rows: list[dict], res: dict | None = None, st: list[dict] | None = None) -> list[dict]:
    """res: the result of classify(). st: the state rows. Without them the function reads the state stores itself."""
    months = sorted({r["ym"] for r in rows})
    res = res or classify(rows, *state_rows())
    fl = key_notes(flags(rows, agree=res.get("agree")), res)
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
        L.append("No line with a score of 50 or more. The score does not show each key line (see the note for round 48 below). The reading rule above decides. "
                 "The Norfolk lot arrived on 2026-11-09. It will be in the file of November or December 2026.")
    L += ["", "How to read a line here (round 6 judge, 2026-12-09; corrected in round 39):", "",
          f"- Round 47: the reading rule above looks for the weight of the lot ({KEY_KG[0]:,} to {KEY_KG[1]:,} kg by sea), and it has a price filter for code {CHAMPRO_CODE}. "
          "The score and the notes below are from round 39 (8,000 pieces or more). They are a help to find lines only.",
          f"- Round 48: the reading rule takes {KEY_BALL_KG[0]:.2f} to {KEY_BALL_KG[1]} kg for each piece (the lot can hold a light custom ball of approximately 0.23 to 0.30 kg gross for each piece). "
          f"The score keeps {BALL_KG[0]} to {BALL_KG[1]} kg: it goes down by 40 for a lighter ball. "
          "A light key line can be missing in the table above, also when a state row agrees with it. "
          f"Example: code {CHAMPRO_CODE}, entry Chicago, the usual price of the regular importer and less than {BALL_KG[0]} kg for each piece give a score of 45 or less. "
          "When such a line is in the table, the old score can name it a regular importer. A note at the start of the cell \"Why\" marks each key line of the reading rule. The reading rule decides.",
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


def classify_old(rows: list[dict], st: list[dict], months: set, all_months: set, month: str = RULE_MONTH, today: dt.date | None = None) -> dict:
    """Round 39 reading rule, replaced in round 47 by classify(). The report shows its pattern as information only.
    The values in its top line are the start values of round 39. rows: 10-digit lines. st, months, all_months: as state_rows() gives them.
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
    what, lr, b, a_new = OLD_RULE[out]
    top = f"{name}: outcome {out} ({what}). Likelihood ratio for B: {lr}. B goes to {b}, A goes to {a_new}."
    if mixed:   # the O1b text says "no Norfolk lot line": that is false here
        top = (f"{name}: outcome O1b, mixed case (an Indiana or New Hampshire India ball row by sea, and a Norfolk lot line that does not agree with it). "
               f"The rule has no value for this case. Read the evidence by hand: B is between {OLD_RULE['O2'][2]} (O2) and {OLD_RULE['O1b'][2]} (O1b), A goes to {OLD_RULE['O1b'][3]} (as O1b).")
    if not control:
        top = (f"{name}: outcome O0, because the control is missing (the Savi lot at Savannah). No change: B stays 0.32, A stays 0.56. "
               f"Without the control the lines show pattern {pattern}{' (mixed case)' if mixed else ''}: read the evidence by hand.")
    return dict(outcome=out, pattern=pattern, control=control, mixed=mixed, top=top, evidence=ev,
                agree=agree_lines)


# Round 39 inputs of the old rule: the chance of each outcome in the 3 states (B; A and not B; not A).
# O1b is the rest (1 minus the sum of the 3 other outcomes). All values are GUESS. Round 39, replaced in round 47.
OLD_RULE_P = {"O1": (0.518, 0.092, 0.027), "O1b": (0.107, 0.251, 0.014), "O2": (0.153, 0.474, 0.691), "O3": (0.222, 0.183, 0.268)}


# --------------------------------------------------------------------------
# Round 47: the reading rule that looks for the weight of the lot (N-table)
# --------------------------------------------------------------------------
def sea_each(r: dict) -> float:
    """Sea kg for each piece of a line."""
    return r["ves_kg"] / r["qty"] if r["qty"] else 0.0


def low_price(r: dict) -> bool:
    """A line with the code of the regular importer (9506624080) and below 4 USD for each piece."""
    return r["hs"] == CHAMPRO_CODE and r["qty"] > 0 and unit(r) < KEY_USD


def champro(r: dict) -> bool:
    """A line of the regular importer (Champro type): code 9506624080, below 4 USD for each piece, and 0.30 kg or more by sea for each piece
    (round 48: the Champro type has 0.35 to 0.46 kg for each piece)."""
    return low_price(r) and sea_each(r) >= CHAMPRO_MIN_KG_EACH


def light_low(r: dict) -> bool:
    """Round 48: a light ball at a low price. Code 9506624080 and below 4 USD for each piece, but less than 0.30 kg by sea for each piece.
    This is not the regular importer (Champro type)."""
    return low_price(r) and 0 < sea_each(r) < CHAMPRO_MIN_KG_EACH


def regular_name(r: dict) -> str:
    """The name of the regular importer of the table REGULAR, if the line has its code and districts and its usual price (within 15%). Else ""."""
    name, _pieces, price = REGULAR.get((r["hs"], r["de"], r["du"]), ("", 0, 0.0))
    return name if price and r["qty"] and abs(unit(r) / price - 1) <= 0.15 else ""


def holds_champro(s: dict) -> bool:
    """The state row that normally holds the Champro-type lines: Illinois, code 9506.62 (the Champro-type lines have code 9506624080)."""
    return s["state"] == "IL" and s["hs6"] == CHAMPRO_CODE[:6]


def dist_text(code: str) -> str:
    """A district with its name, for example "39 Chicago". A district with no stored name shows as its number."""
    return f"{code} {DIST[code]}" if code in DIST else code


def kg_text(x: float) -> str:
    """A weight for each piece as text, with 3 decimal places. Near a limit of the rule the text has more decimal places,
    so that it agrees with the test of the script (0.299988 kg shows as 0.29999, not as 0.300)."""
    lows = (KEY_BALL_KG[0], CHAMPRO_MIN_KG_EACH, MERGED_LIGHT_KG_EACH, CHAMPRO_KG_EACH[0])   # the script tests "less than" for these limits
    n = 3
    while n < 9 and (any((x < lim) != (float(f"{x:.{n}f}") < lim) for lim in lows) or (x > KEY_BALL_KG[1]) != (float(f"{x:.{n}f}") > KEY_BALL_KG[1])):
        n += 1
    return f"{x:.{n}f}"


def usd_text(x: float) -> str:
    """A price for each piece as text, with 2 decimal places. Just below 4 USD the text has more decimal places (3.9999, not 4.00):
    the price filter tests "less than 4 USD" with the exact value."""
    n = 2
    while n < 8 and (x < KEY_USD) != (float(f"{x:.{n}f}") < KEY_USD):
        n += 1
    return f"{x:.{n}f}"


def price2(r: dict) -> float:
    """The price for each piece with 2 decimal places: the value that the text shows. The merged key uses it."""
    return round(unit(r), 2)


def merged_by(r: dict) -> tuple[bool, bool]:
    """Round 49: why a line with code 9506624080 in the merged window is a merged key. Return (by the price, by the weight for each piece).
    By the price: above the regular price (a lot of normal mass can be inside). By the weight: less than 0.33 kg by sea for each piece (a light lot can be inside)."""
    return price2(r) > CHAMPRO_USD[1], 0 < sea_each(r) < MERGED_LIGHT_KG_EACH


def light_text(r: dict) -> str:
    """The values that make a line a light ball at a low price (the values that light_low() tests)."""
    return (f"code {CHAMPRO_CODE}, {usd_text(unit(r))} USD and {kg_text(sea_each(r))} kg by sea for each piece; "
            f"the limits are {KEY_USD:.2f} USD and {CHAMPRO_MIN_KG_EACH:.2f} kg")


def key_line_text(r: dict) -> str:
    return (f"code {r['hs']}, entry district {dist_text(r['de'])}, {r['qty']:,} pieces, {r['ves_kg']:,} kg by sea, {kg_text(sea_each(r))} kg for each piece, "
            f"{usd_text(unit(r))} USD for each piece, {r['cards']} {'entry' if r['cards'] == 1 else 'entries'}")


def find_keys(lines: list[dict]) -> tuple[list[dict], list[str]]:
    """The key lines among the India lines of one month. Only a ball line (code 9506.62 or 9506.69) with unlading Norfolk can be a key,
    at any entry district. A toy line is never a key. Return (keys, evidence lines). A key is dict(kind, lines, kg, pieces, per_ctn). kind: "strong", "weak single", "weak split" or "weak merged".
    The price is unit(): the general value for each piece (for a line that is all by sea it equals the sea value for each piece).
    Round 48: the ball weight is KEY_BALL_KG. A line with code 9506624080 below 4 USD is the regular importer only with 0.30 kg or more for each piece;
    a lighter line with the weight of the lot is a weak single key, and a lighter line below the weak window can be a part of a split key.
    Round 49: a line with code 9506624080 in the merged window is a merged key if its price is above the regular price (a lot of normal mass can be inside),
    or if it has less than 0.33 kg for each piece (a light lot can be inside). See merged_by()."""
    keys, parts, ev = [], [], []
    make = lambda kind, c: dict(kind=kind, lines=list(c), kg=sum(r["ves_kg"] for r in c), pieces=sum(r["qty"] for r in c),
                                per_ctn=sum(r["qty"] for r in c) / LOT_CTN)
    inside = lambda kg, win: win[0] <= kg <= win[1]
    usd = f"{CHAMPRO_USD[0]:.2f} to {CHAMPRO_USD[1]:.2f} USD"
    for r in sorted((r for r in lines if r["du"] == "14" and r["hs"][:6] in BALL6), key=lambda r: -r["ves_kg"]):
        kg, each, regular, light = r["ves_kg"], sea_each(r), champro(r), light_low(r)
        if not r["qty"] or not kg:
            ev.append("Norfolk ball line with no pieces or no sea weight. It is not a key: " + line_text(r) + ".")
        elif regular and inside(kg, WEAK_KG):
            per = round(r["qty"] / LOT_CTN, 1)
            ev.append("Regular importer (Champro type) with a full container. It is not the key line. Chance of this in a month: approximately 0.12 (GUESS): " + line_text(r) + "."
                      + (f" Note: the line has {per:.1f} balls for each carton of the lot and {kg_text(each)} kg by sea for each piece. This is near the limit for a light ball "
                         f"(less than {CHAMPRO_MIN_KG_EACH:.2f} kg for each piece). If an Indiana row equals this line, read it by hand." if per >= CTN_LIGHT[0] else ""))
        elif not KEY_BALL_KG[0] <= each <= KEY_BALL_KG[1]:
            ev.append(f"Norfolk ball line, not a key: the weight for each piece ({kg_text(each)} kg) is not a ball weight ({KEY_BALL_KG[0]:.2f} to {KEY_BALL_KG[1]} kg): " + line_text(r) + "."
                      + (f" The line has the weight of the lot. A light ball with a net weight declaration can have {KEY_BALL_KG[0] - 0.01:.2f} to {KEY_BALL_KG[0]:.2f} kg for each piece: "
                         "read this line by hand." if KEY_BALL_KG[0] - 0.01 <= each < KEY_BALL_KG[0] and inside(kg, WEAK_KG) else ""))
        elif light and inside(kg, WEAK_KG):   # round 48: a light ball at a low price is not the Champro type. The price cannot make it a strong key
            keys.append(make("weak single", [r]))
        elif not regular and not light and inside(kg, KEY_KG):
            keys.append(make("strong", [r]))
        elif not regular and not light and inside(kg, WEAK_KG):
            keys.append(make("weak single", [r]))
        elif r["hs"] == CHAMPRO_CODE and inside(kg, MERGED_KG) and any(merged_by(r)):   # round 49: by the price, or by the weight for each piece
            keys.append(make("weak merged", [r]))
        elif regular and inside(kg, MERGED_KG):   # not above the regular price, and 0.33 kg or more for each piece
            at = "at the regular price" if price2(r) >= CHAMPRO_USD[0] else "below the regular price"
            lots = "with 2 or 3 regular lots" if each >= CHAMPRO_KG_EACH[0] else "most likely with 2 or 3 regular lots"
            ev.append(f"Regular importer (Champro type) {lots} {at}. It is not a key line: " + line_text(r)
                      + ". A line that holds a lot of normal mass (approximately 5.5 USD for each piece, GUESS) and a regular lot has approximately 4.0 to 4.7 USD for each piece. "
                      + (f"This line has the regular price ({usd}): " if price2(r) >= CHAMPRO_USD[0] else f"This line has a price below the regular price ({usd}): ")
                      + "no lot of normal mass is inside. "
                      f"A line that holds a light lot of approximately 30,000 pieces or more and a regular lot has less than {MERGED_LIGHT_KG_EACH:.2f} kg for each piece. "
                      f"This line has {kg_text(each)} kg by sea for each piece: "
                      + ("no such light lot is inside." if each >= CHAMPRO_KG_EACH[0] else
                         f"no such light lot is inside. But the weight for each piece is below the range of the regular importer ({CHAMPRO_KG_EACH[0]:.2f} to {CHAMPRO_KG_EACH[1]:.2f} kg): "
                         f"a light lot of fewer than approximately {round(MERGED_LIGHT_PIECES, -2):,.0f} pieces can be inside. Read this line by hand. An Indiana state row shows such a lot (outcome N4a). An Illinois row does not show it."))
        elif regular:
            ev.append("Regular importer (Champro type). It is not a key line: " + line_text(r) + ".")
        elif light and kg < WEAK_KG[0]:   # round 49: not the Champro type. As a line with a different code, it can be a part of a split key
            parts.append(r)
        elif light:   # not the Champro type, and above the weak window but not in the merged window
            ev.append(f"Norfolk ball line, not a key: a light ball at a low price ({light_text(r)}). Such a line is a single key only with {WEAK_KG[0]:,} to {WEAK_KG[1]:,} kg by sea, "
                      f"a merged key with {MERGED_KG[0]:,} to {MERGED_KG[1]:,} kg, and a part of a split key below {WEAK_KG[0]:,} kg. This line has {kg:,} kg by sea: " + line_text(r) + ".")
        elif regular_name(r):   # for example the small line of Net World Sports: it is not a part of the lot
            ev.append(f"Regular importer ({regular_name(r)}) at its usual price. It is not a key line and not a part of a split key: " + line_text(r) + ".")
        else:
            parts.append(r)
    used = []
    for n in (2, 3):   # one lot split over codes or entry districts
        hit = [c for c in itertools.combinations(parts, n) if inside(sum(r["ves_kg"] for r in c), KEY_KG)]
        if hit:
            keys += [make("weak split", c) for c in hit]
            used = [r for c in hit for r in c]
            break
    ev += [f"Norfolk ball line, not a key ({r['ves_kg']:,} kg by sea is not in the window of {WEAK_KG[0]:,} to {WEAK_KG[1]:,} kg): " + line_text(r) + "."
           + (f" It is a light ball at a low price ({light_text(r)}), not the regular importer. It can be a part of a split key, "
              f"but no 2 or 3 lines have {KEY_KG[0]:,} to {KEY_KG[1]:,} kg together." if light_low(r) else "")
           for r in parts if r not in used]
    return keys, ev


def key_text(k: dict) -> str:
    """One evidence line for a key: code, entry district, pieces, kg, kg and USD for each piece, balls for each carton, kind.
    For a merged key the text says how the script found it: by the price, by the weight for each piece, or by the two."""
    c = k["lines"]
    usd = f"{CHAMPRO_USD[0]:.2f} to {CHAMPRO_USD[1]:.2f} USD"
    if len(c) == 1:
        text = f"Key line ({k['kind']}): {key_line_text(c[0])}."
    else:
        text = (f"Key line ({k['kind']}): {len(c)} lines have {k['pieces']:,} pieces and {k['kg']:,} kg by sea together ({kg_text(k['kg'] / k['pieces'])} kg and "
                f"{sum(r['val'] for r in c) / k['pieces']:.2f} USD for each piece). Read them as one lot (2 or 3 codes, or 2 or 3 entry districts): "
                + "; ".join(key_line_text(r) for r in c) + ".")
    if k["kind"] == "weak merged":
        r = c[0]
        by_price, by_weight = merged_by(r)
        text += (f" The line minus a regular lot of {CHAMPRO_KG[0]:,} to {CHAMPRO_KG[1]:,} kg is in the window "
                 f"({max(k['kg'] - CHAMPRO_KG[1], KEY_KG[0]):,} to {min(k['kg'] - CHAMPRO_KG[0], KEY_KG[1]):,} kg). Only a state row can confirm this key.")
        if by_price:
            text += (f" The price ({usd_text(unit(r))} USD for each piece) is above the regular price ({usd}). "
                     "A regular lot at approximately 2.75 USD and a lot of normal mass at approximately 5.5 USD (GUESS) in one line give approximately 4.0 to 4.7 USD for each piece.")
            if unit(r) < KEY_USD:
                text += f" The price is below {KEY_USD:.2f} USD: 2 or 3 regular lots at a higher price are possible too. Read this line by hand."
        if by_weight:
            text += (f" This key is a merged line with less than {MERGED_LIGHT_KG_EACH:.2f} kg for each piece: a light lot can be inside. "
                     + ("The weight for each piece shows it too. " if by_price else "The script found this key by the weight for each piece, not by the price. ")
                     + f"The line has {kg_text(sea_each(r))} kg by sea for each piece. The regular importer has {CHAMPRO_KG_EACH[0]:.2f} to {CHAMPRO_KG_EACH[1]:.2f} kg, also with 2 or 3 lots in one line. "
                     "A light lot of approximately 30,000 to 34,000 pieces and a regular lot in one line give approximately 0.26 to 0.32 kg for each piece.")
            if not by_price:
                text += (f" The price ({unit(r):.2f} USD for each piece) is {'in the range of' if price2(r) >= CHAMPRO_USD[0] else 'below'} the regular price ({usd}): "
                         "a lot of normal mass (approximately 5.5 USD, GUESS) is not inside. A light lot at a low price can be inside. Read this line by hand.")
        text += f" Pieces / {LOT_CTN} = {k['per_ctn']:.1f} (expected {CTN_BALLS[0]} to {CTN_BALLS[1]} for the lot alone; this line has a regular lot too)."
    else:
        per = round(k["per_ctn"], 1)   # the value that the text shows
        between = lambda win: win[0] <= per <= win[1]
        text += (f" Pieces / {LOT_CTN} = {per:.1f} balls for each carton (expected {CTN_BALLS[0]} to {CTN_BALLS[1]})"
                 + (": normal ball mass (case 1 of FINDINGS.md section 0.48)." if between(CTN_NORMAL) else
                    ": a light custom ball (case 2 of FINDINGS.md section 0.48); this is a small plus for B (likelihood ratio approximately 1.3, GUESS)." if between(CTN_CASE2) else
                    f": a light custom ball. Case 2 of FINDINGS.md section 0.48 has {CTN_CASE2[0]} to {CTN_CASE2[1]}; the script takes {CTN_LIGHT[0]} to {CTN_LIGHT[1]}." if between(CTN_LIGHT) else
                    f": the value is between the 2 cases of FINDINGS.md section 0.48 ({CTN_NORMAL[0]} to {CTN_NORMAL[1]} and {CTN_CASE2[0]} to {CTN_CASE2[1]})." if between(CTN_BALLS) else
                    ": the value is not in the expected range."))
        if len(c) == 1 and light_low(c[0]):
            text += (f" This line is a light ball at a low price: weak key. The line has code {CHAMPRO_CODE} and less than {KEY_USD:.2f} USD for each piece. "
                     f"But it has {kg_text(sea_each(c[0]))} kg by sea for each piece. The limit for the regular importer is {CHAMPRO_MIN_KG_EACH:.2f} kg "
                     f"(the Champro type has {CHAMPRO_KG_EACH[0]:.2f} to {CHAMPRO_KG_EACH[1]:.2f} kg).")
        elif any(light_low(r) for r in c):
            text += (f" A line of this key is a light ball at a low price: code {CHAMPRO_CODE}, less than {KEY_USD:.2f} USD and less than {CHAMPRO_MIN_KG_EACH:.2f} kg by sea for each piece. "
                     "It is not the regular importer, thus it can be a part of a split key.")
    de = {r["de"] for r in c}
    if "41" in de:
        text += " Entry 41 points to Indiana (an Indiana India ball lot of 2025-12 had entry 41). This is information only: the state row decides."
    if "39" in de:
        text += " Entry 39 (Chicago) is neutral: the regular importer uses it too."
    return text


def key_agree(k: dict, s: dict, exact: list[dict], champ_kg: int) -> list[dict]:
    """The lines of key k that the state row s agrees with.
    exact: the lines that equal the row (match_lines). If the row equals lines, only these lines count: there is no weight test.
    champ_kg: sea kg of the Champro-type lines of the month with entry Chicago. The Illinois row of code 9506.62 normally holds them."""
    if exact:
        return [r for r in k["lines"] if r in exact]
    same = [r for r in k["lines"] if r["hs"][:6] == s["hs6"]]
    kg, row = sum(r["ves_kg"] for r in same), s["ves_kg"]
    if not same or not kg or not row:
        return []
    if k["kind"] == "weak merged":   # the part above a regular lot, and this part is in the strong window
        lo, hi = max(kg - CHAMPRO_KG[1], KEY_KG[0]), min(kg - CHAMPRO_KG[0], KEY_KG[1])
        # Illinois has the regular lot too: its row must have the weight of the full line
        ok = abs(row - kg) <= 0.2 * hi if s["state"] == "IL" else 0.8 * lo <= row <= 1.2 * hi
    else:
        ok = abs(row - (champ_kg if holds_champro(s) else 0) - kg) <= 0.2 * kg or row == kg
    return same if ok else []


def month_name(month: str) -> str:
    """"202611" -> "November 2026"."""
    return dt.date(int(month[:4]), int(month[4:]), 1).strftime("%B %Y")


def no_result(month: str, outcome: str | None, top: str) -> dict:
    """The result of classify_month() when the rule has no file to read. It has each key of a full result."""
    return dict(outcome=outcome, pattern=None, control=None, mixed=False, top=top, evidence=[], keys=[], agree=[], note="", old_pattern=None, month=month)


def classify_month(rows: list[dict], st: list[dict], months: set, all_months: set, month: str, today: dt.date | None = None) -> dict:
    """Round 47 reading rule for one month. See classify()."""
    name = month_name(month) + " file"
    india = [r for r in rows if r["cty"] == "5330" and r["ym"] == month]
    have_lines, have_state = any(r["ym"] == month for r in rows), month in months
    if not have_lines and not have_state:
        if (today or dt.date.today()) >= KICKOFF:
            return no_result(month, "N0", f"{name}: not published before kickoff. Outcome N0: no change (A {NOW_A:.2f}, B {NOW_B:.2f}).")
        return no_result(month, None, f"{name}: not published yet")
    if not (have_lines and have_state):
        return no_result(month, None, f"{name}: only the {'10-digit' if have_lines else 'state'} file is in the store. No outcome yet. "
                                      f"Run `python3 census_watch.py` and `python3 census_detail.py` again.")
    ev = []
    # Control: the Savi lot (arrival Savannah 2026-11-19, 14,510 pieces) must be in the file.
    # Only the football code counts: the earlier Savi lots have this code. Other codes at Savannah have other importers (volleyballs, February 2026).
    sav = sorted((r for r in india if r["hs"][:6] == "950662" and r["du"] == "17"), key=lambda r: -r["qty"])
    foot = [r for r in sav if r["hs"] == CONTROL_CODE]
    control = sum(r["qty"] for r in foot) >= CONTROL_PIECES
    rest = sum(r["qty"] for r in sav) - sum(r["qty"] for r in foot)
    ev.append(f"Control {'OK' if control else 'MISSING'}: India lines with the football code {CONTROL_CODE} and unlading Savannah have {sum(r['qty'] for r in foot):,} pieces "
              f"(the rule needs {CONTROL_PIECES:,} or more)." + (" Largest line: " + line_text(foot[0]) + "." if foot else "")
              + (f" The other 9506.62 codes at Savannah have {rest:,} pieces. The control does not count them: read them by hand." if rest and not control else ""))
    # The key lines: India ball lines with unlading Norfolk and the weight of the lot. Toy lines are never a key.
    norfolk = [r for r in india if r["du"] == "14"]
    keys, notes = find_keys(india)
    champ_kg = sum(r["ves_kg"] for r in india if r["de"] == "39" and champro(r))   # the regular lots that the Illinois row holds
    ball_rows = [s for s in st if s["ym"] == month and s["hs6"] in BALL6 and s["ves_kg"]]
    exact = {(s["state"], s["hs6"]): [r for c in match_lines(s, rows) for r in c] for s in ball_rows}   # the lines that equal each row
    state_name = {"IN": "Indiana", "NH": "New Hampshire", "IL": "Illinois", "WI": "Wisconsin", "OH": "Ohio"}
    names = lambda states: " and ".join(state_name.get(c) or f"state {c}" for c in sorted(states))
    row_text = lambda s: f"{state_name.get(s['state'], s['state'])} row India {s['hs6']} ({s['ves_kg']:,} kg by sea, {s['ves_val']:,} USD by sea)"
    agree_lines, hit_rows, kinds, void, unknown = [], set(), {"IN": [], "NH": [], "other": []}, [], False
    for k in keys:
        text, got = key_text(k), {}
        for s in ball_rows:
            ex = exact[(s["state"], s["hs6"])]
            lines = key_agree(k, s, ex, champ_kg)
            if lines:
                got.setdefault(s["state"], []).append((s, lines, bool(ex)))
        cover = lambda hits: sum(r["ves_kg"] for r in {id(r): r for _s, lines, _e in hits for r in lines}.values())
        # a split key: the lines that agree with the rows of one state must have 80% or more of the weight of the key
        full = {c for c, hits in got.items() if cover(hits) >= 0.8 * k["kg"]}
        equal = {c for c, hits in got.items() if any(e for _s, _l, e in hits)}   # the states with a row that equals a line of the key by value
        # A row that equals the key by value decides. A row of a different state that agrees by weight only (within 20%) does not count.
        by_weight = full - equal if full & equal else set()
        if by_weight:
            text += (f" A row of {names(full & equal)} equals a line of this key by value. A row of {names(by_weight)} agrees with this key by weight only (within 20%). "
                     "The row that equals the line decides: the agreement by weight does not count.")
            got = {c: hits for c, hits in got.items() if c not in by_weight}
        # A split key is one lot, and one lot goes to one state. If a line of the key equals a row of one state by value, and a row of a
        # different state agrees with the key or equals a different line of it, the lines are not one lot.
        # Indiana and New Hampshire together are the exception: a lot with AndyMark on the bill can be counted under New Hampshire.
        states = ((full - by_weight) | equal) - {UNKNOWN_STATE}
        if len(k["lines"]) > 1 and equal - {UNKNOWN_STATE} and len(states) >= 2 and not states <= set(HOME):
            void.append(k)
            by_value = equal - {UNKNOWN_STATE}
            ev.append(text + f" Rows of {len(states)} states agree with lines of this key ({names(states)}). "
                      + (f"The row of {names(by_value)} equals a line by value. " if len(by_value) == 1 else f"The rows of {names(by_value)} equal lines by value. ")
                      + "One lot goes to one state. Thus the lines are not one lot: this key does not count.")
            continue
        no_state = False
        for state, hits in sorted(got.items(), key=lambda kv: (kv[0] not in HOME, kv[0])):
            covered = {id(r): r for _s, lines, _e in hits for r in lines}.values()
            if state not in full:
                text += f" The row of {names([state])} agrees with a part of this key only. This does not count."
                continue
            shown = "; ".join(
                row_text(s) + (": the row equals the line, or a sum of lines with this line" if e else
                               ": the sea kg agree within 20%" + (" (the part above a regular lot)" if k["kind"] == "weak merged" and state != "IL" else "")
                               + (f" (the Illinois row minus the {champ_kg:,} kg of the Champro-type lines of the month)" if holds_champro(s) and champ_kg and k["kind"] != "weak merged" else ""))
                for s, _l, e in hits)
            if state == UNKNOWN_STATE:   # the state files have rows with no known state: this is not a row of a different state
                unknown = no_state = True
                text += f" A row with no known state agrees with this key: {shown}. The state of this row is not known: it does not count as a row of a different state."
                continue
            kinds[state if state in HOME else "other"].append(k)
            hit_rows |= {(s["state"], s["hs6"]) for s, _l, _e in hits}
            agree_lines += [r for r in covered if r not in agree_lines] if state in HOME else []
            text += " It agrees with the " + shown + "."
        if not any(k in v for v in kinds.values()):
            text += " No row of a known state agrees with this key." if no_state else " No state row agrees with this key."
        ev.append(text)
    split_lines = [r for k in keys if len(k["lines"]) > 1 for r in k["lines"]]   # with the lines of a split key that does not count
    keys = [k for k in keys if k not in void]
    ev += notes
    if not keys:
        ev.append(f"No key line: no India ball line with unlading Norfolk has the weight of the lot ({WEAK_KG[0]:,} to {WEAK_KG[1]:,} kg by sea) and a ball weight. "
                  f"A line with code {CHAMPRO_CODE} must also have {KEY_USD:.2f} USD or more, or less than {CHAMPRO_MIN_KG_EACH:.2f} kg, for each piece.")
    for r in sorted(norfolk, key=lambda r: -r["ves_kg"]):
        if r["hs"][:6] == TOY6 and WEAK_KG[0] <= r["ves_kg"] <= WEAK_KG[1]:
            ev.append("Information (toy code): a toy line has the weight of the lot. A toy line is never a key: " + line_text(r) + ".")
    # Indiana jump (N4a), and information rows
    jump = []
    for s in state_signals(st, months, month):
        text = f"{state_name[s['state']]} row India {s['hs6']}: {s['ves_kg']:,} kg by sea, {s['ves_val']:,} USD by sea"
        if not s["ball"]:
            up = s["ves_kg"] - s["base"]
            if s["state"] == "IN" and up >= STATE_TOY_STEP_N4A:
                jump.append(s)
                ev.append(f"Indiana jump (toy row): {text}. It is {up:,.0f} kg above the median of the earlier months ({s['base']:,.0f} kg). The limit is {STATE_TOY_STEP_N4A:,} kg.")
            else:
                ev.append(f"Information (toy row, below the limit of the rule or not Indiana): {text}; the median of the earlier months is {s['base']:,.0f} kg.")
            continue
        if s["state"] == "IN":
            jump.append(s)
        if (s["state"], s["hs6"]) not in hit_rows:
            ex = exact[(s["state"], s["hs6"])]
            part = any(r in split_lines for r in ex)
            ev.append(("Indiana jump (ball row of 2,000 kg or more): " if s["state"] == "IN" else "Information (a New Hampshire row alone does not give N4a): ") + text
                      + ". It agrees with no key line" + ((". It equals a line that is only a part of a split key (a part alone does not count): " if part else
                                                           ". It equals a line that is not a key: ") + "; ".join(line_text(r) for r in ex) if ex else "") + ".")
    if not jump:
        ev.append(f"No Indiana jump: no Indiana India ball row of {STATE_BALL_KG:,} kg or more by sea, and no Indiana toy row that is {STATE_TOY_STEP_N4A:,} kg or more above its median.")
    for s in ball_rows:
        if s["state"] == "OH" and (s["state"], s["hs6"]) not in hit_rows:
            ev.append(f"Ohio row India {s['hs6']}: {s['ves_kg']:,} kg by sea. It agrees with no key line. Net World Sports (Ohio) had a lot at Norfolk on 2026-11-07: a regular importer, not the lot.")
    solid = [k for k in keys if k["kind"] != "weak merged"]
    pattern = ("N1" if kinds["IN"] else "N1f" if kinds["NH"] else "N2" if kinds["other"] else "N3" if solid else "N4a" if jump else "N4b")
    mixed = pattern == "N3" and bool(jump)
    if mixed:
        ev.append("Mixed case: a key line and an Indiana jump are there, but the Indiana row does not agree with the key line. The rule gives N3. Read the evidence by hand.")
    top_notes = []   # the top line says "no key line" or "no state row agrees": these notes name what the evidence shows in addition
    if keys and not solid and pattern in ("N4a", "N4b"):
        ev.append("The merged key has no state row that confirms it. It does not give N3: it is information only.")
        top_notes.append("a merged key is there (a line of the regular importer that can have the lot inside), but no state row confirms it: it does not count")
    if void and pattern in ("N3", "N4a", "N4b"):
        top_notes.append("the lines of a possible split key agree with rows of 2 or more states: this key does not count")
    if unknown and pattern in ("N3", "N4a", "N4b"):
        top_notes.append("a row with no known state (XX) agrees with a key line: read the evidence by hand")
    note = ""
    if month not in all_months and (pattern == "N3" or (keys and pattern in ("N4a", "N4b"))):
        note = "the all-states store does not have this month: the outcome can be N2. Run `python3 census_watch.py` again"
        ev.append("Note: " + note + ".")
        top_notes.append(note)
    old = classify_old(rows, st, months, all_months, month, today)
    # agree: the lines of the keys that agree with an Indiana or New Hampshire row. For a line that is not in a key, the list is
    # as before round 47: the Norfolk lines that the rule of round 39 gives for these 2 states. flags() uses the list for section 1 of the report.
    key_lines = [r for k in keys for r in k["lines"]]
    agree_lines += [r for r in old.get("agree", []) if r not in agree_lines and r not in key_lines]
    if control:
        _p, b_new, a_new, lr = rule_now()[pattern]
        top = f"{name}: outcome {pattern} ({RULE_TEXT[pattern]}). Likelihood ratio for B: {lr:.2f}. B goes to {b_new:.2f}, A goes to {a_new:.2f}. GUESS"
    else:
        top = (f"{name}: outcome N0, because the control is missing (the Savi lot at Savannah). No change: B stays {NOW_B:.2f}, A stays {NOW_A:.2f}. "
               f"Without the control the lines show pattern {pattern}: read the evidence by hand")
    top += "".join(f". Note: {n}" for n in top_notes) + "."
    return dict(outcome=pattern if control else "N0", pattern=pattern, control=control, mixed=mixed, top=top, evidence=ev, keys=keys,
                agree=agree_lines, note=note, old_pattern=old.get("pattern"), month=month)


def classify(rows: list[dict], st: list[dict], months: set, all_months: set, month: str = RULE_MONTH, today: dt.date | None = None) -> dict:
    """Round 47 reading rule. rows: 10-digit lines. st, months, all_months: as state_rows() gives them.
    Return dict(outcome = "N1", "N1f", "N2", "N3", "N4a", "N4b", "N0" or None (no outcome yet), top = one line, evidence = lines,
    pattern (the outcome without the control), control, keys (the key lines that count: kind, lines, kg, pieces, per_ctn),
    agree (the lines of the keys that agree with an Indiana or New Hampshire row; for a line that is not in a key: the Norfolk lines
    that the rule of round 39 gives for these 2 states, as before round 47. flags() uses the list), mixed (N3 with an Indiana jump that does not agree),
    note (the all-states store does not have the month), old_pattern (the pattern of the old rule of round 39), month).
    A result with no file to read (not published, or only 1 of the 2 files) has each key too: pattern, control and old_pattern are None, the lists are empty.
    For the month of the rule (202611) the result has the key "december" (the result for the December file) when that file is in the store."""
    res = classify_month(rows, st, months, all_months, month, today)
    if month == RULE_MONTH and (LATE_MONTH in months or any(r["ym"] == LATE_MONTH for r in rows)):
        res["december"] = classify_month(rows, st, months, all_months, LATE_MONTH, today)
    return res


def rule_now(a: float = NOW_A, b: float = NOW_B) -> dict:
    """The reading rule from given start values. Return for each outcome: (chance of the outcome, new B, new A, likelihood ratio for B).
    Likelihood ratio for B = P(outcome | B) / P(outcome | not B). Not-B mixes the 2 other states by their weights."""
    states = (b, a - b, 1 - a)
    out = {}
    for k, like in RULE_N.items():
        parts = [x * y for x, y in zip(states, like)]
        tot = sum(parts)
        out[k] = (tot, parts[0] / tot, (parts[0] + parts[1]) / tot, like[0] * (1 - b) / (parts[1] + parts[2]))
    return out


def rule_lines(res: dict) -> list[str]:
    """The report section for the reading rule (the same text in CENSUS.md and CENSUS_DETAIL.md).
    res: the result of classify() for the month of the rule (202611). The heading names this month."""
    L = ["## Reading rule for the November 2026 file", "", f"**{res['top']}**", ""]
    L += ["- " + e for e in res["evidence"]] + ([""] if res["evidence"] else [])
    dec = res.get("december")
    if dec:
        L += ["The December 2026 file is in the store. The lot can be in the December file if the entry date was late. Result for the December file:", "",
              f"**{dec['top']}**", ""] + ["- " + e for e in dec["evidence"]] + ([""] if dec["evidence"] else [])
        L += ["The rule has no value for the two files together. Apply the rule one time: a person must read the two results. "
              "The control lot (Savannah, 2026-11-19) is most likely in the November file only. If it is not in the December file, "
              "the December result is N0 and the top line gives the pattern of the lines.", ""]
    L += [f"The rule is from round 47 (judge and critic). All values are GUESS. A = the piece is the rugby-shape ball of Sporting Syndicate International (present value {NOW_A:.2f}). "
          f"B = the Norfolk container of 2026-11-09 is AndyMark's (present value {NOW_B:.2f}). The present values are from FINDINGS.md, first paragraph, after round 47. "
          "Apply the rule one time. If A or B changed before, use the likelihood ratio and not the new values.", "",
          "| Outcome | What the file shows | Chance of this outcome | Likelihood ratio for B | New B | New A |", "|---|---|---|---|---|---|"]
    L += [f"| {k} | {RULE_TEXT[k]} | {p_o:.2f} | {lr:.2f} | {b_:.2f} | {a_:.2f} |" for k, (p_o, b_, a_, lr) in rule_now().items()]
    L += [f"| N0 | {RULE_TEXT['N0']} | | 1 | {NOW_B:.2f} (no change) | {NOW_A:.2f} (no change) |"]
    L += ["",
          f"- Key line: an India ball line (code 9506.62 or 9506.69) with unlading Norfolk and the weight of the lot by sea. The entry district can be any district. "
          f"The lot has {LOT_CTN} cartons and a gross weight of {LOT_KG:,} kg (container FSCU8311034). "
          f"Strong key: one line with {KEY_KG[0]:,} to {KEY_KG[1]:,} kg (the gross weight minus 12% for a broker who declares the net weight, to the gross weight plus 5%). "
          f"Weak key: one line with {WEAK_KG[0]:,} to {WEAK_KG[1]:,} kg that is not in the strong window.",
          f"- Split key (weak): 2 or 3 Norfolk ball lines that are not a key alone and have {KEY_KG[0]:,} to {KEY_KG[1]:,} kg together (one lot in 2 or 3 codes or entry districts).",
          f"- Merged key (weak): a line with code {CHAMPRO_CODE} and {MERGED_KG[0]:,} to {MERGED_KG[1]:,} kg by sea. It is a key in 2 cases: its price is above the regular price "
          f"({CHAMPRO_USD[0]:.2f} to {CHAMPRO_USD[1]:.2f} USD for each piece), or it has less than {MERGED_LIGHT_KG_EACH:.2f} kg by sea for each piece. "
          f"The lot can be inside the line of the regular importer: the line minus a regular lot of {CHAMPRO_KG[0]:,} to {CHAMPRO_KG[1]:,} kg is in the window. "
          "By the price: a line that holds a lot of normal mass (approximately 5.5 USD for each piece, GUESS) and a regular lot has approximately 4.0 to 4.7 USD for each piece. "
          f"Thus a line with a lot of normal mass inside has a price above {CHAMPRO_USD[1]:.2f} USD for each piece. "
          f"A line with a price above {CHAMPRO_USD[1]:.2f} USD and below {KEY_USD:.2f} USD can be 2 or 3 regular lots at a higher price: read such a line by hand. "
          f"By the weight for each piece: the regular importer has {CHAMPRO_KG_EACH[0]:.2f} to {CHAMPRO_KG_EACH[1]:.2f} kg for each piece, also with 2 or 3 lots in one line. "
          "A light lot of approximately 30,000 to 34,000 pieces and a regular lot in one line give approximately 0.26 to 0.32 kg for each piece. "
          "The price does not show such a line: the line can have the regular price or less. "
          f"Thus the script takes a line of this weight with less than {MERGED_LIGHT_KG_EACH:.2f} kg for each piece as a merged key at any price. Read such a line by hand. "
          f"Limit: a light lot of fewer than approximately {round(MERGED_LIGHT_PIECES, -2):,.0f} pieces has less than {MERGED_LIGHT_PIECES / LOT_CTN:.1f} balls for each carton. "
          f"With a heavy regular lot in the same line, the line can have {MERGED_LIGHT_KG_EACH:.2f} kg or more for each piece. "
          "Then the line is not a key, and only an Indiana state row shows the lot (outcome N4a). "
          f"In each other case a line of this weight is not a key. A price of {CHAMPRO_USD[1]:.2f} USD or less with {MERGED_LIGHT_KG_EACH:.2f} kg or more for each piece most likely means 2 or 3 regular lots. "
          "Only a state row can confirm a merged key. Without a state row it does not give N3.",
          f"- Ball weight: each line of a key has {KEY_BALL_KG[0]:.2f} to {KEY_BALL_KG[1]} kg for each piece (sea weight). "
          f"A light custom ball with {CTN_CASE2[0]} to {CTN_CASE2[1]} balls for each carton has approximately 0.23 to 0.26 kg gross for each piece. "
          f"With {CTN_LIGHT[0]} to {CTN_LIGHT[1]} balls for each carton it has 0.23 to 0.30 kg. "
          f"The limit of {KEY_BALL_KG[0]:.2f} kg is a tolerance. A line with the gross weight of the lot and less than 0.23 kg for each piece has more than {CTN_BALLS[1]} balls for each carton. "
          f"A light ball with a net weight declaration can have {KEY_BALL_KG[0] - 0.01:.2f} to {KEY_BALL_KG[0]:.2f} kg for each piece. Such a line is not a key: the evidence line tells a person to read it. "
          "A line with no pieces or no sea weight is not a key.",
          f"- Price filter: a line with code {CHAMPRO_CODE} is a strong key, a weak single key or a part of a split key only if it has {KEY_USD:.2f} USD or more for each piece. "
          f"Exception 1, the light line: a line with this code below {KEY_USD:.2f} USD and with less than {CHAMPRO_MIN_KG_EACH:.2f} kg by sea for each piece. It is not the regular importer. "
          f"With {WEAK_KG[0]:,} to {WEAK_KG[1]:,} kg it is a weak single key, also in the strong window (a light ball at a low price). "
          f"Below {WEAK_KG[0]:,} kg it can be a part of a split key. "
          f"Exception 2, the merged key: its price can be below {KEY_USD:.2f} USD (see the bullet for the merged key). "
          "A line with a different code is a key at any price. "
          "Why: a regular importer (Champro type) uses the same path (unlading Norfolk, entry Chicago). "
          f"It has code {CHAMPRO_CODE}, {CHAMPRO_USD[0]:.2f} to {CHAMPRO_USD[1]:.2f} USD and {CHAMPRO_KG_EACH[0]:.2f} to {CHAMPRO_KG_EACH[1]:.2f} kg for each piece. Its state row is Illinois. "
          f"Its lines have {CHAMPRO_KG[0]:,} to {CHAMPRO_KG[1]:,} kg. It had full containers of 7,797 kg, 8,071 kg and 8,404 kg before (entry Chicago, unlading New York). "
          "A ball of normal mass of the lot has approximately 5.5 USD for each piece (GUESS): the price separates the two. "
          f"A light custom ball can have a low price: then the weight for each piece separates the two. The limit of the script is {CHAMPRO_MIN_KG_EACH:.2f} kg for each piece. "
          "A Champro-type line with the weight of the lot is not a key (the chance of such a line in a month is approximately 0.12, GUESS).",
          f"- Pieces divided by {LOT_CTN} cartons gives the balls for each carton. Expected: {CTN_BALLS[0]} to {CTN_BALLS[1]}. "
          f"{CTN_NORMAL[0]} to {CTN_NORMAL[1]} means a ball of normal mass (approximately 16,500 balls). "
          f"{CTN_LIGHT[0]} to {CTN_LIGHT[1]} means a light custom ball (approximately 26,000 to 34,000 balls). Value divided by pieces gives the price for each ball. "
          f"FINDINGS.md section 0.48 gives {CTN_CASE2[0]} to {CTN_CASE2[1]} for the light ball (approximately 30,000 to 34,000 balls). "
          f"The script starts at {CTN_LIGHT[0]}, because {CTN_LIGHT[0]} balls for each carton give {CHAMPRO_MIN_KG_EACH:.2f} kg gross for each piece. "
          f"A value between {CTN_NORMAL[1]} and {CTN_LIGHT[0]} is between the 2 cases: read the weight for each piece. "
          f"A line of code {CHAMPRO_CODE} below {KEY_USD:.2f} USD with {CTN_LIGHT[0]} to 42 balls for each carton can have {CHAMPRO_MIN_KG_EACH:.2f} kg or more for each piece. "
          "Then the script reads it as the regular importer. Read such a line by hand if an Indiana row equals it.",
          "- The state row decides. An Indiana row gives N1, a New Hampshire row gives N1f, a row of a different state gives N2. "
          "A state row (India, code 9506.62 or 9506.69, by sea) agrees with a key if the row equals the line, or a sum of 2 to 4 lines with this line. "
          "If the row equals no line and no sum, it agrees if the sea kg are within 20% of the key (for a merged key: of the part above a regular lot). "
          "A row that equals a different line does not agree. For a split key, the lines that agree with the rows of one state must have 80% or more of the weight of the key.",
          "- A row that equals a line of the key by value decides: then a row of a different state that agrees by weight only (within 20%) does not count. "
          "One lot goes to one state. If a line of a split key equals a row of one state by value, and a row of a different state agrees with the key or equals a different line of it, "
          "the lines are not one lot and the key does not count (Indiana with New Hampshire is the exception). "
          "A regular importer at its usual price (for example the small Norfolk line of Net World Sports) is not a part of a split key. "
          "A row with no known state (XX) does not count as a row of a different state.",
          f"- Illinois: the Illinois row of code 9506.62 normally holds the regular lot. The script subtracts the Champro-type lines of the month (code {CHAMPRO_CODE}, entry Chicago) "
          "from this row before the 20% test. It does not subtract them from the Illinois row of code 9506.69.",
          "- The entry district alone does not decide. Entry 39 (Chicago) is neutral: the regular importer uses it too. "
          "Entry 41 (Cleveland, with Indianapolis) points to Indiana (an Indiana India ball lot of 2025-12 had entry 41). This is information only.",
          f"- N4a: no key line, but an Indiana India ball row of {STATE_BALL_KG:,} kg or more by sea, or an Indiana toy row (code 9503.00) by sea that is {STATE_TOY_STEP_N4A:,} kg or more above the median of the earlier months. "
          "Then the lot can have a different code, a different port of unlading in the data, or a different weight. A New Hampshire row alone does not give N4a.",
          "- If the all-states store does not have the month, the script cannot see a row of a different state. Then a key line with no Indiana and no New Hampshire row shows as N3, and the outcome can be N2.",
          "- Control: the Savi lot that arrived at Savannah on 2026-11-19 (14,510 pieces) must show as an India 9506.62 line at Savannah. If it is missing, read the file as N0. "
          f"The script counts the football code {CONTROL_CODE} only: {CONTROL_PIECES:,} pieces or more. The earlier Savi lots have this code (11,130 to 18,782 pieces in 4 stored months).",
          "- Net World Sports (Ohio) had a lot at Norfolk on 2026-11-07. A small Norfolk line or an Ohio row from it is a regular importer. It is not the lot.",
          "- Toy lines (code 9503) are never a key. They are information only.",
          "- The Census weight equals the gross weight of the bill for the FUEL lot (1 case). A broker can declare net weight: then the line is near 7,100 to 7,200 kg.",
          "- The chance that the lot is in the November file, if B is true: 0.85 (0.75 to 0.95).",
          "- The lot can be in the December file if the entry date was late. When the December file is in the store, this section shows the result for it too.", ""]
    old, name = res.get("old_pattern"), month_name(res.get("month") or RULE_MONTH)
    L += ["### Old rule (round 39, replaced in round 47)", "",
          "Information only. Do not use these values. The old rule looked for a lot line of 8,000 pieces or more. The table has the start values of round 39 (A 0.56, B 0.32). "
          + (f"The old rule gives pattern {old} for the {name} file." if old else f"The old rule gives no pattern: there is no result for the {name} file.")
          + (f" For the December 2026 file it gives pattern {dec['old_pattern']}." if dec and dec.get("old_pattern") else ""), "",
          "| Outcome | What the file shows | Likelihood ratio for B | New B | New A |", "|---|---|---|---|---|"]
    L += [f"| {k} | {v[0]} | {v[1]} | {v[2]} | {v[3]} |" for k, v in OLD_RULE.items()] + [""]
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
    if res.get("december"):   # the lot can be in the December file if the entry date was late
        print(("ALERT census detail: reading rule, " if LATE_MONTH in got else "Reading rule, ") + res["december"]["top"]
              + " (the lot can be in the December file if the entry date was late)")
        for e in res["december"]["evidence"]:
            print("  " + e)
    if got:   # the reading rule in data/CENSUS.md uses the 10-digit lines too: write that report again
        subprocess.run([sys.executable, str(ROOT / "census_watch.py"), "--report"], stdout=subprocess.DEVNULL)
        # The flag for an Illinois or Wisconsin row needs the Champro-type lines of the new month. census_watch.py can run before this script
        # has the month: then its level is the median of the earlier months, and the flag can be missing. Print the flag here with the lines.
        import census_watch   # not at the top of the file: census_watch.py imports this module
        for m in got:
            for text in census_watch.chicago_flags(st, all_months, rows, m):
                print(f"ALERT census: {text}. Read data/CENSUS.md section 1d.")
    print(f"Report: {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
