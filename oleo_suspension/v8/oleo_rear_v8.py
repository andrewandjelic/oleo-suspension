"""Oleo strut v8, rear corner of the 90: v7's rear with v8's bottle, and the bottle's port raised above the strut's.

    python oleo_suspension/v8/oleo_rear_v8.py

  strut, eye cap, hose, TF512 mount, bracket    version 7's rear (v6's strut); three jets in the strut's piston
  bottle    v8's front bottle with a foot: side port, floating piston, Fox base valve. Its bolt is bled 5.0 mm, not
            5.6 (sim/v8_study.py firm): the rear needs it firmer
  height    the bottle's port stands 8 mm ABOVE the port in the eye cap (v7: 8 mm below), so air left in the cap
            can climb the hose to the bottle. With the floating piston the bottle could also lie down once it is bled

Z = 0 is the floor the strut stands on, as in v6's and v7's rear.
"""
import importlib.util
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if (p / "partlib").is_dir())))
from build123d import *  # noqa: E402,F401,F403
from partlib import features  # noqa: E402

# ----------------------------- PARAMETERS (mm) -----------------------------
PORT_RISE = 8.0             # bottle's port above the eye cap's port
BOLT_BORE = 5.0             # the rear's bleed (19.6 mm2)
# ---------------------------------------------------------------------------


def _spec(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


Q = _spec("oleo_rear_v7_for_v8", HERE.parent / "v7" / "oleo_rear_v7.py")     # first: it claims the module names v6 uses
F = _spec("oleo_front_v8_for_rear", HERE / "oleo_strut_v8.py")
R, G, FG = Q.R, Q.G, F.G            # v6's rear; the strut's drawing functions; the bottle's own copy of them
Q.S.BLEED_N = F.STRUT_JETS
F.BOLT_BORE = BOLT_BORE
F.set_droop(R.DROOP, R.BUMP)
Q.B, Q.BG, Q.R_OUT = F, FG, F.R_OUT                                          # v7's port, bracket and placing now read v8's bottle
Q.SPOT_RB = math.sqrt(F.R_OUT ** 2 - (Q.SPOT_D / 2) ** 2)
Q.S.Z_BLOCK_ELBOW = R.ZP + PORT_RISE                                         # where v7 puts the bottle's port
Q.BACK_B = Q.SPOT_RB + 6.0 + 18.0 + Q.S.FERRULE8_L - 6.0
Q.D_BOTTLE = math.hypot(Q.S.XB, Q.S.YB) - Q.BACK_V6 + Q.BACK_B
Q.BX, Q.BY = Q.U[0] * Q.D_BOTTLE, Q.U[1] * Q.D_BOTTLE
Q.DZ = Q.S.Z_BLOCK_ELBOW - Q.Z_PORT_LOCAL
Q.Z_FOOT = F.Z0 + Q.DZ


def bottle():
    """v8's bottle on a solid foot: SAE-8 port in the side, drilled to the middle and up into the oil space; three
    tapped holes underneath for the bracket."""
    body = F.turned([(0, F.Z0), (F.R_OUT, F.Z0, 2.0), (F.R_OUT, F.Z_TOP, 1.0)] + F.inside_profile() + [(0, F.Z_REC0)])
    z = Q.Z_PORT_LOCAL
    cut = features.cyl_x(Q.SPOT_D, Q.SPOT_RB, F.R_OUT + 5, z=z)
    cut += features.cyl_x(G.JIC8, Q.SPOT_RB - Q.PORT_DEPTH, Q.SPOT_RB + 1, z=z)
    cut += features.cyl_x(20.6, Q.SPOT_RB - 2.4, Q.SPOT_RB + 1, z=z)
    cut += features.cyl_x(Q.PORT_DRILL, 0, Q.SPOT_RB - Q.PORT_DEPTH + 1, z=z)
    body -= Rot(0, 0, 180) * cut
    body -= features.cyl_z(Q.PORT_DRILL, z - Q.PORT_DRILL / 2, F.Z_REC0 + 1)
    tap = Q.hardware_tap_d()
    for x, y in Q._foot_xy():
        body -= features.cyl_z(tap, F.Z0 - 1, F.Z0 + Q.FOOT_THREAD_L, x, y)
        FG.thread("gas bottle", tap + 1.25, 1.25, F.Z0 + 0.5, F.Z0 + Q.FOOT_THREAD_L - 0.5, x=x, y=y, internal=True)
    solids = body.solids()
    if len(solids) != 1:
        raise RuntimeError("bottle is not one piece")
    F.bottle_marks()
    return solids[0]


def build(folder):
    G.THREADS.clear(), G.MARKS.clear(), FG.THREADS.clear(), FG.MARKS.clear()
    parts, groups, pts, r = Q.strut_parts()
    local = [("gas bottle", bottle())] + F.inside_parts() + Q.port_parts() + Q.bracket()
    parts += [(n, Q.place(s)) for n, s in local]
    groups["bottle_group"] = [n for n, _ in local]
    a = math.radians(R.AIM)
    threads = list(G.THREADS)
    for t in FG.THREADS:
        x, y = t["x"], t["y"]
        threads.append(dict(t, x=round(Q.BX + x * math.cos(a) - y * math.sin(a), 3), y=round(Q.BY + x * math.sin(a) + y * math.cos(a), 3),
                            z0=round(t["z0"] + Q.DZ, 3), z1=round(t["z1"] + Q.DZ, 3)))
    if min(shape.bounding_box().min.Z for _, shape in parts) < -0.01:
        raise RuntimeError("something reaches below the floor")
    rows, bad = F.save_all(parts, folder)
    marks = dict(G.MARKS)
    marks["gas bottle"] = {"x": Q.BX, "y": Q.BY, "z_foot": Q.Z_FOOT, "z_port": Q.S.Z_BLOCK_ELBOW, "z_top": F.Z_TOP + Q.DZ,
                           "z_cap_top": F.Z_CAP_TOP + Q.DZ, "aim": R.AIM, "r": F.R_OUT}
    return bad, {"parts": [n for n, _ in parts], "threads": threads, "marks": marks, **groups, "hose_points": [tuple(map(float, p)) for p in pts]}, r


def main():
    F.report()
    bad, info, r = build(HERE / "rear strut")
    print(f"hose bends at {r:.0f} mm radius (minimum {Q.S.HOSE8_MIN_BEND:.0f}); bottle's port {PORT_RISE:.0f} above the eye cap's; "
          f"charging valve's top {F.Z_CAP_TOP + Q.DZ + 34.9 - R.Z_EYE:.0f} above the eye")
    path = HERE / "layout.json"
    out = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    out["rear strut"] = info
    out["rear"] = {"RIDE_BAR": R.RIDE_BAR, "LIFT": R.LIFT, "RIDE": R.RIDE, "CLOSED": R.CLOSED, "OPEN": R.OPEN, "BUMP": R.BUMP, "DROOP": R.DROOP,
                   "Z_EYE": R.Z_EYE, "Z_PORT": R.ZP, "AIM": R.AIM, "BOTTLE_X": Q.BX, "BOTTLE_Y": Q.BY, "Z_BOTTLE_FOOT": Q.Z_FOOT,
                   "Z_BOTTLE_CAP_TOP": F.Z_CAP_TOP + Q.DZ}
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
