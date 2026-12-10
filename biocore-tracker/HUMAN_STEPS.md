# Steps that a person must do

Date: 2026-12-10. Kickoff: 2027-01-09.

The scripts cannot do these steps. The sites refuse scripts, or they have a captcha, or they need an account or a payment.

**How to give the result back:** copy the text of the result page, or make a screenshot. Put it into the tracker session. The session then calculates the estimates again.

**The two questions**

- A: is the piece the rugby-shape inflatable ball from Sporting Syndicate International (India)? Estimate now: approximately 76% (after the results of 2026-12-10; before: 57%).
- B: is the container that came to Norfolk on 2026-11-09 for AndyMark? Estimate now: approximately 64% (before: 35%).

**State on 2026-12-10:** steps 1, 3, 5, 6 and 8 are done. Step 7 is done in part. The open steps are 2, 4, 9, 10, 11 and the new steps 12 to 25. The results are in the table "Steps that are done or closed" and in `FINDINGS.md` section 0.47.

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
| PortExaminer search form | Search `SSI/26-27` or `ABDCS2600K` in the marks, and `ASF GLOBAL` as importer. First see if the site has bills of 2026. |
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
| 22 | China customs statistics | 20 minutes | Small |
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
2. The AndyMark page of am-5901: a screenshot of the full page with the picture.
3. The FIRST season page (FIRST CANOPY): a screenshot of the game art.

### Step 22. China customs statistics

1. Open `http://stats.customs.gov.cn/indexEn` (it has a captcha).
2. Select: export, partner United States, months August to November 2026, codes `95066210`, `95066290`, `95030089`.
3. Write down quantity and value for each month. Do the same months of 2025 for comparison.

How to read the result: this step only tests the rival idea "a maker in China". A step up in late 2026 is a small minus for A.

---

### Step 23. CMA CGM inland points

1. Open `cma-cgm.com` in a browser. Look for the page that lists inland services or rail ramps for the port of Norfolk (words: "intermodal", "inland", "rail ramps", "Norfolk").
2. Read whether Indianapolis is in the list for Norfolk.
3. Give back: yes or no, and a screenshot.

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

## Steps that are done or closed

| Step | Result |
|---|---|
| Step 1, CMA CGM tracking | Done 2026-12-10: Norfolk, then train to Chicago. A truck took the box on 2026-11-16 at 06:59 and brought it back empty at 16:33. No consignee name. B went from 35% to 64%. |
| Step 3, India manifest search | Done 2026-12-09: 681 cartons, 7,831.5 kg (11.50 kg for each carton), destination Chicago. No buyer name. Approximately 16,500 balls of normal mass, or approximately 32,000 light balls. Step 20 (invoice value) or step 12 (count) decides between the two. |
| Step 5, Onshape public search | Done 2026-12-10: 27 team documents. None of FIRST or AndyMark. |
| Step 6, USPTO trademark search | Done 2026-12-10: 3 searches. No filing for a game piece. |
| Step 7, India statistics | Closed 2026-12-10: the public page gives Punjab to all countries only (September 2026: Rs. 16.188 crore). It ignores the country USA when a state is selected. It has no district, no count, and no data after September 2026. It cannot show the lot. |
| Step 8, container search in India | Done 2026-12-10: 12.25 t gross at the Mundra terminal. The box was filled between 2026-09-15 and 2026-09-19. The vessel left 8 days late. |
| ImportInfo page of AndyMark (no account) | Done 2026-12-10: no visible bill after 2026-02-03. Step 18 (with an account) is still open. |
| ONE tracking of the Sporting King bill | Done 2026-12-09: Columbus, Ohio. This lot is not AndyMark's. |
| ICEGATE search by shipping bill `6932765` | Done 2026-12-09: "No Record Available" at 5 locations. |
| ImportYeti public pages | Done 2026-12-08: nothing. The bill pages need a paid account. |
| ImportDoor free account | Done 2026-12-09: the bill details are in a paid plan. The data stopped at October 2026. |

## What comes without a person

- The tracker reads the FIRST pages, the AndyMark listing and the forwarder pages 2 times each day.
- FIRST post about the kit boxes: approximately 2027-01-04 to 01-08.
- US Census files of November 2026: 2027-01-07.
- India export statistics of October 2026: not published on 2026-12-10.
