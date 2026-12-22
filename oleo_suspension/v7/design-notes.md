# Oleo strut v7: design notes (15 December 2026)

v7 set out to be an all-in-one strut in the manner of the Nimbus and Fox air shocks: the gas inside a large
hollow rod, and no hose, accumulator or valve block. That does not work at this strut's length. What does
work is version 6's own strut with the gas in a small rigid bottle screwed onto its top stud. Nothing is
built; every ride figure is from the model, on assumed damper curves and an assumed seal drag.

- Models: `oleo_strut_v7.py` -> `front strut/` (70 parts, 0 clashes) and `oleo_rear_v7.py` -> `rear strut/`
  (72 parts, 0 clashes). They load v6's generators for the strut itself, so `../v6/` has to stay where it is.
- Simulation: `../sim/v7_study.py` (studies `sizes`, `tune`, `final`, `bottle`, `drawn`, `drawn2`), results in
  `../sim/results/v7_*.json`.
- Working pictures (not renders): `pictures/`.

## Why the gas cannot live inside the rod here

1. **The rod is too short to hold it.** The gas has to fit inside the rod at full droop, when it is largest:
   230 cc standing plus the 83 cc the rod draws out on the way down, 313 cc. The rod has about 236 mm of
   inside length; v6's rod holds roughly 120 cc and a 1-5/8 in rod about 150 cc. A fatter rod does not
   help, because the volume it sweeps grows with the same area: the rod would need to be longer than the
   stroke by a margin this strut does not have (closed length 330 mm, stroke 215 mm).
2. **So the gas and oil would share the chambers**, as an emulsion. That is how Fox's air shock works, and
   Nimbus describes its unit the same way. Fox's owner's manual says an air shock goes body up, shaft down;
   shaft up, the first third of the stroke is undamped, because the piston moves through gas. Our front has
   to be rod up: the body does not pass the narrow top of the turret. The model cannot follow gas passing
   the valves, so an emulsion front could not be checked here at all.
3. **Fox 2.5 air shock parts do not fit the front.** Body 63.5 to 70 mm, and the catalogue seal for a
   1-5/8 in rod needs a 54 mm housing (a head of 60 mm or more). The gap between the turret hoops where the
   body top reaches at full bump is estimated at 58.6 mm. v6's 57 mm body clears it by under 1 mm a side.
   A bought Fox air shock is also longer closed than this mount allows (from memory, not checked).
4. **A plunger with no recoil chamber** (the simplest all-in-one) wallows in the model: 3.9 s to settle
   after a hump, voids of 85 cc, fine chatter 13 times the stock shock's.

The runs behind this are the `sizes`, `tune`, `final` and `bottle` studies. The first three assume the rod
can hold the gas, so they only show what a bigger rod would do to pressure and ride: about half the
pressure (70 to 85 bar worst against 138), and worse fine chatter unless seal drag comes down.

## The design: v6 with the gas on top

| Part | What it is |
|---|---|
| Rod, piston, body, seals, mounts, coil | Version 6's, unchanged |
| Top stem | Longer. The M16 thread runs on above the top nut; a 14 mm plain end with an O-ring enters the bottle. Bored 8.5 mm |
| Gas bottle | 6061-T6, 76 mm bore, 6 mm wall, 88 mm across. Screws onto the stem down against the top nut, so it also locks the nut |
| Valve plate | Steel, in a 2.000 in pocket in the bottle's floor, held by a Rotor Clip HO-200 retaining ring |
| Pressure limit | Six 6 mm ports under a disc held down by three disc springs on an M10 bolt (80 bar, as v6's relief) |
| Jet | A 0.5 mm slotted shim under that disc; its six slots add up to one 4.9 mm hole (v6's needle setting). It bleeds sideways under the oil |
| Free return | Six 5 mm ports covered from below by a light check ring |
| Cap | Screwed (M80 x 2) with an O-ring, carrying an MS28889-2 strut charging valve (1/2-20, 5,000 psi) |

The bottle is the highest point of the strut, so the gas stays on top of the oil by itself. No bladder,
diaphragm or floating piston is needed, and none of the three Sun cartridges.

Sizes as drawn:

- Gas: 230 cc standing, 145 cc at full bump, 313 cc at full droop. The bottle holds 341 cc above its valve
  plate, so 28 cc of oil (about 11 mm deep) still covers the valve at full droop.
- Bottle: 88 mm across and 150 mm tall on top of the nut; 185 mm with the charging valve. Its top stands
  217 mm above the top of the turret. v6's hose elbow stood 59 mm above the nut.
- Weight: bottle 1.07 kg, cap 0.37 kg, valve parts about 0.2 kg, oil about 0.1 kg. Roughly 1.7 kg on the stud.
- Parts: 70, against 91 (v6 with the ball) and 98 (v6 with the piston tube).
- Wall stress in the bottle at 100 bar: about 63 MPa (6061-T6 yields near 240 MPa).

## What the model says

Front corner, all 45 road and speed cases; ratios are against the stock shock on the same road (below 1 is
better). "v7 as drawn" passes all oil through the 7.5 mm piston stem and the 8.5 mm top stem in line.

| | v6 as drawn | v7 as drawn | v7, seal drag 60 N |
|---|---|---|---|
| Washboard 50 / 30 / 20 km/h, shake | 0.93 / 0.89 / 1.02 | 0.92 / 0.93 / 1.08 | 0.85 / 0.88 / 1.07 |
| Fine chatter, shake | 1.11 | 1.19 | 0.96 |
| Pothole 20 km/h, jolt | 0.22 | 0.23 | 0.23 |
| Speed bump 30 km/h, jolt | 0.51 | 0.52 | 0.52 |
| 250 mm drop, jolt | 0.50 | 0.49 | 0.49 |
| Road hump: jolt (g), time to settle | 0.74, 1.40 s | 0.75, 1.38 s | 0.75, 1.44 s |
| Highest oil pressure (bar) | 138 | 142 | 142 |
| Largest void under the piston (cc) | 2.2 | 6.6 | 6.9 |
| Highest mount load (kN) | 12.1 | 12.4 | 12.4 |

- It rides like v6. Fine chatter is a little worse (1.19 against 1.11) because the hose's give is gone.
- A 160 cc bottle (20 mm shorter) costs little: 146 bar, chatter 1.20, hump jolt 0.78 g.
- The comparison flatters v6 slightly: v6's two 7.5 mm holes were modelled as one 7.0 mm hole.

## Open, in order of weight

1. **Room above the front turret.** The bottle's top is 217 mm above the turret's top, on the car body side.
   What is above each turret on this car (bonnet, inner wing, air box, servo) is not measured. Shorter
   options: a 160 cc bottle (-20 mm), a fatter can (100 mm bore, about 110 mm tall), a tyre-type valve out
   of the side (-35 mm).
2. **The oil way is the limit.** Oil returns through the piston stem's 7.5 mm bore, which cannot grow (1/2 in
   Fox post). The model shows small voids under the piston on whoops and speed bumps (up to 6.6 cc; v6 2.2).
   With the stems taken as one 8.5 mm hole the void is zero and the peak 125 bar.
3. **Weight on the stud.** About 1.7 kg stands on the M16 stud above the rubber bushes and will rock on
   them. Not analysed. The cap is drawn heavier than it needs to be.
4. **The valve is drawn, not designed.** Disc spring preload, the check ring's spring and the slot sizes are
   not calculated, and there is no outside adjuster: the jet is changed by swapping a shim with the bottle off.
5. **Gas over oil with no separator.** Sloshing can carry gas down the stem on a long rough run; nitrogen also
   dissolves in the oil under pressure. The model has neither. One run with oil ten times springier (a
   stand-in for some foam) made big hits worse: drop 0.68 and rock step 0.63 of stock, against 0.49 and 0.31.
6. **It is a home-made gas pressure vessel**, like v6's piston accumulator: it needs a water test before gas.
7. **Gap between the turret hoops.** Still an estimate from photos; v6's body needs it as much as v7's.
8. **Turret covers (front).** The factory access hole above each front turret takes the bottle, with no new hole
   in the body. A taller printed cover (ASA, not PLA) goes over it: vented, with an air gap round the bottle,
   because the damper's heat now ends up in the bottle's oil, and a plug over the charging valve. Not drawn.

## The rear: the same bottle on a hose (15 December 2026)

The rear strut hangs body up from an eye on the chassis pin, so it has no stud to carry a bottle; but there is
far more room round the rear for one on a hose. So the rear is v6's rear strut, eye cap and 1/2 in hose
unchanged, with the hose going to the front's bottle standing upright on a bracket. Gone against v6's rear:
the valve block, its three cartridges, the second hose and the accumulator.

- **Bottle:** the front's, 15 mm taller (the rear droops 119 mm, not 106): 409 cc above the valve plate against
  323 cc of gas at full droop. Its foot has an SAE-8 port in the side for the hose, drilled to the middle and up
  into the oil space under the plate, and three M8 tapped holes underneath for the bracket.
- **Upright, port at the bottom.** That keeps the gas at the top. The bottle does not have to sit higher than
  the strut.
- **Hose:** v6's rear hose, same ends, same 122 mm bend radius (minimum 89). The eye cap and the bottle are
  both on the chassis, so the hose only follows the strut's swing on its eye.
- **Bracket:** a stand-in plate and leg. Where it fixes to the car is not chosen.
- **In the model it rides exactly as v6's rear** (`sim/v7_study.py rear_remote`, all roads): the model cannot
  tell a gas bottle from the ball accumulator, since neither runs out of oil. Worst pressure 133 bar empty and
  **167 bar loaded, still over the 150 bar design pressure**, as v6's rear.



- Fox 2.5 air shock shaft 229-43-001-A: 1-5/8 in hollow, 16.575 in long (Kartek). Bore not published.
- Fox owner's manual 605-00-035 rev B: air shocks body up, shaft down; 10 to 500 psi nitrogen.
- Seal for a 1.625 in rod: Hallite 605 U-seal RTU25-1.62-37, housing 2.125 in. CRC lists no low-drag PTFE
  seal in that size.
- Charging valve MS28889-2: 1/2-20 UNF, 5,000 psi (about $22).
- Rotor Clip HO-200: internal retaining ring for a 2.000 in housing (already in `partlib.hardware`).


## The car's rear top mount: Terrafirma TF512 (drawn 2026-12-15)

The car has Terrafirma's TF512 "Lowered Top Shock Mounts - Rear" (50 mm more droop by hanging the shock lower on the
chassis; Defender 90/110/130, Discovery 1, Range Rover Classic). The v7 rear now draws it in place of v1's stand-in:
a yellow-zinc triangular plate with two pairs of bolt holes along its straight edge and one at the rounded tip, a
collar welded on, and the pin the eye hangs on, with a washer and M12 nut.

- Terrafirma publishes no drawing, sizes or material; the shape is scaled from the maker's one product photo, so the
  plate's size, thickness (8 mm) and hole spacing are estimates.
- The collar is drawn 36 mm across so it clears the eye cap's band; the photo suggests a bigger one. If the real
  collar is bigger, the eye cap's band may need a relief there. A tape measure on the mount settles it.
- Pin height and position are unchanged from v1 (the pin is what sets the strut's length).

## Tuned for small bumps (the aim), 15 December 2026

The aim for this car is slow off-road driving: the best small-bump ride, with the option of a firmer setting. `sim/v7_study.py comfort` (front, v7 as drawn with the oil way as drawn; against stock, below 1 is better):

| Front | wb50 | wb30 | wb20 | chatter | hump settle | pothole | drop | rocks | whoops | worst bar | void cc |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v7 as drawn | 0.92 | 0.93 | 1.08 | 1.19 | 1.38 s | 0.23 | 0.49 | 0.31 | 0.34 | 142 | 4.8 |
| piston jets x 1.5 | 0.77 | 0.80 | 1.05 | 1.13 | 1.46 s | 0.23 | 0.53 | 0.31 | 0.34 | 142 | 7.3 |
| bottle jet x 1.3 | 0.86 | 0.86 | 0.98 | 1.18 | 1.44 s | 0.21 | 0.67 | 0.57 | 0.44 | 123 | 7.6 |
| seal drag 60 N | 0.85 | 0.88 | 1.07 | 0.96 | 1.44 s | 0.23 | 0.49 | 0.31 | 0.34 | 142 | 5.2 |
| comfort: both jets, drag 90 N | 0.71 | 0.73 | 0.94 | 1.12 | 1.77 s | 0.21 | 0.65 | 0.57 | 0.46 | 123 | 10.3 |
| comfort + drag 60 N | 0.63 | 0.68 | 0.93 | 0.94 | 2.10 s | 0.21 | 0.66 | 0.57 | 0.46 | 123 | 10.8 |
| comfort, firm (bottle jet x 0.8) | 0.88 | 0.90 | 1.22 | 1.14 | 1.40 s | 0.23 | 0.53 | 0.26 | 0.24 | 146 | 7.9 |

(stock settles in 1.18 s after the hump.) Seal drag alone decides chatter. Bigger jets make washboard far smoother but
the body floats after a hump and the oil voids more. Every setting stays well ahead of stock on big hits. An outside
adjuster on the bottle jet would give the choice between comfort and firm; none is drawn.

## Audit, 22 December 2026

Hand sums on the drawn sizes (`sim/audit_hand.py`) and three sets of runs (`sim/audit_sim.py`, `sim/audit_gas_trap.py`).
The model, renders and page have not been changed. **As drawn, v7 should not be built.**

Faults, worst first:

1. **Gas and oil share the bottle with nothing between them.**
   - Front, full droop: 28 cc of oil, 8.7 mm over the plate (5.9 mm at -15 C). A tilt of about 22 deg bares a return
     port, so slow articulation on a side slope can draw gas into the strut.
   - The jet and the pressure limit discharge under only about 27 mm of oil at ride height (18 m/s at 14 l/min, 140 m/s
     at the limit), so foaming is likely. Not modelled.
   - Gas that gets in rises through the piston jets and collects under the seal head; the only way out is back down
     through the piston. Rock step, linear stand-in for the pocket: 4.3 g clean, 7.5 g with 5 cc, 9.6 g with 10 cc.
   - Nitrogen dissolving in the oil costs roughly 2.4 bar (about 6 mm of height) after a charge (0.085 vol/vol/bar, from memory).
   - Fix: a floating piston in the 76 mm bore (one O-ring and a wear band, as in v6's piston accumulator). About 25 to
     30 mm more height. The bottle may then lie at any angle.
2. **The pressure limit cannot work as drawn.** Three 20 x 10.2 x 1.1 disc springs go flat at 1,976 N. 80 bar on the six
   ports is 1,357 N, but once the disc lifts the pressure can reach up to 774 mm2 (6,190 N at 80 bar): it would snap
   flat open and might not shut until about 25 bar. It needs a poppet with a small seat, or a bought cartridge.
3. **The return check ring has no outer land.** Ports run to r 22.0, the ring ends at r 22.0 and can shift 0.5 mm. It leaks
   round the jet. The disc's and the ring's inner lands are only 0.5 mm.
4. **Front body against the turret hoops.** 0.7 mm a side at full bump on the photo estimate; over about 1.3 deg of lean it
   touches. Unmeasured, and it decides whether the 57 mm body can be used at all (v6 too).

Corrections to earlier claims:

- **Heat:** with the oil's expansion counted, +50 C lifts the corner about 9 mm, not 6 (+80 C: 15 mm).
- **Rear bottle height does matter:** its port is drawn 8 mm below the eye cap's, so air stays in the cap. Port above cap.
- **The lift, not the strut, brings most of the speed-bump gain.** Stock shock plus a 37 mm lift coil: 1.2 g and 2.6 g at 30 and 15 km/h,
  against v7's 2.4 and 2.2. v7 still wins the 20 km/h pothole (2.6 v 4.2), drop (1.7 v 3.1), rock step (4.3 v 12.2), whoops (4.6 v 7.9).
- **Wrong baseline for this car.** It has Bilstein B6s. Against the B6 curve (scaled from another vehicle's dyno run)
  v7 as drawn has 58 / 55 / 10 % less shake on washboard at 50 / 30 / 20 km/h and about 20 % less on chatter. A soft
  twin-tube gets most of that too.
- The vehicle is still the 110's (433 kg, 32 N/mm). A guessed 90 (400 kg, 27 N/mm) does not change the ranking.

Checked and sound: time step (halving changes nothing); body wall 75 MPa and 113 MPa under threads at 150 bar; valve plate and
retaining ring (19 kN against 46 kN groove rating, given for steel); piston stem (5.0 kN worst pull including top-out, 94 MPa);
top stem; the ring does not cover the return ports. **Rear at 167 bar loaded:** 126 MPa under the threads and a 276 bar hose, so
re-rating to 170 bar with a 255 bar test looks possible, once the tube's yield is certified and the seals and eye cap are checked.
