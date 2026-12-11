#!/usr/bin/env python3
"""Tests of the 3 repairs of round 56 (F1, F2, F3) in tracker.py and scan_suppliers.py.
Repair round 2 (the classes R2...): the health status after a stop by redirects, one request for one address in
one run, a damaged directory file, and the tool tools/importkey_directory/dir_scan.py (it uses scan_one).
Repair round 3 (the classes R3...): the record of each redirect of the poll (output line, state file, health note),
the host delay before the window, the health file with --after-poll, and a given page name that has no page.

Run:  ROUND56_REPO=<folder of the tracker> python3 -B test_round56_fix.py
Default folder: the build copy of the repair.
The test files go to the folder "tmp" next to this file (ROUND56_TMP gives a different folder).

The tests make no network request and start no program. The guard below is installed before the
tracker module is imported. A stub is in the place of curl (tracker._curl or subprocess.run).
The clock of the scan is a test object: the tests have no real wait.
"""
import datetime as dt
import gc
import gzip
import importlib.util
import io
import json
import os
import random
import re
import runpy
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import types
import unittest
import warnings
import zlib
from contextlib import redirect_stdout
from pathlib import Path

# ---------------------------------------------------------------- guard: no network, no program
GUARD_HITS = []


def _blocked(name):
    def stop(*a, **k):
        GUARD_HITS.append(name)
        raise RuntimeError(f"guard: {name} is not permitted in this test")
    return stop


class _NoSocket(socket.socket):
    def __init__(self, *a, **k):
        GUARD_HITS.append("socket.socket")
        raise RuntimeError("guard: socket use is not permitted in this test")


socket.socket = _NoSocket
for _n in ("create_connection", "getaddrinfo", "gethostbyname", "socketpair"):
    setattr(socket, _n, _blocked("socket." + _n))
for _n in ("run", "Popen", "call", "check_call", "check_output", "getoutput", "getstatusoutput"):
    setattr(subprocess, _n, _blocked("subprocess." + _n))
for _n in ("system", "popen", "execv", "execve", "execvp", "fork", "posix_spawn", "posix_spawnp"):
    if hasattr(os, _n):
        setattr(os, _n, _blocked("os." + _n))

# ---------------------------------------------------------------- paths
HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("ROUND56_REPO") or HERE.parent / "build" / "biocore-tracker")
TMP = Path(os.environ.get("ROUND56_TMP") or HERE / "tmp")       # each test has a new folder in it, and removes that folder
sys.dont_write_bytecode = True
sys.path.insert(0, str(REPO))
import correlate  # noqa: E402
import tracker  # noqa: E402
import scan_suppliers as scan  # noqa: E402

UTC = dt.timezone.utc
HOST = "importkey.com"
PROF = json.loads((REPO / "andymark_profile.json").read_text())
TS = "2026-12-11T12:00:00Z"
REDIRECTS = (301, 302, 307, 308)
# Addresses that a redirect of the site can name: a path that robots.txt disallows, and a different host.
TARGETS = ("https://importkey.com/search/?q=x", "https://importkey.com/cdn-cgi/challenge", "https://login.example.net/in",
           "https://importkey.com/i/other-firm")


def url_of(slug: str) -> str:
    return f"https://{HOST}/i/{slug}"


def ik_page(shipper: str = "MAKER CO LTD", bol: str = "BOL0001", counts: str = "1, 2") -> bytes:
    """A small company page in the form that tracker._importkey_parse reads: 1 row and a chart."""
    cells = ("2026-11-20", shipper, "BUYER INC", "100 CTNS FOAM BALLS", "58309 Kao Hsiung", "2704 Los Angeles", "950300", bol)
    li = '<li class="dwnnor">' + "".join(f'<div class="dwncol ship dwn{i}"><p> {v} </p></div>' for i, v in enumerate(cells, 1)) + "</li>"
    return (f"<html><head><title>{shipper}</title></head><body><script>var c = {{labels: ['Oct 2026', 'Nov 2026'], "
            f"data: [{counts}]}};</script><ul>{li}</ul></body></html>").encode()


class Clock:
    """The clock and the sleep function of a test. The time moves only when a test moves it."""

    def __init__(self, hour: int, minute: int):
        self.t = dt.datetime(2026, 12, 11, hour, minute, tzinfo=UTC)
        self.sleeps = []

    def now(self):
        return self.t

    def sleep(self, seconds):
        self.sleeps.append((self.t, seconds))
        self.t += dt.timedelta(seconds=seconds)


class NetCase(unittest.TestCase):
    """The real fetch function with a stub in the place of curl. time.sleep is a stub. All files go to a new folder.
    self.site: address -> bytes (HTTP 200), an HTTP status, (status, redirect address) or (status, redirect address, body).
    An address that is not in self.site gives HTTP 404."""

    def setUp(self):
        TMP.mkdir(exist_ok=True)
        self.tmp = Path(tempfile.mkdtemp(prefix="r56fix_", dir=TMP))
        mods = ((tracker, ("DATA", "STATE_DIR", "SNAP_DIR", "EVENTS", "REPORT", "HEALTH", "_curl", "fetch", "UA", "_importkey_parse")),
                (correlate, ("DATA", "SHIPMENTS", "MANUAL", "OUT")),
                (scan, ("DATA", "LIST", "OUT_JSON", "OUT_MD", "DIRECTORY", "HIDDEN", "page_slug", "scan_one")),
                (time, ("sleep",)), (subprocess, ("run",)))
        self.keep = {(mod, n): getattr(mod, n) for mod, names in mods for n in names}
        d = self.tmp / "data"
        d.mkdir()
        self.data = d
        tracker.DATA, tracker.STATE_DIR, tracker.SNAP_DIR = d, d / "state", d / "snapshots"
        tracker.EVENTS, tracker.REPORT, tracker.HEALTH = d / "events.jsonl", d / "REPORT.md", d / "health.json"
        correlate.DATA, correlate.SHIPMENTS, correlate.MANUAL, correlate.OUT = d, d / "shipments.jsonl", d / "manual", d / "CORRELATION.md"
        scan.DATA, scan.LIST = d, self.tmp / "suppliers.json"
        scan.OUT_JSON, scan.OUT_MD, scan.DIRECTORY = d / "supplier_scan.json", d / "SUPPLIER_SCAN.md", d / "directory"
        self.reset()
        time.sleep = lambda s: None
        self.log, self.follow, self.site = [], [], {}
        self.on_request = None

        def stub(url, timeout, headers, follow):
            self.log.append(url)
            self.follow.append(follow)
            if self.on_request:
                self.on_request(url)
            a = self.site.get(url, 404)
            if isinstance(a, bytes):
                return tracker.Fetched(200, a), ""
            if isinstance(a, tuple):
                return tracker.Fetched(a[0], a[2] if len(a) > 2 else b"<html>moved</html>"), a[1]
            return tracker.Fetched(a, b"<html>answer</html>"), ""
        tracker._curl = stub

    def reset(self):
        tracker._host_stopped.clear()
        tracker._last_hit.clear()
        tracker._redirects.clear()
        scan._directories.clear()

    def tearDown(self):
        for (mod, n), v in self.keep.items():
            setattr(mod, n, v)
        self.reset()
        shutil.rmtree(self.tmp, ignore_errors=True)
        self.assertEqual(GUARD_HITS, [])            # no test tried the network or a program

    # ---- helpers for the scan
    def write_list(self, companies, old=None, directory=None):
        scan.LIST.write_text(json.dumps({"companies": companies}))
        if old is not None:
            scan.OUT_JSON.write_text(json.dumps(old))
        if directory is not None:
            self.write_directory("directory_2026-12-10.jsonl.gz", directory)

    def write_directory(self, name, rows):
        scan.DIRECTORY.mkdir(exist_ok=True)
        with gzip.open(scan.DIRECTORY / name, "wt", encoding="utf-8") as f:
            for r in rows:
                f.write((r if isinstance(r, str) else json.dumps(r)) + "\n")

    def run_scan(self, *argv, clock=None):
        clock = clock or Clock(15, 0)
        out = io.StringIO()
        with redirect_stdout(out):
            rc = scan.main(list(argv), clock=clock.now, sleep=clock.sleep)
        self.assertEqual(rc, 0)
        return out.getvalue(), {x["name"]: x for x in json.loads(scan.OUT_JSON.read_text())}

    def md_parts(self):
        """The 3 lists at the end of SUPPLIER_SCAN.md: (no public page, no page answer, wrong page name in the list)."""
        md = scan.OUT_MD.read_text()
        a = md.split("## Companies with no public import-record page", 1)[1]
        a, b = a.split("## Companies with no page answer in the last scan", 1)
        b, c = b.split("## Companies with a wrong page name in suppliers.json", 1)
        return tuple(x.strip().splitlines()[-1] for x in (a, b, c))

    # ---- helpers for the poll
    def run_handler(self, src):
        run = tracker.Run({"alert_score": 40, "keywords": {}})
        out = io.StringIO()
        with redirect_stdout(out):
            tracker.HANDLERS[src["type"]](src, run)
        return run.health[src["id"]], run


def D(slug, name, updated="2026-12-01", **k):
    return dict({"slug": slug, "name": name, "country": "taiwan", "shipments": 10, "updated": updated}, **k)


# ================================================================ F1: no redirect for importkey.com
class F1Fetch(NetCase):
    def test_host_is_in_the_rule_and_the_old_sets_did_not_change(self):
        self.assertEqual(tracker.NO_REDIRECT_HOSTS, {HOST})
        self.assertEqual(tracker.ONE_TRY_HOSTS, {HOST})
        self.assertNotIn(HOST, tracker.STRICT_HOSTS)
        self.assertEqual(tracker.REDIRECT_STOP, 3)
        self.assertEqual(tracker.HOST_DELAYS[HOST], 3.0)

    def test_curl_command_has_no_follow_switch(self):
        """The real _curl function with a stub in the place of subprocess.run: curl gets no -L for this host."""
        tracker._curl = self.keep[(tracker, "_curl")]
        cmds = []

        def fake_run(cmd, capture_output=False, timeout=None):
            cmds.append(list(cmd))
            tail = b"\nhttps://importkey.com/search/\n301" if "redirect_url" in cmd[cmd.index("-w") + 1] else b"\n200"
            return types.SimpleNamespace(returncode=0, stdout=b"<html>moved</html>" + tail, stderr=b"")
        subprocess.run = fake_run
        for url, kw in ((url_of("asf-global-llc"), {}), (url_of("asf-global-llc"), {"redirect": True}),
                        ("https://importkey.com/countries/india/andymark-inc", {})):
            self.reset()
            cmds.clear()
            r = tracker.fetch(url, **kw)
            self.assertEqual(cmds, [["curl", "-sS", "--compressed", "-m", "40", "-A", tracker.UA, "-H", "Accept-Language: en-US,en;q=0.9",
                                     "-w", "\n%{redirect_url}\n%{http_code}", url]])
            self.assertFalse({"-L", "--location", "--max-redirs"} & set(cmds[0]))
            self.assertEqual((r.status, r.body, r.ok, r.blocked), (301, b"", False, False))
            self.assertEqual(r.err, "redirect not followed (rule: no redirect for this host): https://importkey.com/search/")

    def test_each_3xx_answer_is_a_fault_with_one_request(self):
        for status in (300, 301, 302, 303, 304, 305, 307, 308):
            for target in TARGETS + ("",):
                self.reset()
                self.log.clear()
                self.follow.clear()
                self.site = {url_of("a"): (status, target, ik_page()), url_of("b"): ik_page()}
                r = tracker.fetch(url_of("a"))
                self.assertEqual(self.log, [url_of("a")], (status, target))             # no second try, no request for the redirect address
                self.assertEqual(self.follow, [False])
                self.assertEqual((r.status, r.body, r.ok, r.blocked, r.bot_check), (status, b"", False, False, False))
                self.assertTrue(r.err.startswith("redirect not followed (rule: no redirect for this host): "), r.err)
                self.assertTrue(r.err.endswith(target or "no address"), r.err)
                self.assertEqual(tracker._host_stopped, {})                             # a redirect is not a refusal
                self.assertTrue(tracker.fetch(url_of("b")).ok)                          # the host is open
                self.assertEqual(self.log, [url_of("a"), url_of("b")])

    def test_third_redirect_of_a_run_stops_the_host(self):
        self.site = {url_of("a"): (301, TARGETS[0]), url_of("b"): ik_page(), url_of("c"): (302, TARGETS[2]),
                     url_of("d"): (308, ""), url_of("e"): ik_page()}
        r = [tracker.fetch(url_of(x)) for x in "abcd"]
        self.assertEqual([x.status for x in r], [301, 200, 302, 308])
        self.assertEqual(tracker._host_stopped, {HOST: "3 redirects in this run (HTTP 308)"})
        self.assertTrue(r[3].err.startswith("redirect not followed"))
        last = tracker.fetch(url_of("e"))
        self.assertEqual(self.log, [url_of(x) for x in "abcd"])                         # no more request in this run
        self.assertEqual((last.status, last.err), (0, f"no request: the run stopped for {HOST} (3 redirects in this run (HTTP 308))"))

    def test_two_redirects_do_not_stop_the_host(self):
        self.site = {url_of("a"): (301, ""), url_of("b"): (307, ""), url_of("c"): ik_page(), url_of("d"): ik_page()}
        r = [tracker.fetch(url_of(x)) for x in "abcd"]
        self.assertEqual([x.status for x in r], [301, 307, 200, 200])
        self.assertEqual(tracker._host_stopped, {})
        self.assertEqual(tracker._redirects, {HOST: 2})

    def test_odd_redirect_address_gives_no_exception_and_a_clean_text(self):
        for target in ("https://[bad", "https://importkey.com/x[31m [a](http://evil.example)|<b>", "\x1b[31m", "x" * 900):
            self.reset()
            self.site = {url_of("a"): (301, target)}
            r = tracker.fetch(url_of("a"))
            text = r.err.split("): ", 1)[1]
            self.assertRegex(text, r"^[A-Za-z0-9:/?&=%._~-]{1,200}$")
            self.assertEqual(r.status, 301)

    def test_other_hosts_keep_their_logic(self):
        self.site = {"https://example.org/a": (301, "https://example.org/b"), "https://www.firstinspires.org/a": (301, "https://www.firstinspires.org/b"),
                     "https://www.firstinspires.org/b": b"<html>page</html>"}
        tracker.fetch("https://example.org/a", tries=1)
        self.assertEqual(self.follow, [True])                                           # curl follows redirects for an ordinary host
        r = tracker.fetch("https://www.firstinspires.org/a")
        self.assertTrue(r.ok)                                                           # a strict host: one redirect to the same host
        self.assertEqual(self.log[1:], ["https://www.firstinspires.org/a", "https://www.firstinspires.org/b"])
        self.assertEqual(tracker._redirects, {})
        self.assertEqual(tracker._host_stopped, {})

    def test_refusal_and_no_answer_stop_the_host_as_before(self):
        for answer, cause in ((403, "HTTP 403"), (429, "HTTP 429")):
            self.reset()
            self.site = {url_of("a"): answer}
            self.assertTrue(tracker.fetch(url_of("a")).blocked)
            self.assertEqual(tracker._host_stopped, {HOST: cause})
        for answer in (404, 500):
            self.reset()
            self.log.clear()
            self.site = {url_of("a"): answer}
            tracker.fetch(url_of("a"))
            self.assertEqual((self.log, tracker._host_stopped), ([url_of("a")], {}))    # one try, and the host stays open


class F1Poll(NetCase):
    """The poll handlers: h_importkey (the /i/ pages) and h_page (the /countries/ pages)."""
    SLUGS = ("firm-a", "firm-b", "firm-c", "firm-d", "firm-e")

    def src(self):
        return {"id": "ik_test", "type": "importkey", "name": "test", "companies": [{"slug": s, "role": "supplier"} for s in self.SLUGS]}

    def test_redirect_on_a_poll_page(self):
        for status in REDIRECTS:
            for target in TARGETS:
                self.reset()
                self.log.clear()
                shutil.rmtree(tracker.STATE_DIR, ignore_errors=True)
                self.site = {url_of(s): ik_page(s.upper(), "BOL" + s) for s in self.SLUGS}
                self.site[url_of("firm-b")] = (status, target, ik_page("FIRM-B", "BOLfirm-b"))
                h, run = self.run_handler(self.src())
                self.assertEqual(self.log, [url_of(s) for s in self.SLUGS], (status, target))   # one request for each page, no second try
                self.assertEqual(set(self.follow), {False})
                self.assertEqual(h["status"], "error")
                # repair round 3: the redirects come first in the note, in a short form
                self.assertEqual(h["note"], f"redirects not followed: firm-b {status}; 5 company pages, 4 new shipment records, "
                                            "1 page errors (1 redirects)")
                self.assertNotIn("STOPPED", h["note"])
                st = json.loads((tracker.STATE_DIR / "ik_test.json").read_text())["companies"]
                self.assertEqual(sorted(st), ["firm-a", "firm-c", "firm-d", "firm-e"])          # the answer was not parsed as a page
                self.assertEqual(len([e for e in run.events if e["kind"] == "shipment"]), 4)
                self.assertFalse(any("firm-b" in json.dumps(e) for e in run.events))
                self.assertEqual(tracker._host_stopped, {})

    def test_state_of_a_page_stays_when_the_page_redirects_in_a_later_poll(self):
        self.site = {url_of(s): ik_page(s.upper(), "BOL" + s) for s in self.SLUGS}
        self.run_handler(self.src())
        before = json.loads((tracker.STATE_DIR / "ik_test.json").read_text())["companies"]["firm-b"]
        self.site[url_of("firm-b")] = (302, TARGETS[2])
        h, run = self.run_handler(self.src())
        self.assertEqual(json.loads((tracker.STATE_DIR / "ik_test.json").read_text())["companies"]["firm-b"], before)
        self.assertEqual((h["status"], run.events), ("error", []))                              # no event "count changed to 0"

    def test_third_redirect_stops_the_poll_for_the_host(self):
        self.site = {url_of(s): (301, TARGETS[3]) for s in self.SLUGS[1:4]}
        self.site[url_of("firm-a")] = ik_page()
        self.site[url_of("firm-e")] = ik_page()
        h, run = self.run_handler(self.src())
        self.assertEqual(self.log, [url_of(s) for s in self.SLUGS[:4]])                         # no request for firm-e
        self.assertEqual(h["status"], "error")                                                  # repair round 2: a redirect is not a refusal
        self.assertTrue(h["note"].startswith("STOPPED at firm-d: HTTP 301 redirect not followed; 1 of 5 pages read, "
                                             "no more request to importkey.com in this run"), h["note"])
        self.assertIn("; redirects not followed: firm-b 301, firm-c 301; 5 company pages, 1 new shipment records, "
                      "2 page errors (2 redirects)", h["note"])                                 # repair round 3: the short form
        self.assertEqual(tracker._host_stopped, {HOST: "3 redirects in this run (HTTP 301)"})

    def test_redirect_on_a_countries_page(self):
        url = "https://importkey.com/countries/india/andymark-inc"
        src = {"id": "ik_india", "type": "page", "name": "India", "url": url, "include_regex": "RUGBY"}
        for status in REDIRECTS:
            self.reset()
            self.log.clear()
            self.site = {url: (status, TARGETS[0], b"<html><body><p>RUGBY BALL new line</p></body></html>")}
            h, run = self.run_handler(src)
            self.assertEqual(self.log, [url])
            self.assertEqual(self.follow[-1], False)
            self.assertEqual(h["status"], "error")
            self.assertTrue(h["note"].startswith(f"HTTP {status} redirect not followed (rule: no redirect for this host): "), h["note"])
            self.assertEqual(run.events, [])
            self.assertFalse((tracker.STATE_DIR / "ik_india.json").exists())                    # not parsed as a page

    def test_the_poll_asks_for_the_same_52_addresses_one_time_each(self):
        cfg = json.loads((REPO / "sources.json").read_text())
        want, srcs = [], []
        for s in cfg["sources"]:
            if s.get("disabled"):
                continue
            if s["type"] == "importkey":
                want += [url_of(c if isinstance(c, str) else c["slug"]) for c in s["companies"]]
                srcs.append(s)
            elif HOST in json.dumps({k: v for k, v in s.items() if k in ("url", "urls", "base")}):
                want.append(s["url"])
                srcs.append(s)
        self.assertEqual((len(want), len(set(want)), sum("/i/" in u for u in want), sum("/countries/" in u for u in want)), (52, 52, 48, 4))
        self.site = {u: ik_page(u.rsplit("/", 1)[1].upper(), u[-12:]) for u in want}
        for s in srcs:
            self.run_handler(s)
        self.assertEqual(self.log, want)                                                        # each address one time, the same sequence
        self.assertEqual(set(self.follow), {False})                                             # no request with curl -L


class F1Scan(NetCase):
    C = {"name": "Firm A Co Ltd", "role": "maker", "importkey_slug": "firm-a-co-ltd"}

    def test_redirect_in_scan_one(self):
        for status in REDIRECTS:
            for target in TARGETS:
                self.reset()
                self.log.clear()
                self.site = {url_of("firm-a-co-ltd"): (status, target, ik_page())}
                res = scan.scan_one(self.C, PROF, TS)
                self.assertEqual(self.log, [url_of("firm-a-co-ltd")], (status, target))         # one request, no second try, no variant
                self.assertEqual(self.follow[-1], False)
                self.assertEqual(res["fault"], f"redirect not followed HTTP {status}")
                self.assertEqual((res["found"], res["slug_source"], res["asked_slug"]), (False, "given", "firm-a-co-ltd"))
                self.assertNotIn("error", res)                                                  # one redirect does not stop the scan
                self.assertFalse({"records", "chart", "slug", "url"} & set(res))                # not parsed as a page

    def test_scan_one_passes_redirect_false(self):
        seen = []

        def stub(url, *a, **k):
            seen.append((url, a, k))
            return tracker.Fetched(404, b"<html>no</html>")
        tracker.fetch = stub
        scan.scan_one(self.C, PROF, TS)
        self.assertEqual(seen, [(url_of("firm-a-co-ltd"), (), {"redirect": False})])

    def test_a_redirect_is_not_not_found_in_the_report(self):
        firms = [{"name": "MOVED NEW CO", "importkey_slug": "moved-new-co"}, {"name": "MOVED OLD CO", "importkey_slug": "moved-old-co"},
                 {"name": "GONE CO", "importkey_slug": "gone-co"}, {"name": "GOOD CO", "importkey_slug": "good-co"}]
        old = [{"name": "MOVED OLD CO", "scanned": "2026-12-01T00:00:00Z", "found": True, "given_slug": "moved-old-co", "slug": "moved-old-co",
                "url": url_of("moved-old-co"), "signal": 7, "months_2026": {}, "records": []}]
        self.write_list(firms, old)
        self.site = {url_of("moved-new-co"): (301, TARGETS[3]), url_of("moved-old-co"): (308, TARGETS[0]), url_of("good-co"): ik_page()}
        out, res = self.run_scan()
        self.assertEqual(self.log, [url_of(f["importkey_slug"]) for f in firms])                # one request for each firm
        self.assertNotIn("stopped:", out)
        self.assertEqual((res["MOVED NEW CO"]["found"], res["MOVED NEW CO"]["fault"]), (False, "redirect not followed HTTP 301"))
        kept = res["MOVED OLD CO"]                                                              # the result of the earlier scan stays
        self.assertEqual((kept["found"], kept["slug"], kept["signal"], kept["scanned"]), (True, "moved-old-co", 7, "2026-12-01T00:00:00Z"))
        self.assertEqual(kept["last_try"]["fault"], "redirect not followed HTTP 308")
        self.assertEqual((res["GONE CO"]["found"], "fault" in res["GONE CO"]), (False, False))
        self.assertTrue(res["GOOD CO"]["found"])
        missing, faults, wrong = self.md_parts()
        self.assertEqual(wrong, "None.")
        self.assertEqual(missing, "GONE CO")                                                    # only the HTTP 404 page is "no page"
        self.assertEqual(faults, "MOVED NEW CO (redirect not followed HTTP 301), MOVED OLD CO (redirect not followed HTTP 308)")

    def test_third_redirect_stops_the_scan(self):
        firms = [{"name": f"FIRM {x}", "importkey_slug": f"firm-{x.lower()}"} for x in "ABCDE"]
        self.write_list(firms)
        self.site = {url_of(f["importkey_slug"]): (302, TARGETS[2]) for f in firms}
        out, res = self.run_scan()
        self.assertEqual(self.log, [url_of("firm-a"), url_of("firm-b"), url_of("firm-c")])      # 3 requests, then no more
        self.assertIn("stopped: no more request to importkey.com in this run (3 redirects in this run (HTTP 302))", out)
        self.assertEqual(sorted(res), ["FIRM A", "FIRM B", "FIRM C"])
        self.assertEqual([res[n]["fault"] for n in sorted(res)], ["redirect not followed HTTP 302"] * 3)
        self.assertIn("error", res["FIRM C"])
        self.assertEqual(self.md_parts()[0], "None.")
        self.assertEqual(self.md_parts()[2], "None.")

    def test_server_fault_is_a_fault_and_http_404_is_no_page(self):
        self.site = {url_of("firm-a-co-ltd"): 500}
        res = scan.scan_one(self.C, PROF, TS)
        self.assertEqual((res["found"], res["fault"], "error" in res), (False, "no page answer HTTP 500", False))
        self.assertEqual(self.log, [url_of("firm-a-co-ltd")])
        for answer in (404, 410, b"<html><body>No data found</body></html>"):
            self.site = {url_of("firm-a-co-ltd"): answer}
            res = scan.scan_one(self.C, PROF, TS)
            self.assertEqual((res["found"], "fault" in res, "error" in res), (False, False, False), answer)


# ================================================================ F2: one page name for each company
class F2PageName(NetCase):
    LONG = "INTERNATIONAL FREIGHT SERVICES TAIWAN LIMITED"         # 45 characters

    def test_sequence_of_the_4_sources(self):
        name = "Bright Star Toys Co., Ltd."
        table = {scan.name_key(name): "bright-star-toys-co-ltd-dir"}
        self.assertEqual(scan.page_slug(name, "given-x", "earlier-x", table), ("given-x", "given"))
        self.assertEqual(scan.page_slug(name, "", "earlier-x", table), ("earlier-x", "earlier"))
        self.assertEqual(scan.page_slug(name, "", "", table), ("bright-star-toys-co-ltd-dir", "directory"))
        self.assertEqual(scan.page_slug(name, "", "", {}), ("bright-star-toys-co-ltd", "scheme"))
        self.assertEqual(scan.page_slug("***", "", "", {}), ("", ""))

    def test_value_that_is_not_a_page_name_is_not_used(self):
        note = "countries/india/x ; US: i/y and i/z"                # a note in the place of a page name (1 entry of the real list)
        for bad in (note, "a/b", "../search", "A-B", "a--b", "-a", "a-", "a b", "a?b=1", " ", None, 5):
            self.assertEqual(scan.page_slug("Firm Co", bad, "firm-earlier", {}), ("firm-earlier", "earlier"), bad)
            self.assertEqual(scan.page_slug("Firm Co", "", bad, {}), ("firm-co", "scheme"), bad)
            self.assertEqual(scan.page_slug("Firm Co", "", "", {"FIRM CO": bad}), ("firm-co", "scheme"), bad)

    def test_slug_variants_gives_one_item_at_most(self):
        name = "Yongkang Chaoyuan Housewares Company Co Ltd"
        self.assertEqual(scan.slug_variants(name, "", "", {}), ["yongkang-chaoyuan-housewares-compan"])
        self.assertEqual(scan.slug_variants(name, "given-x", "", {}), ["given-x"])
        self.assertEqual(scan.slug_variants("***", "", "", {}), [])
        for n in (name, "A Co Ltd", "Firm Inc", "X Y Corporation", self.LONG):
            for given in ("", "the-given"):
                self.assertLessEqual(len(scan.slug_variants(n, given, "", {})), 1)

    def test_scheme_of_the_site(self):
        s = scan.scheme_slug
        self.assertEqual(s("ASF Global, LLC."), "asf-global-llc")
        self.assertEqual(s("  (Shenzhen)  A&B   Toys  "), "shenzhen-a-b-toys")
        self.assertEqual(s(self.LONG), "international-freight-services-taiw")                  # the real page name of this firm
        self.assertEqual(len(s(self.LONG)), 35)
        self.assertEqual(s("ABCDEFGHIJ KLMNOPQRST UVWXYZABCD EF GHIJ"), "abcdefghij-klmnopqrst-uvwxyzabcd-ef")   # the cut is at a "-": no "-" at the end
        self.assertEqual(s("ABCDEFGHIJ KLMNOPQRST UVWXYZABCD EFG HIJ"), "abcdefghij-klmnopqrst-uvwxyzabcd-ef")   # a cut in a word
        self.assertEqual(s("Ünïcode Bälle GmbH"), "n-code-b-lle-gmbh")
        self.assertEqual(s(""), "")
        for n in (self.LONG, "A" * 80, "a-" * 40, "Firm Co Ltd"):
            self.assertRegex(s(n), r"^[a-z0-9]+(-[a-z0-9]+)*$")
            self.assertLessEqual(len(s(n)), 35)

    def test_no_old_variant_is_formed(self):
        """The old code also asked for the name cut at 34 characters and the name with no company suffix."""
        c = {"name": "Dongguan Park Sport Products Factory Co Ltd"}
        res = scan.scan_one(c, PROF, TS, "", {})
        self.assertEqual(self.log, [url_of("dongguan-park-sport-products-factor")])            # HTTP 404, and no second address
        self.assertEqual((res["found"], res["slug_source"], res["asked_slug"]), (False, "scheme", "dongguan-park-sport-products-factor"))
        self.log.clear()
        scan.scan_one({"name": "Zhongshan Tidea Toys Co Ltd"}, PROF, TS, "", {})
        self.assertEqual(self.log, [url_of("zhongshan-tidea-toys-co-ltd")])                    # not "zhongshan-tidea-toys"

    def test_name_key_is_strict(self):
        k = scan.name_key
        self.assertEqual(k("Bright Star Toys Co., Ltd."), "BRIGHT STAR TOYS CO LTD")
        self.assertEqual(k("  bright   star-toys co.,ltd "), "BRIGHT STAR TOYS CO LTD")
        self.assertNotEqual(k("Bright Star Toys Co Ltd"), k("Bright Star Toys Company Ltd"))   # no word list, no suffix logic
        self.assertNotEqual(k("Bright Star Toys Co Ltd"), k("Bright Star Toys"))
        self.assertNotEqual(k("Bright Star Toy Co Ltd"), k("Bright Star Toys Co Ltd"))
        self.assertEqual(k(self.LONG), "INTERNATIONAL FREIGHT SERVICES TAIW")
        self.assertEqual(len(k(self.LONG)), 35)
        self.assertEqual(k("ABCDEFGHIJ KLMNOPQRST UVWXYZABCD EF GHIJ"), "ABCDEFGHIJ KLMNOPQRST UVWXYZABCD EF")     # no space at the end
        self.assertEqual(k("***"), "")

    def test_directory_match_for_a_name_longer_than_35_characters(self):
        self.write_directory("directory_2026-12-10.jsonl.gz", [D("international-freight-services-taiw", "INTERNATIONAL FREIGHT SERVICES TAIW"),
                                                               D("bright-star-toys-co-ltd", "BRIGHT STAR TOYS CO LTD")])
        table = scan.load_directory()
        self.assertEqual(scan.page_slug("International Freight Services (Taiwan) Limited", "", "", table),
                         ("international-freight-services-taiw", "directory"))
        self.assertEqual(scan.page_slug("Bright Star Toys Co., Ltd.", "", "", table), ("bright-star-toys-co-ltd", "directory"))
        self.assertEqual(scan.page_slug("Bright Star Toys", "", "", table), ("bright-star-toys", "scheme"))       # not the same name

    def test_directory_match_with_2_page_names(self):
        rows = [D("firm-x-old", "FIRM X CO LTD", "2026-03-01"), D("firm-x-new", "FIRM X CO LTD", "2026-11-30"),
                D("firm-x-mid", "FIRM X CO LTD", "2026-07-15"), D("firm-y-1", "FIRM Y", "2026-05-05"), D("firm-y-2", "FIRM Y", "2026-05-05")]
        for name, order in (("directory_2026-12-10.jsonl.gz", rows), ("directory_2026-12-11.jsonl.gz", rows[::-1])):
            self.write_directory(name, order)
            table = scan.load_directory()
            self.assertEqual(table["FIRM X CO LTD"], "firm-x-new")                             # the newest "updated" date, in each file sequence
        self.assertEqual(table["FIRM Y"], "firm-y-2")                                           # equal dates: the first row of the file
        res = scan.scan_one({"name": "Firm X Co., Ltd"}, PROF, TS)
        self.assertEqual(self.log, [url_of("firm-x-new")])                                      # one request, not one for each page name
        self.assertEqual(res["slug_source"], "directory")

    def test_newest_directory_file_and_bad_rows(self):
        self.write_directory("directory_2026-11-01.jsonl.gz", [D("old-file-name", "FIRM Z"), D("only-old", "ONLY IN THE OLD FILE")])
        self.write_directory("directory_2026-12-10.jsonl.gz", [
            D("new-file-name", "FIRM Z"), "not json", json.dumps({"slug": "no-name"}), json.dumps(["a list"]),
            D("../search", "BAD SLUG 1"), D("Bad-Slug", "BAD SLUG 2"), D("i/x", "BAD SLUG 3"), D(7, "BAD SLUG 4"), D("no-key", "***"),
            D("good-after-bad", "GOOD AFTER BAD", None)])
        (scan.DIRECTORY / "dir_scan_round56.jsonl.gz").write_bytes(b"not a directory file")
        table = scan.load_directory()
        self.assertEqual(table, {"FIRM Z": "new-file-name", "GOOD AFTER BAD": "good-after-bad"})
        self.assertEqual(self.log, [])                                                          # the directory read makes no request

    def test_no_directory_file_and_a_broken_file(self):
        self.assertEqual(scan.load_directory(), {})                                             # no folder
        scan.DIRECTORY.mkdir()
        self.assertEqual(scan.load_directory(), {})                                             # no file
        (scan.DIRECTORY / "directory_2026-12-10.jsonl.gz").write_bytes(b"this is not gzip data")
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(scan.load_directory(), {})
        self.assertIn("directory file not read", out.getvalue())
        self.assertEqual(scan.page_slug("Firm Co", "", "")[1], "scheme")

    def test_scan_one_makes_one_request_for_each_source(self):
        self.write_directory("directory_2026-12-10.jsonl.gz", [D("firm-from-directory", "FIRM CO")])
        cases = (({"name": "Firm Co", "importkey_slug": "firm-given"}, "firm-earlier", "firm-given", "given"),
                 ({"name": "Firm Co"}, "firm-earlier", "firm-earlier", "earlier"),
                 ({"name": "Firm Co"}, "", "firm-from-directory", "directory"),
                 ({"name": "Firm Company"}, "", "firm-company", "scheme"))
        for answer in (404, 200):
            for c, earlier, slug, source in cases:
                self.reset()
                self.log.clear()
                self.site = {url_of(slug): ik_page()} if answer == 200 else {}                  # 404: each other address is also 404
                res = scan.scan_one(c, PROF, TS, earlier)
                self.assertEqual(self.log, [url_of(slug)], (answer, source))                    # one request, also if the page is not there
                self.assertEqual((res["slug_source"], res["asked_slug"], res["found"]), (source, slug, answer == 200))
                if answer == 200:
                    self.assertEqual((res["slug"], res["url"], len(res["records"])), (slug, url_of(slug), 1))

    def test_company_with_no_page_name_gets_no_request(self):
        calls = []
        res = scan.scan_one({"name": "***"}, PROF, TS, "", {}, wait=lambda: calls.append("wait"))
        self.assertEqual((self.log, calls, res["found"], res["slug_source"]), ([], [], False, ""))

    def test_main_uses_the_stored_result_and_makes_one_request_for_each_company(self):
        firms = [{"name": "GIVEN CO", "importkey_slug": "given-co"}, {"name": "EARLIER CO LTD"}, {"name": "Directory Co., Ltd."},
                 {"name": "Scheme Company Limited (Shenzhen) International"}, {"name": "NOTE CO", "importkey_slug": "see i/x and i/y"}]
        old = [{"name": "EARLIER CO LTD", "scanned": "2026-12-01T00:00:00Z", "found": True, "given_slug": "", "slug": "earlier-co",
                "url": url_of("earlier-co"), "months_2026": {}, "records": []},
               {"name": "Directory Co., Ltd.", "scanned": "2026-12-01T00:00:00Z", "found": False, "given_slug": ""},
               {"name": "NOTE CO", "scanned": "2026-12-01T00:00:00Z", "found": True, "given_slug": "see i/x and i/y", "slug": "note-co-found",
                "url": url_of("note-co-found"), "months_2026": {}, "records": []}]
        self.write_list(firms, old, [D("directory-co-exact", "DIRECTORY CO LTD")])
        want = ["given-co", "earlier-co", "directory-co-exact", "scheme-company-limited-shenzhen-int", "note-co-found"]
        for answers in ({}, {url_of(s): ik_page(s.upper(), "BOL" + s) for s in want}):
            self.reset()
            self.log.clear()
            scan.OUT_JSON.write_text(json.dumps(old))
            self.site = answers
            out, res = self.run_scan("--all")
            self.assertEqual(self.log, [url_of(s) for s in want])                               # 5 companies, 5 requests, no variant
            if answers:
                self.assertEqual([res[f["name"]]["slug_source"] for f in firms], ["given", "earlier", "directory", "scheme", "earlier"])
                self.assertEqual([res[f["name"]]["slug"] for f in firms], want)
                self.assertTrue(all(res[f["name"]]["found"] for f in firms))

    def test_main_keeps_a_found_page_if_a_different_given_name_has_no_page(self):
        firms = [{"name": "FIRM G", "importkey_slug": "firm-g-given"}, {"name": "FIRM H"}]
        old = [{"name": "FIRM G", "scanned": "2026-12-01T00:00:00Z", "found": True, "given_slug": "firm-g-given", "slug": "firm-g-found",
                "url": url_of("firm-g-found"), "signal": 9, "months_2026": {}, "records": []},
               {"name": "FIRM H", "scanned": "2026-12-01T00:00:00Z", "found": True, "given_slug": "", "slug": "firm-h",
                "url": url_of("firm-h"), "months_2026": {}, "records": []}]
        self.write_list(firms, old)
        out, res = self.run_scan()
        self.assertEqual(self.log, [url_of("firm-g-given"), url_of("firm-h")])                  # the given name is first: rule (a)
        g = res["FIRM G"]
        self.assertEqual((g["found"], g["slug"], g["signal"]), (True, "firm-g-found", 9))       # the found page stays in the result
        self.assertEqual((g["last_try"]["asked_slug"], g["last_try"]["slug_source"]), ("firm-g-given", "given"))
        self.assertFalse(res["FIRM H"]["found"])                                                # the found page itself is gone: HTTP 404
        self.assertEqual(self.md_parts(), ("FIRM H", "None.", "FIRM G (asked: firm-g-given, found earlier: firm-g-found)"))
        self.log.clear()
        self.run_scan()                                                                         # a second scan in the next 20 hours
        self.assertEqual(self.log, [])


# ================================================================ F3: the window of the scheduled poll
def at(hour, minute, second=0):
    return dt.datetime(2026, 12, 11, hour, minute, second, tzinfo=UTC)


class F3Window(NetCase):
    def test_edges_of_the_window(self):
        w = scan.in_poll_window
        for h, m, want in ((10, 4, False), (10, 5, True), (11, 11, True), (11, 12, False),
                           (22, 4, False), (22, 5, True), (23, 11, True), (23, 12, False),
                           (10, 17, True), (10, 31, True), (10, 32, True), (10, 59, True), (11, 0, True), (22, 17, True), (22, 40, True), (23, 0, True),
                           (0, 0, False), (3, 30, False), (9, 59, False), (12, 0, False), (16, 30, False), (21, 59, False), (23, 59, False)):
            self.assertEqual(w(at(h, m)), want, (h, m))
        self.assertFalse(w(at(10, 4, 59)))
        self.assertTrue(w(at(11, 11, 59)))
        self.assertFalse(w(at(11, 12, 0)))

    def test_same_window_as_the_reader_kit_for_each_minute_of_the_day(self):
        path = REPO / "tools" / "importkey_directory" / "rk.py"
        if not path.exists():
            self.skipTest("no rk.py in this folder")
        spec = importlib.util.spec_from_file_location("rk_round56", path)
        rk = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(rk)
        self.assertEqual(tuple(rk.POLLS), scan.POLL_STARTS)
        minutes = [at(h, m) for h in range(24) for m in range(60)]
        self.assertEqual([scan.in_poll_window(n) for n in minutes], [rk.in_poll_window(n) for n in minutes])
        self.assertEqual(sum(scan.in_poll_window(n) for n in minutes), 2 * 67)

    def test_time_with_a_different_zone_counts_as_utc(self):
        east = dt.timezone(dt.timedelta(hours=-5))
        self.assertTrue(scan.in_poll_window(dt.datetime(2026, 12, 11, 5, 5, tzinfo=east)))      # 10:05 UTC
        self.assertFalse(scan.in_poll_window(dt.datetime(2026, 12, 11, 10, 30, tzinfo=east)))   # 15:30 UTC

    def test_wait_ends_at_the_end_of_the_window(self):
        for start, sleeps, end in (((10, 5), 67, (11, 12)), ((10, 40), 32, (11, 12)), ((11, 11), 1, (11, 12)), ((22, 5), 67, (23, 12)),
                                   ((23, 11), 1, (23, 12)), ((10, 4), 0, (10, 4)), ((11, 12), 0, (11, 12)), ((23, 12), 0, (23, 12)), ((15, 0), 0, (15, 0))):
            c = Clock(*start)
            out = io.StringIO()
            with redirect_stdout(out):
                scan.wait_for_poll(c.now, c.sleep)
            self.assertEqual(out.getvalue().count("the scan waits"), 1 if sleeps else 0)       # one line for one wait
            self.assertEqual((len(c.sleeps), (c.t.hour, c.t.minute)), (sleeps, end), start)
            self.assertEqual({s for _, s in c.sleeps} - {60}, set())

    def test_wait_is_directly_before_the_request(self):
        events = []
        self.on_request = lambda url: events.append("request")
        self.site = {url_of("firm-co"): ik_page()}
        scan.scan_one({"name": "Firm Co"}, PROF, TS, "", {}, wait=lambda: events.append("wait"))
        self.assertEqual(events, ["wait", "request"])

    def firms(self, n=5):
        fs = [{"name": f"FIRM {i}", "importkey_slug": f"firm-{i}"} for i in range(n)]
        self.write_list(fs)
        self.site = {url_of(f["importkey_slug"]): ik_page(f["name"], f"BOL{i}") for i, f in enumerate(fs)}
        return fs

    def test_scan_waits_before_each_request(self):
        """Each request takes 10 minutes of the test clock. Request 3 would start at 10:10: the scan waits to 11:12."""
        self.firms()
        clock, times = Clock(9, 50), []

        def on_request(url):
            times.append(clock.t)
            clock.t += dt.timedelta(minutes=10)
        self.on_request = on_request
        self.run_scan(clock=clock)
        self.assertEqual([(t.hour, t.minute) for t in times], [(9, 50), (10, 0), (11, 12), (11, 22), (11, 32)])
        self.assertFalse(any(scan.in_poll_window(t) for t in times))                            # no request in the window
        self.assertEqual(len(clock.sleeps), 62)                                                 # 10:10 to 11:12
        self.assertEqual((clock.sleeps[0][0], clock.sleeps[-1][0]), (at(10, 10), at(11, 11)))

    def test_scan_that_starts_in_the_window_makes_no_request_in_it(self):
        for start in ((10, 5), (10, 40), (22, 5), (23, 11)):                                    # 10:40: the old code did not wait
            self.reset()
            self.log.clear()
            self.firms(2)
            if scan.OUT_JSON.exists():
                scan.OUT_JSON.unlink()
            clock, times = Clock(*start), []
            self.on_request = lambda url: times.append(clock.t)
            self.run_scan(clock=clock)
            self.assertEqual(len(times), 2, start)
            self.assertFalse(any(scan.in_poll_window(t) for t in times), start)
            self.assertTrue(clock.sleeps)

    def test_switch_after_poll_gives_no_wait(self):
        self.firms()
        clock, times = Clock(10, 50), []

        def on_request(url):
            times.append(clock.t)
            clock.t += dt.timedelta(minutes=3)
        self.on_request = on_request
        self.run_scan("--after-poll", clock=clock)
        self.assertEqual([(t.hour, t.minute) for t in times], [(10, 50), (10, 53), (10, 56), (10, 59), (11, 2)])
        self.assertEqual(clock.sleeps, [])
        self.assertTrue(all(scan.in_poll_window(t) for t in times))                             # the switch: requests in the window

    def test_no_switch_no_request_at_the_same_clock(self):
        self.firms()
        clock, times = Clock(10, 50), []
        self.on_request = lambda url: times.append(clock.t)
        self.run_scan(clock=clock)
        self.assertEqual({(t.hour, t.minute) for t in times}, {(11, 12)})
        self.assertEqual(len(clock.sleeps), 22)

    def test_real_clock_is_the_default(self):
        """No clock from a test: the function reads the UTC time. The sleep stub ends a possible wait."""
        class Stop(Exception):
            pass

        def stop(seconds):
            self.assertEqual(seconds, 60)
            raise Stop()
        time.sleep = stop
        try:
            with redirect_stdout(io.StringIO()):
                scan.wait_for_poll()
            waited = False
        except Stop:
            waited = True
        n = dt.datetime.now(UTC)                                                                # repair round 3: 3 seconds before the window
        self.assertIn(waited, {scan.in_poll_window(n - dt.timedelta(seconds=5)), scan.in_poll_window(n),
                               scan.in_poll_window(n + dt.timedelta(seconds=5))})


# ================================================================ repair round 2 (5 defects of the verifier)
def load_kit(case, folder: Path):
    """The reader kit rk.py of the directory tools, as a module. Its folder and its health file are those of the test.
    Its clock is at 15:00 UTC (not in the window of the poll)."""
    tool = REPO / "tools" / "importkey_directory"
    if not (tool / "rk.py").exists():
        case.skipTest("no directory tools in this folder")
    warnings.filterwarnings("ignore", category=ResourceWarning)     # the tools open files with no "with" (not a subject of these tests)
    folder.mkdir(parents=True, exist_ok=True)
    text = (tool / "rk.py").read_text()
    for name, value in (("BASE", folder), ("HEALTH", tracker.HEALTH)):
        text, n = re.subn(rf'(?m)^{name} = ".*"$', f'{name} = "{value}"', text)
        case.assertEqual(n, 1, name)
    (folder / "rk.py").write_text(text)
    spec = importlib.util.spec_from_file_location("rk", folder / "rk.py")
    rk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rk)
    rk.now = lambda: dt.datetime(2026, 12, 11, 15, 0, tzinfo=UTC)
    return rk


BOT_PAGE = b"<html><head><title>Just a moment...</title></head><body>Verifying your connection</body></html>"


class R2Health(NetCase):
    """Defect 5: the health status after the stop by the count of redirects is "error". A refusal keeps "blocked"."""
    SLUGS = ("firm-a", "firm-b", "firm-c", "firm-d", "firm-e")

    def src(self):
        return {"id": "importkey_companies", "type": "importkey", "name": "test", "companies": [{"slug": s, "role": "supplier"} for s in self.SLUGS]}

    def poll_blocked(self, h):
        """The answer of rk.poll_blocked() of the directory tools for this health record."""
        tracker.HEALTH.write_text(json.dumps({"importkey_companies": h}))
        self.kits = getattr(self, "kits", 0) + 1
        return load_kit(self, self.tmp / f"kit{self.kits}").poll_blocked()

    def test_stop_by_3_redirects_gives_error_and_not_blocked(self):
        for status in REDIRECTS:
            self.reset()
            self.log.clear()
            self.site = {url_of(s): (status, TARGETS[3]) for s in self.SLUGS[:3]}
            h, run = self.run_handler(self.src())
            self.assertEqual(self.log, [url_of(s) for s in self.SLUGS[:3]])
            self.assertEqual(tracker._host_stopped, {HOST: f"3 redirects in this run (HTTP {status})"})
            self.assertEqual(h["status"], "error")
            self.assertTrue(h["note"].startswith(f"STOPPED at firm-c: HTTP {status} redirect not followed; 0 of 5 pages read, "
                                                 "no more request to importkey.com in this run"), h["note"])
            self.assertFalse(self.poll_blocked(h))                                              # the directory tools do not refuse to run

    def test_refusal_bot_check_and_no_answer_keep_blocked(self):
        for answer, text in ((403, "HTTP 403"), (429, "HTTP 429"), (BOT_PAGE, "HTTP 200 (bot check)"), (0, "not tried")):
            self.reset()
            self.log.clear()
            self.site = {url_of("firm-a"): ik_page(), url_of("firm-b"): answer}
            h, run = self.run_handler(self.src())
            self.assertEqual(self.log, [url_of("firm-a"), url_of("firm-b")], answer)
            self.assertEqual(h["status"], "blocked", answer)
            self.assertIn("STOPPED at firm-b: ", h["note"])
            self.assertTrue(self.poll_blocked(h) is True, answer)

    def test_2_redirects_and_then_a_refusal_give_blocked(self):
        self.site = {url_of("firm-a"): (301, ""), url_of("firm-b"): (302, ""), url_of("firm-c"): 403}
        h, run = self.run_handler(self.src())
        self.assertEqual(self.log, [url_of(s) for s in self.SLUGS[:3]])
        self.assertEqual((h["status"], tracker._redirects, tracker._host_stopped), ("blocked", {HOST: 2}, {HOST: "HTTP 403"}))

    def test_2_redirects_with_no_stop_give_error(self):
        self.site = {url_of(s): ik_page(s.upper(), "BOL" + s) for s in self.SLUGS}
        self.site[url_of("firm-a")] = (301, "")
        self.site[url_of("firm-e")] = (308, "")
        h, run = self.run_handler(self.src())
        self.assertEqual(len(self.log), 5)
        self.assertEqual(h["status"], "error")
        self.assertNotIn("STOPPED", h["note"])
        self.assertFalse(self.poll_blocked(h))

    def test_stop_by_redirects_on_the_country_pages_gives_error_for_the_company_pages(self):
        pages = [{"id": f"ik_country_{i}", "type": "page", "name": "country", "url": f"https://importkey.com/countries/india/firm-{i}"} for i in range(4)]
        self.site = {p["url"]: (302, TARGETS[0]) for p in pages}
        states = [self.run_handler(p)[0]["status"] for p in pages]
        self.assertEqual(states, ["error"] * 4)
        self.assertEqual(self.log, [p["url"] for p in pages[:3]])                               # the answer number 3 stops the host
        h, run = self.run_handler(self.src())
        self.assertEqual(len(self.log), 3)                                                      # no request for a company page
        self.assertEqual(h["status"], "error")
        self.assertIn("STOPPED at firm-a: no request: the run stopped for importkey.com (3 redirects in this run (HTTP 302))", h["note"])
        self.assertFalse(self.poll_blocked(h))

    def test_stop_by_a_refusal_on_a_country_page_gives_blocked_for_the_company_pages(self):
        page = {"id": "ik_country", "type": "page", "name": "country", "url": "https://importkey.com/countries/india/firm-x"}
        self.site = {page["url"]: 403}
        self.assertEqual(self.run_handler(page)[0]["status"], "blocked")
        h, run = self.run_handler(self.src())
        self.assertEqual(len(self.log), 1)
        self.assertEqual(h["status"], "blocked")                                                # as before the repair


class R2OneAddress(NetCase):
    """Defect 4: 2 entries of the list with one page name get one request in one run."""
    PAIR = [{"name": "BADEN SPORTS INC", "role": "maker", "importkey_slug": "baden-sports-inc"},
            {"name": "Baden Sports", "role": "us_importer", "importkey_slug": "baden-sports-inc"},
            {"name": "OTHER CO", "importkey_slug": "other-co"}]

    def test_no_second_request_after_a_3xx_answer(self):
        for status in REDIRECTS:
            self.reset()
            self.log.clear()
            self.write_list(self.PAIR)
            if scan.OUT_JSON.exists():
                scan.OUT_JSON.unlink()
            self.site = {url_of("baden-sports-inc"): (status, TARGETS[3], ik_page()), url_of("other-co"): ik_page()}
            out, res = self.run_scan()
            self.assertEqual(self.log, [url_of("baden-sports-inc"), url_of("other-co")], status)
            self.assertEqual(tracker._redirects, {HOST: 1})                                     # one answer counts one time for the stop rule
            for n in ("BADEN SPORTS INC", "Baden Sports"):
                self.assertEqual((res[n]["found"], res[n]["fault"], res[n]["asked_slug"]), (False, f"redirect not followed HTTP {status}", "baden-sports-inc"))
            self.assertEqual(res["Baden Sports"]["same_page_as"], "BADEN SPORTS INC")
            self.assertNotIn("same_page_as", res["BADEN SPORTS INC"])
            self.assertTrue(res["OTHER CO"]["found"])
            missing, faults, wrong = self.md_parts()
            self.assertEqual(missing, "None.")                                                  # a redirect is not "no page", for the 2 entries
            self.assertEqual(faults, f"BADEN SPORTS INC (redirect not followed HTTP {status}), Baden Sports (redirect not followed HTTP {status})")

    def test_the_stop_rule_counts_addresses_and_not_entries(self):
        firms = [{"name": f"FIRM {x}{k}", "importkey_slug": f"firm-{x.lower()}"} for x in "ABCD" for k in (1, 2)]
        self.write_list(firms)
        self.site = {url_of(f["importkey_slug"]): (302, TARGETS[2]) for f in firms}
        out, res = self.run_scan()
        self.assertEqual(self.log, [url_of("firm-a"), url_of("firm-b"), url_of("firm-c")])      # 3 addresses, 3 requests, then the stop
        self.assertEqual(sorted(res), ["FIRM A1", "FIRM A2", "FIRM B1", "FIRM B2", "FIRM C1"])
        self.assertIn("stopped: no more request to importkey.com in this run (3 redirects in this run (HTTP 302))", out)

    def test_found_page_each_entry_has_its_own_result_from_one_answer(self):
        self.write_list(self.PAIR)
        page = ik_page("BADEN SPORTS INC", "BOLBADEN1", "40, 30")
        self.site = {url_of("baden-sports-inc"): page, url_of("other-co"): ik_page()}
        out, res = self.run_scan()
        self.assertEqual(self.log, [url_of("baden-sports-inc"), url_of("other-co")])
        a, b = res["BADEN SPORTS INC"], res["Baden Sports"]
        self.assertEqual((b["same_page_as"], "same_page_as" in a), ("BADEN SPORTS INC", False))
        # each entry has the result that a scan with its own request gives (the role changes the signal)
        for c, got in ((self.PAIR[0], a), (self.PAIR[1], b)):
            self.reset()
            want = scan.scan_one(c, PROF, got["scanned"])
            self.assertEqual({k: v for k, v in got.items() if k != "same_page_as"}, json.loads(json.dumps(want)), c["name"])
        self.assertEqual((a["found"], b["found"], a["season_2026"], b["season_2026"]), (True, True, 70, 70))
        self.assertEqual((a["records"][0]["rec"]["page_role"], b["records"][0]["rec"]["page_role"]), ("maker", "us_importer"))
        self.assertGreater(a["signal"], b["signal"])
        lines = [json.loads(x) for x in (self.data / "shipments.jsonl").read_text().splitlines()]
        self.assertEqual(sorted(x["bol"] for x in lines), ["BOL0001", "BOLBADEN1"])             # one line for one bill

    def test_one_address_from_2_different_sources(self):
        firms = [{"name": "Firm Co."}, {"name": "FIRM CO", "importkey_slug": "firm-co"}, {"name": "Firm (Co)"}]
        old = [{"name": "Firm (Co)", "scanned": "2026-12-01T00:00:00Z", "found": True, "given_slug": "", "slug": "firm-co",
                "url": url_of("firm-co"), "signal": 3, "months_2026": {}, "records": []}]
        for answer in (404, (307, TARGETS[0]), ik_page()):
            self.reset()
            self.log.clear()
            self.write_list(firms, old, [])
            self.site = {url_of("firm-co"): answer}
            out, res = self.run_scan("--all")
            self.assertEqual(self.log, [url_of("firm-co")], answer)                             # 3 entries, one address, one request
            src = [(res[f["name"]].get("last_try") or res[f["name"]])["slug_source"] for f in firms]
            self.assertEqual(src, ["scheme", "given", "earlier"])
        self.assertTrue(all(res[f["name"]]["found"] for f in firms))
        self.site = {url_of("firm-co"): (307, TARGETS[0])}
        self.reset()
        scan.OUT_JSON.write_text(json.dumps(old))
        out, res = self.run_scan("--all")
        kept = res["Firm (Co)"]                                                                 # the earlier result stays, with the fault of the first entry
        self.assertEqual((kept["found"], kept["signal"]), (True, 3))
        self.assertEqual(kept["last_try"], {"scanned": res["Firm Co."]["scanned"], "slug_source": "earlier", "asked_slug": "firm-co",
                                            "same_page_as": "Firm Co.", "fault": "redirect not followed HTTP 307"})

    def test_no_page_for_the_2_entries_with_one_request(self):
        self.write_list(self.PAIR[:2])
        out, res = self.run_scan()
        self.assertEqual(self.log, [url_of("baden-sports-inc")])
        self.assertEqual(self.md_parts(), ("BADEN SPORTS INC, Baden Sports", "None.", "None."))

    def test_no_wait_for_an_entry_that_gets_no_request(self):
        events = []
        self.on_request = lambda url: events.append("request")
        self.site = {url_of("baden-sports-inc"): ik_page()}
        table = {}
        for c in self.PAIR[:2]:
            scan.scan_one(c, PROF, TS, "", {}, lambda: events.append("wait"), table)
        self.assertEqual(events, ["wait", "request"])
        self.assertEqual(list(table), ["baden-sports-inc"])

    def test_scan_one_with_no_table_makes_its_own_request(self):
        self.site = {url_of("baden-sports-inc"): ik_page()}
        for c in self.PAIR[:2]:
            res = scan.scan_one(c, PROF, TS)
            self.assertNotIn("same_page_as", res)
        self.assertEqual(len(self.log), 2)                                                      # the table belongs to one run of main()

    def test_entry_that_was_scanned_in_the_last_20_hours_stays_and_the_other_gets_one_request(self):
        now = dt.datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        old = [{"name": "BADEN SPORTS INC", "scanned": now, "found": False, "given_slug": "baden-sports-inc"}]
        self.write_list(self.PAIR[:2], old)
        self.site = {url_of("baden-sports-inc"): ik_page()}
        out, res = self.run_scan()
        self.assertEqual(self.log, [url_of("baden-sports-inc")])
        self.assertEqual((res["BADEN SPORTS INC"]["found"], res["Baden Sports"]["found"]), (False, True))


class R2DirectoryFile(NetCase):
    """Defect 2: a damaged directory file gives no exception and no page name that the file did not have."""
    ROWS = [D(f"firm-{i:05d}-co-ltd", f"FIRM {i:05d} CO LTD") for i in range(3000)]
    REF = {r["name"]: r["slug"] for r in ROWS}

    @staticmethod
    def pack(rows) -> bytes:
        return gzip.compress(("\n".join(json.dumps(r) for r in rows) + "\n").encode())

    def table_of(self, data: bytes):
        scan.DIRECTORY.mkdir(exist_ok=True)
        (scan.DIRECTORY / "directory_2026-12-10.jsonl.gz").write_bytes(data)
        scan._directories.clear()
        out = io.StringIO()
        with redirect_stdout(out):
            table = scan.load_directory()
        return table, out.getvalue()

    def test_good_file(self):
        table, out = self.table_of(self.pack(self.ROWS))
        self.assertEqual((table, out), (self.REF, ""))

    def test_line_that_is_not_utf8_is_not_used(self):
        data = gzip.compress(b'\xff\xfe{"slug": "x", "name": "X"}\n' + json.dumps(D("dir-name-one", "NAME ONE")).encode() + b"\n"
                             + b'{"slug": "caf\xe9", "name": "CAF\xc9 CO"}\n' + json.dumps(D("name-two", "NAME TWO")).encode() + b"\r\n"
                             + b"\n\n" + json.dumps(D("name-three", "NAME THREE")).encode())
        table, out = self.table_of(data)
        self.assertEqual(table, {"NAME ONE": "dir-name-one", "NAME TWO": "name-two", "NAME THREE": "name-three"})
        self.assertEqual(out, "")                                                               # the file has no read fault

    def test_file_with_a_read_fault_gives_an_empty_table(self):
        good = self.pack(self.ROWS)
        mid = len(good) // 2
        flip = bytearray(good)
        flip[mid] ^= 0xFF
        flip[mid + 1] ^= 0xFF
        crc = bytearray(good)
        crc[-8] ^= 0x01
        size = bytearray(good)
        size[-1] ^= 0x01
        cases = (("cut at the end", good[:-6]), ("cut in the middle", good[:mid]), ("damaged data", bytes(flip)), ("bad checksum", bytes(crc)),
                 ("bad size", bytes(size)), ("not a gzip file", b"this is text\n"), ("a second part that is not gzip", good + b"more bytes"),
                 ("a second part that is cut", good + good[:mid]))
        for label, data in cases:
            table, out = self.table_of(data)
            self.assertEqual(table, {}, label)                                                  # no row of a file with a read fault
            self.assertIn("directory file not read (", out, label)
            self.assertEqual(out.count("\n"), 1, label)
            self.assertEqual(scan.page_slug("FIRM 00007 CO LTD", "", ""), ("firm-00007-co-ltd", "scheme"), label)
        for label, data in (("0 bytes", b""), ("gzip of nothing", gzip.compress(b""))):
            self.assertEqual(self.table_of(data), ({}, ""), label)

    def test_zlib_fault_is_a_read_fault(self):
        keep = gzip.open

        def damaged(*a, **k):
            raise zlib.error("Error -3 while decompressing data: invalid block type")
        gzip.open = damaged
        try:
            table, out = self.table_of(self.pack(self.ROWS))
        finally:
            gzip.open = keep
        self.assertEqual(table, {})
        self.assertIn("directory file not read (error)", out)

    def test_300_files_with_one_changed_byte(self):
        good = self.pack(self.ROWS)
        rnd = random.Random(56)
        places = [rnd.randrange(len(good)) for _ in range(280)] + list(range(10)) + list(range(len(good) - 10, len(good)))
        full = empty = 0
        for at_byte in places:
            data = bytearray(good)
            data[at_byte] ^= rnd.randrange(1, 256)
            table, out = self.table_of(bytes(data))                                             # an exception is a failure of the test
            if table:
                self.assertEqual(table, self.REF, at_byte)                                      # a table with rows is the correct table
                full += 1
            else:
                self.assertIn("directory file not read (", out, at_byte)
                empty += 1
        self.assertEqual(full + empty, 300)
        self.assertGreater(empty, 250)                                                          # a changed byte in the data is a read fault

    def test_scan_with_a_damaged_file_uses_the_other_3_sources(self):
        firms = [{"name": "GIVEN CO", "importkey_slug": "given-co"}, {"name": "EARLIER CO"}, {"name": "NAME ONE"}, {"name": "SCHEME CO"}]
        old = [{"name": "EARLIER CO", "scanned": "2026-12-01T00:00:00Z", "found": True, "given_slug": "", "slug": "earlier-co",
                "url": url_of("earlier-co"), "months_2026": {}, "records": []}]
        good = self.pack([D("dir-name-one", "NAME ONE")] + self.ROWS)
        flip = bytearray(good)
        flip[len(good) // 2] ^= 0x55
        bad_line = gzip.compress(b"\xff\xfe{}\n" + json.dumps(D("dir-name-one", "NAME ONE")).encode() + b"\n")
        for data, third, source in ((good, "dir-name-one", "directory"), (bytes(flip), "name-one", "scheme"), (good[:-9], "name-one", "scheme"),
                                    (bad_line, "dir-name-one", "directory")):
            self.reset()
            self.log.clear()
            self.write_list(firms, old)
            (scan.DIRECTORY).mkdir(exist_ok=True)
            (scan.DIRECTORY / "directory_2026-12-10.jsonl.gz").write_bytes(data)
            out, res = self.run_scan("--all")                                                   # the scan runs to its end
            self.assertEqual(self.log, [url_of(s) for s in ("given-co", "earlier-co", third, "scheme-co")])
            self.assertEqual(res["NAME ONE"]["slug_source"], source)
            self.assertEqual(out.count("directory file not read"), 0 if source == "directory" else 1)


class R2DirScanTool(NetCase):
    """Defects 1 and 3: tools/importkey_directory/dir_scan.py uses scan_one(). The tool runs in this process, with its
    files in the folder of the test, with the stub in the place of curl, and with a clock that is not in the poll window."""
    runs = 0

    def run_tool(self, slugs, known=(), limit="50", directory=None):
        tool = REPO / "tools" / "importkey_directory"
        if not (tool / "dir_scan.py").exists():
            self.skipTest("no directory tools in this folder")
        self.runs += 1
        base = self.tmp / f"tool{self.runs}"
        rk = load_kit(self, base)
        text, n = re.subn(r'(?m)^REPO = ".*"$', f'REPO = "{self.tmp}"', (tool / "dir_scan.py").read_text())
        self.assertEqual(n, 1)
        (base / "dir_scan.py").write_text(text)
        sel = [{"slug": s, "name": s.replace("-", " ").upper().strip() + " TRADING CO", "country": "china", "shipments": 10,
                "updated": f"2026-12-{28 - i:02d}"} for i, s in enumerate(slugs)]
        (base / "sel.json").write_text(json.dumps(sel))
        (base / "directory.jsonl").write_text("".join(json.dumps({"slug": s}) + "\n" for s in (slugs if directory is None else directory)))
        scan.OUT_JSON.write_text(json.dumps([{"name": s, "slug": s, "found": True} for s in known]))
        keep = (sys.argv, list(sys.path), sys.modules.get("rk"))
        sys.modules["rk"] = rk
        sys.argv = [str(base / "dir_scan.py"), str(base / "sel.json"), "2027-01-01T00:00Z", limit]
        out, rc = io.StringIO(), None
        try:
            with redirect_stdout(out):
                try:
                    runpy.run_path(str(base / "dir_scan.py"), run_name="__main__")
                except SystemExit as e:
                    rc = e.code
        finally:
            sys.argv, sys.path[:] = keep[0], keep[1]
            if keep[2] is None:
                sys.modules.pop("rk", None)
            else:
                sys.modules["rk"] = keep[2]
            for mod, n in ((tracker, "fetch"), (tracker, "UA"), (scan, "page_slug"), (scan, "HIDDEN")):
                setattr(mod, n, self.keep[(mod, n)])           # the tool put its own values in these places
            gc.collect()                                       # the reader of the tool closes its files (the lock file)

        def lines(name):
            p = base / name
            return p.read_text().splitlines() if p.exists() else []
        stop = lines("importkey.STOP")
        return types.SimpleNamespace(rc=rc, out=out.getvalue(), rows=[json.loads(x) for x in lines("dir_scan.jsonl")],
                                     journal=lines("tried_addresses.txt"), stop=stop[0] if stop else "")

    def test_ordinary_selection(self):
        slugs = ["c-1", "c-2", "c-3"]
        self.site = {url_of(s): ik_page(s.upper(), "BOL" + s) for s in slugs}
        t = self.run_tool(slugs)
        self.assertEqual((t.rc, self.log, t.journal, t.stop), (0, [url_of(s) for s in slugs], [url_of(s) for s in slugs], ""))
        self.assertEqual(set(self.follow), {False})
        self.assertEqual([(r["found"], r["http"], r["slug"], r["asked_slug"], r["slug_source"]) for r in t.rows],
                         [(True, 200, s, s, "directory") for s in slugs])
        self.assertIn("END read 3 of 3", t.out)

    def test_http_200_with_no_content_stops_the_host(self):
        """Defect 1. scan_one() sets the key "fault" for this answer. The tool must stop, as it did before the repair."""
        slugs = ["a-1", "a-2", "a-3"]
        for body in (b"", b"<html><body>a page with no records</body></html>"):
            self.reset()
            self.log.clear()
            self.site = {url_of(s): ik_page(s.upper(), "BOL" + s) for s in slugs}
            self.site[url_of("a-1")] = (200, "", body)
            t = self.run_tool(slugs)
            self.assertEqual(self.log, [url_of("a-1")], body)                                   # one request, then the stop
            self.assertEqual(t.rc, 3)
            self.assertIn("| https://importkey.com/i/a-1 | HTTP 200 with no records and no 'No data found' text (possible wall)", t.stop)
            self.assertEqual(len(t.rows), 1)
            self.assertEqual((t.rows[0]["found"], t.rows[0]["http"]), (False, 200))
            self.assertIn("possible wall", t.rows[0]["error"])
        self.reset()
        self.site = {url_of("a-1"): (200, "", b"")}
        self.assertEqual(scan.scan_one({"name": "A 1", "importkey_slug": "a-1"}, PROF, TS)["fault"], "no page answer HTTP 200")   # the cause of defect 1

    def test_no_data_page_and_http_404_do_not_stop_the_host(self):
        slugs = ["n-1", "n-2", "n-3"]
        self.site = {url_of("n-1"): b"<html><body>No data found</body></html>", url_of("n-3"): ik_page()}
        t = self.run_tool(slugs)
        self.assertEqual((t.rc, self.log, t.stop), (0, [url_of(s) for s in slugs], ""))
        self.assertEqual([(r["found"], r["http"]) for r in t.rows], [(False, 200), (False, 404), (True, 200)])

    def test_page_that_the_parser_cannot_read_does_not_stop_the_host(self):
        """The one exception from the stop "HTTP 200 with no records": an exception of the parser. 3 of them stop the host."""
        real = tracker._importkey_parse

        def parse(text):
            if "BREAK" in text:
                raise ValueError("a layout that the parser cannot read")
            return real(text)
        tracker._importkey_parse = parse
        slugs = ["p-1", "p-2", "p-3", "p-4", "p-5"]
        self.site = {url_of(s): ik_page(s.upper(), "BOL" + s) for s in slugs}
        self.site[url_of("p-2")] = ik_page("BREAK")
        t = self.run_tool(slugs)
        self.assertEqual((t.rc, self.log, t.stop), (0, [url_of(s) for s in slugs], ""))
        self.assertEqual(t.rows[1]["fault"], "ValueError: a layout that the parser cannot read")
        self.assertEqual([r["found"] for r in t.rows], [True, False, True, True, True])
        self.reset()
        self.log.clear()
        for s in ("p-1", "p-3", "p-4"):
            self.site[url_of(s)] = ik_page("BREAK")
        t = self.run_tool(slugs)
        self.assertEqual((t.rc, self.log), (3, [url_of(s) for s in slugs[:3]]))
        self.assertIn("3 pages that the parser cannot read", t.stop)

    def test_request_goes_to_the_address_of_the_directory_and_of_the_journal(self):
        """Defect 3. A page name of the directory with a form that page_slug() does not accept gets no formed address."""
        slugs = ["abc-", "a--b", "-x", "x-1", "0"]
        self.site = {url_of(s): ik_page(s.upper(), "BOL" + s) for s in slugs}
        t = self.run_tool(slugs)
        self.assertEqual(self.log, [url_of(s) for s in slugs])
        self.assertEqual(t.journal, self.log)
        self.assertEqual((t.rc, t.stop), (0, ""))
        for s, r in zip(slugs, t.rows):
            self.assertEqual((r["found"], r["given_slug"], r["asked_slug"], r["slug"], r["url"], r["slug_source"]),
                             (True, s, s, s, url_of(s), "directory"))
        self.assertEqual(scan.page_slug("ABC TRADING CO", "abc-", "", {}), ("abc-trading-co", "scheme"))     # the function of the scan is back, and it is strict

    def test_tool_does_not_use_an_earlier_result_or_the_directory_table_or_the_scheme(self):
        self.write_directory("directory_2026-12-10.jsonl.gz", [D("from-the-table", "D 1 TRADING CO")])
        self.site = {url_of("d-1"): ik_page()}
        t = self.run_tool(["d-1"])
        self.assertEqual((self.log, t.journal), ([url_of("d-1")], [url_of("d-1")]))

    def test_address_that_is_not_in_the_journal_gets_no_request(self):
        """A guard for the fault class of defect 3: if scan_one() asks for a different address, the tool makes no request and stops."""
        def formed(c, prof, ts, *a, **k):
            r = tracker.fetch("https://importkey.com/i/" + scan.scheme_slug(c["name"]), redirect=False)
            return {"name": c["name"], "found": r.ok}
        scan.scan_one = formed
        self.site = {url_of("g-1"): ik_page(), url_of("g-1-trading-co"): ik_page()}
        t = self.run_tool(["g-1", "g-2"])
        self.assertEqual(self.log, [])                                                          # no request
        self.assertEqual((t.rc, t.journal), (3, [url_of("g-1")]))
        self.assertIn("no request was made", t.stop)
        self.assertIn("RuntimeError: no request: the address is not the address of the journal: https://importkey.com/i/g-1-trading-co", t.rows[0]["fault"])

    def test_second_request_for_one_address_is_not_made(self):
        def twice(c, prof, ts, *a, **k):
            url = "https://importkey.com/i/" + c["importkey_slug"]
            tracker.fetch(url, redirect=False)
            tracker.fetch(url, redirect=False)
            return {"name": c["name"], "found": True}
        scan.scan_one = twice
        self.site = {url_of("t-1"): ik_page(), url_of("t-2"): ik_page()}
        t = self.run_tool(["t-1", "t-2"])
        self.assertEqual(self.log, [url_of("t-1"), url_of("t-2")])                              # one request for each address
        self.assertEqual(t.journal, self.log)
        self.assertTrue(all("the address is not the address of the journal" in r["fault"] for r in t.rows))

    def test_3xx_answer_stops_the_tool_with_one_request(self):
        self.site = {url_of("r-1"): (301, TARGETS[0], ik_page()), url_of("r-2"): ik_page()}
        t = self.run_tool(["r-1", "r-2"])
        self.assertEqual((t.rc, self.log), (3, [url_of("r-1")]))
        self.assertIn("HTTP 301 (not 200, not 404)", t.stop)
        self.assertEqual((t.rows[0]["found"], t.rows[0]["fault"]), (False, "redirect not followed HTTP 301"))

    def test_text_of_the_tool(self):
        text = (REPO / "tools" / "importkey_directory" / "dir_scan.py").read_text() if (REPO / "tools" / "importkey_directory" / "dir_scan.py").exists() else None
        if text is None:
            self.skipTest("no directory tools in this folder")
        self.assertNotIn("scan_suppliers.slug_variants =", text)                                # scan_one() does not call that function
        self.assertEqual(text.count("scan_suppliers.page_slug = "), 1)
        self.assertIn("not parser_fault and not LAST.get(\"nodata\")", text)
        self.assertNotIn("not res.get(\"fault\") and not LAST", text)


# ================================================================ repair round 3 (4 defects of the verifier)
class R3RedirectRecord(NetCase):
    """Defect 1: each HTTP 3xx answer of the poll has a record with its page name and its status. The record is an
    output line and an item of the state file. The health note has it in a short form before the other page errors."""
    SID = "importkey_companies"

    def source(self):
        cfg = json.loads((REPO / "sources.json").read_text())
        src = next(x for x in cfg["sources"] if x["id"] == self.SID)
        return src, [c if isinstance(c, str) else c["slug"] for c in src["companies"]]

    def poll(self, argv=("--only", "importkey_companies")):
        """tracker.main() for the company pages: the output, the health record and the state file."""
        keep = sys.argv
        sys.argv = ["tracker.py", *argv]
        out = io.StringIO()
        try:
            with redirect_stdout(out):
                self.assertEqual(tracker.main(), 0)
        finally:
            sys.argv = keep
        health = json.loads(tracker.HEALTH.read_text())[self.SID]
        return out.getvalue(), health, json.loads((tracker.STATE_DIR / f"{self.SID}.json").read_text())

    def check_record(self, out, state, want, ts=None):
        """want: (page name, status) of each redirect, in the sequence of the requests."""
        lines = [l for l in out.splitlines() if l.startswith("NOTE importkey.com ")]
        self.assertEqual(lines, [f"NOTE importkey.com {s}: HTTP {n} redirect not followed" for s, n in want])
        self.assertEqual([(r["slug"], r["status"]) for r in state.get("redirects", [])][-len(want):] if want else [], list(want))
        if ts:
            self.assertEqual({r["ts"] for r in state["redirects"][-len(want):]}, {ts})

    def test_redirects_on_the_pages_4_8_9_of_the_source_list(self):
        """The case of the verifier: pick:4=301,8=302,9=307. Redirect 3 stops the host."""
        src, sl = self.source()
        self.assertEqual(len(sl), 48)
        self.site = {url_of(s): ik_page(s.upper(), "BOL" + s) for s in sl}
        want = [(sl[4], 301), (sl[8], 302), (sl[9], 307)]
        for s, n in want:
            self.site[url_of(s)] = (n, "https://importkey.com/search/?q=x", ik_page("MOVED", "BOLMOVED"))
        out, h, st = self.poll()
        self.assertEqual(self.log, [url_of(s) for s in sl[:10]])                                # one request each, no request after the stop
        self.check_record(out, st, want, h["ts"])
        self.assertEqual(h["status"], "error")
        note = h["note"]
        self.assertLessEqual(len(note), 300)
        self.assertTrue(note.startswith(f"STOPPED at {sl[9]}: HTTP 307 redirect not followed; 7 of 48 pages read, "
                                        "no more request to importkey.com in this run; "
                                        f"redirects not followed: {sl[4]} 301, {sl[8]} 302; "), note)
        self.assertIn(f"redirects not followed: {sl[4]} 301, {sl[8]} 302; ", out)               # the status line of the source has it also
        self.assertFalse(any(s in st["companies"] for s, n in want))                            # not parsed as a page
        self.assertNotIn("MOVED", json.dumps(st) + out + (tracker.DATA / "shipments.jsonl").read_text())

    def test_4_pages_with_http_500_before_2_redirects(self):
        """The case of the verifier: errors_then_redirects. The 4 page errors did cut the redirects out of the note."""
        src, sl = self.source()
        self.site = {url_of(s): ik_page(s.upper(), "BOL" + s) for s in sl}
        for s in sl[1:5]:
            self.site[url_of(s)] = 500
        want = [(sl[8], 301), (sl[12], 302)]
        self.site[url_of(sl[8])] = (301, "https://importkey.com/search/?q=x")
        self.site[url_of(sl[12])] = (302, "https://other.example/i/y")
        out, h, st = self.poll()
        self.assertEqual(self.log, [url_of(s) for s in sl])                                     # 48 requests: 2 redirects do not stop the host
        self.check_record(out, st, want, h["ts"])
        self.assertEqual(h["status"], "error")
        self.assertTrue(h["note"].startswith(f"redirects not followed: {sl[8]} 301, {sl[12]} 302; "), h["note"])
        self.assertIn(f"; 48 company pages, 42 new shipment records, 6 page errors (2 redirects, {sl[1]} HTTP 500", h["note"])
        self.assertNotIn("STOPPED", h["note"])
        self.assertEqual(tracker._redirects, {HOST: 2})

    def test_each_status_and_each_position_has_its_record(self):
        src, sl = self.source()
        rng = random.Random(56)
        for _ in range(12):
            self.reset()
            self.log.clear()
            shutil.rmtree(tracker.DATA)
            tracker.DATA.mkdir()
            self.site = {url_of(s): ik_page(s.upper(), "BOL" + s) for s in sl}
            want = [(sl[i], rng.choice(REDIRECTS + (300, 303, 399))) for i in sorted(rng.sample(range(48), rng.randint(1, 3)))]
            for s, n in want:
                self.site[url_of(s)] = (n, rng.choice(TARGETS))
            for i in rng.sample(range(48), 6):                                                  # other page errors also
                if isinstance(self.site[url_of(sl[i])], bytes):
                    self.site[url_of(sl[i])] = rng.choice((500, 502, 404))
            out, h, st = self.poll()
            self.check_record(out, st, want, h["ts"])
            for s, n in want[:2] if len(want) == 3 else want:                                   # the note: not cut
                self.assertIn(f"{s} {n}", h["note"].split("redirects not followed: ", 1)[1].split(";", 1)[0], (want, h["note"]))
            if len(want) == 3:
                self.assertTrue(h["note"].startswith(f"STOPPED at {want[2][0]}: HTTP {want[2][1]} redirect not followed; "), h["note"])
            self.assertEqual(len(self.log), len(set(self.log)))

    def test_longest_names_and_a_stop_with_a_long_cause(self):
        """2 redirects on names of 38 characters, then no answer with a long cause. The record is complete in the output
        and in the state file. The note has the 2 redirects before the counts."""
        slugs = ["a" * 38, "b" * 38, "c" * 38, "d" * 38]
        src = {"id": "ik_long", "type": "importkey", "name": "t", "companies": slugs}
        self.site = {url_of(slugs[0]): (301, ""), url_of(slugs[1]): (308, "")}
        tracker._host_stopped.clear()

        def stub(url, timeout, headers, follow):
            self.log.append(url)
            if url == url_of(slugs[2]):
                tracker._host_stopped[HOST] = "x"
                return tracker.Fetched(0, b"", "curl: (28) " + "timeout text " * 20), ""
            return tracker.Fetched(self.site[url][0], b""), ""
        tracker._curl = stub
        run = tracker.Run({"alert_score": 40, "keywords": {}})
        out = io.StringIO()
        with redirect_stdout(out):
            tracker.h_importkey(src, run)
        st = json.loads((tracker.STATE_DIR / "ik_long.json").read_text())
        self.check_record(out.getvalue(), st, [(slugs[0], 301), (slugs[1], 308)], run.ts)
        note = run.health["ik_long"]["note"]
        self.assertTrue(note.startswith(f"STOPPED at {slugs[2]}: curl: (28) timeout text "), note)
        self.assertTrue(note.endswith("...; 0 of 4 pages read, no more request to importkey.com in this run; "   # the long cause is cut
                                      f"redirects not followed: {slugs[0]} 301, {slugs[1]} 308"), note)
        self.assertLessEqual(len(note), 300)
        self.assertEqual(len(self.log), 3)

    def test_a_stop_with_a_long_cause_and_no_redirect_has_the_text_of_before(self):
        slugs = ["a" * 38, "b" * 38]
        src = {"id": "ik_long", "type": "importkey", "name": "t", "companies": slugs}
        cause = "curl: (28) " + "timeout text " * 20

        def stub(url, timeout, headers, follow):
            tracker._host_stopped[HOST] = "x"
            return tracker.Fetched(0, b"", cause), ""
        tracker._curl = stub
        h, run = self.run_handler(src)
        self.assertEqual(h["note"], f"STOPPED at {slugs[0]}: {cause[:90]}; 0 of 2 pages read, no more request to importkey.com in this run; "
                                    "2 company pages, 0 new shipment records, 0 page errors")

    def test_3_redirects_on_the_longest_names_fit_in_the_note(self):
        slugs = ["a" * 38, "b" * 38, "c" * 38] + [f"firm-{i}" for i in range(45)]
        src = {"id": "ik_long", "type": "importkey", "name": "t", "companies": slugs}
        self.site = {url_of(s): (307, "") for s in slugs[:3]}
        h, run = self.run_handler(src)
        self.assertTrue(h["note"].startswith(f"STOPPED at {slugs[2]}: HTTP 307 redirect not followed; 0 of 48 pages read, no more request "
                                             f"to importkey.com in this run; redirects not followed: {slugs[0]} 307, {slugs[1]} 307; "), h["note"])

    def test_state_keeps_the_last_20_records_and_a_run_with_no_redirect_keeps_them(self):
        slugs = ("firm-a", "firm-b", "firm-c")
        src = {"id": "ik_keep", "type": "importkey", "name": "t", "companies": list(slugs)}
        path = tracker.STATE_DIR / "ik_keep.json"
        want = []
        for i in range(13):                                                                     # 26 redirects in 13 runs
            self.reset()
            self.site = {url_of("firm-a"): ik_page(), url_of("firm-b"): (301 + i % 2, ""), url_of("firm-c"): (307, "")}
            tracker.now = lambda i=i: f"2026-12-{i + 1:02d}T10:17:00Z"
            try:
                self.run_handler(src)
            finally:
                tracker.now = self.keep_now
            want += [("firm-b", 301 + i % 2, f"2026-12-{i + 1:02d}T10:17:00Z"), ("firm-c", 307, f"2026-12-{i + 1:02d}T10:17:00Z")]
        got = json.loads(path.read_text())["redirects"]
        self.assertEqual(tracker.REDIRECT_KEEP, 20)
        self.assertEqual([(r["slug"], r["status"], r["ts"]) for r in got], want[-20:])
        self.assertEqual(sorted(got[0]), ["slug", "status", "ts"])
        self.reset()
        self.site = {url_of(s): ik_page(s.upper(), "BOL" + s) for s in slugs}                   # a run with no redirect
        h, run = self.run_handler(src)
        self.assertEqual(h["status"], "ok")
        self.assertNotIn("redirect", h["note"])
        self.assertEqual(json.loads(path.read_text())["redirects"], got)

    def test_a_run_with_no_redirect_adds_no_key_and_no_line(self):
        src = {"id": "ik_none", "type": "importkey", "name": "t", "companies": ["firm-a", "firm-b", "firm-c"]}
        self.site = {url_of("firm-a"): ik_page(), url_of("firm-b"): 500}                         # firm-c: HTTP 404
        run = tracker.Run({"alert_score": 40, "keywords": {}})
        out = io.StringIO()
        with redirect_stdout(out):
            tracker.h_importkey(src, run)
        self.assertNotIn("redirects", json.loads((tracker.STATE_DIR / "ik_none.json").read_text()))
        self.assertNotIn("NOTE importkey.com", out.getvalue())
        self.assertEqual(run.health["ik_none"]["note"], "3 company pages, 1 new shipment records, 2 page errors (firm-b HTTP 500, firm-c HTTP 404)")

    def test_state_key_with_a_wrong_type_gives_no_exception(self):
        src = {"id": "ik_bad", "type": "importkey", "name": "t", "companies": ["firm-a"]}
        tracker.STATE_DIR.mkdir(parents=True, exist_ok=True)
        (tracker.STATE_DIR / "ik_bad.json").write_text(json.dumps({"companies": {}, "redirects": "text"}))
        self.site = {url_of("firm-a"): (302, "")}
        h, run = self.run_handler(src)
        got = json.loads((tracker.STATE_DIR / "ik_bad.json").read_text())["redirects"]
        self.assertEqual([(r["slug"], r["status"]) for r in got], [("firm-a", 302)])

    def setUp(self):
        super().setUp()
        self.keep_now = tracker.now

    def tearDown(self):
        tracker.now = self.keep_now
        super().tearDown()


class R3HostDelay(NetCase):
    """Defect 2: tracker.fetch can wait for the host delay (3 seconds) after the test of the window. The scan also waits
    if the time after the host delay is in the window."""

    def moment(self, h, m, s, us=0):
        return dt.datetime(2026, 12, 11, h, m, s, us, tzinfo=UTC)

    def wait(self, start):
        c = Clock(0, 0)
        c.t = start
        with redirect_stdout(io.StringIO()):
            scan.wait_for_poll(c.now, c.sleep)
        return len(c.sleeps), c.t

    def test_the_margin_is_the_host_delay(self):
        self.assertEqual(tracker.HOST_DELAYS[HOST], 3.0)
        for start, sleeps in ((self.moment(10, 4, 56, 999999), 0), (self.moment(10, 4, 57), 68), (self.moment(10, 4, 59, 500000), 68),
                              (self.moment(22, 4, 56), 0), (self.moment(22, 4, 58), 68), (self.moment(10, 5, 0), 67),
                              (self.moment(11, 11, 59), 1), (self.moment(11, 12, 0), 0), (self.moment(23, 12, 0), 0), (self.moment(15, 0, 0), 0)):
            n, end = self.wait(start)
            self.assertEqual(n, sleeps, start)
            self.assertFalse(scan.in_poll_window(end) or scan.in_poll_window(end + dt.timedelta(seconds=3)), start)
            self.assertEqual(end, start + dt.timedelta(seconds=60 * sleeps))

    def test_the_margin_follows_the_table_of_the_tracker(self):
        keep = dict(tracker.HOST_DELAYS)
        try:
            tracker.HOST_DELAYS[HOST] = 10.0
            self.assertEqual(self.wait(self.moment(10, 4, 49))[0], 0)
            self.assertEqual(self.wait(self.moment(10, 4, 50))[0], 68)
            del tracker.HOST_DELAYS[HOST]                                                       # no entry: the default delay of the tracker
            self.assertEqual(self.wait(self.moment(10, 4, 58))[0], 0)
            self.assertEqual(self.wait(self.moment(10, 4, 59))[0], 68)
        finally:
            tracker.HOST_DELAYS.clear()
            tracker.HOST_DELAYS.update(keep)

    def timeline(self, start, n_firms, req_s, argv=()):
        """The test clock moves with the host delay of tracker.fetch (time.sleep), with the wait of the scan, and with
        each request. The result has the clock time of each request."""
        fs = [{"name": f"FIRM {i}", "importkey_slug": f"firm-{i}"} for i in range(n_firms)]
        self.write_list(fs)
        clock, times, delays = Clock(0, 0), [], []
        clock.t = start

        def host_delay(seconds):
            delays.append(seconds)
            clock.t += dt.timedelta(seconds=seconds)

        def on_request(url):
            times.append(clock.t)
            clock.t += dt.timedelta(seconds=req_s)
        time.sleep = host_delay
        self.on_request = on_request
        self.run_scan(*argv, clock=clock)
        return times, delays, clock

    def test_no_request_starts_in_the_first_seconds_of_the_window(self):
        """The case of the verifier: start at 10:04:57.40, 0.5 seconds for each request."""
        times, delays, clock = self.timeline(self.moment(10, 4, 57, 400000), 2, 0.5)
        self.assertEqual(len(times), 2)
        self.assertEqual([t for t in times if scan.in_poll_window(t)], [])
        self.assertTrue(all(t >= self.moment(11, 12, 0) for t in times), times)

    def test_request_1_before_the_window_and_request_2_after_it(self):
        times, delays, clock = self.timeline(self.moment(10, 4, 56, 600000), 2, 0.5)
        self.assertEqual(times[0], self.moment(10, 4, 56, 600000))                              # this time + 3 seconds is before the window
        self.assertGreaterEqual(times[1], self.moment(11, 12, 0))                               # 10:04:57.1 + 3 seconds is in the window
        self.assertTrue(delays and all(0 < d <= 3.0 for d in delays), delays)                   # the host delay did move the clock
        self.assertEqual([t for t in times if scan.in_poll_window(t)], [])

    def test_each_start_second_near_the_2_windows(self):
        for hour in (10, 22):
            for sec in range(-12, 4):
                self.reset()
                self.log.clear()
                if scan.OUT_JSON.exists():
                    scan.OUT_JSON.unlink()
                start = self.moment(hour, 5, 0) + dt.timedelta(seconds=sec)
                times, delays, clock = self.timeline(start, 4, 0.7)
                self.assertEqual(len(times), 4, start)
                self.assertEqual([t for t in times if scan.in_poll_window(t)], [], start)

    def test_after_poll_has_no_margin_and_no_wait(self):
        times, delays, clock = self.timeline(self.moment(10, 4, 58), 3, 0.5, ("--after-poll",))
        self.assertEqual(len(times), 3)
        self.assertEqual(clock.sleeps, [])


def health_row(status, note, ts, url=""):
    return {"status": status, "note": note, "ts": ts, "url": url, "name": "n", "manual_steps": ""}


class R3AfterPollHealth(NetCase):
    """Defect 4: with --after-poll the scan reads data/health.json before the first request. If the poll stopped its
    requests to importkey.com less than 2 hours ago, the scan makes no request."""
    STOP_NOTE = "STOPPED at firm-c: HTTP 307 redirect not followed; 7 of 48 pages read, no more request to importkey.com in this run"
    COUNTRY = "https://importkey.com/countries/india/andymark-inc"

    def firms(self, n=3):
        fs = [{"name": f"FIRM {i}", "importkey_slug": f"firm-{i}"} for i in range(n)]
        self.write_list(fs)
        self.site = {url_of(f["importkey_slug"]): ik_page(f["name"], f"BOL{i}") for i, f in enumerate(fs)}

    def scan_at(self, health, *argv, hour=11, minute=5):
        """The scan with this health file. The clock is 2026-12-11 at the given time. Result: (output, count of requests)."""
        self.reset()
        self.log.clear()
        for f in (scan.OUT_JSON, scan.OUT_MD):
            if f.exists():
                f.unlink()
        self.firms()
        if isinstance(health, (dict, list)):
            tracker.HEALTH.write_text(json.dumps(health))
        elif health is not None:
            tracker.HEALTH.write_text(health)
        elif tracker.HEALTH.exists():
            tracker.HEALTH.unlink()
        clock = Clock(hour, minute)
        out = io.StringIO()
        with redirect_stdout(out):
            rc = scan.main(list(argv), clock=clock.now, sleep=clock.sleep)
        self.assertEqual(rc, 0)
        self.clock = clock
        return out.getvalue(), len(self.log)

    def assert_no_run(self, health, text):
        out, n = self.scan_at(health, "--after-poll")
        self.assertEqual(n, 0, health)
        self.assertIn("no request: the scheduled poll stopped its requests to importkey.com (", out)
        self.assertIn(text, out)
        self.assertIn("The scan does not run.", out)
        self.assertFalse(scan.OUT_JSON.exists() or scan.OUT_MD.exists())                         # the scan changes no file
        self.assertEqual(self.clock.sleeps, [])

    def test_refusal_in_the_poll_gives_no_request(self):
        ts = "2026-12-11T10:17:03Z"
        self.assert_no_run({"importkey_companies": health_row("blocked", "STOPPED at firm-b: HTTP 403; 1 of 48 pages read", ts)}, "HTTP 403")
        self.assert_no_run({"importkey_companies": health_row("blocked", "HTTP 429 (bot check or login wall)", ts)}, "blocked")

    def test_stop_by_3_redirects_gives_no_request(self):
        """The status is "error" (a redirect is not a refusal). The note starts with "STOPPED at"."""
        self.assert_no_run({"importkey_companies": health_row("error", self.STOP_NOTE, "2026-12-11T10:17:03Z")}, "firm-c: HTTP 307 redirect not followed")

    def test_record_of_a_country_page_counts(self):
        ts = "2026-12-11T10:17:03Z"
        ok = health_row("ok", "48 company pages, 0 new shipment records, 0 page errors", ts)
        self.assert_no_run({"importkey_companies": ok, "importkey_india_andymark": health_row("blocked", "HTTP 403 (bot check or login wall)", ts, self.COUNTRY)},
                           "importkey_india_andymark")
        self.assert_no_run({"importkey_companies": ok, "importkey_india_andymark": health_row(
            "error", "HTTP 0 no request: the run stopped for importkey.com (3 redirects in this run (HTTP 302))", ts, self.COUNTRY)}, "3 redirects in this run")

    def test_age_limit_of_2_hours(self):
        h = {"importkey_companies": health_row("error", self.STOP_NOTE, "2026-12-11T10:17:03Z")}
        for hour, minute, runs in ((10, 18, False), (11, 5, False), (12, 17, False), (12, 18, True), (15, 0, True), (22, 50, True)):
            out, n = self.scan_at(h, "--after-poll", hour=hour, minute=minute)
            self.assertEqual(n, 3 if runs else 0, (hour, minute))
        h["importkey_companies"]["ts"] = "2026-12-10T22:17:03Z"                                 # the poll of the evening before
        self.assertEqual(self.scan_at(h, "--after-poll")[1], 3)

    def test_poll_with_no_stop_lets_the_scan_run(self):
        ts = "2026-12-11T10:17:03Z"
        for row in (health_row("ok", "48 company pages, 14 new shipment records, 0 page errors; lane watch (round 50): 3 pages", ts),
                    health_row("error", "redirects not followed: firm-a 301, firm-b 302; 48 company pages, 0 new shipment records, 2 page errors (2 redirects)", ts),
                    health_row("error", "LAYOUT WARNING: text; 48 company pages, 1 new shipment records, 1 page errors (firm-a HTTP 500)", ts)):
            out, n = self.scan_at({"importkey_companies": row, "importkey_india_andymark": health_row("error", "HTTP 500 ", ts, self.COUNTRY),
                                   "cd_latest": health_row("blocked", "STOPPED at x: HTTP 403; the run stopped for a different host", ts,
                                                           "https://www.chiefdelphi.com/latest.json")}, "--after-poll")
            self.assertEqual(n, 3, row)
            self.assertNotIn("The scan does not run", out)
            self.assertTrue(scan.OUT_JSON.exists() and scan.OUT_MD.exists())

    def test_no_file_or_a_file_that_is_not_a_health_table_lets_the_scan_run(self):
        ts = "2026-12-11T10:17:03Z"
        for health in (None, "", "not JSON {", "[1, 2]", '"text"', "{}", {"importkey_companies": "text"}, {"importkey_companies": None},
                       {"importkey_companies": {"status": "blocked", "note": "STOPPED at x"}},                 # no time
                       {"importkey_companies": {"status": "blocked", "note": "STOPPED at x", "ts": "yesterday"}},
                       {"importkey_companies": {"status": "blocked", "note": "STOPPED at x", "ts": 5}},
                       {"other": health_row("blocked", "STOPPED at x", ts, "https://importkey.com.example.net/i/x")},
                       {"other": health_row("blocked", "STOPPED at x", ts, "http://importkey.com/i/x")}):
            out, n = self.scan_at(health, "--after-poll")
            self.assertEqual(n, 3, health)

    def test_odd_values_in_a_record_give_no_exception(self):
        ts = "2026-12-11T10:17:03Z"
        self.assert_no_run({"a": 1, "importkey_companies": {"status": "blocked", "note": None, "ts": ts, "url": None}}, "blocked")
        self.assert_no_run({"importkey_companies": {"status": 7, "note": "STOPPED at x: " + "y" * 900, "ts": ts}}, "STOPPED at x")
        out, n = self.scan_at({"p": {"status": "blocked", "note": ["x"], "ts": ts, "url": 9}}, "--after-poll")
        self.assertEqual(n, 3)

    def test_without_the_switch_the_scan_does_not_read_the_file(self):
        h = {"importkey_companies": health_row("blocked", self.STOP_NOTE, "2026-12-11T14:30:00Z")}
        out, n = self.scan_at(h, hour=15, minute=0)
        self.assertEqual(n, 3)
        out, n = self.scan_at(h, "--all", hour=15, minute=0)
        self.assertEqual(n, 3)

    def test_clock_with_no_zone_counts_as_utc(self):
        tracker.HEALTH.write_text(json.dumps({"importkey_companies": health_row("blocked", "HTTP 403", "2026-12-11T10:17:03Z")}))
        self.assertIn("importkey_companies, 2026-12-11T10:17:03Z: blocked: HTTP 403", scan.poll_stop(lambda: dt.datetime(2026, 12, 11, 11, 0)))
        self.assertEqual(scan.poll_stop(lambda: dt.datetime(2026, 12, 11, 13, 0)), "")
        east = dt.timezone(dt.timedelta(hours=-5))
        self.assertTrue(scan.poll_stop(lambda: dt.datetime(2026, 12, 11, 6, 0, tzinfo=east)))      # 11:00 UTC
        self.assertEqual(scan.poll_stop(lambda: dt.datetime(2026, 12, 11, 11, 0, tzinfo=east)), "")  # 16:00 UTC

    def test_poll_and_then_scan(self):
        """The poll (tracker.main, 3 redirects on the company pages) writes the health file. The scan that starts after
        it makes no request. Before the repair the scan made 3 requests more."""
        cfg = json.loads((REPO / "sources.json").read_text())
        src = next(x for x in cfg["sources"] if x["id"] == "importkey_companies")
        sl = [c if isinstance(c, str) else c["slug"] for c in src["companies"]]
        self.firms()
        site = dict(self.site)
        self.site = {url_of(s): ik_page(s.upper(), "BOL" + s) for s in sl}
        for i, n in ((2, 301), (3, 302), (5, 308)):
            self.site[url_of(sl[i])] = (n, "")
        keep_argv, keep_now = sys.argv, tracker.now
        sys.argv = ["tracker.py", "--only", "importkey_companies"]
        tracker.now = lambda: "2026-12-11T10:17:03Z"
        try:
            with redirect_stdout(io.StringIO()):
                tracker.main()
        finally:
            sys.argv, tracker.now = keep_argv, keep_now
        self.assertEqual(len(self.log), 6)
        row = json.loads(tracker.HEALTH.read_text())["importkey_companies"]
        self.assertEqual((row["status"], row["note"][:10]), ("error", "STOPPED at"))
        tracker._host_stopped.clear()                                                           # the scan is a new process: the tables are empty
        tracker._redirects.clear()
        self.log.clear()
        self.site = {u: (301, "") for u in site}                                                # the site still gives redirects
        clock = Clock(10, 58)
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(scan.main(["--after-poll"], clock=clock.now, sleep=clock.sleep), 0)
        self.assertEqual(self.log, [])
        self.assertIn(f"{sl[5]}: HTTP 308 redirect not followed", out.getvalue())


class R3GivenNameWithNoPage(NetCase):
    """Defect 3 (a decision of the owner, no code change): the page name of suppliers.json has no page, and an earlier
    scan found a page with a different name. The scan asks only for the given name. The earlier result stays, and the
    report lists the company. The correction is a data change in suppliers.json."""

    def old_row(self, name, given, slug):
        return {"name": name, "scanned": "2026-12-01T00:00:00Z", "found": True, "given_slug": given, "slug": slug,
                "url": url_of(slug), "signal": 7, "months_2026": {}, "records": []}

    def test_given_name_equal_to_the_scheme_name(self):
        name = "Shenzhen Example Sporting Goods Manufacturing Co., Ltd."
        given = scan.scheme_slug(name)                                                          # a formed name in the list
        found = "shenzhen-example-sporting-goods"
        self.assertNotEqual(given, found)
        self.write_list([{"name": name, "importkey_slug": given}], [self.old_row(name, given, found)],
                        [D(found, "SHENZHEN EXAMPLE SPORTING GOODS MANU")])
        self.site = {url_of(found): ik_page()}                                                  # the found page is there
        out, res = self.run_scan("--all")
        self.assertEqual(self.log, [url_of(given)])                                             # one request, to the given name
        r = res[name]
        self.assertEqual((r["found"], r["slug"], r["signal"], r["scanned"]), (True, found, 7, "2026-12-01T00:00:00Z"))
        self.assertEqual((r["last_try"]["slug_source"], r["last_try"]["asked_slug"]), ("given", given))
        self.assertEqual(self.md_parts(), ("None.", "None.", f"{name} (asked: {given}, found earlier: {found})"))

    def test_after_the_data_change_the_scan_reads_the_found_page(self):
        """The 2 corrections that the owner can make: the found name as the value, or no value."""
        for entry in ({"name": "FIRM G", "importkey_slug": "firm-g-found"}, {"name": "FIRM G"}):
            self.reset()
            self.log.clear()
            self.write_list([entry], [self.old_row("FIRM G", "firm-g-given", "firm-g-found")])
            self.site = {url_of("firm-g-found"): ik_page()}
            out, res = self.run_scan("--all")
            self.assertEqual(self.log, [url_of("firm-g-found")])
            self.assertEqual((res["FIRM G"]["found"], res["FIRM G"]["slug"]), (True, "firm-g-found"))
            self.assertNotIn("last_try", res["FIRM G"])
            self.assertEqual(self.md_parts()[2], "None.")


class CodeRules(unittest.TestCase):
    def test_one_fetch_call_and_one_host_in_the_scan(self):
        import re
        text = (REPO / "scan_suppliers.py").read_text()
        self.assertEqual(text.count("tracker.fetch("), 1)
        self.assertIn('tracker.fetch(f"https://importkey.com/i/{slug}", redirect=False)', text)
        self.assertEqual(sorted(set(re.findall(r"https?://([A-Za-z0-9.-]+)", text))), ["importkey.com"])
        self.assertNotIn("base[:34]", text)
        self.assertNotIn("co-ltd|", text)

    def test_poll_handler_passes_redirect_false(self):
        text = (REPO / "tracker.py").read_text()
        body = text.split("def h_importkey(", 1)[1].split("\ndef ", 1)[0]
        self.assertEqual(body.count("fetch("), 1)
        self.assertIn("r = fetch(url, redirect=False)", body)

    def test_real_directory_file_of_the_folder(self):
        folder = REPO / "data" / "directory"
        if not list(folder.glob("directory_*.jsonl.gz")):
            self.skipTest("no directory file in this folder")
        table = scan.load_directory(folder)
        self.assertGreater(len(table), 30000)
        self.assertEqual(table.get("AUGUST AMBER HK LIMITED"), "august-amber-hk-limited")
        self.assertEqual(scan.page_slug("August Amber (HK) Limited", "", "", table), ("august-amber-hk-limited", "directory"))
        for key, slug in list(table.items())[:2000]:
            self.assertEqual(scan.scheme_slug(key), slug)                                       # the scheme agrees with the directory


if __name__ == "__main__":
    unittest.main(verbosity=1)
