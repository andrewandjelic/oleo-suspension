# Where the model's sizes come from

For `v1/oleo_front_corner.py` (front corner, drawn at ride height). Three grades:
**published** = maker's datasheet or catalogue; **photo** = scaled from a photo; **assumed** = my choice, to be checked.

## The car

| Size | Value | Grade | Source |
|---|---|---|---|
| Front spring height at ride height | 250 mm (+-10) | published | Gwyn Lewis fitting notes |
| Spring OD / coils / free length | 152 mm / 9 / 384.3 mm | published | 110 front NRC8044 (driver) / NRC8045 (368.1 mm): Land Rover spring chart and Paddock. The 90's front NRC9446 / 9447 has 7.75 coils at one rate (175 lb/in) |
| Spring rate | 155 then 215 lb/in (27.1 / 37.7 N/mm) | published | dual-rate, tight coils at the top (Paddock's fitting note) |
| Spring wire | 15.2 mm | assumed | not published for the genuine part; aftermarket equivalents list 15 to 15.9 mm |
| How the 9 coils divide | 0.75 closed, 5.47 open, 2.12 tight, 0.66 closed | assumed | worked out from the two rates and the wire (205.9 N/mm per coil); tight coils drawn closed at ride height |
| Standard turret height | 235 mm | photo | tape-measure photo of genuine NRC6372 |
| This car's turret: tubular, lowered | 185 mm | published + photo | Terrafirma TF503 is "2 in lower than standard"; the owner's photo's proportions match TF503, not TF504 |
| Turret layout (two tube hoops, base ring, bridge plate) | - | photo | Terrafirma product pictures + the owner's photo |
| Hoop tube diameter | 25 mm | photo | about half the Bilstein's width in the owner's photo |
| Hoop spacing, base ring 150 OD | - | photo | product picture proportions |
| Base ring and bridge plate thickness | 5 mm | assumed | |
| Turret stud circle, M8 studs | 132 mm | assumed | not found anywhere |
| Mount hole, top and bottom | 20 mm | published | Gwyn Lewis isolation washers fit a 20 mm hole |
| Axle bracket and chassis seat thickness | 5 mm | assumed | |

## The strut

| Size | Value | Grade | Source |
|---|---|---|---|
| Closed / open length, shoulder to shoulder | 330 / 550 mm | published | same as Bilstein B6 24-188296 (330.8 / 548.0) and OME 63037 (329 / 554) |
| Rod | 31.5 OD x 25.4 bore | published | Fox 2.0 air shock shaft (1.240 x 1.000 in) |
| Body bore | 46.6 mm | published | Fox wear band 002-02-054 is listed for a 1.834 in (46.58 mm) bore |
| Body OD | 56 mm | assumed | drawn as our own tube with room for end threads. The Fox body (207-14-080) is 2.0 in outside, so about 2.1 mm of wall, aluminium, threaded both ends for Fox caps; thread not published |
| Shim diameters and bore | - | published | Fox 2.0 shim list |
| Piston thickness, port holes | 14 mm, 8 x 5 | assumed | Fox piston has 8 ports; sizes not published |
| Seal head, bush, seal and wiper sizes | - | assumed | bush 1-1/4 x 3/8 in is Fox's; the rest are catalogue-style placeholders |
| Mounting stems | M16, 8 mm oil bore | assumed | our choice (stock is M12): the hollow stem must carry the oil |
| Bushes, cup washers | 38 x 15, 42 mm | photo | the car's Bilstein hardware in a photo, sized up for M16 |

## The gas side

| Size | Value | Grade | Source |
|---|---|---|---|
| HYDAC SBO210-0.32E1: 93 dia, 116 port face to shell top, 21 hex, M28x1.5 gas valve, G1/2 port | - | published | HYDAC datasheet EN 3.100 |
| HYDAC shell outline | - | photo | traced from HYDAC's drawing; overlay in `reference/photos/checks/hydac outline check.png` |
| HYDAC hexagon across flats | 30 mm | published | HYDAC catalogue 3.100 (EN 3.100.30/05.24), weld type SBO210-0.32: 93 dia, 116 high, G 1/2 port 14 deep, hexagon 30 AF x 21, 1.3 kg, 210 bar, 8 : 1, -10 to +80 C |
| Fill valve MS28889-2 | 1/2-20, 3/4 in hex, 47 mm tall | published | MS drawing figures |
| Hose, -6 PTFE braided | 11.7 OD / 7.9 bore | published | Aeroquip 2807-6 |
| M16 banjo, washers, cap nut | - | assumed | sizes entered from memory in `partlib/fittings.py` |
| Accumulator position, clamp, bracket | - | assumed | placeholder: it goes wherever suits on the inner wing |

## The rear corner (`v1/oleo_rear_corner.py`)

The rear strut is the front one turned over (body up, rod down), so its internals carry the grades above.

| Size | Value | Grade | Source |
|---|---|---|---|
| Closed / open length, eye centre to lower shoulder | 350 / 570 mm | published target | Bilstein B6 rear 24-188302 is 348.0 / 557.5 |
| Chassis pin through the eye | 19 mm | published | Bilstein lists a 19 mm eye |
| Eye size, eye bush | 42 OD x 38 wide, 34 bush | assumed | |
| Ride length, eye centre to lower shoulder | 402 mm | assumed | mid-stroke of the stock shock (452) less the 2 in of the car's TF512 mounts |
| Rear spring OD / height at ride height | 178 / 330 mm (+-10) | published | catalogue OD; Gwyn Lewis fitting notes |
| Rear spring wire and coils | 17 mm, 8 | assumed | |
| Spring centre to strut axis | 150 mm | photo | the owner's rear photo, rough |
| Axle spring seat above the shock bracket | 90 mm | assumed | |
| Top mount plate, dislocation cone shapes | - | assumed | stand-ins: the car's cone is folded from plate, drawn round |
| Port boss on the body, 26 dia x 16 | - | assumed | our design |

## The detailed model (`v2/oleo_strut_detailed.py`)

Version 2 keeps every size above and adds the detail a real part has. All of the added detail is **assumed**
unless a line here says otherwise.

| Detail | Value | Grade | Source |
|---|---|---|---|
| Shims drawn one by one | 0.30 mm thick | assumed | Fox sells 0.006 to 0.020 in; diameters are Fox's list |
| Piston ports | 3 kidney ports (compression), 3 round 4.5 mm (rebound), 3 mm inlet pockets | assumed | layout of a typical monotube piston; a reference photo of a Fox-style piston |
| Seal head | 6 rim slots and 2 pin holes for a spanner | assumed | |
| End cap | 4 C-spanner slots, flats on the stem | assumed | |
| Rod seal, wiper, bushing | U-cup, lipped wiper, split bush | assumed | catalogue-style sections |
| Bottom-out cushion, bushes, cup washers | ribbed cushion, barrel bushes, rolled-rim washers | photo | reference photos of shock hardware |
| Accumulator shell wall / end wall | 5 / 9 mm | photo | HYDAC's cutaway picture; not a published size |
| Accumulator diaphragm, clamp ring, valve plate, gas screw | - | photo | HYDAC's cutaway picture; drawn with the gas at a ride-height volume |
| Accumulator weld seam at the equator | - | photo | HYDAC product pictures |
| Clamp band and its bolt | 25 x 2.5 mm, M6 | assumed | |
| Threads | plain cylinders in the CAD; cut as real 60 degree threads in the renders | - | zones listed in `v2/layout.json` |

The labels in the renders are drawn for this project. The accumulator's is redrawn from HYDAC's catalogue
data and is not a copy of a real label; the strut's is the project's own.

## Version 3 (`v3/oleo_strut_detailed.py`): tyre-valve accumulator

| Size | Value | Grade | Source |
|---|---|---|---|
| Accumulator | HYDAC SBO210-0.32E4/112S-210CK | published | Motion listing 02651683, $216.39, made to order |
| Shell height / diameter | 93 / 93 mm | published | HYDAC US brochure PN 02068195 (v1 and v2 used the EN sheet's 95) |
| Oil port | 3/4-16 UNF female (SAE-8), 36 mm hexagon, 21 mm high | published | same brochure |
| Gas valve | version 4: 8V1 (ISO 4570) in a 7/8-14 UNF stub, 41.4 mm beyond the shell | published | same brochure |
| Stub length, valve hexagon, stem length, cap shape | 20 / 11 AF / 14 mm / 28 mm cap | assumed | the brochure gives only the 41.4 overall |
| Temperature range | 5 to 180 °F (NBR); ECO version -20 to 250 °F | published | same brochure |
| Adapter | SAE-8 O-ring boss to -6 JIC, 7/8 in hexagon, 1.38 in long | published | Brennan 6400-06-08-O at Hydraulic Supply |
| Stem bored through under the cap nut | - | our design | for filling and bleeding at the top |
| Charge with the wheel hanging | 15.2 bar (220 psi) for 25 bar at ride height | calculated | constant temperature, 305 cc at full droop, 190 cc at ride |

## Version 4: valve, bigger line, low-friction seal, bypass grooves

| What | Size | Grade | From |
|---|---|---|---|
| Valve | HYDAC DRV-12-01.X/12 (705546): body 73 long, 35 across flats; spindle 44 from the inlet end; boss 20, knob top 82.3 (closed) from the port centreline; knob 38 diameter | published | HYDAC DV/DRV catalogue sheet, SAE size 12 row |
| Valve ports | 3/4-16 UNF female (SAE-8), 350 bar, 90 l/min, check opens at 0.5 bar | published | same sheet |
| Knob height, boss diameter, spindle housing diameter | 31 / 28 / 22.5 mm | scaled | the sheet's photograph and its Pg16 thread |
| Valve's stamped marks | maker, 5000 psi, A and B, type code | redrawn | after the sheet's photograph (which shows the older FluTec name) |
| Union | SAE-8 O-ring boss both ends, 7/8 in hexagon | catalogue part, sizes assumed | Brennan 6464-08-08-O; its page would not load |
| Elbow | SAE-8 O-ring boss to -8 JIC, 90 degrees | catalogue part, sizes assumed | Brennan 6801-08-08-NWO; its page would not load |
| Fitting bore | 9.9 mm (0.391 in) | published | Brennan 6400-08-08-O listing |
| Hose | 1/2 in bore, 20.6 mm outside, 4,000 psi, -8 JIC female swivels | published rating, typical outside size | Magister HHA-D08-08-FJS-12 |
| Hose ferrule | 26 mm | assumed | typical for the size |
| Banjo | M16 x 1.5 to -8 AN, aluminium | catalogue part, bore not stated | Vibrant 11535 |
| Stem cross drillings | two at right angles, 5.5 mm | our design | v3 had one of 5 mm |
| Accumulator position | 270 mm out, valve inlet 25 mm below the banjo | our design | so the hose runs nearly straight; not placed on the car |
| Rod seal | CRC KR-12502: housing 1.671 in, groove 0.166 in, for a 1.247 to 1.250 in rod | published | CRC listing |
| PTFE ring thickness | 2.4 mm | assumed | the listing gives only the housing |
| Rod against seal | Fox shaft listed 1.240 in | open question | 0.18 to 0.25 mm under the seal's rod size |
| Bypass grooves | 4, each 4 mm wide, 0.8 mm deep, 71 mm long: 18 mm of bump and 37 mm of droop past the wear band, plus 5 mm each end | our design | nobody publishes theirs |
| Line as a flow restriction | like a 6 mm hole each way with the valve open | estimated | listed bores, and HYDAC's free-flow figure of about 1 bar at 40 l/min |
| v3's line, for comparison | like a 5.6 mm hole | estimated | 8 mm stem bore, one 5 mm cross drilling, 7.3 mm hose nipple, 7.5 mm adapter |

## What the numbers found

- Fox's 500 psi is a fill range, not a rating: its own air shocks reach about three times their fill pressure
  at full bump (3 : 1 ratio), so 600 to 1,500 psi. This strut reaches 570 psi. No burst rating is published.

- With 148 mm of droop the rod draws 115 cc back out of the accumulator. A 0.32 l accumulator can
  therefore hold at most about 195 cc of gas at ride height, or it runs empty before full droop.
  The page's standard setup uses 190 cc (pre-charge 14.8 bar). A softer gas spring needs the 0.5 l size.
- The coil, once it shares the load with 25 bar of gas, comes off its seat at about 72 mm of droop.

## Not in the model yet

Bump stops, radius arms, axle and chassis shapes.
The car's own ride height, front and rear: every travel figure the generators print assumes stock-height springs.
