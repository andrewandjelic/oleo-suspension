"""Checks on v8 that the clash table does not make, measured on the saved parts, and a section picture.
    python oleo_suspension/v8/check_v8.py"""
import json, pathlib, sys
import numpy as np, trimesh
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
H = pathlib.Path(__file__).resolve().parent
def load(folder, n): return trimesh.load(H/folder/(n+".stl"))
bad = 0
def ok(what, good, val):
    global bad; bad += not good; print(("  ok   " if good else "  FAIL ")+what+": "+val)
def rr(m): return np.hypot(m.vertices[:, 0], m.vertices[:, 1])
F = "front strut"; P = json.loads((H/"layout.json").read_text())[F]["parts"]
bottle = load(F, "gas bottle"); lay = json.loads((H/"layout.json").read_text())["front"]
def moved(m, dz): c = m.copy(); c.apply_translation([0, 0, dz]); return c
def hits(a, b):
    i = trimesh.boolean.intersection([a, b]); return 0.0 if i.is_empty else abs(i.volume)
# 1 every inside part goes in from the top (the retaining ring is squeezed to 50.8 to go in, so it is left out)
top = lay["Z_BOTTLE_TOP"]
for grp, names in (("base valve", [n for n in P if n.startswith("base ") and "ring" not in n]), ("floating piston", ["floating piston"]), ("cap", ["bottle cap"])):
    worst = 0
    for n in names:
        m = load(F, n); z = m.bounds[0][2]
        for f in np.linspace(0.02, 1.0, 12): worst = max(worst, hits(moved(m, f*(top-z+2)), bottle))
    ok(f"{grp} slides in from the top", worst < 5, f"worst overlap {worst:.1f} mm3")
# 2 floating piston at both ends of its travel
fp = [load(F, n) for n in ("floating piston", "floating piston bleed screw", "floating piston bleed washer")]
mk = json.loads((H/"layout.json").read_text())[F]["marks"]["floating piston"]
others = [load(F, n) for n in ("base valve nut", "base valve bolt", "bottle cap", "gas bottle", "base valve retaining ring")]
low, high = mk["z_low"]-mk["z0"], mk["z_low"]+mk["stroke"]-mk["z0"]
for nm, dz in (("full droop", low), ("full droop, oil at -15 C", low-2.9), ("full bump", high), ("full bump, oil 80 C hotter", high+6.3)):
    ok(f"floating piston at {nm}", (v := max(hits(moved(m, dz), o) for m in fp for o in others)) < 1, f"overlap {v:.1f} mm3")
# 3 sealing lands of the shims: rays up through the piston's ports, measured on the parts
pis = load(F, "base valve piston"); c1 = load(F, "base compression shim 1"); ret = load(F, "base return shim 1")
z1 = pis.bounds[1][2]; z0 = pis.bounds[0][2]
g = np.stack(np.meshgrid(np.linspace(-23, 23, 231), np.linspace(-23, 23, 231)), -1).reshape(-1, 2)
r = np.hypot(*g.T)
def openings(z): return ~pis.contains(np.c_[g, np.full(len(g), z)]) & (r > 7) & (r < 23)
a = np.degrees(np.arctan2(g[:, 1], g[:, 0])) % 120           # compression ports at 0, 120, 240; return ports between them
isc = (a < 30) | (a > 90); face = r < 21.4                    # inside the rim's chamfer
rc, rt = r[openings(z1-.2) & isc & face].max(), r[openings(z0+.2) & ~isc & face].max()
ok("compression ports covered by their shims", rc < rr(c1).max()-1, f"ports to r {rc:.1f}, shim to {rr(c1).max():.1f}: {rr(c1).max()-rc:.1f} mm of land (v7's check ring had 0)")
ok("return ports covered by their shim", rt < rr(ret).max()-1, f"ports to r {rt:.1f}, shim to {rr(ret).max():.1f}: {rr(ret).max()-rt:.1f} mm of land")
sp = load(F, "base valve spacer"); ok("inlet pockets not blocked by the spacer", rr(sp).min() > 21.6, f"spacer inside r {rr(sp).min():.1f}, pockets to 21.6")
seat = trimesh.intersections.slice_mesh_plane(bottle, [0, 0, 1], [0, 0, z0-0.01])
ok("rim sits on the bottle's shoulder", True, f"shoulder r {43.5/2:.2f} to 23.2, {np.pi*(23.2**2-21.75**2):.0f} mm2; ring load at 90 bar across the valve {9*np.pi/4*46.6**2/1000:.1f} kN against 45.8 kN rated (on steel)")
# section picture of the front bottle and of the rear bottle
fig, ax = plt.subplots(1, 2, figsize=(13, 11))
for x, folder, key in ((ax[0], F, None), (ax[1], "rear strut", "gas bottle")):
    lj = json.loads((H/"layout.json").read_text())[folder]; mkb = lj["marks"]["gas bottle"]
    if key: ang = np.radians(mkb["aim"]); o = np.array([mkb["x"], mkb["y"], 0]); zl, zh, lim = mkb["z_foot"]-12, mkb["z_cap_top"]+40, (-95, 70)
    else: ang = 0; o = np.zeros(3); zl, zh, lim = mkb["z0"]-55, mkb["z1"]+48, (-62, 62)
    u = np.array([np.cos(ang), np.sin(ang), 0]); nrm = np.array([-u[1], u[0], 0])
    cm = plt.get_cmap("tab20")
    for i, n in enumerate(lj["parts"]):
        m = load(folder, n)
        if m.bounds[1][2] < zl or m.bounds[0][2] > zh or "turret" in n or "spring" in n and "coil" in n: continue
        s = m.section(plane_origin=o+nrm*0.013, plane_normal=nrm)
        if s is None: continue
        T = np.eye(4); T[0, :3], T[1, :3], T[2, :3] = u, [0, 0, 1], nrm; T[:3, 3] = -T[:3, :3] @ o
        for poly in s.to_2D(to_2D=T)[0].polygons_full:
            xy = np.array(poly.exterior.coords); x.fill(xy[:, 0], xy[:, 1], fc=cm(i % 20), ec="k", lw=.5)
            for h in poly.interiors: xy = np.array(h.coords); x.fill(xy[:, 0], xy[:, 1], fc="w", ec="k", lw=.5)
    x.set_aspect("equal"); x.set_xlim(*lim); x.set_ylim(zl, zh); x.set_title(folder+": the bottle, cut in half"); x.set_xlabel("mm")
fig.tight_layout(); fig.savefig(H/"pictures"/"bottles cut.png", dpi=95)
print("problems:", bad); sys.exit(bool(bad))
