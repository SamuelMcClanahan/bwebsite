# Census detail watch (10-digit import file)

Written: 2026-12-11 10:26 UTC. Months in the store: 202506 to 202610.

One line is one 10-digit code, one country, one district of entry and one district of unlading. "Entries" is the number of customs entries in the line.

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

## 1. Possible rugby ball lot (India, from October 2026)

The score is a help to find lines. The reading rule above decides. A line with a toy code (9503) is information only.

| Score | Month | Code | Entry | Unlading | Entries | Pieces | Value USD | USD for each | kg by sea | kg for each | Why |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 85 | 202610 | 9503000090 toys (FUEL code 2) | Chicago | Norfolk | 3 | 20,528 | 30,066 | 1.46 | 15,563 | 0.758 | toy code: AndyMark's broker used toy codes (9503) for the 2026 foam ball; a rugby ball has code 9506624040 in CBP ruling NY G86598, thus this code is less likely (approximately 20%, GUESS). Regular toy imports at Norfolk give such jumps often: this line is information only, the reading rule does not count it; regular line (the same code and districts were in 2 or more earlier months); jump above the regular level (usual 4,202 pieces at $4.35): possibly a second lot is in this line; unlading Norfolk; entry Chicago: agrees with AndyMark (weak: the entry district does not separate the buyers, the state row decides); 8,000 pieces or more (lot size); 3 entries (information: 1 or 2 entries = one model, as FUEL; the Savi container had 15); 4,000 kg or more by sea |

How to read a line here (round 6 judge, 2026-12-09; corrected in round 39):

- Round 47: the reading rule above looks for the weight of the lot (6,890 to 8,223 kg by sea), and it has a price filter for code 9506624080. The score and the notes below are from round 39 (8,000 pieces or more). They are a help to find lines only.
- Round 48: the reading rule takes 0.20 to 0.8 kg for each piece (the lot can hold a light custom ball of approximately 0.23 to 0.30 kg gross for each piece). The score keeps 0.25 to 0.8 kg: it goes down by 40 for a lighter ball. A light key line can be missing in the table above, also when a state row agrees with it. Example: code 9506624080, entry Chicago, the usual price of the regular importer and less than 0.25 kg for each piece give a score of 45 or less. When such a line is in the table, the old score can name it a regular importer. A note at the start of the cell "Why" marks each key line of the reading rule. The reading rule decides.
- Round 39: the entry district, the number of entries and the price for each piece do not decide the buyer. Only the state row does (reading rule above). Read the notes below as weak signs.
- Code 9506624040 (footballs), unlading Norfolk, 8,000 to 47,000 pieces: this is most likely the Norfolk lot. No such line from India was at Norfolk from June 2025 to October 2026. Entry Chicago or Cleveland agrees with AndyMark, but it is not a proof.
- Corrected in round 13: the code is not safe. One importer of rugby balls (Net World Sports) most likely uses code 9506624080 (soccer balls). Read the codes 9506624080 and 9506628060 with unlading Norfolk too. A lot under 9506624080 with entry Chicago goes into the regular Champro line: look for a jump of 5,000 pieces or more, or a higher price for each ball.
- In September 2026 a buyer in the Minneapolis district (with Omaha) entered 1,011 India balls of code 9506628060 through Norfolk at $15.89 each. A large line with these districts is a buyer near Omaha, not AndyMark.
- The same code with entry Norfolk, Charleston or Savannah: possibly a buyer at the east coast. A weak sign against AndyMark (approximately 35% of AndyMark's cases have entry Norfolk, GUESS).
- A small India ball line with entry Norfolk and unlading Norfolk (500 to 1,200 balls each month): most likely Net World Sports (maker Wintex Exports). It is not the lot.
- The same code with entry Minneapolis (with Omaha) or St. Louis (with Kansas City): a buyer near Omaha. Against AndyMark.
- Code 9506624080 (soccer balls), entry Chicago, unlading Norfolk, approximately 10,000 to 13,000 pieces at $2.75 for each ball: this is a regular importer (most likely Champro Sports). At the usual price it is not the lot, also with 2 lots in one month ("regular importer, more lots").
- Code 9503000071 (toys), entry Cleveland, unlading Norfolk, 12,000 to 15,000 pieces at $3.00 and 1.15 kg for each piece: a regular importer of toys outside Indiana. It is not the lot.
- A ball candidate has approximately 0.25 to 0.8 kg for each piece (shipping weight). Outside this range the score goes down by 40.
- A ball code with entry Boston and 8,000 pieces or more in 1 or 2 entries: possibly FIRST's own lot for the kits (in November 2025 a lot of 40,000 FUEL entered at Boston and was counted under New Hampshire; the bill of that lot shows AndyMark as consignee, and the kit of 10 is confirmed by AndyMark's listing, not by this line). Pieces divided by 3,700 gives the kit count.
- Pieces divided by 681 cartons gives the balls in each carton. Value divided by pieces gives the price for each ball.
- Kilograms divided by pieces gives the size class of the maker's catalog: approximately 0.50 to 0.55 kg = size 5, approximately 0.23 kg = midi, approximately 0.14 kg = mini (shipping weight, 1.16 times the ball weight).

## 2. Control: FUEL lots of AndyMark and FIRST (Taiwan, code 9503, 1 entry)

| Month | Code | Entry | Unlading | Entries | Pieces | Value USD | kg by sea |
|---|---|---|---|---|---|---|---|
| 202511 | 9503000071 | Chicago | Los Angeles | 1 | 39,480 | 78,960 | 9,870 |
| 202511 | 9503000090 | Boston | Boston | 1 | 40,000 | 84,000 | 9,438 |
| 202601 | 9503000071 | Chicago | Los Angeles | 1 | 39,480 | 78,960 | 9,870 |
| 202601 | 9503000090 | Chicago | Los Angeles | 1 | 39,480 | 78,960 | 9,870 |

## 3. India ball lines with unlading at Norfolk, or entry at Chicago or Cleveland, and India toy lines of 5,000 pieces or more at Norfolk, newest 6 months

| Month | Code | Entry | Unlading | Entries | Pieces | Value USD | USD for each | kg air | kg sea |
|---|---|---|---|---|---|---|---|---|---|
| 202605 | 9503000071 toys (FUEL code 1) | Norfolk | Norfolk | 22 | 81,166 | 522,552 | 6.44 | 0 | 133,471 |
| 202605 | 9503000073 toys | Norfolk | Norfolk | 201 | 2,050,426 | 3,144,713 | 1.53 | 0 | 726,265 |
| 202605 | 9503000073 toys | Chicago | Norfolk | 7 | 28,648 | 134,515 | 4.70 | 0 | 21,506 |
| 202605 | 9503000073 toys | Cleveland (with Indianapolis) | Norfolk | 19 | 97,814 | 207,230 | 2.12 | 0 | 15,563 |
| 202605 | 9503000090 toys (FUEL code 2) | Norfolk | Norfolk | 8 | 237,378 | 150,414 | 0.63 | 0 | 62,019 |
| 202605 | 9503000090 toys (FUEL code 2) | Cleveland (with Indianapolis) | Norfolk | 15 | 505,315 | 564,265 | 1.12 | 0 | 66,792 |
| 202605 | 9506624040 footballs (CBP ruling NY G86598: a rugby ball is a football; duty free) | Cleveland (with Indianapolis) | Cleveland (with Indianapolis) | 1 | 1,000 | 5,143 | 5.14 | 170 | 0 |
| 202605 | 9506624080 soccer balls | Norfolk | Norfolk | 1 | 400 | 3,451 | 8.63 | 0 | 320 |
| 202605 | 9506624080 soccer balls | Chicago | New York | 5 | 6,160 | 16,940 | 2.75 | 0 | 2,470 |
| 202605 | 9506624080 soccer balls | Chicago | Norfolk | 1 | 300 | 2,745 | 9.15 | 0 | 240 |
| 202605 | 9506628060 inflatable balls, other | Cleveland (with Indianapolis) | Cleveland (with Indianapolis) | 4 | 1,682 | 10,588 | 6.29 | 434 | 0 |
| 202605 | 9506696020 balls, other (not inflatable) | Cleveland (with Indianapolis) | Cleveland (with Indianapolis) | 2 | 705 | 12,315 | 17.47 | 2,391 | 0 |
| 202606 | 9503000073 toys | Norfolk | Norfolk | 103 | 913,494 | 1,314,517 | 1.44 | 0 | 506,826 |
| 202606 | 9503000073 toys | Minneapolis (with Omaha, Des Moines) | Norfolk | 1 | 57,600 | 5,280 | 0.09 | 0 | 1,636 |
| 202606 | 9503000073 toys | Chicago | Norfolk | 7 | 16,784 | 61,226 | 3.65 | 0 | 13,344 |
| 202606 | 9503000090 toys (FUEL code 2) | Norfolk | Norfolk | 3 | 20,004 | 40,129 | 2.01 | 0 | 4,118 |
| 202606 | 9503000090 toys (FUEL code 2) | Cleveland (with Indianapolis) | Norfolk | 13 | 161,497 | 418,514 | 2.59 | 0 | 50,508 |
| 202606 | 9506624080 soccer balls | Norfolk | Norfolk | 2 | 880 | 8,052 | 9.15 | 0 | 704 |
| 202606 | 9506624080 soccer balls | Chicago | New York | 1 | 3,000 | 8,250 | 2.75 | 0 | 1,080 |
| 202606 | 9506624080 soccer balls | Chicago | New York | 3 | 8,100 | 22,275 | 2.75 | 0 | 2,916 |
| 202606 | 9506628060 inflatable balls, other | Cleveland (with Indianapolis) | Cleveland (with Indianapolis) | 1 | 1,010 | 3,788 | 3.75 | 155 | 0 |
| 202606 | 9506696020 balls, other (not inflatable) | Cleveland (with Indianapolis) | Cleveland (with Indianapolis) | 4 | 1,450 | 18,436 | 12.71 | 3,579 | 0 |
| 202607 | 9503000073 toys | Norfolk | Norfolk | 73 | 1,560,494 | 1,492,498 | 0.96 | 0 | 639,021 |
| 202607 | 9503000073 toys | Chicago | Norfolk | 17 | 68,501 | 292,721 | 4.27 | 0 | 51,503 |
| 202607 | 9503000073 toys | Cleveland (with Indianapolis) | Norfolk | 3 | 28,928 | 62,928 | 2.18 | 0 | 9,737 |
| 202607 | 9503000090 toys (FUEL code 2) | Norfolk | Norfolk | 4 | 8,092 | 18,522 | 2.29 | 0 | 1,972 |
| 202607 | 9503000090 toys (FUEL code 2) | Chicago | Norfolk | 1 | 26,160 | 5,430 | 0.21 | 0 | 967 |
| 202607 | 9503000090 toys (FUEL code 2) | Cleveland (with Indianapolis) | Norfolk | 17 | 276,923 | 475,827 | 1.72 | 0 | 66,132 |
| 202607 | 9506624080 soccer balls | Norfolk | Norfolk | 1 | 800 | 7,319 | 9.15 | 0 | 640 |
| 202607 | 9506624080 soccer balls | Chicago | New York | 10 | 17,130 | 48,956 | 2.86 | 0 | 7,797 |
| 202607 | 9506624080 soccer balls | Cleveland (with Indianapolis) | Cleveland (with Indianapolis) | 1 | 255 | 2,168 | 8.50 | 202 | 0 |
| 202607 | 9506628060 inflatable balls, other | Chicago | Philadelphia | 1 | 800 | 2,493 | 3.12 | 323 | 0 |
| 202607 | 9506628060 inflatable balls, other | Cleveland (with Indianapolis) | Cleveland (with Indianapolis) | 2 | 890 | 5,820 | 6.54 | 238 | 0 |
| 202607 | 9506696020 balls, other (not inflatable) | Cleveland (with Indianapolis) | Cleveland (with Indianapolis) | 1 | 666 | 8,419 | 12.64 | 1,634 | 0 |
| 202608 | 9503000071 toys (FUEL code 1) | Cleveland (with Indianapolis) | Norfolk | 1 | 15,000 | 45,000 | 3.00 | 0 | 17,212 |
| 202608 | 9503000073 toys | Norfolk | Norfolk | 62 | 944,182 | 1,525,970 | 1.62 | 0 | 286,893 |
| 202608 | 9503000073 toys | Chicago | Norfolk | 9 | 17,834 | 94,790 | 5.32 | 0 | 17,707 |
| 202608 | 9503000073 toys | Cleveland (with Indianapolis) | Norfolk | 4 | 44,696 | 120,077 | 2.69 | 0 | 15,068 |
| 202608 | 9503000073 toys | Cleveland (with Indianapolis) | Norfolk | 13 | 151,450 | 290,249 | 1.92 | 0 | 28,641 |
| 202608 | 9503000090 toys (FUEL code 2) | Norfolk | Norfolk | 6 | 13,252 | 66,762 | 5.04 | 0 | 14,843 |
| 202608 | 9506624080 soccer balls | Norfolk | Norfolk | 1 | 500 | 4,575 | 9.15 | 0 | 400 |
| 202608 | 9506624080 soccer balls | Chicago | Norfolk | 4 | 10,410 | 28,628 | 2.75 | 0 | 3,716 |
| 202608 | 9506628060 inflatable balls, other | Cleveland (with Indianapolis) | Cleveland (with Indianapolis) | 1 | 2,280 | 30,006 | 13.16 | 162 | 0 |
| 202608 | 9506696020 balls, other (not inflatable) | Chicago | Norfolk | 1 | 600 | 3,720 | 6.20 | 0 | 815 |
| 202609 | 9503000071 toys (FUEL code 1) | Norfolk | Norfolk | 11 | 44,208 | 298,414 | 6.75 | 0 | 37,420 |
| 202609 | 9503000071 toys (FUEL code 1) | Chicago | Norfolk | 1 | 6,636 | 6,816 | 1.03 | 0 | 1,291 |
| 202609 | 9503000071 toys (FUEL code 1) | Cleveland (with Indianapolis) | Norfolk | 1 | 12,000 | 36,000 | 3.00 | 0 | 13,770 |
| 202609 | 9503000073 toys | Norfolk | Norfolk | 58 | 934,167 | 1,567,117 | 1.68 | 0 | 176,797 |
| 202609 | 9503000073 toys | Chicago | Norfolk | 16 | 59,592 | 228,777 | 3.84 | 0 | 36,779 |
| 202609 | 9503000073 toys | Cleveland (with Indianapolis) | Norfolk | 19 | 285,018 | 539,390 | 1.89 | 0 | 96,548 |
| 202609 | 9503000090 toys (FUEL code 2) | Norfolk | Norfolk | 9 | 21,445 | 55,847 | 2.60 | 0 | 6,210 |
| 202609 | 9503000090 toys (FUEL code 2) | Cleveland (with Indianapolis) | Norfolk | 16 | 92,208 | 55,154 | 0.60 | 0 | 39,438 |
| 202609 | 9506624040 footballs (CBP ruling NY G86598: a rugby ball is a football; duty free) | Cleveland (with Indianapolis) | Cleveland (with Indianapolis) | 1 | 550 | 2,184 | 3.97 | 204 | 0 |
| 202609 | 9506624080 soccer balls | Norfolk | Norfolk | 1 | 1,142 | 5,927 | 5.19 | 0 | 1,880 |
| 202609 | 9506624080 soccer balls | Chicago | Norfolk | 4 | 13,200 | 36,300 | 2.75 | 0 | 5,209 |
| 202609 | 9506624080 soccer balls | Cleveland (with Indianapolis) | Cleveland (with Indianapolis) | 1 | 7,319 | 5,453 | 0.75 | 508 | 0 |
| 202609 | 9506628060 inflatable balls, other | Minneapolis (with Omaha, Des Moines) | Norfolk | 2 | 1,011 | 16,068 | 15.89 | 0 | 1,543 |
| 202609 | 9506628060 inflatable balls, other | Cleveland (with Indianapolis) | Cleveland (with Indianapolis) | 3 | 1,380 | 21,500 | 15.58 | 880 | 0 |
| 202609 | 9506696020 balls, other (not inflatable) | Minneapolis (with Omaha, Des Moines) | Norfolk | 1 | 282 | 5,216 | 18.50 | 0 | 501 |
| 202609 | 9506696020 balls, other (not inflatable) | Chicago | New York | 1 | 3,040 | 6,056 | 1.99 | 0 | 381 |
| 202610 | 9503000071 toys (FUEL code 1) | Norfolk | Norfolk | 11 | 25,489 | 172,662 | 6.77 | 0 | 19,064 |
| 202610 | 9503000071 toys (FUEL code 1) | Chicago | Norfolk | 9 | 23,014 | 70,257 | 3.05 | 0 | 11,571 |
| 202610 | 9503000073 toys | Norfolk | Norfolk | 3 | 92,910 | 15,795 | 0.17 | 0 | 1,072 |
| 202610 | 9503000073 toys | Norfolk | Norfolk | 105 | 2,505,588 | 2,144,058 | 0.86 | 0 | 235,976 |
| 202610 | 9503000073 toys | Chicago | Norfolk | 32 | 131,967 | 432,767 | 3.28 | 0 | 73,901 |
| 202610 | 9503000073 toys | Cleveland (with Indianapolis) | Norfolk | 17 | 274,226 | 592,392 | 2.16 | 0 | 74,748 |
| 202610 | 9503000073 toys | St. Louis (with Kansas City) | Norfolk | 3 | 33,120 | 14,233 | 0.43 | 0 | 2,975 |
| 202610 | 9503000090 toys (FUEL code 2) | Norfolk | Norfolk | 6 | 51,120 | 21,577 | 0.42 | 0 | 2,483 |
| 202610 | 9503000090 toys (FUEL code 2) | Norfolk | Norfolk | 22 | 79,490 | 196,801 | 2.48 | 0 | 49,961 |
| 202610 | 9503000090 toys (FUEL code 2) | Chicago | Norfolk | 2 | 7,308 | 31,055 | 4.25 | 0 | 6,636 |
| 202610 | 9503000090 toys (FUEL code 2) | Chicago | Norfolk | 3 | 20,528 | 30,066 | 1.46 | 0 | 15,563 |
| 202610 | 9503000090 toys (FUEL code 2) | Cleveland (with Indianapolis) | Norfolk | 6 | 95,753 | 90,457 | 0.94 | 0 | 21,182 |
| 202610 | 9503000090 toys (FUEL code 2) | St. Louis (with Kansas City) | Norfolk | 1 | 7,602 | 14,064 | 1.85 | 0 | 4,358 |
| 202610 | 9506628060 inflatable balls, other | Cleveland (with Indianapolis) | Cleveland (with Indianapolis) | 1 | 700 | 5,866 | 8.38 | 240 | 0 |

## 4. State match: India ball rows of Indiana and New Hampshire, matched to the 10-digit lines by value

The state decides the buyer: Indiana = AndyMark, New Hampshire = FIRST (a lot with AndyMark on the bill can be counted there too). A lot-size India ball line at Norfolk that matches no row of the two states has a different buyer. A toy row (950300) is information only. A line with a different unlading district is not the Norfolk container.

| Month | State | Code (6 digits) | State value USD | State kg by sea | 10-digit line with the same value | Pieces | USD for each | kg for each | Reading |
|---|---|---|---|---|---|---|---|---|---|
| 202610 | OH | 950300 | 744,735 | 105,251 | no single line (the state row is a sum of lines) | - | - | - | read section 3 for the month |

Known lines that are not the piece (round 20): Taiwan 9506696020 with entry Cleveland at 14.60 USD each (July and August 2026, one Indiana importer); Taiwan 9506992800 (lacrosse sticks) with entry and unlading Cleveland, mode other.

Round 39: the store has the imports for consumption (pieces and value) and the rate provision of each line. A line whose general imports and imports for consumption differ gets a note in section 1 (warehouse or zone entry). The district pairs Los Angeles/Los Angeles and Seattle/Seattle (with Tacoma) are in the store for Taiwan, China and Pakistan.

Limits: the file has no importer name and no state. Informal and courier entries are not in the file (thus an air sample does not show). The quantity unit can be a carton or a set: divide the kg by the quantity before you read a value for each piece. A line with mode "other" has no weight. The month is the month of the customs entry, which can be 1 to 5 weeks after the arrival of the ship.
