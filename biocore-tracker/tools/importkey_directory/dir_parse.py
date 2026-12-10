#!/usr/bin/env python3
"""Offline. Parse the saved directory pages (untrusted data) into directory.jsonl. Run with python3 -I."""
import html, json, os, re, sys
BASE = "/tmp/claude-0/s/702405430426/scratchpad/round56"
ROW = re.compile(r'<tr>\s*<td><a href="https://importkey\.com/i/([a-z0-9-]{1,120})">([^<]{1,200})</a></td>\s*<td>([^<]{0,60})</td>\s*<td>([\d,]{0,15})</td>\s*<td>([\d-]{0,10})</td>\s*</tr>')
TOT = re.compile(r'of <strong>([\d,]+)</strong> companies')
out = []; stats = {}
for f in sorted(os.listdir(os.path.join(BASE, "pages"))):
    if not f.endswith(".html"): continue
    country, letter, n, p = f[:-5].split("__")
    t = open(os.path.join(BASE, "pages", f), encoding="utf-8", errors="replace").read()
    rows = ROW.findall(t)
    m = TOT.search(t)
    key = (country, letter)                 # the stated total is for the letter, not for the bucket
    s = stats.setdefault(key, {"pages": 0, "rows": 0, "total": None})
    s["pages"] += 1; s["rows"] += len(rows)
    if m: s["total"] = int(m.group(1).replace(",", ""))
    trs = len(re.findall(r"<tr\b", t.split("<tbody", 1)[1].split("</tbody", 1)[0])) if "<tbody" in t else -1
    if trs != len(rows): print("row count differs from the table:", f, trs, len(rows))
    for slug, name, ctry, ships, upd in rows:
        out.append({"slug": slug, "name": html.unescape(name).strip(), "country": country, "listed_country": ctry.strip(),
                    "shipments": int(ships.replace(",", "") or 0), "updated": upd, "letter": letter, "bucket": n, "page": int(p)})
with open(os.path.join(BASE, "directory.jsonl"), "w") as fh:
    for r in out: fh.write(json.dumps(r) + "\n")
import collections
c = collections.Counter(r["country"] for r in out)
print("rows", len(out), dict(c))
gap = [(k, v) for k, v in stats.items() if v["total"] is None or v["rows"] != v["total"]]
print("letter groups", len(stats), "| groups where the saved rows differ from the stated total (or no total):", len(gap))
for k, v in gap[:15]: print("  ", k, v)
import gzip
PAT = re.compile(r"^https://importkey\.com/companies/([a-z-]+)/([a-z0-9-]+)/(\d+)/page/(\d+)$")
locs = []
for f in ("new_directories_sitemap_directories_1.xml.gz", "new_directories_sitemap_directories_2.xml.gz"):
    locs += re.findall(r"<loc>([^<]+)</loc>", gzip.decompress(open(os.path.join(BASE, "dl", f), "rb").read()).decode("utf-8", "replace"))
have = set(os.listdir(os.path.join(BASE, "pages")))
miss = collections.Counter(); lst = collections.Counter()
for u in locs:
    m = PAT.match(u)
    if m:
        lst[m.group(1)] += 1
        if "%s__%s__%s__%s.html" % m.groups() not in have: miss[m.group(1)] += 1
print("listed pages with no saved file:", {c: "%d of %d" % (miss[c], lst[c]) for c in c_ if True} if False else {c: "%d of %d" % (miss[c], lst[c]) for c in sorted(set(r["country"] for r in out))})
