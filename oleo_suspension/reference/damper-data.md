# Damper data for the classic Defender 90/110 (coil-sprung, 1983-2016)

Collected 2026-12-12 by web search and page reading. Purpose: inputs for a quarter-car simulator.

Rules used in this file:

- Every number has its source link. Nothing is estimated. Where a figure was not published, the cell says **not found**.
- **Basis** column: `page` = the page or PDF itself was read. `snippet` = seen only in a search-result summary because the page blocked reading (403 / 429 / certificate error / server error); treat these as unverified until someone opens the page.
- Unit conversions (in to mm, lb/in to N/mm) are marked `conv.` and are plain arithmetic on the published figure.
- Prices are as listed on the day, not checked for stock. UK prices are shown inc / ex VAT where the page gave both.

Sites that could not be read are listed at the end.

---

## 1. Stock / genuine Land Rover dampers

| Item | Value | Basis | Source |
|---|---|---|---|
| Type (Defender Td5 workshop manual, general specification data) | "Telescopic, double-acting non-adjustable" | page | https://workshop-manuals.com/landrover/defendertd5/general_specification_data/brakes/ |
| Bore diameter (same manual) | 35.47 mm | page | https://workshop-manuals.com/landrover/defendertd5/general_specification_data/brakes/ |
| Twin-tube or monotube, gas or plain hydraulic | **not found** (no page read states it for the genuine part) | - | - |
| Rod diameter | **not found** | - | - |
| Damping force figures (any speed) | **not found** | - | - |
| Open / closed length of the genuine parts | **not found** (retailers give only box sizes). Nearest published figure: Bilstein's OE-replacement rear, see row below | - | - |
| Front, 90, to VIN WA159806: STC3766 (supersedes RTC4635, STC288, STC2851) | Genuine Land Rover GBP 184.08 / 153.40; Britpart GBP 24.94 / 20.78; Allmakes GBP 26.46 / 22.05 (page shows two prices per line, taken as inc / ex VAT) | page | https://www.lrdirect.com/stc3766-shock-absorber-front |
| Rear, 90, to VIN WA159806: STC3767 | GBP 26.78 + VAT (British Parts); GBP 25.99 inc VAT "OEM" (JGS4x4); GBP 26.59 / 22.16 (LR Direct, brand not confirmed) | snippet | https://www.britishparts.co.uk/land-rover/defender/steering-suspension/shock-absorber-rear-stc3767 , https://www.jgs4x4.co.uk/stc3767-rear-shock-absorber-oem/ , https://www.lrdirect.com/stc3767-shock-absorber-rear |
| OEM brands seen on STC3767 listings | Boge (STC3767G), Girling | snippet | https://www.blackhawk4x4.co.uk/stc3767-boge-rear-shock-absorber---defender-90-to-chassis-xa159806-4149-p.asp , https://www.paddockspares.com/stc3767girling-shock-absorber-rear.html |
| Later numbers named in the brief (RSC100050, RPM500030) | **not found** - no page read confirms these numbers or their specs | - | - |
| Length reference: Bilstein B4 OE replacement, rear, 19-061191 (Defender 110 1993, Defender 90 1994-95) | Collapsed 340.0 mm (13.39 in), extended 549.5 mm (21.63 in), twin-tube, lower stem / upper eye 19 mm | page | https://cart.bilsteinus.com/shock-19-061191.html |

---

## 2. Bilstein

### 2a. Parts with a Defender fitment

| Part | Position / fitment | Construction | Body | Rod | Collapsed | Extended | Rebound / compression force | Price | Basis | Source |
|---|---|---|---|---|---|---|---|---|---|---|
| B4 OE Replacement 19-061191 | Rear. Defender 110 1993, Defender 90 1994-95 (also Discovery II) | Twin-tube | not listed | not listed | 340.0 mm (13.39 in) | 549.5 mm (21.63 in) | **not listed** | MSRP USD 185.00 each | page | https://cart.bilsteinus.com/shock-19-061191.html |
| B4 OE Replacement 19-061177 | Front. Defender 110 1993, Defender 90 1994-95 | Twin-tube | not captured | not captured | not captured | not captured | not captured | not captured | snippet | https://www.finditparts.com/products/8532753/bilstein-19-061177 |
| B6 4600 24-188296 | Front. Defender 110 1993; Defender 90 1994, 1995, 1997; Discovery 1994-99; Range Rover 1970-74, 1987-95 | Monotube, non-adjustable, no reservoir | 2.0 in OD | **not listed** | 330.8 mm (13.02 in) | 548.0 mm (21.57 in) | **not listed** | MSRP USD 183.00 each | page | https://cart.bilsteinus.com/shock-24-188296.html |
| B6 4600 24-188302 (interchange: Bilstein 24-002530) | Rear. Defender 90 1994-95, 1997; Discovery 1994-99; Range Rover 1970-74, 1987-95. Lower stem, upper eye 19 mm | Monotube, non-adjustable, no reservoir | 2.0 in OD | **not listed** | 348.0 mm (13.70 in) | 557.5 mm (21.95 in) | **not listed** | MSRP USD 162.00 each; USD 109.00 at Truckspring | page | https://cart.bilsteinus.com/shock-24-188302.html , https://www.truckspring.com/products/bilstein/24-188302.aspx |
| B6 Offroad (European numbers) 24-065405 front, 24-065290 rear | Defender 90 / 110. Forum: 24-065290 is "the stiffer model" compared with rear 24-002530 | Monotube | not found | not found | not found | 24-065405: "Length 2: 546 mm" on one retailer (label ambiguous) | **not found** | not captured | page (forum) / snippet (length) | https://www.defender2.net/forum/topic96144.html , https://www.winparts.co.uk/drivetrain-suspension/shock-absorbers-coil-springs/shock-absorbers/c10/shock-absorber-bilstein-b6-4600-24-065405/p790231.html |
| B8 5100 for a lifted Defender | **not found.** Bilstein's 2008 off-road application guide lists no Land Rover under the 5100 series, and web searches found no Land Rover 5100 part number | - | - | - | - | - | - | - | page (catalogue) | https://www.therangerstation.com/tech_library/pdf_documents/Bilstein_OffRoad_application_guide_Jul08.pdf |
| B8 5160 / B8 8100 for classic Defender | **not found** (search returned only Toyota, Jeep and GM fitments) | - | - | - | - | - | - | - | - | - |

Bilstein's US pages for the Defender part numbers do **not** show the force-at-0.52 m/s fields or a rod diameter; those fields appear only for the universal off-road parts below.

### 2b. Bilstein series data and the valve-rating convention (real force figures)

From Bilstein's own 2008 Off-Road catalogue (page read): https://www.therangerstation.com/tech_library/pdf_documents/Bilstein_OffRoad_application_guide_Jul08.pdf

| Item | Value |
|---|---|
| Rating convention | Forces are "measured in Newtons at a velocity of 0.52 m/s" (about 20 in/s). Written as rebound / compression, each one tenth of the force in newtons |
| Example given | 275/78 = 2750 N rebound and 780 N compression at 0.52 m/s |
| 5100 series: body | 2 in seamless extruded tube |
| 5100 series: rod | 14 mm |
| 5100 series: piston | 46 mm digressive piston |
| 5150 series gas pressure | 360 psi nitrogen, floating dividing piston |
| Standard catalogue valvings (7100 series options) | 150/50, 170/60, 180/75, 255/70, 275/78, 360/80 |
| Valving Bilstein suggests for "Rockcrawler / Jeep, coil spring", single shock | Front 360/80, rear 255/70 (7100 series valving guide, catalogue page 10; column read from the text layout) |
| Valving suggested for "Full size truck / sport utility with solid front axle", single shock | Front 255/70, rear 255/70 (same guide) |

Universal 5125 series shocks (not a Defender fitment; listed because they are 46 mm / 14 mm monotubes of similar length with a published force rating). Same source.

| Part | Travel (in) | Valving (reb/comp, x10 = N at 0.52 m/s) | Rebound N | Compression N | Extended (in) | Collapsed (in) | Mounts |
|---|---|---|---|---|---|---|---|
| BE5-6252-H5 | 8.13 | 255/70 | 2550 | 700 | 21.54 | 13.58 | eye / eye |
| BE5-6253-H5 | 8.60 | 255/70 | 2550 | 700 | 22.50 | 14.06 | eye / eye |
| BE5-A463-H6 | 9.24 | 255/70 | 2550 | 700 | 24.35 | 15.11 | eye / eye |
| BE5-A464-H6 | 10.17 | 170/60 | 1700 | 600 | 25.93 | 15.91 | eye / eye |
| BE5-6526-H5 | 7.62 | 224/100 | 2240 | 1000 | 20.45 | 12.83 | stem / eye |
| BE5-6528-H5 | 8.23 | 389/94 | 3890 | 940 | 21.50 | 13.27 | stem / eye |
| BE5-6140-T5 | 6.65 | 366/240 | 3660 | 2400 | 18.42 | 11.77 | stem / eye |

Independent teardown figures for a Bilstein B6 Off-road (LandCruiser 100 fitment, not Defender): mono-tube, body OD 50 mm, bore 46 mm, rod 14 mm, high gas pressure. Source: Australian 4WD Action shock comparison, table "Combined shock specs" (page read): https://www.defender2.net/gallery/albums/userpics/11014/Shock%20reviews.pdf

---

## 3. Fox

All are 2.0 Performance Series, 2.0 in aluminium body, 5/8 in (15.9 mm, conv.) hard-chromed shaft. No external adjusters are listed on any of these pages. No published dyno or force figures were found for any of them.

| Part | Type | Position / lift | Extended | Compressed | Travel | Mounts | Price | Basis | Source |
|---|---|---|---|---|---|---|---|---|---|
| 985-24-079 | IFP monotube (internal floating piston) | Rear, 0-1 in lift, Defender 1983-2014 | 21.14 in (537 mm conv.) | 13.25 in (337 mm conv.) | 7.89 in (200 mm conv.) | Eyelet top, stem bottom | AUD 439.95 each (Fox Australia); USD 433.69 per pair on sale (list 477.06) | page | https://au.ridefox.com/products/land-rover-2-0-performance-series-2020bd0c , https://www.suspensionlifts.com/shop/other-2/fox-2-0-perf-0-1-rear-lift-shocks-1983-2014-land-rover-defender-4wd |
| 985-24-080 | IFP monotube | Front, 1.5-3.5 in lift, Defender 1983-2014 | 23.85 in (606 mm conv.) | 14.25 in (362 mm conv.) | not listed | Stem / stem | USD 433.69 per pair on sale (list 477.06) | page | https://www.suspensionlifts.com/shop/other-2/fox-perf-1-5-3-5-front-lift-shocks-1983-2014-land-rover-defender-4wd |
| 985-24-081 | IFP monotube | Rear, 1.5-3.5 in lift, Defender 1983-2014 | 24.05 in (611 mm conv.) | 14.95 in (380 mm conv.) | not listed | Stem + eyelet | USD 433.69 per pair on sale (list 477.06) | page | https://www.suspensionlifts.com/shop/other-2/fox-perf-1-5-3-5-rear-lift-shocks-1983-2014-land-rover-defender-4wd |
| 985-24-078 | IFP monotube | Front, stock height (listing names Discovery / Range Rover) | not captured | not captured | not captured | not captured | not captured | snippet | https://www.walmart.com/ip/689915814 |
| 985-24-122 | Remote reservoir | Front, 0-1 in lift, Defender 1983-2014. Note on page: "Aftermarket Shock Tower Required" | 21.49 in (546 mm conv.) | 12.9 in (328 mm conv.) | 8.59 in (snippet) | Stem / stem | USD 375.95 each | page (travel: snippet) | https://ridefox.com/products/land-rover-2-0-performance-series-93c19621 |
| 985-24-123 | Remote reservoir | Rear, 0-1 in lift, Defender 1983-2014 | 21.43 in (544 mm conv.) | 13.55 in (344 mm conv.) | 7.88 in (200 mm conv.) | not listed | USD 375.95 each | page | https://www.polyperformance.com/fox-985-24-123-83-95-defender-and-94-98-discovery-i-land-rover-rear-ps-rr-79-0-1-lift |
| 985-24-144 | Remote reservoir | Rear, 1.5-3.5 in lift, Defender 1983-2014 | 24.14 in (613 mm conv.) | 15.05 in (382 mm conv.) | 9.09 in (231 mm conv.) | not listed | USD 375.95 each | page | https://www.polyperformance.com/fox-985-24-123-83-95-defender-and-94-98-discovery-i-land-rover-rear-ps-rr-79-0-1-lift |
| Fox 2.5 (Factory Race / Performance Elite) for classic Defender | **not found** - searches returned only Jeep fitments | - | - | - | - | - | - | - | - |

---

## 4. Old Man Emu (ARB)

Part numbers: the 600xx "Nitrocharger Sport" numbers have been re-issued as 630xx; sellers label the 630xx parts both "Nitrocharger Sport" and "Nitrocharger Plus".

| Part | Position / fitment | Construction | Bore | Rod | Open | Closed | Price | Basis | Source |
|---|---|---|---|---|---|---|---|---|---|
| 60037 / 63037 | Front, Defender and Discovery 1 | Twin-tube (see teardown row) | not listed for this part | not listed for this part | 553 mm | 329 mm | GBP 130.19 inc / 108.49 ex VAT | page | https://www.lrparts.net/63037-nitrocharger-plus-shock-disco-arb.html |
| 60037L / 63037L | Front, long travel, Defender / Discovery 1 | Twin-tube | not listed | not listed | 593 mm | 349 mm | GBP 122.46 inc / 102.05 ex VAT | page | https://www.johncraddockltd.co.uk/60037l-front-sport-race-shock-disco-1-and-defender.html |
| 60038 / 63038 | Rear. Defender 90 1994-97, Defender 110 1993, Discovery 1994-98, Range Rover 1987-95 (US listing) | Twin-tube | not listed | 18 mm | 560 mm | 346 mm | USD 127.00 | page | https://store.arbusa.com/rear-nitrocharger-sport-shock-60038 |
| 60039 / 63039 | Rear, heavy duty (standard on 130) | Twin-tube | not listed | not listed | 22 in | 13.5 in | USD 129.95 | snippet | https://ok4wd.com/nitrocharger-plus-shock-rear-arb63039/ |
| 60036, N44, N45 | **not found** - no listing seen for these numbers | - | - | - | - | - | - | - | - |
| Gwyn Lewis "Adventurer" OME shocks (pin/pin rear, e.g. GL2006 "firm") | Exist as listings; specs **not captured** | - | - | - | - | - | - | snippet | https://secure.lrparts.net/gl2006-adventurer-old-man-emu-rear-standard-length-pin-pin-shock-firm-single.html |
| BP-51 front BP5160035, rear BP5160036 | Defender 110 (front listing says up to 2007; rear listing says 1985-2017). Defender 90 fitment **not confirmed** | Internal-bypass monotube with remote reservoir, separate rebound and compression adjusters | 51 mm bore | not listed | not captured | not captured | not captured | page (series spec) / snippet (fitment) | https://www.arb.com.au/ome/products/shocks/bp-51/ , https://mudify.com/products/bp5160036 , https://www.arb.com.au/product/vm80010037-old-man-emu-bp-51-fit-kit-land-rover-defender-110 |

Independent teardown figures for an OME Nitrocharger Sport (LandCruiser 100 fitment, not Defender): twin-tube, shim valving, body OD 54 mm, bore 35 mm, rod 18 mm, high gas pressure, AUD 170 each (2011). Source (page read): https://www.defender2.net/gallery/albums/userpics/11014/Shock%20reviews.pdf

Published dyno forces for the OME Nitrocharger Sport: see section 6.

---

## 5. Terrafirma

| Range / part | Construction | Piston / bore | Shaft | Body | Open | Closed | Price | Basis | Source |
|---|---|---|---|---|---|---|---|---|---|
| All-Terrain TF116 front (TF117 rear), standard travel | Twin-tube, low-pressure nitrogen | 35 mm | 16 mm | 54 mm | 585 mm (snippet, Rimmer front listing) | 345 mm (snippet) | GBP 33.40 + VAT | page (specs, price) / snippet (lengths) | https://www.britishparts.co.uk/land-rover/defender/steering-suspension/all-terrain-shock , https://rimmerbros.com/Item--i-RA1345TFAT |
| Pro Sport TF132 rear (TF131 front), standard travel | Twin-tube, low-pressure nitrogen | 40 mm | 20 mm | 57 mm | 565 mm (snippet) | 360 mm (snippet) | GBP 60.95 inc / 50.79 ex VAT | page (specs, price) / snippet (lengths) | https://www.lrdirect.com/tf132-terrafirma-pro-sport-rear-shoc , https://www.johncraddockltd.co.uk/tf132-terrafirma-pro-sport-rear-shock-absorber-std-90110130d1rrc.html |
| Big Bore Expedition TF123 front, +2 in | Twin-tube, oil-filled; 2.5 mm outer tube wall; 14 mm pins | 50 mm | 20 mm | 76 mm | 610 mm | 370 mm | not captured | page | https://terrafirma4x4.com/big-bore-expedition-front-shock-2-longer-travel-def-d1-rrc.html |
| Big Bore Expedition TF124 rear, +2 in | as above | 50 mm | 20 mm | 76 mm | 610 mm | 395 mm | not captured | snippet | https://www.paddockspares.com/tf124-big-bore-expedition-shock-absorber-rear-plus-2-inch-d1-def-all-rrc.html |
| Big Bore Expedition TF130 rear, standard (TF129 front) | as above | 50 mm | 20 mm | 76 mm | 560 mm | 370 mm | not captured | snippet | https://www.jgs4x4.co.uk/terrafirma-big-bore-expedition-shock-absorber-rear-for-land-rover-defender-discovery-1-tf130 |
| 8-stage adjustable remote reservoir TF481 front +2 in, TF482 rear +2 in | Remote reservoir, 8-position adjuster | not listed on the page read | not listed on the page read | - | not listed | not listed | GBP 260.42 inc / 217.02 ex VAT each | page | https://www.paddockspares.com/terrafirma/suspension/shock-absorbers/8-stage-adjustable-remote-reservoir-monotube.html |
| 8-stage TF483, +5 in, front or rear | Monotube, high-pressure nitrogen / oil (wording from the sibling TF484 listing) | 40 mm | 20 mm | - | not captured | not captured | GBP 265.81 inc / 221.51 ex VAT | page (price) / snippet (specs) | https://www.paddockspares.com/terrafirma/suspension/shock-absorbers/8-stage-adjustable-remote-reservoir-monotube.html , https://www.lrdirect.com/tf483-terrafirma-8-stage-adjustable |

No force or dyno figures were found for any Terrafirma damper.

---

## 6. Independent shock dyno data

### 6a. Australian 4WD Action shock comparison (about 2011) - the only force-versus-speed table found

Source (page read, scanned magazine PDF): https://www.defender2.net/gallery/albums/userpics/11014/Shock%20reviews.pdf

What was tested: one **rear** shock of each brand, valved for a **Toyota LandCruiser 100 Series** (solid axles, heavy-duty 2 in lift coils, vehicle ballasted near its 3180 kg GVM). **None is a Defender fitment**, so use these as the shape and size of each brand's curve, not as Defender valving. The dyno ran nine speeds from 0.05 to 1 m/s, first cold, then again after replaying two recorded off-road laps ("hot").

Reading accuracy: the online copy is a low-resolution scan. The numbers below were read from the small data table printed under each chart and agree with the plotted points, but individual digits are not reliably legible. **Treat every value as +/- 100 N.** Forces are as printed (rebound positive, compression negative). The curves are not centred on zero at low speed, which is what a gas-pressure rod force included in the reading would look like; the article does not say whether gas force was subtracted.

Bilstein B6 Off-road (monotube, bore 46 mm, rod 14 mm), force in N:

| Speed m/s | 0.05 | 0.1 | 0.2 | 0.25 | 0.33 | 0.5 | 0.66 | 0.8 | 1.0 |
|---|---|---|---|---|---|---|---|---|---|
| Rebound, cold (30 C) | ~-111 | ~601 | ~2374 | ~2669 | ~2963 | ~3428 | ~3823 | ~4157 | ~4622 |
| Compression, cold | ~-939 | ~-1024 | ~-1118 | ~-1170 | ~-1236 | ~-1390 | ~-1556 | ~-1690 | ~-1887 |
| Rebound, hot (187 C) | ~-517 | ~97 | ~1959 | ~2233 | ~2540 | ~2990 | ~3343 | ~3670 | ~4102 |
| Compression, hot | ~-1111 | ~-1312 | ~-1409 | ~-1454 | ~-1525 | ~-1673 | ~-1813 | ~-1948 | ~-2124 |

Printed on the chart: cold 30 deg, hot 187 deg, 9 % change.

Old Man Emu Nitrocharger Sport (twin-tube, bore 35 mm, rod 18 mm), force in N:

| Speed m/s | 0.05 | 0.1 | 0.2 | 0.25 | 0.33 | 0.5 | 0.66 | 0.8 | 1.0 |
|---|---|---|---|---|---|---|---|---|---|
| Rebound, cold (35 C) | ~222 | ~1000 | ~2460 | ~2857 | ~3421 | ~4448 | ~5304 | ~6056 | ~7116 |
| Compression, cold | ~-938 | ~-1211 | ~-1405 | ~-1470 | ~-1576 | ~-1785 | ~-1984 | ~-2159 | ~-2389 |
| Rebound, hot (157 C) | ~-277 | ~134 | ~1305 | ~1770 | ~2325 | ~3306 | ~4142 | ~4910 | ~5955 |
| Compression, hot | ~-763 | ~-1017 | ~-1300 | ~-1383 | ~-1490 | ~-1693 | ~-1879 | ~-2010 | ~-2257 |

Printed on the chart: cold 35 deg, hot 157 deg, 17 % change.

Koni Heavy Track (twin-tube, no gas pressure, bore 36 mm, rod 15.75 mm; run at 1.5 turns from soft), force in N:

| Speed m/s | 0.05 | 0.1 | 0.2 | 0.25 | 0.33 | 0.5 | 0.66 | 0.8 | 1.0 |
|---|---|---|---|---|---|---|---|---|---|
| Rebound, cold (36 C) | ~176 | ~546 | ~1019 | ~1233 | ~1642 | ~2771 | ~3617 | ~4217 | ~4803 |
| Compression, cold | ~-499 | ~-644 | ~-986 | ~-1102 | ~-1232 | ~-1443 | ~-1586 | ~-1711 | ~-1884 |

Printed on the chart: cold 36 deg, hot 134 deg, 4 % change (hot curve lies almost on the cold one).

The same article has charts for Tough Dog Foam Cell, Raw 4x4 Nitro Max, TJM XGS Gold, Terrain Tamer, Rancho RS9000XL and Ultimate Suspension, plus this construction table for all nine (page read):

| | Bilstein B6 Off-road | Koni Heavy Track | OME Nitrocharger Sport | Tough Dog Foam Cell | Rancho RS9000XL |
|---|---|---|---|---|---|
| Construction | Mono | Twin | Twin | Twin | Triple |
| Bore | 46 mm | 36 mm | 35 mm | 41 mm | 35 mm |
| Rod | 14 mm | 15.75 mm | 18 mm | 17 mm | 18 mm |
| Body OD | 50 mm | 55 mm | 54 mm | 60 mm | 55 mm |
| Gas pressure | High | Nil | High | Low | Low |
| Rear closed / open | 375 / 595 mm | 370 / 610 mm | 375 / 620 mm | 375 / 622 mm | 380 / 590 mm |
| Highest temperature, off-road laps on the vehicle | 135 C | 97 C | 100 C | not legible | 80 C |

### 6b. Manufacturer-published force ratings

Bilstein's catalogue valve ratings at 0.52 m/s are in section 2b (for example 255/70 = 2550 N rebound, 700 N compression).

### 6c. Other dyno sources checked

| Source | What it has | Usable numbers | Link |
|---|---|---|---|
| AccuTune Off-Road, "Fox vs King 2.0 coilover" | Dyno curves as images only; text gives one loop: about 40 lb at 0 in/s rising to about 520 lb peak compression (shaft speed not stated). Shocks were 2.0 x 14 in coilovers, vehicle not stated | none at a stated speed | https://accutuneoffroad.com/articles/fox-vs-king-2-0-coilover-shock-comparison/ |
| Dyno data for Bilstein 5100 / 4600, Fox 2.0 IFP, or a stock Defender twin-tube (Pirate4x4, IH8MUD, Expedition Portal, AULRO, defender2.net, TacomaWorld) | **not found.** AULRO threads that may hold dyno figures returned HTTP 403 | none | https://www.aulro.com/afvb/archive/index.php/t-237921.html , https://www.aulro.com/afvb/classic-range-rover/119758-took-my-bilsteins-off-today-testing.html |
| defender2.net thread on Bilstein vs Fox | Opinion only: Bilstein "use digressive damping whereas Fox are linear" | none | https://www.defender2.net/forum/topic96144.html |

---

## 7. General reference figures

### 7a. Damper shaft speeds

Source: J. C. Dixon, *The Shock Absorber Handbook*, 2nd ed., section 1.8 "Operating Speeds and Strokes" (publisher's sample chapter, page read): https://catalogimages.wiley.com/images/db/pdf/9780470510209.excerpt.pdf

| Item | Value |
|---|---|
| Passenger car, normal driving | up to 0.3 m/s |
| Harder driving or poorer roads | up to 1 m/s |
| Rare events | 1 to 2 m/s |
| Classification (passenger car): very low / low / medium / high / very high / extreme | below 0.1 / 0.1-0.2 / 0.2-0.4 / 0.4-1.0 / 1.0-2.0 / above 2.0 m/s |
| Normal ride amplitude and matching speed | under 20 mm, up to 0.15 m/s |
| Drop of 50 mm (impact speed) | 1 m/s |
| Drop of 100 mm, e.g. off a kerb | 1.4 m/s |
| Rally car over a crest (drop up to about 1 m) | 5 m/s or more in extreme cases |
| Wheel free extension when a wheel leaves the ground | 2 m/s or more |
| Speed at which a damper is physically damaged | typically around 5 m/s |

Off-road specific measured shaft-speed distributions: **not found.** The 4WD Action dyno above tested to 1 m/s; Bilstein rates its off-road valvings at 0.52 m/s.

### 7b. Damping ratios

| Statement | Value | Basis | Source |
|---|---|---|---|
| Typical production-car suspension damping ratio (course notes condensing Gillespie, *Fundamentals of Vehicle Dynamics*, ch. 5) | 0.2 to 0.4 | page | https://bamason2.github.io/ttc066-module/notes/Section_5.html |
| Same notes: body bounce 1-2 Hz, wheel hop 11-13 Hz, example car tyre 160,000 N/m against spring 20,000 N/m | - | page | https://bamason2.github.io/ttc066-module/notes/Section_5.html |
| Quarter-car optimum for comfort vs handling (Koch, Fritsch, Lohmann, IFAC 2008, typical passive car after Mitschke) | about 0.16 for comfort, about 0.40 for handling (body damping ratio) | page | https://skoge.folk.ntnu.no/prost/proceedings/ifac2008/data/papers/2297.pdf |
| Historic typical values quoted by Dixon (Connor 1946) | 0.15 to 0.20 | page | https://catalogimages.wiley.com/images/db/pdf/9780470510209.excerpt.pdf |
| OptimumG tech tip: passenger cars for ride comfort | around 0.25 | snippet | https://www.scribd.com/doc/246048157/Springs-Dampers |
| Racing-car sprung-mass modes | 0.5 to 0.7 | snippet | https://www.scribd.com/doc/264095247/Understanding-Dampers |

### 7c. Defender weights and axle limits

300Tdi workshop manual (page read): https://workshop-manuals.com/landrover/defender300tdi/general_specification_data/eec_vehicle_kerb_weights/
EEC kerb weight = unladen weight + full fuel tank + 75 kg.

| Model | Max front axle | Max rear axle | GVW |
|---|---|---|---|
| 90 standard | 1200 kg | 1380 kg | 2400 kg |
| 90 high load | 1200 kg | 1500 kg | 2550 kg |
| 110 levelled | 1200 kg | 1750 kg | 2950 kg |
| 110 unlevelled | 1200 kg | 1850 kg | 3050 kg |
| 130 | 1580 kg | 2200 kg | 3500 kg |

| EEC kerb weight, 300Tdi | Standard | High load / second column |
|---|---|---|
| 90 soft top | 1695 kg | 1699 kg |
| 90 pick-up | 1694 kg | 1698 kg |
| 90 hard top | 1746 kg | 1750 kg |
| 90 station wagon | 1793 kg | 1797 kg |
| 110 soft top | 1872 kg | 1882 kg |
| 110 pick-up | 1880 kg | 1890 kg |
| 110 high-capacity pick-up | 1917 kg | 1927 kg |
| 110 hard top | 1913 kg | 1923 kg |
| 110 station wagon | 2018 kg | 2028 kg |
| 110 County station wagon | 2054 kg | 2064 kg |
| 130 crew cab / HCPU | 2086 kg | - |

Td5-era owner's handbook, technical data (PDF read; the table text is laid out loosely, so the row order of the 110 kerb weights is inferred from the order of the model names): https://topix.landrover.jlrext.com/topix/service/archive/63182/technical%20data.pdf

| Item | Value |
|---|---|
| 90 standard: front / rear / GVW | 1200 / 1380 / 2400 kg |
| 90 station wagon: front / rear / GVW | 1200 / 1500 / 2550 kg |
| 110 standard: front / rear / GVW | 1200 / 1850 / 3050 kg |
| 110 station wagon: front / rear / GVW | 1200 / 1750 / 2950 kg |
| 110 station wagon "Freestyle choice": front / rear / GVW | 1200 / 1940 / 3050 kg |
| Heavy-duty 110 and 130: front / rear / GVW | 1580 / 2200 / 3500 kg |
| EEC kerb, 90 (no options / all options): pick-up, hard top, station wagon, County | 1770 / 1935, 1815 / 1985, 1870 / 1990, 1885 / 2000 kg |
| EEC kerb, 110 (no options / all options): pick-up, HCPU, hard top, station wagon, County | 1885 / 2080, 1920 / 2120, 1920 / 2110, 2020 / 2195, 2055 / 2230 kg |
| EEC kerb, 130 HCPU | 2120 / 2285 kg |
| Tyre sizes listed | 235/85 R16, 7.50 R16, 7.50 R16C, 205/80 R16 |

A later owner guide lists the 90 front axle limit as 1250 kg (rear 1380, GVW 2400) - snippet only: https://topix.landrover.jlrext.com/topix/service/procedure/202062/PDF/6c5ceea9-8865-423e-990a-c1a24a7730c1/en_GB?page=1

Kerb weight split front / rear: **not found** in any manual read. One published model figure, Defender 110 (Khettou, Trifkovic, Muzdeka, *Defence Science Journal* 66(5), 2016, Table 1, page read): https://pdfs.semanticscholar.org/f966/41f034630dbe59ba6fb052b69a0ef8c2d345.pdf

| Defender 110 model parameter | Value |
|---|---|
| Unloaded weight | 2125 kg |
| Wheelbase | 2794 mm |
| Track | 1486 mm |
| Centre of gravity behind front axle | 1400 mm (gives about 50 % front / 50 % rear, conv.) |
| Centre of gravity height | 1000 mm |
| Roll / pitch / yaw inertia | 744 / 2440 / 2478 kg m2 |
| Tyre | 235/85R16 |
| Axle ground clearance | 250 mm |

### 7d. Unsprung mass and tyre vertical stiffness

| Item | Value | Basis | Source |
|---|---|---|---|
| Defender 110 full-car model, University of Pretoria (attributed to Breytenbach): sprung mass | 1734 kg | snippet (repository returned HTTP 500) | https://repository.up.ac.za/server/api/core/bitstreams/05e8a681-808b-4c7b-a552-4028805392b9/content |
| Same model: unsprung mass | 229 kg at each axle (about 114.5 kg per corner, conv.) | snippet | same |
| Same model: tyre vertical stiffness | 250,000 N/m (250 N/mm) per tyre | snippet | same |
| Same model: tyre damping (linearised) | 1200 N s/m | snippet | same |
| Forum estimates, not weighed: complete axle with diff and hubs; one wheel | "around the 100kg zone"; "about 30KG" | page | https://www.landyzone.co.uk/land-rover/defender-rolling-chassis-weight.229800/ |
| Weighed Defender axle, wheel or tyre masses | **not found** | - | - |
| Measured vertical stiffness for a 235/85R16 or 7.50R16 tyre at a stated pressure | **not found** | - | - |

### 7e. Stock coil springs

Part numbers and colour codes by model, Defender Td5 workshop manual (page read): https://workshop-manuals.com/landrover/defendertd5/general_specification_data/road_spring_data/

| Model (GVW) | Front | Rear |
|---|---|---|
| 90 (2400 kg) | NRC9446 driver (blue/green), NRC9447 passenger (blue/yellow) | NRC9448 driver (blue/red), NRC9449 passenger (yellow/white) |
| 90 (2550 kg) | NRC9446 / NRC9447 | NRC9462 driver (green/yellow/red), NRC9463 passenger (green/yellow/white) |
| 110 (3050 kg) | NRC8045 both sides (yellow/yellow) | NRC6904 both sides (red/green) |
| 110 levelled (2950 kg) | NRC8045 | NRC7000 (green/white) |
| 110 (3400 kg) | NRC8045 | NRC6904 + helper RRC3266 |
| 110 (3600 kg) | NRC9448 / NRC9449 | NRC6904 + helper |
| 130 (3500 kg) | NRC9448 / NRC9449 | NRC6389 driver (red/red), NRC6904 passenger (red/green) + helper RRC3266 |

Rates and free lengths. The manual gives no rates; these come from the red90.ca compilation ("Compiled by Jim Allen on Four Wheeler and from Land Rover Workshop Manuals", updated 2018), read from a PDF copy: https://landroverforums.com/forum/attachments/discovery-ii-18/53256d1547938582-springs-land-rover-spring-specifications.pdf
Values marked ^ were changed by the compiler from the published value to match his own measurements. N/mm figures are conv. (1 lb/in = 0.1751 N/mm).

| Part | Application in the compilation | Free length (in) | Rate (lb/in) | Rate (N/mm, conv.) | Coils | Colour |
|---|---|---|---|---|---|---|
| NRC9446 | 90 front, driver side | 15.19 | 175 | 30.6 | 7.75 | blue/green |
| NRC9447 | 90 front, passenger side | 14.80 | 175 | 30.6 | 7.75 | blue/yellow |
| NRC9448 | 90 rear (also 110 HD / 130 front, driver side) | 15.31 | 225 | 39.4 | 8 | blue/red |
| NRC9449 | 90 rear (also 110 HD / 130 front, passenger side) | 14.80 | 225 | 39.4 | 8 | yellow/white |
| NRC9462 | 90 HD rear, driver side | 15.25 | 210/240^ (dual rate) | 36.8 / 42.0 | 9.2 | green/yellow/red |
| NRC9463 | 90 HD rear, passenger side | 14.81 | 210/240^ | 36.8 / 42.0 | 9.2 | green/yellow/white |
| NRC8044 | 110 front, left | 15.13 | 155/215^ (dual rate) | 27.1 / 37.7 | 9^ | white/white |
| NRC8045 | 110 front, right (manual: both sides) | 14.49 | 155/215^ | 27.1 / 37.7 | 9^ | yellow/yellow |
| NRC6904 | 110 HD rear, passenger side (manual: 110 rear both sides) | 15.55 | 330 | 57.8 | 8 | red/green |
| NRC6389 | 110 HD rear, driver side (manual: 130) | 16.02 | 330 | 57.8 | 8 | red/red |
| NRC6388 | 110 rear with load leveller, passenger side | 16.53 | 180 | 31.5 | 7.5 | blue/blue |
| NRC7000 | 110 rear with load leveller, driver side | 15.75 | 180 | 31.5 | 7.5 | green/white |
| RKB101111 | 110 rear, VIN XZ159807 on | 16.10 | 270/420 (dual rate) | 47.3 / 73.6 | 8.8 | brown/purple |
| RRC3266 | 130 inner helper spring | not given | 140 | 24.5 | 9 | not given |

Compiler's notes: 110 and 130 rear springs are nominally 7 in OD against 6 in for the others; "specs are for V8 models only" unless noted.

Later Defender spring numbers seen in a forum invoice (no rates given): front LREB500200 / LREB500220, rear LRKB500310 / LRKB500270 - https://www.defender2.net/forum/topic96144.html

---

## What was not found

1. Any damping force figure, at any speed, for a damper actually valved for a classic Defender: stock, Bilstein B4 / B6, Fox, OME or Terrafirma. The only force-versus-speed table found is the 4WD Action test of LandCruiser 100 rear shocks (section 6a).
2. Bilstein's "rebound / compression at 0.52 m/s" for the Defender part numbers 24-188296 and 24-188302. Bilstein's US pages do not show those fields, or a rod diameter, for these parts.
3. A Bilstein B8 5100, B8 5160 or B8 8100 with a classic Defender fitment.
4. Any published Fox dyno curve; Fox adjuster options for the Defender parts; a Fox 2.5 for the classic Defender; specs for the front reservoir shock for 1.5-3.5 in lift.
5. Stock damper construction details beyond type and 35.47 mm bore: twin-tube or mono, gas charge, rod diameter, open and closed lengths, and the later part numbers (RSC100050, RPM500030).
6. OME bore and rod for the Defender parts specifically (the 35 mm / 18 mm figures come from a LandCruiser teardown and the 18 mm rod from the 60038 listing); OME 60036 / N44 / N45; Gwyn Lewis Adventurer specs; BP-51 lengths, shaft size, prices and Defender 90 fitment.
7. Terrafirma Big Bore prices; Terrafirma 8-stage bore and shaft on a page that could be opened.
8. Measured off-road shaft-speed distributions.
9. Kerb weight split by axle from a Land Rover document; weighed axle, wheel and tyre masses; measured tyre vertical stiffness for 235/85R16 or 7.50R16. The 229 kg per axle and 250 kN/m figures are from a University of Pretoria Defender 110 model seen only as a search snippet.
10. Baseline Defender 110 spring and damper curves from the University of Pretoria theses (Els 2006; Thoresson; Uys, Els, Thoresson 2007). These are the most promising source of a real stock Defender damper curve; the repository returned HTTP 500 on every attempt today. Worth retrying: https://repository.up.ac.za/handle/2263/26302 and https://repository.up.ac.za/handle/2263/11281

## Sites that blocked automated reading

| Site | Result |
|---|---|
| aulro.com | HTTP 403 |
| roversnorth.com | HTTP 403 |
| winparts.co.uk | HTTP 403 |
| ok4wd.com | HTTP 403 |
| bronco6g.com | HTTP 403 |
| core.ac.uk | HTTP 403, bot check ("Performing security verification") |
| repository.up.ac.za | HTTP 500 on every bitstream and item page |
| ridefox.com (US), pvdealer.ridefox.com, expeditionexchange.com, shockwarehouse.com, springrates.com, mudify.com, shocksurplus.com | HTTP 429 (some ridefox pages loaded on a later try) |
| rimmerbros.com | certificate error |
| vividracing.com | page returned empty |
