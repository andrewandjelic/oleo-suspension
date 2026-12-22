"""Writing parts to disk and checking them. Use build() (or save()) for build123d shapes, the
normal route; session()/part() are the older gmsh route. The checks are the Python twin of the
FeatureScript "REPORT": never say a part is done without the numbers.

    from partlib import export
    export.build("flange", flange, out_dir)               # -> flange.stl + step/flange.step
    export.build("lid", lid, out_dir)
    export.check(out_dir)                                  # watertight, sizes, volumes, clashes

Draft runs (while a design is being iterated), set in the environment:

    PARTLIB_ONLY="lid,flap*"    build() rebuilds only these parts and keeps the other files
    PARTLIB_NO_DETAIL=1         detail() is False: the generator leaves out texture and text

check() then writes "build status.txt" into the folder saying DRAFT or FULL, so it is always
known whether the files there may be used for print files.

The older gmsh route:

    with export.session():
        export.part("flange", build_flange, out_dir)
"""
import contextlib
import datetime
import fnmatch
import itertools
import os

import gmsh

STATUS_FILE = "build status.txt"
_runs = {}      # folder -> {"built": [...], "kept": [...]} for the build() calls of this run


@contextlib.contextmanager
def session():
    """One gmsh session for a whole script."""
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    try:
        yield
    finally:
        gmsh.finalize()


def part(name, builder, folder, step=True, stl=True, quality=1.0):
    """Build one part in a fresh model and write it.

    builder() creates the solids (using partlib.cad) and may return them or not.
    Writes <folder>/<name>.stl and <folder>/step/<name>.step (shared coordinates, mm, Z up).
    quality > 1 makes a finer STL. Returns {"name", "volume_cm3", "bbox"} from the exact solid.
    """
    gmsh.model.add(name)
    builder()
    gmsh.model.occ.synchronize()
    solids = gmsh.model.getEntities(3)
    if not solids:
        gmsh.model.remove()
        raise RuntimeError(f"{name}: the builder made no solid")
    info = {
        "name": name,
        "solids": len(solids),
        "volume_cm3": round(sum(gmsh.model.occ.getMass(3, t) for _, t in solids) / 1000.0, 3),
        "bbox": [round(v, 3) for v in gmsh.model.getBoundingBox(-1, -1)],
    }
    os.makedirs(folder, exist_ok=True)
    if step:
        os.makedirs(os.path.join(folder, "step"), exist_ok=True)
        gmsh.write(os.path.join(folder, "step", name + ".step"))
    if stl:
        # Triangles sized by curvature: about 64 segments round a full circle at quality 1.
        gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 64 * quality)
        gmsh.option.setNumber("Mesh.MeshSizeMax", 8)
        gmsh.option.setNumber("Mesh.MeshSizeMin", 0.15 / quality)
        gmsh.option.setNumber("Mesh.Binary", 1)
        gmsh.model.mesh.generate(2)
        gmsh.write(os.path.join(folder, name + ".stl"))
    gmsh.model.remove()
    b = info["bbox"]
    print(f"{name:24s} {info['volume_cm3']:8.3f} cm3   "
          f"X {b[0]:.2f}..{b[3]:.2f}  Y {b[1]:.2f}..{b[4]:.2f}  Z {b[2]:.2f}..{b[5]:.2f}")
    return info


def save(name, shape, folder, step=True, stl=True, tolerance=0.01, angular_tolerance=0.1):
    """Write a build123d shape as <folder>/<name>.stl and <folder>/step/<name>.step.

    The shape must already be where it belongs in the design's shared coordinates (mm, Z up).
    tolerance is how far STL triangles may stray from the true surface, in mm.
    Returns {"name", "solids", "volume_cm3", "bbox"} measured on the exact solid.
    """
    from build123d import export_step, export_stl

    if hasattr(shape, "trimesh"):
        return _save_mesh(name, shape, folder)
    solids = shape.solids()
    if not solids:
        raise RuntimeError(f"{name}: no solid to save")
    if not shape.is_valid:
        raise RuntimeError(f"{name}: the solid is not valid; fix the model before exporting")
    bb = shape.bounding_box()
    info = {"name": name, "solids": len(solids), "volume_cm3": round(shape.volume / 1000.0, 3),
            "bbox": [round(v, 3) for v in (bb.min.X, bb.min.Y, bb.min.Z, bb.max.X, bb.max.Y, bb.max.Z)]}
    os.makedirs(folder, exist_ok=True)
    if step:
        os.makedirs(os.path.join(folder, "step"), exist_ok=True)
        export_step(shape, os.path.join(folder, "step", name + ".step"))
    if stl:
        export_stl(shape, os.path.join(folder, name + ".stl"), tolerance=tolerance, angular_tolerance=angular_tolerance)
    b = info["bbox"]
    note = "" if len(solids) == 1 else f"   ({len(solids)} solids: expected one per part)"
    print(f"{name:24s} {info['volume_cm3']:8.3f} cm3   "
          f"X {b[0]:.2f}..{b[3]:.2f}  Y {b[1]:.2f}..{b[4]:.2f}  Z {b[2]:.2f}..{b[5]:.2f}{note}")
    return info


def _save_mesh(name, shape, folder):
    """Write a partlib.casting.MeshSolid. It is a mesh, so there is an STL and no STEP."""
    pieces = shape.solids()
    if not shape.is_valid or len(pieces) != 1:
        raise RuntimeError(f"{name}: the mesh is not one closed solid ({len(pieces)} pieces)")
    m = pieces[0].trimesh()
    os.makedirs(folder, exist_ok=True)
    m.export(os.path.join(folder, name + ".stl"))
    b = [round(float(v), 3) for v in m.bounds.ravel()]
    print(f"{name:24s} {shape.volume / 1000:8.3f} cm3   X {b[0]:.2f}..{b[3]:.2f}  Y {b[1]:.2f}..{b[4]:.2f}  Z {b[2]:.2f}..{b[5]:.2f}   (mesh, {len(m.faces)} triangles, no STEP)")
    return {"name": name, "solids": 1, "volume_cm3": round(shape.volume / 1000.0, 3), "bbox": b}


def only():
    """The part names a draft run asked for, lower case, or None for a full run.

    Set in the environment: PARTLIB_ONLY="base,lid" (commas between names, * as a wildcard).
    """
    names = [n.strip().lower() for n in os.environ.get("PARTLIB_ONLY", "").split(",") if n.strip()]
    return names or None


def detail():
    """False when the run asked for no surface detail (environment PARTLIB_NO_DETAIL=1).

    A generator wraps its slow cosmetic features in it, so a draft run skips them:
        if export.detail():
            body -= hatch_relief()
    Parts built without detail are drafts; check() records that in the status file.
    """
    return os.environ.get("PARTLIB_NO_DETAIL", "") not in ("1", "true", "yes")


def build(name, make, folder, **save_options):
    """Build one part and save it, or keep the file already there when a draft run skips it.

    make is a function with no arguments that returns the build123d shape, already placed in
    the design's shared coordinates. Pass the function itself, not its result.
    Full run (PARTLIB_ONLY not set): the same as save(name, make(), folder).
    Draft run (PARTLIB_ONLY="base,lid"): only the named parts are built. Any other part whose
    STL is already in the folder is left untouched and reported as kept; a part with no STL yet
    is built anyway, so the folder is always complete.
    Returns save()'s dictionary, or None for a kept part.
    """
    if not callable(make):
        raise TypeError(f"{name}: pass the function that builds the part (flange), not its result (flange())")
    run = _runs.setdefault(os.path.abspath(os.fspath(folder)), {"built": [], "kept": []})
    wanted = only()
    if (wanted is not None and not any(fnmatch.fnmatchcase(name.lower(), w) for w in wanted)
            and os.path.exists(os.path.join(folder, name + ".stl"))):
        run["kept"].append(name)
        print(f"{name:24s} kept (not rebuilt in this draft run)")
        return None
    info = save(name, make(), folder, **save_options)
    run["built"].append(name)
    return info


def _write_status(folder, run):
    """Record in the folder whether its files come from a full run or a draft run."""
    is_draft = bool(run["kept"]) or not detail()
    lines = [("DRAFT" if is_draft else "FULL") + " build, " + datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
             "Rebuilt this run: " + (", ".join(run["built"]) or "nothing")]
    if run["kept"]:
        lines.append("Kept from an earlier run, NOT rebuilt: " + ", ".join(run["kept"]))
    if not detail():
        lines.append("Surface texture and text were left out (PARTLIB_NO_DETAIL=1).")
    if is_draft:
        lines.append("Not for print files. Run the generator once more with PARTLIB_ONLY and "
                     "PARTLIB_NO_DETAIL unset, then every check, before slicing.")
    with open(os.path.join(folder, STATUS_FILE), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(lines[0].split(",")[0] + ": " + f"{len(run['built'])} rebuilt, {len(run['kept'])} kept"
          + ("  (a draft: do a full run before making print files)" if is_draft else ""))


def check(folder, clash_tolerance_mm3=1.0, expect=None):
    """Check every STL in a folder and print a table. Returns (rows, problems).

    Per part: watertight, triangle count, volume, bounding box.
    Between parts: real overlap volume (touching faces do not count) above clash_tolerance_mm3.
    expect: optional {name: volume_cm3}; a part more than 0.4 % off is reported as a problem.
    When the parts were written with build(), also writes "build status.txt" (DRAFT or FULL).
    """
    import warnings

    import trimesh
    warnings.filterwarnings("ignore", category=RuntimeWarning, module="trimesh")

    names = sorted(f[:-4] for f in os.listdir(folder) if f.lower().endswith(".stl"))
    meshes, rows, problems = {}, [], []
    for n in names:
        m = trimesh.load(os.path.join(folder, n + ".stl"), force="mesh")
        meshes[n] = m
        row = {"name": n, "watertight": bool(m.is_watertight), "tris": int(len(m.faces)),
               "volume_cm3": round(float(m.volume) / 1000.0, 3),
               "size": [round(float(v), 2) for v in m.extents],
               "z": [round(float(m.bounds[0][2]), 2), round(float(m.bounds[1][2]), 2)]}
        rows.append(row)
        if not row["watertight"]:
            problems.append(f"{n}: not watertight")
        if expect and n in expect and abs(row["volume_cm3"] - expect[n]) > 0.004 * max(expect[n], 1e-9):
            problems.append(f"{n}: volume {row['volume_cm3']} cm3, expected {expect[n]}")
        print(f"{n:24s} {'ok ' if row['watertight'] else 'OPEN'} {row['tris']:7d} tris "
              f"{row['volume_cm3']:8.3f} cm3  size {row['size']}  Z {row['z'][0]}..{row['z'][1]}")
    clashes = 0
    for a, b in itertools.combinations(names, 2):
        ma, mb = meshes[a], meshes[b]
        if (ma.bounds[0] > mb.bounds[1]).any() or (mb.bounds[0] > ma.bounds[1]).any():
            continue
        if not (ma.is_watertight and mb.is_watertight):
            continue
        try:
            common = trimesh.boolean.intersection([ma, mb], engine="manifold")
            vol = float(common.volume) if (not common.is_empty and len(common.faces)) else 0.0
        except Exception as exc:
            problems.append(f"{a} x {b}: clash test failed ({exc})")
            continue
        if vol > clash_tolerance_mm3:
            clashes += 1
            problems.append(f"CLASH {a} x {b}: {vol:.1f} mm3 overlap")
    print(f"{len(names)} parts, {clashes} clashes" + ("" if not problems else "\nPROBLEMS:\n  " + "\n  ".join(problems)))
    run = _runs.get(os.path.abspath(os.fspath(folder)))
    if run is not None:
        _write_status(folder, run)
    if os.environ.get("PARTLIB_LOOK") == "1" and names:
        # an outside look at every build: picture sheet + what was measured from its sections
        try:
            from . import look
            look.quick(folder)
            print("Before a release (print files, or calling the design finished), run:  "
                  "python -m partlib.look \"<this folder>\" \"<what it is and how it is meant to work>\"  "
                  "and deal with every point it raises. Not needed for a draft change.")
        except Exception as exc:
            print(f"(look sheet failed: {exc})")
    return rows, problems
