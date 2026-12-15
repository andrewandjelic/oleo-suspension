"""Oleo strut v7, rear corner of the 90: version 6's rear strut, with its hose going straight to the v7 gas bottle.

    python oleo_suspension/v7/oleo_rear_v7.py

The v7 front carries its gas in a bottle screwed onto the top stud. The rear strut hangs body up from an eye, so
there is no stud to carry one; but there is room round the rear for a bottle on a hose. So the rear keeps v6's
strut, eye cap and 1/2 in hose, and the hose goes to the same bottle the front has, standing upright on a
bracket, with its valve in its floor. What it loses against v6's rear: the valve block, its three cartridges, the
second hose and the accumulator.

  strut, eye cap, hose     version 6's rear, unchanged (drawn by v6's own rear generator)
  gas bottle               the front's, with a foot in place of the stud's thread: a side port (SAE-8) for the
                           hose, and three tapped holes underneath that bolt it to its bracket
  valve, cap, charging     the front's
  bracket                  a stand-in plate and leg: where it fixes to the car is not chosen

The bottle must stand upright, port at the bottom, so the gas stays at its top: there is no separator. It does
not have to be higher than the strut. Z = 0 is the floor the strut stands on, as in v6's rear.
"""
import importlib.util
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if (p / "partlib").is_dir())))
from build123d import *  # noqa: E402,F401,F403
from partlib import export, fasteners, features  # noqa: E402

# ----------------------------- PARAMETERS (mm) -----------------------------
PORT_UP = 16.0              # bottle's side port above the foot's underside
PORT_DEPTH = 14.5           # SAE-8 port: full thread (J1926-1 asks 14.3)
PORT_DRILL = 10.0           # drilling from the port to the middle, and up into the oil space
SPOT_D = 27.0               # spot face for the adapter's 7/8 in hexagon
FOOT_SCREW = "M8"           # three screws up through the bracket into the foot
FOOT_SCREW_R = 32.0         # their circle
FOOT_SCREW_L = 16.0
FOOT_THREAD_L = 12.0        # depth of the tapped holes
PLATE_T = 6.0               # bracket plate under the foot
PLATE_X0, PLATE_X1, PLATE_Y = -30.0, 60.0, 50.0   # its extent in the bottle's own frame (the port faces -X)
LEG_H = 80.0                # the bracket's leg, down from the plate on the side away from the strut
# Terrafirma TF512 lowered rear top mount (his), drawn from the maker's one product photo: sizes scaled from it on a
# 45 mm boss, so all estimates. Plate in the plane across the pin; z is up from the pin, y across.
TF_PLATE_T = 8.0
TF_EDGE_Z, TF_SIDE_Z, TF_TIP_Z = -56.0, -26.0, 68.0     # straight edge (bolt holes), where the sides start to taper, the tip
TF_HALF_W = 40.0
TF_HOLE_D = 11.0
TF_HOLES = ((-29.0, -45.0), (29.0, -45.0), (-29.0, -32.0), (29.0, -32.0), (0.0, 56.0))   # two pairs by the edge, one at the tip
TF_BOSS_D, TF_BOSS_L = 36.0, 6.0                         # welded collar (photo: bigger; held under the eye cap's band), then the shoulder
EXTRA_H = 15.0              # the rear bottle is this much taller than the front's: the rear droops 119 mm, not 106
# ---------------------------------------------------------------------------


def _spec(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


R = _spec("oleo_rear_v6_for_v7", HERE.parent / "v6" / "oleo_rear_v6.py")      # v6's rear strut and hose (load first:
B = _spec("oleo_front_v7_for_rear", HERE / "oleo_strut_v7.py")               # it claims the module names v6 uses)
for _name in ("Z_CEIL", "Z_TOP", "Z_CAP_TOP"):                              # the taller rear bottle: the front's
    setattr(B, _name, getattr(B, _name) + EXTRA_H)                            # functions read these when they draw
B.BOTTLE_CC += math.pi / 4 * B.BOTTLE_ID ** 2 * EXTRA_H / 1000.0
S, G = R.S, R.G                     # v6 (rear sizes) and its drawing functions: the strut's parts and threads
BG = B.G                            # the front v7's own copy: the bottle's parts and threads

R_OUT = B.R_OUT
SPOT_RB = math.sqrt(R_OUT ** 2 - (SPOT_D / 2) ** 2)          # the bottle's spot face, from its axis
Z_PORT_LOCAL = B.Z0 + PORT_UP                                # in the front bottle's frame
U = R.U
# The bottle's hose end lands where v6's block hose end did, so the hose runs exactly as v6's rear hose.
BACK_V6 = S.ELBOW_REACH - 14.0 + 18.0 + S.FERRULE8_L - 6.0
BACK_B = SPOT_RB + 6.0 + 18.0 + S.FERRULE8_L - 6.0
D_BOTTLE = math.hypot(S.XB, S.YB) - BACK_V6 + BACK_B
BX, BY = U[0] * D_BOTTLE, U[1] * D_BOTTLE
DZ = S.Z_BLOCK_ELBOW - Z_PORT_LOCAL                           # front bottle frame -> here
Z_FOOT = B.Z0 + DZ


def place(shape):
    """A part drawn in the front bottle's frame (port facing -X), stood where the rear's bottle goes."""
    return Pos(BX, BY, DZ) * (Rot(0, 0, R.AIM) * shape)


def _foot_xy():
    return [(FOOT_SCREW_R * math.cos(math.radians(a)), FOOT_SCREW_R * math.sin(math.radians(a))) for a in (0.0, 120.0, 240.0)]


# ------------------------------------------------------------------ the bottle with a foot
def bottle():
    """The front's bottle with a solid foot: an SAE-8 port in its side, drilled to the middle and up into the oil
    space under the valve plate, and three tapped holes underneath for the bracket."""
    k = B.KEEPER
    rk, rg = k.housing_d / 2, k.groove_d / 2
    z_thread = B.Z_TOP - B.CAP_THREAD_L
    body = G.turned([
        (0, B.Z0), (R_OUT, B.Z0, 2.0), (R_OUT, B.Z_TOP, 1.0),
        (B.CAP_THREAD_D / 2, B.Z_TOP, 0.5), (B.CAP_THREAD_D / 2, z_thread), (B.BOTTLE_ID / 2, z_thread),
        (B.BOTTLE_ID / 2, B.Z_FLOOR_B, 2.0, "r"), (rk, B.Z_FLOOR_B, 0.5),
        (rk, B.Z_RING + k.groove_w), (rg, B.Z_RING + k.groove_w), (rg, B.Z_RING), (rk, B.Z_RING),
        (rk, B.Z_PLATE), (B.RECESS_D / 2, B.Z_PLATE), (B.RECESS_D / 2, B.Z_REC0, 1.0, "r"), (0, B.Z_REC0)])
    z = Z_PORT_LOCAL
    cut = features.cyl_x(SPOT_D, SPOT_RB, R_OUT + 5, z=z)                         # spot face
    cut += features.cyl_x(G.JIC8, SPOT_RB - PORT_DEPTH, SPOT_RB + 1, z=z)         # 3/4-16 port
    cut += features.cyl_x(20.6, SPOT_RB - 2.4, SPOT_RB + 1, z=z)                  # its O-ring seat
    cut += features.cyl_x(PORT_DRILL, 0, SPOT_RB - PORT_DEPTH + 1, z=z)           # on to the middle
    body -= Rot(0, 0, 180) * cut
    body -= features.cyl_z(PORT_DRILL, z - PORT_DRILL / 2, B.Z_REC0 + 1)          # and up into the oil space
    tap = hardware_tap_d()
    for x, y in _foot_xy():
        body -= features.cyl_z(tap, B.Z0 - 1, B.Z0 + FOOT_THREAD_L, x, y)
    solids = body.solids()
    if len(solids) != 1:
        raise RuntimeError("bottle is not one piece")
    if B.Z_REC0 - (z + G.JIC8 / 2) < 5.0 or z - G.JIC8 / 2 - B.Z0 < 5.0:
        raise RuntimeError("port too close to the foot's underside or the oil space")
    BG.thread("gas bottle", B.CAP_THREAD_D, B.CAP_PITCH, z_thread + 0.5, B.Z_TOP - 0.5, internal=True)
    return solids[0]


def hardware_tap_d():
    from partlib import hardware
    m = hardware.metric(FOOT_SCREW)
    return m.d - m.pitch                                 # tapping drill


def port_parts():
    """Straight steel adapter in the bottle's port and the hose's swivel end on it, facing the strut."""
    z = Z_PORT_LOCAL
    adapter = Pos(-SPOT_RB, 0, z) * (Rot(0, 0, 180) * S._adapter(G.JIC8, PORT_DRILL))
    end = Pos(-SPOT_RB - 6.0, 0, z) * (Rot(0, 0, 180) * S._swivel8())
    return [("bottle port adapter", adapter), ("bottle hose end", end)]


def bracket():
    """Stand-in bracket: a plate under the foot and a leg down on the side away from the strut."""
    z0 = B.Z0
    plate = features.box_at(PLATE_X0, PLATE_X1, -PLATE_Y, PLATE_Y, z0 - PLATE_T, z0)
    plate += features.box_at(PLATE_X1 - PLATE_T, PLATE_X1, -PLATE_Y, PLATE_Y, z0 - PLATE_T - LEG_H, z0 - PLATE_T + 0.01)
    clear = hardware_clear_d()
    for x, y in _foot_xy():
        plate -= features.cyl_z(clear, z0 - PLATE_T - 1, z0 + 1, x, y)
    out = [("bottle bracket", plate)]
    screw = fasteners.socket_head_screw(FOOT_SCREW, FOOT_SCREW_L)
    for i, (x, y) in enumerate(_foot_xy(), 1):
        out.append((f"bottle screw {i}", Pos(x, y, z0 - PLATE_T) * (Rot(180, 0, 0) * screw)))
    return out


def hardware_clear_d():
    from partlib import hardware
    return hardware.metric(FOOT_SCREW).d + 1.0


def bottle_parts():
    """Every part of the bottle in the front bottle's frame, with the threads they note."""
    parts = [("gas bottle", bottle()), ("valve plate", B.valve_plate())] + B.valve_parts()
    parts += [("bottle cap", B.cap()), ("bottle cap o-ring", B.cap_o_ring()), ("charging valve", BG.fill_valve(B.Z_CAP_TOP))]
    parts += port_parts() + bracket()
    for x, y in _foot_xy():
        BG.thread("gas bottle", hardware_tap_d() + 1.25, 1.25, B.Z0 + 0.5, B.Z0 + FOOT_THREAD_L - 0.5, x=x, y=y, internal=True)
    return parts


# ------------------------------------------------------------------ his top mount
def tf512():
    """Terrafirma TF512 pattern rear top mount in v1's frame (pin along X, eye at R1.Z_EYE): a zinc plated plate
    with a collar welded on and the pin through it (the weld is drawn in the renders)."""
    r1 = R.R1
    x0 = -r1.EYE_W / 2                                   # the eye's inner face
    xp0, xp1 = x0 - 11.0 - TF_PLATE_T, x0 - 11.0           # the plate, where v1's stand-in was
    ze = r1.Z_EYE
    tip_r = 12.0
    pts = [(-TF_HALF_W, TF_EDGE_Z), (TF_HALF_W, TF_EDGE_Z), (TF_HALF_W, TF_SIDE_Z), (tip_r * 0.9, TF_TIP_Z - tip_r * 0.4),
           (-tip_r * 0.9, TF_TIP_Z - tip_r * 0.4), (-TF_HALF_W, TF_SIDE_Z)]
    with BuildPart() as bp:
        with BuildSketch(Plane.YZ.offset(xp0)):
            with Locations((0, ze)):
                Polygon(*pts, align=None)
                with Locations((0, TF_TIP_Z - tip_r)):
                    Circle(tip_r)
        extrude(amount=TF_PLATE_T)
    plate = bp.part
    for y, z in TF_HOLES:
        plate -= features.cyl_x(TF_HOLE_D, xp0 - 1, xp1 + 1, y=y, z=ze + z)
    body = plate + features.cyl_x(TF_BOSS_D, xp1 - 0.01, xp1 + TF_BOSS_L, z=ze)            # collar
    body += features.cyl_x(30.0, xp1 + TF_BOSS_L - 0.01, x0, z=ze)                         # shoulder
    body += features.cyl_x(r1.EYE_PIN_D, xp0 + 1, r1.EYE_W / 2, z=ze)                    # pin
    body += features.cyl_x(r1.PIN_NUT.d, r1.EYE_W / 2 - 0.5, r1.EYE_W / 2 + 17, z=ze)    # threaded end
    solids = body.solids()
    if len(solids) != 1:
        raise RuntimeError("top mount is not one piece")
    return solids[0]


def car_parts():
    """v6's rear car parts with his own top mount in place of v1's stand-in."""
    turn = Pos(0, 0, R.Z_BASE) * Rot(0, 0, -90)
    return [(n, turn * tf512() if n == "top mount" else s) for n, s in R.car_parts()]


# ------------------------------------------------------------------ build
def strut_parts():
    """v6's rear strut, its mounts and its hose, as v6's rear generator draws them, with the hose aimed at the bottle."""
    rg = R.rod_group()
    R._turn_threads(0, R.C_ROD)
    n = len(G.THREADS)
    bg = R.body_group()
    for key in list(G.MARKS):
        if key == "bypass grooves":
            del G.MARKS[key]
        elif "z" in G.MARKS[key]:
            G.MARKS[key] = dict(G.MARKS[key], z=R.C_BODY - G.MARKS[key]["z"], turned_over=True)
    R._turn_threads(n, R.C_BODY)
    parts = [(nm, R.turned_over(s, R.C_ROD)) for nm, s in rg] + [(nm, R.turned_over(s, R.C_BODY)) for nm, s in bg]
    parts.append(("eye cap", R.eye_cap()))
    groups = {"rod_group": [nm for nm, _ in rg], "body_group": [nm for nm, _ in bg] + ["eye cap"]}
    parts += G.mount_stack("lower", R.Z_SHOULDER, R.V.AXLE_PLATE_T, up=False)
    xs = R.SPOT_R + 6.0 + 18.0 + S.FERRULE8_L - 6.0
    p0 = (U[0] * xs, U[1] * xs, R.ZP)
    p1 = (BX - U[0] * BACK_B, BY - U[1] * BACK_B, S.Z_BLOCK_ELBOW)
    pts, r = features.hose_s_bend(p0, p1, (U[0], U[1], 0), 6.0 + S.HOSE8_OD)
    if r < S.HOSE8_MIN_BEND:
        raise RuntimeError("hose bent tighter than its minimum")
    parts += [("cap port adapter", R.cap_adapter()), ("cap hose end", R.cap_hose_end()),
              ("hose", features.hose(pts, S.HOSE8_OD, S.HOSE8_ID, straight_ends=True))]
    parts += car_parts()
    return parts, groups, pts, r


def build(folder):
    G.THREADS.clear(), G.MARKS.clear(), BG.THREADS.clear(), BG.MARKS.clear()
    parts, groups, pts, r = strut_parts()
    local = bottle_parts()
    parts += [(n, place(s)) for n, s in local]
    groups["bottle_group"] = [n for n, _ in local]
    a = math.radians(R.AIM)
    threads = list(G.THREADS)
    for t in BG.THREADS:                        # the bottle's thread zones, moved with it
        x, y = t["x"], t["y"]
        threads.append(dict(t, x=round(BX + x * math.cos(a) - y * math.sin(a), 3), y=round(BY + x * math.sin(a) + y * math.cos(a), 3),
                            z0=round(t["z0"] + DZ, 3), z1=round(t["z1"] + DZ, 3)))
    low = min(shape.bounding_box().min.Z for _, shape in parts)
    if low < -0.01:
        raise RuntimeError(f"something reaches {low:.1f} below the floor")
    keep = {n for n, _ in parts}
    for old in sorted(pathlib.Path(folder).glob("*.stl")):
        if old.stem not in keep:
            print("removing", old.name)
            old.unlink()
    for name, shape in parts:
        export.save(name, shape, folder)
    rows, bad = export.check(folder)
    marks = dict(G.MARKS)
    marks["gas bottle"] = {"x": BX, "y": BY, "z_foot": Z_FOOT, "z_port": S.Z_BLOCK_ELBOW, "z_top": B.Z_TOP + DZ,
                           "z_cap_top": B.Z_CAP_TOP + DZ, "aim": R.AIM, "r": R_OUT}
    info = {"parts": [n for n, _ in parts], "threads": threads, "marks": marks, **groups, "hose_points": [tuple(map(float, p)) for p in pts]}
    return bad, info, r


def main():
    print(f"rear strut (v6's): closed {R.CLOSED:.1f}  open {R.OPEN:.1f}  ride {R.RIDE:.1f}  bump {R.BUMP:.1f}  droop {R.DROOP:.1f}")
    droop_cc = B.GAS_RIDE_CC + math.pi / 4 * R.V.ROD_OD ** 2 * R.DROOP / 1000.0
    print(f"gas: {B.GAS_RIDE_CC:.0f} cc standing, {droop_cc:.0f} at full droop; bottle holds {B.BOTTLE_CC:.0f} cc above its plate")
    print(f"bottle: centre {D_BOTTLE:.0f} from the strut's axis, foot at {Z_FOOT:.0f}, cap top at {B.Z_CAP_TOP + DZ:.0f}, "
          f"charging valve top about {B.Z_CAP_TOP + DZ + 34.9:.0f} (the eye's centre is at {R.Z_EYE:.0f})")
    bad, info, r = build(HERE / "rear strut")
    print(f"hose bends at {r:.0f} mm radius (minimum {S.HOSE8_MIN_BEND:.0f})")
    layout = json.loads((HERE / "layout.json").read_text(encoding="utf-8")) if (HERE / "layout.json").exists() else {}
    layout["rear strut"] = info
    layout["rear"] = {"RIDE_BAR": R.RIDE_BAR, "LIFT": R.LIFT, "RIDE": R.RIDE, "CLOSED": R.CLOSED, "OPEN": R.OPEN, "BUMP": R.BUMP,
                      "DROOP": R.DROOP, "Z_EYE": R.Z_EYE, "Z_PORT": R.ZP, "AIM": R.AIM, "BOTTLE_X": BX, "BOTTLE_Y": BY,
                      "Z_BOTTLE_FOOT": Z_FOOT, "Z_BOTTLE_CAP_TOP": B.Z_CAP_TOP + DZ}
    (HERE / "layout.json").write_text(json.dumps(layout, indent=1), encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
