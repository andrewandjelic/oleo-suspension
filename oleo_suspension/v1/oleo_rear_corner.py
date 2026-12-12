"""Oleo-pneumatic strut for the rear of a classic Defender 110, version 1, drawn at ride height
beside the rear coil spring, hung from the car's lowered Terrafirma top mount.

    python oleo_suspension/v1/oleo_rear_corner.py

It is the front strut (oleo_front_corner.py) turned over: same rod, piston, shims, seal head and
body length. The body is up and hangs by an eye on the chassis pin; the rod points down and its
stem goes through the axle bracket. Only two parts differ from the front: the end cap, which
carries the eye, and the body tube, which has a port boss at its top end.

Writes two folders beside this file:
    rear remote reservoir/   oil-filled strut, hose from the port boss to a HYDAC accumulator
    rear gas in strut/       the fill valve sits in the port boss and the nitrogen in the body's top

The strut stands on the Z axis; Z = 0 is the tip of the lower mounting stem. The chassis pin runs
along X and the spring stands at +Y. Sizes with no published source are marked in the comments
and listed in oleo_suspension/dimension-sources.md.
"""
import pathlib
import sys

sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / "partlib").is_dir())))
from build123d import *  # noqa: E402,F401,F403
from partlib import export, fasteners, features, fittings, hardware  # noqa: E402

import oleo_front_corner as F  # noqa: E402

# ----------------------------- PARAMETERS (mm) -----------------------------
RIDE_LENGTH = 402.0     # eye centre to lower shoulder at ride height: mid-stroke of the stock shock, less the 2 in of TF512 (assumed)
EYE_DROP = 20.0         # eye centre beyond the body's end face
EYE_OD = 42.0           # eye outside diameter (assumed)
EYE_W = 38.0            # eye width along the pin (assumed)
EYE_BUSH_OD = 34.0      # eye bush outside diameter (assumed)
EYE_PIN_D = 19.0        # chassis pin through the eye (Bilstein lists a 19 mm eye)
PIN_NUT = hardware.metric("M12")   # nut on the end of the chassis pin (from his photo)
BOSS_D = 26.0           # port boss on the body, diameter
BOSS_L = 16.0           # port boss length out from the body
BOSS_UP = 7.0           # port centre from the bore's closed end
PORT_VALVE_D = 12.7     # port thread for the fill valve, 1/2-20
PORT_HOSE_D = 14.29     # port thread for the hose adapter, 9/16-18 (-6)
SPRING_OD = 178.0       # rear coil spring outside diameter (catalogue)
SPRING_WIRE = 17.0      # rear coil spring wire (assumed)
SPRING_COILS = 8.0      # rear coil spring coils (assumed)
SPRING_RIDE_L = 330.0   # rear spring height at ride height (Gwyn Lewis: 330 +-10)
SPRING_Y = 150.0        # spring centre from the strut axis (his photo, rough)
SEAT_RISE = 90.0        # axle spring seat above the axle shock bracket (assumed)
ACC_Y = 196.0           # accumulator centre, out from the strut axis
ACC_DROP = 150.0        # accumulator port face below the port boss
# ---------------------------------------------------------------------------

Z_SHOULDER = F.Z_LOW_SHOULDER                    # lower mounting shoulder; the stem tip is at Z = 0
Z_EYE = Z_SHOULDER + RIDE_LENGTH                 # centre of the eye and of the chassis pin
C_ROD = Z_SHOULDER + F.Z_UP_SHOULDER             # turn-over constants: a front height z becomes C - z
C_BODY = Z_EYE - EYE_DROP + F.Z_LOW_SHOULDER
REACH = F.BODY_OD / 2 + BOSS_L                   # port face out from the axis
Z_PORT = C_BODY - (F.Z_FLOOR + BOSS_UP)          # height of the port boss
Z_ACC_PORT = Z_PORT - ACC_DROP                   # accumulator oil port face (port up)
Z_SEAT = F.Z_AXLE_PLATE + SEAT_RISE              # top of the axle spring seat
Z_SPRING_TOP = Z_SEAT + SPRING_RIDE_L
CLOSED = F.CLOSED + EYE_DROP                     # eye centre to lower shoulder, full bump
OPEN = CLOSED + F.STROKE


def turned_over(shape, c):
    """A part drawn in the front strut's place, turned upside down for the rear."""
    return Pos(0, 0, c) * Rot(180, 0, 0) * shape


def at_port(shape):
    """A part drawn standing on Z = 0, moved to screw into the port boss (pointing along -Y)."""
    return Pos(0, -REACH, Z_PORT) * Rot(90, 0, 0) * shape


# ------------------------------------------------------------------ the two rear-only strut parts
def eye_cap():
    """End cap with the mounting eye, drawn in the front strut's place (eye below the body)."""
    z = F.Z_LOW_SHOULDER
    ze = z - EYE_DROP
    plug = features.turned([(0, z), (F.BODY_OD / 2, z), (F.BODY_OD / 2, z + F.CAP_FLANGE_T),
                            (25.0, z + F.CAP_FLANGE_T), (25.0, F.Z_FLOOR), (0, F.Z_FLOOR)])
    eye = features.cyl_x(EYE_OD, -EYE_W / 2, EYE_W / 2, z=ze)
    eye += features.box_at(-EYE_W / 2, EYE_W / 2, -EYE_OD / 2, EYE_OD / 2, ze, z + 0.5)
    body = plug + eye - features.cyl_x(EYE_BUSH_OD, -EYE_W / 2 - 1, EYE_W / 2 + 1, z=ze)
    solids = body.solids()
    if len(solids) != 1:
        raise RuntimeError("eye cap is not one piece")
    return solids[0]


def body_tube(port_d):
    """The front body tube with a welded port boss just inside its closed end."""
    zb = F.Z_FLOOR + BOSS_UP
    tube = F.body_tube() + features.cyl_y(BOSS_D, F.BODY_OD / 2 - 2, REACH, z=zb)
    tube -= features.cyl_y(port_d, REACH - 13, REACH + 1, z=zb)              # the threaded port
    tube -= features.cyl_y(6.0, F.BORE / 2 - 2, REACH - 12, z=zb)            # drilling into the bore
    solids = tube.solids()
    if len(solids) != 1:
        raise RuntimeError("body tube is not one piece")
    return solids[0]


# ------------------------------------------------------------------ gas side
def boss_adapter():
    """-6 port (9/16-18) to -6 JIC male, standing on Z = 0."""
    body = features.turned([(3.5, -10), (PORT_HOSE_D / 2, -10), (PORT_HOSE_D / 2, 20), (5.5, 23), (3.5, 23)])
    return body + (fittings.hex_prism(17.5, 9.0) - features.cyl_z(7.0, -1, 10))


def hose_end_on_origin():
    """The front's JIC hose end, brought to stand on Z = 0."""
    return Pos(-F.ACC_X, 0, -F.Z_ACC_PORT) * F.hose_end()


def hose():
    y0 = REACH + 30.0
    z_end = Z_ACC_PORT + 30.0
    pts = [(0, -y0, Z_PORT), (0, -(y0 + 30), Z_PORT), (0, -(ACC_Y - 28), Z_PORT - 12), (0, -(ACC_Y - 3), Z_PORT - 52),
           (0, -ACC_Y, z_end + 30), (0, -ACC_Y, z_end)]
    return features.hose(pts, F.HOSE_OD, F.HOSE_ID, straight_ends=True)


def accumulator_parts():
    """The front's accumulator, adapter, hose end, clamp and bracket, moved to the rear's place."""
    move = Pos(0, -(ACC_Y - F.ACC_X), Z_ACC_PORT - F.Z_ACC_PORT) * Rot(0, 0, -90)
    acc, z_gas = F.accumulator()
    return [("accumulator", move * acc), ("gas valve cap", move * F.gas_valve_cap(z_gas)),
            ("accumulator adapter", move * F.accumulator_adapter()), ("hose end 2", move * F.hose_end()),
            ("accumulator clamp", move * F.accumulator_clamp(z_gas)),
            ("accumulator bracket", move * F.accumulator_bracket(z_gas))]


# ------------------------------------------------------------------ the Defender round it
def top_mount():
    """Lowered rear top mount (Terrafirma TF512 pattern): a plate bolted to the chassis with the
    pin the eye hangs on. Plate shape is a stand-in; the pin and its height are what matter."""
    x0 = -EYE_W / 2
    body = features.box_at(x0 - 19, x0 - 11, -40, 40, Z_EYE - 30, Z_EYE + 110)
    body -= features.cyl_x(10.5, x0 - 20, x0 - 10, z=Z_EYE + 60) + features.cyl_x(10.5, x0 - 20, x0 - 10, z=Z_EYE + 95)
    body += features.cyl_x(30.0, x0 - 11.5, x0, z=Z_EYE)                      # shoulder the eye sits against
    body += features.cyl_x(EYE_PIN_D, x0 - 12, EYE_W / 2, z=Z_EYE)            # the pin
    body += features.cyl_x(PIN_NUT.d, EYE_W / 2 - 0.5, EYE_W / 2 + 17, z=Z_EYE)   # its threaded end
    solids = body.solids()
    if len(solids) != 1:
        raise RuntimeError("top mount is not one piece")
    return solids[0]


def along_pin(shape, x=0.0):
    """A part drawn on the Z axis, laid along the chassis pin."""
    return Pos(x, 0, Z_EYE) * Rot(0, 90, 0) * shape


def at_spring(shape):
    return Pos(0, SPRING_Y, 0) * shape


def context():
    zt = Z_SPRING_TOP
    return [
        ("top mount", top_mount()),
        ("eye bush", along_pin(features.ring(EYE_BUSH_OD, EYE_PIN_D, -EYE_W / 2, EYE_W / 2))),
        ("top mount washer", along_pin(features.ring(38.0, PIN_NUT.d, EYE_W / 2, EYE_W / 2 + 3))),
        ("top mount nut", along_pin(fasteners.hex_nut(PIN_NUT.name), x=EYE_W / 2 + 3)),
        ("axle shock bracket", F.axle_bracket()),
        ("axle spring seat", at_spring(features.ring(SPRING_OD + 16.0, 90.0, Z_SEAT - 6, Z_SEAT))),
        ("coil spring", at_spring(Pos(0, 0, Z_SEAT) * features.coil_spring(SPRING_OD, SPRING_WIRE, SPRING_RIDE_L, SPRING_COILS))),
        ("spring isolator", at_spring(features.ring(SPRING_OD + 8.0, 120.0, zt, zt + 10))),
        ("chassis spring seat", at_spring(features.ring(SPRING_OD + 22.0, 60.0, zt + 10, zt + 15))),
        # his zinc dislocation cone, drawn as a plain round cone (his is folded from plate)
        ("dislocation cone", at_spring(features.turned([(47.0, zt + 10), (50.0, zt + 10), (28.0, zt - 100), (25.0, zt - 100)]))),
    ]


# ------------------------------------------------------------------ build
def build(folder, remote):
    parts = [(name, turned_over(shape, C_ROD)) for name, shape in F.rod_group()]
    parts.append(("rod end", turned_over(F.rod_top_adapter(F.PIN.nut_m + 3.0, hollow=False), C_ROD)))
    body = [(n, s) for n, s in F.body_group() if n != "body tube"]
    body += [("body tube", body_tube(PORT_HOSE_D if remote else PORT_VALVE_D)), ("eye cap", eye_cap())]
    parts += [(name, turned_over(shape, C_BODY)) for name, shape in body]
    parts += F.mount_stack("lower", Z_SHOULDER, F.AXLE_PLATE_T, up=False)
    if remote:
        parts += [("port adapter", at_port(boss_adapter())), ("hose end 1", at_port(hose_end_on_origin())),
                  ("hose", hose())] + accumulator_parts()
    else:
        parts.append(("fill valve", at_port(F.fill_valve(0.0))))
    parts += context()
    for name, shape in parts:
        export.save(name, shape, folder)
    return export.check(folder)


def main():
    here = pathlib.Path(__file__).parent
    print(f"rear strut: closed {CLOSED:.1f}  open {OPEN:.1f}  (eye centre to lower shoulder)")
    print(f"ride height: {RIDE_LENGTH:.1f}  bump travel {RIDE_LENGTH - CLOSED:.1f}  droop travel {OPEN - RIDE_LENGTH:.1f}")
    problems = 0
    for folder, remote in (("rear remote reservoir", True), ("rear gas in strut", False)):
        print(f"\n===== {folder} =====")
        rows, bad = build(here / folder, remote)
        problems += len(bad)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
