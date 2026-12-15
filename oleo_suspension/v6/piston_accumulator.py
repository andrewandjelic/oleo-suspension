"""v6 option: a slim floating-piston accumulator in place of the HYDAC diaphragm ball.

Why: the ball is 107 mm across (139 over its clamp and shield). This is a 60 mm tube, the shape of the reservoir
on a Fox or King shock, built for this strut's pressure because neither maker publishes a rating for theirs.

  tube      Honed cylinder tube, 2.000 in bore x 2.375 in outside, 1026 DOM (CRC HT-2375X2000, sold by the inch,
            bore already honed for a piston seal). Cut to length; one retaining-ring groove turned in each end.
  ends      Two steel plugs, each sealed by one AS568-224 O-ring and held by a Rotor Clip HO-200 internal
            retaining ring, the way Fox holds its reservoir caps. Pressure seats each plug on its ring; a plug
            has to be pushed IN to free its ring, which cannot be done while there is pressure behind it.
  piston    6061, cup-shaped (the cup faces the gas and holds 20 cc of it), one AS568-224 O-ring as the gas seal
            and one bronze-filled PTFE wear band, the same arrangement as Fox's floating piston.
  gas end   AN6287-1 aircraft strut valve (3,000 psi, 1/2-20, tyre-type stem, core and cap).
  oil end   SAE-8 port, the same adapter and 1/2 in hose as the valve block's.
  mounts    Two split clamps for a 2 3/8 in tube (Fabtech's 2.25 to 2.45 in reservoir kit is that size); drawn
            generically.

Gas volume is the ball's: 230 cc with the car standing, so the gas spring and the ride results do not change.
Drawn standing on end, oil port up, gas valve down, the piston where it sits with the car standing.
Z = 0 is the valve cap's end. Not drawn: the valve's own O-ring, the lead-in chamfers in the tube's ends.

    python oleo_suspension/v6/piston_accumulator.py
"""
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import oleo_strut_v6 as S6  # noqa: E402
from build123d import *  # noqa: E402,F401,F403
from partlib import export, fasteners, features, fittings, hardware  # noqa: E402

G = S6.G

# ------------------------------------------------------------------ what it has to do (from the v6 model)
ROD_MM2 = math.pi / 4 * S6.ROD_D ** 2
GAS_RIDE_CC = S6.GAS_RIDE_CC                     # 230
RIDE_ABS = S6.RIDE_BAR + 1.013                   # bar absolute with the car standing
DROOP, BUMP = S6.V.OPEN - S6.V.RIDE_LENGTH, S6.V.RIDE_LENGTH - S6.V.CLOSED
RESERVE_CC = 40.0                                # oil still above the piston with the wheel hanging
DESIGN_BAR, TEST_BAR = 150.0, 225.0              # the strut's own figures: a lost charge puts the strut's pressure here

# ------------------------------------------------------------------ catalogue parts
BORE, TUBE_OD = 50.8, 60.325                     # CRC HT-2375X2000
TUBE_YIELD = 355.0                               # MPa; the listing says 1026 / ST 52.3 and gives no figure: ST 52.3's minimum
ORING = hardware.o_ring("224")
RING = hardware.internal_ring("HO-200")
BAND_W, BAND_T = 9.525, 3.175                    # bronze-filled PTFE wear-ring stock, 3/8 x 1/8 in, cut to length
VALVE = hardware.unified("1/2-20")               # AN6287-1's mounting thread and 3/4 in hexagon
VALVE_L, VALVE_THREAD_L, VALVE_HEX_H = 45.3, 9.5, 7.0     # 1.784 in long (seller's figure); the split is assumed
CLAMP_SCREW = "M6"

# ------------------------------------------------------------------ made sizes
EDGE = 8.0                                       # tube end to the ring groove
CAP_T = 18.0
CAP_CLEAR = 0.10                                 # plug in bore, on diameter
PISTON_L, PISTON_CLEAR = 32.0, 0.30
CUP_D, CUP_DEPTH = 36.0, 20.0
CLAMP_WALL, CLAMP_H = 8.0, 22.0
CLAMP_SCREW_Y = TUBE_OD / 2 + 9.5                # screw axis: 6 mm of metal between its hole and the tube
CLAMP_HALF_Y = CLAMP_SCREW_Y + 8.0

AREA = math.pi / 4 * BORE ** 2
CUP_CC = math.pi / 4 * CUP_D ** 2 * CUP_DEPTH / 1000
GAS_DROOP_CC = GAS_RIDE_CC + ROD_MM2 * DROOP / 1000
GAS_BUMP_CC = GAS_RIDE_CC - ROD_MM2 * BUMP / 1000
gas_len = lambda cc: (cc - CUP_CC) * 1000 / AREA                    # noqa: E731  gas cap's face to the piston's rim
CHAMBER = gas_len(GAS_DROOP_CC) + PISTON_L + RESERVE_CC * 1000 / AREA
END = EDGE + RING.thickness + CAP_T               # tube end to a plug's inner face
TUBE_L = math.ceil((CHAMBER + 2 * END) * 2) / 2

Z_TUBE = VALVE_L - VALVE_THREAD_L - (EDGE + RING.thickness) + 2.0   # the valve's cap just clears Z = 0
Z_GAS_FACE = Z_TUBE + END                         # gas plug's inner face
Z_OIL_FACE = Z_TUBE + TUBE_L - END                # oil plug's inner face
Z_PISTON = Z_GAS_FACE + gas_len(GAS_RIDE_CC)      # the piston's rim (gas side), car standing
PANEL_X = -(TUBE_OD / 2 + CLAMP_WALL)
Z_CLAMPS = (Z_TUBE + 52.0, Z_TUBE + TUBE_L - 52.0)


def tube():
    body = features.ring(TUBE_OD, BORE, Z_TUBE, Z_TUBE + TUBE_L)
    for z in (Z_TUBE + EDGE, Z_TUBE + TUBE_L - EDGE - RING.groove_w):
        body -= features.ring(RING.groove_d, BORE - 0.01, z, z + RING.groove_w)
    return body.solids()[0]


def plug(z_inner, out):
    """A plug with its inner face at z_inner, standing CAP_T along `out` (+1 up, -1 down): O-ring groove near the
    pressure side, a sharp corner where it meets the ring."""
    d = BORE - CAP_CLEAR
    body = features.cyl_z(d, 0.0, CAP_T)
    gd = BORE - 2 * ORING.depth_static
    body -= features.ring(d + 1, gd, 4.0, 4.0 + ORING.groove_w)
    body = chamfer(body.edges().filter_by(GeomType.CIRCLE).group_by(Axis.Z)[0], 0.8)     # lead-in on the pressure side
    seal = fittings.o_ring_fitted("224", gd, BORE, 4.0 + ORING.groove_w / 2)
    return body, seal, gd


def place(shape, z_inner, out):
    return Pos(0, 0, z_inner) * shape if out > 0 else Pos(0, 0, z_inner) * (Rot(180, 0, 0) * shape)


def gas_plug():
    body, seal, _ = plug(0, -1)
    body -= features.cyl_z(4.0, -1, CAP_T + 1)                                            # gas passage
    body -= features.cyl_z(VALVE.d + 0.05, CAP_T - 12.0, CAP_T + 1)                       # 1/2-20, 12 deep, from outside
    for s in (-1, 1):
        body -= features.cyl_z(5.0, CAP_T - 6.0, CAP_T + 1, x=s * 16.0)                   # pin-spanner holes
    return place(body.solids()[0], Z_GAS_FACE, -1), place(seal, Z_GAS_FACE, -1)


def oil_plug():
    body, seal, _ = plug(0, 1)
    body -= features.cyl_z(10.0, -1, CAP_T + 1)
    body -= features.cyl_z(G.JIC8, CAP_T - S6.PORT_DEPTH, CAP_T + 1)                      # SAE-8 port
    return place(body.solids()[0], Z_OIL_FACE, 1), place(seal, Z_OIL_FACE, 1)


def piston():
    """Rim (gas side) at z = 0, crown (oil side) at PISTON_L."""
    d = BORE - PISTON_CLEAR
    body = features.cyl_z(d, 0.0, PISTON_L)
    gd = BORE - 2 * ORING.depth_dynamic
    z_seal, z_band = 5.0, 15.8
    body -= features.ring(d + 1, gd, z_seal, z_seal + ORING.groove_w)
    bd = BORE - 2 * BAND_T - 0.05
    body -= features.ring(d + 1, bd, z_band, z_band + BAND_W + 0.1)
    body -= features.cyl_z(CUP_D, -1, CUP_DEPTH)
    body -= features.cyl_z(5.0, PISTON_L - 8.0, PISTON_L + 1)                             # M6 tapping drill: a puller screws in here
    body = chamfer(body.edges().filter_by(GeomType.CIRCLE).group_by(Axis.Z)[-1], 0.6)
    seal = fittings.o_ring_fitted("224", gd, BORE, z_seal + ORING.groove_w / 2)
    band = features.ring(BORE - 0.02, bd + 0.02, z_band + 0.05, z_band + 0.05 + BAND_W)
    band -= Rot(0, 0, 40) * features.box_at(0, BORE, -0.8, 0.8, z_band - 1, z_band + BAND_W + 1)     # its scarf gap
    at = Pos(0, 0, Z_PISTON)
    return at * body.solids()[0], at * seal, at * band.solids()[0]


def gas_valve():
    stem = fittings.tyre_valve_stem(VALVE_L - VALVE_THREAD_L - VALVE_HEX_H, hex_af=VALVE.hex_af, hex_h=VALVE_HEX_H,
                                    shank_d=VALVE.d, shank_l=VALVE_THREAD_L)
    z_face = Z_GAS_FACE - CAP_T                                                           # the plug's outer face
    stem = Pos(0, 0, z_face) * (Rot(180, 0, 0) * stem)
    tip = z_face - (VALVE_L - VALVE_THREAD_L)
    cap = features.cyl_z(11.0, tip - 2.0, tip + 9.0) - features.cyl_z(fittings.TYRE_VALVE_D + 0.1, tip, tip + 10.0)
    return stem, cap.solids()[0]


def clamp(z):
    """Split clamp: the base half against the panel, the cap half outside, two screws through both into the panel."""
    r = TUBE_OD / 2 + CLAMP_WALL
    half_y = CLAMP_HALF_Y
    block = features.box_at(-r, r, -half_y, half_y, z - CLAMP_H / 2, z + CLAMP_H / 2)
    block = fillet(block.edges().filter_by(Axis.Z), 5.0)
    block -= features.cyl_z(TUBE_OD + 0.05, z - CLAMP_H, z + CLAMP_H)
    screws = []
    m = hardware.metric(CLAMP_SCREW)
    for i, s in enumerate((-1, 1), 1):
        y = s * CLAMP_SCREW_Y
        block -= features.cyl_x(m.clearance("medium"), -r - 1, r + 1, y=y, z=z)
        block -= features.cyl_x(11.0, r - 6.5, r + 1, y=y, z=z)
        screw = fasteners.socket_head_screw(CLAMP_SCREW, 90)
        b = screw.bounding_box()
        screw = Rot(0, 90, 0) * (Pos(0, 0, -b.max.Z) * screw if abs(b.max.Z) < abs(b.min.Z) else Rot(180, 0, 0) * Pos(0, 0, -b.max.Z) * screw)
        sb = screw.bounding_box()
        screws.append((i, Pos(r - 0.5 - sb.max.X, y, z) * screw))
    base = block & features.box_at(-r - 1, -0.5, -half_y - 1, half_y + 1, z - CLAMP_H, z + CLAMP_H)
    cap = block & features.box_at(0.5, r + 1, -half_y - 1, half_y + 1, z - CLAMP_H, z + CLAMP_H)
    return max(base.solids(), key=lambda q: q.volume), max(cap.solids(), key=lambda q: q.volume), screws


Z_PORT_FACE = Z_OIL_FACE + CAP_T                  # the oil plug's outer face: the hose adapter screws in here


def accumulator_parts():
    """Every part in this file's own frame, named as the main v6 model names them."""
    gp, gs = gas_plug()
    op, os_ = oil_plug()
    pist, pseal, band = piston()
    valve, vcap = gas_valve()
    z_gas_out = Z_GAS_FACE - CAP_T
    parts = [("accumulator tube", tube()), ("accumulator gas plug", gp), ("accumulator gas plug o-ring", gs),
             ("accumulator oil plug", op), ("accumulator oil plug o-ring", os_),
             ("accumulator piston", pist), ("accumulator piston o-ring", pseal), ("accumulator piston band", band),
             ("accumulator retaining ring 1", fittings.retaining_ring_internal("HO-200", z_gas_out - RING.thickness, gap_deg=90)),
             ("accumulator retaining ring 2", fittings.retaining_ring_internal("HO-200", Z_PORT_FACE, gap_deg=90)),
             ("accumulator gas valve", valve), ("accumulator gas valve cap", vcap),
             ("accumulator oil port adapter", Pos(0, 0, Z_PORT_FACE) * (Rot(0, -90, 0) * S6._adapter(G.JIC8, 10.0)))]
    for i, z in enumerate(Z_CLAMPS, 1):
        base, cap, screws = clamp(z)
        parts += [(f"accumulator clamp base {i}", base), (f"accumulator clamp cap {i}", cap)]
        parts += [(f"accumulator clamp screw {i}.{j}", s) for j, s in screws]
    return parts


def build(folder):
    parts = accumulator_parts()
    keep = {n for n, _ in parts}
    for old in sorted(pathlib.Path(folder).glob("*.stl")):
        if old.stem not in keep:
            old.unlink()
            step = old.parent / "step" / (old.stem + ".step")
            if step.exists():
                step.unlink()
    for name, shape in parts:
        export.save(name, shape, folder)
    result = export.check(folder)

    kg = lambda names, rho: sum(s.volume for n, s in parts if n.startswith(names)) * rho / 1e6     # noqa: E731
    steel = kg(("accumulator tube", "accumulator gas plug", "accumulator oil plug", "accumulator retaining ring",
                "accumulator gas valve", "accumulator oil port adapter"), 7.85) - kg(("accumulator gas plug o", "accumulator oil plug o"), 7.85)
    alu = kg(("accumulator piston",), 2.70) - kg(("accumulator piston o", "accumulator piston b"), 2.70)
    clamps = kg(("accumulator clamp base", "accumulator clamp cap"), 2.70) + kg(("accumulator clamp screw",), 7.85)
    p = lambda cc, n: RIDE_ABS * (GAS_RIDE_CC / cc) ** n - 1.013                                    # noqa: E731  bar gauge
    force = lambda bar: bar * 0.1 * AREA                                                           # noqa: E731  N on a plug
    wall, wall_g = (TUBE_OD - BORE) / 2, (TUBE_OD - RING.groove_d) / 2
    hoop = lambda bar, t: bar * 0.1 * (BORE / 2) / t                                                # noqa: E731  MPa
    print(f"tube {TUBE_OD:.1f} x {BORE:.1f} bore, cut {TUBE_L:.1f} mm ({TUBE_L / 25.4:.2f} in); over the valve cap and the adapter "
          f"{Z_TUBE + TUBE_L - END + CAP_T + 20:.0f} mm; {TUBE_OD + 2 * CLAMP_WALL:.0f} x {2 * CLAMP_HALF_Y:.0f} across the clamps")
    print(f"gas: {GAS_DROOP_CC:.0f} cc wheel hanging, {GAS_RIDE_CC:.0f} standing, {GAS_BUMP_CC:.0f} at full bump; "
          f"{RESERVE_CC:.0f} cc of oil left above the piston when hanging; piston travel {gas_len(GAS_DROOP_CC) - gas_len(GAS_BUMP_CC):.0f} mm "
          f"({(gas_len(GAS_DROOP_CC) - gas_len(GAS_BUMP_CC)) / (DROOP + BUMP):.2f} of the wheel's)")
    print(f"pressure (gauge): charge {p(GAS_DROOP_CC, 1.0):.1f} bar wheel hanging, {S6.RIDE_BAR:.1f} standing, "
          f"{p(GAS_BUMP_CC, 1.0):.1f} to {p(GAS_BUMP_CC, 1.4):.1f} at full bump (slow to fast)")
    print(f"tube wall {wall:.2f} mm, {wall_g:.2f} at a groove: hoop stress {hoop(DESIGN_BAR, wall):.0f} / {hoop(DESIGN_BAR, wall_g):.0f} MPa at "
          f"{DESIGN_BAR:.0f} bar, {hoop(TEST_BAR, wall):.0f} / {hoop(TEST_BAR, wall_g):.0f} at {TEST_BAR:.0f} bar test (yield taken as {TUBE_YIELD:.0f})")
    print(f"load on each plug: {force(DESIGN_BAR) / 1000:.1f} kN at {DESIGN_BAR:.0f} bar, {force(TEST_BAR) / 1000:.1f} kN at test; "
          f"the ring maker allows {RING.groove_load_n / 1000:.1f} kN on the groove and {RING.ring_load_n / 1000:.1f} kN on the ring")
    print(f"mass from the model: steel parts {steel:.2f} kg, piston {alu:.2f} kg, clamps and screws {clamps:.2f} kg")
    return result


def main():
    folder = HERE / "piston accumulator"
    result = build(folder)
    return 1 if result and result[1] else 0


if __name__ == "__main__":
    sys.exit(main())
