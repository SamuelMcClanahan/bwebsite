# Round 33, lane bayes-audit: a formal probability model of the BIOCORE lead

Date: 2026-12-09. No network request was made in this lane. The sources are local files only: FINDINGS.md (sections 0 to 0.31 and 1 to 10), data/CORRELATION.md, data/CENSUS.md and data/INDIA_STATS.md. Program: `model.py` (same folder). Output: `model_out.json`.

**Every number in this file is GUESS** unless a line says CONFIRMED.

**Corrections after round 33 (added 2026-12-10; the tables below are the round 33 text and are not calculated again):**

- Double count 1: the India export value of one ball (Rs. 561, approximately 5.8 USD in the files of this project) is used in two groups. F7 (India statistics price) uses it as evidence for the container. G6 (price model, "kit 4 for the India ball") uses the same value again. Use G6 = 1.0. The round 38 audit did this.
- Double count 2: F6 (timing) uses the arrival date, and the date is also part of the reason for the container prior. Use F6 = 1.0. The round 38 audit did this.
- Missing term: the KitBot shopping list (LR approximately 1.05 for A).
- q: mid 0.45 in place of 0.35 (FIRST's 2026 process text; n = 1). G7: 0.65 in place of 0.72 (FIRST called a smooth surface a "must have" for a piece that robots hold in quantity).
- Result of the round 38 audit with these changes: A = 0.56 (0.53 to 0.62), B = 0.32 (0.30 to 0.35). These are the values in FINDINGS.md. See FINDINGS section 0.39.
- Round 41 (FINDINGS section 0.42) changed these inputs: F4 (empty container at Omaha) 0.45 / 0.80 / 1.20 in place of 0.7 / 0.9 / 1.05 (the sign is not sure); G9 1.10 in place of 1.15 (item E48 has no force before the November Census file); G8 0.85 / 0.94 / 1.0; G7 0.66; a new term 0.96 for "only 1 India row to AndyMark in the 81 days after the sample". Result: A = 0.53, B = 0.29.
- Round 43 (FINDINGS section 0.43): F4 is now 0.50 / 1.05 / 1.80. Reason: Nebraska, Iowa and South Dakota had no India ball import row (950662, 950669) in 33 months of Census state data. Item E19 is a Minnesota importer; it does not support a buyer near Omaha. Result: A = 0.57, B = 0.35.
- Round 41, corrections of text in this file: the 2023 CUBE was inflatable, thus FIRST used inflatable pieces in 5 seasons from 2014 to 2025 (2014, 2019, 2022, 2023, 2025), not 4 (LIKELY). The FUEL request for proposals did not "fix the shape"; it described the wanted properties "without locking into a single option" (LIKELY, snippet). G4 reason: the logo showed the true piece in 0 to 1 of 11 seasons (possible case: 2017).
- Round 47 (FINDINGS section 0.47): a person read the carrier's tracking page. The container was emptied in Chicago on 2026-11-16, 18 days before the Omaha sighting. Thus F4 = 1.0 exactly (items E18 and E19 say nothing about the buyer). A new term T replaces F4: the likelihood ratio for B of the delivery in Chicago with a truck turn of 9 h 34 min. T = 1.3 / 3.5 / 10 (round 49, FINDINGS section 0.49: the judge gave 4.0, the skeptics 2.8 to 3.5; the value in use stays 3.5). Odds of $P(B \mid A)$ = $1.449 \times T$. Odds of A = $0.528 \times 0.99 / (1 - P(B \mid A))$. Result: A = 0.76 (0.54 to 0.87), B = 0.64 (0.38 to 0.80). New confirmed items: 681 cartons with 7,831.5 kg gross (11.50 kg for each carton), destination Chicago in the India manifest, approximately 17,000 balls (GUESS).
- The rule to read the Census file of 2027-01-07 is now the N-table of FINDINGS section 0.47 Part 9. It replaces the O-table of section 0.40 Part 1 for the Norfolk lot.
- Before round 47: the rule to read the Census file of 2027-01-07 is in FINDINGS section 0.40 Part 1. If a line of this file gives a different rule for that file, FINDINGS 0.40 replaces it.

- **A**: the BIOCORE scoring element is a custom rugby-shape inflatable ball made by Sporting Syndicate International (SSI).
- **B**: the Norfolk container (bill CMDUCEI0349988) is AndyMark's.

## 1. Evidence items (56)

The group column refers to section 2. CONF = CONFIRMED in FINDINGS.md.

| # | Item (section of FINDINGS.md) | Level | Group |
|---|---|---|---|
| E01 | India air record 2025-12-09: SSI to ANDYMARK INC, "RUGBY BALL ANDYMARK/FIRST CUSTOMSIED SIZE: 5", shipping bill 7708508 (0) | CONF | G1 |
| E02 | It is the only India row to AndyMark; the AndyMark catalog has no rugby ball (0.5, 0.1) | CONF | G1 |
| E03 | FTC 2026-27 uses plastic Pollen balls; FIRST Global was in October 2026 (0.1, 0.5, 0.21) | CONF | G1 |
| E04 | FIRST blog 2026-08-26: AndyMark is again the 2027 partner and buys from the factory (0.5) | CONF | G1 |
| E05 | FUEL pattern: "Round 0" samples went to AndyMark (0.5) | CONF | G1 |
| E06 | Record has no quantity and no value; "sample" is a guess; "EV TITANS" label shows the maker puts client labels there (0.10) | CONF | G1 |
| E07 | Volza snippet "54 of 140 AndyMark shipments from India" (unreadable; not used) (0.5) | - | G1 (weight 1) |
| E08 | Norfolk master bill: 681 cartons, invoice SSI/26-27/EX5464, shipping bill 6932765, PO T32636, Mundra to Norfolk, arrival 2026-11-09 (0) | CONF | G2 |
| E09 | IEC ABDCS2600K = SSI's PAN (0) | CONF | G2 |
| E10 | Same India code 95066940 (rugby ball) on both records (0) | CONF | G2 |
| E11 | SCAC ASFN; AndyMark uses ASF Global on its Taiwan lane (house bill ASFNIFS2511032) (0.1) | CONF | G2-F1 |
| E12 | "FREIGHT COLLECT" is on all Solitaire to ASF bills (0.1) | CONF | G2-F1 |
| E13 | ASF: 2,137 buyers, 13,653 shipments per year; retail clients Dollar Tree and Family Dollar (0.1, 0.6) | CONF | G2-F1 |
| E14 | SSI audits: US freight by sea, forwarder nominated by the client (0.1, 0.3, 0.14) | CONF | G2-F1 |
| E15 | Solitaire is a general consolidator (179 of 195 rows to ASF; 6 of 15 bills to Uber Freight) (0.4) | CONF | G2-F2 |
| E16 | Port Norfolk is the usual CMA CGM port from Mundra; ASF uses Norfolk often (0.10, 0.18) | CONF | G2-F3 |
| E17 | CSX rail Norfolk to Indianapolis exists (0.1) | CONF | G2-F3 |
| E18 | Empty container at Omaha on 2026-12-04 (0.1, 0.4, 0.6) | CONF | G2-F4 |
| E19 | Census Sept 2026: a Minneapolis-district buyer entered India balls through Norfolk (0.10) | CONF | G2-F4 |
| E20 | PO T32636 matches no known format (0.1, 0.11) | CONF | G2-F5 |
| E21 | No retail text on India Solitaire rows; retail POs have 8 digits (0.6) | CONF | G2-F5 |
| E22 | One invoice series for all buyers (0.6) | CONF | G2-F5 |
| E23 | Arrival 6 to 9 weeks before kickoff, as the first FUEL lot (0.4) | CONF | G2-F6 |
| E24 | Autumn lots of 600 to 700 cartons are normal for SSI (DMC Licensing 610 cartons, 2024) (0.6) | CONF | G2-b0 |
| E25 | SSI's other US buyers ship under their own names on other routes (Indesco Rhino, Soccer Wall, DMC, Rhino Sport) (0.1, 0.8) | CONF | G2-b0 |
| E26 | Other rugby importers (Net World Sports, World Rugby Shop, Champro) show their own names (0.4, 0.24) | CONF | G2-b0 |
| E27 | No second SSI lot via Solitaire/ASF is visible (5 newest rows only; ~73 hidden Solitaire rows) (0.17, 0.24) | CONF | G2-F9 |
| E28 | ImportInfo: 2 masked rows for the exact bill; ICEGATE "No record" for SB and manifest (0.8.1, 0.13, 0.16) | CONF | G10 |
| E29 | Office code CEI also on Everlast bills (0.25) | CONF | neutral |
| E30 | India stats Sept 2026: 53,556 rugby balls at Rs. 485; rest after Savi lot ~32,000 at ~Rs. 561 (0.9, 0.15) | CONF numbers | G3 (F7) |
| E31 | USA Jan to Sep 2026 is 6% below 2025; July/Aug 2026 also ~Rs. 470; Netherlands high value too (0.15) | CONF | G3 (F7) |
| E32 | Census: no India football-code lot unladed at Norfolk in 17 months; India ball lots to Norfolk are rare on ImportDoor (0.4, 0.26) | CONF | G2-F8 |
| E33 | Logo: yellow oval, ratio 1.41 to 1.58 (0.12) | CONF | G4 |
| E34 | Teaser video: seeds, berries, nuts (0.12) | CONF | G4 |
| E35 | FLL BIOGLOW scores "Seeds" (0.29) | CONF | G4 |
| E36 | Checkout quotes: light piece, kit 5 to 10 lb, 1/5 field 11 to 19 lb (2.1) | LIKELY | G5 |
| E37 | Sydney typed weights are freight values (0.2, 0.7, 0.21) | LIKELY | G10 |
| E38 | Price model: kit 4 for the India ball, kit 12 for a $2 foam ball; price cannot separate them (0.20) | GUESS | G6 |
| E39 | FIRST: "custom item manufactured overseas", "similar items may be available" (standard text) (1) | CONF | G7 (ratio 1) |
| E40 | FIRST: holding limit > 1; kit count > limit (0.10) | CONF | G7 |
| E41 | "SIZE: 5" is a true size, 70 to 75% (0.9) | LIKELY | G7 |
| E42 | FIRST 2026 reflection: grippy coating stuck; heavier balls a safety risk; 200 to 215 g chosen (0.3, 0.9) | CONF | G7 |
| E43 | "ALGAE what happened": unapproved second mould of an inflatable ball (0.25) | CONF | G8 |
| E44 | Past pieces: never oval, no known India maker (0.5, 0.18) | CONF | prior |
| E45 | Mass scan: 6,731 companies (6,517 after round 31), no competing lot (0.6 to 0.31) | CONF (visible rows) | G9 |
| E46 | 199 hidden-buyer records reviewed one by one, 0 candidates (0.18) | CONF | G9 |
| E47 | Taiwan lane: no IFS to ASF bill with ball text; Macro Giant has no row after 2026-02-03 (0.11) | CONF | G9 |
| E48 | Census Indiana, Taiwan toys by sea: 0 kg Aug to Oct 2026 (0.20; CENSUS.md) | CONF | G9 |
| E49 | Sporting King, Build Ray, Indiana Taiwan 9506696020 line examined and near excluded (0.19, 0.20, 0.24) | CONF | G9 |
| E50 | No FIRST kit lot visible under FIRST's name (0.12) | CONF | G10 |
| E51 | No leak, no CAD, no pump, no posts; this is the usual condition (0.12, 0.21, 0.24) | CONF | G10 |
| E52 | No CBP ruling or trademark found (copies only) (0.21, 0.25) | CONF | G10 |
| E53 | Census NH, inflatable balls from India by air, May 2026, $11,487 (only month in 22) (0; CENSUS.md) | CONF | G11 |
| E54 | Census IN, India 950669, June 2026, $9,300 (regular line) (0) | CONF | G11 (ratio 1) |
| E55 | Census IN, India 950662, Dec 2025 = volleyballs (0) | CONF | G11 (ratio 1) |
| E56 | SSI is a FIFA licensee, export council member, 20,000 balls per day (0.17, 0.30, 0.31) | CONF | neutral |

## 2. Independence groups and likelihood ratios (low, mid, high)

The 56 items come from approximately 11 independent sources. All copies of the US manifest feed (ImportKey, ImportYeti, ImportInfo, Panjiva, CORRELATION.md rows) are one source. The 6,731-company scan is one test with a low detection probability.

**A against not-A**

| Group | Items | LR low / mid / high | Reason (one sentence) |
|---|---|---|---|
| Prior (base rate) | E44 | $p_0$ = 0.0006 / 0.0034 / 0.016 | See section 3. |
| G1 sample record | E01 to E07 | ~60 to 140 (see note) | The record is about 100 times more probable if FIRST picked this sample than if a rugby ball was only one tested candidate or the record has a non-BIOCORE cause. |
| G2 Norfolk container (enters A through $b$) | E08 to E27, E32 | $1/(1-b)$ = 1.15 / 4.1 / 86 | Under not-A the container is a usual SSI lot of another buyer; under A, AndyMark's lot adds to the rate of matching containers. |
| G3 India statistics | E30, E31 | used only inside G2 (F7) | The Norfolk lot is part of the September count, thus a separate A ratio would count the container twice. |
| G4 theme and logo | E33 to E35 | 1.0 / 1.15 / 1.5 | The logo is a seed for the theme in each world; past logos did not show the piece. |
| G5 light shipping | E36 | 1.0 / 1.15 / 1.4 | A deflated ball fits the low weights, but foam fits too. |
| G6 price model | E38 | 0.9 / 1.1 / 1.3 | Section 0.20 says price cannot separate the India ball from foam. |
| G7 FIRST design signals | E39 to E42 | 0.5 / 0.72 / 0.95 | FIRST chose 200 g balls for safety and disliked grippy skins; a 440 g pimple-grip size 5 ball goes against both. |
| G8 ALGAE lesson | E43 | 0.8 / 0.92 / 1.0 | A bad inflatable experience can make FIRST avoid a new inflatable piece. |
| G9 negative scans | E45 to E49 | 1.03 / 1.15 / 1.40 | Detection probability of a competing lot is only 0.05 / 0.15 / 0.30 (AndyMark confidential, 5 newest rows, Census only to October), thus $LR = 0.98/(1-d)$. |
| G10 usual silence | E28, E37, E50 to E52 | 0.9 / 1.0 / 1.1 | No leak, no CAD, no ICEGATE answer and no FIRST lot are equally probable in each world. |
| G11 small Census lines | E53 to E55 | 0.95 / 1.15 / 2.0 | The NH air lot of May 2026 fits FIRST production samples, but a random NH importer is possible. |

Note on G1: with $q = P(A \mid \text{a custom SSI rugby sample was made})$ the base rate cancels: $P(A \mid G1) = 1 / (1/q + e/(p_0 s_A))$. The base rate matters only against $e$, the chance of a non-BIOCORE cause of the record.

**B against not-B, given A (feature ratios that update $b_0$)**

| Feature | Items | low / mid / high | Reason |
|---|---|---|---|
| F1 forwarder ASF, ASFN, freight collect | E11 to E14 | 1.3 / 2.5 / 5.0 | AndyMark uses ASF; SSI's visible US buyers use other forwarders; but ASF has 2,137 buyers. |
| F2 consolidator as shipper | E15 | 0.8 / 1.1 / 1.5 | A new India buyer with a nominated forwarder fits; others ship under the maker's name. |
| F3 port and rail | E16, E17 | 0.8 / 1.0 / 1.3 | Norfolk is the default port of this service. |
| F4 Omaha empty container | E18, E19 | 0.7 / 0.9 / 1.05 | Small minus: a buyer near Omaha is real. |
| F5 PO, invoice, retail format | E20 to E22 | 0.95 / 1.15 / 1.4 | Not the retail format, but the PO matches nobody. |
| F6 timing | E23 | 1.0 / 1.15 / 1.5 | Fits the FUEL plan, but autumn lots are normal. |
| F7 India statistics price | E30, E31 | 1.0 / 1.4 / 2.5 | The high-value rest fits a custom ball; 2026 small months are also near Rs. 470. |
| F8 rare lane | E32 | 0.95 / 1.1 / 1.3 | No regular importer uses this lane for footballs. |
| F9 no second lot seen | E27 | 0.85 / 0.93 / 1.0 | Detection probability ~0.25 only. |

## 3. Priors

**A (base rate).** Past FRC pieces. Makers and sellers are from FINDINGS 0.5 and 0.18; the piece names for 2012 to 2021 are general knowledge, not from FINDINGS (LIKELY). The country is known only for 2026:

| Year | Piece | Maker or seller named | Country |
|---|---|---|---|
| 2012 | foam basketball | Gopher | not known |
| 2013 | frisbee | Wham-O | not known |
| 2014 | large exercise ball (inflatable) | Sportogo | not known |
| 2015 | tote | (AndyMark store leak) | not known |
| 2016 | foam boulder | Gopher | not known |
| 2017 | FUEL balls and gears | Gopher | not known |
| 2018 | cube | - | not known |
| 2019 | cargo ball, hatch panel | Sportime | not known |
| 2020 | power cell (foam ball) | Flaghouse | not known |
| 2022 | CARGO (inflatable 9.5 in.) | Flaghouse ("custom modified") | not known |
| 2023 | cone, cube | Flaghouse | not known |
| 2024 | NOTE (foam ring) | none named (Gopher reported seller) | not known |
| 2025 | CORAL (pipe), ALGAE (inflatable 16 in.) | Baden ("custom made for FIRST") | not known |
| 2026 | FUEL (foam ball 150 mm) | Macro Giant (trade records) | Taiwan |

$p_0 = P(\text{ball}) \cdot P(\text{inflatable} \mid \text{ball}) \cdot P(\text{oval} \mid \cdot) \cdot P(\text{SSI} \mid \cdot) = 0.625 \cdot 0.36 \cdot 0.15 \cdot 0.10 \approx 0.0034$ (range 0.0006 to 0.016). The factory changed in 2025 and 2026, so a new maker is the normal case. No past piece was oval; Laplace gives 0.15 to 0.2 at most.

**q** = P(the sampled type is chosen) = 0.20 / 0.35 / 0.50. Corrected in round 38: the earlier reason ("the grippy balls were rejected") had no source; that text of FIRST is about the pieces of 2020 and 2021. Reason now: the FUEL request for proposals went to several suppliers and fixed the shape; the Round 0 samples of AndyMark were already of the final type (n = 1). The sample of December 2025 is approximately 13 months before kickoff, which fits the first stage (several suppliers). q stays a GUESS.

**B prior.** $b_0$ = share of SSI's large autumn US lots that would be AndyMark's if A = 0.25 / 0.40 / 0.55. Reason: SSI ships about 1 large (600+ carton) US lot each autumn (DMC 2024), plus smaller named lots (Indesco Rhino 195, Soccer Wall 279); under A, AndyMark adds about 1 large lot (P(sea lot in September) ~0.7). $P(B \mid \neg A)$ = 0.003 / 0.01 / 0.03. Thus $P(A \mid B) \approx 0.99$.

## 4. Posterior (from `model.py`)

| Case | P(A after G1) | $b = P(B \mid A)$ | LR of container for A | **P(A)** | **P(B)** |
|---|---|---|---|---|---|
| all inputs low | 0.075 | 0.13 | 1.15 | 0.03 | 0.03 |
| **all inputs mid** | 0.30 | 0.76 | 4.1 | **0.69** | **0.53** |
| all inputs high | 0.49 | 0.99 | 86 | 0.999 | 0.99 |
| skeptic (q 0.25, $b_0$ 0.30, F1 1.5, F7 1.1, weak minor groups) | 0.22 | 0.45 | 1.8 | 0.30 | 0.14 |
| no container support | 0.30 | 0 | 1.0 | 0.35 | 0.01 |
| Monte Carlo, 100,000 draws (independent inputs): median (5% to 95%) | | | | 0.70 (0.51 to 0.85) | 0.54 (0.33 to 0.73) |

The all-low and all-high rows are not credible: they set 26 inputs at their extreme together. The Monte Carlo band is too narrow, because it treats the inputs as independent; the B features are likely correlated (one skeptic would set all of them low). An honest band: **A 0.30 to 0.85, best ~0.65 to 0.70; B 0.15 to 0.70, best ~0.50.** (GUESS)

## 5. Sensitivity: the 3 groups that move the result most

| Rank | Group (all its inputs low to high, others mid) | P(A) | P(B) |
|---|---|---|---|
| 1 | G2 Norfolk container ($b_0$ and F1 to F9) | 0.39 to 0.98 | 0.06 to 0.97 |
| 2 | G1 sample record (mostly $q$) | 0.30 to 0.84 | 0.23 to 0.64 |
| 3 | G7 FIRST design signals / G3 India price (F7) / G11 NH air lot (near tie) | 0.61 to 0.75 / 0.64 to 0.78 / 0.65 to 0.80 | |

Single inputs: $q$ (swing 0.24), F1 ASF link (0.21), $b_0$ (0.20). The 6,731-company scan moves A by only 0.06, because it could not see a competing lot in most worlds.

## 6. Value of information (mid inputs; P(A) now 0.69)

| Record | Date | Outcome | P(outcome) | P(A) after |
|---|---|---|---|---|
| Census November file (district and state) | 2027-01-07 | India lot-size line at Norfolk matches Indiana or NH | 0.38 | 0.98 (B 0.97) |
| | | lot-size line matches another state | 0.30 | 0.30 (B ~0) |
| | | no clean line (December entry, code split) | 0.32 | 0.71 |
| India stats October 2026 | ~mid December | high month (25,000+ at > Rs. 400) | 0.28 | 0.87 |
| | | not high | 0.72 | 0.62 |
| India stats November 2026 | LIKELY after kickoff | high / not high | 0.24 / 0.76 | 0.85 / 0.64 |
| Second SSI lot to ASF Global (poll) | to kickoff | seen / not seen | 0.13 / 0.87 | 0.88 / 0.66 |
| FIRST blog box size and weight | ~2027-01-05 | light (<= 8 lb) / medium / heavy | 0.67 / 0.17 / 0.17 | 0.72 / 0.63 / 0.63 |
| AndyMark listing weight change | any time | none / kit 3 to 6 lb / kit >= 7 lb | 0.70 / 0.21 / 0.09 | 0.69 / 0.73 / 0.60 |
| Kit checklist "Game Piece" count (not in the task list, added) | 2027-01-05 to 01-12 | not out / 3 to 5 / 6 to 9 / >= 10 | 0.50 / 0.30 / 0.12 / 0.08 | 0.69 / 0.87 / 0.56 / 0.22 |
| Kickoff | 2027-01-09 | A shown / other | 0.69 / 0.31 | 1 / 0 |

All free records together before kickoff (Census, India October, second-lot poll, box post, kit checklist; independent given the state): **P(final P(A) > 0.90) ≈ 0.42; P(final P(A) < 0.10) ≈ 0.04.** (GUESS)

## 7. Direct answers

**Can free public data move A above 90% or below 10% before kickoff?**

- **Above 90%: yes, with ~40% probability, and almost only by the Census November file of 2027-01-07.** If a 10-digit India line with unlading at Norfolk, lot size (8,000+ pieces, more than $3.5 each) matches an Indiana or New Hampshire state row, B goes to ~0.97 and A to ~0.98. A high India October month, a second SSI lot to ASF, or a kit count of 3 to 5 each bring A only to ~0.87 to 0.90 alone.
- **Below 10%: almost not (~4%).** The worst Census result (the lot belongs to another state) removes the container support but leaves the sample record: A goes to ~0.30, not below 0.10. Only that result **plus** a kit checklist count of 10 or more (the checklist can come after kickoff) gives ~0.05. Before kickoff, no free record can refute the sample record itself.

**About "if we had every piece of public information"**: volume does not help much. The 56 items come from about 11 independent sources, and only 2 carry real weight (the sample record and the Norfolk bill). The very large negative searches have ratios near 1, because the record that would refute the lead (AndyMark's house bill, rows after the 5 newest, air lots, China and Taiwan export rows) is not visible on any free page. More copies of the same feed add no independent information. The test that can decide is a new kind of record (the Census state and district lines), not more of the same kind.

## 8. Comparison with FINDINGS.md (A = 56%, B = 50%)

- **B = 50%: about right.** The mid model gives 53% (band 15 to 70%).
- **A = 56%: a little low if one accepts B = 50%, and too high if one does not.** FINDINGS 0.25 uses $0.56 \times 0.85 + 0.44 \times 0.05 = 0.50$, thus $P(B \mid A) = 0.85$. With that value the container multiplies the odds of A by about $1/(1-0.85) \approx 6.7$. Then all evidence except the container would put A at only ~16%. In this model the sample record alone gives ~30%, and all evidence except the container gives ~35%. The two numbers in FINDINGS are not consistent with each other: A is held at a skeptical level, B at a generous level.
- If the ASF link is "weak, almost neutral" (the round 13 audit), the consistent pair is A ~0.30 and B ~0.15 (skeptic row). If the ASF link and the September price are as the mid inputs say, the pair is A ~0.69 and B ~0.53. **A = 56% is inside the band, but the file should state that A and B move together, and that A depends mainly on $q$ and on the ASF link.**
- FINDINGS also gives $P(B \mid \neg A) = 0.05$. That is too high: AndyMark has no reason to buy a container of rugby balls if the piece is something else. 0.01 is better (it changes little).

## 9. Rules

- No network request was made. Only local files were read. Files were written only in `/tmp/claude-0/s/702405430426/scratchpad/round33/bayes-audit/`. No file in `/home/user/bwebsite` was changed. No commit. No personal data.
- No rule was broken or nearly broken in this lane.

Round 50 note (2026-12-10): no change. T = 3.5 with the band 1.3 to 10 (round 49); A = 0.76 (band 0.54 to 0.89); B = 0.64 (band 0.38 to 0.83). The rival lane test of round 50 (likelihood ratio approximately 0.6 against the Taiwan lane, GUESS) is not applied, because most of it is in the estimate already. Risk for T: the tile bill with the text "rail to Joliet" has no saved copy; if it is not confirmed, T moves toward approximately 2.

Round 51 note (2026-12-10): no change. An independent analyst gave T = 3 (band 1.5 to 6) before reading the model; the judge calculated 2.8 to 3.6 from the analyst's numbers; T stays 3.5. Two corrections of arithmetic: (1) with $q = P(B \mid \neg A)$ scaled by T ($q \approx 0.034$), A = 0.756 and B = 0.639 (rounded values stay 0.76 and 0.64); (2) the sensitivity text of section 0.49 was wrong: a share of 0.5 for clients in the Chicago area gives T = 2.3 (not 3.5), thus $b \approx 0.77$, A is approximately 0.69 and B is approximately 0.54. These are inside the bands in use.
