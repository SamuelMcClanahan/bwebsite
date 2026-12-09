# NETWORK.md: evidence network of the saved data (round 33, lane evidence-graph)

Made on 2026-12-09 by `network.py` in this folder. Local files only. No network request was made.
The tracker poll appended rows to shipments.jsonl during this work. This run read 9,913 lines (plus supplier_scan.json and 9 rows copied from the evidence file). After removal of copies: 9,919 rows, 23,355 nodes, 358,602 edges.

## Short answer

- **The network gives no new link between AndyMark or FIRST and the maker.** (CONFIRMED for the saved data.)
- Only 2 independent bridges exist. All 176 identifier-only paths of at most 4 edges use one of them:
  1. The India air row of 2025-12-09 (shipping bill 7708508): the maker to ANDYMARK INC, text "ANDYMARK/FIRST". This is a direct edge. It was already known. (CONFIRMED, evidence copy of importkey.com/countries/india/andymark-inc.)
  2. ASF GLOBAL as a shared node. One side: the Panjiva copy (house bill ASFNIFS2511032 on master ONEYTPEF80732300, AndyMark). Other side: the Norfolk row CMDUCEI0349988 (consignee ASF GLOBAL, IEC ABDCS2600K). ASF GLOBAL is a hub: 89 saved rows, many shippers and goods. A path through a hub is weak. This bridge was already known and rated WEAK in FINDINGS 0.10.
- The other 15 path groups are the same bridge 2 with an extra step through other Solitaire bills (pipe stands, yarn, furniture, cups, fabric) or through the Macro Giant master bill. They add no new information.
- With attribute nodes (ports, HS codes, months, carriers) the graph is almost fully linked. There are 2,733,917 walks of 4 edges from the AndyMark/FIRST nodes to the maker nodes. Thus "a path exists" means nothing in a graph of this type. Only identifier paths count. (CONFIRMED, computed.)
- Answer to the idea "more volume gives the solution": in this data, more rows add more hub paths, not more identifier paths. The buyer of the Norfolk lot is an identifier that is not in any saved row (the house bill, the notify party, the India export row of shipping bill 6932765). Volume cannot make an identifier that the public rows do not contain. (LIKELY, by logic.)

## Findings with counts (each: rows that support it, 2 example bills)

| # | Finding | Level | Supporting rows | 2 examples |
|---|---|---|---|---|
| 1 | Direct edge AndyMark to the maker exists only on the India air row. | CONFIRMED | 1 | India S/B 7708508 (2025-12-09) |
| 2 | AndyMark to ASF GLOBAL edge exists only in the Panjiva copy. No ImportKey row in the saved data names ASF on an AndyMark bill. | CONFIRMED | 1 | ONEYTPEF80732300 (Panjiva copy) |
| 3 | The Norfolk row is the only saved row with IEC ABDCS2600K, invoice SSI/26-27/EX5464, PO T32636, S/B 6932765, container FSCU8311034. No second row shares any of these identifiers. | CONFIRMED | 1 | CMDUCEI0349988 |
| 4 | The invoice prefix "SSI" is not unique to the maker. Simon Sports Industries (Pakistan, gloves, buyer Swix Sports USA) uses SSI/ and NSSI/ invoices. Its invoice style (SSI/5608/2020) differs from the Norfolk style (SSI/26-27/EX5464). | CONFIRMED | 4 | CMDUAKI0280527 (2020-07-01), CMDUAKI0274965 (2020-04-06) |
| 5 | The Norfolk invoice style AAA/99-99/AA9999 is on no other saved row. | CONFIRMED | 0 other | - |
| 6 | PO format letter + 5 digits (T32636) is on 2 other rows. Neither is AndyMark or the maker: Harson Sports to Nasco Education (PO E77966, rubber ball, 2018) and Toptowel to Battle Sports (PO B12690, towels, 2026). | CONFIRMED | 2 | CMDUCNCT356452, COSU6500971850 |
| 7 | No AndyMark or FIRST row has a PO, invoice, container, IEC or SCAC text. Their goods text is short ("ROUNDBALL", "MOTOR"). Thus no identifier format on the Norfolk row agrees with an AndyMark format. The only shared attribute is the carrier CMA CGM, from 2 FIRST rows (FMS equipment, Sydney to Philadelphia). | CONFIRMED | 0 format matches | CMDUMBE0471826, CMDUMBE0444501 (carrier only) |
| 8 | The Norfolk text form is the usual Solitaire template for CMA CGM bills from Mundra: count in words "(... ONLY)", "INVOICE NO.", "S/B NO. :", "HS CODE", "PO", container, "IEC NO.", "SCAC CODE : ASFN", "FREIGHT COLLECT". The 3 pipe stand bills have the same template. | CONFIRMED | 3 + Norfolk | CMDUCAD0911896, CMDUCAD0910723 |
| 9 | Of 10 saved Solitaire to ASF GLOBAL rows: 6 say FREIGHT COLLECT, 6 give a PO, 5 give IEC and S/B. The 4 rows on ONE bills use a different template ("SHIPPER_DESCRIPTION") without these fields. PO formats in the pair: 10 digits (3000018983, 1000037505), 6 digits (467678 and others), masked, and T32636 (only once). | CONFIRMED | 10 | MEDUAHA27030, CMDUEID1008277 |
| 10 | The Norfolk S/B date 2026-09-17 is also the S/B date of 2 Solitaire pipe stand lots (S/B 6927401, 6927484, 6927474; arrival Charleston 2026-11-22). The Norfolk lot thus joined Solitaire's Mundra flow in the same days. This says nothing about the buyer. | CONFIRMED (dates); LIKELY (same flow) | 2 | CMDUCAD0911896, CMDUCAD0910723 |
| 11 | The bill series CMDUCEI (CMA CGM) has 3 other saved rows: Universal Sports Industries to Everlast Sports, Mundra to New York, 2026-10-30 and 2026-12-01. Sports goods from Mundra on this series are normal. No link to AndyMark. | CONFIRMED | 3 | CMDUCEI0349807, CMDUCEI0351941 |
| 12 | Same arrival date 2026-11-09: 27 other rows. None is from India, at Norfolk or on CMA CGM. No vessel data for the Norfolk bill is saved (VESSELS.md watches only the Kaohsiung to Los Angeles service). | CONFIRMED | 0 relevant | - |
| 13 | Container prefix FSCU: 6 other rows (key chains, tote bags, yarn, fitness goods). No link to AndyMark or the maker. | CONFIRMED | 6 | OOLU2339609471, OOLU2318936970 |
| 14 | Package count 600 to 699: 20 other rows. One has the same Indian "count in words" style from Mundra: 610 cartons of boxing gloves to 9Round Franchising (2016). The style is an Indian export habit, not a sign of a buyer. | CONFIRMED | 20 | MSCUOI814341, EGLV479600008691 |
| 15 | No saved row of the maker with a named US buyer has the Norfolk pattern (Mundra, CMA CGM, ASF GLOBAL, ~681 cartons, freight collect). Best partial match: CMA CGM only (Indesco Rhino 2026-09-30, Rhino Sport Leisure 2025-07-01 and 2025-08-24, The Croquet Store 2026-06-27), all from Nhava Sheva or Colombo to New York. Mundra appears once, under the name "SPORTING SYNDICATE" without "International" (American Soccer Co, 2024-05-09, MSC to Los Angeles); that this is the same company is not proven. | CONFIRMED | 0 full, 4 partial | CMDUAMC2595499, CMDUAMC2391940 |
| 16 | FINDINGS 0.6 names a lot of 610 cartons to DMC Licensing from Mundra (2024-11-26). That row is not in the saved data. The network cannot check it. | CONFIRMED (absent) | 0 | - |
| 17 | The saved maker rows carry almost no carton counts (only the 2016 row, 1,517 cartons, and the ImportYeti copies, 195 and 279 packages). A carton-count profile of the maker's buyers is thus not possible from saved data. | CONFIRMED | 3 | MOLU13902978837, CMDUAMC2595499 |
| 18 | Text SCAC "ASFN" is on 23 rows: Solitaire (6), ASF Global Vietnam (9), Seamaster Shanghai (4), Tianjin Ganghang (2), Tan Phat (2). Thus ASFN in text is ASF's habit across its agents, not a buyer sign. | CONFIRMED | 23 | HLCUSGN2609BTPV4, CMDUCAD0911896 |

## Limits

- ImportKey shows only the 5 newest rows of each company page. FINDINGS says Solitaire had 195 visible rows when read earlier; only 17 are saved. A larger saved set could change counts 8 and 9. It cannot add the missing identifier (buyer) unless such a row names it.
- Name matching is by rules (see `norm_company`). "SPORTING SYNDICATE" without "International" is kept separate. Truncated names (ImportKey cuts at about 34 characters) can split one company into 2 nodes.
- Regular expressions miss some fields in broken text (ImportKey inserts spaces in long text). The text-company extraction is noisy and found no notify party on any row of interest.
- The evidence-file rows (India rows, Panjiva copy, ImportYeti copies) are copies of page text, not full records.

## Rules check (this lane)

- No network request was made. No site was opened. No file in /home/user/bwebsite was changed. Nothing was committed.
- No bill, container, shipping bill or order number was guessed or enumerated. The program only matches numbers that are in saved rows.
- The ImportYeti and Panjiva values used are the copies that are already saved in data/evidence (read earlier by the user's browser or by earlier rounds). This lane did not read those sites.
- Near miss: none. One note: shipments.jsonl grew during the run (the tracker poll writes to it). The program only reads it.

---

# Program output (network_auto.md, unchanged)

# Evidence network of the saved data (round 33, lane evidence-graph)

Made by `network.py` from local files only. No network request was made.

Levels: CONFIRMED = read in a saved row (the row is named). LIKELY = follows from saved rows by logic. GUESS = estimate.

## 1. Size of the network

- Input rows: 9911 lines in shipments.jsonl, 10512 records in supplier_scan.json, 9 rows copied from the evidence file.
- Different rows after removal of copies: 9919.
- Nodes: 23355. Edges: 358602. An edge means: the 2 entities are on the same row.
- Nodes by type: bol 9212, company 7183, arrival_date 2571, container 843, hs 730, count 622, po 276, hs4 273, invoice 218, text_date 179, port_origin 136, arrival_month 133, container_prefix 118, bol_format 112, invoice_style 106, text_month 70, house_bill 56, invoice_prefix 56, country_origin 53, bol_prefix 49, carrier 48, count_bucket 47, sb 47, po_format 42, text_company 42, port_dest 38, scac_text 38, hbl_prefix 28, iec 12, style 7, flag 5, goods 3, mention 2.
- Identifier types (specific to a lot or a party): bol, company, container, house_bill, iec, invoice, mention, po, sb, text_company. All other types are attributes (formats, ports, months, codes). Attributes are hubs.

## 2. Paths between AndyMark or FIRST and Sporting Syndicate International (at most 4 edges)

- Source nodes: `company:ANDYMARK` (20 rows), `company:FIRST (FOR INSPIRATION AND RECOGNITION OF SCIENCE AND TECHNOLOGY)` (4 rows), `mention:ANDYMARK` (1 rows), `mention:FIRST` (1 rows)
- Target nodes: `iec:ABDCS2600K` (1 rows), `invoice_prefix:SSI` (5 rows), `company:SPORTING SYNDICATE INTERNATIONAL` (23 rows)
- Name variants of the maker that map to the target node: SPORTING SYNDICATE INTERNATIONAL; SPORTING SYNDICATE INTERNATIONAL PR; SPORTING SYNDICATE INTERNATIONAL PRIVATE LIMITED; SPORTING SYNDICATE INTERNATIONAL PV; SPORTING SYNDICATE INTERNATONAL PVT; SPORTING SYNDICATE INTL PVT LTD.
- Separate node (not merged, the identity is not proven): `company:SPORTING SYNDICATE (NAME WITHOUT INTERNATIONAL)`, 4 rows, names: SPORTING SYNDICATE; SPORTING SYNDICATE PRIVATE LIMITED.
- Warning: the invoice prefix `SSI` is on 5 rows. Not all are this maker: SIMON SPORTS INDUSTRIES; SOLITAIRE LOGISTIC PRIVATE LIMITED.

### 2.1 Paths with identifier nodes only (strong type)

Count: 176 paths.

The paths fall into 17 groups. A group is the set of rows that makes the paths. All paths are in network.json.

**Group 1** (6 paths, shortest 1 edges). Rows:
  - INDIA-SB-7708508 2025-12-09 (SPORTING SYNDICATE INTERNATIONAL P > ANDYMARK INC; DELHI AIR CARGO ACC, India > NEW YORK, UNITED STATES) [https://importkey.com/countries/india/andymark-inc] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `company:SPORTING SYNDICATE INTERNATIONAL`
**Group 2** (76 paths, shortest 2 edges). Rows:
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `company:ASF GLOBAL`  >  `iec:ABDCS2600K`
**Group 3** (14 paths, shortest 3 edges). Rows:
  - ONEYTPEF80732300 2025-11-24 (MACRO GIANT ENTERPRISES CO LTD > ANDYMARK INC; Kao Hsiung, China > Los Angeles, California) [https://importkey.com/i/andymark-inc, https://importkey.com/i/macro-giant-enterprises-co-ltd] (shipments.jsonl, supplier_scan.json)
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `bol:ONEYTPEF80732300`  >  `company:ASF GLOBAL`  >  `iec:ABDCS2600K`
**Group 4** (14 paths, shortest 3 edges). Rows:
  - CMDUCAD0911896 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) [https://importkey.com/i/asf-global, https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - CMDUCAD0910723 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) [https://importkey.com/i/asf-global, https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - CMDUCAD0913189 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) [https://importkey.com/i/asf-global, https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - MEDUAHA27030 2026-10-26 (SOLITAIRE LOGISTIC PVT LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - CMDUEID1008277 2026-12-03 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL LLC; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - ONEYMAAG39132300 2026-11-28 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL LLC; Colombo, Sri Lanka > Charleston, South Carolina) [https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - ONEYMUMGA7184400 2026-11-22 (SOLITAIRE LOGISTIC PVT LTD > ASF GLOBAL LLC; Jawaharlal Nehrul, India > Savannah, Georgia) [https://importkey.com/i/solitaire-logistic-pvt-ltd] (shipments.jsonl, supplier_scan.json)
  - ONEYMUMGA4816300 2026-11-15 (SOLITAIRE LOGISTIC PVT LTD > ASF GLOBAL LLC; Jawaharlal Nehrul, India > Norfolk, Virginia) [https://importkey.com/i/solitaire-logistic-pvt-ltd] (shipments.jsonl, supplier_scan.json)
  - ONEYMUMGA7184400 2026-11-22 (SOLITAIRE LOGISTIC PVT LTD > ASF GLOBAL LLC; Jawaharlal Nehrul, India > Savannah, Georgia) [https://importkey.com/i/solitaire-logistic-pvt-ltd] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `company:ASF GLOBAL`  >  `company:SOLITAIRE LOGISTIC`  >  `invoice_prefix:SSI`
**Group 5** (8 paths, shortest 4 edges). Rows:
  - CMDUCAD0911896 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) [https://importkey.com/i/asf-global, https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `company:ASF GLOBAL`  >  `container:CMAU6336234`  >  `company:SOLITAIRE LOGISTIC`  >  `invoice_prefix:SSI`
**Group 6** (8 paths, shortest 4 edges). Rows:
  - CMDUCAD0913189 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) [https://importkey.com/i/asf-global, https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `company:ASF GLOBAL`  >  `sb:7017908`  >  `company:SOLITAIRE LOGISTIC`  >  `invoice_prefix:SSI`
**Group 7** (10 paths, shortest 4 edges). Rows:
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - MEDUAHA27030 2026-10-26 (SOLITAIRE LOGISTIC PVT LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `company:ASF GLOBAL`  >  `po:467678`  >  `company:SOLITAIRE LOGISTIC`  >  `invoice_prefix:SSI`
**Group 8** (14 paths, shortest 4 edges). Rows:
  - CMDUCAD0910723 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) [https://importkey.com/i/asf-global, https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `company:ASF GLOBAL`  >  `invoice:E1441`  >  `company:SOLITAIRE LOGISTIC`  >  `invoice_prefix:SSI`
**Group 9** (4 paths, shortest 4 edges). Rows:
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - ONEYMAAG39132300 2026-11-28 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL LLC; Colombo, Sri Lanka > Charleston, South Carolina) [https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `company:ASF GLOBAL`  >  `bol:ONEYMAAG39132300`  >  `company:SOLITAIRE LOGISTIC`  >  `invoice_prefix:SSI`
**Group 10** (4 paths, shortest 4 edges). Rows:
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - ONEYMUMGA7184400 2026-11-22 (SOLITAIRE LOGISTIC PVT LTD > ASF GLOBAL LLC; Jawaharlal Nehrul, India > Savannah, Georgia) [https://importkey.com/i/solitaire-logistic-pvt-ltd] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `company:ASF GLOBAL`  >  `container:TIIU7479306`  >  `company:SOLITAIRE LOGISTIC`  >  `invoice_prefix:SSI`
**Group 11** (4 paths, shortest 4 edges). Rows:
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - CMDUEID1008277 2026-12-03 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL LLC; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `company:ASF GLOBAL`  >  `container:CMAU5661667`  >  `company:SOLITAIRE LOGISTIC`  >  `invoice_prefix:SSI`
**Group 12** (4 paths, shortest 4 edges). Rows:
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - ONEYMUMGA4816300 2026-11-15 (SOLITAIRE LOGISTIC PVT LTD > ASF GLOBAL LLC; Jawaharlal Nehrul, India > Norfolk, Virginia) [https://importkey.com/i/solitaire-logistic-pvt-ltd] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `company:ASF GLOBAL`  >  `container:TRHU4054616`  >  `company:SOLITAIRE LOGISTIC`  >  `invoice_prefix:SSI`
**Group 13** (2 paths, shortest 4 edges). Rows:
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - ONEYMUMGA7184400 2026-11-22 (SOLITAIRE LOGISTIC PVT LTD > ASF GLOBAL LLC; Jawaharlal Nehrul, India > Savannah, Georgia) [https://importkey.com/i/solitaire-logistic-pvt-ltd] (shipments.jsonl, supplier_scan.json)
  - ONEYMUMGA7184400 2026-11-22 (SOLITAIRE LOGISTIC PVT LTD > ASF GLOBAL LLC; Jawaharlal Nehrul, India > Savannah, Georgia) [https://importkey.com/i/solitaire-logistic-pvt-ltd] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `company:ASF GLOBAL`  >  `bol:ONEYMUMGA7184400`  >  `company:SOLITAIRE LOGISTIC`  >  `invoice_prefix:SSI`
**Group 14** (2 paths, shortest 4 edges). Rows:
  - ONEYTPEF80732300 2025-11-24 (MACRO GIANT ENTERPRISES CO LTD > ANDYMARK INC; Kao Hsiung, China > Los Angeles, California) [https://importkey.com/i/andymark-inc, https://importkey.com/i/macro-giant-enterprises-co-ltd] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF75534700 2025-11-12 (MACRO GIANT ENTERPRISES > FOR INSPIRATION AND RECOGNITION OF; Kao Hsiung, China > New York, New York) [https://importkey.com/i/macro-giant-enterprises] (shipments.jsonl, supplier_scan.json)
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:FIRST (FOR INSPIRATION AND RECOGNITION OF SCIENCE AND TECHNOLOGY)`  >  `company:MACRO GIANT ENTERPRISES`  >  `bol:ONEYTPEF80732300`  >  `company:ASF GLOBAL`  >  `iec:ABDCS2600K`
**Group 15** (2 paths, shortest 4 edges). Rows:
  - CMDUCAD0911896 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) [https://importkey.com/i/asf-global, https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - CMDUCAD0910723 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) [https://importkey.com/i/asf-global, https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - CMDUCAD0913189 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) [https://importkey.com/i/asf-global, https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `company:ASF GLOBAL`  >  `po:3000018983`  >  `company:SOLITAIRE LOGISTIC`  >  `invoice_prefix:SSI`
**Group 16** (2 paths, shortest 4 edges). Rows:
  - ONEYTPEF97949700 2026-02-03 (MACRO GIANT ENTERPRISES CO LTD > ANDYMARK INC; Kao Hsiung, China > Los Angeles, California) [https://importkey.com/i/andymark-inc, https://importkey.com/i/macro-giant-enterprises-co-ltd] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF95780500 2026-01-24 (MACRO GIANT ENTERPRISES CO LTD > ANDYMARK INC; Kao Hsiung, China > Los Angeles, California) [https://importkey.com/i/andymark-inc, https://importkey.com/i/macro-giant-enterprises-co-ltd] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF90145900 2026-01-02 (MACRO GIANT ENTERPRISES CO LTD > ANDYMARK INC; Kao Hsiung, China > Los Angeles, California) [https://importkey.com/i/andymark-inc, https://importkey.com/i/macro-giant-enterprises-co-ltd] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF86531600 2025-12-20 (MACRO GIANT ENTERPRISES CO LTD > ANDYMARK INC; Kao Hsiung, China > Los Angeles, California) [https://importkey.com/i/andymark-inc, https://importkey.com/i/macro-giant-enterprises-co-ltd] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 2025-11-24 (MACRO GIANT ENTERPRISES CO LTD > ANDYMARK INC; Kao Hsiung, China > Los Angeles, California) [https://importkey.com/i/andymark-inc, https://importkey.com/i/macro-giant-enterprises-co-ltd] (shipments.jsonl, supplier_scan.json)
  - COSU6429710210 2025-11-06 (MACRO GIANT ENTERPRISES > ANDYMARK INC; Ning Bo, China > Boston, Massachusetts) [https://importkey.com/i/macro-giant-enterprises] (shipments.jsonl, supplier_scan.json)
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `company:MACRO GIANT ENTERPRISES`  >  `bol:ONEYTPEF80732300`  >  `company:ASF GLOBAL`  >  `iec:ABDCS2600K`
**Group 17** (2 paths, shortest 4 edges). Rows:
  - ONEYTPEF80732300 2025-11-24 (MACRO GIANT ENTERPRISES CO LTD > ANDYMARK INC; Kao Hsiung, China > Los Angeles, California) [https://importkey.com/i/andymark-inc, https://importkey.com/i/macro-giant-enterprises-co-ltd] (shipments.jsonl, supplier_scan.json)
  - CMDUCAD0911896 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) [https://importkey.com/i/asf-global, https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - CMDUCAD0910723 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) [https://importkey.com/i/asf-global, https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - CMDUCAD0913189 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) [https://importkey.com/i/asf-global, https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - MEDUAHA27030 2026-10-26 (SOLITAIRE LOGISTIC PVT LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) [https://importkey.com/i/asf-global] (shipments.jsonl, supplier_scan.json)
  - CMDUEID1008277 2026-12-03 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL LLC; Mundra, India > Norfolk, Virginia) [https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - ONEYMAAG39132300 2026-11-28 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL LLC; Colombo, Sri Lanka > Charleston, South Carolina) [https://importkey.com/i/solitaire-logistic-private-limited] (shipments.jsonl, supplier_scan.json)
  - ONEYMUMGA7184400 2026-11-22 (SOLITAIRE LOGISTIC PVT LTD > ASF GLOBAL LLC; Jawaharlal Nehrul, India > Savannah, Georgia) [https://importkey.com/i/solitaire-logistic-pvt-ltd] (shipments.jsonl, supplier_scan.json)
  - ONEYMUMGA4816300 2026-11-15 (SOLITAIRE LOGISTIC PVT LTD > ASF GLOBAL LLC; Jawaharlal Nehrul, India > Norfolk, Virginia) [https://importkey.com/i/solitaire-logistic-pvt-ltd] (shipments.jsonl, supplier_scan.json)
  - ONEYMUMGA7184400 2026-11-22 (SOLITAIRE LOGISTIC PVT LTD > ASF GLOBAL LLC; Jawaharlal Nehrul, India > Savannah, Georgia) [https://importkey.com/i/solitaire-logistic-pvt-ltd] (shipments.jsonl, supplier_scan.json)
  - ONEYTPEF80732300 - ((not in copy) > ANDYMARK INC;  > ) [https://panjiva.com/Andymark-Inc/6728243] (data/evidence/2026-12-08_rugby_ball_lead.md)
  - Shortest path: `company:ANDYMARK`  >  `bol:ONEYTPEF80732300`  >  `company:ASF GLOBAL`  >  `company:SOLITAIRE LOGISTIC`  >  `invoice_prefix:SSI`

### 2.2 Paths of at most 3 edges that use attribute nodes (weak type: a shared port, code, month or format)

Count: 8091 paths. Grouped by the attribute nodes on the path:

- `goods:SPORTS GOODS` (239 rows): 150 paths
- `country_origin:India` (404 rows): 150 paths
- `hs4:9506` (429 rows): 96 paths
- `hs:95066940` (12 rows): 81 paths
- `goods:BALL` (865 rows): 52 paths
- `carrier:CMA CGM` (1092 rows): 51 paths
- `bol_format:CMDU+AAA9999999` (995 rows): 51 paths
- `bol_prefix:CMDU` (1092 rows): 51 paths
- `country_origin:China` (7127 rows): 38 paths
- `carrier:ONE` (1457 rows): 38 paths
- `bol_prefix:ONEY` (1457 rows): 38 paths
- `bol_format:ONEY+AAAA99999999` (701 rows): 34 paths
- `port_dest:New York/Newark Area, Newark, New Jersey` (1652 rows): 31 paths
- `arrival_month:2026-11` (1536 rows): 24 paths
- `goods:RUGBY` (33 rows): 24 paths
- `port_dest:Los Angeles, California` (2406 rows): 22 paths
- `arrival_month:2025-12` (149 rows): 18 paths
- `arrival_month:2025-11` (117 rows): 16 paths
- `flag:AIR` (5 rows): 15 paths
- `port_dest:New York, New York` (312 rows): 13 paths
- `goods:BALL` (865 rows) + `hs:95066940` (12 rows): 12 paths
- `goods:BALL` (865 rows) + `carrier:CMA CGM` (1092 rows): 12 paths
- `goods:BALL` (865 rows) + `country_origin:India` (404 rows): 12 paths
- `goods:BALL` (865 rows) + `bol_format:CMDU+AAA9999999` (995 rows): 12 paths
- `goods:BALL` (865 rows) + `goods:SPORTS GOODS` (239 rows): 12 paths
- `goods:BALL` (865 rows) + `hs4:9506` (429 rows): 12 paths
- `goods:BALL` (865 rows) + `bol_prefix:CMDU` (1092 rows): 12 paths
- `hs:95066940` (12 rows) + `carrier:CMA CGM` (1092 rows): 9 paths
- `hs:95066940` (12 rows) + `goods:SPORTS GOODS` (239 rows): 9 paths
- `hs:95066940` (12 rows) + `country_origin:India` (404 rows): 9 paths
- `hs:95066940` (12 rows) + `bol_format:CMDU+AAA9999999` (995 rows): 9 paths
- `hs:95066940` (12 rows) + `bol_prefix:CMDU` (1092 rows): 9 paths
- `hs:95066940` (12 rows) + `hs4:9506` (429 rows): 9 paths
- `goods:SPORTS GOODS` (239 rows) + `hs:95066940` (12 rows): 9 paths
- `goods:SPORTS GOODS` (239 rows) + `carrier:CMA CGM` (1092 rows): 9 paths
- `goods:SPORTS GOODS` (239 rows) + `country_origin:India` (404 rows): 9 paths
- `goods:SPORTS GOODS` (239 rows) + `hs4:9506` (429 rows): 9 paths
- `goods:SPORTS GOODS` (239 rows) + `bol_format:CMDU+AAA9999999` (995 rows): 9 paths
- `goods:SPORTS GOODS` (239 rows) + `bol_prefix:CMDU` (1092 rows): 9 paths
- `arrival_date:2025-12-09` (7 rows): 9 paths

### 2.3 Paths of 4 edges in the full graph

Number of walks from a source to a target (upper bound for paths): 1 edges: 3, 2 edges: 96, 3 edges: 8844, 4 edges: 2733917.
With hubs (ports, HS codes, months, carriers) almost every node is within 4 edges of every other node. A path through a hub is not evidence. Only section 2.1 counts.

## 3. The Norfolk bill CMDUCEI0349988

Saved text: "681 CARD BOARD CARTONS (SIX HUNDRED EIGHTY ON CARD BOARD CARTONS ONLY) CONTAINING SPORTS GOODS AS PER INVOICE INVOICE NO. SSI/26-27/EX5464 DT.15.09.2026 S/B NO. : 6932765 DT. 17.09.2026 HS CODE: 95066940 PO T32636 FSCU8311034 001 IEC NO. ABDCS2600K SCAC CODE : ASFN FREIGHT COLLECT" (CONFIRMED, https://importkey.com/i/asf-global)

| Entity on the row | Other rows with the same entity | 2 examples |
|---|---|---|
| `arrival_date:2026-11-09` | 27 | ZIMUNGB21025125 2026-11-09 (YIWU XUYI IMPORT AND EXPORT CO LTD > RJ MANUFACTURING CORP; Ning Bo, China > New York/Newark Area, Newark); YMJAE216060718 2026-11-09 (EVA GLORY INDUSTRIAL CO LTD > MALIBU BOATS LLC; Kao Hsiung, China > Savannah, Georgia) |
| `arrival_month:2026-11` | 1535 | YMJAW237389848 2026-11-30 (TIANCHANG ZHENGMU TECHNOLOGY > BADEN SPORTS INC; Shanghai, China > Tacoma, Washington); YMJAE237084996 2026-11-30 (WUXI CIDSEN SPORTING GOODS CO LTD > BADEN SPORTS INC; Shanghai, China > Charleston, South Carolina) |
| `bol:CMDUCEI0349988` | 0 | none |
| `bol_format:CMDU+AAA9999999` | 994 | CMDUNGP4316783 2026-12-04 (NINGBO KEYUN LOGISTICS CO LTD > ASF GLOBAL LLC; Busan, South Korea > Mobile, Alabama); CMDUNGP4316842 2026-12-04 (NINGBO KEYUN LOGISTICS CO LTD > ASF GLOBAL LLC; Busan, South Korea > Mobile, Alabama) |
| `bol_prefix:CMDU` | 1091 | CMDUNGP4316783 2026-12-04 (NINGBO KEYUN LOGISTICS CO LTD > ASF GLOBAL LLC; Busan, South Korea > Mobile, Alabama); CMDUNGP4316842 2026-12-04 (NINGBO KEYUN LOGISTICS CO LTD > ASF GLOBAL LLC; Busan, South Korea > Mobile, Alabama) |
| `carrier:CMA CGM` | 1091 | CMDUNGP4316783 2026-12-04 (NINGBO KEYUN LOGISTICS CO LTD > ASF GLOBAL LLC; Busan, South Korea > Mobile, Alabama); CMDUNGP4316842 2026-12-04 (NINGBO KEYUN LOGISTICS CO LTD > ASF GLOBAL LLC; Busan, South Korea > Mobile, Alabama) |
| `company:ASF GLOBAL` | 88 | CMDUNGP4316783 2026-12-04 (NINGBO KEYUN LOGISTICS CO LTD > ASF GLOBAL LLC; Busan, South Korea > Mobile, Alabama); CMDUNGP4316842 2026-12-04 (NINGBO KEYUN LOGISTICS CO LTD > ASF GLOBAL LLC; Busan, South Korea > Mobile, Alabama) |
| `company:SOLITAIRE LOGISTIC` | 16 | CMDUEID1008277 2026-12-03 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL LLC; Mundra, India > Norfolk, Virginia); MEDUAIX67388 2026-11-30 (SOLITAIRE LOGISTIC PVT LIMITED > UBER FREIGHT INTERNATIONAL INC; Nador, Morocco > Savannah, Georgia) |
| `container:FSCU8311034` | 0 | none |
| `container_prefix:FSCU` | 6 | OOLU2339609471 2026-11-12 (AYM SYNTEX LIMITED > SPORTS LICENSING SOLUTIONS; Jawaharlal Nehrul, India > Savannah, Georgia); OOLU2318936970 2026-02-10 (JIN SHEU GLOBAL LIMITED > TOTALLY PROMOTIONAL; Hong Kong, Hong Kong > Long Beach, California) |
| `count:681 CARTONS` | 0 | none |
| `count_bucket:600-699 packages` | 17 | ZIMUSHH32339232 2026-12-02 (TOY LINK LIMITED > IN ZONE BRANDS INC DBA GOOD2GROW; Yantian, China > Tampa, Florida); ZIMUSHH32339232 2026-12-02 (TOY LINK LIMITED > IN ZONE BRANDS INC DBA GOOD2GROW; Yantian, China > Tampa, Florida) |
| `country_origin:India` | 403 | CMDUEID1008277 2026-12-03 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL LLC; Mundra, India > Norfolk, Virginia); MAEU279474309 2026-12-03 (R R OVERSEAS > GALAXY HOME FURNISHINGS; Mundra, India > New York/Newark Area, Newark) |
| `flag:FREIGHT COLLECT` | 153 | CMDUNGP4316783 2026-12-04 (NINGBO KEYUN LOGISTICS CO LTD > ASF GLOBAL LLC; Busan, South Korea > Mobile, Alabama); CMDUNGP4316794 2026-12-04 (NINGBO KEYUN LOGISTICS CO LTD > ASF GLOBAL LLC; Busan, South Korea > Mobile, Alabama) |
| `flag:PO_GIVEN` | 700 | CMDUSHZ8677297 2026-12-04 (HONOUR LANE SHIPPING LIMITED > O T S ASTRACON L L C; Yantian, China > Savannah, Georgia); HLCUNG12608RGYF2 2026-12-04 (SHANGHAI SHENGMING IMP EXP CORP > LYMAN PRODUCTS CORPORATION; Ning Bo, China > New York, New York) |
| `goods:SPORTS GOODS` | 238 | MAEU279370658 2026-12-03 (VOTEC TRADING COMPANY > NET WORLD SPORTS OH LLC; Mina Raysut, Oman > New York/Newark Area, Newark); MAEU279370658 2026-12-03 (REEMA GROUP OF COMPANIES > NET WORLD SPORTS OH LLC; Mina Raysut, Oman > New York/Newark Area, Newark) |
| `hs4:9506` | 428 | MAEU279309608 2026-12-03 (VISION INTERNATIONAL CO LTD > COBRA PUMA GOLF AMERICA; Vung Tau, Vietnam > Los Angeles, California); MAEU279309621 2026-12-03 (VISION INTERNATIONAL CO LTD > COBRA PUMA GOLF AMERICA; Vung Tau, Vietnam > Los Angeles, California) |
| `hs:95066940` | 11 | CMDUAMC2632556 2026-11-19 (SAVI INTERNATIONAL > WORLD RUGBY SHOP; Jawaharlal Nehrul, India > Savannah, Georgia); ONEYMUMG60833300 2026-08-22 (SAVI INTERNATIONAL > WORLD RUGBY SHOP; Jawaharlal Nehrul, India > Savannah, Georgia) |
| `iec:ABDCS2600K` | 0 | none |
| `invoice:SSI/26-27/EX5464` | 0 | none |
| `invoice_prefix:SSI` | 4 | CMDUAKI0280527 2020-07-01 (SIMON SPORTS INDUSTRIES > SWIX SPORTS USA INC; Port Muhammad Bin Qasim, Pak > New York/Newark Area, Newark); CMDUAKI0274965 2020-04-06 (SIMON SPORTS INDUSTRIES > SWIX SPORTS USA INC; Port Muhammad Bin Qasim, Pak > New York/Newark Area, Newark) |
| `invoice_style:AAA/99-99/AA9999` | 0 | none |
| `po:T32636` | 0 | none |
| `po_format:A99999` | 2 | COSU6500971850 2026-07-27 (TOPTOWEL CO LTD > BATTLE ABC LLC DBA BATTLE SPORTS; Shanghai, China > New York/Newark Area, Newark); CMDUCNCT356452 2018-11-12 (HARSON SPORTS CO LTD > NASCO EDUCATION LLC; Shanghai, China > Los Angeles, California) |
| `port_dest:Norfolk, Virginia` | 191 | ZIMUNGB20818966 2026-12-04 (ZHE JIANG BAY HOT INDUSTRY TRADE > VARIETY WHOLESALERS INC; Ning Bo, China > Norfolk, Virginia); ZIMUNGB20818967 2026-12-04 (ZHEJIANG ALLWIN INDUSTRIAL TRADING > VARIETY WHOLESALERS INC; Ning Bo, China > Norfolk, Virginia) |
| `port_origin:Mundra, India` | 127 | CMDUEID1008277 2026-12-03 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL LLC; Mundra, India > Norfolk, Virginia); MAEU279474309 2026-12-03 (R R OVERSEAS > GALAXY HOME FURNISHINGS; Mundra, India > New York/Newark Area, Newark) |
| `sb:6932765` | 0 | none |
| `scac_text:ASFN` | 22 | HLCUSGN2609BTPV4 2026-12-03 (ASF GLOBAL VIETNAM COMPANY LIMITED > ASF GLOBAL LLC; Vung Tau, Vietnam > Norfolk, Virginia); HLCUSGN2609BTPY7 2026-12-03 (ASF GLOBAL VIETNAM COMPANY LIMITED > ASF GLOBAL LLC; Vung Tau, Vietnam > Norfolk, Virginia) |
| `style:AS PER INVOICE` | 40 | MAEU279240935 2026-12-03 (DAMCO PAKISTAN PVT LTD > MAERSK LOGISTICS SERVICES US LTD; Algeciras, Spain > New York/Newark Area, Newark); MAEU279098743 2026-11-24 (MINTECH ENTERPRISES CO LTD > BAUER HOCKEY LLC; Yantian, China > Los Angeles, California) |
| `style:CONTAINING SPORTS GOODS` | 11 | MAEU279370658 2026-12-03 (VOTEC TRADING COMPANY > NET WORLD SPORTS OH LLC; Mina Raysut, Oman > New York/Newark Area, Newark); HLCUKHI2609AQLO6 2026-11-29 (PAK GILANI INDUSTRIES > SFG SPORTS INC; Mina Raysut, Oman > New York/Newark Area, Newark) |
| `style:COUNT IN WORDS (... ONLY)` | 24 | CMDUEID1008277 2026-12-03 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL LLC; Mundra, India > Norfolk, Virginia); YMJAE562135975 2026-12-01 (ADVANCE TRIMS SOLUTION BD LTD > TO THE ORDER OF THE SHIPPER; Singapore, Singapore > New York/Newark Area, Newark) |
| `style:IEC GIVEN` | 34 | MAEU279599449 2026-12-03 (SEVENSEAS GLOBAL EXPRESS LOGISTICS > EURO CARGO EXPRESS INC; Algeciras, Spain > New York/Newark Area, Newark); MEDUAIX92485 2026-11-25 (R R OVERSEAS > YARAGHI LLC; Hong Kong, Hong Kong > Oakland, California) |
| `style:S/B GIVEN` | 4 | CMDUCAD0910723 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina); CMDUCAD0913189 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) |
| `text_date:2026-09-15` | 0 | none |
| `text_date:2026-09-17` | 2 | CMDUCAD0910723 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina); CMDUCAD0911896 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina) |
| `text_month:2026-09` | 22 | CMDUEID1008277 2026-12-03 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL LLC; Mundra, India > Norfolk, Virginia); MEDUAJR09913 2026-12-03 (ARVIND LIMITED > HUGO BOSS TICINO SA C O HUGO BOSS ; Colombo, Sri Lanka > New York, New York) |

## 4. Profile of the maker (all saved rows of Sporting Syndicate)

Pattern of the Norfolk lot: origin Mundra, carrier CMA CGM (CMDU), consignee ASF GLOBAL (forwarder), approximately 681 cartons, FREIGHT COLLECT.

| Date | Bill | Carrier | Shipper name on bill | Buyer | Origin | US port | Packages | House bill | Matches of the Norfolk pattern |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-09 | CMDUCEI0349988 | CMA CGM | SOLITAIRE LOGISTIC PRIVATE LIMITED | ASF GLOBAL | Mundra, India | Norfolk, Virginia | 681 CARTONS | - | 5: Mundra, CMA CGM, ASF, ~681 cartons, freight collect |
| 2026-09-30 | CMDUAMC2595499 | CMA CGM | SPORTING SYNDICATE INTERNATIONAL PV | INDESCO RHINO | Jawaharlal Nehrul, India | New York, New York | - | - | 1: CMA CGM |
| 2026-09-30 | CMDUAMC2595499 | CMA CGM | SPORTING SYNDICATE INTERNATIONAL PV | INDESCO RHINO | Jawaharlal Nehrul, India | New York, New York | 195 PKG | CUIASPD130926224 | 1: CMA CGM |
| 2026-09-29 | HLCUBO1260823976 | Hapag-Lloyd | SPORTING SYNDICATE INTERNATIONAL PV | THE SOCCER WALL COMPANY | Jawaharlal Nehrul, India | New York/Newark Area, Newark, New Jersey | - | - | 0: - |
| 2026-09-29 | HLCUBO1260823976 | Hapag-Lloyd | SPORTING SYNDICATE INTERNATIONAL PV | THE SOCCER WALL COMPANY | Jawaharlal Nehrul, India | New York/Newark Area, Newark, New Jersey | 279 PKG | MFSRUS025887 | 0: - |
| 2026-06-27 | CMDUAMC2528952 | CMA CGM | SPORTING SYNDICATE INTERNATIONAL PV | THE CROQUET STORE OAKLEY WOODS CR | Colombo, Sri Lanka | New York, New York | - | - | 1: CMA CGM |
| 2026-03-19 | ONEYMUMG03939700 | ONE | SPORTING SYNDICATE INTL PVT LTD | DMC LICENSING USA INC | Jawaharlal Nehrul, India | Los Angeles, California | - | - | 0: - |
| 2026-03-13 | MAEU265871896 | Maersk | SPORTING SYNDICATE INTL PVT LTD | AMAZON FULFILLMENT CENTER IUSR | Jawaharlal Nehrul, India | Charleston, South Carolina | - | - | 0: - |
| 2026-03-05 | MEDUWP267802 | MSC | SPORTING SYNDICATE INTERNATIONAL | PETER BREMNER | Jawaharlal Nehrul, India | Jacksonville, Florida | - | - | 0: - |
| 2026-02-28 | INDIA-SB-1137180 | - | SPORTING SYNDICATE INTERNATIONAL PRIVATE LIMITED | ENERVIVE SPORTS SDN BHD | DELHI AIR CARGO ACC INDEL4, India | KUALA LUMPUR INTL, MALAYSIA | - | - | 0: - |
| 2026-02-28 | INDIA-SB-1137180 | - | SPORTING SYNDICATE INTERNATIONAL PRIVATE LIMITED | ENERVIVE SPORTS SDN BHD | DELHI AIR CARGO ACC INDEL4, India | KUALA LUMPUR INTL, MALAYSIA | - | - | 0: - |
| 2026-02-28 | INDIA-SB-1137180 | - | SPORTING SYNDICATE INTERNATIONAL PRIVATE LIMITED | ENERVIVE SPORTS SDN BHD | DELHI AIR CARGO ACC INDEL4, India | KUALA LUMPUR INTL, MALAYSIA | - | - | 0: - |
| 2026-02-28 | INDIA-SB-1137180 | - | SPORTING SYNDICATE INTERNATIONAL PRIVATE LIMITED | ENERVIVE SPORTS SDN BHD | DELHI AIR CARGO ACC INDEL4, India | KUALA LUMPUR INTL, MALAYSIA | - | - | 0: - |
| 2026-02-05 | MEDUP4843272 | MSC | SPORTING SYNDICATE INTERNATIONAL PV | ENNOVATIVE IMPEX | Jawaharlal Nehrul, India | Jacksonville, Florida | - | - | 0: - |
| 2025-12-09 | INDIA-SB-7708508 | - | SPORTING SYNDICATE INTERNATIONAL PRIVATE LIMITED | ANDYMARK INC | DELHI AIR CARGO ACC, India | NEW YORK, UNITED STATES | - | - | 0: - |
| 2025-12-08 | MEDUP4148912 | MSC | SPORTING SYNDICATE INTERNATIONAL | GRAIN MARKET LLC | Jawaharlal Nehrul, India | Houston, Texas | - | - | 0: - |
| 2025-11-13 | ONEYLUHF08275600 | ONE | SPORTING SYNDICATE INTERNATONAL PVT | US RUGBY FOUNDATION | Singapore, Singapore | Los Angeles, California | - | - | 0: - |
| 2025-11-12 | MEDUKD793098 | MSC | SPORTING SYNDICATE INTL PVT LTD | T LITZEN SPORTS | Freeport, Grand Bahama Island, Bahamas South Riding Point, Bahamas | Jacksonville, Florida | - | - | 0: - |
| 2025-10-01 | MEDUKD230745 | MSC | SPORTING SYNDICATE INTERNATIONAL | GRAIN MARKET LLC | Jawaharlal Nehrul, India | Houston, Texas | - | - | 0: - |
| 2025-08-24 | CMDUAMC2415370 | CMA CGM | SPORTING SYNDICATE INTL PVT LTD | RHINO SPORT LEISURE LLC | Jawaharlal Nehrul, India | New York, New York | - | - | 1: CMA CGM |
| 2025-07-15 | HLCUBO1250523776 | Hapag-Lloyd | SPORTING SYNDICATE INTL PVT LTD | AMERICAN SOCCER CO INC | Ching Tao, China | Los Angeles, California | - | - | 0: - |
| 2025-07-01 | CMDUAMC2391940 | CMA CGM | SPORTING SYNDICATE INTERNATIONAL | RHINO SPORT LEISURE LLC | Jawaharlal Nehrul, India | New York, New York | - | - | 1: CMA CGM |
| 2025-06-30 | ONEYMUMF44459800 | ONE | SPORTING SYNDICATE INTERNATIONAL | AMBER WORLDWIDE LLC | Jawaharlal Nehrul, India | New York/Newark Area, Newark, New Jersey | - | - | 0: - |
| 2024-05-09 | MEDUE7917754 | MSC | SPORTING SYNDICATE | AMERICAN SOCCER CO INC | Mundra, India | Los Angeles, California | - | - | 1: Mundra |
| 2024-03-13 | MEDUE7049095 | MSC | SPORTING SYNDICATE | WEISSER DISTRIBUTING | Jawaharlal Nehrul, India | Long Beach, California | - | - | 0: - |
| 2021-10-04 | HLCUBO12108BRUT5 | Hapag-Lloyd | SPORTING SYNDICATE INTERNATIONAL PR | NATIONAL RUGBY FOOTBALL LEAGUE | Jawaharlal Nehrul, India | New York/Newark Area, Newark, New Jersey | - | - | 0: - |
| 2019-09-03 | MEDUIN699927 | MSC | SPORTING SYNDICATE PRIVATE LIMITED | NLRP HARROW | Valencia, Spain | Long Beach, California | - | - | 0: - |
| 2016-08-01 | MOLU13902978837 | MOL | SPORTING SYNDICATE | CARGO PARTNER NETWORK INC | Hong Kong, Hong Kong | Los Angeles, California | 1517 CARTONS | CGPN9402006599 | 1: freight collect |

## 5. Profile of the forwarder pair Solitaire Logistic and ASF Global

- Saved Solitaire rows: 17. Solitaire to ASF GLOBAL: 10. All ASF GLOBAL rows from India: 9. Other consignees of Solitaire: UBER FREIGHT INTERNATIONAL INC (7).

| Date | Bill | Carrier | Origin > US port | Goods (start) | PO formats | Invoice styles | Features |
|---|---|---|---|---|---|---|---|
| 2026-12-03 | CMDUEID1008277 | CMA CGM | Mundra, India > Norfolk, Virginia | 49 PKGS (FORTY-NINE PACKAGES ONLY) YARN CONTAINING | MASKED | - | FREIGHT COLLECT, PO_GIVEN, COUNT IN WORDS (... ONLY) |
| 2026-11-30 | MEDUAIX67388 | MSC | Nador, Morocco > Savannah, Georgia | AMINE-FUNCTION COMPOUNDS - AROMATIC POLYAMINE S AN | 9999999999 | - | FREIGHT COLLECT, PO_GIVEN |
| 2026-11-30 | MEDUAIX67966 | MSC | Nador, Morocco > Savannah, Georgia | AMINE-FUNCTION COMPOUNDS - AROMATIC POLYAMINE S AN | MASKED | MASKED | FREIGHT COLLECT, PO_GIVEN |
| 2026-11-30 | MEDUAIX67560 | MSC | Nador, Morocco > Savannah, Georgia | AMINE-FUNCTION COMPOUNDS - AROMATIC POLYAMINE S AN | MASKED | 9999-9999 | PO_GIVEN |
| 2026-11-30 | MEDUAIX67131 | MSC | Nador, Morocco > Savannah, Georgia | AMINE-FUNCTION COMPOUNDS - AROMATIC POLYAMINE S AN | - | - | - |
| 2026-11-30 | MEDUAIX67966 | MSC | Nador, Morocco > Savannah, Georgia | AMINE-FUNCTION COMPOUNDS - AROMATIC POLYAMINE S AN | - | - | - |
| 2026-11-28 | HLCUBO12610AWSZ0 | Hapag-Lloyd | Jawaharlal Nehrul, India > Savannah, Georgia | SAID TO CONTAIN 1 X 20 GP FCL TOTAL 225 BUNDLES 20 | - | AAAA99999999 | - |
| 2026-11-28 | ONEYMAAG39132300 | ONE | Colombo, Sri Lanka > Charleston, South Carolina | "SHIPPER_DESCRIPTION" (CHAIR PARTS) - "HSCD_D ESCR | - | - | SHIPPER_DESCRIPTION TEMPLATE |
| 2026-11-22 | ONEYMUMGA7184400 | ONE | Jawaharlal Nehrul, India > Savannah, Georgia | "SHIPPER_DESCRIPTION" (PP GRIPPER CUP WITH LI QUID | - | - | SHIPPER_DESCRIPTION TEMPLATE |
| 2026-11-22 | ONEYMUMGA7184400 | ONE | Jawaharlal Nehrul, India > Savannah, Georgia | "SHIPPER_DESCRIPTION" (PP GRIPPER CUP WITH LI QUID | - | - | SHIPPER_DESCRIPTION TEMPLATE |
| 2026-11-22 | CMDUCAD0911896 | CMA CGM | Mundra, India > Charleston, South Carolina | 95 BOXES (NINETY FIVE BOXES ONLY) CONTAINING PIPE  | 9999999999 | A9999, MASKED | FREIGHT COLLECT, PO_GIVEN, COUNT IN WORDS (... ONLY), IEC GIVEN, S/B GIVEN |
| 2026-11-22 | CMDUCAD0910723 | CMA CGM | Mundra, India > Charleston, South Carolina | 40 BOXES (FOURTY BOXES ONLY) CONTAINING PIPE STAND | 9999999999 | A9999, MASKED | FREIGHT COLLECT, PO_GIVEN, COUNT IN WORDS (... ONLY), IEC GIVEN, S/B GIVEN |
| 2026-11-22 | CMDUCAD0913189 | CMA CGM | Mundra, India > Charleston, South Carolina | 45 BOXES (FOURTY FIVE ONLY) CONTAINING PIPE STAND/ | 9999999999 | A9999, MASKED | FREIGHT COLLECT, PO_GIVEN, COUNT IN WORDS (... ONLY), IEC GIVEN, S/B GIVEN |
| 2026-11-18 | HLCUBO1261020094 | Hapag-Lloyd | Jawaharlal Nehrul, India > Savannah, Georgia | RUBBER FLOOR COVERINGS 1 X 20 GP FCL TOTAL 200 BUN | - | AAAA99999999 | - |
| 2026-11-15 | ONEYMUMGA4816300 | ONE | Jawaharlal Nehrul, India > Norfolk, Virginia | "SHIPPER_DESCRIPTION" (COTTON, MADE IN INDIA WOVEN | - | - | SHIPPER_DESCRIPTION TEMPLATE |
| 2026-11-09 | CMDUCEI0349988 | CMA CGM | Mundra, India > Norfolk, Virginia | 681 CARD BOARD CARTONS (SIX HUNDRED EIGHTY ON CARD | A99999 | AAA/99-99/AA9999 | FREIGHT COLLECT, PO_GIVEN, COUNT IN WORDS (... ONLY), IEC GIVEN, S/B GIVEN, AS PER INVOICE |
| 2026-10-26 | MEDUAHA27030 | MSC | Mundra, India > Charleston, South Carolina | 300 CARTONS OTHER ARTICLES OF FURNITURE ART WARES  | 999999 | AA/9999/999/A | FREIGHT COLLECT, PO_GIVEN, IEC GIVEN, S/B GIVEN |

Feature counts in the 10 Solitaire to ASF GLOBAL rows: FREIGHT COLLECT 6, PO_GIVEN 6, COUNT IN WORDS (... ONLY) 5, IEC GIVEN 5, S/B GIVEN 5, SHIPPER_DESCRIPTION TEMPLATE 4, AS PER INVOICE 1.

## 6. Profile of AndyMark and FIRST (rows where they are a named party)

| Date | Bill | Carrier | Shipper > Consignee | Origin > US port | Goods | PO, invoice, HBL, SCAC, flags |
|---|---|---|---|---|---|---|
| 2026-11-19 | OOLU4126378850 | OOCL | SHANGHAI JIAXI INTERNATION IMP EXP > FOR INSPIRATION AND RECOGNITION OF | Shanghai, China > New York/Newark Area, Newark, New Jersey | FIELD MANAGEMENT SYSTEM | none |
| 2026-02-03 | ONEYTPEF97949700 | ONE | MACRO GIANT ENTERPRISES CO LTD > ANDYMARK INC | Kao Hsiung, China > Los Angeles, California | " (MM) ROUNDBALL . . . . | none |
| 2026-01-24 | ONEYTPEF95780500 | ONE | MACRO GIANT ENTERPRISES CO LTD > ANDYMARK INC | Kao Hsiung, China > Los Angeles, California | ROUNDBALL . . . . | none |
| 2026-01-02 | ONEYTPEF90145900 | ONE | MACRO GIANT ENTERPRISES CO LTD > ANDYMARK INC | Kao Hsiung, China > Los Angeles, California | " ( MM) ROUNDBALL . . . . | none |
| 2025-12-20 | ONEYTPEF86531600 | ONE | MACRO GIANT ENTERPRISES CO LTD > ANDYMARK INC | Kao Hsiung, China > Los Angeles, California | " ( MM) ROUNDBALL . . . . | none |
| 2025-12-09 | INDIA-SB-7708508 | - | SPORTING SYNDICATE INTERNATIONAL PRIVATE LIMITED > ANDYMARK INC | DELHI AIR CARGO ACC, India > NEW YORK, UNITED STATES | SPORTS GOODS-INFLATABLE BALL MADE OF SYN | flag:AIR |
| 2025-11-24 | ONEYTPEF80732300 | ONE | MACRO GIANT ENTERPRISES CO LTD > ANDYMARK INC | Kao Hsiung, China > Los Angeles, California | " ( MM) ROUNDBALL . . . . | none |
| 2025-11-12 | ONEYTPEF75534700 | ONE | MACRO GIANT ENTERPRISES > FOR INSPIRATION AND RECOGNITION OF | Kao Hsiung, China > New York, New York | ROUNDBALL | none |
| 2025-11-06 | COSU6429710210 | COSCO | MACRO GIANT ENTERPRISES > ANDYMARK INC | Ning Bo, China > Boston, Massachusetts | ROUNDBALL | none |
| 2025-02-14 | OOLU8811048600 | OOCL | NINGBO GAOSHENG MECHANICAL ELECTRI > ANDYMARK INC | Ning Bo, China > Long Beach, California | MOTOR | none |
| 2024-11-15 | CMDUMBE0471826 | CMA CGM | FIRST ROBOTICS FACULTY OF SCIENCE > FOR INSPIRATION RECOGNITION OF DB | Sydney, Australia > Philadelphia, Pennsylvania | FMS EQUIPMENT FOR ROBOTICS GAME COMPETIT | none |
| 2024-07-11 | COSU6388384690 | COSCO | HUBEI DONGMEI INDUSTRY CO LTD > ANDYMARK INC | Shanghai, China > Long Beach, California | BRACKET TUBE SPROCKET BEARING BASE COLLA | none |
| 2024-03-15 | OOLU2733934480 | OOCL | RAINBOW HARDWARE CO LTD > ANDY MARK INC | Kao Hsiung, China > Long Beach, California | SCREWS 45 CTNS = 1 PALLET | none |
| 2024-02-22 | COSU6375527780 | COSCO | HUBEI DONGMEI INDUSTRY CO LTD > ANDYMARK INC | Shanghai, China > Long Beach, California | BRACKET TUBE SPROCKET | none |
| 2024-01-11 | INDIA-ROW-2024-01-11 | - | ANDYMARK INC > INFINITYX TECH SYSTEMS PRIVATE LIMITED | USA > (export to India) | FTC SOFT TILES 2 X 2 X5/8 GRAY 36 TILES  | none |
| 2023-12-19 | COSU6370506380 | COSCO | HUBEI DONGMEI INDUSTRY CO LTD > ANDYMARK INC | Shanghai, China > Long Beach, California | SPROCKET BRACKET TUBE BEARING BASE PLAST | none |
| 2023-12-01 | CMDUMBE0444501 | CMA CGM | FIRST ROBOTICS > FOR INSPIRATION RECOGNITION OF DB | Sydney, Australia > Philadelphia, Pennsylvania | FMS EQUIPMENT FOR ROBOTIC GAME COMPETITI | none |
| 2023-11-10 | OOLU2727277040 | OOCL | RAINBOW HARDWARE CO LTD > ANDY MARK INC | Kao Hsiung, China > Long Beach, California | 70CTNS 2PLTS SCREWS HS CODE 7318 15 . | none |
| 2023-09-17 | COSU6363450990 | COSCO | HUBEI DONGMEI INDUSTRY CO LTD > ANDYMARK INC | Shanghai, China > Long Beach, California | BRACKET TUBE CHAIN PARTS HEXAGONAL AXIS | none |
| 2023-07-20 | ONEYSH3EW0249300 | ONE | HUBEI DONGMEI INDUSTRY CO LTD > ANDYMARK INC | Shanghai, China > Los Angeles, California | ROLLER CHAIN ALUMINIUM TUBE HEXAGON CONN | none |
| 2022-01-11 | OOLU2127949220 | OOCL | NINGBO GAOSHENG MECHANICAL ELECTRI > ANDYMARK INC | Ning Bo, China > Long Beach, California | MOTOR | none |
| 2021-08-25 | OOLU2125118570 | OOCL | NINGBO GAOSHENG MECHANICAL ELECTRI > ANDYMARK INC | Ning Bo, China > Long Beach, California | MOTOR | none |
| 2020-08-17 | EGLV143079126022 | Evergreen | NINGBO GAOSHENG MECHANICAL ELECTRI > ANDYMARK INC | Ning Bo, China > Los Angeles, California | MOTOR | none |
|  | ONEYTPEF80732300 | ONE | (not in copy) > ANDYMARK INC |  >  | CARRIER NAME ASF GLOBAL LLC HBL: ASFNIFS | house_bill:ASFNIFS2511032 |

Formats on the Norfolk row that also occur on an AndyMark or FIRST row: `bol_format:CMDU+AAA9999999` (2 rows: CMDUMBE0471826, CMDUMBE0444501); `carrier:CMA CGM` (2 rows: CMDUMBE0471826, CMDUMBE0444501).

## 7. Extra checks of the Norfolk formats

- `po_format:A99999`: 3 rows.
  - CMDUCNCT356452 2018-11-12 (HARSON SPORTS CO LTD > NASCO EDUCATION LLC; Shanghai, China > Los Angeles, California); po:E77966; text: "SPORTING GOODS RUBBER BALL PO NO E77966 INVOI CE NUMBER H18026"
  - COSU6500971850 2026-07-27 (TOPTOWEL CO LTD > BATTLE ABC LLC DBA BATTLE SPORTS; Shanghai, China > New York/Newark Area, Newark); po:B12690; text: "PO B12690 100 COTTON FOOTBALL TOWELS ."
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia); container:FSCU8311034, count:681 CARTONS, invoice:SSI/26-27/EX5464, po:T32636, sb:6932765; text: "681 CARD BOARD CARTONS (SIX HUNDRED EIGHTY ON CARD BOARD CARTONS ONLY) CONTAINING SPORTS GOODS AS PER INVOICE INVOICE NO. SSI/26-27/EX5464 DT.15.09.2026 S/B NO."
- `invoice_style:AAA/99-99/AA9999`: 1 rows.
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia); container:FSCU8311034, count:681 CARTONS, invoice:SSI/26-27/EX5464, po:T32636, sb:6932765; text: "681 CARD BOARD CARTONS (SIX HUNDRED EIGHTY ON CARD BOARD CARTONS ONLY) CONTAINING SPORTS GOODS AS PER INVOICE INVOICE NO. SSI/26-27/EX5464 DT.15.09.2026 S/B NO."
- `container_prefix:FSCU`: 7 rows.
  - OOLU2598768411 2018-02-18 (DONGGUAN SHINGYA INDUSTRIAL CO LTD > TWELVE NYC INC; Yantian, China > Los Angeles, California); container:FSCU8294111; text: "PLASTIC TOTE BAG . . . . . . FSCU8294111 001 . . . . . ."
  - ONEYXMNC78936400 2022-10-06 (SHISHI CITY JIATEXIN CRAFTS GIFTS > CHARLES PRODUCTS INC; Amoy, China > Tacoma, Washington); container:FSCU5885321; text: "PVC KEY CHAIN . . . . . . FSCU5885321 001 . . . . . . ."
  - YMJAW202189888 2025-03-03 (EVER YOUNG SPORTS CO LTD > SCHOOL SPECIALTY LLC; Kao Hsiung, China > Tacoma, Washington); container:FSCU5111520; text: "COUNTRY OF ORIGIN: TAIWANSPORTING GOODSP.O.84 89261ITEM NO. REFER NO.#087966 T-33-G AC110V1 /8HP MIMI AIR COMPRESSORYELLOW BODY, GAUGE: 2 KGS/30 PSISPORTIME STI"
  - OOLU2314717710 2026-01-20 (IRONWOD INDUSTRIAL INC > MAYTHAM NAQVI; Ching Tao, China > Long Beach, California); container:FSCU7266347; text: "DUMBBELL FITNESS BALL FITNESS RACK YOGA MAT PILATES RING BOTTLE YOGA BLOCK FSCU7266347 001 LOOP BANDS YOGA TOWEL BODY BAR THIS SHIPMENT CONTAINS NO SOLID WOODEN"
  - OOLU2318936970 2026-02-10 (JIN SHEU GLOBAL LIMITED > TOTALLY PROMOTIONAL; Hong Kong, Hong Kong > Long Beach, California); container:FSCU8780638; text: "PVC CARD HOLDER CTNS LANYARD, % POLYESTER BAGS METAL LANYARD CLASP CTNS METAL ATTACHMENTS CTNS PLASTIC ATTACHMENTS CTNS PLASTIC ATTACHMENTS CTNS PLASTIC ATTACHM"
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia); container:FSCU8311034, count:681 CARTONS, invoice:SSI/26-27/EX5464, po:T32636, sb:6932765; text: "681 CARD BOARD CARTONS (SIX HUNDRED EIGHTY ON CARD BOARD CARTONS ONLY) CONTAINING SPORTS GOODS AS PER INVOICE INVOICE NO. SSI/26-27/EX5464 DT.15.09.2026 S/B NO."
  - OOLU2339609471 2026-11-12 (AYM SYNTEX LIMITED > SPORTS LICENSING SOLUTIONS; Jawaharlal Nehrul, India > Savannah, Georgia); container:FSCU8819576, count:39 PACKAGES; text: "39 PACKAGES POLYESTER FILAMENT YARN 3600D3456F70TPM SDULL W58BLACK 701 S T0749F BATCH NO V070019AA POPO000008 W58BLACK 701 S T0749F BATCH NO V040022AA POPO00000"
- `text_date:2026-09-17`: 3 rows.
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia); container:FSCU8311034, count:681 CARTONS, invoice:SSI/26-27/EX5464, po:T32636, sb:6932765; text: "681 CARD BOARD CARTONS (SIX HUNDRED EIGHTY ON CARD BOARD CARTONS ONLY) CONTAINING SPORTS GOODS AS PER INVOICE INVOICE NO. SSI/26-27/EX5464 DT.15.09.2026 S/B NO."
  - CMDUCAD0910723 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina); container:CMAU6247944, count:2 BOXES, count:40 BOXES, invoice:E1440, invoice:E1441, po:1000037505, po:3000018983, sb:6927474, sb:6927484; text: "40 BOXES (FOURTY BOXES ONLY) CONTAINING PIPE STAND/JACK ACCESSORIES INVOICE NO. XXXXXXXXXXX DTD. 09.09.2026 TAX.INV.NO. E1440 DTD. 17.09.2026 S/B NO. : 6927484 "
  - CMDUCAD0911896 2026-11-22 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Charleston, South Carolina); container:CMAU6336234, count:95 BOXES, invoice:E1442, po:3000018983, sb:6927401; text: "95 BOXES (NINETY FIVE BOXES ONLY) CONTAINING PIPE STAND/JACK ACCESSORIES INVOICE NO. XXXXXXXXXXX DT. 10.9.2026 TAX.INV.NO. E1442 DTD. 17.09.2026 S/B NO. : 69274"
- `text_date:2026-09-15`: 1 rows.
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia); container:FSCU8311034, count:681 CARTONS, invoice:SSI/26-27/EX5464, po:T32636, sb:6932765; text: "681 CARD BOARD CARTONS (SIX HUNDRED EIGHTY ON CARD BOARD CARTONS ONLY) CONTAINING SPORTS GOODS AS PER INVOICE INVOICE NO. SSI/26-27/EX5464 DT.15.09.2026 S/B NO."
- `count_bucket:600-699 packages`: 18 rows.
  - MSCUOI814341 2016-06-22 (ABHISHEK II ABHISHEK > 9ROUND FRANCHISING LLC; Mundra, India > Charleston, South Carolina); container:GATU8544191, count:610 CARTONS, invoice:102; text: "610 CARTONS ONLY (SIX HUNDRED TEN CARTONS ONLY) CONTAINING BOXING GLOVES INV. NO. 102 DTD 12 05 2016 S BILL NO. 7606877 GATU8544191 001 DTD.12 05 2016 IEC NO. 3"
  - YMLUW202157000 2022-08-18 (TJ AIRSOFT CO LTD > KTT INTERNATIONAL INC; Chi Lung, China > Los Angeles, California); count:10 PLTS, count:699 CARTONS; text: "PLASTIC BALL TOY ACCESSORIES 10PLTS=699CTNS 0.10-4 ."
  - MEDUF1865973 2024-10-14 (No Record > LEARNING RESOURCES INC; Foochou, China > Los Angeles, California); container:GAOU6742590, count:1310 CARTONS, count:1440 CARTONS, count:157 CARTONS, count:623 CARTONS, count:68 CARTONS, count:84 CARTONS, po:L000027292; text: "PLASTIC TOYS #LER6703 SNAP N LEARN COUNTING ELEPHANTS (QTY: 504 SETS) - 84 CTNS #LER3220 TIME ACTIVITY SET GAOU6742590 001 (QTY: 2,492 SETS) - 623 CTNS #LER0826"
  - MAEU244973856 2024-11-23 (ARTISTIC GARMENT INDUSTRIES AGI DE > JC PENNEY PURCHASING LLC; Mina Raysut, Oman > Savannah, Georgia); container:MRKU0845402, count:642 CARTONS; text: "FOB KARACHI , PAKISTAN HS CODE: 6203.42.4511 MENS W OVEN DENIM PANTS 94% COTTON, 5 % RECYCLED COTTON, 1% SPANDEX STYLE NO. 0169-01,0173-01,0 173-02,0174-02,0174"
  - HLCUME3250618429 2025-06-17 (MATTEL M SDN BHD > ARGOS LIMITED; Altamira, Mexico > Charlotte Amalie, Virgin Isl); container:HAMU3236340, count:500 PKG, count:650 PKG, po:126185, po:126188; text: "TOYS FISHER-PRICE LAUGH & LEARN SIT & STEER DRIVER PO 126185 SKU 708/0748 PCS 650 PKG 325 FISHER-PRICE LAUGH & LEARN SIT & STEER DRIVER PO 126188 SKU 708/0748 H"
  - MAEU254569796 2025-07-20 (PANDA LOGISTICS CO LTDKAO > FLEXCARGO USA INC; Cartagena, Colombia > Tampa, Florida); count:18 PLTS, count:648 CARTONS; text: "648CTNS S.T.C. 18PLTS BOLTS NUTS H.S. CODE 7318.15 7318.16 AMS SCACPNLP AMS NOPNLPAU D2506K0001"
  - HLCUCA42605ASHF6 2026-07-06 (DONGGUAN TOPINSOLE COMMODITY LIMIT > COPPEL CORPORATION; Yantian, China > Los Angeles, California); container:CAIU8926279, count:676 CARTONS; text: "676 CARTONS OF FOOTWEAR INSOLE(1 PAIR) BK-RO-040926-01-01 HS CODE: 6406919100 CONSIGNEE PO NO. XXXXXXXX 84385094 CAIU8926279 001 84385095 87378194 84595792 8459"
  - MEDUADT11349 2026-10-13 (SHANDONG JUHUAN NEW MATERIAL TECHN > ALPHA DEGREE INC; Ching Tao, China > Seattle, Washington); count:5 PALLETS, count:600 CARTONS; text: "PU FOAM - PU FOAM HS:3909.50.00.10 UN:1950 CL ASS:2.1 600 CARTONS=5PALLETS"
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia); container:FSCU8311034, count:681 CARTONS, invoice:SSI/26-27/EX5464, po:T32636, sb:6932765; text: "681 CARD BOARD CARTONS (SIX HUNDRED EIGHTY ON CARD BOARD CARTONS ONLY) CONTAINING SPORTS GOODS AS PER INVOICE INVOICE NO. SSI/26-27/EX5464 DT.15.09.2026 S/B NO."
  - ZIMUSNH7890417 2026-11-10 (ALEXANDAVE INDUSTRIES CO LTD > PHILADELPHIA GRATING CO INC; Shanghai, China > Savannah, Georgia); count:200 CARTONS, count:462 CARTONS, count:471 PKGS, count:666 PKGS; text: "666PKGS =462CTNS+4W.CS+5PLT(200CTNS) =471PKGS SPORTING GOODS (JAX TRACKLER JUNIOR FRAME/JU GS MACHINECART/ SOFT PLYO BOX/STEP HURDLE/WAL L BALL/TACKLING HOOP) H"
  - CMDUSGN3436624 2026-11-14 (KOMEGA X CO LTD > BLACK DIAMOND EQUIPMENT LTD; Shanghai, China > Oakland, California); count:631 CARTONS; text: "SKI GLOVES, CLIMBING GLOVES & GAITERS TO25-01 590 POXXXXXXXX/ POXXXXXXXX BPO25-00287/ BPO25 -00355 TOTAL : 12,680 PRS/ 631 CTNS"
  - EGLV140602837703 2026-11-19 (JINAN WELLDA TRADE CORPORATION LTD > READERLINK MARKETING SERVICES; Ching Tao, China > New York/Newark Area, Newark); count:23 PLTS, count:621 CARTONS; text: "PRINTED BOOKS 23PLTS=621CTNS +TEL: (86) 531 85738001 FAX: (86) 531 85738001"
  - EGLV479600008691 2026-11-24 (GARMY SPORTS PRODUCTS LLC > BADEN SPORTS INC; Colon, Panama Panama Canal C > Savannah, Georgia); count:615 CARTONS; text: "VOLLEY BALLS AND BASKET BALLS VOLLEY BALLS AND BASKET BALLS 615 CTNS / 5,646 PCS"
  - WHLC050GA13077 2026-11-29 (PT SPORT GLOVE INDONESIA > PERFORMANCE FABRICS INC; All Other Peoples Republic o > Long Beach, California); container:WHSU8347862, count:694 CARTONS, invoice:028912; text: "694 CARTONS CONTAIN : 612 PAIRS OF HEXARMOR 3092 THORNARMOR MECHANICS STYLE GLOVE 648 PAIRS OF HEXARMOR 4045 GENERAL SEARCH & DUTY GLOVE 2232 PAIRS OF HEXARMOR "
  - YMJAE237083357 2026-11-30 (TIANCHANG ZHENGMU TECHNOLOGY > BADEN SPORTS INC; Shanghai, China > Charleston, South Carolina); count:649 CARTONS; text: "TRUNKS SUITCASES ETC SURFACE PLASTIC TEXT BAG 4202129000 NOTBK 48201000 BASKETBALL 9506621000 VOLLEYBALL PUMP 9506621000 VOLLEYBALL 9506621000 SOCCER 9506621000"
  - EGLV240600112619 2026-12-01 (AALS ON BEHALF OF > AGRON INC; Vung Tau, Vietnam > Los Angeles, California); container:EITU9631700, count:160 CARTONS, count:648 CARTONS; text: "POLYESTER BAG, POLYESTER WOVEN BACKPACK 100% POLYESTER BAG PO-0004624 STYLE NO. 5159439 160CTNS 1600PCS . 100% POLYESTER WOVEN BACKPACK EITU9631700 001 PO-00046"
  - ZIMUSHH32339232 2026-12-02 (TOY LINK LIMITED > IN ZONE BRANDS INC DBA GOOD2GROW; Yantian, China > Tampa, Florida); count:671 CARTONS; text: "PLASTIC TOPPER HTS CODE# 3923.50.0000 PO#XXXXXXXX 671 CTNS OF TPK06S-20B 06OZ SS TOPPER PACK V.20B ."
  - ZIMUSHH32339232 2026-12-02 (TOY LINK LIMITED > IN ZONE BRANDS INC DBA GOOD2GROW; Yantian, China > Tampa, Florida); container:ZCSU7132570, count:671 CARTONS; text: "PLASTIC TOPPER HTS CODE# 3923.50.0000 PO#XXXXXXXX 671 CTNS OF TPK06S-20B 06OZ SS TOPPER PACK V.20B WE CERTIFY THAT THIS SHIPMENT DOES NOT CONTAIN ZCSU7132570 00"
- CMA CGM bills by the 3 letters after CMDU (CEI is on the Norfolk bill): CEI 4 rows, CAD 17 rows, AMC 44 rows. Total CMDU bills: 1092.
  - CMDUCEI0349807 2026-10-30 (UNIVERSAL SPORTS INDUSTRIES > EVERLAST SPORTS MANUFACTURING CORP; Mundra, India > New York, New York)
  - CMDUCEI0348404 2026-10-30 (UNIVERSAL SPORTS INDUSTRIES > EVERLAST SPORTS MANUFACTURING CORP; Mundra, India > New York, New York)
  - CMDUCEI0349988 2026-11-09 (SOLITAIRE LOGISTIC PRIVATE LIMITED > ASF GLOBAL; Mundra, India > Norfolk, Virginia)
  - CMDUCEI0351941 2026-12-01 (UNIVERSAL SPORTS INDUSTRIES > EVERLAST SPORTS MANUFACTURING CORP; Mundra, India > New York, New York)
- Rows with the same arrival date 2026-11-09: 27. From India: 0. At Norfolk: 0. On CMA CGM: 0.
- Identifier formats (PO, invoice, container, IEC, S/B, SCAC text) on AndyMark or FIRST rows: sb:7708508.
- Rows with the text SCAC ASFN, by shipper: SOLITAIRE LOGISTIC PRIVATE LIMITED 5; ASF GLOBAL VIETNAM COMPANY 5; ASF GLOBAL VIETNAM COMPANY LIMITED 4; SEAMASTER GLOBAL FORWARDING LIMITED 4; TIANJIN GANGHANG SUPPLY 2; TAN PHAT LOGISTICS SERVICES CO LTD 2; SOLITAIRE LOGISTIC PVT LIMITED 1.

