#!/usr/bin/env python3
"""Evidence network of the saved BIOCORE tracker data (round 33, lane evidence-graph).

LOCAL DATA ONLY. This program makes no network request.
Inputs (read only) are in /home/user/bwebsite/biocore-tracker/.
Outputs: network.json and NETWORK.md in the folder of this file.

Model: each saved bill row is a record. Regular expressions extract entities from
each row. Each entity is a node. Two nodes have an edge when they are on the same row.
"""
import collections
import itertools
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "data")
NORFOLK_BOL = "CMDUCEI0349988"

# --------------------------------------------------------------------------
# 1. Load rows
# --------------------------------------------------------------------------


def load_rows():
    rows = {}

    def add(r, origin):
        k = (r.get("bol", ""), r.get("arrival_date", ""), r.get("shipper", ""),
             r.get("consignee", ""), r.get("description", ""))
        if k not in rows:
            d = dict(r)
            d["origins"] = []
            d["pages"] = []
            rows[k] = d
        rows[k]["origins"].append(origin)
        if r.get("source_url") and r["source_url"] not in rows[k]["pages"]:
            rows[k]["pages"].append(r["source_url"])

    n_ship = n_scan = 0
    with open(os.path.join(BASE, "data/shipments.jsonl")) as f:
        for line in f:
            if line.strip():
                add(json.loads(line), "shipments.jsonl")
                n_ship += 1
    scan = json.load(open(os.path.join(BASE, "data/supplier_scan.json")))
    for c in scan:
        for x in c.get("records", []):
            add(x["rec"], "supplier_scan.json")
            n_scan += 1
    # Rows that exist only as text copies in data/evidence/2026-12-08_rugby_ball_lead.md.
    # They are copied here word for word (the "bol" field holds the identifier the copy gives).
    ev = "data/evidence/2026-12-08_rugby_ball_lead.md"
    evidence_rows = [
        dict(arrival_date="2025-12-09", shipper="SPORTING SYNDICATE INTERNATIONAL PRIVATE LIMITED",
             consignee="ANDYMARK INC",
             description="SPORTS GOODS-INFLATABLE BALL MADE OF SYNTHETIC RUBBER-RUGBY BALL-RUGBY BALL ANDYMARK/FIRST CUSTOMSIED SIZE: 5-",
             origin_port="DELHI AIR CARGO ACC, India", us_port="NEW YORK, UNITED STATES", hs_code="95066940",
             bol="INDIA-SB-7708508", source_url="https://importkey.com/countries/india/andymark-inc",
             page_role="india_export (evidence copy)", mode="air"),
        dict(arrival_date="2024-01-11", shipper="ANDYMARK INC", consignee="INFINITYX TECH SYSTEMS PRIVATE LIMITED",
             description="FTC SOFT TILES 2 X 2 X5/8 GRAY 36 TILES (RUBB [cut in the copy]", origin_port="USA",
             us_port="(export to India)", hs_code="", bol="INDIA-ROW-2024-01-11",
             source_url="https://importkey.com/countries/india/andymark-inc", page_role="india_import (evidence copy)"),
    ]
    for label in ["EV TITANS GENERAL SIZE:5-", "MTA TOUCH MATCH SIZE:5-", "SIZE:1-"]:
        evidence_rows.append(dict(arrival_date="2026-02-28",
                                  shipper="SPORTING SYNDICATE INTERNATIONAL PRIVATE LIMITED",
                                  consignee="ENERVIVE SPORTS SDN BHD",
                                  description="INFLATABLE RUGBY BALL MADE OF SYNTHETICRUBBER- RUGBY BALL-" + label + "",
                                  origin_port="DELHI AIR CARGO ACC INDEL4, India", us_port="KUALA LUMPUR INTL, MALAYSIA",
                                  hs_code="95066940", bol="INDIA-SB-1137180",
                                  source_url="https://importkey.com/countries/india/sporting-syndicate-international-private-limited",
                                  page_role="india_export (evidence copy)", mode="air"))
    evidence_rows.append(dict(arrival_date="2026-02-28", shipper="SPORTING SYNDICATE INTERNATIONAL PRIVATE LIMITED",
                              consignee="ENERVIVE SPORTS SDN BHD", description="RUGBY KEYRING KEY RING-",
                              origin_port="DELHI AIR CARGO ACC INDEL4, India", us_port="KUALA LUMPUR INTL, MALAYSIA",
                              hs_code="95030099", bol="INDIA-SB-1137180",
                              source_url="https://importkey.com/countries/india/sporting-syndicate-international-private-limited",
                              page_role="india_export (evidence copy)", mode="air"))
    # Panjiva copy: AndyMark page, carrier ASF GLOBAL LLC, house bill on master ONEYTPEF80732300.
    evidence_rows.append(dict(arrival_date="", shipper="(not in copy)", consignee="ANDYMARK INC",
                              description="CARRIER NAME ASF GLOBAL LLC HBL: ASFNIFS2511032 MASTER BILL ONEYTPEF80732300",
                              origin_port="", us_port="", hs_code="", bol="ONEYTPEF80732300",
                              source_url="https://panjiva.com/Andymark-Inc/6728243", page_role="panjiva (evidence copy)",
                              extra_company="ASF GLOBAL LLC"))
    # ImportYeti copies (house bills of 2 SSI bills).
    evidence_rows.append(dict(arrival_date="2026-09-30", shipper="SPORTING SYNDICATE INTERNATIONAL PV",
                              consignee="INDESCO RHINO",
                              description="HBL: CUIASPD130926224 2,026 KG 195 PKG 1 CONTAINER INFLATABLE BALL SYNTHETIC RUBBER RUG BALL",
                              origin_port="Jawaharlal Nehrul, India", us_port="New York, New York", hs_code="",
                              bol="CMDUAMC2595499", source_url="https://www.importyeti.com/supplier/sporting-syndicate",
                              page_role="importyeti (evidence copy, user browser)"))
    evidence_rows.append(dict(arrival_date="2026-09-29", shipper="SPORTING SYNDICATE INTERNATIONAL PV",
                              consignee="THE SOCCER WALL COMPANY",
                              description="HBL: MFSRUS025887 3,541 KG 279 PKG 1 CONTAINER FCIU7491164 OTHERS SPORTS TRAINING CONE",
                              origin_port="Jawaharlal Nehrul, India", us_port="New York/Newark Area, Newark, New Jersey",
                              hs_code="", bol="HLCUBO1260823976",
                              source_url="https://www.importyeti.com/supplier/sporting-syndicate",
                              page_role="importyeti (evidence copy, user browser)"))
    for r in evidence_rows:
        add(r, ev)
    out = list(rows.values())
    for i, r in enumerate(out):
        r["rid"] = i
    return out, n_ship, n_scan, len(evidence_rows)


# --------------------------------------------------------------------------
# 2. Normalization and extraction
# --------------------------------------------------------------------------

SUFFIX = {"INC", "LLC", "LTD", "LIMITED", "PRIVATE", "PVT", "CO", "CORP", "CORPORATION", "COMPANY",
          "PV", "PR", "THE", "PTE", "SDN", "BHD", "L", "S", "R", "SRL", "INCORPORATED"}


def norm_company(name):
    if not name:
        return None
    s = name.upper().replace("&", " AND ")
    s = re.sub(r"[^A-Z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    if not s or s in {"NOT IN COPY", "UNKNOWN", "UNAVAILABLE", "NOT AVAILABLE", "N A", "NA", "TO ORDER"}:
        return None
    s = s.replace("INTERNATONAL", "INTERNATIONAL").replace(" INTL ", " INTERNATIONAL ")
    s = re.sub(r" INTL$", " INTERNATIONAL", s)
    # Canonical names for the parties of this question
    if "SPORTING SYNDICATE INT" in s:
        return "SPORTING SYNDICATE INTERNATIONAL"
    if re.match(r"^SPORTING SYNDICATE( PRIVATE LIMITED| PVT LTD)?$", s):
        return "SPORTING SYNDICATE (NAME WITHOUT INTERNATIONAL)"
    if s.startswith("ANDYMARK") or s.startswith("ANDY MARK"):
        return "ANDYMARK"
    if s.startswith("FOR INSPIRATION"):
        return "FIRST (FOR INSPIRATION AND RECOGNITION OF SCIENCE AND TECHNOLOGY)"
    if s.startswith("SOLITAIRE LOGISTIC"):
        return "SOLITAIRE LOGISTIC"
    if re.match(r"^ASF GLOBAL( LLC)?( \d.*)?$", s):
        return "ASF GLOBAL"
    toks = s.split()
    while toks and toks[-1] in SUFFIX:
        toks.pop()
    return " ".join(toks) if toks else s


CARRIER = {"CMDU": "CMA CGM", "APLU": "APL (CMA CGM group)", "ANNU": "ANL (CMA CGM group)", "CHNJ": "CNC (CMA CGM group)",
           "MEDU": "MSC", "ONEY": "ONE", "HLCU": "Hapag-Lloyd", "MAEU": "Maersk", "SAFM": "Safmarine (Maersk)",
           "SEAU": "Sealand (Maersk)", "MCCQ": "MCC (Maersk)", "COSU": "COSCO", "OOLU": "OOCL", "EGLV": "Evergreen",
           "YMLU": "Yang Ming", "YMJA": "Yang Ming", "ZIMU": "ZIM", "HDMU": "HMM", "WHLC": "Wan Hai", "SUDU": "Hamburg Sud",
           "MOLU": "MOL", "NYKS": "NYK", "PABV": "PIL", "EXDO": "Expeditors", "SMLM": "SM Line", "KMTU": "KMTC"}


def iso6346_ok(c):
    vals = {}
    v = 10
    for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        if v % 11 == 0:
            v += 1
        vals[ch] = v
        v += 1
    total = 0
    for i, ch in enumerate(c[:10]):
        n = vals[ch] if ch.isalpha() else int(ch)
        total += n * (2 ** i)
    return (total % 11) % 10 == int(c[10])


def shape(tok):
    return re.sub(r"[0-9]", "9", re.sub(r"[A-Z]", "A", tok))


def compact_digits(s):
    return re.sub(r"\D", "", s)


def parse_date(d, m, y):
    d, m = int(d), int(m)
    y = int(y)
    if y < 100:
        y += 2000
    if not (1 <= m <= 12 and 1 <= d <= 31 and 2000 <= y <= 2030):
        return None
    return "%04d-%02d-%02d" % (y, m, d)


STOP = {"INVOICE", "NO", "NUMBER", "DT", "DTD", "DATE", "DATED", "AS", "PER", "OF", "THE"}

RE_INV = re.compile(r"(?=\b(INVOICE|INV)\b\.?\s*(?:NO|NUMBER)?\.?\s*[:#.]*\s*#?\s*([A-Z0-9][A-Z0-9/\-\.]*(?:\s?[0-9/\-][A-Z0-9/\-]*)?))")
RE_PO = re.compile(r"\b(?:P\s?/\s?O|PO)(?=[\s.:#X0-9])\s*(?:NO\.?|NUMBER|#)?\s*[:#.]*\s*#?\s*([A-Z]{1,2}[0-9]{3,12}|[0-9X][0-9X/\-]{2,15}|SAMPLES?)\b")
RE_SB = re.compile(r"\b(?:S\s?/\s?B|SB|SHIPPING BILL)\s*\.?\s*(?:NO)?\s*[.:]*\s*[:.]?\s*([0-9]{6,7})\b")
RE_IEC = re.compile(r"\bIEC\s*(?:NO|CODE)?\.?\s*[:.#]*\s*([A-Z0-9]{10})\b")
RE_CONT = re.compile(r"\b([A-Z]{3}U)\s?([0-9]{6})\s?([0-9])\b")
RE_HBL = re.compile(r"\b(?:HBL|HOUSE\s?B/?L|AMS HBL)\s*(?:NO)?\.?\s*[:.#]*\s*([A-Z]{2,6}[A-Z0-9]{5,18})\b")
RE_SCAC = re.compile(r"\bSCAC\s*(?:CODE)?\s*[:.]*\s*([A-Z]{4})\b")
RE_HS = re.compile(r"\b(?:HS|HTS|H\.S\.|HSN)\s*(?:CODE)?\s*(?:NO)?\.?\s*[:.\-]*\s*((?:[0-9][0-9.]{3,13}[0-9][\s,/]*)+)")
RE_COUNT = re.compile(r"(?<![0-9,.])\b([0-9]{1,6})\s*(?:\([A-Z \-]+\)\s*)?(CARD ?BOARD CARTONS|CARTONS?|CTNS?|PKGS?|PACKAGES|BOXES|PALLETS|PLTS|BAGS|DRUMS|BUNDLES)\b")
RE_DATE = re.compile(r"\b([0-9]{1,2})[./\-]([0-9]{1,2})[./\-]\s?([0-9]{4}|[0-9]{2})\b")
RE_NOTIFY = re.compile(r"\b(?:NOTIFY(?: PARTY)?|N/P|C/O|ON BEHALF OF|FOR ACCOUNT OF|NAC|AGENT ADDRESS|CARRIER NAME)\s*[:\-]?\s*([A-Z][A-Z0-9&.,' ]{3,40}?(?:INC|LLC|LTD|LIMITED|CORP|CO|GROUP|LOGISTICS)\b\.?)")
RE_TEXTCO = re.compile(r"\b([A-Z][A-Z&]{2,}(?: [A-Z&]{2,}){0,4} (?:INC|LLC|CORP|CORPORATION))\b")


def extract(r):
    """Return a list of (type, value) entities for one row."""
    ents = []
    desc = (r.get("description") or "").upper()
    hsf = (r.get("hs_code") or "").upper()
    # companies
    for role in ("shipper", "consignee"):
        c = norm_company(r.get(role))
        if c:
            ents.append(("company", c))
    if r.get("extra_company"):
        ents.append(("company", norm_company(r["extra_company"])))
    own = {norm_company(r.get("shipper")), norm_company(r.get("consignee")), norm_company(r.get("extra_company"))}
    for rx in (RE_NOTIFY, RE_TEXTCO):
        for m in rx.finditer(desc):
            raw = re.sub(r"^(?:CARRIER NAME|NOTIFY(?: PARTY)?|AGENT ADDRESS|NAC|C/O)\s*[:\-]?\s*", "", m.group(1).strip())
            c = norm_company(raw)
            if not c or len(c) <= 3 or c in own or c.startswith(("HS ", "PO ")):
                continue
            if set(c.split()) & {"BY", "IS", "ARE", "OF", "THE", "TO", "FOR", "WITH", "NO", "ON"}:
                continue
            ents.append(("text_company", c))
    # mentions of the parties inside the goods text
    if re.search(r"ANDY\s?MARK", desc):
        ents.append(("mention", "ANDYMARK"))
    if re.search(r"ANDYMARK/FIRST|\bFIRST ROBOTICS\b|\bUSFIRST\b|\bFRC\b", desc):
        ents.append(("mention", "FIRST"))
    if "BIOCORE" in desc:
        ents.append(("mention", "BIOCORE"))
    # bill and carrier
    bol = (r.get("bol") or "").upper()
    if bol and not bol.startswith("INDIA-"):
        ents.append(("bol", bol))
        p = bol[:4]
        if p.isalpha():
            ents.append(("carrier", CARRIER.get(p, p)))
            ents.append(("bol_prefix", p))
            # bol shape, e.g. CMDUCEI0349988 -> CMDU + AAA9999999
            ents.append(("bol_format", p + "+" + shape(bol[4:])))
    if bol.startswith("INDIA-SB-"):
        ents.append(("sb", bol[len("INDIA-SB-"):]))
    # house bills
    for m in RE_HBL.finditer(desc):
        ents.append(("house_bill", m.group(1)))
        ents.append(("hbl_prefix", m.group(1)[:4]))
    # containers (ISO 6346 check digit)
    for m in RE_CONT.finditer(desc):
        c = m.group(1) + m.group(2) + m.group(3)
        if iso6346_ok(c):
            ents.append(("container", c))
            ents.append(("container_prefix", c[:4]))
    # invoices
    for m in RE_INV.finditer(desc):
        tok = re.sub(r"\s", "", m.group(2)).strip("./-")
        if tok in STOP or not re.search(r"[0-9X]", tok) or len(tok) < 3:
            continue
        if set(tok) <= set("X"):
            ents.append(("invoice_style", "MASKED"))
            continue
        tok = re.sub(r"(DT|DTD|DATE|DATED)$", "", tok)
        ents.append(("invoice", tok))
        ents.append(("invoice_style", shape(tok)))
        pm = re.match(r"^([A-Z]{2,6})(?=[/\-0-9])", tok)
        if pm:
            ents.append(("invoice_prefix", pm.group(1)))
    # PO numbers
    for m in RE_PO.finditer(desc):
        tok = m.group(1)
        if re.fullmatch(r"X+", tok.split("/")[0]):
            ents.append(("po_format", "MASKED"))
            ents.append(("flag", "PO_GIVEN"))
            continue
        ents.append(("po", tok))
        ents.append(("po_format", shape(tok)))
        ents.append(("flag", "PO_GIVEN"))
    # shipping bills, IEC
    for m in RE_SB.finditer(desc):
        ents.append(("sb", m.group(1)))
    for m in RE_IEC.finditer(desc):
        if set(m.group(1)) <= set("X"):
            ents.append(("style", "IEC MASKED"))
        else:
            ents.append(("iec", m.group(1)))
    # HS codes
    hs_found = set()
    for src in (hsf, desc):
        for m in RE_HS.finditer(src):
            for part in re.split(r"[\s,/]+", m.group(1)):
                dg = compact_digits(part)
                if len(dg) >= 6:
                    hs_found.add(dg[:8])
    if re.fullmatch(r"[0-9]{8}", hsf.strip()):
        hs_found.add(hsf.strip())
    for h in hs_found:
        ents.append(("hs", h))
        ents.append(("hs4", h[:4]))
    # SCAC text
    for m in RE_SCAC.finditer(desc):
        ents.append(("scac_text", m.group(1)))
    # counts
    for m in RE_COUNT.finditer(desc):
        n = int(m.group(1))
        unit = m.group(2)
        unit = "CARTONS" if "CART" in unit or "CTN" in unit else unit
        ents.append(("count", "%d %s" % (n, unit)))
        if unit in ("CARTONS", "PKGS", "PACKAGES", "BOXES", "PKG"):
            b = (n // 100) * 100
            ents.append(("count_bucket", "%d-%d packages" % (b, b + 99)))
    # dates inside text
    for m in RE_DATE.finditer(desc):
        d = parse_date(*m.groups())
        if d:
            ents.append(("text_date", d))
            ents.append(("text_month", d[:7]))
    # flags and text style
    if "FREIGHT COLLECT" in desc:
        ents.append(("flag", "FREIGHT COLLECT"))
    if "PREPAID" in desc:
        ents.append(("flag", "PREPAID"))
    if "SELF FILING NVO" in desc:
        ents.append(("flag", "SELF FILING NVO"))
    if re.search(r"\([A-Z \-]+ ONLY\)", desc):
        ents.append(("style", "COUNT IN WORDS (... ONLY)"))
    if '"SHIPPER_DESCRIPTION"' in desc:
        ents.append(("style", "SHIPPER_DESCRIPTION TEMPLATE"))
    if re.search(r"AS PER INVOICE", desc):
        ents.append(("style", "AS PER INVOICE"))
    if re.search(r"CONTAINING SPORTS GOODS", desc):
        ents.append(("style", "CONTAINING SPORTS GOODS"))
    if re.search(r"\bIEC\b", desc):
        ents.append(("style", "IEC GIVEN"))
    if re.search(r"\bS\s?/\s?B\b", desc):
        ents.append(("style", "S/B GIVEN"))
    if re.search(r"SPORTS?\s?GOO\s?DS", desc):
        ents.append(("goods", "SPORTS GOODS"))
    if re.search(r"RUG\s?BY|RUGBY", desc):
        ents.append(("goods", "RUGBY"))
    if re.search(r"ROUND\s?BALL|\bBALLS?\b", desc):
        ents.append(("goods", "BALL"))
    # ports and dates of the row
    if r.get("origin_port"):
        ents.append(("port_origin", r["origin_port"].strip()))
        if "," in r["origin_port"]:
            ents.append(("country_origin", r["origin_port"].split(",")[-1].strip()))
    if r.get("us_port"):
        ents.append(("port_dest", r["us_port"].strip()))
    if r.get("arrival_date"):
        ents.append(("arrival_date", r["arrival_date"]))
        ents.append(("arrival_month", r["arrival_date"][:7]))
    if r.get("mode") == "air":
        ents.append(("flag", "AIR"))
    seen = set()
    out = []
    for e in ents:
        if e[1] and e not in seen:
            seen.add(e)
            out.append(e)
    return out


# Identifier nodes: specific to one lot or one party. Attribute nodes: shared formats and hubs.
IDENT = {"company", "text_company", "mention", "bol", "house_bill", "container", "invoice", "po", "sb", "iec"}


def nid(t, v):
    return t + ":" + v


# --------------------------------------------------------------------------
# 3. Build the graph
# --------------------------------------------------------------------------


def build(rows):
    node_rows = collections.defaultdict(set)
    edge_rows = collections.defaultdict(set)
    row_ents = {}
    for r in rows:
        ents = sorted({nid(t, v) for t, v in extract(r)})
        row_ents[r["rid"]] = ents
        for n in ents:
            node_rows[n].add(r["rid"])
        for a, b in itertools.combinations(ents, 2):
            edge_rows[(a, b)].add(r["rid"])
    adj = collections.defaultdict(set)
    for a, b in edge_rows:
        adj[a].add(b)
        adj[b].add(a)
    return node_rows, edge_rows, adj, row_ents


def ntype(n):
    return n.split(":", 1)[0]


def is_ident(n):
    return ntype(n) in IDENT


def erows(edge_rows, a, b):
    return edge_rows.get((a, b)) or edge_rows.get((b, a)) or set()


def paths_upto(adj, sources, targets, maxlen, allow):
    """All simple paths of at most maxlen edges from a source to a target.
    Intermediate nodes must satisfy allow(n)."""
    res = []
    tset = set(targets)
    for s in sources:
        stack = [(s, [s])]
        while stack:
            node, path = stack.pop()
            if len(path) - 1 >= maxlen:
                continue
            for nb in adj.get(node, ()):
                if nb in path:
                    continue
                if nb in tset:
                    res.append(path + [nb])
                    continue
                if nb in sources:
                    continue
                if not allow(nb):
                    continue
                stack.append((nb, path + [nb]))
    return res


def walk_counts(adj, sources, targets):
    """Number of walks of length 2, 3, 4 from sources to targets in the full graph
    (an upper bound for the number of simple paths)."""
    S, T = set(sources), set(targets)
    v = collections.Counter({s: 1 for s in S})
    out = {}
    for L in range(1, 5):
        nv = collections.Counter()
        for n, c in v.items():
            for nb in adj.get(n, ()):
                nv[nb] += c
        v = nv
        out[L] = sum(v[t] for t in T)
    return out


# --------------------------------------------------------------------------
# 4. Report helpers
# --------------------------------------------------------------------------


def rowlabel(r):
    return "%s %s (%s > %s; %s > %s)" % (r.get("bol") or "-", r.get("arrival_date") or "-",
                                       (r.get("shipper") or "")[:34], (r.get("consignee") or "")[:34],
                                       (r.get("origin_port") or "")[:28], (r.get("us_port") or "")[:28])


def examples(rids, rows, k=2):
    rs = sorted((rows[i] for i in rids), key=lambda r: r.get("arrival_date") or "", reverse=True)
    return [rowlabel(r) for r in rs[:k]]


def main():
    rows, n_ship, n_scan, n_ev = load_rows()
    node_rows, edge_rows, adj, row_ents = build(rows)
    byid = {r["rid"]: r for r in rows}
    md = []
    W = md.append
    tcount = collections.Counter(ntype(n) for n in node_rows)

    W("# Evidence network of the saved data (round 33, lane evidence-graph)")
    W("")
    W("Made by `network.py` from local files only. No network request was made.")
    W("")
    W("Levels: CONFIRMED = read in a saved row (the row is named). LIKELY = follows from saved rows by logic. GUESS = estimate.")
    W("")
    W("## 1. Size of the network")
    W("")
    W("- Input rows: %d lines in shipments.jsonl, %d records in supplier_scan.json, %d rows copied from the evidence file." % (n_ship, n_scan, n_ev))
    W("- Different rows after removal of copies: %d." % len(rows))
    W("- Nodes: %d. Edges: %d. An edge means: the 2 entities are on the same row." % (len(node_rows), len(edge_rows)))
    W("- Nodes by type: " + ", ".join("%s %d" % kv for kv in tcount.most_common()) + ".")
    W("- Identifier types (specific to a lot or a party): " + ", ".join(sorted(IDENT)) + ". All other types are attributes (formats, ports, months, codes). Attributes are hubs.")
    W("")

    # ---------------- Task 3: paths
    S = [n for n in node_rows if n in ("company:ANDYMARK", "company:FIRST (FOR INSPIRATION AND RECOGNITION OF SCIENCE AND TECHNOLOGY)",
                                       "mention:ANDYMARK", "mention:FIRST")]
    T = [n for n in node_rows if n in ("company:SPORTING SYNDICATE INTERNATIONAL", "iec:ABDCS2600K", "invoice_prefix:SSI")]
    T2 = [n for n in node_rows if n == "company:SPORTING SYNDICATE (NAME WITHOUT INTERNATIONAL)"]
    W("## 2. Paths between AndyMark or FIRST and Sporting Syndicate International (at most 4 edges)")
    W("")
    W("- Source nodes: " + ", ".join("`%s` (%d rows)" % (n, len(node_rows[n])) for n in S))
    W("- Target nodes: " + ", ".join("`%s` (%d rows)" % (n, len(node_rows[n])) for n in T))
    W("- Name variants of the maker that map to the target node: " + "; ".join(sorted({byid[i]["shipper"] for i in node_rows.get("company:SPORTING SYNDICATE INTERNATIONAL", ())})) + ".")
    W("- Separate node (not merged, the identity is not proven): `%s`, %d rows, names: %s." % (
        T2[0] if T2 else "-", len(node_rows.get(T2[0], ())) if T2 else 0,
        "; ".join(sorted({byid[i]["shipper"] for i in node_rows.get(T2[0], ())})) if T2 else "-"))
    ip = node_rows.get("invoice_prefix:SSI", set())
    W("- Warning: the invoice prefix `SSI` is on %d rows. Not all are this maker: %s." % (
        len(ip), "; ".join(sorted({byid[i]["shipper"] for i in ip}))))
    W("")
    ident_paths = paths_upto(adj, set(S), T, 4, is_ident)
    W("### 2.1 Paths with identifier nodes only (strong type)")
    W("")
    W("Count: %d paths." % len(ident_paths))
    W("")
    path_records = []
    fam = collections.defaultdict(list)
    for p in sorted(ident_paths, key=len):
        steps = []
        used = set()
        for a, b in zip(p, p[1:]):
            rs = erows(edge_rows, a, b)
            used |= rs
            steps.append({"from": a, "to": b, "rows": [rowlabel(byid[i]) + " [" + ", ".join(byid[i]["pages"][:1]) + "]" for i in sorted(rs)]})
        path_records.append({"nodes": p, "edges": len(p) - 1, "steps": steps, "rows_used": sorted(used)})
        fam[frozenset(used)].append(p)
    W("The paths fall into %d groups. A group is the set of rows that makes the paths. All paths are in network.json." % len(fam))
    W("")
    for k, (rs, ps) in enumerate(sorted(fam.items(), key=lambda kv: (min(len(p) for p in kv[1]), len(kv[0]))), 1):
        W("**Group %d** (%d paths, shortest %d edges). Rows:" % (k, len(ps), min(len(p) for p in ps) - 1))
        for i in sorted(rs):
            W("  - %s [%s] (%s)" % (rowlabel(byid[i]), ", ".join(byid[i]["pages"][:2]), ", ".join(sorted(set(byid[i]["origins"])))))
        W("  - Shortest path: " + "  >  ".join("`%s`" % x for x in min(ps, key=len)))
    W("")
    # paths that use exactly one attribute node as the only non-identifier intermediate
    one_attr = paths_upto(adj, set(S), T, 3, lambda n: True)
    one_attr = [p for p in one_attr if sum(1 for x in p[1:-1] if not is_ident(x)) >= 1]
    W("### 2.2 Paths of at most 3 edges that use attribute nodes (weak type: a shared port, code, month or format)")
    W("")
    W("Count: %d paths. Grouped by the attribute nodes on the path:" % len(one_attr))
    W("")
    grp = collections.Counter()
    for p in one_attr:
        grp[tuple(x for x in p[1:-1] if not is_ident(x))] += 1
    for k, c in grp.most_common(40):
        W("- %s: %d paths" % (" + ".join("`%s` (%d rows)" % (x, len(node_rows[x])) for x in k), c))
    W("")
    wc = walk_counts(adj, S, T)
    W("### 2.3 Paths of 4 edges in the full graph")
    W("")
    W("Number of walks from a source to a target (upper bound for paths): " + ", ".join("%d edges: %d" % (L, wc[L]) for L in sorted(wc)) + ".")
    W("With hubs (ports, HS codes, months, carriers) almost every node is within 4 edges of every other node. A path through a hub is not evidence. Only section 2.1 counts.")
    W("")

    # ---------------- Task 4: Norfolk bill
    nrid = [i for i in node_rows.get("bol:" + NORFOLK_BOL, ())]
    W("## 3. The Norfolk bill %s" % NORFOLK_BOL)
    W("")
    norfolk = {}
    if nrid:
        ents = row_ents[nrid[0]]
        W("Saved text: \"%s\" (CONFIRMED, %s)" % (byid[nrid[0]]["description"], ", ".join(byid[nrid[0]]["pages"])))
        W("")
        W("| Entity on the row | Other rows with the same entity | 2 examples |")
        W("|---|---|---|")
        for n in ents:
            others = node_rows[n] - set(nrid)
            norfolk[n] = {"other_rows": len(others), "examples": examples(others, byid)}
            W("| `%s` | %d | %s |" % (n, len(others), "; ".join(examples(others, byid)) or "none"))
        W("")
    # ---------------- Task 5: maker profile
    W("## 4. Profile of the maker (all saved rows of Sporting Syndicate)")
    W("")
    W("Pattern of the Norfolk lot: origin Mundra, carrier CMA CGM (CMDU), consignee ASF GLOBAL (forwarder), approximately 681 cartons, FREIGHT COLLECT.")
    W("")
    W("| Date | Bill | Carrier | Shipper name on bill | Buyer | Origin | US port | Packages | House bill | Matches of the Norfolk pattern |")
    W("|---|---|---|---|---|---|---|---|---|---|")
    maker_rids = set(node_rows.get("company:SPORTING SYNDICATE INTERNATIONAL", set())) | set(node_rows.get("iec:ABDCS2600K", set()))
    maker_rids |= set(node_rows.get(T2[0], set())) if T2 else set()
    maker_profile = []
    for i in sorted(maker_rids, key=lambda i: byid[i].get("arrival_date") or "", reverse=True):
        r = byid[i]
        ents = row_ents[i]
        car = [e.split(":", 1)[1] for e in ents if ntype(e) == "carrier"]
        cnt = [e.split(":", 1)[1] for e in ents if ntype(e) == "count"]
        hbl = [e.split(":", 1)[1] for e in ents if ntype(e) == "house_bill"]
        m = []
        if "Mundra" in (r.get("origin_port") or ""):
            m.append("Mundra")
        if car and car[0] == "CMA CGM":
            m.append("CMA CGM")
        if "company:ASF GLOBAL" in ents:
            m.append("ASF")
        if any(c.endswith("CARTONS") and 550 <= int(c.split()[0]) <= 800 for c in cnt):
            m.append("~681 cartons")
        if "flag:FREIGHT COLLECT" in ents:
            m.append("freight collect")
        buyer = r.get("consignee")
        maker_profile.append({"date": r.get("arrival_date"), "bol": r.get("bol"), "carrier": car[0] if car else "",
                              "shipper": r.get("shipper"), "buyer": buyer, "origin": r.get("origin_port"),
                              "us_port": r.get("us_port"), "counts": cnt, "house_bill": hbl, "matches": m,
                              "page": r["pages"][:1]})
        W("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %d: %s |" % (
            r.get("arrival_date"), r.get("bol"), car[0] if car else "-", r.get("shipper"), buyer,
            r.get("origin_port"), r.get("us_port"), ", ".join(cnt) or "-", ", ".join(hbl) or "-", len(m), ", ".join(m) or "-"))
    W("")
    # ---------------- Task 6: forwarder pair
    W("## 5. Profile of the forwarder pair Solitaire Logistic and ASF Global")
    W("")
    sol = set(node_rows.get("company:SOLITAIRE LOGISTIC", set()))
    pair = sol & set(node_rows.get("company:ASF GLOBAL", set()))
    asf_india = {i for i in node_rows.get("company:ASF GLOBAL", set()) if "India" in (byid[i].get("origin_port") or "")}
    W("- Saved Solitaire rows: %d. Solitaire to ASF GLOBAL: %d. All ASF GLOBAL rows from India: %d. Other consignees of Solitaire: %s." % (
        len(sol), len(pair), len(asf_india),
        "; ".join("%s (%d)" % kv for kv in collections.Counter(byid[i]["consignee"] for i in sol - pair).most_common())))
    feat_names = ["flag:FREIGHT COLLECT", "flag:PO_GIVEN", "style:COUNT IN WORDS (... ONLY)", "style:IEC GIVEN", "style:S/B GIVEN",
                  "style:SHIPPER_DESCRIPTION TEMPLATE", "style:AS PER INVOICE"]
    W("")
    W("| Date | Bill | Carrier | Origin > US port | Goods (start) | PO formats | Invoice styles | Features |")
    W("|---|---|---|---|---|---|---|---|")
    pair_rows = []
    for i in sorted(sol, key=lambda i: byid[i].get("arrival_date") or "", reverse=True):
        r = byid[i]
        ents = row_ents[i]
        pf = [e.split(":", 1)[1] for e in ents if ntype(e) == "po_format"]
        isty = [e.split(":", 1)[1] for e in ents if ntype(e) == "invoice_style"]
        car = [e.split(":", 1)[1] for e in ents if ntype(e) == "carrier"]
        f = [x.split(":", 1)[1] for x in feat_names if x in ents]
        pair_rows.append({"bol": r["bol"], "date": r["arrival_date"], "consignee": r["consignee"], "po_formats": pf,
                          "invoice_styles": isty, "features": f})
        W("| %s | %s | %s | %s > %s | %s | %s | %s | %s |" % (r["arrival_date"], r["bol"], car[0] if car else "-",
                                                         r["origin_port"], r["us_port"], r["description"][:50].replace("|", "/"),
                                                         ", ".join(pf) or "-", ", ".join(isty) or "-", ", ".join(f) or "-"))
    W("")
    fc = collections.Counter()
    for i in pair:
        for x in feat_names:
            if x in row_ents[i]:
                fc[x] += 1
    W("Feature counts in the %d Solitaire to ASF GLOBAL rows: %s." % (len(pair), ", ".join("%s %d" % (k.split(':', 1)[1], v) for k, v in fc.most_common())))
    W("")
    # ---------------- Task 7: AndyMark and FIRST
    W("## 6. Profile of AndyMark and FIRST (rows where they are a named party)")
    W("")
    W("| Date | Bill | Carrier | Shipper > Consignee | Origin > US port | Goods | PO, invoice, HBL, SCAC, flags |")
    W("|---|---|---|---|---|---|---|")
    am_rids = set()
    for n in S:
        am_rids |= node_rows[n]
    am_rows = []
    for i in sorted(am_rids, key=lambda i: byid[i].get("arrival_date") or "", reverse=True):
        r = byid[i]
        ents = row_ents[i]
        car = [e.split(":", 1)[1] for e in ents if ntype(e) == "carrier"]
        fmt = [e for e in ents if ntype(e) in ("po", "po_format", "invoice", "invoice_style", "house_bill", "scac_text", "flag", "style", "container")]
        am_rows.append({"bol": r["bol"], "date": r["arrival_date"], "shipper": r["shipper"], "consignee": r["consignee"],
                        "carrier": car[0] if car else "", "formats": fmt, "page": r["pages"][:1]})
        W("| %s | %s | %s | %s > %s | %s > %s | %s | %s |" % (r["arrival_date"], r["bol"], car[0] if car else "-", r["shipper"], r["consignee"],
                                                         r["origin_port"], r["us_port"], r["description"][:40].replace("|", "/"),
                                                         ", ".join(fmt) or "none"))
    W("")
    # format agreement
    fmt_types = {"po_format", "invoice_style", "invoice_prefix", "container_prefix", "hbl_prefix", "scac_text", "flag", "style", "bol_format", "carrier", "port_origin", "port_dest", "count_bucket"}
    am_fmt = collections.defaultdict(set)
    for i in am_rids:
        for e in row_ents[i]:
            if ntype(e) in fmt_types:
                am_fmt[e].add(i)
    shared = []
    if nrid:
        for e in row_ents[nrid[0]]:
            if e in am_fmt:
                shared.append((e, sorted(am_fmt[e])))
    W("Formats on the Norfolk row that also occur on an AndyMark or FIRST row: %s." % (
        "; ".join("`%s` (%d rows: %s)" % (e, len(v), ", ".join(byid[i]["bol"] for i in v[:2])) for e, v in shared) or "none"))
    W("")

    # ---------------- Extra checks (formats of the Norfolk row in the full data)
    W("## 7. Extra checks of the Norfolk formats")
    W("")
    for fmt in ("po_format:A99999", "invoice_style:AAA/99-99/AA9999", "container_prefix:FSCU", "text_date:2026-09-17", "text_date:2026-09-15", "count_bucket:600-699 packages"):
        rs = sorted(node_rows.get(fmt, set()), key=lambda i: byid[i].get("arrival_date") or "")
        W("- `%s`: %d rows." % (fmt, len(rs)))
        for i in rs:
            r = byid[i]
            toks = [e for e in row_ents[i] if ntype(e) in ("po", "invoice", "container", "sb", "count")]
            W("  - %s; %s; text: \"%s\"" % (rowlabel(r), ", ".join(toks), (r.get("description") or "")[:160].replace("|", "/")))
    office = collections.Counter()
    for n in node_rows:
        if n.startswith("bol:CMDU"):
            office[n[8:11]] += len(node_rows[n])
    W("- CMA CGM bills by the 3 letters after CMDU (CEI is on the Norfolk bill): CEI %d rows, CAD %d rows, AMC %d rows. Total CMDU bills: %d." % (
        office.get("CEI", 0), office.get("CAD", 0), office.get("AMC", 0), sum(office.values())))
    for code in ("CEI",):
        rs = [i for n in node_rows if n.startswith("bol:CMDU" + code) for i in node_rows[n]]
        for i in sorted(rs, key=lambda i: byid[i].get("arrival_date") or ""):
            W("  - %s" % rowlabel(byid[i]))
    same_day = [i for i in node_rows.get("arrival_date:2026-11-09", set()) if byid[i].get("bol") != NORFOLK_BOL]
    W("- Rows with the same arrival date 2026-11-09: %d. From India: %d. At Norfolk: %d. On CMA CGM: %d." % (
        len(same_day), sum(1 for i in same_day if "India" in (byid[i].get("origin_port") or "")),
        sum(1 for i in same_day if "Norfolk" in (byid[i].get("us_port") or "")),
        sum(1 for i in same_day if (byid[i].get("bol") or "").startswith("CMDU"))))
    for i in same_day:
        r = byid[i]
        if "India" in (r.get("origin_port") or "") or "Norfolk" in (r.get("us_port") or "") or (r.get("bol") or "").startswith("CMDU"):
            W("  - %s" % rowlabel(r))
    am_ids = [e for i in am_rids for e in row_ents[i] if ntype(e) in ("po", "po_format", "invoice", "invoice_style", "container", "iec", "sb", "scac_text")]
    W("- Identifier formats (PO, invoice, container, IEC, S/B, SCAC text) on AndyMark or FIRST rows: %s." % (", ".join(sorted(set(am_ids))) or "none"))
    asf_scac = collections.Counter()
    for i in node_rows.get("scac_text:ASFN", set()):
        asf_scac[byid[i]["shipper"]] += 1
    W("- Rows with the text SCAC ASFN, by shipper: %s." % "; ".join("%s %d" % kv for kv in asf_scac.most_common()))
    W("")

    # ---------------- write JSON
    nodes_list = sorted(node_rows)
    idx = {n: k for k, n in enumerate(nodes_list)}
    data = {
        "about": "Evidence network of the saved BIOCORE tracker rows. Local data only. Edge = 2 entities on the same row. "
                 "Edges list [node index a, node index b, row count, up to 3 row ids]. Rows list the entity indexes of each row.",
        "counts": {"rows": len(rows), "nodes": len(nodes_list), "edges": len(edge_rows),
                   "nodes_by_type": dict(tcount), "ident_paths": len(ident_paths), "attr_paths_upto3": len(one_attr),
                   "walks_source_to_target": wc},
        "nodes": [{"id": n, "type": ntype(n), "ident": is_ident(n), "rows": len(node_rows[n]), "degree": len(adj[n])} for n in nodes_list],
        "rows": [{"rid": r["rid"], "bol": r.get("bol"), "date": r.get("arrival_date"), "shipper": r.get("shipper"),
                  "consignee": r.get("consignee"), "origins": sorted(set(r["origins"])), "pages": r["pages"],
                  "entities": [idx[n] for n in row_ents[r["rid"]]]} for r in rows],
        "edges": [[idx[a], idx[b], len(v), sorted(v)[:3]] for (a, b), v in edge_rows.items()],
        "paths_identifier_only": path_records,
        "norfolk": norfolk,
        "maker_profile": maker_profile,
        "solitaire_rows": pair_rows,
        "andymark_first_rows": am_rows,
        "norfolk_formats_shared_with_andymark_first": [[e, [byid[i]["bol"] for i in v]] for e, v in shared],
    }
    with open(os.path.join(OUT, "network.json"), "w") as f:
        json.dump(data, f, separators=(",", ":"))
    with open(os.path.join(OUT, "network_auto.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    print("rows", len(rows), "nodes", len(nodes_list), "edges", len(edge_rows), "ident paths", len(ident_paths))


if __name__ == "__main__":
    main()
