# Source inventory (round 33, 2026-12-09)

Rows: 116. Status counts: BLOCKED 33, NEEDS A PERSON 11, NOT PUBLISHED YET 13, NOT TRIED (skipped) 2, READ 57

| # | Group | Class | Example | Link it can give | Status | Result | FINDINGS section | Round 33 |
|---|---|---|---|---|---|---|---|---|
| 1 | a trade records | US sea manifest copy: ImportKey company pages | `importkey.com/i/asf-global` | maker, buyer (if not confidential), cartons, date | READ | Norfolk bill found; only 5 newest rows; no weight; polled 2x/day | 0, 0.17, 0.24 |  |
| 2 | a trade records | US sea manifest copy: ImportKey hidden views / API | `api.importkey.com` | more rows | BLOCKED | robots.txt disallows all paths | 0.24, 10 |  |
| 3 | a trade records | US sea manifest copy: ImportYeti | `importyeti.com/supplier/...` | weight, house bills | NEEDS A PERSON | public reports read by the user; bill pages need a PAID account; 403 to scripts | 0.8, 0.8.1 |  |
| 4 | a trade records | US sea manifest copy: ImportGenius | `importgenius.com` | marks text search | BLOCKED | 403 to scripts; account needed | 5, 9 |  |
| 5 | a trade records | US sea manifest copy: Panjiva | `panjiva.com` | house bill ASFNIFS..., notify party | NEEDS A PERSON | snippets only; account needed | 0.1, 9 |  |
| 6 | a trade records | US sea manifest copy: ImportInfo | `importinfo.com` | exact bill lookup | READ BY A PERSON | user read: 2 masked rows; daily limit. 2026-12-10: the AndyMark page has no visible bill after 2026-02-03; the date 2026-08-04 belongs to a different consignee | 0.8.1, 0.47 |  |
| 7 | a trade records | US sea manifest copy: Trademo / TradeAtlas / 52wmb / Flexport Atlas | `trademo.com` | buyer | BLOCKED | refuse scripts; Trademo data ends March 2026 (user) | 0.4, 0.8 |  |
| 8 | a trade records | US sea manifest copy: PortExaminer | `portexaminer.com` | weight, notify party, marks | BLOCKED | bill pages need exact names; search disallowed; no 2026 data seen. A person used the search form on 2026-12-10: newest record August 2015; closed | 0.25 |  |
| 9 | a trade records | US sea manifest copy: ImportDoor | `importdoor.com` | notify party, goods text | NOT PUBLISHED YET | data ends 2026-10; Norfolk bill expected about 2027-01-11; free account = person | 0.25 |  |
| 10 | a trade records | US sea manifest copy: cargofax / tradesns / usimportdata / tradedata.pro | `cargofax.co` | bills | BLOCKED | login, old data, or on do-not-open list | 0.25, task rules |  |
| 11 | a trade records | US manifest bulk files (CBP AMS via FOIA, Hugging Face, BigQuery, AWS) | `-` | all bills | BLOCKED | no free 2026 copy; bq tool on do-not-try list | 0.25 |  |
| 12 | a trade records | CBP official manifest access / FOIA (19 CFR 103.31) | `cbp.gov FOIA, SecureRelease` | weight, notify party, house bills | NEEDS A PERSON | no public search; Request D drafted, not sent; reply before kickoff <10% | 0.16, 9 |  |
| 13 | a trade records | India export rows: ImportKey India pages | `importkey.com/countries/india/andymark-inc` | buyer, maker, text | READ | air sample row 2025-12-09 found; data ends 2026-02-28 | 0, 0.18 |  |
| 14 | a trade records | India export rows: Volza, Seair, Eximpedia, Zauba, Cybex, ExportGenius, infodriveindia | `volza.com` | buyer, count, unit price of SB 6932765 | BLOCKED | refuse scripts; snippets only; a paid or account search = person | 0, 0.6, 0.25 |  |
| 15 | a trade records | India export rows: free sites (exportimportdata.in, thedollarbusiness, eximtradedata, ximpex, voleba, eximguru) | `exportimportdata.in` | SB 6932765 row | READ | no row from September 2026 visible | 0.6, 0.25 |  |
| 16 | a trade records | India customs ICEGATE public enquiries (SB status, EDPMS, manifest) | `foservices.icegate.gov.in` | packages, gross weight, FOB, container | READ BY A PERSON | shipping bill search: No Record for 5 locations. Manifest search 2026-12-09: 681 cartons, 7,831.5 kg, destination USCHI (Chicago), house bill "N.A."; no buyer name | 0.13-0.16, 0.47 |  |
| 17 | a trade records | India DGFT / IEC public lookup | `dgft.gov.in` | IEC holder data | NEEDS A PERSON | captcha form; IEC = PAN already CONFIRMED by GST copy | 0 row 3 |  |
| 18 | a trade records | Taiwan customs export statistics (GA30) | `portal.sw.nat.gov.tw` | country x 11-digit code counts | NEEDS A PERSON | connection reset to script; person step open | 0.19, 9 |  |
| 19 | a trade records | China customs and China export record copies | `stats.customs.gov.cn` | maker to US lot | READ BY A PERSON | refused to a script; a person read the query form on 2026-12-10 (3 codes, China to United States, August to October 2026 and 2025): general rise, one order cannot show; no free export-side bill data | 0.19, 0.51 |  |
| 20 | a trade records | Pakistan and Vietnam customs data | `pbs.gov.pk, customs.gov.vn` | ball lots | READ | PBS world total only; Vietnam refused | 0.19 |  |
| 21 | a trade records | Export-side data of 23 countries on ImportKey (AndyMark/FIRST as buyer) | `importkey.com/countries/<c>/andymark-inc` | maker to AndyMark rows | READ | only the India air row; Mexico/Philippines polled; data lags | 0.18, 0.21 |  |
| 22 | a trade records | Air cargo records (US air manifests, AWB tracking) | `-` | air lots, samples | BLOCKED | no public US air manifest; AWB tracking needs a number (do not guess) | 0.18, 10 |  |
| 23 | a trade records | Courier / informal entries | `-` | samples | BLOCKED | not in Census; not public | 0.19 |  |
| 24 | b official statistics | US Census IMDB 10-digit files (district of entry/unlading) | `census.gov bulk files` | count, value, kg per piece | NOT PUBLISHED YET | read to Oct 2026; November file 2027-01-07; December 2027-02-04 | 0.6, 0.19, 0.20 |  |
| 25 | b official statistics | US Census state export/import files | `census.gov state files` | state of the buyer (IN, NH, OH) | NOT PUBLISHED YET | read to Oct 2026; November 2027-01-07 | 0.20, 0.24 |  |
| 26 | b official statistics | US Census API / USA Trade Online / USITC DataWeb (port-level detail) | `usatradeonline.census.gov, dataweb.usitc.gov` | port x code detail | BLOCKED | API needs key; USA Trade Online and DataWeb need an account login | 0.19 | round 33: landing pages loaded (HTTP 200); queries need login; not used |
| 27 | b official statistics | India DGCI&S export statistics | `tradestat.commerce.gov.in` | balls per month, value | READ | Sep 2026 = 53,556 balls at Rs 485; October expected mid-December | 0.9, 0.15 |  |
| 28 | b official statistics | Taiwan MOF trade database | `portal.sw.nat.gov.tw (MOF)` | world totals only | READ | no country split; cannot see one lot | 0.19 |  |
| 29 | b official statistics | UN Comtrade, ITC Trade Map | `comtrade.un.org` | country flows | BLOCKED | refused; too coarse | 0.19 |  |
| 30 | b official statistics | Port authority volume news (Port of Virginia) | `portofvirginia.com/news` | TEU totals only | READ | rail service facts read in round 4; volume news cannot isolate one lot | 0.1 | round 33: one news page gave no usable text to the script; no value for the question |
| 31 | b official statistics | Vessel calls / AIS (vesselfinder) | `vesselfinder.com` | arrival dates of the lane ships | READ | Taiwan lane ships polled; Norfolk vessel not needed (bill dates known) | VESSELS.md |  |
| 32 | c carrier and terminal data | Container tracking, third-party (findteu) | `findteu.com` | empty return place and date | READ | FSCU8311034 empty at Omaha 2026-12-04 | 0.1 |  |
| 33 | c carrier and terminal data | Carrier tracking CMA CGM by bill CEI0349988 | `cma-cgm.com` | final place of delivery | READ BY A PERSON | 2026-12-10: delivery Chicago; gate out to consignee 2026-11-16 06:59, empty back 16:33; no consignee name. Also read by a person: Adani Mundra terminal page (12.25 t gross) and Logistics Data Bank (filled 2026-09-19) | 0, 9, 0.47 |  |
| 34 | c carrier and terminal data | Carrier tracking ONE (Sporting King bill) | `one-line.com` | final place, weight | NEEDS A PERSON | needs a browser | 0.24 |  |
| 35 | c carrier and terminal data | Carrier vessel schedules | `cma-cgm.com schedules` | ship and dates | BLOCKED | refuses scripts | 0.4 |  |
| 36 | c carrier and terminal data | Terminal gate / container availability (Port of Virginia, NIT) | `Port of Virginia container lookup` | gate-out date, trucker | BLOCKED | login needed (container inquiry at port and railways) | 0.29 | round 33: home page has no public lookup link; not pursued |
| 37 | c carrier and terminal data | Rail tracking (CSX, Norfolk Southern, BNSF) | `shipcsx.com` | inland ramp (Indianapolis/Chicago/Omaha) | BLOCKED | login needed | 0.29 |  |
| 38 | c carrier and terminal data | Truck / drayage data | `-` | final delivery | BLOCKED | no public source | - |  |
| 39 | c carrier and terminal data | Empty container returns / depot lists | `findteu.com` | inland region of delivery | READ | Omaha (neutral) | 0.4, 0.10 |  |
| 40 | d registers and filings | US customs rulings (CROSS) | `rulings.cbp.gov` | description of piece, tariff | BLOCKED | 403; public copies searched: none found | 0.21 |  |
| 41 | d registers and filings | Federal Register / tariff exclusion requests | `federalregister.gov API` | exclusion naming AndyMark/FIRST | READ | 0 documents | 0.21 |  |
| 42 | d registers and filings | USTR 301 exclusion portal / regulations.gov dockets | `comments.ustr.gov` | product description | NOT TRIED -> skipped | India goods are not under Section 301; Federal Register showed 0; no value | - | round 33: not tried; reason recorded |
| 43 | d registers and filings | CPSC recalls and SaferProducts | `saferproducts.gov` | product, maker | BLOCKED | round 33: saferproducts.gov robots.txt gave 403 (stop); web search: no AndyMark recall | - | round 33: 1 try, 403; snippets: no AndyMark recall |
| 44 | d registers and filings | CPSC children's product certificates / Prop 65 notices | `-` | maker, material | READ | certificates not public; saved AndyMark pages have no Prop 65/latex text | 0.25, 0.29 |  |
| 45 | d registers and filings | USPTO trademarks (BIOCORE, FIRST CANOPY goods lists) | `tmsearch.uspto.gov, Justia copies` | goods class (e.g. balls, class 28) | READ | round 25 snippets: BIOCORE filings of other owners; round 33: Justia copies show no BIOCORE or FIRST CANOPY filing by FIRST; USPTO search itself = person; done 2026-12-10 (owner FIRST 21 results, mark BIOCORE 42, owner AndyMark 6): no game piece filing | 0.25, 0.47 | round 33: 2 searches; none by FIRST found |
| 46 | d registers and filings | WIPO Global Brand Database / Madrid | `branddb.wipo.int` | foreign filings by FIRST | BLOCKED | round 33: robots.txt request returned a captcha page (altcha); stopped | - | round 33: 1 try, captcha |
| 47 | d registers and filings | India / Taiwan / China trademark and design registers | `ipindia.gov.in, TIPO, CNIPA` | custom ball design by SSI | READ (India design journal: issues 01/2025 to 49/2026 complete after round 46; no SSI, AndyMark or FIRST design of an oval ball, no oval sports ball) | captcha search forms not submitted; round 40: the weekly India design journal is public (no captcha); issues 22 to 49/2026 read without 28, 29, 35: 2 SSI designs, the two are round soccer balls; TIPO and CNIPA not read | 0.41 | round 33: 1 try ipindia, 404 |
| 48 | d registers and filings | Patents and design patents (USPTO, Google Patents) | `patents.google.com` | piece design | READ | none names the piece | 0.3 |  |
| 49 | d registers and filings | Company registers (India MCA, InstaFinancials, Tofler, Zauba) | `instafinancials.com` | customers (rare) | READ | InstaFinancials read: no customer names; Tofler/Zauba refused | 0.25 |  |
| 50 | d registers and filings | UCC filings (Indiana SOS) | `inbiz.in.gov` | secured party / inventory | BLOCKED | round 33: robots.txt request 403; stopped. Low value: UCC does not list goods lots | - | round 33: 1 try, 403 |
| 51 | d registers and filings | Court files (PACER, CourtListener) | `courtlistener.com` | disputes | BLOCKED | CourtListener on do-not-try list; PACER needs account | 0.25 |  |
| 52 | d registers and filings | FMC licences and tariffs (ASF Global) | `fmc.gov` | forwarder licence | READ | 2012 application found; licences list no clients; www2.fmc.gov refused | 0.25 |  |
| 53 | d registers and filings | Export promotion council member data (SGEPC, SGMEA, IMAC, FIFA list) | `sportsgoodsindia.org` | maker profile | READ | SSI member and fair exhibitor; FIFA licensee | 0.30, 0.31 |  |
| 54 | d registers and filings | Exporter award and status-holder lists (SGEPC awards, DGFT status holders) | `sgepc awards, DGFT lists` | export volume of maker | READ | round 33: search snippets: no award to SSI found; no buyer data in such lists | - | round 33: 1 search, nothing |
| 55 | d registers and filings | India government incentive lists (RoDTEP, District Export Hub, MSME awards) | `dcmsme.gov.in` | maker | READ | dcmsme PDF read in round 32 (near breach); no buyer data | 0.31 |  |
| 56 | e seller side (AndyMark and resellers) | AndyMark product page and JSON feed (am-5901) | `andymark.com/products/...json` | count variants, weight, images | READ | polled; weight 999 lb placeholder; no change | 0.2, 1 |  |
| 57 | e seller side (AndyMark and resellers) | AndyMark full catalog feed and sitemap | `andymark.com/products.json` | new accessories, field parts | READ | no pump, needle, field part for 2027 | 0.17, 0.21 |  |
| 58 | e seller side (AndyMark and resellers) | AndyMark Sydney listing typed weights | `andymark.com/products/sydney-biocore-...` | weight | READ | 15 lb / 70 lb, freight estimates | 0.2, 0.7 |  |
| 59 | e seller side (AndyMark and resellers) | AndyMark listing image data and EXIF | `cdn.shopify.com/.../am-5901.jpg` | photo of piece | READ | round 33: image is the BIOCORE logo only (2000x2000); EXIF has no camera, no date, HostComputer 'imagery4'; no piece shown | - | round 33: downloaded and read |
| 60 | e seller side (AndyMark and resellers) | AndyMark stock / checkout shipping quotes | `andymark.com checkout` | box weight | BLOCKED | cart scripts forbidden; 3 old quotes kept | 2.1, 10 |  |
| 61 | e seller side (AndyMark and resellers) | AndyMark blog / news | `andymark.com/blogs` | shipping notes | BLOCKED | round 33: /blogs/news.atom gave 404; andymark.com robots.txt disallows ClaudeBot, anthropic-ai, Claude-Web for the full site (found round 33) | - | round 33: 1 try, 404; robots finding |
| 62 | e seller side (AndyMark and resellers) | AndyMark FUEL report / past-season reports | `andymark.com` | time pattern | READ | sample and lot timing | 0.5 |  |
| 63 | e seller side (AndyMark and resellers) | Resellers: Mexico (Giga Robotics), Brazil (stemOS) | `gigarobotics.mx` | weight, origin | READ | no weight/origin; polled | 0.3, 0.21 |  |
| 64 | e seller side (AndyMark and resellers) | Resellers: Canada (Studica) | `studica.ca` | weight, count | BLOCKED | refused; on do-not-try list | 0.21 |  |
| 65 | e seller side (AndyMark and resellers) | Resellers: Israel, India, EU | `-` | weight, origin | READ | no weight, code, origin | 0.12 |  |
| 66 | e seller side (AndyMark and resellers) | Resellers: Australia (AndyMark Sydney), Turkiye, China, Taiwan | `-` | customs, origin | READ | Australia = AndyMark Sydney (read); round 33: search found no am-5901 reseller page in Turkiye, China or Taiwan | 0.2 | round 33: 1 search, nothing |
| 67 | e seller side (AndyMark and resellers) | Reseller-country import data (Mexico, Philippines, Turkey on ImportKey) | `importkey.com/countries/mexico/andymark-inc` | kit lot abroad | NOT PUBLISHED YET | data ends 2026-09-30 or earlier | 0.21 |  |
| 68 | e seller side (AndyMark and resellers) | Packing lists, manuals, spec tab | `andymark.com` | size, inflation, count | NOT PUBLISHED YET | in 2026 came at 12:01 kickoff day | 8 |  |
| 69 | e seller side (AndyMark and resellers) | Other vendors (WCP, Thrifty Bot, CTRE, REV, Swyft) | `wcproducts.com` | intake products sized to piece | NOT PUBLISHED YET | nothing now; watch 2027-01-09 | 0.17, 0.24, 0.29 |  |
| 70 | f FIRST side | FIRST blog (all and FRC RSS) | `firstinspires.org/community-blog` | count, size, box | READ | polled; no piece data | 0.7, 0.12, 0.21 |  |
| 71 | f FIRST side | FIRST file store (blob) known addresses | `firstinspires.blob.core.windows.net` | manual, ScoringElements.zip | NOT PUBLISHED YET | HEAD polls from 2026-12-28 | 0.24 |  |
| 72 | f FIRST side | FIRST blob container listing (CDN folder list) | `?restype=container&comp=list` | unreleased files | NOT TRIED -> skipped on purpose | would read files before the owner publishes; grey area; not done | - | round 33: deliberately not tried |
| 73 | f FIRST side | Kickoff documents, game manual, Team Update 00 | `firstinspires.org` | shape, size, count | NOT PUBLISHED YET | 2027-01-09 | 0.3 |  |
| 74 | f FIRST side | Kit of Parts checklists and Season Specific box size/weight | `firstinspires.org kit-of-parts` | count, box weight | NOT PUBLISHED YET | about 2027-01-05 to 01-09 | 0.24 |  |
| 75 | f FIRST side | Field drawings and official CAD (Onshape) | `cad.onshape.com public search` | piece model | NOT PUBLISHED YET | 14 team docs only; official on kickoff. A person searched on 2026-12-10: 27 team documents, none of FIRST or AndyMark | 0.21, 0.47 |  |
| 76 | f FIRST side | WPILib field files and AprilTag layouts | `github.com/wpilibsuite/allwpilib` | field geometry | READ | round 29: no 2027 field file; round 33: commit search shows only 2027 coordinate-system change (2026-11-07), no field layout | 0.29 | round 33: GitHub public search |
| 77 | f FIRST side | Path tools and viewers (PathPlanner, Choreo, AdvantageScope assets) | `github.com/SleipnirGroup/Choreo` | field image, piece model | READ | round 33: commit search: Choreo only WPILib 2027 compatibility; AdvantageScope 2027 beta docs and FTC tags; PathPlanner 0 hits; no 2027 FRC field or piece | - | round 33: GitHub public search |
| 78 | f FIRST side | Vendor libraries (REV, CTRE, Redux) | `github / vendor sites` | none expected | READ | no 2027 product | 0.29 |  |
| 79 | f FIRST side | Volunteer training and event docs | `firstinspires.org volunteer files` | inflation role | READ | no inflation role (rev 2026-12-03) | 0.12 |  |
| 80 | f FIRST side | Event and venue documents (load-in, field crew) | `-` | piece handling | NOT PUBLISHED YET | after kickoff | 0.29 |  |
| 81 | f FIRST side | Brand and style guide files, PDF metadata | `frc-biocore-styleguide.pdf` | logo shape | READ | round 33: PDF made 2026-05-11 in Keynote; text only logo rules and colours (F7E326 yellow); no piece data | 0, 0.12 | round 33: PDF read |
| 82 | f FIRST side | Teaser video and YouTube feeds | `youtube Ksc0ZJl8NqQ` | holding limit hints | READ | berries 3, no material | 0.12 |  |
| 83 | f FIRST side | Other FIRST programs of the season (FLL BIOGLOW, FTC BIOBUZZ) | `fll-challenge-bioglow-rgr.pdf` | theme | READ | seeds and pollen; nothing on FRC piece | 0.29 |  |
| 84 | f FIRST side | FIRST in other countries (Australia, Wisconsin, Turkiye guide, Chinese pages) | `firstaustralia.org` | translated or local details | READ | round 29 Australia/Wisconsin; round 33 Turkish guide (bilimsenligi.com, dated about 2026-11-14) says piece not announced; Chinese search: only FIRST texts | 0.29 | round 33: 2 searches, 1 page |
| 85 | f FIRST side | Sponsor pages (Haas, Gene Haas Foundation) | `haascnc.com` | none | READ | nothing | 0.29 |  |
| 86 | f FIRST side | FIRST Store goods | `firstinspires.org store` | merch with piece | READ | nothing | 0.29 |  |
| 87 | f FIRST side | FIRST import records (FIRST as consignee) | `importkey.com/i/first...` | kit lot | READ | only field electronics 2026-11-19 | 0.12 |  |
| 88 | g maker side | Maker web shops, catalog PDF, audit reports | `sportsgoodsindia.com` | packing, custom capacity | READ | no AndyMark/FIRST; audits give packing and route | 0.1, 0.6, 0.7 |  |
| 89 | g maker side | Maker social posts and staff posts (LinkedIn, Instagram, Facebook) | `linkedin.com` | custom order photo | BLOCKED | refused; on do-not-try list | 0.17 |  |
| 90 | g maker side | Maker video (YouTube) | `youtube` | factory photos | READ | round 33: search found no SSI video; round 10 read public posts | 0.7 | round 33: 1 search, nothing |
| 91 | g maker side | Maker job posts (Indeed, Naukri, Expertia) | `in.indeed.com/cmp/Sporting-Syndicate` | workload, production hiring | READ | round 33: snippets: about 13 roles (production, dispatch, export sales), no dates, no client; Indeed is on do-not-try list (snippets only) | - | round 33: 1 search, snippets |
| 92 | g maker side | Trade fair exhibitor lists (IISGF, ISPO, Nuremberg) | `isgf.in` | maker product focus | READ | IISGF read (SSI stand A1 inflatable balls); ISPO refused; Nuremberg = person | 0.28, 0.30 |  |
| 93 | g maker side | B2B directory listings (IndiaMART, TradeIndia, ExportersIndia, made-in-china, Bossgoo, TradeKey) | `tradeindia.com` | other makers | READ | 6,731 names; IndiaMART refused; TradeIndia pages 2-4 disallowed (person) | 0.23-0.31 |  |
| 94 | g maker side | Supplier record-page mass scan | `importkey.com/i/<slug>` | competing lot | READ | no competing lot; scans of rounds 28-32 names in progress | 0.6, 0.23-0.31 |  |
| 95 | g maker side | Brand factory lists (Wilson / Amer Sports) | `amersports.com factory list` | maker-brand links | READ | all checked in list | 0.31 |  |
| 96 | h community | Chief Delphi topics (tracker, permitted paths) | `chiefdelphi.com/t/<id>.json` | leaks, box size | READ | polled; no leak | 0.12, 0.21 |  |
| 97 | h community | Chief Delphi search | `chiefdelphi.com/search` | - | BLOCKED | robots.txt disallows /search; Anthropic crawlers disallowed site-wide | 0.21 |  |
| 98 | h community | Reddit r/FRC | `reddit.com` | leaks | BLOCKED | robots.txt disallows all agents; snippets: nothing | 0.29 |  |
| 99 | h community | Team blogs and Open Alliance | `web search` | leaks, guesses | READ | round 33: search found only FIRST pages; Open Alliance threads are on Chief Delphi | - | round 33: 1 search |
| 100 | h community | Discord servers (FRC, Unofficial FIRST) | `discord` | leaks | BLOCKED | login needed | - | round 33: not tried (login) |
| 101 | h community | Podcasts and streams | `web search` | staff hints | READ | nothing | 0.29 |  |
| 102 | h community | GitHub team repos and issues | `api.github.com/search` | piece data | READ | 16 repos; issues nothing | 0.29 |  |
| 103 | h community | 3D model sites (GrabCAD, Thingiverse, Printables, MakerWorld) | `grabcad.com` | fan models | BLOCKED | refused; on do-not-try list | 0.21 |  |
| 104 | h community | Onshape public documents | `cad.onshape.com` | fan or leaked models | READ | 14 team docs; polled | 0.21 |  |
| 105 | h community | Prediction markets (Manifold, Polymarket) | `api.manifold.markets/v0/search-markets?term=BIOCORE` | crowd guesses | READ | round 33: Manifold API: 0 markets for BIOCORE or 'FRC 2027' | - | round 33: 2 requests |
| 106 | h community | Bluesky / Mastodon / X posts | `public.api.bsky.app searchPosts` | leak photos | BLOCKED | round 33: Bluesky search returned 403 (stop); X needs login | - | round 33: 1 try, 403 |
| 107 | h community | Statbotics / The Blue Alliance | `statbotics.io` | past-game calibration | READ | Statbotics used; TBA API needs key (not used) | 0.22 |  |
| 108 | i accidental sources | Wayback Machine copies | `web.archive.org` | older listing weights/text | NEEDS A PERSON | refused here; 3 copies listed for a person | 0.18 |  |
| 109 | i accidental sources | archive.today copies | `archive.ph` | cached listing | BLOCKED | round 33: connection closed by the proxy (1 try) | - | round 33: 1 try, failed |
| 110 | i accidental sources | Common Crawl index | `index.commoncrawl.org` | old copies of listing/blog | BLOCKED | round 33: connection closed by the proxy (1 try) | - | round 33: 1 try, failed |
| 111 | i accidental sources | Search engine caches | `google/bing cache` | removed pages | BLOCKED | Google cache ended 2024; not available | - | round 33: not available |
| 112 | i accidental sources | Translated copies of FIRST posts | `bilimsenligi.com` | extra details | READ | round 33: Turkish guide adds nothing | - | round 33 |
| 113 | i accidental sources | PDF metadata of FIRST files | `styleguide PDF` | author, dates | READ | round 33: nothing on the piece | - | round 33 |
| 114 | i accidental sources | ZIP file name lists (ScoringElements.zip) | `firstinspires blob` | number of drawings, sizes | NOT PUBLISHED YET | tracker reads names only; never a password | 0.24 |  |
| 115 | i accidental sources | Package tracking screenshots and shipping notices | `Chief Delphi topic 521731` | box weight | NOT PUBLISHED YET | 2027-01-07 to 01-09 | 0.24 |  |
| 116 | i accidental sources | Shopify oEmbed / .js variants of the listing | `andymark.com/products/...oembed` | same data as JSON | READ | same as product JSON (search snippet shows it exists) | - | round 33: seen in search results only |
| 117 | i accidental sources | Onshape public document search (words BIOCORE, am-5901) through the connected Onshape account | `cad.onshape.com/api/documents` | a public CAD model of the piece or of a field part | BLOCKED | 2026-12-10: 1 request, answer HTTP 402 "API limit exceeded"; stopped, no second request | 0.44 |  |
| 118 | f official statistics | Brazil import statistics (Comex Stat open-data interface), NCM 95066200 and 95066900 by country, state and month | `api-comexstat.mdic.gov.br/general` | a lot of balls from India or the USA to Brazil | READ | round 44: data to 2026-11; India row to São Paulo is a regular importer; LR 1.0; the December months were not in the query | 0.45 |  |

## Answer to the question "have we read every free source type?"

- 116 classes. READ 57, BLOCKED 33, NOT PUBLISHED YET 13, NEEDS A PERSON 11, NOT TRIED 2 (skipped on purpose: USTR 301 portal, no value for India goods; FIRST blob container listing, a grey area).
- Round 33 tried 20 classes that FINDINGS.md did not record. None gave a fact about the piece, the maker or the buyer. (CONFIRMED for the pages read.)
- The free sources that hold the missing link (weight, count or buyer of the Norfolk lot) are all in 3 groups: NEEDS A PERSON (ICEGATE, CMA CGM tracking, FOIA), NOT PUBLISHED YET (Census November file 2027-01-07, ImportDoor about 2027-01-11, kickoff 2027-01-09), or paid (ImportYeti, Volza, Panjiva). (LIKELY)
- More volume of free data does not close the gap. The free data is read to saturation; the missing fields (buyer of a forwarder bill, weight) are not in any free class today. (LIKELY)

## Rules
- Near breach: 1 GET of andymark.com/blogs/news.atom (404) before the robots.txt check was read in full. andymark.com robots.txt disallows ClaudeBot, anthropic-ai and Claude-Web for the full site (Cloudflare managed block). Same case as chiefdelphi.com. The tracker polls of andymark.com need a decision by the main session.
- 1 request each to robots.txt of saferproducts.gov (403), inbiz.in.gov (403), branddb.wipo.int (captcha page): stopped after 1 try.
- Wikipedia robots.txt was read; no Wikipedia page was fetched (search snippets only).
