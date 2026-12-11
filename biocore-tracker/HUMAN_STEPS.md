# Steps that a person must do

Date: 2026-12-10. Kickoff: 2027-01-09.

The scripts cannot do these steps. The sites refuse scripts, or they have a captcha, or they need an account or a payment.

**How to give the result back:** copy the text of the result page, or make a screenshot. Put it into the tracker session. The session then calculates the estimates again.

**The two questions**

- A: is the piece the rugby-shape inflatable ball from Sporting Syndicate International (India)? Estimate now: approximately 76% (after the results of 2026-12-10; before: 57%).
- B: is the container that came to Norfolk on 2026-11-09 for AndyMark? Estimate now: approximately 64% (before: 35%).

**State on 2026-12-10:** steps 1, 3, 5, 6 and 8 are done. Step 7 is done in part. The open steps are 2, 4, 9, 10, 11 and the new steps 14 to 40 (step 7 is closed; step 12 is done without an account; steps 13 and 22 are done; steps 39 to 41 are of rounds 50 to 52; steps 42 to 51 are new, see the third list). The results are in the table "Steps that are done or closed" and in `FINDINGS.md` section 0.47.

**Numbers that you need**

| Item | Value |
|---|---|
| Bill of lading (carrier form) | `CEI0349988` |
| Bill of lading (US customs form) | `CMDUCEI0349988` |
| Container | `FSCU8311034` |
| Arrival | Norfolk, Virginia, 2026-11-09 |
| Cartons | 681 |
| India shipping bill | `6932765`, date `17-09-2026` |
| Invoice | `SSI/26-27/EX5464`, date 2026-09-15 |
| Exporter code of the maker (IEC) | `ABDCS2600K` |
| Forwarder in the USA | ASF GLOBAL |
| Forwarder in India | SOLITAIRE LOGISTIC |

---

## Sequence

Do the steps in this sequence. Step 1 has the largest effect.

| Step | Task | Time | Cost | Effect |
|---|---|---|---|---|
| 1 | CMA CGM container tracking | 5 minutes | free | **Done 2026-12-10** |
| 2 | CBP records request (FOIA) | 15 minutes | 0 to 100 USD | Can give the proof. The answer is slow. |
| 3 | India customs manifest search | 10 minutes | free | **Done 2026-12-09** |
| 4 | Taiwan customs statistics | 20 minutes | free | Medium (shows a competing lot from Taiwan) |
| 5 | Onshape public search | 5 minutes | free | **Done 2026-12-10** (do it again in the last week before kickoff) |
| 6 | USPTO trademark search | 10 minutes | free | **Done 2026-12-10** |
| 7 | India trade statistics by district | 10 minutes | free | **Closed 2026-12-10** (the public page has no district, no country with a state, no count) |
| 8 | Container search in India | 10 minutes | free | **Done 2026-12-10** |
| 9 | Trade-data sites with an account | 30 minutes | free to paid | Medium, if the site shows the bill |
| 10 | Census files by hand | 10 minutes | free | Only on 2027-01-07, and only if the script is refused |
| 11 | CBP manifest data by telephone | not known | not known | Not verified |

---

## Step 1. CMA CGM container tracking

Why: the tracking shows where the container went after Norfolk. AndyMark is in Kokomo, Indiana.

1. Open `https://www.cma-cgm.com/ebusiness/tracking` in a browser. If the address is different, go to cma-cgm.com and select "Tracking".
2. Enter the bill number `CEI0349988`. Start the search.
3. If the page shows nothing, enter the container number `FSCU8311034`.
4. The container is in a new voyage now (Omaha to Los Angeles to General Santos, Philippines). Ignore that voyage. Look for the voyage that ended at Norfolk on 2026-11-09. Use the search by bill number for this.
5. Write down each line from 2026-11-09 to 2026-12-04: date, place, event. The important lines are:
   - the place of delivery (the last place before "empty returned"),
   - each rail or truck move in the USA,
   - the place where the empty container went back.

How to read the result:

| Place of delivery | Meaning |
|---|---|
| Indianapolis, Kokomo or Chicago | B goes to approximately 55 to 60% |
| Omaha, Council Bluffs, Lincoln or Sioux Falls | B goes to approximately 3%. The buyer is near Omaha. |
| A place on the east coast | B goes to approximately 3% |
| A different place | Give the place to the session |

## Step 2. CBP records request (FOIA)

Why: US customs has the house bill. The house bill names the true buyer.

1. Open the file `FOIA_REQUEST_DRAFTS.md` in this folder. Copy the text of "Request D".
2. Open `https://www.foia.gov/agency-search.html?id=33a1c54c-5548-4917-9575-bbf66fb4b524&type=component`. A second way is `https://www.securerelease.us/`.
3. Enter your name and your email address.
4. Select the category "All other requester".
5. Paste the text of Request D. Put your name, your email address and the fee limit in the places with brackets.
6. Fee waiver: No. Amount that you agree to pay: 50 to 100. Expedited: No.
7. Submit. Then accept the email invitation to make an account. You see the status there.

Limit: the chance of an answer before kickoff is less than 10%. If the buyer has confidential treatment, the answer hides the name. The weight and the destination can still come.

## Step 3. India customs manifest search (ICEGATE)

Why: the manifest shows the gross weight. The weight of one carton shows the size and the count of the balls. It does not show the buyer.

Done before (2026-12-09): the search by shipping bill gave "No Record Available". Thus use the manifest search now.

1. Open `https://foservices.icegate.gov.in/#/public-enquiries/available-enquiries`.
2. Select "Manifest Details".
3. Enter: site `INMUN1`, reporting event `SDM`, bill number `CEI0349988`. Enter the captcha. Search.
4. If there is no record: do the search again with bill number `CMDUCEI0349988`.
5. If there is no record: do the 2 searches again with reporting event `SCX`.
6. Control test (to see that the page works): select "Document Status", then "Shipping Bill". Enter location `INDEL4`, shipping bill `7708508`, date `09-12-2025`. This is the known air sample to AndyMark. A record must come.
7. If a manifest record comes, write down: gross weight, total packages, destination port, container data.

How to read the result (gross weight divided by 681 cartons):

| Weight of one carton | Meaning |
|---|---|
| approximately 10 kg | approximately 20 full-size balls in a carton (approximately 13,600 balls) |
| **11.5 kg (the result of 2026-12-09)** | **approximately 21 to 28 full-size balls in a carton, most likely 24 or 25 (approximately 16,300 to 17,000 balls). Arithmetic: the empty carton is approximately 1 to 1.3 kg; a size 5 ball without air is approximately 0.41 to 0.46 kg.** |
| approximately 15 kg | approximately 68 small balls in a carton |
| 17 to 30 kg | 50 to 68 full-size balls in a carton (dense packing) |

## Step 4. Taiwan customs statistics (function GA30)

Why: AndyMark's usual makers are in Taiwan. A new large line in late 2026 shows a competing lot from Taiwan.

1. Open `https://portal.sw.nat.gov.tw/APGA/GA30E` in a browser. The page has a captcha. On 2026-12-09 the page did not open from the session's browser. Try it from your own computer.
2. Select: exports, country United States, quantity and weight, 11-digit product codes.
3. Read the codes that start with `9503.00`, `9506.62` and `9506.69`.
4. Control: read the months 2025-09 to 2026-01 first. The FUEL balls of last season must show as approximately 39,480 pieces and 9,870 kg.
5. Then read the months 2026-08 to 2026-11.
6. Write down each line with more than 2,000 kg or more than 5,000 pieces: month, code, pieces, kilograms, value.

How to read the result: a line of the FUEL type in late 2026 is a minus for A. No such line is a small plus for A.

## Step 5. Onshape public search

Why: a public CAD model with the game name can show the piece. The session's request got the answer "API limit exceeded".

1. Open `https://cad.onshape.com` and sign in (a free account is sufficient).
2. Select "Public".
3. Search for `BIOCORE`. Then `am-5901`. Then `2027 FRC`.
4. Write down each document that shows a ball, a field part or a robot for 2027: name, owner, date.

## Step 6. USPTO trademark search

1. Open `https://tmsearch.uspto.gov` in a browser.
2. Search for the owner `FOR INSPIRATION AND RECOGNITION OF SCIENCE AND TECHNOLOGY`. Look for filings of 2026.
3. Search for the mark `BIOCORE`.
4. Search for the owner `ANDYMARK`.
5. Write down the goods text of each 2026 filing. A text with the word "balls" is a small plus.

## Step 7. India trade statistics by district

1. Open `https://trade-analytics.commerce.gov.in` (free, with a captcha).
2. Select: export, product code `95066940` (rugby balls), country USA, month September 2026, state Punjab, district Jalandhar.
3. Write down the count and the value. Do the same for October and November 2026 if the months are there.

Limit: the result shows the district and not the maker. A second maker of balls is in the same district.

## Step 8. Container search in India

1. Adani Mundra container tracking (adaniports.com): port Mundra, terminal CT4, container `FSCU8311034`.
2. Logistics Data Bank (`ldb.co.in`): container `FSCU8311034`.
3. Write down the gate-in date and the place where the container was filled in September 2026.

Limit: the result does not name the buyer.

## Step 9. Trade-data sites with an account

Do these only if you have an account. The value is the house bill, the notify party and the weight of the Norfolk bill.

| Site | What to do |
|---|---|
| ImportGenius (free account) | Search the marks for `AM-5901`, `AM5901`, `ANDYMARK ITEM`, `BIOCORE`, `KK-AM59`, `SSI/26-27`, `ABDCS2600K`, from 2026-06-01. |
| ImportInfo | Open `https://www.importinfo.com/andymark-inc`. Look for rows after 2026-02-03. |
| Panjiva (account) | Notify party that contains `1900 E NORTH` or `KOKOMO`, with consignee ASF GLOBAL. |
| ImportDoor (paid plan) | Shipper SOLITAIRE LOGISTIC with consignee ASF GLOBAL. Shipper SPORTING SYNDICATE. The Norfolk bill comes there approximately 2027-01-11. |
| PortExaminer search form | **Closed 2026-12-10: the newest record on the site is of August 2015. Do not use it.** |
| ImportYeti (paid account) | Bills from SOLITAIRE LOGISTIC to ASF GLOBAL, and from International Freight Services to ASF GLOBAL, from July 2026. |

Write down for each hit: bill numbers (master and house), shipper, consignee, notify party, weight, goods text.

## Step 10. Census files by hand (2027-01-07 only)

Do this only if the session says that census.gov refused the script.

1. Open `https://www.census.gov/foreign-trade/data/` in a browser on 2027-01-07.
2. Download 3 files for November 2026: `ISTHSM2611.ZIP` (state imports), `STHS6M2611.ZIP` (state exports), `IMDB2611.ZIP` (imports by port).
3. Put the 3 files in one folder.
4. Run `CENSUS_LOCAL_DIR=<folder> python3 census_watch.py`. Then run `CENSUS_LOCAL_DIR=<folder> python3 census_detail.py`.
5. Read the top lines of `data/CENSUS.md` and `data/CENSUS_DETAIL.md`.

## Step 11. CBP manifest data by telephone

CBP sells the daily manifest data "at production cost". Contact: CBP National Finance Center, Collections Section, telephone (317) 614-4514. The price is not verified. Ask for the vessel manifest data of the port of Norfolk for 2026-11-09.

---

## More steps for a person (added 2026-12-10, after the first results)

Present state: the container went to Chicago by train. A truck took it on 2026-11-16 and brought it back empty the same day. The buyer is within one truck day of Chicago. Kokomo (AndyMark) is in this area. The name of the buyer is still not known. The steps below look for the name, or for a picture of the piece.

| Step | Task | Time | Effect |
|---|---|---|---|
| 12 | India export data sites (they show the buyer name) | 20 minutes | Very large: can give the proof |
| 13 | Social pages of the maker and of the India forwarder | 15 minutes | Large, if a picture shows the ball |
| 14 | Social pages and videos of AndyMark, FIRST and kit packing volunteers | 20 minutes | Large, if a picture shows cartons or the piece |
| 15 | Search of Chief Delphi, Reddit and Discord | 15 minutes | Medium |
| 16 | Job posts of AndyMark | 5 minutes | Small to medium |
| 17 | Shipping price of the piece in the AndyMark cart | 5 minutes | Medium (weight and size class) |
| 18 | ImportInfo with a free account: the 2 masked records of the Norfolk bill | 10 minutes | Medium |
| 19 | Tracking pages of the 2 forwarders | 5 minutes | Small chance, but a hit gives the delivery address |
| 20 | India shipping bill status at the correct depot | 10 minutes | Medium (invoice value, thus the count of balls) |
| 21 | Screenshots of the teaser video and of the product page | 10 minutes | Small to medium |
| 22 | China customs statistics. **Done 2026-12-10** (no effect) | 20 minutes | Small |
| 23 | CMA CGM list of inland points: rail from Norfolk to Indianapolis | 5 minutes | Medium (B can go from 64% to approximately 70%) |
| 24 | A rugby ball on AndyMark or FIRST pages that is not a game piece | 10 minutes | Medium (a hit is a minus for A) |
| 25 | Census rule for the month of an import record | 10 minutes | Small (tells which file has the lot) |

### Step 12. India export data sites

Why: India does not hide the names on export records. The sample record of 2025-12-09 named AndyMark on such a site. The record of the container (shipping bill of 2026-09-17) will name the buyer in the same way. These sites load new months with a delay of 1 to 3 months. Scripts are refused there.

1. Open these sites one after the other: `volza.com`, `seair.co.in`, `eximpedia.app`, `cybex.in`, `exportgenius.in`, `zauba.com`.
2. Search (India export data) for each of these keys:
   - exporter `SPORTING SYNDICATE INTERNATIONAL`
   - buyer `ANDYMARK`
   - shipping bill `6932765`
   - product code `95066940` with destination United States, September 2026
3. Look for a row with the date 2026-09-17 (or 15 to 19 September 2026), 681 cartons, port Mundra or ICD Ludhiana, destination Norfolk or Chicago.
4. Write down: buyer name, quantity, unit, unit price, total value, port of discharge, goods text.
5. Also write down each row of this exporter to the USA from June 2026 to December 2026.

How to read the result: buyer ANDYMARK = proof for A and B. A different buyer name = B is false; give me the name.

### Step 13. Social pages of the maker and of the India forwarder

Why: makers show their production and their shipments in pictures.

1. Open the Instagram, Facebook and LinkedIn pages of Sporting Syndicate International (Jalandhar; trade names Indesco and Rhino).
2. Read the posts from July 2026 to October 2026. Look for an oval ball with a special color, a special surface or a print that is not a sports brand. Look for the words FIRST, BIOCORE, AndyMark, USA, robot.
3. Do the same for Solitaire Logistic (the forwarder in India). Look for a post about a container to the USA in September 2026.
4. Make a screenshot of each possible picture.

### Step 14. Social pages and videos of AndyMark, FIRST and volunteers

Why: the container came to the buyer on 2026-11-16. The kits are packed in December.

1. Open the Instagram, Facebook, LinkedIn, TikTok and YouTube pages of AndyMark. Read the posts from 2026-11-14 to today.
2. Look for pictures of the warehouse: cartons, pallets, the text "MADE IN INDIA", a carton mark with "SSI", many equal brown cartons of approximately 60 x 40 x 35 cm.
3. Search Facebook and Instagram for `kit of parts packing`, `KoP packing`, `AndyMark volunteer`, `Kokomo kit packing`, for December 2026. Persons who help with the packing put pictures there.
4. Open the YouTube channel of FIRST. Look at the newest "FIRST Updates Now" videos and the BIOCORE videos. Look at the background.
5. Make a screenshot of each possible picture.

### Step 15. Search of Chief Delphi, Reddit and Discord

Why: scripts may not use the search of these sites.

1. Chief Delphi search (`chiefdelphi.com/search`), newest first, from 2026-11-01. Keys: `rugby`, `football 2027`, `inflatable 2027`, `am-5901`, `game piece leak`, `BIOCORE game piece`, `Sporting Syndicate`, `scoring element shape`.
2. Reddit, community `r/FRC`: the same keys.
3. The FRC Discord server, if you are a member: the same keys.
4. Write down each post that says something specific about the shape, with its link.

### Step 16. Job posts of AndyMark

1. Search Indeed, LinkedIn and ZipRecruiter for `AndyMark` in Kokomo, Indiana.
2. Read the posts of October to December 2026. Look for the words inflate, pump, balls, kit packing, seasonal.

How to read the result: the word "inflate" or "pump" is a plus for an inflatable ball.

### Step 17. Shipping price in the AndyMark cart

Why: the shipping price depends on the weight and the size of the box. Scripts do not touch the cart. Do not buy.

1. Open the BIOCORE piece page of AndyMark (am-5901).
2. Put 1 x `am-5901_kop` (70 USD) into the cart. Go to the checkout page until the shipping methods show. Use your postal code.
3. Write down each shipping method and its price. If the page shows a weight, write it down.
4. Empty the cart. Do the same with 1 x `am-5901_partial` (169 USD).
5. For comparison, do the same with one product that has a known weight on its page (write down the product and its weight).
6. Leave the checkout. Do not pay.

How to read the result: I compare the prices with the carrier price tables. A low price for the 169 USD set is a sign of deflated balls (small, light box).

### Step 18. ImportInfo with a free account

1. Open `importinfo.com`. Make a free account, if you agree to that.
2. Search for the master bill `CMDUCEI0349988`. On 2026-12-09 the site showed 2 records, the two masked.
3. Open the 2 records. Write down for each: bill type (master or house), house bill number, shipper, consignee, notify party, weight, quantity, goods text, in-bond data.
4. Also open the 2 AndyMark records of 2026-08-24 (from Nansha) and 2026-09-14 (Shanghai to Los Angeles). Write down the goods text.
5. Added after round 50: search the forwarder `INTERNATIONAL FREIGHT SERVICES` with the consignee `ASF GLOBAL`. Open each row of October 2026 (the public page counts 7 rows and shows none). Write down for each: the 2 ports, the goods text, the cartons, the weight. A row Kaohsiung to Los Angeles or Tacoma with one product word and a size is a candidate for the piece on the rival lane. A row Shanghai to Savannah is regular freight of the forwarder.

How to read the result: a house bill with an empty consignee field is a sign of a buyer with confidential treatment. AndyMark has that. The regular Illinois ball importer does not have it.

### Step 19. Tracking pages of the 2 forwarders

1. Open the web site of ASF Global (the forwarder in the USA). Look for "Track" or "Tracking" that works without a login.
2. Enter `CMDUCEI0349988`. Then `CEI0349988`. Then the container `FSCU8311034`. Then the order number `T32636`.
3. Do the same on the web site of Solitaire Logistic (India).
4. Write down each line. The important line is the place of delivery.

Use only these known numbers. Do not try other numbers.

### Step 20. India shipping bill status at the correct depot

Why: on 2026-12-09 the search gave "No Record Available" at 5 locations. Now the depot is known: Pristine ICD Chawapail, near Ludhiana.

1. Open `https://foservices.icegate.gov.in/#/public-enquiries/available-enquiries`. Select "Document Status", then "Shipping Bill".
2. In the location list, select the entry with the name Chawa Payal or Chawapail (the code is possibly `INCPL6`; not verified).
3. Enter shipping bill `6932765` and date `17-09-2026`. Enter the captcha. Search.
4. If there is no record, try the other Ludhiana entries of the list that were not tried.
5. Write down each field. The important fields are the value (FOB), the packages, the weight and the dates.

How to read the result: the value divided by approximately Rs. 561 gives the count of balls (GUESS for the price).

### Step 21. Screenshots

I can read pictures.

1. The BIOCORE teaser video: make a screenshot of each frame that shows an object that an animal or a machine carries or drops.
2. The AndyMark page of am-5901: not necessary now. The picture is the BIOCORE logo card (checked from the stored product data on 2026-12-10). Do this part again only when the picture changes.
3. The FIRST season page (FIRST CANOPY): a screenshot of the game art.

### Step 22. China customs statistics

1. Open `http://stats.customs.gov.cn/indexEn` (it has a captcha).
2. Select: export, partner United States, months August to November 2026, codes `95066210`, `95066290`, `95030089`.
3. Write down quantity and value for each month. Do the same months of 2025 for comparison.

How to read the result: this step only tests the rival idea "a maker in China". A step up in late 2026 is a small minus for A.

**Done on 2026-12-10.** Result: all 3 codes are above 2025 in August to October 2026, and the large toy code rose the most. The rise is general. One lot of 5 to 30 tonnes is 0.4% to 4% of one month of a ball code, thus this table cannot show one order. No effect on A or B. The sentence above was too coarse. It is not necessary to read November 2026. The data is in `data/PERSON_RESULTS_2026-12-10.md` section M.

---

### Step 23. CMA CGM inland points

1. Open `cma-cgm.com` in a browser. Look for the page that lists inland services or rail ramps for the port of Norfolk (words: "intermodal", "inland", "rail ramps", "Norfolk").
2. Read whether Indianapolis is in the list for Norfolk.
3. If the page names the railroad for each inland point (Norfolk Southern or CSX), write it down for Chicago and for Indianapolis.
4. Give back: yes or no, the railroad names, and a screenshot.

Added in round 51: the Indianapolis rail service from Norfolk is a CSX service (since August 2026). The container of the lot went on Norfolk Southern. If CMA CGM uses only Norfolk Southern from Norfolk, Indianapolis was not possible for this container, and Chicago is the normal ramp for Kokomo. Then B goes to approximately 70% (GUESS).

Effect (round 49): if CMA CGM does not sell it, B goes from approximately 64% to approximately 70%. If CMA CGM sells it, B stays near 64%. This is now the largest open term that a person can read.

Why: a rail service from Norfolk to Indianapolis exists since August 2026. If CMA CGM sells it, AndyMark could have used it in place of Chicago, and the Chicago fact is a little weaker. If CMA CGM does not sell it, Chicago is the normal ramp for Kokomo.

### Step 24. A rugby ball that is not a game piece

1. Open `andymark.com` and `firstinspires.org` in a browser. Search for the words `rugby`, `football`, `oval ball`, `inflatable`.
2. Look for a product, a gift, a practice item or an outreach item that is a rugby-shape ball and is not the 2027 game piece.
3. Give back: the page address and a screenshot, or "nothing found".

Why: the estimate assumes that AndyMark has no reason to buy 17,000 rugby balls other than the game. A hit shows a different reason.

### Step 25. Census rule for the month

1. Open `https://www.census.gov/foreign-trade/` in a browser. Look for the guide to the trade statistics (words: "statistical month", "date of importation", "date of entry", "carry-over").
2. Read which date sets the month of an import record: the date of arrival, the date of entry, or the date of release.
3. Give back: the sentence and the page address.

Why: the container came on 2026-11-09 and left the rail ramp on 2026-11-16. If the month follows the entry or release date, the lot is in the November file (2027-01-07). If the entry was late, it is in the December file (after kickoff).

## More steps for a person, second list (added 2026-12-10)

Present state: A = approximately 76%, B = approximately 64%. Three things are missing: the name of the buyer, a picture of the piece, and the count of balls. Each step below looks for one of them. "Not verified" means: I do not know if the page shows this without an account. Do not make an account or pay unless you decide to.

| Step | Task | Looks for | Time | Effect |
|---|---|---|---|---|
| 26 | Label of a box that AndyMark or FIRST sent to your team in January 2026 | the place where kits are packed | 2 minutes | Medium to large (round 50: one of the most useful open steps). A packing site near Chicago makes B go up. Kokomo or New Hampshire gives no change. |
| 27 | Norfolk Southern container trace | the truck firm that took the box at the Landers ramp | 5 minutes | Medium to large (not verified) |
| 28 | Port of Virginia container page | customs status: released at Norfolk or moved "in bond" to Chicago | 5 minutes | Small to medium (not verified) |
| 29 | India customs: drawback or incentive status of the shipping bill | the export value, thus the count of balls | 10 minutes | Medium (not verified) |
| 30 | AndyMark posts of 2026-11-16 to 2026-11-25 | a container at the dock, cartons with "MADE IN INDIA" | 10 minutes | Large, if a picture shows it |
| 31 | LinkedIn search | a post of staff of the maker, the forwarder or AndyMark | 10 minutes | Large, if a post names the ball |
| 32 | Web Archive copies | older versions of the AndyMark product page and of the maker's site | 15 minutes | Small to medium |
| 33 | Shops of AndyMark's partners in other countries | an early listing of the piece with weight, size or picture | 15 minutes | Medium |
| 34 | India export data: the same maker to FIRST partners in other countries | a second record with the text "ANDYMARK/FIRST" | with step 12 | Large, if a record is found |
| 35 | Pages of the sponsor Haas and of FIRST partners | a photo with the piece | 10 minutes | Small |
| 36 | Question to AndyMark sales (your decision) | shipping weight and box size of am-5901 | 5 minutes | Medium, if they answer |
| 37 | Maker's site and catalog | a new rugby ball product that is light, or the words "custom" or "robot" | 10 minutes | Small to medium |
| 38 | Zauba: free search in the goods text | carton marks, order numbers, the Norfolk lot | 15 minutes, again each week | Medium to large |
| 39 | Read and save the tile bill ONEYTPEG82101300 | the text "rail to Joliet" that the estimate for B uses | 10 minutes | Medium (protects B; without the text B goes toward 50 to 55%) |
| 40 | Size and weight of the Systemcore package | a correct reading of the kit box post of approximately 2027-01-06 | 10 minutes | Small to medium |
| 41 | Team code repositories with the game name | a constant with a piece size (not probable) | 5 minutes | Very small |

### Step 26. Label of a 2026 kit box

1. Find a box or a photo of a box that your team got in January 2026: the "Season Specific" kickoff box, or an order of the 2026 piece (FUEL) from AndyMark.
2. Read the sender address on the label and the carrier (UPS, FedEx).
3. Give back: the town and state of the sender. Do not send your own address.

Why: the container went to a place inside one truck day of Chicago. If kit boxes come from Kokomo, the present reading stays. If they come from a warehouse in Illinois or northwest Indiana, the truck time fits AndyMark even better, and the buyer class "warehouse near Chicago" is then partly AndyMark's own.

### Step 27. Norfolk Southern container trace (not verified)

1. Open `nscorp.com` in a browser. Look for "Track and Trace" or "Intermodal" shipment trace. Use it only if it works without an account.
2. Enter the container `FSCU8311034`.
3. Give back: each line of the result. Look for a truck firm name or a 4-letter truck code at the event "out gate" of 2026-11-16, Chicago Landers.

Why: the truck firm is a clue. A firm from Kokomo or Indianapolis points to AndyMark. A firm that only works in the Chicago area points to a near buyer. The railroad keeps such data for a short time; the record can be gone.

### Step 28. Port of Virginia container page (not verified)

1. Open `portofvirginia.com` in a browser. Look for "Track Cargo" or "PRO-PASS". Use it only if it works without an account.
2. Enter the container `FSCU8311034` or the bill `CEI0349988`.
3. Give back: the customs status, the holds, the words "in-bond" or "IT", and the rail destination.

Why: if the box moved in bond, the customs entry was made at Chicago or at Indianapolis. That tells which district has the lot in the Census file of 2027-01-07.

### Step 29. India customs: drawback or incentive status (not verified)

1. Open `https://foservices.icegate.gov.in/#/public-enquiries/document-status` in a browser (the same site as step 3).
2. Look for an enquiry with the words "Drawback", "DBK", "RoDTEP" or "Scroll". Enter shipping bill `6932765`, date `17-09-2026`. For the location try `INMUN1`, then the Ludhiana depot codes of step 20.
3. Give back: each amount that the page shows, with its label.

Why: India pays the exporter a small share of the export value back. From this amount I can compute the value of the lot. Value divided by the price of one ball gives the count: approximately 16,500 normal balls or approximately 32,000 light balls.

### Step 30. AndyMark posts of the week of the delivery

1. Open the Instagram, Facebook, X, TikTok and YouTube pages of AndyMark in a browser.
2. Read the posts and stories from 2026-11-16 to 2026-11-25. The truck took the box on Monday 2026-11-16.
3. Look for: a sea container at a dock door, a truck, stacks of brown cartons, the words "MADE IN INDIA", a count of 681, "busy day in the warehouse".
4. Give back: a screenshot and the date of the post.

### Step 31. LinkedIn search

1. Open `linkedin.com` in a browser (your own account, if you have one).
2. Search posts for: `"Sporting Syndicate" robotics`, `"Sporting Syndicate" FIRST`, `Jalandhar "FIRST Robotics"`, `"Solitaire Logistic" Norfolk`, `AndyMark rugby`, `AndyMark "game piece" 2027`.
3. Look at the profiles of the export staff of the maker and of the purchasing staff of AndyMark for posts of September to December 2026.
4. Give back: the text or a screenshot of each hit.

### Step 32. Web Archive copies

1. Open `https://web.archive.org` in a browser.
2. Enter these addresses and compare the copies of 2026: the AndyMark product page of `am-5901` (search the site for am-5901 to get the address), `sportingsyndicate.com` (or the present site of the maker), and the FIRST page "Kit of Parts".
3. Look for text or pictures that were there for a short time and are gone now: a weight, a size, a material, a picture.
4. Give back: the date of the copy and the text.

### Step 33. Partner shops in other countries

1. Open the shops that sell FIRST parts outside the USA. Start with `studica.ca` and `studica.com` (Canada and USA). Then the AndyMark distributor list on `andymark.com` (page "Distributors" or "International").
2. Search each shop for `am-5901`, `BIOCORE`, `2027 game piece`, `scoring element`.
3. Give back: the page address and all data of the listing (weight, size, picture, customs code, country of origin).

Why: a partner shop needs the weight and the customs code to import the piece. Some shops publish them before kickoff by error. "Country of origin: India" would be a strong plus for A.

### Step 34. Same maker, other buyers (add this to step 12)

On the India export data sites of step 12, search the exporter `SPORTING SYNDICATE INTERNATIONAL` with these words in the goods text or the buyer name: `FIRST`, `ROBOT`, `ANDYMARK`, `STUDICA`, `CUSTOMISED`, `CUSTOMSIED` (the record of 2025-12 has this spelling error). Months: July 2026 to December 2026. Countries: USA, Canada, Israel, Turkey, Australia, Mexico, Taiwan, China.

Why: FIRST partners in other countries need balls too. A direct lot from the maker to one of them would name FIRST in a record that has no US name protection.

### Step 35. Sponsor and partner pages

1. Open the news and social pages of Haas Automation and the Gene Haas Foundation (the game is "presented by Haas"), and of the FIRST partners in Canada, Israel, Turkey and Australia.
2. Look for photos of a photo shoot, a kit preview or a training day of November or December 2026 with a ball in them.
3. Give back: a screenshot and the page address.

### Step 36. Question to AndyMark sales (your decision; a script does not send messages)

A customer can ask a normal question by the contact form or by telephone: "For a pre-order of am-5901_partial to a team outside the USA: what are the shipping weight and the box size, and from which town does it ship?" Give back the answer. An answer "not available before kickoff" is the expected one; a weight or a town is new information.

### Step 37. Maker's site and catalog

1. Open the web site of Sporting Syndicate (brands Indesco and Rhino) in a browser. Open the rugby pages, the news page and the catalog PDF of 2026 or 2027 if there is one.
2. Look for: a size 5 rugby ball with a low weight (0.2 to 0.3 kg), a ball without panels or laces in one plain colour (yellow, green), the words "custom", "promotional", "robot", "STEM".
3. Give back: the page address and a screenshot.

### Step 38. Zauba: free search in the goods text (added 2026-12-10, after the result of step 12)

Zauba (`zauba.com`) now has US sea bills, and its search in the goods text works without an account. The Norfolk lot of 2026-11-09 was not in the data on 2026-12-10 (the data stopped near 2026-10-30). Do this step now, and do parts 3 and 4 again each week.

1. **Control search.** Search the goods text for `AM-5801` and for `ROUNDBALL`. These are the marks of the 2026 piece (FUEL). If bills of October 2025 to February 2026 come (940 cartons, 9,870 kg, Kaohsiung to Los Angeles), the carton marks are in the text. If nothing comes, the site does not search the marks: then parts 2 and 4 have less power.
2. **The 2027 piece.** Search the goods text for: `AM-5901`, `AM5901`, `ANDYMARK`, `ANDYMARK ITEM`, `BIOCORE`, `KOKOMO`. Give back each row of June 2026 or later: date, goods, route, weight, packages, bill number.
3. **The Norfolk lot.** Search the goods text for: `EX5464`, `T32636`, `FSCU8311034`, `SSI 26-27`. Give back each row. When the lot shows, look for a second row with the same container and a different bill number (the house bill) and read each field of it.
4. **The order number form.** Open result pages 2 and 3 of the search `SSI 26-27`, and the search `SSI 25-26`. Look in the goods text for an order number of the form "PO T" plus 5 digits (as in `PO T32636`). Give back each such row. Why: if an earlier lot with a "T" order number has a named buyer or a different port, the owner of this number form is known. That can name the buyer of the 681-carton lot.
5. **Rugby balls of November.** When the data reach November 2026: search the goods text for `RUGBY BALL` with the port Norfolk, and for `SOLITAIRE`. Give back the rows of 2026-11.
6. Added after round 50: search the goods text for `KK-AM2499` (the FTC floor tiles of AndyMark, arrival 2026-11-05; this is also step 39), for `PO T3` and for `ASFN` together with `RUGBY`. If an order number "PO T" plus 5 digits has a named buyer that is not AndyMark, B goes down much (likelihood ratio approximately 0.2, GUESS).
7. Do not make an account unless you decide to. If you make one, read the names on the rows of parts 2 to 4.

### Step 39. Read and save the tile bill (added 2026-12-10, round 50)

Why: the estimate for B uses the fact "AndyMark freight from Los Angeles goes by rail to Joliet (Chicago area)". This fact comes from one bill, and no copy of it is saved.

1. Find the master bill `ONEYTPEG82101300` (arrival Los Angeles 2026-11-05, goods text "KK-AM2499 - First Ftc Soft Tiles", 500 cartons, 5,200 kg). Possible places: the public view of ImportInfo or ImportYeti, or the Zauba goods-text search for `KK-AM2499` when its data pass 2026-11-05.
2. Write down or make a screenshot of: the place of delivery, each text about rail or a ramp (for example "Joliet"), the shipper, the consignee, the notify party.

How to read the result: if the bill says "rail to Joliet", the estimates do not change. If the bill has no such text, B goes down from approximately 64% toward approximately 50 to 55% (GUESS).

### Step 40. Size and weight of the Systemcore package (added 2026-12-10, round 51)

Why: FIRST gives the size and weight of the "Season Specific" kit box 2 to 3 days before kickoff. The rule that reads this box uses the boxes of 2025 and 2026. The 2027 box also holds the new Systemcore robot controller. Without the size and weight of the Systemcore package, a larger or heavier box can be read wrongly as "more pieces".

1. Open the public pages about Systemcore (the FIRST page about the controller, the maker's product page, a shop page).
2. Look for: the size of the package or of the controller (inches or mm) and the weight (lb or g).
3. Give back: the values, the page address and a screenshot. If no page gives them: "not found".

How I use the result: I subtract the Systemcore package from the box of 2027 before I compare it with the boxes of 2025 and 2026.


### Step 41. Team code repositories with the game name (added 2026-12-10, round 52)

Value: very small. Teams do not know the piece before kickoff. Do this only if you have 5 minutes.

1. Open `github.com/TripleHelixProgramming/Biocore` in a browser.
2. Look in the README and in the files with constants for a size, a mass or a shape of a game piece.
3. Search github.com for `3658-BIOCORE-2027`. Do the same if the repository exists.
4. Send me the lines that you find, or the words "nothing".

## More steps for a person, third list (added 2026-12-10, round 53)

A search job with 4 lanes, 2 critics and a judge made this list. 24 candidates came in. 8 steps are new. The others were duplicates of steps 1 to 41, not possible, or had no effect.

| Step | Task | Time | Value |
|---|---|---|---|
| 42 | India export data vendors | 20 to 40 minutes | Large |
| 43 | Carrier tracking page of Ocean Network Express for the AndyMark tile bill ONEYTPEG82101300 (primary source for step 39, and the truck turn time of a known AndyMark delivery) | 10 minutes | Medium |
| 44 | India export data, months that are loaded now (2025-12 to 2026-08) | 20 minutes | Medium |
| 45 | Base rate for the term T | 30 to 40 minutes | Medium |
| 46 | Panjiva through a library that holds the licence | 10 minutes to book | Medium |
| 47 | Local Kickoff hosts | 10 to 20 minutes for each pass, 3 or 4 passes | Small |
| 48 | AndyMark email list: read the emails of last season in your own mailbox, then subscribe and read to kickoff | 5 minutes for part 1, 2 minutes to subscribe, 1 minute for each email | Very small |
| 49 | US customs rulings database (CROSS) in a browser (2 candidates merged; do last) | 5 to 10 minutes | Very small |

### Step 42. India export data vendors: ask for the one record of the 681-carton lot (trial, sample report, or one-time paid report) (added 2026-12-10, round 53)

Value: large. When: Now. Do it again from 2027-01-02 to 2027-01-08 if September 2026 is not loaded (vendors load a month with a delay of 1 to 3 months).

Time and cost: 20 to 40 minutes. The trial and the sample request are free. A paid report has no confirmed price: search snippets name amounts from approximately 125 USD to approximately 1,500 USD. Ask for the price first.

Needs: 3 separate decisions of the person: (1) a trial account, (2) a message to a vendor, (3) a payment. The vendor will probably ask for a company name and a telephone number, and will call or write back.

Why: India does not hide buyer names on export records, and a vendor page named ANDYMARK on the air sample row of 2025-12-09. The buyer name on shipping bill 6932765 decides B, and no other open step has this power before kickoff.

1. Open `volza.com/pricing`. If the page offers a free trial for 0 USD, decide if you make an account. Enter true data only. A payment card is a second decision. Note: sources do not agree about this trial (7 days, or a guided demo, or no data of the newest 6 months).
2. Control search first: India export data, exporter `SPORTING SYNDICATE INTERNATIONAL`, date 2025-12-09. The row (shipping bill `7708508`) must name ANDYMARK. If the row hides the buyer, this access level does not show names: stop at this site.
3. Then search: the same exporter, 2026-09-01 to 2026-09-30, product code `95066940`, destination United States. Use the first credits on the row of 2026-09-17 (shipping bill `6932765`, invoice `SSI/26-27/EX5464`, 681 cartons).
4. In the same account, search this exporter with the words of step 34: `FIRST`, `ROBOT`, `ANDYMARK`, `STUDICA`, `CUSTOMISED`, `CUSTOMSIED`.
5. Ask for a one-time report. Use the Seair page "Get Free Import Export Data Sample Report" (`seair.co.in/import-export-data.aspx`), and one of Export Genius, Eximpedia or Cybex. Do not use the page `seair.co.in/free-trade-samples-export-data.aspx`: it is a goods page, not a form. Text: "Private research. India export data, exporter Sporting Syndicate International, September 2026, product code 95066940, destination USA, with buyer names. One exporter, one month. What is the price of a one-time report?" Give your true name.
6. Before a payment, ask the vendor in writing: (a) Is September 2026 loaded for India exports? (b) Is the foreign buyer name filled? (c) Can you show the control row (2025-12-09, shipping bill 7708508, buyer ANDYMARK)? Pay only if the 3 answers are yes and you decide to pay.
7. Write down for each row: buyer name and address, quantity and unit, unit price, FOB value, port of loading, port of discharge, shipping bill number and date, goods text.
8. Do NOT name a company that you do not have. Do NOT give a false purpose. Do NOT publish the rows (vendor data is for own use): give the fields to the session.
9. If only older months show, do step 44 in the same session.

How to read the result:

Chance of a row with a buyer name: approximately 5 to 10% with the free ways, approximately 35 to 45% with a paid report (GUESS).
- Buyer ANDYMARK or FIRST: proof. A to approximately 99%, B to approximately 99%.
- A different buyer name: B to approximately 1%, A to approximately 35% ($c = P(A \mid \neg B) = 0.345$). Give the name to the session.
- The row shows the count $N$ and the price $p$ but hides the buyer: give the row to the session. Rough reading (GUESS): a count near 32,000 with $p$ below Rs. 300 means a light ball, likelihood ratio approximately 1.3 for B, $1.76 \times 1.3 = 2.29$, B to approximately 70%, A to approximately 80%. A count near 16,500 at Rs. 485 to 560: no change.
- The control row hides the buyer, or September 2026 is not loaded: no change. Try again in January.

State of the evidence: CONFIRMED (search snippets read by the lanes and the 2 critics; no page opened): the Volza pricing page lists a free trial at 0 USD, but one review says it is a guided demo and one says the newest 6 months are not in the trial. CONFIRMED: Seair has a sample report page. CONFIRMED (FINDINGS): a vendor page named ANDYMARK on the air sample row of 2025-12-09; step 12 without an account showed no buyer name. GUESS: the row of 2026-09-17 is loaded now; the price of a one-time report.

### Step 43. Carrier tracking page of Ocean Network Express for the AndyMark tile bill ONEYTPEG82101300 (primary source for step 39, and the truck turn time of a known AndyMark delivery) (added 2026-12-10, round 53)

Value: medium. When: Now. Carriers remove old records after some months.

Time and cost: 10 minutes. Free.

Needs: Nothing. No account, no message.

Why: The estimate for B uses the fact "AndyMark freight goes by rail to Joliet", and no copy of that text is saved (the bill is not in `data/shipments.jsonl`). The carrier page can confirm it and can also show how long a truck keeps a container for a real AndyMark delivery, which no source measured until now.

1. Open `one-line.com` in a browser. Select "Cargo Tracking". A person used this page on 2026-12-09 for a different bill.
2. Enter the bill number without the first 4 letters: `TPEG82101300`. If there is no record, enter the full number `ONEYTPEG82101300`. Use only this number. Do not try other numbers.
3. Write down for each container: container number, place of receipt, port of discharge, place of delivery, each rail ramp name, each rail event with date and time, the date and time of the gate out to the consignee, the date, time and place of the empty return, and the weight if shown.
4. Save a copy of the page (print to PDF or a screenshot of each container).
5. If the page shows only the sea voyage, write "no inland data". Step 39 then stays open.

How to read the result:

All numbers are GUESS.
- Rail to a Chicago area ramp (Joliet, Elwood, Chicago) and delivery from there: the fact that B uses is confirmed at a primary source. B stays approximately 64%, and the risk of step 39 (B toward 50 to 55%) is closed.
- In addition, gate out and empty return in one day shift: a live unload in one day is AndyMark's habit. Small plus: B to approximately 66 to 68%.
- Empty return 2 days or more after the gate out: a live unload in one day is not the habit. T toward approximately 2.5, B to approximately 56%, A to approximately 71%.
- A ramp that is not in the Chicago area, or no rail move: B toward approximately 50 to 55% (the same reading as step 39).
- No record or no inland data: no change.

State of the evidence: CONFIRMED: the bill number is in step 39 of HUMAN_STEPS.md and in FINDINGS. CONFIRMED: the Ocean Network Express page works for a person in a browser and gave an inland place of delivery for a different bill on 2026-12-09 (Columbus, Ohio). LIKELY: the page still has this bill (arrival Los Angeles 2026-11-05). GUESS: that it shows the rail ramp and the gate times for this bill (one search today found no description of the inland events). Idea of critic 1; not tested by a critic.

### Step 44. India export data, months that are loaded now (2025-12 to 2026-08): all US buyers of the maker, and each row from the maker to ANDYMARK (added 2026-12-10, round 53)

Value: medium. When: Now, in the same session as step 42.

Time and cost: 20 minutes. Free with a trial or a free account. A paid account is a decision of the person.

Needs: An account or a trial at a vendor (decision of the person), or the library consultation of step 46. No message.

Why: All other steps ask only for the row of 2026-09-17, which is possibly not loaded or not in a trial. Older months are sufficient to see if the maker shipped to AndyMark again after the sample, and if the maker has a regular buyer of large rugby lots near Chicago.

1. Use the account or trial of step 42. A second way is a free Trademo account (`trademo.com`; a person read on 2026-12-09 that its data ends 2026-03; not verified that a free account shows India buyer names).
2. Control: exporter `SPORTING SYNDICATE INTERNATIONAL`, date 2025-12-09, shipping bill `7708508`. The buyer ANDYMARK must show. If not, stop: this access does not show names.
3. Search: the same exporter, destination United States, 2025-12-01 to the newest loaded date. Write down each row: date, air or sea, buyer name and town, quantity, unit price, cartons, goods text.
4. Search: buyer `ANDYMARK`, origin India, 2025-06-01 to the newest date. Write down each row and its exporter.
5. Look for the row of August 2026 with invoice `SSI/26-27/EX5354` of 2026-08-07 (2,511 cartons; ladders, cones, footballs; arrival Norfolk 2026-09-25). Write down the buyer. This row shows that names of 2026 are filled.
6. Write down the newest month that the site has.
7. Do NOT publish the rows. Give the fields to the session.

How to read the result:

Chance of readable rows with names: approximately 30% free, approximately 70% paid (GUESS). All readings are GUESS.
- 1 or more later rows from the maker to ANDYMARK with a rugby ball text: likelihood ratio approximately 5 for A. $3.17 \times 5 = 15.9$, A to approximately 94%, B to approximately 79%.
- No such row in complete months, with the control row visible: likelihood ratio approximately 0.6 to 0.8 (samples by courier do not show). A to approximately 66 to 72%, B to approximately 55 to 60%.
- A named buyer in Illinois, Indiana, Wisconsin or Michigan with rugby lots of 600 to 700 cartons: likelihood ratio approximately 0.25 for B. B to approximately 31%, A to approximately 55%. Give the name to the session.
- No Midwest buyer in 9 to 12 months of named rows: likelihood ratio approximately 1.5 for B. B to approximately 73%, A to approximately 82%.
- The control row hides the buyer: no change.

State of the evidence: GUESS (idea of critic 2; not tested). CONFIRMED (FINDINGS and data/PERSON_RESULTS_2026-12-10.md): the control row of 2025-12-09 exists; the second lot has invoice SSI/26-27/EX5354 of 2026-08-07 and arrived at Norfolk on 2026-09-25 (correction of the judge: 2026-09-25 is the US arrival date, not an India date). CONFIRMED (source list row 7): Trademo data ends March 2026 (reading of a person).

### Step 45. Base rate for the term T: place of delivery of the other containers of the same forwarder at Norfolk (public carrier tracking pages) (added 2026-12-10, round 53)

Value: medium. When: Now. Again on 2026-12-20 for the bills of December.

Time and cost: 30 to 40 minutes. Free.

Needs: Nothing. No account, no message. Some carrier pages have a captcha; solve it by hand or skip the page.

Why: FINDINGS names "the share of other buyers near Chicago that use the same forwarder" as the largest open term, and no source measured it. The carrier pages show the place of delivery of each lot, as the CMA CGM page did for the 681-carton lot.

1. Track only the 11 bill numbers below. They are stored in `data/shipments.jsonl` from public record pages (consignee ASF Global, port Norfolk, arrival 2026-11-10 to 2026-12-03). Do NOT try other numbers.
2. CMA CGM (`cma-cgm.com`, Tracking, as in step 1): `CHN4142742` (Shanghai, 2026-12-02) and `EID1008277` (Solitaire Logistic, Mundra, yarn, 2026-12-03).
3. Ocean Network Express (`one-line.com`, Cargo Tracking): `MUMGA4816300` (Solitaire Logistic, cotton fabric, 2026-11-15) and `LIVG31575800` (Southampton, 2026-11-30).
4. ZIM (`zim.com`, tracking): `ZIMUHCM80693014` (Vietnam, sofas, 2026-11-10).
5. Yang Ming (`yangming.com`, Cargo Tracking): `YMJAT912013380` (Valencia, 2026-11-29). The carrier is a GUESS from the prefix. If there is no record, skip this bill.
6. Hapag-Lloyd (`hapag-lloyd.com`, tracing): `HLCUSGN2609BTNU1`, `HLCUSGN2609BTPV4`, `HLCUSGN2609BTPY7`, `HLCUSGN2609BTOJ6`, `HLCUSGN2609BTPS0` (one shipper, Vietnam furniture, all 2026-12-03). If the full number gives no record, enter it without the first 4 letters.
7. Write down for each bill: place of delivery, rail ramp if there is one, the dates of gate out and empty return, or "no record".
8. Optional second way for the 2 India bills: the ICEGATE page "Manifest Details" of step 3 gives the destination port code (site `INMUN1` for the Mundra bill; the site of the cotton fabric bill is not verified).

How to read the result:

Count groups, not bills: the 5 Hapag-Lloyd bills are one group if their places are equal. The largest count is 7 groups. The 2 bills of Solitaire Logistic are the nearest to the lot; the session gives them more weight. All numbers are GUESS (sensitivity of section 0.49).
- 0 groups with delivery at Chicago: other clients of the forwarder at Norfolk do not use the Chicago ramp. T to approximately 4.5 to 5, B from 64% to approximately 70 to 72%, A to approximately 80%.
- 1 group at Chicago: no change.
- 2 groups or more at Chicago: T to approximately 2 to 2.3, B to approximately 50 to 54%, A to approximately 67 to 70%.
- Fewer than 5 groups readable: no change; give the rows to the session.
Limit: the sample is small, and most rows are furniture and aircraft parts, not sports goods.

State of the evidence: CONFIRMED (checked today in the stored file): the 11 bill numbers are in `data/shipments.jsonl` with consignee ASF GLOBAL LLC and port Norfolk. CONFIRMED: the CMA CGM page and the Ocean Network Express page gave an inland place of delivery to a person on 2026-12-09 and 2026-12-10. GUESS: that the ZIM, Yang Ming and Hapag-Lloyd pages show the inland place; the carrier of the bill YMJAT912013380; all reading thresholds. Idea of critic 1; not tested by a critic.

### Step 46. Panjiva through a library that holds the licence: New York Public Library consultation, or your own university login (added 2026-12-10, round 53)

Value: medium. When: Book now (free slots before 2027-01-09 can be few). Do the searches only if step 42 gave no buyer name: the 2 steps ask for the same record.

Time and cost: 10 minutes to book. 30 minutes for the consultation. Free.

Needs: A booking with a library (a message; decision of the person). A search snippet of an NYPL page says that a library card is not required (LIKELY). The university way needs an account that you have already. No payment.

Why: The library holds the licence, so the person needs no own account, and step 9 has Panjiva only "if you have an account". A row with the buyer name on the India export side gives the proof or closes B.

1. Open `libguides.nypl.org/az/panjiva` and read the access rule. Search snippets say: access only through a virtual consultation with a librarian of the Thomas Yoseloff Business Center. One line of the same guide says "Available only while at the Library". The 2 lines do not agree: ask the library.
2. Book at `libcal.nypl.org/appointments/snfl-business`. Write the true purpose: private research on one public shipping record. Put 2 questions into the booking text: "Does Panjiva have India export shipment rows of September 2026? Do they show the foreign buyer?" If the library says that the service is not for this purpose or not for your place of residence, stop.
3. Search 1 (control): India export data, consignee `ANDYMARK`, 2025-11-01 to 2026-01-31. The air sample of 2025-12-09 (shipping bill `7708508`) must show. If no row shows, Panjiva has no buyer names for India: stop.
4. Search 2: India export data, shipper `SPORTING SYNDICATE INTERNATIONAL`, 2026-09-01 to the newest date. Look for the row of 2026-09-17 (shipping bill `6932765`, invoice `SSI/26-27/EX5464`, 681 cartons).
5. Search 3: India export data, the same shipper, 2025-12-01 to the newest date. Write down each US buyer name (this is step 44).
6. Search 4: US import data, bill `CMDUCEI0349988`, then container `FSCU8311034`. Open each row (master bill and house bill).
7. Search 5 (the search of step 9): US import data, notify party that contains `1900 E NORTH` or `KOKOMO`, with consignee `ASF GLOBAL`, from 2026-10-01.
8. Write down for each row: buyer or consignee name and address, notify party, house bill number, quantity and unit, unit price, value, weight, ports, goods text.
9. University way: use only your own login. Read the licence first. If it permits academic work only, do not use it. Do NOT use the login of a different person. PIERS or Datamyne are also of use if the library has them.

How to read the result:

Chance of a row with a buyer name: approximately 4 to 7% (GUESS: a slot before kickoff and a librarian who runs the searches 35 to 45%; India rows of 2026-09 with buyer names 15 to 20%).
- Buyer ANDYMARK or FIRST: A to approximately 99%, B to approximately 99%.
- A different buyer name: B to approximately 1%, A to approximately 35%.
- A notify party at Kokomo on a bill of ASF Global at Norfolk in November 2026: give the row to the session (strong plus for B).
- Only the US house bill row with an empty consignee field: no change (FINDINGS 0.47 gives this fact a likelihood ratio of 1.0).
- The control search gives nothing: no change. The step is then closed for Panjiva.

State of the evidence: CONFIRMED (search snippets, also 1 search of the judge today; no page opened): the NYPL guide lists Panjiva with access through a virtual consultation with a business librarian; a booking page exists. Not resolved: the line "Available only while at the Library", and who can book. CONFIRMED: university licences use named accounts, so a visitor gets no access. GUESS: that Panjiva has India export rows of 2026-09 with the buyer name.

### Step 47. Local Kickoff hosts: public posts, host pages and the pick-up email of your own team about the sealed kit pallets (3 candidates merged) (added 2026-12-10, round 53)

Value: small. When: First the base-rate check (now, 10 minutes). Then 1 pass each week from 2026-12-21, and 1 pass from 2027-01-06 to 2027-01-08. After the FIRST box post (approximately 2027-01-06) a photo has value only for a label.

Time and cost: 10 to 20 minutes for each pass, 3 or 4 passes. Free.

Needs: Instagram, Facebook and X show little without an account (decision of the person). The host pages and Bluesky need no account. No message.

Why: No present step reads the receiving side: the sealed pallets at the local Kickoff sites. A photo with a scale gives the size class of the Season Specific box before the FIRST post, and it is the only source if FIRST gives no size in 2027.

1. Base-rate check first: on Instagram, Facebook, X and Bluesky search `kickoff kits arrived`, `kits are here FRC`, `"kit of parts" pallets`, `KOP pallets` for 2025-12-15 to 2026-01-09 (season 2026). If no host showed sealed boxes then, do only the pass of 2027-01-06 to 2027-01-08.
2. Open the public FIRST list of Kickoff sites (`firstinspires.org/kickoff-calendar` or the Kickoff page of `firstinspires.org`). Write down 10 to 20 hosts: your own host, universities, district sites, sites outside the USA.
3. Open the social page of each host and of the host team. Read the posts from 2026-12-21.
4. Search on each platform, newest first: `kickoff kits arrived`, `kits are here FRC`, `"kit of parts" pallets`, `KOP pallets`, `"season specific" box`, `BIOCORE kickoff kits`, `"kit pickup" kickoff 2027`, `kickoff 2027 "what to bring"`. Other languages: `kickoff kitleri geldi`, `kits do kickoff chegaram`, `llegaron los kits kickoff FRC`, `FRC 套件 到了`.
5. In each photo of sealed pallets, find the cardboard box that is not a Black Tote (approximately 27 x 17 x 15 in; the session verifies this size before it uses it as a scale) and not the long drive base box (approximately 7 x 7 x 33 in). This is the Season Specific box. Write down: its size against the tote, the count of boxes in one layer, each printed word. If a label is readable, write down only the weight and the sender town.
6. Read the Kickoff page of your host and of your regional partner, and the pick-up email that your own team got. Copy each sentence about: the count of boxes for each team, a box size or weight, the words pump, needle, inflate, "bring".
7. Save a screenshot of each hit with the date and the address of the post.
8. Do NOT ask a host or a volunteer to open, measure, weigh or photograph a box, or to tell what is inside. Do NOT open, lift or weigh a box. Read only what hosts publish or send to your team.

How to read the result:

Chance of a photo with a usable scale: approximately 5 to 10%. Chance of a readable label: approximately 1%. Chance of a pump or inflation word in a host text: approximately 1% (hosts do not know the piece). All GUESS. Each size reading is "Systemcore not corrected" and has half the strength of the box rule of section 0.40 Part 2.
- Box clearly smaller than the 2026 box, 0.9 cubic feet or less (the 2026 box was 18.25 x 12 x 11 in, approximately 1.39 cubic feet): likelihood ratio approximately 1.35. $3.17 \times 1.35 = 4.28$, A to approximately 81%, B to approximately 68%.
- Box as large as the 2026 box or larger: likelihood ratio approximately 0.85 (weak, because the controller is in the box). A to approximately 73%, B to approximately 61%.
- A pump, a needle or the word "inflate": likelihood ratio approximately 2.2. A to approximately 87%, B to approximately 74%.
- A sender town on a label: it answers the question of step 26 for 2027. Kokomo or New Hampshire gives no change. A town near Chicago makes B go up.
- No photo: no change (the usual condition).

State of the evidence: CONFIRMED (search snippets of the lanes and the critics): FIRST gives the kits at local Kickoffs and delivers them there for free; a public Kickoff calendar page exists; hosts publish pick-up pages. LIKELY: some pallets arrive in the middle of December and most in the week of 2027-01-04. GUESS: that hosts post photos of sealed pallets. 5 searches (3 of the lanes, 1 of each critic) found no such post for any season; search engines do not index these platforms well. The Black Tote size is from a candidate and is not in the project files.

### Step 48. AndyMark email list: read the emails of last season in your own mailbox, then subscribe and read to kickoff (added 2026-12-10, round 53)

Value: very small. When: Part 1 now. Subscribe now. Read each email to 2027-01-09.

Time and cost: 5 minutes for part 1, 2 minutes to subscribe, 1 minute for each email. Free.

Needs: An email address given to AndyMark (decision of the person). Part 1 and part 4 need a mailbox or an order that you have already. No message to the company.

Why: The email list of the seller is a channel that no script and no present step reads (the tracker reads only the FIRST emails). The cost is some minutes, and part 1 shows at no cost if this channel gave early data last season.

1. If you are an AndyMark customer: search your mailbox for the sender AndyMark, 2025-11-01 to 2026-01-09. Write down the date and subject of each email, and each sentence or photo about the 2026 piece (FUEL) before 2026-01-10.
2. If those emails had no data on the piece before kickoff: expect nothing in 2027. Then read only the subjects and search the text for pump, needle, inflate, deflated.
3. Subscribe: the email field at the bottom of `andymark.com`, or the option for news in a customer account. If the page has no such field, the step ends. Read each email on the day it comes. Look for: pump, needle, inflate, gauge, deflated, "ships flat", bundle, "ships in", a box count or a shipping weight for am-5901, a new accessory.
4. If your team has a pre-order of am-5901: read the order confirmation and each order update email. Copy the item lines, the name of the shipping method, and each text about a count of boxes or a separate shipment. Do not send your address.
5. Give back the text and the pictures of each email with such content.
6. Do NOT place an order for this step. Do NOT ask AndyMark staff about the piece (that is step 36 and a separate decision).

How to read the result:

Chance of new data on the piece before kickoff: approximately 1 to 2% (GUESS). AndyMark knows what is secret, so the emails most probably repeat the product page.
- The words inflate, pump, needle or deflated about the 2027 piece: likelihood ratio approximately 2.2. A from 76% to approximately 87%, B to approximately 74%.
- A shipping weight or a box count of a pre-order: give it to the session (it limits the mass of one piece and helps to decide between approximately 16,500 and approximately 32,000 balls).
- No email with such content: no change (the usual condition).

State of the evidence: LIKELY: AndyMark has an email list (normal for its shop type). GUESS: the place of the sign-up field (the searches of the lanes and of critic 1 found no sign-up page and no archive). CONFIRMED (FIRST posts): AndyMark handled the pre-orders of 2025 and 2026 and told customers the shipping dates.

### Step 49. US customs rulings database (CROSS) in a browser (2 candidates merged; do last) (added 2026-12-10, round 53)

Value: very small. When: One pass on 2027-01-04 (rulings come out with a delay of some weeks; 2 public copies were searched on 2026-12-09).

Time and cost: 5 to 10 minutes. Free.

Needs: Nothing. No account, no message.

Why: FINDINGS 0.21 named this search as an optional step, the site refuses scripts (HTTP 403), and HUMAN_STEPS.md does not have it. A hit gives a full product text (shape, size, weight, material, origin), but the base rate is near zero.

1. Open `https://rulings.cbp.gov` in a browser. Sort by date, newest first. Set the date from 2025-06-01 if the form has a date filter.
2. Search one after the other: `AndyMark`, `"FIRST Robotics"`, `"robotics competition"`, `"game piece"`, `"scoring element"`, `rugby`, `oval ball`, `football India`.
3. Search the tariff number `9506.62` and read the titles of the rulings of 2026.
4. For each ruling about a ball or a game item for a robot contest, write down: ruling number, date, the firm or broker that asked, the product text (shape, size, weight, material, use), the country of origin, the tariff number.
5. Give back the list, or the word "nothing".

How to read the result:

Chance of a hit: approximately 1% (GUESS). AndyMark has 0 rulings and FIRST has 1 (2015). A rugby ball has a settled code (9506.62.4040), so a firm has little reason to ask.
- A ruling for a custom oval inflatable ball from India for a robot contest: A above 95%, B to approximately 80%.
- A ruling for a different item for a robot contest (foam, plastic, a round ball) for AndyMark or FIRST: A below approximately 10 to 15%.
- Nothing: no change (likelihood ratio approximately 1.0).

State of the evidence: CONFIRMED: the site is public and has a keyword search; it gave HTTP 403 to the script (source list row 40). CONFIRMED (search snippets): rulings of 2026 about sports balls are in the database (N361634 of 2026-06-05). GUESS: that a ruling for the piece exists.

### Step 50. Control test: checkout prices of the 2026 kit of FUEL balls (added 2026-12-10, round 53)

Value: small to medium. Time: 5 minutes. Cost: free. Needs: the checkout page of the store (your decision; no order, no payment). A script does not do this.

Why: the checkout prices of item am-5901 give exact billed weights: 5 lb for the kit pack and 11 lb for the 1/5 field pack. It is not known if these are weights that the store typed, or weights from the box size. The 2026 kit of FUEL balls is a known case: 4.74 lb of balls, a typed weight of 7 lb, and a box that bills as 17.3 lb by its size.

1. Put 1 kit of the 2026 FUEL balls (item am-5801, the kit quantity) in the cart. Use the same destination as for your screenshots of am-5901.
2. Go to the page with the shipping methods. Do not pay.
3. Write down or make a screenshot of each shipping method and its price. The most useful ones are FedEx Standard Overnight and FedEx Priority Overnight.
4. Remove the item from the cart.

How to read the result: I calculate the billed weight from the 2 overnight prices. 7 or 8 lb means that the store uses typed weights. Then 5 lb and 11 lb are near the true weights of the 2027 packs, and a size 5 ball agrees with a kit of 3 or 4 balls. 17 or 18 lb means that the store uses box sizes. Then the 2027 kit box is 11.4 liters or smaller and the 1/5 field box is 25.1 liters or smaller. A large foam ball does not fit such boxes, and a ball without air does.

### Step 51. Place of delivery of 3 lots with goods text that cannot be read (added 2026-12-10, round 55)

Value: small (each lot has a chance below 0.5%, but a place near Chicago or in Indiana changes that much). Time: 10 minutes. Cost: free. Needs: nothing (no account).

Why: an audit of all 217 stored records with a hidden buyer found 3 lots whose goods cannot be read. The carrier tracking page shows where each lot went.

1. Evergreen (`shipmentlink.com`, "Cargo Tracking", by bill of lading): enter `003601341738` (full number `EGLV003601341738`; maker Build Ray, Taiwan; Kaohsiung to Los Angeles, 2026-11-17).
2. Ocean Network Express (`one-line.com`, "Cargo Tracking"): enter `SZPGY9048300` (full number `ONEYSZPGY9048300`; Welfull Group, China; Yantian to Long Beach, 2026-12-01).
3. CMA CGM (`cma-cgm.com`, "Tracking"): enter `CHN4142742` (Shanghai to Norfolk, 2026-12-02). This bill is also in step 45.
4. Write down for each: the place of delivery, each rail move, the weight and the count of containers if the page shows them.
5. Use only these 3 numbers. Do not try other numbers.

How to read the result: a place of delivery at Chicago, Indianapolis or Kokomo makes the lot a real candidate (give it to the session). A different place closes the lot.

## Steps that are done or closed

| Step | Result |
|---|---|
| Step 1, CMA CGM tracking | Done 2026-12-10: Norfolk, then train to Chicago. A truck took the box on 2026-11-16 at 06:59 and brought it back empty at 16:33. No consignee name. B went from 35% to 64%. |
| Step 3, India manifest search | Done 2026-12-09: 681 cartons, 7,831.5 kg (11.50 kg for each carton), destination Chicago. No buyer name. Approximately 16,500 balls of normal mass, or approximately 32,000 light balls. Step 20 (invoice value) or step 12 (count) decides between the two. |
| Step 17, shipping prices in the AndyMark cart | Done 2026-12-10 (a person read the 2 packs for one destination): the billed weights are exactly 5 lb (kit pack) and 11 lb (1/5 field pack). No change of the estimates. `FINDINGS.md` section 2.1.1. Step 50 follows from it. |
| Step 5, Onshape public search | Done 2026-12-10: 27 team documents. None of FIRST or AndyMark. |
| Step 6, USPTO trademark search | Done 2026-12-10: 3 searches. No filing for a game piece. |
| Step 7, India statistics | Closed 2026-12-10: the public page gives Punjab to all countries only (September 2026: Rs. 16.188 crore). It ignores the country USA when a state is selected. It has no district, no count, and no data after September 2026. It cannot show the lot. |
| Step 8, container search in India | Done 2026-12-10: 12.25 t gross at the Mundra terminal. The box was filled on 2026-09-19. The vessel left approximately 8.5 days late. |
| PortExaminer search form | Closed 2026-12-10: records from 2012 to 2015 only. No bill of 2026. The 2 mark searches gave nothing and mean nothing. |
| Step 12, India export data sites | Done 2026-12-10 without an account: Volza, Seair, Eximpedia, Cybex and Export Genius show nothing of use. Zauba has US sea bills to 2026-10-30 and a free search in the goods text. New fact: a second lot of the maker on the route Mundra to Norfolk (2026-09-25, a different forwarder and a different order number form). The buyer of the 681-carton lot is still hidden. Step 38 follows from this. |
| Step 13, social pages of the maker and of the India forwarder | Done 2026-12-10: Facebook, Instagram and LinkedIn of Sporting Syndicate, Instagram of its brand Synco, LinkedIn of Solitaire Logistic. No oval ball, no word about FIRST or AndyMark, no post about a container to the USA. |
| ImportInfo page of AndyMark (no account) | Done 2026-12-10: no visible bill after 2026-02-03. Step 18 (with an account) is still open. |
| ONE tracking of the Sporting King bill | Done 2026-12-09: Columbus, Ohio. This lot is not AndyMark's. |
| ICEGATE search by shipping bill `6932765` | Done 2026-12-09: "No Record Available" at 5 locations. |
| ImportYeti public pages | Done 2026-12-08: nothing. The bill pages need a paid account. |
| ImportDoor free account | Done 2026-12-09: the bill details are in a paid plan. The data stopped at October 2026. |
| Step 22, China customs statistics | Done 2026-12-10: exports from China to the United States of 3 codes, August to October 2026 against 2025. All 3 codes rose, the toy code the most. The rise is general. One lot is less than 1% of a month of a ball code. No effect (likelihood ratio 1.0). |

## What comes without a person

- The tracker reads the FIRST pages, the AndyMark listing and the forwarder pages 2 times each day.
- FIRST post about the kit boxes: approximately 2027-01-04 to 01-08.
- US Census files of November 2026: 2027-01-07.
- India export statistics of October 2026: not published on 2026-12-10.

### Step 52. Watch the FIRST video "Coffee with Collin - New Match Start Process" (added 2026-12-11, round 57)

Why: FIRST posted it on 2026-12-07 on its FRC YouTube channel. It shows the filming of BIOCORE matches. A field element or a game piece can be visible in the background. A script cannot watch it (YouTube shows a bot check).

How:
1. Open YouTube in a browser and search for "Coffee with Collin New Match Start Process" on the channel FIRST Robotics Competition (video id lB8P-D_10a8).
2. Watch the full video at 0.5x speed. Pause at each wide view of the field.
3. Write down each object that is not a normal field part: shape, size against a person or a robot, color, and the time in the video.

What to send back: the time and a short description of each object, or "nothing seen". Do not send screenshots with faces or names of persons.
