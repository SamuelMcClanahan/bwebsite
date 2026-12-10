#!/usr/bin/env python3
"""Offline. Make the selection files for dir_scan.py from directory.jsonl (rules of the method review, round 56).
Run with python3 -I. A firm is 'read' if the supplier scan has a page at the same address, or dir_scan.jsonl has the address.
Files: sel_step0.json (other name forms of list names and lane names), sel_taiwan.json (all with a season date),
sel_pakistan_a/b.json, sel_india_a/b.json, sel_hongkong_a/b.json, sel_china_c1..c4.json."""
import collections, json, os, re
BASE = "/tmp/claude-0/s/702405430426/scratchpad/round56"
REPO = "/home/user/bwebsite/biocore-tracker"
SEASON = "2026-07-01"
LEGAL = r"(?:CO(?:MPANY)?|LTD|LIMITED|LIMITE|LIMIT|LIMI|LIM|LI|L|INC|CORP(?:ORATION)?|CORPORATIO|CORPORAT|LLC|PVT|PRIVATE|PRIVAT|PRIVA|PRIV|PRI|PR|PV|P|PTE)"
MAP = {"INTL": "INTERNATIONAL", "INDL": "INDUSTRIAL", "IND": "INDUSTRIAL", "MFG": "MANUFACTURING", "HK": "HONG KONG", "ENT": "ENTERPRISE", "ENTERPRISES": "ENTERPRISE",
       "INDUSTRIES": "INDUSTRIAL", "INDUSTRY": "INDUSTRIAL", "EXPORTS": "EXPORT", "SPORTS": "SPORT", "PLASTICS": "PLASTIC", "TOYS": "TOY"}


def wide_key(name):
    """Key for a match of a list name with a directory name (the site cuts names at 35 characters)."""
    n = re.sub(r"\([^)]*\)", " ", name.upper())            # notes in brackets
    n = n.replace("INT'L", "INTL").replace("&", " AND ")
    n = re.sub(r"[^A-Z0-9]+", " ", n).strip()[:35].strip()
    toks = n.split()
    while toks and re.fullmatch(LEGAL, toks[-1]):
        toks.pop()
    toks = [MAP.get(t, t) for t in toks if t not in ("AND", "THE")]
    return " ".join(" ".join(toks).split())


def cgroup(c):
    c = c.lower()
    for k, g in (("taiwan", "taiwan"), ("hong kong", "hong-kong"), ("china", "china"), ("india", "india"), ("pakistan", "pakistan")):
        if k in c:
            return g
    return ""


STRONG = re.compile(r"\b(SPORT(?!SWEAR)\w*|BALL\w*|RUBBER\w*|INFLAT\w*|TOY\w*|FOAM\w*|EVA|PVC|VINYL|POLYURETHANE|URETHANE|LATEX|BLADDER\w*|BALLOON\w*|"
                    r"LEISURE|GAME\w*|PLAY\w*|RECREATION\w*|ATHLETIC\w*|FITNESS|GYM\w*|RUGBY|SOCCER|FOOTBALL\w*|BASKETBALL|VOLLEYBALL|CRICKET|HOCKEY|YOGA|"
                    r"AMUSEMENT|KIDS|BABY|SILICONE|SPONGE|NEOPRENE|TPR|NOVELT\w*|TIYU|WENTI|WANJU|QIUYE|CHONGQI|SUJIAO|XIANGSU|HAIMIAN)\b")
WEAK = re.compile(r"\b(PLASTIC\w*|POLYMER\w*|CRAFT\w*|GIFT\w*|MOLD\w*|MOULD\w*|OUTDOOR|PROMO\w*|PET|STATIONERY)\b")
EXCL = re.compile(r"\b(TEXTILE\w*|FABRIC\w*|GARMENT\w*|APPAREL\w*|CLOTH\w*|FOOD\w*|RICE|SPICE\w*|TEA|SURGICAL\w*|PHARMA\w*|STEEL\w*|FREIGHT\w*|LOGISTIC\w*|SHIPPING|"
                  r"CARGO|FORWARD\w*|EXPRESS|CHEMICAL\w*|GRANITE\w*|MARBLE\w*|STONE\w*|CARPET\w*|RUGS?|HANDICRAFT\w*|JEWEL\w*|GEMS?|AGRO\w*|SEAFOOD\w*|MARINE|TYRE\w*|"
                  r"AUTO\w*|ENGINEER\w*|CASTING\w*|FORG\w*|ELECTRIC\w*|ELECTRONIC\w*|COTTON|YARN\w*|SPINNING|MILLS?|KNIT\w*|HOSIERY|DENIM|TOWEL\w*|LINEN\w*|FURNI\w*|"
                  r"PAPER\w*|PACKAG\w*|GLASS\w*|CERAMIC\w*|BRASS|ALUMIN\w*|METAL\w*|TOOLS?|INSTRUMENT\w*|FASHION\w*|SILK\w*|WOOL\w*|HERBAL\w*|ORGANIC\w*|SEEDS?|PIPES?|"
                  r"VALVE\w*|BEARING\w*|CABLE\w*|WIRE\w*|PUMPS?|MOTORS?|TRACTOR\w*|MACHIN\w*|HARDWARE|FASTENER\w*|LINES?|LEATHERS?(?! SPORT)|GLOVES?(?! SPORT)|BANK|AIRLINE\w*)\b")
TAIWAN_WORDS = re.compile(r"\b(TAIWAN|TAIPEI|TAICHUNG|TAINAN|KAOHSIUNG|HSINCHU|TAOYUAN)\b")
LANE = re.compile(r"^(SOLITAIRE LOGISTIC|SPORTING SYNDICATE|MACRO GIANT|COSMIC EXPRESS|INTERNATIONAL FREIGHT SERVICES|ASF GLOBAL|ASF ASIA|BUILD RAY)")

d = [json.loads(l) for l in open(os.path.join(BASE, "directory.jsonl"))]
sup = json.load(open(os.path.join(REPO, "suppliers.json")))["companies"]
scan_slugs = {r.get("slug") for r in json.load(open(os.path.join(REPO, "data", "supplier_scan.json"))) if r.get("found")}
read = set(scan_slugs)
p = os.path.join(BASE, "dir_scan.jsonl")
if os.path.exists(p):
    read |= {json.loads(l)["given_slug"] for l in open(p)}
if os.path.exists(os.path.join(BASE, "tried_addresses.txt")):
    read |= {l.strip().rsplit("/i/", 1)[1] for l in open(os.path.join(BASE, "tried_addresses.txt")) if "/i/" in l}
supkeys = collections.defaultdict(set)          # country group -> wide keys of list names
for c in sup:
    g = cgroup(c.get("country", ""))
    k = wide_key(c["name"])
    if g and len(k) >= 6:
        supkeys[g].add(k)
# Taiwan firms can be filed under China or Hong Kong by the site
for g in ("china", "hong-kong"):
    supkeys[g] |= supkeys["taiwan"]
sib = set()
sp = os.path.join(BASE, "siblings.json")
if os.path.exists(sp):
    sib = {o["slug"] for o in json.load(open(sp))}

sel = collections.defaultdict(list)
for r in d:
    if r["slug"] in read:
        continue
    n = r["name"].upper(); g = r["country"]; u = r["updated"]; s = r["shipments"]
    listname = wide_key(r["name"]) in supkeys.get(g, ())
    lane = bool(LANE.match(n))
    strong = bool(STRONG.search(n)); weak = bool(WEAK.search(n)); excl = bool(EXCL.search(n))
    row = dict(r, listname=listname, lane=lane, strong=strong)
    if (listname or lane or r["slug"] in sib) and (u >= SEASON or lane):
        sel["step0"].append(row); continue
    if g == "taiwan":
        if u >= SEASON: sel["taiwan"].append(row)
    elif g == "pakistan":
        if u >= SEASON and strong: sel["pakistan_a"].append(row)
        elif u >= "2026-09-01" and s <= 300 and not excl: sel["pakistan_b"].append(row)
    elif g == "india":
        if u >= SEASON and strong: sel["india_a"].append(row)
        elif u >= "2026-10-01" and s <= 30 and not excl and not weak: sel["india_b"].append(row)
    elif g == "hong-kong":
        if u >= SEASON and (strong or weak): sel["hongkong_a"].append(row)
        elif u >= "2026-10-01" and s <= 30 and not excl: sel["hongkong_b"].append(row)
    elif g == "china":
        if TAIWAN_WORDS.search(n) and u >= SEASON: sel["china_c2"].append(row)
        elif strong and u >= "2026-09-01" and s <= 300: sel["china_c3"].append(row)
        elif strong and u >= "2026-09-01" and s <= 1000: sel["china_c4"].append(row)
tot = 0
for k in sorted(sel):
    json.dump(sel[k], open(os.path.join(BASE, "sel_%s.json" % k), "w"))
    tot += len(sel[k])
    print("sel_%-12s %6d" % (k, len(sel[k])), "| examples:", "; ".join(x["name"] for x in sel[k][:4]))
print("total", tot, "| directory rows", len(d), "| addresses that are read", len(read))
