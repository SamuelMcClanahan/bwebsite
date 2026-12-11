# Census watch: hidden imports in US trade statistics

Made (UTC): 2026-12-11 22:24

Data: US Census Bureau, State Imports by HS6, months 202501 to 202610. The next file (202611) comes approximately 5 weeks after the end of that month.

Manifest confidentiality hides names on bills of lading. It does not hide these totals.

## Reading rule for the November 2026 file

**November 2026 file: not published yet**

The rule is from round 47 (judge and critic). All values are GUESS. A = the piece is the rugby-shape ball of Sporting Syndicate International (present value 0.76). B = the Norfolk container of 2026-11-09 is AndyMark's (present value 0.64). The present values are from FINDINGS.md, first paragraph, after round 47. Apply the rule one time. If A or B changed before, use the likelihood ratio and not the new values.

| Outcome | What the file shows | Chance of this outcome | Likelihood ratio for B | New B | New A |
|---|---|---|---|---|---|
| N1 | a key line (India ball line, unlading Norfolk, the weight of the lot) and an Indiana India ball row by sea that agrees with it | 0.39 | 7.12 | 0.93 | 0.95 |
| N1f | a key line and a New Hampshire India ball row by sea that agrees with it (no Indiana row) | 0.01 | 0.29 | 0.34 | 0.96 |
| N2 | a key line, and a row of a different state (for example Illinois) agrees with it | 0.24 | 0.18 | 0.24 | 0.49 |
| N3 | a key line, and no single state row agrees with it | 0.05 | 0.33 | 0.36 | 0.57 |
| N4a | no key line, but an Indiana India ball row of 2,000 kg or more by sea, or an Indiana toy row that is 6,500 kg or more above its median | 0.12 | 3.12 | 0.85 | 0.90 |
| N4b | no key line and no Indiana jump | 0.20 | 0.59 | 0.51 | 0.67 |
| N0 | the file is not published before kickoff, or the control fails | | 1 | 0.64 (no change) | 0.76 (no change) |

- Key line: an India ball line (code 9506.62 or 9506.69) with unlading Norfolk and the weight of the lot by sea. The entry district can be any district. The lot has 681 cartons and a gross weight of 7,831.5 kg (container FSCU8311034). Strong key: one line with 6,890 to 8,223 kg (the gross weight minus 12% for a broker who declares the net weight, to the gross weight plus 5%). Weak key: one line with 6,657 to 8,600 kg that is not in the strong window.
- Split key (weak): 2 or 3 Norfolk ball lines that are not a key alone and have 6,890 to 8,223 kg together (one lot in 2 or 3 codes or entry districts).
- Merged key (weak): a line with code 9506624080 and 10,590 to 13,523 kg by sea. It is a key in 2 cases: its price is above the regular price (2.34 to 3.16 USD for each piece), or it has less than 0.33 kg by sea for each piece. The lot can be inside the line of the regular importer: the line minus a regular lot of 3,700 to 5,300 kg is in the window. By the price: a line that holds a lot of normal mass (approximately 5.5 USD for each piece, GUESS) and a regular lot has approximately 4.0 to 4.7 USD for each piece. Thus a line with a lot of normal mass inside has a price above 3.16 USD for each piece. A line with a price above 3.16 USD and below 4.00 USD can be 2 or 3 regular lots at a higher price: read such a line by hand. By the weight for each piece: the regular importer has 0.35 to 0.46 kg for each piece, also with 2 or 3 lots in one line. A light lot of approximately 30,000 to 34,000 pieces and a regular lot in one line give approximately 0.26 to 0.32 kg for each piece. The price does not show such a line: the line can have the regular price or less. Thus the script takes a line of this weight with less than 0.33 kg for each piece as a merged key at any price. Read such a line by hand. Limit: a light lot of fewer than approximately 28,300 pieces has less than 41.5 balls for each carton. With a heavy regular lot in the same line, the line can have 0.33 kg or more for each piece. Then the line is not a key, and only an Indiana state row shows the lot (outcome N4a). In each other case a line of this weight is not a key. A price of 3.16 USD or less with 0.33 kg or more for each piece most likely means 2 or 3 regular lots. Only a state row can confirm a merged key. Without a state row it does not give N3.
- Ball weight: each line of a key has 0.20 to 0.8 kg for each piece (sea weight). A light custom ball with 44 to 50 balls for each carton has approximately 0.23 to 0.26 kg gross for each piece. With 38 to 50 balls for each carton it has 0.23 to 0.30 kg. The limit of 0.20 kg is a tolerance. A line with the gross weight of the lot and less than 0.23 kg for each piece has more than 50 balls for each carton. A light ball with a net weight declaration can have 0.19 to 0.20 kg for each piece. Such a line is not a key: the evidence line tells a person to read it. A line with no pieces or no sea weight is not a key.
- Price filter: a line with code 9506624080 is a strong key, a weak single key or a part of a split key only if it has 4.00 USD or more for each piece. Exception 1, the light line: a line with this code below 4.00 USD and with less than 0.30 kg by sea for each piece. It is not the regular importer. With 6,657 to 8,600 kg it is a weak single key, also in the strong window (a light ball at a low price). Below 6,657 kg it can be a part of a split key. Exception 2, the merged key: its price can be below 4.00 USD (see the bullet for the merged key). A line with a different code is a key at any price. Why: a regular importer (Champro type) uses the same path (unlading Norfolk, entry Chicago). It has code 9506624080, 2.34 to 3.16 USD and 0.35 to 0.46 kg for each piece. Its state row is Illinois. Its lines have 3,700 to 5,300 kg. It had full containers of 7,797 kg, 8,071 kg and 8,404 kg before (entry Chicago, unlading New York). A ball of normal mass of the lot has approximately 5.5 USD for each piece (GUESS): the price separates the two. A light custom ball can have a low price: then the weight for each piece separates the two. The limit of the script is 0.30 kg for each piece. A Champro-type line with the weight of the lot is not a key (the chance of such a line in a month is approximately 0.12, GUESS).
- Pieces divided by 681 cartons gives the balls for each carton. Expected: 21 to 50. 21 to 28 means a ball of normal mass (approximately 16,500 balls). 38 to 50 means a light custom ball (approximately 26,000 to 34,000 balls). Value divided by pieces gives the price for each ball. FINDINGS.md section 0.48 gives 44 to 50 for the light ball (approximately 30,000 to 34,000 balls). The script starts at 38, because 38 balls for each carton give 0.30 kg gross for each piece. A value between 28 and 38 is between the 2 cases: read the weight for each piece. A line of code 9506624080 below 4.00 USD with 38 to 42 balls for each carton can have 0.30 kg or more for each piece. Then the script reads it as the regular importer. Read such a line by hand if an Indiana row equals it.
- The state row decides. An Indiana row gives N1, a New Hampshire row gives N1f, a row of a different state gives N2. A state row (India, code 9506.62 or 9506.69, by sea) agrees with a key if the row equals the line, or a sum of 2 to 4 lines with this line. If the row equals no line and no sum, it agrees if the sea kg are within 20% of the key (for a merged key: of the part above a regular lot). A row that equals a different line does not agree. For a split key, the lines that agree with the rows of one state must have 80% or more of the weight of the key.
- A row that equals a line of the key by value decides: then a row of a different state that agrees by weight only (within 20%) does not count. One lot goes to one state. If a line of a split key equals a row of one state by value, and a row of a different state agrees with the key or equals a different line of it, the lines are not one lot and the key does not count (Indiana with New Hampshire is the exception). A regular importer at its usual price (for example the small Norfolk line of Net World Sports) is not a part of a split key. A row with no known state (XX) does not count as a row of a different state.
- Illinois: the Illinois row of code 9506.62 normally holds the regular lot. The script subtracts the Champro-type lines of the month (code 9506624080, entry Chicago) from this row before the 20% test. It does not subtract them from the Illinois row of code 9506.69.
- The entry district alone does not decide. Entry 39 (Chicago) is neutral: the regular importer uses it too. Entry 41 (Cleveland, with Indianapolis) points to Indiana (an Indiana India ball lot of 2025-12 had entry 41). This is information only.
- N4a: no key line, but an Indiana India ball row of 2,000 kg or more by sea, or an Indiana toy row (code 9503.00) by sea that is 6,500 kg or more above the median of the earlier months. Then the lot can have a different code, a different port of unlading in the data, or a different weight. A New Hampshire row alone does not give N4a.
- If the all-states store does not have the month, the script cannot see a row of a different state. Then a key line with no Indiana and no New Hampshire row shows as N3, and the outcome can be N2.
- Control: the Savi lot that arrived at Savannah on 2026-11-19 (14,510 pieces) must show as an India 9506.62 line at Savannah. If it is missing, read the file as N0. The script counts the football code 9506624040 only: 10,000 pieces or more. The earlier Savi lots have this code (11,130 to 18,782 pieces in 4 stored months).
- Net World Sports (Ohio) had a lot at Norfolk on 2026-11-07. A small Norfolk line or an Ohio row from it is a regular importer. It is not the lot.
- Toy lines (code 9503) are never a key. They are information only.
- The Census weight equals the gross weight of the bill for the FUEL lot (1 case). A broker can declare net weight: then the line is near 7,100 to 7,200 kg.
- The chance that the lot is in the November file, if B is true: 0.85 (0.75 to 0.95).
- The lot can be in the December file if the entry date was late. When the December file is in the store, this section shows the result for it too.

### Old rule (round 39, replaced in round 47)

Information only. Do not use these values. The old rule looked for a lot line of 8,000 pieces or more. The table has the start values of round 39 (A 0.56, B 0.32). The old rule gives no pattern: there is no result for the November 2026 file.

| Outcome | What the file shows | Likelihood ratio for B | New B | New A |
|---|---|---|---|---|
| O1 | an India ball lot line with unlading Norfolk, and an Indiana or New Hampshire India row by sea that agrees with it | 10.4 (7.4 to 11.6) | 0.83 | 0.94 |
| O1b | an Indiana or New Hampshire India ball row by sea, and no Norfolk lot line | 1.1 (0.7 to 1.4) | 0.34 | 0.94 |
| O2 | a Norfolk lot line, and no Indiana or New Hampshire row (a strong minus, not a refutation) | 0.25 (0.15 to 0.49) | 0.10 | 0.35 |
| O3 | no lot line, or only lines at the level of the regular importers | 0.93 (0.74 to 1.07) | 0.31 | 0.49 |
| O0 | the file is not published before kickoff, or the control fails | 1 | 0.32 (no change) | 0.56 (no change) |

## Export test (state export file)

**November 2026 export file: not published yet**

Source: US Census Bureau, State Exports by HS6 (state of origin, product code, country of destination), file `STHS6M2611.ZIP`. Publication: 2027-01-07. Before that date the answer HTTP 404 is the normal state.

The rule is from round 40 (judge), FINDINGS.md section 0.41. All values are GUESS. A = the piece is the rugby-shape ball of Sporting Syndicate International. B = the Norfolk container of 2026-11-09 is AndyMark's. The table of section 0.41 starts from A = 0.56 and B = 0.32. The present estimates are A = 0.76 and B = 0.64 (first paragraph of FINDINGS.md, after round 47).

| Outcome | What the file shows | Likelihood ratio for A | New A, new B from the present estimates (0.76, 0.64) | New A, new B from the table values (0.56, 0.32) |
|---|---|---|---|---|
| E1 | a new New Hampshire or Indiana row of code 950662 (not 950669), 150 kg or more, to a country with a kickoff site (Australia, Israel, Turkey, South Korea, Taiwan, China or Brazil) | 1.2 (1.1 to 1.3) | 0.79, 0.67 | 0.60, 0.34 |
| E2 | New Hampshire code 950300 (toys) to Australia with 1,000 kg or more, and no E1 row | 0.7 | 0.69, 0.58 | 0.47, 0.27 |
| E3 | neither | 1.0 | 0.76, 0.64 | 0.56, 0.32 |

- Apply this test after the box rule and the import rule. Do not multiply it with the import rule if the two show the same lot.
- If A or B changed before (for example by the box rule), use the likelihood ratio and not the new values of the table.
- The export evidence is about the type of the piece. Thus B moves by the same factor as A.
- Code 950669 is information only. It gives no alert. Indiana has 950669 rows to 5 of the 7 countries in 2026.
- A row is new if the earlier months of the same year have no value and no weight (year-to-date columns of the file).
- Weight = air kg plus vessel kg. Canada and Mexico are not in the rule: most of their rows go by land and have no weight.
- The test can miss. In the 2024 season (an inflatable ball) no such New Hampshire row came.

Months in the export store: 202511, 202512, 202610. Months that are not in the store: 202601, 202602, 202603, 202604, 202605, 202606, 202607, 202608, 202609. The year-to-date columns of the newest file give the sum of the months that are not in the store.

Baseline from the stored months (information only):

| Month | New Hampshire 950300 to Australia, kg | The same line, kg in the year to date | Rows of code 950662 to a country with a kickoff site | Outcome if the rule is applied to this month |
|---|---|---|---|---|
| 2025-11 | 535 | 935 | none | E3 |
| 2025-12 | 369 | 1,304 | none | E3 |
| 2026-10 | 272 | 2,527 | none | E3 |

## 1. Control lines: product code 950300 (toys) from Taiwan

The 2026 FUEL ball used this code. A new weight of some thousand kg here is a new lot of a toy-class piece.

| State | 25-09 | 25-10 | 25-11 | 25-12 | 26-01 | 26-02 | 26-03 | 26-04 | 26-05 | 26-06 | 26-07 | 26-08 | 26-09 | 26-10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Indiana (AndyMark), sea kg | 204 | 1,185 | 23,517 | 5,145 | 22,547 | 21,548 | 11,477 | 1,074 | 0 | 5,452 | 915 | 0 | 0 | 0 |
| Indiana (AndyMark), air USD | 0 | 33,028 | 22,927 | 61,682 | 26,884 | 7,339 | 9,089 | 4,608 | 0 | 0 | 0 | 28,546 | 0 | 12,064 |
| New Hampshire (FIRST), sea kg | 0 | 0 | 19,308 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| New Hampshire (FIRST), air USD | 0 | 0 | 4,630 | 0 | 0 | 0 | 8,501 | 0 | 0 | 0 | 0 | 0 | 7,568 | 2,508 |

## 1b. Lead lines: balls from India (codes 950662 inflatable balls, 950669 other balls)

An Indian maker (Sporting Syndicate International) sent a rugby ball marked ANDYMARK/FIRST to AndyMark by air on 2025-12-09. A container of its rugby balls (681 cartons) came to AndyMark's forwarder at Norfolk on 2026-11-09. That container must show here in the November or December 2026 month, for Indiana or New Hampshire. Round 20: a lot with AndyMark's name on the bill can be counted under New Hampshire (the Boston FUEL lot of November 2025 was). Read the two states. The district of entry is not a proof: approximately 70% of the India value that is unladed at Norfolk is entered at Norfolk. The state line decides.

| Line | 25-09 | 25-10 | 25-11 | 25-12 | 26-01 | 26-02 | 26-03 | 26-04 | 26-05 | 26-06 | 26-07 | 26-08 | 26-09 | 26-10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| IN from India 950662, sea kg | 0 | 0 | 0 | 1,954 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| IN from India 950662, all modes USD | 0 | 0 | 0 | 9,251 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| IN from India 950669, sea kg | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| IN from India 950669, all modes USD | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9,300 | 0 | 0 | 0 | 0 |
| NH from India 950662, sea kg | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| NH from India 950662, all modes USD | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 11,487 | 0 | 0 | 0 | 0 | 0 |
| NH from India 950669, sea kg | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| NH from India 950669, all modes USD | 0 | 0 | 0 | 0 | 0 | 0 | 7,240 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## 1c. Ohio lines: buyers that are alternatives to AndyMark

Net World Sports (London, Ohio) brings rugby balls from India (maker Wintex) through Norfolk in its own name. Sports Imports (Columbus area, Ohio) is the probable buyer of the Sporting King lot of 2026-11-18 from Taiwan (nets, code group 5608; sports goods). Reading for the November 2026 file: if the India ball weight at Norfolk shows here and not under Indiana or New Hampshire, the Norfolk container (681 cartons) belongs to an Ohio buyer and not to AndyMark. The Ohio line for sports goods from Taiwan (950699) has approximately 2,000 to 58,000 kg in each month, thus a lot of 12,659 kg (the Sporting King lot) is usual there: the line agrees with an Ohio buyer, but it cannot prove one. Months with Ohio data: 202501 to 202610.

| Line | 25-09 | 25-10 | 25-11 | 25-12 | 26-01 | 26-02 | 26-03 | 26-04 | 26-05 | 26-06 | 26-07 | 26-08 | 26-09 | 26-10 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OH from India 950662, sea kg | 0 | 0 | 0 | 562 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| OH from India 950662, all modes USD | 0 | 0 | 0 | 7,430 | 0 | 0 | 0 | 0 | 0 | 0 | 2,493 | 3,950 | 0 | 0 |
| OH from India 950669, sea kg | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| OH from India 950669, all modes USD | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2,047 | 0 |
| OH from Pakistan 950662, sea kg | 5,347 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 12,542 | 377 | 0 | 0 |
| OH from Pakistan 950662, all modes USD | 43,455 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10,452 | 7,727 | 59,183 | 3,885 | 0 | 0 |
| OH from Taiwan 560819, sea kg | 0 | 164 | 0 | 0 | 0 | 180 | 0 | 0 | 1,205 | 124 | 0 | 883 | 0 | 0 |
| OH from Taiwan 560819, all modes USD | 0 | 3,136 | 0 | 0 | 0 | 2,744 | 0 | 0 | 12,740 | 1,455 | 0 | 8,134 | 0 | 0 |
| OH from Taiwan 950699, sea kg | 1,510 | 17,455 | 2,206 | 23,941 | 21,333 | 38,860 | 3,958 | 2,013 | 19,605 | 58,550 | 16,647 | 17,168 | 20,796 | 20,257 |
| OH from Taiwan 950699, all modes USD | 130,832 | 407,168 | 178,108 | 446,131 | 242,242 | 642,390 | 101,440 | 93,440 | 80,460 | 502,214 | 383,798 | 324,106 | 104,572 | 152,165 |
| OH from Taiwan 950669, sea kg | 0 | 839 | 0 | 0 | 0 | 0 | 316 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| OH from Taiwan 950669, all modes USD | 0 | 6,661 | 0 | 0 | 0 | 0 | 2,182 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| OH from Taiwan 950300, sea kg | 13,507 | 5,417 | 17,228 | 270 | 1,343 | 35,831 | 26,568 | 7,353 | 13,913 | 38,588 | 13,291 | 20,365 | 47,528 | 10,317 |
| OH from Taiwan 950300, all modes USD | 201,268 | 133,463 | 525,505 | 44,650 | 40,517 | 151,686 | 541,867 | 64,443 | 59,709 | 155,959 | 97,747 | 110,799 | 122,111 | 108,638 |

## 1d. India ball rows of all states, and the absolute alert for Indiana and New Hampshire

Alert rule from November 2026: an India row of Indiana or New Hampshire with code 950662 or 950669 and 2,000 kg or more by sea. For code 950300 (toys): the median of the earlier months plus 4,000 kg, or more. The rule has no factor of an old maximum.

No alert (no month from November 2026 is in the store, or no row is above the limit).

Flag from November 2026 (round 47): an Illinois or Wisconsin India ball row by sea that is 6,000 to 8,600 kg above the regular level. The regular level of the Illinois row of code 950662 is the weight of the Champro-type 10-digit lines of the month (code 9506624080, entry Chicago). If the 10-digit file is not in the store, and for the Illinois row of code 950669 and for Wisconsin, it is the median of the same state and code in the earlier stored months.

No flag (the all-states store does not have a month from November 2026, or no row is in this range).

India rows of all states with a ball code and 1,000 kg or more by sea. Months in this store: 202609 to 202610. With these rows the reading rule can name the state of a lot that is not Indiana's or New Hampshire's.

| Month | State | Code | kg by sea | USD by sea | USD all modes |
|---|---|---|---|---|---|
| 2026-09 | IL | 950662 | 5,209 | 36,300 | 36,300 |
| 2026-09 | MN | 950662 | 3,681 | 40,913 | 40,913 |
| 2026-09 | NC | 950662 | 1,880 | 5,927 | 5,927 |
| 2026-09 | MN | 950669 | 1,612 | 18,143 | 20,568 |
| 2026-09 | MA | 950662 | 1,479 | 13,615 | 13,615 |
| 2026-10 | MN | 950662 | 2,832 | 29,898 | 29,898 |
| 2026-10 | WA | 950662 | 2,713 | 15,429 | 15,429 |
| 2026-10 | TN | 950669 | 1,447 | 18,436 | 18,436 |
| 2026-10 | MN | 950669 | 1,018 | 10,744 | 10,744 |

Omaha truck area (FINDINGS.md section 0.43): India rows of Nebraska, Iowa and South Dakota with a ball code, and Nebraska rows with code 950300 (toys), for months from November 2026. These 3 states had no India ball row in 33 months. A ball row of 2,000 kg or more by sea here is evidence that the Norfolk container went to a buyer near Omaha, and not to AndyMark (B goes down). A Nebraska toy row is information only: Nebraska imports India toys in container lots. A Minnesota row is information only: one Minnesota importer brings India balls each month.

No such row (no month from November 2026 is in the store, or the 3 states have no row).

## 2. Lines that are new from 2026-07

Rule for sea freight: 1,500 kg or more in one month, and 4 times the best earlier month or more. Rule for air freight: 2,000 USD or more, 4 times the best earlier month, and a product code that agrees with a game piece. The score is a correlation. It is not a proof. Other importers in the same state can cause a line.

| Score | State | Origin | Code | Product class | Month | Mode | kg | USD | Largest sea kg in a month before 2026-07 | Why |
|---|---|---|---|---|---|---|---|---|---|---|
| 80 | NH | Taiwan | 630640 | tents and pneumatic (air) mattresses | 2026-10 | sea | 7,535 | 186,919 | 0 | origin Taiwan, as in 2026; product code agrees with a light game piece; New Hampshire is a small state: few other importers; value 24.8 USD per kg (FUEL: 8.7) |
| 80 | NH | Taiwan | 950699 | sport and game equipment, balls | 2026-07 | sea | 2,588 | 19,350 | 164 | origin Taiwan, as in 2026; product code agrees with a light game piece; New Hampshire is a small state: few other importers; value 7.5 USD per kg (FUEL: 8.7) |
| 80 | NH | Taiwan | 940399 | furniture | 2026-08 | air | 21 | 2,037 | 0 | origin Taiwan, as in 2026; product code agrees with a light game piece; New Hampshire is a small state: few other importers; the line did not exist before |
| 70 | NH | South Korea | 950300 | toys (the 2026 FUEL ball used 9503.00) | 2026-08 | air | 175 | 2,299 | 0 | product code agrees with a light game piece; same product code as the 2026 FUEL ball; New Hampshire is a small state: few other importers; the line did not exist before |
| 70 | NH | Taiwan | 940389 | furniture | 2026-07 | air | 60 | 4,950 | 0 | origin Taiwan, as in 2026; product code agrees with a light game piece; New Hampshire is a small state: few other importers |
| 65 | IN | Taiwan | 630790 | other textile articles | 2026-10 | sea | 87,771 | 422,129 | 21,343 | origin Taiwan, as in 2026; product code agrees with a light game piece; value 4.8 USD per kg (FUEL: 8.7) |
| 65 | IN | Taiwan | 630493 | textile furnishing articles | 2026-10 | sea | 56,502 | 1,021,806 | 0 | origin Taiwan, as in 2026; product code agrees with a light game piece; value 18.1 USD per kg (FUEL: 8.7) |
| 65 | IN | Taiwan | 940389 | furniture | 2026-10 | sea | 20,804 | 221,476 | 101 | origin Taiwan, as in 2026; product code agrees with a light game piece; value 10.6 USD per kg (FUEL: 8.7) |
| 65 | IN | Taiwan | 630493 | textile furnishing articles | 2026-09 | sea | 14,420 | 199,145 | 0 | origin Taiwan, as in 2026; product code agrees with a light game piece; value 13.8 USD per kg (FUEL: 8.7) |
| 65 | IN | Taiwan | 940389 | furniture | 2026-09 | sea | 5,245 | 47,112 | 101 | origin Taiwan, as in 2026; product code agrees with a light game piece; value 9.0 USD per kg (FUEL: 8.7) |
| 65 | IN | Taiwan | 392610 | other plastic articles (includes inflatable articles) | 2026-08 | sea | 2,010 | 18,907 | 117 | origin Taiwan, as in 2026; product code agrees with a light game piece; value 9.4 USD per kg (FUEL: 8.7) |
| 65 | NH | Taiwan | 401012 |  | 2026-07 | sea | 1,860 | 9,799 | 0 | origin Taiwan, as in 2026; New Hampshire is a small state: few other importers; the line did not exist before; value 5.3 USD per kg (FUEL: 8.7) |
| 62 | NH | China | 482369 | other paper articles | 2026-10 | sea | 7,620 | 16,994 | 0 | origin China; product code agrees with a light game piece; New Hampshire is a small state: few other importers; the line did not exist before |
| 60 | NH | Cambodia | 420221 | bags and cases | 2026-08 | sea | 18,131 | 393,784 | 0 | product code agrees with a light game piece; New Hampshire is a small state: few other importers; the line did not exist before; value 21.7 USD per kg (FUEL: 8.7) |
| 60 | NH | Thailand | 392410 | plastic household articles | 2026-07 | sea | 12,108 | 49,751 | 0 | product code agrees with a light game piece; New Hampshire is a small state: few other importers; the line did not exist before; value 4.1 USD per kg (FUEL: 8.7) |
| 60 | NH | Cambodia | 940320 | furniture | 2026-08 | sea | 9,886 | 17,594 | 0 | product code agrees with a light game piece; New Hampshire is a small state: few other importers; the line did not exist before; weight is near a multiple of one FUEL container (4,935 kg) |
| 60 | NH | Pakistan | 392690 | other plastic articles (includes inflatable articles) | 2026-08 | sea | 4,854 | 25,078 | 0 | product code agrees with a light game piece; New Hampshire is a small state: few other importers; value 5.2 USD per kg (FUEL: 8.7); weight is near a multiple of one FUEL container (4,935 kg) |
| 57 | IN | China | 401694 | rubber articles (includes inflatable articles) | 2026-10 | sea | 7,754 | 36,424 | 0 | origin China; product code agrees with a light game piece; the line did not exist before; value 4.7 USD per kg (FUEL: 8.7) |
| 57 | IN | China | 401694 | rubber articles (includes inflatable articles) | 2026-09 | sea | 4,296 | 34,756 | 0 | origin China; product code agrees with a light game piece; the line did not exist before; value 8.1 USD per kg (FUEL: 8.7) |
| 55 | NH | Taiwan | 854460 |  | 2026-10 | sea | 7,868 | 122,734 | 0 | origin Taiwan, as in 2026; New Hampshire is a small state: few other importers; value 15.6 USD per kg (FUEL: 8.7) |
| 55 | IN | Taiwan | 392530 | plastic building articles | 2026-08 | other | 5,167 | 166,653 | 18,524 | value by other mode (not sea, not air): 57,998 USD; origin Taiwan, as in 2026; product code agrees with a light game piece |
| 55 | IN | Taiwan | 392590 | plastic building articles | 2026-09 | sea | 2,404 | 65,905 | 496 | origin Taiwan, as in 2026; product code agrees with a light game piece |
| 52 | NH | China | 670210 | artificial flowers, leaves and fruit | 2026-10 | sea | 16,368 | 20,027 | 2,752 | origin China; product code agrees with a light game piece; New Hampshire is a small state: few other importers |
| 52 | NH | China | 670210 | artificial flowers, leaves and fruit | 2026-08 | sea | 12,172 | 7,400 | 2,752 | origin China; product code agrees with a light game piece; New Hampshire is a small state: few other importers |
| 52 | NH | China | 950590 | festive and party articles | 2026-10 | sea | 12,066 | 22,100 | 1,909 | origin China; product code agrees with a light game piece; New Hampshire is a small state: few other importers |
| 52 | NH | China | 392640 | other plastic articles (includes inflatable articles) | 2026-08 | sea | 7,881 | 4,970 | 1,881 | origin China; product code agrees with a light game piece; New Hampshire is a small state: few other importers |
| 50 | IN | Taiwan | 291512 |  | 2026-07 | sea | 123,408 | 63,000 | 0 | origin Taiwan, as in 2026; the line did not exist before; weight is near a multiple of one FUEL container (4,935 kg) |
| 50 | IN | Taiwan | 851240 |  | 2026-08 | sea | 59,091 | 314,077 | 7,127 | origin Taiwan, as in 2026; value 5.3 USD per kg (FUEL: 8.7); weight is near a multiple of one FUEL container (4,935 kg) |
| 50 | NH | Pakistan | 611610 | gloves | 2026-10 | sea | 12,635 | 148,781 | 0 | product code agrees with a light game piece; New Hampshire is a small state: few other importers; value 11.8 USD per kg (FUEL: 8.7) |
| 50 | NH | Thailand | 392410 | plastic household articles | 2026-10 | sea | 10,563 | 17,647 | 0 | product code agrees with a light game piece; New Hampshire is a small state: few other importers; the line did not exist before |
| 50 | IN | Taiwan | 846261 |  | 2026-08 | sea | 8,213 | 51,300 | 0 | origin Taiwan, as in 2026; the line did not exist before; value 6.2 USD per kg (FUEL: 8.7) |
| 50 | IN | Taiwan | 481099 |  | 2026-09 | sea | 7,243 | 25,147 | 0 | origin Taiwan, as in 2026; the line did not exist before; value 3.5 USD per kg (FUEL: 8.7) |
| 50 | IN | Taiwan | 761290 |  | 2026-08 | sea | 5,592 | 58,911 | 0 | origin Taiwan, as in 2026; the line did not exist before; value 10.5 USD per kg (FUEL: 8.7) |
| 50 | NH | India | 482369 | other paper articles | 2026-10 | sea | 4,672 | 9,078 | 0 | product code agrees with a light game piece; New Hampshire is a small state: few other importers; the line did not exist before |
| 50 | IN | Taiwan | 843691 |  | 2026-10 | sea | 3,891 | 43,616 | 0 | origin Taiwan, as in 2026; the line did not exist before; value 11.2 USD per kg (FUEL: 8.7) |
| 50 | NH | Sri Lanka | 611691 | gloves | 2026-10 | air | 915 | 17,863 | 0 | product code agrees with a light game piece; New Hampshire is a small state: few other importers; the line did not exist before |
| 50 | NH | Thailand | 950440 | game articles | 2026-10 | air | 1,328 | 5,854 | 0 | product code agrees with a light game piece; New Hampshire is a small state: few other importers; the line did not exist before |
| 50 | NH | Cambodia | 420221 | bags and cases | 2026-07 | air | 249 | 9,740 | 0 | product code agrees with a light game piece; New Hampshire is a small state: few other importers; the line did not exist before |
| 50 | NH | Hong Kong | 392620 | other plastic articles (includes inflatable articles) | 2026-10 | air | 57 | 3,835 | 0 | product code agrees with a light game piece; New Hampshire is a small state: few other importers; the line did not exist before |
| 50 | NH | Japan | 392390 | plastic packing articles | 2026-07 | air | 1 | 8,500 | 0 | product code agrees with a light game piece; New Hampshire is a small state: few other importers; the line did not exist before |
| 47 | NH | China | 840290 |  | 2026-08 | sea | 81,998 | 555,606 | 0 | origin China; New Hampshire is a small state: few other importers; the line did not exist before; value 6.8 USD per kg (FUEL: 8.7) |
| 47 | NH | China | 853922 |  | 2026-09 | sea | 9,900 | 50,709 | 0 | origin China; New Hampshire is a small state: few other importers; value 5.1 USD per kg (FUEL: 8.7); weight is near a multiple of one FUEL container (4,935 kg) |
| 47 | NH | China | 620899 |  | 2026-08 | sea | 9,742 | 193,106 | 0 | origin China; New Hampshire is a small state: few other importers; value 19.8 USD per kg (FUEL: 8.7); weight is near a multiple of one FUEL container (4,935 kg) |
| 47 | NH | China | 140120 |  | 2026-10 | sea | 9,289 | 50,180 | 0 | origin China; New Hampshire is a small state: few other importers; the line did not exist before; value 5.4 USD per kg (FUEL: 8.7) |
| 47 | NH | China | 960500 |  | 2026-10 | sea | 5,341 | 33,446 | 0 | origin China; New Hampshire is a small state: few other importers; the line did not exist before; value 6.3 USD per kg (FUEL: 8.7) |
| 47 | NH | China | 580632 |  | 2026-09 | sea | 4,700 | 48,429 | 893 | origin China; New Hampshire is a small state: few other importers; value 10.3 USD per kg (FUEL: 8.7); weight is near a multiple of one FUEL container (4,935 kg) |
| 47 | NH | China | 630210 |  | 2026-09 | sea | 4,575 | 15,020 | 0 | origin China; New Hampshire is a small state: few other importers; the line did not exist before; value 3.3 USD per kg (FUEL: 8.7) |
| 47 | NH | China | 540771 |  | 2026-09 | sea | 2,794 | 34,517 | 0 | origin China; New Hampshire is a small state: few other importers; the line did not exist before; value 12.4 USD per kg (FUEL: 8.7) |
| 47 | NH | China | 841850 |  | 2026-07 | sea | 2,083 | 8,478 | 0 | origin China; New Hampshire is a small state: few other importers; the line did not exist before; value 4.1 USD per kg (FUEL: 8.7) |
| 47 | NH | China | 731021 |  | 2026-09 | sea | 1,914 | 8,456 | 0 | origin China; New Hampshire is a small state: few other importers; the line did not exist before; value 4.4 USD per kg (FUEL: 8.7) |
| 47 | NH | China | 630391 |  | 2026-09 | sea | 1,542 | 6,923 | 0 | origin China; New Hampshire is a small state: few other importers; the line did not exist before; value 4.5 USD per kg (FUEL: 8.7) |
| 45 | IN | India | 761691 | other aluminium articles | 2026-08 | sea | 25,300 | 117,521 | 0 | product code agrees with a light game piece; the line did not exist before; value 4.6 USD per kg (FUEL: 8.7) |
| 45 | IN | Thailand | 392490 | plastic household articles | 2026-10 | sea | 24,426 | 246,853 | 1,929 | product code agrees with a light game piece; value 10.1 USD per kg (FUEL: 8.7); weight is near a multiple of one FUEL container (4,935 kg) |
| 45 | IN | Philippines | 670210 | artificial flowers, leaves and fruit | 2026-08 | sea | 3,060 | 36,149 | 0 | product code agrees with a light game piece; the line did not exist before; value 11.8 USD per kg (FUEL: 8.7) |
| 45 | NH | Taiwan | 853400 |  | 2026-10 | sea | 2,322 | 2,123,869 | 0 | origin Taiwan, as in 2026; New Hampshire is a small state: few other importers |
| 45 | NH | Taiwan | 853400 |  | 2026-09 | sea | 1,740 | 2,310,977 | 0 | origin Taiwan, as in 2026; New Hampshire is a small state: few other importers |
| 42 | IN | China | 851440 |  | 2026-08 | sea | 9,785 | 156,491 | 0 | origin China; the line did not exist before; value 16.0 USD per kg (FUEL: 8.7); weight is near a multiple of one FUEL container (4,935 kg) |
| 42 | IN | China | 820830 |  | 2026-07 | sea | 4,748 | 38,168 | 0 | origin China; the line did not exist before; value 8.0 USD per kg (FUEL: 8.7); weight is near a multiple of one FUEL container (4,935 kg) |
| 40 | IN | Taiwan | 850440 |  | 2026-10 | sea | 126,186 | 2,119,575 | 28,370 | origin Taiwan, as in 2026; value 16.8 USD per kg (FUEL: 8.7) |
| 40 | IN | Taiwan | 960910 |  | 2026-07 | sea | 42,846 | 135,855 | 9,312 | origin Taiwan, as in 2026; value 3.2 USD per kg (FUEL: 8.7) |

Lines found: 629. The table shows the 60 with the highest score.

## 3. Lines that were examined and are not the piece

| State | Origin | Code | Month | USD | Result |
|---|---|---|---|---|---|
| IN | Taiwan | 950669 | 2026-08 | 98,112 | examined in round 20: a repeated product of one Indiana importer (July 2026: 1,680 pieces, August 2026: 6,720 pieces, 14.60 USD each, code 9506696020 = balls that are not inflatable). Not the piece (2%, GUESS) |
| IN | India | 950619 | 2026-08 | 16,436 | examined in round 20: 132 units of approximately 121 kg each (code 9506198080, snow-ski equipment class). Not a ball |

