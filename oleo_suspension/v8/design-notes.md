# Oleo strut v8: design notes (22 December 2026)

v8 is v7 with the faults from the audit (`../v7/design-notes.md`, "Audit") put right. Nothing is built. Every ride figure is
from the model, on assumed damper curves, an assumed 90 N of rod seal drag and the 110's weights.

- Models: `oleo_strut_v8.py` -> `front strut/` (79 parts, 0 clashes), `oleo_rear_v8.py` -> `rear strut/` (81 parts, 0 clashes).
  They load v7's, v6's, v5's, v4's and v1's generators, so those folders have to stay.
- Checks: `check_v8.py` (assembly from the top, floating piston at both ends of its travel, port lands; 0 problems).
- Simulation: `../sim/v8_study.py`, shim sum `../sim/v8_shims.py`, results `../sim/results/v8_*.json`.
- Not done: vision review, renders, page. Nothing published.

## What changed

| Audit fault | v8 |
|---|---|
| Gas straight on the oil | Floating piston, 6061, 3.000 in bore, one AS568-232 O-ring, one 3/8 x 1/8 in PTFE wear band, M6 bleed screw in the middle. It moves 37 mm (front), 0.17 of the wheel's travel; 14 mm from the cap at full bump, 4.5 mm above the valve at full droop |
| Pressure limit would snap open | Base valve: a second Fox 2.0 piston with Fox shims (five of 0.015 in: 1.600, 1.600, 1.425, 1.350, 1.100 in), on a 1/2-20 bolt, held down by a spacer and the same HO-200 ring. Fox's reservoir shocks also use a shimmed base valve. It opens gradually |
| Check ring with no land | One 0.006 in shim of 1.425 in under the piston's return ports: 1.4 mm of land (compression side 1.7) |
| Rear port below the eye cap's | Bottle port now 8 mm above it; hose still bends at 122 mm |
| Bleed | A hole down the base valve's bolt: 5.6 mm front, 5.0 mm rear. A bolt with a smaller hole is the firmer setting (bottle off, no outside knob) |
| Tuned for small bumps | Three 0.070 in jets in the strut's piston, not two |

Bottle: 88 across, 188 tall (223 with the valve), 255 mm above the turret's top: 38 mm taller than v7. Wall 105 MPa at 150 bar, 157 at 225.

## What the model says

`v8_study.py all`: every road and speed, except the last column's comparison rows, which are from the twelve-road set.

| Front | Washboard 50 / 30 / 20 (g) | Chatter | Settle | Pothole 20 | Drop | Rock step | Worst bar |
|---|---|---|---|---|---|---|---|
| Bilstein B6 (on the car) | 0.141 / 0.213 / 0.386 | 0.014 | 0.63 s | 14.9 | 5.5 | 15.1 | |
| stock LR shock | 0.064 / 0.102 / 0.321 | 0.009 | 1.18 s | 11.5 | 3.5 | 13.9 | |
| v7 | 0.059 / 0.095 / 0.347 | 0.011 | 1.38 s | 2.6 | 1.7 | 4.3 | 142 |
| v8 | 0.049 / 0.080 / 0.315 | 0.012 | 1.47 s | 2.4 | 2.2 | 7.5 | 124 |

Rear, empty: washboard 0.085 / 0.131 / 0.372 (stock 0.117 / 0.189 / 0.466, B6 0.260 / 0.379 / 0.637), pothole at 20 km/h 3.9 g
(stock 20.2), worst 153 bar. Rod seals at 60 N bring front chatter to 0.009; at 150 N it is 0.016.

## Still open, in order of weight

1. **Loaded rear pressure is not solved: 185 bar** on whoops at 30 km/h with 160 kg more on the corner (next worst road 141). Empty,
   the same road gives 153. Softer valving brings the loaded figure to about 155 and costs pothole comfort (2.7 -> 5 to 6 g). The other way is to re-rate:
   190 bar design and a 285 bar test puts the bottle wall at 199 MPa (yield about 240) and the tube under its threads at about 214 (yield to be certified).
   The hose is rated 276 bar, so it cannot be in that test. The seals, eye cap and end threads are not checked for it.
2. **Front body against the turret hoops**: unchanged, unmeasured, 0.7 mm a side on the photo estimate. It decides whether this body can be used.
3. **Front oil void**: up to about 12 cc under the piston on the worst roads (v7: 4.8 on the same set). See `v8_study.py void`.
4. **Shims are a sum, not a test**: ring-plate theory (checked against the closed form), about +-40 %. At 115 bar across the valve they see about 1,220 MPa.
   A shock dyno sets the real stack. The model uses a straight line for a curve that is softer than that at high flow.
5. **Bleeding the front.** Air in the ring under the seal head cannot rise out with the rod up: the strut has to be filled and stroked upside down on
   the bench, and the bottle fitted and bled through the floating piston afterwards. No procedure is written or tried.
6. Seal drag, still the number that decides chatter. The bottle's piston adds about 10 N at the wheel (estimated); 30 N would take chatter to 0.014.
7. The base valve's nut is a plain jam nut: it needs thread locker or a lock nut (7 mm taller). A shim or nut loose in there blocks the oil way.
8. Fox part numbers: the piston and shims are Fox's sizes as listed by Kartek; port sizes in the piston are drawn, not measured. O-ring gland depths
   are from memory of Parker's handbook. Home-made pressure vessel: water test before gas.
