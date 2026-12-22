"""Pipe fittings for fuel, oil and brake lines: banjo bolts, banjo eyes, their sealing washers and
pipe union (tube) nuts.

    from partlib import fittings
    bolt = fittings.banjo_bolt("M12")            # head underside at Z = 0, shank down (-Z), as fasteners.hex_bolt
    eye = fittings.banjo_eye("M12", pipe_d=8.0, tail=20.0)
    washer = fittings.seal_washer("M12")
    nut = fittings.union_nut("M12", pipe_d=6.0)
    shell = fittings.crimp_shell(26.0, 30.0, hose_od=20.6)   # crimped ferrule of a hydraulic hose end

Sizes are the usual ones for fine-thread fittings (banjo bolt DIN 7643, eye DIN 7642, washer
DIN 7603, union nut DIN 3870 light series). They were entered from memory, not copied from the
standards: good for a model's looks and clearances, to be checked against the standard before
anything is made to them.
"""
from dataclasses import dataclass

from build123d import Align, Cylinder, Pos, RegularPolygon, Rot, Torus, chamfer, extrude, Axis


@dataclass(frozen=True)
class Banjo:
    name: str
    d: float            # thread, nominal
    hex_af: float       # bolt head across flats
    head_k: float       # bolt head height
    eye_od: float       # outside diameter of the eye (ring)
    eye_w: float        # width of the eye along the bolt
    washer_od: float    # sealing washer outside diameter
    washer_t: float     # sealing washer thickness
    nut_af: float       # union nut across flats for a pipe thread of this size
    nut_l: float        # union nut length

    def bolt_length(self, eyes=1, engagement=None):
        """Length under the head: the eyes, a washer each side of every eye, and the thread engaged."""
        engagement = self.d * 0.9 if engagement is None else engagement
        return eyes * self.eye_w + (eyes + 1) * self.washer_t + engagement

    def stack(self, eyes=1):
        """Height of eyes and washers under the head."""
        return eyes * self.eye_w + (eyes + 1) * self.washer_t


_TABLE = {
    #        d     AF    k    eye OD  eye w  washer OD  t    nut AF  nut L
    "M6":  (6.0,  10.0, 4.0, 12.0,   8.0,   10.0,      1.0, 10.0,   10.0),
    "M8":  (8.0,  12.0, 5.0, 14.0,   9.0,   12.0,      1.0, 12.0,   12.0),
    "M10": (10.0, 14.0, 5.0, 17.0,   11.0,  14.0,      1.0, 14.0,   13.0),
    "M12": (12.0, 17.0, 6.0, 20.0,   13.0,  16.0,      1.5, 17.0,   15.0),
    "M14": (14.0, 19.0, 6.0, 22.0,   15.0,  18.0,      1.5, 19.0,   16.0),
    "M16": (16.0, 22.0, 7.0, 26.0,   17.0,  22.0,      1.5, 22.0,   18.0),
}


def banjo(size):
    """banjo("M12") -> Banjo. Raises KeyError with the known sizes if it is not in the table."""
    try:
        return Banjo(size, *_TABLE[size])
    except KeyError:
        raise KeyError(f"{size!r} is not in partlib.fittings; known: {', '.join(_TABLE)}. Add the row from the standard.") from None


def hex_prism(af, length, both=False):
    """Hexagonal bar standing on Z = 0, axis on Z, af across the flats, its top edge chamfered.
    both=True chamfers the bottom edge as well, as on a body cut from hexagon bar and turned at each end."""
    body = extrude(RegularPolygon(af / 2, 6, major_radius=False), amount=length)
    cone = Cylinder(af / 2 / 0.866 - 0.02, length, align=(Align.CENTER, Align.CENTER, Align.MIN))
    ends = cone.edges().group_by(Axis.Z)
    cone = chamfer(ends[-1] + ends[0] if both else ends[-1], min(af * 0.06, length / 3))
    return body & cone


def crimp_shell(od, length, hose_od, neck_bore=None, flats=8, squeeze=0.9, rib=0.3):
    """Crimped shell (ferrule) of a hydraulic hose end, axis on Z: the fitting is at Z = 0 and the hose
    comes out at Z = length. od is the shell before crimping, which is what its two ends keep. From the
    fitting: a short neck swaged onto the fitting's stem, a shoulder, the crimped barrel (squeezed in by
    `squeeze` on the radius, with one flat per die and a low rib between dies, where a crimp is measured)
    and a mouth left a little bell-shaped where the dies stop short of the end. The bore is hose_od from
    5 mm in, and neck_bore (default hose_od - 5) under the neck. Proportions are typical of two-wire
    hose ends, not copied from a maker's crimp chart."""
    from partlib import features

    r, rh = od / 2.0, hose_od / 2.0
    rn = (neck_bore if neck_bore else hose_od - 5.0) / 2.0
    r_flat, neck = r - squeeze, max(rh + 0.6, r - 2.4)
    z1, z2 = 8.5, length - 4.6                        # the crimped barrel runs between these
    outer = [(rn, 0.0), (neck, 0.0), (neck, 3.2), (r - 0.5, 4.4), (r, 5.4), (r, 6.6), (r_flat + rib, z1),
             (r_flat + rib, z2), (r, z2 + 1.8), (r, length - 0.7), (r - 0.5, length), (rh, length), (rh, 5.0), (rn, 5.0)]
    body = features.turned(outer)
    dies = extrude(RegularPolygon(r_flat, flats, major_radius=False), amount=z2 - z1)
    ring = Cylinder(r + 2.0, z2 - z1, align=(Align.CENTER, Align.CENTER, Align.MIN)) - dies
    return body - Pos(0, 0, z1) * ring


def banjo_bolt(size, eyes=1, engagement=None):
    """Banjo bolt: hexagon head with a thin collar, plain shank. Underside of the head at Z = 0,
    shank down (-Z); the length is right for `eyes` eyes with a washer each side."""
    b = banjo(size)
    length = b.bolt_length(eyes, engagement)
    head = hex_prism(b.hex_af, b.head_k)
    shank = Pos(0, 0, -length) * Cylinder(b.d / 2, length + 0.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return head + shank


def banjo_eye(size, pipe_d=0.0, tail=0.0, tail_deg=0.0):
    """Banjo eye (ring) for a bolt of this size, centred on the origin with the bolt along Z
    (Z from -eye_w/2 to +eye_w/2). With pipe_d and tail it has a pipe stub of that diameter
    reaching `tail` out from the ring's outside, along +X turned by tail_deg about Z."""
    b = banjo(size)
    ring = Pos(0, 0, -b.eye_w / 2) * Cylinder(b.eye_od / 2, b.eye_w, align=(Align.CENTER, Align.CENTER, Align.MIN))
    if pipe_d and tail:
        stub = Rot(0, 90, 0) * Cylinder(pipe_d / 2, b.eye_od / 2 + tail, align=(Align.CENTER, Align.CENTER, Align.MIN))
        ring += Rot(0, 0, tail_deg) * stub
    return ring - Pos(0, 0, -b.eye_w / 2 - 1) * Cylinder(b.d / 2 + 0.15, b.eye_w + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))


def seal_washer(size):
    """Copper sealing washer for a banjo of this size, lying on Z = 0 (Z from 0 to its thickness)."""
    b = banjo(size)
    disc = Cylinder(b.washer_od / 2, b.washer_t, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return disc - Pos(0, 0, -1) * Cylinder(b.d / 2 + 0.1, b.washer_t + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))


def union_nut(size, pipe_d, clearance=0.1):
    """Pipe union (tube) nut for a male thread of this size: a hexagon with a short round skirt at
    its open end. The open end is at Z = 0 and the nut stands up (+Z); the pipe (diameter pipe_d)
    leaves through the top. Inside: a bore for the male thread (drawn plain, `clearance` over the
    thread) and a hole for the pipe."""
    b = banjo(size)
    body = Cylinder(b.nut_af / 2 - 0.4, 2.5, align=(Align.CENTER, Align.CENTER, Align.MIN)) + Pos(0, 0, 2.5 - 0.01) * hex_prism(b.nut_af, b.nut_l - 2.5)
    bore = Pos(0, 0, -1) * Cylinder(b.d / 2 + clearance / 2, b.nut_l - 3.0 + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    hole = Pos(0, 0, -1) * Cylinder(pipe_d / 2 + 0.1, b.nut_l + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return body - bore - hole


def cap_nut(size, thread_depth=None):
    """Domed cap nut for a banjo or stem end: hexagon with a rounded closed top, a plain blind
    hole of the nominal thread diameter. Bearing face at Z = 0, dome up. The hexagon is the
    banjo bolt's size for this thread; height about 1.5 x the thread."""
    import math

    from . import features
    b = banjo(size)
    hex_h = b.d * 0.8
    depth = b.d * 1.1 if thread_depth is None else thread_depth
    r = b.hex_af / 2 - 0.5
    arc = [(r * math.cos(math.radians(a)), hex_h + r * 0.75 * math.sin(math.radians(a))) for a in range(0, 90, 10)]
    top = hex_h + r * 0.75                             # a small flat on top: a cone point does not mesh closed
    dome = features.turned([(0, hex_h - 0.5), (r, hex_h - 0.5)] + arc + [(2.0, top), (0, top)])
    body = hex_prism(b.hex_af, hex_h) + dome
    return body - Pos(0, 0, -1) * Cylinder(b.d / 2, depth + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))


TYRE_VALVE_D = 7.747        # 0.305-32 NS: the outside thread of a tyre valve stem (TRA "8V1", ISO 4570)
TYRE_VALVE_TPI = 32
TYRE_VALVE_BORE = 5.2       # the bore the valve core screws into (0.209-36 tap drill; from memory)


def tyre_valve_stem(height, hex_af=11.0, hex_h=4.0, shank_d=0.0, shank_l=0.0):
    """Tyre-type (Schrader, 8V1) charging valve stem, as on shock absorbers, accumulators and
    aircraft struts: a hexagon at Z = 0 with the 0.305-32 stem standing `height` above it, bored
    for the valve core, and an optional plain shank below (-Z) that screws into its seat. The
    thread is drawn plain at its outside diameter. The core is not drawn."""
    from . import features
    body = hex_prism(hex_af, hex_h) + features.turned(
        [(0, hex_h - 0.2), (TYRE_VALVE_D / 2, hex_h - 0.2), (TYRE_VALVE_D / 2, hex_h + height - 0.4),
         (TYRE_VALVE_D / 2 - 0.4, hex_h + height), (0, hex_h + height)])
    if shank_d and shank_l:
        body += features.cyl_z(shank_d, -shank_l, 0.1)
    return body - features.cyl_z(TYRE_VALVE_BORE, hex_h + 1.0, hex_h + height + 1) - features.cyl_z(2.5, -shank_l - 1, hex_h + 2)


def o_ring_fitted(dash, groove_d, bore_d, z=0.0):
    """An AS568 O-ring as it sits in a radial gland between a groove of diameter groove_d and a bore of
    diameter bore_d, centred at height z, axis on Z. Drawn as a round section that just fills the gap, so it
    touches both without overlapping either (the real ring is squeezed flat there). Use
    hardware.o_ring(dash) for the gland's own sizes."""
    from . import hardware
    hardware.o_ring(dash)                                   # the size must be a known one
    r = (bore_d - groove_d) / 4 - 0.01
    return Pos(0, 0, z) * Torus((bore_d + groove_d) / 4, r)


def retaining_ring_internal(name, z=0.0, gap_deg=0.0):
    """Internal retaining ring seated in its groove: its underside at height z, axis on Z, the gap and the two
    lugs towards +X turned by gap_deg. Outside diameter, thickness and the lugs' clear diameter are the
    maker's; the section's height round the ring is drawn even, where the real one tapers."""
    import math
    from . import features, hardware
    g = hardware.internal_ring(name)
    section = (g.groove_d - g.housing_d) / 2 + 2.4          # what stands out of the groove is about 2.4 (drawn)
    ring = features.ring(g.groove_d, g.groove_d - 2 * section, 0.0, g.thickness)
    ring -= features.box_at(0, g.groove_d, -3.0, 3.0, -1, g.thickness + 1)
    lug_r = g.lug_clear_d / 2 + 3.2
    for s in (-1, 1):
        a = math.radians(s * 13.0)
        x, y = lug_r * math.cos(a), lug_r * math.sin(a)
        lug = features.cyl_z(6.4, 0.0, g.thickness, x=x, y=y) + features.box_at(x, x + 3.0, y - 3.2, y + 3.2, 0.0, g.thickness)
        ring += lug & features.cyl_z(g.groove_d - 0.01, -1, g.thickness + 1)
        ring -= features.cyl_z(2.4, -1, g.thickness + 1, x=x, y=y)
    ring -= features.box_at(0, g.groove_d, -3.0, 3.0, -1, g.thickness + 1)
    solids = sorted(ring.solids(), key=lambda q: -q.volume)
    return Pos(0, 0, z) * (Rot(0, 0, gap_deg) * solids[0])



def npt_female_thread(size, length, compensation=0.15, root_clearance=0.1, ends=("square", "square"),
                      crest_w=None):
    """Printed female NPT thread: a list of solids (the ridges, one per turn) to fuse into a body
    with a hole of `npt_female_hole_d(size)` using `fuse_thread(body, pieces)`; axis on Z from Z = 0 (the mouth) to Z = length.

    It is a STRAIGHT thread sized to the male's pitch diameter at the hand-tight plane (E1), with
    NPT's 60 degree flanks and 0.8 x pitch depth. The male's taper then enters freely for about L1 and
    wedges after that, so a wrench snugs it into the plastic. `compensation` moves the ridges outward
    (radially) to undo the printed-hole shrink; `root_clearance` keeps the male's crests off the root.
    From bd_warehouse's Thread. Keep `ends` square (or raw): with "fade" at both ends the thread
    vanishes without an error when fused into the body (2026-12-17); chamfer the mouth instead.
    `crest_w` (mm): flat width of the ridge tips. Left None, the full 0.8P depth leaves a 0.1 mm knife
    edge that prints as loose strands (aquarium v3, 2026-12-17); 0.5 gives a crest one line wide and
    still about 75 % flank engagement."""
    from bd_warehouse.thread import Thread
    from partlib import hardware
    t = hardware.npt(size) if isinstance(size, str) else size
    p, h = t.pitch, t.thread_h
    rp = t.e1 / 2
    k = 2 * 0.57735                                     # width change per mm of radius, 60 degree flanks
    apex_r, root_r = rp - h / 2, rp + h / 2 + root_clearance
    if crest_w is not None:
        apex_r = max(apex_r, rp - (p / 2 - crest_w) / k)
    apex_w = max(p / 2 - k * (rp - apex_r), 0.1)
    root_w = min(p / 2 + k * (root_r - rp), 0.97 * p)
    th = Thread(apex_radius=apex_r, apex_width=apex_w, root_radius=root_r, root_width=root_w,
                pitch=p, length=length, end_finishes=ends,
                manufacturing_compensation=compensation)
    return list(th.solids())


def fuse_thread(body, pieces):
    """Fuse thread pieces (one solid per turn, as bd_warehouse makes them) into a body one at a time.
    Fusing the pieces to each other first loses the thread without an error (2026-12-17)."""
    for piece in pieces:
        body = body.fuse(piece)
    return body


def npt_female_hole_d(size, compensation=0.15, root_clearance=0.1):
    """Hole to cut for npt_female_thread: the thread's root diameter."""
    from partlib import hardware
    t = hardware.npt(size) if isinstance(size, str) else size
    return t.e1 + t.thread_h + 2 * root_clearance + 2 * compensation


def npt_female_thread_printable(size, length, compensation=0.15, root_clearance=0.1, crest_w=0.45,
                                under_deg=45.0):
    """Printed female NPT thread made to print axis-up without drooping strands (aquarium v7, 2026-12-18).

    NPT's symmetric 60 degree flanks leave each ridge's underside hanging out 60 degrees from vertical;
    ASA printed those as loose strands even at 0.16 mm layers (aquarium v3, v6). This ridge keeps the
    standard 30 degree (from horizontal) UPPER flank, the one that holds the fitting on against
    pressure, and makes the UNDERSIDE `under_deg` from horizontal (45 = the usual unsupported limit).
    The underside turns about the root, so the ridge is never wider than the standard one and can't
    bind on the male thread; it gives up some contact on that flank only. Straight thread sized at the
    hand-tight plane (E1), crests `crest_w` wide. bd_warehouse Thread with apex_offset; returns the
    pieces for `fuse_thread(body, pieces)` into a hole of `npt_female_hole_d(size, compensation,
    root_clearance)`, axis on Z from Z = 0 (the mouth) to Z = length."""
    import math
    from bd_warehouse.thread import Thread
    from partlib import hardware
    t = hardware.npt(size) if isinstance(size, str) else size
    p, h = t.pitch, t.thread_h
    rp = t.e1 / 2
    r_root = rp + h / 2 + root_clearance
    wr = min(p / 2 + 2 * math.tan(math.radians(30)) * (r_root - rp), 0.97 * p)
    tu, tl = math.tan(math.radians(30)), math.tan(math.radians(under_deg))
    d = min((wr - crest_w) / (tu + tl), r_root - (rp - h / 2))
    offset = wr / 2 - d * tu - crest_w / 2          # crest centre above the root centre
    th = Thread(apex_radius=r_root - d, apex_width=crest_w, root_radius=r_root, root_width=wr,
                pitch=p, length=length, apex_offset=offset, end_finishes=("square", "square"),
                manufacturing_compensation=compensation)
    return list(th.solids())
