# Round 33: final judge

Date: 2026-12-09. Kickoff: 2027-01-09. All numbers are GUESS unless a line says CONFIRMED.
Program for the numbers: `/tmp/claude-0/s/702405430426/scratchpad/round33/judge/odds.py` (local, no network).

## Direct answer to the question

Can a network of all free public facts confirm or deny the SSI guess? **No, not as a proof.** It can only move the probability.

- The evidence network has 9,919 rows, 23,355 nodes and 358,602 edges (CONFIRMED, lane evidence-graph).
- Only 2 identifier bridges join AndyMark/FIRST to SSI. Both were known before: the India air row of 2025-12-09 and the forwarder hub ASF GLOBAL (CONFIRMED).
- There are 2,733,917 walks of 4 edges between the two sides. Nearly all go through hubs (ports, codes, months). A path through a hub is not evidence (CONFIRMED as program output).
- More rows of the same kind add more hub paths. They do not add the missing identifier (LIKELY).
- One new kind of record can move the estimate a lot: the Census November file (2027-01-07). It has no names. Thus it can make the guess very probable or improbable. It cannot prove it.

## 1. Best probability now

Rule: posterior odds = prior odds x product of likelihood ratios (LR). Facts from the same source count one time.

Start: the sample record alone (India air row, "ANDYMARK/FIRST CUSTOMSIED", rugby ball) gives $P(A) \approx 0.30$. This number depends mainly on a guessed value: the chance that FIRST picks a type it sampled.

Container (Norfolk bill CMDUCEI0349988). Let $b$ = P(the Norfolk lot is a BIOCORE lot | A).

| Source group (counted once) | LR for $b$ |
|---|---|
| Start value $b_0$ | 0.40 |
| ASF link and Solitaire consolidator (one fact, not two) | 1.5 |
| India September price, rest at about Rs. 561 (uses a guessed base) | 1.3 |
| Named-buyer structure (bias corrected) and timing | 1.2 |

$$\text{odds}(b) = \tfrac{0.40}{0.60} \times 1.5 \times 1.3 \times 1.2 = 1.56,\quad b \approx 0.61,\quad LR_{\text{container}} = \tfrac{1}{1-b} \approx 2.6$$

Other groups for A: FIRST design signals 0.8; logo and seed theme 1.3; light shipping price 1.1; NH air lot of May 2026 1.1; no competing lot in the scans 1.1; ALGAE inflatable trouble 0.85. Product about 1.18.

$$\text{odds}(A) = \tfrac{0.30}{0.70} \times 2.56 \times 1.18 \approx 1.29 \;\Rightarrow\; P(A) \approx 0.56$$

$$P(B) = P(A)\, b \times 0.9 + (1-P(A)) \times 0.02 \approx 0.32$$

(0.9 = share of a BIOCORE lot that is AndyMark's and not FIRST's own lot.)

| Statement | Best | Honest band |
|---|---|---|
| A: the BIOCORE piece is a rugby-shape inflatable ball from SSI | **56%** | 26 to 85% (low and high inputs); 35 to 70% most likely |
| B: the Norfolk container is AndyMark's | **32%** | 11 to 62%; 20 to 50% most likely |

- Without the container, A is about 34%. This agrees with the sample record alone (about 30%). Thus A and B now agree with each other.
- FINDINGS gives A 56% and B 50%. Those two do not agree. B = 50% needs $P(B \mid A) \approx 0.85$. Then A without the container would be about 16%. That is below the 30% from the sample record alone (LIKELY, arithmetic).

## 2. Highest and lowest probability before kickoff with free data

| Case | P(A) | Free record that causes it | Chance of this case |
|---|---|---|---|
| Highest | about 95 to 97% | Census November 10-digit file (2027-01-07): an India ball line (9506.62, 9506.69 or toy 9503) with unlading Norfolk, 8,000 pieces or more, more than $3.5 each, and an Indiana or New Hampshire state row with the same value. B then goes to about 80 to 85% (NH can be FIRST's own lot). | about 30% (the match across 2 files is hard; GUESS) |
| No change | about 55% | Census shows no clean Norfolk line, or the entry is in December (file 2027-02-04, after kickoff). | about 35 to 40% |
| Lowest without kit data | about 20% | Census shows a lot-size India line at Norfolk in another state, and no India ball row for Indiana or New Hampshire. | about 25 to 30% |
| Lowest | about 5 to 6% | The case above plus a kit count of 10 or more (FIRST kickoff box post about 2027-01-05, if it gives a count or a weight that implies one). | about 3 to 5% |

Smaller free signals before kickoff: India statistics for October 2026 (about mid December; a second large high-value month is a small plus); the twice-daily polls of the ASF GLOBAL and Solitaire pages (a second SSI lot is a plus). Neither can reach 90% or 10% alone.

No free record can reach 100% or 0% before kickoff. The kickoff itself (2027-01-09) gives the answer.

## 3. Free source classes that are still not read

Source: inventory of 116 classes (READ 57, BLOCKED 33, NOT PUBLISHED YET 13, NEEDS A PERSON 11, NOT TRIED 2). CONFIRMED as a count.

Not published yet:
- US Census 10-digit file and state file for November 2026 (2027-01-07); December (2027-02-04).
- ImportDoor rows for November arrivals (about 2027-01-11, after kickoff; a free account is a person step).
- India statistics for October 2026 (about mid December).
- Reseller-country import data (data ends 2026-09-30 or earlier).
- FIRST kickoff box post (about 2027-01-05), kit checklists, game manual, Team Update 00, official CAD, AndyMark spec tab (2027-01-09).
- FIRST file store known addresses (HEAD polls from 2026-12-28); ZIP file name lists; tracking screenshots of teams; other vendors; event documents.

Needs a person:
- ICEGATE: Manifest Details with site INMUN1, event SDM, bill CEI0349988; and the control tests (section 0.16).
- CMA CGM tracking by bill CEI0349988 (final place of delivery).
- CBP FOIA Request D (reply before kickoff less than 10%).
- ImportYeti, Panjiva, ImportInfo (accounts or paid pages).
- DGFT IEC lookup and trademark registers of India, Taiwan, China (captcha forms).
- Taiwan customs statistics GA30; ONE tracking of the Sporting King bill; Wayback copies.

Blocked (refused, login, robots.txt, or on the do-not-try list):
- ImportKey hidden views and API (robots.txt); ImportGenius, Trademo, 52wmb, Flexport Atlas, PortExaminer search, cargofax and others.
- India export row sites (Volza, Seair, Eximpedia, Zauba and others): refuse scripts.
- US manifest bulk files (no free 2026 copy); air manifests; courier entries.
- Census API and USA Trade Online (key or login); UN Comtrade.
- Port, rail and truck tracking (login); CBP rulings (403).
- CPSC SaferProducts, WIPO, Indiana UCC, PACER and CourtListener.
- Chief Delphi search, Reddit, Discord, X and Bluesky, maker social posts, 3D model sites.
- archive.today, Common Crawl, search engine caches.
- AndyMark checkout quotes (forbidden). AndyMark robots.txt disallows ClaudeBot, anthropic-ai and Claude-Web in a "training crawlers" block; the "*" block allows all (CONFIRMED).

Not tried on purpose: USTR 301 portal (no value); FIRST blob container listing (would read files before FIRST publishes them).

## 4. The single missing field

**The buyer of the Norfolk lot**: the consignee on India shipping bill 6932765 of 2026-09-17, which is the same as the notify party or house-bill consignee of master bill CMDUCEI0349988.

Why no free page holds it:
- US side: the master bill names only the forwarder ASF GLOBAL as consignee (CONFIRMED). AndyMark has manifest confidentiality since 2026-02 (CONFIRMED, section 4). House bills are hidden. CBP has no public manifest search (CONFIRMED, section 0.16).
- India side: India export rows with buyer names are only on paid sites that refuse scripts. The free ImportKey India pages end at 2026-02-28 (CONFIRMED). ICEGATE public functions show no buyer field and gave "No Record" (CONFIRMED, section 0.16).
- Statistics (Census, India DGCI&S) have counts and values but no names (CONFIRMED).

Thus a correlation of free data can only give a probability. A name is needed for a proof, and no free page has the name before kickoff.

## Probability split for the piece (GUESS)

| Piece | % |
|---|---|
| Rugby-shape inflatable ball from SSI | 56 |
| Round inflatable ball from another maker | 12 |
| Foam oval or seed | 10 |
| Rigid plastic | 7 |
| Fabric or bean bag | 4 |
| Other | 11 |

## New facts of round 33 (only claims the skeptics did not refute)

- The Norfolk identifiers (IEC ABDCS2600K, invoice SSI/26-27/EX5464, PO T32636, shipping bill 6932765, container FSCU8311034) are on no other saved row. CONFIRMED.
- The invoice prefix "SSI/" is also used by Simon Sports Industries (Pakistan), for example SSI/5608/2020 on CMDUAKI0280527. CONFIRMED.
- PO form letter plus 5 digits is on 7 POs on 6 saved bills (Nasco E77966; Icon Elite P00314, P00315, P00427; Battle Sports B12690; Just Candy P21551; and T32636). It is not rare. CONFIRMED.
- The Norfolk text is Solitaire's standard template for CMA CGM bills from Mundra. CONFIRMED.
- A second Solitaire lot went Mundra to Norfolk on CMA CGM, freight collect, to ASF GLOBAL LLC (CMDUEID1008277, yarn, 2026-12-03). The route is routine. CONFIRMED.
- Named SSI buyers used Mundra too: American Soccer Co on 2024-05-09 (MEDUE7917754) and DMC Licensing (610 cartons, November 2024). Mundra is not a sign of AndyMark. CONFIRMED.
- ASFN appears in the text of 25 distinct bills of 5 ASF origin agents. It is ASF's habit. CONFIRMED.
- In the Panjiva copy, ASF GLOBAL LLC is the "Carrier Name" (NVOCC) on AndyMark house bill ASFNIFS2511032. CONFIRMED.
- Rhino's named sea lots from SSI (6 or more, 2024 to 2026) use CMA CGM, ONE and Hapag-Lloyd, Nhava Sheva to New York or Newark. CONFIRMED.
- The US Rugby Foundation gives up to about 2,000 balls a year. CONFIRMED (snippets).
- Gilbert replaced Rhino as the Major League Rugby ball on 2024-01-30. CONFIRMED (snippets).
- SSI writes "CUSTOMISED" for a client-branded ball ("RUGBY BALL SCRANTON CUSTOMISED ALUMNICYCLONE SIZE 5", Rhino, 2025-03-28). CONFIRMED text; the meaning "client print" is LIKELY.
- AndyMark's FUEL page: "They are yellow and marked with the FIRST Logo and the AndyMark Logo." CONFIRMED.
- The maker's catalog (946 products) has no robotics, AndyMark or FIRST Robotics product. CONFIRMED.
- The BIOCORE style guide PDF (Keynote, 2026-05-11) has only logo rules and colours. CONFIRMED.
- WPILib commit #9590 changed the field coordinate system to the 2027 standard on 2026-11-07. CONFIRMED.
- Manifold has 0 markets for BIOCORE. CONFIRMED.
- shipments.jsonl has 10,031 lines now; suppliers.json has 6,731 companies. CONFIRMED (local count).

## Corrections to FINDINGS.md

1. Header line and sections 0.25 to 0.31: "A 56%, B 50%" do not agree with each other. Use A about 56% and B about 32% (or a pair with higher A; A and B must move together).
2. Section 0.1: "PO T32636 agrees with no known format" is out of date. The form letter plus 5 digits is on 6 other saved bills.
3. Section 0 row 5 and 0.1: "the maker's other US buyers use the port Nhava Sheva" is too strong. American Soccer Co and DMC Licensing used Mundra.
4. Section 0.15: "rest about 32,000 balls at about Rs. 561" depends on a guessed base of 7,000 balls. It is GUESS, not a confirmed number.
5. Section 0.25: "shipments.jsonl has 3,806 lines" is out of date (10,031 lines now).
6. Section 0.10: "a buyer near Omaha" via the Minneapolis district: Minneapolis itself is about 370 miles from Omaha. Only the Census district joins them.
7. Section 0 row 1: 7708508 is in the BOL column of an India air record. "Shipping bill" is LIKELY, not CONFIRMED.
8. The task text of this round said 55%, 3,200 rows and 6,517 companies. These are out of date.

## Next steps for scripts

- Keep the twice-daily polls of the ASF GLOBAL and Solitaire pages (look for a second SSI lot).
- `india_stats.py`: read October 2026 when it comes (about mid December).
- `census_detail.py` and `census_watch.py` on 2027-01-07: match the Norfolk India line to the Indiana and New Hampshire state rows by value. Treat "other state, no IN/NH India row" as a strong minus (LR about 0.2).
- Watch the FIRST kickoff box post (about 2027-01-05) for a box weight or count.
- Decide about andymark.com polls: its robots.txt disallows Anthropic crawler names in a training block.
- Stop name rounds and graph rounds: they cannot add the missing field.

## Steps for a person

1. ICEGATE Manifest Details: site INMUN1, event SDM, bill CEI0349988, then CMDUCEI0349988, then event SCX. Write down gross weight and packages.
2. CMA CGM tracking of bill CEI0349988: final place of delivery (Indiana or not).
3. Optional: an India export data site, exporter SSI, shipping bill 6932765: the buyer name. This is the only free-or-cheap route to a proof, and it may need an account.
4. On 2027-01-07: check the Census result of the scripts.
