# partlib: how Python-generated parts are built in this project

The same idea as the project's FeatureScript custom features: a part is a short script made of
a parameter block plus calls into a standard library. Nobody re-derives a hexagon, a thread or
an M8 clearance hole.

**Before writing a part generator, read this file. Before designing a printed part, read
`LESSONS.md`.**

## The three layers

| Layer | What it is | Use it for |
|---|---|---|
| **build123d** | The standard library (the role Onshape's std plays for FeatureScript). | All modelling: `Box`, `Cylinder`, sketches, `extrude`, `revolve`, `loft`, `sweep`, `fillet`, `chamfer`, `offset`, `mirror`, `Pos`/`Rot` placement, selecting edges and faces by geometry. |
| **bd_warehouse** | Standard parts with real geometry. | Threads, screws, nuts, washers, clearance and tap holes, bearings, gears, flanges, pipes. Reach it through `partlib.fasteners` where a wrapper exists. |
| **partlib** (this folder) | What is specific to this project. | Hardware numbers, the fastener wrappers, shapes we keep needing, saving files, the checks, the lessons. |

## What partlib has

| Module | What it gives you |
|---|---|
| `hardware.py` | `metric("M8")`: pitch, hex size, head and nut heights, clearance holes (close / medium / coarse), thread root diameter. `printed_hole(d)` and the other allowances for this user's printer. |
| `fasteners.py` | `hex_bolt("M8", 30)` (threaded, ISO 4017, one solid), `hex_nut("M8")`, `socket_head_screw`, `cheese_head_screw`, `set_screw`. Head underside / nut bottom at Z = 0 (a set screw's top at Z = 0). Inch sizes: `inch_hex_bolt("1/2-20", 50.8)`, `inch_hex_nut("1/2-20", "jam")`, `inch_washer("1/2-20")`, with their numbers in `hardware.unified("1/2-20")`. |
| `features.py` | `post`, `bolt_circle`, `holes`, `straight_spline_bore`; placed shapes `box_at`, `cyl_x`, `cyl_y`, `cyl_z`; `cup_plug` (pressed core plug); `coil_spring` (compression spring with flat ends); `coil_spring_sections` (the same with a pitch that changes along it: closed end coils, a dual-rate spring's tight coils); `turned` (lathe part from an (r, z) outline), `ring`, `hose` (tube or bent bar through points; `straight_ends=True` keeps the first and last stretch straight). |
| `casting.py` | Rough castings (display models): ribs, bosses, pockets and walls sculpted as a distance field on the graphics card, every corner softened with a cast radius (`Casting.add / carve / soften`), then a closed mesh (`MeshSolid`) that adds and subtracts ordinary build123d shapes exactly, so machined faces, bores and holes stay true. `raised` for cast lettering, `part` to start from an existing solid, `turned` and `tube` for noses, runners and scrolls. `export.build` writes it (STL only, no STEP). Example: `engine_300tdi/01 block/v16/skin.py`. |
| `fittings.py` | Pipe fittings: `banjo_bolt("M12")`, `banjo_eye("M12", pipe_d, tail)`, `seal_washer("M12")`, `union_nut("M12", pipe_d)`, `cap_nut("M12")` (domed, closed), `crimp_shell(od, length, hose_od)` (crimped ferrule of a hydraulic hose end: neck, die flats, bell mouth), `tyre_valve_stem(height)` (Schrader 0.305-32 charging valve), `o_ring_fitted("224", groove_d, bore_d)` (an AS568 O-ring in its gland; sizes from `hardware.o_ring`), `retaining_ring_internal("HO-200")` (snap ring in its groove; sizes and maker's loads from `hardware.internal_ring`), `hex_prism(af, length, both=False)` (hexagon bar, top edge chamfered, or both ends); `banjo("M12")` gives their sizes (M6 to M16, entered from memory: check before making anything to them). |
| `export.py` | `build(name, function, folder)` builds one part and writes `<name>.stl` and `step/<name>.step` with its exact volume and size; in a draft run it skips parts that were not asked for (see **Draft runs and release runs**). `save(name, shape, folder)` is the same without the skipping. `check(folder)` reports watertight, triangles, volume, size and real overlaps between parts, and writes `build status.txt` (DRAFT or FULL). `detail()` is False when a draft run asked for no texture or text. |
| `examples/spline_flange_b3d.py` | A complete 10-part assembly with threaded bolts in about 50 lines; builds in about 15 s. **Copy it to start a new design.** It is also the regression test. |
| `LESSONS.md` | What failed before and what to do instead. |
| `cad.py`, `examples/spline_flange.py` | The earlier route on raw gmsh. Kept working, but do not start new designs on it. |

Not here yet (add when first needed, do not re-invent per part): involute splines, teardrop
bores, chevron slide-in keys, graded fit-test cards, text labels, print-orientation helpers.
Check bd_warehouse first: it may already have it.

## Writing a generator

```python
import pathlib, sys
sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / "partlib").is_dir())))
from build123d import *
from partlib import export, fasteners, features, hardware

# ----- PARAMETERS (mm) -----
PLATE_X, PLATE_Y, PLATE_T = 60.0, 40.0, 6.0
SCREW = hardware.metric("M4")
HOLES = [(-20, -10), (20, -10), (20, 10), (-20, 10)]
# ---------------------------

def plate():
    body = Box(PLATE_X, PLATE_Y, PLATE_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
    body = fillet(body.edges().filter_by(Axis.Z), 4)
    return body - features.holes(HOLES, hardware.printed_hole(SCREW.clearance()), -1, PLATE_T + 2)

HERE = pathlib.Path(__file__).parent
export.build("plate", plate, HERE)      # the function, not plate(): a draft run can skip it
export.check(HERE)
```

Conventions:
- One generator script per design, kept in the design's own folder next to its output.
- One parameter block at the top, between a `# ---- PARAMETERS (mm) ----` line and a closing
  `# ----------` line: one value per line with a trailing comment saying what it is. Workshop's
  **Parameters** panel shows each line as an editable field and re-runs the script. Keep every
  size that someone might change in that block; nothing else in the script may hard-code a size.
  File names must not contain parameter values (name a part "bolt 1", not "bolt M8x30 1"), or a
  changed parameter leaves the old files behind.
- Standard sizes from `hardware`, standard parts from `fasteners`.
- Each part is a function returning a build123d shape already placed in the design's shared
  coordinates (Z up, mm, Z = 0 is the bed). One saved file per part, one solid per part.
- Select edges and faces by geometry (`filter_by`, `group_by`, `sort_by`), never by index.
- End with `export.check(folder)` and report its numbers. `expect={name: volume_cm3}` turns a
  known volume into a test.
- A changed design is a new folder (`v2/`) with its own generator. Never overwrite a part that
  already existed.
- Build a repeated part once and place copies with `Pos(...) * part`. Put the shared part in a
  function with `@functools.cache` (see the example), so a draft run that skips the copies does
  not build it.
- Save every part with `export.build(name, function, folder)`, and wrap slow cosmetic features
  (surface texture, text, hatching) in `if export.detail():`.

## Draft runs and release runs
A change to a design in progress should come back in a few minutes, not ten. A full rebuild
of every part plus every check, picture sheet, print file and render is for the moment the
design goes to the printer. So there are two speeds (the rule itself is in `CLAUDE.md`):

- **Draft run**, the default for a change request. Rebuild only what changed:
  `PARTLIB_ONLY="base,lid" python <generator>` (names as saved, commas between them, `*` as a
  wildcard). Parts not named keep the files they already have and are listed as "kept". Add
  `PARTLIB_NO_DETAIL=1` to leave out texture and text when the change is not about them.
  `export.check` still runs on the whole folder, so clashes with the kept parts are found.
  In a new version folder, copy the previous version's `.stl` files and `step/` folder in
  first; a part with no file yet is always built.
- **Release run**, before print files or when the user calls the design finished. Run the
  generator with neither variable set, then every check script the design has, then the vision
  review below, then the print files.
- `export.check` writes `build status.txt` into the folder: `FULL build` or `DRAFT build`,
  with the parts rebuilt and the parts kept. **Never make print files from a folder whose
  status says DRAFT**: a kept part can be out of date when a shared parameter changed.
- A generator that still uses `export.save` rebuilds everything on every run. Switch its calls
  to `export.build` when you copy it into a new version folder.

## Looking at what you built (`partlib/look.py`)
A model that cannot see finds only the mistakes it thinks to test for. So builds get an
outside look:
- **Quick picture, for a draft change**: `look.picture(folder)` writes shaded views in the real
  colours in a few seconds (`hide=` and `ghost=` take part names). One picture of the changed
  area is enough to show the user.
- **Picture sheet** (when `PARTLIB_LOOK=1`, which Workshop's chat sets): `export.check` writes
  `look.png` into the design folder and prints a LOOK block. The sheet has four shaded outside
  views and filled cross-sections: seven slices across the long direction (both ends included) and
  two lengthwise cuts. The block lists facts MEASURED from those sections: how solid each end is
  (is there an end wall?) and which parts fall into separate islands in a slice.
- **Vision review, before a release** (print files, or calling the design finished):
  `python -m partlib.look "<folder>" "<what it is and how it works>"`. A vision
  model answers a fixed list of questions about the sheet (openings and where they face, are
  the ends closed, weak spots, mistakes, does it match the description). It takes a few
  minutes, so it is not part of a draft change. Measured lines outrank the observer when they
  disagree.
- Every opening, gap, island or mismatch reported is a defect to fix or something to explain.
- It does not replace a purpose-made check (a flood-fill leak test for anything that holds air).

## Things that will bite

- A threaded nut on a threaded bolt reports an overlap unless the threads are turned into phase.
  Keep nuts plain (`hex_nut` default) unless the thread itself matters.
- bd_warehouse returns a threaded part as a stack of solids; `fasteners` fuses them into one.
  If you call bd_warehouse directly, do the same before saving.
- A threaded bolt in a plain nut: the thread crest and the nut's plain bore are both the nominal
  diameter (8.000 for M8), so an exact CAD clash test (Onshape, 2026-11-14) reports hairline
  interference there, about 0.0001 mm deep. `export.check` ignores it (under 1 mm3). It is not a
  design fault; say so when reporting.
- Files over 10 MB cannot be uploaded to Onshape in one piece from the browser tools. A threaded
  bolt STEP is about 3.5 MB, so an assembly of several is uploaded in two halves and joined in the
  page before posting.
- Importing build123d takes about 4 s. That is normal.

## Changing the library

- Add, do not rewrite: existing generators depend on current behaviour.
- After any change run `python partlib/examples/spline_flange_b3d.py`. It must end with
  `0 clashes` and no PROBLEMS, with the flange at 80.224 cm3.
- Every function's docstring says what it makes and where its origin is.
