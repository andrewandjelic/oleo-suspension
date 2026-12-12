"""Oleo-pneumatic strut for the front of a classic Defender 110, version 1, drawn at ride height
with the stock coil spring, the car's Terrafirma tubular turret and the mounts round it.

    python oleo_suspension/v1/oleo_front_corner.py

Writes two folders beside this file:
    remote reservoir/   the strut is full of oil; the nitrogen sits in a HYDAC diaphragm accumulator
                        fed through the hollow rod and a banjo on top of the turret
    gas in rod/         the same strut with a fill valve in place of the banjo: nitrogen sits in the
                        hollow rod, the way the Nimbus and Fox air shocks work

The strut stands on the Z axis, rod up (bolted to the turret, so the hose never flexes), body down
on the axle. Z = 0 is the tip of the lower mounting stem. Where each size comes from (datasheet,
catalogue, photo or assumed) is listed in oleo_suspension/dimension-sources.md.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / "partlib").is_dir())))
from build123d import *  # noqa: E402,F401,F403
from partlib import export, fasteners, features, fittings, hardware  # noqa: E402

# ----------------------------- PARAMETERS (mm) -----------------------------
STROKE = 220.0          # strut travel, full droop to full bump
ROD_OD = 31.5           # Fox 2.0 air shock shaft, 1.240 in chromoly tube
ROD_ID = 25.4           # its bore, 1.000 in
ROD_THREAD_D = 28.58    # 1-1/8-16 thread in the rod's top end (drawn plain)
BORE = 46.6             # body bore for Fox 2.0 pistons (1.834 in, not confirmed)
BODY_OD = 56.0          # our body tube outside diameter
CAP_FLANGE_T = 4.0      # lower end cap: flange thickness under the tube
CAP_PLUG_L = 10.0       # lower end cap: threaded plug length inside the tube
NUT_ZONE = 15.0         # room under the piston for its nut, the stem tip and 2 mm of air at full bump
SHIM_STACK_T = 4.0      # each valve shim stack with its clamp washer
PISTON_T = 14.0         # piston thickness (not published, assumed)
PISTON_PORT_D = 5.0     # piston port holes, 8 of them
STEM_COLLAR_T = 3.0     # collar on the piston stem that the rod end sits on
TOPOUT_L = 14.0         # top-out spacer under the seal head; the rod's oil holes sit inside it
SEAL_HEAD_IN = 24.0     # seal head length inside the tube
SEAL_HEAD_LIP = 6.0     # seal head lip above the tube
CUSHION_SQUASHED = 4.0  # bottom-out cushion thickness when fully squashed
CUSHION_FREE = 10.0     # bottom-out cushion as drawn
TOP_FLANGE_T = 8.0      # rod top adapter flange thickness
TOP_FLANGE_D = 44.0     # rod top adapter flange diameter
ROD_PORT_D = 6.0        # oil holes through the rod wall, 4 of them
STEM_BORE = 8.0         # oil passage up the top stem
PIN = hardware.metric("M16")   # mounting stems, both ends (stock is M12; the mount holes are about 20 mm)
BUSH_OD = 38.0          # mounting bush outside diameter
BUSH_T = 15.0           # mounting bush thickness as fitted
CUP_OD = 42.0           # bush cup washer diameter
CUP_T = 2.5             # bush cup washer thickness
ISO_T = 2.0             # isolation washer flange thickness
MOUNT_HOLE = 20.0       # hole in the turret top and in the axle bracket
SPRING_OD = 152.0       # front coil spring outside diameter (nominal 6 in)
SPRING_WIRE = 15.2      # front coil spring wire (NRC8044 / NRC8045)
SPRING_COILS = 9.0      # front coil spring coils (110 front NRC8044 / NRC8045: 8.9 to 9; the 90's has 7.75)
SPRING_RIDE_L = 250.0   # front spring height at ride height (Gwyn Lewis: 250 +-10)
SPRING_FREE_L = 384.3   # NRC8044 free length (the passenger side NRC8045 is 368.1)
SPRING_RATE_SOFT = 27.1 # N/mm (155 lb/in): the 110 front spring's first rate, all coils working
SPRING_RATE_FIRM = 37.7 # N/mm (215 lb/in): its second rate, once the tight coils at the top have closed
# How the 9 coils divide is not published. This split comes from the two rates and the wire: 205.9 N/mm
# per coil of this wire and diameter gives 5.47 open coils for the firm rate and 2.12 tight ones for the
# difference; the rest are the closed end coils. The tight coils are drawn closed at ride height (assumed).
SPRING_END_LOW = 0.75   # closed end coil on the axle seat, turns
SPRING_OPEN = 5.47      # open coils, turns
SPRING_TIGHT = 2.12     # tight coils, turns: at the top, as fitted
SPRING_END_TOP = 0.66   # closed end coil under the chassis seat, turns
SPRING_CLOSED_GAP = 0.6 # gap drawn between coils that are touching
SPRING_TIGHT_TRAVEL = 25.0  # how far the tight coils close in all before they touch (assumed)
TURRET_H = 185.0        # Terrafirma tubular turret, lowered pattern TF503: the standard 235 less 2 in
TURRET_PLATE_T = 5.0    # turret bridge plate thickness (assumed)
TURRET_RING_T = 5.0     # turret base ring thickness (assumed)
TURRET_TUBE_D = 25.0    # turret hoop tube diameter (his photo: about half the shock's width)
TURRET_FLANGE_D = 150.0  # turret base ring outside diameter (from photos)
TURRET_OPENING = 100.0  # hole through the base ring, the securing ring and the chassis seat (assumed)
HOOP_BASE_X = 53.5      # hoop centre plane out from the axis at the base ring (product photo proportions)
HOOP_TOP_X = 37.75      # hoop centre plane out from the axis at the top (the hoops lean in)
HOOP_BASE_Y = 32.0      # each hoop foot fore and aft of the axis
HOOP_TOP_R = 25.0       # bend radius of the hoop's top, to the tube centre
STUD = hardware.metric("M8")   # turret securing ring studs
STUD_PCD = 132.0        # turret stud pitch circle (from photos)
RING_T = 6.0            # turret securing ring thickness
SEAT_T = 5.0            # chassis spring seat plate thickness (assumed)
AXLE_PLATE_T = 5.0      # axle shock bracket plate thickness (assumed)
ACC_D = 93.0            # HYDAC SBO210-0.32E1: shell diameter
ACC_SHELL_H = 95.0      # HYDAC: shell height (116 port face to shell top, less the 21 hex)
ACC_HEX_AF = 30.0       # HYDAC: oil port hexagon across flats (EN datasheet; the US one says 36)
ACC_HEX_H = 21.0        # HYDAC: oil port hexagon height
ACC_VALVE_D = 28.0      # HYDAC: gas valve stub, M28 x 1.5
ACC_VALVE_H = 23.0      # HYDAC: gas valve stub height
ACC_X = 150.0           # accumulator centre, out from the strut axis
ACC_DROP = 150.0        # accumulator port face below the banjo
HOSE_OD = 11.7          # -6 PTFE stainless braided hose (Aeroquip 2807-6)
HOSE_ID = 7.9           # its bore
# ---------------------------------------------------------------------------

BANJO = fittings.banjo(PIN.name)
G12 = 20.955            # G1/2 thread outside diameter
JIC6 = 14.29            # 9/16-18 JIC male thread outside diameter

# ---- derived lengths ----
CAP_T = CAP_FLANGE_T + CAP_PLUG_L
PISTON_STACK = STEM_COLLAR_T + 2 * SHIM_STACK_T + PISTON_T          # rod end down to the nut's top face
BORE_L = NUT_ZONE + PISTON_STACK + TOPOUT_L + STROKE               # bore floor to seal head
SEAL_HEAD_T = SEAL_HEAD_IN + SEAL_HEAD_LIP
CLOSED = CAP_T + BORE_L + SEAL_HEAD_T + CUSHION_SQUASHED + TOP_FLANGE_T   # shoulder to shoulder, full bump
OPEN = CLOSED + STROKE
ROD_L = CLOSED - TOP_FLANGE_T - CAP_T - NUT_ZONE - PISTON_STACK
END_STACK = CUP_T + BUSH_T + ISO_T                                  # mounting shoulder to the mount plate
PIN_L = END_STACK + BUSH_T + CUP_T                                  # shoulder to the nut's seat, less the plate

# ---- heights (Z) at ride height ----
Z_LOW_SHOULDER = PIN_L + AXLE_PLATE_T + PIN.nut_m + 3.0             # stem tip at Z = 0
Z_AXLE_PLATE = Z_LOW_SHOULDER - END_STACK                           # top face of the axle shock bracket
Z_SPRING_TOP = Z_AXLE_PLATE + SPRING_RIDE_L
Z_SEAT = Z_SPRING_TOP + RING_T                                      # underside of the chassis spring seat
Z_TURRET = Z_SEAT + SEAT_T                                          # turret base
Z_TURRET_UNDER = Z_TURRET + TURRET_H - TURRET_PLATE_T                     # underside of the turret top
Z_UP_SHOULDER = Z_TURRET_UNDER - END_STACK
RIDE_LENGTH = Z_UP_SHOULDER - Z_LOW_SHOULDER
BUMP_TRAVEL = RIDE_LENGTH - CLOSED                                  # travel left to full bump at ride height
Z_FLOOR = Z_LOW_SHOULDER + CAP_T
Z_SEAL_HEAD = Z_FLOOR + BORE_L                                      # seal head's bottom face
Z_TUBE_TOP = Z_SEAL_HEAD + SEAL_HEAD_IN
Z_FLANGE = Z_UP_SHOULDER - TOP_FLANGE_T                             # rod top = underside of the top flange
Z_ROD = Z_FLANGE - ROD_L                                            # rod's bottom end
Z_NUT_SEAT = Z_UP_SHOULDER + PIN_L + TURRET_PLATE_T                       # where the top nut sits
Z_EYE = Z_NUT_SEAT + PIN.nut_m + BANJO.washer_t + BANJO.eye_w / 2   # banjo centre
Z_ACC_PORT = Z_EYE - ACC_DROP                                       # accumulator oil port face (port up)

STUDS_XY = features.bolt_circle(4, STUD_PCD)
SHIMS_COMP = [40.64, 36.2, 34.29, 27.94, 24.13, 20.32]   # Fox 2.0 compression shim diameters
SHIMS_REB = [36.2, 34.29, 27.94, 24.13, 20.32]           # Fox 2.0 rebound shim diameters
SHIM_ID = 12.8                                            # Fox shim bore, 0.504 in
POST_D = 12.7                                             # piston stem, 1/2 in
POST_NUT = hardware.metric("M12")                         # stands in for the 1/2-20 lock nut


# ------------------------------------------------------------------ the strut
def rod():
    body = features.ring(ROD_OD, ROD_ID, Z_ROD, Z_FLANGE)
    body -= features.cyl_z(ROD_THREAD_D, Z_FLANGE - 12, Z_FLANGE + 1)            # thread for the top adapter
    for a in (0, 90):
        body -= Rot(0, 0, a) * features.cyl_x(ROD_PORT_D, -ROD_OD, ROD_OD, z=Z_ROD + 10)
    return body


def rod_top_adapter(tip_above_nut, hollow=True):
    """Screws into the rod; its flange is the upper mounting shoulder and its hollow stem goes up
    through the turret. tip_above_nut = how far the stem runs past the top nut's seat. The rear
    strut uses it solid (hollow=False) as its lower stem."""
    z_tip = Z_NUT_SEAT + tip_above_nut
    body = features.turned([(0, Z_FLANGE - 12), (ROD_THREAD_D / 2, Z_FLANGE - 12), (ROD_THREAD_D / 2, Z_FLANGE),
                            (TOP_FLANGE_D / 2, Z_FLANGE), (TOP_FLANGE_D / 2, Z_UP_SHOULDER),
                            (PIN.d / 2, Z_UP_SHOULDER), (PIN.d / 2, z_tip), (0, z_tip)])
    return body - features.cyl_z(STEM_BORE, Z_FLANGE - 13, z_tip - 4) if hollow else body


def piston_stem():
    """Welded into the rod's bottom end (Fox part 224-00-006 does this job): plug, collar and the
    post that carries the shims, the piston and the nut."""
    z = Z_ROD
    z_nut_top = z - PISTON_STACK
    z_tip = z_nut_top - POST_NUT.nut_m - 2
    return features.turned([(0, z + 6), (ROD_ID / 2, z + 6), (ROD_ID / 2, z), (19, z), (19, z - STEM_COLLAR_T),
                            (POST_D / 2, z - STEM_COLLAR_T), (POST_D / 2, z_nut_top), (POST_NUT.d / 2, z_nut_top),
                            (POST_NUT.d / 2, z_tip), (0, z_tip)])


def shim_stack(z_piston_face, up, diameters):
    """Valve shims as one stepped part, largest against the piston, then the clamp washer."""
    t = 0.3
    d = 1 if up else -1
    pts = [(SHIM_ID / 2, z_piston_face)]
    z = z_piston_face
    for od in diameters:
        pts += [(od / 2, z), (od / 2, z + d * t)]
        z += d * t
    z_end = z_piston_face + d * SHIM_STACK_T
    pts += [(11.0, z), (11.0, z_end), (SHIM_ID / 2, z_end)]
    return features.turned(pts if up else pts[::-1])


def piston():
    z0 = Z_ROD - STEM_COLLAR_T - SHIM_STACK_T - PISTON_T
    body = features.turned([(SHIM_ID / 2, z0), (BORE / 2 - 0.1, z0), (BORE / 2 - 0.1, z0 + 4),
                            (BORE / 2 - 1.6, z0 + 4), (BORE / 2 - 1.6, z0 + 10), (BORE / 2 - 0.1, z0 + 10),
                            (BORE / 2 - 0.1, z0 + PISTON_T), (SHIM_ID / 2, z0 + PISTON_T)])
    return body - features.holes(features.bolt_circle(8, 30.0), PISTON_PORT_D, z0 - 1, PISTON_T + 2)


def body_tube():
    z0 = Z_LOW_SHOULDER + CAP_FLANGE_T
    return features.turned([(BODY_OD / 2, z0), (BODY_OD / 2, Z_TUBE_TOP), (25.0, Z_TUBE_TOP),
                            (25.0, Z_SEAL_HEAD + 8), (BORE / 2, Z_SEAL_HEAD + 8), (BORE / 2, Z_FLOOR),
                            (25.0, Z_FLOOR), (25.0, z0 + 2), (27.0, z0 + 2), (27.0, z0)])


def end_cap():
    """Lower end: screws into the tube, seals on an O-ring, and carries the lower mounting stem."""
    z = Z_LOW_SHOULDER
    return features.turned([(0, 0), (PIN.d / 2, 0), (PIN.d / 2, z), (BODY_OD / 2, z), (BODY_OD / 2, z + CAP_FLANGE_T),
                            (25.0, z + CAP_FLANGE_T), (25.0, Z_FLOOR), (0, Z_FLOOR)])


def seal_head():
    z = Z_SEAL_HEAD
    r = ROD_OD / 2 + 0.15
    body = features.turned([
        (r, z), (BORE / 2, z), (BORE / 2, z + 2.5), (BORE / 2 - 2.3, z + 2.5), (BORE / 2 - 2.3, z + 6),
        (BORE / 2, z + 6), (BORE / 2, z + 8), (25.0, z + 8), (25.0, z + SEAL_HEAD_IN),
        (BODY_OD / 2, z + SEAL_HEAD_IN), (BODY_OD / 2, z + SEAL_HEAD_T), (19.5, z + SEAL_HEAD_T),
        (19.5, z + SEAL_HEAD_T - 5), (r, z + SEAL_HEAD_T - 5), (r, z + 19), (19.75, z + 19), (19.75, z + 13),
        (r, z + 13), (r, z + 11), (17.35, z + 11), (17.35, z + 1.5), (r, z + 1.5)])
    # two blind holes in the top face for a pin spanner
    return body - features.holes([(23.5, 0), (-23.5, 0)], 4.0, z + SEAL_HEAD_T - 4, 5)


def topout_spacer():
    """Hangs under the seal head and lands on the stem collar at full droop. Its four windows
    keep the rod's oil holes open."""
    body = features.ring(40.0, ROD_OD + 1.0, Z_SEAL_HEAD - TOPOUT_L, Z_SEAL_HEAD)
    for a in (45, 135):
        body -= Rot(0, 0, a) * features.box_at(-25, 25, -5, 5, Z_SEAL_HEAD - TOPOUT_L - 1, Z_SEAL_HEAD - 4)
    solids = body.solids()
    if len(solids) != 1:
        raise RuntimeError("top-out spacer fell into pieces")
    return solids[0]


def cup_washer(z_bush_face, up):
    """Dished washer against a bush: flat disc with a short rim round the bush. z_bush_face is
    the bush's end; `up` says which way the washer lies from it."""
    d = 1 if up else -1
    z0, z1 = z_bush_face, z_bush_face + d * CUP_T
    pts = [(PIN.d / 2, z0), (BUSH_OD / 2 + 0.01, z0), (BUSH_OD / 2 + 0.01, z0 - d * 2.0),
           (CUP_OD / 2, z0 - d * 2.0), (CUP_OD / 2, z1), (PIN.d / 2, z1)]
    return features.turned(pts if up else pts[::-1])


def isolation_washer(z_plate_face, plate_t, up):
    """Flanged sleeve that centres the stem in the mount hole (the Gwyn Lewis idea): flange on the
    strut's side of the plate, lip reaching through the hole. `up` = the plate is above it."""
    d = 1 if up else -1
    z0 = z_plate_face - d * ISO_T
    pts = [(PIN.d / 2, z0), (CUP_OD / 2, z0), (CUP_OD / 2, z_plate_face), (MOUNT_HOLE / 2, z_plate_face),
           (MOUNT_HOLE / 2, z_plate_face + d * plate_t), (PIN.d / 2, z_plate_face + d * plate_t)]
    return features.turned(pts if up else pts[::-1])


def mount_stack(prefix, z_shoulder, plate_t, up):
    """Bushes and washers on one stem, from the strut's shoulder through the mount plate, plus the
    nut. Returns [(name, shape)]."""
    d = 1 if up else -1
    z = z_shoulder
    out = [(f"{prefix} cup washer 1", cup_washer(z + d * CUP_T, not up))]
    z += d * CUP_T
    out.append((f"{prefix} bush 1", features.ring(BUSH_OD, PIN.d, min(z, z + d * BUSH_T), max(z, z + d * BUSH_T))))
    z += d * BUSH_T
    out.append((f"{prefix} isolation washer", isolation_washer(z + d * ISO_T, plate_t, up)))
    z += d * (ISO_T + plate_t)
    out.append((f"{prefix} bush 2", features.ring(BUSH_OD, PIN.d, min(z, z + d * BUSH_T), max(z, z + d * BUSH_T))))
    z += d * BUSH_T
    out.append((f"{prefix} cup washer 2", cup_washer(z, up)))
    z += d * CUP_T
    nut = fasteners.hex_nut(PIN.name)
    out.append((f"{prefix} nut", Pos(0, 0, z if up else z - PIN.nut_m) * nut))
    return out


# ------------------------------------------------------------------ gas side, remote reservoir
def banjo_parts():
    z = Z_NUT_SEAT + PIN.nut_m
    eye = Pos(0, 0, Z_EYE) * fittings.banjo_eye(PIN.name, pipe_d=10.0, tail=15.0)
    return [("banjo washer 1", Pos(0, 0, z) * fittings.seal_washer(PIN.name)),
            ("banjo eye", eye),
            ("banjo washer 2", Pos(0, 0, z + BANJO.washer_t + BANJO.eye_w) * fittings.seal_washer(PIN.name)),
            ("banjo cap nut", Pos(0, 0, z + 2 * BANJO.washer_t + BANJO.eye_w) * fittings.cap_nut(PIN.name))]


def accumulator():
    """HYDAC SBO210-0.32E1, oil port up at (ACC_X, Z_ACC_PORT), gas valve down. The shell outline
    is traced from HYDAC's drawing and scaled to the datasheet diameter and height."""
    R, A = ACC_D / 2, ACC_SHELL_H
    z_shell_top = Z_ACC_PORT - ACC_HEX_H                 # the oil end of the shell
    z_gas = z_shell_top - A                              # the gas end of the shell
    seam = 0.30                                          # the weld seam, drawn as a low bead
    # (fraction of shell height from the gas end, fraction of the radius)
    shape = [(0.0, 0.43), (0.024, 0.58), (0.05, 0.68), (0.075, 0.77), (0.11, 0.88), (0.15, 0.96), (0.19, 1.0),
             (seam - 0.02, 1.0), (seam - 0.01, 1.026), (seam + 0.01, 1.026), (seam + 0.02, 1.0),
             (0.60, 1.0), (0.654, 0.972), (0.70, 0.944), (0.76, 0.90), (0.81, 0.852), (0.859, 0.787),
             (0.907, 0.692), (0.956, 0.572), (0.985, 0.47)]
    pts = [(0, z_gas - ACC_VALVE_H), (ACC_VALVE_D / 2, z_gas - ACC_VALVE_H), (ACC_VALVE_D / 2, z_gas)]
    pts += [(R * r, z_gas + A * t) for t, r in shape]
    pts += [(12.0, z_shell_top), (0, z_shell_top)]
    shell = features.turned(pts)
    hexagon = Pos(0, 0, z_shell_top - 0.5) * fittings.hex_prism(ACC_HEX_AF, ACC_HEX_H + 0.5)
    body = shell + hexagon - features.cyl_z(G12, Z_ACC_PORT - 14, Z_ACC_PORT + 1)
    return Pos(ACC_X, 0, 0) * body, z_gas


def gas_valve_cap(z_gas):
    return Pos(ACC_X, 0, 0) * features.turned([(ACC_VALVE_D / 2, z_gas - 3), (18.0, z_gas - 3), (18.0, z_gas - ACC_VALVE_H - 5),
                                              (0, z_gas - ACC_VALVE_H - 5), (0, z_gas - ACC_VALVE_H),
                                              (ACC_VALVE_D / 2, z_gas - ACC_VALVE_H)])


def accumulator_adapter():
    """G1/2 male (into the accumulator) to -6 JIC male, 27 mm hexagon."""
    z = Z_ACC_PORT
    body = features.turned([(4.0, z - 13), (G12 / 2, z - 13), (G12 / 2, z), (JIC6 / 2, z), (JIC6 / 2, z + 20),
                            (5.5, z + 23), (4.0, z + 23)])
    body += Pos(0, 0, z) * fittings.hex_prism(27.0, 9.0) - features.cyl_z(8.0, z - 1, z + 10)
    return Pos(ACC_X, 0, 0) * body


def hose_end():
    """-6 JIC swivel hose end: the nut over the adapter's cone and the socket crimped on the hose."""
    z = Z_ACC_PORT
    nut = Pos(0, 0, z + 11) * fittings.hex_prism(17.5, 15.0) - features.cyl_z(JIC6, z + 10, z + 23)
    nut -= features.cyl_z(HOSE_ID, z + 22, z + 27)
    socket = features.ring(17.0, HOSE_ID, z + 26 - 0.01, z + 30) + features.ring(17.0, HOSE_OD, z + 30 - 0.01, z + 52)
    return Pos(ACC_X, 0, 0) * (nut + socket)


def hose():
    x0 = BANJO.eye_od / 2 + 15.0
    z_end = Z_ACC_PORT + 30
    pts = [(x0, 0, Z_EYE), (x0 + 30, 0, Z_EYE), (ACC_X - 28, 0, Z_EYE - 12), (ACC_X - 3, 0, Z_EYE - 52),
           (ACC_X, 0, z_end + 30), (ACC_X, 0, z_end)]
    return features.hose(pts, HOSE_OD, HOSE_ID, straight_ends=True)


def hose_collar():
    x0 = BANJO.eye_od / 2 + 15.0
    return features.cyl_x(17.0, x0 - 12, x0 + 14, z=Z_EYE) - features.cyl_x(HOSE_OD, x0 - 13, x0 + 15, z=Z_EYE)


def accumulator_clamp(z_gas):
    z = z_gas + ACC_SHELL_H * 0.48
    return Pos(ACC_X, 0, 0) * features.ring(ACC_D + 5.0, ACC_D, z - 12.5, z + 12.5)


def accumulator_bracket(z_gas):
    z = z_gas + ACC_SHELL_H * 0.48
    x = ACC_X + ACC_D / 2 + 2.5
    return features.box_at(x, x + 4, -35, 35, z - 45, z + 45)


# ------------------------------------------------------------------ gas side, gas in the rod
def valve_block():
    """Screws on the stem in place of the banjo and carries the fill valve."""
    z = Z_NUT_SEAT + PIN.nut_m
    body = features.ring(30.0, 6.0, z, z + 32)
    body -= features.cyl_z(PIN.d, z - 1, z + 14)                 # onto the stem
    body -= features.cyl_z(12.7, z + 19, z + 33)                 # 1/2-20 port for the valve
    flats = features.box_at(-20, 20, -20, 20, z + 20, z + 28) - features.box_at(-13, 13, -20, 20, z + 19, z + 29)
    return body - flats, z + 32


def fill_valve(z_seat):
    """MS28889-2 high-pressure charging valve (aircraft strut valve), sizes from the MS drawing:
    1/2-20 thread, 3/4 in hexagons, .305-32 stem, 1.865 in overall with its cap."""
    z = z_seat
    thread = features.cyl_z(12.7, z - 12.5, z)
    body_hex = Pos(0, 0, z) * fittings.hex_prism(19.05, 8.7)
    swivel = Pos(0, 0, z + 8.7 - 0.01) * fittings.hex_prism(19.05, 8.0)
    stem = features.cyl_z(7.75, z + 16.6, z + 34.9 - 12.0)
    cap = features.cyl_z(10.0, z + 34.9 - 12.7, z + 34.9)
    return thread + body_hex + swivel + stem + cap


# ------------------------------------------------------------------ the Defender round it
def turret():
    """Terrafirma tubular front turret as fitted to this car: two hoops of tube leaning in from a
    flat base ring, bridged at the top by the plate the shock hangs from. One welded part. The
    layout is from Terrafirma's product pictures and the owner's photo; the sizes are scaled from
    those, not measured."""
    z0 = Z_TURRET
    z_top = z0 + TURRET_H                                # top face of the bridge plate
    z_mid = z_top - TURRET_PLATE_T / 2                   # hoop centre line at its highest point
    zc = z_mid - HOOP_TOP_R                              # centre of the hoop's top bend
    body = features.ring(TURRET_FLANGE_D, TURRET_OPENING, z0, z0 + TURRET_RING_T)
    body -= features.holes(STUDS_XY, STUD.clearance("medium"), z0 - 1, TURRET_RING_T + 2)

    def hoop(side):
        def at(y, z):                                    # a point on the leaning plane of this hoop
            x = HOOP_BASE_X + (HOOP_TOP_X - HOOP_BASE_X) * (z - z0) / (z_mid - z0)
            return (side * x, y, z)
        bend = [at(-HOOP_TOP_R * math.cos(math.radians(a)), zc + HOOP_TOP_R * math.sin(math.radians(a)))
                for a in (20, 55, 90, 125, 160)]
        y_leg = HOOP_BASE_Y + (HOOP_TOP_R - HOOP_BASE_Y) * 0.85
        z_leg = z0 + 1 + (zc - z0 - 1) * 0.85
        pts = [at(-HOOP_BASE_Y, z0 + 2.5), at(-y_leg, z_leg)] + bend + [at(y_leg, z_leg), at(HOOP_BASE_Y, z0 + 2.5)]
        return features.hose(pts, TURRET_TUBE_D, straight_ends=True)

    half = HOOP_TOP_X - 6.0
    plate = features.box_at(-half, half, -25, 25, z_top - TURRET_PLATE_T, z_top)
    for y in (-25, 22):                                  # the plate's two turned-down edges
        plate += features.box_at(-half, half, y, y + 3, z_top - TURRET_PLATE_T - 12, z_top - TURRET_PLATE_T + 1)
    plate -= features.cyl_z(MOUNT_HOLE, z_top - TURRET_PLATE_T - 1, z_top + 1)
    body = body + hoop(1) + hoop(-1) + plate
    solids = body.solids()
    if len(solids) != 1:
        raise RuntimeError("turret did not weld into one part")
    return solids[0]


def securing_ring():
    """Ring with four studs that sits on top of the spring and holds the turret down."""
    body = features.ring(TURRET_FLANGE_D, TURRET_OPENING + 4.0, Z_SPRING_TOP, Z_SEAT)
    for x, y in STUDS_XY:
        body += features.cyl_z(STUD.d, Z_SEAT - 1, Z_TURRET + TURRET_RING_T + STUD.nut_m + 4, x, y)
    return body


def chassis_seat():
    body = features.ring(TURRET_FLANGE_D + 20.0, TURRET_OPENING, Z_SEAT, Z_TURRET)
    return body - features.holes(STUDS_XY, STUD.clearance("medium"), Z_SEAT - 1, SEAT_T + 2)


def axle_bracket():
    """Plate on the axle that the lower stem goes through, inside the spring seat."""
    return features.ring(70.0, MOUNT_HOLE, Z_AXLE_PLATE - AXLE_PLATE_T, Z_AXLE_PLATE)


def axle_spring_seat():
    return features.ring(SPRING_OD + 16.0, 70.0, Z_AXLE_PLATE - 6.0, Z_AXLE_PLATE)


def spring():
    """110 front spring at ride height: closed end coil, open coils, the tight coils (closed) at the top."""
    shut = SPRING_WIRE + SPRING_CLOSED_GAP
    rise = SPRING_RIDE_L - SPRING_WIRE / 2
    open_pitch = (rise - shut * (SPRING_END_LOW + SPRING_TIGHT + SPRING_END_TOP)) / SPRING_OPEN
    return Pos(0, 0, Z_AXLE_PLATE) * features.coil_spring_sections(
        SPRING_OD, SPRING_WIRE, [(SPRING_END_LOW, shut), (SPRING_OPEN, open_pitch), (SPRING_TIGHT, shut), (SPRING_END_TOP, shut)])


# ------------------------------------------------------------------ build
def rod_group():
    """Everything that moves with the rod, less the top adapter. [(name, shape)]"""
    z_post = Z_ROD - STEM_COLLAR_T
    return [
        ("rod", rod()),
        ("piston stem", piston_stem()),
        ("shim stack compression", shim_stack(z_post - SHIM_STACK_T, True, SHIMS_COMP)),
        ("piston", piston()),
        ("piston wear band", features.ring(BORE, BORE - 3.2, z_post - SHIM_STACK_T - PISTON_T + 4, z_post - SHIM_STACK_T - PISTON_T + 10)),
        ("shim stack rebound", shim_stack(z_post - SHIM_STACK_T - PISTON_T, False, SHIMS_REB)),
        ("piston nut", Pos(0, 0, Z_ROD - PISTON_STACK - POST_NUT.nut_m) * fasteners.hex_nut(POST_NUT.name)),
        ("bottom-out cushion", features.ring(TOP_FLANGE_D, ROD_OD + 1.0, Z_FLANGE - CUSHION_FREE, Z_FLANGE)),
    ]


def body_group():
    """The body and what is fixed in it, less the end cap. [(name, shape)]"""
    return [
        ("body tube", body_tube()),
        ("end cap o-ring", features.ring(54.0, 50.0, Z_LOW_SHOULDER + CAP_FLANGE_T, Z_LOW_SHOULDER + CAP_FLANGE_T + 2)),
        ("seal head", seal_head()),
        ("seal head o-ring", features.ring(BORE, BORE - 4.6, Z_SEAL_HEAD + 2.5, Z_SEAL_HEAD + 6)),
        ("rod bushing", features.ring(34.7, ROD_OD, Z_SEAL_HEAD + 1.5, Z_SEAL_HEAD + 11)),
        ("rod seal", features.ring(39.5, ROD_OD, Z_SEAL_HEAD + 13, Z_SEAL_HEAD + 19)),
        ("rod wiper", features.ring(39.0, ROD_OD, Z_SEAL_HEAD + SEAL_HEAD_T - 5, Z_SEAL_HEAD + SEAL_HEAD_T)),
        ("top-out spacer", topout_spacer()),
    ]


def build(folder, remote):
    parts = rod_group() + body_group() + [("end cap", end_cap())]
    parts += mount_stack("lower", Z_LOW_SHOULDER, AXLE_PLATE_T, up=False)
    parts += mount_stack("upper", Z_UP_SHOULDER, TURRET_PLATE_T, up=True)
    if remote:
        tip = PIN.nut_m + 2 * BANJO.washer_t + BANJO.eye_w + 12.0
        stem = rod_top_adapter(tip)
        stem -= features.cyl_x(5.0, -PIN.d, PIN.d, z=Z_EYE)                      # cross hole into the banjo
        acc, z_gas = accumulator()
        parts += [("rod top adapter", stem)] + banjo_parts() + [
            ("hose", hose()), ("hose collar", hose_collar()), ("hose end", hose_end()),
            ("accumulator adapter", accumulator_adapter()), ("accumulator", acc),
            ("gas valve cap", gas_valve_cap(z_gas)), ("accumulator clamp", accumulator_clamp(z_gas)),
            ("accumulator bracket", accumulator_bracket(z_gas))]
    else:
        block, z_valve = valve_block()
        parts += [("rod top adapter", rod_top_adapter(PIN.nut_m + 12.0)), ("fill valve block", block),
                  ("fill valve", fill_valve(z_valve))]
    parts += [("front turret", turret()), ("turret securing ring", securing_ring()), ("chassis spring seat", chassis_seat()),
              ("coil spring", spring()), ("axle shock bracket", axle_bracket()), ("axle spring seat", axle_spring_seat())]
    nut = fasteners.hex_nut(STUD.name)
    for i, (x, y) in enumerate(STUDS_XY, 1):
        parts.append((f"turret nut {i}", Pos(x, y, Z_TURRET + TURRET_RING_T) * nut))
    for name, shape in parts:
        export.save(name, shape, folder)
    return export.check(folder)


def main():
    here = pathlib.Path(__file__).parent
    rod_area = math.pi * ROD_OD ** 2 / 400                                       # cm2
    print(f"strut: closed {CLOSED:.1f}  open {OPEN:.1f}  rod {ROD_L:.1f} long  bore {BORE_L:.1f} long")
    print(f"ride height: shoulder to shoulder {RIDE_LENGTH:.1f}  bump travel {BUMP_TRAVEL:.1f}  droop travel {OPEN - RIDE_LENGTH:.1f}")
    print(f"rod area {rod_area:.2f} cm2  oil moved over the stroke {rod_area * STROKE / 10:.0f} cc")
    problems = 0
    for folder, remote in (("remote reservoir", True), ("gas in rod", False)):
        print(f"\n===== {folder} =====")
        rows, bad = build(here / folder, remote)
        problems += len(bad)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
