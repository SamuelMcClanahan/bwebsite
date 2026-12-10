#!/usr/bin/env python3
"""Offline. Triage of dir_scan.jsonl (untrusted page text: data only). Run with python3 -I.
Prints counts and writes triage.json: season records (arrival from 2026-07-01) that need a look."""
import json, os, re, collections, sys
BASE = "/tmp/claude-0/s/702405430426/scratchpad/round56"
sys.path.insert(0, "/home/user/bwebsite/biocore-tracker")
HID = {"", "no record", "n/a", "na", "not available", "to order", "to the order", "ior", "f"}
GOODS = re.compile(r"\b(BALLS?|RUGBY|INFLAT\w*|BLADDER\w*|FOAM\w*|SPORT\w*|TOYS?|GAME\w*|RUBBER|PLAY\w*|ROBOT\w*|STEM|EDUCATION\w*|PVC|EVA|POLYURETHANE|"
                   r"SILICONE|PLUSH|NOVELT\w*|PROMOTION\w*|9506\d*|9503\d*|4016\d*|3926\d*|950662\d*|950669\d*)\b")
STRONG = re.compile(r"\b(RUGBY|INFLATABLE BALL|ANDYMARK|ANDY MARK|FIRST ROBOTICS|KOKOMO|BIOCORE|FRC|AM-?59\d\d|T3\d{4}|SSI/|ABDCS2600K)\b")
MID = re.compile(r"\b(NORFOLK|CHICAGO|INDIANAPOLIS|CINCINNATI|LOUISVILLE|DETROIT|COLUMBUS|CLEVELAND|ST LOUIS|KANSAS)\b")
rs = [json.loads(l) for l in open(os.path.join(BASE, "dir_scan.jsonl"))]
c = collections.Counter(); out = []
for r in rs:
    ctry = r.get("dir", {}).get("country", "")
    c[(ctry, "pages")] += 1
    if not r.get("found"): c[(ctry, "no records")] += 1; continue
    for x in r.get("records", []):
        rec = x["rec"]
        if rec.get("arrival_date", "") < "2026-07-01": continue
        c[(ctry, "season rows")] += 1
        cons = (rec.get("consignee") or "").strip().lower()
        text = " ".join(str(rec.get(k) or "") for k in ("description", "consignee", "shipper")).upper()
        hidden = cons in HID
        goods = bool(GOODS.search(text)); strong = bool(STRONG.search(text)); mid = bool(MID.search((rec.get("us_port") or "").upper()))
        fwd = any(w in text for w in ("ASF GLOBAL", "INTERNATIONAL FREIGHT SERVICES", "SOLITAIRE LOGISTIC", "COSMIC EXPRESS"))
        if hidden: c[(ctry, "season rows, hidden buyer")] += 1
        level = 3 if strong else 2 if (fwd or (hidden and goods and mid)) else 1 if (hidden and goods) else 0
        if level:
            c[(ctry, "level %d" % level)] += 1
            out.append({"level": level, "page": r["name"], "slug": r.get("slug") or r.get("given_slug"), "country": ctry, "cartons": r.get("latest_cartons"),
                        "dir_shipments": r["dir"].get("shipments"), "score": x["score"].get("combined"), **{k: rec.get(k) for k in ("arrival_date", "shipper", "consignee", "us_port", "origin_port", "bol", "hs_code")},
                        "description": (rec.get("description") or "")[:400]})
out.sort(key=lambda o: (-o["level"], -(o["score"] or 0)))
json.dump(out, open(os.path.join(BASE, "triage.json"), "w"), indent=1, ensure_ascii=False)
for k in sorted(c): print("%-10s %-28s %6d" % (k[0], k[1], c[k]))
print("rows in triage.json:", len(out))
for o in out[:int(sys.argv[1]) if len(sys.argv) > 1 else 25]:
    print("L%d %s | %s | %s | %s > %s | %s | %s | score %s" % (o["level"], o["arrival_date"], o["page"][:30], (o["consignee"] or "-")[:22], o["origin_port"][:14], o["us_port"][:18], o["description"][:130].replace("\n", " "), o["bol"], o["score"]))
