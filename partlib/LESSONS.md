# Lessons (carried over from the FeatureScript work)

These were learned the hard way on this project's Onshape/FeatureScript parts, mostly from failed
prints and failed booleans. They apply just as much to Python-generated parts. Read this before
designing anything that will be printed. Add a dated line when you learn a new one.

The FeatureScript-only lessons (syntax, Onshape API quirks) stay in
`.claude/skills/onshape-featurescript-workflow/references/`.

## How a part generator is laid out
- **One parameter block at the top**, plain numbers in mm, each with a comment saying what it is.
  Sizes are parameters, never numbers buried in the code: the user's measurements get revised, and a
  correction should be one value, not a redesign.
- **Do the maths in plain mm numbers**; Z is up; Z = 0 is the print bed.
- **Name every part** the way the user will ask for it ("flange", "bolt M8x30 1"). One file per part.
- **One design, one folder, one shared coordinate system**, so the folder opens assembled.
- **Never overwrite an existing part.** A change is a new file or a new version folder (`v2/`).
- **Standard sizes come from `partlib.hardware`**, not from memory.

## Building solids that do not fall apart
- **Union one body at a time.** A single union of many tools (insert + flange + 20 ribs) came back
  non-manifold while every pair unioned fine. `cad.fuse()` does this for you.
- **Subtracting many tools at once is fine**; it is only union that needs one at a time.
- **Bodies that only touch do not reliably join.** Face-to-face, edge-to-edge or tangent contact may
  fail, or the piece is silently dropped. Overlap joined bodies by about 0.2 mm. Keep pieces that must
  stay separate about 0.3 mm apart rather than edge-on. (Cradle end walls touching side walls edge-on
  were silently missing for weeks. Measure the result.)
- **Cutters poke out both ends** of what they cut (1 mm), so no zero-thickness skin is left.
- **New material fills old holes.** When adding to an existing body, re-cut the holes afterwards.
- **Helical sweeps and tubes along tight curves self-intersect** in the CAD kernel. Build threads as a
  loft through rotated cross-sections, or as a mesh; build bent tubes from cylinders with spheres at
  the joints.
- **Lofts:** two outlines with the same number of points in the same order loft cleanly.
- **Offsetting a polygon inward** by more than a small chamfer edge can absorb turns it inside out.
  Fall back to the unchamfered outline for that offset.
- **Random patterns must be repeatable:** seed them, and expose the seed as a parameter.
- **Symmetric patterns:** mirror the seed points, not the finished cells, and snap points near the
  centre line onto it (a point and its mirror too close together make slivers).

## Checking before saying "done"
- **Report numbers, not "done".** Every generator ends with `export.check(folder)`: watertight,
  triangle count, volume, bounding box, and real overlap between parts.
- **Analytic checks do not prove the solid is right.** A missing land passed every angle and margin
  check. Measure the actual geometry (section it, cast rays, compare volumes).
- **Touching is not clashing.** Only real overlap volume counts; faces that meet are expected.
- **Compare against the previous version** with the same measurements and explain every difference.
- A wrong result that merely looks plausible is the expensive kind. If a check is skipped, say so.

## Designing for this user's printer (Bambu P1S, 0.28 mm draft, speed over finish)
- **Holes and pockets print about 0.27 mm smaller** than drawn; pegs about 0.05 mm bigger.
  `hardware.printed_hole(d)` gives the size to draw. Make clearances parameters.
- **A small hole allowance does not scale to a long perimeter.** A plug lip 0.175 mm clear per side,
  held for 10 mm round a 300 mm outline, was "extremely tight" and split the housing along a layer
  line. Start at 0.225 mm or more per side, keep the snug length short, chamfer the socket's inside
  corners, thicken the socket mouth, and give any friction-fit lid a flange to pull on.
- **Faces printed over a bridge or a 45 degree overhang sag inward.** Give them extra room.
- **Flat bottoms; no overhang shallower than 45 degrees.** Say which way up each part prints.
- **Do not lean on bridges.** A 29 mm flat ceiling strip with a hole in it drooped into loose
  strands. Peak ceilings at 45 degrees, keep any bridge under about 15 mm, and never put a hole in
  the middle of a bridged span.
- **Horizontal bores get a teardrop** (45 degree peak). The peak sits at r x 1.414 above the axis, so
  a thin-walled boss needs the same 45 degree roof on the outside or the teardrop breaks through.
- **Pegs sticking out of a vertical wall:** a teardrop pointing down, extruded straight out. A
  retaining lip must stay inside the peg's own keel lines or it starts in mid-air.
- **No lone thin fins standing up off the bed.** A 1.5 x 10 mm tab 17.7 mm tall sheared at its root
  along a layer line. Keep tabs short, thicken the root (a taper that narrows upward prints fine),
  and give the tip a lead-in.
- **Spring fingers that bend across the layer lines crack** (it happened in ASA). A solid ring takes
  a push fit as hoop stretch along the printed lines, which is the strong way.
- **Slide-in key that cannot fall out:** chevron (hourglass) slot edges, narrowest at mid-thickness,
  key the same profile less 0.15 mm. Both print flat with only 45 degree overhangs.
- **Closed roof without supports:** 45 degree slopes up to a flat ridge no wider than a comfortable
  bridge.

## Working with the user
- **Test fits before long prints.** A hole frame before a 200 cm3 base; a graded test card (five
  sizes, marked with one to five dots, loose to tight) before committing to a spring or push fit.
- **Split off the piece that will be iterated**, so a change is a 10 minute reprint, not 5 hours.
- **When two notes conflict or a dimension is unclear, ask** one short question with options and a
  recommendation. Do not guess on things that waste a print.
- **Version every change**: "<model> <change>, <date>", and never edit the version that was printed.
- Reference stand-ins for bought parts are named `REF ...` and are for clearance checks only.

## build123d habits that cost failed runs (from the 2026-11-14 vent concept)
- **Profiles drawn in a side plane (a Y-Z section pushed along X):** do not rely on
  `BuildSketch(Plane.YZ)` picking the plane up. Build the face from explicit 3D points
  (`Face(Wire.make_polygon([(x, y, z), ...]))`) and extrude it; check the bounding box of the first
  result before building on it. `extrude` follows the face normal, so wind the outline
  counter-clockwise or it goes the other way.
- **A cut must overlap, never just touch.** A cutter face lying exactly on an existing face, edge or
  corner gives invalid solids or stray 4-triangle edges. Push every cutter 0.1 to 0.3 mm past what it
  cuts through, and do not run a cut face through a vertex of the outline.
- **One bad cutter cancels the whole cut without an error.** A self-intersecting cutter leaves the
  body uncut and the export still looks fine. Build a complicated pocket from several simple
  overlapping cutters, and check the volume drops after each cut.
- **Class names differ between versions** (`SlotOverall`, not `Slot`). Look a name up before using it.
- **A revolved cone must not end in a point on the axis** (2026-11-22). The STL came out not
  watertight. End the cone in a small flat (2 mm across was enough).

## Air paths (vents, ducts)
- **Checking that a point is open is not checking where the air goes.** The jet leaves in the
  direction of the LAST walls it runs between, not along the line of the opening. Draw the section,
  mark the two walls that form the outlet, and state the direction as "up/down, toward/away" in
  words before reporting an angle.
- **Follow the air after the outlet too:** what it meets next (glass, a void, the dash top) decides
  whether the design works.

- **bd_warehouse threads come as one solid per turn; fuse each piece straight into the body**
  (`fittings.fuse_thread`). Fusing the pieces to each other first, or using "fade" at both ends,
  made the whole thread vanish with no error and the volume unchanged (2026-12-17, NPT adapter).
  Always check a threaded part's volume went up by about the thread's own volume.

## Printed female threads droop on their 60 degree undersides (aquarium adapter, 2026-12-18)
A female NPT/metric thread printed axis-up has each ridge's underside hanging 60 degrees from vertical.
In ASA that printed as loose strands on one side of the bore, even with 0.5 mm flat crests and 0.16 mm
layers (v3, v6). Use `fittings.npt_female_thread_printable` (bd_warehouse Thread with `apex_offset`):
standard top flank, 45 degree underside. Run the mouth's 45 degree lead-in chamfer inside the ridge
crests, or it leaves a flat ledge in mid-air at the thread start. A hand-made helix `sweep` of the
profile was a valid solid but would not fuse into the body (the fuse silently dropped it).
- **Surface texture = relief on a face that prints on the bed** (VHS box v7, 2026-12-18). Hatching,
  holes and text recessed 0.4 mm (two 0.2 layers) into a bed face come out at first-layer sharpness,
  and a textured plate adds the moulded grain round them. Grid ribs 0.8 mm (two lines) and cells
  about 6 x 2.6 mm print clean; recessed bold text needs 4.5 mm size or more (3.2 mm blobs). Text on a
  bed face is modelled as seen from outside the finished part (mirror it for an underside). Check by
  drawing the sliced first layer: `.claude/skills/print-pack/scripts/first_layer.py plate_1.gcode out.png`
  (handles Orca's arc moves; get the gcode with slice_check.py --keep DIR).
- **A whole `Sphere` does not mesh closed** (2026-12-21, thermostat elbow): its STL comes out open at every
  tolerance, and so does anything it is fused into. For a ball-shaped end use a cylinder and fillet its end
  edge at a little under the radius.

## Sculpted castings with `partlib.casting` (2026-12-22)
- **CAD fillets cannot make a rough casting.** Dozens of ribs meeting at odd angles fail or look like stuck-on strips. Sculpt the outside with
  `casting.Casting`, soften it as a whole, then cut every machined face, bore and hole with build123d shapes. A 480 mm block takes 20 to 30 s.
- **Leave 2 to 3 mm of stock on machined faces** in the skin and plane it off exactly, or the face keeps the grid's roundness at its edge.
- **Ribs come from pockets:** draw the pockets between the ribs, their mouths exact at the rib tops (`exact=`), walls leaning 15 to 40 degrees. A rib
  narrower than twice the `convex` radius disappears.
- **Letters that touch themselves leave the mesh open.** Use `casting.raised` for cast lettering.
- **Start from the part you have.** `casting.part(shape)` turns a CAD solid (before its machined faces and holes are cut) into something to reshape and soften;
  `turned` makes bosses and noses, `tube` runners, elbows and scrolls that swell and taper. Softening alone is not enough: move the forms to match the photos too.
- **A cutter that stops at a slanting face leaves a paper-thin skin** (ports, leaning bores). Run it 10 mm or more past. `engine_300tdi/tools/castcheck.py` finds skins and thin walls.
- **A check that prints nothing has not passed.** An open mesh is skipped by the clash test, and a filter that hides "0 problems" also hides the totals line.
