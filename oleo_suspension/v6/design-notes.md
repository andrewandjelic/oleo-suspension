# Oleo strut v6: design notes (14 December 2026)

v6 is the strut redrawn to answer the design review (`../sim/design-review.md`) and the safety list that came
out of it. It is one strut with one valve block and one accumulator; the Basic / Pro split is not carried
over yet. Nothing is built, and every ride figure below is from the model, on assumed damper curves.

- Model: `oleo_strut_v6.py` -> `front strut/` (89 parts, 0 clashes). Front corner only.
- Simulation: `../sim/v6_studies.py` (963 runs: 348 to screen, 300 one change at a time, 315 on every road and
  speed the bench has). Results in `../sim/results/v6_*.json`, tables in `../sim/v6_log.txt`.

## The design in one paragraph

The car keeps its own front coil. The gas pushes on the rod's area and lifts the corner: 2.4 mm for every bar,
so 15 bar gives 36.5 mm. At that height the strut sits in the middle of its travel on the lowered turrets
(108 mm bump, 106 mm droop). Oil leaves the strut from under the piston, up the hollow rod, through a steel
hose to a valve block, and into a 0.5 litre accumulator. Small bumps are softened by two bleed jets in the
piston; big hits are caught by the valve block and by the extra bump travel the lift gives.

## The safety list, item by item

| Problem in v4 / v5 | What v6 does | Evidence | Still open |
|---|---|---|---|
| Tube wall 1.3 mm at the grooves | No grooves. Body is steel, 2.250 x 0.250 in DOM bored to 1.834 in: 5.3 mm of wall, 3.6 mm under the end threads | Hoop stress 66 MPa at 150 bar, 105 MPa under the threads (158 MPa at the 225 bar test) | The seller does not state the tube's yield strength (1020 DOM is usually 415 MPa or more). Deep boring and honing a 300 mm tube is a cylinder shop's job |
| No pressure limit on the Basic | A relief valve (Sun RDDA) at 80 bar beside the needle valve, on every strut. Design pressure 150 bar, water test at 225 bar | Highest pressure on 45 road and speed cases: 138 bar; 147 bar with the needle shut | The relief valve is modelled as opening instantly. Peak flow is 147 l/min against its 95 l/min rating |
| The pressure test would damage it | The weakest wall is at 158 MPa in the 225 bar test | as above | |
| Only seal is a buffer seal | Seal head 35 mm long: nylon wear ring, the PTFE buffer seal (CRC KR-12502), a second PTFE seal sold as a rod seal behind it in the same size of groove, then a wiper (CRC ST-125-XL) | The second seal is McMaster 1396N3 (page read 14 December 2026): sold as a rod seal for a 1-1/4 in rod, bronze-filled PTFE on a Buna-N O-ring, groove 1.671 x 0.165 in, 5,000 psi (345 bar), -30 to 230 F, 12 ft/s | Drag assumed 90 N; a pull test on the shaft in hand settles it. The shaft must be measured first. The model's fastest rod speed is close to the seal's 12 ft/s (3.7 m/s) limit, and McMaster says its limits do not hold all at once. Whether oil can be trapped between two seals of this kind is not checked. Its groove is 0.165 in wide; the model draws both grooves 0.166 |
| Top joint leaks | No banjo. The top stem (steel) ends in a male 37 degree flare, JIC -6, cut on the stem itself; a steel hose end seals on it metal to metal. The M16 thread only clamps the mount | Steel JIC fittings are rated 6,000 psi, 3/8 in R16 hose 4,000 psi or more | The flare is machined, not bought: its 37 degree seat needs a good finish |
| A hose failure drops the corner 61 mm onto the bump stop | With its own coil, a corner that loses its gas settles 36 mm, back to standard height | Arithmetic: the coil carries the whole weight at standard height | Losing the oil still loses the damping. Hose gets a heat sleeve; its route on the car is not drawn |
| Strut is the droop stop, aluminium pin | End cap and lower pin are one steel part (4140). A 12 mm urethane bumper with a steel washer under the seal head. A 12 in limit strap that goes tight at 85 mm of droop, 21.5 mm before the strut tops out, from a plate clamped under the turret to a bracket welded to the axle (see "Limit strap and its anchors") | In the model the wheel reaches the strap on the drop, the rock step and whoops; with the strap the strut never reaches its own stop (most droop 92 to 99 mm of 106.5) | The anchors are sized by hand sums on stand-in chassis and axle shapes; three things must be checked on the car (listed in that section). The bumper is a made part (Fox lists one but no part number was found) |
| Mount loads | Not solved | Peak 12.1 kN on the rock step at 20 km/h, against 9.8 kN for the stock shock on the same road; 1.2 kN all the time from the gas | The turret has not been measured or checked. Do this before a prototype |
| Accumulator heat and reserve | HYDAC SBO210-0.5E4 with the ECO diaphragm (rated to 250 F, 121 C; the standard NBR one is 180 F, 82 C), a reflective shield and hose sleeve. 187 cc of oil in reserve at full droop (v4: 15 cc) | HYDAC's catalogue; pressure ratio 5 : 1 against its 8 : 1 limit; precharge 5.8 bar absolute against 0.9 x 10.7 allowed | Where it mounts on the car is still not settled |
| Needle valve can lock the strut | A fixed 3 mm orifice (Sun CNCC) always stays open beside the needle | Needle shut: firm (washboard 1.4 times the stock shock) but moving, 147 bar | Direction confirmed on Sun's pages (read 14 December 2026): the needle valve's check passes freely from port 2 to port 1, and the CNCC has the same flow path, so with all noses (port 1) on the strut's side both meter on compression and open on rebound. Sun's orifice range is 0.016 to 0.153 in, so 3.0 mm (0.118 in) can be ordered; its capacity is 15 gpm |

## Other changes

- **Oil routing.** The hollow rod opens under the piston through a 7.5 mm hole in the piston stem. As drawn
  in v4 the oil joined above the piston and a 20 to 50 cc void opened under it on fast rebounds. In v6 the
  worst void is 2.2 cc (whoops at 30 km/h). The stem is a made steel part welded into Fox's unwelded shaft,
  the way Fox welds its own.
- **Bypass.** Two 0.070 in bleed jets in the piston, which is how Fox sells its 2.0 piston (222-07-001-A).
  They work at every height, so the ride height can be changed with the charge. A slotted sleeve would be in
  the wrong place whenever the charge changed, and the model showed the grooves acted as a plain hole anyway.
- **Return check.** The CNCC's check gives the oil a second way back. Without it the void was 11.6 cc.
- **No floating ball.** It was why the Pro was worse than stock on slow washboard.
- **Stroke 215 mm** (v4: 220): the longer seal head takes 5 mm. Closed 330, open 545 between the shoulders. (With the fallback strap plate under the turret, `STRAP_ANCHORS = True`, the turret sits 10 mm higher and the top stem's collar is 10 mm taller to match: 340 / 555, and the piston rides where it did.)

## What the model says (front corner, this car, 35 psi unless stated; stock shock in brackets)

| Road | v6 | Stock |
|---|---|---|
| Washboard 50 km/h, shake (g) | 0.059 | 0.064 |
| Washboard 30 km/h at 26 psi, shake (g) | 0.091 | 0.102 |
| Washboard 20 km/h, shake (g) | 0.326 | 0.321 |
| Fine chatter 50 km/h, shake (g) | 0.010 | 0.009 |
| Road hump, jolt (g) / time to settle (s) | 0.74 / 1.40 | 0.68 / 1.18 |
| Pothole 50 km/h, jolt (g) | 1.04 | 0.93 |
| Pothole 20 km/h, jolt (g) | 2.5 | 11.5 |
| Speed bump 30 km/h, jolt (g) | 2.3 | 4.6 |
| Sharp speed bump 15 km/h, jolt (g) | 2.1 | 8.5 |
| 250 mm drop, jolt (g) | 1.7 | 3.5 |

- The big-hit gain is mostly the lift: v6 has 108 mm of bump travel where the stock shock on these mounts
  has 72 mm. It is a fair comparison of the two cars, not of the two dampers.
- Small bumps are about 10 % better on washboard at 30 km/h and above, level below that, and level or
  slightly worse on fine chatter. All of it depends on seal drag: at 150 N chatter is 57 % worse than stock
  and washboard is level; at 60 N both are better.
- More jets trade comfort for control: three jets give washboard 0.74 of stock but the body takes 1.7 s to
  settle; one jet gives 1.09 and 1.1 s. Jets that pass one way only did not help.
- Road humps stay worse than stock (the gas adds rate) and the body settles more slowly.

## Coil choice (front)

The baseline is the car's own standard coils. The model takes them as 32 N/mm. A table of genuine springs
(red90.ca, from Jim Allen in Four Wheeler and the workshop manuals) lists the 110's fronts, NRC8044 / NRC8045,
as dual rate, 155 / 215 lb/in (27 / 38 N/mm); which part the spring is on at ride height is not known.

Softer front coils of the same family, run under the v6 strut at 15 bar (`../sim/v6_studies.py coil`):

| | Own coil | Discovery Tdi front NRC2119, 150 lb/in | Range Rover / Discovery V8 front NRC4306, 133 lb/in | Stock shock, own coil |
|---|---|---|---|---|
| Height against standard (mm) | +36 | +41 | +34 | 0 |
| Coil + gas rate (N/mm) | 32 + 5.5 = 37.5 | 26.3 + 5.5 = 31.8 | 23.3 + 5.5 = 28.8 | 32 |
| Body bounce (Hz) | 1.48 | 1.36 | 1.30 | 1.37 |
| Road hump, jolt (g) | 0.74 | 0.66 | 0.62 | 0.68 |
| Road hump, time to settle (s) | 1.40 | 1.21 | 1.24 | 1.18 |
| Washboard 50 km/h, shake / stock | 0.93 | 0.92 | 0.92 | 1 |
| Fine chatter, shake / stock | 1.11 | 1.06 | 1.03 | 1 |
| 250 mm drop, jolt / stock | 0.50 | 0.61 | 0.62 | 1 |

A softer coil removes the one place v6 was worse than stock (road humps), because coil plus gas then comes
out at or below the standard rate. It does nothing for washboard and gives a little back on the biggest hits.
That these springs seat on a 110's front axle and turret is inferred from the shared part family and owners'
reports, not checked. "Comfort" springs sold for the Defender (Alive Tuning, lowered 1 in or standard height)
publish no rates. Old Man Emu's "light duty" front (2760) is 180 to 250 lb/in, no softer than standard.

## Limit strap and its anchors

**2026-12-14:** the car already has limit straps, a generic strap with triangular end plates, from a bolt in
the panel behind the front spring down to a tab on the radius arm, and new ones can be made to length. So the
plate under the turret and the welded axle bracket below are a fallback, not the plan: the plan is the car's
existing anchor points with a strap made to go tight at 85 mm of wheel droop. They are out of the
model since the flat block went in (`STRAP_ANCHORS = False`; set it True to draw them: 106 parts, turret 10 mm
higher, 340 / 555). The three strap pictures in `renders v6` show that fallback.
Not known: what the top bolt goes into (chassis outrigger or body sheet), and the strap's rating (its listing
could not be read). On the radius arm the strap sees more than the wheel-line load.

Drawn in the model on the side opposite the accumulator; which side of the coil it goes on the car (fore or
aft) is chosen at the car. The strap is independent of the strut: neither anchor touches the strut's pin or stem.

**What the strap has to do** (deeper model, every road and speed, `sim/v6_studies.py strap`):

| Strap goes tight at | Stiff strap: most droop, load | Soft strap: most droop, load | Strut reaches its own stop |
|---|---|---|---|
| 80 mm of droop | 87.7 mm, 18.9 kN | 94.6 mm, 9.0 kN | never |
| **85 mm (chosen)** | 92.3 mm, 17.9 kN | 98.7 mm, 8.4 kN | never |
| 90 mm | 96.9 mm, 16.8 kN | 102.8 mm, 7.9 kN | never |

Kartek allows 1 in of stretch per 12 in and rates the webbing at 14,000 to 15,000 lb, but does not say at what
load the stretch is reached. "Stiff" takes it at the rated load (2.45 kN/mm), "soft" at a quarter of it. The
worst road is whoops at 30 km/h. Design load for the anchors: 18 kN. The price is droop travel: the wheel
stops at 92 to 99 mm, not 106.5.

**Hardware (bought):** Kartek 12 in four-layer strap KTKLS312 (4130 ends rated 15,000 lb, 9/16 in holes,
length measured hole to hole), Kartek adjustable chromoly clevis KTKSCLV4130 on a 1/2 in threaded shank,
1/2-20 bolts and nuts. Kartek's own fitting advice: double shear at the bottom, a grade 9 bolt, and never a
tab loaded flat.

**Top anchor (made, bolt-on):** a 10 mm laser-cut plate in S355 / A572 grade 50, the same ring as the turret's
base (150 mm, four 9 mm holes on 132 mm), clamped between the chassis spring seat and the turret by the
turret's own four studs. One ear, 130 mm wide, rests on the seat and carries the clevis shank through a
13.5 mm hole 105 mm from the strut axis, 20 mm past the seat's edge in the model. A jam nut and washer each
side of the ear set the strap's length (about 8 mm shorter to 29 mm longer than drawn). The strap's pull goes
into the chassis as a push on the seat's edge; no welding.

**Bottom anchor (made, welded):** two 1/4 in mild steel tabs 10 mm apart hold the strap's lower bolt in double
shear, 19 mm (1.5 diameters) from hole centre to edge, closed at the sides by two 5/16 in plates that run in
34 mm deep under the spring seat. Drawn against the model's stand-in seat; on the car it is fitted and welded
to the axle's spring seat and tube.

**Hand sums at 18 kN** (yield: S355 355 MPa, mild steel 250 MPa):

| Item | Stress or load | Margin |
|---|---|---|
| Plate ear in bending at the seat's edge (130 x 10 mm, 20 mm arm) | 166 MPa | 2.1 on yield; it folds at about 58 kN, near the strap's 62 kN rating |
| Plate across the ring, between the studs | up to 190 MPa if the plate carried it alone | 1.9; the turret's base ring, clamped on top, shares it |
| Turret studs (M8), plate and turret tipping as one | 1.5 kN on the far stud | proof load of an 8.8 M8 is 21 kN |
| Seat's edge under the ear | about 21 kN push | not checked: the seat is a stand-in |
| Clevis shank, 1/2-20 (103 mm2) | 174 MPa | Kartek gives no rating or heat treatment |
| Strap bolts in double shear | 71 MPa | large |
| Axle tabs: bearing / tear-out | 112 MPa / yields at 46 kN, breaks at about 77 kN | 2.2 / 2.6 |
| Axle bracket side plates in bending at the seat's edge | 124 MPa | 2.0 |

**To check on the car before making anything:**
1. Stud length. The plate adds 10 mm under the turret's nuts; the securing ring's studs must still take a full
   nut. If they do not, the ring needs longer studs.
2. How far the chassis seat reaches under the ear. The sums take its edge 85 mm from the strut axis. If it
   stops shorter, the ear bends more; if it reaches further, the clevis hole moves out with it.
3. That the strap, the clevis and the bolt heads clear the tyre, brake hose and steering on the chosen side,
   through the whole travel and on full lock. The bolt heads are drawn 5 mm from the coil.

**Assumed, to measure in hand:** the clevis's sizes (drawn 31.75 mm wide for the 2 in bolt Kartek lists), the
strap ends' thickness and width, the webbing's width and thickness. The plate and the bracket are not priced.

## Setting it up (planned, untried)

1. Pour 187 cc of oil into the accumulator's oil port, gas side empty.
2. Fill the strut brim-full with the wheel hanging, connect, bleed at the block.
3. Charge nitrogen to 9.7 bar with the wheel still hanging. Lowered, the car settles at 15 bar, 36 mm high.
   (2026-12-14: the piston accumulator's generator works this out as 10.8 bar: 230 cc at 16.0 bar absolute, grown to
   313 cc with the wheel hanging. I could not reproduce the 9.7. Settle which is right before anything is charged.)
4. Each bar more or less moves the corner about 2.4 mm. Hot (80 C) it rises about 10 mm (my sum, not a model run).

No oil pump is needed. The relief valve is set on a bench before fitting.

## Parts that changed, with what was found

| Part | Source | Price |
|---|---|---|
| Body tube: 2.250 x 0.250 in DOM, 12 in | Speedy Metals | $46.67 |
| Fox 2.0 piston with two 0.070 in bleed holes, 222-07-001-A | Kartek (the one-hole piston is $22.00) | not confirmed |
| Fox 1-1/4 in shaft, unwelded, 229-02-00x-B | Kartek | not confirmed |
| Buffer seal CRC KR-12502 | CRC | $24.56 |
| Rod seal, bronze-filled PTFE, 1.671 x 0.165 groove, 1396N3 | McMaster-Carr | $23.99 |
| Wiper CRC ST-125-XL | CRC | $5.61 |
| Wear ring CRC 612-150-050-SC | CRC | $8.70 |
| Steel JIC x ORB adapters, Brennan 6400 series | One Hydraulics | $3.66 to $7.49 |
| 3/8 in hose, JIC -6 swivels, 24 in | several (search results only) | about $22 to $28 |
| Sun NCCB-LCN needle valve | Norcan | $68.58 |
| Sun RDDA-LAN relief valve | Norcan | $74.85 |
| Sun CNCC-XFN orifice with check | Norcan | $49.46 |
| HYDAC SBO210-0.5E4/113S-210CK (ECO) | Motion (search result only) | $504.93 |
| Heat shield sheet DEI 010392, hose sleeve DEI 10418 | DEI, STM | $43.99, $12.73 |
| Limit strap, 12 in four-layer, Kartek KTKLS312 | Kartek | $34.99 |
| Adjustable clevis, chromoly, 1/2 in shank, Kartek KTKSCLV4130 | Kartek | $24.99 |
| 1/2-20 grade 9 bolt 2 in, lock nut, two jam nuts, two washers (Kartek's related parts) | Kartek | $2.99, $0.99, $0.69 each, $0.50 each |

Made parts: body tube (bore, hone, thread), seal head, end cap with pin, top stem, piston stem, valve block
(three Sun cavities, five plugged drillings), top-out bumper and washer, shield. That is more machining than
v4 or v5. A rough re-total from v5's parts is about $1,400 a corner before machining; it has not been costed
line by line.

## Where it goes on the car (open, 2026-12-14)

The car is a Defender 90. Per corner, off the strut, as first drawn (before
the flat block below): valve block with its cartridges 71 x 218 x 69 mm (the 218 is the needle knob one side, the relief valve the other),
accumulator 107 mm across x 153 tall plus its gas valve, shield and clamp. As drawn the pair is
128 x 218 x 284 mm and about 3.5 kg, four times over. Above the turret the stem and hose end stand 77 mm.
No place on the car is chosen.

**Flat block, in the main model since 2026-12-14.** The hard thing to place is the block and accumulator on the
hose's end, not the strut. Same cartridges, cavities, 8 mm side drillings and accumulator as before, so the
oil's path is unchanged, in a different shape:

| | v6 before | v6 now |
|---|---|---|
| Valve block | 71 x 95 x 69, a valve out of each of three faces: 122 x 218 x 121 over them | 122 x 66 x 44 slab, all three valves in one face: 130 deep over the knob, held flat by two M6 x 50 screws |
| Accumulator | hangs from the block on a union | on its own, in its clamp, on a 1/2 in hose (120 mm free as drawn): 107 mm ball, 175 long |
| Biggest single piece | 128 x 218 x 284, about 3.5 kg | the ball; the block is about 1.3 kg with its valves (estimate) |
| Drillings to plug | 5 | 4 |
| Added parts | | one SAE-8 to JIC-8 adapter, one -8 hose with two swivel ends, two M6 screws |

How it is drawn: both pieces on one panel that stands between the strut and them (on the car: the inner wing,
hardware on the engine-bay side), block above, strut port up, accumulator port down, valves and the plugged,
engraved face looking away from the panel. The accumulator's bracket is on the same panel, 0.2 m lower. That
is an illustration, not a place on the car: the two pieces can now go apart, anywhere the hoses reach. The heat
shield is drawn to one side; it goes on whichever side faces the heat.

`hose_end_compact.py` -> `hose end compact/` (31 parts, 0 clashes) was the first study of this, with the block
lying down; it is superseded.

The accumulator stays the diaphragm ball on purpose. A slim piston accumulator (Parker ACP class, about 60 mm
across) would pack better, but a piston has to break free of its seals: one trade article gives 10 psi on a
1,000 psi charge. 0.7 bar on the rod's area is about 54 N at the wheel, on top of the 90 N assumed for the rod
seals, and the small-bump result does not survive 150 N. Not modelled; it is an estimate from one figure.
Not checked: the second hose's pressure loss (1/2 in bore), Sun's minimum spacing between cavities (34 mm
drawn), the real depth of the plugs, and whether two M6 screws are enough for the block on a thin panel.

**Shock-style reservoirs (Fox, King) as the accumulator, looked into 2026-12-14.** They are slim floating-piston
accumulators (Fox: piston with one O-ring and a wear band, end caps on internal snap rings, per Fox's exploded
view and bypass rebuild manual). Neither maker publishes a pressure rating for the reservoir. What is stated:
Fox's rebuild manual charges to 200 psi; ICON gives 150 to 180 psi; a King rebuild article gives 130 to 150 psi
minimum and 180 to 200 common; forum posts quote King at 150, with 200 as a ceiling. v6 asks more: 218 psi
(15 bar) at rest and about 350 to 430 psi (24 to 29 bar) at full bump (230 cc of gas squeezed by 84.5 cc, slow to
fast), more when hot. So one would run at about twice the makers' fill figures on our own proof test, with no
rating behind it. The makers' high-pressure parts are other bodies, not reservoirs: Fox air shocks 10 to 500 psi
(Kartek's page), King bump stops "up to 400 psi" (a seller's listing). Not found: a reservoir sold on its own,
its bore, wall or volume. Friction is not sourced either; my estimate for one O-ring on a 57 mm piston is 6 to
15 N at the wheel, well under the industrial type's 54 N. Open options: ask Fox and King for a rating, or make
our own floating-piston tube from the strut's steel tube stock. Until then the HYDAC ball stays (rated 210 bar).

## Not done

- Rear strut, the web page, a bench entry, a full parts list with links. (Photoreal renders are in `renders v6`.)
- The Basic / Pro split.
- Anything measured: the Fox shaft and piston in hand, seal drag, the turret, the car's corner weights.
- Peak flows (up to 147 l/min) are above the accumulator's and the relief valve's 95 l/min ratings.
- The piston stem's hole leaves 1.8 mm of wall under its 1/2-20 thread; it carries only the damping force,
  but it should be checked by someone who makes shock shafts.
- Where Fox drills its bleed holes, and so where they are drawn, is not confirmed.

## The accumulator is the buyer's choice (2026-12-14)

The accumulator is an option a buyer chooses. So v6 is built both ways by the one generator (`ACCUMULATORS` in `oleo_strut_v6.py`), each a whole
assembly in the same coordinate system, everything but the accumulator identical:

| Folder | Accumulator | Parts | Clashes | Renders |
|---|---|---|---|---|
| `front strut` | HYDAC 0.5 l ball | 89 | 0 | `renders v6` |
| `front strut piston accumulator` | our piston accumulator | 96 | 0 | `renders v6 piston accumulator` (the six views that differ) |

Render either with `photo_scene.py -- --version v6 [--accumulator piston]`.

As drawn the tube hangs under the block on the same panel, its gas valve's cap 2 mm off the floor, on 64 mm of free
hose with a 12 mm jog (the tube's 30 mm radius plus its clamp stands further off the panel than the block's port).
That is a drawing convenience: on the car the hose length and the tube's place are free. No heat shield is drawn
on the tube.

## Option: our own slim piston accumulator (designed 2026-12-14, not built)

Asked for after the Fox / King reservoir search found no pressure rating to rely on. It replaces the HYDAC ball
with a 60 mm tube shaped like a shock's reservoir, built for this strut's pressure. Generator
`piston_accumulator.py`, parts in `piston accumulator/` (21 parts, 0 clashes); to-scale picture
`piston accumulator compared.png`.

| | HYDAC 0.5 l ball | Piston accumulator |
|---|---|---|
| Off the panel x across x tall, mounted, with its hose adapter (mm) | 139 x 139 x 191 | 76 x 95 x 290 |
| The vessel itself | 107 ball | 60.3 tube, 251.5 long |
| Gas with the car standing | 230 cc | 230 cc (same spring, ride results carry over) |
| Oil left with the wheel hanging | 187 cc | 40 cc |
| What separates gas and oil | welded-in diaphragm, 80 C limit | sliding piston, one O-ring |
| Rated | 210 bar by HYDAC | ours: 150 bar design, 225 bar water test (not built, not tested) |
| Can be opened and reseated | no | yes, three O-rings |

**Parts.**

| Part | What | Source, price | Confirmed? |
|---|---|---|---|
| Tube | honed cylinder tube 2.000 in bore x 2.375 in OD, 1026 DOM, cut 9.9 in | CRC HT-2375X2000, $3.40 / in (about $34) | size, grade, price read on the listing; bore tolerance and finish not stated there |
| End plugs (2) | steel, turned, one O-ring groove each | made | |
| Piston | 6061, turned, cup on the gas side | made | |
| O-rings (3) | AS568-224 nitrile 70 (1.734 x 0.139 in) | any seal house, under $1 each | size yes; gland depths are from memory of Parker's handbook |
| Wear band | bronze-filled PTFE strip 3/8 x 1/8 in, cut to length | McMaster wear-ring stock | exists per search; price not read |
| Retaining rings (2) | Rotor Clip HO-200 internal ring, 2.000 in housing | G.L. Huyett and others | groove 2.122 x .068 in, allowable thrust 10,300 lb groove / 17,763 lb ring from Huyett's sheet; one listing says groove 2.127, check Rotor Clip's own sheet |
| Gas valve | AN6287-1 strut valve, 3,000 psi, 1/2-20, tyre-type stem | Aircraft Spruce 06-00395, $44.75 | rating, thread, 1.784 in length, 3/4 in hexagon from the listing; its gasket is AN6227B-4 |
| Oil port | SAE-8 boss, same adapter and 1/2 in hose as the block | as the block | |
| Clamps (2) | split clamps for a 2 3/8 in tube | made, or a 2.25 to 2.45 in reservoir clamp kit (Fabtech, $76) | drawn generically; the kit's fit is not checked |

MS28889-2 ($22.50, Aircraft Spruce 06-04161) is the cheaper valve, but its listing gives neither thread nor rating.
A quad ring in place of the piston's O-ring would roll less, but no -224 quad ring listing turned up.

**Numbers the generator prints.**
- Gas 313 / 230 / 145 cc (wheel hanging / standing / full bump); piston travel 83 mm, 0.38 of the wheel's.
- Pressure 10.8 bar charge with the wheel hanging, 15 standing, 24 to 29 bar at full bump. That is all it sees in
  normal use. It is sized for the strut's 150 bar because with the gas lost the piston sits on the gas plug and the
  oil side can see what the strut sees.
- Tube wall 4.76 mm, 3.21 at a ring groove: hoop stress 119 MPa at 150 bar and 178 MPa at 225 bar (yield taken as
  355 MPa for ST 52.3; the listing gives no figure).
- Load on each plug 30.4 kN at 150 bar, 45.6 kN at 225 bar. The ring maker's allowable on the groove is 45.8 kN, so
  the water test sits right at the catalogue limit and 150 bar at two thirds of it. Normal use is about 6 kN.
- About 2.9 kg with clamps, from the model's volumes.

**Friction (estimate, not a test).** One -224 O-ring with about 12 % squeeze and no pressure across it: about 20 N
to keep moving and perhaps 60 N to break free after sitting (Parker's friction method from memory). The piston moves
0.38 of the wheel's travel, so that is about 8 N and 23 N at the strut, against the 90 N of rod-seal drag the
small-bump result assumes and the 150 N where it fails. The same pull test that settles the rod seal settles this.

**Why a snap ring and not a thread.** It is how Fox holds its reservoir caps, it needs one groove and no thread
cutting, and a plug has to be pushed inwards to free its ring, which cannot happen with pressure behind it.

**Not settled.**
- It is a home-made gas pressure vessel. Nothing here has been built or pressure tested; the first test must be
  with water, behind a guard.
- The tube's bore tolerance and finish for a sliding O-ring are not on the listing: measure the piece in hand.
- Gland depths, the ring's exact groove, and the valve's seat (drawn as a plain 1/2-20 hole) need the makers' sheets.
- Corrosion: plain steel, to be plated or painted; the bore relies on oil one side and dry nitrogen the other.
- The piston is short for its bore (32 on 50.8) and leans on one wear band; Fox's is the same pattern.
- Nitrogen will slowly pass the O-ring into the oil, as in any floating-piston shock; the check interval is unknown.
- The heat limit moves from the diaphragm (80 C) to the nitrile O-rings (about 100 C continuous); a shield still helps.
- Not costed for machining: three turned parts and two grooves a corner.
- Not in the simulation (same gas volume, so the spring is unchanged; the added friction is not modelled).

**Renders, same day.** The Sun marks on the three cartridges were half hidden under each hexagon: the render
script grouped faces by direction and picked up the round body beside the flat. It now groups by plane; the nine
pictures that show the block are being re-rendered (check them before use).

## Hose ends and hose, as drawn (2026-12-14)

The hose ends in the first renders looked like ringed air-conditioning crimps, not hydraulic ones, and the hose
carried no printed ratings. Both are redrawn; this is how the parts look, not
a change to the design.

- **Crimp shells.** `partlib/fittings.crimp_shell(od, length, hose_od)`: a neck swaged onto the fitting's
  stem, a shoulder, a barrel squeezed in 0.9 mm on the radius with eight die flats and a low rib between
  dies, and a bell mouth where the dies stop short. Used by the hose ends of v4, v5 and v6 (through
  `ferrule()` in the v4 generator). Shell sizes are unchanged and still typical, not from a crimp chart:
  22 x 26 mm on the 3/8 in hose, 26 x 28 (v6) or 26 x 30 (v4, v5) on the 1/2 in hose. Gates and Parker
  publish crimp diameters only through their own crimp-data tools; a hose shop crimps to those.
- **Hose.** Rendered as a wrapped-cover two-wire hose with a white layline. No maker is chosen, so the print
  carries no brand, only what every such hose states, with the standards' own figures for the size:
  `3/8" (10 mm) 33.0 MPa (4800 PSI) EN 857 2SC SAE 100R16` and `1/2" (12 mm) 27.5 MPa (4000 PSI) EN 857 2SC
  SAE 100R16`. Both are far above the 150 bar (15 MPa) design pressure.
- **Not drawn:** the wrench hexagon on the fitting's stem between the swivel nut and the shell, and the
  maker's stamp on the shell.

### Hose routing (same day)

A crimp is rigid and in line with its fitting, so the hose has to leave it straight, and the first hoses
looked lofted. They were: a smooth curve through four points, which bent inside the
shells and, measured, ran as tight as about 31 mm radius on the 3/8 in hose. Now every hose is routed by one
rule, `partlib/features.hose_s_bend`: dead straight for one hose diameter beyond each shell's mouth, then an S
of two equal arcs. The generators print the radius and v6 refuses to build under the hose's minimum.

| Hose | Bend radius as drawn | Minimum (SAE 100R16) |
|---|---|---|
| v6 strut to block, 3/8 in | 117 mm | 63.5 mm (2.5 in) |
| v6 block to HYDAC ball, 1/2 in | 118 mm | 89 mm (3.5 in) |
| v6 block to piston accumulator, 1/2 in | straight | 89 mm |
| v4 and v5, banjo to valve, 1/2 in | 112 mm | 89 mm |

What had to move in v6 to get there:

- **The two swivel elbows face each other** (each turned 7.5 degrees), so the strut's hose lies in one upright
  plane and only has the 25 mm drop to take up. Before, it also had 32 mm of sideways offset.
- **The block stands 12.2 mm off the panel on two spacers** (M6 x 60 screws, were 50). Its lower port is then
  exactly in line with the piston accumulator's axis, so that short hose hangs straight; with the ball the
  sideways offset falls from 33 to 21 mm.
- **The ball hangs 30 mm lower** (150 mm of free hose, was 120) to give its S room.
- Parts: 91 with the ball, 98 with the piston accumulator, 0 clashes in both.

The minimum radii are the SAE 100R16 figures from memory (half of 100R2's 5 in and 7 in); check the chosen
hose's own sheet. A short straight hose between two fixed fittings (the piston accumulator's) has no slack for
the hose shortening under pressure; a hose shop would say whether to offset it or use a rigid adapter there.

