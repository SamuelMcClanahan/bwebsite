#!/usr/bin/env python3
"""BIOCORE game-piece tracker.

Polls public sources, stores what it sees, and reports what changed.
Uses only the Python standard library and the `curl` program.

Usage:
    python3 tracker.py                 # poll all sources, write data/REPORT.md
    python3 tracker.py --only id1,id2  # poll some sources only
    python3 tracker.py --list          # list the configured sources
    python3 tracker.py --report-only   # rebuild data/REPORT.md, no polling

Rules the tracker obeys:
  * It makes ordinary requests only. If a site answers with a bot challenge or
    a login wall, the tracker marks the source "blocked" and puts it in the
    manual checklist. It does not try to get around the block.
  * It waits between requests to the same host.
  * For each host (round 51): after HTTP 401, 403 or 429, a bot check page, a timeout, a reset or a cut answer
    the tracker makes no second try, and it makes no more request to that host in this run. The next scheduled run
    tries again. HTTP 404, 410 and 5xx answers and an answer with an empty body do not stop the host.
  * For www.firstinspires.org (round 42): 7 seconds or more between two requests, and one try
    for each request (also after HTTP 5xx). curl does not follow redirects for this
    host: the tracker follows one redirect, and only to the same host. The checks of the
    plan of round 40 (polls A to D) have a time limit of 90 seconds for one run.
  * For importkey.com: 3 seconds or more between two requests, and one try for each request
    (also after HTTP 5xx). The tracker follows no redirect for this host (round 56). An HTTP 3xx answer is a
    fault for that address. It is not a refusal. After 3 such answers in one run the tracker makes no more
    request to the host in that run.
  * For info.firstinspires.org (round 52, the blast watch): the tracker reads only an email address that is on the
    Team Blast archive page. First read: 1 email. Later polls: 2 new emails at most for each poll. No new email: no
    request. 7 seconds or more between two requests, one try, no redirect. It never requests a path that the
    robots.txt of the host disallows.
  * The watch rules of round 50 make no request. They read the answers that the tracker
    already has (3 ImportKey pages and the product data of am-5901). A line of the output
    that starts with "ALERT" is an important change. A line that starts with "NOTE" is
    information.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
STATE_DIR = DATA / "state"
SNAP_DIR = DATA / "snapshots"
EVENTS = DATA / "events.jsonl"
REPORT = DATA / "REPORT.md"
HEALTH = DATA / "health.json"
CONFIG = ROOT / "sources.json"

# The tracker tells each site that it is a script. It does not pretend to be a browser.
UA = "biocore-tracker/1.0 (automated hobby script; two polls per day)"
HOST_DELAY_S = 1.5          # minimum wait between two requests to one host
MIN_REQUEST_S = 12.0        # a request with a time limit (see first_fetch) is not made if less time than this is left
# A longer wait for the record site (many requests in a scan), and 7 seconds for the FIRST site (plan of round 40).
HOST_DELAYS = {"importkey.com": 3.0, "www.firstinspires.org": 7.0, "firstinspires.org": 7.0,
               "community.firstinspires.org": 7.0, "info.firstinspires.org": 7.0}
# The stop rule (round 51) is for each host: after HTTP 401, 403 or 429, a bot check page, a timeout, a reset or a
# cut answer, the tracker makes no second try and no more request to the host in this run. The next scheduled run
# tries again. HTTP 404, 410 and 5xx answers and an answer with an empty body are not a refusal: the host stays open.
# Hosts with strict rules: one try for each request (also after HTTP 5xx), and the tracker follows one redirect only.
STRICT_HOSTS = {"www.firstinspires.org", "firstinspires.org", "community.firstinspires.org", "info.firstinspires.org"}
# Hosts with one try for each request (also after HTTP 5xx).
# Each other host keeps its count of tries for HTTP 5xx and for an answer with an empty body.
ONE_TRY_HOSTS = {"importkey.com"}
# Hosts with no redirect (round 56). curl gets no -L, and the tracker does not request the redirect address: that
# address can be on a path that the robots.txt of the host disallows, or on a different host. An HTTP 3xx answer is a
# fault for the address ("redirect not followed"). It gets no second try. It is not a refusal: the host stays open.
# REDIRECT_STOP answers of this type in one run stop the host for the run (the stop rule).
NO_REDIRECT_HOSTS = {"importkey.com"}
REDIRECT_STOP = 3
REDIRECT_KEEP = 20          # records of HTTP 3xx answers that the state file of the ImportKey pages keeps (see h_importkey)
BLOCK_MARKERS = (
    "just a moment...", "verifying your connection", "cf-mitigated",
    "attention required! | cloudflare", "enable javascript and cookies to continue",
    "captcha", "access denied",
)
# A bot check page with HTTP 200 (see bot_check_page). A real small page can have the words "captcha" (a form with a
# check box) or "access denied" (a sentence) in its text: these 2 words count only in the title or in a heading of level 1.
# The hosts of STRICT_HOSTS and ONE_TRY_HOSTS get the wide test (the test of round 42): each text of BLOCK_MARKERS counts
# in each part of a small HTML page. For these hosts a wrong stop is better than one more request.
# Round 52: each white space sequence counts as one space ("Access" + line break + "Denied" is "access denied"). In the wide
# test the word "captcha" does not count in the value of a src or href attribute: the address of a reCAPTCHA or hCaptcha
# script alone is not a bot check. The word in the visible text, in the title, in a class or in an id counts.
# A value in quotes has no "<" and no ">" sign: a quote with no end takes no visible text out of the test (pass 2).
BOT_PAGE_MAX = 20000            # bytes. A larger answer is not a bot check page.
BOT_PAGE_TEXTS = tuple(m.encode() for m in BLOCK_MARKERS if m not in ("captcha", "access denied"))
BOT_TITLE_WORDS = (b"captcha", b"access denied")
BOT_TITLE_RX = re.compile(rb"<(title|h1)\b[^>]*>(.{0,300}?)</\1\s*>", re.S)
BOT_ADDRESS_RX = re.compile(rb"""(?<![\w-])(?:src|href)\s?=\s?(?:"[^"<>]*"|'[^'<>]*'|[^\s>]*)""")

_last_hit: dict[str, float] = {}
_new_used = [0.0]                       # seconds that the FIRST checks of round 42 used in this run (see first_fetch)
_host_stopped: dict[str, str] = {}      # host -> cause. The stop rule puts a host in here: no more request in this run.
_redirects: dict[str, int] = {}         # host of NO_REDIRECT_HOSTS -> count of HTTP 3xx answers in this run


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def no_answer(r, url: str) -> str:
    """The cause, if a request got no answer (timeout, reset) or the tracker did not make it (the stop rule for the host).
    Empty text if not.
    A handler that reads 2 or more addresses uses this: it must not report "ok" for an address that it did not read."""
    host = urllib.parse.urlsplit(url).netloc
    if r.status and host not in _host_stopped:
        return ""
    return (r.err or f"the run stopped for {host} ({_host_stopped.get(host, 'no answer')})")[:120]


# --------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------
class Fetched:
    def __init__(self, status: int, body: bytes, err: str = ""):
        self.status = status
        self.body = body
        self.err = err
        self.bot_check = False      # a small HTML page with a bot check and HTTP 200

    @property
    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")

    @property
    def blocked(self) -> bool:
        if self.bot_check:
            return True
        if self.status in (401, 403, 429, 503):
            head = self.text[:6000].lower()
            if self.status in (401, 403, 429) or any(m in head for m in BLOCK_MARKERS):
                return True
        return False

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300 and bool(self.body)


def bot_check_page(body: bytes, wide: bool = False) -> bool:
    """True if an answer with HTTP 200 is a small HTML page with a bot check.
    The answer must start with "<" and must have an <html> tag: a JSON answer or a text answer is not a bot check page,
    also if a text in it has these words. A text of a challenge page (BOT_PAGE_TEXTS) counts in each part of the page.
    The words "captcha" and "access denied" count only in the title or in a heading of level 1 (h1).
    wide: the test for the hosts of STRICT_HOSTS and ONE_TRY_HOSTS. The answer must have an <html> tag, and each text of
    BLOCK_MARKERS counts in each part of the answer (also "captcha" and "access denied" in a paragraph or in an attribute).
    The word "captcha" does not count in the value of a src or href attribute (the address of a script, an image or a link).
    Each white space sequence of the answer counts as one space (the 2 tests)."""
    if not body or len(body) >= BOT_PAGE_MAX:
        return False
    doc = re.sub(rb"\s+", b" ", body.lower())
    if wide:
        if b"<html" not in doc:
            return False
        return any(m.encode() in doc for m in BLOCK_MARKERS if m != "captcha") or b"captcha" in BOT_ADDRESS_RX.sub(b" ", doc)
    if doc.startswith(b"\xef\xbb\xbf"):
        doc = doc[3:]
    doc = doc.lstrip()
    if not doc.startswith(b"<") or b"<html" not in doc:
        return False
    if any(m in doc for m in BOT_PAGE_TEXTS):
        return True
    return any(w in m.group(2) for m in BOT_TITLE_RX.finditer(doc) for w in BOT_TITLE_WORDS)


def _curl(url: str, timeout: int, headers: dict | None, follow: bool) -> tuple[Fetched, str]:
    """One GET with curl. Returns the answer, and the redirect address that the server gave (only if follow is False)."""
    cmd = ["curl", "-sS", "-L", "--compressed", "-m", str(timeout), "-A", UA,
           "-H", "Accept-Language: en-US,en;q=0.9",
           "-w", "\n%{http_code}", url]
    if not follow:
        cmd.remove("-L")
        cmd[cmd.index("-w") + 1] = "\n%{redirect_url}\n%{http_code}"
    for k, v in (headers or {}).items():
        cmd[1:1] = ["-H", f"{k}: {v}"]
    target = ""
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout + 15)
        rc = getattr(p, "returncode", 0) or 0
        if rc:
            # curl stopped with an error (timeout, reset, cut answer). Each exit code that is not 0 is "no answer",
            # also if curl gives an HTTP status. The body can be a part of the page. Do not use it.
            return Fetched(0, b"", f"curl exit {rc}: " + p.stderr.decode(errors="replace").strip()[:260]), ""
        out = p.stdout
        idx = out.rfind(b"\n")
        code = int(out[idx + 1:] or b"0") if idx >= 0 else 0
        out = out[:idx] if idx >= 0 else b""
        if not follow:
            idx = out.rfind(b"\n")
            target = out[idx + 1:].decode("utf-8", "replace").strip() if idx >= 0 else ""
            out = out[:idx] if idx >= 0 else b""
        return Fetched(code, out, p.stderr.decode(errors="replace").strip()[:300]), target
    except Exception as e:  # timeout or curl missing
        return Fetched(0, b"", f"{type(e).__name__}: {e}"[:300]), ""


def fetch(url: str, timeout: int = 40, tries: int = 3, headers: dict | None = None, same_host: bool = False,
          deadline: float = 0, redirect: bool = True) -> Fetched:
    """Ordinary GET with curl. curl obeys the proxy settings of the machine.
    same_host: curl does not follow redirects. The function follows one redirect, and only to the same host (https).
    The hosts of STRICT_HOSTS always get same_host.
    The stop rule is for each host: after a refusal (HTTP 401, 403, 429, a bot check page) or no answer (timeout, reset,
    cut answer) the function makes no second try, and it makes no more request to the host in this run.
    tries: the count of tries for an answer that is not a refusal (HTTP 5xx, an empty body). The hosts of STRICT_HOSTS and
    ONE_TRY_HOSTS always get one try.
    deadline: a time (time.time()). The answer must be there before it. A redirect is not followed if too little time is left.
    redirect: False = the function follows no redirect (the blast watch: only an address that is on the archive page).
    The hosts of NO_REDIRECT_HOSTS always get redirect=False (round 56). For these hosts each HTTP 3xx answer has the
    error text "redirect not followed" and no body, and the answer number REDIRECT_STOP of one run stops the host."""
    host = urllib.parse.urlsplit(url).netloc
    if host in _host_stopped:
        return Fetched(0, b"", f"no request: the run stopped for {host} ({_host_stopped[host]})")
    strict = host in STRICT_HOSTS
    one_try = strict or host in ONE_TRY_HOSTS
    no_redirect = host in NO_REDIRECT_HOSTS
    if no_redirect:
        redirect = False
    if not redirect:
        same_host = True
    if strict:
        tries, same_host = 1, True      # one try, and no curl -L: each redirect step is a request that must wait
    elif one_try:
        tries = 1
    last = Fetched(0, b"", "not tried")
    attempt = hops = 0
    while attempt < tries:
        wait = HOST_DELAYS.get(host, HOST_DELAY_S) - (time.time() - _last_hit.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        if deadline:
            timeout = int(max(5, min(timeout, deadline - time.time())))
        last, target = _curl(url, timeout, headers, follow=not same_host)
        _last_hit[host] = time.time()
        if no_redirect and 300 <= last.status < 400:
            # No second try, and the body is not used. The address of the redirect is text of the server: only the
            # characters of an ordinary address stay, and the function does not parse it.
            _redirects[host] = _redirects.get(host, 0) + 1
            if _redirects[host] >= REDIRECT_STOP:
                _host_stopped[host] = f"{_redirects[host]} redirects in this run (HTTP {last.status})"
            return Fetched(last.status, b"", "redirect not followed (rule: no redirect for this host): "
                           + (re.sub(r"[^A-Za-z0-9:/?&=%._~-]", "", target)[:200] or "no address"))
        if same_host and last.status in (301, 302, 303, 307, 308):
            t = urllib.parse.urlsplit(urllib.parse.urljoin(url, target)) if target else None
            if not redirect:
                return Fetched(last.status, b"", "redirect not followed (rule: no redirect for this address): "
                               + (t.geturl()[:200] if t else "no address"))
            if t and not hops and t.scheme == "https" and t.netloc == host:
                if deadline and deadline - time.time() - HOST_DELAYS.get(host, HOST_DELAY_S) < MIN_REQUEST_S:
                    return Fetched(last.status, b"", "redirect not followed: the time limit of the run is used up")
                hops, url = 1, t.geturl()
                continue        # the second request waits for the host delay, as each request does
            return Fetched(last.status, b"", "redirect not followed (rule: one redirect, same host only): "
                           + (t.geturl()[:200] if t else "no address"))
        if last.status == 200 and bot_check_page(last.body, wide=one_try):
            last.bot_check = True
        if last.blocked or last.status == 0:    # the stop rule: a refusal or no answer. No second try.
            _host_stopped[host] = f"HTTP {last.status}" + (" bot check" if last.bot_check else "") if last.status \
                else f"no answer, timeout or reset: {last.err[:80]}"
            return last
        if last.ok or last.status == 404:
            return last
        attempt += 1
        if attempt < tries or not one_try:
            time.sleep(3 * attempt)
    return last


# --------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------
class _TextExtractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "template"}
    BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6",
             "section", "article", "td", "th", "option", "dd", "dt", "title"}

    def __init__(self, keep_attrs: bool):
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip = 0
        self.keep_attrs = keep_attrs

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        if tag in self.BLOCK:
            self.out.append("\n")
        if self.keep_attrs and not self.skip:
            a = dict(attrs)
            if tag == "img" and (a.get("src") or a.get("data-src")):
                self.out.append(f"\n[img] {a.get('src') or a.get('data-src')} {a.get('alt') or ''}\n")
            if tag == "a" and re.search(r"\.(pdf|zip|step|stp|dwg|dxf|xlsx|docx|png|jpg)(\?|$)|blob\.core\.windows\.net|youtu\.?be",
                                        a.get("href") or "", re.I):
                self.out.append(f"\n[link] {a['href']} ")
            if tag == "meta" and a.get("content") and (a.get("property") or a.get("name") or a.get("itemprop")):
                key = a.get("property") or a.get("name") or a.get("itemprop")
                self.out.append(f"\n[meta {key}] {a['content']}\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        if tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def html_to_lines(doc: str, keep_attrs: bool = True) -> list[str]:
    """Visible text of a page as clean lines. Also keeps JSON-LD blocks."""
    lines: list[str] = []
    for m in re.finditer(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', doc, re.S | re.I):
        j = re.sub(r"\s+", " ", m.group(1)).strip()
        # the shop writes a new "priceValidUntil" date each day: this is not a change of the page
        j = re.sub(r'"priceValidUntil":\s*"[^"]*"', '"priceValidUntil": "(date)"', j)
        lines.append("[json-ld] " + j)
    p = _TextExtractor(keep_attrs)
    try:
        p.feed(doc)
    except Exception:
        pass
    for raw in "".join(p.out).split("\n"):
        s = re.sub(r"\s+", " ", raw).strip()
        if s.startswith("[link] //pinterest.com/pin/create/"):
            continue        # a share button that the shop does not show on each load
        if s:
            lines.append(s)
    return lines


def strip_tags(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8", "replace")).hexdigest()[:16]


VALUE_MAX = 200                 # characters of one value (a name, a title, a bill number) in a line that the tracker prints
LINE_MAX = 1000                 # characters of one line that starts with ALERT or NOTE
LONG_NUMBER = "number too long"


def as_text(v) -> str:
    """A value as text. An integer with more digits than the text conversion accepts (4,300) gives a fixed text, not an exception."""
    try:
        return str(v)
    except ValueError:
        return LONG_NUMBER


def cut(v, n: int = VALUE_MAX) -> str:
    """A value as text of n characters at most. A longer text ends with "..."."""
    t = as_text(v)
    return t if len(t) <= n else t[:max(0, n - 3)] + "..."


def score_text(text: str, cfg: dict) -> tuple[int, list[str]]:
    """Sum the weights of the watch words found in the text."""
    low = text.lower()
    total, hits = 0, []
    for word, weight in cfg.get("keywords", {}).items():
        w = word.lower()
        found = re.search(w[3:], low) if w.startswith("re:") else (w in low)
        if found:
            total += weight
            hits.append(word)
    return total, hits


# --------------------------------------------------------------------------
# State and events
# --------------------------------------------------------------------------
def load_state(sid: str) -> dict:
    f = STATE_DIR / f"{sid}.json"
    if f.exists():
        try:
            return json.loads(f.read_text())
        except Exception:
            return {}
    return {}


def save_state(sid: str, st: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    (STATE_DIR / f"{sid}.json").write_text(json.dumps(st, indent=1, sort_keys=True))


class Run:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.ts = now()
        self.events: list[dict] = []
        self.health: dict[str, dict] = {}
        _new_used[0] = 0.0      # the time limit of the FIRST checks of round 42 is for one run

    def emit(self, src: dict, kind: str, title: str, url: str = "", detail: str = "",
             baseline: bool = False, bonus: int = 0, cap: int | None = None) -> None:
        """cap: the highest score that the event can get (for an event that must stay below the alert score)."""
        score, hits = score_text(f"{title}\n{detail}\n{url}", self.cfg)
        score += bonus + int(src.get("weight", 0))
        if cap is not None:
            score = min(score, cap)
        self.events.append({
            "ts": self.ts, "source": src["id"], "kind": kind, "title": title[:300],
            "url": url, "detail": detail[:1500], "score": score, "hits": hits,
            "baseline": baseline,
        })

    def flag(self, src: dict, level: str, kind: str, title: str, url: str = "", detail: str = "",
             baseline: bool = False) -> None:
        """Round 50: one output line that starts with ALERT or NOTE, and one event.
        An ALERT event goes in the alert list of the report. A NOTE event stays below the alert score.
        The line has LINE_MAX characters at most. The detail of the event has the long text."""
        if level == "ALERT":
            self.emit(src, kind, title, url, detail, baseline=baseline, bonus=high_bonus(self))
        else:
            self.emit(src, kind, title, url, detail, baseline=baseline, cap=int(self.cfg.get("alert_score", 40)) - 1)
        print(cut(f"{level} {title}", LINE_MAX), flush=True)

    def set_health(self, src: dict, status: str, note: str = "") -> None:
        self.health[src["id"]] = {"status": status, "note": note[:300], "ts": self.ts,
                                  "url": src.get("url") or src.get("manual_url", ""),
                                  "name": src.get("name", src["id"]),
                                  "manual_steps": src.get("manual_steps", "")}


# --------------------------------------------------------------------------
# Source handlers. Each one returns nothing and reports through `run`.
# --------------------------------------------------------------------------
def h_page(src: dict, run: Run, r: Fetched | None = None) -> bool | None:
    """A web page. Reports the lines that are new since the last poll.
    r: an answer that the caller already has. Returns True if the page was read.
    blast_watch (round 52): the page is the Team Blast archive. blast_watch() reads the new emails that the page links."""
    r = r or fetch(src["url"])
    if r.blocked:
        return run.set_health(src, "blocked", f"HTTP {r.status} (bot check or login wall)")
    if not r.ok:
        return run.set_health(src, "error", f"HTTP {r.status} {r.err}")
    lines = html_to_lines(r.text) if "<" in r.text[:2000] else r.text.splitlines()
    inc, exc = src.get("include_regex"), src.get("exclude_regex")
    if inc:
        lines = [l for l in lines if re.search(inc, l, re.I)]
    if exc:
        lines = [l for l in lines if not re.search(exc, l, re.I)]
    st = load_state(src["id"])
    old = set(st.get("line_hashes", []))
    hashes = [sha(l) for l in lines]
    first = "line_hashes" not in st
    new_lines = [l for l, h in zip(lines, hashes) if h not in old]
    gone = len(old - set(hashes))
    if first or new_lines or gone:
        d = SNAP_DIR / src["id"]
        d.mkdir(parents=True, exist_ok=True)
        (d / (run.ts.replace(":", "") + ".txt")).write_text("\n".join(lines))
    if first:
        run.emit(src, "baseline", f"First snapshot of {src.get('name', src['id'])} ({len(lines)} lines)",
                 src["url"], "\n".join(l for l in lines if score_text(l, run.cfg)[0] > 0)[:1500],
                 baseline=True)
    elif new_lines or gone:
        run.emit(src, "page_changed",
                 f"{src.get('name', src['id'])}: {len(new_lines)} new lines, {gone} removed",
                 src["url"], "\n".join(new_lines[:40]), bonus=int(src.get("change_bonus", 5)))
    # Named fields (for example the listing weight) are tracked one by one.
    fields = st.get("fields", {})
    for name, rx in (src.get("extract") or {}).items():
        m = re.search(rx, r.text, re.I | re.S)
        val = strip_tags(m.group(1) if m and m.groups() else (m.group(0) if m else ""))[:300]
        if name in fields and fields[name] != val:
            run.emit(src, "field_changed", f"{src.get('name', src['id'])}: field '{name}' changed",
                     src["url"], f"old: {fields[name]}\nnew: {val}", bonus=40)
        fields[name] = val
    st.update({"line_hashes": hashes, "fields": fields, "last_ok": run.ts})
    save_state(src["id"], st)
    run.set_health(src, "ok", f"{len(lines)} lines")
    if src.get("blast_watch"):      # round 52: the email links of the same answer. No second request for the page.
        try:
            status, note = blast_watch(src, run, r.text)
        except Exception as e:      # a fault of the blast watch must not stop the page check
            status, note = "error", f"BLAST WATCH FAULT: {type(e).__name__}: {e}"[:200]
        run.set_health(src, status, f"{len(lines)} lines; {note}")
    return True


def h_discourse_search(src: dict, run: Run) -> None:
    """Removed on 2026-12-09 (round 21). The robots.txt of Chief Delphi has "Disallow: /search" for all user agents.
    The tracker must not call /search or /search.json. Use `discourse_topic` and `discourse_latest` sources only."""
    run.set_health(src, "error", "not used: robots.txt of the forum disallows /search")


def h_onshape(src: dict, run: Run) -> None:
    """Public document search of Onshape (GET only). FIRST makes its field model there some days before kickoff
    and makes it public on kickoff day. Reports documents of an official owner that were not seen before."""
    st = load_state(src["id"])
    seen = set(st.get("seen", []))
    first = "seen" not in st
    owner_re = src.get("owner_regex", r"^FIRST\b|FIRST @ PTC|AndyMark")
    n = 0
    lost: list[str] = []            # search terms with no usable answer
    for term in src["terms"]:
        url = "https://cad.onshape.com/api/v6/documents?q=" + urllib.parse.quote(term) + "&filter=4&limit=20"
        r = fetch(url, tries=1, headers={"Accept": "application/json"})
        if r.blocked or r.status in (401, 403):
            return run.set_health(src, "blocked", f"HTTP {r.status} (the search needs the session's Onshape access)")
        if not r.ok:
            lost.append(f"term {term!r}: " + (no_answer(r, url) or f"HTTP {r.status}"))
            continue
        try:
            items = json.loads(r.text).get("items", [])
        except ValueError:
            lost.append(f"term {term!r}: no JSON")
            continue
        for it in items:
            did, owner = it.get("id", ""), (it.get("owner") or {}).get("name", "")
            if not did or did in seen:
                continue
            seen.add(did)
            official = bool(re.search(owner_re, owner, re.I))
            if official or not first:
                n += 1
                run.emit(src, "onshape_document", f"Onshape public document: {it.get('name')} (owner: {owner}, created {str(it.get('createdAt'))[:10]})",
                         f"https://cad.onshape.com/documents/{did}", f"search term: {term}\nofficial owner: {official}",
                         baseline=first and not official, bonus=70 if official else 4)
    st["seen"] = sorted(seen)
    save_state(src["id"], st)
    if lost:        # the health state is not "ok" if the tracker did not read each search term
        return run.set_health(src, "error", f"{len(lost)} of {len(src['terms'])} search terms not read ({'; '.join(lost[:2])}); {n} new documents")
    run.set_health(src, "ok", f"{n} new documents")


def h_head(src: dict, run: Run) -> None:
    """Public file URLs that do not exist yet (HTTP 404). One HEAD request for each URL in the active period.
    Reports the first time a file is there, and each new Last-Modified time. For a small ZIP file it reads the
    list of file names (the names are readable when the content is encrypted). It never tries a password.
    The stop rule (round 52): the handler makes no request to a host that the stop rule stopped. After HTTP 401, 403 or 429,
    a timeout, a reset or a curl exit code other than 0 it stops the host: no more request to the host in this run, and
    the health is "blocked" (401, 403, 429) or "error". HTTP 404 is the normal answer (the file does not exist yet): it
    does not stop the host. The download of a small ZIP file obeys the same rule."""
    import tempfile
    import zipfile
    today = now()[:10]
    if today < src.get("active_from", "0000-00-00") or today > src.get("active_to", "9999-99-99"):
        return run.set_health(src, "ok", f"not active (active {src.get('active_from', '')} to {src.get('active_to', '')})")
    st = load_state(src["id"])
    seen = st.setdefault("urls", {})
    n_there = n_read = 0
    lost: list[str] = []            # addresses with no answer, or with no request (the stop rule)
    refused = False                 # HTTP 401, 403 or 429

    def pause(host: str) -> None:
        wait = HOST_DELAYS.get(host, HOST_DELAY_S) - (time.time() - _last_hit.get(host, 0))
        if wait > 0:
            time.sleep(wait)

    def stop(host: str, cause: str, name: str) -> None:
        nonlocal refused
        _host_stopped[host] = cause
        refused = refused or cause in ("HTTP 401", "HTTP 403", "HTTP 429")
        lost.append(f"{name}: {cause}")

    for url in src["urls"]:
        host = urllib.parse.urlsplit(url).netloc
        name = url.rsplit("/", 1)[-1][:80]
        if host in _host_stopped:           # a different source stopped the host. A refusal ("HTTP 403") gives "blocked" here also.
            refused = refused or _host_stopped[host].startswith("HTTP ")
            lost.append(f"{name}: no request: the run stopped for {host} ({_host_stopped[host]})")
            continue
        pause(host)
        cause = ""
        try:
            p = subprocess.run(["curl", "-sS", "-I", "-L", "-m", "30", "-A", UA, url], capture_output=True, timeout=45)
            head = p.stdout.decode(errors="replace")
            rc = getattr(p, "returncode", 0) or 0
            if rc:
                cause = f"no answer, timeout or reset: curl exit {rc}"
        except Exception as e:
            head, cause = "", f"no answer, timeout or reset: {type(e).__name__}"
        _last_hit[host] = time.time()
        codes = re.findall(r"^HTTP/\S+ (\d{3})", head, re.M)
        code = int(codes[-1]) if codes else 0
        if not cause and code in (401, 403, 429):
            cause = f"HTTP {code}"
        if cause:               # the stop rule: no second try, and the stored state of the address stays
            stop(host, cause, name)
            continue
        n_read += 1
        size = (re.findall(r"(?im)^content-length:\s*(\d+)", head) or ["?"])[-1]
        modified = (re.findall(r"(?im)^last-modified:\s*(.+?)\s*$", head) or [""])[-1]
        old = seen.get(url, {})
        if code == 200:
            n_there += 1
            if old.get("code") != 200 or old.get("modified") != modified:
                detail = f"size: {size} bytes\nLast-Modified: {modified}\nstatus before: {old.get('code', 'not read')}"
                if url.lower().endswith(".zip") and size.isdigit() and int(size) <= 5_000_000:
                    with tempfile.TemporaryDirectory() as tmp:      # the file is not kept
                        z = Path(tmp) / "f.zip"
                        pause(host)
                        try:
                            p = subprocess.run(["curl", "-sS", "-L", "-m", "120", "-A", UA, "-o", str(z), "-w", "%{http_code}", url],
                                               capture_output=True, timeout=140)
                            rc, got = getattr(p, "returncode", 0) or 0, p.stdout.decode(errors="replace").strip()[-3:]
                            cause = f"no answer, timeout or reset: curl exit {rc}" if rc else f"HTTP {got}" if got in ("401", "403", "429") else ""
                        except Exception as e:
                            cause = f"no answer, timeout or reset: {type(e).__name__}"
                        _last_hit[host] = time.time()
                        if cause:
                            stop(host, cause, name + " (download)")
                            detail += f"\nthe tracker did not read the file list: {cause}"
                        else:
                            try:
                                names = [f"{i.filename} ({i.file_size:,} bytes, {i.date_time[0]}-{i.date_time[1]:02d}-{i.date_time[2]:02d})"
                                         for i in zipfile.ZipFile(z).infolist()]
                                detail += "\nfiles in the ZIP (names only; no password was tried):\n" + "\n".join(names[:40])
                            except Exception as e:
                                detail += f"\nthe file list was not readable: {type(e).__name__}"
                run.emit(src, "file_posted", f"FIRST file is public: {url.rsplit('/', 1)[-1]} ({size} bytes, {modified})", url, detail,
                         bonus=int(src.get("change_bonus", 70)))
        seen[url] = {"code": code, "size": size, "modified": modified, "ts": run.ts}
    save_state(src["id"], st)
    if lost:
        return run.set_health(src, "blocked" if refused else "error",
                              f"{n_read} of {len(src['urls'])} URLs read, {n_there} exist; {len(lost)} not read ({lost[0]}); "
                              "no more request to the host in this run")
    run.set_health(src, "ok", f"{len(src['urls'])} URLs, {n_there} exist")


def h_discourse_topic(src: dict, run: Run) -> None:
    """One Discourse topic. Reads each new post in full and scores it."""
    base = src["base"].rstrip("/")
    tid = src["topic_id"]
    r = fetch(f"{base}/t/{tid}.json")
    if r.blocked:
        return run.set_health(src, "blocked", f"HTTP {r.status}")
    if not r.ok:
        return run.set_health(src, "error", f"HTTP {r.status} {r.err}")
    d = json.loads(r.text)
    stream = d.get("post_stream", {}).get("stream", [])
    st = load_state(src["id"])
    first = "seen" not in st
    seen = set(st.get("seen", []))
    todo = [i for i in stream if i not in seen]
    max_fetch = int(src.get("max_posts_per_run", 400))
    todo = todo[-max_fetch:] if first else todo[:max_fetch]
    min_score = int(src.get("min_score", 8))
    title = d.get("title", str(tid))
    got = 0
    lost = ""           # the cause, if a request for posts got no answer, or the stop rule gave no request
    for i in range(0, len(todo), 20):
        chunk = todo[i:i + 20]
        q = "&".join(f"post_ids[]={x}" for x in chunk)
        rr = fetch(f"{base}/t/{tid}/posts.json?{q}")
        if not rr.ok:
            lost = no_answer(rr, base)
            break
        for p in json.loads(rr.text).get("post_stream", {}).get("posts", []):
            seen.add(p["id"])
            got += 1
            body = strip_tags(p.get("cooked", ""))
            links = " ".join(re.findall(r'href="([^"]+)"', p.get("cooked", "")))
            sc, _ = score_text(body + " " + links, run.cfg)
            if sc >= min_score:
                run.emit(src, "forum_post",
                         f"{title} #{p.get('post_number')} (by {p.get('username')}, {p.get('created_at', '')[:10]})",
                         f"{base}/t/{tid}/{p.get('post_number')}", body + (" LINKS: " + links if links else ""),
                         baseline=first)
    if first:
        seen.update(stream)   # older posts than max_fetch are not read on the first run
    if got and not first:
        run.emit(src, "topic_activity", f"{title}: {got} new posts", f"{base}/t/{tid}", "", bonus=0)
    st.update({"seen": sorted(seen), "posts_count": d.get("posts_count"), "last_ok": run.ts})
    save_state(src["id"], st)
    if lost:
        return run.set_health(src, "error", f"{got} of {len(todo)} new posts read, then no answer ({lost}); topic has {d.get('posts_count')}")
    run.set_health(src, "ok", f"{got} new posts read, topic has {d.get('posts_count')}")


def h_discourse_latest(src: dict, run: Run) -> None:
    """New topics on a Discourse forum (the newest-topics list and category lists)."""
    base = src["base"].rstrip("/")
    st = load_state(src["id"])
    first = "seen" not in st
    seen = set(st.get("seen", []))
    n = 0
    paths = src.get("paths", ["/latest.json?order=created"])
    lost: list[str] = []            # lists with no answer, or with no request (the stop rule)
    for path in paths:
        r = fetch(base + path)
        if r.blocked:
            return run.set_health(src, "blocked", f"HTTP {r.status}")
        if not r.ok:
            if no_answer(r, base):
                lost.append(f"{path}: {no_answer(r, base)}")
            continue
        for t in json.loads(r.text).get("topic_list", {}).get("topics", []):
            if t["id"] in seen:
                continue
            seen.add(t["id"])
            n += 1
            run.emit(src, "forum_topic", f"New topic: {t.get('title')} ({t.get('created_at', '')[:10]})",
                     f"{base}/t/{t['id']}", t.get("excerpt") or "", baseline=first,
                     bonus=int(src.get("topic_bonus", 0)))
    st.update({"seen": sorted(seen)[-20000:], "last_ok": run.ts})
    save_state(src["id"], st)
    if lost:
        return run.set_health(src, "error", f"{len(lost)} of {len(paths)} lists not read ({lost[0]}); {n} new topics")
    run.set_health(src, "ok", f"{n} new topics")


def _feed_items(xml_text: str) -> list[dict]:
    items = []
    root = ET.fromstring(xml_text)
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        if tag not in ("item", "entry"):
            continue
        rec = {"id": "", "title": "", "link": "", "date": "", "summary": ""}
        for c in el:
            ct = c.tag.split("}")[-1]
            if ct in ("guid", "id", "videoId") and not rec["id"]:
                rec["id"] = (c.text or "").strip()
            elif ct == "title":
                rec["title"] = (c.text or "").strip()
            elif ct == "link":
                rec["link"] = c.attrib.get("href") or (c.text or "").strip() or rec["link"]
            elif ct in ("pubDate", "published", "updated", "date") and not rec["date"]:
                rec["date"] = (c.text or "").strip()
            elif ct in ("description", "summary", "content", "encoded"):
                rec["summary"] = strip_tags(c.text or "")[:1200]
            elif ct == "group":      # YouTube media:group
                for g in c:
                    if g.tag.split("}")[-1] == "description":
                        rec["summary"] = (g.text or "")[:1200]
        rec["id"] = rec["id"] or rec["link"] or sha(rec["title"])
        items.append(rec)
    return items


def h_feed(src: dict, run: Run) -> None:
    """An RSS or Atom feed (blogs, YouTube channels and playlists)."""
    r = fetch(src["url"])
    if r.blocked:
        return run.set_health(src, "blocked", f"HTTP {r.status}")
    if not r.ok:
        return run.set_health(src, "error", f"HTTP {r.status} {r.err}")
    try:
        items = _feed_items(r.text)
    except ET.ParseError as e:
        return run.set_health(src, "error", f"feed parse error: {e}")
    st = load_state(src["id"])
    first = "seen" not in st
    seen = set(st.get("seen", []))
    n = 0
    for it in items:
        if it["id"] in seen:
            continue
        seen.add(it["id"])
        n += 1
        run.emit(src, "feed_item", f"{src.get('name', src['id'])}: {it['title']} ({it['date'][:16]})",
                 it["link"], it["summary"], baseline=first, bonus=int(src.get("item_bonus", 3)))
    st.update({"seen": sorted(seen)[-5000:], "last_ok": run.ts})
    save_state(src["id"], st)
    run.set_health(src, "ok", f"{len(items)} items, {n} new")


def h_sitemap(src: dict, run: Run) -> None:
    """A sitemap. Reports URLs that are new. Follows a sitemap index one level down."""
    todo, urls, pages = [src["url"]], set(), 0
    limit = int(src.get("max_sitemaps", 60))
    child_rx = src.get("child_regex")
    lost: list[str] = []            # child sitemaps with no answer, or with no request (the stop rule)
    while todo and pages < limit:
        u = todo.pop(0)
        r = fetch(u)
        if r.blocked:
            return run.set_health(src, "blocked", f"HTTP {r.status} on {u}")
        if not r.ok:
            if u == src["url"]:
                return run.set_health(src, "error", f"HTTP {r.status} {r.err}")
            if no_answer(r, u):
                lost.append(f"{u[:80]}: {no_answer(r, u)}")
            continue
        pages += 1
        locs = [html.unescape(x.strip()) for x in re.findall(r"<loc>\s*(.*?)\s*</loc>", r.text, re.S)]
        if "<sitemapindex" in r.text:
            todo += [l for l in locs if not child_rx or re.search(child_rx, l, re.I)]
        else:
            urls.update(locs)
    st = load_state(src["id"])
    first = "urls" not in st
    old = set(st.get("urls", []))
    new = sorted(urls - old)
    flag = src.get("flag_regex")
    if first:
        hot = [u for u in sorted(urls) if flag and re.search(flag, u, re.I)]
        run.emit(src, "baseline", f"First read of {src.get('name', src['id'])}: {len(urls)} URLs, {len(hot)} match the watch pattern",
                 src["url"], "\n".join(hot[:60]), baseline=True)
    else:
        for u in new[:200]:
            hot = bool(flag and re.search(flag, u, re.I))
            run.emit(src, "new_url", f"New URL in {src.get('name', src['id'])}: {u}", u, "",
                     bonus=30 if hot else 4)
    if urls:
        st.update({"urls": sorted(urls | old), "last_ok": run.ts})
        save_state(src["id"], st)
    if lost:
        return run.set_health(src, "error", f"{len(lost)} child sitemaps not read ({lost[0]}); {len(urls)} URLs, {0 if first else len(new)} new")
    run.set_health(src, "ok", f"{len(urls)} URLs, {0 if first else len(new)} new")


def _flatten(obj, ignore: set, path: str = "") -> dict:
    """{"a": {"b": [1, 2]}} becomes {"a.b[0]": 1, "a.b[1]": 2}. Keys in `ignore` are dropped."""
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k not in ignore:
                out.update(_flatten(v, ignore, f"{path}.{k}" if path else k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out.update(_flatten(v, ignore, f"{path}[{i}]"))
    else:
        out[path] = obj
    return out


def _diff_flat(old: dict, new: dict) -> list[str]:
    lines = []
    for k in sorted(set(old) | set(new)):
        if old.get(k) != new.get(k):
            if k not in old:
                lines.append(f"+ {k} = {str(new[k])[:300]}")
            elif k not in new:
                lines.append(f"- {k} (was {str(old[k])[:300]})")
            else:
                lines.append(f"~ {k}: {str(old[k])[:300]}  ->  {str(new[k])[:300]}")
    return lines

# --------------------------------------------------------------------------
# Round 50, product rule: the typed weight of the product am-5901.
# product_check() gets the stored product data and the new product data. It makes no request and writes no file.
# --------------------------------------------------------------------------
PLACEHOLDER_GRAMS = (453139,)       # 999 lb. The shop shows this value when no weight is typed.
PADDING_FACTOR = 1.48               # GUESS: listing weight of the 2026 piece / true mass of the 2026 piece
GRAMS_FOR_1_LB = 453.59237
ODD_WEIGHT_G = 100000               # a value above 100 kg is not a weight of this product: it can be a second placeholder
ODD_WEIGHT_LB = 100                 # a full number of pounds from this value up can be a second placeholder
TITLE_COUNT_MAX = 999               # a number above this at the start of a variant title is not a count (example: a year)
MAX_DIGITS = 12                     # a number of a page or of the product data has 1 to 12 digits. A longer value is not read as a number.
VARIANT_TEXT = ("title", "option1", "option2", "option3")
COUNT_TITLE_RX = re.compile(r"\s*(\d+)(?![\d/.,])\b")      # "10 (Qty in Kit of Parts)". Not "1/5 of Full Field".
# "10 scoring elements", "42 BIOCORE game pieces". Not a year ("2027 Scoring Elements") and not a part of a number or a date.
COUNT_TEXT_RX = re.compile(r"(?<![\d,./$-])\b(\d{1,3})\s+(?:[A-Za-z™®-]+\s+){0,2}?(?:scoring\s+elements?|game\s+pieces?|pieces|balls)\b", re.I)


def title_count(title) -> int | None:
    """The count of pieces at the start of a variant title (1 to TITLE_COUNT_MAX), or None."""
    m = COUNT_TITLE_RX.match(as_text(title or ""))
    return int(m.group(1)) if m and len(m.group(1)) <= MAX_DIGITS and 0 < int(m.group(1)) <= TITLE_COUNT_MAX else None


def to_number(v):
    """A number from a number or from a text of digits ("4990", "4990.5"). None for each other value.
    A number with more than MAX_DIGITS digits before the decimal point is not read as a number: None.
    (The JSON reader accepts an integer of 4,300 digits. Such a value must not give an exception.)"""
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v if -10 ** MAX_DIGITS < v < 10 ** MAX_DIGITS else None       # no float conversion: a long integer has no float value
    if isinstance(v, float):
        return v if math.isfinite(v) and abs(v) < 10 ** MAX_DIGITS else None
    if isinstance(v, str) and re.fullmatch(r"\s*\d{1,12}(?:\.\d{1,6})?\s*", v):
        f = float(v)
        return int(f) if f == int(f) else f
    return None


def grams_text(g) -> str:
    """A weight value as text for a line: "none", "4990 g". An integer that to_number() does not read (more than MAX_DIGITS
    digits) gets a short text, not all its digits. A value that is a long text is cut (60 characters)."""
    if g is None:
        return "none"
    if isinstance(g, int) and not isinstance(g, bool) and to_number(g) is None:
        return f"a number of more than {MAX_DIGITS} digits"
    return f"{cut(g, 60)} g"


def is_placeholder(grams) -> bool:
    g = to_number(grams)
    return g is not None and any(abs(g - p) <= 1 for p in PLACEHOLDER_GRAMS)


def odd_weight(grams) -> str:
    """The cause, if a weight value can be a second placeholder and not a typed weight. Empty text if not."""
    g = to_number(grams)
    if g is None:
        return ""
    lb = round(g / GRAMS_FOR_1_LB)
    if lb >= ODD_WEIGHT_LB and abs(g - lb * GRAMS_FOR_1_LB) <= 1:
        return f"the value is a full number of pounds ({lb} lb)"
    if g > ODD_WEIGHT_G:
        return f"the value is more than {ODD_WEIGHT_G // 1000} kg"
    return ""


def product_parts(flat: dict) -> dict:
    """The watched parts of the stored product data (the flat form of h_json):
    variants by variant id (by sku if the id is absent), option texts, image addresses, description.
    An integer that has no text form (more than 4,300 digits) becomes the text LONG_NUMBER. The weight value "grams" stays
    as it is: grams_text() and to_number() read it."""
    variants: dict[str, dict] = {}
    options: dict[int, dict] = {}
    images: dict[int, dict] = {}

    def clean(v):
        return as_text(v) if isinstance(v, int) and not isinstance(v, bool) and v.bit_length() > 10000 else v

    for k, v in (flat if isinstance(flat, dict) else {}).items():
        m = re.match(r"product\.variants\[(\d{1,9})\]\.([a-z_0-9]+)$", k)
        if m:
            variants.setdefault(m.group(1), {})[m.group(2)] = v if m.group(2) == "grams" else clean(v)
            continue
        m = re.match(r"product\.options\[(\d{1,9})\]\.(name|values\[\d{1,9}\])$", k)
        if m:
            options.setdefault(int(m.group(1)), {})[m.group(2)] = clean(v)
            continue
        m = re.match(r"product\.images\[(\d{1,9})\]\.(id|src)$", k)
        if m:
            images.setdefault(int(m.group(1)), {})[m.group(2)] = clean(v)
    by_id = {}
    for idx, v in sorted(variants.items(), key=lambda kv: int(kv[0])):
        if to_number(v.get("grams")) is not None:
            v["grams"] = to_number(v["grams"])          # the text "4990" is the number 4990
        elif v.get("grams") is None and to_number(v.get("weight")) is not None:
            unit = {"g": 1, "kg": 1000, "lb": GRAMS_FOR_1_LB, "oz": 28.349523}.get(str(v.get("weight_unit")), None)
            if unit:
                v["grams"] = round(to_number(v["weight"]) * unit)
        by_id[as_text(v.get("id") or v.get("sku") or f"index {idx}")] = v
    opt = [f"{as_text(o.get('name'))}: " + " / ".join(as_text(o[k]) for k in sorted(o, key=lambda x: (len(x), x)) if k != "name")
           for _, o in sorted(options.items())]
    return {"variants": by_id, "options": opt, "images": [as_text(i.get("src") or i.get("id")) for _, i in sorted(images.items())],
            "body": as_text((flat if isinstance(flat, dict) else {}).get("product.body_html") or "")}


def weight_text(grams, title, body: str) -> str:
    """The text for a typed weight: kg, the reading with the padding factor, and the mass for each piece if a count is known.
    Empty text if the value is not a number that to_number() reads."""
    grams = to_number(grams)
    if grams is None:
        return ""
    kg = grams / 1000
    t = (f"The weight is {kg:.2f} kg; the listing weight of the 2026 piece had a padding factor of approximately {PADDING_FACTOR:g} (GUESS): "
         f"the true mass can be approximately {kg / PADDING_FACTOR:.2f} kg.")
    n = title_count(title)
    if n:
        t += (f" The variant title names {n} pieces: {grams / n:.0f} g for each piece from the listing weight, "
              f"approximately {grams / n / PADDING_FACTOR:.0f} g for each piece with the padding factor (GUESS).")
    else:
        counts = list(dict.fromkeys(int(c) for c in COUNT_TEXT_RX.findall(body or "") if int(c) > 0))[:3]
        for c in counts:
            t += (f" The description names {c} pieces. If this variant has {c} pieces: {grams / c:.0f} g for each piece from the "
                  f"listing weight, approximately {grams / c / PADDING_FACTOR:.0f} g for each piece with the padding factor (GUESS).")
    if abs(grams - GRAMS_FOR_1_LB) <= 1:
        t += " A weight of 1 lb can be a default value of the shop."
    return t


def product_check(old_flat: dict, new_flat: dict, name: str = "am-5901") -> list[dict]:
    """Round 50, product rule. Compares two reads of the product data. Returns a list of {level, kind, title, detail}.
    ALERT: a variant gets a weight that is not the placeholder; a barcode appears; a variant title, an option or an
    image changes; the count of images changes; a variant is new or gone. No change gives an empty list.
    One change gives one line: a change of the title and of the option texts of one variant is one ALERT.
    New data with no variant gives one ALERT (the caller keeps the stored data, see h_json)."""
    old, new = product_parts(old_flat), product_parts(new_flat)
    out = []

    def add(level, kind, text):
        out.append({"level": level, "kind": kind, "title": f"product watch {name}: {text}", "detail": text})

    if not new["variants"]:
        if old["variants"]:
            add("ALERT", "product_no_data", f"the answer has no product data (no variant). The stored data has {len(old['variants'])} variants "
                f"and {len(old['images'])} {'image' if len(old['images']) == 1 else 'images'}. The tracker makes no comparison.")
        return out
    if not old["variants"]:
        add("NOTE", "product_first_data", f"the answer has {len(new['variants'])} variants. The stored data has no variant: no comparison.")
        return out

    used: set[str] = set()

    def stored(vid: str, v: dict):
        """The stored variant of a new variant: the same id, or the same sku if one of the 2 reads has no id."""
        if vid in old["variants"] and vid not in used:
            return vid
        for ovid, o in old["variants"].items():
            if ovid not in used and v.get("sku") and o.get("sku") == v.get("sku") and (o.get("id") is None or v.get("id") is None):
                return ovid
        return None

    text_lines = []         # index in `out` of the first ALERT for a title or option change of a variant
    for vid, v in new["variants"].items():
        label = f"variant {cut(v.get('sku') or vid, 80)} ('{cut(v.get('title'), 120)}')"
        ovid = stored(vid, v)
        g = v.get("grams")
        num = to_number(g) is not None
        typed = num and g > 0 and not is_placeholder(g)
        if ovid is None:
            add("ALERT", "product_variant", f"new {label}. Weight: " + grams_text(g) + (" (placeholder)." if is_placeholder(g) else ".")
                + (f" The value can be a second placeholder: {odd_weight(g)}." if typed and odd_weight(g) else
                   " " + weight_text(g, v.get("title"), new["body"]) if typed else "")
                + (f" Barcode: {cut(v.get('barcode'), 80)}." if v.get("barcode") else ""))
            continue
        used.add(ovid)
        o = old["variants"][ovid]
        og = o.get("grams")
        if g != og:
            was = grams_text(og) + (" (placeholder)" if is_placeholder(og) else "")
            now_ = (grams_text(g) if g is None or num or (isinstance(g, int) and not isinstance(g, bool))
                    else "'" + cut(g, 60) + "'")
            if is_placeholder(g) and is_placeholder(og):
                add("NOTE", "product_weight", f"the weight of {label} is a placeholder value: old value {was}, new value {now_} (placeholder).")
            elif is_placeholder(g):
                add("NOTE", "product_weight", f"the weight of {label} is the placeholder again: old value {was}, new value {now_} (placeholder).")
            elif typed and odd_weight(g):
                add("ALERT", "product_weight", f"weight of {label} changed: old value {was}, new value {now_}. The value can be a second placeholder: "
                    f"{odd_weight(g)}. The tracker gives no mass reading for this value.")
            elif typed:
                add("ALERT", "product_weight", f"TYPED WEIGHT of {label}: old value {was}, new value {now_}. "
                    + weight_text(g, v.get("title"), new["body"]))
            else:
                add("ALERT", "product_weight", f"weight of {label} changed: old value {was}, new value {now_}. This is not a typed weight.")
        ob, nb = o.get("barcode"), v.get("barcode")
        if nb not in (None, "") and nb != ob:
            add("ALERT", "product_barcode", f"barcode of {label}: old value {cut(ob, 80) if ob not in (None, '') else 'none'}, new value {cut(nb, 80)}.")
        pairs: dict[tuple, list[str]] = {}
        for f in VARIANT_TEXT:
            if o.get(f) != v.get(f):
                pairs.setdefault((cut(o.get(f), 120), cut(v.get(f), 120)), []).append("title" if f == "title" else f"option {f[-1]}")
        if pairs:
            n = title_count(v.get("title")) if o.get("title") != v.get("title") else None
            text_lines.append(len(out))
            add("ALERT", "product_variant", f"text of variant {cut(v.get('sku') or vid, 80)} changed: "
                + "; ".join(f"{' and '.join(names)}: old value '{a}', new value '{b}'" for (a, b), names in pairs.items()) + "."
                + (f" The title names {n} pieces." if n else ""))
        if o.get("image_id") != v.get("image_id"):
            add("ALERT", "product_variant", f"image of variant {cut(v.get('sku') or vid, 80)} changed: old value '{cut(o.get('image_id'), 80)}', "
                f"new value '{cut(v.get('image_id'), 80)}'.")
    for ovid, o in old["variants"].items():
        if ovid not in used:
            add("ALERT", "product_variant", f"variant {cut(o.get('sku') or ovid, 80)} ('{cut(o.get('title'), 120)}') is gone.")
    if old["options"] != new["options"]:
        text = (f"old value [{cut('; '.join(cut(o, 120) for o in old['options']), 400)}], "
                f"new value [{cut('; '.join(cut(o, 120) for o in new['options']), 400)}].")
        if text_lines:      # the same edit as the title or option change of a variant: one line
            i = text_lines[0]
            out[i]["detail"] += " Product options: " + text
            out[i]["title"] += " Product options: " + text
        else:
            add("ALERT", "product_variant", "options changed: " + text)
    if len(old["images"]) != len(new["images"]):
        add("ALERT", "product_images", f"count of images changed: old value {len(old['images'])}, new value {len(new['images'])}. "
            "Images now: " + " ".join(cut(i, 160) for i in new["images"][:8]))
    elif old["images"] != new["images"]:
        ch = [f"old value {cut(a, 160)}, new value {cut(b, 160)}" for a, b in zip(old["images"], new["images"]) if a != b]
        n = len(new["images"])
        add("ALERT", "product_images", f"image changed ({n} {'image' if n == 1 else 'images'}): " + "; ".join(ch[:4]) + ".")
    return out


def has_product_data(flat: dict) -> bool:
    return any(k.startswith("product.variants[") for k in (flat if isinstance(flat, dict) else {}))


def h_json(src: dict, run: Run) -> None:
    """A JSON endpoint. Reports each field that changed. Keeps each new answer.
    product_watch (round 50): the checks of product_check() on the same answer. No second request.
    An answer with no product data does not replace the stored product data of the product watch ("product_flat")."""
    url = src["url"]
    for k, v in (src.get("env_params") or {}).items():   # e.g. an API key from the environment
        if os.environ.get(v):
            url += ("&" if "?" in url else "?") + f"{k}={urllib.parse.quote(os.environ[v])}"
        elif src.get("env_required"):
            return run.set_health(src, "manual", f"set the environment variable {v} to turn this source on")
    r = fetch(url)
    if r.blocked:
        return run.set_health(src, "blocked", f"HTTP {r.status}")
    if not r.ok:
        return run.set_health(src, "error", f"HTTP {r.status} {r.err}")
    try:
        flat = _flatten(json.loads(r.text), set(src.get("ignore_keys", [])))
    except Exception:
        return run.set_health(src, "error", "answer is not JSON: " + r.text[:120].replace("\n", " "))
    flat = {k: (strip_tags(v) if isinstance(v, str) and "<" in v else v) for k, v in flat.items()}
    st = load_state(src["id"])
    first = "flat" not in st
    changes = [] if first else _diff_flat(st["flat"], flat)
    if first or changes:
        d = SNAP_DIR / src["id"]
        d.mkdir(parents=True, exist_ok=True)
        (d / (run.ts.replace(":", "") + ".json")).write_text(json.dumps(flat, indent=1, sort_keys=True, ensure_ascii=False))
    if first:
        run.emit(src, "baseline", f"First read of {src.get('name', src['id'])} ({len(flat)} fields)",
                 src["url"], "\n".join(f"{k} = {str(v)[:160]}" for k, v in sorted(flat.items()))[:1500], baseline=True)
    elif changes:
        run.emit(src, "json_changed", f"{src.get('name', src['id'])}: {len(changes)} fields changed",
                 src["url"], "\n".join(changes[:60]), bonus=int(src.get("change_bonus", 30)))
    watch_note = ""
    if src.get("product_watch"):
        try:
            name = src.get("product_name", "am-5901")
            base = st.get("product_flat") if isinstance(st.get("product_flat"), dict) else st.get("flat")
            flags = []
            if has_product_data(flat):
                if not first:
                    flags = product_check(base, flat, name)
                    if st.get("product_missing"):
                        text = f"the answer has product data again (no product data since {st['product_missing']})."
                        flags.insert(0, {"level": "NOTE", "kind": "product_data_back", "title": f"product watch {name}: {text}", "detail": text})
                st["product_flat"] = flat
                st.pop("product_missing", None)
            else:
                if not first and not st.get("product_missing"):     # one ALERT at the first answer with no product data
                    flags = product_check(base, flat, name)
                if has_product_data(base):
                    st["product_flat"] = base
                st.setdefault("product_missing", run.ts)
                watch_note = "; PRODUCT WATCH WARNING: the answer has no product data, the stored product data stays"
            for f in flags:
                run.flag(src, f["level"], f["kind"], f["title"], src["url"], f["detail"])
            if not first:
                watch_note = f"; product watch (round 50): {sum(f['level'] == 'ALERT' for f in flags)} alerts" + watch_note
        except Exception as e:      # a fault of the product watch must not stop the field check
            watch_note = f"; PRODUCT WATCH WARNING: {type(e).__name__}: {e}"[:160]
    st.update({"flat": flat, "last_ok": run.ts})
    save_state(src["id"], st)
    run.set_health(src, "error" if "WARNING" in watch_note else "ok", f"{len(flat)} fields, {len(changes)} changed" + watch_note)


def h_shopify_catalog(src: dict, run: Run) -> None:
    """All products of a Shopify store (public /products.json). Reports new products,
    and reports changes (weight, images, text, variants) of products that match `flag_regex`."""
    base = src["base"].rstrip("/")
    prods, page = {}, 1
    while page <= int(src.get("max_pages", 20)):
        r = fetch(f"{base}/products.json?limit=250&page={page}")
        if r.blocked:
            return run.set_health(src, "blocked", f"HTTP {r.status}")
        if not r.ok:
            return run.set_health(src, "error", f"HTTP {r.status} on page {page} {r.err}")
        batch = json.loads(r.text).get("products", [])
        if not batch:
            break
        for p in batch:
            prods[p["handle"]] = p
        page += 1
    st = load_state(src["id"])
    first = "known" not in st
    known = st.get("known", {})
    watched = st.get("watched", {})
    flag = src.get("flag_regex", "")
    label = src.get("label", "AndyMark")
    n_new = n_chg = 0
    for handle, p in prods.items():
        skus = ", ".join(v.get("sku") or "?" for v in p.get("variants", []))
        blob = f"{handle} {p.get('title')} {skus} {p.get('product_type')} {' '.join(p.get('tags', []))}"
        url = f"{base}/products/{handle}"
        hot = bool(flag and re.search(flag, blob, re.I))
        if handle not in known:
            n_new += 1
            grams = sorted({v.get("grams") for v in p.get("variants", [])} - {None})
            imgs = " ".join(i.get("src", "") for i in p.get("images", [])[:4])
            if not first or hot:
                run.emit(src, "new_product", f"{'Watched' if first else 'New'} {label} product: {p.get('title')} [{skus[:120]}]",
                         url, f"type: {p.get('product_type')}\ncreated: {p.get('created_at')}\nweight (g): {grams}\n"
                              f"images: {imgs}\n{strip_tags(p.get('body_html') or '')[:600]}",
                         baseline=first, bonus=35 if hot else 6)
        known[handle] = p.get("created_at", "")
        if hot:
            flat = _flatten(p, {"updated_at"})
            flat = {k: (strip_tags(v) if isinstance(v, str) and "<" in v else v) for k, v in flat.items()}
            if handle in watched:
                ch = _diff_flat(watched[handle], flat)
                if ch:
                    n_chg += 1
                    # Round 20: after kickoff, AndyMark writes the count into the variant title
                    # (2026: "10 (Qty in Kit of Parts)", "42 (1/12 of a Full Field)").
                    cnt = [f"{v.get('sku')}: {m.group(1)}" for v in p.get("variants", [])
                           if (m := COUNT_TITLE_RX.match(v.get("title") or ""))]  # not "1/5 of Full Field"
                    if cnt and re.search(r"biocore|am-59", blob, re.I):
                        ch.insert(0, "COUNT IN A VARIANT TITLE: " + "; ".join(cnt) + ". Reading (GUESS): a kit count of 3 to 5 "
                                     "agrees with a large inflatable ball at approximately 17 USD each; a kit count of 11 to 13 "
                                     "agrees with a foam piece at approximately 6 USD each.")
                    run.emit(src, "product_changed", f"Watched {label} product changed: {p.get('title')} ({len(ch)} fields)",
                             url, "\n".join(ch[:60]), bonus=45)
            watched[handle] = flat
    gone = [h for h in known if h not in prods]
    for h in gone[:50]:
        if not first:
            run.emit(src, "product_removed", f"{label} product removed or hidden: {h}", f"{base}/products/{h}", "",
                     bonus=25 if flag and re.search(flag, h, re.I) else 2)
        known.pop(h, None)
        watched.pop(h, None)
    if prods:
        st.update({"known": known, "watched": watched, "last_ok": run.ts})
        save_state(src["id"], st)
    run.set_health(src, "ok", f"{len(prods)} products, {0 if first else n_new} new, {n_chg} watched products changed")


def h_file(src: dict, run: Run) -> None:
    """A binary file (for example the product image). Reports when the bytes change."""
    r = fetch(src["url"])
    if r.blocked:
        return run.set_health(src, "blocked", f"HTTP {r.status}")
    if not r.ok:
        return run.set_health(src, "error", f"HTTP {r.status} {r.err}")
    h = hashlib.sha256(r.body).hexdigest()
    st = load_state(src["id"])
    if st.get("sha256") != h:
        d = SNAP_DIR / src["id"]
        d.mkdir(parents=True, exist_ok=True)
        ext = os.path.splitext(urllib.parse.urlsplit(src["url"]).path)[1] or ".bin"
        (d / (run.ts.replace(":", "") + ext)).write_bytes(r.body)
        first = "sha256" not in st
        run.emit(src, "baseline" if first else "file_changed",
                 f"{src.get('name', src['id'])}: {'first copy saved' if first else 'FILE CHANGED'} ({len(r.body)} bytes)",
                 src["url"], f"sha256 {h}", baseline=first, bonus=0 if first else 60)
    st.update({"sha256": h, "bytes": len(r.body), "last_ok": run.ts})
    save_state(src["id"], st)
    run.set_health(src, "ok", f"{len(r.body)} bytes")


def _importkey_chart(doc: str) -> tuple[list[str], list[str]]:
    """The labels and the values of the shipments-per-month chart of one ImportKey company page, as the page has them."""
    lab = re.search(r"labels\s*:\s*\[([^\]]*)\]", doc)
    dat = re.search(r"data\s*:\s*\[([^\]]*)\]", doc)
    if not (lab and dat):
        return [], []
    return re.findall(r"'([^']+)'", lab.group(1)), [v.strip() for v in dat.group(1).split(",") if v.strip()]


def _importkey_parse(doc: str) -> tuple[list[dict], dict]:
    """Shipment rows and the shipments-per-month chart of one ImportKey company page."""
    rows = []
    for li in re.findall(r'<li class="dwnnor">(.*?)</li>', doc, re.S):
        cells = [strip_tags(c) for c in re.findall(r'<div class="dwncol ship[^"]*">(.*?)</div>', li, re.S)]
        if len(cells) < 7 or not re.match(r"\d{4}-\d\d-\d\d", cells[0]):
            continue
        cells += [""] * (8 - len(cells))
        rows.append({"arrival_date": cells[0], "shipper": cells[1], "consignee": cells[2],
                     "description": cells[3], "origin_port": re.sub(r"^\d+\s+", "", cells[4]),
                     "us_port": re.sub(r"^\d+\s+", "", cells[5]),
                     "hs_code": "" if "unavailable" in cells[6].lower() else cells[6], "bol": cells[7]})
    labels, vals = _importkey_chart(doc)
    return rows, dict(zip(labels, vals))


def h_importkey(src: dict, run: Run) -> None:
    """Public company pages of importkey.com (US import records, about 1 week behind).
    Each page shows the newest shipments of one company and its shipments per month.
    New shipments go into data/shipments.jsonl and get a correlation score.
    Each page gets one request for each poll. After a refusal (HTTP 401, 403, 429), a bot check, a timeout or a reset
    the handler reads no more page in this run: it stores the state of the pages that it read, and the fetch function makes
    no more request to the host.
    No redirect is followed (round 56). An HTTP 3xx answer is a page error ("redirect not followed"): the handler does not
    parse it, and the state of that page stays as it is. The answer number REDIRECT_STOP of one run stops the host.
    The health status after that stop is "error", not "blocked": a redirect is not a refusal, and the status "blocked" is
    for a bot check or a login wall (the manual list of the report, and the readers of tools/importkey_directory).
    The record of each HTTP 3xx answer (page name and status): one output line ("NOTE importkey.com <page name>: HTTP <status>
    redirect not followed"), the key "redirects" of the state file (the last REDIRECT_KEEP records), and the health note.
    The health note is short. Thus the redirects come before the other page errors in it, in a short form."""
    import correlate
    prof = correlate.load_profile()
    st = load_state(src["id"])
    first_run = "companies" not in st
    comp_state = st.get("companies", {})
    n_new = n_read = lane_n = 0
    errs: list[str] = []                    # pages with no usable answer (not the HTTP 3xx answers: see moved)
    moved: list[tuple[str, int]] = []       # (page name, status): the HTTP 3xx answers of this run, redirect not followed
    lane_warn: list[tuple[str, str]] = []   # (kind, text): layout, state, fault
    lane_reads: list[dict] = []             # the reads of the lane pages of this run (lane_poll)
    lane_slugs = tuple(c["slug"] for c in src["companies"] if isinstance(c, dict) and c.get("lane_watch"))
    stop = ""
    redirect_stop = False                   # True: the cause of the stop is the count of redirects, not a refusal
    stop_moved = False                      # True: the page of the stop gave an HTTP 3xx answer (it is the last item of moved)
    DATA.mkdir(exist_ok=True)
    try:
        for c in src["companies"]:
            if isinstance(c, str):              # a bare page name in sources.json
                c = {"slug": c}
            slug, role = c["slug"], c.get("role", "supplier")
            url = f"https://importkey.com/i/{slug}"
            host = urllib.parse.urlsplit(url).netloc
            r = fetch(url, redirect=False)
            is_moved = 300 <= r.status < 400
            if is_moved:
                # The record of the fault. The line comes now: it is there also if the run stops before the health note.
                moved.append((slug, r.status))
                print(cut(f"NOTE importkey.com {slug}: HTTP {r.status} redirect not followed", LINE_MAX), flush=True)
            if r.blocked or host in _host_stopped:
                stop = f"{slug}: " + (f"HTTP {r.status}" + (" (bot check)" if r.bot_check else "") + (" redirect not followed" if is_moved else "")
                                      if r.status else (r.err or "no answer")[:90])
                redirect_stop = not r.blocked and _redirects.get(host, 0) >= REDIRECT_STOP
                stop_moved = is_moved
                break
            if is_moved:
                continue
            if not r.ok:
                errs.append(f"{slug} HTTP {r.status}")
                continue
            rows, chart = _importkey_parse(r.text)
            if not rows and not chart and any(m in r.text[:20000].lower() for m in BLOCK_MARKERS):
                _host_stopped[host] = f"bot check page on {slug}"       # a bot check with HTTP 200: no more request in this run
                stop = f"{slug}: HTTP {r.status} (bot check)"
                break
            n_read += 1
            cs = comp_state.setdefault(slug, {"seen": [], "chart": {}})
            first = first_run or not cs.get("init")
            seen = set(cs["seen"])
            for row in rows:
                key = sha(f"{row['bol']}|{row['arrival_date']}|{row['description']}")
                if key in seen:
                    continue
                seen.add(key)
                n_new += 1
                rec = dict(row, source="importkey", source_url=url, page_role=role, first_seen=run.ts)
                with (DATA / "shipments.jsonl").open("a") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                sc = correlate.score(rec, prof)
                run.emit(src, "shipment",
                         f"Import record ({role} page {slug}): {row['arrival_date']} {row['shipper']} -> "
                         f"{row['consignee'] or '(hidden)'}: {row['description'][:80]}",
                         url, f"route: {row['origin_port']} > {row['us_port']}\nBOL: {row['bol']}\n"
                              f"correlation: combined {sc['combined']} ({sc['label']}), AndyMark {sc['andymark']}, "
                              f"game piece {sc['game_piece']}\n" + "\n".join(sc["why"][:8]),
                         baseline=first, bonus=sc["combined"] if sc["in_window"] else 0)
            old_chart = cs.get("chart", {})
            if not first:
                for label, val in chart.items():
                    if old_chart.get(label) != val:
                        run.emit(src, "shipment_count",
                                 f"ImportKey {role} {slug}: shipments in {label} changed {old_chart.get(label, '0')} -> {val}",
                                 url, c.get("note", ""), bonus=35 if role == "supplier" else 45)
            cs.update({"seen": sorted(seen), "chart": chart or old_chart, "init": True,
                       "last_month": list(chart)[-1] if chart else cs.get("last_month", "")})
            if c.get("lane_watch"):         # round 50: the same answer, no second request
                lane_n += 1
                try:
                    lane_reads.append(lane_poll(c, url, r.text, rows, chart, prof, run.ts, lane_slugs))
                except Exception as e:      # a fault of the lane watch must not stop the record check of the other pages
                    lane_warn.append(("fault", f"{slug}: {type(e).__name__}: {e}"[:100]))
    finally:
        # Round 51: the lines of the lane watch come after the last page, because one bill on 2 pages gives one line.
        # They come also if a page gave an exception: the state of a lane page is stored only together with its lines.
        try:
            lane_warn += lane_finish(src, run, lane_reads)
        except Exception as e:
            lane_warn.append(("fault", f"{type(e).__name__}: {e}"[:100]))
    st.update({"companies": comp_state, "last_ok": run.ts})
    if moved:       # the full record of the redirects. A run with no redirect does not change this key.
        was = st.get("redirects") if isinstance(st.get("redirects"), list) else []
        st["redirects"] = (was + [{"slug": s, "status": n, "ts": run.ts} for s, n in moved])[-REDIRECT_KEEP:]
    save_state(src["id"], st)
    correlate.write_report()
    # The health note is short (300 characters): the warnings come first.
    note = []
    listed = moved[:-1] if stop_moved else moved        # the text of the stop already has the page of the stop
    red = "redirects not followed: " + ", ".join(f"{s} {n}" for s, n in listed) if listed else ""
    if stop:
        end = f"; {n_read} of {len(src['companies'])} pages read, no more request to importkey.com in this run"
        # A long cause of the stop is cut, so that the redirects stay in the 300 characters. No redirect: no cut.
        note.append("STOPPED at " + cut(stop, max(60, 300 - len("STOPPED at ") - len(end) - len(red) - 2)) + end)
    if red:
        note.append(red)
    for kind, head in (("layout", "LAYOUT WARNING"), ("fault", "LANE WATCH FAULT"), ("state", "LANE STATE REPAIRED")):
        texts = [t for k, t in lane_warn if k == kind]
        if texts:
            note.append(f"{head}: " + "; ".join(texts))
    shown = ([f"{len(listed)} redirects"] if listed else []) + errs[:4]
    note.append(f"{len(src['companies'])} company pages, {n_new} new shipment records, {len(listed) + len(errs)} page errors"
                + (" (" + ", ".join(shown) + (", ..." if len(errs) > 4 else "") + ")" if shown else "")
                + (f"; lane watch (round 50): {lane_n} pages" if lane_n else ""))
    run.set_health(src, "blocked" if stop and not redirect_stop else "error" if stop or errs or moved or lane_warn else "ok", "; ".join(note))


# --------------------------------------------------------------------------
# Round 50, lane rules 1 to 4: the rival lane from Taiwan. 3 ImportKey pages (sources.json: "lane_watch": true).
#   lane rule 1: a new row with a Taiwan port of loading or a US west coast port of unlading, and the consignee is
#                ASF GLOBAL, ANDYMARK, FIRST, or hidden.
#   lane rule 2: a new row with a watch word in the goods text, or with one product word and a size in mm.
#   lane rule 3: the chart count of the newest 2 months changes by 2 or more (NOTE).
#   lane rule 4: the port panel count of a watched port rises (the ASF page).
# h_importkey reads each page one time. The functions below get that answer. They make no request.
# lane_parse(), lane_row_check(), lane_check(), lane_join() and lane_poll() write no file: the tests call them with saved pages.
# One run, one bill: one line that starts with ALERT or NOTE, and one event, also if 2 of the pages show the bill (round 51).
# One bill in 2 runs: if page B shows a bill in a later poll than page A, page B gives one NOTE that names page A, not a
# second ALERT. The full line comes again only for a higher level or a new watch word.
# A row with a bill number on one page and with no bill number on a different page is one row: the tracker compares the
# content key (date, shipper, consignee, goods text) when one side has no bill number (round 51, pass 3).
# A bill that page A stored at its first read has no line. If page B shows it in a later poll, page B gives the full line.
# Keys of a company entry in sources.json:
#   "lane_watch": true                  the page gets the checks of the lane rules (chart, port panel, visible rows)
#   "lane_port_alert": ["Kaohsiung"]    lane rule 4: a rise of the panel count of these ports is an ALERT (the ASF page)
#   "lane_port_min_rise": {"Los Angeles": 20}   optional, lane rule 4: a rise below this value is a NOTE. Default 1: each rise is an ALERT.
#   "lane_us_ports": [...]              optional: the US ports of unlading of lane rule 1 for this page (default LANE_US_PORTS)
#   "lane_west_level": "NOTE"           optional: the level of a row that agrees with lane rule 1 through its US port only
#                                       (no Taiwan port, no watch word). Default "ALERT".
# State: data/state/importkey_lane_<slug>.json (history of LANE_HISTORY polls at most).
# --------------------------------------------------------------------------
LANE_HISTORY = 60               # polls that one state file keeps
LANE_SEEN_MAX = 4000            # row keys that one state file keeps
LANE_BILLS_MAX = 2000           # bill numbers that one state file keeps
LANE_BILL_KEYS = 20             # content keys of rows that the state keeps for one bill
LANE_MONTHS = 14                # months of the table "chart count and distinct visible bills"
LANE_TEXT_MAX = 600             # characters of a goods text that the state file keeps. The rule check reads the full text.
LANE_CHECK_MAX = 20000          # characters of a goods text that the rule check reads (the longest stored text has 7,060)
LANE_PORT_READS = 10            # lane rule 4: a count must be above the highest count of this many last reads
LANE_US_PORTS = ("los angeles", "long beach", "tacoma", "seattle", "oakland")
LANE_TAIWAN_MORE = ("taiwan", "kaoshiung", "taoyuan", "tainan")     # more forms of a Taiwan port of loading (profile: taiwan_ports)
LANE_PROFILE_POINTS = 40        # a game-piece word of andymark_profile.json with this many points or more is a watch word
_NB, _NA = r"(?<![A-Za-z0-9])", r"(?![A-Za-z0-9])"      # no letter and no digit before, after


def _spaced(word: str) -> str:
    """The pattern of a word that the site cut with a space (line end) or wrote with a hyphen: 'ROUNDB ALL', 'BIO-CORE'."""
    return "[ .-]?".join(re.escape(ch) for ch in word)


# The watch words of round 50 (strong words: an ALERT for each buyer).
# AM-5901, AM5901, AM 5901, AM-59, AM-59XX, AM#5901, AM.5901, AM - 5901. Not AM59050977-P (an item number of a different
# buyer) and not "8 AM 5900 MAIN ST".
# A digit and a space before AM, and no sign after AM: AM is a time of day ("8 AM 5900 MAIN ST"). A decimal number with a
# full stop is not a time of day (round 52): "CBM 1.25 AM 5901" and "G.W. 3.20 AM5901" keep the hit.
# Pass 2: a decimal number has 1 to AM_DECIMALS digits after its decimal sign, and the decimal sign is a full stop or a
# comma ("7.1234 AM 5901", "3,20 AM 5901"). A decimal number that touches AM is not a different word before AM:
# "4.50AM-5901" and "1.5AM 5901" give the level of "AM-5901" and "AM 5901".
AM_DECIMALS = 6
_AM_GAP = r"(?:(?<!\d AM)|" + "|".join(r"(?<=\d[.,]\d{%d} AM)" % n for n in range(1, AM_DECIMALS + 1)) + ") ?"
_AM_NB = "(?:" + _NB + "|" + "|".join(r"(?<=\d[.,]\d{%d})" % n for n in range(1, AM_DECIMALS + 1)) + ")"      # before AM
AM59_RX = re.compile(_AM_NB + r"AM(?:(?: ?[-#.] ?){1,2}|" + _AM_GAP + r")59(?:\d\d[A-Za-z]?|\dX|XX)?" + _NA, re.I)
# AM-59 in an uncertain form (round 51). The site or the shipper changed the text near the number:
#   more letters after the number, or a letter and a digit: AM-5901KOP, AM-5901PARTIAL, AM5901BALL, AM-5901X2
#   a digit before AM: PO12345AM-5901, 12345AM5901        a reference word before AM: ITEMAM-5901, ITEMAM5901
#   a different sign between AM and the number: AM_5901, AM/5901, AM:5901, AM=5901, AM+5901, AM*5901, AM~5901, AM|5901,
#   AM,5901, AM'5901, a backslash, or a dash sign of Unicode (U+2010 to U+2015, U+2212)
#   one space in the 4 digits: AM-5 901, AM-590 1, and with no sign AM5 901, AM 5 901, AM590 1 (a letter or the text end follows)
#   a space in AM: A M-5901
# These forms give the same level as AM-XXXX: an ALERT for a watched or hidden buyer, a NOTE for a different named buyer.
# A fifth digit (AM-59010, AM59010) is not the part number: a NOTE.
# No sign and more digits (AM59050977-P) is a different number: nothing.
# A time with minutes or a radio band before AM is not a part number (see am_not_a_part): "9:15 AM:5901 PCS",
# "FM/AM 5901 RADIO". An hour and the end of a sentence is not a part number: "10 AM. 5901 CTNS".
# A decimal number with a full stop before AM is not a time of day (round 52): "2.50 AM-5901", "NW 12.50 AM-5901 BALL" and
# "CBM 1.25 AM 5901" give the level that the same form gives with no number before it.
# An hour of 1 to 12 with no minutes before an uncertain form can be a time or a quantity: the hit is weak, a NOTE
# ("QTY 10AM-5901", "5AM-5901", "2 AM_5901", "11AM-5901 CTNS"). A number above 12 is not an hour ("13AM-5901", "20 AM-5901KOP").
# AM-59 in a weak form (round 51, pass 3) gives a NOTE for each buyer (see AM59_WEAK_RX):
#   3 signs, or one of the signs ; ( between AM and the number: AM---5901, AM;5901, AM(5901)
#   a space between each digit, with a sign: AM-5 9 0 1
#   the word NO between AM and the number: AM NO 5901, AM NO. 5901
#   the reference word NO, PN or P/N directly before AM: NOAM-5901, PNAM5901, P/NAM-5901
#   no sign, one space in the 4 digits, and a different word after the number: AM 5 901 CTNS, AM5 901 CTNS
# A bracket that closes after AM is not a sign: "(8 AM) 5901 MAIN ST". A number of 3 digits (AM-590) gives nothing.
_DASHES = "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"
_AM_SIGN = r"(?:(?: ?[-#._/:" + _DASHES + r"] ?){1,2}|[=+*~|,'\\])"
# No letter before AM, or one of these reference words directly before AM.
_AM_WORD = r"(?:(?<=ITEM)|(?<=PART)|(?<=SKU)|(?<=MODEL)|(?<=STYLE)|(?<=CODE)|(?<=REF))"
_AM_START = r"(?:(?<![A-Za-z])|" + _AM_WORD + ")A ?M"
_TEXT_END = r"[\s.,;)]*$"
AM59_LOOSE_RX = re.compile(_AM_START + _AM_SIGN + r"(?:59\d\d|5 9\d\d|59\d \d)(?!\d)"
                           "|" + _AM_NB + "AM" + _AM_GAP + r"59\d\d(?=[A-Za-z])"
                           "|" + _AM_NB + "AM" + _AM_GAP + r"(?:5 9\d\d|59\d \d)(?=[A-Za-z]|" + _TEXT_END + ")"
                           r"|(?<=\d)AM59\d\d" + _NA + "|" + _AM_WORD + r"AM59\d\d(?!\d)", re.I)
AM59_LONG_RX = re.compile(_AM_START + _AM_SIGN + r"59\d{3}(?!\d)|" + _AM_NB + "AM" + _AM_GAP + r"59\d{3}" + _NA, re.I)
AM59_WEAK_RX = re.compile(_AM_START + r"(?: ?[-#._/:;(" + _DASHES + r"] ?){1,3}5 ?9 ?\d ?\d(?!\d)\)?"
                          "|" + _AM_NB + "AM" + _AM_GAP + r"(?:NO|NR|NBR)(?![A-Za-z])[.:#]? ?59\d\d(?!\d)"
                          "|" + _NB + r"(?:NO|PN|P/N|NR|NBR)AM(?: ?[-#._/:])? ?59\d\d(?!\d)"
                          "|" + _AM_NB + "AM" + _AM_GAP + r"(?:5 9\d\d|59\d \d)(?!\d)", re.I)
# The text before AM: an hour of 1 to 12 with no minutes ("11", "10 "), a time with minutes ("9:15 "), a radio band ("FM/").
# A number above 12 is not an hour. Only a colon makes a time with minutes (round 52). A decimal number with a full stop
# ("2.50 ", "9.15 ", "12.50 ") is not a time of day, and its decimal part is not an hour ("1.10 ", "3,10 ").
# A time with a colon can have seconds ("9:15:30 ", "9:15.30 ").
AM_HOUR_RX = re.compile(r"(?<![\dA-Za-z])(?<!\d[.,])(?:0?[1-9]|1[0-2]) ?$")
AM_CLOCK_RX = re.compile(r"(?<![\dA-Za-z])(?:0?\d|1[0-2]):[0-5]\d(?:[:.][0-5]?\d)? ?$")
AM_BAND_RX = re.compile(r"(?<![A-Za-z])FM ?[/&-] ?$", re.I)
KKAM59_RX = re.compile(_NB + _spaced("KKAM59"), re.I)
BIOCORE_RX = re.compile("BIOCORE|" + _NB + _spaced("BIOCORE"), re.I)
LANE_STRONG = (("AM-59", AM59_RX), ("KK-AM59", KKAM59_RX), ("BIOCORE", BIOCORE_RX),
               ("ROUNDBALL", re.compile("ROUNDBALL", re.I)), ("RUGBY", re.compile("RUGBY", re.I)))
# KK-AM with X or with nothing in place of the digits: the site removed the digits of the part number.
LANE_MASKED_RX = re.compile(_NB + r"KK[- ]?AM(?:[- ]?X{2,}|(?![- ]?\d)(?![A-Za-z]))", re.I)
KKAM_NUMBER_RX = re.compile(_NB + r"K ?K[- ]?A ?M[- ]?(\d(?: ?\d){3})" + _NA, re.I)       # KK-AM6100, KK-AM24 99
KKAM_ANY_RX = re.compile(_NB + r"K ?K[- ]?A ?M[- ]?(?:[\dX] ?){0,4}", re.I)
AM_MASKED_RX = re.compile(_NB + r"AM ?[-#] ?X{2,4}" + _NA, re.I)       # AM-XXXX
AM_BARE_RX = re.compile(_NB + r"AM-(?= |$)(?! ?\d)", re.I)             # "AM- INFLATABLE BALL": no digits after the hyphen
ROUND_BALL_RX = re.compile(_NB + _spaced("ROUNDBALL") + "S?" + _NA, re.I)        # ROUND BALL, ROUNDB ALL
# Known AndyMark freight that is not the game piece: the FTC floor tiles (FINDINGS.md, arrival 2026-11-05).
KNOWN_FREIGHT_RX = re.compile(_NB + r"K ?K[- ]?A ?M[- ]?2 ?4 ?9 ?9" + _NA + "|" + _NB + _spaced("FTCSOFTTILE"), re.I)
TILE_NAME_RX = re.compile(_NB + _spaced("FTCSOFTTILE") + "S?", re.I)
# A bill with the tile text gets the NOTE only if the other text has none of these game-piece words.
GAME_WORD_RX = re.compile(r"\bBALLS?\b|INFLATABLE|FOAM(?! ?(?:TILE|MAT|FLOOR))|RUGBY|GAME ?PIECE|SCORING ?ELEMENT", re.I)
# A ball word with letters before it: FOOTBALL, BASKETBALLS, DODGEBALLS. It is a product word for the routine check of a
# hidden consignee (lane_row_check). Not BALLAST, BALLPOINT or BALLOONS: the word must end with BALL or BALLS.
BALL_END_RX = re.compile(r"BALLS?\b", re.I)
# A size in mm: "150MM", "(150 MM)", "( MM)" (the site removed the digits). Each part has a length limit: the time is linear.
MM_RX = re.compile(r"\(?\s{0,3}(?:\d{1,6}(?:[.,]\d{1,4})?\s{0,3})?(?<![A-Za-z])MM(?![A-Za-z])\.?\s{0,3}\)?", re.I)
# Words of a goods text that are not goods: packing units and bill words.
NOT_GOODS = {"ctn", "ctns", "carton", "cartons", "plt", "plts", "pallet", "pallets", "pkg", "pkgs", "package", "packages",
             "pcs", "pieces", "sets", "set", "box", "boxes", "bag", "bags", "case", "cases", "kgs", "cbm", "code", "scac",
             "total", "only", "and", "the", "with", "for", "stc", "said", "contain", "nos", "inch", "inches",
             "freight", "collect", "prepaid", "bullet", "acting", "agent", "behalf", "shipper", "shippers", "load", "count",
             "dia", "diameter", "size", "each", "per", "approx"}
# A reference in a goods text: "SC XXXXXXX", "S/C: XXXXXXXX", "NO:GCFL", "PO# 12345", "HS CODE 9506.62". The value is not a goods word.
REF_RX = re.compile(r"(?<![A-Za-z])(?:S/?C|NO|NOS|NBR|CODE|PO|HTS|HS|REF|INV|INVOICE)\b\s?(?:[.:#]{1,3}\s?[A-Za-z0-9][\w./-]*|(?=X+\b|[A-Za-z./-]*\d)[\w./-]+)", re.I)
# A word that tells the material or the form of the product. It does not count as a second goods word: "PU FOAM BALL 150MM".
MATERIAL_WORDS = {"foam", "eva", "pvc", "rubber", "plastic", "vinyl", "polyurethane", "inflatable"}
# A tool or hardware word (the profile list desc_routine has more). A named buyer with these goods gets no ALERT.
TOOL_WORDS = ("socket", "wrench", "hose", "seal", "tool", "plier", "hammer", "drill", "nut", "washer", "valve", "knob", "handle",
              "hinge", "clip", "rivet", "clamp", "grinder", "spanner", "screwdriver", "fastener")
TOOL_RX = re.compile(r"\b(?:" + "|".join(TOOL_WORDS) + r")(?:e?s)?\b", re.I)
ROUTINE_SHOWN = 4               # routine words that a cause text shows
_MONTHS = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
_LEVELS = {"": 0, "NOTE": 1, "ALERT": 2}


def _squash(s) -> str:
    """"Kao Hsiung, China" -> "kaohsiungchina". The site and the profile write some port names with a space."""
    return re.sub(r"[^a-z]", "", str(s or "").lower())


def importkey_ports(doc: str, bad: list | None = None) -> dict | None:
    """The port panel ("Top ports used by ...") of one ImportKey company page: {port name: count}. None if it is not found.
    bad: a list that gets the items of the panel whose count is not a number of 1 to MAX_DIGITS digits."""
    m = re.search(r"(?is)Top ports used by.{0,1500}?<ul\b[^>]*>(.*?)</ul>", doc)
    if not m or "port name" not in m.group(1).lower():
        return None
    ports = {}
    for li in re.findall(r'(?is)<li class="dwnnor">(.*?)</li>', m.group(1)):
        cells = [strip_tags(c) for c in re.findall(r'(?is)<div class="dwncol[^"]*">(.*?)</div>', li)]
        if len(cells) >= 2 and cells[0] and re.fullmatch(r"\d{1,3}(?:,\d{3}){1,3}|\d{1,%d}" % MAX_DIGITS, cells[1]):
            ports[cells[0]] = int(cells[1].replace(",", ""))
        elif bad is not None and cells and cells[0]:
            bad.append(f"{cells[0][:40]} ('{cells[1][:20] if len(cells) > 1 else ''}')")
    return ports or None


def chart_months(chart: dict, bad: list | None = None) -> dict:
    """{"Dec 2026": "223"} -> {"2026-12": 223}. An entry that is not a month and a count of 1 to MAX_DIGITS digits is dropped
    (and goes in `bad`)."""
    out = {}
    for label, val in (chart or {}).items():
        m = re.fullmatch(r"\s*([A-Za-z]{3})[a-z]*\.?\s+(\d{4})\s*", str(label))
        if m and m.group(1).lower() in _MONTHS and re.fullmatch(r"\d{1,%d}" % MAX_DIGITS, str(val).strip()):
            out[f"{m.group(2)}-{_MONTHS[m.group(1).lower()]:02d}"] = int(str(val).strip())
        elif bad is not None:
            bad.append(f"'{str(label)[:20]}' = '{str(val)[:12]}'")
    return out


def lane_parse(doc: str, rows: list | None = None, chart: dict | None = None) -> dict:
    """The month chart, the port panel and the visible rows of one page, and the layout problems.
    rows, chart: the result of _importkey_parse(), if the caller has it.
    A part that is read in part is a layout problem too: a row item with no date, a chart with more labels than values,
    a month label or a panel count with a different form."""
    if rows is None or chart is None:
        rows, chart = _importkey_parse(doc)
    bad_months, bad_ports = [], []
    months, ports = chart_months(chart, bad_months), importkey_ports(doc, bad_ports)
    labels, vals = _importkey_chart(doc)
    problems = []
    if not months:
        problems.append("month chart not found")
    elif len(labels) != len(vals):
        problems.append(f"month chart has {len(labels)} labels and {len(vals)} values (no chart comparison)")
        months = {}
    elif bad_months:
        problems.append("month chart entry not read: " + ", ".join(bad_months[:3]))
    if not ports:
        problems.append("port panel not found")
    if bad_ports:
        problems.append("port panel count not read: " + ", ".join(bad_ports[:3]))
    # Row items of the page (not the script template, which starts with a quote) that the row parser did not read.
    items = 0
    for li in re.findall(r'<li class="dwnnor">(.*?)</li>', doc, re.S):
        cells = re.findall(r'<div class="dwncol ship[^"]*">(.*?)</div>', li, re.S)
        if len(cells) >= 7 and "_source" not in cells[0] and not strip_tags(cells[0]).startswith(("'", '"')):
            items += 1
    if not rows:
        problems.append("no visible rows found")
    elif items > len(rows):
        problems.append(f"{items - len(rows)} row items not read (the first cell is not a date of the form YYYY-MM-DD)")
    return {"rows": rows, "chart": months or None, "ports": ports, "problems": problems}


def lane_short(problems: list) -> str:
    """The parts of the page with a layout problem, as a short text for the health note: "chart, panel, rows"."""
    parts = []
    for p in problems or []:
        part = "chart" if p.startswith("month chart") else "panel" if p.startswith("port panel") else "rows"
        if part not in parts:
            parts.append(part)
    return ", ".join(parts)


def lane_buyer(consignee, prof: dict) -> str:
    """The class of a consignee name: asf, andymark, first, hidden, forwarder (a forwarder of the profile),
    or other (a different named buyer). The comparison ignores case, punctuation and extra spaces."""
    c = re.sub(r"[^a-z0-9*]+", " ", str(consignee or "").lower()).strip()
    hidden = {re.sub(r"[^a-z0-9*]+", " ", str(h).lower()).strip() for h in prof.get("hidden_markers", [""])} | {""}
    if c in hidden or re.fullmatch(r"[x* ]+", c):
        return "hidden"
    if re.search(r"(?:^| )a?a ?s ?f ?g(?:lo?|o)b", c):           # ASF GLOBAL, A.S.F. GLOBAL, ASF-GLOBAL, AASF GLOBAL, ASF GLBL, ASF GLOBA
        return "asf"
    if re.search(r"(?:^| )andy ?mark", c) or any(re.search(r"(?:^| )" + re.escape(str(n).lower()), c) for n in prof.get("consignee_names", [])):
        return "andymark"
    if re.search(r"for inspiration|(?:^| )(?:us|u s|united states) first(?: |$)|(?:^| )first robotics|(?:^| )f i r s t(?: |$)"
                 r"|^first(?: (?:law|inspires|hq|inc|c o)(?: .*)?)?$", c):
        return "first"
    m = re.match(r"to (?:the )?order(?: of)?(?: the)?(?: (.*))?$", c)
    if m:           # "TO ORDER", "TO THE ORDER OF SHIPPER", "TO THE ORDER OF ... BANK": the buyer is hidden
        rest = (m.group(1) or "").strip()
        if rest in ("", "shipper", "holder", "bearer") or re.search(r"\bbank\b", rest):
            return "hidden"
        return lane_buyer(rest, prof)
    if any(f in c for f in prof.get("forwarders", {})):
        return "forwarder"
    return "other"


def _touching(text: str, m) -> str:
    """The text of a match, with the letters and digits that touch it (10 on each side at most): 'PO12345AM-5901', 'AM-5901KOP'."""
    a, b = m.start(), m.end()
    while a > 0 and m.start() - a < 10 and text[a - 1].isalnum():
        a -= 1
    while b < len(text) and b - m.end() < 10 and text[b].isalnum():
        b += 1
    return one_line(text[a:b]).upper()


def am_after_hour(text: str, m) -> str:
    """The hour, if an hour of 1 to 12 with no minutes stands directly before a match of an AM-59 pattern: "10" for
    "10AM-5901", "2" for "2 AM_5901". Empty text if not."""
    h = AM_HOUR_RX.search(text[max(0, m.start() - 12):m.start()])
    return h.group(0).strip() if h else ""


def am_not_a_part(text: str, m, exact: bool) -> bool:
    """True if the text before a match of an AM-59 pattern shows that AM is not a part number: AM is a time of day
    or a radio band. exact: the match is of AM59_RX (the exact form). The result is the same for each form.
    Each form: a time with minutes ("9:15 AM-5901", "9:15 AM:5901"), a radio band ("FM/AM 5901"), and an hour with the
    end of a sentence ("10 AM. 5901 CTNS": a full stop and a space after AM).
    Only a colon makes a time with minutes. A decimal number with a full stop is not a time ("9.15 AM-5901" is a watch word).
    The exact form after an hour stays a watch word ("8 AM-5901"). For an uncertain form after an hour the function
    gives False: the caller makes the hit weak (see am_after_hour)."""
    before = text[max(0, m.start() - 12):m.start()]
    if AM_BAND_RX.search(before) or AM_CLOCK_RX.search(before):
        return True
    return bool(am_after_hour(text, m)) and bool(re.match(r"A ?M ?\. ", m.group(0), re.I))


def _first(rx, text: str, exact: bool = False):
    """The first match of an AM-59 pattern that is a part number (see am_not_a_part), or None."""
    return next((m for m in rx.finditer(text) if not am_not_a_part(text, m, exact)), None)


def lane_hits(text: str, prof: dict) -> list[tuple[str, str, int]]:
    """The watch words in a goods text: a list of (kind, label, position). The first entry of each label only.
    strong: the list of round 50 (AM-59, KK-AM59, BIOCORE, ROUNDBALL, RUGBY) and KK-AM with hidden digits.
    part:   a different AndyMark part number (KK-AM + 4 digits, not 2499), AM- with X in place of the digits,
            or AM-59 in an uncertain form (AM-5901KOP, AM_5901, AM-5 901: see AM59_LOOSE_RX).
    plain:  ROUND BALL, and the strong game-piece words of the profile (not in the list of round 50).
    weak:   AM- with no digits, AM-59 with a fifth digit (AM-59010), AM-59 in an uncertain form after an hour of 1 to 12
            (10AM-5901), or AM-59 in a weak form (AM---5901, AM NO 5901, NOAM-5901, AM 5 901 CTNS: see AM59_WEAK_RX).
    AM after a time with minutes or after a radio band is not a watch word (am_not_a_part)."""
    hits: list[tuple[str, str, int]] = []
    for label, rx in LANE_STRONG:
        m = _first(rx, text, exact=True) if label == "AM-59" else rx.search(text)
        if m:
            found = one_line(m.group(0)).upper()
            hits.append(("strong", found if label == "AM-59" else label, m.start()))
    numbers = [(re.sub(r"\D", "", m.group(1)), m.start()) for m in KKAM_NUMBER_RX.finditer(text)]
    # A KK-AM with hidden digits next to the tile name is the tile number, if the text does not have KK-AM2499 for that name.
    tiles = max(0, len(TILE_NAME_RX.findall(text)) - sum(num == "2499" for num, _ in numbers))
    masked = list(LANE_MASKED_RX.finditer(text))
    if len(masked) > tiles:
        hits.append(("strong", "KK-AM (the digits are hidden)", masked[tiles].start()))
    for num, pos in numbers:
        if not num.startswith("59") and num != "2499":
            hits.append(("part", "KK-AM" + num, pos))
    rest = KKAM_ANY_RX.sub(lambda m: " " * len(m.group(0)), text)       # same length: the positions stay
    m = AM_MASKED_RX.search(rest)
    if m:
        hits.append(("part", "AM-XXXX (the digits are hidden)", m.start()))
    m = AM_BARE_RX.search(rest)
    if m:
        hits.append(("weak", "AM- (no digits)", m.start()))
    if not any(h[0] == "strong" and h[1].startswith("AM") for h in hits):       # the exact form AM-59 is not in the text
        found = [m for m in AM59_LOOSE_RX.finditer(rest) if not am_not_a_part(rest, m, False)]
        loose = next((m for m in found if not am_after_hour(rest, m)), None)        # a form with no hour before it comes first
        if loose:
            hits.append(("part", f"AM-59 in an uncertain form ('{_touching(rest, loose)}')", loose.start()))
        elif found:
            shown = _touching(rest, found[0])
            if not shown[:1].isdigit():
                shown = am_after_hour(rest, found[0]) + " " + shown
            hits.append(("weak", f"AM-59 in an uncertain form after a number that can be an hour ('{shown}')", found[0].start()))
        m = None if found else _first(AM59_LONG_RX, rest)
        if m:
            hits.append(("weak", f"AM-59 and a fifth digit ('{_touching(rest, m)}')", m.start()))
        m = None if found or m else _first(AM59_WEAK_RX, rest)
        if m:
            hits.append(("weak", f"AM-59 in a weak form ('{_touching(rest, m)}')", m.start()))
    if "ROUNDBALL" not in text.upper():
        m = ROUND_BALL_RX.search(text)
        if m:
            hits.append(("plain", "ROUND BALL", m.start()))
    known = {"ROUNDBALL", "ROUND BALL", "BIOCORE", "RUGBY"}
    for w, pts in (prof.get("desc_game_piece") or {}).items():
        if pts < LANE_PROFILE_POINTS or w.startswith("re:") or w.upper() in known:
            continue
        for m in re.finditer(_NB + _spaced(re.sub(r"\s+", "", w)), text, re.I):
            if w.lower() == "game piece" and text[max(0, m.start() - 6):m.start()].upper() == "BOARD ":
                continue        # "BOARD GAME PIECES" is a toy, not a game piece of the competition
            hits.append(("plain", w.upper(), m.start()))
            break
    out, labels = [], set()
    for h in hits:
        if h[1] not in labels:
            labels.add(h[1])
            out.append(h)
    return out


def _plural(word: str) -> str:
    """The pattern of a word and its plural: "seal", "seals", "boxes"; "battery", "batteries"."""
    if len(word) > 2 and word[-1] in "yY" and word[-2] not in "aeiouAEIOU":
        return re.escape(word[:-1]) + "(?:y|ies)"
    return re.escape(word) + "(?:e?s)?"


def routine_words(text: str, prof: dict) -> list[str]:
    """The routine words of a goods text (round 51): the tool and hardware words (TOOL_WORDS) and the words of the profile
    list desc_routine. Full words only, also in the plural: "SEALS", "MOTOR", "BATTERIES". Not "HEADGEAR"."""
    words = list(TOOL_WORDS) + [str(w) for w in (prof.get("desc_routine") or {}) if w and not str(w).startswith("re:")]
    found = re.findall(r"\b(?:" + "|".join(_plural(w) for w in words) + r")\b", text, re.I)
    return list(dict.fromkeys(w.upper() for w in found))


def is_tool_word(word: str, prof: dict) -> bool:
    w = word.lower()
    return bool(TOOL_RX.fullmatch(w)) or any(r in w for r in (prof.get("desc_routine") or {}))


def one_word_mm(text: str, prof: dict) -> str:
    """The pattern of the 2026 piece ('( MM) ROUNDBALL'): one product word and a size in mm, and no other goods word.
    Returns the product word, or "". A routine part word of the profile (desc_routine) is not a product word.
    Packing words, bill words, references ("SC XXXXXXX") and words of X are not goods words.
    A material word before the product word ("PU FOAM BALL") is not a second goods word."""
    text = one_line(str(text or ""))[:LANE_CHECK_MAX]
    if not MM_RX.search(text):
        return ""
    rest = REF_RX.sub(" ", MM_RX.sub(" ", text))
    words = [w.strip("-'") for w in re.findall(r"[A-Za-z][A-Za-z'-]{2,}", rest)]
    words = [w for w in words if len(re.sub(r"[^A-Za-z]", "", w)) >= 3 and w.lower() not in NOT_GOODS
             and not re.fullmatch(r"[Xx-]+", w)]
    core = [w for w in words if w.lower() not in MATERIAL_WORDS]
    if len(core) == 0 and len(words) == 1:
        core = words
    if len(core) != 1:
        return ""
    w = core[0].lower()
    return "" if any(r in w for r in (prof.get("desc_routine") or {})) else core[0].upper()


def _lane_text(row: dict) -> str:
    return one_line(str(row.get("description") or ""))


def lane_row_key(row: dict) -> str:
    """The key of a visible row: bill number, consignee and goods text (hash of the full text).
    A row with no bill number has the date and the shipper in place of the bill number."""
    tail = f"{sha(str(row.get('consignee') or ''))[:6]}|{sha(_lane_text(row))[:10]}"
    if row.get("bol"):
        return f"{row['bol']}|{tail}"
    return f"|{row.get('arrival_date', '')}|{sha(str(row.get('shipper') or ''))[:6]}|{tail}"


def lane_content_key(row: dict) -> str:
    """The key of a row without its bill number. It finds a row again when the site adds the bill number later."""
    return lane_row_key(dict(row, bol=""))


def lane_row_check(row: dict, prof: dict, us_ports: tuple = LANE_US_PORTS, west_level: str = "ALERT") -> dict:
    """Lane rules 1 and 2 of round 50 for one visible row. The check reads the full goods text.
    Round 51: a row of lane rule 1 with a hidden consignee gives a NOTE, not an ALERT, if the goods text has one or more
    routine words (routine_words()), no watch word and no product word. A product word is the word of the pattern
    "one product word and a size in mm", a game-piece word of GAME_WORD_RX (BALL, INFLATABLE, FOAM), or a word that ends
    with BALL or BALLS (FOOTBALL, BASKETBALLS). A hidden consignee
    with an empty goods text, or with a text that has no routine word, keeps the ALERT.
    Returns {level: ALERT, NOTE or "", why: [causes], buyer, words: [watch words], pos: place of the first watch word or None}.
    us_ports: the US ports of unlading of lane rule 1 (sources.json can give a different list for one page: "lane_us_ports").
    west_level: the level of a row that agrees with lane rule 1 through its US port only (sources.json: "lane_west_level")."""
    text = _lane_text(row)[:LANE_CHECK_MAX]
    buyer = lane_buyer(row.get("consignee"), prof)
    origin, us = _squash(row.get("origin_port")), _squash(row.get("us_port"))
    tw_ports = tuple(prof.get("taiwan_ports", ["kaohsiung", "keelung", "taipei", "taichung"])) + LANE_TAIWAN_MORE
    taiwan = any(_squash(p) in origin for p in tw_ports)
    west = any(_squash(p) in us for p in us_ports)
    hits, product = lane_hits(text, prof), one_word_mm(text, prof)
    known = bool(KNOWN_FREIGHT_RX.search(text))
    other_text = KNOWN_FREIGHT_RX.sub(" ", TILE_NAME_RX.sub(" ", text)) if known else text
    game_word = GAME_WORD_RX.search(other_text) if known else None
    known_only = known and not hits and not product and not game_word      # the bill has the tile text and no other watched goods
    watched = buyer in ("asf", "andymark", "first", "hidden")
    who = {"asf": "ASF GLOBAL", "andymark": "ANDYMARK", "first": "FIRST", "hidden": "hidden or empty"}.get(buyer, "")
    routine = routine_words(text, prof)
    tools = bool(TOOL_RX.search(text)) or bool(routine) or any(r in text.lower() for r in (prof.get("desc_routine") or {}))
    routine_only = (buyer == "hidden" and bool(routine) and not hits and not product and not GAME_WORD_RX.search(text)
                    and not BALL_END_RX.search(text))
    why, level = [], ""

    def up(new: str) -> str:
        return new if _LEVELS.get(new, 0) > _LEVELS[level] else level

    strong = [h[1] for h in hits if h[0] == "strong"]
    general = [h[1] for h in hits if h[0] in ("part", "plain")]
    weak = [h[1] for h in hits if h[0] == "weak"]
    if strong:
        level = "ALERT"
        why.append("lane rule 2: the goods text has " + ", ".join(strong))
    if general and (watched or buyer == "forwarder"):
        level = "ALERT"
        why.append("lane rule 2: the goods text has " + ", ".join(general))
    elif general:
        shown = [h[1] for h in hits if h[0] == "part" or (h[0] == "plain" and not tools)]
        if shown:
            level = up("NOTE")
            why.append("the goods text has " + ", ".join(shown) + ", but the row names a different buyer")
    if weak:
        level = up("NOTE")
        why.append("the goods text has " + ", ".join(weak))
    if product and buyer in ("other", "forwarder") and is_tool_word(product, prof):
        level = up("NOTE")
        why.append(f"the goods text is one product word ({product}) and a size in mm, but {product} is a tool or hardware word "
                   "and the row names a different buyer")
    elif product:
        level = "ALERT"
        why.append(f"lane rule 2: the goods text is one product word ({product}) and a size in mm")
    if (taiwan or west) and watched:
        why.append("lane rule 1: " + " and ".join((["Taiwan port of loading"] if taiwan else []) + (["US west coast port of unlading"] if west else []))
                   + f", and the consignee is {who}")
        if known_only:
            level = up("NOTE")
        elif routine_only:
            why.append("the goods text has routine words (" + ", ".join(routine[:ROUTINE_SHOWN]) + "), no watch word and no product word: "
                       "with a hidden consignee this is a NOTE, not an ALERT")
            level = up("NOTE")
        elif taiwan or level == "ALERT":
            level = "ALERT"
        else:
            level = up(west_level if west_level in _LEVELS else "ALERT")
    if known_only:
        why.append("the goods text has KK-AM2499 or 'FTC soft tiles' and no other watched goods: known AndyMark freight (floor tiles), not the game piece")
        level = up("NOTE")
    elif known:
        why.append("the goods text has KK-AM2499 or 'FTC soft tiles' (known AndyMark freight, floor tiles)"
                   + (f" and other goods ({one_line(game_word.group(0)).upper()})" if game_word else " and a watch word"))
        level = up("NOTE")
    pos = min((h[2] for h in hits), default=None)
    words = sorted({h[1] for h in hits if h[0] != "weak"} | ({f"{product} + mm"} if product else set()))
    return {"level": level, "why": why, "buyer": buyer, "words": words, "pos": pos}


def lane_row_text(row: dict) -> str:
    """One row as text for a line. Each value has a length limit."""
    return (f"{cut(row.get('arrival_date', ''), 12)} {cut(row.get('shipper', ''), 80)} > {cut(row.get('consignee') or '(hidden)', 80)}: "
            f"{_lane_text(row)[:110]}; {cut(row.get('origin_port', ''), 50)} > {cut(row.get('us_port', ''), 50)}; "
            f"bill {cut(row.get('bol') or '(none)', 60)}")


def lane_goods_detail(row: dict, pos: int | None) -> str:
    """The goods text for the detail of an event: the start of the text, and the part near the first watch word
    if the word is not in the start."""
    text = _lane_text(row)
    out = "goods text" + (f" ({len(text)} characters, the start)" if len(text) > 360 else "") + ": " + text[:360]
    if pos is not None and pos > 300:
        a = max(0, pos - 100)
        out += f"\ngoods text near the watch word (character {pos + 1}): " + ("..." if a else "") + text[a:pos + 200]
    return out


def lane_row_flag(row: dict) -> dict:
    """The flag (one line and one event) of one bill, or of one row with no bill number.
    row: {group: the bill number, or "|" and the row key; pages: each page that showed it in this poll; level; head; causes;
    count (optional): the count of the new rows of the group;
    top and tail: the parts of the detail text before and after the causes;
    keys: the content keys of the rows (lane_join() compares them when one page shows the row with no bill number);
    nobill_pages (optional): the pages that show the row with no bill number, when a different page shows the bill number;
    also (optional): {pages, level}: the tracker saw the bill in an earlier poll on these other pages, with this level.
    A row with "also" gives a NOTE that names the earlier pages (round 51: no second ALERT for one bill in a later poll)}."""
    pages, bill = row["pages"], not row["group"].startswith("|")
    what = "bill" if bill else "row"
    if row.get("also"):
        also = row["also"]
        n = row.get("count", 1) if not bill else 1         # rows with no bill number of one bill of an earlier poll (round 52)
        title = (f"lane watch {' and '.join(pages)}: " + (f"bill {cut(row['group'], 60)}" if bill else "a row with no bill number" if n < 2
                                                           else f"{n} rows with no bill number")
                 + f" {'is' if n < 2 else 'are'} now on {'this page' if len(pages) == 1 else 'these pages'} also. "
                 + (f"The tracker saw this {what}" if n < 2 else "The tracker saw the bill of these rows") + " in an earlier poll on page "
                 f"{' and '.join(also['pages'])} (level {also['level']}). The level is not higher and {'the row has' if n < 2 else 'the rows have'} no new watch word: "
                 f"this line is information only. Row: {row['head']}.")
    else:
        title = f"lane watch {' and '.join(pages)}: {row['head']}. Cause: " + "; ".join(row["causes"]) + "."
        if len(pages) > 1:
            title += f" {len(pages)} pages show this {what} in this poll: it is one {what}."
        if bill and row.get("nobill_pages"):
            title += f" Page {' and '.join(row['nobill_pages'])} shows the row with no bill number."
    return {"level": row["level"], "kind": "lane_row" if row["level"] == "ALERT" else "lane_row_note", "title": title,
            "detail": ("page: " if len(pages) == 1 else "pages: ") + ", ".join(pages) + "\n" + row["top"] + "\n"
                      + "\n".join(row["causes"]) + row["tail"], "row": row}


def lane_join(reads: list[dict]) -> list[tuple[str, dict]]:
    """Round 51: the flags of all pages of one run, as (page address, flag), in the sequence of the pages.
    reads: one {slug, url, flags} for each page (lane_poll). One bill that 2 or more pages show in this run gives one flag:
    the same bill number, or the same row key if the row has no bill number. A row with a bill number on one page and with
    no bill number on a different page is one row too: the same content key (date, shipper, consignee, goods text).
    The flag has the highest level of the pages and the causes of all pages, and its text names each page.
    Round 52: each row with no bill number that has the same content key as a row of a bill of this run is a row of that bill
    (a bill with 5 rows on page A and the same 5 rows with no bill number on page B give one flag, not 5).
    Each other flag stays as it is."""
    out: list[list | None] = []
    place: dict[str, int] = {}          # group -> index in out
    by_key: dict[str, list[int]] = {}   # content key of a row -> indexes in out

    def merge(i: int, url_b: str, f: dict) -> None:
        """Joins the flag f of the page url_b with the flag at index i."""
        url, first = out[i]
        a, row = first["row"], f["row"]
        a_bill, bill = not a["group"].startswith("|"), not row["group"].startswith("|")
        # the text of the page with the highest level. With the same level: a full line before a line for an earlier
        # poll, and a row with its bill number before a row with no bill number.
        higher = _LEVELS[row["level"]] - _LEVELS[a["level"]]
        rank = lambda x: (not x.get("also"), not x["group"].startswith("|"))
        best = row if higher > 0 or (higher == 0 and rank(row) > rank(a)) else a
        pages = a["pages"] + [p for p in row["pages"] if p not in a["pages"]]
        causes = list(dict.fromkeys(a["causes"] + row["causes"]))
        nobill = list(a.get("nobill_pages") or [])
        if a_bill != bill:
            nobill += [p for p in (a if bill else row)["pages"] if p not in nobill]
        group = a["group"] if a_bill or not bill else row["group"]
        top, head = best["top"], best["head"]
        if a_bill != bill and best["group"].startswith("|"):       # the text names the bill number that the other page shows
            if top.endswith("\nbill: "):
                top += cut(group, 60)
            if head.endswith("bill (none)"):
                head = head[:-len("(none)")] + cut(group, 60)
        keys = list(dict.fromkeys((a.get("keys") or []) + (row.get("keys") or [])))
        out[i] = [url_b if best is row else url,
                  lane_row_flag(dict(best, group=group, pages=pages, causes=causes, keys=keys, top=top, head=head, nobill_pages=nobill))]

    for rd in reads:
        for f in rd.get("flags") or []:
            row = f.get("row")
            if not row:
                out.append([rd["url"], f])
                continue
            bill = not row["group"].startswith("|")
            i = place.get(row["group"])
            if i is None:       # one side has the bill number and the other side has not: compare the content keys
                i = next((j for k in row.get("keys") or [] for j in by_key.get(k, [])
                          if out[j][1]["row"]["group"].startswith("|") == bill and rd.get("slug") not in out[j][1]["row"]["pages"]), None)
            if i is None:
                i = len(out)
                out.append([rd["url"], f])
            else:
                merge(i, rd["url"], f)
            place.setdefault(row["group"], i)
            place.setdefault(out[i][1]["row"]["group"], i)
            for k in row.get("keys") or []:
                if i not in by_key.setdefault(k, []):
                    by_key[k].append(i)
    # Round 52: the other rows with no bill number of a bill. The loop above joins one row of a page with the bill.
    for i, x in enumerate(out):
        if not x or not x[1].get("row") or x[1]["row"]["group"].startswith("|"):
            continue
        for k in list(x[1]["row"].get("keys") or []):
            for j in by_key.get(k, []):
                y = out[j]
                if j != i and y and y[1]["row"]["group"].startswith("|"):
                    merge(i, y[0], y[1])
                    out[j] = None
    return [(x[0], x[1]) for x in out if x]


def port_count(ports: dict | None, name: str) -> int | None:
    """The count of a port in a panel, or None if the panel does not show the port."""
    hits = [n for p, n in (ports or {}).items() if _squash(name) in _squash(p)]
    return sum(hits) if hits else None


def panel_text(ports: dict | None) -> str:
    """A port panel as text, the highest count first (the order of the page)."""
    return "; ".join(f"{p} {n}" for p, n in sorted((ports or {}).items(), key=lambda kv: (-kv[1], kv[0])))


def lane_state_clean(st) -> tuple[dict, list[str]]:
    """A copy of the stored state with the right form, and the names of the parts that had a wrong form.
    A part with a wrong form becomes an empty value. If the list of seen rows is lost, the next read is a first read.
    The lists of bill marks ("bills", "nobill"): a mark with a wrong form (example: an entry of "words" that is not text) is
    dropped, and the other marks stay. The next read is a first read only if the part is not a list."""
    bad: list[str] = []
    try:
        st = json.loads(json.dumps(st)) if isinstance(st, dict) else {}
    except Exception:
        st, bad = {}, ["file"]

    def is_count_map(v) -> bool:
        return isinstance(v, dict) and all(isinstance(n, int) and not isinstance(n, bool) for n in v.values())

    def is_texts(v) -> bool:
        return isinstance(v, list) and all(isinstance(w, str) for w in v)

    def is_mark(x, key: str) -> bool:
        return (isinstance(x, dict) and isinstance(x.get(key), str) and isinstance(x.get("level", ""), str) and x.get("level", "") in _LEVELS
                and is_texts(x.get("words", [])) and is_texts(x.get("keys", [])))

    lost: list[str] = []            # lists of bill marks that are lost in full
    checks = (("seen", is_texts, []),
              ("bills", "bol", []), ("nobill", "key", []),
              ("months", lambda v: isinstance(v, dict) and all(isinstance(m, dict) and isinstance(m.get("bills"), list)
                                                               and isinstance(m.get("rows"), list) for m in v.values()), {}),
              ("port_seen", is_count_map, {}))
    for key, ok, empty in checks:
        if key in st and isinstance(ok, str):           # a list of bill marks: drop each mark with a wrong form
            if isinstance(st[key], list):
                good = [x for x in st[key] if is_mark(x, ok)]
                if len(good) != len(st[key]):
                    bad.append(key)
                st[key] = good
            else:
                bad.append(key)
                lost.append(key)
                st[key] = empty
        elif key in st and not ok(st[key]):
            bad.append(key)
            st[key] = empty
        st.setdefault(key, empty)
    hist = st.get("history", [])
    good = []
    if not isinstance(hist, list):
        hist = []
        bad.append("history")
    for h in hist:
        if (isinstance(h, dict) and (h.get("chart") is None or is_count_map(h["chart"])) and (h.get("ports") is None or is_count_map(h["ports"]))
                and isinstance(h.get("rows", []), list) and all(isinstance(r, dict) for r in h.get("rows", []))):
            good.append(h)
        elif "history" not in bad:
            bad.append("history")
    st["history"] = good
    if {"seen", "file"} & set(bad) or lost:
        st["rows_init"] = False
    return st, bad


def lane_other_marks(slugs) -> dict:
    """Round 51: the bills, and the rows with no bill number, in the stored state of other lane pages (the polls before this run).
    Returns {"bills": {bill number: mark}, "nobill": {row key: mark}, "keys": {content key of a row: bill number}},
    mark = {level, words, pages, line}: the highest level, all watch words, the pages that have the bill, and line: True if
    one of the pages printed a line for the bill (False: each page stored the bill at its first read, with no line).
    The function reads the state files. It makes no request and writes no file."""
    out: dict[str, dict] = {"bills": {}, "nobill": {}, "keys": {}}
    for slug in slugs:
        try:
            st = lane_state_clean(load_state(lane_state_id(slug)))[0]
        except Exception:       # a state file that is not readable gives no mark
            continue
        for part, key in (("bills", "bol"), ("nobill", "key")):
            for b in st[part]:
                m = out[part].setdefault(b[key], {"level": "", "words": [], "pages": [], "line": False})
                m["level"] = max(m["level"], b.get("level", ""), key=lambda x: _LEVELS.get(x, 0))
                m["words"] = sorted(set(m["words"]) | {w for w in b.get("words", []) if isinstance(w, str)})
                m["line"] = m["line"] or b.get("line", True) is not False      # a mark of an older state has no "line": a line was printed
                if slug not in m["pages"]:
                    m["pages"].append(slug)
                for k in b.get("keys", []) if part == "bills" else []:
                    out["keys"].setdefault(k, b[key])
    return out


def lane_other_mark(other: dict | None, bol: str, items: list) -> dict | None:
    """The mark of one bill (or of its rows with no bill number) in the marks of the other pages, or None.
    A row with no bill number on one side is found by its content key: the other page can have the row with no bill number,
    or (if this page has no bill number) with a bill number."""
    if not other:
        return None
    if bol and bol in other.get("bills", {}):
        return other["bills"][bol]
    found = []
    for k in (lane_content_key(r) for r, _ in items):
        if k in other.get("nobill", {}):
            found.append(other["nobill"][k])
        elif not bol and other.get("keys", {}).get(k) in other.get("bills", {}):
            found.append(other["bills"][other["keys"][k]])
    if not found or len(found) != len(items):
        return None
    return {"level": max((f.get("level", "") for f in found), key=lambda x: _LEVELS.get(x, 0)),
            "words": sorted({w for f in found for w in f.get("words", [])}),
            "pages": list(dict.fromkeys(pg for f in found for pg in f.get("pages", []))),
            "line": any(f.get("line", True) is not False for f in found)}


def lane_check(slug: str, parsed: dict, st: dict | None, prof: dict, ts: str, port_alert: tuple = (),
               us_ports: tuple = LANE_US_PORTS, port_min_rise: dict | None = None, west_level: str = "ALERT",
               other: dict | None = None) -> tuple[dict, list[dict]]:
    """Round 50, lane rules 1 to 4. Compares one read of a page (lane_parse) with the stored state of the page.
    Returns (new state, list of {level, kind, title, detail}). The function writes nothing.
    port_alert: the ports of lane rule 4. port_min_rise: {port: value}, a rise below the value is a NOTE (default: each rise is an ALERT).
    us_ports, west_level: see lane_row_check().
    The first read of the rows stores them and gives a NOTE at most. A part that was not found gives no comparison.
    One bill gives one line in one poll. A bill that the tracker saw before gives a line again only if a new row of the
    bill has a higher level or a watch word that the rows before did not have.
    other: the marks of the other lane pages from the polls before this run (lane_other_marks()). A bill that is new on this
    page, but that a different page showed in an earlier poll, gives one NOTE that names the earlier page, not a second ALERT.
    It gives the full line only for a higher level or a new watch word, or if the other page stored the bill at its first
    read (then no line exists for the bill).
    A row with no bill number is the same row as a row with a bill number, if the content key is the same.
    A flag of a row has the key "row": the parts of its text. lane_join() uses them when 2 pages show one bill in one poll."""
    st, repaired = lane_state_clean(st)         # a copy: the caller keeps its state
    hist = st["history"]
    flags = []
    if repaired:
        text = (f"lane watch {slug}: the stored state had a wrong form ({', '.join(repaired)}). The tracker repaired it."
                + ("" if st.get("rows_init") else " The next read of the rows is a first read."))
        flags.append({"level": "NOTE", "kind": "lane_state", "title": text, "detail": text})
    rows, keys = [], set()
    for r in parsed.get("rows") or []:
        if isinstance(r, dict) and lane_row_key(r) not in keys:
            keys.add(lane_row_key(r))
            rows.append(r)

    # Lane rules 1 and 2: new visible rows, one group for each bill.
    known_keys = set(st["seen"])
    first = not st.get("rows_init")
    new_rows = [r for r in rows if lane_row_key(r) not in known_keys]
    checks = [(r, lane_row_check(r, prof, us_ports, west_level)) for r in new_rows]
    bills = {b["bol"]: b for b in st["bills"]}
    nobill = {b["key"]: b for b in st["nobill"]}
    bill_of_key = {k: b["bol"] for b in st["bills"] for k in b.get("keys", [])}        # content key of a row -> its bill number
    groups: dict[str, list] = {}
    # Round 52, pass 2: the rows with no bill number that are rows of one bill of a different lane page (an earlier poll)
    # are one group: they give one line, not one line for each row. Only a row that this page did not have before.
    other_keys, other_bills, other_rows = ((other or {}).get(k) or {} for k in ("keys", "bills", "nobill"))
    group_of_bill: dict[str, str] = {}
    for r, c in checks:
        gid = str(r.get("bol") or "")
        if not gid:
            gid, k = "|" + lane_row_key(r), lane_content_key(r)
            if other_keys.get(k) in other_bills and k not in other_rows and k not in bill_of_key and k not in nobill:
                gid = group_of_bill.setdefault(other_keys[k], gid)
        groups.setdefault(gid, []).append((r, c))
    if first and rows:
        match = [(r, c) for r, c in checks if c["level"]]
        text = (f"lane watch {slug}: first read. The tracker stored {len(rows)} visible rows. "
                + (f"{len(match)} {'row agrees' if len(match) == 1 else 'rows agree'} with lane rule 1 or lane rule 2 (no alert on the first read): "
                   + " // ".join(lane_row_text(r) + " (" + "; ".join(c["why"]) + ")" for r, c in match[:5]) if match
                   else "No row agrees with lane rule 1 or lane rule 2."))
        flags.append({"level": "NOTE", "kind": "lane_first_read", "title": text, "detail": text, "baseline": True})
    # Round 52: the bills first, then the rows with no bill number. A copy of a row of a bill with no bill number on the same
    # page gives no second line, and the line has the bill number (also if the copy is higher on the page).
    for gid, items in sorted(groups.items(), key=lambda kv: kv[0].startswith("|")):
        bol = "" if gid.startswith("|") else gid
        level = max((c["level"] for _, c in items), key=lambda x: _LEVELS[x])
        words = sorted({w for _, c in items for w in c["words"]})
        before = bills.get(bol) if bol else None
        if bol and before is None:      # the same rows were on the page with no bill number
            old = [nobill[lane_content_key(r)] for r, _ in items if lane_content_key(r) in nobill]
            if len(old) == len(items):
                before = {"level": max((o.get("level", "") for o in old), key=lambda x: _LEVELS[x]),
                          "words": sorted({w for o in old for w in o.get("words", [])}),
                          "line": any(o.get("line", True) is not False for o in old)}
        elif not bol:                   # the same row was on the page with a bill number
            before = next((bills[bill_of_key[k]] for k in (lane_content_key(r) for r, _ in items) if bill_of_key.get(k) in bills), None)
        # Round 51: the same bill in the stored state of a different lane page (an earlier poll).
        cross = lane_other_mark(other, bol, items)
        ref = before
        if cross is not None:
            ref = {"level": max(cross.get("level", ""), (before or {}).get("level", ""), key=lambda x: _LEVELS.get(x, 0)),
                   "words": sorted(set(cross.get("words", [])) | set((before or {}).get("words", [])))}
        again = ref is not None and (_LEVELS[level] > _LEVELS.get(ref.get("level", ""), 0) or not set(words) <= set(ref.get("words", [])))
        also = None             # the bill is new on this page only: a different page showed it in an earlier poll
        quiet = False           # the bill is new on this page only: a different page stored it at its first read, with no line
        if before is None and cross is not None and not again:
            if cross.get("line", True) is not False:
                also = {"pages": list(cross.get("pages", [])), "level": cross.get("level", "")}
            else:
                quiet = True
        line = not first and bool(level) and (ref is None or again or bool(also) or quiet)
        if line:
            r, c = max(items, key=lambda rc: _LEVELS[rc[1]["level"]])
            causes = list(dict.fromkeys(w for _, x in items for w in x["why"]))
            what = "bill" if bol else "row"
            if also:
                causes.append(f"the tracker saw this {what} in an earlier poll on page {' and '.join(also['pages'])} (level {also['level']})")
            elif quiet:
                causes.append(f"page {' and '.join(cross.get('pages', []))} stored this {what} at its first read and printed no line for it: "
                              "this is the first line for it")
            elif before is not None:
                causes.append("the tracker saw this bill before; the new row has a higher level or a new watch word")
            elif cross is not None:
                causes.append(f"the tracker saw this {what} in an earlier poll on page {' and '.join(cross.get('pages', []))}; "
                              "the new row has a higher level or a new watch word")
            sc = None
            try:
                import correlate
                sc = correlate.score(dict(r, source="importkey"), prof)
            except Exception:
                pass
            head = (f"new row {lane_row_text(r)}" if len(items) == 1
                    else f"{len(items)} new rows " + (f"of bill {cut(bol, 60)}" if bol else "with no bill number")
                    + f". First row with a cause: {lane_row_text(r)}")
            if also:
                head = lane_row_text(r) + (f" ({len(items)} rows of the bill are new on the page)" if len(items) > 1 else "")
            flags.append(lane_row_flag({
                "group": gid, "pages": [slug], "level": "NOTE" if also else level, "head": head, "causes": causes, "also": also,
                "count": len(items),
                "keys": list(dict.fromkeys(lane_content_key(x) for x, _ in items)),
                "top": lane_goods_detail(r, c["pos"]) + f"\nroute: {cut(r.get('origin_port', ''))} > {cut(r.get('us_port', ''))}\nbill: {cut(r.get('bol', ''), 60)}",
                "tail": (f"\ncorrelation: combined {sc['combined']} ({sc['label']}), AndyMark {sc['andymark']}, "
                         f"game piece {sc['game_piece']}" if sc else "")
                        + ("\nall new rows of the bill:\n" + "\n".join(lane_row_text(x) for x, _ in items[:8]) if len(items) > 1 else "")}))
        # the state of the bill: the highest level and all watch words of its rows (also of the rows on a different page),
        # the content keys of its rows, and "line": True if this page printed a line for the bill (now or before)
        if ref is not None:
            level = max(level, ref.get("level", ""), key=lambda x: _LEVELS.get(x, 0))
            words = sorted(set(words) | set(ref.get("words", [])))
        line = line or (before is not None and before.get("line", True) is not False)
        if bol:
            keys = list(dict.fromkeys(list((bills.get(bol) or {}).get("keys", [])) + [lane_content_key(r) for r, _ in items]))[-LANE_BILL_KEYS:]
            bills.pop(bol, None)
            bills[bol] = {"bol": bol, "level": level, "words": words, "keys": keys, "line": line}
            bill_of_key.update((k, bol) for k in keys)      # a copy of the row with no bill number, lower on the page, is the same row
        else:
            for r, c in items:
                nobill[lane_content_key(r)] = {"key": lane_content_key(r), "level": c["level"], "words": c["words"], "line": line}
    if rows:
        st["rows_init"] = True
        st["seen"] = (st["seen"] + [lane_row_key(r) for r in new_rows])[-LANE_SEEN_MAX:]
        st["bills"] = list(bills.values())[-LANE_BILLS_MAX:]
        st["nobill"] = list(nobill.values())[-LANE_BILLS_MAX:]
        months = st["months"]
        for r in rows:
            m = months.setdefault(str(r.get("arrival_date", ""))[:7], {"bills": [], "rows": []})
            if r.get("bol") and r["bol"] not in m["bills"]:
                m["bills"].append(r["bol"])
            if lane_row_key(r) not in m["rows"]:
                m["rows"].append(lane_row_key(r))
        st["months"] = {k: months[k] for k in sorted(months)[-LANE_MONTHS:]}

    # Lane rule 3: the chart count of the newest 2 months (information).
    chart = parsed.get("chart")
    old_chart = next((h["chart"] for h in reversed(hist) if h.get("chart")), None)
    if chart and old_chart:
        for m in sorted(chart)[-2:]:
            was = old_chart.get(m, 0)
            if abs(chart[m] - was) >= 2:
                text = (f"lane watch {slug}: the chart count of {m} changed from {was} to {chart[m]} "
                        f"({chart[m] - was:+d}) between 2 polls.")
                flags.append({"level": "NOTE", "kind": "lane_chart", "title": text, "detail": text})

    # Lane rule 4: a rise of the count of a watched port in the port panel (the ASF page).
    # The count must be above the highest count of the last LANE_PORT_READS reads. A port that leaves the panel
    # (the panel shows 5 ports) and comes back with a count that is not higher gives nothing.
    ports = parsed.get("ports")
    past_panels = [h["ports"] for h in hist if h.get("ports")][-LANE_PORT_READS:]
    if ports:
        for name in port_alert:
            n = port_count(ports, name)
            if n is None:
                continue
            past = [c for c in (port_count(p, name) for p in past_panels) if c is not None]
            base = max(past) if past else st["port_seen"].get(name)
            text = ""
            if past_panels and base is None:
                text, level = f"lane watch {slug}: {name} is new in the port panel with a count of {n}.", "ALERT"
            elif past_panels and n > base:
                level = "ALERT" if n - base >= int((port_min_rise or {}).get(name, 1)) else "NOTE"
                text = f"lane watch {slug}: the port panel count of {name} rose from {base} to {n} ({n - base:+d})."
            if text:
                flags.append({"level": level, "kind": "lane_port" if level == "ALERT" else "lane_port_note", "title": text,
                              "detail": text + "\npanel now: " + panel_text(ports) + "\npanel before: " + panel_text(past_panels[-1])})
            st["port_seen"][name] = n

    hist.append({"ts": ts, "chart": chart, "ports": ports, "problems": parsed.get("problems") or [],
                 "rows": [dict(r, description=_lane_text(r)[:LANE_TEXT_MAX]) for r in rows]})
    st.update({"slug": slug, "history": hist[-LANE_HISTORY:], "last_ok": ts})
    st.setdefault("first_ok", ts)
    return st, flags


def lane_state_id(slug: str) -> str:
    return "importkey_lane_" + re.sub(r"[^a-z0-9-]", "_", slug.lower())


def lane_poll(c: dict, url: str, doc: str, rows: list, chart: dict, prof: dict, ts: str, others: tuple = ()) -> dict:
    """Round 50, lane rules, for one page that h_importkey read. Compares the page with data/state/importkey_lane_<slug>.json.
    Returns the read of the page: {slug, url, state, flags, problems}. The function writes no file and prints no line:
    lane_finish() does this after the last page, because one bill on 2 pages gives one line (round 51).
    others: the names of the other lane pages. The function reads their state files (the polls before this run): a bill that
    one of them showed in an earlier poll gives no second ALERT on this page (see lane_check)."""
    slug = c["slug"]
    parsed = lane_parse(doc, rows, chart)
    min_rise = c.get("lane_port_min_rise") if isinstance(c.get("lane_port_min_rise"), dict) else None
    other = lane_other_marks([o for o in others if o != slug]) if others else None
    st, flags = lane_check(slug, parsed, load_state(lane_state_id(slug)), prof, ts, tuple(c.get("lane_port_alert", ())),
                           tuple(c.get("lane_us_ports", LANE_US_PORTS)), min_rise, str(c.get("lane_west_level", "ALERT")), other)
    return {"slug": slug, "url": url, "state": st, "flags": flags, "problems": parsed["problems"]}


def lane_finish(src: dict, run: Run, reads: list[dict]) -> list[tuple[str, str]]:
    """Round 51: the end of the lane watch of one run, for the reads of lane_poll(). Stores the state of each page,
    writes the events and prints the lines. One bill gives one line and one event, also if 2 pages show it (lane_join()).
    Returns the warnings for the health table: (kind, short text), kind "layout" (the page), "state" (the state file
    was repaired) or "fault"."""
    warn: list[tuple[str, str]] = []
    for rd in reads:
        try:
            save_state(lane_state_id(rd["slug"]), rd["state"])
        except Exception as e:      # the lines of the page come also if its state file is not written
            warn.append(("fault", f"{rd['slug']}: {type(e).__name__}: {e}"[:100]))
        if any(f["kind"] == "lane_state" for f in rd["flags"]):
            warn.append(("state", rd["slug"]))
    for url, f in lane_join(reads):
        run.flag(src, f["level"], f["kind"], f["title"], url, f["detail"], baseline=f.get("baseline", False))
    for rd in reads:
        if rd["problems"]:
            print(cut(f"NOTE lane watch {rd['slug']}: the page layout is not as expected ({', '.join(rd['problems'])}). "
                      "The tracker made no comparison for this part.", LINE_MAX), flush=True)
            warn.append(("layout", f"{rd['slug']} ({lane_short(rd['problems'])})"))
    return warn


def lane_report(slug: str, st: dict, port_alert: tuple = ()) -> list[str]:
    """The lines of data/REPORT.md for one page of the lane watch: chart, port panel, visible rows, month table."""
    st = lane_state_clean(st)[0]
    hist = st["history"]
    if not hist:
        return [f"### ImportKey page `{slug}`", "", "No stored read.", ""]
    last = hist[-1]
    chart = next((h["chart"] for h in reversed(hist) if h.get("chart")), None) or {}
    ports = next((h["ports"] for h in reversed(hist) if h.get("ports")), None) or {}
    L = [f"### ImportKey page `{slug}`", "",
         f"Last read: {last.get('ts', '')}. Stored reads: {len(hist)} (the file keeps {LANE_HISTORY} at most).",
         "- Layout problems of the last read: " + (", ".join(last.get("problems") or []) or "none") + ".",
         "- Month chart (shipments for each month): " + ("; ".join(f"{m} {n}" for m, n in sorted(chart.items())) or "not found") + ".",
         "- Port panel (the highest count first): " + (panel_text(ports) or "not found") + "."]
    hidden = [p for p in port_alert if ports and port_count(ports, p) is None]
    if hidden:
        L.append(f"- Watched ports that the panel does not show: {', '.join(hidden)}. The panel shows {len(ports)} ports. The tracker cannot read "
                 "the count of a port below them: lane rule 4 gives a line for such a port only when the port comes into the panel.")
    L += ["", "| Date | Shipper | Consignee | Goods text | Ports | Bill |", "|---|---|---|---|---|---|"]
    cell = lambda s, n: str(s or "").replace("|", "/")[:n]
    for r in last.get("rows") or []:
        L.append(f"| {cell(r.get('arrival_date'), 10)} | {cell(r.get('shipper'), 34)} | {cell(r.get('consignee'), 26) or '(hidden)'} | "
                 f"{cell(r.get('description'), 90)} | {cell(r.get('origin_port'), 22)} > {cell(r.get('us_port'), 26)} | {cell(r.get('bol'), 20)} |")
    if not last.get("rows"):
        L.append("| - | - | - | no visible row in the last read | - | - |")
    months = st["months"]
    L += ["", "| Month | Chart count | Distinct bills in the rows that the tracker saw | Distinct rows that the tracker saw |", "|---|---|---|---|"]
    more_rows = more_bills = False
    for m in sorted(set(months) | set(sorted(chart)[-3:])):
        b, r = len(months.get(m, {}).get("bills", [])), len(months.get(m, {}).get("rows", []))
        L.append(f"| {m} | {chart.get(m, '-')} | {b} | {r} |")
        more_rows |= m in chart and r > chart[m]
        more_bills |= m in chart and b > chart[m]
    L += ["", "Reading: the page shows the newest rows only, thus the counts of the tracker are a lower limit. "
          + ("The tracker saw more distinct bills than the chart count of a month: the chart does not count bills, or the chart is behind the rows. " if more_bills
             else "The tracker saw more distinct rows than the chart count of a month: the chart does not count rows, or the chart is behind the rows. " if more_rows
             else "No month has more seen rows or bills than its chart count: no conclusion at this time. ")
          + "If the chart count stays equal to the count of distinct bills while one bill has many rows, the chart counts bills, not rows.", ""]
    return L


def round50_lines(cfg: dict) -> list[str]:
    """The section "Round 50 watch rules" of data/REPORT.md. It reads the stored state only."""
    L = ["", "## 7. Round 50 watch rules", "",
         "Lane rules 1 to 4: the rival lane from Taiwan (3 ImportKey pages). Product rule: the typed weight of the product am-5901. "
         "The tracker prints a line that starts with ALERT or NOTE when a rule applies.", ""]
    for s in cfg.get("sources", []):
        if s.get("disabled"):
            continue
        for c in s.get("companies", []) if s.get("type") == "importkey" else []:
            if isinstance(c, dict) and c.get("lane_watch"):
                L += lane_report(c["slug"], load_state(lane_state_id(c["slug"])), tuple(c.get("lane_port_alert", ())))
        if s.get("product_watch"):
            st = load_state(s["id"])
            parts = product_parts(st.get("product_flat") if isinstance(st.get("product_flat"), dict) else st.get("flat") or {})
            L += [f"### Product data `{s['id']}`", ""]
            if st.get("product_missing") and parts["variants"]:
                L.append(f"- The answers have no product data since {st['product_missing']}. The lines below show the last stored product data.")
            for vid, v in parts["variants"].items():
                g = v.get("grams")
                num = to_number(g) is not None
                L.append(f"- Variant {v.get('sku') or vid} ('{v.get('title')}'): weight " + grams_text(g)
                         + (" (placeholder, no typed weight)" if is_placeholder(g) else
                            f" (the value can be a second placeholder: {odd_weight(g)})" if num and odd_weight(g) else
                            f" = {g / 1000:.2f} kg; with the padding factor of approximately {PADDING_FACTOR:g} (GUESS) the true mass can be "
                            f"approximately {g / 1000 / PADDING_FACTOR:.2f} kg" if num and g > 0 else "")
                         + f"; barcode {v.get('barcode') or 'none'}.")
            L += [f"- Options: {'; '.join(parts['options']) or 'none'}.", f"- Count of images: {len(parts['images'])}.", ""]
            if not parts["variants"]:
                L[-3:] = ["No stored read.", ""]
    return L


def _vessel_parse(doc: str) -> dict:
    """Voyage facts from one public vesselfinder.com vessel page."""
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", doc, flags=re.S)
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))
    out = {"destination": "", "eta": "", "arrived": "", "last_port": "", "last_port_atd": "", "area": ""}
    m = re.search(r"en route to the port of (.+?) , (?:sailing|and expected)", t)
    if m:
        out["destination"] = m.group(1).strip()
    m = re.search(r"expected to arrive there on ([A-Z][a-z]{2} \d{1,2}, \d\d:\d\d)", t)
    if m:
        out["eta"] = m.group(1)
    m = re.search(r"arrived at the port of (.+?) on ([A-Z][a-z]{2} \d{1,2}, \d\d:\d\d)", t)
    if m:
        out["arrived"] = f"{m.group(1).strip()} on {m.group(2)}"
    m = re.search(r"Last Port (.+?) ATD: ([A-Z][a-z]{2} \d{1,2}, \d\d:\d\d)", t)
    if m:
        out["last_port"], out["last_port_atd"] = m.group(1).strip(), m.group(2)
    m = re.search(r" is at (.+?) reported ", t)
    if m:
        out["area"] = m.group(1).strip()
    return out


def h_vessels(src: dict, run: Run) -> None:
    """Public vessel pages of vesselfinder.com for the ships of the service that carried the
    2026 game piece (Kaohsiung to Los Angeles). A new destination, port call or arrival makes
    an event. An arrival in Los Angeles tells you when to look for new import records
    (they become public about 4 to 7 days after the arrival)."""
    st = load_state(src["id"])
    vs = st.get("vessels", {})
    us_rx = re.compile(src.get("us_port_regex", r"los angeles|long beach"), re.I)
    load_rx = re.compile(src.get("load_port_regex", r"kaohsiung"), re.I)
    n_err, table = 0, []
    for v in src["vessels"]:
        imo, name = str(v["imo"]), v["name"]
        url = f"https://www.vesselfinder.com/vessels/details/{imo}"
        r = fetch(url)
        if r.blocked:
            return run.set_health(src, "blocked", f"HTTP {r.status} on {name}")
        if not r.ok:
            n_err += 1
            continue
        cur = _vessel_parse(r.text)
        old = vs.get(imo)
        table.append((name, imo, cur, url))
        changed = [k for k in ("destination", "arrived", "last_port") if old and old.get(k) != cur[k]]
        eta_day = lambda d: (d.get("eta") or "").split(",")[0]
        if old and not changed and eta_day(old) != eta_day(cur):
            changed.append("eta")
        if old is None or changed:
            where = cur["arrived"] and f"arrived at {cur['arrived']}" or \
                (cur["destination"] and f"sails to {cur['destination']}, forecast arrival {cur['eta']}") or \
                f"position area {cur['area']}"
            text = f"{cur['destination']} {cur['arrived']}"
            bonus = 0
            hint = ""
            if us_rx.search(text):
                bonus = 45
                hint = ("This ship lands containers in the US port that received the 2026 game piece. "
                        "Look for new import records 4 to 7 days after the arrival.")
            elif load_rx.search(f"{text} {cur['last_port']}"):
                bonus = 30
                hint = "This ship is at or was at the port that loaded the 2026 game piece (Kaohsiung)."
            run.emit(src, "vessel", f"Vessel {name}: {where}", url,
                     f"last port: {cur['last_port']} (left {cur['last_port_atd']})\n"
                     f"changed: {', '.join(changed) or 'first read'}\n{hint}\n{v.get('note', '')}",
                     baseline=old is None, bonus=bonus)
            with (DATA / "vessel_log.jsonl").open("a") as f:
                f.write(json.dumps(dict(cur, ts=run.ts, name=name, imo=imo), ensure_ascii=False) + "\n")
        vs[imo] = cur
    lines = ["# Vessel watch", "",
             f"Read at {run.ts}. Source: public pages of vesselfinder.com. Dates are UTC and come from the ship's radio signal (AIS).",
             "These ships are in the one weekly service that carried all known 2026 game piece shipments (Kaohsiung to Los Angeles).", "",
             "| Ship | IMO | Destination | Forecast arrival | Arrived at | Last port (left) |", "|---|---|---|---|---|---|"]
    for name, imo, cur, url in table:
        lines.append(f"| [{name}]({url}) | {imo} | {cur['destination'] or '-'} | {cur['eta'] or '-'} | "
                     f"{cur['arrived'] or '-'} | {cur['last_port'] or '-'} ({cur['last_port_atd'] or '-'}) |")
    (DATA / "VESSELS.md").write_text("\n".join(lines) + "\n")
    st.update({"vessels": vs, "last_ok": run.ts})
    save_state(src["id"], st)
    run.set_health(src, "ok" if not n_err else "error", f"{len(table)} vessel pages read, {n_err} page errors")


# --------------------------------------------------------------------------
# Round 42: checks of FIRST pages before kickoff (plan of round 40, polls A to D).
# The check functions get the page text and the old state. They make no request. The handlers make the requests.
# The pages are data only. The tracker never opens a file that a page or a post links. It records the address.
# --------------------------------------------------------------------------
# A = the piece is the rugby-shape ball of SSI. B = the Norfolk container is AndyMark's. All values are GUESS.
TABLE_A, TABLE_B = 0.56, 0.32   # start values of the tables of FINDINGS.md sections 0.40 and 0.41
MODEL_A, MODEL_B = 0.76, 0.64   # present estimates (first paragraph of FINDINGS.md, after round 47)
EVENT_BONUS = 15                # a change that is not a HIGH event
MAX_POST_READS = 3              # blog posts that one run reads (7 seconds for each)
MAX_POST_TRIES = 6              # runs that try to read one new post. Then a person must read it.
BAD_PAGE_RUNS = 2               # runs with a page that is not the expected page, before a HIGH event
NEW_BUDGET_S = 90.0             # time limit of one run for the requests of the checks of round 42
EXCEPTION_SIDES = 2             # box exception: this many sides of 11.5 to 12.5 in, or more
_NUM = r"(\d+(?:\.\d+)?)"
_INCH = r"(?:in\b\.?|inch(?:es)?\b|\"|”|″)"
_APPROX = r"(?:~|≈|approx(?:imately|\.)?|about)?\s*"
_BY = r"\s*[x×]\s*" + _APPROX
DIMS_RX = re.compile(_NUM + r"\s*" + _INCH + r"?" + _BY + _NUM + r"\s*" + _INCH + r"?" + _BY + _NUM + r"\s*" + _INCH, re.I)
LB_RX = re.compile(_NUM + r"\s*(?:lbs?|pounds?)\b", re.I)
LB_RANGE_RX = re.compile(_NUM + r"\s*(?:-|–|to)\s*" + _APPROX + _NUM + r"\s*(?:lbs?|pounds?)\b", re.I)
# The text in brackets after the box name. One pair of brackets can be inside, for example "(36 x 25 x 20 cm)".
BOX_RX = re.compile(r"Season[ -]Specifics?\s*[”\"'’]?\s*box\s*\(\s*((?:[^()]|\([^()]*\)){0,200})\)", re.I)
BOX_LOOSE_RX = re.compile(r"Season[ -]Specifics?\s*[”\"'’]?\s*(?:box\b)?(.{0,160})", re.I)
OTHER_BOX_RX = re.compile(r"\b(?:box(?:es)?|totes?|kits?|drive base|crates?|bags?|containers?)\b", re.I)
# Words for an inflatable piece. "pumped" (a common word in a post) is not in the pattern.
BOX_WORDS = {"pump": r"\bpump(?:s|ing)?\b", "inflat": r"inflat", "needle": r"\bneedles?\b", "deflat": r"deflat", "psi": r"\bpsi\b"}
POST_WORDS = dict(BOX_WORDS, **{"Season Specific": r"season[ -]specific", "lbs": r"\d\s*lbs?\b|\blbs\b",
                                "scoring element": r"scoring\s+element", "encrypted": r"encrypt", ".zip": r"\.zip\b"})
SIZE_WORD = "a size (a x b x c in)"
FILE_RX = re.compile(r"\.(pdf|zip|7z|step|stp|dwg|dxf|xlsx?|docx?|pptx?|csv|txt)([?#]|$)|blob\.core\.windows\.net", re.I)
DATE_RX = re.compile(r"^(January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}$")
_NO_TEXT_RX = re.compile(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>")


def plain_text(doc: str) -> str:
    """Text of a page: no script or style blocks, a new line for each tag, no empty lines.
    The baselines of round 40 (section hashes) use this form."""
    t = html.unescape(re.sub(r"(?s)<[^>]+>", "\n", _NO_TEXT_RX.sub(" ", doc)))
    lines = [re.sub(r"\s+", " ", l).strip() for l in t.split("\n")]
    return "\n".join(l for l in lines if l)


def one_line(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def sha_full(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8", "replace")).hexdigest()


def section(text: str, start: str, end: str) -> str:
    """The text from `start` to the first `end` after it, on one line. Empty if a mark is missing."""
    i = text.find(start)
    j = text.find(end, i + len(start)) if i >= 0 else -1
    return one_line(text[i:j]) if j > 0 else ""


def high_bonus(run: Run) -> int:
    """A bonus that puts an event in the alert list of the report, also if the alert score changes."""
    return max(60, int(run.cfg.get("alert_score", 40)) + 20)


def first_fetch(url: str) -> Fetched:
    """One request of the checks of round 42. All these requests of one run together get NEW_BUDGET_S seconds.
    When the time is used up, the function makes no request. The next scheduled run tries again."""
    host = urllib.parse.urlsplit(url).netloc
    left = NEW_BUDGET_S - _new_used[0]
    wait = max(0.0, HOST_DELAYS.get(host, HOST_DELAY_S) - (time.time() - _last_hit.get(host, 0)))
    if host not in _host_stopped and left - wait < MIN_REQUEST_S:
        return Fetched(0, b"", f"no request: the time limit of {NEW_BUDGET_S:g} s for the FIRST checks of one run is used up. "
                               "The next run tries again")
    t0 = time.time()
    r = fetch(url, timeout=25, same_host=True, deadline=t0 + left)
    _new_used[0] += time.time() - t0
    return r


def page_title(doc: str) -> str:
    m = re.search(r"(?is)<title[^>]*>(.*?)</title>", doc)
    return one_line(html.unescape(m.group(1))) if m else ""


def page_complete(doc: str) -> bool:
    """True if the HTML text has its end. A page that arrives cut does not have it."""
    return "</html>" in doc[-60000:].lower()


def page_problem(src: dict, doc: str) -> str:
    """"" if the answer is the expected page. If not: the cause. A maintenance page or an error page with HTTP 200
    does not have the title (title_regex) or the mark (mark_regex) of the page. A cut page does not have its end."""
    if not page_complete(doc):
        return "the page is not complete (no </html> at the end)"
    rx = src.get("title_regex")
    if rx and not re.search(rx, page_title(doc), re.I):
        return f"the page title is '{page_title(doc)[:80]}', and the expected title has '{rx}'"
    rx = src.get("mark_regex")
    if rx and not re.search(rx, plain_text(doc)):
        return f"the page does not have the mark '{rx}'"
    return ""


def bad_page(src: dict, run: Run, cause: str) -> None:
    """The answer has HTTP 200, but it is not the expected page. The stored state stays. No HIGH event in the first run:
    a server error page must not look like a change. After BAD_PAGE_RUNS runs one HIGH event tells a person to read the page."""
    st = load_state(src["id"])
    n = int(st.get("bad_pages", 0)) + 1
    st["bad_pages"] = n
    save_state(src["id"], st)
    name = src.get("name", src["id"])
    if n == BAD_PAGE_RUNS:
        run.emit(src, "page_unexpected", f"{name}: the answer was not the expected page in {n} runs. A person must read the page",
                 src["url"], f"Cause: {cause}.\nThe tracker kept the old state and made no comparison. "
                             "If FIRST changed the page, correct title_regex, mark_regex or the section marks in sources.json.",
                 bonus=high_bonus(run))
    run.set_health(src, "error", f"not the expected page ({cause}). The stored state was kept. Run {n} with this result.")


def posterior(lr: float, a: float = TABLE_A, b: float = TABLE_B) -> tuple[float, float]:
    """New A and new B after a likelihood ratio for A. B implies A, thus B moves by the same factor as A.
    The default start values are the values of the tables of FINDINGS.md."""
    odds = a / (1 - a) * lr
    a2 = odds / (1 + odds)
    return a2, round(a2, 2) * b / a     # B from A with 2 decimals, as the tables of FINDINGS.md do (E1: 0.60 x 0.32 / 0.56 = 0.34)


def box_texts(text: str) -> list[str]:
    """Texts that give the size or the weight of the Season Specific box. Only texts with a number."""
    t = one_line(text)
    out = [x for x in (one_line(m.group(1)) for m in BOX_RX.finditer(t)) if re.search(r"\d", x)]
    if not out:     # no number in brackets: read the words after "Season Specific box", to the name of the next box, tote or kit
        for m in BOX_LOOSE_RX.finditer(t):
            part = OTHER_BOX_RX.split(m.group(1))[0]
            if DIMS_RX.search(part) or LB_RX.search(part):
                out.append(one_line(part))
    return list(dict.fromkeys(out))


def box_in_brackets(text: str) -> bool:
    """True if a box text with a number is in brackets after the box name (the form of the earlier seasons)."""
    return any(re.search(r"\d", m.group(1)) for m in BOX_RX.finditer(one_line(text)))


def parse_box(s: str) -> dict:
    """"~18.25 in. x 12 in. x 11 in., ~8lbs" -> sides in inches, volume in cubic feet, weight in pounds.
    "8-10 lbs" and "8 to 10 lbs" give the middle value, and lb_range has the two values."""
    m, w, rg = DIMS_RX.search(s), LB_RX.search(s), LB_RANGE_RX.search(s)
    dims = [float(x) for x in m.groups()] if m else None
    lb_range = [float(rg.group(1)), float(rg.group(2))] if rg and float(rg.group(1)) < float(rg.group(2)) else None
    return {"text": one_line(s), "dims": dims,
            "cubic_feet": dims[0] * dims[1] * dims[2] / 1728 if dims else None,
            "lb": sum(lb_range) / 2 if lb_range else float(w.group(1)) if w else None, "lb_range": lb_range}


def box_rule(box: dict, words: list[str] | tuple = ()) -> dict:
    """The box rule of FINDINGS.md section 0.40, Part 2, with the corrections of section 0.42. All values are GUESS.
    The rule uses the strongest reading only (volume or shape, weight, words). It does not multiply the readings."""
    cf, dims, lb, rg = box.get("cubic_feet"), box.get("dims"), box.get("lb"), box.get("lb_range")
    readings = []       # (name, likelihood ratio for A, text)
    if cf is not None:
        if cf <= 0.9:
            readings.append(("volume", 1.85, f"Volume {cf:.2f} cubic feet (0.9 or less): LR 1.85. A small box agrees with a piece that ships without air."))
        elif cf < 1.3:
            readings.append(("volume", 0.57, f"Volume {cf:.2f} cubic feet (0.9 to 1.3): LR 0.57."))
        elif sum(1 for d in dims if 11.5 <= d <= 12.5) >= EXCEPTION_SIDES and min(dims) >= 7.5:
            readings.append(("shape", 1.25, f"Volume {cf:.2f} cubic feet (1.3 or more), but the exception applies: {EXCEPTION_SIDES} sides or more "
                                            "of 11.5 to 12.5 in, and the smallest side is 7.5 in or more. The box can hold rugby balls with air. "
                                            "LR 1 to 1.5 (1.25 is used) in place of 0.52."))
        else:
            readings.append(("volume", 0.52, f"Volume {cf:.2f} cubic feet (1.3 or more): LR 0.52."))
    if lb is not None:
        wt = f"Weight {rg[0]:g} to {rg[1]:g} lb (the middle value {lb:g} lb is used)" if rg else f"Weight {lb:g} lb"
        if lb >= 11:
            readings.append(("weight", 0.36, f"{wt} (11 lb or more): LR 0.36."))
        elif lb >= 10:
            readings.append(("weight", 0.6, f"{wt} (10 lb): LR approximately 0.6."))
        elif lb >= 5:
            readings.append(("weight", 1.0, f"{wt} (5 to 9 lb): LR 0.8 to 1.2. No clear change."))
        else:
            readings.append(("weight", 1.0, f"{wt}: the rule has no value below 5 lb."))
    if words:
        readings.append(("words", 2.2, f"Words for a pump, a needle, inflation or pressure ({', '.join(words)}): LR approximately 2.2. "
                                       "A person must read the text. The word can have a different meaning"
                                       + (" (the rules for pneumatic parts also use psi)." if "psi" in words else ".")))
    used = max(readings, key=lambda r: abs(math.log(r[1])), default=None)
    lr = used[1] if used else 1.0
    a, b = posterior(lr)
    a_now, b_now = posterior(lr, MODEL_A, MODEL_B)
    conflict = any(r[1] > 1.05 for r in readings) and any(r[1] < 0.95 for r in readings)
    L = []
    if dims:
        L.append(f"Box: {dims[0]:g} x {dims[1]:g} x {dims[2]:g} in = {cf:.2f} cubic feet" + (f", {lb:g} lb." if lb is not None else ". No weight."))
    elif lb is not None:
        L.append(f"Box: no size was read. Weight {lb:g} lb.")
    elif box.get("text"):
        L.append("The script read no size and no weight in this text. A person must read it.")
    L.append(f"Box rule: LR for A = {lr:g}" + (f" (reading used: {used[0]})" if used else " (no reading)") + ". "
             f"New A = {a_now:.2f}, new B = {b_now:.2f} from the present estimates (A {MODEL_A}, B {MODEL_B}). "
             f"New A = {a:.2f}, new B = {b:.2f} from the table values of FINDINGS.md section 0.40 (A {TABLE_A}, B {TABLE_B}). "
             "All values are GUESS.")
    L += ["- " + r[2] for r in readings]
    if conflict:
        L.append("The readings do not agree. A person must decide.")
    L.append("Only the strongest reading is used. The readings are not multiplied. Rule: FINDINGS.md section 0.40, Part 2. "
             "If A or B changed before, use the LR and not the new values. "
             "Apply the box rule first. Then apply the Census rules from the new values.")
    return {"lr": lr, "used": used[0] if used else "", "a": a, "b": b, "a_now": a_now, "b_now": b_now, "conflict": conflict,
            "readings": [(r[0], r[1]) for r in readings], "text": "\n".join(L)}


def found_words(text: str, words: dict) -> list[str]:
    low = text.lower()
    return [w for w, rx in words.items() if re.search(rx, low)]


LOOSE_NOTE = ("This text is not in brackets after the box name. A person must check that the numbers are for the Season Specific box.")


def kop_check(src: dict, doc: str, old: dict | None) -> tuple[dict, list[dict], str]:
    """Poll A: the Kit of Parts page. Returns (new state, events, note for the health table).
    Baseline of 2026-12-10: "size and weight tbd" 8 times, and the section hash in sources.json."""
    text = plain_text(doc)
    base_n = int(src.get("tbd_baseline", 8))
    sec = section(text, src.get("section_start", "The Kickoff Kit consists"), src.get("section_end", "Expand All"))
    cur = {"count": text.lower().count("size and weight tbd"), "section_sha256": sha_full(sec) if sec else "",
           "box_texts": box_texts(text), "words": found_words(sec, BOX_WORDS)}
    old = old or {"count": base_n, "section_sha256": src.get("section_sha256", ""), "box_texts": [], "words": []}
    same_sec = cur["section_sha256"] == old.get("section_sha256")
    note = (f"box check: 'size and weight tbd' {cur['count']} times (baseline {base_n}), section "
            + ("not found" if not sec else "equals the baseline" if cur["section_sha256"] == src.get("section_sha256") else "differs from the baseline")
            + (", BOX TEXT HAS NUMBERS" if cur["box_texts"] else ""))
    if all(cur[k] == old.get(k) for k in cur):
        return cur, [], note
    L = [f"'size and weight tbd': {cur['count']} times now, {old.get('count')} times before (baseline {base_n})."]
    if not sec:
        L.append("The section 'The Kickoff Kit consists ...' was not found. A person must read the page.")
    elif not same_sec:
        L.append("The text of the section 'The Kickoff Kit consists ...' changed.")
    for t in cur["box_texts"][:2]:
        L.append(f"Season Specific box text: {t[:200]}")
    if cur["box_texts"] and not box_in_brackets(text):
        L.append(LOOSE_NOTE)
    if cur["box_texts"] or cur["words"]:
        L.append(box_rule(parse_box(cur["box_texts"][0]) if cur["box_texts"] else {}, cur["words"])["text"])
    high = bool(cur["count"] < base_n or cur["box_texts"] or cur["words"] or not same_sec)
    title = ("Kit of Parts page: the Season Specific box text has numbers: " + cur["box_texts"][0][:120]) if cur["box_texts"] else \
        f"Kit of Parts page: the box text changed ('size and weight tbd' {cur['count']} times, before {old.get('count')})"
    return cur, [{"kind": "box_changed", "title": title, "detail": "\n".join(L), "high": high}], note


def h_first_kop(src: dict, run: Run) -> None:
    """Poll A: the Kit of Parts page of FIRST. The line check of h_page, and then the box check."""
    r = first_fetch(src["url"])
    if r.ok and not r.blocked:
        cause = page_problem(src, r.text)
        if not cause and not section(plain_text(r.text), src.get("section_start", "The Kickoff Kit consists"), src.get("section_end", "Expand All")):
            cause = "the section 'The Kickoff Kit consists ...' was not found"
        if cause:
            return bad_page(src, run, cause)
    if not h_page(src, run, r):
        return
    st = load_state(src["id"])
    st.pop("bad_pages", None)
    box, events, note = kop_check(src, r.text, st.get("box"))
    for e in events:
        run.emit(src, e["kind"], e["title"], src["url"], e["detail"], bonus=high_bonus(run) if e["high"] else EVENT_BONUS)
    st["box"] = box
    save_state(src["id"], st)
    run.set_health(src, "ok", run.health[src["id"]]["note"] + "; " + note)


def topic_posts(doc: str, start: str = "Robotics Competition Blog", end: str = "Stay updated") -> tuple[list[dict], str]:
    """Poll B: the posts of the FRC block of a blog topic page: [{date, title, href}], and the hash of the block text."""
    text = plain_text(doc)
    block_text = section(text, start, end)
    clean = _NO_TEXT_RX.sub(" ", doc)
    i = clean.find(start)
    j = clean.find(end, i + len(start)) if i >= 0 else -1
    posts = []
    if j > 0:
        for m in re.finditer(r'(?is)<a\b[^>]*?href="([^"]*)"[^>]*>(.*?)</a>', clean[i:j]):
            lines = plain_text(m.group(2)).split("\n")
            for k, l in enumerate(lines[:-1]):
                if DATE_RX.match(l):
                    posts.append({"date": l, "title": lines[k + 1], "href": html.unescape(m.group(1))})
                    break
    if not posts and block_text:        # the cards are not links: read the date lines of the text
        i = text.find(start)
        lines = text[i:text.find(end, i + len(start))].split("\n")
        posts = [{"date": l, "title": lines[k + 1], "href": ""} for k, l in enumerate(lines[:-1]) if DATE_RX.match(l)]
    return posts, sha_full(block_text) if block_text else ""


def post_url(href: str, base: str) -> str:
    """The address of a blog post, or "" if the link is not a post of the same host. The query is dropped."""
    u = urllib.parse.urlsplit(urllib.parse.urljoin(base, href or ""))
    m = re.fullmatch(r"/community-blog/([A-Za-z0-9][A-Za-z0-9_.-]*)/?", u.path)
    if u.scheme != "https" or u.netloc != urllib.parse.urlsplit(base).netloc or not m or m.group(1) in ("topic", "rss.xml", "author", "tag"):
        return ""
    return f"https://{u.netloc}{u.path}"


def post_date(s: str) -> dt.date | None:
    """"January 6, 2027" -> date. None if the text is not a date."""
    try:
        return dt.datetime.strptime(s.strip(), "%B %d, %Y").date()
    except ValueError:
        return None


def post_check(doc: str, title: str = "") -> dict:
    """Poll B: the text of one post. Finds the watch words, the box text and the file links. Opens nothing."""
    lines = plain_text(doc).split("\n")
    ends = [i for i, l in enumerate(lines) if l in ("Related Posts", "Stay updated")]
    end = ends[0] if ends else len(lines)
    starts = [i for i, l in enumerate(lines[:end]) if title and l == title]
    body = "\n".join(lines[starts[-1] if starts else 0:end])
    boxes = box_texts(body)
    words = found_words(body, POST_WORDS)
    if DIMS_RX.search(body):
        words.append(SIZE_WORD)
    pump = [w for w in words if w in BOX_WORDS]
    files = sorted({html.unescape(h) for h in re.findall(r'(?is)<a\b[^>]*?href="([^"]+)"', _NO_TEXT_RX.sub(" ", doc)) if FILE_RX.search(h)})
    rule = box_rule(parse_box(boxes[0]) if boxes else {}, pump) if boxes or pump else None
    return {"words": words, "boxes": boxes, "pump": pump, "files": files, "rule": rule, "chars": len(body),
            "loose": bool(boxes) and not box_in_brackets(body)}


def post_event(src: dict, p: dict, chk: dict | None, why_not_read: str = "", late: bool = False) -> dict:
    """Poll B: the event for one new post. chk: what post_check() gives, or None if the post was not read.
    late: the post was new in an earlier run, and the tracker read it in this run."""
    high_title = bool(re.search(src.get("high_title_regex", r"just a few days|counting down|kickoff is coming|kickoff kit|season specific|scoring element|encrypted"),
                                p["title"], re.I))
    L = [f"New post in the FRC block of the topic page. Date: {p['date']}."]
    if late:
        L.append("The post was new in an earlier run. The read failed in that run.")
    if high_title:
        L.append("The title has words of the HIGH list.")
    box_named = False
    if chk is None:
        L.append(f"The post was not read: {why_not_read}." + ("" if "tries again" in why_not_read else " A person must read it."))
    else:
        L.append(f"The post was read one time ({chk['chars']:,} characters). Words found: {', '.join(chk['words']) or 'none'}.")
        for t in chk["boxes"][:2]:
            L.append(f"Season Specific box text: {t[:200]}")
        if chk.get("loose"):
            L.append(LOOSE_NOTE)
        if chk["rule"]:
            L.append(chk["rule"]["text"])
        # the post names the box and has a size or a weight, but the script did not read a box text
        box_named = "Season Specific" in chk["words"] and (SIZE_WORD in chk["words"] or "lbs" in chk["words"])
        if box_named and not chk["boxes"]:
            L.append("The post has the words 'Season Specific' and a size or a weight. The script did not read a box text. A person must read the post.")
        if chk["files"]:
            L.append("File links on the post page (recorded, not opened; a person decides):")
            L += ["  " + f[:300] for f in chk["files"][:15]]
    high = high_title or bool(chk and (chk["boxes"] or chk["pump"] or box_named))
    return {"kind": "blog_post", "title": ("FRC post, read now" if late else "New FRC post") + f" ({p['date']}): {p['title']}"
            + (" [BOX SIZE: " + chk["boxes"][0][:80] + "]" if chk and chk["boxes"] else "")
            + (" [NOT READ]" if chk is None else ""),
            "detail": "\n".join(L), "high": high}


def h_first_topic(src: dict, run: Run) -> None:
    """Poll B: a blog topic page of FIRST. The line check of h_page, then the list of (date, title) pairs of the FRC block.
    A new pair makes an event. The tracker reads the new post from the link that the topic page gives.
    A post is read one time. If the read fails, the next runs try again (MAX_POST_TRIES runs at most)."""
    r = first_fetch(src["url"])
    posts, block_sha = [], ""
    if r.ok and not r.blocked:
        posts, block_sha = topic_posts(r.text)
        cause = page_problem(src, r.text) or ("" if posts else "the FRC block was not found on the topic page")
        if cause:
            return bad_page(src, run, cause)
    if not h_page(src, run, r):
        return
    st = load_state(src["id"])
    st.pop("bad_pages", None)
    seen = set(st["posts"] if "posts" in st else src.get("baseline_posts", []))
    log = st.setdefault("post_log", {})
    pending = st.setdefault("pending", {})      # posts that the tracker saw and did not read: key -> {date, title, href, tries}
    dates = [d for d in (post_date(k.split("|")[0]) for k in seen) if d]
    oldest = min(dates) if dates else None
    cards = {f"{p['date']}|{p['title']}": p for p in posts}
    # A post that waits for a read keeps the link that the topic page gave, also if it is not in the block now.
    todo = list(cards.items()) + [(k, v) for k, v in pending.items() if k not in cards]
    n_new = n_back = reads = 0
    for key, p in todo:
        if key in seen:
            continue
        first = key not in pending
        d = post_date(p["date"])
        if first and oldest and d and d < oldest:
            seen.add(key)       # an old post came back into the block (a newer post was removed). No event, no request.
            n_back += 1
            continue
        n_new += first
        href, chk, why, again = post_url(p["href"], src["url"]), None, "", False
        if not href:
            why = "the link is not a blog post address of the same host"
        elif reads >= MAX_POST_READS:
            why, again = f"the limit is {MAX_POST_READS} posts in one run", True
        else:
            reads += 1
            rr = first_fetch(href)
            if rr.ok and not rr.blocked and page_complete(rr.text):
                chk = post_check(rr.text, p["title"])
            elif rr.ok and not rr.blocked:
                why, again = "the post page is not complete (no </html> at the end)", True
            else:
                why, again = f"HTTP {rr.status} {rr.err}".strip(), True
        tries = int(pending.get(key, {}).get("tries", 0)) + 1
        give_up = again and tries >= MAX_POST_TRIES
        if chk is not None or first or not again:
            e = post_event(src, p, chk, why + (". The tracker tries again at the next run. A person can read the post now" if again and not give_up else ""),
                           late=not first)
            run.emit(src, e["kind"], e["title"], href or src["url"], e["detail"], bonus=high_bonus(run) if e["high"] else EVENT_BONUS)
        if give_up:
            run.emit(src, "post_not_read", f"FRC post ({p['date']}): {p['title']}: the tracker did not read this post in {tries} runs. A person must read it",
                     href or src["url"], f"Last cause: {why}.", bonus=high_bonus(run))
        if again and not give_up:
            pending[key] = {"date": p["date"], "title": p["title"], "href": p["href"], "tries": tries, "last": why[:200]}
        else:
            pending.pop(key, None)
            seen.add(key)
        log[key] = {"href": p["href"], "read": chk is not None, "ts": run.ts, "files": chk["files"] if chk else [],
                    "words": chk["words"] if chk else [], "boxes": chk["boxes"] if chk else []}
        st.update({"posts": sorted(seen), "post_log": log, "pending": pending})
        save_state(src["id"], st)       # a post is read one time only, also if a later step fails
    st.update({"posts": sorted(seen), "block_sha256": block_sha, "pending": pending})
    save_state(src["id"], st)
    same = block_sha == src.get("block_sha256", "")
    run.set_health(src, "ok", run.health[src["id"]]["note"] + f"; FRC block: {len(posts)} posts, {n_new} new, "
                   + (f"{len(pending)} wait for a read, " if pending else "") + (f"{n_back} old posts came back, " if n_back else "")
                   + ("block equals the baseline" if same else "block differs from the baseline of 2026-12-10"))


def body_text(text: str, src: dict) -> str:
    """The text after the last menu line, without the menu lines and the copyright line (they name a year)."""
    lines = text.split("\n")
    mark = src.get("text_after_regex", r"K-8 Programs")
    idx = [i for i, l in enumerate(lines) if re.search(mark, l)]
    if idx:
        lines = lines[idx[-1] + 1:]
    ign = src.get("ignore_line_regex", r"^©|K-8 Programs")
    return "\n".join(l for l in lines if not re.search(ign, l))


def item_title(doc: str, item: str) -> str:
    """The link text of an item (a role name, a file name), or ""."""
    m = re.search(r'(?is)<a\b[^>]*?href="(?:[^"]*/)?' + re.escape(item) + r'(?:[?#][^"]*)?"[^>]*>(.*?)</a>', doc)
    return one_line(plain_text(m.group(1)))[:120] if m else ""


def watch_check(src: dict, doc: str, st: dict) -> tuple[dict, list[dict], str]:
    """Polls C and D: checks of one page. Returns (new state, events, note for the health table).
    set_regex: a set of items in the page source (role slugs, file links). hot_regex: a new item with this text is HIGH.
    value_regex: values of a sentence. words: words that are not in the text now (word_regex: a pattern for one word).
    text_hot_regex: text that is HIGH. href_hot_regex: a link address that is HIGH, also if it is not in the set."""
    text = plain_text(doc)
    name = src.get("name", src["id"])
    new, events, notes = dict(st), [], []
    cur: list[str] = []
    if src.get("set_regex"):
        what = src.get("set_name", "items")
        cur = sorted({m.group(1) if m.groups() else m.group(0) for m in re.finditer(src["set_regex"], doc)})
        joined = "\n".join(cur)
        base_n, base_sha = src.get("set_baseline_count"), src.get("set_baseline_sha256", "")
        at_base = len(cur) == base_n and base_sha in (sha_full(joined), sha_full(joined + "\n"))
        hot_rx = src.get("hot_regex")
        hot = lambda items: [i for i in items if hot_rx and re.search(hot_rx, i + " " + item_title(doc, i), re.I)]
        show = lambda items: "\n".join(f"  {i}" + (f" ({item_title(doc, i)})" if item_title(doc, i) else "") for i in items[:25])
        old = st.get("items")
        if old is None and not at_base:
            h = hot(cur)
            events.append({"kind": "set_changed", "high": bool(h),
                           "title": f"{name}: the first read differs from the baseline ({len(cur)} {what}, baseline {base_n})",
                           "detail": f"The baseline of 2026-12-10 has {base_n} {what}. The hash of the list is different.\n"
                                     + (f"Items with a watch word:\n{show(h)}" if h else "No item has a watch word.")})
        elif old is not None and set(old) != set(cur):
            added, gone = sorted(set(cur) - set(old)), sorted(set(old) - set(cur))
            h = hot(added)
            events.append({"kind": "set_changed", "high": bool(h),
                           "title": f"{name}: {len(added)} new {what}, {len(gone)} removed" + (" (WATCH WORD in a new item)" if h else ""),
                           "detail": (f"New:\n{show(added)}\n" if added else "") + (f"Removed:\n{show(gone)}\n" if gone else "")
                                     + (f"New items with a watch word ({hot_rx}):\n{show(h)}\n" if h else "")
                                     + "The tracker did not open these addresses. A person decides."})
        new["items"] = cur
        notes.append(f"{len(cur)} {what} (baseline {base_n}, " + ("equals the baseline" if at_base else "differs from the baseline") + ")")
    if src.get("href_hot_regex"):
        # Each link address of the page, also a relative address or an address in a different folder or host.
        rx = src["href_hot_regex"]
        hrefs = sorted({html.unescape(h).strip() for h in re.findall(r'(?is)\bhref\s*=\s*["\']([^"\']+)["\']', _NO_TEXT_RX.sub(" ", doc))
                        if re.search(rx, h, re.I)})
        old_h = st.get("hot_hrefs", src.get("href_hot_baseline", []))
        fresh = [h for h in hrefs if h not in old_h and re.split(r"[?#]", h)[0] not in cur]     # the set check reports the items of the set
        if fresh:
            label = lambda h: item_title(doc, re.split(r"[?#]", h)[0].rstrip("/").rsplit("/", 1)[-1])
            events.append({"kind": "link_hot", "high": True,
                           "title": f"{name}: {len(fresh)} new link address(es) with a watch word ({rx})",
                           "detail": "\n".join(f"  {h[:300]}" + (f" ({label(h)})" if label(h) else "") for h in fresh[:15])
                                     + "\nThe tracker did not open these addresses. A person decides."})
        new["hot_hrefs"] = hrefs
        notes.append(f"{len(hrefs)} link addresses with a watch word")
    if src.get("value_regex"):
        vals = re.findall(src["value_regex"], text)
        old_vals = st.get("values", src.get("value_baseline"))
        if old_vals is not None and sorted(vals) != sorted(old_vals):     # a different value, or a different count of the sentence
            events.append({"kind": "value_changed", "high": True,
                           "title": f"{name}: the sentence changed or is gone (before {old_vals}, now {vals or 'no match'})",
                           "detail": f"Pattern: {src['value_regex']}\nBefore: {old_vals}\nNow: {vals or 'no match'}\nA person must read the page."})
        new["values"] = vals
        notes.append(f"sentence values {vals or 'no match'} (baseline {src.get('value_baseline')})")
    body = body_text(text, src)
    if src.get("words"):
        low = body.lower()
        # A word is found as a part of a word ("inflat" in "inflation"), if word_regex has no pattern for it ("ball": whole word).
        wrx = {w: (src.get("word_regex") or {}).get(w) or re.escape(w.lower()) for w in src["words"]}
        present = [w for w in src["words"] if re.search(wrx[w], low)]
        old_w = st.get("words", src.get("words_baseline", []))
        added, gone = [w for w in present if w not in old_w], [w for w in old_w if w not in present]
        if added or gone:
            ctx = [l[:200] for l in body.split("\n") if any(re.search(wrx[w], l.lower()) for w in added)][:6]
            events.append({"kind": "words_changed", "high": bool(added),
                           "title": f"{name}: watch words in the text changed (new: {', '.join(added) or 'none'}; gone: {', '.join(gone) or 'none'})",
                           "detail": "Lines with the new words:\n" + "\n".join("  " + c for c in ctx) if ctx else "No new word."})
        new["words"] = present
        notes.append(f"watch words in the text: {', '.join(present) or 'none'}")
    if src.get("text_hot_regex"):
        hot_lines = sorted({l[:200] for l in body.split("\n") if re.search(src["text_hot_regex"], l, re.I)})
        fresh = [l for l in hot_lines if l not in st.get("hot_lines", [])]
        if fresh:
            events.append({"kind": "text_hot", "high": True,
                           "title": f"{name}: new text with a watch word ({src['text_hot_regex']})",
                           "detail": "\n".join("  " + l for l in fresh[:10])})
        new["hot_lines"] = hot_lines
        notes.append(f"{len(hot_lines)} text lines with a watch word")
    return new, events, "; ".join(notes)


def h_first_watch(src: dict, run: Run) -> None:
    """Polls C and D: one FIRST page with a set of links, a sentence or watch words (volunteer roles, emcee files).
    One request. The tracker records new file addresses. It does not open them."""
    r = first_fetch(src["url"])
    if r.blocked:
        return run.set_health(src, "blocked", f"HTTP {r.status} (bot check or login wall). No more requests to this host in this run.")
    if not r.ok:
        return run.set_health(src, "error", f"HTTP {r.status} {r.err}")
    st = load_state(src["id"])
    cause = page_problem(src, r.text)
    if not cause and src.get("set_regex") and st.get("items") and not re.search(src["set_regex"], r.text):
        cause = f"the page has no item of the set ({src.get('set_name', 'items')}), and the stored state has {len(st['items'])}"
    if cause:
        return bad_page(src, run, cause)
    st.pop("bad_pages", None)
    new, events, note = watch_check(src, r.text, st)
    if events or "last_ok" not in st:
        d = SNAP_DIR / src["id"]
        d.mkdir(parents=True, exist_ok=True)
        (d / (run.ts.replace(":", "") + ".txt")).write_text(plain_text(r.text))
    for e in events:
        run.emit(src, e["kind"], e["title"], src["url"], e["detail"], bonus=high_bonus(run) if e["high"] else EVENT_BONUS)
    new["last_ok"] = run.ts
    save_state(src["id"], new)
    run.set_health(src, "ok", note)


# --------------------------------------------------------------------------
# Round 52, blast watch: the weekly email of FIRST to the teams ("Team Blast").
# The source first_team_blast_page (sources.json: "blast_watch": true) reads the archive list with each poll. The blast
# watch takes the email links from that answer (no second request for the archive page) and reads each new email one time.
# An email can be the first public place that names a property of the game piece (a pump, a needle, the kit box).
# Access rules:
#   * The tracker requests only an address that is on the archive page: https, host info.firstinspires.org, and a path of
#     one segment of lower-case letters, digits and hyphens. It drops the query and the fragment. It follows no redirect.
#     The address is the full value of the href attribute of a link (<a href="...">, the value in quotes). The tracker
#     does not cut a value and removes nothing from a value: a value with a quote sign, a space, a "<" sign or a second
#     segment gives no request. The HTML parser of the standard library reads the tags of the page in their sequence
#     (_BlastLinkReader). Thus an <a> tag in a comment, in a CDATA part, in a script or in the attribute value of a
#     different tag is not a link. An <a> tag in a block of _BLAST_NO_LINK (textarea, title, select, svg) is not a link.
#   * The robots.txt of the host (read on 2026-12-10) permits the email pages. It disallows /_hcms/preview/,
#     /hs/manage-preferences/, /hs/preferences-center/ and each address with hs_preview or hsCacheBuster. The tracker
#     drops each link that has one of the texts of BLAST_FORBIDDEN.
#   * Each request goes through the fetch function: 7 seconds or more between 2 requests, one try, and the stop rule for the host.
#   * First read (no stored link): the tracker stores each link and reads the newest email only (1 request).
#     Later polls: BLAST_MAX_READS requests at most for each poll. No new link and no link that waits: no request.
# Output: each email that the tracker read gives one line. ALERT: the text has an alert word (BLAST_ALERT_RX, or a strong
# or part watch word of lane_hits(); BIOCORE alone is not an alert word, because each email has the game name).
# NOTE: no alert word. The line shows the sentences with a note word (BLAST_NOTE_RX).
# A word with a hyphen before or after it is a full word: "hand-pump", "re-inflate" and "inflation-adjusted" give an ALERT.
# A tag in a word ("in<b>flation", "PU<b>MP</b>") and a tag between 2 words with no space ("hand<b>pump</b>"): the word
# check reads the text with the 2 parts joined and with a space between the 2 parts. A wrong ALERT is better than no ALERT.
# The text of an attribute is not text of the email (<img alt="pump < 5 psi">). Limit: a value in quotes that has a tag
# in it (alt="<b>pump</b>") is read as text, and it can give a wrong ALERT.
# A <br> tag ends a line in the stored text and a sentence in the word check. In a note word it is a space ("kit of<br>parts").
# Only a block tag and a <br> tag end a line. A line break, a carriage return, a tab or a form feed of the page source is a
# space ("kickoff" + line break + "kit" is "kickoff kit"), also if a character reference gives it (&#10;).
# The alert check reads the page in 2 forms (blast_check()): the text above, and the text in the lines of the page source
# (blast_marked(doc, source=True): a line break of the page source ends a line, and a control character stays). The result
# has each alert word of the 2 forms. Cause: a number at a line end and "AM 5901" at the start of the next line of the
# page source ("quantity 2" + line break + "AM 5901") is a time of day for the lane patterns if the line break is a space.
# The text, the title and the cause of a failed read have no control character, no direction mark and no character with no
# width (blast_clean(), _BLAST_HIDDEN_RX). In a cell of the report table a space replaces each character that can make a
# Markdown link, an image, a tag or a new cell (blast_cell()). The same is done for the causes in the health text, and
# for the title and the detail of each event of the blast watch in sections 1 to 4 of the report (blast_safe(),
# event_text()): a viewer makes no link and no image from the text of an email or of an answer. The printed line, the
# event file and the state file keep the text (with no control character).
# A page with no end mark (</html>) can be a part of the email: the tracker reads the email one more time in the next run.
# A fault of the tracker (an exception) in the request or in the work for one email is a failed run for that link, as a
# read with no answer is: NOTE "internal fault", and the link stops after BLAST_MAX_TRIES runs. The next email is read.
# The time of each text function is linear in the length of the page (a pattern stops at the next tag start or has a limit).
# The time of the link search is the time of the HTML parser of the standard library (linear in Python 3.13).
# State: data/state/blast_watch.json. Text of each read email: data/snapshots/blast_watch/<name of the email>.txt.
# --------------------------------------------------------------------------
BLAST_HOST = "info.firstinspires.org"
BLAST_STATE = "blast_watch"
BLAST_MAX_READS = 2             # requests for emails in one poll
BLAST_MAX_TRIES = 4             # runs with a failed read of one email. Then the tracker stops the tries for that link.
BLAST_TEXT_MAX = 200000         # characters of the plain text of one email
BLAST_DOC_MAX = 2000000         # characters of an email page that the text function reads
BLAST_PAGE_LINKS = 200          # email links that the tracker takes from one archive page
BLAST_LINKS_MAX = 600           # links that the state file keeps
BLAST_SENTENCES = 3             # sentences that one line shows
BLAST_SENTENCE_MAX = 300        # characters of one sentence in a line
BLAST_NOTE_MAX = 285            # characters of the health text of the blast watch. The health note has 300, and h_page puts "N lines; " before the text.
BLAST_CAUSE_MAX = 60            # characters of the cause of one failed read in the health text (see blast_health())
BLAST_CAUSE_MIN = 16            # characters of a cause if the health text has too little room
BLAST_NAME_MAX = 24             # characters of the name of one email in the health text
BLAST_NO_TITLE = "(no title)"   # the title text of an email with no title
BLAST_PATH_RX = re.compile(r"/[a-z0-9-]{3,80}")
BLAST_FORBIDDEN = ("_hcms", "/hs/", "hs_preview", "hscachebuster")       # robots.txt of the host. The comparison ignores case.
BLAST_TITLE_DOC = 50000         # characters at the start of an email page that the title function reads
BLAST_TITLE_MAX = 2000          # characters after <title> that the title function reads
BLAST_STATUS = ("stored", "not read", "part", "read", "stopped", "gone")
BLAST_STATUS_TEXT = {"stored": "stored at the first read, not read", "not read": "not read, waits", "read": "read",
                     "part": "read in part (the page had no end mark), the next run reads it again",
                     "stopped": "not read, the tracker stopped the tries", "gone": "not read, the link left the archive page"}
_NL, _NR = r"(?<![A-Za-z])", r"(?![A-Za-z])"        # no letter before, after: "pumped" and "pumpkin" are not "pump"
BLAST_ALERT_RX = re.compile(_NL + r"(?:pumps?|needles?|inflate|inflated|inflation|inflatable|inflator|deflate|deflated|bladders?)" + _NR, re.I)
BLAST_NOTE_RX = re.compile(_NL + r"(?:scoring elements?|game pieces?|kit of parts|kickoff kits?|season[ -]specific|black totes?|psi|valves?)" + _NR, re.I)
BLAST_CORE_RX = re.compile(_NL + "systemcore" + _NR, re.I)
BLAST_SIZE_RX = re.compile(_NL + r"(?:size|weight|dimension|dimensions|inches|lbs|pounds|kg)" + _NR, re.I)
# A block with no visible text (to its end tag, or to the end of the page if it has no end tag), and a comment. The name
# of the block ends at a space, "/" or ">": <svg-icon> and <style-guide> are not blocks. An end tag can have text after
# the name (</script foo>). An <svg .../> tag that closes itself is not a block.
_BLAST_COMMENT = r"<!--(?:-?>|.*?(?:--!?>|\Z))"
_BLAST_DROP_RX = re.compile(r"(?is)<svg(?=[\s/>])[^<>]*/>|<(script|style|noscript|svg|template)(?=[\s/>]).*?(?:</\1(?=[\s/>])[^>]*(?:>|\Z)|\Z)|"
                            + _BLAST_COMMENT)
# The link search: an <a> tag in one of these blocks is not a link (the text of a text field, of a title, of a list box).
_BLAST_NO_LINK = frozenset("script style noscript svg math template textarea title xmp iframe noembed noframes plaintext select".split())
# One <a> tag with its attributes. A value in quotes has no "<" and no ">" sign. One attribute: name, and a value in double
# quotes, in single quotes or with no quotes.
_BLAST_A_RX = re.compile(r"""(?is)<a\s((?:[^<>"']|"[^"<>]*"|'[^'<>]*')*)>""")
_BLAST_ATTR_RX = re.compile(r"""(?s)[\s/]*([^\s"'<>/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|[^\s<>]+))?""")
# A decimal character reference with 8 or more digits. html.unescape() raises ValueError for a number of more than 4,300 digits.
_BLAST_LONG_REF_RX = re.compile(r"&#([0-9]{8,});?")
_BLAST_LT_REF_RX = re.compile(r"<&#[0-9]{8,}")          # "<" and such a reference: the link search stops here (see blast_links())
# A tag of the text function. A tag start is "<" and a letter, "/", "!" or "?".
# The first form is a tag with attributes of the correct form. A value in quotes can have a ">" sign (title='a > b') and a
# "<" sign that is not a tag start (alt="pump < 5 psi"). It has no tag start: a quote with no end takes no visible text.
# The second form ends at the first ">". The third form is a tag with no end: the page ends in the tag.
_BLAST_QUOTED = r"""(?:"[^"<]*(?:<(?![A-Za-z/!?])[^"<]*)*"|'[^'<]*(?:<(?![A-Za-z/!?])[^'<]*)*')"""
_BLAST_TAG_RX = re.compile(r"""<(?:/?[A-Za-z][^\s<>/]*(?:\s+[^\s"'<>/=]+(?:\s*=\s*(?:""" + _BLAST_QUOTED + r"""|[^\s"'<>=`]+))?)*\s*/?>"""
                           r"""|[A-Za-z/!?][^<>]*>"""
                           r"""|[A-Za-z/!?][^<>]*(?:<(?![A-Za-z/!?])[^<>]*)*\Z)""")
_BLAST_BLOCK = frozenset("p div li ul ol tr td th table h1 h2 h3 h4 h5 h6 title section article header footer blockquote hr".split())
# More block tags (round 53): a browser shows their text in a line of its own. In the text in the lines of the page source
# (blast_marked(doc, source=True)) they are not block tags.
_BLAST_BLOCK_MORE = frozenset(("pre dl dt dd center figure figcaption caption address form fieldset legend main nav aside details summary "
                               "option optgroup select tbody thead tfoot body menu dir").split())
# Marks in the text while the text function works. The page can not have them: the function removes these 4 characters first,
# and a character reference does not give them.
_BLAST_JOIN = "\x01"            # one or more tags between 2 letters or digits with no space: "in<b>flation", "hand<b>pump</b>"
_BLAST_MARK = "\x02"            # a tag that is not a block tag
_BLAST_BR = "\x03"              # a <br> tag: a line end in the text for a person, a space in a note word ("kit of<br>parts")
_BLAST_LINE = "\x04"            # a block tag: a line end in the text. A line break of the page source is not a line end.
_BLAST_BR_RX = re.compile(" ?" + _BLAST_BR + "[ " + _BLAST_BR + "]*")
_BLAST_IN_WORD_RX = re.compile(r"(?<=[^\W_])" + _BLAST_MARK + r"+(?=[^\W_])")
_BLAST_SHOW_RX = re.compile(_BLAST_JOIN + "(?=[a-z])")
# Characters that a line, the state file and the report must not have: control characters (U+0000 to U+001F, U+007F to
# U+009F), characters with no width, line and paragraph marks, direction marks (U+202A to U+202E, U+2066 to U+2069).
_BLAST_CONTROL_RX = re.compile("[\x00-\x1f\x7f-\x9f\u200b-\u200f\u2028-\u202e\u2060-\u2069\ufeff]")
# The text function removes these characters: the soft hyphen, U+034F, and each character of _BLAST_CONTROL_RX that is not
# white space and not a mark of the text function. White space (also U+0085, U+2028, U+2029) becomes a space.
_BLAST_HIDDEN_RX = re.compile("[\x00\x05-\x08\x0e-\x1b\x7f-\x84\x86-\x9f\u00ad\u034f\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]")
# The text in the lines of the page source: only the soft hyphen and the characters with no width are removed.
_BLAST_NO_WIDTH_RX = re.compile("[\u00ad\u034f\u200b-\u200f\u2060\ufeff]")
# Markdown: link, image, tag, code, cell end, escape sign, character reference, email address. And the start of an address
# that a viewer makes a link (the scheme sign "://", and "www."). The text of a cell has no parentheses also.
_BLAST_SAFE = r"\[\]<>`|\\&@"
_BLAST_SAFE_RX = re.compile("[" + _BLAST_SAFE + r"]|://|(?<![A-Za-z0-9])www\.", re.I)
_BLAST_CELL_RX = re.compile("[()" + _BLAST_SAFE + r"]|://|(?<![A-Za-z0-9])www\.", re.I)
_BLAST_SENTENCE_RX = re.compile("(?<=[.!?])\\s+(?=[A-Z0-9\"'(\u201c])")
_BLAST_BAD_ADDRESS_RX = re.compile(r"[\s\x00-\x20\x7f\\]")


def blast_address(href) -> str:
    """The address of an email, or "" if the tracker must not request the link.
    The link must have https, the host BLAST_HOST and a path of one segment (BLAST_PATH_RX). The query and the fragment
    are dropped. A link with a text of BLAST_FORBIDDEN (robots.txt) in each part gives "". The function builds no address:
    a value with a space, a line break, a control character or a backslash in it gives "" (the function removes nothing
    from the middle of a value), and the result must be the start of the value as the page has it (a value with the
    scheme in upper case, or with a character reference before the query, gives ""). No exception."""
    raw = str(href or "").strip(" \t\r\n\f")
    if len(raw) > 2000:
        return ""
    h = html.unescape(_BLAST_LONG_REF_RX.sub(_blast_long_ref, raw))
    if len(h) > 400 or _BLAST_BAD_ADDRESS_RX.search(h) or any(f in h.lower() for f in BLAST_FORBIDDEN):
        return ""
    try:
        u = urllib.parse.urlsplit(h)
    except ValueError:
        return ""
    if u.scheme != "https" or u.netloc != BLAST_HOST or not BLAST_PATH_RX.fullmatch(u.path):
        return ""
    out = f"https://{BLAST_HOST}{u.path}"
    return out if raw.startswith(out) and raw[len(out):len(out) + 1] in ("", "?", "#") else ""


def _blast_long_ref(m) -> str:
    """A decimal character reference with 8 or more digits in a form that html.unescape() reads with no exception:
    the same reference with no zeros before the number, or the replacement character for a number above 9,999,999
    (html.unescape() gives that character for each number above 1,114,111)."""
    d = m.group(1).lstrip("0")
    return f"&#{d or '0'};" if len(d) <= 7 else "\ufffd"


def _blast_link(tag: str, attrs: list) -> str:
    """The address of one <a> tag, or "". `tag` is the text of the tag as the page has it, `attrs` are its attributes as
    the HTML parser read them. The tag must have the form of _BLAST_A_RX (a value in quotes has no "<" and no ">" sign).
    The address is the first href attribute, with its value in quotes. The 2 readings of the tag must give the same address."""
    m = _BLAST_A_RX.fullmatch(tag)
    if not m:
        return ""
    text, pos, href = m.group(1), 0, None
    while href is None:             # the attributes in their sequence. The first href attribute is the address.
        a = _BLAST_ATTR_RX.match(text, pos)
        if not a:
            break
        if a.group(1).lower() == "href":
            href = a.group(2) if a.group(2) is not None else a.group(3) or ""
        pos = a.end()
    u = blast_address(href) if href else ""
    return u if u and blast_address(next((v for k, v in attrs if k == "href"), None)) == u else ""


class _BlastLinkReader(HTMLParser):
    """The email links of an archive page (see blast_links()). The HTML parser of the standard library reads the tags
    of the page in their sequence, thus it gives no <a> tag for the text of a comment, of a CDATA part, of a script or of
    an attribute value of a different tag. This class counts the open blocks of _BLAST_NO_LINK: an <a> tag in such a
    block is not a link. A block with no end tag takes the rest of the page."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.out: list[str] = []
        self.open: dict[str, int] = {}          # block name -> start tags that have no end tag

    def handle_starttag(self, tag, attrs):
        if tag in _BLAST_NO_LINK:
            self.open[tag] = self.open.get(tag, 0) + 1
        elif tag == "a" and len(self.out) < BLAST_PAGE_LINKS and not any(self.open.values()):
            u = _blast_link(self.get_starttag_text() or "", attrs)
            if u and u not in self.out:
                self.out.append(u)

    def handle_startendtag(self, tag, attrs):
        # A tag that closes itself (<svg/>, <title/> in an svg block) opens no block in an svg or math block. In HTML it does.
        if tag in _BLAST_NO_LINK and (tag in ("svg", "math") or self.open.get("svg") or self.open.get("math")):
            return
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if self.open.get(tag) and tag != "plaintext":          # <plaintext> has no end
            self.open[tag] -= 1


def blast_links(doc: str) -> list[str]:
    """The email addresses in the links of the archive page, in the sequence of the page (the newest email first), each
    address one time, BLAST_PAGE_LINKS at most. Only the links of the page: an <a> tag with an attribute href that has
    its value in quotes. The address is the full value (blast_address() drops the query and the fragment only). The
    function removes nothing from the page before the search. Not a link: a text, a comment, a CDATA part, a script, a
    block of _BLAST_NO_LINK (textarea, title, select), a different attribute (data-href), and the text in the value of an
    attribute. A tag with a quote sign that has no partner gives no link.
    The search stops at a "<" sign that has a long character reference directly after it: a tool that replaces the
    reference can read a tag start there, and a different tool can read text. The links before that place stay.
    No exception."""
    reader = _BlastLinkReader()
    text = str(doc or "")[:BLAST_DOC_MAX]
    stop = _BLAST_LT_REF_RX.search(text)
    try:
        reader.feed(_BLAST_LONG_REF_RX.sub(_blast_long_ref, text[:stop.start()] if stop else text))
        reader.close()
    except Exception:               # a fault of the parser: the links before the fault stay
        pass
    return reader.out


def _blast_tag(m, source: bool = False) -> str:
    """The mark _BLAST_LINE (a line end) for a block tag (p, div, li, td, and the tags of _BLAST_BLOCK_MORE). The mark
    _BLAST_BR for <br>. The mark _BLAST_MARK for each other tag.
    source: the text in the lines of the page source. A line break for a tag of _BLAST_BLOCK. A tag of _BLAST_BLOCK_MORE
    is not a block tag."""
    name = re.match(r"</?([A-Za-z][^\s<>/]*)", m.group(0))
    name = name.group(1).lower() if name else ""
    if name == "br":
        return _BLAST_BR
    if name in _BLAST_BLOCK:
        return "\n" if source else _BLAST_LINE
    return _BLAST_LINE if name in _BLAST_BLOCK_MORE and not source else _BLAST_MARK


def blast_marked(doc, source: bool = False) -> tuple[str, bool, bool]:
    """The text of an email page for the word check, True if the function cut the page or the text, and True if the
    function had a fault (then the text is empty).
    The text has no script, no style, no comment and no tag, and the character references are characters. A block tag
    (p, div, li, td) ends a line. A <br> tag is the mark _BLAST_BR. A different tag is a space. One or more tags between
    2 letters or digits with no space ("in<b>flation", "hand<b>pump</b>") are the mark _BLAST_JOIN: blast_plain() and
    blast_words() read the marks.
    A line break, a carriage return, a tab or a form feed of the page source is a space: it does not end a line, and a
    phrase across it stays one phrase ("kickoff" + line break + "kit"). The text has no character of _BLAST_CONTROL_RX
    but the line end.
    source: the text in the lines of the page source, for the second reading of the alert check (blast_check()). A line
    break of the page source ends a line. A tag of _BLAST_BLOCK_MORE is not a block tag. Only the soft hyphen and the
    characters with no width are removed: a control character stays, thus this text is not for a line or for the report.
    BLAST_TEXT_MAX characters at most, from the first BLAST_DOC_MAX characters of the page. Odd HTML or cut HTML gives the
    text that the function can read: a script with no end is dropped to the end of the page. No exception."""
    try:
        t = str(doc or "")
        was_cut = len(t) > BLAST_DOC_MAX
        t = t[:BLAST_DOC_MAX].replace(_BLAST_JOIN, "").replace(_BLAST_MARK, "").replace(_BLAST_BR, "")
        if not source:
            t = t.replace(_BLAST_LINE, "")
        t = _BLAST_LONG_REF_RX.sub(_blast_long_ref, t)
        t = _BLAST_DROP_RX.sub(lambda m: "" if m.group(0).startswith("<!--") else " ", t)     # a comment in a word: "pu<!-- x -->mp"
        t = html.unescape(_BLAST_TAG_RX.sub((lambda m: _blast_tag(m, True)) if source else _blast_tag, t))
        t = (_BLAST_NO_WIDTH_RX if source else _BLAST_HIDDEN_RX).sub("", t)
        t = _BLAST_IN_WORD_RX.sub(_BLAST_JOIN, t).replace(_BLAST_MARK, " ")
        # one_line(): each white space of the page (a line break, a tab) is a space. Only the mark of a block tag ends a line.
        lines = [_BLAST_BR_RX.sub(_BLAST_BR, one_line(l)).strip(_BLAST_BR) for l in t.split("\n" if source else _BLAST_LINE)]
        t = "\n".join(l for l in lines if l)
        return t[:BLAST_TEXT_MAX], was_cut or len(t) > BLAST_TEXT_MAX, False
    except Exception:
        return "", False, True


def blast_plain(marked: str) -> str:
    """The text of blast_marked() with no mark, for a person: tags in a word are removed with no space if a lower-case
    letter follows ("V<span>eteran", "in<b>flation"). If not, the tags are a space. A <br> tag is a line end."""
    return _BLAST_SHOW_RX.sub("", marked).replace(_BLAST_JOIN, " ").replace(_BLAST_BR, "\n")


def blast_text(doc) -> str:
    """Plain text of an email page (see blast_marked() and blast_plain()). BLAST_TEXT_MAX characters at most.
    The function raises no exception."""
    return blast_plain(blast_marked(doc)[0])


def blast_clean(s, n: int = VALUE_MAX) -> str:
    """A text of an email (the title) or the cause of a failed read, for a line, the state file and the report: one line,
    each white space sequence is one space, no character of _BLAST_CONTROL_RX (control characters, direction marks,
    characters with no width), n characters at most. No exception."""
    return one_line(_BLAST_CONTROL_RX.sub("", one_line(as_text(s or ""))))[:n].strip()


def blast_safe(s) -> str:
    """A text of an email or of an answer for the report, not in a table: a space in place of each character that can
    make a Markdown link, an image, a tag, a code part or a character reference ([ ] < > ` | & @ and the backslash), and
    in place of the start of an address ("://", "www."). A viewer makes no link and no image from the result. The
    parentheses stay: they make no link if the text has no square bracket. The line breaks stay. No exception."""
    return _BLAST_SAFE_RX.sub(" ", as_text(s or ""))


def blast_cell(s, n: int) -> str:
    """A text for one cell of the report table: blast_clean(), and a space in place of each character that can make a
    Markdown link, an image, a tag, a code part, a character reference or a new cell ([ ] ( ) < > ` | & @ and the
    backslash) and in place of the start of an address ("://", "www."): a viewer makes no link from the text.
    n characters at most. A longer text ends with "..."."""
    return cut(one_line(_BLAST_CELL_RX.sub(" ", blast_clean(s, 4 * n))), n).strip()


def blast_title(doc) -> str:
    """The title of an email page: the text of the first <title> in the first BLAST_TITLE_DOC characters, VALUE_MAX
    characters at most, in the form of blast_clean() (one line, no control character).
    "" if that part of the page has no title or no end of the title. The time is linear."""
    head = str(doc or "")[:BLAST_TITLE_DOC]
    m = re.search(r"(?i)<title\b[^<>]*>", head)
    j = head.lower().find("</title", m.end()) if m else -1
    if j < 0:
        return ""
    return blast_clean(html.unescape(head[m.end():min(j, m.end() + BLAST_TITLE_MAX)]))


def blast_part(s: str, pos: int = 0) -> str:
    """A sentence for a line: BLAST_SENTENCE_MAX characters at most. A longer sentence gives the part near the word at `pos`."""
    if len(s) <= BLAST_SENTENCE_MAX:
        return s
    a = max(0, min(pos - 100, len(s) - BLAST_SENTENCE_MAX + 6))
    part = s[a:a + BLAST_SENTENCE_MAX - (6 if a else 3)]
    return ("..." if a else "") + part + ("..." if a + len(part) < len(s) else "")


def _blast_sentences(line: str) -> list[str]:
    """The sentences of one line of the text with marks. A <br> mark ends a sentence. A <br> mark in a note word
    ("kit of<br>parts", "game<br>piece") is a space: the 2 parts stay in one sentence."""
    if _BLAST_BR not in line:
        return [s for s in _BLAST_SENTENCE_RX.split(line) if s]
    line = _BLAST_BR_RX.sub(_BLAST_BR, line).strip(_BLAST_BR)
    flat = line.replace(_BLAST_BR, " ")             # the same length as the line
    keep = {i for m in BLAST_NOTE_RX.finditer(flat) for i in range(m.start(), m.end()) if line[i] == _BLAST_BR}
    out, cur, pos = [], [], 0
    for part in line.split(_BLAST_BR):
        if cur and pos - 1 not in keep:             # pos - 1: the place of the mark before this part
            out.append(" ".join(cur))
            cur = []
        cur.append(part)
        pos += len(part) + 1
    out.append(" ".join(cur))
    return [s for piece in out for s in _BLAST_SENTENCE_RX.split(piece) if s]


def blast_words(text: str, prof: dict | None = None) -> dict:
    """The words of the blast watch in the text of one email: the plain text (blast_text()) or the text with marks
    (blast_marked()).
    Returns {"words": the alert words, "alert": one (words, sentence) for each sentence with an alert word,
    "notes": the sentences with a note word}. Each sentence has BLAST_SENTENCE_MAX characters at most.
    Alert words: the words of BLAST_ALERT_RX (full words, each letter case), and each strong or part watch word of lane_hits()
    but not BIOCORE. Note words: BLAST_NOTE_RX, and "systemcore" together with a size or weight word in one sentence.
    A <br> tag (the mark _BLAST_BR) ends a sentence. In a note word it is a space: "kit of<br>parts" is "kit of parts".
    Tags in a word or between 2 words with no space (the mark _BLAST_JOIN): the alert check reads the plain sentence, the
    sentence with the 2 parts joined and the sentence with a space between the 2 parts ("PU<b>MP</b>", "hand<b>pump</b>").
    The result shows the sentence in the first of these forms that has the alert word."""
    marked = [s for line in str(text or "").split("\n") for s in _blast_sentences(line)]
    sents = [blast_plain(s) for s in marked]
    joined = [s.replace(_BLAST_JOIN, "") for s in marked]
    found: dict[str, tuple[int, int, str]] = {}     # alert word -> (index of its first sentence, place in the sentence, the sentence)
    for i, s in enumerate(marked):
        forms = (sents[i], joined[i], s.replace(_BLAST_JOIN, " ")) if _BLAST_JOIN in s else (s,)
        for form in forms:
            for m in BLAST_ALERT_RX.finditer(form):
                found.setdefault(m.group(0).lower(), (i, m.start(), form))
    for form in ((sents, joined) if joined != sents else (sents,)):
        try:
            hits = lane_hits("\n".join(form), prof if isinstance(prof, dict) else {})
        except Exception:           # a fault of the lane patterns must not stop the word check
            hits = []
        starts, n = [], 0
        for s in form:
            starts.append(n)
            n += len(s) + 1
        for kind, label, pos in hits:
            # the joined form can give the word of the plain form again with no space ("AM 5901", "AM5901"): one word
            if kind in ("strong", "part") and label != "BIOCORE" and re.sub(r"\s", "", label) not in {re.sub(r"\s", "", w) for w in found}:
                i = max((k for k, a in enumerate(starts) if a <= pos), default=0)
                found.setdefault(label, (i, pos - starts[i] if starts else 0, form[i] if form else ""))
    groups: dict[int, list] = {}                    # sentence -> [its alert words, place and form of the first of them]
    for w, (i, pos, shown) in found.items():
        groups.setdefault(i, [[], pos, shown])[0].append(w)
    notes, seen = [], set()
    for s in sents:
        m = BLAST_NOTE_RX.search(s) or (BLAST_SIZE_RX.search(s) and BLAST_CORE_RX.search(s))
        part = blast_part(s, m.start()) if m else ""
        if part and part not in seen:
            seen.add(part)
            notes.append(part)
    return {"words": list(found), "alert": [(ws, blast_part(shown, pos)) for i, (ws, pos, shown) in sorted(groups.items())], "notes": notes}


def blast_check(doc: str, prof: dict | None = None) -> dict:
    """The check of one email page. It makes no request. Returns {title, text, words, alert, notes, complete, cut, fault}.
    complete: the page has its end mark (</html>). cut: the function read only a part of the page or of the text.
    fault: the text function had a fault. Then the text is empty, and a person must read the email.
    The alert check has 2 readings of the page. The first reading is the text (blast_marked()): it gives the text, the
    sentences with a note word and its alert words. The second reading is the text in the lines of the page source
    (blast_marked(doc, source=True)): each alert word of it that the first reading does not have goes to the end of
    "words", with its sentence at the end of "alert". Thus a line break of the page source hides no alert word
    ("quantity 2" + line break + "AM 5901" is not a time of day)."""
    doc = str(doc or "")
    marked, was_cut, fault = blast_marked(doc)
    res = blast_words(marked, prof)
    lines, _, fault_2 = blast_marked(doc, source=True)
    for ws, s in blast_words(lines, prof)["alert"]:
        more = [w for w in (blast_clean(w) for w in ws) if w and w not in res["words"]]
        if more:
            res["words"] += more
            res["alert"].append((more, blast_clean(s, BLAST_SENTENCE_MAX)))
    return dict(res, title=blast_title(doc) or BLAST_NO_TITLE, text=blast_plain(marked),
                complete=page_complete(doc), cut=was_cut, fault=fault or fault_2)


def blast_name(url: str) -> str:
    """The name of an email: the last part of its address ("frc-blast-12-3-26")."""
    return url.rsplit("/", 1)[-1]


def blast_line(url: str, res: dict, reads: int = 1) -> tuple[str, str, str]:
    """The line and the event detail for one email that the tracker read: (level, text, detail).
    reads: 1 for the first read of the email, 2 for the second read (after a read of a page with no end mark)."""
    words, alert, notes = res["words"], res["alert"], res["notes"]
    head = f"'{cut(res['title'], 120)}' ({url})"
    n = len(notes)
    if words:
        level = "ALERT"
        text = (f"the email {head} has {len(words)} alert {'word' if len(words) == 1 else 'words'}: {', '.join(cut(w, 60) for w in words[:8])}. "
                + ("Sentence: " if len(alert) == 1 else "Sentences: ")
                + " // ".join(f"[{', '.join(cut(w, 60) for w in ws[:4])}] {s}" for ws, s in alert[:BLAST_SENTENCES])
                + (f" // {len(alert) - BLAST_SENTENCES} more (see the snapshot)." if len(alert) > BLAST_SENTENCES else ""))
    else:
        level = "NOTE"
        text = (f"the tracker read the email {head}. It has no alert word. "
                + (f"{n} {'sentence has' if n == 1 else 'sentences have'} a note word: " + " // ".join(notes[:BLAST_SENTENCES])
                   + (f" // {n - BLAST_SENTENCES} more (see the snapshot)." if n > BLAST_SENTENCES else "") if n else "No sentence has a note word."))
    if res.get("fault"):
        text += " TEXT FUNCTION FAULT: the tracker did not read the text of this page. A person must read the email."
    if res.get("cut"):
        text += f" The tracker read only the first {BLAST_TEXT_MAX:,} characters."
    if not res.get("complete", True):
        text += (" The page has no end mark (</html>): the text can be a part of the email. The next run reads the email again." if reads < 2
                 else " The page has no end mark (</html>) in 2 reads: the text can be a part of the email. The tracker does not read it again. "
                      "A person must read the email.")
    elif reads > 1:
        text += " This is the second read of the email: the page of the first read had no end mark."
    detail = (f"email: {res['title']}\naddress: {url}\nalert words: {', '.join(words) or 'none'}\n"
              + "".join(f"sentence with an alert word [{', '.join(ws)}]: {s}\n" for ws, s in alert[:BLAST_SENTENCES])
              + f"sentences with a note word: {n}\n" + "".join(f"  {s}\n" for s in notes[:BLAST_SENTENCES])
              + f"text: {len(res['text'])} characters. The snapshot {BLAST_STATE}/{blast_name(url)}.txt has the text. The start of the text:\n"
              + res["text"][:400])
    return level, text, detail


def blast_state_clean(st) -> tuple[dict, list[str]]:
    """A copy of the stored state with the right form, and the names of the parts that had a wrong form.
    A link with an address that the tracker must not request is dropped. An entry with a wrong form stays a known link with
    the status "stored": the tracker makes no request for it. If no link is left, the next read is a first read."""
    bad: list[str] = []
    try:
        st = json.loads(json.dumps(st)) if isinstance(st, dict) else None
    except Exception:
        st = None
    if st is None:
        st, bad = {}, ["file"]
    links = st.get("links", {})
    if not isinstance(links, dict):
        links = {}
        bad.append("links")
    text = lambda v: v if isinstance(v, str) else ""
    count = lambda v: v if isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 10 ** 6 else 0
    good: dict[str, dict] = {}
    for u, e in links.items():
        ok = (isinstance(e, dict) and e.get("status") in BLAST_STATUS and count(e.get("tries", 0)) == e.get("tries", 0)
              and count(e.get("notes", 0)) == e.get("notes", 0) and count(e.get("part", 0)) == e.get("part", 0)
              and isinstance(e.get("words", []), list)
              and all(isinstance(w, str) for w in e.get("words", [])) and all(isinstance(e.get(k, ""), str) for k in ("first_seen", "title", "read_ts", "last")))
        if blast_address(u) != u or not ok:
            if "links" not in bad:
                bad.append("links")
            if blast_address(u) != u:
                continue
            e = {"first_seen": text(e.get("first_seen")) if isinstance(e, dict) else "", "status": "stored"}
        good[u] = {"first_seen": e.get("first_seen", "")[:40], "status": e["status"], "tries": count(e.get("tries", 0)), "notes": count(e.get("notes", 0)),
                   "part": count(e.get("part", 0)),       # reads of a page with no end mark
                   "words": [w[:80] for w in e.get("words", [])[:20]], "title": e.get("title", "")[:VALUE_MAX], "read_ts": e.get("read_ts", "")[:40],
                   "last": e.get("last", "")[:VALUE_MAX]}
    order = st.get("order", [])
    if not isinstance(order, list) or not all(isinstance(u, str) for u in order):
        order = []
        bad.append("order")
    order = [u for u in dict.fromkeys(order) if u in good]
    order += [u for u in good if u not in set(order)]
    return {"links": good, "order": order, "first_ok": text(st.get("first_ok"))[:40], "last_ok": text(st.get("last_ok"))[:40]}, bad


def blast_watch(src: dict, run: Run, doc: str) -> tuple[str, str]:
    """Round 52: the blast watch for one answer of the archive page (h_page has the answer: no second request for it).
    Reads new emails (see the access rules above), prints the lines, writes the events and stores the state.
    Returns (health status, text for the health note: see blast_health()). The status is "error" if a read failed, if
    the work for an email had a fault, if the text function had a fault, if the page has no email link, if the state file
    had a wrong form or if the state file was not written.
    A fault (an exception) in the request or in the work for one email (the check, the line, the snapshot, the event) is
    a failed run for that link (the count of the 4 run stop), with a NOTE. It does not stop the read of the next email.
    A link gets the status "read" only after its line is printed.
    A fault in the line step after the event of the email is written (the fault is in the print step or after it): the
    email is done, because the report has its event. The tracker counts the fault and prints the NOTE, and it does not
    read the email again: one email gives its event and its line one time at most.
    A fault in a different line of the watch (the NOTE of a fault, of a stopped link, of the links that wait) does not
    stop the watch: the health text gets a warning, and it has the names of the emails.
    An email page with no end mark (</html>) gives its line and the status "part": the next run reads it one more time.
    A fault of the state file does not stop the lines: the result stays in the memory for this run."""
    raw = load_state(BLAST_STATE)
    st, bad = blast_state_clean(raw)
    if not raw and (STATE_DIR / f"{BLAST_STATE}.json").exists():        # load_state() gives {} for a file that is not JSON
        bad = ["file"]
    known, ts = st["links"], run.ts
    first = not known
    links = blast_links(doc)
    warn: list[str] = []

    def save() -> None:
        try:
            save_state(BLAST_STATE, st)
        except Exception as x:      # the lines of the emails come also if the state file is not written (as in lane_finish)
            text = f"BLAST STATE NOT SAVED ({type(x).__name__}): the next run can read an email again"
            if text not in warn:
                warn.append(text)

    def say(kind: str, text: str, url: str, detail: str = "", **k) -> None:
        """One NOTE line of the watch and its event. A fault in it does not stop the watch: the health text gets a warning."""
        try:
            run.flag(src, "NOTE", kind, text, url, detail or text, **k)
        except Exception as x:
            text = f"BLAST WATCH WARNING: a line was not printed ({cut(type(x).__name__, 40)})"
            if text not in warn:
                warn.append(text)

    if bad:
        warn.append("BLAST STATE REPAIRED")
        text = (f"blast watch: the stored state had a wrong form ({', '.join(bad)}). The tracker repaired it."
                + (" The next read is a first read." if first else ""))
        say("blast_state", text, src["url"])
    if not links:
        if bad:
            save()
        try:
            print(cut("NOTE blast watch: the archive page has no email link of the expected form. The tracker made no request for an email.",
                      LINE_MAX), flush=True)
        except Exception:           # the health text has the same information
            pass
        return "error", "; ".join(warn + [f"blast watch: NO EMAIL LINK on the archive page ({len(known)} stored links), no request"])
    gone = []
    new_entry = lambda status: {"first_seen": ts, "status": status, "tries": 0, "notes": 0, "part": 0, "words": [], "title": "", "read_ts": "", "last": ""}
    if first:
        known.update((u, new_entry("stored")) for u in links)
        known[links[0]]["status"] = "not read"
        st["first_ok"] = ts
    else:
        for u in links:
            if u not in known:
                known[u] = new_entry("not read")
            elif known[u]["status"] == "gone":      # the link is on the page again. The count of failed runs stays.
                known[u]["status"] = "not read"
        for u, e in known.items():
            if e["status"] == "not read" and u not in links:        # the tracker requests only an address that is on the page now
                e["status"] = "gone"
                gone.append(u)
            elif e["status"] == "part" and u not in links:          # no second read: the result of the first read stays
                e["status"] = "read"
    order = links + [u for u in st["order"] if u not in set(links)]
    for u in order[BLAST_LINKS_MAX:]:
        known.pop(u, None)
    st.update({"order": order[:BLAST_LINKS_MAX], "last_ok": ts})
    save()
    # the emails with no read first (the newest first), then the second read of an email with a page that had no end mark
    todo = [u for u in links if known[u]["status"] == "not read"] + [u for u in links if known[u]["status"] == "part"]
    prof: dict = {}
    if todo:
        try:
            import correlate
            prof = correlate.load_profile()
        except Exception:       # the alert words of BLAST_ALERT_RX do not need the profile
            warn.append("BLAST WATCH WARNING: the profile was not read")
    n_read = tried = 0
    fails: list[tuple[str, bool, str]] = []        # reads with no answer in this run: (address, second read, cause)
    broken: list[tuple[str, str]] = []             # emails with a fault of the tracker (an exception) in this run: (address, exception class)
    parts: list[str] = []           # emails with a page that had no end mark in this run
    faults: list[str] = []          # emails with a fault of the text function in this run
    short = lambda u: cut(blast_name(u), BLAST_NAME_MAX)
    said = lambda f: f"{blast_name(f[0])}{' (second read)' if f[1] else ''}: {f[2]}"
    first_text = (f" First read: the tracker stored {len(links)} {'link' if len(links) == 1 else 'links'} of the archive page "
                  "and read the newest email only.") if first else ""
    for u in todo:
        if tried >= BLAST_MAX_READS or BLAST_HOST in _host_stopped:
            break
        tried += 1
        e = known[u]
        second = e["status"] == "part"          # the first read gave a page with no end mark, and its line
        kind = place = ""
        try:                                    # the request and the work for one email. A fault in it is a failed run for this link.
            r = fetch(u, redirect=False)
            if r.ok and not r.blocked:
                res = blast_check(r.text, prof)
                reads = 2 if second else 1
                level, text, detail = blast_line(u, res, reads)
                try:
                    d = SNAP_DIR / BLAST_STATE
                    d.mkdir(parents=True, exist_ok=True)
                    (d / (blast_name(u) + ".txt")).write_text(res["text"], encoding="utf-8")
                except OSError as x:
                    detail = f"the snapshot was not written: {type(x).__name__}\n" + detail
                made = len(run.events)
                try:
                    run.flag(src, level, "blast_email", "blast watch: " + text + first_text, u, detail, baseline=first and level == "NOTE")
                except Exception as x:
                    if not any(v.get("kind") == "blast_email" and v.get("url") == u for v in run.events[made:]):
                        raise               # no event and no line: a failed run for this link (see below)
                    kind = cut(type(x).__name__, 40)        # the event is written: the fault is in the print step or after it
                # The line is printed (or the report has the event). Only now the link is "read": an email is read one time.
                e.update({"status": "read", "read_ts": ts, "title": res["title"], "words": [w[:80] for w in res["words"][:20]],
                          "notes": len(res["notes"]), "last": "", "part": 0})
                if not res["complete"]:
                    e.update({"part": reads, "last": "the page had no end mark (</html>)" + (" in 2 reads" if reads > 1 else "")})
                    parts.append(short(u) + (" (2 reads, no more read)" if reads > 1 else ""))
                    if reads < 2:
                        e["status"] = "part"        # one more read in the next run
                if res.get("fault"):
                    e["last"] = "fault of the text function"
                    faults.append(short(u))
                n_read += 1
                if kind:                    # the fault after the event: counted, with a NOTE. The email is not read again.
                    e["tries"] += 1
                    e["last"] = f"internal fault ({kind}) in the line step, after the event of the email"
                    broken.append((u, kind))
                save()
                if kind:
                    text = (f"blast watch: the work for the email {u} had an internal fault ({kind}) in the line step, after the tracker "
                            "wrote the event of the email. The report has the event. It is possible that the line of the email was "
                            "not printed. The tracker does not read the email again. A person must read the email if the fault stays.")
                    say("blast_fault", text, u)
                continue
            cause = cut(blast_clean(f"HTTP {r.status}" + (" bot check" if r.bot_check else "") if r.blocked
                                    else f"HTTP {r.status} {r.err}" if r.status else r.err or "no answer", 400), 120)
            fails.append((u, second, cause))
        except Exception as x:
            kind = cut(type(x).__name__, 40)
            tb = x.__traceback__
            while tb is not None and tb.tb_next is not None:
                tb = tb.tb_next
            place = f"function {tb.tb_frame.f_code.co_name}, line {tb.tb_lineno}" if tb is not None else "not known"
            cause = f"internal fault ({kind})"
            broken.append((u, kind))
        e["tries"] += 1
        e["last"] = cause
        stop = e["tries"] >= BLAST_MAX_TRIES
        if stop:
            e["status"] = "read" if second else "stopped"       # a link with a read in part keeps that result
        save()                                  # before the lines: the count of failed runs stays, also if a line has a fault
        if kind:
            text = (f"blast watch: the work for the email {u} had an internal fault ({kind}). "
                    f"The tracker counts a failed run for this link ({e['tries']} of {BLAST_MAX_TRIES}). "
                    "A person must read the email if the fault stays.")
            say("blast_fault", text, u, text + f"\nplace of the fault: {place}")
        if stop:
            text = (f"blast watch: the second read of {u} failed in {e['tries']} runs. The first read gave a page with no end mark "
                    "(</html>): the text can be a part of the email. The tracker stops the tries for this link. "
                    f"A person must read the email. Last cause: {cause}." if second else
                    f"blast watch: the tracker did not read {u} in {e['tries']} runs. It stops the tries for this link. "
                    f"A person must read the email. Last cause: {cause}.")
            say("blast_not_read", text, u)
    wait = [u for u in links if known[u]["status"] == "not read"]
    stopped = [u for u in links if known[u]["status"] == "stopped"]
    if first and not n_read:
        why = said(fails[0]) if fails else f"{blast_name(broken[0][0])}: internal fault ({broken[0][1]})" if broken else "no request"
        text = (f"blast watch: first read. The tracker stored {len(links)} {'link' if len(links) == 1 else 'links'} of the archive page. "
                f"It did not read the newest email ({why})."
                + (" The next run tries again." if wait else ""))
        say("blast_first_read", text, src["url"], baseline=True)
    elif wait and not first:
        text = (f"blast watch: {len(wait)} {'link waits' if len(wait) == 1 else 'links wait'} for a read in a later poll "
                f"(the limit is {BLAST_MAX_READS} emails for each poll): {', '.join(blast_name(u) for u in wait[:6])}"
                + (", ..." if len(wait) > 6 else "") + "."
                + (f" {len(fails)} {'read' if len(fails) == 1 else 'reads'} gave no answer in this poll ({'; '.join(said(f) for f in fails)})." if fails else "")
                + (f" {len(broken)} {'read' if len(broken) == 1 else 'reads'} had an internal fault in this poll "
                   f"({', '.join(blast_name(b) for b, k in broken)})." if broken else ""))
        say("blast_wait", text, src["url"])
    head = ("blast watch: " + (f"first read, {len(links)} {'link' if len(links) == 1 else 'links'} stored; " if first else "")
            + f"{n_read} new {'email' if n_read == 1 else 'emails'} read, {len(wait)} wait")
    # A cause has text of the answer (the address of a redirect, the error text of curl): blast_safe() for the report
    note = blast_health("; ".join(warn + [head]), [short(u) for u in stopped], [(short(u), k) for u, k in broken], faults, parts, len(gone),
                        [(short(u) + (" (second read)" if second else ""), one_line(blast_safe(cause))) for u, second, cause in fails])
    return ("error" if fails or broken or faults or warn else "ok"), note


def blast_health(head: str, stopped: list, broken: list, faults: list, parts: list, gone: int, fails: list) -> str:
    """The health text of the blast watch. The health note keeps 300 characters, thus the sequence is: `head` (the warnings
    and the counts), the stopped links, the emails with an internal fault (name, exception class), the emails with a
    fault of the text function, the emails with a page that had no end mark, the count of links that left the page, and
    last the reads with no answer (name, cause).
    Each cause has BLAST_CAUSE_MAX characters at most. If the text has too little room, each cause gets an equal part of
    the room that is left after all other parts, but not less than BLAST_CAUSE_MIN characters.
    The function gives the first of these 4 forms that has BLAST_NOTE_MAX characters at most:
    0. the full form;
    1. the short form: 2 names of stopped links at most, and shorter fixed texts;
    2. the short form with the names of the reads with no answer and no cause;
    3. the count form: each warning of `head` with no text in parentheses and no text after it ("WARNING" in place of
       "BLAST WATCH WARNING"), and the count of the emails of each part in place of the names and the causes.
    The count form has room for each part, also with 4 warnings: each part is in the health note. The state file and
    section 8 of the report have the names and the full causes."""
    def text(form: int) -> str:
        n = 3 if form == 0 else 2
        count = lambda items: str(len(items))
        note = head if form < 3 else "; ".join(p.split(" (")[0].replace("BLAST WATCH WARNING: ", "WARNING: ") for p in head.split("; "))
        if stopped:
            note += f"; {len(stopped)} STOPPED {'LINK' if len(stopped) == 1 else 'LINKS'}"
            if form < 3:
                note += " (not read, a person must read): " + ", ".join(stopped[:n]) + (", ..." if len(stopped) > n else "")
        if broken:
            note += "; INTERNAL FAULT: " + (count(broken) if form == 3 else ", ".join(f"{name} ({kind})" for name, kind in broken))
        if faults:
            note += ("; TEXT FUNCTION FAULT" + ("" if form else " (a person must read the email)") + ": "
                     + (count(faults) if form == 3 else ", ".join(faults)))
        if parts:
            note += ("; PAGE WITH NO END MARK" + ("" if form else " (the text can be a part of the email)") + ": "
                     + (count(parts) if form == 3 else ", ".join(parts)))
        if gone:
            note += f"; {gone} {'link' if gone == 1 else 'links'} left the " + ("page" if form else "archive page before a read")
        if fails and form >= 2:
            note += "; EMAIL NOT READ: " + (count(fails) if form == 3 else ", ".join(name for name, cause in fails))
        elif fails:                 # the causes come last: they get the room that is left
            start = "; EMAIL NOT READ: "
            room = BLAST_NOTE_MAX - len(note) - len(start) - sum(len(name) + 4 for name, cause in fails) + 2
            each = max(BLAST_CAUSE_MIN, min(BLAST_CAUSE_MAX, room // len(fails)))
            note += start + "; ".join(f"{name}: {cut(cause, each)}" for name, cause in fails)
        return note

    for form in (0, 1, 2):
        note = text(form)
        if len(note) <= BLAST_NOTE_MAX:
            return note
    return text(3)


def blast_lines(cfg: dict) -> list[str]:
    """The section "Team Blast emails" of data/REPORT.md. It reads the stored state only. No source with the switch
    "blast_watch": no section."""
    if not any(s.get("blast_watch") and not s.get("disabled") for s in cfg.get("sources", [])):
        return []
    st = blast_state_clean(load_state(BLAST_STATE))[0]
    links, order = st["links"], st["order"]
    L = ["", "## 8. Team Blast emails", "",
         "Blast watch: the tracker reads each new weekly email of FIRST to the teams one time. An email with an alert word "
         "(pump, needle, inflation, bladder, a part number) gives a line that starts with ALERT.", ""]
    if not links:
        return L + ["No stored read.", ""]
    count = lambda s: sum(e["status"] == s for e in links.values())
    L += [f"Known links: {len(links)}. Read: {count('read')}. Stored at the first read and not read: {count('stored')}. "
          f"Last read of the archive page: {blast_cell(st['last_ok'], 40) or 'not known'}.", "",
          "The newest 3 links:", "", "| Email | First seen | Status | Alert words | Sentences with a note word |", "|---|---|---|---|---|"]
    cell = blast_cell               # each text of the state file (the title, the cause, the words) in a form that is safe in a cell
    for u in order[:3]:
        e = links[u]
        status = BLAST_STATUS_TEXT[e["status"]] + (f" ({e['tries']} failed runs, last cause: {cell(e['last'], 100)})" if e["tries"] and e["status"] != "read"
                                                   else " (the page had no end mark: the text can be a part of the email)" if e["part"] and e["status"] == "read" else "")
        title = BLAST_NO_TITLE if e["title"] == BLAST_NO_TITLE else cell(e["title"], 80) or blast_name(u)   # the fixed text keeps its parentheses
        L.append(f"| [{title}]({u}) | {cell(e['first_seen'], 20)} | {status} | "
                 f"{cell(', '.join(e['words']), 160) or ('none' if e['status'] in ('read', 'part') else '-')} | {e['notes'] if e['status'] in ('read', 'part') else '-'} |")
    wait = [u for u in order if links[u]["status"] in ("not read", "part")]
    stopped = [u for u in order if links[u]["status"] in ("stopped", "gone")]
    L += ["", "Links that wait for a read: " + (", ".join(f"<{u}>" for u in wait[:20]) + (", ..." if len(wait) > 20 else "") if wait else "none") + "."]
    if stopped:
        L.append("Links that the tracker did not read and does not try again (a person must read them): "
                 + ", ".join(f"<{u}>" for u in stopped[:20]) + (", ..." if len(stopped) > 20 else "") + ".")
    return L + [""]


def h_manual(src: dict, run: Run) -> None:
    """A source that a script may not read. It goes in the manual checklist."""
    run.set_health(src, "manual", src.get("why", "needs a person with a browser"))


HANDLERS = {
    "page": h_page, "discourse_search": h_discourse_search, "discourse_topic": h_discourse_topic,
    "feed": h_feed, "sitemap": h_sitemap, "json": h_json, "manual": h_manual,
    "shopify_catalog": h_shopify_catalog, "file": h_file, "importkey": h_importkey, "discourse_latest": h_discourse_latest,
    "vessels": h_vessels, "onshape": h_onshape, "head": h_head,
    "first_kop": h_first_kop, "first_topic": h_first_topic, "first_watch": h_first_watch,
}


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------
def read_events() -> list[dict]:
    if not EVENTS.exists():
        return []
    out = []
    for line in EVENTS.read_text().splitlines():
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def event_text(e: dict, key: str) -> str:
    """The title or the detail of an event for the report. An event of the blast watch (round 53) has text of an email
    (the title, the sentences) and the cause of a failed read: blast_safe() gives a text that makes no Markdown link and
    no image. The address of the event (the email, the archive page) stays. Each other event: the text with no change."""
    t = e.get(key) or ""
    if not str(e.get("kind", "")).startswith("blast_"):
        return t
    t, u = as_text(t), e.get("url")
    return u.join(blast_safe(p) for p in t.split(u)) if u and isinstance(u, str) else blast_safe(t)


def fmt_event(e: dict) -> str:
    s = f"- **[{e['score']}]** `{e['source']}` {event_text(e, 'title')}"
    if e.get("url"):
        s += f"  \n  <{e['url']}>"
    if e.get("hits"):
        s += f"  \n  watch words: {', '.join(e['hits'])}"
    if e.get("detail"):
        d = event_text(e, "detail").strip().replace("\n", "\n  > ")
        s += f"\n  > {d[:700]}"
    return s


def write_report(cfg: dict, run_ts: str, health: dict) -> None:
    evs = read_events()
    this_run = [e for e in evs if e["ts"] == run_ts and not e.get("baseline")]
    base_run = [e for e in evs if e["ts"] == run_ts and e.get("baseline")]
    cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=14)).strftime("%Y-%m-%dT%H:%M:%SZ")
    recent = [e for e in evs if e["ts"] >= cutoff and e["ts"] != run_ts and not e.get("baseline")]
    alert = int(cfg.get("alert_score", 40))
    L = [f"# BIOCORE tracker report", "", f"Run time (UTC): {run_ts}", ""]
    hot = sorted([e for e in this_run if e["score"] >= alert], key=lambda e: -e["score"])
    L += [f"## 1. Alerts from this run (score {alert} or more): {len(hot)}", ""]
    L += [fmt_event(e) for e in hot] or ["None."]
    rest = sorted([e for e in this_run if e["score"] < alert], key=lambda e: -e["score"])
    L += ["", f"## 2. Other changes from this run: {len(rest)}", ""]
    L += [fmt_event(e) for e in rest[:60]] or ["None."]
    if base_run:
        top = sorted(base_run, key=lambda e: -e["score"])[:40]
        L += ["", f"## 3. First-read items (a source was read for the first time): {len(base_run)}",
              "", "These items are not changes. The 40 with the highest score follow.", ""]
        L += [fmt_event(e) for e in top]
    L += ["", f"## 4. Alerts from the last 14 days", ""]
    old_hot = sorted([e for e in recent if e["score"] >= alert], key=lambda e: (e["ts"], e["score"]), reverse=True)
    L += [f"- {e['ts'][:10]} **[{e['score']}]** `{e['source']}` {event_text(e, 'title')} <{e.get('url', '')}>" for e in old_hot[:80]] or ["None."]
    L += ["", "## 5. Source health", "", "| Source | Status | Note |", "|---|---|---|"]
    for sid, h in sorted(health.items(), key=lambda kv: (kv[1].get("status") == "ok", kv[0])):
        L.append(f"| {h.get('name', sid)} | {h.get('status')} | {h.get('note', '').replace('|', '/')} |")
    man = {k: v for k, v in health.items() if v.get("status") in ("manual", "blocked")}
    L += ["", "## 6. Manual checklist", "",
          "A script may not read these sources. Open each one in your browser.", ""]
    for sid, h in sorted(man.items()):
        L.append(f"- [ ] **{h.get('name', sid)}**: <{h.get('url', '')}>" +
                 (f"  \n  {h['manual_steps']}" if h.get("manual_steps") else "") +
                 f"  \n  Cause: {h.get('note', '')}")
    if not man:
        L.append("None.")
    try:
        L += round50_lines(cfg)
    except Exception as e:      # a fault of this section must not stop the report
        L += ["", "## 7. Round 50 watch rules", "", f"The tracker did not make this section: {type(e).__name__}: {e}"]
    try:
        L += blast_lines(cfg)
    except Exception as e:      # a fault of this section must not stop the report
        L += ["", "## 8. Team Blast emails", "", f"The tracker did not make this section: {type(e).__name__}: {e}"]
    REPORT.write_text("\n".join(L) + "\n")


# --------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="comma-separated source ids")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--report-only", action="store_true")
    a = ap.parse_args()
    cfg = json.loads(CONFIG.read_text())
    sources = [s for s in cfg["sources"] if not s.get("disabled")]
    if a.list:
        for s in sources:
            print(f"{s['id']:34} {s['type']:18} {s.get('url') or s.get('manual_url') or s.get('base', '')}")
        return 0
    DATA.mkdir(exist_ok=True)
    health = json.loads(HEALTH.read_text()) if HEALTH.exists() else {}
    if a.report_only:
        evs = read_events()
        write_report(cfg, max((e["ts"] for e in evs), default=now()), health)
        return 0
    only = set(a.only.split(",")) if a.only else None
    run = Run(cfg)
    for s in sources:
        if only and s["id"] not in only:
            continue
        try:
            HANDLERS[s["type"]](s, run)
        except Exception as e:
            run.set_health(s, "error", f"{type(e).__name__}: {e}")
        h = run.health.get(s["id"], {})
        print(f"{h.get('status', '?'):8} {s['id']:34} {h.get('note', '')}", flush=True)
    with EVENTS.open("a") as f:
        for e in run.events:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    health.update(run.health)
    live = {s["id"] for s in sources}
    health = {k: v for k, v in health.items() if k in live}
    HEALTH.write_text(json.dumps(health, indent=1, sort_keys=True))
    write_report(cfg, run.ts, health)
    alerts = [e for e in run.events if not e.get("baseline") and e["score"] >= int(cfg.get("alert_score", 40))]
    print(f"\n{len(run.events)} events, {len(alerts)} alerts. Report: {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
