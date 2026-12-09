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
        "14": "Norfolk", "16": "Charleston", "17": "Savannah", "27": "Los Angeles", "39": "Chicago",
        "41": "Cleveland (with Indianapolis)", "53": "Houston", "35": "Minneapolis (with Omaha, Des Moines)", "45": "St. Louis (with Kansas City)",
        "20": "New Orleans (with Memphis)"}
HS_NAME = {"9506624040": "footballs (CBP ruling NY G86598: a rugby ball is a football; duty free)", "9506624080": "soccer balls", "9506628020": "basketballs",
           "9506628040": "volleyballs", "9506628060": "inflatable balls, other",
           "9506696020": "balls, other (not inflatable)", "9506694000": "hollow balls, not inflatable",
           "9503000071": "toys (FUEL code 1)", "9503000090": "toys (FUEL code 2)", "9503000073": "toys"}
# AndyMark pairs (entry, unlading) and FIRST pairs
PAIRS = {("39", "27"), ("41", "27"), ("39", "14"), ("41", "14"), ("14", "14"), ("04", "04"),
         ("10", "10"), ("01", "01"), ("39", "10"), ("41", "10"), ("04", "10"),
         ("41", "41"), ("39", "39")}   # round 19: Taiwan ball line with entry and unlading Indianapolis (41/41), August 2026
FIELDS = ["hs", "cty", "de", "du", "ym", "cards", "qty", "val", "air_val", "air_kg", "ves_val", "ves_kg"]
FIRST_MONTH = "202506"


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
            num(raw[223:238]), num(raw[238:253]), num(raw[268:283]), num(raw[283:298])]


def load() -> list[dict]:
    if not STORE.exists():
        return []
    out = []
    with gzip.open(STORE, "rt") as f:
        for r in csv.reader(f):
            d = dict(zip(FIELDS, r))
            for k in FIELDS[5:]:
                d[k] = int(d[k])
            out.append(d)
    return out


def append(rows: list[list]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with gzip.open(STORE, "at", newline="") as f:
        csv.writer(f).writerows(rows)


def ingest(month: str) -> str:
    url = URL.format(yy=month[2:4], mm=month[4:6])
    with tempfile.TemporaryDirectory() as tmp:
        z = Path(tmp) / "m.zip"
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


def flags(rows: list[dict]) -> list[dict]:
    """India ball lots that can be the Norfolk rugby ball lot."""
    out = []
    # Lines (code, entry, unlading) that were in 2 or more months before the Norfolk lot: a regular importer.
    seen, base = {}, {}
    for r in rows:
        if r["cty"] == "5330" and r["ym"] < "202610":
            seen.setdefault((r["hs"], r["de"], r["du"]), set()).add(r["ym"])
            base.setdefault((r["hs"], r["de"], r["du"]), []).append((r["qty"], r["val"]))
    for r in rows:
        if r["cty"] != "5330" or r["hs"][:6] not in ("950662", "950669", "950300") or r["ym"] < "202610":
            continue
        if r["hs"][:6] == "950300" and not (r["du"] == "14" and r["cards"] <= 2 and r["qty"] >= 8000):
            continue   # toy code: only a lot-size line at Norfolk is of interest
        score, why = 0, []
        if r["hs"][:6] == "950300":
            why.append("toy code: AndyMark's broker used toy codes (9503) for the 2026 foam ball; a rugby ball has code 9506624040 in CBP ruling NY G86598, thus this code is less likely (approximately 20%, GUESS)")
        if len(seen.get((r["hs"], r["de"], r["du"]), ())) >= 2:
            score -= 30
            why.append("regular line: the same code and districts were in 2 or more earlier months")
            # Census adds all lots with the same code and districts into 1 line. A second lot shows as a jump.
            b = sorted(base[(r["hs"], r["de"], r["du"])])
            mq, mv = b[len(b) // 2]
            unit, munit = (r["val"] / r["qty"] if r["qty"] else 0), (mv / mq if mq else 0)
            if r["qty"] - mq >= 5000 or (r["qty"] >= 5000 and munit and unit >= 1.5 * munit):
                score += 45
                why.append(f"jump above the regular level (usual {mq:,} pieces at ${munit:.2f}): possibly a second lot is in this line")
        if r["du"] == "14":
            score += 40
            why.append("unlading Norfolk")
        if r["de"] in ("39", "41"):
            score += 20
            why.append("entry " + DIST.get(r["de"], r["de"]) + ": agrees with AndyMark")
        elif r["de"] in ("14", "16", "17") and r["du"] == "14":
            score += 10
            why.append("entry " + DIST.get(r["de"], r["de"]) + ": the usual entry for Norfolk goods (approximately 70% of the value); the state row decides (section 4)")
        elif r["de"] in ("35", "45") and r["du"] == "14":
            score += 10
            why.append("entry " + DIST.get(r["de"], r["de"]) + ": a buyer near Omaha or Kansas City, against AndyMark")
        if r["de"] == "04":
            score += 25
            why.append("entry Boston: a kit lot of the 2026 piece entered at Boston in November 2025 (counted under New Hampshire); pieces divided by approximately 3,700 teams gives the kit count")
        if r["cards"] <= 2 and r["qty"] >= 8000:
            score += 30
            why.append("1 or 2 entries with 8,000 pieces or more")
        if r["hs"] in ("9506628060", "9506624040"):
            score += 15
            why.append("code for rugby or football shape balls")
        if r["hs"] == "9506624040" and r["du"] == "14":
            score += 20
            why.append("football code at Norfolk: not seen from June 2025 to October 2026")
        if r["ves_kg"] >= 4000:
            score += 10
            why.append("4,000 kg or more by sea")
        if score >= 50:
            out.append(dict(r, score=score, why="; ".join(why)))
    return sorted(out, key=lambda r: -r["score"])


def write_report(rows: list[dict]) -> list[dict]:
    months = sorted({r["ym"] for r in rows})
    fl = flags(rows)
    L = ["# Census detail watch (10-digit import file)", "",
         f"Written: {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC. Months in the store: {months[0] if months else '-'} to {months[-1] if months else '-'}.",
         "", "One line is one 10-digit code, one country, one district of entry and one district of unlading. \"Entries\" is the number of customs entries in the line.",
         "", "## 1. Possible rugby ball lot (India, from October 2026)", ""]
    if fl:
        L += ["| Score | Month | Code | Entry | Unlading | Entries | Pieces | Value USD | USD for each | kg by sea | kg for each | Why |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in fl:
            L.append(f"| {r['score']} | {r['ym']} | {r['hs']} {HS_NAME.get(r['hs'], '')} | {DIST.get(r['de'], r['de'])} | {DIST.get(r['du'], r['du'])} | {r['cards']} | {r['qty']:,} | {r['val']:,} | {per(r['val'], r['qty'])} | {r['ves_kg']:,} | {per(r['ves_kg'], r['qty'], 3)} | {r['why']} |")
    else:
        L.append("No line with a score of 50 or more. The Norfolk lot arrived on 2026-11-09. It will be in the file of November or December 2026.")
    L += ["", "How to read a line here (round 6 judge, 2026-12-09):", "",
          "- Code 9506624040 (footballs), entry Chicago or Cleveland, unlading Norfolk, 1 or 2 entries, 8,000 to 47,000 pieces: the lot is most likely AndyMark's. No such line from India was at Norfolk from June 2025 to October 2026.",
          "- Corrected in round 13: the code is not safe. One importer of rugby balls (Net World Sports) most likely uses code 9506624080 (soccer balls). Read the codes 9506624080 and 9506628060 with unlading Norfolk too. A lot under 9506624080 with entry Chicago goes into the regular Champro line: look for a jump of 5,000 pieces or more, or a higher price for each ball.",
          "- In September 2026 a buyer in the Minneapolis district (with Omaha) entered 1,011 India balls of code 9506628060 through Norfolk at $15.89 each. A large line with these districts is a buyer near Omaha, not AndyMark.",
          "- The same code with entry Norfolk, Charleston or Savannah: a buyer at the east coast. Against AndyMark.",
          "- A small India ball line with entry Norfolk and unlading Norfolk (500 to 1,200 balls each month): most likely Net World Sports (maker Wintex Exports). It is not the lot.",
          "- The same code with entry Minneapolis (with Omaha) or St. Louis (with Kansas City): a buyer near Omaha. Against AndyMark.",
          "- Code 9506624080 (soccer balls), entry Chicago, unlading Norfolk, approximately 10,000 to 13,000 pieces at $2.75 for each ball: this is a regular importer (most likely Champro Sports). At the usual level it is not the lot.",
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
          "A lot-size India ball line at Norfolk that matches no row of the two states has a different buyer.", ""] + state_match(rows)
    L += ["", "Known lines that are not the piece (round 20): Taiwan 9506696020 with entry Cleveland at 14.60 USD each (July and August 2026, one Indiana importer); "
          "Taiwan 9506992800 (lacrosse sticks) with entry and unlading Cleveland, mode other."]
    L += ["", "Limits: the file has no importer name and no state. Informal and courier entries are not in the file (thus an air sample does not show). The quantity unit can be a carton or a set: divide the kg by the quantity before you read a value for each piece. A line with mode \"other\" has no weight. The month is the month of the customs entry, which can be 1 to 5 weeks after the arrival of the ship.", ""]
    REPORT.write_text("\n".join(L), encoding="utf8")
    return fl


def state_match(rows: list[dict]) -> list[str]:
    """Round 20: the state file gives the state, this file gives pieces and districts.
    Match India ball rows of Indiana and New Hampshire (from October 2026) to the 10-digit lines by exact value."""
    store = ROOT / "data" / "census" / "state_in_nh.csv.gz"
    if not store.exists():
        return ["The state file store is not there. Run `python3 census_watch.py` first."]
    st = []
    # round 24: the second store has the Ohio rows (Net World Sports in Ohio is an alternative buyer)
    for one in (store, ROOT / "data" / "census" / "state_oh.csv.gz"):
        if not one.exists():
            continue
        with gzip.open(one, "rt") as f:
            for r in csv.reader(f):
                if len(r) == 9 and r[1] == "5330" and r[0] in ("950662", "950669", "950300") and r[3] >= "202610":
                    st.append(dict(hs6=r[0], state=r[2], ym=r[3], val=int(r[4]), air_val=int(r[5]), ves_val=int(r[7]), ves_kg=int(r[8])))
    if not st:
        return ["No India ball row for Indiana, New Hampshire or Ohio from October 2026 in the state store (the November 2026 file comes approximately 2027-01-07)."]
    L = ["| Month | State | Code (6 digits) | State value USD | State kg by sea | 10-digit line with the same value | Pieces | USD for each | kg for each | Reading |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for a in sorted(st, key=lambda a: (a["ym"], a["state"], a["hs6"])):
        cand = [r for r in rows if r["cty"] == "5330" and r["ym"] == a["ym"] and r["hs"][:6] == a["hs6"]
                and (r["val"] == a["val"] or (a["ves_val"] and r["ves_val"] == a["ves_val"]))]
        if not cand:
            L.append(f"| {a['ym']} | {a['state']} | {a['hs6']} | {a['val']:,} | {a['ves_kg']:,} | no single line (the state row is a sum of lines) | - | - | - | read section 3 for the month |")
            continue
        for r in cand:
            unit = r["val"] / r["qty"] if r["qty"] else 0
            if r["qty"] >= 8000 and r["cards"] <= 2 and unit >= 3.5:
                read = {"IN": "AndyMark's lot (Indiana)", "NH": "FIRST's kit lot (New Hampshire); pieces / 3,700 teams = kit count",
                        "OH": "a buyer in Ohio (Net World Sports), NOT AndyMark"}.get(a["state"], a["state"]) + ": LIKELY"
            elif unit and unit < 3.5:
                read = "low price: a commercial lot, not the custom ball"
            else:
                read = "small lot or many entries: not a container lot"
            L.append(f"| {a['ym']} | {a['state']} | {a['hs6']} | {a['val']:,} | {a['ves_kg']:,} | {r['hs']} {HS_NAME.get(r['hs'], '')}, entry {DIST.get(r['de'], r['de'])}, unlading {DIST.get(r['du'], r['du'])}, {r['cards']} entries | "
                     f"{r['qty']:,} | {per(r['val'], r['qty'])} | {per(r['ves_kg'], r['qty'], 3)} | {read} |")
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
    fl = write_report(rows)
    for m in got:
        hits = [r for r in fl if r["ym"] == m]
        print(f"ALERT census detail: new month {m} is in. {len(hits)} possible rugby ball lots. Read data/CENSUS_DETAIL.md.")
        for r in hits[:5]:
            print(f"  {r['score']} {r['hs']} {r['qty']} pieces {r['val']} USD {r['ves_kg']} kg: {r['why']}")
    print(f"Report: {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
