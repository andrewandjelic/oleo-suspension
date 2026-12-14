"""Oleo-pneumatic strut for the front of a classic Defender 110, version 4: v3 (oleo_suspension/v3)
tuned for small bumps, with every new part a catalogue part where one exists:

  - a valve at the accumulator: HYDAC DRV-12-01.X/12 (part 705546), an inline needle valve with a
    free-flow check, SAE-8 ports. Oil going to the accumulator is throttled by the knob; oil coming
    back lifts the check. It stands on the accumulator's oil port on an SAE-8 union, with a
    90 degree SAE-8 to -8 JIC elbow on top;
  - the line goes up a size to pass the flow: a -8 banjo on the M16 stem, a 1/2 in two-wire
    hydraulic hose (4000 psi) with -8 JIC swivel ends, and two cross drillings in the stem;
  - the accumulator moves out to 270 mm from the strut and up 22 mm, so the hose runs nearly
    straight into the elbow;
  - a low-friction rod seal: CRC KR-12502, bronze-filled PTFE on an O-ring, for a 1.250 in rod.
    It needs its own groove (1.671 in across, 0.166 in wide): cut in the Fox head if it has
    the metal, or the head is turned new to the Fox head's outside shape. The seal's rod tolerance is 1.247 to 1.250 in and the
    Fox shaft is listed at 1.240 in: that fit is not confirmed;
  - a bypass zone: four shallow grooves cut in the body bore round the piston's ride position, so
    oil slips past the piston for the first quarter of travel either way.

Sizes not in the parameter block below come from v1 (oleo_suspension/v1/oleo_front_corner.py).

    python oleo_suspension/v4/oleo_strut_detailed.py

Writes two folders beside this file, "remote reservoir" and "gas in rod", and layout.json (key
heights, thread zones, the hose's path and where labels and welds go) for the renders and the web
viewer. Threads are drawn plain at their nominal diameter (so nuts and holes check cleanly); the
renders cut them.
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

_spec = importlib.util.spec_from_file_location("oleo_v1_front", HERE.parent / "v1" / "oleo_front_corner.py")
V = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(V)

# ----------------------------- PARAMETERS (mm) -----------------------------
EDGE = 0.6              # general edge break on turned parts
SHIM_T = 0.30           # one valve shim (Fox sells 0.15 to 0.5)
SPANNER_SLOT_W = 5.0    # C-spanner slots in the seal head and end cap rims
SPANNER_SLOT_D = 2.5    # their depth
STEM_FLAT_AF = 11.0     # two flats on each stem tip, to hold it while the nut is done up
STEM_FLAT_L = 7.0       # their length
FLANGE_FLAT_AF = 38.0   # two spanner flats on the rod top adapter's flange
KIDNEY_R_IN = 12.6      # piston compression ports (kidney slots): inner radius
KIDNEY_R_OUT = 18.6     # outer radius
KIDNEY_SPAN = 44.0      # degrees each
REBOUND_PORT_D = 4.5    # piston rebound ports, 3 of them
REBOUND_PORT_R = 14.5   # their pitch radius
POCKET_DEPTH = 3.0      # feed pockets that let oil reach a port past the other side's shims
BAND_GAP = 1.2          # split in the piston wear band
ACC_WALL = 5.0          # HYDAC shell wall (not published; from the cutaway picture's proportions)
ACC_END_WALL = 9.0      # shell thickness at the two ends
ACC_DIAPHRAGM_T = 2.5   # diaphragm thickness
ACC_RING_W = 3.0        # diaphragm clamp ring, radial
ACC_RING_H = 9.0        # diaphragm clamp ring, height
ACC_BUTTON_D = 22.0     # valve plate in the diaphragm's crown
ACC_DIAPHRAGM_GAP = 2.0 # room between the diaphragm and the shell when the gas has pushed it right up
ACC_NOMINAL_CC = 320.0  # HYDAC: nominal volume of the 0.32 l size
GAS_RIDE_CC = 190.0     # gas at ride height in the page's standard setup
V.ACC_SHELL_H = 93.0    # HYDAC's US brochure for this version: shell 3.66 in high (v1 holds the EN sheet's 95)
V.ACC_HEX_AF = 36.0     # and a 1.42 in (36 mm) hexagon on the oil port, 0.83 in (21 mm) high
ACC_PORT_D = 19.05      # HYDAC E4 "S" oil port: 3/4-16 UNF female (SAE-8 O-ring boss)
ACC_PORT_TPI = 16.0
ADAPTER_HEX = 22.2      # SAE-8 and -8 JIC fitting hexagons, 7/8 in
JIC8 = 19.05            # 3/4-16 UNF: the -8 JIC male thread and the SAE-8 port are the same thread
LINE_BORE = 9.9         # Brennan -8 adapters: 0.391 in drill
# the valve: HYDAC DRV-12-01.X/12, dimensions from HYDAC's DV/DRV catalogue sheet (SAE size 12 row)
VALVE_L = 73.0          # F: body length
VALVE_AF = 35.0         # SW: body across flats
VALVE_SPINDLE_E = 44.0  # E: from the inlet (A) end to the spindle
VALVE_BOSS_H = 20.0     # C: port centreline to the top of the body's boss
VALVE_CLOSED_H = 82.3   # B: port centreline to the top of the knob, valve closed
VALVE_KNOB_D = 38.0     # G: knob diameter
VALVE_NECK_D = 22.5     # the spindle housing's Pg16 thread
VALVE_BOSS_D = 28.0     # boss on the body (from the catalogue photograph's proportions)
VALVE_KNOB_H = 31.0     # knob height (from the photograph's proportions)
UNION_HEX_T = 6.0       # SAE-8 union: hexagon thickness (assumed)
ELBOW_RISE = 24.0       # 90 degree elbow: valve face to the JIC centreline (assumed)
ELBOW_REACH = 30.0      # and from the valve's axis to the tip of the JIC cone (assumed)
# low-friction rod seal: CRC KR-12502 (bronze-filled PTFE ring on an O-ring), from its listing
SEAL_GROOVE_D = 42.44   # 1.671 in housing diameter
SEAL_GROOVE_W = 4.22    # 0.166 in groove width
SEAL_RING_T = 2.4       # PTFE ring's radial thickness (assumed; the rest of the section is the O-ring)
WIPER_GROOVE_D = 39.0   # wiper pocket: Fox's wiper from the rebuild kit, as in v3
# bypass zone: grooves in the body bore (sizes are this project's choice, nobody publishes theirs)
BYPASS_N = 4            # grooves, equally spaced
BYPASS_W = 4.0          # each this wide
BYPASS_DEPTH = 0.8      # and this deep
BYPASS_ZONE = 0.25      # of the bump travel below the piston's ride position and of the droop travel above
BYPASS_PAST = 5.0       # the grooves reach this far beyond the wear band at each end of the zone
STEM_PORT_D = 5.5       # cross drillings in the top stem at the banjo, two at right angles
GAS_VALVE_H = 41.4      # HYDAC: gas valve version 4 stands 1.63 in beyond the shell, cap on
GAS_STUB_D = 22.225     # 7/8-14 UNF stub that the protective cap screws onto
GAS_STUB_H = 20.0       # stub length (assumed; only the 41.4 overall is published)
GAS_STEM_L = 14.0       # tyre-valve stem beyond its hexagon (assumed)
GAS_VALVE_HEX = 11.0    # valve insert hexagon across flats (assumed)
GAS_VALVE_HEX_H = 4.0   # its height (assumed)
GAS_SHANK_D = 10.0      # the insert's shank in the stub (assumed)
GAS_SHANK_L = 8.0
GAS_CAP_D = 28.0        # protective cap diameter (assumed)
GAS_CAP_GRIP = 12.0     # how far the cap screws along the stub (assumed)
CLAMP_T = 2.5           # accumulator clamp band thickness
CLAMP_W = 25.0          # its width
CLAMP_BOLT = hardware.metric("M6")  # clamp pinch bolt
BRACKET_BOLT = hardware.metric("M8")  # bracket to chassis
FERRULE_D = 26.0        # hose crimp ferrule diameter, 1/2 in two-wire hose (typical, not from a sheet)
WELD_R = 3.0            # weld bead size on the turret (for the renders)
# ---------------------------------------------------------------------------

V.ACC_X = 270.0         # accumulator centre, out from the strut axis (v3: 150)
V.HOSE_OD = 20.6        # 1/2 in two-wire hose, SAE 100R2 size -8 (typical outside diameter)
V.HOSE_ID = 12.7
V.Z_ACC_PORT = V.Z_EYE - 25.0 - ELBOW_RISE - VALVE_L - UNION_HEX_T    # the elbow sits 25 mm below the banjo

PIN, BANJO, POST_NUT = V.PIN, V.BANJO, V.POST_NUT
THREADS = []            # thread zones for the renders: dicts, see thread()
MARKS = {}              # where labels and etched marks go, for the renders
GROUPS = {}             # which parts move with the rod and which with the body


def thread(part, d, pitch, z0, z1, x=0.0, y=0.0, internal=False):
    """Note a thread zone on a part: axis parallel to Z through (x, y), from z0 to z1."""
    THREADS.append({"part": part, "d": d, "pitch": pitch, "z0": round(min(z0, z1), 3), "z1": round(max(z0, z1), 3),
                    "x": x, "y": y, "internal": internal})


def outline(points):
    """[(r, z), (r, z, c) or (r, z, c, "r"), ...] -> [(r, z), ...]: a corner given with c is cut
    back by c along both its edges, as a chamfer or (with "r") a rounded corner."""
    n, out = len(points), []
    for i, p in enumerate(points):
        if len(p) == 2 or p[2] <= 0:
            out.append((p[0], p[1]))
            continue
        ends = []
        for q in (points[i - 1], points[(i + 1) % n]):
            dx, dz = q[0] - p[0], q[1] - p[1]
            length = math.hypot(dx, dz)
            k = min(p[2], length * 0.45) / length
            ends.append((p[0] + dx * k, p[1] + dz * k))
        (sx, sz), (ex, ez) = ends
        if len(p) > 3:
            for t in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0):
                u = 1 - t
                out.append((u * u * sx + 2 * u * t * p[0] + t * t * ex, u * u * sz + 2 * u * t * p[1] + t * t * ez))
        else:
            out += [(sx, sz), (ex, ez)]
    return out


def turned(points):
    return features.turned(outline(points))


def flats(af, z0, z1, d=200.0):
    """Cutter that leaves two parallel flats af apart (across X) between z0 and z1."""
    return features.box_at(af / 2, d, -d, d, z0, z1) + features.box_at(-d, -af / 2, -d, d, z0, z1)


def rim_slots(n, r, z0, z1, start=0.0):
    """Cutter: n spanner slots in a rim of radius r, from z0 to z1."""
    w, dp = SPANNER_SLOT_W, SPANNER_SLOT_D
    cut = None
    for i in range(n):
        s = Rot(0, 0, start + i * 360.0 / n) * features.box_at(r - dp, r + 2, -w / 2, w / 2, z0, z1)
        cut = s if cut is None else cut + s
    return cut


def torus(ring_d, section_d, z):
    """O-ring: ring_d to the middle of the cord, lying flat at height z (its middle)."""
    return Pos(0, 0, z) * Torus(ring_d / 2, section_d / 2)


# ------------------------------------------------------------------ the strut
def rod():
    z0, z1 = V.Z_ROD, V.Z_FLANGE
    ro, ri = V.ROD_OD / 2, V.ROD_ID / 2
    body = turned([(ri, z0), (ro, z0, 0.8), (ro, z1, 0.8), (V.ROD_THREAD_D / 2, z1), (V.ROD_THREAD_D / 2, z1 - 12),
                   (ri, z1 - 12, 0.6)])
    for a in (0, 90):
        body -= Rot(0, 0, a) * features.cyl_x(V.ROD_PORT_D, -V.ROD_OD, V.ROD_OD, z=z0 + 10)
    thread("rod", V.ROD_THREAD_D, 25.4 / 16, z1 - 11.5, z1 - 0.5, internal=True)
    return body


def rod_top_adapter(tip_above_nut, hollow=True, name="rod top adapter"):
    z_tip = V.Z_NUT_SEAT + tip_above_nut
    zf, zs = V.Z_FLANGE, V.Z_UP_SHOULDER
    rt, rf, rp = V.ROD_THREAD_D / 2, V.TOP_FLANGE_D / 2, PIN.d / 2
    body = turned([(0, zf - 12), (rt, zf - 12, 1.0), (rt, zf - 1.5), (rt - 1.0, zf - 1.5), (rt - 1.0, zf),
                   (rf, zf, EDGE), (rf, zs, EDGE), (rp, zs), (rp, z_tip, 1.2), (0, z_tip)])
    body -= flats(FLANGE_FLAT_AF, zf + 1.5, zs + 1)
    body -= flats(STEM_FLAT_AF, z_tip - STEM_FLAT_L, z_tip + 1)
    if hollow:
        body -= features.cyl_z(V.STEM_BORE, zf - 13, z_tip + 1)      # right through: fill and bleed under the cap nut
    thread(name, PIN.d, PIN.pitch, V.Z_NUT_SEAT - 5, z_tip - STEM_FLAT_L - 0.5)
    thread(name, V.ROD_THREAD_D, 25.4 / 16, zf - 11, zf - 2)
    return body


def piston_stem():
    z = V.Z_ROD
    z_nut_top = z - V.PISTON_STACK
    z_tip = z_nut_top - POST_NUT.nut_m - 2
    rp = V.POST_D / 2
    body = turned([(0, z + 6), (V.ROD_ID / 2, z + 6, 0.8), (V.ROD_ID / 2, z), (19, z, EDGE), (19, z - V.STEM_COLLAR_T, EDGE),
                   (rp, z - V.STEM_COLLAR_T), (rp, z_nut_top), (POST_NUT.d / 2, z_nut_top), (POST_NUT.d / 2, z_tip, 1.0),
                   (0, z_tip)])
    thread("piston stem", POST_NUT.d, 25.4 / 20, z_tip + 1.0, z_nut_top - 0.3)
    return body


def shims(prefix, z_piston_face, up, diameters):
    """Single valve shims, the largest against the piston, then the thick clamp washer."""
    d = 1 if up else -1
    out, z = [], z_piston_face
    for i, od in enumerate(diameters, 1):
        out.append((f"{prefix} shim {i}", features.ring(od, V.SHIM_ID, min(z, z + d * SHIM_T), max(z, z + d * SHIM_T))))
        z += d * SHIM_T
    z_end = z_piston_face + d * V.SHIM_STACK_T
    lo, hi = min(z, z_end), max(z, z_end)
    out.append((f"{prefix} clamp washer", turned([(V.SHIM_ID / 2, lo), (11.0, lo, 0.4), (11.0, hi, 0.4), (V.SHIM_ID / 2, hi)])))
    return out


def _kidney(z0, z1, r_in, r_out, span, at_deg):
    """Cutter: a kidney slot (a ring sector with round ends) between two heights."""
    mid, half = (r_in + r_out) / 2, (r_out - r_in) / 2
    a = math.radians(span / 2 - math.degrees(half / mid))
    wedge_pts = [(0, 0)] + [(60 * math.cos(t), 60 * math.sin(t)) for t in (-a, -a / 2, 0, a / 2, a)]
    with BuildSketch(Plane.XY.offset(z0)) as sk:
        with BuildLine():
            Polyline(*wedge_pts, close=True)
        make_face()
    wedge = extrude(sk.sketch, z1 - z0)
    cut = features.ring(2 * r_out, 2 * r_in, z0, z1) & wedge
    for s in (-1, 1):
        cut += features.cyl_z(2 * half, z0, z1, mid * math.cos(s * a), mid * math.sin(s * a))
    return Rot(0, 0, at_deg) * cut


def piston():
    """Fox-pattern linear piston: three kidney ports feed the compression shims above it, three
    round ports feed the rebound shims below. Each port starts in a pocket on its inlet face that
    reaches out past the other side's shims, so the oil can get in."""
    z0 = V.Z_ROD - V.STEM_COLLAR_T - V.SHIM_STACK_T - V.PISTON_T
    z1 = z0 + V.PISTON_T
    R = V.BORE / 2 - 0.1
    body = turned([(V.SHIM_ID / 2, z0), (R, z0, 0.8), (R, z0 + 4), (R - 1.5, z0 + 4), (R - 1.5, z0 + 10),
                   (R, z0 + 10), (R, z1, 0.8), (V.SHIM_ID / 2, z1)])
    for i in range(3):
        a = i * 120.0
        body -= _kidney(z0 - 1, z1 + 1, KIDNEY_R_IN, KIDNEY_R_OUT, KIDNEY_SPAN, a)                 # compression port
        body -= _kidney(z0 - 1, z0 + POCKET_DEPTH, KIDNEY_R_IN, 21.3, KIDNEY_SPAN, a)              # its inlet pocket, below
        b = a + 60.0
        x, y = REBOUND_PORT_R * math.cos(math.radians(b)), REBOUND_PORT_R * math.sin(math.radians(b))
        body -= features.cyl_z(REBOUND_PORT_D, z0 - 1, z1 + 1, x, y)                               # rebound port
        slot = features.box_at(REBOUND_PORT_R, 21.6, -REBOUND_PORT_D / 2, REBOUND_PORT_D / 2, z1 - POCKET_DEPTH, z1 + 1)
        body -= Rot(0, 0, b) * slot                                                                # its inlet pocket, above
        body -= features.cyl_z(REBOUND_PORT_D, z1 - POCKET_DEPTH, z1 + 1, x, y)
    solids = body.solids()
    if len(solids) != 1:
        raise RuntimeError("piston fell into pieces")
    return solids[0]


def wear_band():
    z0 = V.Z_ROD - V.STEM_COLLAR_T - V.SHIM_STACK_T - V.PISTON_T
    band = features.ring(V.BORE - 0.06, V.BORE - 3.2, z0 + 4, z0 + 10)      # a hair under the bore, which the bypass grooves now break up
    cut = Rot(0, 0, 30) * (Pos(V.BORE / 2 - 1, 0, z0 + 7) * (Rot(25, 0, 0) * Box(6, BAND_GAP, 12)))
    return band - cut


def body_tube():
    z0 = V.Z_LOW_SHOULDER + V.CAP_FLANGE_T
    ro = V.BODY_OD / 2
    body = turned([(ro, z0, 1.0), (ro, V.Z_TUBE_TOP, 1.0), (25.0, V.Z_TUBE_TOP, 0.5), (25.0, V.Z_SEAL_HEAD + 8),
                   (V.BORE / 2, V.Z_SEAL_HEAD + 8), (V.BORE / 2, V.Z_FLOOR), (25.0, V.Z_FLOOR), (25.0, z0 + 2),
                   (27.0, z0 + 2), (27.0, z0)])
    thread("body tube", 50.0, 1.5, V.Z_SEAL_HEAD + 9, V.Z_TUBE_TOP - 1, internal=True)
    thread("body tube", 50.0, 1.5, z0 + 2.5, V.Z_FLOOR - 0.5, internal=True)
    # bypass zone. On bump the body rises past the piston, so the zone reaches below the wear
    # band by a share of the bump travel and above it by the same share of the droop travel.
    zb = V.Z_ROD - V.STEM_COLLAR_T - V.SHIM_STACK_T - V.PISTON_T + 7.0      # middle of the wear band at ride height
    g0 = zb - 3.0 - BYPASS_ZONE * V.BUMP_TRAVEL - BYPASS_PAST
    g1 = zb + 3.0 + BYPASS_ZONE * (V.OPEN - V.RIDE_LENGTH) + BYPASS_PAST
    for i in range(BYPASS_N):
        groove = Pos(V.BORE / 2, 0, (g0 + g1) / 2) * Box(2 * BYPASS_DEPTH, BYPASS_W, g1 - g0)
        body -= Rot(0, 0, 45 + i * 360 / BYPASS_N) * groove
    MARKS["bypass grooves"] = {"z0": g0, "z1": g1, "n": BYPASS_N, "w": BYPASS_W, "depth": BYPASS_DEPTH}
    return body


def end_cap():
    z = V.Z_LOW_SHOULDER
    ro, rp = V.BODY_OD / 2, PIN.d / 2
    body = turned([(0, 0), (rp, 0, 1.2), (rp, z), (ro, z, EDGE), (ro, z + V.CAP_FLANGE_T, EDGE),
                   (25.0, z + V.CAP_FLANGE_T), (25.0, V.Z_FLOOR, 0.8), (0, V.Z_FLOOR)])
    body -= rim_slots(4, ro, z - 1, z + V.CAP_FLANGE_T - 1.5, start=45)   # not through: the O-ring sits above
    body -= flats(STEM_FLAT_AF, -1, STEM_FLAT_L)
    thread("end cap", PIN.d, PIN.pitch, STEM_FLAT_L + 0.5, PIN.nut_m + 3 + 9)
    thread("end cap", 50.0, 1.5, z + V.CAP_FLANGE_T + 2.5, V.Z_FLOOR - 1)
    return body


def seal_head():
    z = V.Z_SEAL_HEAD
    r = V.ROD_OD / 2 + 0.15
    B, T = V.BORE / 2, V.SEAL_HEAD_T
    G, W = SEAL_GROOVE_D / 2, WIPER_GROOVE_D / 2
    body = turned([
        (r, z), (B, z, 0.6), (B, z + 2.5), (B - 2.3, z + 2.5), (B - 2.3, z + 6), (B, z + 6), (B, z + 8), (25.0, z + 8),
        (25.0, z + V.SEAL_HEAD_IN), (V.BODY_OD / 2, z + V.SEAL_HEAD_IN, 0.4), (V.BODY_OD / 2, z + T, 1.2),
        (W, z + T, 0.5), (W, z + T - 5), (r, z + T - 5), (r, z + 13 + SEAL_GROOVE_W), (G, z + 13 + SEAL_GROOVE_W), (G, z + 13),
        (r, z + 13), (r, z + 11), (17.35, z + 11), (17.35, z + 1.5), (r, z + 1.5)])
    body -= rim_slots(6, V.BODY_OD / 2, z + V.SEAL_HEAD_IN + 1.5, z + T + 1, start=30)
    body -= features.holes([(23.5, 0), (-23.5, 0)], 4.0, z + T - 4, 5)
    thread("seal head", 50.0, 1.5, z + 9, z + V.SEAL_HEAD_IN - 1)
    MARKS["seal head top"] = {"z": z + T, "r_in": WIPER_GROOVE_D / 2 + 0.7, "r_out": V.BODY_OD / 2 - 1.4}
    return body


def rod_seal():
    """CRC KR-12502: the bronze-filled PTFE ring that runs on the rod, with a step on its oil side."""
    z0, z1 = V.Z_SEAL_HEAD + 13 + 0.1, V.Z_SEAL_HEAD + 13 + SEAL_GROOVE_W - 0.1
    ri, ro = V.ROD_OD / 2, V.ROD_OD / 2 + SEAL_RING_T
    return turned([(ri, z0 + 1.3), (ri + 0.7, z0 + 1.3), (ri + 0.7, z0), (ro, z0, 0.3), (ro, z1, 0.3), (ri, z1)])


def rod_seal_energiser():
    """The O-ring behind the PTFE ring: it presses the ring onto the rod and seals the groove."""
    section = SEAL_GROOVE_D / 2 - V.ROD_OD / 2 - SEAL_RING_T - 0.1
    return torus(SEAL_GROOVE_D - section, section, V.Z_SEAL_HEAD + 13 + SEAL_GROOVE_W / 2)


def rod_wiper():
    """Rod wiper: a snap-in ring with a scraper lip standing just proud of the seal head."""
    z0, z1 = V.Z_SEAL_HEAD + V.SEAL_HEAD_T - 5, V.Z_SEAL_HEAD + V.SEAL_HEAD_T
    ri, ro = V.ROD_OD / 2, WIPER_GROOVE_D / 2
    return turned([(ri, z0), (ro, z0, 0.4), (ro, z1), (ri + 2.6, z1), (ri + 1.2, z1 + 1.6, 0.4, "r"), (ri, z1 + 1.6)])


def rod_bushing():
    z0, z1 = V.Z_SEAL_HEAD + 1.5, V.Z_SEAL_HEAD + 11
    band = features.ring(34.7, V.ROD_OD, z0, z1)
    return band - Rot(0, 0, 75) * features.box_at(14, 20, -0.4, 0.4, z0 - 1, z1 + 1)       # the DU bush's butt joint


def cushion():
    """Bottom-out cushion under the rod's top flange: a moulded cellular-urethane ring with two ribs."""
    z1 = V.Z_FLANGE
    z0 = z1 - V.CUSHION_FREE
    ri, ro = (V.ROD_OD + 1.0) / 2, V.TOP_FLANGE_D / 2
    return turned([(ri, z0), (ro - 3.0, z0, 1.5, "r"), (ro, z0 + 2.5, 1.5, "r"), (ro - 3.2, z0 + 5.0, 1.5, "r"),
                   (ro, z0 + 7.5, 1.5, "r"), (ro - 1.5, z1, 0.8, "r"), (ri, z1)])


def bush(z0, z1):
    """Mounting bush: a polyurethane barrel with rounded shoulders."""
    ri, ro = PIN.d / 2, V.BUSH_OD / 2
    return turned([(ri, z0), (ro - 1.0, z0, 2.5, "r"), (ro, (z0 + z1) / 2), (ro - 1.0, z1, 2.5, "r"), (ri, z1)])


def cup_washer(z_bush_face, up):
    """Pressed cup washer: a flat disc with a rolled rim round the bush."""
    d = 1 if up else -1
    z0, z1 = z_bush_face, z_bush_face + d * V.CUP_T
    rb, ro = V.BUSH_OD / 2 + 0.01, V.CUP_OD / 2
    pts = [(PIN.d / 2 + 0.1, z0), (rb, z0), (rb, z0 - d * 2.0), (ro, z0 - d * 2.0, 0.8, "r"), (ro, z1, 2.0, "r"),
           (PIN.d / 2 + 0.1, z1)]
    return turned(pts if up else pts[::-1])


def isolation_washer(z_plate_face, plate_t, up):
    d = 1 if up else -1
    z0 = z_plate_face - d * V.ISO_T
    pts = [(PIN.d / 2, z0), (V.CUP_OD / 2, z0, 0.5), (V.CUP_OD / 2, z_plate_face), (V.MOUNT_HOLE / 2, z_plate_face),
           (V.MOUNT_HOLE / 2, z_plate_face + d * plate_t, 0.5), (PIN.d / 2, z_plate_face + d * plate_t)]
    return turned(pts if up else pts[::-1])


def mount_stack(prefix, z_shoulder, plate_t, up):
    d = 1 if up else -1
    z = z_shoulder
    out = [(f"{prefix} cup washer 1", cup_washer(z + d * V.CUP_T, not up))]
    z += d * V.CUP_T
    out.append((f"{prefix} bush 1", bush(min(z, z + d * V.BUSH_T), max(z, z + d * V.BUSH_T))))
    z += d * V.BUSH_T
    out.append((f"{prefix} isolation washer", isolation_washer(z + d * V.ISO_T, plate_t, up)))
    z += d * (V.ISO_T + plate_t)
    out.append((f"{prefix} bush 2", bush(min(z, z + d * V.BUSH_T), max(z, z + d * V.BUSH_T))))
    z += d * V.BUSH_T
    out.append((f"{prefix} cup washer 2", cup_washer(z, up)))
    z += d * V.CUP_T
    out.append((f"{prefix} nut", Pos(0, 0, z if up else z - PIN.nut_m) * fasteners.hex_nut(PIN.name)))
    return out


# ------------------------------------------------------------------ gas side, remote reservoir
def ferrule(length, d_in):
    """Crimped hose shell lying along +X from the origin (the fitting's end), the hose leaving at x = length."""
    return Rot(0, 90, 0) * fittings.crimp_shell(FERRULE_D, length, d_in)


def banjo_parts():
    z = V.Z_NUT_SEAT + PIN.nut_m
    eye = Pos(0, 0, V.Z_EYE) * fittings.banjo_eye(PIN.name, pipe_d=16.5, tail=16.0)      # -8 male stub
    eye -= features.cyl_x(LINE_BORE, PIN.d / 2 + 2.0, BANJO.eye_od / 2 + 19.0, z=V.Z_EYE)
    return [("banjo washer 1", Pos(0, 0, z) * fittings.seal_washer(PIN.name)),
            ("banjo eye", eye),
            ("banjo washer 2", Pos(0, 0, z + BANJO.washer_t + BANJO.eye_w) * fittings.seal_washer(PIN.name)),
            ("banjo cap nut", Pos(0, 0, z + 2 * BANJO.washer_t + BANJO.eye_w) * fittings.cap_nut(PIN.name))]


def _line_ends():
    """Where the hose proper starts and stops: just inside each crimp ferrule. z_e is the elbow's height."""
    z_e = V.Z_ACC_PORT + UNION_HEX_T + VALVE_L + ELBOW_RISE
    x_nut0 = BANJO.eye_od / 2 + 2.0                   # banjo-end swivel nut starts here
    x_tip = V.ACC_X - ELBOW_REACH                     # tip of the elbow's JIC cone
    return x_nut0, x_tip, z_e


def hose_points():
    return hose_route()[0]


HOSE_MIN_BEND = 89.0        # 1/2 in SAE 100R16 hose: 3.5 in minimum bend radius


def hose_route():
    """-> (centre-line points, bend radius). The hose stops at the step inside each crimp shell's neck, leaves
    each shell dead straight for one hose diameter, and takes up the drop between its ends in an S of two arcs."""
    x_nut0, x_tip, z_e = _line_ends()
    xs, xe = x_nut0 + 23.3, x_tip - 8.3               # the steps inside the two shells
    inside = 48.0 - 23.3                              # from the step out to the shell's mouth
    return features.hose_s_bend((xs, 0, V.Z_EYE), (xe, 0, z_e), (1, 0, 0), inside + V.HOSE_OD)


def _swivel_end(x_face, toward):
    """-8 JIC female swivel hose end lying along X: a hexagon nut starting at x_face that screws
    over a 3/4-16 male, then the crimp ferrule. toward = +1 puts the ferrule on the +X side."""
    nut = Rot(0, 90, 0) * fittings.hex_prism(ADAPTER_HEX + 3.2, 18.0)             # 1 in hexagon
    nut -= features.cyl_x(JIC8, -1, 16.0) + features.cyl_x(V.HOSE_ID, 15.0, 19.0)
    crimp = Pos(18.0 - 0.01, 0, 0) * ferrule(30.0, V.HOSE_OD)
    end = nut + crimp
    if toward < 0:
        end = Rot(0, 0, 180) * end
    return Pos(x_face, 0, 0) * end


def hose_collar():
    """Hose end at the banjo: swivel nut over the banjo's -8 male stub, ferrule towards the accumulator."""
    x_nut0, _, _ = _line_ends()
    return Pos(0, 0, V.Z_EYE) * _swivel_end(x_nut0, +1)


def hose_end():
    """Hose end at the valve: swivel nut over the elbow's cone, ferrule back towards the strut."""
    _, x_tip, z_e = _line_ends()
    return Pos(0, 0, z_e) * _swivel_end(x_tip + 15.0, -1)


def valve_union():
    """SAE-8 O-ring boss union (Brennan 6464-08-08-O): the valve stands on the accumulator's port on it."""
    z, r = V.Z_ACC_PORT, JIC8 / 2
    body = turned([(LINE_BORE / 2, z - 11), (r, z - 11, 1.0), (r, z + UNION_HEX_T + 11, 1.0), (LINE_BORE / 2, z + UNION_HEX_T + 11)])
    body += Pos(0, 0, z) * fittings.hex_prism(ADAPTER_HEX, UNION_HEX_T) - features.cyl_z(LINE_BORE, z - 1, z + UNION_HEX_T + 1)
    thread("valve union", JIC8, 25.4 / 16, z - 10, z - 1.5, x=V.ACC_X)
    thread("valve union", JIC8, 25.4 / 16, z + UNION_HEX_T + 1.5, z + UNION_HEX_T + 10, x=V.ACC_X)
    return Pos(V.ACC_X, 0, 0) * body


def damping_valve():
    """HYDAC DRV-12-01.X/12 standing on the union, flow axis vertical: inlet A (from the strut) up,
    outlet B (to the accumulator) down, spindle and knob out along -Y. Returns the body, the
    bright spindle housing and the black knob."""
    z0 = V.Z_ACC_PORT + UNION_HEX_T
    z1 = z0 + VALVE_L
    zs = z1 - VALVE_SPINDLE_E                        # the spindle is 44 mm from the inlet end
    body = Pos(0, 0, z0) * fittings.hex_prism(VALVE_AF, VALVE_L, both=True)      # hexagon bar, turned at both ends
    # the hexagon's flats face +Y and -Y as drawn: the boss and knob are on the -Y flat, the marks on the next one round
    body += Rot(90, 0, 0) * Pos(0, zs, 0) * Cylinder(VALVE_BOSS_D / 2, VALVE_BOSS_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
    body -= features.cyl_z(JIC8, z0 - 1, z0 + 12.5) + features.cyl_z(JIC8, z1 - 12.5, z1 + 1)      # the two ports
    body -= features.cyl_z(LINE_BORE, z0 + 12, z1 - 12)
    body -= features.cyl_y(14.0, -VALVE_BOSS_H - 1, 0, z=zs)                                       # spindle bore
    y_knob = VALVE_CLOSED_H - VALVE_KNOB_H
    neck = features.cyl_y(VALVE_NECK_D, -y_knob + 0.02, -VALVE_BOSS_H - 0.02, z=zs) + features.cyl_y(13.0, -VALVE_BOSS_H - 0.03, -6.0, z=zs)
    knob = features.cyl_y(VALVE_KNOB_D, -y_knob - 7.0, -y_knob, z=zs)                              # scale ring
    grip = features.cyl_y(VALVE_KNOB_D - 5.0, -VALVE_CLOSED_H, -y_knob - 6.99, z=zs)
    for i in range(10):                                                                             # finger flutes
        a = math.radians(i * 36)
        grip -= features.cyl_y(6.0, -VALVE_CLOSED_H - 1, -y_knob - 9.0,
                               x=(VALVE_KNOB_D / 2 - 1.2) * math.cos(a), z=zs + (VALVE_KNOB_D / 2 - 1.2) * math.sin(a))
    knob += grip
    MARKS["damping valve"] = {"x": V.ACC_X, "z0": z0, "z1": z1, "z_spindle": zs, "af": VALVE_AF, "y_knob": -VALVE_CLOSED_H}
    return [("damping valve", Pos(V.ACC_X, 0, 0) * body), ("damping valve spindle", Pos(V.ACC_X, 0, 0) * neck),
            ("damping valve knob", Pos(V.ACC_X, 0, 0) * knob)]


def valve_elbow():
    """90 degree elbow, SAE-8 O-ring boss male to -8 JIC male (Brennan 6801-08-08-NWO): screws into
    the valve's inlet and points the hose back at the strut."""
    z1 = V.Z_ACC_PORT + UNION_HEX_T + VALVE_L
    z_e = z1 + ELBOW_RISE
    r = JIC8 / 2
    leg = ADAPTER_HEX - 2.4
    body = features.cyl_z(JIC8, z1 - 11, z1 + 1) + Pos(0, 0, z1) * fittings.hex_prism(ADAPTER_HEX, 6.0)     # boss and lock nut
    body += features.cyl_z(leg, z1 + 5.9, z_e + leg / 2) + features.cyl_x(leg, -11.0, leg / 2, z=z_e)      # the forged corner
    body += features.cyl_x(JIC8, -(ELBOW_REACH - 4.0), -10.9, z=z_e)                                        # -8 JIC male
    body += Pos(-(ELBOW_REACH - 4.0), 0, z_e) * (Rot(0, -90, 0) * Cone(r, r - 4.0, 4.0, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    body -= features.cyl_z(LINE_BORE, z1 - 12, z_e + LINE_BORE / 2) + features.cyl_x(LINE_BORE, -ELBOW_REACH - 1, LINE_BORE / 2, z=z_e)
    thread("valve elbow", JIC8, 25.4 / 16, z1 - 10, z1 - 1.5, x=V.ACC_X)
    return Pos(V.ACC_X, 0, 0) * body


_ACC_SHAPE = [(0.0, 0.43), (0.024, 0.58), (0.05, 0.68), (0.075, 0.77), (0.11, 0.88), (0.15, 0.96), (0.19, 1.0),
              (0.60, 1.0), (0.654, 0.972), (0.70, 0.944), (0.76, 0.90), (0.81, 0.852), (0.859, 0.787),
              (0.907, 0.692), (0.956, 0.572), (0.985, 0.47)]
_ACC_SEAM = 0.30        # weld seam height, as a fraction of the shell height from the gas end


def _acc_heights():
    z_top = V.Z_ACC_PORT - V.ACC_HEX_H        # oil end of the shell
    z_gas = z_top - V.ACC_SHELL_H             # gas end of the shell
    return z_gas, z_top, z_gas + _ACC_SEAM * V.ACC_SHELL_H


def _acc_inner(z):
    """Inside radius of the shell at height z."""
    z_gas, z_top, _ = _acc_heights()
    t = (z - z_gas) / V.ACC_SHELL_H
    for (t0, r0), (t1, r1) in zip(_ACC_SHAPE, _ACC_SHAPE[1:]):
        if t0 <= t <= t1:
            return V.ACC_D / 2 * (r0 + (r1 - r0) * (t - t0) / (t1 - t0)) - ACC_WALL
    raise ValueError("height outside the shell")


def accumulator():
    """HYDAC SBO210-0.32E4 (weld type: 93 diameter, 3/4-16 UNF oil port, and gas valve version 4:
    a 7/8-14 UNF stub holding a tyre-type valve, 41.4 mm over its cap). Oil port up, gas end down.
    Hollow, as in HYDAC's cutaway picture; the wall thickness is taken from that picture."""
    R, A = V.ACC_D / 2, V.ACC_SHELL_H
    z_gas, z_top, z_seam = _acc_heights()
    zs = _ACC_SEAM
    pts = [(0, z_gas - GAS_STUB_H), (GAS_STUB_D / 2, z_gas - GAS_STUB_H, 0.8), (GAS_STUB_D / 2, z_gas)]
    for t, r in _ACC_SHAPE:
        if t > zs and pts[-1][1] < z_seam:        # the weld bead
            pts += [(R, z_seam - 2.2), (R + 1.1, z_seam - 1.0, 0.5, "r"), (R + 1.1, z_seam + 1.0, 0.5, "r"), (R, z_seam + 2.2)]
        pts.append((R * r, z_gas + A * t))
    pts += [(12.0, z_top), (0, z_top)]
    shell = turned(pts)
    hexagon = Pos(0, 0, z_top - 0.5) * fittings.hex_prism(V.ACC_HEX_AF, V.ACC_HEX_H + 0.5)
    body = shell + hexagon - features.cyl_z(ACC_PORT_D, V.Z_ACC_PORT - 14, V.Z_ACC_PORT + 1)
    # the cavity
    zi0, zi1 = z_gas + ACC_END_WALL, z_top - ACC_END_WALL + 3
    hs = [zi0 + (zi1 - zi0) * i / 24 for i in range(25)]
    cavity = features.turned([(0, zi0)] + [(max(_acc_inner(h), 6.0) if 0 < i < 24 else 9.0, h) for i, h in enumerate(hs)] + [(0, zi1)])
    body -= cavity
    body -= features.cyl_z(9.0, zi1 - 1, V.Z_ACC_PORT - 13)                       # oil passage from the port
    # gas stub: the valve insert's seat, and a small passage on into the gas space
    z_end = z_gas - GAS_STUB_H
    body -= features.cyl_z(GAS_SHANK_D, z_end - 1, z_end + GAS_SHANK_L + 0.5)
    body -= features.cyl_z(3.5, z_end + GAS_SHANK_L, zi0 + 1)
    solids = body.solids()
    if len(solids) != 1:
        raise RuntimeError("accumulator shell fell into pieces")
    thread("accumulator", GAS_STUB_D, 25.4 / 14, z_end + 1.5, z_gas - 3.0, x=V.ACC_X)
    thread("accumulator", ACC_PORT_D, 25.4 / ACC_PORT_TPI, V.Z_ACC_PORT - 13, V.Z_ACC_PORT - 0.5, x=V.ACC_X, internal=True)
    MARKS["accumulator label"] = {"x": V.ACC_X, "z0": z_seam + 8, "z1": z_gas + 0.60 * A - 3, "r": R}
    MARKS["accumulator stamp"] = {"x": V.ACC_X, "z0": z_gas + 0.62 * A, "z1": z_gas + 0.72 * A}
    return Pos(V.ACC_X, 0, 0) * solids[0], z_gas


def accumulator_internals():
    """Clamp ring, diaphragm and valve plate, drawn with the gas at its ride-height volume."""
    z_gas, z_top, z_seam = _acc_heights()
    ri = V.ACC_D / 2 - ACC_WALL
    ring = turned([(ri - ACC_RING_W, z_seam - ACC_RING_H / 2, 0.5), (ri, z_seam - ACC_RING_H / 2),
                   (ri, z_seam + ACC_RING_H / 2), (ri - ACC_RING_W, z_seam + ACC_RING_H / 2, 0.5)])
    ro, t, rb = ri - ACC_RING_W, ACC_DIAPHRAGM_T, ACC_BUTTON_D / 2
    zi0, zi1 = z_gas + ACC_END_WALL, z_top - ACC_END_WALL + 3

    def cc(z0, z1, n=400):
        return sum(math.pi * max(_acc_inner(z0 + (z1 - z0) * (i + 0.5) / n), 6.0) ** 2 for i in range(n)) * (z1 - z0) / n / 1000

    def roof(r):
        """Height of the shell's inside above the seam at radius r, less the room the diaphragm keeps."""
        z = z_seam
        while z < zi1 and max(_acc_inner(z), 6.0) > r:
            z += 0.25
        return z - ACC_DIAPHRAGM_GAP

    # how high the dome stands: the share of the shell that is gas at ride height, 190 cc of the nominal 320
    below = cc(zi0, z_seam)
    full = below + sum(2 * math.pi * (ro * (i + 0.5) / 200) * (roof(ro * (i + 0.5) / 200) - z_seam) for i in range(200)) * ro / 200 / 1000
    per_mm = 2 / 3 * math.pi * ro ** 2 / 1000
    h = (GAS_RIDE_CC / ACC_NOMINAL_CC * full - below) / per_mm
    a_flat = math.degrees(math.acos(rb / ro))               # the crown is flat under the valve plate
    angles = [a_flat * i / 12 for i in range(13)]
    outer = [(ro * math.cos(math.radians(a)), z_seam + h * math.sin(math.radians(a))) for a in angles]
    zb = outer[-1][1]
    inner = [((ro - t) * math.cos(math.radians(a)), z_seam + (h - t) * math.sin(math.radians(a))) for a in reversed(angles)]
    inner = [(r, min(z, zb - t)) for r, z in inner]
    skirt = [(ro - t, z_seam - ACC_RING_H / 2), (ro, z_seam - ACC_RING_H / 2)]
    diaphragm = features.turned(outer + [(0.0, zb), (0.0, zb - t)] + inner + skirt)
    plate = turned([(0, zb), (rb, zb), (rb, zb + 1.8, 0.8, "r"), (4.0, zb + 3.2, 1.2, "r"), (0, zb + 3.2)])
    at = Pos(V.ACC_X, 0, 0)
    MARKS["bracket bolts"] = {"x": V.ACC_X + V.ACC_D / 2 + CLAMP_T, "z": z_seam}
    # for the web viewer, which moves the diaphragm with the gas volume
    MARKS["accumulator gas"] = {
        "x": V.ACC_X, "z_seam": z_seam, "crown": zb, "r": ro - t, "ro": ro, "t": t, "plate_r": rb, "dome_ride": round(h, 2),
        "roof": [[round(ro * i / 40, 2), round(roof(ro * i / 40), 2)] for i in range(41)],
        "cc_below_seam": round(below, 1), "cc_full": round(full, 1), "cc_per_mm": round(per_mm, 4),
        "cc_nominal": ACC_NOMINAL_CC, "cc_ride": GAS_RIDE_CC}
    print(f"accumulator: the drawn shell holds {full:.0f} cc of gas when full (nominal {ACC_NOMINAL_CC:.0f}); "
          f"dome {h:.1f} mm above the seam at {GAS_RIDE_CC:.0f} cc")
    return [("accumulator clamp ring", at * ring), ("accumulator diaphragm", at * diaphragm),
            ("accumulator valve plate", at * plate)]


def gas_valve(z_gas):
    """Tyre-type (8V1) charging valve in the end of the gas stub, pointing down. A nitrogen shock
    chuck screws straight onto it once the protective cap is off."""
    z_end = z_gas - GAS_STUB_H
    valve = Rot(180, 0, 0) * fittings.tyre_valve_stem(GAS_STEM_L, GAS_VALVE_HEX, GAS_VALVE_HEX_H, GAS_SHANK_D, GAS_SHANK_L)
    z_tip = z_end - GAS_VALVE_HEX_H - GAS_STEM_L
    thread("gas valve", fittings.TYRE_VALVE_D, 25.4 / fittings.TYRE_VALVE_TPI, z_tip + 0.6, z_end - GAS_VALVE_HEX_H - 1.0, x=V.ACC_X)
    return Pos(V.ACC_X, 0, z_end) * valve


def gas_valve_cap(z_gas):
    """Protective cap screwed on the 7/8-14 UNF stub, over the valve, with grip ribs."""
    r_in, r_out = GAS_STUB_D / 2, GAS_CAP_D / 2
    z_end = z_gas - GAS_STUB_H
    z0, z1 = z_gas - GAS_VALVE_H, z_end + GAS_CAP_GRIP
    r_cav = GAS_VALVE_HEX / 2 / 0.866 + 1.6
    cap = turned([(0, z0), (r_out - 2.0, z0, 1.0, "r"), (r_out, z0 + 3.0, 1.5, "r"), (r_out, z1, 0.8), (r_in, z1),
                  (r_in, z_end), (r_cav, z_end), (r_cav, z0 + 2.0), (0, z0 + 2.0)])
    for i in range(18):
        cap -= Rot(0, 0, i * 20) * features.box_at(r_out - 0.8, r_out + 1, -1.1, 1.1, z0 + 5, z1 + 1)
    return Pos(V.ACC_X, 0, 0) * cap


def accumulator_clamp(z_gas):
    """Band clamp round the shell: a split band with two ears pulled together by a bolt (the
    bolt and its nut are separate parts)."""
    z = z_gas + V.ACC_SHELL_H * 0.48
    r, t, w = V.ACC_D / 2, CLAMP_T, CLAMP_W
    band = features.ring(2 * (r + t), 2 * r + 0.2, z - w / 2, z + w / 2)
    gap = 8.0
    band -= features.box_at(-gap / 2, gap / 2, -(r + t + 2), 0, z - w / 2 - 1, z + w / 2 + 1)
    for s in (-1, 1):
        x0, x1 = sorted((s * gap / 2, s * (gap / 2 + t)))
        ear = features.box_at(x0, x1, -(r + t + 20), -(r + 0.6), z - w / 2, z + w / 2)
        ear -= features.cyl_x(CLAMP_BOLT.clearance("medium"), -20, 20, y=-(r + t + 11), z=z)
        band += ear
    solids = band.solids()
    if len(solids) != 1:
        raise RuntimeError("clamp band fell into pieces")
    y = -(r + t + 11)
    bolt = Pos(-(gap / 2 + t), y, z) * (Rot(0, -90, 0) * fasteners.socket_head_screw(CLAMP_BOLT.name, 25))
    nut = Pos(gap / 2 + t, y, z) * (Rot(0, 90, 0) * fasteners.hex_nut(CLAMP_BOLT.name))
    at = Pos(V.ACC_X, 0, 0)
    return [("accumulator clamp", at * solids[0]), ("clamp bolt", at * bolt), ("clamp nut", at * nut)]


def accumulator_bracket(z_gas):
    """Plate that carries the clamp, with two bolts into the chassis."""
    z = z_gas + V.ACC_SHELL_H * 0.48
    x = V.ACC_X + V.ACC_D / 2 + CLAMP_T
    plate = features.box_at(x, x + 4, -35, 35, z - 45, z + 45)
    plate = fillet(plate.edges().filter_by(Axis.X), 6.0)
    out = []
    for i, (yb, zb) in enumerate(((-24.0, z - 32), (24.0, z + 32)), 1):       # clear of the shell
        plate -= features.cyl_x(BRACKET_BOLT.clearance("medium"), x - 1, x + 5, y=yb, z=zb)
        bolt = Pos(x, yb, zb) * (Rot(0, -90, 0) * fasteners.hex_bolt(BRACKET_BOLT.name, 20))
        out.append((f"bracket bolt {i}", bolt))
    return [("accumulator bracket", plate)] + out


# ------------------------------------------------------------------ gas side, gas in the rod
def valve_block():
    z = V.Z_NUT_SEAT + PIN.nut_m
    body = turned([(3.0, z), (15.0, z, 0.8), (15.0, z + 32, 0.8), (3.0, z + 32)])
    body -= features.cyl_z(PIN.d, z - 1, z + 14)
    body -= features.cyl_z(12.7, z + 19, z + 33)
    body -= features.cyl_z(4.0, z + 13, z + 20)                       # passage from the valve to the stem's bore
    body -= flats(24.0, z + 4, z + 14)
    MARKS["valve block"] = {"z0": z + 16, "z1": z + 30, "r": 15.0}
    return body, z + 32


def fill_valve(z_seat):
    """MS28889-2 high-pressure charging valve (aircraft strut valve), sizes from the MS drawing:
    1/2-20 thread, 3/4 in hexagons, .305-32 stem, 1.865 in overall with its cap."""
    z = z_seat
    body = features.cyl_z(12.7, z - 12.5, z) + Pos(0, 0, z) * fittings.hex_prism(19.05, 8.7)
    body += features.cyl_z(15.0, z + 8.7 - 0.01, z + 9.6)
    body += Pos(0, 0, z + 9.6 - 0.01) * fittings.hex_prism(19.05, 7.1)
    body += features.cyl_z(7.75, z + 16.6, z + 34.9 - 12.0)
    cap = turned([(0, z + 22.2), (5.6, z + 22.2, 0.5), (5.6, z + 34.9, 1.6, "r"), (0, z + 34.9)])
    for i in range(16):
        cap -= Rot(0, 0, i * 22.5) * features.box_at(5.1, 7, -0.5, 0.5, z + 23.5, z + 31)
    thread("fill valve", 7.75, 25.4 / 32, z + 16.8, z + 22.0)
    return body + cap


# ------------------------------------------------------------------ the Defender round it
def securing_ring():
    body = features.ring(V.TURRET_FLANGE_D, V.TURRET_OPENING + 4.0, V.Z_SPRING_TOP, V.Z_SEAT)
    z_tip = V.Z_TURRET + V.TURRET_RING_T + V.STUD.nut_m + 4
    for x, y in V.STUDS_XY:
        body += Pos(x, y, 0) * turned([(0, V.Z_SEAT - 1), (V.STUD.d / 2, V.Z_SEAT - 1), (V.STUD.d / 2, z_tip, 0.8), (0, z_tip)])
        thread("turret securing ring", V.STUD.d, V.STUD.pitch, V.Z_TURRET + V.TURRET_RING_T - 1, z_tip - 0.8, x=x, y=y)
    return body


# ------------------------------------------------------------------ build
def rod_group():
    z_post = V.Z_ROD - V.STEM_COLLAR_T
    parts = [("rod", rod()), ("piston stem", piston_stem())]
    parts += shims("compression", z_post - V.SHIM_STACK_T, True, V.SHIMS_COMP)
    parts += [("piston", piston()), ("piston wear band", wear_band())]
    parts += shims("rebound", z_post - V.SHIM_STACK_T - V.PISTON_T, False, V.SHIMS_REB)
    parts += [("piston nut", Pos(0, 0, V.Z_ROD - V.PISTON_STACK - POST_NUT.nut_m) * fasteners.hex_nut(POST_NUT.name)),
              ("bottom-out cushion", cushion())]
    return parts


def body_group():
    zc = V.Z_LOW_SHOULDER + V.CAP_FLANGE_T
    return [
        ("body tube", body_tube()),
        ("end cap o-ring", torus(52.0, 2.0, zc + 1.0)),
        ("seal head", seal_head()),
        ("seal head o-ring", torus(V.BORE - 2.3, 2.3, V.Z_SEAL_HEAD + 4.25)),
        ("rod bushing", rod_bushing()),
        ("rod seal", rod_seal()),
        ("rod seal energiser", rod_seal_energiser()),
        ("rod wiper", rod_wiper()),
        ("top-out spacer", V.topout_spacer()),
    ]


def build(folder, remote):
    THREADS.clear()
    MARKS.clear()
    rg, bg = rod_group(), body_group()
    GROUPS["rod_group"] = [n for n, _ in rg] + ["rod top adapter"]
    GROUPS["body_group"] = [n for n, _ in bg] + ["end cap"]
    parts = rg + bg + [("end cap", end_cap())]
    parts += mount_stack("lower", V.Z_LOW_SHOULDER, V.AXLE_PLATE_T, up=False)
    parts += mount_stack("upper", V.Z_UP_SHOULDER, V.TURRET_PLATE_T, up=True)
    if remote:
        print(f"hose: bends at {hose_route()[1]:.0f} mm radius (minimum for this hose {HOSE_MIN_BEND:.0f})")
        tip = PIN.nut_m + 2 * BANJO.washer_t + BANJO.eye_w + 12.0
        stem = rod_top_adapter(tip)
        stem -= features.cyl_x(STEM_PORT_D, -PIN.d, PIN.d, z=V.Z_EYE) + features.cyl_y(STEM_PORT_D, -PIN.d, PIN.d, z=V.Z_EYE)
        acc, z_gas = accumulator()
        parts += [("rod top adapter", stem)] + banjo_parts() + [
            ("hose", features.hose(hose_points(), V.HOSE_OD, V.HOSE_ID, straight_ends=True)),
            ("hose collar", hose_collar()), ("hose end", hose_end()),
            ("valve elbow", valve_elbow())] + damping_valve() + [("valve union", valve_union()), ("accumulator", acc)]
        parts += accumulator_internals()
        parts += [("gas valve", gas_valve(z_gas)), ("gas valve cap", gas_valve_cap(z_gas))]
        parts += accumulator_clamp(z_gas) + accumulator_bracket(z_gas)
    else:
        block, z_valve = valve_block()
        parts += [("rod top adapter", rod_top_adapter(PIN.nut_m + 12.0)), ("fill valve block", block),
                  ("fill valve", fill_valve(z_valve))]
    parts += [("front turret", V.turret()), ("turret securing ring", securing_ring()),
              ("chassis spring seat", V.chassis_seat()), ("coil spring", V.spring()),
              ("axle shock bracket", V.axle_bracket()), ("axle spring seat", V.axle_spring_seat())]
    nut = fasteners.hex_nut(V.STUD.name)
    for i, (x, y) in enumerate(V.STUDS_XY, 1):
        parts.append((f"turret nut {i}", Pos(x, y, V.Z_TURRET + V.TURRET_RING_T) * nut))
    for name, shape in parts:
        export.save(name, shape, folder)
    rows, bad = export.check(folder)
    return rows, bad, [n for n, _ in parts]


def layout(names):
    """Key heights and render notes, written beside the part folders."""
    keys = ("STROKE ROD_OD ROD_ID BORE BODY_OD CLOSED OPEN RIDE_LENGTH BUMP_TRAVEL Z_LOW_SHOULDER Z_UP_SHOULDER Z_FLOOR "
            "Z_SEAL_HEAD Z_TUBE_TOP Z_FLANGE Z_ROD Z_NUT_SEAT Z_EYE Z_ACC_PORT Z_AXLE_PLATE Z_SPRING_TOP Z_SEAT Z_TURRET "
            "TURRET_H TURRET_PLATE_T TURRET_RING_T TURRET_TUBE_D HOOP_BASE_X HOOP_TOP_X HOOP_BASE_Y ACC_X ACC_D ACC_SHELL_H "
            "SPRING_RIDE_L SPRING_OD SPRING_WIRE SPRING_COILS SPRING_FREE_L SPRING_RATE_SOFT SPRING_RATE_FIRM SPRING_END_LOW SPRING_OPEN SPRING_TIGHT SPRING_END_TOP SPRING_CLOSED_GAP SPRING_TIGHT_TRAVEL CUSHION_FREE CUSHION_SQUASHED SEAL_HEAD_T SEAL_HEAD_IN PISTON_T PISTON_STACK HOSE_OD HOSE_ID").split()
    d = {k: getattr(V, k) for k in keys}
    d["PIN_D"] = PIN.d
    d.update(GROUPS)
    d["hose_points"] = hose_points()
    d["hose_collar_x"] = _line_ends()[0]
    d["HOSE_OD"], d["HOSE_ID"] = V.HOSE_OD, V.HOSE_ID
    d["weld_r"] = WELD_R
    return d


def main():
    print(f"strut: closed {V.CLOSED:.1f}  open {V.OPEN:.1f}   ride {V.RIDE_LENGTH:.1f}  bump {V.BUMP_TRAVEL:.1f}  "
          f"droop {V.OPEN - V.RIDE_LENGTH:.1f}")
    problems, out = 0, {}
    for folder, remote in (("remote reservoir", True), ("gas in rod", False)):
        print(f"\n===== {folder} =====")
        rows, bad, names = build(HERE / folder, remote)
        problems += len(bad)
        out[folder] = {"parts": names, "threads": list(THREADS), "marks": dict(MARKS)}
    out["front"] = layout(out["remote reservoir"]["parts"])
    (HERE / "layout.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
