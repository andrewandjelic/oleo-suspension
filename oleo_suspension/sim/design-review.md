# Design review and deeper simulation, 14 December 2026

This is an attack on the strut design as it stands (Basic v4 and Pro v5), made to find what is wrong
before anything is bought. It has two parts: a second, more detailed simulation that does not share
code with the page's bench, and three independent reviews whose findings were then checked by
calculation or by that simulation. Nothing here has been built or tested.

**Short version.** The ride results hold up: on big hits both versions still give roughly half the
jolt of the stock shock in every variant tried. What does not hold up is the hardware. The strut as
drawn cannot be assembled from the parts in the list, its thinnest pressure part is thinner than the
page's sums assume, the Basic has no limit on its oil pressure, the oil is routed to the wrong side of
the piston, and on the car's own coil it would sit about 50 mm higher than everything was calculated
for. None of these is fatal to the idea. All of them have to be settled before a first unit is made.

## 1. The deeper simulation

`strut_model.py` follows the oil instead of treating the strut as one force:

- the pressure under the piston and in the ring round the rod, each from how much oil is in it;
- a void wherever a chamber runs out of oil, and its collapse;
- the oil in the line as a mass that has to be accelerated (about 5 kg felt at the rod);
- the valve at the accumulator as a small network: needle, return check, relief valve, floating
  ball with stops, leak past the ball;
- the nitrogen heating when squeezed and cooling to the shell;
- a rod seal that sticks before it slides and drags more as pressure rises;
- the rubber bushes between strut and car.

The shim stacks are still the bench's assumed force curves, because no measured curve exists.

**Check.** With the added physics switched off, it reproduces the page's bench on 28 runs to within
0.5 % (`validate.py`). The two were written separately, in different languages.

**Runs.** About 6,300 runs on this PC: every bench road, speed sweeps, one-effect-at-a-time, valve
settings, seal friction, and 300 random draws of everything that is assumed. Results are in
`results/`, the printed tables in `results_log.txt` and `gap_log.txt`.

### What the added physics changes

Each effect on its own changes the headline figures by under 10 %, with one exception (the Pro's
relief valve, below). Reference corner, 35 psi unless stated; "shake" is the body's average
acceleration, "jolt" its peak.

| Road | Stock: bench → deeper | Basic: bench → deeper | Pro: bench → deeper |
|---|---|---|---|
| Washboard 50 km/h, shake (g) | 0.067 → 0.064 | 0.055 → 0.054 | 0.054 → 0.052 |
| Washboard 30 km/h, 26 psi, shake (g) | 0.098 → 0.102 | 0.080 → 0.077 | 0.081 → 0.075 |
| Fine chatter 50 km/h, shake (g) | 0.013 → 0.009 | 0.015 → 0.010 | 0.015 → 0.010 |
| Road hump, jolt (g) | 0.67 → 0.68 | 0.82 → 0.82 | 0.85 → 0.85 |
| Pothole 50 km/h, jolt (g) | 0.91 → 0.93 | 0.90 → 0.92 | 1.28 → 1.25 |
| Speed bump 30 km/h, jolt (g) | 4.51 → 4.62 | 2.32 → 2.16 | 2.37 → 2.68 |
| 250 mm drop, jolt (g) | 3.45 → 3.48 | 2.01 → 2.03 | 1.53 → 1.92 |

- Fine chatter drops for every shock because the rubber bushes soak up sub-millimetre movement.
  The strut stays level with stock there, not ahead.
- **The bench had the Pro's relief valve wrong.** It charged the relief valve's pressure rise on all
  the oil. In the block the needle sits beside it and keeps passing its share, so the pressure, and
  the damping, are lower. That alone moves the Pro's drop from 1.5 to 1.8 g and its speed bump from
  2.4 to 2.6 g. The page's "a quarter less jolt than the Basic" came from this.

### The strut as it is actually drawn

A second round (`gap_studies.py`) changed four assumptions the reviews showed to be wrong: the Pro's
line losses, the grooves as a real hole, the oil joining above the piston, and the ride height on
the car's own coil. Section 2 uses its figures.

### How sure are the comparisons with the stock shock?

Nine things in the model are assumed, not measured: the strut's seal drag (30 to 150 N), its damping
(0.7 to 1.4 times the assumed curve), how much the grooves cut the damping, the gas volume, the oil's
stiffness, the hose, the line, the bushes, the leak past the ball; and for the stock shock its drag
and damping. 300 draws took each from its span at random and ran stock, Basic and Pro on the same
draw (round-one routing). The figure is the strut's result divided by stock's, so under 1 is better.

| Road | Basic: better than stock in | Middle draw (90 % span) | Pro: better in | Middle draw (90 % span) |
|---|---|---|---|---|
| Washboard 50 km/h, shake | 61 % of draws | 0.95 (0.64 to 1.41) | 68 % | 0.91 (0.61 to 1.37) |
| Washboard 30 km/h, 26 psi, shake | 78 % | 0.85 (0.57 to 1.27) | 78 % | 0.83 (0.55 to 1.26) |
| Fine chatter 50 km/h, shake | 19 % | 1.22 (0.84 to 1.83) | 19 % | 1.22 (0.85 to 1.79) |
| Road hump, jolt | 0 % | 1.21 (1.14 to 1.29) | 0 % | 1.25 (1.17 to 1.31) |
| Pothole 50 km/h, jolt | 69 % | 0.97 (0.91 to 1.05) | 0 % | 1.37 (1.23 to 1.53) |
| 250 mm drop, jolt | 100 % | 0.59 (0.55 to 0.66) | 100 % | 0.55 (0.52 to 0.58) |

- **Solid:** the drop (and big hits generally) is better in every draw; the road hump is worse in
  every draw; the Pro is worse over a pothole in every draw.
- **Not settled by the model:** washboard. It is better in about two draws out of three, and what
  decides it is how much the grooves cut the damping and how firm the shims are, then seal drag.
- **Probably wrong on the page:** fine chatter. The strut is worse than stock in four draws out of
  five; what decides it is the two seal drags, both assumed.

The chart is `results/robustness.png`.

## 2. The gaps, most serious first

Each has the evidence, how sure it is, and what would settle it. "Checked" means I redid the sum or
ran it in the deeper model myself.

### Pressure and safety

**1. The body tube is the weak point, and three things make it worse than the page says.**
- *Grooves.* The four bypass grooves are 0.8 mm deep in a 2.1 mm wall, so 1.3 mm is left. Hoop
  stress there is 170 MPa at 95 bar, not the 105 MPa the page quotes, before any corner effect.
  6061-T6 starts to stretch at 240 to 276 MPa. Checked.
- *No ceiling on the Basic.* Its valve is a plain hole, so pressure climbs with the square of
  speed. The page's "about 95 bar" is one road at one speed. The bench itself gives 149 bar on the
  pothole at 20 km/h and 159 bar on whoops at 20 km/h; the deeper model, as drawn, gives 161 and
  173 bar. At 161 bar the grooved wall is at 289 MPa: past yield. Checked.
- *The test would damage it.* A water test at 1.5 times 95 bar puts 256 MPa on the grooved wall.
- *The knob.* A needle valve with a return check, screwed fully shut, blocks compression and
  allows return. Likely; not confirmed on HYDAC's sheet.
- *The bought body may not be an air-shock body.* Fox 207-14-080 is sold as a replacement body for
  2.0 shocks with no alloy, wall or rating; the air shock's own body has a different number. Not
  verified.
- Settles it: fix a design pressure, make a relief valve standard on the Basic, put the grooves in
  a sleeve or a thicker made tube, then cycle and burst one sample.

**2. A relief valve helps but does not cap the pressure where the page says.**
The highest pressure is under the piston, upstream of the piston's own loss, and the relief valve
has a rising curve. On the Basic a 60 bar relief brings the 161 bar pothole to 106 bar and costs
ride (jolt 2.8 → 6.6 g, because it then bottoms). The Pro, with its line counted and as drawn,
peaks at 126 bar over the speed bump and 145 to 158 bar on the pothole at 20 km/h and whoops,
not "about 100". Checked.

**3. The seal that holds the charge is sold as a buffer seal.**
CRC lists KR-12502 under buffer seals and says it protects the rod seal from pressure spikes. Here
it is the only rod seal, on a shaft 0.25 mm under its nominal size. Checked on CRC's page. Settles
it: ask the maker whether it seals alone; hold 40 bar for 48 hours on a test rod.

**4. The top joint leaks as drawn.**
The lower banjo washer sits on the mount nut, so oil inside it has a path down the nut's thread.
The stem is bored through, so the domed cap nut is the pressure closure. The stem is drawn M16 x 2
and the banjo and nut are M16 x 1.5. The banjo is an aluminium fuel fitting with no rating.
Checked in the model's code. Settles it: a shouldered stem with a sealed, rated steel fitting.

**5. A line failure is worse than "sags onto its coil".**
Losing the gas drops that corner 61 mm (1,950 N on a 32 N/mm coil), and the bump stop starts at
42 mm. A burst line also dumps the oil, so the damping goes at the same moment, and the oil leaves
from the top of the turret. Checked (the arithmetic); the consequences are judgement.

**6. The strut is the droop stop, metal to metal, on an aluminium pin.**
A Defender's front damper limits droop. The top-out here is a solid aluminium ring, and the lower
pin is turned from 6061 in one piece with the end cap. Top-out is reached in the model on the
drop and on whoops once the car sits on its own coil (gap 9). Settles it: a
steel pin, a top-out bumper.

**7. The accumulator has almost no reserve, and the heat figure left out the oil.**
At full droop 15 cc of oil is left in a 320 cc shell. About 600 cc of oil shrinks 0.42 cc per
degree, so the reserve is gone about 36 degrees below the fill temperature, or after a 15 cc weep.
Hot, the oil grows 25 cc into 190 cc of gas: the corner rises about 18 mm at 80 °C, not the 10 mm
on the page. The diaphragm's rated limit is about 80 °C, which is the page's own hot case.
Checked. Settles it: the 0.5 litre size, or less gas.

### The design does not work the way it was modelled

**8. The oil is routed to the wrong side of the piston.**
The CAD joins the hollow rod to the ring above the piston (cross-holes over a solid piston stem).
The bench, and round one of the deeper model, took it to be under the piston. As drawn, all of the
bore's oil crosses the piston both ways, and on a fast rebound the oil under the piston is pulled
apart:

| Road, as drawn | Void under the piston | For |
|---|---|---|
| Speed bump, 15 km/h | 52 cc | 116 ms |
| Speed bump, 30 km/h | 23 cc | 86 ms |
| Rock step, 15 km/h | 22 cc | 156 ms |
| Whoops, 20 km/h | 21 cc | 576 ms |
| Washboard, road hump, 250 mm drop | none | |

The model shows almost no change in jolt from this, but it has no way to show what a void does to
a real strut: gas coming out of the oil, a dead spot, a knock when it closes. Taking the oil under
the piston through a hollow piston bolt removes the voids (3 cc at worst), but then the grooves
bypass too much and the body takes 2.2 to 3.0 s to settle after a hump, against 1.2 s for stock.
Checked. Settles it: choose the routing, then size the grooves and ports for it.

**9. "With the coil kept" does not give the ride height everything was calculated at.**
The gas carries 1,950 N the coil used to carry. On the car's own coil the corner settles about
50 mm higher, at 20.6 bar, with 122 mm of bump and 98 mm of droop. Checked. Then:
- the piston rides 50 mm from the grooves, and the small-bump result is lost: washboard at 50 km/h
  is 0.087 g against stock's 0.064, and fine chatter 0.012 against 0.009;
- big hits get better, because there is more bump travel: sharp speed bump 2.0 g against 4.6;
- droop runs out: the strut reaches its top-out on the 250 mm drop and on whoops.

With the grooves cut where the piston really rides, washboard is back to 0.053 g. The other way
out is four shorter coils, which are in no parts list. Settles it: decide between the lift and new
coils, then measure the car.

**10. The comfort result is the grooves and the seal, and both are assumed.**
- Without grooves the strut is worse than stock on washboard (0.087 against 0.064 g).
- The grooves are a 12.8 mm² hole, not the flat 45 % cut the bench uses, and nothing drawn makes
  the firmer zone the bench has near the ends of travel. As a hole they keep the washboard result
  but the body settles in 1.7 s after a hump, not the page's 1.4 s (stock 1.2 s).
- At 120 N of seal drag instead of the assumed 60 N the washboard advantage is gone; at 200 N the
  strut is worse than stock. How much the seal sticks made almost no difference. Checked.
- Settles it: a pull test of the sealed rod at 25 and 100 bar; a damper dyno run of one strut.

**11. The Pro's advantages are smaller than the page says, and it is worse than stock on slow
washboard.**
With the relief valve corrected, the line counted and the strut as drawn:

| | Basic | Pro | Page says (Pro) |
|---|---|---|---|
| 250 mm drop, jolt (g) | 1.95 | 1.51 | 1.5 |
| Speed bump, 30 km/h (g) | 2.16 | 2.19 | not given at this speed |
| Sharp speed bump, 15 km/h (g) | 4.56 | 3.57 | 3.5 |
| Pothole, 50 km/h (g) | 0.92 | 1.42 | 1.28 |
| Washboard, 20 km/h, shake (g) | 0.32 | 0.43 | not given (stock 0.32) |
| Peak pressure, speed bump (bar) | 116 | 126 | about 100 |

The drop and the sharp speed bump keep their advantage. Between 15 and 25 km/h on washboard the
Pro is 15 to 35 % worse than the stock shock: the ball reaches its stop on every wave. Checked.

**12. Peak flows are twice what the page states and above every part's rating.**
A hard hit moves 100 to 125 l/min (up to 158 on whoops), not "about 47". Ratings: accumulator port
95, HYDAC valve 90, Sun relief 95, Sun needle 28 l/min. Checked (flows); ratings as listed in the
project.

**13. The Pro's block has details that will not survive being made.**
1.25 mm of metal between the top port and the cartridge bores; the cross drilling 0.1 mm above the
bottom port; a retaining-ring groove with a 0.8 mm wall that takes the ball's 1 to 2 kN; plugs
that run into each other. On a big hit, all the oil, including the relief valve's, passes through
the lower spring when it is 1.1 mm from solid: about 39 mm², roughly 20 bar more at 112 l/min, not
in any model. Checked in the code; the 20 bar is my estimate.

**14. The fill and bleed steps cannot work with this routing.** Removing the cap nut unclamps the
banjo, and the chamber under the piston can only vent through shimmed ports. Likely; untried.

### Parts, cost and fit

**15. The Fox parts as bought do not make the drawn strut.**
The model's body is 56 mm outside with M50 threads; the bought tube is 50.8 mm, where an M50
thread leaves 0.4 mm. The rod is drawn 268 mm; Fox's is 292 mm and already has a piston stem
welded in. The model drills cross-holes through the chrome; the list says "used as it comes". The
seal head is screwed in the model and held by a snap ring in the list. Checked. Settles it: buy
one shaft, one body and one bearing and measure them before drawing more.

**16. The price is four front corners of parts.**
The rear strut is in no parts list. Machining, the test pump, shipping, tax and any coils are not
counted. One reviewer's estimate for a Basic set is $6,000 to $6,800 with all the machining done
at home, against $4,458 on the page and $6,639 for Nimbus with its kit. That estimate is not
checked. Several parts were on back order or quote-only when looked up.

**17. The hose and the mounts.** The top stem sits in rubber and tilts with the axle, so "barely
flexes" is wrong; the hose is drawn shorter than its bend radius allows; and the strut cannot come
off the car without opening the oil circuit. The mounts carry 2 kN all the time and up to 10 kN on
the speed bump at 30 km/h (stock: 6.6 kN), 14 kN on whoops. The turret has not been measured.

**18. Nothing above the turret is placed on the car.** No wing, tyre, steering or brake line is in
the model, and the engine bay is hot enough to matter to the diaphragm.

### The page's claims

**19. Two comparisons are at hand-picked speeds.** The "sharp speed bump" row is at 15 km/h under a
heading that says the bench's own speed (30). The washboard claims hold above about 35 km/h.
Checked against the bench.

**20. What both models still leave out.** One wheel on a beam axle (no axle tramp, no roll);
estimated damper curves for every shock, stock included; the shake figure is not weighted for what
people feel; the relief valve opens instantly; oil thickness does not change with temperature.

## 3. What held up

- The step size, the gas law and the accumulator's pressure ratio (about 3 : 1 against a limit of
  8 : 1) are fine.
- The rod, the hose, the steel fittings and the HYDAC valve are stronger than any pressure found.
- No cavitation in compression in either routing.
- The page's arithmetic is right where it could be checked: 1,950 N, 10.4 N/mm, 15.2 bar charge,
  39 bar at full bump, both parts totals.
- The big-hit advantage over the stock shock survives every change made here.

## 4. Running it

```
node oleo_suspension/sim/export_roads.mjs            # the bench's roads -> sim/roads, cases.json
node oleo_suspension/sim/export_roads.mjs sweep      # the speed sweeps -> cases_sweep.json
python oleo_suspension/sim/validate.py               # agreement with the bench
python oleo_suspension/sim/run_studies.py            # round one (about 40 minutes)
python oleo_suspension/sim/gap_studies.py            # round two (about 8 minutes)
```
