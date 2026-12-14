"""Standard fasteners as ready solids, from bd_warehouse (ISO tables and real thread geometry).

    from partlib import fasteners
    bolt = fasteners.hex_bolt("M8", 30)                 # threaded, one solid
    nut = fasteners.hex_nut("M8")                       # plain hole, fast
    placed = Pos(24, 24, 30) * bolt                     # build123d placement

    flanged = fasteners.hex_flange_bolt("M12", 100)     # hex head with a washer flange
    gear = fasteners.spur_gear(2.0, 24, 10, bore=8)     # involute spur gear, axis on Z
    washer = fasteners.plain_washer("M4")               # ISO 7089 plain washer
    screw = fasteners.countersunk_screw("M5", 12)       # ISO 10642 countersunk socket screw
    cap = fasteners.socket_head_screw("M5", 16)         # ISO 4762 socket head cap screw
    slotted = fasteners.cheese_head_screw("M5", 12)     # ISO 1207 slotted cheese head
    grub = fasteners.set_screw("M8", 10)                # ISO 4026 socket set screw
    inch = fasteners.inch_hex_bolt("1/2-20", 50.8)      # inch hex cap screw, plain shank
    lock = fasteners.inch_hex_nut("1/2-20", "lock")     # inch nut: "full", "jam" or "lock"
    flat = fasteners.inch_washer("1/2-20")              # SAE flat washer

Orientation of what comes back (mm, Z up):
  hex_bolt, hex_flange_bolt, socket_head_screw, cheese_head_screw: underside of the head at Z = 0,
      head above, shank pointing down to Z = -length.
  set_screw: top at Z = 0, pointing down to Z = -length.
  hex_nut:  bottom face at Z = 0, top at Z = +height, axis on Z.
  plain_washer: bottom face at Z = 0, top at Z = +thickness, axis on Z.
  countersunk_screw: flat top of the head at Z = 0, the screw pointing down to Z = -length.

Do not hand-write threads or hex heads in a part generator; call these.
"""
from build123d import MM, Align, Cylinder
from bd_warehouse.fastener import (CheeseHeadScrew, CounterSunkScrew, HexHeadScrew, HexHeadWithFlangeScrew, HexNut, PlainWasher, SetScrew,
                                   SocketHeadCapScrew)
from bd_warehouse.gear import SpurGear

from . import hardware


def _size(name):
    m = hardware.metric(name)
    return f"{m.name}-{m.pitch:g}"


def _one_solid(shape):
    """bd_warehouse builds a threaded part as a stack of solids. Fuse them so a STEP import
    gives ONE part, and so volume and clash checks are right."""
    solids = shape.solids()
    if len(solids) == 1:
        return solids[0]
    fused = solids[0].fuse(*solids[1:]).clean()
    if len(fused.solids()) != 1 or not fused.is_valid:
        raise RuntimeError("fastener did not fuse into one valid solid")
    return fused.solids()[0]


def hex_bolt(size, length, threaded=True, standard="iso4017"):
    """Hex head bolt. size like "M8"; length under the head in mm.
    iso4017 = fully threaded, iso4014 = partly threaded. threaded=False gives a plain shank
    (much lighter file; use it for reference stand-ins and clearance checks)."""
    screw = HexHeadScrew(size=_size(size), length=length * MM, fastener_type=standard, simple=not threaded)
    return _one_solid(screw)


def hex_flange_bolt(size, length, threaded=True, standard="din1665"):
    """Hex bolt with a washer flange under the head (din1662 light, din1665 heavy series; M8 to
    M14 here). Same orientation as hex_bolt: underside of the flange at Z = 0. Also the nearest
    standard stand-in for a 12-point flange bolt, whose head bd_warehouse does not have."""
    screw = HexHeadWithFlangeScrew(size=_size(size), length=length * MM, fastener_type=standard, simple=not threaded)
    return _one_solid(screw)


def hex_nut(size, threaded=False, standard="iso4032"):
    """Hex nut. threaded=False has a plain hole, which is right for clearance checks. A threaded
    nut placed on a threaded bolt reports an overlap unless its thread is turned into phase with
    the bolt's, so keep nuts plain unless the thread itself matters."""
    return _one_solid(HexNut(size=_size(size), fastener_type=standard, simple=not threaded))


def countersunk_screw(size, length, threaded=False, standard="iso10642"):
    """Countersunk screw (iso10642 hexagon socket, iso2009 slotted, iso7046 cross recess; M2 to
    M20 by standard). length is overall, as these screws are measured. The flat top of the head
    is at Z = 0 and the screw points down to Z = -length."""
    return _one_solid(CounterSunkScrew(size=_size(size), length=length * MM, fastener_type=standard, simple=not threaded))


def socket_head_screw(size, length, threaded=False, standard="iso4762"):
    """Socket head cap screw (ISO 4762). Same orientation as hex_bolt: underside of the head at
    Z = 0, head above, shank down to Z = -length."""
    return _one_solid(SocketHeadCapScrew(size=_size(size), length=length * MM, fastener_type=standard, simple=not threaded))


def cheese_head_screw(size, length, threaded=False, standard="iso1207"):
    """Slotted cheese head screw (ISO 1207). Underside of the head at Z = 0, shank down to Z = -length."""
    return _one_solid(CheeseHeadScrew(size=_size(size), length=length * MM, fastener_type=standard, simple=not threaded))


def set_screw(size, length, threaded=False, standard="iso4026"):
    """Hexagon socket set screw (grub screw; iso4026 flat point). Top at Z = 0, down to Z = -length."""
    return _one_solid(SetScrew(size=_size(size), length=length * MM, fastener_type=standard, simple=not threaded))


def plain_washer(size, standard="iso7089"):
    """Plain washer for a metric size like "M4" (iso7089 normal, iso7093 large, iso7094 extra
    large series). Bottom face at Z = 0, axis on Z."""
    return _one_solid(PlainWasher(size=hardware.metric(size).name, fastener_type=standard))


def inch_hex_bolt(size, length):
    """Inch hex cap screw, size like "1/2-20", length under the head in mm. Plain shank (no modelled thread).
    Same orientation as hex_bolt: underside of the head at Z = 0, shank down to Z = -length."""
    from .fittings import hex_prism
    u = hardware.unified(size)
    return _one_solid(hex_prism(u.hex_af, u.head_k) + Cylinder(u.d / 2, length, align=(Align.CENTER, Align.CENTER, Align.MAX)))


def inch_hex_nut(size, kind="full"):
    """Inch hex nut with a plain hole: kind "full", "jam" (thin) or "lock" (nylon insert). Bottom face at Z = 0."""
    from .fittings import hex_prism
    u = hardware.unified(size)
    h = {"full": u.nut_m, "jam": u.jam_m, "lock": u.lock_m}[kind]
    return _one_solid(hex_prism(u.hex_af, h, both=True) - Cylinder(u.d / 2, h * 3))


def inch_washer(size):
    """SAE flat washer for an inch size like "1/2-20". Bottom face at Z = 0, axis on Z."""
    u = hardware.unified(size)
    ring = Cylinder(u.washer_od / 2, u.washer_t, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return _one_solid(ring - Cylinder(u.washer_id / 2, u.washer_t * 3))


def spur_gear(module, teeth, thickness, bore=0.0, pressure_angle=20.0):
    """Involute spur gear, axis on Z, centred on the origin (Z from -thickness/2 to +thickness/2).
    Pitch diameter = module * teeth, tip diameter = module * (teeth + 2). bore > 0 cuts a plain
    hole through it, which also makes a ring gear when the bore is large."""
    gear = SpurGear(module=module, tooth_count=teeth, pressure_angle=pressure_angle, thickness=thickness)
    if bore > 0:
        gear = gear - Cylinder(bore / 2, thickness + 2)
    return _one_solid(gear)


def sizes(standard="iso4017"):
    """Sizes bd_warehouse knows for a bolt standard, e.g. ['M3-0.5', ...]."""
    return sorted(HexHeadScrew.sizes(standard))
