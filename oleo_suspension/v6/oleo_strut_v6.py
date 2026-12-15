"""Oleo strut v6, front corner: the strut redrawn to answer the design review (sim/design-review.md).

One strut, one valve block, one accumulator; v4's and v5's files are not touched. What changes:

  oil routing   The hollow rod now opens UNDER the piston, through a hollow piston stem. v4's cross-holes
                above the piston are gone, so the rod wall is not drilled.
  bypass        No grooves in the tube. The low-speed bypass is the piston's own bleed jets (Fox sells the
                2.0 piston with one or two 0.070 in holes), open at every height, so the ride height can be
                set by the gas pressure without the bypass ending up in the wrong place.
  body tube     Steel, made from 2.250 x 0.250 in DOM bored to 1.834 in: 5.3 mm of wall, nowhere thinned.
  seal head     Longer: a wear ring, the PTFE buffer seal, a second PTFE seal sold as a rod seal behind it,
                and a wiper. v4 had the buffer seal alone.
  top joint     No banjo. The top stem ends in a male 37 degree flare (JIC -6, 9/16-18) cut on the stem
                itself; a steel hose end seals on it metal to metal. Nothing on the M16 mounting thread
                carries oil.
  top-out       A urethane bumper under the seal head, and a limit strap that goes tight before it. The car
                has its own straps and anchor points, so none is drawn; STRAP_ANCHORS = True draws the
                fallback (a plate clamped under the turret and a bracket welded to the axle).
  lower pin     One piece with the end cap, in steel (4140); the shape is v4's.
  ride height   Drawn where the car sits on its own coil with the gas at RIDE_BAR: the gas lifts the corner
                by pressure x rod area / coil rate.
  valve block   A made block with three Sun cartridges: the needle valve, the relief valve, and a fixed
                orifice with a return check (CNCC), which keeps a minimum opening when the needle is shut
                and gives the oil a second way back on rebound. No floating ball. All three screw into ONE
                face of a 44 mm slab, so the block lies flat against a panel on two M6 screws
                (122 x 66 x 44; it was 71 x 95 x 69 with a valve out of each of three faces).
  accumulator   The buyer's choice, each built as its own folder: the HYDAC ball below, or our own slim piston
                accumulator (piston_accumulator.py; folder 'front strut piston accumulator').
  accumulator   HYDAC SBO210-0.5E4 (0.5 litre, tyre-type gas valve), with a reflective wrap. It no longer
                hangs from the block: it sits in its own clamp, joined by a 1/2 in hose, so it can go
                wherever there is room. Drawn below the block on the same panel; the place is not settled.

Run:  python oleo_suspension/v6/oleo_strut_v6.py
"""
import importlib.util
import json
import math
import pathlib
import re
import sys
import types

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if (p / "partlib").is_dir())))
from build123d import *  # noqa: E402,F401,F403
from partlib import export, fasteners, features, fittings, hardware  # noqa: E402

# ----------------------------- PARAMETERS (mm) -----------------------------
RIDE_BAR = 15.0             # gas pressure with the car standing (gauge). Sets the lift; see sim/v6_studies.py
COIL_RATE = 32.0            # N/mm, the car's own front coil (the bench's figure)
ROD_D = 31.5                # Fox 2.0 air shock shaft as measured by others (1.240 in); measure the one in hand
LIFT = RIDE_BAR * 0.1 * math.pi / 4 * ROD_D ** 2 / COIL_RATE      # 36.5 mm at 15 bar
GAS_RIDE_CC = 230.0         # gas volume with the car standing
STROKE = 215.0              # 5 mm less than v4: the longer seal head takes it
SEAL_HEAD_LIP = 11.0        # seal head above the tube (v4: 6)
BODY_OD = 57.15             # 2.250 in DOM
BLEED_N = 2                 # bleed jets in the piston
BLEED_D = 1.78              # each 0.070 in (Fox 222-07-001-A)
BLEED_R = 20.75             # their pitch radius (where Fox drills them is not confirmed)
STEM_HOLE = 7.5             # oil way through the piston stem and the top stem
WEAR_RING_OD, WEAR_RING_W = 38.1, 12.7        # CRC 612-150-050-SC: 1-1/4 x 1-1/2 x 1/2 in nylon wear ring
SEAL_GROOVE_D, SEAL_GROOVE_W = 42.44, 4.22    # 1.671 x 0.166 in gland: CRC KR-12502 and the rod seal behind it
SEAL_RING_T = 2.4           # the PTFE ring's radial thickness (assumed)
WIPER_GROOVE_D, WIPER_W = 41.2, 4.75          # CRC ST-125-XL: 1.622 x 0.187 in
BUMPER_L, BUMPER_WASHER = 12.0, 2.0           # urethane top-out bumper and the steel washer under it
JIC6 = 14.29                # 9/16-18 UNF: the -6 JIC male thread
JIC6_L = 14.0               # thread plus cone on the stem's tip
JIC6_HEX = 17.46            # -6 swivel nut, 11/16 in across flats
NECK_L, NECK_AF = 7.0, 12.0  # plain neck under the flare thread, with two flats to hold the stem
HOSE_OD, HOSE_ID = 17.4, 9.5  # 3/8 in SAE 100R16 hose (typical outside diameter)
FERRULE_D, FERRULE_L = 22.0, 26.0
ELBOW_UP = 20.0             # stem tip to the centre of the hose end's 90 degree bend
HOSE_DROP = 25.0            # the block's elbow sits this far below the stem's, so the hose runs in a slack S
ACC_X = 270.0               # valve block and accumulator, out from the strut axis (where on the car: not settled)
ACC_D, ACC_SHELL_H, ACC_HEX_AF = 105.0, 111.6, 36.0   # HYDAC SBO210-0.5E4: 105 dia, 174 over the gas valve, 36 hexagon
WRAP_T = 0.8                # reflective heat shield sheet (DEI 010392 on a formed aluminium sheet)
SHIELD_GAP, SHIELD_HALF_ANGLE = 8.0, 70.0     # it stands this far off the clamp band and covers this much each side
# valve block
PORT_DEPTH = 12.5           # SAE-8 ports, top and bottom
DRILL_D, PLUG_HEAD_D = 8.0, 14.3
ORIFICE_D = 3.0             # the CNCC's fixed orifice (ordered by size): what stays open when the needle is shut
ORIFICE_OUT = 35.0          # the CNCC stands about this far out of its cavity (assumed: it has no adjuster)
# the flat block, in its own frame (x along its length, the valves out of the -y face, z = 0 on the panel)
SLAB_PITCH = 34.0           # cavity to cavity: room for a socket on each 7/8 in hexagon and for the knob (assumed)
SLAB_FACE = 50.0            # cavity face to the nose drilling's plane
SLAB_BACK = 16.0            # metal behind the nose drilling: room for the SAE-8 port's seat
SLAB_X0, SLAB_X1 = -58.0, 64.0     # its ends: strut port at X0, accumulator port at X1
SLAB_T = 44.0
SLAB_ZC = 17.0              # the valves' axes above the panel
NOSE_D, NOSE_Y = 12.0, 1.0  # the drilling the three noses open into
SIDE_RISE = 16.3            # the side ports' collecting drilling above the valves' axes: 3 mm over the cavities
ACC_PORT_RISE = 9.0         # accumulator port above the valves' axes: off the drilling so its seat has metal all round
SLAB_SCREW = "M6"
HOSE8_OD, HOSE8_ID = 20.6, 12.7    # block to accumulator: 1/2 in SAE 100R16 (typical outside diameter)
FERRULE8_D, FERRULE8_L = 26.0, 28.0
HOSE2_GAP = 150.0           # free hose between its two ends, as drawn: room for its S at more than the minimum bend radius
HOSE_MIN_BEND, HOSE8_MIN_BEND = 63.5, 89.0   # SAE 100R16 minimum bend radius: 2.5 in (3/8 in hose), 3.5 in (1/2 in hose)
ELBOW_RISE, ELBOW_REACH, UNION_HEX_T = 24.0, 30.0, 6.0
# droop limit: Kartek four-layer strap KTKLS312 between a plate under the turret and a bracket on the axle
STRAP_L = 12 * 25.4         # bolt hole to bolt hole (Kartek measures it so)
STRAP_TIGHT = 85.0          # droop from ride height at which the strap goes tight (the strut tops out at 106.5)
STRAP_W, STRAP_T = 50.8, 8.0   # webbing (assumed: Kartek gives neither)
STRAP_R = 105.0             # strap's distance from the strut axis: clear of the coil and of the chassis seat's edge
END_T, END_W, END_HOLE = 4.76, 44.0, 14.29   # the strap's 4130 ends: 9/16 in holes (Kartek); thickness and width assumed
END_LEAD, END_TAIL = 40.0, 16.0              # hole to where the webbing leaves the end, hole to the end's tip (assumed)
UNF = hardware.unified("1/2-20")             # strap bolts and the clevis shank
STRAP_ANCHORS = False       # the car has its own straps and anchor points; True draws the fallback below
ANCHOR_T = 10.0             # anchor plate clamped between the chassis seat and the turret (S355 / A572-50)
ANCHOR_LIFT = ANCHOR_T if STRAP_ANCHORS else 0.0
EAR_W, EAR_R = 130.0, 124.0  # its ear: width, and how far out it reaches
CLEVIS_W, CLEVIS_EAR_T, CLEVIS_X = 31.75, 6.35, 32.0   # Kartek KTKSCLV4130 (assumed sizes: it takes a 2 in bolt)
CLEVIS_DROP = 50.0          # underside of the plate to the strap bolt, mid adjustment
SHANK_L = 76.0              # the clevis's threaded shank (assumed 3 in)
TAB_T, TAB_GAP, TAB_W, TAB_EDGE = 6.35, 10.0, 54.0, 19.0   # axle bracket: 1/4 in plate, hole 1.5 diameters from the edge
SIDE_T, GUSSET_DEEP, GUSSET_IN = 7.94, 34.0, 62.0   # its two 5/16 in side plates, which run in under the spring seat


def _load(name, path, edits=None):
    src = pathlib.Path(path).read_text(encoding="utf-8")
    for key, value in (edits or {}).items():
        src, n = re.subn(rf"(?m)^{key} = [^#\n]*", f"{key} = {value}   ", src, count=1)
        if n != 1:
            raise RuntimeError(f"{key} not found in {path}")
    mod = types.ModuleType(name)
    mod.__file__ = str(path)
    exec(compile(src, str(path), "exec"), mod.__dict__)
    return mod


def _spec(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# v1 holds the corner's layout. Its heights are worked out when it loads, so v6's sizes go in first.
V = _load("oleo_v1_front_v6", HERE.parent / "v1" / "oleo_front_corner.py", {
    "STROKE": STROKE, "BODY_OD": BODY_OD, "SEAL_HEAD_LIP": SEAL_HEAD_LIP, "SPRING_RIDE_L": 250.0 + LIFT,
    # the strap's anchor plate lifts the turret by its thickness; the top stem's collar grows by the same, so the
    # piston rides where it did and the strut is that much longer between its shoulders
    "Z_TURRET": f"Z_SEAT + SEAT_T + {ANCHOR_LIFT}", "TOP_FLANGE_T": 8.0 + ANCHOR_LIFT,
    "ACC_D": ACC_D, "ACC_SHELL_H": ACC_SHELL_H, "ACC_HEX_AF": ACC_HEX_AF, "ACC_X": ACC_X})
G = _spec("oleo_v4_detailed_v6", HERE.parent / "v4" / "oleo_strut_detailed.py")     # v4's drawing functions
H = _spec("oleo_v5_v6", HERE.parent / "v5" / "oleo_strut_v5.py")                    # v5's Sun cavities and cartridges
G.V = V
G.BYPASS_N = 0              # no grooves
G.ACC_NOMINAL_CC, G.GAS_RIDE_CC = 500.0, GAS_RIDE_CC
G.FERRULE_D = FERRULE_D
V.HOSE_OD, V.HOSE_ID = HOSE_OD, HOSE_ID
PIN = V.PIN
turned, thread, torus = G.turned, G.thread, G.torus

Z_NECK = V.Z_NUT_SEAT + PIN.nut_m + 3.0          # top of the M16 thread
Z_TIP = Z_NECK + NECK_L + JIC6_L                 # tip of the flare
Z_STEM_ELBOW = Z_TIP + ELBOW_UP
Z_BLOCK_ELBOW = Z_STEM_ELBOW - HOSE_DROP
Z_BLOCK_TOP = Z_BLOCK_ELBOW - ELBOW_RISE
# the flat block stands on end against a panel, strut port up, accumulator port down. The panel is between the
# strut and this hardware (on the car: the inner wing, with the block and accumulator on its engine-bay side), so
# the valves, the plugs and the engraved face all look away from it.
BLOCK_H = SLAB_X1 - SLAB_X0                              # 122
Z_BLOCK = Z_BLOCK_TOP - BLOCK_H
PANEL_X = ACC_X - ACC_D / 2 - G.CLAMP_T - 4.0            # the panel both pieces bolt to
SLAB_CARTS = (("needle", -SLAB_PITCH, "T-13A"), ("relief", 0.0, "T-10A"), ("orifice", SLAB_PITCH, "T-13A"))
SLAB_Y_SIDE = -SLAB_FACE + (H.CAV["T-13A"]["port2"] + H.CAV["T-10A"]["port2"]) / 2
SLAB_Z_SIDE, SLAB_Z_ACC = SLAB_ZC + SIDE_RISE, SLAB_ZC + ACC_PORT_RISE
SLAB_Y0, SLAB_Z0 = -SLAB_Y_SIDE, Z_BLOCK_TOP + SLAB_X0   # where its own origin sits: accumulator port on y = 0
BLOCK_STANDOFF = 60.325 / 2 + 8.0 - SLAB_Z_ACC           # spacers under the block: its lower port then stands as far off the
#                                                          panel as the piston accumulator's axis (tube radius + clamp wall), so that hose hangs straight
BLOCK_X0 = PANEL_X + BLOCK_STANDOFF                      # the block's back
XB, YB = BLOCK_X0 + SLAB_ZC, SLAB_Y0 + NOSE_Y            # the strut port, on top
X_ACC_PORT = BLOCK_X0 + SLAB_Z_ACC                       # the accumulator port, underneath
AIM = math.degrees(math.atan2(YB, XB))                   # both swivel elbows are turned to face each other along this line
Z_HOSE2_TOP = Z_BLOCK - 6.0 - 18.0 - FERRULE8_L + 6.0    # the free hose, between its ferrules
Z_HOSE2_LOW = Z_HOSE2_TOP - HOSE2_GAP
V.Z_ACC_PORT = Z_HOSE2_LOW - 29.0 - 11.0 - UNION_HEX_T   # the union's hexagon sits on the accumulator's port
G.UNION_HEX_T = UNION_HEX_T
X = ACC_X
# The accumulator is the buyer's choice (2026-12-14): the HYDAC ball, or our own piston accumulator
# (piston_accumulator.py). Each is built as a whole assembly in its own folder; everything else is the same.
ACCUMULATORS = {"ball": "front strut", "piston": "front strut piston accumulator"}
PISTON_ACC_Z0 = 2.0                                      # its gas valve's cap just off the floor, as drawn
sys.modules.setdefault("oleo_strut_v6", sys.modules[__name__])     # piston_accumulator imports this file by name


# ------------------------------------------------------------------ rod group
def rod():
    """Fox 1-1/4 in hollow shaft, used plain: no holes through its wall."""
    z0, z1 = V.Z_ROD, V.Z_FLANGE
    ro, ri = V.ROD_OD / 2, V.ROD_ID / 2
    body = turned([(ri, z0), (ro, z0, 0.8), (ro, z1, 0.8), (V.ROD_THREAD_D / 2, z1), (V.ROD_THREAD_D / 2, z1 - 12), (ri, z1 - 12, 0.6)])
    thread("rod", V.ROD_THREAD_D, 25.4 / 16, z1 - 11.5, z1 - 0.5, internal=True)
    return body


def piston_stem():
    """v4's stem with the oil way drilled through it: steel, welded into the rod end as Fox welds its own."""
    z_tip = V.Z_ROD - V.PISTON_STACK - V.POST_NUT.nut_m - 2
    return G.piston_stem() - features.cyl_z(STEM_HOLE, z_tip - 1, V.Z_ROD + 7)


def piston():
    """Fox 2.0 piston with bleed jets: plain holes right through, outside the shims."""
    z0 = V.Z_ROD - V.STEM_COLLAR_T - V.SHIM_STACK_T - V.PISTON_T
    body = G.piston()
    for i in range(BLEED_N):
        a = math.radians(30.0 + i * 360.0 / BLEED_N)
        body -= features.cyl_z(BLEED_D, z0 - 1, z0 + V.PISTON_T + 1, BLEED_R * math.cos(a), BLEED_R * math.sin(a))
    solids = body.solids()
    if len(solids) != 1:
        raise RuntimeError("piston fell into pieces")
    return solids[0]


def top_stem():
    """Rod top adapter in steel: screws into the rod, carries the top mount on its M16 thread, and ends in a
    male 37 degree flare for the hose. Bored right through."""
    zf, zs = V.Z_FLANGE, V.Z_UP_SHOULDER
    rt, rf, rp, rj = V.ROD_THREAD_D / 2, V.TOP_FLANGE_D / 2, PIN.d / 2, JIC6 / 2
    cone = (rj - (STEM_HOLE / 2 + 0.6)) / math.tan(math.radians(37.0))
    body = turned([(0, zf - 12), (rt, zf - 12, 1.0), (rt, zf - 1.5), (rt - 1.0, zf - 1.5), (rt - 1.0, zf),
                   (rf, zf, G.EDGE), (rf, zs, G.EDGE), (rp, zs), (rp, Z_NECK, 0.8), (rj, Z_NECK), (rj, Z_TIP - cone),
                   (STEM_HOLE / 2 + 0.6, Z_TIP), (0, Z_TIP)])
    body -= G.flats(G.FLANGE_FLAT_AF, zf + 1.5, zs + 1)
    body -= G.flats(NECK_AF, Z_NECK + 0.5, Z_NECK + NECK_L - 0.5)
    body -= features.cyl_z(STEM_HOLE, zf - 13, Z_TIP + 1)
    thread("top stem", PIN.d, PIN.pitch, V.Z_NUT_SEAT - 5, Z_NECK - 0.5)
    thread("top stem", V.ROD_THREAD_D, 25.4 / 16, zf - 11, zf - 2)
    thread("top stem", JIC6, 25.4 / 18, Z_NECK + NECK_L, Z_TIP - cone - 0.5)
    return body


def rod_group():
    z_post = V.Z_ROD - V.STEM_COLLAR_T
    parts = [("rod", rod()), ("piston stem", piston_stem())]
    parts += G.shims("compression", z_post - V.SHIM_STACK_T, True, V.SHIMS_COMP)
    parts += [("piston", piston()), ("piston wear band", G.wear_band())]
    parts += G.shims("rebound", z_post - V.SHIM_STACK_T - V.PISTON_T, False, V.SHIMS_REB)
    parts += [("piston nut", Pos(0, 0, V.Z_ROD - V.PISTON_STACK - V.POST_NUT.nut_m) * fasteners.hex_nut(V.POST_NUT.name)),
              ("bottom-out cushion", G.cushion()), ("top stem", top_stem())]
    return parts


# ------------------------------------------------------------------ body group
def _seal_z():
    """Heights in the seal head: wear ring pocket, buffer groove, rod seal groove, wiper pocket (each: bottom)."""
    z = V.Z_SEAL_HEAD
    zw = z + 1.0
    zb = zw + WEAR_RING_W + 2.5
    zr = zb + SEAL_GROOVE_W + 3.0
    zp = z + V.SEAL_HEAD_T - WIPER_W
    return zw, zb, zr, zp


def seal_head():
    z, T = V.Z_SEAL_HEAD, V.SEAL_HEAD_T
    r, B = V.ROD_OD / 2 + 0.15, V.BORE / 2
    zw, zb, zr, zp = _seal_z()
    if zp - (zr + SEAL_GROOVE_W) < 2.0:
        raise RuntimeError("seal head too short for its grooves")
    Gs, Wp, Wr = SEAL_GROOVE_D / 2, WIPER_GROOVE_D / 2, WEAR_RING_OD / 2
    body = turned([
        (r, z), (B, z, 0.6), (B, z + 2.5), (B - 2.3, z + 2.5), (B - 2.3, z + 6), (B, z + 6), (B, z + 8), (25.0, z + 8),
        (25.0, z + V.SEAL_HEAD_IN), (V.BODY_OD / 2, z + V.SEAL_HEAD_IN, 0.4), (V.BODY_OD / 2, z + T, 1.2),
        (Wp, z + T, 0.5), (Wp, zp), (r, zp),
        (r, zr + SEAL_GROOVE_W), (Gs, zr + SEAL_GROOVE_W), (Gs, zr), (r, zr),
        (r, zb + SEAL_GROOVE_W), (Gs, zb + SEAL_GROOVE_W), (Gs, zb), (r, zb),
        (r, zw + WEAR_RING_W), (Wr, zw + WEAR_RING_W), (Wr, zw), (r, zw)])
    body -= G.rim_slots(6, V.BODY_OD / 2, z + V.SEAL_HEAD_IN + 1.5, z + T + 1, start=30)
    thread("seal head", 50.0, 1.5, z + 9, z + V.SEAL_HEAD_IN - 1)
    G.MARKS["seal head top"] = {"z": z + T, "r_in": Wp + 0.7, "r_out": V.BODY_OD / 2 - 1.4}
    return body


def ptfe_seal(z_groove):
    """PTFE ring on the rod with a step on its oil side, and the O-ring behind it."""
    z0, z1 = z_groove + 0.1, z_groove + SEAL_GROOVE_W - 0.1
    ri, ro = V.ROD_OD / 2, V.ROD_OD / 2 + SEAL_RING_T
    ring = turned([(ri, z0 + 1.3), (ri + 0.7, z0 + 1.3), (ri + 0.7, z0), (ro, z0, 0.3), (ro, z1, 0.3), (ri, z1)])
    section = SEAL_GROOVE_D / 2 - ro - 0.1
    return ring, torus(SEAL_GROOVE_D - section, section, z_groove + SEAL_GROOVE_W / 2)


def seals():
    zw, zb, zr, zp = _seal_z()
    ri = V.ROD_OD / 2
    wear = features.ring(WEAR_RING_OD - 0.1, V.ROD_OD, zw + 0.1, zw + WEAR_RING_W - 0.1)
    wear -= Rot(0, 0, 75) * (Pos(17, 0, zw + WEAR_RING_W / 2) * (Rot(30, 0, 0) * Box(8, 0.8, 30)))        # scarf cut
    buf, buf_o = ptfe_seal(zb)
    rs, rs_o = ptfe_seal(zr)
    z1 = V.Z_SEAL_HEAD + V.SEAL_HEAD_T
    wiper = turned([(ri, zp + 0.05), (WIPER_GROOVE_D / 2 - 0.05, zp + 0.05, 0.4), (WIPER_GROOVE_D / 2 - 0.05, z1), (ri + 2.6, z1),
                    (ri + 1.2, z1 + 1.6, 0.4, "r"), (ri, z1 + 1.6)])
    return [("rod wear ring", wear), ("buffer seal", buf), ("buffer seal energiser", buf_o),
            ("rod seal", rs), ("rod seal energiser", rs_o), ("rod wiper", wiper)]


def topout():
    """Urethane bumper under the seal head with a steel washer below it: what the piston stack meets at full droop."""
    z1 = V.Z_SEAL_HEAD
    ri, ro = V.ROD_OD / 2 + 0.75, V.BORE / 2 - 2.0
    bumper = turned([(ri, z1 - BUMPER_L), (ro, z1 - BUMPER_L, 1.5, "r"), (ro - 1.2, z1 - BUMPER_L / 2), (ro, z1, 1.5, "r"), (ri, z1)])
    washer = features.ring(2 * ro, 2 * ri, z1 - BUMPER_L - BUMPER_WASHER, z1 - BUMPER_L - 0.02)
    return [("top-out bumper", bumper), ("top-out washer", washer)]


def body_group():
    zc = V.Z_LOW_SHOULDER + V.CAP_FLANGE_T
    return ([("body tube", G.body_tube()), ("end cap o-ring", torus(52.0, 2.0, zc + 1.0)), ("seal head", seal_head()),
             ("seal head o-ring", torus(V.BORE - 2.3, 2.3, V.Z_SEAL_HEAD + 4.25))] + seals() + topout()
            + [("end cap", G.end_cap())])


# ------------------------------------------------------------------ hose and its ends
def _swivel(toward):
    """-6 JIC female swivel hose end along X from the origin: nut over a 9/16-18 male, then the ferrule."""
    nut = Rot(0, 90, 0) * fittings.hex_prism(JIC6_HEX + 1.6, 16.0)
    nut -= features.cyl_x(JIC6 + 0.1, -1, 14.0) + features.cyl_x(HOSE_ID, 13.0, 17.0)
    end = nut + Pos(16.0 - 0.01, 0, 0) * G.ferrule(FERRULE_L, HOSE_OD)
    return end if toward > 0 else Rot(0, 0, 180) * end


def stem_hose_end():
    """90 degree -6 swivel hose end on the stem's flare: nut on the stem, the bend, then the ferrule towards the block."""
    cone = (JIC6 / 2 - (STEM_HOLE / 2 + 0.6)) / math.tan(math.radians(37.0))
    z0 = Z_TIP - cone - 9.0
    nut = Pos(0, 0, z0) * fittings.hex_prism(JIC6_HEX + 1.6, 14.0) - features.cyl_z(JIC6 + 0.1, z0 - 1, Z_TIP + 0.6)
    bend = features.cyl_z(12.0, Z_TIP + 0.6, Z_STEM_ELBOW) + features.cyl_x(12.0, 0.0, 18.0, z=Z_STEM_ELBOW)
    bend += features.box_at(-7.4, 7.4, -7.4, 7.4, Z_STEM_ELBOW - 7.4, Z_STEM_ELBOW + 7.4)         # the forged corner, square for a spanner
    bend -= features.cyl_z(HOSE_ID - 2.0, Z_TIP - 1, Z_STEM_ELBOW) + features.cyl_x(HOSE_ID - 2.0, 0, 19.0, z=Z_STEM_ELBOW)
    return Rot(0, 0, AIM) * (nut + bend + Pos(18.0 - 0.01, 0, Z_STEM_ELBOW) * G.ferrule(FERRULE_L, HOSE_OD))    # swivelled to face the block


def block_elbow():
    """Steel 90 degree adapter in the block's top port: SAE-8 O-ring boss male, -6 JIC male towards the strut."""
    z = Z_BLOCK_TOP
    body = features.cyl_z(G.JIC8, z - 11.0, z + 0.01) + Pos(0, 0, z) * fittings.hex_prism(G.ADAPTER_HEX, 6.0)
    body += features.cyl_z(16.0, z + 5.99, Z_BLOCK_ELBOW) + features.cyl_x(JIC6, -ELBOW_REACH, 0, z=Z_BLOCK_ELBOW)
    body += features.box_at(-9.6, 9.6, -9.6, 9.6, Z_BLOCK_ELBOW - 9.6, Z_BLOCK_ELBOW + 9.6)        # the forged corner
    body -= features.cyl_z(STEM_HOLE, z - 12, Z_BLOCK_ELBOW) + features.cyl_x(STEM_HOLE, -ELBOW_REACH - 1, 0, z=Z_BLOCK_ELBOW)
    thread("block elbow", G.JIC8, 25.4 / 16, z - 10, z - 1.5, x=XB, y=YB, internal=False)
    return Pos(XB, YB, 0) * (Rot(0, 0, AIM) * body)          # turned in its port to face the strut


def _hose_ends():
    xs = 18.0 + FERRULE_L - 6.0                                  # just inside the stem end's ferrule
    xe = XB - ELBOW_REACH + 14.0 - 16.0 - FERRULE_L + 6.0        # just inside the block end's ferrule
    return xs, xe


def hose_route():
    """-> (centre-line points, bend radius). The two elbows face each other, so the hose lies in one upright plane:
    straight out of each crimp shell for a hose diameter, then an S of two arcs that takes up the drop."""
    xs, xe = _hose_ends()
    ux, uy = math.cos(math.radians(AIM)), math.sin(math.radians(AIM))
    back = XB - xe
    return features.hose_s_bend((ux * xs, uy * xs, Z_STEM_ELBOW), (XB - ux * back, YB - uy * back, Z_BLOCK_ELBOW),
                                (ux, uy, 0), 6.0 + HOSE_OD)


def hose_points():
    return hose_route()[0]


def block_hose_end():
    return Pos(XB, YB, 0) * (Rot(0, 0, AIM) * (Pos(-ELBOW_REACH + 14.0, 0, Z_BLOCK_ELBOW) * _swivel(-1)))


# ------------------------------------------------------------------ valve block
def _place():
    """The block's own frame onto the panel: its length up the panel (strut port on top), its valves along -Y,
    its back on the panel, its plugged face out."""
    return Pos(BLOCK_X0, SLAB_Y0, SLAB_Z0) * Rot(0, 90, 0)


def valve_block():
    """6061 slab, 44 thick. All three Sun cavities enter one long face, side by side. Their noses open into one
    drilling from the strut's port (the top end). Each side port has a drilling out to the front face, closed by
    a plug, which a second lengthwise drilling (plugged at the top end) joins to the accumulator's port (the
    bottom end). The oil's path and the 8 mm drillings are the old block's. Two M6 screws hold it to the panel."""
    x0, x1, t, zc = SLAB_X0, SLAB_X1, SLAB_T, SLAB_ZC
    body = features.box_at(x0, x1, -SLAB_FACE, SLAB_BACK, 0.0, t)
    body = fillet(body.edges().filter_by(Axis.Z), 3.0)
    body = chamfer(body.edges().group_by(Axis.Z)[0] + body.edges().group_by(Axis.Z)[-1], 1.0)
    for _, x, cav in SLAB_CARTS:
        body -= Pos(x, 0, 0) * H._cavity(-SLAB_FACE, cav, zc)
        y2 = -SLAB_FACE + H.CAV[cav]["port2"]
        body -= features.cyl_z(DRILL_D, zc, t + 1, x=x, y=y2) + features.cyl_z(PLUG_HEAD_D, t - 6.0, t + 1, x=x, y=y2)
    body -= features.cyl_x(NOSE_D, x0 - 1, SLAB_PITCH + H.CAV_PORT1_D / 2, y=NOSE_Y, z=zc)
    body -= features.cyl_x(G.JIC8, x0 - 1, x0 + PORT_DEPTH, y=NOSE_Y, z=zc)
    body -= features.cyl_x(DRILL_D, x0 - 1, x1 - PORT_DEPTH + 4.0, y=SLAB_Y_SIDE, z=SLAB_Z_SIDE)
    body -= features.cyl_x(PLUG_HEAD_D, x0 - 1, x0 + 6.0, y=SLAB_Y_SIDE, z=SLAB_Z_SIDE)
    body -= features.cyl_x(G.JIC8, x1 - PORT_DEPTH, x1 + 1, y=SLAB_Y_SIDE, z=SLAB_Z_ACC)
    for x, y in _screw_xy():
        body -= features.cyl_z(6.6, -1, t + 1, x=x, y=y) + features.cyl_z(11.0, t - 6.5, t + 1, x=x, y=y)
    solids = body.solids()
    if len(solids) != 1:
        raise RuntimeError("valve block fell into pieces")
    thread("valve block", G.JIC8, 25.4 / 16, Z_BLOCK_TOP - PORT_DEPTH + 1, Z_BLOCK_TOP - 1, x=XB, y=YB, internal=True)
    thread("valve block", G.JIC8, 25.4 / 16, Z_BLOCK + 1, Z_BLOCK + PORT_DEPTH - 1, x=X_ACC_PORT, internal=True)
    G.MARKS["valve block"] = {"x0": BLOCK_X0, "x1": BLOCK_X0 + t, "y0": SLAB_Y0 - SLAB_FACE, "y1": SLAB_Y0 + SLAB_BACK,
                              "z0": Z_BLOCK, "z1": Z_BLOCK_TOP, "x_valves": XB, "x_side": BLOCK_X0 + SLAB_Z_SIDE,
                              "z_valves": {n: SLAB_Z0 - x for n, x, _ in SLAB_CARTS}, "y_strut_port": YB,
                              "x_acc_port": X_ACC_PORT}
    return _place() * solids[0]


def _screw_xy():
    return ((-SLAB_PITCH / 2, -10.5), (SLAB_PITCH / 2, -10.5))       # between the cavities, clear of both drillings


def _adapter(jic_d, bore):
    """Straight steel adapter along +x from a port face at x = 0: SAE-8 O-ring boss male in the port, a 7/8 in
    hexagon, then a 37 degree flare male."""
    a = features.cyl_x(G.JIC8, -11.0, 0.01) + Rot(0, 90, 0) * fittings.hex_prism(G.ADAPTER_HEX, 6.0) + features.cyl_x(jic_d, 5.99, 20.0)
    return a - features.cyl_x(bore, -12, 21)


def _swivel8():
    """-8 JIC female swivel hose end along +x from the origin: nut over a 3/4-16 male, then the ferrule."""
    nut = Rot(0, 90, 0) * fittings.hex_prism(G.ADAPTER_HEX + 1.6, 18.0)
    nut -= features.cyl_x(G.JIC8 + 0.1, -1, 15.0) + features.cyl_x(HOSE8_ID, 14.0, 19.0)
    keep, G.FERRULE_D = G.FERRULE_D, FERRULE8_D
    end = nut + Pos(18.0 - 0.01, 0, 0) * G.ferrule(FERRULE8_L, HOSE8_OD)
    G.FERRULE_D = keep
    return end


def hose2_points(x_low=None, z_low=None):
    """The accumulator's hose: down from the block's port to (x_low, z_low), where its lower ferrule ends."""
    x_low, z_low = (X if x_low is None else x_low), (Z_HOSE2_LOW if z_low is None else z_low)
    return hose2_route(x_low, z_low)[0]


def hose2_route(x_low=None, z_low=None):
    """-> (centre-line points, bend radius): straight down out of the block's crimp shell for a hose diameter, an S
    across to the accumulator's axis, straight into its shell. Dead straight when the accumulator hangs in line."""
    x_low, z_low = (X if x_low is None else x_low), (Z_HOSE2_LOW if z_low is None else z_low)
    return features.hose_s_bend((X_ACC_PORT, 0, Z_HOSE2_TOP), (x_low, 0, z_low), (0, 0, -1), 6.0 + HOSE8_OD)


def block_parts(x_low=None, z_low=None):
    x_low, z_low = (X if x_low is None else x_low), (Z_HOSE2_LOW if z_low is None else z_low)
    at, t, zc = _place(), SLAB_T, SLAB_ZC
    out = [("valve block", valve_block())]
    names = {"needle": ("needle cartridge", "needle knob"), "relief": ("relief cartridge", "relief adjuster"),
             "orifice": ("orifice check cartridge", None)}
    reach = {"needle": H.NEEDLE_OUT, "relief": H.RELIEF_OUT, "orifice": ORIFICE_OUT}
    for key, x, cav in SLAB_CARTS:
        body, adj = H._cartridge(-SLAB_FACE, cav, zc, reach[key], knob=(key == "needle"))
        back = at * Pos(x - H.X, 0, 0)                       # v5 draws them out at its own accumulator's place
        out.append((names[key][0], back * body))
        if names[key][1]:
            out.append((names[key][1], back * adj))
    for i, (_, x, cav) in enumerate(SLAB_CARTS, 1):
        out.append((f"block plug {i}", at * features.cyl_z(PLUG_HEAD_D - 0.1, t - 5.98, t - 0.4, x=x, y=-SLAB_FACE + H.CAV[cav]["port2"])))
    out.append(("block plug 4", at * features.cyl_x(PLUG_HEAD_D - 0.1, SLAB_X0 + 0.4, SLAB_X0 + 5.98, y=SLAB_Y_SIDE, z=SLAB_Z_SIDE)))
    screw = fasteners.socket_head_screw(SLAB_SCREW, 60)
    b = screw.bounding_box()
    if abs(b.min.Z) < abs(b.max.Z):                          # head on top, in its counterbore
        screw = Rot(180, 0, 0) * screw
        b = screw.bounding_box()
    for i, (x, y) in enumerate(_screw_xy(), 1):
        out.append((f"block screw {i}", at * (Pos(x, y, t - 0.5 - b.max.Z) * screw)))
        out.append((f"block spacer {i}", at * (Pos(x, y, 0) * features.ring(12.0, 6.6, -BLOCK_STANDOFF, 0.0))))
    # the accumulator's line: adapter in the bottom port, hose, and a swivel on the union standing on the accumulator
    out.append(("accumulator port adapter", at * (Pos(SLAB_X1, SLAB_Y_SIDE, SLAB_Z_ACC) * _adapter(G.JIC8, 10.0))))
    out.append(("accumulator hose end 1", at * (Pos(SLAB_X1 + 6.0, SLAB_Y_SIDE, SLAB_Z_ACC) * _swivel8())))
    out.append(("accumulator hose", features.hose(hose2_points(x_low, z_low), HOSE8_OD, HOSE8_ID, straight_ends=True)))
    out.append(("accumulator hose end 2", Pos(x_low, 0, z_low - 29.0 - 11.0) * (Rot(0, -90, 0) * _swivel8())))
    return out


def heat_shield(z_gas):
    """Reflective sheet standing SHIELD_GAP off the shell (how it is fixed is not drawn: it clips to the clamp
    band). It goes on whichever side faces the heat on the car; drawn towards +Y, clear of the bracket and the clamp's ears."""
    r = ACC_D / 2 + G.CLAMP_T + SHIELD_GAP
    sheet = features.ring(2 * (r + WRAP_T), 2 * r, z_gas + 8.0, z_gas + ACC_SHELL_H - 6.0)
    sheet &= features.box_at(-(r + 5), -r * math.cos(math.radians(SHIELD_HALF_ANGLE)), -(r + 5), r + 5, z_gas, z_gas + ACC_SHELL_H)
    return Pos(X, 0, 0) * (Rot(0, 0, -115) * sheet.solids()[0])     # centred 65 degrees round from +X


# ------------------------------------------------------------------ droop limit
Z_PLATE = V.Z_SEAT + V.SEAT_T                 # underside of the anchor plate = top of the chassis seat
Z_STRAP_UP = Z_PLATE - CLEVIS_DROP            # upper strap bolt
Z_STRAP_LOW = Z_STRAP_UP - (STRAP_L - STRAP_TIGHT)   # lower strap bolt: the strap is straight at STRAP_TIGHT of droop
Y_STRAP = -STRAP_R                            # the strap parts are drawn on the -Y side, then turned to their side
STRAP_TURN = -90.0                            # about the strut axis: -90 puts them on -X, opposite the accumulator.
#                                               Which side on the car (fore or aft of the coil) is chosen at the car.


def strap_length():
    """(bolt to bolt at ride height, strap length, how far before the strut's own stop it goes tight)."""
    return Z_STRAP_UP - Z_STRAP_LOW, STRAP_L, (V.OPEN - V.RIDE_LENGTH) - STRAP_TIGHT


def chassis_seat():
    """The chassis spring seat (stand-in ring), its own thickness: v1 draws it up to the turret's base."""
    body = features.ring(V.TURRET_FLANGE_D + 20.0, V.TURRET_OPENING, V.Z_SEAT, Z_PLATE)
    return body - features.holes(V.STUDS_XY, V.STUD.clearance("medium"), V.Z_SEAT - 1, V.SEAT_T + 2)


def anchor_plate():
    """Laser-cut plate clamped between the chassis spring seat and the turret by the turret's own four studs. Its
    ear rests on the seat as far as the seat reaches and carries the clevis just beyond the seat's edge, so the
    strap's pull goes into the chassis as a push on the seat."""
    z0, z1 = Z_PLATE, Z_PLATE + ANCHOR_T
    y_join = -math.sqrt((V.TURRET_FLANGE_D / 2) ** 2 - (EAR_W / 2) ** 2)      # where the ear's sides meet the ring
    ear = extrude(Pos(0, (y_join + 12 - EAR_R) / 2, z0) * RectangleRounded(EAR_W, y_join + 12 + EAR_R, 14.0), amount=ANCHOR_T)
    body = features.cyl_z(V.TURRET_FLANGE_D, z0, z1) + ear
    body -= features.cyl_z(V.TURRET_OPENING, z0 - 1, z1 + 1)
    body -= features.holes(V.STUDS_XY, V.STUD.clearance("medium"), z0 - 1, ANCHOR_T + 2)
    body -= features.cyl_z(UNF.clr_close, z0 - 1, z1 + 1, y=Y_STRAP)
    return body.solids()[0]


def clevis():
    """Adjustable clevis on its threaded shank (Kartek KTKSCLV4130, drawn to assumed sizes)."""
    zb, half = Z_STRAP_UP, CLEVIS_W / 2
    z_bridge = zb + 20.0
    body = features.box_at(-CLEVIS_X / 2, CLEVIS_X / 2, Y_STRAP - half, Y_STRAP + half, zb - 16.0, z_bridge + 8.0)
    body -= features.box_at(-CLEVIS_X, CLEVIS_X, Y_STRAP - half + CLEVIS_EAR_T, Y_STRAP + half - CLEVIS_EAR_T, zb - 17.0, z_bridge)
    body -= features.cyl_y(UNF.clr_close, Y_STRAP - half - 1, Y_STRAP + half + 1, z=zb)
    body += features.cyl_z(UNF.d, z_bridge + 7.9, z_bridge + 8.0 + SHANK_L, y=Y_STRAP)
    turn = math.radians(STRAP_TURN)                          # where the shank ends up once the strap parts are turned
    thread("strap clevis", UNF.d, UNF.pitch, z_bridge + 12.0, z_bridge + 7.0 + SHANK_L,
           x=round(-Y_STRAP * math.sin(turn), 3), y=round(Y_STRAP * math.cos(turn), 3))
    return body.solids()[0]


def clevis_hardware():
    """Jam nut and washer each side of the plate (they set the strap's length), the strap bolt, its lock nut and
    the two spacers that centre the strap's end in the clevis."""
    half = CLEVIS_W / 2
    washer, jam = fasteners.inch_washer(UNF.name), fasteners.inch_hex_nut(UNF.name, "jam")
    z_top = Z_PLATE + ANCHOR_T
    gap = (CLEVIS_W - 2 * CLEVIS_EAR_T - END_T) / 2
    spacer = features.ring(22.0, UNF.clr_close, 0, gap - 0.2)
    y_in = Y_STRAP + half                                    # the clevis face nearest the coil: the bolt's head goes here
    out = [("clevis washer 1", Pos(0, Y_STRAP, z_top) * washer),
           ("clevis jam nut 1", Pos(0, Y_STRAP, z_top + UNF.washer_t) * jam),
           ("clevis washer 2", Pos(0, Y_STRAP, Z_PLATE - UNF.washer_t) * washer),
           ("clevis jam nut 2", Pos(0, Y_STRAP, Z_PLATE - UNF.washer_t - UNF.jam_m) * jam),
           ("strap upper bolt", Pos(0, y_in, Z_STRAP_UP) * Rot(-90, 0, 0) * fasteners.inch_hex_bolt(UNF.name, 50.8)),
           ("strap upper nut", Pos(0, Y_STRAP - half, Z_STRAP_UP) * Rot(90, 0, 0) * fasteners.inch_hex_nut(UNF.name, "lock")),
           ("strap spacer 1", Pos(0, Y_STRAP + END_T / 2 + 0.1, Z_STRAP_UP) * Rot(-90, 0, 0) * spacer),
           ("strap spacer 2", Pos(0, Y_STRAP - END_T / 2 - 0.1, Z_STRAP_UP) * Rot(90, 0, 0) * spacer)]
    return out


def _tab_faces():
    """y of the axle bracket's four tab faces, from the coil outwards."""
    return (Y_STRAP + TAB_GAP / 2 + TAB_T, Y_STRAP + TAB_GAP / 2, Y_STRAP - TAB_GAP / 2, Y_STRAP - TAB_GAP / 2 - TAB_T)


def axle_bracket():
    """Welded bracket on the axle: two tabs that hold the strap's lower bolt in double shear, closed at the sides
    by two plates that run in under the spring seat. Shown against the model's stand-in seat; on the car it is
    fitted and welded to the axle's spring seat and tube."""
    za = V.Z_AXLE_PLATE
    z_under = za - 6.0                                       # underside of the spring seat
    z_top = Z_STRAP_LOW + TAB_EDGE
    y0, y1, y2, y3 = _tab_faces()
    xs = TAB_W / 2
    tabs = features.box_at(-xs, xs, y1, y0, z_under, z_top) + features.box_at(-xs, xs, y3, y2, z_under, z_top)
    tabs -= features.cyl_y(UNF.clr_normal, y3 - 1, y0 + 1, z=Z_STRAP_LOW)
    profile = [(-GUSSET_IN, z_under - GUSSET_DEEP), (y3, z_under - GUSSET_DEEP), (y3, z_top), (y0, z_top),
               (y0 + 6.0, z_under), (-GUSSET_IN, z_under)]
    side = extrude(Plane.YZ * Polygon(*profile, align=None), amount=SIDE_T)
    x_min = side.bounding_box().min.X                        # whichever way the sketch plane extrudes
    body = tabs + Pos(xs - x_min, 0, 0) * side + Pos(-xs - SIDE_T - x_min, 0, 0) * side
    return body.solids()[0]


def axle_bracket_hardware():
    y0, y1, y2, y3 = _tab_faces()
    washer = features.ring(UNF.washer_od, UNF.washer_id, 0, (TAB_GAP - END_T) / 2 - 0.2)
    return [("strap lower bolt", Pos(0, y0, Z_STRAP_LOW) * Rot(-90, 0, 0) * fasteners.inch_hex_bolt(UNF.name, 38.1)),
            ("strap lower nut", Pos(0, y3, Z_STRAP_LOW) * Rot(90, 0, 0) * fasteners.inch_hex_nut(UNF.name, "lock")),
            ("strap washer 1", Pos(0, Y_STRAP + END_T / 2 + 0.1, Z_STRAP_LOW) * Rot(-90, 0, 0) * washer),
            ("strap washer 2", Pos(0, Y_STRAP - END_T / 2 - 0.1, Z_STRAP_LOW) * Rot(90, 0, 0) * washer)]


def _strap_end(z_bolt, up):
    """One of the strap's steel ends, hanging in the plane the bolt lets it swing in: `up` = it points up."""
    d = 1 if up else -1
    za, zb = sorted((z_bolt - d * END_TAIL, z_bolt + d * END_LEAD))
    body = features.box_at(-END_W / 2, END_W / 2, Y_STRAP - END_T / 2, Y_STRAP + END_T / 2, za, zb)
    body = fillet(body.edges().filter_by(Axis.Y), 6.0)
    return body - features.cyl_y(END_HOLE, Y_STRAP - END_T, Y_STRAP + END_T, z=z_bolt)


def limit_strap():
    """The strap at ride height. Its steel ends hang in line with the bolts; the slack webbing between them
    (STRAP_TIGHT more than the gap) bows outwards, away from the coil. Returns (webbing, lower end, upper end)."""
    low, up = _strap_end(Z_STRAP_LOW, True), _strap_end(Z_STRAP_UP, False)
    za, zb = Z_STRAP_LOW + END_LEAD, Z_STRAP_UP - END_LEAD            # where the webbing leaves each end
    chord, free = zb - za, STRAP_L - 2 * END_LEAD
    lo, hi = 1e-3, math.pi - 1e-3
    for _ in range(60):                                   # half-angle of the arc: length / chord = a / sin a
        a = (lo + hi) / 2
        lo, hi = (a, hi) if a / math.sin(a) < free / chord else (lo, a)
    radius = chord / (2 * math.sin(a))
    bulge = radius * (1 - math.cos(a))
    zm = (za + zb) / 2
    path = ThreePointArc((0, Y_STRAP, za), (0, Y_STRAP - bulge, zm), (0, Y_STRAP, zb))
    plane = Plane(origin=path @ 0, x_dir=(1, 0, 0), z_dir=path % 0)
    web = sweep(plane * Rectangle(STRAP_W, STRAP_T), path)
    for z0, z1 in ((Z_STRAP_LOW + 21.0, za + 3.0), (zb - 3.0, Z_STRAP_UP - 18.0)):     # where it is sewn round each end
        web += features.box_at(-STRAP_W / 2, STRAP_W / 2, Y_STRAP - STRAP_T / 2, Y_STRAP + STRAP_T / 2, z0, z1)
    web = web - low - up
    return max(web.solids(), key=lambda x: x.volume), low, up, bulge


# ------------------------------------------------------------------ build
def piston_accumulator_side():
    """The piston accumulator on the block's panel, hanging on the second hose: -> its parts, where the hose's lower
    end is, and what the render scene needs to know."""
    import piston_accumulator as PA
    xt = PANEL_X - PA.PANEL_X                              # its clamps' backs on the panel
    at = Pos(xt, 0, PISTON_ACC_Z0)
    z_low = PISTON_ACC_Z0 + PA.Z_PORT_FACE + 6.0 + 29.0 + 11.0        # the swivel sits 6 off the port face, as on the block
    G.MARKS["accumulator tube"] = {"x": xt, "r": PA.TUBE_OD / 2, "z0": PISTON_ACC_Z0 + PA.Z_TUBE, "z1": PISTON_ACC_Z0 + PA.Z_TUBE + PA.TUBE_L,
                                   "z_piston": PISTON_ACC_Z0 + PA.Z_PISTON, "z_clamps": [PISTON_ACC_Z0 + z for z in PA.Z_CLAMPS],
                                   "z_bottom": PISTON_ACC_Z0, "z_port": PISTON_ACC_Z0 + PA.Z_PORT_FACE}
    return [(n, at * shape) for n, shape in PA.accumulator_parts()], xt, z_low


def build(folder, accumulator="ball"):
    G.THREADS.clear()
    G.MARKS.clear()
    rg, bg = rod_group(), body_group()
    G.GROUPS["rod_group"] = [n for n, _ in rg]
    G.GROUPS["body_group"] = [n for n, _ in bg]
    parts = rg + bg
    parts += G.mount_stack("lower", V.Z_LOW_SHOULDER, V.AXLE_PLATE_T, up=False)
    parts += G.mount_stack("upper", V.Z_UP_SHOULDER, V.TURRET_PLATE_T, up=True)
    if accumulator == "ball":
        acc, z_gas = G.accumulator()
        x_low = z_low = None
    else:
        gas_side, x_low, z_low = piston_accumulator_side()
    parts += [("stem hose end", stem_hose_end()),
              ("hose", features.hose(hose_points(), HOSE_OD, HOSE_ID, straight_ends=True)),
              ("block hose end", block_hose_end()), ("block elbow", block_elbow())]
    parts += block_parts(x_low, z_low)
    r1, r2 = hose_route()[1], hose2_route(x_low, z_low)[1]
    print(f"hoses: strut hose bends at {r1:.0f} mm radius (minimum {HOSE_MIN_BEND:.0f}), elbows turned {AIM:.1f} deg to face each other; "
          + ("accumulator hose hangs straight" if math.isinf(r2) else f"accumulator hose bends at {r2:.0f} mm (minimum {HOSE8_MIN_BEND:.0f})"))
    if r1 < HOSE_MIN_BEND or r2 < HOSE8_MIN_BEND:
        raise RuntimeError("a hose is bent tighter than its minimum bend radius")
    if accumulator == "ball":
        parts += [("valve union", G.valve_union()), ("accumulator", acc)]
        parts += G.accumulator_internals()
        parts += [("gas valve", G.gas_valve(z_gas)), ("gas valve cap", G.gas_valve_cap(z_gas)), ("accumulator heat shield", heat_shield(z_gas))]
        to_panel = Pos(X, 0, 0) * Rot(0, 0, 180) * Pos(-X, 0, 0)       # the bracket on the panel's side of the shell
        parts += G.accumulator_clamp(z_gas) + [(n, to_panel * shape) for n, shape in G.accumulator_bracket(z_gas)]
    else:
        parts += gas_side
    if STRAP_ANCHORS:
        web, end_low, end_up, _bulge = limit_strap()
        strap = [("limit strap", web), ("strap end lower", end_low), ("strap end upper", end_up),
                 ("strap anchor plate", anchor_plate()), ("strap clevis", clevis()), ("strap axle bracket", axle_bracket())]
        strap += clevis_hardware() + axle_bracket_hardware()
        parts += [(n, Rot(0, 0, STRAP_TURN) * shape) for n, shape in strap]
    parts += [("front turret", V.turret()), ("turret securing ring", G.securing_ring()),
              ("chassis spring seat", chassis_seat() if STRAP_ANCHORS else V.chassis_seat()), ("coil spring", V.spring()),
              ("axle shock bracket", V.axle_bracket()), ("axle spring seat", V.axle_spring_seat())]
    nut = fasteners.hex_nut(V.STUD.name)
    for i, (x, y) in enumerate(V.STUDS_XY, 1):
        parts.append((f"turret nut {i}", Pos(x, y, V.Z_TURRET + V.TURRET_RING_T) * nut))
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
    extra = {} if accumulator == "ball" else {"accumulator": "piston", "ACC_X": x_low, "hose2_points": hose2_points(x_low, z_low)}
    return rows, bad, [n for n, _ in parts], list(G.THREADS), dict(G.MARKS), extra


def main():
    print(f"gas {RIDE_BAR:.1f} bar -> lift {LIFT:.1f} mm on a {COIL_RATE:.0f} N/mm coil")
    print(f"strut: closed {V.CLOSED:.1f}  open {V.OPEN:.1f}  ride {V.RIDE_LENGTH:.1f}  bump {V.BUMP_TRAVEL:.1f}  droop {V.OPEN - V.RIDE_LENGTH:.1f}")
    print(f"body tube {BODY_OD} x {V.BORE} bore: wall {(BODY_OD - V.BORE) / 2:.2f}, {(BODY_OD - 50.0) / 2:.2f} under the end threads")
    print(f"seal head {V.SEAL_HEAD_T:.0f} long; valve block {BLOCK_H:.0f} x {SLAB_FACE + SLAB_BACK:.0f} x {SLAB_T:.0f} flat on the panel "
          f"at x = {PANEL_X:.0f}, {BLOCK_STANDOFF:.1f} off it on spacers; accumulator port {V.Z_ACC_PORT:.0f} above the lower pin's end")
    if STRAP_ANCHORS:
        chord, strap, margin = strap_length()
        print(f"limit strap {strap:.1f} mm ({chord:.1f} between bolts at ride height): tight at {STRAP_TIGHT:.0f} mm of droop, "
              f"{margin:.1f} before the strut tops out; lower bolt {Z_STRAP_LOW - V.Z_AXLE_PLATE:.1f} above the axle seat")
    rows, bad, names, threads, marks, _ = build(HERE / ACCUMULATORS["ball"])
    front_base = G.layout(names)                          # v4's list (turret, spring, weld sizes) read from v6's constants
    print("--- the same with the piston accumulator")
    _, bad_p, names_p, threads_p, marks_p, extra_p = build(HERE / ACCUMULATORS["piston"], "piston")
    keys = ("STROKE ROD_OD ROD_ID BORE BODY_OD CLOSED OPEN RIDE_LENGTH BUMP_TRAVEL Z_LOW_SHOULDER Z_UP_SHOULDER Z_FLOOR Z_SEAL_HEAD "
            "Z_TUBE_TOP Z_FLANGE Z_ROD Z_NUT_SEAT Z_ACC_PORT Z_AXLE_PLATE Z_SPRING_TOP Z_SEAT Z_TURRET ACC_X ACC_D ACC_SHELL_H SPRING_RIDE_L").split()
    front = front_base
    front.update({k: getattr(V, k) for k in keys})
    front.update(G.GROUPS, RIDE_BAR=RIDE_BAR, LIFT=LIFT, GAS_RIDE_CC=GAS_RIDE_CC, BLEED_N=BLEED_N, BLEED_D=BLEED_D, Z_TIP=Z_TIP,
                 Z_STEM_ELBOW=Z_STEM_ELBOW, Z_BLOCK=Z_BLOCK, BLOCK_H=BLOCK_H, hose_points=hose_points(), HOSE_OD=HOSE_OD, HOSE_ID=HOSE_ID,
                 PANEL_X=PANEL_X, XB=XB, YB=YB, X_ACC_PORT=X_ACC_PORT, hose2_points=hose2_points(), HOSE8_OD=HOSE8_OD, HOSE8_ID=HOSE8_ID,
                 STRAP_ANCHORS=STRAP_ANCHORS, STRAP_TIGHT=STRAP_TIGHT)
    if STRAP_ANCHORS:
        front.update(strap_length=strap_length()[1], STRAP_R=STRAP_R, Z_STRAP_UP=Z_STRAP_UP, Z_STRAP_LOW=Z_STRAP_LOW,
                     Z_PLATE=Z_PLATE, ANCHOR_T=ANCHOR_T, STRAP_BULGE=limit_strap()[3], STRAP_TURN=STRAP_TURN)
    out = {ACCUMULATORS["ball"]: {"parts": names, "threads": threads, "marks": marks},
           ACCUMULATORS["piston"]: dict({"parts": names_p, "threads": threads_p, "marks": marks_p}, **extra_p), "front": front}
    (HERE / "layout.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 1 if bad or bad_p else 0


if __name__ == "__main__":
    sys.exit(main())
