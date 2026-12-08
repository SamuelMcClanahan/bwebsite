# BIOCORE game piece: findings

Status date: 2026-12-08. Kickoff: 2027-01-09.

**The game piece is not determined yet.** No public record shows it. This file gives the facts, the logic, and the places where the record will appear first.

Each line has a level:

- **CONFIRMED**: a public page was read and it shows the fact.
- **LIKELY**: the fact follows from confirmed facts by logic.
- **GUESS**: an estimate. Do not use it as a fact.

## 1. Facts about the piece

| Fact | Level | Source |
|---|---|---|
| There is 1 type of scoring element. | CONFIRMED | FIRST blog on pre-orders |
| A robot can hold more than 1 piece. | CONFIRMED | user data |
| The kit quantity is larger than the holding limit. | CONFIRMED | user data |
| AndyMark part number: am-5901. Kit quantity: $70. 1/5 of a field: $169. Full field: $5 \times \$169 = \$845$. | CONFIRMED | AndyMark product page |
| Text: "a custom item manufactured overseas with properties specific to BIOCORE". | CONFIRMED | AndyMark product page |
| Text: "similar items may be available from other sources". Thus the piece is a version of a product type that you can buy. | CONFIRMED | AndyMark product page |
| The listing was made on 2026-06-03. Pre-orders ship from 2027-01-11. Orders after 11/30 ship in the week of 2027-01-18. | CONFIRMED | AndyMark product data |
| The listing weight (999 lb) is a placeholder. | CONFIRMED | AndyMark product data |
| Part numbers am-5902 to am-5938 are not in use. | CONFIRMED | AndyMark catalog |

## 2. Size and weight logic

### 2.1 Shipping prices (checkout quotes, December 2026)

Data: `data/quotes/shipping_quotes.json`. One box with 1/5 of a field, to US West Coast zone 8: FedEx Ground Home Delivery $33.51, USPS Ground Advantage $42.11, FedEx Express Saver $123.37, FedEx 2 Day $145.50.

Result of the price analysis (the rate tables were compared with the quotes; a second agent checked the result):

| Item | Billed weight | Level |
|---|---|---|
| Kit box | approximately 5 to 10 lb | LIKELY |
| 1/5 field box | approximately 11 to 19 lb | LIKELY |
| Full field (5 boxes) | approximately 55 to 100 lb | LIKELY |

- 2 kits go in 1 box. A 1/5 field box is approximately equal to a box with 2 kits.
- No weight model agrees with the quotes to the cent (error approximately 2%). The store possibly uses one typed weight for each part number. Thus the billed weight can be different from the true weight.
- A box of 24 x 20 x 19 in (the 2026 FUEL carton) is not possible at these prices. The carton is much smaller, or the piece is light and the store does not bill by size.
- One piece with its packing: approximately 0.4 to 2.4 lb, if a 1/5 field has 8 to 27 pieces. (GUESS)

Meaning: the piece is light. Foam, thin plastic, or an item that ships flat, nested or without air agrees with the prices. A heavy item does not agree.

### 2.2 Size limit from the holding rule

In past games, a robot could hold more than 1 piece only when the piece was 9.5 in or smaller. Thus: maximum approximately 10 in. Most likely 6 to 9 in. (LIKELY)

## 3. How the 2026 piece (FUEL) came to the USA

This is the pattern that the tracker looks for.

| Item | Value |
|---|---|
| Maker | Macro Giant Enterprises Co Ltd, Tainan, Taiwan (Chinese name 名將國際實業). PU foam toys and balls. |
| Goods text | "( MM) ROUNDBALL" |
| Carton marks | "ANDYMARK ITEM: AM-5801 G.W: 10.5KG MEAS: 61.5CM X 46.5CM X 53CM ... MADE IN TAIWAN" |
| One bill | 940 cartons, 9,870 kg, 2 containers of 40 ft |
| Route | Kaohsiung > Los Angeles > rail to Chicago (Joliet) > truck to Kokomo, Indiana |
| Ships | Yang Ming U-class: YM UPSURGENCE, YM UNIFORM, YM UTILITY, YM UNIFORMITY, YM UPWARD |
| Carrier bills (master) | ONEYTPEF... (Ocean Network Express, Taipei office) |
| Forwarder bills (house) | ASFNIFS... (ASF Global LLC; origin agent International Freight Services, Taipei) |
| Arrival dates | 2025-10-29, 2025-11-06, 2025-11-24, 2025-12-20, 2026-01-02, 2026-01-24, 2026-02-03 |
| Other lots | FIRST got 1 lot under its own name (2025-11-12, New York, ONEYTPEF75534700). 1 lot went Ningbo > Boston (COSU6429710210). |

The ship in the user's link, YM UPWARD (IMO 9337468), carried the **last** batch (arrival Los Angeles 2026-02-03, voyage 098E). No record that was read gives the ship of the first batch (2025-10-29). YM UPWARD makes a round trip in approximately 49 days. That puts it in Los Angeles near 2025-10-28. (GUESS)

## 4. Why the 2027 record is hidden

- AndyMark has had manifest confidentiality (19 CFR 103.31) since February 2026. (CONFIRMED: ImportYeti flag, start 2026-02-01, no end date.)
- This hides the buyer name **and** the shipper name on AndyMark's house bills. No public record names AndyMark after 2026-02-03. Macro Giant has no US record after 2026-02-03.
- The **master bills** stay public. They show "International Freight Services > ASF GLOBAL LLC" and they keep the goods text.
- Proof: master bill ONEYTPEG82101300, arrival Los Angeles 2026-11-05, text "KK-AM2499 - First Ftc Soft Tiles", 500 cartons, 5,200 kg, ship YM UNIFORMITY 086E, rail to Joliet. This is AndyMark freight (the FTC floor tiles) on the same route as FUEL.
- FIRST's name is not hidden. FIRST's only 2026 import is field electronics (2026-11-19). No 2027 piece record under FIRST's name yet.

Thus the 2027 piece will most likely show as a master bill "International Freight Services > ASF GLOBAL LLC" with text such as "AM-5901", "AM5901", "KK-AM5901", or one product word with a size in mm.

## 5. Text search of the carton marks (done 2026-12-08)

6 search agents and 1 critic did the search. Results:

- No public page has the text AM-5901, AM5901, BIOCORE or "ANDYMARK ITEM: AM-59" in an import record. (CONFIRMED)
- A true text search of all carton marks is not possible with ordinary public access. The search pages of ImportKey, ImportGenius, ImportYeti and Panjiva need a login or are closed to scripts by robots.txt. The open company pages show only the 5 to 10 newest rows.
- ImportYeti and ImportGenius returned HTTP 403 to this environment on 2026-12-08.
- Control test: the known tile bill ("KK-AM2499", "FTC soft tiles") does not appear in any open keyword page. Thus the open keyword pages cannot find AndyMark master bills.
- International Freight Services (ImportKey): 63 US shipments in 12 months. 34 went to ASF GLOBAL LLC. Shipments each month, December 2025 to December 2026: 12, 13, 7, 2, 4, 2, 3, 4, 2, 1, 7, 4, 2. The peak of 12 and 13 is the FUEL season. October 2026 has a peak of 7. The buyer split of that peak is not visible.
- 6 master bills International Freight Services > ASF Global of 2026 are not read yet: 4 in the third quarter (40.2 t), 2 in the fourth quarter (approximately 20.8 t, approximately 4 container units). These are the best open lead. A person with a browser can read them (section 9).
- Conflict: ImportGenius partner totals show only 1 more container between 2026-09-11 and 2026-12-01 (the tile bill). ImportYeti shows 3 bills in the fourth quarter. One of the two sites is behind.
- Not verified: a search snippet says that ImportInfo lists an AndyMark "ROUNDBALL" row with an estimated arrival of 2026-08-04. A second agent could not confirm it.

## 6. Mass scan of suppliers

- `suppliers.json`: 241 companies (Taiwan 111, China 72, USA 40, others 18). `scan_suppliers.py` reads the public ImportKey page of each company and gives each record a score.
- Highest score: 38 of 100. No clear game piece shipment.
- Companies with a hidden buyer in the season window:

| Company | Record | Result |
|---|---|---|
| Sporting King (Taiwan) | 2026-11-18, Kaohsiung > Tacoma, 1,331 cartons, ONEYTPEG87645700 | Not AndyMark (LIKELY). The carrier tracking shows rail to Columbus, Ohio, and a container of 12,659 kg. |
| Build Ray Enterprise (Taiwan) | 2026-11-17, Kaohsiung > Los Angeles, text masked "... SET", EGLV003601341738 | Not AndyMark (LIKELY). Its hidden buyer was there in July 2026 too, for ballet bars. The company makes exercise equipment. |
| Bigfun (Vietnam) | retail toys | Not the piece. |

- Kyvas International (Taiwan, source of Flaghouse): 2026-11-17 record goes to a named buyer (E Besler and Co). Not AndyMark.

## 7. Candidates

No record selects a candidate. The list below is logic only. Round 3 of the research (theme, past games, price per piece) will replace it.

| Candidate | For | Against | Level |
|---|---|---|---|
| Foam ball or foam shape, 6 to 9 in, made by Macro Giant | Same maker and route as 2026. "Custom" and "similar items from other sources" agree. Light. | A 6 in foam ball carton does not agree with the low shipping price unless the store bills a typed weight. | GUESS |
| Item that ships flat, nested or without air (ring, disc, cone, hollow or inflatable shape) | Agrees best with the low shipping prices. Teams made the same guess in June 2026. | No record. | GUESS |
| Dense item (rubber, solid plastic, metal) | none | Does not agree with the shipping prices. | not likely |

## 8. Where the record will appear, and when

1. **ImportKey page `international-freight-services`**: a new row to ASF GLOBAL LLC. The tracker reads it 2 times each day. Records become public 4 to 7 days after the ship arrives.
2. **Ships** (see `data/VESSELS.md`): YM UPSURGENCE to Los Angeles, forecast 2026-12-10. YM UPWARD to Los Angeles, forecast 2026-12-15. YM UNICORN to Los Angeles, forecast 2026-12-22. YM UNIFORMITY arrived at Kaohsiung on 2026-12-08. Stock for the 2027-01-11 ship date must arrive in Los Angeles before approximately 2026-12-25. Thus the record will most likely become public between 2026-12-14 and 2027-01-02. (LIKELY)
3. **FIRST pages on ImportKey** (`for-inspiration-and-recognition-of`, `first-law`, `for-inspiration-recognition-of-db`): FIRST's name is not hidden.
4. **AndyMark product page**: in 2026 the specification tab and the count variants came at 12:01 on kickoff day.
5. **Chief Delphi**: carton photos and tracking data from teams.

## 9. Manual steps (a person must do these)

The tracker cannot do these with ordinary script access. `data/REPORT.md` has the full list.

1. **ImportYeti**: open `https://www.importyeti.com/supplier/international-freight-services`, open the customer ASF Global, and read each bill from July 2026 to today. This is the most important step.
2. **ImportGenius** (free account): search the marks for `AM-5901`, `AM5901`, `"ANDYMARK ITEM"`, `BIOCORE`, `KK-AM59`, from 2026-06-01.
3. **ImportInfo**: open `https://www.importinfo.com/andymark-inc` and look for rows after 2026-02-03.
4. **Panjiva** (account): notify party that contains `1900 E NORTH` or `KOKOMO`, with consignee ASF GLOBAL.
5. **CBP FOIA**: the text is ready in `FOIA_REQUEST_DRAFTS.md`. The chance of an answer before kickoff is less than 10%.

## 10. Limits

- Air freight is not in the public sea records.
- A new maker with a new forwarder and a new route would not agree with the pattern. The tracker scores each record on 2 axes to catch such a case, but a low score is possible.
- The store's shipping prices possibly come from typed weights, not from true weights.
- One agent used a cart script on andymark.com against the site's rules for agents. The method was stopped. The 3 quotes it got are marked in the data file.
