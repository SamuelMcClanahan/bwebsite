# Steps that a person must do

Date: 2026-12-10. Kickoff: 2027-01-09.

The scripts cannot do these steps. The sites refuse scripts, or they have a captcha, or they need an account or a payment.

**How to give the result back:** copy the text of the result page, or make a screenshot. Put it into the tracker session. The session then calculates the estimates again.

**The two questions**

- A: is the piece the rugby-shape inflatable ball from Sporting Syndicate International (India)? Estimate now: approximately 57%.
- B: is the container that came to Norfolk on 2026-11-09 for AndyMark? Estimate now: approximately 35%.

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
| 1 | CMA CGM container tracking | 5 minutes | free | Very large for B |
| 2 | CBP records request (FOIA) | 15 minutes | 0 to 100 USD | Can give the proof. The answer is slow. |
| 3 | India customs manifest search | 10 minutes | free | Medium (the weight of one carton) |
| 4 | Taiwan customs statistics | 20 minutes | free | Medium (shows a competing lot from Taiwan) |
| 5 | Onshape public search | 5 minutes | free | Small chance, but a hit shows the piece |
| 6 | USPTO trademark search | 10 minutes | free | Small |
| 7 | India trade statistics by district | 10 minutes | free | Small |
| 8 | Container search in India | 10 minutes | free | Small |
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

## Steps that are done or closed

| Step | Result |
|---|---|
| ONE tracking of the Sporting King bill | Done 2026-12-09: Columbus, Ohio. This lot is not AndyMark's. |
| ICEGATE search by shipping bill `6932765` | Done 2026-12-09: "No Record Available" at 5 locations. |
| ImportYeti public pages | Done 2026-12-08: nothing. The bill pages need a paid account. |
| ImportDoor free account | Done 2026-12-09: the bill details are in a paid plan. The data stopped at October 2026. |

## What comes without a person

- The tracker reads the FIRST pages, the AndyMark listing and the forwarder pages 2 times each day.
- FIRST post about the kit boxes: approximately 2027-01-04 to 01-08.
- US Census files of November 2026: 2027-01-07.
- India export statistics of October 2026: not published on 2026-12-10.
