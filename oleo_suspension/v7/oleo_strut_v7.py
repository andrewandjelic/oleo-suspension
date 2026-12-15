"""Oleo-pneumatic strut for the front of a Defender 90, version 7: version 6's strut with nothing on a hose.

    python oleo_suspension/v7/oleo_strut_v7.py

Version 6 keeps its gas in an accumulator at the end of a hose, behind a valve block. Version 7 was meant to put
the gas inside the hollow rod, the way the Nimbus and Fox air shocks do. That does not work at this strut's length
(v7/design-notes.md has the sums and the simulation), so the gas goes in the next nearest place: a rigid bottle
screwed onto the strut's own top stud, above the turret. No hose, no valve block, no separate accumulator.

  rod, piston, body, seals, mounts    version 6's, unchanged (drawn by v6's own functions)
  top stem                            longer: the bottle screws onto its M16 thread above the top nut and locks it
  gas bottle                          gas over oil, the gas always at the top, so nothing has to keep them apart
  valve                               on a plate in the bottle's floor: a sprung disc over six ports is the pressure
                                      limit, a slotted shim under that disc is the jet (it bleeds sideways, under the
                                      oil, so it cannot spray into the gas), a light ring under six more ports is the
                                      free return
  charging valve                      MS28889-2 strut valve in the bottle's cap

The valve is drawn to size to show where it goes and how big it is. Its springs are not calculated.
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
GAS_RIDE_CC = 230.0         # gas in the bottle with the car standing: version 6's figure, so its results carry over
GAS_MARGIN_CC = 25.0        # room left over the gas at full droop, so the oil never falls below the valve
STUD_HOLE = 8.5             # oil way up the top stem (v6: 7.5); the piston stem below keeps v6's 7.5
BASE_GRIP = 16.0            # M16 thread the bottle screws onto, above the top nut
SPIGOT_D = 14.0             # plain end of the stem inside the bottle's floor, where the O-ring seals
SPIGOT_L = 9.0
TIP_L, TIP_AF = 5.0, 11.5   # two flats on the stem's tip, to hold it while the nut and the bottle are done up
SPIGOT_RING_CS = 1.78       # the O-ring's cord (which size: not picked)
BOTTLE_ID = 76.0            # bottle bore
BOTTLE_WALL = 6.0           # its wall, in 6061-T6
BOTTLE_FLAT_AF = 80.0       # two spanner flats on the bottle's foot
RING = "HO-200"             # Rotor Clip internal retaining ring that holds the valve plate (2.000 in housing)
PLATE_T = 8.0               # valve plate
RECESS_D, RECESS_DEPTH = 45.0, 5.0     # oil space under the plate
JET_BOLT = "M10"            # hex bolt through the plate's middle: holds the disc and its springs
JET_BOLT_L = 16.0
JET_D = 4.9                 # the jet, as the one hole it is worth (v6's needle valve setting, 4.92 mm)
BLEED_SHIM_T = 0.5          # the slotted shim under the disc: its slots over the ports are the jet
BLOW_N, BLOW_D, BLOW_R = 6, 6.0, 13.0  # pressure limit ports, under the sprung disc
BLOW_DISC_D, BLOW_DISC_T = 33.0, 2.0   # the disc
SPRING_OD, SPRING_ID, SPRING_H, SPRING_N = 20.0, 10.2, 1.55, 3   # disc springs on the bolt (20 x 10.2 x 1.1; not calculated)
RET_N, RET_D, RET_R = 6, 5.0, 19.5     # free return ports, outside the disc
CHECK_OD, CHECK_ID, CHECK_T = 44.0, 33.0, 0.3                    # the return's check ring, under the plate
CAP_THREAD_D, CAP_PITCH = 80.0, 2.0    # cap thread
CAP_THREAD_L, CAP_PILOT_L = 12.0, 7.0  # thread, then the plain pilot with its O-ring
CAP_FLANGE_T = 8.0          # cap above the bottle's rim
CAP_FLAT_AF = 80.0          # two spanner flats on the cap
CAP_RING_CS = 2.62          # the cap O-ring's cord (which size: not picked)
# ---------------------------------------------------------------------------


def _spec(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod             # v6 looks itself up by name as it loads
    spec.loader.exec_module(mod)
    return mod


S = _spec("oleo_v6_for_v7", HERE.parent / "v6" / "oleo_strut_v6.py")     # v6's strut: its sizes and drawing functions
V, G, PIN = S.V, S.G, S.PIN
turned, thread, torus = G.turned, G.thread, G.torus
KEEPER = hardware.internal_ring(RING)
BOLT = hardware.metric(JET_BOLT)

ROD_MM2 = math.pi / 4 * V.ROD_OD ** 2
DROOP = V.OPEN - V.RIDE_LENGTH
GAS_DROOP_CC = GAS_RIDE_CC + ROD_MM2 * DROOP / 1000.0            # the gas at full droop: what the bottle has to hold
GAS_BUMP_CC = GAS_RIDE_CC - ROD_MM2 * V.BUMP_TRAVEL / 1000.0

# ---- heights ----
Z0 = V.Z_NUT_SEAT + PIN.nut_m                     # top of the top nut = underside of the bottle
Z_SP = Z0 + BASE_GRIP                             # end of the thread, start of the spigot
Z_TIP = Z_SP + SPIGOT_L + TIP_L                   # stem tip
Z_REC0 = Z_TIP + 2.0                              # floor of the oil space under the plate
Z_PLATE = Z_REC0 + RECESS_DEPTH                   # plate's underside
Z_RING = Z_PLATE + PLATE_T                        # plate's top = the retaining ring's underside
Z_FLOOR_B = Z_RING + KEEPER.groove_w + 3.0        # the bottle's own floor
POCKET_CC = math.pi / 4 * KEEPER.housing_d ** 2 * (Z_FLOOR_B - Z_RING) / 1000.0
GAS_H = math.ceil((GAS_DROOP_CC + GAS_MARGIN_CC - POCKET_CC) * 1000.0 / (math.pi / 4 * BOTTLE_ID ** 2))
Z_CEIL = Z_FLOOR_B + GAS_H                        # underside of the cap
Z_TOP = Z_CEIL + CAP_PILOT_L + CAP_THREAD_L       # the bottle's rim
Z_CAP_TOP = Z_TOP + CAP_FLANGE_T
R_OUT = BOTTLE_ID / 2 + BOTTLE_WALL
BOTTLE_CC = math.pi / 4 * BOTTLE_ID ** 2 * GAS_H / 1000.0 + POCKET_CC


# ------------------------------------------------------------------ rod end
def top_stem():
    """Rod top adapter in steel: screws into the rod, carries the top mount on its M16 thread, and goes on up
    through the top nut into the bottle's floor. Bored right through."""
    zf, zs = V.Z_FLANGE, V.Z_UP_SHOULDER
    rt, rf, rp, rs = V.ROD_THREAD_D / 2, V.TOP_FLANGE_D / 2, PIN.d / 2, SPIGOT_D / 2
    body = turned([(0, zf - 12), (rt, zf - 12, 1.0), (rt, zf - 1.5), (rt - 1.0, zf - 1.5), (rt - 1.0, zf),
                   (rf, zf, G.EDGE), (rf, zs, G.EDGE), (rp, zs), (rp, Z_SP), (rs, Z_SP), (rs, Z_TIP, 0.6), (0, Z_TIP)])
    body -= G.flats(G.FLANGE_FLAT_AF, zf + 1.5, zs + 1)
    body -= G.flats(TIP_AF, Z_SP + SPIGOT_L, Z_TIP + 1)
    body -= features.cyl_z(STUD_HOLE, zf - 13, Z_TIP + 1)
    thread("top stem", PIN.d, PIN.pitch, V.Z_NUT_SEAT - 5, Z_SP - 0.5)
    thread("top stem", V.ROD_THREAD_D, 25.4 / 16, zf - 11, zf - 2)
    return body


def rod_group():
    """v6's rod group with this version's top stem."""
    parts = S.rod_group()
    G.THREADS[:] = [t for t in G.THREADS if t["part"] != "top stem"]
    return [(n, top_stem() if n == "top stem" else shape) for n, shape in parts]


# ------------------------------------------------------------------ gas bottle
def _spigot_gland():
    """The O-ring groove in the bottle's floor, round the stem's spigot: (bottom, top, groove diameter)."""
    z = Z_SP + 3.0
    return z, z + SPIGOT_RING_CS * 1.35, SPIGOT_D + 2 * SPIGOT_RING_CS * 0.8


def bottle():
    """Bottle and floor in one piece: screws onto the top stem down against the top nut. From the bottom up: the
    M16 thread, the spigot's bore with its O-ring groove, the oil space, the pocket the valve plate sits in with
    its retaining ring groove, then the gas space and the cap's thread."""
    zg0, zg1, dg = _spigot_gland()
    rk, rg = KEEPER.housing_d / 2, KEEPER.groove_d / 2
    z_thread = Z_TOP - CAP_THREAD_L
    body = turned([
        (PIN.d / 2, Z0), (R_OUT, Z0, 2.5), (R_OUT, Z_TOP, 1.0),
        (CAP_THREAD_D / 2, Z_TOP, 0.5), (CAP_THREAD_D / 2, z_thread), (BOTTLE_ID / 2, z_thread),
        (BOTTLE_ID / 2, Z_FLOOR_B, 2.0, "r"), (rk, Z_FLOOR_B, 0.5),
        (rk, Z_RING + KEEPER.groove_w), (rg, Z_RING + KEEPER.groove_w), (rg, Z_RING), (rk, Z_RING),
        (rk, Z_PLATE), (RECESS_D / 2, Z_PLATE), (RECESS_D / 2, Z_REC0, 1.0, "r"), (SPIGOT_D / 2, Z_REC0),
        (SPIGOT_D / 2, zg1), (dg / 2, zg1), (dg / 2, zg0), (SPIGOT_D / 2, zg0), (SPIGOT_D / 2, Z_SP), (PIN.d / 2, Z_SP)])
    body -= G.flats(BOTTLE_FLAT_AF, Z0 - 1, Z0 + 14)
    thread("gas bottle", PIN.d, PIN.pitch, Z0 + 0.5, Z_SP - 0.5, internal=True)
    thread("gas bottle", CAP_THREAD_D, CAP_PITCH, z_thread + 0.5, Z_TOP - 0.5, internal=True)
    G.MARKS["gas bottle"] = {"r": R_OUT, "z0": Z0, "z1": Z_TOP, "z_floor": Z_FLOOR_B, "z_ceiling": Z_CEIL, "z_plate": Z_PLATE}
    return body


def spigot_o_ring():
    zg0, zg1, dg = _spigot_gland()
    section = (dg - SPIGOT_D) / 2 - 0.02
    return torus(SPIGOT_D + section + 0.02, section, (zg0 + zg1) / 2)


def valve_plate():
    """Steel plate across the bottle's floor. Middle: the thread the valve bolt screws into. Inner ring of holes:
    the pressure limit, shut by the sprung disc on top. Outer ring: the free return, shut by the ring underneath."""
    body = features.ring(KEEPER.housing_d - 0.1, BOLT.d, Z_PLATE, Z_RING)
    for i in range(BLOW_N):
        a = math.radians(i * 360.0 / BLOW_N)
        body -= features.cyl_z(BLOW_D, Z_PLATE - 1, Z_RING + 1, BLOW_R * math.cos(a), BLOW_R * math.sin(a))
    for i in range(RET_N):
        a = math.radians(30.0 + i * 360.0 / RET_N)      # clear of the retaining ring's lugs, which are at 0
        body -= features.cyl_z(RET_D, Z_PLATE - 1, Z_RING + 1, RET_R * math.cos(a), RET_R * math.sin(a))
    thread("valve plate", BOLT.d, BOLT.pitch, Z_PLATE + 0.3, Z_RING - 0.3, internal=True)
    solids = body.solids()
    if len(solids) != 1:
        raise RuntimeError("valve plate fell into pieces")
    return solids[0]


def valve_parts():
    """What rides on the plate: the bleed shim, the pressure limit's disc and its disc springs under the bolt's
    head, and the return's check ring with the spring that holds it up (drawn as its envelope)."""
    z = Z_RING
    slot_w = math.pi / 4 * JET_D ** 2 / (BLOW_N * BLEED_SHIM_T)      # six slots, each as high as the shim is thick
    shim = features.ring(BLOW_DISC_D, SPRING_ID, z, z + BLEED_SHIM_T)
    for i in range(BLOW_N):
        shim -= Rot(0, 0, i * 360.0 / BLOW_N) * features.box_at(BLOW_R - BLOW_D / 2, BLOW_DISC_D, -slot_w / 2, slot_w / 2, z - 1, z + BLEED_SHIM_T + 1)
    if len(shim.solids()) != 1:
        raise RuntimeError("bleed shim fell into pieces")
    out = [("bleed shim", shim.solids()[0])]
    z += BLEED_SHIM_T
    out.append(("blow-off disc", features.ring(BLOW_DISC_D, SPRING_ID, z, z + BLOW_DISC_T)))
    z += BLOW_DISC_T
    for i in range(SPRING_N):
        out.append((f"disc spring {i + 1}", features.ring(SPRING_OD, SPRING_ID, z, z + SPRING_H)))
        z += SPRING_H
    if z - JET_BOLT_L > Z_PLATE - RECESS_DEPTH + 1.0 and z - JET_BOLT_L < Z_RING - 5.0:
        bolt = Pos(0, 0, z) * fasteners.hex_bolt(JET_BOLT, JET_BOLT_L, threaded=False)
    else:
        raise RuntimeError("valve bolt does not reach through the plate, or reaches the oil space's floor")
    thread("valve bolt", BOLT.d, BOLT.pitch, z - JET_BOLT_L + 0.5, Z_RING - 0.3)
    out.append(("valve bolt", bolt))
    out.append(("return check ring", features.ring(CHECK_OD, CHECK_ID, Z_PLATE - CHECK_T, Z_PLATE)))
    out.append(("return check spring", features.ring(CHECK_OD - 2.0, CHECK_ID + 4.0, Z_REC0, Z_PLATE - CHECK_T)))
    out.append(("valve plate retaining ring", fittings.retaining_ring_internal(RING, Z_RING)))
    G.MARKS["bottle valve"] = {"z_plate": Z_PLATE, "z_top": z + BOLT.head_k, "jet_d": JET_D, "bleed_slot_w": slot_w}
    return out


def _cap_gland():
    z = Z_CEIL + 2.0
    return z, z + CAP_RING_CS * 1.35, BOTTLE_ID - 2 * CAP_RING_CS * 0.8


def cap():
    """Screwed cap: a pilot with an O-ring in the bore, the thread above it, and the charging valve in its middle."""
    zg0, zg1, dg = _cap_gland()
    z_thread = Z_TOP - CAP_THREAD_L
    rp = BOTTLE_ID / 2 - 0.05
    body = turned([(0, Z_CEIL), (rp, Z_CEIL, 0.6), (rp, zg0), (dg / 2, zg0), (dg / 2, zg1), (rp, zg1), (rp, z_thread),
                   (CAP_THREAD_D / 2, z_thread), (CAP_THREAD_D / 2, Z_TOP), (R_OUT, Z_TOP), (R_OUT, Z_CAP_TOP, 1.5), (0, Z_CAP_TOP)])
    body -= G.flats(CAP_FLAT_AF, Z_TOP + 1.0, Z_CAP_TOP + 1)
    body -= features.cyl_z(12.7, Z_CAP_TOP - 12.5, Z_CAP_TOP + 1)          # the charging valve's 1/2-20 port
    body -= features.cyl_z(4.0, Z_CEIL - 1, Z_CAP_TOP - 12.0)
    thread("bottle cap", CAP_THREAD_D, CAP_PITCH, z_thread + 0.5, Z_TOP - 0.5)
    thread("bottle cap", 12.7, 25.4 / 20, Z_CAP_TOP - 12.0, Z_CAP_TOP - 0.5, internal=True)
    return body


def cap_o_ring():
    zg0, zg1, dg = _cap_gland()
    section = (BOTTLE_ID - dg) / 2 - 0.02
    return torus(dg + section + 0.02, section, (zg0 + zg1) / 2)


def bottle_group():
    return ([("gas bottle", bottle()), ("spigot o-ring", spigot_o_ring()), ("valve plate", valve_plate())] + valve_parts()
            + [("bottle cap", cap()), ("bottle cap o-ring", cap_o_ring()), ("charging valve", G.fill_valve(Z_CAP_TOP))])


# ------------------------------------------------------------------ build
def build(folder):
    G.THREADS.clear()
    G.MARKS.clear()
    rg, bg, bottle_parts = rod_group(), S.body_group(), bottle_group()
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
    keep = {n for n, _ in parts}
    for old in sorted(pathlib.Path(folder).glob("*.stl")):       # parts this generator no longer makes
        if old.stem not in keep:
            print("removing", old.name)
            old.unlink()
            step = old.parent / "step" / (old.stem + ".step")
            if step.exists():
                step.unlink()
    for name, shape in parts:
        export.save(name, shape, folder)
    rows, bad = export.check(folder)
    return rows, bad, [n for n, _ in parts]


def main():
    top = V.Z_TURRET + V.TURRET_H
    print(f"strut: closed {V.CLOSED:.1f}  open {V.OPEN:.1f}  ride {V.RIDE_LENGTH:.1f}  bump {V.BUMP_TRAVEL:.1f}  droop {DROOP:.1f}")
    print(f"gas: {GAS_RIDE_CC:.0f} cc standing, {GAS_BUMP_CC:.0f} at full bump, {GAS_DROOP_CC:.0f} at full droop; "
          f"bottle holds {BOTTLE_CC:.0f} cc above its valve plate ({BOTTLE_CC - GAS_DROOP_CC:.0f} to spare)")
    print(f"bottle: {2 * R_OUT:.0f} across, {Z_CAP_TOP - Z0:.0f} tall on top of the nut, {Z_CAP_TOP - Z0 + 34.9:.0f} with the charging valve; "
          f"its top stands {Z_CAP_TOP + 34.9 - top:.0f} above the turret's top")
    folder = HERE / "front strut"
    rows, bad, names = build(folder)
    front = G.layout(names)
    front.update(G.GROUPS, RIDE_BAR=S.RIDE_BAR, LIFT=S.LIFT, GAS_RIDE_CC=GAS_RIDE_CC, STUD_HOLE=STUD_HOLE, BOTTLE_ID=BOTTLE_ID,
                 BOTTLE_OD=2 * R_OUT, BOTTLE_CC=BOTTLE_CC, Z_BOTTLE=Z0, Z_BOTTLE_TOP=Z_TOP, Z_CAP_TOP=Z_CAP_TOP, Z_PLATE=Z_PLATE,
                 Z_FLOOR_B=Z_FLOOR_B, Z_CEIL=Z_CEIL, JET_D=JET_D)
    out = {"front strut": {"parts": names, "threads": list(G.THREADS), "marks": dict(G.MARKS)}, "front": front}
    (HERE / "layout.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
