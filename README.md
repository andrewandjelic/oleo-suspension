# Oleo-pneumatic strut for the Defender

A design study for a home-built gas-sprung suspension strut for the classic Land Rover Defender, made
almost entirely of parts you can order from a catalogue. The rod is the spring, nitrogen is the air in it,
an industrial diaphragm accumulator on a hose holds the gas,
and a needle valve at the accumulator sets how firm it is on big hits.

**Open the page: [andrewandjelic.com/oleo](https://andrewandjelic.com/oleo/)** for the 3D model, the
tuning calculator, the shock bench and the parts list.

![The front corner: the strut inside the coil and turret, with its accumulator](media/hero.webp)

**Status: a design, not a product.** Nothing here has been built or pressure tested. The pictures are
computer renders of the CAD model.

## What it is for

An oleo-pneumatic strut replaces or helps the coil spring with a column of nitrogen. Ride height and spring
rate are then set with a gas bottle instead of a spring change, and the spring stiffens as it compresses.

For the Defender the benchmark is [Nimbus](https://nimbus-suspensions.com/land-rover-defender): a finished
product, refined over several generations, with every unit pressure tested before it ships. If you want this
kind of suspension on a car you drive, that is where to get it.

This repository is something much smaller: one owner's design study, done at home, of how such a strut works
and how far off-the-shelf parts and some lathe work would get towards one. Nothing has been built or tested,
and a review in December 2026 found faults in both versions as drawn (see the page), so do not build from it.

## Two versions

The strut is the same in both. They differ in what sits between the strut and the accumulator.
"Basic" is this project's simpler strut, not the factory shock (that is "stock" throughout).

**Basic**: one catalogue needle valve on the accumulator.

- The simplest to build: nothing is milled.
- The cheapest: about $990 in parts a corner, $4,458 for the car with the oil and nitrogen tools.
- One adjustment, a knob, on the car.
- The kinder of the two over a pothole (0.90 g against 1.28 g).
- The fewest unknowns: no valve cavities to bore, no floating ball.

**Pro**: a valve block you make, holding a needle valve, a relief valve and a floating ball.

- Softer big hits: about a quarter less jolt than the Basic off a drop, a sharp bump and a rock step.
- Tighter body control: it settles after a hump in 1.04 s against 1.37 s.
- The same washboard comfort, because the floating ball lets small quick movements miss the needle.
- A relief valve caps the oil pressure at about 100 bar however tight the needle is set.
- It costs a milled block per corner with two bored valve cavities, about $47 more in parts, a harder
  pothole, and a relief valve that can only be changed with the nitrogen let out.

From the bench model, for a Defender 110 front corner at 35 psi (lower is better):

| | Stock shock | Basic | Pro |
|---|---|---|---|
| Washboard, 50 km/h (g) | 0.067 | 0.055 | 0.054 |
| Fine chatter, 50 km/h (g) | 0.013 | 0.015 | 0.015 |
| Pothole (g) | 0.91 | 0.90 | 1.28 |
| Road hump (g) | 0.67 | 0.82 | 0.85 |
| 250 mm drop (g) | 3.5 | 2.0 | 1.5 |
| Sharp speed bump (g) | 8.4 | 4.7 | 3.5 |
| Time to settle after a hump (s) | 1.18 | 1.37 | 1.04 |

Start with the Basic. The Pro is worth its block only if big hits and body control matter enough to
machine it. These are model results; neither version is built. The rest of this page describes the
Basic unless it says Pro.

![The Pro's valve block cut in half](media/pro-cutaway-block.webp)

## Version 6: the corrected design

A review of the Basic and the Pro found faults in both as drawn: a body tube thinned by its bypass grooves,
no pressure limit on the Basic, oil routed to the wrong side of the piston, and a rod seal sold as a buffer
seal. Version 6 is the strut redrawn to answer them. It is one design, not yet split into a Basic and a
Pro, drawn for the front corner and the rear, and it is no more built or tested than the others.

- **The car keeps its own coil springs.** The gas only adds lift: 2.4 mm for every bar, about 36 mm at 15 bar.
- **No thinned wall.** A steel body tube with 5.3 mm of wall and no grooves; two bleed jets in the piston
  soften small bumps instead.
- **A pressure ceiling.** A relief valve opens at 80 bar; the design pressure is 150 bar.
- **A knob that cannot lock the strut solid.** A fixed 3 mm orifice stays open beside the needle valve.
- **Two seals on the rod**, and oil that leaves from under the piston.
- **A flat valve block** with all three valves in one face, and the accumulator on its own hose.
- **A choice of accumulator**: a bought 0.5 litre diaphragm ball, or a slim floating-piston tube made from
  catalogue parts.

What it gives up: the car sits about 36 mm higher, there is more to machine, parts come to roughly $1,400
a corner before machining (about the price of a Nimbus set for the car), road humps are still a little worse
than the stock shock in the model, and the small-bump result rests on an assumed seal drag. The page has its
3D model, renders, the fault-by-fault table and the open questions; the generator and the design notes are
in `oleo_suspension/v6`.

![Version 6 on the car's own coil, with the flat valve block and the accumulator](media/v6-hero.webp)

### The rear strut

The rear shock mounts the other way up: an eye on a chassis pin above, a stem through the axle bracket
below. So the rear strut is the front strut turned over, body up and rod down.

- **One new made part**, a steel cap that closes the tube, carries the eye and holds the hose port. The hose
  leaves from the end that stays still, and no oil passes through the rod.
- **200 mm of stroke and 18.5 bar**, for the same lift as the front on the stiffer rear coil, and a 1/2 in hose.
- **In the model** the rear gains most on big hits, because the stock shock on lowered mounts has only 54 mm
  of bump travel, and a load can be levelled by adding gas.

What is not solved: loaded and pumped up, the model reaches 155 to 167 bar, over the 150 bar design
pressure; the strut uses all its droop on sharp bumps; and the rear's ride length and corner weight are
assumed, not measured. The generator is `oleo_suspension/v6/oleo_rear_v6.py` and the study is
`oleo_suspension/sim/v6_rear_study.py`.

![The version 6 rear strut hanging from its chassis pin beside the rear coil](media/v6-rear-hero.webp)

## Version 8: a piston between gas and oil

The latest design. A review of version 7 on 22 December 2026 found that its bottle would not work as drawn, and version 8
redraws it. Nothing has been built, and it is not ready to be.

- **The gas stays out of the oil:** a floating piston separates them.
- **The pressure limit opens gradually:** a second Fox 2.0 piston with Fox shims, the kind of valve Fox uses in its own
  reservoir shocks, replaces a home-made spring disc.
- **Softer on small bumps:** in the model, 62 to 65 % less washboard shake at 30 and 50 km/h than the Bilstein B6 on this
  car, and about 16 % less than version 7.

What is not solved: the front body may not fit between the turret's hoops (not measured); the rear reaches 185 bar on the
worst road when loaded, against a 150 bar design pressure; the shims are calculated, not dyno tested; and rock steps are
harder than with version 7. A stock shock on a 37 mm lift coil beats it on a 30 km/h speed bump, and a soft ordinary shock gets most
of the washboard comfort for far less money.

The generators are `oleo_suspension/v8/oleo_strut_v8.py` and `oleo_suspension/v8/oleo_rear_v8.py`, the checks are
`oleo_suspension/v8/check_v8.py`, the study is `oleo_suspension/sim/v8_study.py`, and the notes are
`oleo_suspension/v8/design-notes.md`.

![The version 8 gas bottle cut in half, with its parts named](media/v8-bottle-cut.webp)

![The version 8 front strut with its gas bottle above the turret](media/v8-hero.webp)

## Version 7: the gas in a bottle

**Do not build this version as drawn.** The review found that gas can get into the oil, the pressure limit would snap open
and stay open, and the return valve leaks. The list is in `oleo_suspension/v7/design-notes.md` under "Audit".

Version 7 keeps version 6's struts and puts the gas in a small rigid bottle, with the damper's valve built
into the bottle's floor. The valve block, its three cartridges and the accumulator are gone.

- **Front:** the bottle screws onto the strut's top stud and stands up through the turret's factory access
  hole, under a taller cover. No hose at all; 70 parts against version 6's 91.
- **Rear:** version 6's rear strut and hose, with the bottle standing upright on its own bracket.
- **In the model** it rides like version 6. Fine chatter at the front is a little worse (1.19 times the stock
  shock against 1.11), because the hose's give is gone.

Why not gas inside the rod, as Nimbus does: at this strut's length the rod holds about 120 cc and the gas
needs 313 cc at full droop, so gas and oil would have to mix, and the front has to be fitted rod up, where
a mixed shock leaves part of its stroke undamped.

What was open when it was drawn: the gas sits on the oil with nothing between them, so the bottle must stand upright; the front bottle's heat and room under the
bonnet are not measured; the valve's springs are not calculated; and the rear's loaded pressure is still
over the design pressure. The generators are `oleo_suspension/v7/oleo_strut_v7.py` and
`oleo_suspension/v7/oleo_rear_v7.py`, the study is `oleo_suspension/sim/v7_study.py`, and the notes are
`oleo_suspension/v7/design-notes.md`.

![The version 7 front strut with its gas bottle above the turret](media/v7-hero.webp)

## What it does well

- **Adjustable at home.** Ride height and rate are set by nitrogen pressure and the amount of oil.
- **Built-in bump stop.** The gas spring rises steeply towards full bump.
- **A knob for big hits.** A catalogue needle valve between the strut and the accumulator sets the
  firmness on hard hits without opening the strut.
- **Aimed at small bumps.** A PTFE rod seal, a softer shim stack and bypass grooves round ride height.
  The bench model puts it 10 to 20 % smoother than a stock twin-tube on washboard and about level with
  it on fine chatter; that is a model, not a test.
- **Catalogue wearing parts.** Shaft, seal head, wipers, piston and shims are Fox 2.0 air-shock parts.
- **Gas kept out of the oil.** The nitrogen sits behind a rubber diaphragm in a 210 bar industrial
  accumulator, so it cannot foam into the oil.
- **Bolts to the existing mounts.** Same closed and open lengths as the shock it replaces (330 / 550 mm).
- **A hose that barely moves.** It leaves from the top of the rod, which is fixed to the chassis.
- **Parts for about $3,970** for four corners. Oil and nitrogen tools add about $490 once.
- **Charged like a shock absorber.** The accumulator has a tyre-type gas valve, so an ordinary nitrogen
  shock chuck fits it.

## Where it is weak

- **Unbuilt and untested.** Fox publishes a fill range for its air shocks, not a burst rating, so every
  pressure part needs a water test first. The pressures themselves (25 bar at rest, 39 at full bump) are
  below what Fox's own air shock reaches at its normal fill.
- **You need your own nitrogen kit.** Charging at 220 psi is not a walk-in service in most places.
  A cylinder, regulator and chuck come to about $430.
- **It shares the load, it does not carry it.** With the 31.5 mm rod and Fox's fill limit the gas can
  carry about 270 kg. On a 110 that helps the coil; replacing the coil needs a thicker rod.
- **Ride height follows temperature.** About 10 mm at 80 °C when sharing with a coil, about 40 mm on gas alone.
- **A lost charge drops the corner** onto the coil, or onto the bump stop if there is none.
- **Small-bump comfort is unproven.** It rests on a PTFE seal made for a rod 0.2 mm thicker than Fox
  lists its shaft, and on bypass grooves whose size is a guess.
- **The valve raises peak pressure.** On a hard hit the model shows about 95 bar in the strut, against
  39 bar from the gas spring alone. Closing the knob further raises it; the Pro's relief valve caps it
  at about 100 bar.
- **A small accumulator runs out.** With 148 mm of droop, the 0.32 l size can hold only about 190 cc
  of gas at ride height before it empties at full droop.
- **Assumed sizes.** The piston's ports, the bypass grooves and the inside of the accumulator are assumptions,
  the Fox body's threads are not known, and where the accumulator mounts is not designed. `oleo_suspension/dimension-sources.md`
  grades every size as published, scaled from a photo, or assumed.

![Every part in assembly order](media/exploded.webp)

## What is in the page

A sidebar lists every section, the longer tables and lists fold away until they are opened, and every
picture opens full screen from the plus in its corner.

- **How the design got here**: a timeline of the six versions, each with the problem it answered and
  what it left open.
- **3D model**: 76 parts (85 for the Pro), with explode, X-ray, section and wheel-travel controls; click
  a part to see what it is and where it comes from. A switch shows either version. Version 6 has its own
  model (91 parts, or 98 with the piston-tube accumulator), and so has its rear strut (86 or 93).
- **Tuning calculator**: pick the corner, the load, the rod and the gas volume; it gives pressures,
  spring rate, ride frequency, accumulator pre-charge, how far the car rises when hot, and a first
  damping target.
- **Shock bench**: a quarter-car simulator that runs the strut against stock, Bilstein, Fox and Old Man
  Emu dampers over a bump, a pothole, washboard and a rock step. None of its curves is a measured
  Defender damper; each entry says whether it is scaled from a published test or estimated. Sliders set the
  accumulator valve, the Pro's needle, relief valve and floating ball, and how much gas is mixed into the
  oil of the gas-in-strut version, and a guide says what the g figures feel like.
- **Parts list**: every part of either version with its number, seller, price and a picture you can
  enlarge, marked as bought, bought then altered, or made.
- **Plain-English comparison** with ordinary shocks, and notes on pressure, temperature and where the
  accumulator can go on a Defender.

![Quarter cutaway of the strut and accumulator](media/cutaway.webp)

## The second simulation and the design review

`oleo_suspension/sim` holds a second model of the strut, written separately from the page's bench, that
follows the oil chamber by chamber, and `design-review.md`, the list of twenty gaps it and three reviews
found in the Basic and the Pro. Version 6 is the answer to that list. The road profiles the model reads are
not stored; `export_roads.mjs` rebuilds them from the bench.

## How it works

The body is full of oil at the gas pressure. That pressure acts on both faces of the piston, so the
piston carries nothing; the net push is the pressure times the section of the rod. A 31.5 mm rod has
7.79 cm², so 25 bar holds up 1,950 N. As the wheel rises the rod pushes its own volume of oil out through
the hollow top stem, the hose and the valve into the accumulator, squeezing the nitrogen. The piston and its shim
stacks only damp, as in an ordinary monotube shock.

## Safety

At 25 to 40 bar each unit stores real energy. Anything made for it must be tested with water at 1.5
times its highest working pressure before gas goes in. Fill with nitrogen only: compressed air and oil
at these pressures can ignite. Never open a charged unit. This is a study, not engineering advice.

## How it is built

Like my other projects, this is built by directing AI coding agents. Every part is Python, drawn with
[build123d](https://github.com/gumyr/build123d), with standard parts from
[bd_warehouse](https://github.com/gumyr/bd_warehouse) through a small shared library, `partlib/`.

```
oleo_suspension/
  v1/                      first model: front and rear corner, remote-reservoir and gas-in-strut versions
  v2/                      the detailed front strut, with the first accumulator (gas valve that needs HYDAC's own charging unit)
  v3/                      the strut as first published: accumulator with a tyre-type gas valve
  v4/oleo_strut_detailed.py   the Basic strut: valve at the accumulator, PTFE seal, bypass grooves
  v4/layout.json           key heights, thread zones, which parts move with the rod or the body
  v5/oleo_strut_v5.py      the Pro: the v4 strut with the valve block (two Sun cartridges and a floating ball)
  v5/bench_study.mjs       the bench runs that chose what went into the block
  blender/                 photo_scene.py (the renders: materials, cut threads, labels) and make_textures.py
  tools/web_export.py      writes web/model/strut.glb and parts.json (add "v5" for the Pro's)
  tools/bom_pro.py         writes the Pro's parts list from the Basic's
  tools/web_images.py      copies the renders into the page
  dimension-sources.md     where every size comes from
  parts-survey.md          the off-the-shelf parts found, with prices and links
  reference/damper-data.md what is published about the dampers in the bench
  reference/patents.md     patents on small-bump comfort and gas-sprung struts
web/                       the page: viewer.js, calc.js, bom.js, bench/
partlib/                   shared helpers: fasteners, fittings, export and clash check
```

Run a generator with `python oleo_suspension/v4/oleo_strut_detailed.py`; it writes the parts and reports
clashes. The renders need Blender 5:
`blender -b -P oleo_suspension/blender/photo_scene.py -- --preview` (add `--version v5` for the Pro).

## Sources

Prices and sizes are from the sellers' and makers' own pages, listed in `parts-survey.md` and at the foot
of the web page. HYDAC, Sun Hydraulics, Fox, Bilstein, Old Man Emu, Terrafirma, Nimbus and Land Rover are trademarks of
their owners; this project is not connected with any of them. The accumulator label and the valve's marks in the renders
are redrawn from HYDAC's catalogue and are not copies of real ones; the marks on the Pro's Sun cartridges are drawn
the way such valves are usually marked. The Pro's valve cavities are drawn to Sun's own cavity drawings.

MIT licence, see `LICENSE`.
