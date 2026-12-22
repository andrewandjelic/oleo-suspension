"""Oleo-pneumatic strut for the front of a Defender 90, version 8: version 7 with the audit's faults put right.

    python oleo_suspension/v8/oleo_strut_v8.py

The strut is version 6's and 7's (rod, body, seals, mounts), and the gas is still in a bottle on the top stud. What
changed is inside the bottle:

  floating piston   between the oil and the gas (v7 had none), so the bottle can lean and the oil cannot foam. 3.000 in
                    bore, one AS568-232 O-ring, one PTFE wear band, a bleed screw in its middle to let the air out
  base valve        a second Fox 2.0 piston with Fox shims, the way Fox does it in its own reservoirs, in place of v7's
                    disc springs and check ring. Five compression shims on top open gradually (the pressure limit), one
                    light shim underneath is the free return, and a hole down its bolt is the always-open bleed
  strut piston      three 0.070 in jets, not two (softer on small bumps)

The coil, mounts, stem and turret are as in v7, whose generator (and through it v6, v5, v4 and v1) this file loads.
Z = 0 is the tip of the lower mounting stem; the strut stands on the Z axis, rod up, at ride height.
"""
import importlib.util
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if (p / "partlib").is_dir())))
from build123d import *  # noqa: E402,F401,F403
from partlib import export, fasteners, features, fittings, hardware  # noqa: E402

# ----------------------------- PARAMETERS (mm) -----------------------------
GAS_RIDE_CC = 230.0         # gas with the car standing: as v6 and v7
STRUT_JETS = 3              # 0.070 in jets in the strut's own piston (v6, v7: 2)
BOLT_BORE = 5.6             # the bleed: a hole down the base valve's bolt (24.6 mm2)
BASE_SHIMS = [40.64, 40.64, 36.2, 34.29, 27.94]    # base valve compression shims, largest against the piston
BASE_SHIM_T = 0.381         # 0.015 in each (sim/v8_shims.py)
RETURN_SHIM, RETURN_SHIM_T = 36.2, 0.152           # one 0.006 in shim over the return ports
BOLT, BOLT_L = "1/2-20", 31.75                     # base valve bolt, 1-1/4 in under the head, and its jam nut
HEAD_GAP = 1.5              # bolt head above the oil space's floor
BOTTLE_ID = 76.2            # 3.000 in
BOTTLE_WALL = 5.9           # 6061-T6
BOTTLE_FLAT_AF = 80.0       # two spanner flats on the bottle's foot and cap
RECESS_D = 43.5             # oil space under the base valve: leaves a 1.55 mm shoulder that the valve's rim sits on
RING = "HO-200"             # Rotor Clip ring that holds the base valve down
SPACER_T, SPACER_ID = 3.0, 43.4    # steel spacer between the ring and the valve's rim
ORING = "232"               # floating piston and cap
FP_L, FP_CLEAR = 30.0, 0.30        # floating piston: length, clearance on diameter
FP_CUP_D, FP_CUP_DEPTH = 58.0, 20.0    # hollow on the gas side
FP_BAND_W, FP_BAND_T = 9.525, 3.175    # wear band stock 3/8 x 1/8 in, as v6's piston accumulator
FP_RESERVE = 4.5            # floating piston to the valve's nut at full droop, warm; cold oil takes 2.9 of it
BLEED_SCREW, BLEED_SCREW_L = "M6", 10.0
CAP_THREAD_D, CAP_PITCH, CAP_THREAD_L = 80.0, 2.0, 12.0
CAP_PILOT_L, CAP_FLANGE_T = 9.0, 8.0
CAP_HOLLOW_D, CAP_HOLLOW = 60.0, 10.0  # hollow under the cap: more gas, less weight
# ---------------------------------------------------------------------------


def _spec(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


W = _spec("oleo_v7_for_v8", HERE.parent / "v7" / "oleo_strut_v7.py")
S, V, G, PIN = W.S, W.V, W.G, W.PIN
turned, thread = G.turned, G.thread
S.BLEED_N = STRUT_JETS
KEEPER, OR, BU = hardware.internal_ring(RING), hardware.o_ring(ORING), hardware.unified(BOLT)
ROD_MM2 = math.pi / 4 * V.ROD_OD ** 2
AREA = math.pi / 4 * BOTTLE_ID ** 2
CUP_CC = math.pi / 4 * FP_CUP_D ** 2 * FP_CUP_DEPTH / 1000.0
HOLLOW_CC = math.pi / 4 * CAP_HOLLOW_D ** 2 * CAP_HOLLOW / 1000.0
R_OUT = BOTTLE_ID / 2 + BOTTLE_WALL

# ---- heights that do not depend on the travel ----
Z0, Z_SP, Z_TIP, Z_REC0 = W.Z0, W.Z_SP, W.Z_TIP, W.Z_REC0     # foot, end of thread, stem tip, floor of the oil space: v7's
Z_VAL = Z_REC0 + HEAD_GAP + BU.head_k + V.SHIM_STACK_T        # underside of the base valve's piston = the shoulder
Z_VAL1 = Z_VAL + V.PISTON_T
Z_RING = Z_VAL1 + SPACER_T
Z_FLOOR_B = Z_RING + KEEPER.groove_w + 3.0                    # the bottle's own floor
Z_BOLT_END = Z_VAL - V.SHIM_STACK_T + BOLT_L                  # the highest thing standing on the floor


def set_droop(droop, bump):
    """Size the bottle for a strut's travel (the rear's differs) and place the floating piston for ride height."""
    g = globals()
    left = CUP_CC + HOLLOW_CC
    g["GAS_DROOP_CC"] = GAS_RIDE_CC + ROD_MM2 * droop / 1000.0
    g["GAS_BUMP_CC"] = GAS_RIDE_CC - ROD_MM2 * bump / 1000.0
    rim = lambda cc: (cc - left) * 1000.0 / AREA            # noqa: E731  piston's rim to the cap's face
    g["Z_FP_LOW"] = Z_BOLT_END + FP_RESERVE                 # its crown at full droop
    g["Z_CEIL"] = math.ceil((Z_FP_LOW + FP_L + rim(GAS_DROOP_CC)) * 2) / 2
    g["Z_FP"] = Z_CEIL - rim(GAS_RIDE_CC) - FP_L            # its crown at ride height
    g["FP_TO_CAP"] = rim(GAS_BUMP_CC)
    g["FP_STROKE"] = rim(GAS_DROOP_CC) - rim(GAS_BUMP_CC)
    g["Z_TOP"] = Z_CEIL + CAP_PILOT_L + CAP_THREAD_L
    g["Z_CAP_TOP"] = Z_TOP + CAP_FLANGE_T
    if FP_TO_CAP < 8.0:
        raise RuntimeError("floating piston comes too near the cap at full bump")


set_droop(V.OPEN - V.RIDE_LENGTH, V.BUMP_TRAVEL)


# ------------------------------------------------------------------ bottle
def inside_profile():
    """The bottle's inside from the rim down to the floor of the oil space, as outline points."""
    rk, rg, rv = KEEPER.housing_d / 2, KEEPER.groove_d / 2, V.BORE / 2
    zt = Z_TOP - CAP_THREAD_L
    return [(CAP_THREAD_D / 2, Z_TOP, 0.5), (CAP_THREAD_D / 2, zt), (BOTTLE_ID / 2, zt, 1.2), (BOTTLE_ID / 2, Z_FLOOR_B, 2.0, "r"),
            (rk, Z_FLOOR_B, 0.5), (rk, Z_RING + KEEPER.groove_w), (rg, Z_RING + KEEPER.groove_w), (rg, Z_RING), (rk, Z_RING),
            (rk, Z_VAL1 - 0.3), (rv, Z_VAL1 - 0.3), (rv, Z_VAL), (RECESS_D / 2, Z_VAL), (RECESS_D / 2, Z_REC0, 1.0, "r")]


def bottle():
    """Bottle and floor in one piece, screwed onto the top stem against the top nut."""
    zg0, zg1, dg = W._spigot_gland()
    rs = W.SPIGOT_D / 2
    body = turned([(PIN.d / 2, Z0), (R_OUT, Z0, 2.5), (R_OUT, Z_TOP, 1.0)] + inside_profile()
                  + [(rs, Z_REC0), (rs, zg1), (dg / 2, zg1), (dg / 2, zg0), (rs, zg0), (rs, Z_SP), (PIN.d / 2, Z_SP)])
    body -= G.flats(BOTTLE_FLAT_AF, Z0 - 1, Z0 + 14)
    thread("gas bottle", PIN.d, PIN.pitch, Z0 + 0.5, Z_SP - 0.5, internal=True)
    bottle_marks()
    return body


def bottle_marks():
    thread("gas bottle", CAP_THREAD_D, CAP_PITCH, Z_TOP - CAP_THREAD_L + 0.5, Z_TOP - 0.5, internal=True)
    G.MARKS["gas bottle"] = {"r": R_OUT, "z0": Z0, "z1": Z_TOP, "z_floor": Z_FLOOR_B, "z_ceiling": Z_CEIL, "z_plate": Z_VAL}


# ------------------------------------------------------------------ base valve
def base_valve():
    """Fox 2.0 piston, shims and bolt, sat on the bottle's shoulder and held down by the spacer and the ring."""
    up = Z_VAL - (V.Z_ROD - V.STEM_COLLAR_T - V.SHIM_STACK_T - V.PISTON_T)       # G draws the strut's piston in place: move it here
    out = [("base valve piston", Pos(0, 0, up) * G.piston()), ("base valve band", Pos(0, 0, up) * G.wear_band())]
    old = G.SHIM_T
    G.SHIM_T = BASE_SHIM_T
    out += G.shims("base compression", Z_VAL1, True, BASE_SHIMS)
    G.SHIM_T = RETURN_SHIM_T
    out += G.shims("base return", Z_VAL, False, [RETURN_SHIM])
    G.SHIM_T = old
    bolt = Rot(180, 0, 0) * fasteners.inch_hex_bolt(BOLT, BOLT_L)
    z_head = Z_VAL - V.SHIM_STACK_T
    bolt = Pos(0, 0, z_head) * bolt - features.cyl_z(BOLT_BORE, z_head - 20, Z_BOLT_END + 1)
    z_nut = Z_VAL1 + V.SHIM_STACK_T
    out += [("base valve bolt", bolt), ("base valve nut", Pos(0, 0, z_nut) * fasteners.inch_hex_nut(BOLT, "jam")),
            ("base valve spacer", features.ring(KEEPER.housing_d - 0.1, SPACER_ID, Z_VAL1, Z_RING)),
            ("base valve retaining ring", fittings.retaining_ring_internal(RING, Z_RING))]
    thread("base valve bolt", BU.d, BU.pitch, z_nut, Z_BOLT_END - 0.3)
    G.MARKS["bottle valve"] = {"z_plate": Z_VAL, "z_top": Z_BOLT_END, "jet_d": BOLT_BORE}
    return out


# ------------------------------------------------------------------ floating piston
def floating_piston():
    """Hollow side to the gas (up), flat crown to the oil. Drawn with its crown at 0, then put at ride height."""
    d, gd, bd = BOTTLE_ID - FP_CLEAR, BOTTLE_ID - 2 * OR.depth_dynamic, BOTTLE_ID - 2 * FP_BAND_T - 0.05
    z_band, z_seal = 6.0, FP_L - 5.0 - OR.groove_w           # band by the oil, seal by the gas
    m = hardware.metric(BLEED_SCREW)
    crown = FP_L - FP_CUP_DEPTH
    body = turned([(m.d / 2 + 0.05, 0), (d / 2, 0, 0.8), (d / 2, z_band), (bd / 2, z_band), (bd / 2, z_band + FP_BAND_W + 0.1), (d / 2, z_band + FP_BAND_W + 0.1),
                   (d / 2, z_seal), (gd / 2, z_seal), (gd / 2, z_seal + OR.groove_w), (d / 2, z_seal + OR.groove_w), (d / 2, FP_L, 0.8),
                   (FP_CUP_D / 2, FP_L, 0.5), (FP_CUP_D / 2, crown, 2.0, "r"), (m.d / 2 + 0.05, crown)])
    band = features.ring(BOTTLE_ID - 0.02, bd + 0.02, z_band + 0.05, z_band + 0.05 + FP_BAND_W)
    band -= Rot(0, 0, 40) * features.box_at(0, BOTTLE_ID, -0.8, 0.8, z_band - 1, z_band + FP_BAND_W + 1)
    washer = features.ring(11.0, m.d + 0.3, crown, crown + 1.0)
    at = Pos(0, 0, Z_FP)
    thread("floating piston", m.d, m.pitch, Z_FP + 0.5, Z_FP + crown - 0.5, internal=True)
    G.MARKS["floating piston"] = {"z0": Z_FP, "z1": Z_FP + FP_L, "z_low": Z_FP_LOW, "stroke": FP_STROKE}
    return [("floating piston", at * body), ("floating piston o-ring", at * fittings.o_ring_fitted(ORING, gd, BOTTLE_ID, z_seal + OR.groove_w / 2)),
            ("floating piston band", at * band.solids()[0]), ("floating piston bleed washer", at * washer),
            ("floating piston bleed screw", at * (Pos(0, 0, crown + 1.0) * fasteners.socket_head_screw(BLEED_SCREW, BLEED_SCREW_L)))]


# ------------------------------------------------------------------ cap
def cap_parts():
    gd, z_gl, zt = BOTTLE_ID - 2 * OR.depth_static, Z_CEIL + 2.2, Z_TOP - CAP_THREAD_L
    rp = BOTTLE_ID / 2 - 0.05
    body = turned([(0, Z_CEIL + CAP_HOLLOW), (CAP_HOLLOW_D / 2, Z_CEIL + CAP_HOLLOW, 2.0, "r"), (CAP_HOLLOW_D / 2, Z_CEIL, 0.5), (rp, Z_CEIL, 0.8),
                   (rp, z_gl), (gd / 2, z_gl), (gd / 2, z_gl + OR.groove_w), (rp, z_gl + OR.groove_w), (rp, zt + 1.3), (CAP_THREAD_D / 2, zt + 1.3, 1.0),
                   (CAP_THREAD_D / 2, Z_TOP), (R_OUT, Z_TOP), (R_OUT, Z_CAP_TOP, 1.5), (0, Z_CAP_TOP)])
    body -= G.flats(BOTTLE_FLAT_AF, Z_TOP + 1.0, Z_CAP_TOP + 1)
    body -= features.cyl_z(12.7, Z_CAP_TOP - 12.5, Z_CAP_TOP + 1) + features.cyl_z(4.0, Z_CEIL - 1, Z_CAP_TOP - 12.0)
    thread("bottle cap", CAP_THREAD_D, CAP_PITCH, zt + 2.0, Z_TOP - 0.5)
    thread("bottle cap", 12.7, 25.4 / 20, Z_CAP_TOP - 12.0, Z_CAP_TOP - 0.5, internal=True)
    return [("bottle cap", body), ("bottle cap o-ring", fittings.o_ring_fitted(ORING, gd, BOTTLE_ID, z_gl + OR.groove_w / 2)),
            ("charging valve", G.fill_valve(Z_CAP_TOP))]


def inside_parts():
    return base_valve() + floating_piston() + cap_parts()


# ------------------------------------------------------------------ build
def save_all(parts, folder):
    keep = {n for n, _ in parts}
    if len(keep) != len(parts):
        raise RuntimeError("two parts share a name")
    for old in sorted(pathlib.Path(folder).glob("*.stl")):       # parts this generator no longer makes
        if old.stem not in keep:
            print("removing", old.name)
            old.unlink()
            step = old.parent / "step" / (old.stem + ".step")
            if step.exists():
                step.unlink()
    for name, shape in parts:
        export.build(name, lambda s=shape: s, folder)
    return export.check(folder)


def build(folder):
    G.THREADS.clear()
    G.MARKS.clear()
    rg, bg = W.rod_group(), S.body_group()
    bottle_parts = [("gas bottle", bottle()), ("spigot o-ring", W.spigot_o_ring())] + inside_parts()
    G.GROUPS["rod_group"] = [n for n, _ in rg] + [n for n, _ in bottle_parts]
    G.GROUPS["body_group"] = [n for n, _ in bg]
    parts = rg + bg + bottle_parts
    parts += G.mount_stack("lower", V.Z_LOW_SHOULDER, V.AXLE_PLATE_T, up=False)
    parts += G.mount_stack("upper", V.Z_UP_SHOULDER, V.TURRET_PLATE_T, up=True)
    parts += [("front turret", V.turret()), ("turret securing ring", G.securing_ring()), ("chassis spring seat", V.chassis_seat()),
              ("coil spring", V.spring()), ("axle shock bracket", V.axle_bracket()), ("axle spring seat", V.axle_spring_seat())]
    nut = fasteners.hex_nut(V.STUD.name)
    for i, (x, y) in enumerate(V.STUDS_XY, 1):
        parts.append((f"turret nut {i}", Pos(x, y, V.Z_TURRET + V.TURRET_RING_T) * nut))
    rows, bad = save_all(parts, folder)
    return rows, bad, [n for n, _ in parts]


def report():
    print(f"gas: {GAS_RIDE_CC:.0f} cc standing, {GAS_BUMP_CC:.0f} at full bump, {GAS_DROOP_CC:.0f} at full droop; floating piston moves {FP_STROKE:.0f} mm "
          f"({ROD_MM2 / AREA:.2f} of the wheel's), {Z_FP_LOW - Z_BOLT_END:.1f} clear of the valve at full droop, {FP_TO_CAP:.1f} from the cap at full bump")
    p = lambda bar, ro, ri: bar * 0.1 * (ro ** 2 + ri ** 2) / (ro ** 2 - ri ** 2)      # noqa: E731
    print(f"bottle: {2 * R_OUT:.0f} across, {Z_CAP_TOP - Z0:.0f} tall, {Z_CAP_TOP - Z0 + 34.9:.0f} with the charging valve; "
          f"wall {p(150, R_OUT, BOTTLE_ID / 2):.0f} MPa at 150 bar, {p(225, R_OUT, BOTTLE_ID / 2):.0f} at the 225 bar test")


def main():
    report()
    print(f"its top stands {Z_CAP_TOP + 34.9 - V.Z_TURRET - V.TURRET_H:.0f} above the turret's top")
    rows, bad, names = build(HERE / "front strut")
    front = G.layout(names)
    front.update(G.GROUPS, RIDE_BAR=S.RIDE_BAR, LIFT=S.LIFT, GAS_RIDE_CC=GAS_RIDE_CC, STUD_HOLE=W.STUD_HOLE, BOTTLE_ID=BOTTLE_ID, BOTTLE_OD=2 * R_OUT,
                 Z_BOTTLE=Z0, Z_BOTTLE_TOP=Z_TOP, Z_CAP_TOP=Z_CAP_TOP, Z_PLATE=Z_VAL, Z_FLOOR_B=Z_FLOOR_B, Z_CEIL=Z_CEIL, JET_D=BOLT_BORE, Z_FP=Z_FP)
    path = HERE / "layout.json"
    out = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    out.update({"front strut": {"parts": names, "threads": list(G.THREADS), "marks": dict(G.MARKS)}, "front": front})
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
