#!/usr/bin/env python3
"""Read the ImportKey company page of each firm in a selection file. Each address must be in directory.jsonl
(the directory that the site map lists): no formed or guessed address. Uses the repo code for fetch, parse and score.
The access rules are in rk.py (lock, stop file, poll window, one try, gap, limits). No redirect is followed.
Start: python3 -I -B dir_scan.py <selection.json> <deadline YYYY-MM-DDTHH:MMZ> <max requests>
Output: dir_scan.jsonl (one row for each address that got a request, also for a fault).
Changed after the run of 2026-12-10 (repair of round 56): scan_suppliers.scan_one gets its page name from
scan_suppliers.page_slug, and its result can have the key "fault" for an answer that is not a page. The comments in the
code tell what changed. A request for an address that is not the address of the journal is not made (one_fetch)."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "/home/user/bwebsite/biocore-tracker"
sys.path.insert(0, HERE)
sys.path.insert(1, REPO)
import rk
import correlate, tracker, scan_suppliers

LAST = {}
WANT = {}                     # "url": the one address that the next request can have. main() sets it: the address of the journal.
_orig = tracker.fetch


def one_fetch(url, **k):
    """One try, no redirect. Keeps the status for the checks after scan_one.
    One request for one address of the journal: for each other address the function makes no request (an exception).
    main() then finds that no request was made, and it stops."""
    if url != WANT.pop("url", None):
        raise RuntimeError("no request: the address is not the address of the journal: " + str(url)[:120])
    r = _orig(url, **dict(k, tries=1, redirect=False))
    LAST.update(status=r.status, size=len(r.body), nodata=("No data found" in r.text), blocked=bool(r.blocked))
    return r


tracker.fetch = one_fetch
assert isinstance(tracker.UA, str)
tracker.UA = rk.UA            # a true text for this job (tracker._curl reads the module value at each call)
# Only the address of the directory. scan_one() gets its page name from page_slug(): the function below is in its place.
# It gives the page name of the selection row with no change and no form test (main() tests the form and the directory).
# Thus the request goes to the address that the journal has. No earlier result, no directory table, no formed name.
assert callable(scan_suppliers.page_slug)     # a repo copy with no page_slug would ask for formed names
scan_suppliers.page_slug = lambda name, given="", earlier="", directory=None: (given, "directory") if given else ("", "")
FORWARDER = re.compile(r"\b(LOGISTIC\w*|FREIGHT\w*|FORWARD\w*|SHIPPING|EXPRESS|CARGO|TRANSPORT\w*|LINES?|CONSOLIDAT\w*)\b")


def band(r):
    s = r.get("shipments", 0)
    if not isinstance(s, int) or isinstance(s, bool):
        s = 10 ** 9                 # no number: the last band
    b = 0 if s <= 300 else 1 if s <= 1000 else 2
    if FORWARDER.search(str(r.get("name") or r.get("dir_name") or "").upper()):
        b += 3                      # a forwarder page shows 5 of many rows: last
    return b


def main():
    rows = json.load(open(sys.argv[1]))
    rd = rk.Reader(sys.argv[2], sys.argv[3])
    out_path = os.path.join(rk.BASE, "dir_scan.jsonl")
    dirslugs = {json.loads(l)["slug"] for l in open(os.path.join(rk.BASE, "directory.jsonl"))}
    known = {r.get("slug") for r in json.load(open(os.path.join(REPO, "data", "supplier_scan.json"))) if r.get("found")}
    todo = []; bad = 0; seen = set()
    for r in rows:
        s = r.get("slug", "") if isinstance(r, dict) else ""
        if not isinstance(s, str) or not re.fullmatch(r"[a-z0-9-]{1,120}", s) or s not in dirslugs:
            bad += 1; continue
        url = "https://importkey.com/i/" + s
        if url in rd.tried or s in known or s in seen:
            continue
        seen.add(s); todo.append(r)
    todo.sort(key=lambda r: str(r.get("updated") or ""), reverse=True)
    todo.sort(key=band)
    prof = correlate.load_profile()
    scan_suppliers.HIDDEN = set(prof["hidden_markers"])
    print("selection", len(rows), "| not a directory address (dropped)", bad, "| to read", len(todo), "| limit", rd.max, flush=True)
    n = faults = 0; why = ""
    with open(out_path, "a") as fh:
        for r in todo:
            why = rd.why_not()
            if why:
                print("STOP:", why, flush=True); break
            name = str(r.get("name") or r.get("dir_name") or r["slug"])
            ctry = str(r.get("country") or r.get("dir_country") or "")
            url = "https://importkey.com/i/" + r["slug"]
            c = {"name": name, "importkey_slug": r["slug"], "role": "supplier", "country": ctry, "products": ""}
            LAST.clear()
            WANT["url"] = url
            rd.before(url)
            parser_fault = False
            try:
                res = scan_suppliers.scan_one(c, prof, tracker.now())
            except Exception as e:      # a page that the repo parser cannot read: keep the row, no second try
                res = {"name": name, "given_slug": r["slug"], "found": False, "fault": "%s: %s" % (type(e).__name__, str(e)[:120])}
                faults += 1
                parser_fault = True
            st = LAST.get("status")
            rd.after(url, st)
            res["http"] = st
            res["dir"] = {"shipments": r.get("shipments"), "updated": r.get("updated"), "country": ctry, "list": os.path.basename(sys.argv[1])}
            stop = ""
            if res.get("error") or LAST.get("blocked"):
                stop = res.get("error") or "refusal"
            elif st is None:
                stop = "no request was made"
            elif isinstance(st, int) and 500 <= st <= 599:
                res["note"] = "server fault"
            elif st not in (200, 404, 410):
                stop = "HTTP %s (not 200, not 404)" % st
            elif st == 200 and not res.get("found") and not parser_fault and not LAST.get("nodata"):
                # Only a parser fault is an exception from this stop. scan_one() also sets the key "fault" for an
                # HTTP 200 answer with no content. That answer can be a soft block: it stops the host.
                stop = "HTTP 200 with no records and no 'No data found' text (possible wall)"
            if stop:
                res["error"] = stop
            fh.write(json.dumps(res, ensure_ascii=False) + "\n"); fh.flush(); n += 1
            if stop:
                rd.stop_host(url, stop)
            if res.get("note") == "server fault":
                rd.server_fault(url, st)
            if faults >= 3:
                rd.stop_host(url, "3 pages that the parser cannot read")
            rd.many_missing(url)
            if n % 100 == 0:
                print("read", n, "of", len(todo), flush=True)
    print("END read", n, "of", len(todo), flush=True)
    rd.end(why)


main()
