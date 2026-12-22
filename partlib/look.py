"""Look at a finished design: render it, section it, and get an outside opinion.

    python -m partlib.look <design folder> ["what the design is supposed to be"]

A coding model without vision checks only what it thinks of. This gives every build the same
outside look:

    sheet(folder)             -> writes <folder>/look.png: outside views of the assembled parts
                                 plus filled cross-sections at the ends, the middle and lengthwise
    review(folder, intent)    -> sheet + a FIXED list of questions answered by a vision model
                                 (is it closed, where are the openings, loose pieces, thin walls,
                                 does it match what the designer says it is). Prints the answers.

    quick(folder)             -> the fast half only (seconds): the sheet plus the measured facts

`export.check(folder)` calls quick() by itself when the environment has PARTLIB_LOOK=1 (Workshop's
chat sets it), so every build prints the measured facts. The full review with the vision model
takes minutes: run the command above by hand before a release (print files, or calling the
design finished), not for every draft change. picture() is the quick view.
The questions are fixed on purpose: the designer does not get to choose what is checked.
"""
import os
import sys

PALETTE = ["#1f77b4", "#d62728", "#2ca02c", "#ff7f0e", "#9467bd", "#8c564b", "#e377c2",
           "#17becf", "#bcbd22", "#7f7f7f"]
AXES = "XYZ"


def _load(folder):
    import trimesh
    out = []
    for f in sorted(os.listdir(folder)):
        if f.lower().endswith(".stl"):
            m = trimesh.load(os.path.join(folder, f), force="mesh")
            if len(m.faces):
                out.append((f[:-4], m))
    return out


def _colours(parts):
    """Same colour for parts that are copies of each other ("bolt 1", "bolt 2")."""
    import re
    groups, cols = {}, {}
    for name, _ in parts:
        key = re.sub(r"[\s_-]*(\d+|left|right|l|r)$", "", name, flags=re.I).strip().lower() or name.lower()
        if key not in groups:
            groups[key] = PALETTE[len(groups) % len(PALETTE)]
        cols[name] = groups[key]
    return cols


# ------------------------------------------------------------------ outside views (VTK)
def _render_views(parts, cols, bounds, size=(900, 640)):
    """Four shaded pictures of the assembly as numpy images, or [] when VTK cannot draw."""
    try:
        import numpy as np
        import vtk
        from vtk.util import numpy_support as ns
    except Exception:
        return []
    vtk.vtkObject.GlobalWarningDisplayOff()
    ren = vtk.vtkRenderer()
    ren.SetBackground(1, 1, 1)
    for name, m in parts:
        pts = vtk.vtkPoints()
        pts.SetData(ns.numpy_to_vtk(np.ascontiguousarray(m.vertices, dtype=np.float64), deep=True))
        faces = np.hstack([np.full((len(m.faces), 1), 3, dtype=np.int64), m.faces.astype(np.int64)]).ravel()
        cells = vtk.vtkCellArray()
        cells.SetCells(len(m.faces), ns.numpy_to_vtkIdTypeArray(faces, deep=True))
        poly = vtk.vtkPolyData()
        poly.SetPoints(pts)
        poly.SetPolys(cells)
        normals = vtk.vtkPolyDataNormals()
        normals.SetInputData(poly)
        normals.SetFeatureAngle(35)
        normals.SplittingOn()
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(normals.GetOutputPort())
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        r, g, b = (int(cols[name][i:i + 2], 16) / 255 for i in (1, 3, 5))
        actor.GetProperty().SetColor(r, g, b)
        actor.GetProperty().SetAmbient(0.25)
        actor.GetProperty().SetDiffuse(0.75)
        ren.AddActor(actor)
        edges = vtk.vtkFeatureEdges()          # dark outline on sharp edges: reads far better
        edges.SetInputData(poly)
        edges.SetFeatureAngle(40)
        edges.BoundaryEdgesOn()
        edges.ManifoldEdgesOff()
        edges.NonManifoldEdgesOff()
        em = vtk.vtkPolyDataMapper()
        em.SetInputConnection(edges.GetOutputPort())
        em.ScalarVisibilityOff()
        ea = vtk.vtkActor()
        ea.SetMapper(em)
        ea.GetProperty().SetColor(0.1, 0.1, 0.1)
        ea.GetProperty().SetLineWidth(1.2)
        ren.AddActor(ea)
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetSize(*size)
    win.AddRenderer(ren)
    centre = (bounds[0] + bounds[1]) / 2
    diag = float(np.linalg.norm(bounds[1] - bounds[0]))
    long_axis = int(np.argmax(bounds[1] - bounds[0]))
    end_dir = [0.0, 0.0, 0.0]
    end_dir[long_axis] = -1.0
    if long_axis == 2:
        end_dir = [0.0, -1.0, 0.0]
    views = [("from the front-left, above", (-1.0, -1.3, 0.9)),
             ("from the back-right, above", (1.0, 1.3, 0.9)),
             ("from below, front-right", (1.0, -1.2, -0.9)),
             (f"end-on, looking along +{AXES[long_axis]}" if long_axis != 2 else "from the front", tuple(end_dir))]
    images = []
    for title, d in views:
        d = np.array(d, dtype=float)
        d /= np.linalg.norm(d)
        cam = ren.GetActiveCamera()
        cam.ParallelProjectionOn()
        cam.SetFocalPoint(*centre)
        cam.SetPosition(*(centre + d * diag * 3))
        cam.SetViewUp(0, 0, 1) if abs(d[2]) < 0.99 else cam.SetViewUp(0, 1, 0)
        ren.ResetCamera()
        # fit the picture to the part as seen from this side (ResetCamera fits a sphere, which
        # leaves a long part tiny when it is seen end-on)
        up = np.array(cam.GetViewUp(), dtype=float)
        right = np.cross(-d, up)
        right /= np.linalg.norm(right)
        up2 = np.cross(right, -d)
        corners = np.array([[bounds[i][0], bounds[j][1], bounds[k][2]]
                            for i in (0, 1) for j in (0, 1) for k in (0, 1)]) - centre
        half_w = np.abs(corners @ right).max()
        half_h = np.abs(corners @ up2).max()
        cam.SetParallelScale(1.06 * max(half_h, half_w * size[1] / size[0]))
        ren.ResetCameraClippingRange()
        win.Render()
        grab = vtk.vtkWindowToImageFilter()
        grab.SetInput(win)
        grab.Update()
        img = grab.GetOutput()
        w, h, _ = img.GetDimensions()
        arr = ns.vtk_to_numpy(img.GetPointData().GetScalars()).reshape(h, w, -1)[::-1]
        images.append((title, arr))
    return images


# ------------------------------------------------------------------ filled cross-sections
def _section_polys(mesh, axis, value):
    """Filled polygons (shapely, in the two remaining axes) of a mesh cut by a plane."""
    import numpy as np
    normal = [0.0, 0.0, 0.0]
    normal[axis] = 1.0
    origin = [0.0, 0.0, 0.0]
    origin[axis] = value
    try:
        path = mesh.section(plane_origin=origin, plane_normal=normal)
        if path is None:
            return []
        keep = [i for i in range(3) if i != axis]
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        rings = []
        for line in path.discrete:
            ring = np.asarray(line)[:, keep]
            if len(ring) >= 4:
                p = Polygon(ring)
                if p.is_valid and p.area > 1e-4:
                    rings.append(p)
        # even-odd: a ring inside another is a hole
        rings.sort(key=lambda p: -p.area)
        solid = None
        for p in rings:
            solid = p if solid is None else solid.symmetric_difference(p)
        if solid is None or solid.is_empty:
            return []
        return list(solid.geoms) if hasattr(solid, "geoms") else [solid]
    except Exception:
        return []


def _draw_section(ax, parts, cols, axis, value, bounds, title):
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path
    keep = [i for i in range(3) if i != axis]
    islands = {}
    everything = []
    for name, m in parts:
        if not (m.bounds[0][axis] <= value <= m.bounds[1][axis]):
            continue
        polys = _section_polys(m, axis, value)
        islands[name] = len(polys)
        everything += polys
        for poly in polys:
            verts, codes = [], []
            for ring in [poly.exterior, *poly.interiors]:
                xy = list(ring.coords)
                verts += xy
                codes += [Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY]
            ax.add_patch(PathPatch(Path(verts, codes), facecolor=cols[name], edgecolor="#111", lw=0.6, alpha=0.9))
    pad = 0.04 * max(bounds[1][keep[0]] - bounds[0][keep[0]], bounds[1][keep[1]] - bounds[0][keep[1]]) + 1
    ax.set_xlim(bounds[0][keep[0]] - pad, bounds[1][keep[0]] + pad)
    ax.set_ylim(bounds[0][keep[1]] - pad, bounds[1][keep[1]] + pad)
    ax.set_aspect("equal")
    ax.grid(alpha=0.25)
    ax.set_xlabel(AXES[keep[0]] + " (mm)")
    ax.set_ylabel(AXES[keep[1]] + " (mm)")
    ax.set_title(title, fontsize=11, loc="left")
    solid = None
    if everything:
        from shapely.ops import unary_union
        u = unary_union(everything)
        hull = u.convex_hull.area
        solid = round(100 * u.area / hull) if hull > 0 else None
    return islands, solid


def sheet(folder, out=None):
    """Write the look sheet for a design folder and return (path, facts)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.patches import Patch

    parts = _load(folder)
    if not parts:
        raise ValueError(f"no STL parts in {folder}")
    cols = _colours(parts)
    bounds = np.array([np.min([m.bounds[0] for _, m in parts], axis=0),
                       np.max([m.bounds[1] for _, m in parts], axis=0)])
    size = bounds[1] - bounds[0]
    L = int(np.argmax(size))                      # the long axis
    others = [i for i in range(3) if i != L]
    views = _render_views(parts, cols, bounds)

    fracs = [0.004, 0.03, 0.12, 0.5, 0.88, 0.97, 0.996]
    stations = [bounds[0][L] + f * size[L] for f in fracs]
    labels = "ABCDEFGHIJKLMNOP"
    fig = plt.figure(figsize=(24, 21))
    gs = fig.add_gridspec(5, 4, height_ratios=[1.15, 1, 1, 0.9, 0.9])
    k = 0
    for i, (title, img) in enumerate(views[:4]):
        ax = fig.add_subplot(gs[0, i])
        ax.imshow(img)
        ax.axis("off")
        ax.set_title(f"{labels[k]}  outside view {title}", fontsize=11, loc="left")
        k += 1
    k = 4
    facts = {"long_axis": AXES[L], "size_mm": [round(float(v), 1) for v in size], "sections": []}
    for i, x in enumerate(stations):
        ax = fig.add_subplot(gs[1 + i // 4, i % 4])
        where = ("just inside the start" if fracs[i] < 0.01 else "just inside the far end" if fracs[i] > 0.99
                 else f"{round(fracs[i] * 100)} % along")
        isl = _draw_section(ax, parts, cols, L, x, bounds,
                            f"{labels[k]}  cross-section at {AXES[L]} = {x:.1f}  ({where})")
        isl, solid = isl
        facts["sections"].append({"panel": labels[k], "at": round(float(x), 1), "pieces": isl,
                                  "solid_pct": solid, "end": fracs[i] < 0.01 or fracs[i] > 0.99,
                                  "cross": True})
        k += 1
    ax = fig.add_subplot(gs[2, 3])
    ax.axis("off")
    seen = {}
    for name, _ in parts:
        seen.setdefault(cols[name], []).append(name)
    ax.legend(handles=[Patch(color=c, label=", ".join(n)[:60]) for c, n in seen.items()],
              loc="center", fontsize=11, title="parts (colour = part)", frameon=False)
    ax.text(0.5, 0.05, "Sections: coloured = solid material, white = empty (air).\nZ is up.",
            ha="center", va="bottom", fontsize=11, transform=ax.transAxes)
    for j, a in enumerate(others):                # lengthwise cuts through the middle
        ax = fig.add_subplot(gs[3 + j, :])
        mid = (bounds[0][a] + bounds[1][a]) / 2
        isl = _draw_section(ax, parts, cols, a, mid, bounds,
                            f"{labels[k]}  lengthwise cut through the middle, at {AXES[a]} = {mid:.1f}  "
                            f"(end walls show here as solid at the left and right ends)")
        facts["sections"].append({"panel": labels[k], "at": round(float(mid), 1), "pieces": isl[0],
                                  "solid_pct": isl[1], "end": False})
        k += 1
    fig.suptitle(f"{os.path.basename(os.path.abspath(folder))}: {len(parts)} parts, overall "
                 f"{size[0]:.0f} x {size[1]:.0f} x {size[2]:.0f} mm (X x Y x Z)", fontsize=15)
    fig.tight_layout(rect=(0, 0, 1, 0.975))
    out = out or os.path.join(folder, "look.png")
    fig.savefig(out, dpi=72)
    plt.close(fig)
    from PIL import Image
    full = Image.open(out)
    w, h = full.size
    cut = int(h * 0.262)                       # the row of outside views ends here
    base = os.path.splitext(out)[0]
    full.crop((0, 0, w, cut)).save(base + " views.png")
    full.crop((0, cut, w, h)).save(base + " sections.png")
    facts["views_png"], facts["sections_png"] = base + " views.png", base + " sections.png"
    facts["parts"] = [n for n, _ in parts]
    return out, facts


# ------------------------------------------------------------------ the outside opinion
HEAD = """You are checking a 3D-printed mechanical design for a designer who cannot see it.
It has {n} parts ({names}); overall size {size} mm; the long direction is {long}; Z is up.
Answer every numbered question in one to three short sentences. Say "cannot tell" instead of
guessing. Do not praise; only report what you see.
"""
Q_VIEWS = HEAD + """The picture shows four shaded outside views (panels A to D). D looks along the
long direction from one end.

1. WHAT IT IS: describe the object's shape as if to someone who cannot see it.
2. OPENINGS: list every opening, slot or hole you can see into the body: which panel, where on
   the body, roughly how big, and which way it faces (up, down, front, back, out of an end).
3. THE END VIEW (panel D): can you see INTO or THROUGH the body from the end, or is the end a
   solid wall?
4. WEAK SPOTS: thin edges that taper to a point, long thin unsupported strips, tiny bits.
5. MISTAKES: anything that looks unintended - a part sitting apart from the rest, parts poking
   through each other, the two halves not matching.
"""
Q_SECTIONS = HEAD + """The picture shows cross-sections. COLOURED = solid material, WHITE = empty
space. Panels E to K are slices across the long direction, from one end to the other. The two
wide panels at the bottom are lengthwise cuts through the middle.

These facts were MEASURED from the same sections and are true; do not contradict them:
{facts}

6. CLOSED OR OPEN: in each slice, do the coloured walls form a closed loop around the empty
   space, or are there gaps in the outline? Say where each gap is (top, bottom, the +Y side on
   the right, the -Y side on the left) and roughly how wide.
7. THE ENDS: in the two lengthwise cuts, is there a solid wall across each end, from bottom to
   top, or is the inside open to the end?
8. HOLDING TOGETHER: where a part shows as several separate islands in a slice, is there
   anything in the lengthwise cuts that joins those islands, and how often along the length?
9. AGAINST THE BRIEF: the designer describes it as: "{intent}"
   List each thing in that description that the sections contradict or that you cannot confirm.
"""


def measured(facts):
    """Plain-language facts taken from the sections (not opinions)."""
    lines = []
    for s in facts["sections"]:
        if s["end"] and s["solid_pct"] is not None:
            verdict = ("a closed end wall" if s["solid_pct"] >= 90 else
                       "there is NO full wall across this end (fine for a solid or open part; a leak "
                       "for anything that must hold air or liquid)" if s["solid_pct"] < 60 else "partly open")
            lines.append(f"panel {s['panel']} (the slice at the very end, {facts['long_axis']} = {s['at']}): "
                         f"{s['solid_pct']} % of its outline is solid - {verdict}")
    worst = {}
    slices = [s for s in facts["sections"] if s.get("cross")]
    for s in slices:
        for n, c in s["pieces"].items():
            if n.upper().startswith("REF"):
                continue
            if c > 1 and c > worst.get(n, (0, ""))[0]:
                worst[n] = (c, s["panel"])
    for n, (c, panel) in worst.items():
        where = [s["panel"] for s in slices if s["pieces"].get(n, 0) > 1]
        lines.append(f"{n}: is {c} separate islands in the slice of panel {panel} (split in panels "
                     f"{', '.join(where)}). Those islands only hold together through whatever joins them "
                     "elsewhere along the length")
    return lines


def quick(folder, out=None):
    """The fast half (a few seconds): write the sheet and print what was measured from it."""
    path, facts = sheet(folder, out)
    try:
        shown = os.path.relpath(path)
    except ValueError:                      # another drive
        shown = path
    print(f"--- LOOK: {shown} (outside views + sections; open it to see the design) ---")
    lines = measured(facts)
    print("MEASURED from the sections (facts, not opinions):")
    for line in lines or ["nothing unusual: ends closed, every part one piece in every slice"]:
        print("  - " + line)
    return path, facts, lines


def review(folder, intent="", out=None):
    """quick() + fixed questions to a vision model (minutes). Prints and returns the answers."""
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(os.path.dirname(here), "workshop"))
    path, facts, lines = quick(folder, out)
    try:
        import see_image
    except Exception as exc:
        print(f"(vision check skipped: {exc})")
        return None
    key = see_image.api_key()
    if not key:
        print("(vision check skipped: OLLAMA_API_KEY is not set)")
        return None
    common = dict(n=len(facts["parts"]), names=", ".join(facts["parts"])[:400],
                  size=" x ".join(str(v) for v in facts["size_mm"]), long=facts["long_axis"])
    jobs = [(facts["views_png"], Q_VIEWS.format(**common)),
            (facts["sections_png"], Q_SECTIONS.format(facts="\n".join("- " + l for l in lines) or "- none",
                                                      intent=(intent or "no description given").strip()[:1500],
                                                      **common))]
    models = [os.environ["PARTLIB_LOOK_MODEL"]] if os.environ.get("PARTLIB_LOOK_MODEL") else see_image.FALLBACK_MODELS
    answers = []
    for image, prompt in jobs:
        for model in models:
            try:
                text = see_image.describe(image, prompt, model, key).strip()
                print(f"SEEN by an outside observer ({model}) in {os.path.basename(image)}:")
                print(text)
                answers.append(text)
                break
            except Exception as exc:
                print(f"(vision model {model} failed on {os.path.basename(image)}: {exc})")
    print("--- end of LOOK. Every opening, gap, island, weak spot or mismatch above is either a defect "
          "to fix or something to explain in your report. The MEASURED lines outrank the observer. ---")
    return "\n".join(answers) or None


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    review(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "")


# ------------------------------------------------------------------ a picture to show someone
def picture(folder, out=None, views=None, size=(1100, 800), hide=(), ghost=()):
    """Shaded pictures of a design folder in its real colours, side by side in one PNG.

    Colours come from a .fsass file in the folder when there is one (the same colours Workshop
    shows), otherwise from the look-sheet palette. views is a list of (title, direction from the
    centre to the camera); the default shows the front-right, the front-left and the underside.
    A view may instead be (title, camera position, point looked at, up vector, vertical view angle
    in degrees), which reproduces the viewpoint of a calibrated photo (see the engine's
    tools/phototrace.py).
    hide is a list of part-name beginnings to leave out (to look at a face a cover sits on).
    ghost is a list of part-name beginnings to draw see-through (to look at what is inside them).
    folder may be a list of folders that share one coordinate system; the first one takes the picture.
    Returns the path written (<folder>/picture.png unless out is given). Needs VTK.
    """
    import json

    import numpy as np
    import vtk
    from vtk.util import numpy_support as ns
    from PIL import Image, ImageDraw

    folders = [str(f) for f in folder] if isinstance(folder, (list, tuple)) else [str(folder)]
    folder = folders[0]
    parts = [(n, m) for f in folders for n, m in _load(f) if not any(n.startswith(h) for h in hide)]
    if not parts:
        raise RuntimeError(f"no STL parts in {folders}")
    cols = _colours(parts)
    for fo in folders:
        for f in sorted(os.listdir(fo)):
            if f.lower().endswith(".fsass"):
                with open(os.path.join(fo, f), encoding="utf-8") as fh:
                    for p in json.load(fh).get("parts", []):
                        name = os.path.splitext(os.path.basename(p.get("path", "")))[0]
                        if name in cols and p.get("color"):
                            cols[name] = p["color"]
    views = views or [("front-right, above", (1.0, -1.3, 0.8)), ("front-left, above", (1.0, 1.3, 0.8)),
                      ("underside, rear-left", (-1.0, 1.2, -0.9))]
    vtk.vtkObject.GlobalWarningDisplayOff()
    ren = vtk.vtkRenderer()
    ren.SetBackground(1, 1, 1)
    for name, m in parts:
        pts = vtk.vtkPoints()
        pts.SetData(ns.numpy_to_vtk(np.ascontiguousarray(m.vertices, dtype=np.float64), deep=True))
        faces = np.hstack([np.full((len(m.faces), 1), 3, dtype=np.int64), m.faces.astype(np.int64)]).ravel()
        cells = vtk.vtkCellArray()
        cells.SetCells(len(m.faces), ns.numpy_to_vtkIdTypeArray(faces, deep=True))
        poly = vtk.vtkPolyData()
        poly.SetPoints(pts)
        poly.SetPolys(cells)
        normals = vtk.vtkPolyDataNormals()
        normals.SetInputData(poly)
        normals.SetFeatureAngle(35)
        normals.SplittingOn()
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(normals.GetOutputPort())
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        prop = actor.GetProperty()
        prop.SetColor(*(int(cols[name][i:i + 2], 16) / 255 for i in (1, 3, 5)))
        prop.SetAmbient(0.22)
        prop.SetDiffuse(0.7)
        prop.SetSpecular(0.25)
        prop.SetSpecularPower(25)
        ren.AddActor(actor)
        if any(name.startswith(g) for g in ghost):
            prop.SetOpacity(0.16)
            continue
        edges = vtk.vtkFeatureEdges()
        edges.SetInputData(poly)
        edges.SetFeatureAngle(40)
        edges.BoundaryEdgesOn()
        edges.ManifoldEdgesOff()
        edges.NonManifoldEdgesOff()
        em = vtk.vtkPolyDataMapper()
        em.SetInputConnection(edges.GetOutputPort())
        em.ScalarVisibilityOff()
        ea = vtk.vtkActor()
        ea.SetMapper(em)
        ea.GetProperty().SetColor(0.12, 0.12, 0.12)
        ea.GetProperty().SetLineWidth(1.0)
        ren.AddActor(ea)
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetMultiSamples(0 if ghost else 8)
    if ghost:                                   # see-through parts need depth peeling to sort correctly
        win.SetAlphaBitPlanes(1)
        ren.SetUseDepthPeeling(1)
        ren.SetMaximumNumberOfPeels(60)
        ren.SetOcclusionRatio(0.0)
    win.SetSize(*size)
    win.AddRenderer(ren)
    lo = np.min([m.bounds[0] for _, m in parts], axis=0)
    hi = np.max([m.bounds[1] for _, m in parts], axis=0)
    centre, diag = (lo + hi) / 2, float(np.linalg.norm(hi - lo))
    shots = []
    for view in views:
        title, d = view[0], np.array(view[1], dtype=float)
        cam = ren.GetActiveCamera()
        cam.ParallelProjectionOff()
        if len(view) == 2:                      # (title, direction from the centre to the camera)
            d /= np.linalg.norm(d)
            cam.SetViewAngle(22)
            cam.SetFocalPoint(*centre)
            cam.SetPosition(*(centre + d * diag * 2.6))
            cam.SetViewUp(0, 0, 1)
        else:                                   # (title, camera position, point looked at, up, vertical angle in degrees)
            cam.SetPosition(*d)
            cam.SetFocalPoint(*view[2])
            cam.SetViewUp(*view[3])
            cam.SetViewAngle(view[4])
        ren.ResetCameraClippingRange()
        win.Render()
        grab = vtk.vtkWindowToImageFilter()
        grab.SetInput(win)
        grab.Update()
        img = grab.GetOutput()
        w, h, _ = img.GetDimensions()
        arr = ns.vtk_to_numpy(img.GetPointData().GetScalars()).reshape(h, w, -1)[::-1]
        shot = Image.fromarray(np.ascontiguousarray(arr[:, :, :3]))
        ImageDraw.Draw(shot).text((16, 12), title, fill=(40, 40, 40))
        shots.append(shot)
    sheet_img = Image.new("RGB", (size[0] * len(shots), size[1]), "white")
    for i, shot in enumerate(shots):
        sheet_img.paste(shot, (i * size[0], 0))
    out = out or os.path.join(folder, "picture.png")
    sheet_img.save(out)
    return out
