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
     rule for the November 2026 file (the rule is in census_detail.py; round 47: the
     rule looks for the weight of the lot). Round 47: it gives a flag for an Illinois
     or Wisconsin India ball row that is 6,000 to 8,600 kg above the regular level.
  5. Round 42: it reads the monthly file "State Exports: HS6" (state of origin,
     product code, country of destination). It keeps the New Hampshire and Indiana
     rows of 3 codes (950662, 950669, 950300) in data/census/state_exp_nh_in.csv.gz.
     It writes the section "Export test (state export file)" in data/CENSUS.md
     (outcome E1, E2 or E3; the rule is in FINDINGS.md section 0.41).

Usage:
    python3 census_watch.py                    # get new months, write the report
    python3 census_watch.py --report           # write the report only
    python3 census_watch.py --backfill-india   # read old months again for the all-states India store
    python3 census_watch.py --backfill-exports # get the old months of the state export file (12 files of 22 MB)
    python3 census_watch.py --report --backfill-exports --export-dir DIR
                                               # read local copies STHS6M<yymm>.ZIP in DIR, no request

The data is approximately 5 weeks behind. Example: the November 2026 file
comes in the first half of January 2027.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import gzip
import os
import statistics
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

# Round 42: the state export file. FIRST (New Hampshire) sends Kickoff Kits to kickoff sites in other countries.
# AndyMark (Indiana) sends stock to AndyMark Sydney. The code of these exports shows the class of the piece.
# Layout of a row (census.gov, page sths6.html, read 2026-12-10): columns 1-6 code, 7-10 country, 11-12 state of origin,
# 13-18 year and month, then 14 numbers of 15 digits: total value, air value, air kg, vessel value, vessel kg,
# container value, container kg, and the same 7 numbers for the year to date. One file has the rows of one month.
EXPORT_URL = "https://www.census.gov/trade/downloads/20{yy}/state_exp/hs6_om_m/STHS6M{yy}{mm}.ZIP"
EXPORT_STORE = OUT_DIR / "state_exp_nh_in.csv.gz"
EXPORT_CODES = (b"950662", b"950669", b"950300")
EXPORT_ROW_LEN = 228             # characters in one row (layout page sths6.html)
EXPORT_FIELDS = ("hs6", "cty", "st", "month", "val", "air_val", "air_kg", "ves_val", "ves_kg", "cnt_val", "cnt_kg",
                 "ytd_val", "ytd_air_kg", "ytd_ves_kg")
EXPORT_BACKFILL = ["202511", "202512"] + [f"2026{m:02d}" for m in range(1, 11)]   # the months of --backfill-exports
EXPORT_RULE_MONTH = "202611"     # the file STHS6M2611.ZIP comes on 2027-01-07
EXPORT_DELAY_S = 6.0             # wait before a request for an export file
# Countries with a kickoff site of the FIRST Robotics Competition (Census country codes).
EXPORT_SITES = {"6021": "Australia", "5081": "Israel", "4890": "Turkey", "5800": "South Korea", "5830": "Taiwan",
                "5700": "China", "3510": "Brazil"}
EXPORT_COUNTRY = dict(EXPORT_SITES, **{"1220": "Canada", "2010": "Mexico"})   # other countries show as a code
E1_KG = 150                      # E1: a new row of code 950662 with this weight or more
E2_KG = 1000                     # E2: New Hampshire code 950300 to Australia with this weight or more
# Outcome: (what the file shows, likelihood ratio for A, range). All values are GUESS (FINDINGS.md section 0.41, judge).
EXPORT_RULE = {
    "E1": ("a new New Hampshire or Indiana row of code 950662 (not 950669), 150 kg or more, to a country with a kickoff site "
           "(Australia, Israel, Turkey, South Korea, Taiwan, China or Brazil)", 1.2, "1.2 (1.1 to 1.3)"),
    "E2": ("New Hampshire code 950300 (toys) to Australia with 1,000 kg or more, and no E1 row", 0.7, "0.7"),
    "E3": ("neither", 1.0, "1.0"),
}
# A = the piece is the rugby-shape ball of SSI. B = the Norfolk container is AndyMark's. All values are GUESS.
TABLE_A, TABLE_B = 0.56, 0.32    # start values of the tables of FINDINGS.md sections 0.40 and 0.41
MODEL_A, MODEL_B = 0.76, 0.64    # present estimates (first paragraph of FINDINGS.md, after round 47)
# Round 47: the container went to Chicago by rail. A buyer near Chicago that is not AndyMark declares Illinois or Wisconsin.
CHICAGO_STATES = {"IL": "Illinois", "WI": "Wisconsin"}
CHICAGO_STEP_KG = (6000, 8600)   # an India ball row that is this weight above the regular level is the main negative signal
_export_error = [""]             # the error text of the export request of this run, for the report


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
    local = detail.local_copy(url)      # a file that a person downloaded (variable CENSUS_LOCAL_DIR)
    if local is False:
        return "no local copy"
    if local is None and detail.before_release(month):
        return "not published"
    with tempfile.TemporaryDirectory() as tmp:
        z = local or Path(tmp) / "m.zip"
        if not local:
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


# --------------------------------------------------------------------------
# Round 42: state export file
# --------------------------------------------------------------------------
def export_row(raw: bytes):
    """One fixed-width row of the state export file -> list of the EXPORT_FIELDS values, or None if the row is not valid.
    The file is data only. The function reads digits at fixed columns and nothing else."""
    s = raw.rstrip(b"\r\n")
    if len(s) != EXPORT_ROW_LEN or not s[0:10].isdigit() or not s[10:12].isalpha() or not s[12:18].isdigit():
        return None
    try:
        n = [int(s[18 + 15 * i:33 + 15 * i].strip() or 0) for i in range(14)]
    except ValueError:
        return None
    return [s[0:6].decode(), s[6:10].decode(), s[10:12].decode(), s[12:18].decode()] + n[0:7] + [n[7], n[9], n[11]]


def export_rows_from_zip(z: Path, month: str) -> tuple[list[str], int]:
    """Read one export ZIP file. Return (csv lines of the New Hampshire and Indiana rows of the 3 codes, count of all rows of the month)."""
    import zipfile
    mb, out, n_all, n_bad = month.encode(), [], 0, 0
    with zipfile.ZipFile(z) as zf:
        members = [i for i in zf.infolist() if i.filename.upper().endswith(".TXT")]
        if len(members) != 1 or members[0].file_size > 2_000_000_000:
            raise ValueError("the ZIP file must have one text file")
        with zf.open(members[0]) as f:
            for raw in f:
                if raw[12:18] != mb:
                    continue
                n_all += 1
                if len(raw.rstrip(b"\r\n")) != EXPORT_ROW_LEN:
                    n_bad += 1      # the layout of the file changed. Then no number of the file is safe.
                elif raw[10:12] in (b"NH", b"IN") and raw[0:6] in EXPORT_CODES:
                    r = export_row(raw)
                    if r:
                        out.append(",".join(str(v) for v in r) + "\n")
                    else:
                        n_bad += 1
    if n_bad:
        raise ValueError(f"{n_bad:,} of {n_all:,} rows of the month do not have the known layout ({EXPORT_ROW_LEN} characters, "
                         "digits at fixed columns). The month was not stored. A person must read the layout page of census.gov")
    return out, n_all


def ingest_export(month: str, folder: Path | None = None) -> str:
    """Read one monthly state export file into the export store. Return 'ok', 'not published' or an error text.
    folder: read the local copy STHS6M<yymm>.ZIP in this folder and make no request. The function makes one request at most."""
    name = f"STHS6M{month[2:4]}{month[4:6]}.ZIP"
    if folder is None and os.environ.get("CENSUS_LOCAL_DIR"):
        folder = Path(os.environ["CENSUS_LOCAL_DIR"])       # a file that a person downloaded
    if folder is None and detail.before_release(month):
        return "not published"
    with tempfile.TemporaryDirectory() as tmp:
        if folder is not None:
            z = Path(folder) / name
            if not z.is_file():
                return "no local copy"
        else:
            z = Path(tmp) / "e.zip"
            url = EXPORT_URL.format(yy=month[2:4], mm=month[4:6])
            try:
                p = subprocess.run(["curl", "-sS", "-L", "-m", "900", "-A", UA, "-o", str(z), "-w", "%{http_code}", url],
                                   capture_output=True, text=True, timeout=930)
            except Exception as e:     # timeout, or curl is missing
                return f"no answer ({type(e).__name__})"
            code = p.stdout.strip()
            if code == "404":
                return "not published"
            if code != "200" or not z.exists() or z.stat().st_size < 1_000_000:
                return f"HTTP {code} {p.stderr.strip()[:100]}".strip()
        try:
            rows, n_all = export_rows_from_zip(z, month)
        except Exception as e:
            return f"the file is not readable ({type(e).__name__}: {str(e)[:260]})"
    if not n_all:
        return "no rows for this month in the file"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    marker = "hs6,cty,st," + month + ",0" * 10 + "\n"   # the marker line says: this month was read
    with gzip.open(EXPORT_STORE, "at") as f:             # a new gzip member for each month
        f.writelines([marker] + rows)
    return "ok"


def load_exports(store: Path | None = None) -> tuple[dict, set]:
    """The export store: {(state, country, hs6, yyyymm): {val, air_val, air_kg, ...}}, and the set of the months that were read."""
    d, months = {}, set()
    store = store or EXPORT_STORE
    if store.exists():
        with gzip.open(store, "rt") as f:
            for line in f:
                p = line.rstrip("\n").split(",")
                if len(p) != len(EXPORT_FIELDS) or not p[3].isdigit():
                    continue
                months.add(p[3])
                if p[0] == "hs6":
                    continue
                try:
                    d[(p[2], p[1], p[0], p[3])] = {k: int(v) for k, v in zip(EXPORT_FIELDS[4:], p[4:])}
                except ValueError:
                    continue
    return d, months


def posterior(lr: float, a: float = TABLE_A, b: float = TABLE_B) -> tuple[float, float]:
    """New A and new B after a likelihood ratio for A. B moves by the same factor as A (B implies A).
    The default start values are the values of the tables of FINDINGS.md."""
    odds = a / (1 - a) * lr
    a2 = odds / (1 + odds)
    return a2, round(a2, 2) * b / a     # B from A with 2 decimals, as the tables of FINDINGS.md do (E1: 0.60 x 0.32 / 0.56 = 0.34)


def export_test(x: dict, months: set, month: str = EXPORT_RULE_MONTH) -> dict:
    """The export test of FINDINGS.md section 0.41 (judge's version) for one month. All values are GUESS.
    E1: a new New Hampshire or Indiana row of code 950662 only, 150 kg or more, to a country with a kickoff site.
    E2: New Hampshire code 950300 to Australia with 1,000 kg or more, and no E1 row. E3: neither.
    Code 950669 is information only. Weight = air kg plus vessel kg. A row is new if the earlier months of the
    same year have no value and no weight in the year-to-date columns."""
    res = {"month": month, "published": month in months, "outcome": "", "e1": [], "old": [], "info": [], "rows662": [], "e2_kg": 0}
    if not res["published"]:
        return res
    for (st, cty, hs6, m), v in sorted(x.items()):
        if m != month or st not in STATES:
            continue
        kg = v["air_kg"] + v["ves_kg"]
        before_kg = v["ytd_air_kg"] + v["ytd_ves_kg"] - kg
        before_val = v["ytd_val"] - v["val"]
        row = dict(v, st=st, cty=cty, hs6=hs6, kg=kg, before_kg=before_kg, before_val=before_val)
        if not (v["val"] or kg):
            continue                    # the row has year-to-date numbers only
        if hs6 == "950662":
            res["rows662"].append(row)
            if cty in EXPORT_SITES and kg >= E1_KG:
                (res["e1"] if before_kg <= 0 and before_val <= 0 else res["old"]).append(row)
        elif hs6 == "950669" and cty in EXPORT_SITES:
            res["info"].append(row)
        elif hs6 == "950300" and st == "NH" and cty == "6021":
            res["e2_kg"] = kg
    res["outcome"] = "E1" if res["e1"] else ("E2" if res["e2_kg"] >= E2_KG else "E3")
    res["lr"] = EXPORT_RULE[res["outcome"]][1]
    res["a"], res["b"] = posterior(res["lr"])
    res["a_now"], res["b_now"] = posterior(res["lr"], MODEL_A, MODEL_B)
    return res


def export_top(res: dict) -> str:
    """One line for the top of the section and for the screen."""
    name = dt.date(int(res["month"][:4]), int(res["month"][4:]), 1).strftime("%B %Y")
    if not res["published"]:
        return f"{name} export file: not published yet"
    text = {"E1": f"{len(res['e1'])} new row(s) of code 950662 with {E1_KG} kg or more to a country with a kickoff site",
            "E2": f"New Hampshire code 950300 to Australia has {res['e2_kg']:,} kg ({E2_KG:,} kg or more), and no E1 row",
            "E3": f"no E1 row, and New Hampshire code 950300 to Australia has {res['e2_kg']:,} kg (below {E2_KG:,} kg)"}[res["outcome"]]
    return (f"{name} export file: outcome {res['outcome']}: {text}. Likelihood ratio for A: {EXPORT_RULE[res['outcome']][2]}. "
            f"New A = {res['a_now']:.2f}, new B = {res['b_now']:.2f} from the present estimates (A {MODEL_A}, B {MODEL_B}). "
            f"New A = {res['a']:.2f}, new B = {res['b']:.2f} from the table values of FINDINGS.md section 0.41 (A {TABLE_A}, B {TABLE_B}). GUESS")


def export_lines(x: dict | None = None, months: set | None = None) -> list[str]:
    """The section "Export test (state export file)" of data/CENSUS.md."""
    if x is None or months is None:
        x, months = load_exports()
    res = export_test(x, months)
    cname = lambda c: EXPORT_COUNTRY.get(c, f"country code {c}")
    sname = lambda s: "New Hampshire" if s == "NH" else "Indiana"
    L = ["## Export test (state export file)", "", f"**{export_top(res)}**", ""]
    if _export_error[0]:
        L += [f"**The request for the export file gave an error in this run: {_export_error[0][:300]}. "
              "The script does not know if the file is there. The next run tries again. A person can look.**", ""]
    L += [
         "Source: US Census Bureau, State Exports by HS6 (state of origin, product code, country of destination), "
         f"file `STHS6M{EXPORT_RULE_MONTH[2:]}.ZIP`. Publication: 2027-01-07. Before that date the answer HTTP 404 is the normal state.", "",
         "The rule is from round 40 (judge), FINDINGS.md section 0.41. All values are GUESS. "
         "A = the piece is the rugby-shape ball of Sporting Syndicate International. "
         "B = the Norfolk container of 2026-11-09 is AndyMark's. "
         f"The table of section 0.41 starts from A = {TABLE_A} and B = {TABLE_B}. "
         f"The present estimates are A = {MODEL_A} and B = {MODEL_B} (first paragraph of FINDINGS.md, after round 47).", "",
         f"| Outcome | What the file shows | Likelihood ratio for A | New A, new B from the present estimates ({MODEL_A}, {MODEL_B}) | "
         f"New A, new B from the table values ({TABLE_A}, {TABLE_B}) |", "|---|---|---|---|---|"]
    for o, (what, lr, lr_text) in EXPORT_RULE.items():
        a, b = posterior(lr)
        a_now, b_now = posterior(lr, MODEL_A, MODEL_B)
        L.append(f"| {o} | {what} | {lr_text} | {a_now:.2f}, {b_now:.2f} | {a:.2f}, {b:.2f} |")
    L += ["",
          "- Apply this test after the box rule and the import rule. Do not multiply it with the import rule if the two show the same lot.",
          "- If A or B changed before (for example by the box rule), use the likelihood ratio and not the new values of the table.",
          "- The export evidence is about the type of the piece. Thus B moves by the same factor as A.",
          "- Code 950669 is information only. It gives no alert. Indiana has 950669 rows to 5 of the 7 countries in 2026.",
          "- A row is new if the earlier months of the same year have no value and no weight (year-to-date columns of the file).",
          "- Weight = air kg plus vessel kg. Canada and Mexico are not in the rule: most of their rows go by land and have no weight.",
          "- The test can miss. In the 2024 season (an inflatable ball) no such New Hampshire row came.", ""]
    row_line = lambda r, note="": (f"| {sname(r['st'])} | {r['hs6']} | {cname(r['cty'])} | {r['air_kg']:,} | {r['ves_kg']:,} | {r['val']:,} | "
                                  f"{r['before_kg']:,} | {note} |")
    head = ["| State | Code | Country | kg by air | kg by vessel | USD | kg in the earlier months of the year | Note |", "|---|---|---|---|---|---|---|---|"]
    if res["published"]:
        L += [f"Rows of month {res['month']} (New Hampshire and Indiana):", ""] + head
        L += [row_line(r, "E1 row") for r in res["e1"]]
        L += [row_line(r, "not new: the line has numbers in earlier months. Not an E1 row. A person must read it") for r in res["old"]]
        seen = {(r["st"], r["cty"]) for r in res["e1"] + res["old"]}
        L += [row_line(r, "code 950662, not an E1 row (a different country, or below 150 kg)") for r in res["rows662"] if (r["st"], r["cty"]) not in seen]
        L += [row_line(r, "information only (code 950669). No alert") for r in res["info"]]
        if not (res["e1"] or res["old"] or res["rows662"] or res["info"]):
            L.append("| none | | | | | | | no row of code 950662, and no row of code 950669 to a country with a kickoff site |")
        L += ["", f"New Hampshire code 950300 to Australia in month {res['month']}: {res['e2_kg']:,} kg (limit for E2: {E2_KG:,} kg).", ""]
    have = sorted(months)
    missing = [m for m in EXPORT_BACKFILL if m not in months]
    L += [f"Months in the export store: {', '.join(have) or 'none'}. "
          + (f"Months that are not in the store: {', '.join(missing)}. " if missing else "")
          + "The year-to-date columns of the newest file give the sum of the months that are not in the store.", ""]
    if have:
        L += ["Baseline from the stored months (information only):", "",
              "| Month | New Hampshire 950300 to Australia, kg | The same line, kg in the year to date | Rows of code 950662 to a country with a kickoff site | Outcome if the rule is applied to this month |",
              "|---|---|---|---|---|"]
        for m in have:
            v = x.get(("NH", "6021", "950300", m), {})
            t = export_test(x, months, m)
            r662 = [f"{sname(r['st'])} to {cname(r['cty'])} {r['kg']:,} kg" for r in t["rows662"] if r["cty"] in EXPORT_SITES]
            L.append(f"| {m[:4]}-{m[4:]} | {v.get('air_kg', 0) + v.get('ves_kg', 0):,} | {v.get('ytd_air_kg', 0) + v.get('ytd_ves_kg', 0):,} | "
                     f"{'; '.join(r662) or 'none'} | {t['outcome']} |")
        L.append("")
    return L


def safe_export_lines() -> list[str]:
    """The export section. An error in it must not stop the import report."""
    try:
        return export_lines()
    except Exception as e:
        return ["## Export test (state export file)", "", f"The section was not made: {type(e).__name__}: {str(e)[:200]}", ""]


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


def chicago_flags(st: list[dict], all_months: set, lines: list[dict], month: str) -> list[str]:
    """Round 47: an Illinois or Wisconsin India ball row by sea that is 6,000 to 8,600 kg above the regular level, for the months 202611 and 202612.
    st, all_months: the state rows and the months of the all-states store (detail.state_rows()). lines: the 10-digit lines (detail.load()).
    Regular level of the Illinois row with code 950662: the sea kg of the Champro-type 10-digit lines of the month (code 9506624080,
    entry Chicago, below 4 USD and 0.30 kg or more for each piece) when the 10-digit store has the month. In each other case: the median sea kg of the
    same state and code in the earlier months of the all-states store. If the store does not have the month, the function gives nothing."""
    if month not in all_months or month not in (detail.RULE_MONTH, detail.LATE_MONTH):
        return []
    have_lines = any(r["ym"] == month for r in lines)
    champ = sum(r["ves_kg"] for r in lines if r["ym"] == month and r["cty"] == "5330" and r["de"] == "39" and detail.champro(r))
    out = []
    for s in sorted(st, key=lambda s: (s["state"], s["hs6"])):
        if s["ym"] != month or s["state"] not in CHICAGO_STATES or s["hs6"] not in detail.BALL6:
            continue
        if s["state"] == "IL" and s["hs6"] == detail.CHAMPRO_CODE[:6] and have_lines:
            level, how = champ, "the Champro-type 10-digit lines of the month"
        else:
            old = {x["ym"]: x["ves_kg"] for x in st if x["state"] == s["state"] and x["hs6"] == s["hs6"]}
            level, how = statistics.median([old.get(m, 0) for m in all_months if m < month] or [0]), "the median of the earlier stored months"
        up = s["ves_kg"] - level
        if CHICAGO_STEP_KG[0] <= up <= CHICAGO_STEP_KG[1]:
            name = CHICAGO_STATES[s["state"]]
            out.append(f"{name}, India {s['hs6']}, month {month}: {s['ves_kg']:,} kg by sea, {s['ves_val']:,} USD by sea. "
                       f"{name} row above the regular level by approximately {up:,.0f} kg (regular level: {level:,.0f} kg, from {how}): "
                       "this is the main negative signal (a buyer near Chicago that is not AndyMark). See the reading rule: it gives N2 only if a key line agrees with this row. "
                       f"If the rule shows no key line, read the India ball lines of the month by hand (for example a light line of code {detail.CHAMPRO_CODE} that is not a key)")
    return out


def write_report(d: dict, state: tuple | None = None) -> list[dict]:
    """state: what detail.state_rows() gives (India rows of the state stores, months, months of the all-states store)."""
    months = sorted({k[3] for k in d})
    if not months:
        REPORT.write_text("# Census watch\n\nNo data yet. Run `python3 census_watch.py`.\n")
        return []
    last12 = months[-14:]
    st, st_months, im = state or detail.state_rows()
    lines = detail.load()
    res = detail.classify(lines, st, st_months, im)
    L = ["# Census watch: hidden imports in US trade statistics", "",
         f"Made (UTC): {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M}", "",
         f"Data: US Census Bureau, State Imports by HS6, months {months[0]} to {months[-1]}. "
         f"The next file ({month_add(months[-1])}) comes approximately 5 weeks after the end of that month.", "",
         "Manifest confidentiality hides names on bills of lading. It does not hide these totals.", ""] + detail.rule_lines(res) + safe_export_lines() + [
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
    # Round 47: the container went to Chicago by rail. The regular importer (Champro type) declares Illinois.
    near_chicago = [a for m in (detail.RULE_MONTH, detail.LATE_MONTH) for a in chicago_flags(st, im, lines, m)]
    L += ["", f"Flag from November 2026 (round 47): an Illinois or Wisconsin India ball row by sea that is {CHICAGO_STEP_KG[0]:,} to {CHICAGO_STEP_KG[1]:,} kg above the regular level. "
          "The regular level of the Illinois row of code 950662 is the weight of the Champro-type 10-digit lines of the month (code 9506624080, entry Chicago). "
          "If the 10-digit file is not in the store, and for the Illinois row of code 950669 and for Wisconsin, it is the median of the same state and code in the earlier stored months.", ""]
    L += ["- FLAG: " + a for a in near_chicago] or ["No flag (the all-states store does not have a month from November 2026, or no row is in this range)."]
    # The median is an estimate: with few stored months it can hide the flag. census_detail.py writes this report again when it has the 10-digit file.
    no_lines = [m for m in (detail.RULE_MONTH, detail.LATE_MONTH) if m in im and not any(r["ym"] == m for r in lines)]
    if no_lines:
        L += ["", f"Note: the 10-digit store does not have {' and '.join(no_lines)}. For a month that is not in the 10-digit store, the regular level of Illinois is an estimate (the median), "
              "thus a flag can be missing or false. Run `python3 census_detail.py`: it writes this report again with the weight of the Champro-type lines, and it prints the flag."]
    L += ["", f"India rows of all states with a ball code and 1,000 kg or more by sea. Months in this store: {min(im) if im else 'none'} to {max(im) if im else 'none'}. "
          "With these rows the reading rule can name the state of a lot that is not Indiana's or New Hampshire's.", "",
          "| Month | State | Code | kg by sea | USD by sea | USD all modes |", "|---|---|---|---|---|---|"]
    big = [(k, v) for k, v in d.items() if k[1] == "5330" and k[2] in detail.BALL6 and k[3] in im and v["ves_kg"] >= 1000]
    for (s, _c, h, m), v in sorted(big, key=lambda kv: (kv[0][3], -kv[1]["ves_kg"], kv[0])):
        L.append(f"| {m[:4]}-{m[4:]} | {s} | {h} | {v['ves_kg']:,} | {v['ves_val']:,} | {v['val']:,} |")
    # Round 43: the container went out of the BNSF Omaha rail yard by truck. Nebraska, Iowa and South Dakota had 0 India ball rows in 33 months.
    near = [(k, v) for k, v in d.items() if k[1] == "5330" and k[3] in im and k[3] >= detail.RULE_MONTH
            and ((k[0] in ("NE", "IA", "SD") and k[2] in detail.BALL6) or (k[0] == "NE" and k[2] == detail.TOY6))]
    L += ["", "Omaha truck area (FINDINGS.md section 0.43): India rows of Nebraska, Iowa and South Dakota with a ball code, and Nebraska rows with code 950300 (toys), "
          "for months from November 2026. These 3 states had no India ball row in 33 months. A ball row of 2,000 kg or more by sea here is evidence that the "
          "Norfolk container went to a buyer near Omaha, and not to AndyMark (B goes down). A Nebraska toy row is information only: Nebraska imports India toys in container lots. "
          "A Minnesota row is information only: one Minnesota importer brings India balls each month.", ""]
    if near:
        L += ["| Month | State | Code | kg by sea | USD by sea | USD all modes |", "|---|---|---|---|---|---|"]
        L += [f"| {m[:4]}-{m[4:]} | {s_} | {h} | {v['ves_kg']:,} | {v['ves_val']:,} | {v['val']:,} |" for (s_, _c, h, m), v in sorted(near, key=lambda kv: (kv[0][3], kv[0]))]
    else:
        L.append("No such row (no month from November 2026 is in the store, or the 3 states have no row).")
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
    ap.add_argument("--backfill-exports", action="store_true",
                    help=f"read the state export files of {EXPORT_BACKFILL[0]} to {EXPORT_BACKFILL[-1]} that are not in the export store")
    ap.add_argument("--export-dir", help="with --backfill-exports: read local copies STHS6M<yymm>.ZIP in this folder, make no request")
    a = ap.parse_args()
    d = load()
    got, got_x = [], []
    if a.backfill_exports:
        have = load_exports()[1]
        folder = Path(a.export_dir) if a.export_dir else None
        for m in [m for m in EXPORT_BACKFILL if m not in have]:
            if folder is None:
                time.sleep(EXPORT_DELAY_S)
            r = ingest_export(m, folder)
            print(f"census export {m}: {r}", flush=True)
            if folder is None and r != "ok":
                break   # stop at the first refusal
        missing = [m for m in EXPORT_BACKFILL if m not in load_exports()[1]]
        print(f"census export store: months that are not in the store: {', '.join(missing) or 'none'}", flush=True)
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
        r_imp = "ok"
        while nxt < this_month:
            r = r_imp = ingest(nxt)
            print(f"census {nxt}: {r}")
            if r != "ok":
                break
            got.append(nxt)
            nxt = month_add(nxt)
        if got:
            d = load()
        # Round 42: one try for the next state export file. HTTP 404 is the normal state before the publication day.
        try:
            xm = load_exports()[1]
            nxt_x = max(month_add(max(xm)) if xm else EXPORT_RULE_MONTH, EXPORT_RULE_MONTH)
            if nxt_x < this_month and r_imp not in ("ok", "not published"):
                # The import request got a refusal or an error (for example HTTP 429 or 403). No more requests to the host in this run.
                print(f"census export {nxt_x}: no request, because the import request failed in this run ({r_imp[:80]})", flush=True)
            elif nxt_x < this_month:
                time.sleep(EXPORT_DELAY_S)
                r = ingest_export(nxt_x)
                note = {"ok": "ok", "not published": "not published yet (this is the normal state before the publication day)"}.get(r, r + " (no retry in this run)")
                print(f"census export {nxt_x}: {note}", flush=True)
                if r == "ok":
                    got_x.append(nxt_x)
                elif r != "not published":
                    _export_error[0] = f"month {nxt_x}: {r}"
        except Exception as e:
            print(f"census export: error, the import report is made without it ({type(e).__name__}: {e})", flush=True)
    st, st_months, im = state = detail.state_rows()   # read the state stores one time, after the ingest
    new = write_report(d, state)
    res = detail.classify(detail.load(), st, st_months, im)
    for m in got:
        for text in india_alerts(st, st_months, m):
            print(f"ALERT census: {text}. Read the reading rule in data/CENSUS.md.")
        for text in chicago_flags(st, im, detail.load(), m):
            print(f"ALERT census: {text}. Read data/CENSUS.md section 1d.")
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
    if res.get("december"):   # the lot can be in the December file if the entry date was late
        print(("ALERT census: reading rule, " if detail.LATE_MONTH in got else "Reading rule, ") + res["december"]["top"]
              + " (the lot can be in the December file if the entry date was late)")
        for e in res["december"]["evidence"]:
            print("  " + e)
    try:
        xres = export_test(*load_exports())
        print(("ALERT census: export test: " if EXPORT_RULE_MONTH in got_x else "Export test: ") + export_top(xres))
        for r in xres["e1"]:
            print(f"  E1 row: {r['st']} code {r['hs6']} to {EXPORT_COUNTRY.get(r['cty'], r['cty'])}: {r['kg']:,} kg, {r['val']:,} USD")
        for r in xres["info"]:
            print(f"  information only (no alert): {r['st']} code 950669 to {EXPORT_COUNTRY.get(r['cty'], r['cty'])}: {r['kg']:,} kg, {r['val']:,} USD")
    except Exception as e:
        print(f"Export test: error ({type(e).__name__}: {e})")
    print(f"Report: {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
