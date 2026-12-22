"""The labelled cutaway of v8's front bottle for the page: web/img/v8-bottle-cut-800.webp and -1600.webp.
Every outline is a real section through the saved parts.   python oleo_suspension/tools/v8_drawing.py"""
import io, json, pathlib
import numpy as np, trimesh
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
L = json.loads((ROOT/"v8"/"layout.json").read_text()); P = L["front strut"]["parts"]; F = L["front"]; M = L["front strut"]["marks"]
STEEL, ALU, GOLD, RUB, BRZ, SHIM, YEL = "#8d949c", "#c9ced3", "#d9a441", "#222222", "#a9773a", "#3f6fa8", "#e3b93c"
COL = [("gas bottle", ALU), ("bottle cap o", RUB), ("bottle cap", "#b4bac0"), ("floating piston o", RUB), ("floating piston band", BRZ), ("floating piston bleed", "#555b61"),
       ("floating piston", "#e6e9ec"), ("base valve piston", GOLD), ("base valve band", BRZ), ("base compression shim", SHIM), ("base return shim", SHIM), ("spigot", RUB), ("upper bush", YEL)]
fig, ax = plt.subplots(figsize=(8, 9.7)); fig.subplots_adjust(0, 0, 1, 1); fig.patch.set_facecolor("#f6f7f8"); ax.set_facecolor("#f6f7f8")
r, zc, zf = F["BOTTLE_ID"]/2, F["Z_CEIL"]+10, F["Z_FP"]
ax.fill_between([-r, r], zf+5, zc, color="#cfe6f5", lw=0, zorder=0); ax.fill_between([-r, r], F["Z_FLOOR_B"]-1, zf+5, color="#f3cf8e", lw=0, zorder=0)
ax.fill_between([-23, 23], 586, F["Z_FLOOR_B"], color="#f3cf8e", lw=0, zorder=0); ax.fill_between([-4.25, 4.25], 500, 590, color="#f3cf8e", lw=0, zorder=0)
for n in P:
    m = trimesh.load(ROOT/"v8"/"front strut"/f"{n}.stl")
    if m.bounds[1][2] < 512 or "turret" in n or "spring" in n: continue
    s = m.section(plane_origin=[0, .013, 0], plane_normal=[0, 1, 0])
    if s is None: continue
    T = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]]); c = next((v for k, v in COL if n.startswith(k)), STEEL)
    from matplotlib.path import Path; from matplotlib.patches import PathPatch
    for poly in s.to_2D(to_2D=T)[0].polygons_full:
        rings = [np.array(poly.exterior.coords)]+[np.array(h.coords) for h in poly.interiors]
        ax.add_patch(PathPatch(Path.make_compound_path(*[Path(q) for q in rings]), fc=c, ec="#1d2329", lw=.7, zorder=2))
def label(x, z, tz, head, text, side=1):
    X = 62*side; ax.annotate("", (x, z), (X, tz), arrowprops=dict(arrowstyle="-", color="#1d2329", lw=.9), zorder=3); ax.plot(x, z, "o", ms=4, c="#1d2329", zorder=4)
    ax.text(X+2*side, tz, head, fontsize=11.5, weight="bold", va="bottom", ha="left" if side > 0 else "right", color="#1d2329")
    ax.text(X+2*side, tz-1.2, text, fontsize=10, va="top", ha="left" if side > 0 else "right", color="#3c454d", linespacing=1.3)
z = M["bottle valve"]["z_plate"]
label(5, 765, 762, "Charging valve", "tyre-type core, 5,000 psi\naircraft strut valve"); label(20, 700, 722, "Nitrogen", "230 cc with the\ncar standing")
label(26, zf+5, 688, "Floating piston", "new: keeps the gas\nout of the oil"); label(20, 640, 655, "Oil", "")
label(17, z+14.8, 632, "Five shims", "new: bend open gradually\nand limit the pressure"); label(18.5, z+7, 601, "Fox 2.0 piston", "new: the same part\nthe strut uses")
label(-2, z+18, 640, "Hole down the bolt", "always open: this is\nwhat small bumps use", -1); label(-14, z-.08, 606, "Return shim", "new: lets the oil\nback freely", -1)
label(-3, 545, 556, "Oil from the rod", "up through the\ntop stud", -1); label(-41, 690, 700, "Bottle", "aluminium, 88 mm\nacross", -1)
label(12, 548, 556, "Top nut", "the bottle screws\ndown onto it")
ax.set_xlim(-112, 116); ax.set_ylim(520, 806); ax.set_aspect("equal"); ax.axis("off")
b = io.BytesIO(); fig.savefig(b, dpi=200, facecolor=fig.get_facecolor()); im = Image.open(b).convert("RGB")
for w in (800, 1600): im.resize((w, round(im.height*w/im.width)), Image.LANCZOS).save(ROOT/"web"/"img"/f"v8-bottle-cut-{w}.webp", quality=88, method=6)
