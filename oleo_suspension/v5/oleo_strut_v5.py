"""Oleo strut v5, front corner, remote reservoir: the v4 strut with a new valve unit on the accumulator.

What changes from v4 (v4's files are not touched; this generator loads v4's and swaps the valve):

  * The HYDAC needle valve is replaced by ONE made aluminium block that holds
      - a Sun NCCB needle valve cartridge with a reverse-flow check (the knob), cavity T-13A,
      - a Sun RDDA relief valve cartridge across it (the blow-off: Citroen EP0264324), cavity T-10A,
      - a floating piston between its two ports (Citroen EP0346186): a hardened 16 mm dowel pin,
        free to slide FLOAT_TRAVEL each way between two light springs, so the first 3 cc of oil
        each way cross without passing the needle at all.
    Both cartridges look into the upper zone (the strut's side of the floating piston) with their
    nose port; their side ports are joined to the lower zone (the accumulator's side) by one
    drilling each from the bottom face and one cross drilling, closed by three socket plugs.
  * Everything else (strut, seal, bypass grooves, hose, banjo, accumulator, clamp) is v4's.

Cavity sizes are from Weber-Hydraulik's drawings of Sun's T-10A and T-13A cavities (a third party:
check against Sun's own drawing before cutting). The cartridges' outsides are simplified.

Run:  python oleo_suspension/v5/oleo_strut_v5.py
"""
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if (p / "partlib").is_dir())))
from build123d import *  # noqa: E402,F401,F403
from partlib import export, fasteners, features, fittings  # noqa: E402

_spec = importlib.util.spec_from_file_location("oleo_v4_detailed", HERE.parent / "v4" / "oleo_strut_detailed.py")
G = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(G)
V = G.V

# ----------------------------- PARAMETERS (mm) -----------------------------
PORT_D = G.JIC8             # 3/4-16 UNF (SAE-8 O-ring boss) ports, top and bottom
PORT_DEPTH = 12.5           # thread depth of each port
PORT_NOSE = 11.0            # how far the union's and the elbow's SAE-8 male ends reach into a port
FLOAT_D = 16.0              # the float: a 16 mm chrome steel bearing ball in a bore reamed for a sliding fit (16.03)
FLOAT_TRAVEL = 15.0         # free travel each way: 15 mm x 201 mm2 = 3.0 cc
# centring springs, one each side of the ball: SPEC C04800351000M (0.480 in OD, 0.035 in wire, 1.000 in free,
# 7.2 lb/in = 1.26 N/mm, solid at 0.35 in). 25.0 mm long with the ball centred, 10.0 mm with the ball on a stop.
SPRING_OD, SPRING_WIRE, SPRING_FREE, SPRING_SOLID, SPRING_TURNS = 12.2, 0.89, 25.4, 8.9, 10
SPRING_AT_STOP = 10.0
SPRING_SEAT_R = (SPRING_OD - SPRING_WIRE) / 2                    # the coil's mean radius, where it sits on the ball
BALL_TO_COIL = (FLOAT_D ** 2 / 4 - SPRING_SEAT_R ** 2) ** 0.5    # ball centre to that circle, 5.66
# bottom stop: a spiral retaining ring (no lugs, so the spring passes through it), sizes assumed from the Smalley class
RING_T, RING_GROOVE_D, RING_ID = 1.0, 16.9, 13.6
BALL_ON_RING = (FLOAT_D ** 2 / 4 - RING_ID ** 2 / 4) ** 0.5      # ball centre above the ring's top face when seated, 4.21
# top stop: the edge of a 13 mm pocket bored above the float bore; the pocket also holds the upper spring
POCKET_D = 13.0
BALL_ON_POCKET = (FLOAT_D ** 2 / 4 - POCKET_D ** 2 / 4) ** 0.5   # ball centre below that edge when seated, 4.66
POCKET_DEPTH = SPRING_AT_STOP + (BALL_TO_COIL - BALL_ON_POCKET)  # 11.0
ZONE_D = 10.0               # upper zone: drilled down from the top port to the pocket; the spring sits on the step
NOSE_CLEAR = 2.2            # from the pocket's roof to the lower edge of the cartridges' nose ports
BLOCK_X = 46.0              # block size across the strut-accumulator line
DRILL_D = 8.0               # the three drillings that join the side ports to the lower zone
PLUG_D = 11.1               # 7/16-20 (SAE-4) hollow hex plugs that close them
PLUG_HEAD_D = 14.3
# Sun series 1 cavities, depths from the locating shoulder (the block face). From Sun's own cavity
# drawings (T-10A and T-13A, metric sheets, read on sunhydraulics.com 2026-12-14): d1 = where the
# nose bore starts, d2 = its end (39.80/39.93 and 35.05/35.18), port2 = the side port's centre,
# clear = how deep port 1 must stay open at 13.49 mm for the valve's working parts.
CAV = {"T-10A": {"d1": 32.16, "d2": 39.93, "port2": 20.63, "clear": 45.2},     # relief valve RDDA
       "T-13A": {"d1": 27.38, "d2": 35.18, "port2": 18.26, "clear": 40.4}}     # needle valve NCCB
CAV_CBORE_D, CAV_CBORE_T = 21.87, 1.0          # 21.82/21.87 at the mouth, a 30 degree lead into the seal bore
CAV_SEAL_D, CAV_SEAL_L = 20.68, 3.96           # 20.63/20.68, finish 1.6
CAV_THREAD_D, CAV_THREAD_END = 20.0, 16.5      # M20 x 1.5-6H, Sun asks for 12.70 of full thread at least
CAV_D1, CAV_D2, CAV_PORT1_D = 18.64, 17.50, 13.49   # 18.54/18.64, 17.45/17.50 (finish 1.6), port 1 = 13.49
NOSE_GAP = 10.0             # from the end of each cavity's nose bore to the block's centre line
CART_HEX = 22.2             # both cartridges: 7/8 in hexagon (Sun)
CART_HEX_H = 12.0           # hexagon height (assumed)
RELIEF_OUT = 59.2           # Sun RDDA-L: the screw adjuster stands this far above the locating shoulder
NEEDLE_OUT = 63.5           # Sun NCCB-K hand knob: 2.50 in above the locating shoulder (Sun's sheet)
KNOB_D = 29.7               # hand knob diameter, and its lock knob's: Sun knob kit 991-011 (the aluminium one; the
LOCK_KNOB_D = 31.8          # standard K knob is black plastic, kit 991-211, whose sheet gives no diameters)
RELIEF_LOCKNUT = 14.3       # 9/16 in lock nut on the screw adjuster; 5/32 in socket in the screw

Y_RELIEF = NOSE_GAP + CAV["T-10A"]["d2"]            # the +Y face, 49.93
Y_NEEDLE = -(NOSE_GAP + CAV["T-13A"]["d2"])         # the -Y face, -45.18
# port 1 is one 13.49 mm drilling from cavity to cavity, so both clearance depths are met with room over
assert Y_RELIEF >= CAV["T-10A"]["clear"] and -Y_NEEDLE >= CAV["T-13A"]["clear"]
# heights up the block from its bottom face
H_RING = PORT_NOSE + SPRING_AT_STOP + (BALL_TO_COIL - BALL_ON_RING)        # top face of the retaining ring, 22.45
H_BALL = H_RING + BALL_ON_RING + FLOAT_TRAVEL                             # ball centre when centred, 41.66
H_EDGE = H_BALL + FLOAT_TRAVEL + BALL_ON_POCKET                           # the pocket's edge = the top stop, 61.32
H_ROOF = H_EDGE + POCKET_DEPTH                                            # the pocket's roof, the upper spring's seat
H_CART = H_ROOF + NOSE_CLEAR + CAV_PORT1_D / 2                            # the cartridges' axis
H_CROSS = PORT_DEPTH + DRILL_D / 2 + 0.1                                  # the cross drilling, just above the bottom port
BLOCK_H = H_CART + CAV_D2 / 2 + 1.25 + PORT_DEPTH                         # 104: 1.3 mm of metal under the top port
G.VALVE_L = BLOCK_H                                                      # v4's elbow and hose follow the block's height
V.Z_ACC_PORT = V.Z_EYE - 25.0 - G.ELBOW_RISE - BLOCK_H - G.UNION_HEX_T   # the elbow stays 25 mm below the banjo

X = V.ACC_X


def _z():
    """Heights up the block: bottom face, retaining ring's top face, pocket edge, cartridge axis, top face."""
    z0 = V.Z_ACC_PORT + G.UNION_HEX_T
    return z0, z0 + H_RING, z0 + H_EDGE, z0 + H_CART, z0 + BLOCK_H


def _cy(d, ya, yb, z, x=0.0):
    a, b = sorted((ya, yb))
    return features.cyl_y(d, a, b, x=x, z=z)


def _cavity(yf, name, z):
    """Cutter for one Sun cavity entering from the face at y = yf, nose port into the centre bore."""
    s = 1 if yf > 0 else -1
    c = CAV[name]
    at = lambda depth: yf - s * depth        # noqa: E731
    return (_cy(CAV_CBORE_D, at(-1), at(CAV_CBORE_T), z) + _cy(CAV_SEAL_D, at(CAV_CBORE_T - 0.01), at(CAV_SEAL_L), z)
            + _cy(CAV_THREAD_D, at(CAV_SEAL_L - 0.01), at(CAV_THREAD_END), z) + _cy(CAV_D1, at(CAV_THREAD_END - 0.01), at(c["d1"]), z)
            + _cy(CAV_D2, at(c["d1"] - 0.01), at(c["d2"]), z) + _cy(CAV_PORT1_D, at(c["d2"] - 0.01), 0.0, z))


def _port2_y():
    return Y_RELIEF - CAV["T-10A"]["port2"], Y_NEEDLE + CAV["T-13A"]["port2"]


def damping_block():
    """The made part: an aluminium block with the two ports in line, the float bore between them,
    one Sun cavity in each long side and three drillings."""
    z0, z_ring, z_edge, z_c, z1 = _z()
    body = features.box_at(-BLOCK_X / 2, BLOCK_X / 2, Y_NEEDLE, Y_RELIEF, z0, z1)
    body = fillet(body.edges().filter_by(Axis.Z), 3.0)
    body = chamfer(body.edges().group_by(Axis.Z)[0] + body.edges().group_by(Axis.Z)[-1], 1.0)
    body -= features.cyl_z(PORT_D, z0 - 1, z0 + PORT_DEPTH) + features.cyl_z(PORT_D, z1 - PORT_DEPTH, z1 + 1)   # ports
    body -= features.cyl_z(FLOAT_D, z0 + PORT_DEPTH - 1, z_edge)                      # float bore, reamed from the bottom
    body -= features.cyl_z(POCKET_D, z_edge - 0.01, z0 + H_ROOF)                      # spring pocket; its edge is the top stop
    body -= features.cyl_z(ZONE_D, z0 + H_ROOF - 0.01, z1 - PORT_DEPTH + 1)           # upper zone, drilled from the top
    body -= features.cyl_z(RING_GROOVE_D, z_ring - RING_T - 0.05, z_ring + 0.05)      # retaining ring groove
    body -= _cavity(Y_RELIEF, "T-10A", z_c) + _cavity(Y_NEEDLE, "T-13A", z_c)
    # side ports to the lower zone: one drilling up from the bottom face under each side port, and one
    # cross drilling from the -Y face through the lower zone to the far one
    z_x = z0 + H_CROSS
    y_r, y_n = _port2_y()
    for y in (y_r, y_n):
        body -= features.cyl_z(DRILL_D, z0 - 1, z_c, y=y) + features.cyl_z(PLUG_HEAD_D, z0 - 1, z0 + 6.0, y=y)
    body -= _cy(DRILL_D, Y_NEEDLE - 1, y_r + DRILL_D / 2, z_x) + _cy(PLUG_HEAD_D, Y_NEEDLE - 1, Y_NEEDLE + 6.0, z_x)
    G.thread("damping block", PORT_D, 25.4 / 16, z0 + 1, z0 + PORT_DEPTH - 1, x=X, internal=True)
    G.thread("damping block", PORT_D, 25.4 / 16, z1 - PORT_DEPTH + 1, z1 - 1, x=X, internal=True)
    G.MARKS["damping block"] = {"x": X, "z0": z0, "z1": z1, "y0": Y_NEEDLE, "y1": Y_RELIEF, "width": BLOCK_X, "z_cartridges": z_c,
                                "z_ring": z_ring, "z_ball": z0 + H_BALL, "z_edge": z_edge, "z_roof": z0 + H_ROOF, "z_cross": z_x}
    return Pos(X, 0, 0) * body


def float_parts():
    """The floating ball, its retaining ring and the two centring springs, drawn with the ball centred."""
    z0, z_ring, z_edge, z_c, z1 = _z()
    zb = z0 + H_BALL
    r = FLOAT_D / 2 - 0.015
    ball = Pos(0, 0, zb) * (Sphere(r) & Cylinder(r + 1, 2 * r - 0.01))     # 0.005 mm off each pole: a whole sphere meshes with a hole there
    ring = features.ring(RING_GROOVE_D - 0.1, RING_ID, z_ring - RING_T, z_ring)
    lift = BALL_TO_COIL + SPRING_WIRE / 2 + 0.05                # ball centre to the flat end of a spring resting on it
    z_low = z0 + PORT_NOSE + 0.05
    low = Pos(0, 0, z_low) * features.coil_spring(SPRING_OD, SPRING_WIRE, zb - lift - z_low, SPRING_TURNS)
    top = Pos(0, 0, zb + lift) * features.coil_spring(SPRING_OD, SPRING_WIRE, z0 + H_ROOF - 0.05 - (zb + lift), SPRING_TURNS)
    at = Pos(X, 0, 0)
    return [("float ball", at * ball), ("float retaining ring", at * ring),
            ("float spring lower", at * low), ("float spring upper", at * top)]


def _cartridge(yf, name, z, out, knob):
    """One Sun screw-in cartridge (outside simplified): the part in the cavity with its hexagon, and
    the adjuster beyond it as a second part."""
    s = 1 if yf > 0 else -1
    c = CAV[name]
    at = lambda depth: yf - s * depth        # noqa: E731
    inside = (_cy(CAV_THREAD_D, at(-1.0), at(CAV_THREAD_END - 0.5), z) + _cy(CAV_D1 - 0.3, at(CAV_THREAD_END - 0.51), at(c["d1"] - 0.5), z)
              + _cy(CAV_D2 - 0.1, at(c["d1"] - 0.51), at(c["d2"] - 0.6), z))
    inside -= _cy(9.0, at(c["d1"] - 8.0), at(c["d2"] + 1), z)                                        # nose port
    inside -= features.cyl_z(6.0, z - 12, z + 12, y=at(c["port2"])) + features.cyl_x(6.0, -12, 12, y=at(c["port2"]), z=z)   # side ports
    hexa = Pos(0, at(-0.02), z) * (Rot(-90 * s, 0, 0) * fittings.hex_prism(CART_HEX, CART_HEX_H - 0.02))
    stem_end = out - (36.0 if knob else 19.0) - 0.02
    body = inside + hexa + _cy(17.0, at(-(CART_HEX_H - 0.01)), at(-stem_end), z)
    if knob:
        import math
        # Sun's K control: a knurled lock knob over the lock nut, then the knurled hand knob on the screw
        adj = _cy(LOCK_KNOB_D, at(-(out - 36.0)), at(-(out - 26.0)), z) + _cy(14.0, at(-(out - 26.01)), at(-(out - 23.99)), z)
        adj += _cy(KNOB_D, at(-(out - 24.0)), at(-out), z)
        for d, ya, yb in ((LOCK_KNOB_D, out - 37.0, out - 25.0), (KNOB_D, out - 22.5, out + 1.0)):
            for i in range(24):
                a = math.radians(i * 15)
                adj -= _cy(2.2, at(-ya), at(-yb), z + (d / 2 + 0.35) * math.sin(a), x=(d / 2 + 0.35) * math.cos(a))
        adj -= features.cyl_z(3.2, z + KNOB_D / 2 - 5.0, z + KNOB_D / 2 + 1.0, y=at(-(out - 12.0)))      # set screw hole
    else:
        adj = Pos(0, at(-(out - 19.0)), z) * (Rot(-90 * s, 0, 0) * fittings.hex_prism(RELIEF_LOCKNUT, 7.0))   # 9/16 in lock nut
        adj += _cy(10.0, at(-(out - 18.0)), at(-out), z)                                                # adjusting screw
        adj -= _cy(4.4, at(-(out - 5.0)), at(-(out + 1.0)), z)                                          # its 5/32 in socket
    return Pos(X, 0, 0) * body, Pos(X, 0, 0) * adj


def plugs():
    """Three hollow hex plugs: two in the bottom face, one in the -Y face."""
    z0 = _z()[0]
    z_x = z0 + H_CROSS
    y_r, y_n = _port2_y()
    out = [(f"block plug {i}", Pos(X, 0, 0) * features.cyl_z(PLUG_HEAD_D - 0.1, z0 + 0.4, z0 + 5.98, y=y)) for i, y in enumerate((y_r, y_n), 1)]
    out.append(("block plug 3", Pos(X, 0, 0) * _cy(PLUG_HEAD_D - 0.1, Y_NEEDLE + 0.4, Y_NEEDLE + 5.98, z_x)))
    return out


def build(folder):
    print(f"hose: bends at {G.hose_route()[1]:.0f} mm radius (minimum for this hose {G.HOSE_MIN_BEND:.0f})")
    G.THREADS.clear()
    G.MARKS.clear()
    rg, bg = G.rod_group(), G.body_group()
    G.GROUPS["rod_group"] = [n for n, _ in rg] + ["rod top adapter"]
    G.GROUPS["body_group"] = [n for n, _ in bg] + ["end cap"]
    parts = rg + bg + [("end cap", G.end_cap())]
    parts += G.mount_stack("lower", V.Z_LOW_SHOULDER, V.AXLE_PLATE_T, up=False)
    parts += G.mount_stack("upper", V.Z_UP_SHOULDER, V.TURRET_PLATE_T, up=True)
    tip = G.PIN.nut_m + 2 * G.BANJO.washer_t + G.BANJO.eye_w + 12.0
    stem = G.rod_top_adapter(tip)
    stem -= features.cyl_x(G.STEM_PORT_D, -G.PIN.d, G.PIN.d, z=V.Z_EYE) + features.cyl_y(G.STEM_PORT_D, -G.PIN.d, G.PIN.d, z=V.Z_EYE)
    acc, z_gas = G.accumulator()
    block = damping_block()
    z_c = _z()[3]
    relief, relief_adj = _cartridge(Y_RELIEF, "T-10A", z_c, RELIEF_OUT, knob=False)
    needle, needle_knob = _cartridge(Y_NEEDLE, "T-13A", z_c, NEEDLE_OUT, knob=True)
    parts += [("rod top adapter", stem)] + G.banjo_parts() + [
        ("hose", features.hose(G.hose_points(), V.HOSE_OD, V.HOSE_ID, straight_ends=True)),
        ("hose collar", G.hose_collar()), ("hose end", G.hose_end()), ("valve elbow", G.valve_elbow()),
        ("damping block", block), ("relief cartridge", relief), ("relief adjuster", relief_adj),
        ("needle cartridge", needle), ("needle knob", needle_knob)]
    parts += float_parts() + plugs()
    parts += [("valve union", G.valve_union()), ("accumulator", acc)]
    parts += G.accumulator_internals()
    parts += [("gas valve", G.gas_valve(z_gas)), ("gas valve cap", G.gas_valve_cap(z_gas))]
    parts += G.accumulator_clamp(z_gas) + G.accumulator_bracket(z_gas)
    parts += [("front turret", V.turret()), ("turret securing ring", G.securing_ring()),
              ("chassis spring seat", V.chassis_seat()), ("coil spring", V.spring()),
              ("axle shock bracket", V.axle_bracket()), ("axle spring seat", V.axle_spring_seat())]
    nut = fasteners.hex_nut(V.STUD.name)
    for i, (x, y) in enumerate(V.STUDS_XY, 1):
        parts.append((f"turret nut {i}", Pos(x, y, V.Z_TURRET + V.TURRET_RING_T) * nut))
    for name, shape in parts:
        export.save(name, shape, folder)
    rows, bad = export.check(folder)
    return rows, bad, [n for n, _ in parts]


def main():
    print(f"valve block {BLOCK_X:.0f} x {Y_RELIEF - Y_NEEDLE:.0f} x {BLOCK_H:.0f} mm, float ball {FLOAT_D:.0f} mm x +/-{FLOAT_TRAVEL:.0f} mm = "
          f"+/-{3.14159 / 4 * FLOAT_D ** 2 * FLOAT_TRAVEL / 1000:.1f} cc; accumulator port at z = {V.Z_ACC_PORT:.1f}")
    rows, bad, names = build(HERE / "remote reservoir")
    out = {"remote reservoir": {"parts": names, "threads": list(G.THREADS), "marks": dict(G.MARKS)}}
    out["front"] = G.layout(names)
    (HERE / "layout.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
