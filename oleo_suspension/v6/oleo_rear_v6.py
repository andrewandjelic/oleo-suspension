"""Oleo strut v6, rear corner of the 90: the v6 front strut turned over, with the hose port in its eye cap.

The front strut (oleo_strut_v6.py) stands rod up: its oil goes up the hollow rod to a fitting above the turret.
The rear top mount is a pin on the chassis that an eye hangs on, so the rear strut hangs BODY up, the way a
remote-reservoir shock is fitted, and the hose leaves from the cap that carries the eye:

  eye cap       One 4140 part: the plug that closes the tube, a band with an SAE-8 O-ring port in its side, and
                the eye. The port opens straight into the bore on the piston's full side, where v6 wants the oil
                to join, with no hole up the rod. This is the only pressure part the front does not have.
  rod           The same Fox shaft, 15 mm shorter, closed at both ends: the piston stem is not drilled and the
                lower stem is solid, so the rod and the joint at the axle hold no oil.
  lower stem    The front's top stem without the flare or the bore: screws into the rod, M16 pin through the
                axle bracket in the same bushes.
  stroke        200 mm, 15 mm less than the front. Closed 358, open 558: the Bilstein on the car is
                348.0 / 557.5. The port band and the eye cost 47 mm of length that a pin mount does not.
  gas           18.5 bar with the car standing: the same 37 mm of lift as the front has at 15 bar, because the
                rear coil is stiffer (225 lb/in). 2 mm of height per bar, so a load is levelled by adding gas.
  hose          1/2 in, one size up on the front's, with -8 ends: the same hose and ends as the accumulator's
                line. The front is held to 3/8 in by the hole up its stem; the cap has no such limit.
  the rest      Seal head, seals, piston, jets, shims, bumpers, valve block, both accumulators: the front's
                parts and the front's functions. (The model runs the rear shims 20 % softer; a shim stack is
                not drawn to that detail.)

Assumed, not measured: the rear ride length (402 mm at standard height on the lowered top mounts), the eye and
its bush, where the block and the accumulator go on the car. See design-notes.md and sim/v6_rear_study.py.

The strut stands on the Z axis. The chassis pin runs along Y, the coil stands at -X, the valve block and the
accumulator are at +X on their panel exactly as the front generator draws them. Z = 0 is the floor those stand
on; the lower stem's tip is Z_BASE above it.

Run:  python oleo_suspension/v6/oleo_rear_v6.py
"""
import json
import math
import pathlib
import re
import sys
import types

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if (p / "partlib").is_dir())))
sys.path.insert(0, str(HERE))
from build123d import *  # noqa: E402,F401,F403
from partlib import export, fasteners, features, fittings  # noqa: E402

# ----------------------------- PARAMETERS (mm) -----------------------------
RIDE_BAR = 18.5             # gas pressure with the car standing at kerb weight (gauge). See sim/v6_rear_study.py
COIL_RATE = 225 * 0.17513   # N/mm: the 90's rear coil, NRC9448 / NRC9449 (red90.ca table of genuine springs)
STROKE = 200.0
RIDE_STD = 402.0            # eye centre to lower shoulder at standard height on the lowered top mounts (ASSUMED:
#                             mid-stroke of the stock shock, 452, less the mounts' 2 in). Measure it on the car.
PORT_UP = 15.5              # port centre above the tube's end: the adapter's hexagon clears the O-ring's shoulder
EYE_GAP = 5.0               # metal between the port's thread and the eye's bore
PORT_DEPTH = 14.5           # SAE-8 port: full thread (J1926-1 asks 14.3)
PORT_DRILL = 10.0           # drillings from the port to the bore
SPOT_D = 27.0               # spot face for the adapter's 7/8 in hexagon (25.6 across corners)
HOSE_DROP = 8.0             # the block's elbow sits this far below the cap's port: a slack S in a short, stiff hose
ELBOW_BODY = 22.0           # the -8 elbow's forged corner
# ---------------------------------------------------------------------------


def _load(name, path, edits=None):
    """Run a generator's source as a module called `name`, with some of its top-level sizes changed first."""
    src = pathlib.Path(path).read_text(encoding="utf-8")
    for key, value in (edits or {}).items():
        src, n = re.subn(rf"(?m)^{key} = [^#\n]*", f"{key} = {value}   ", src, count=1)
        if n != 1:
            raise RuntimeError(f"{key} not found in {path}")
    mod = types.ModuleType(name)
    mod.__file__ = str(path)
    sys.modules[name] = mod
    exec(compile(src, str(path), "exec"), mod.__dict__)
    return mod


# The front generator, with the rear's stroke, gas and coil. It is loaded under its own name, so that
# piston_accumulator.py (which imports it by name) sizes itself for the rear as well.
S = _load("oleo_strut_v6", HERE / "oleo_strut_v6.py", {"STROKE": STROKE, "RIDE_BAR": RIDE_BAR, "COIL_RATE": COIL_RATE})
V, G = S.V, S.G
LIFT = S.LIFT
RIDE = RIDE_STD + LIFT
# v1's rear corner holds the car round the strut (top mount, pin, coil, seats); it reads the front through `F`
sys.modules["oleo_front_corner"] = V
R1 = _load("oleo_v1_rear_v6", HERE.parent / "v1" / "oleo_rear_corner.py", {"RIDE_LENGTH": RIDE, "SPRING_RIDE_L": 330.0 + LIFT})

EYE_UP = PORT_UP + G.JIC8 / 2 + EYE_GAP + R1.EYE_BUSH_OD / 2      # tube's end to the eye's centre
CLOSED = V.CLOSED - V.CAP_FLANGE_T + EYE_UP                       # eye centre to lower shoulder, full bump
OPEN = CLOSED + STROKE
BUMP, DROOP = RIDE - CLOSED, OPEN - RIDE
V.RIDE_LENGTH, V.BUMP_TRAVEL = V.CLOSED + BUMP, BUMP              # so the piston accumulator sizes its travel for the rear
Z0F = V.Z_LOW_SHOULDER + V.CAP_FLANGE_T                           # the tube's closed end, in the front's frame
PLUG = V.Z_FLOOR - Z0F                                            # how far the cap's plug goes into the tube
# The block and accumulator stay where the front generator puts them; the strut is raised to suit their height.
Z_BASE = S.Z_BLOCK_ELBOW + HOSE_DROP - (V.Z_LOW_SHOULDER + RIDE - EYE_UP + PORT_UP)
Z_SHOULDER = V.Z_LOW_SHOULDER + Z_BASE                            # the lower stem's shoulder, on the axle's bushes
Z_EYE = Z_SHOULDER + RIDE
ZT = Z_EYE - EYE_UP                                               # the tube's top end
ZP = ZT + PORT_UP                                                 # the port's centre
Z_BAND = ZP + G.JIC8 / 2 + 2.0                                    # top of the cap's full-diameter band
C_ROD = Z_SHOULDER + V.Z_UP_SHOULDER                              # turn-over constants: a front height z becomes C - z
C_BODY = ZT + Z0F
SPOT_R = math.sqrt((V.BODY_OD / 2) ** 2 - (SPOT_D / 2) ** 2)      # the spot face's distance from the axis
AIM = S.AIM                                                       # the port faces the block's elbow along this line
U = (math.cos(math.radians(AIM)), math.sin(math.radians(AIM)))
ACCUMULATORS = {"ball": "rear strut", "piston": "rear strut piston accumulator"}


def turned_over(shape, c):
    """A part drawn in the front strut's place, turned upside down for the rear."""
    return Pos(0, 0, c) * Rot(180, 0, 0) * shape


def _turn_threads(start, c):
    """Thread zones noted since `start` were noted in the front's frame: turn them over too."""
    for t in G.THREADS[start:]:
        t["z0"], t["z1"] = round(c - t["z1"], 3), round(c - t["z0"], 3)


# ------------------------------------------------------------------ rod group (drawn as the front's, then turned over)
def lower_stem():
    """The rod's end fitting in steel: screws into the rod, flange against the bottom-out cushion, M16 pin through
    the axle bracket. Solid: no oil comes this way."""
    zf, zs, z_tip = V.Z_FLANGE, V.Z_UP_SHOULDER, S.Z_NECK
    rt, rf, rp = V.ROD_THREAD_D / 2, V.TOP_FLANGE_D / 2, S.PIN.d / 2
    body = G.turned([(0, zf - 12), (rt, zf - 12, 1.0), (rt, zf - 1.5), (rt - 1.0, zf - 1.5), (rt - 1.0, zf),
                     (rf, zf, G.EDGE), (rf, zs, G.EDGE), (rp, zs), (rp, z_tip, 1.2), (0, z_tip)])
    body -= G.flats(G.FLANGE_FLAT_AF, zf + 1.5, zs + 1)
    body -= G.flats(G.STEM_FLAT_AF, z_tip - G.STEM_FLAT_L, z_tip + 1)
    G.thread("lower stem", S.PIN.d, S.PIN.pitch, V.Z_NUT_SEAT - 5, z_tip - G.STEM_FLAT_L - 0.5)
    G.thread("lower stem", V.ROD_THREAD_D, 25.4 / 16, zf - 11, zf - 2)
    return body


def rod_group():
    """The front's rod group with a plain piston stem (v4's, not drilled) and the lower stem in place of the top stem."""
    z_post = V.Z_ROD - V.STEM_COLLAR_T
    parts = [("rod", S.rod()), ("piston stem", G.piston_stem())]
    parts += G.shims("compression", z_post - V.SHIM_STACK_T, True, V.SHIMS_COMP)
    parts += [("piston", S.piston()), ("piston wear band", G.wear_band())]
    parts += G.shims("rebound", z_post - V.SHIM_STACK_T - V.PISTON_T, False, V.SHIMS_REB)
    parts += [("piston nut", Pos(0, 0, V.Z_ROD - V.PISTON_STACK - V.POST_NUT.nut_m) * fasteners.hex_nut(V.POST_NUT.name)),
              ("bottom-out cushion", G.cushion()), ("lower stem", lower_stem())]
    return parts


# ------------------------------------------------------------------ body group
def body_group():
    """The front's body group without its end cap (drawn as the front's, then turned over)."""
    return ([("body tube", G.body_tube()), ("eye cap o-ring", G.torus(52.0, 2.0, Z0F + 1.0)), ("seal head", S.seal_head()),
             ("seal head o-ring", G.torus(V.BORE - 2.3, 2.3, V.Z_SEAL_HEAD + 4.25))] + S.seals() + S.topout())


def eye_cap():
    """Closes the tube's top end, carries the hose port and hangs the strut on the chassis pin. Drawn where it
    sits. From the bottom: the threaded plug in the tube, a full-diameter band whose lower face is the O-ring's
    shoulder, the SAE-8 port in the band's side with its spot face, and the eye. Two 10 mm drillings join the
    port to the bore."""
    ro = V.BODY_OD / 2
    body = G.turned([(0, ZT - PLUG), (25.0, ZT - PLUG, 0.8), (25.0, ZT), (ro, ZT, G.EDGE), (ro, Z_BAND, 1.5), (0, Z_BAND)])
    w, d = R1.EYE_W, R1.EYE_OD
    lug = features.cyl_y(d, -w / 2, w / 2, z=Z_EYE) + features.box_at(-d / 2, d / 2, -w / 2, w / 2, Z_BAND - 0.5, Z_EYE)
    # the bore is cut by a cylinder turned the way the bush's is, so the two meshes' facets line up
    body = body + lug - Pos(0, 0, Z_EYE) * Rot(0, 0, -90) * Rot(0, 90, 0) * features.cyl_z(R1.EYE_BUSH_OD, -w / 2 - 1, w / 2 + 1)
    cut = features.cyl_x(SPOT_D, SPOT_R, ro + 5, z=ZP)                                     # spot face
    cut += features.cyl_x(G.JIC8, SPOT_R - PORT_DEPTH, SPOT_R + 1, z=ZP)                  # 3/4-16 port
    cut += features.cyl_x(20.6, SPOT_R - 2.4, SPOT_R + 1, z=ZP)                           # its O-ring seat
    cut += features.cyl_x(PORT_DRILL, 0, SPOT_R - PORT_DEPTH + 1, z=ZP)                   # on to the axis
    body -= Rot(0, 0, AIM) * cut
    body -= features.cyl_z(PORT_DRILL, ZT - PLUG - 1, ZP + PORT_DRILL / 2)               # and down into the bore
    solids = body.solids()
    if len(solids) != 1:
        raise RuntimeError("eye cap is not one piece")
    if Z_EYE - R1.EYE_BUSH_OD / 2 - (ZP + G.JIC8 / 2) < EYE_GAP - 0.01:
        raise RuntimeError("port too close to the eye's bore")
    G.thread("eye cap", 50.0, 1.5, ZT - PLUG + 1, ZT - 2.5)
    G.MARKS["eye cap"] = {"z_tube": ZT, "z_port": ZP, "z_band": Z_BAND, "z_eye": Z_EYE, "aim": AIM, "spot_r": SPOT_R}
    return solids[0]


# ------------------------------------------------------------------ hose from the cap to the block
def _along(shape):
    """A part drawn along +X from the axis, turned to the port's line."""
    return Rot(0, 0, AIM) * shape


def cap_adapter():
    """Straight steel adapter in the cap's port: SAE-8 O-ring boss male, 7/8 in hexagon, -8 37 degree flare male."""
    return _along(Pos(SPOT_R, 0, ZP) * S._adapter(G.JIC8, PORT_DRILL))


def cap_hose_end():
    return _along(Pos(SPOT_R + 6.0, 0, ZP) * S._swivel8())


def block_elbow():
    """Steel 90 degree adapter in the block's top port: SAE-8 O-ring boss male, -8 flare male towards the strut.
    (The front's is the reducing one, -8 to -6.)"""
    z, ze, h = S.Z_BLOCK_TOP, S.Z_BLOCK_ELBOW, ELBOW_BODY / 2
    body = features.cyl_z(G.JIC8, z - 11.0, z + 0.01) + Pos(0, 0, z) * fittings.hex_prism(G.ADAPTER_HEX, 6.0)
    body += features.cyl_z(19.0, z + 5.99, ze) + features.cyl_x(G.JIC8, -S.ELBOW_REACH, 0, z=ze)
    body += features.box_at(-h, h, -h, h, ze - h, ze + h)                                  # the forged corner
    body -= features.cyl_z(PORT_DRILL, z - 12, ze) + features.cyl_x(PORT_DRILL, -S.ELBOW_REACH - 1, 0, z=ze)
    G.thread("block elbow", G.JIC8, 25.4 / 16, z - 10, z - 1.5, x=S.XB, y=S.YB, internal=False)
    return Pos(S.XB, S.YB, 0) * (Rot(0, 0, AIM) * body)


def block_hose_end():
    return Pos(S.XB, S.YB, 0) * (Rot(0, 0, AIM) * (Pos(-S.ELBOW_REACH + 14.0, 0, S.Z_BLOCK_ELBOW) * (Rot(0, 0, 180) * S._swivel8())))


def hose_route():
    """-> (centre-line points, bend radius). The port and the elbow face each other, so the hose lies in one
    upright plane: straight out of each crimp shell for a hose diameter, then an S that takes up the drop."""
    xs = SPOT_R + 6.0 + 18.0 + S.FERRULE8_L - 6.0                    # just inside the cap end's shell
    back = S.ELBOW_REACH - 14.0 + 18.0 + S.FERRULE8_L - 6.0          # the same at the block's end
    return features.hose_s_bend((U[0] * xs, U[1] * xs, ZP), (S.XB - U[0] * back, S.YB - U[1] * back, S.Z_BLOCK_ELBOW),
                                (U[0], U[1], 0), 6.0 + S.HOSE8_OD)


# ------------------------------------------------------------------ the block and the accumulator: the front's, where the front draws them
def gas_side(accumulator):
    if accumulator == "ball":
        acc, z_gas = G.accumulator()
        x_low = z_low = None
    else:
        side, x_low, z_low = S.piston_accumulator_side()
    parts = S.block_parts(x_low, z_low)
    if accumulator == "ball":
        parts += [("valve union", G.valve_union()), ("accumulator", acc)] + G.accumulator_internals()
        parts += [("gas valve", G.gas_valve(z_gas)), ("gas valve cap", G.gas_valve_cap(z_gas)), ("accumulator heat shield", S.heat_shield(z_gas))]
        to_panel = Pos(S.X, 0, 0) * Rot(0, 0, 180) * Pos(-S.X, 0, 0)
        parts += G.accumulator_clamp(z_gas) + [(n, to_panel * shape) for n, shape in G.accumulator_bracket(z_gas)]
    else:
        parts += side
    return parts, x_low, z_low


# ------------------------------------------------------------------ the car round it
def car_parts():
    """v1's rear corner (lowered top mount with its pin, eye bush, coil and seats, axle bracket), turned so that the
    pin runs along Y and the coil stands at -X, and raised with the strut. The mount's plate is behind the eye
    (+Y), its washer and nut in front, as the nut faces out of the wheel arch on the car. All stand-ins except
    the pin's size."""
    spring, mount = Pos(0, 0, Z_BASE) * Rot(0, 0, 90), Pos(0, 0, Z_BASE) * Rot(0, 0, -90)
    return [(n, (mount if n.startswith(("top mount", "eye bush")) else spring) * shape) for n, shape in R1.context()]


# ------------------------------------------------------------------ build
def build(folder, accumulator="ball"):
    G.THREADS.clear()
    G.MARKS.clear()
    rg = rod_group()
    _turn_threads(0, C_ROD)
    n_threads = len(G.THREADS)
    bg = body_group()
    for key in list(G.MARKS):                                # marks noted in the front's frame on turned-over parts
        if key == "bypass grooves":
            del G.MARKS[key]
        elif "z" in G.MARKS[key]:
            G.MARKS[key] = dict(G.MARKS[key], z=C_BODY - G.MARKS[key]["z"], turned_over=True)
    _turn_threads(n_threads, C_BODY)
    parts = [(n, turned_over(s, C_ROD)) for n, s in rg] + [(n, turned_over(s, C_BODY)) for n, s in bg]
    parts.append(("eye cap", eye_cap()))
    groups = {"rod_group": [n for n, _ in rg], "body_group": [n for n, _ in bg] + ["eye cap"]}
    parts += G.mount_stack("lower", Z_SHOULDER, V.AXLE_PLATE_T, up=False)
    pts, r1 = hose_route()
    parts += [("cap port adapter", cap_adapter()), ("cap hose end", cap_hose_end()),
              ("hose", features.hose(pts, S.HOSE8_OD, S.HOSE8_ID, straight_ends=True)),
              ("block hose end", block_hose_end()), ("block elbow", block_elbow())]
    side, x_low, z_low = gas_side(accumulator)
    parts += side
    r2 = S.hose2_route(x_low, z_low)[1]
    print(f"hoses: strut hose bends at {r1:.0f} mm radius (minimum {S.HOSE8_MIN_BEND:.0f}), port turned {AIM:.1f} deg to face the block; "
          + ("accumulator hose hangs straight" if math.isinf(r2) else f"accumulator hose bends at {r2:.0f} mm (minimum {S.HOSE8_MIN_BEND:.0f})"))
    if min(r1, r2) < S.HOSE8_MIN_BEND:
        raise RuntimeError("a hose is bent tighter than its minimum bend radius")
    parts += car_parts()
    low = min(shape.bounding_box().min.Z for _, shape in parts)
    if low < -0.01:
        raise RuntimeError(f"something reaches {low:.1f} below the floor")
    keep = {n for n, _ in parts}
    for old in sorted(pathlib.Path(folder).glob("*.stl")):   # parts this generator no longer makes
        if old.stem not in keep:
            print("removing", old.name)
            old.unlink()
            step = old.parent / "step" / (old.stem + ".step")
            if step.exists():
                step.unlink()
    for name, shape in parts:
        export.save(name, shape, folder)
    rows, bad = export.check(folder)
    extra = {"hose_points": pts, "hose2_points": S.hose2_points(x_low, z_low)}
    if accumulator != "ball":
        extra.update(accumulator="piston", ACC_X=x_low)
    return bad, {"parts": [n for n, _ in parts], "threads": list(G.THREADS), "marks": dict(G.MARKS), **groups, **extra}


def main():
    area = math.pi / 4 * S.ROD_D ** 2
    print(f"gas {RIDE_BAR:.1f} bar -> lift {LIFT:.1f} mm on a {COIL_RATE:.1f} N/mm coil ({0.1 * area / COIL_RATE:.2f} mm per bar)")
    print(f"rear strut, eye centre to lower shoulder: closed {CLOSED:.1f}  open {OPEN:.1f}  ride {RIDE:.1f}  bump {BUMP:.1f}  droop {DROOP:.1f}"
          f"   (the Bilstein on the car: 348.0 / 557.5; ride {RIDE_STD:.0f} at standard height is assumed)")
    print(f"tube {V.Z_TUBE_TOP - Z0F:.1f} long, rod {V.Z_FLANGE - V.Z_ROD:.1f} long; eye {EYE_UP:.1f} above the tube's end, port {PORT_UP:.1f}; "
          f"lower stem's tip {Z_BASE:.1f} above the floor")
    out, problems = {}, 0
    for kind, name in ACCUMULATORS.items():
        print(f"\n===== {name}")
        bad, info = build(HERE / name, kind)
        problems += len(bad)
        out[name] = info
    keys = "STROKE ROD_OD ROD_ID BORE BODY_OD Z_FLOOR Z_SEAL_HEAD Z_TUBE_TOP Z_FLANGE Z_ROD Z_LOW_SHOULDER Z_UP_SHOULDER".split()
    out["rear"] = dict({"front_frame_" + k: getattr(V, k) for k in keys}, RIDE_BAR=RIDE_BAR, COIL_RATE=COIL_RATE, LIFT=LIFT, RIDE_STD=RIDE_STD,
                       CLOSED=CLOSED, OPEN=OPEN, RIDE=RIDE, BUMP=BUMP, DROOP=DROOP, Z_BASE=Z_BASE, Z_SHOULDER=Z_SHOULDER, Z_EYE=Z_EYE,
                       Z_TUBE_END=ZT, Z_PORT=ZP, Z_BAND=Z_BAND, C_ROD=C_ROD, C_BODY=C_BODY, AIM=AIM, SPOT_R=SPOT_R, EYE_UP=EYE_UP,
                       EYE_OD=R1.EYE_OD, EYE_W=R1.EYE_W, EYE_BUSH_OD=R1.EYE_BUSH_OD, EYE_PIN_D=R1.EYE_PIN_D,
                       SPRING_X=-R1.SPRING_Y, SPRING_OD=R1.SPRING_OD, Z_SPRING_SEAT=R1.Z_SEAT + Z_BASE, Z_SPRING_TOP=R1.Z_SPRING_TOP + Z_BASE,
                       Z_BLOCK=S.Z_BLOCK, Z_BLOCK_TOP=S.Z_BLOCK_TOP, Z_BLOCK_ELBOW=S.Z_BLOCK_ELBOW, PANEL_X=S.PANEL_X, XB=S.XB, YB=S.YB,
                       X_ACC_PORT=S.X_ACC_PORT, ACC_X=S.ACC_X, HOSE8_OD=S.HOSE8_OD, HOSE8_ID=S.HOSE8_ID)
    (HERE / "layout_rear.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
