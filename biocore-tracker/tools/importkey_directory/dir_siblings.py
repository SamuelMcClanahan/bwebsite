#!/usr/bin/env python3
"""Offline. Find directory firms that are probably another name form of a firm in suppliers.json (same first words).
Run with python3 -I. Writes siblings.json."""
import json, os, re, collections
BASE = "/tmp/claude-0/s/702405430426/scratchpad/round56"
REPO = "/home/user/bwebsite/biocore-tracker"
DROP = {"CO", "LTD", "LIMITED", "INC", "CORP", "CORPORATION", "COMPANY", "LLC", "PVT", "PRIVATE", "PTE", "THE", "AND", "P", "L", "LT", "LIM", "LIMI", "LIMITE", "PV", "PRIVAT", "PRI", "PRIV"}
GENERIC = {"INTERNATIONAL", "INDUSTRIAL", "INDUSTRIES", "INDUSTRY", "ENTERPRISE", "ENTERPRISES", "TRADING", "SPORTS", "SPORT", "PLASTIC", "PLASTICS", "RUBBER", "TOYS", "TOY",
           "MANUFACTURING", "PRODUCTS", "EXPORTS", "EXPORT", "IMPORT", "GROUP", "GLOBAL", "INDIA", "TAIWAN", "CHINA", "HONG", "KONG", "PAKISTAN", "SHANGHAI", "NINGBO", "SHENZHEN",
           "GUANGZHOU", "DONGGUAN", "XIAMEN", "QINGDAO", "ZHEJIANG", "JIANGSU", "GUANGDONG", "FUJIAN", "SHANDONG", "HK", "OVERSEAS", "NEW", "GOLDEN", "GREAT", "UNITED", "ASIA", "PACIFIC", "EAST", "WORLD", "SUN", "STAR", "KING", "TOP", "BEST", "GOOD", "FIRST", "SUPER", "HIGH", "BIG"}
def toks(name):
    return [t for t in re.sub(r"[^A-Z0-9]+", " ", name.upper().replace("&", " AND ")).split() if t not in DROP]
def cgroup(c):
    c = c.lower()
    for k, g in (("taiwan", "taiwan"), ("hong kong", "hong-kong"), ("china", "china"), ("india", "india"), ("pakistan", "pakistan")):
        if k in c: return g
    return ""
d = [json.loads(l) for l in open(os.path.join(BASE, "directory.jsonl"))]
sup = json.load(open(os.path.join(REPO, "suppliers.json")))["companies"]
scan = {r["name"]: r for r in json.load(open(os.path.join(REPO, "data", "supplier_scan.json")))}
seen_slugs = {r.get("slug") for r in scan.values() if r.get("found")}
idx = collections.defaultdict(list)
for r in d:
    t = toks(r["name"])
    if len(t) >= 2: idx[(r["country"], t[0], t[1])].append((t, r))
out = []; per = collections.Counter()
for c in sup:
    g = cgroup(c.get("country", ""))
    if not g: continue
    t = toks(c["name"])
    if len(t) < 2: continue
    distinct = [x for x in t[:3] if x not in GENERIC and len(x) >= 3]
    if not distinct or t[0] in GENERIC and t[1] in GENERIC: continue
    for t2, r in idx.get((g, t[0], t[1]), []):
        if r["slug"] in seen_slugs: continue
        n = 0
        for a, b in zip(t, t2):
            if a == b or a.startswith(b) or b.startswith(a): n += 1
            else: break
        if n >= min(len(t), len(t2), 3) or (n >= 2 and len(distinct) >= 2):
            found = bool(scan.get(c["name"], {}).get("found"))
            out.append({"supplier": c["name"], "supplier_has_page": found, "products": c.get("products", "")[:80], "dir_name": r["name"], "slug": r["slug"],
                        "country": r["country"], "shipments": r["shipments"], "updated": r["updated"], "same_words": n})
            per[(g, found)] += 1
seen = set(); uniq = []
for o in out:
    if o["slug"] in seen: continue
    seen.add(o["slug"]); uniq.append(o)
json.dump(uniq, open(os.path.join(BASE, "siblings.json"), "w"), indent=1)
print("pairs", len(out), "| distinct directory pages", len(uniq), "| with a record from 2026-07-01:", sum(1 for o in uniq if o["updated"] >= "2026-07-01"))
print(dict(per))
for o in uniq[:40]: print(o["country"], "|", o["supplier"], "=>", o["dir_name"], "|", o["shipments"], o["updated"], "| supplier page:", o["supplier_has_page"])
