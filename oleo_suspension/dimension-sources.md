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

## The v6 rear strut (`v6/oleo_rear_v6.py`, 14 December 2026)

The v6 front strut turned over, with a new eye cap that carries the hose port. It reuses the rear corner's
stand-ins above (top mount, pin, coil, seats); these rows are what is new or changed.

| Size | Value | Grade | Source |
|---|---|---|---|
| Rear coil rate | 225 lb/in = 39.4 N/mm | published | red90.ca table of genuine springs, NRC9448 / NRC9449 (free lengths 388.9 / 375.9 mm) |
| Rear corner sprung weight at kerb | 240 kg | assumed | what that coil carries at 330 mm fitted height (237 / 184 kg driver / passenger side); not weighed |
| Laden case | +160 kg a corner (400 kg) | assumed | a loaded 90; the rear axle limit of 1380 kg would be about 575 kg a corner |
| Ride length at standard height | 402 mm | assumed | as the v1 rear row above; measure eye centre to the axle pin's shoulder on the car |
| Stroke | 200 mm | our design | closed 358 / open 558 against the fitted Bilstein's 348.0 / 557.5 |
| Gas pressure, car standing | 18.5 bar | our design | 1.98 mm of lift per bar (rod area 779 mm2 on 39.4 N/mm): 36.6 mm, the front's lift |
| Tube end to eye centre | 47 mm | our design | port centre 15.5, half the 3/4-16 thread 9.5, 5 mm of metal, half the eye bush 17 |
| Hose port in the eye cap | SAE-8 O-ring boss, 3/4-16, 14.5 deep, 27 mm spot face | published | SAE J1926-1 sizes from memory; check the standard before cutting |
| Drillings from the port to the bore | 10 mm | our design | |
| Hose, cap to block | 1/2 in, -8 ends | our design | the same hose and ends as the block-to-accumulator line |
| Eye cap material | 4140 | our design | not stress-checked beyond hand sums |
| Rear shim stack | the front's, 20 % softer | model only | `sim/v6_rear_study.py`; no shim list drawn |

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
| Valve body end chamfers | 2.1 mm at 45 degrees, both ends | assumed | the body is hexagon bar turned at each end, as in the catalogue photograph; the chamfer size is our pick |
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

## Version 5, the "Pro" (begun 14 December 2026, not published)

The v4 strut (the "Basic") with a valve block on the accumulator in place of the single valve.
Generator: `v5/oleo_strut_v5.py` (85 parts, 0 clashes).

| Size | Value | Grade |
|---|---|---|
| Sun cavities T-10A and T-13A: thread M20 x 1.5-6H (pitch diameter 19.026 / 19.216, at least 12.70 of full thread); mouth 21.82 / 21.87; seal bore 20.63 / 20.68; bores 18.54 / 18.64 and 17.45 / 17.50 | depths from the locating shoulder: seal bore to 3.96; nose bore from 32.16 to 39.80 / 39.93 (T-10A) and from 27.38 to 35.05 / 35.18 (T-13A); side port centre 20.63 / 18.26 | **Sun's own cavity drawings**, metric sheets, read on sunhydraulics.com on 14 December 2026 (opened in the owner's browser). The first v5 drawing used Weber-Hydraulik's copies, which give the low limits and put the T-10A side port at 20.2 |
| Port 1 (at the nose) of both cavities | 13.49 mm, open to at least 45.2 mm (T-10A) and 40.4 mm (T-13A) from the shoulder for the valve's working parts | Sun's cavity drawings. The first v5 drawing had 10 mm; the block now has one 13.49 mm drilling from cavity to cavity |
| Cavity tolerances | 0.13 mm unless stated; all diameters true to the thread within 0.05 mm; finish 1.6 on the seal bores; socket clearance 31.75 mm round each valve; at least 14.28 mm from a cavity's centre to an edge | Sun's cavity drawings |
| Cavity tools | form drill 994-013 and form reamer 995-013 (T-13A), M20 x 1.5-6H tap 998998 | Sun's cavity page. Sun's note on making cavities is a PDF I could not open |
| Cartridge hexagon | 22.2 mm (7/8 in) | Sun datasheets |
| Relief valve RDDA-L: height above the block; lock nut; screw socket; turns | 59.2 mm (2.33 in); 9/16 in; 5/32 in; 6 turns from the lowest to the highest setting | Sun's own page |
| Relief valve RDDA, B range | 20 to 105 bar, set at 70 bar at 15 l/min when it leaves Sun; adjust only with the pressure off; pressure at the outlet adds to the setting one for one | Sun's own page |
| Needle valve NCCB: turns; check spring (the C in KCN) | 5 turns from shut to fully open; the return check opens at 2 bar (other springs: 0.3, 1, 3.5, 5 bar) | Sun's own page |
| Needle valve NCCB-K hand knob: height above the block | 63.5 mm (2.50 in) | Sun datasheet |
| Hand knob and lock knob diameters | 29.7 and 31.8 mm | Sun knob kit 991-011 (the aluminium kit; the standard K knob is black plastic, kit 991-211, whose sheet gives no diameters) |
| Cartridge outsides (hexagon height 12 mm, stems) | simplified | assumed |
| Valve block | 46 x 95 x 104 mm aluminium, about 1.05 kg | my design |
| Floating ball | 16 mm chrome steel ball, 15 mm free travel each way (3.0 cc) | my design; the travel comes from the bench |
| Ball bore | 16 mm reamed from the bottom for a sliding fit; a 13 mm pocket above it, 11 mm deep, whose edge is the top stop | my design |
| Centring springs | SPEC C04800351000M: 12.2 mm outside, 0.89 mm wire, 25.4 mm free, 1.26 N/mm, solid at 8.9 mm | catalogue figures as a search found them; 25.0 mm long with the ball centred, 10.0 mm at a stop |
| Retaining ring (bottom stop) | spiral ring, 1.0 thick, 13.6 mm inside, 16.9 mm groove | assumed (Smalley VHM-16 class); the lower spring passes through it |
| Union's and elbow's reach into a port | 11 mm | as v4 drew the fittings; the lower spring sits on the union's end |
| Upper zone and the cartridges' nose ports | 10 mm drillings | my design (the cavity allows up to 13.5 mm) |
| Drillings and plugs | three 8 mm drillings, three 7/16-20 hollow hex plugs (6408-H04-O) | my design; the cross drilling starts 0.1 mm above the bottom port |
| Block ports | 3/4-16 UNF (SAE-8), 12.5 mm deep, as on the accumulator | same fittings as v4 |

The first v5 drawing had a 16 x 20 mm dowel pin as the float, with springs drawn in the travel gaps. Neither was
real: a 25 mm spring cannot close to nothing, and an m6 dowel pin is a press fit in an H7 bore. The ball and the
spring pocket replace them.

Bench figures used for v5, from Sun's own curves: needle like a 3.5 mm hole, about 4 of its 5 turns (fully open
it passes about 20 l/min at 7 bar, which is like a 3.9 mm hole). On the way back the oil uses the needle until
the check's 2 bar spring gives; past that the check is like a 5.4 mm hole (Sun: 19 bar at 60 l/min with the
needle shut). Relief set at 50 bar across the valve, rising about 0.19 bar per l/min (Sun's B-range curve).
The first v5 runs assumed 0.3 bar per l/min and a 40 bar setting; with Sun's flatter curve 40 bar lets too much
past (the drop goes from 1.5 to 1.9 g), and 50 bar gives what the earlier runs showed. The check's spring
hardly matters: 2 bar or 0.3 bar give the same results within 2 %. Float 3 cc each way behind an 8 mm passage,
centred with 1 bar at its stop (the catalogue spring gives 19.4 N on 201 mm2 = 0.97 bar). The ball is treated
as a perfect seal; leakage past it is not modelled.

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
