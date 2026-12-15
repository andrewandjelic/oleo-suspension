"""Superseded 2026-12-14: the flat block and the free-standing accumulator are now in oleo_strut_v6.py itself.
Kept as the first study of the idea (the block lying down with the accumulator beside it on one panel).

v6, the hose's end repackaged: a flat valve block and the accumulator on its own short hose.

A study beside oleo_strut_v6.py, which it does not change. The parts and the oil's path are v6's: the same
three Sun cartridges in the same cavities, the same 8 mm drillings from their side ports, the same HYDAC
accumulator. What changes is the shape:

  valve block   v6's block has a cartridge out of each of three faces (122 x 218 x 121 mm over the valves).
                Here all three screw into ONE face of a 44 mm slab, so the block lies flat against a panel:
                122 x 66 x 44 mm, about 130 deep over the knob. Their noses open into one drilling from the
                strut's port (one end); their side ports are joined by a second drilling to the
                accumulator's port (the other end). Two M6 screws through the slab hold it.
  accumulator   No longer hangs off the block. It sits in its own clamp wherever there is room, joined by a
                1/2 in hose. Downstream of the valves that hose only ever sees the gas pressure.

Drawn as a kit laid on a flat panel (Z = 0 is the panel): where each piece goes on the car is not settled.

Run:  python oleo_suspension/v6/hose_end_compact.py
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oleo_strut_v6 as S6  # noqa: E402
from build123d import *  # noqa: E402,F401,F403
from partlib import export, fasteners, features, fittings  # noqa: E402

G, H, V = S6.G, S6.H, S6.V

# ----------------------------- PARAMETERS (mm) -----------------------------
PITCH = 34.0                # cavity to cavity: room for a socket on each 7/8 in hexagon and for the knob
CARTS = (("needle", -PITCH, "T-13A"), ("relief", 0.0, "T-10A"), ("orifice", PITCH, "T-13A"))
FACE = 50.0                 # cavity face to the nose drilling's plane (v6: 49.93 and 45.18)
BACK = 16.0                 # metal behind the nose drilling: room for the SAE-8 port's seat
X0, X1 = -58.0, 64.0        # the slab's ends: strut port at X0, accumulator port at X1
T = 44.0                    # thickness; the panel is at Z = 0
ZC = 17.0                   # the cartridges' axes above the panel
NOSE_D, NOSE_Y = 12.0, 1.0  # the drilling the three noses open into (v6: 10)
Y_SIDE = -FACE + (H.CAV["T-13A"]["port2"] + H.CAV["T-10A"]["port2"]) / 2    # the side ports' collecting drilling
Z_SIDE = ZC + 16.3          # 3 mm of metal over the cavities, 0.7 under the plugs
Z_ACC = ZC + 9.0            # accumulator port: off the drilling's axis so its seat has metal all round
MOUNT_XY = ((-PITCH / 2, -10.5), (PITCH / 2, -10.5))       # M6 screws, between the cavities
HOSE8_OD, HOSE8_ID = 20.6, 12.7                           # 1/2 in SAE 100R16 (typical outside diameter)
FERRULE8_D, FERRULE8_L = 26.0, 28.0
BALL_GAP = 200.0            # hose between its two ends, as drawn


def slab():
    body = features.box_at(X0, X1, -FACE, BACK, 0.0, T)
    body = fillet(body.edges().filter_by(Axis.Z), 3.0)
    body = chamfer(body.edges().group_by(Axis.Z)[0] + body.edges().group_by(Axis.Z)[-1], 1.0)
    for _, x, cav in CARTS:
        body -= Pos(x, 0, 0) * H._cavity(-FACE, cav, ZC)
        y2 = -FACE + H.CAV[cav]["port2"]                                             # side port up to the collecting drilling
        body -= features.cyl_z(S6.DRILL_D, ZC, T + 1, x=x, y=y2) + features.cyl_z(S6.PLUG_HEAD_D, T - 6.0, T + 1, x=x, y=y2)
    # noses: one drilling from the strut's port
    body -= features.cyl_x(NOSE_D, X0 - 1, PITCH + H.CAV_PORT1_D / 2, y=NOSE_Y, z=ZC)
    body -= features.cyl_x(G.JIC8, X0 - 1, X0 + S6.PORT_DEPTH, y=NOSE_Y, z=ZC)
    # side ports: one drilling from the X0 end (plugged there) into the accumulator's port
    body -= features.cyl_x(S6.DRILL_D, X0 - 1, X1 - S6.PORT_DEPTH + 4.0, y=Y_SIDE, z=Z_SIDE)
    body -= features.cyl_x(S6.PLUG_HEAD_D, X0 - 1, X0 + 6.0, y=Y_SIDE, z=Z_SIDE)
    body -= features.cyl_x(G.JIC8, X1 - S6.PORT_DEPTH, X1 + 1, y=Y_SIDE, z=Z_ACC)
    for x, y in MOUNT_XY:
        body -= features.cyl_z(6.6, -1, T + 1, x=x, y=y) + features.cyl_z(11.0, T - 6.5, T + 1, x=x, y=y)
    solids = body.solids()
    if len(solids) != 1:
        raise RuntimeError("valve slab fell into pieces")
    return solids[0]


def cartridges():
    out = []
    for name, x, cav in CARTS:
        reach = {"needle": H.NEEDLE_OUT, "relief": H.RELIEF_OUT, "orifice": S6.ORIFICE_OUT}[name]
        body, adj = H._cartridge(-FACE, cav, ZC, reach, knob=(name == "needle"))
        back = Pos(x - H.X, 0, 0)                           # v5 draws them out at its own accumulator's place
        out.append(({"needle": "needle cartridge", "relief": "relief cartridge", "orifice": "orifice check cartridge"}[name], back * body))
        if name != "orifice":
            out.append(({"needle": "needle knob", "relief": "relief adjuster"}[name], back * adj))
    return out


def plugs():
    out = []
    for i, (_, x, cav) in enumerate(CARTS, 1):
        out.append((f"block plug {i}", features.cyl_z(S6.PLUG_HEAD_D - 0.1, T - 5.98, T - 0.4, x=x, y=-FACE + H.CAV[cav]["port2"])))
    out.append(("block plug 4", features.cyl_x(S6.PLUG_HEAD_D - 0.1, X0 + 0.4, X0 + 5.98, y=Y_SIDE, z=Z_SIDE)))
    return out


def adapter(jic_d, bore):
    """Straight steel adapter along +X from a port face at x = 0: SAE-8 O-ring boss male in the port, a 7/8 in
    hexagon, then a 37 degree flare male."""
    a = features.cyl_x(G.JIC8, -11.0, 0.01) + Rot(0, 90, 0) * fittings.hex_prism(G.ADAPTER_HEX, 6.0) + features.cyl_x(jic_d, 5.99, 20.0)
    return a - features.cyl_x(bore, -12, 21)


def swivel8(toward):
    """-8 JIC female swivel hose end along X from the origin: nut over a 3/4-16 male, then the ferrule."""
    nut = Rot(0, 90, 0) * fittings.hex_prism(G.ADAPTER_HEX + 1.6, 18.0)
    nut -= features.cyl_x(G.JIC8 + 0.1, -1, 15.0) + features.cyl_x(HOSE8_ID, 14.0, 19.0)
    keep, G.FERRULE_D = G.FERRULE_D, FERRULE8_D
    end = nut + Pos(18.0 - 0.01, 0, 0) * G.ferrule(FERRULE8_L, HOSE8_OD)
    G.FERRULE_D = keep
    return end if toward > 0 else Rot(0, 0, 180) * end


def screws():
    s = fasteners.socket_head_screw("M6", 50)
    b = s.bounding_box()
    if abs(b.min.Z) < abs(b.max.Z):                         # head must be on top
        s = Rot(180, 0, 0) * s
        b = s.bounding_box()
    return [(f"slab screw {i}", Pos(x, y, T - 0.5 - b.max.Z) * s) for i, (x, y) in enumerate(MOUNT_XY, 1)]


def ball(x_tip):
    """v6's accumulator with its union, clamp, bracket and shield, turned to lie on the panel: the union's tip
    at x_tip pointing back at the slab, the bracket's back on Z = 0."""
    acc, z_gas = G.accumulator()
    parts = [("valve union", G.valve_union()), ("accumulator", acc)] + G.accumulator_internals()
    parts += [("gas valve", G.gas_valve(z_gas)), ("gas valve cap", G.gas_valve_cap(z_gas)), ("accumulator heat shield", Pos(S6.X, 0, 0) * Rot(0, 0, 115) * Pos(-S6.X, 0, 0) * S6.heat_shield(z_gas))]
    parts += G.accumulator_clamp(z_gas) + G.accumulator_bracket(z_gas)
    tip = (V.ACC_X, 0.0, V.Z_ACC_PORT + G.UNION_HEX_T + 11.0)
    z_tip = V.ACC_D / 2 + G.CLAMP_T + 4.0                    # the bracket's back face on the panel
    move = Pos(x_tip, Y_SIDE, z_tip) * Rot(0, 0, 180) * Rot(0, 90, 0) * Pos(-tip[0], -tip[1], -tip[2])
    return [(n, move * s) for n, s in parts], z_tip


def build(folder):
    block = [("valve block", slab())] + cartridges() + plugs() + screws()
    block.append(("strut port adapter", Pos(X0, NOSE_Y, ZC) * (Rot(0, 0, 180) * adapter(S6.JIC6, S6.STEM_HOLE))))
    block.append(("accumulator port adapter", Pos(X1, Y_SIDE, Z_ACC) * adapter(G.JIC8, 10.0)))
    xa = X1 + 6.0                                            # swivel on the adapter's flare
    x_tip = xa + 18.0 + FERRULE8_L - 6.0 + BALL_GAP + 29.0
    acc, z_tip = ball(x_tip)
    xs, xe = xa + 18.0 + FERRULE8_L - 6.0, x_tip - 29.0
    hose = features.hose([(xs, Y_SIDE, Z_ACC), (xs + 50, Y_SIDE, Z_ACC), (xe - 50, Y_SIDE, z_tip), (xe, Y_SIDE, z_tip)],
                         HOSE8_OD, HOSE8_ID, straight_ends=True)
    line = [("accumulator hose end 1", Pos(xa, Y_SIDE, Z_ACC) * swivel8(1)), ("accumulator hose", hose),
            ("accumulator hose end 2", Pos(x_tip + 11.0, Y_SIDE, z_tip) * swivel8(-1))]
    for name, shape in block + line + acc:
        export.save(name, shape, folder)
    rows, bad = export.check(folder)

    def size(parts):
        boxes = [s.bounding_box() for _, s in parts]
        lo = [min(getattr(b.min, a) for b in boxes) for a in "XYZ"]
        hi = [max(getattr(b.max, a) for b in boxes) for a in "XYZ"]
        return " x ".join(f"{h - l:.0f}" for l, h in zip(lo, hi))
    print(f"valve block alone {X1 - X0:.0f} x {FACE + BACK:.0f} x {T:.0f}; with its valves, plugs and adapters {size(block)}")
    print(f"accumulator with clamp, bracket, shield and gas valve {size(acc)}")
    return rows, bad


def main():
    rows, bad = build(HERE / "hose end compact")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
