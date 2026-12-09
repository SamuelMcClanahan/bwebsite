#!/usr/bin/env python3
"""India government export statistics (DGCI&S) for ball codes, exports to the USA.

Source: https://tradestat.commerce.gov.in/meidb/commodity_wise_all_countries_export
Public page. No login, no captcha. robots.txt permits all paths.

Why: India does not publish exporter names here, but it publishes the count and the
value of each 8-digit code for each month and country. A large custom lot of rugby
balls to the USA shows as a jump of the count and of the value for each ball.

Usage:  python3 india_stats.py            (reads new months, writes data/INDIA_STATS.md)
        python3 india_stats.py --report   (writes the report from the saved data only)

A month that is published is saved and not read again. A month that is not published
is tried again on each run. 3 seconds between requests.
"""
import html
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE / "data"
STORE = DATA / "india_stats.json"
REPORT = DATA / "INDIA_STATS.md"
URL = "https://tradestat.commerce.gov.in/meidb/commodity_wise_all_countries_export"
UA = "biocore-tracker/1.0 (automated hobby script; two polls per day)"
CODES = {
    "95066940": "rugby ball",
    "95066290": "other inflatable ball",
    "95066990": "other ball (not inflatable)",
    "95066210": "football (soccer ball)",
}
MAIN = "95066940"
FIRST_MONTH = (2025, 8)      # the report starts here
KINDS = {"2": "qty", "3": "inr_crore"}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def curl(args, jar):
    p = subprocess.run(["curl", "-sS", "-L", "-m", "90", "-A", UA, "-b", jar, "-c", jar] + args,
                       capture_output=True, text=True)
    time.sleep(3)
    return p.stdout


def query(hs, year, month, kind, jar):
    """Return (value this month, value same month of the year before) for the USA, or None."""
    page = curl([URL], jar)
    m = re.search(r'name="_token" value="([^"]+)"', page)
    if not m:
        return None
    out = curl(["-X", "POST", URL,
                "--data-urlencode", "_token=" + m.group(1),
                "--data-urlencode", "cwacexHSCODE=" + hs,
                "--data-urlencode", "cwacexMonth=%d" % month,
                "--data-urlencode", "cwacexYear=%d" % year,
                "--data-urlencode", "cwacexReportVal=" + kind,
                "--data-urlencode", "cwacexReportYear=2"], jar)
    want = "%s-%d" % (MONTHS[month - 1], year)
    if want not in out:
        return None                      # the month is not published (or the page changed)
    def num(s):
        s = s.replace(",", "")
        return float(s) if re.fullmatch(r"-?\d+(\.\d+)?", s) else 0.0
    usa, total = None, 0.0
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", out, flags=re.S):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, flags=re.S)]
        if len(cells) >= 4 and re.fullmatch(r"\d+", cells[0]):
            total += num(cells[3])
            if cells[1].replace(" ", "").upper() == "USA":
                usa = (num(cells[3]), num(cells[2]))
    if total == 0:
        return None                      # no country has a value: the month is not published
    return usa if usa else (0.0, 0.0)    # the month is published, the USA has no row


def months_to_read():
    y, m = FIRST_MONTH
    t = time.gmtime()
    out = []
    while (y, m) < (t.tm_year, t.tm_mon):
        out.append((y, m))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def poll(store):
    with tempfile.TemporaryDirectory() as d:
        jar = d + "/jar"
        for (y, m) in months_to_read():
            for hs in CODES:
                for kind, name in KINDS.items():
                    key = "%s|%d-%02d|%s" % (hs, y, m, name)
                    if key in store:
                        continue
                    r = query(hs, y, m, kind, jar)
                    if r is None:
                        if hs == MAIN and name == "qty":
                            break        # month not published: do not try the other codes
                        continue
                    store[key] = r[0]
                    prev = "%s|%d-%02d|%s" % (hs, y - 1, m, name)
                    store.setdefault(prev, r[1])
                    STORE.write_text(json.dumps(store, indent=1, sort_keys=True))
                else:
                    continue
                break
            else:
                continue
            break                        # stop at the first month that is not published
    return store


def write_report(store):
    lines = ["# India export statistics: balls to the USA", "",
             "Source: DGCI&S, tradestat.commerce.gov.in (public page). The data has no exporter names.",
             "A month shows 2 to 3 months after its end. `python3 india_stats.py` reads new months.", ""]
    months = sorted({k.split("|")[1] for k in store})
    for hs, label in CODES.items():
        rows = []
        for ym in months:
            q = store.get("%s|%s|qty" % (hs, ym))
            v = store.get("%s|%s|inr_crore" % (hs, ym))
            if q is None:
                continue
            each = "%.0f" % (v * 1e7 / q) if (v and q) else ""
            rows.append("| %s | %s | %s | %s |" % (ym, format(int(q), ","), ("%.2f" % v) if v is not None else "", each))
        if rows:
            lines += ["## %s (%s)" % (hs, label), "",
                      "| Month | Pieces | Value (Rs. crore) | Rs. for each piece |", "|---|---|---|---|"] + rows + [""]
    # alert logic for the main code
    q = {k.split("|")[1]: v for k, v in store.items() if k.startswith(MAIN + "|") and k.endswith("|qty")}
    big = [ym for ym in sorted(q) if ym >= "2026-08" and q[ym] >= 25000]
    # balance of September 2026: known lots are taken out, the rest is the part with no visible bill
    bq, bv = store.get(MAIN + "|2026-09|qty"), store.get(MAIN + "|2026-09|inr_crore")
    if bq and bv:
        base_q, base_p = 7000, 470      # a usual small month (GUESS)
        savi_q, savi_p = 14510, 326     # Savi to World Rugby Shop, shipping bill 6533227 of 2026-09-03 (count CONFIRMED, price LIKELY)
        rq = bq - base_q - savi_q
        rv = bv * 1e7 - base_q * base_p - savi_q * savi_p
        lines += ["## Balance of September 2026 (rugby balls to the USA)", "",
                  "| Part | Pieces | Rs. for each piece |", "|---|---|---|",
                  "| Month total | %s | %.0f |" % (format(int(bq), ","), bv * 1e7 / bq),
                  "| Usual small-month base (GUESS) | %s | %d |" % (format(base_q, ","), base_p),
                  "| Savi lot for World Rugby Shop | %s | %d |" % (format(savi_q, ","), savi_p),
                  "| Rest with no visible bill | %s | %.0f |" % (format(int(rq), ","), rv / rq), "",
                  "The Norfolk container (681 cartons, shipping bill of 2026-09-17) is in the rest. Its count is not known.", ""]
    flag = [ym for ym in sorted(q) if ym >= "2026-10" and q[ym] >= 10000
            and store.get(MAIN + "|" + ym + "|inr_crore", 0) * 1e7 / q[ym] > 480]
    lines += ["## How to read this", "",
              "- ALERT months (from 2026-10, 10,000 pieces or more at more than Rs. 480): %s." % (", ".join(flag) if flag else "none"),
              "- Rugby balls to the USA, August 2024 to August 2026: months with 19,000 pieces or more have Rs. 277 to 339 for each piece (large lots at a low price). Months with less than 11,000 pieces have Rs. 330 to 507.",
              "- September 2026 has 53,556 pieces at Rs. 485: the largest month, and the only large month with a high price. Rs. 485 is also the usual level of the small months of 2026 (July Rs. 479, August Rs. 467). The balance above shows the high-value part.",
              "- A month with 25,000 pieces or more and more than Rs. 400 for each piece is a sign of a second such lot.",
              "- Months from 2026-08 with 25,000 pieces or more: %s." % (", ".join(big) if big else "none"),
              "- If the BIOCORE lead is correct, more lots must leave India in October to December 2026. A second high month supports the lead.",
              ""]
    REPORT.write_text("\n".join(lines))


def main():
    store = json.loads(STORE.read_text()) if STORE.exists() else {}
    if "--report" not in sys.argv:
        store = poll(store)
    write_report(store)
    print("saved values:", len(store), "| report:", REPORT)


if __name__ == "__main__":
    main()
