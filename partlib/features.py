"""Project building blocks on top of build123d: the shapes this project keeps needing that
build123d does not have ready-made. Plain build123d (Box, Cylinder, fillet, chamfer, loft, ...)
is used directly in generators; only put something here when it would otherwise be re-written.

All sizes mm, Z up. Everything returns a build123d shape you can add (+) or subtract (-).
"""
import math

from build123d import (Align, Axis, Box, BuildLine, BuildSketch, Circle, Cylinder, Helix, Part, Plane, Line, Polyline, Pos,
                       Rot, Spline, Vector, Wire, make_face, revolve, sweep)

_UP = (Align.CENTER, Align.CENTER, Align.MIN)   # centred in X and Y, standing on its base


def box_at(x0, x1, y0, y1, z0, z1):
    """Box given by its two opposite corners, already in place."""
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def cyl_x(d, x0, x1, y=0.0, z=0.0):
    """Cylinder of diameter d lying along X from x0 to x1, its axis at (y, z)."""
    return Pos((x0 + x1) / 2, y, z) * Rot(0, 90, 0) * Cylinder(d / 2, abs(x1 - x0))


def cyl_y(d, y0, y1, x=0.0, z=0.0):
    """Cylinder of diameter d lying along Y from y0 to y1, its axis at (x, z)."""
    return Pos(x, (y0 + y1) / 2, z) * Rot(90, 0, 0) * Cylinder(d / 2, abs(y1 - y0))


def cyl_z(d, z0, z1, x=0.0, y=0.0):
    """Upright cylinder of diameter d from z0 to z1, its axis at (x, y)."""
    return Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2, abs(z1 - z0))


def post(d, h, x=0.0, y=0.0, z=0.0):
    """Upright cylinder of diameter d standing on (x, y, z). Also the usual hole cutter."""
    return Pos(x, y, z) * Cylinder(d / 2, h, align=_UP)


def bolt_circle(n, pcd, start_deg=0.0):
    """n points evenly spaced on a pitch circle of diameter pcd: [(x, y), ...]."""
    return [(pcd / 2 * math.cos(math.radians(start_deg + 360.0 * i / n)),
             pcd / 2 * math.sin(math.radians(start_deg + 360.0 * i / n))) for i in range(n)]


def holes(points_xy, d, z, h):
    """One cutter made of a cylinder of diameter d at each (x, y), from z up by h.
    Let it poke out of both faces of what it cuts (1 mm) so no skin is left."""
    cutter = Part()
    for x, y in points_xy:
        cutter += post(d, h, x, y, z)
    return cutter


def cup_plug(d, depth=10.0, wall=1.5):
    """Pressed cup-type core plug (Welch / bucket plug) of outside diameter d: a shallow cup,
    closed end at Z = 0, open end at Z = +depth, axis on Z. It goes into its bore closed end
    first, so the open side is the one you see from outside."""
    return post(d, depth) - post(d - 2 * wall, depth, z=wall)


def coil_spring(od, wire, length, turns):
    """Compression coil spring standing on Z = 0, axis on Z: outside diameter od, wire diameter
    wire, `length` tall, `turns` coils in all. Both ends are cut flat (ground ends), so it sits
    square on a seat. The coils must not touch: length / turns has to be more than the wire."""
    if (length - wire / 2) / turns <= wire:
        raise ValueError("coil_spring: the coils would run into each other; fewer turns or a longer spring")
    radius = (od - wire) / 2
    height = length - wire / 2                       # centre line runs from wire/4 to length - wire/4
    path = Pos(0, 0, wire / 4) * Helix(height / turns, height, radius)
    coil = sweep(Plane(origin=path @ 0, z_dir=path % 0) * Circle(wire / 2), path, is_frenet=True)
    out = coil & (Pos(0, 0, length / 2) * Box(od + 2, od + 2, length))
    solids = out.solids()
    if len(solids) != 1 or not solids[0].is_valid:
        raise RuntimeError("coil_spring did not come out as one valid solid")
    return solids[0]


def coil_spring_sections(od, wire, sections, blend=0.2):
    """Compression coil spring whose pitch changes along its length (closed end coils, a dual-rate
    spring's tight coils): standing on Z = 0, axis on Z, outside diameter od, wire diameter wire.
    `sections` = [(turns, pitch), ...] from the bottom up, pitch in mm per turn, every pitch more than
    the wire so no two coils touch. The pitch eases from one section to the next over `blend` turns.
    Both ends are cut flat (ground ends). The height is the sections' rise plus half a wire."""
    if any(pitch <= wire for _, pitch in sections):
        raise ValueError("coil_spring_sections: a pitch no bigger than the wire makes the coils touch")
    radius, turns = (od - wire) / 2, sum(n for n, _ in sections)

    def rise(t):
        z = 0.0
        for n, pitch in sections:
            if t <= n:
                return z + t * pitch
            z, t = z + n * pitch, t - n
        return z

    def eased(t):
        a, b = max(0.0, t - blend), min(turns, t + blend)
        return (rise(a) + rise(b)) / 2 + (t - (a + b) / 2) * (rise(b) - rise(a)) / (b - a)

    steps = int(turns * 12)
    pts = [(radius * math.cos(2 * math.pi * turns * i / steps), radius * math.sin(2 * math.pi * turns * i / steps),
            wire / 4 + eased(turns * i / steps)) for i in range(steps + 1)]
    length = pts[-1][2] + wire / 4
    path = Spline(*pts)
    coil = sweep(Plane(origin=path @ 0, z_dir=path % 0) * Circle(wire / 2), path, is_frenet=True)
    out = coil & (Pos(0, 0, length / 2) * Box(od + 2, od + 2, length))
    solids = out.solids()
    if len(solids) != 1 or not solids[0].is_valid:
        raise RuntimeError("coil_spring_sections did not come out as one valid solid")
    return solids[0]


def straight_spline_bore(n, minor_d, major_d, z, h, groove_fraction=0.5):
    """Cutter for a straight-sided internal spline: a round bore at the tooth-tip diameter
    (minor_d) plus n grooves out to major_d. Groove bottoms are flat. groove_fraction is the share
    of the mid-depth circle taken by grooves. Not an involute (DIN 5480) profile."""
    cutter = post(minor_d, h, z=z)
    width = math.pi * (minor_d + major_d) / 2 / n * groove_fraction
    depth = (major_d - minor_d) / 2 + 1          # starts 1 mm inside the bore so it overlaps
    for i in range(n):
        groove = Pos(minor_d / 2 - 1 + depth / 2, 0, z) * Box(depth, width, h, align=_UP)
        cutter += Rot(0, 0, 360.0 * i / n) * groove
    return cutter


def turned(profile, bore=None):
    """A lathe-turned part: the closed outline `profile` = [(r, z), ...] (mm, r from the axis,
    listed once round, straight lines between points) swept right round the Z axis. Points with
    r = 0 lie on the axis. `bore` = [(r, z), ...] is a second outline cut out afterwards (for
    internal steps that are easier to list on their own). One solid, axis on Z, at the heights
    given."""
    def solid(points):
        with BuildSketch(Plane.XZ) as sk:
            with BuildLine():
                Polyline(*[(float(r), float(z)) for r, z in points], close=True)
            make_face()
        return revolve(sk.sketch, Axis.Z, 360)
    out = solid(profile)
    if bore:
        out = out - solid(bore)
    solids = out.solids()
    if len(solids) != 1:
        raise RuntimeError(f"turned: expected one solid, got {len(solids)}")
    return solids[0]


def ring(od, bore_d, z0, z1):
    """A plain ring (washer, sleeve, seal drawn as fitted): outside diameter od, hole bore_d,
    from Z = z0 to Z = z1, axis on Z."""
    return turned([(bore_d / 2, z0), (od / 2, z0), (od / 2, z1), (bore_d / 2, z1)])


def hose_s_bend(p0, p1, axis, lead, step=6.0):
    """Centre line for hose() of a hose held at both ends by fittings that point the same way, as a
    real one hangs: from p0 it runs dead straight along `axis` for `lead` (hose cannot bend inside or
    right at a crimped end), makes an S of two equal arcs of one radius, and runs straight for `lead`
    again into p1, still heading along `axis`. -> (points, radius): points about `step` apart, for
    hose(points, d, straight_ends=True); radius is the arcs', to hold against the hose's minimum bend
    radius (math.inf when p1 is dead ahead of p0, and the points are then just the two ends)."""
    a, b = Vector(*map(float, p0)), Vector(*map(float, p1))
    u = Vector(*map(float, axis)).normalized()
    run = (b - a).dot(u)
    off = (b - a) - u * run
    d, length = off.length, run - 2 * lead
    if d < 1e-6:
        if run <= 0:
            raise ValueError("hose_s_bend: p1 is not ahead of p0 along the axis")
        return [tuple(a), tuple(b)], math.inf
    if length <= 0:
        raise ValueError("hose_s_bend: no room between the two straight leads")
    o = off / d
    r = (length * length + d * d) / (4 * d)
    theta = 2 * math.atan2(d, length)
    n_lead, n_arc = max(1, round(lead / step)), max(3, round(r * theta / step))
    first = [a + u * (lead * i / n_lead) for i in range(n_lead)]
    arc = [(lead + r * math.sin(theta * i / n_arc), r * (1 - math.cos(theta * i / n_arc))) for i in range(n_arc + 1)]
    first += [a + u * s + o * w for s, w in arc]
    second = [b - u * s - o * w for s, w in reversed(arc[:-1])] + [b - u * (lead * i / n_lead) for i in range(n_lead - 1, -1, -1)]
    return [tuple(p) for p in first + second], r


def hose(points, d, bore_d=0.0, straight_ends=False):
    """A flexible hose or bent pipe of outside diameter d running smoothly through `points`
    [(x, y, z), ...]; it leaves the first point heading for the second and arrives at the last
    coming from the one before. bore_d > 0 makes it hollow. With straight_ends the first and the
    last stretch (point 1 to 2, and the last two points) are dead straight, so the hose sits true
    in a collar or socket, and the bend runs between them. One solid."""
    pts = [Vector(*map(float, p)) for p in points]
    if straight_ends and len(pts) >= 4:
        t0, t1 = (pts[1] - pts[0]).normalized(), (pts[-1] - pts[-2]).normalized()
        middle = Spline(*pts[1:-1], tangents=(t0, t1))
        path = Wire([Line(pts[0], pts[1]).edge(), middle.edge(), Line(pts[-2], pts[-1]).edge()])
    elif len(pts) == 2:
        path = Wire([Line(pts[0], pts[1]).edge()])
    else:
        path = Spline(*pts)
    plane = Plane(origin=path @ 0, z_dir=path % 0)
    section = plane * Circle(d / 2)
    if bore_d:
        section -= plane * Circle(bore_d / 2)
    out = sweep(section, path)
    solids = out.solids()
    if len(solids) != 1 or not solids[0].is_valid:
        raise RuntimeError("hose did not come out as one valid solid; ease the bends")
    return solids[0]
