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
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import html
import json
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
HOST_DELAYS = {"importkey.com": 3.0}    # a longer wait for the record site (many requests in a scan)
BLOCK_MARKERS = (
    "just a moment...", "verifying your connection", "cf-mitigated",
    "attention required! | cloudflare", "enable javascript and cookies to continue",
    "captcha", "access denied",
)

_last_hit: dict[str, float] = {}


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------
class Fetched:
    def __init__(self, status: int, body: bytes, err: str = ""):
        self.status = status
        self.body = body
        self.err = err

    @property
    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")

    @property
    def blocked(self) -> bool:
        if self.status in (401, 403, 429, 503):
            head = self.text[:6000].lower()
            if self.status in (401, 403, 429) or any(m in head for m in BLOCK_MARKERS):
                return True
        return False

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300 and bool(self.body)


def fetch(url: str, timeout: int = 40, tries: int = 3, headers: dict | None = None) -> Fetched:
    """Ordinary GET with curl. curl obeys the proxy settings of the machine."""
    host = urllib.parse.urlsplit(url).netloc
    last = Fetched(0, b"", "not tried")
    for attempt in range(tries):
        wait = HOST_DELAYS.get(host, HOST_DELAY_S) - (time.time() - _last_hit.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        cmd = ["curl", "-sS", "-L", "--compressed", "-m", str(timeout), "-A", UA,
               "-H", "Accept-Language: en-US,en;q=0.9",
               "-w", "\n%{http_code}", url]
        for k, v in (headers or {}).items():
            cmd[1:1] = ["-H", f"{k}: {v}"]
        try:
            p = subprocess.run(cmd, capture_output=True, timeout=timeout + 15)
            _last_hit[host] = time.time()
            out = p.stdout
            idx = out.rfind(b"\n")
            code = int(out[idx + 1:] or b"0") if idx >= 0 else 0
            last = Fetched(code, out[:idx] if idx >= 0 else b"",
                           p.stderr.decode(errors="replace").strip()[:300])
        except Exception as e:  # timeout or curl missing
            _last_hit[host] = time.time()
            last = Fetched(0, b"", f"{type(e).__name__}: {e}"[:300])
        if last.ok or last.blocked or last.status == 404:
            return last
        time.sleep(3 * (attempt + 1))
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

    def emit(self, src: dict, kind: str, title: str, url: str = "", detail: str = "",
             baseline: bool = False, bonus: int = 0) -> None:
        score, hits = score_text(f"{title}\n{detail}\n{url}", self.cfg)
        score += bonus + int(src.get("weight", 0))
        self.events.append({
            "ts": self.ts, "source": src["id"], "kind": kind, "title": title[:300],
            "url": url, "detail": detail[:1500], "score": score, "hits": hits,
            "baseline": baseline,
        })

    def set_health(self, src: dict, status: str, note: str = "") -> None:
        self.health[src["id"]] = {"status": status, "note": note[:300], "ts": self.ts,
                                  "url": src.get("url") or src.get("manual_url", ""),
                                  "name": src.get("name", src["id"]),
                                  "manual_steps": src.get("manual_steps", "")}


# --------------------------------------------------------------------------
# Source handlers. Each one returns nothing and reports through `run`.
# --------------------------------------------------------------------------
def h_page(src: dict, run: Run) -> None:
    """A web page. Reports the lines that are new since the last poll."""
    r = fetch(src["url"])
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
    for term in src["terms"]:
        r = fetch("https://cad.onshape.com/api/v6/documents?q=" + urllib.parse.quote(term) + "&filter=4&limit=20",
                  tries=1, headers={"Accept": "application/json"})
        if r.blocked or r.status in (401, 403):
            return run.set_health(src, "blocked", f"HTTP {r.status} (the search needs the session's Onshape access)")
        if not r.ok:
            run.set_health(src, "error", f"HTTP {r.status} on term {term!r}")
            continue
        try:
            items = json.loads(r.text).get("items", [])
        except ValueError:
            run.set_health(src, "error", f"no JSON for term {term!r}")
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
    run.set_health(src, "ok", f"{n} new documents")


def h_head(src: dict, run: Run) -> None:
    """Public file URLs that do not exist yet (HTTP 404). One HEAD request for each URL in the active period.
    Reports the first time a file is there, and each new Last-Modified time. For a small ZIP file it reads the
    list of file names (the names are readable when the content is encrypted). It never tries a password."""
    import tempfile
    import zipfile
    today = now()[:10]
    if today < src.get("active_from", "0000-00-00") or today > src.get("active_to", "9999-99-99"):
        return run.set_health(src, "ok", f"not active (active {src.get('active_from', '')} to {src.get('active_to', '')})")
    st = load_state(src["id"])
    seen = st.setdefault("urls", {})
    n_there = 0
    for url in src["urls"]:
        host = urllib.parse.urlsplit(url).netloc
        wait = HOST_DELAYS.get(host, HOST_DELAY_S) - (time.time() - _last_hit.get(host, 0))
        if wait > 0:
            time.sleep(wait)
        try:
            p = subprocess.run(["curl", "-sS", "-I", "-L", "-m", "30", "-A", UA, url], capture_output=True, timeout=45)
            head = p.stdout.decode(errors="replace")
        except Exception as e:
            head = ""
            run.set_health(src, "error", f"{type(e).__name__} on {url}")
        _last_hit[host] = time.time()
        codes = re.findall(r"^HTTP/\S+ (\d{3})", head, re.M)
        code = int(codes[-1]) if codes else 0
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
                        subprocess.run(["curl", "-sS", "-L", "-m", "120", "-A", UA, "-o", str(z), url], capture_output=True, timeout=140)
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
    if run.health.get(src["id"], {}).get("status") != "error":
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
    for i in range(0, len(todo), 20):
        chunk = todo[i:i + 20]
        q = "&".join(f"post_ids[]={x}" for x in chunk)
        rr = fetch(f"{base}/t/{tid}/posts.json?{q}")
        if not rr.ok:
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
    run.set_health(src, "ok", f"{got} new posts read, topic has {d.get('posts_count')}")


def h_discourse_latest(src: dict, run: Run) -> None:
    """New topics on a Discourse forum (the newest-topics list and category lists)."""
    base = src["base"].rstrip("/")
    st = load_state(src["id"])
    first = "seen" not in st
    seen = set(st.get("seen", []))
    n = 0
    for path in src.get("paths", ["/latest.json?order=created"]):
        r = fetch(base + path)
        if r.blocked:
            return run.set_health(src, "blocked", f"HTTP {r.status}")
        if not r.ok:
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
    while todo and pages < limit:
        u = todo.pop(0)
        r = fetch(u)
        if r.blocked:
            return run.set_health(src, "blocked", f"HTTP {r.status} on {u}")
        if not r.ok:
            if u == src["url"]:
                return run.set_health(src, "error", f"HTTP {r.status} {r.err}")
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


def h_json(src: dict, run: Run) -> None:
    """A JSON endpoint. Reports each field that changed. Keeps each new answer."""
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
    st.update({"flat": flat, "last_ok": run.ts})
    save_state(src["id"], st)
    run.set_health(src, "ok", f"{len(flat)} fields, {len(changes)} changed")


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
                           if (m := re.match(r"\s*(\d+)(?![\d/.,])\b", v.get("title") or ""))]  # not "1/5 of Full Field"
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
    chart = {}
    lab = re.search(r"labels\s*:\s*\[([^\]]*)\]", doc)
    dat = re.search(r"data\s*:\s*\[([^\]]*)\]", doc)
    if lab and dat:
        labels = re.findall(r"'([^']+)'", lab.group(1))
        vals = [v.strip() for v in dat.group(1).split(",") if v.strip()]
        chart = dict(zip(labels, vals))
    return rows, chart


def h_importkey(src: dict, run: Run) -> None:
    """Public company pages of importkey.com (US import records, about 1 week behind).
    Each page shows the newest shipments of one company and its shipments per month.
    New shipments go into data/shipments.jsonl and get a correlation score."""
    import correlate
    prof = correlate.load_profile()
    st = load_state(src["id"])
    first_run = "companies" not in st
    comp_state = st.get("companies", {})
    n_new = n_err = 0
    DATA.mkdir(exist_ok=True)
    for c in src["companies"]:
        if isinstance(c, str):              # a bare page name in sources.json
            c = {"slug": c}
        slug, role = c["slug"], c.get("role", "supplier")
        url = f"https://importkey.com/i/{slug}"
        r = fetch(url)
        if r.blocked:
            return run.set_health(src, "blocked", f"HTTP {r.status} on {slug}")
        if not r.ok:
            n_err += 1
            continue
        rows, chart = _importkey_parse(r.text)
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
    st.update({"companies": comp_state, "last_ok": run.ts})
    save_state(src["id"], st)
    correlate.write_report()
    run.set_health(src, "ok" if not n_err else "error",
                   f"{len(src['companies'])} company pages, {n_new} new shipment records, {n_err} page errors")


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


def h_manual(src: dict, run: Run) -> None:
    """A source that a script may not read. It goes in the manual checklist."""
    run.set_health(src, "manual", src.get("why", "needs a person with a browser"))


HANDLERS = {
    "page": h_page, "discourse_search": h_discourse_search, "discourse_topic": h_discourse_topic,
    "feed": h_feed, "sitemap": h_sitemap, "json": h_json, "manual": h_manual,
    "shopify_catalog": h_shopify_catalog, "file": h_file, "importkey": h_importkey, "discourse_latest": h_discourse_latest,
    "vessels": h_vessels, "onshape": h_onshape, "head": h_head,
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


def fmt_event(e: dict) -> str:
    s = f"- **[{e['score']}]** `{e['source']}` {e['title']}"
    if e.get("url"):
        s += f"  \n  <{e['url']}>"
    if e.get("hits"):
        s += f"  \n  watch words: {', '.join(e['hits'])}"
    if e.get("detail"):
        d = e["detail"].strip().replace("\n", "\n  > ")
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
    L += [f"- {e['ts'][:10]} **[{e['score']}]** `{e['source']}` {e['title']} <{e.get('url', '')}>" for e in old_hot[:80]] or ["None."]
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
