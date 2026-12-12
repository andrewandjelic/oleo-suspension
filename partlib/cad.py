"""Solid-modelling building blocks on gmsh's OpenCASCADE kernel. Units mm, Z up.

Every function takes plain numbers and returns a list of gmsh (dim, tag) pairs for solids, so
results can be passed straight to fuse() and cut(). Build one part per model: partlib.export.part()
opens a fresh model, calls your builder and writes the files.

    from partlib import cad, hardware
    def bracket():
        body = cad.box(40, 20, 6)
        return cad.cut(body, cad.holes([(10, 10), (30, 10)], d=hardware.metric("M4").clearance(), z=-1, h=8))
"""
import math

import gmsh

occ = gmsh.model.occ


# ----------------------------- primitives -----------------------------------
def cylinder(d, h, x=0.0, y=0.0, z=0.0):
    """Upright cylinder of diameter d and height h, base centre at (x, y, z)."""
    return [(3, occ.addCylinder(x, y, z, 0, 0, h, d / 2))]


def box(sx, sy, sz, x=0.0, y=0.0, z=0.0, centered_xy=False):
    """Box with its low corner at (x, y, z); centered_xy puts (x, y) at the middle of the footprint."""
    if centered_xy:
        x, y = x - sx / 2, y - sy / 2
    return [(3, occ.addBox(x, y, z, sx, sy, sz))]


def cone(d_bottom, d_top, h, x=0.0, y=0.0, z=0.0):
    """Upright cone or frustum. A diameter of 0 makes a point."""
    return [(3, occ.addCone(x, y, z, 0, 0, h, d_bottom / 2, d_top / 2))]


def prism(points_xy, h, z=0.0):
    """Extrude a closed polygon (list of (x, y), do not repeat the first point) up by h from z."""
    pts = [occ.addPoint(px, py, z) for px, py in points_xy]
    lines = [occ.addLine(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
    face = occ.addPlaneSurface([occ.addCurveLoop(lines)])
    return [e for e in occ.extrude([(2, face)], 0, 0, h) if e[0] == 3]


def hex_prism(af, h, x=0.0, y=0.0, z=0.0, rotate_deg=0.0):
    """Hexagonal prism, `af` across flats, standing on z."""
    r = af / math.sqrt(3.0)
    return prism([(x + r * math.cos(math.radians(60 * i + rotate_deg)),
                   y + r * math.sin(math.radians(60 * i + rotate_deg))) for i in range(6)], h, z)


# ----------------------------- booleans --------------------------------------
def fuse(body, *others):
    """Union the others into body ONE AT A TIME (many-tool unions fail as non-manifold; see LESSONS)."""
    for other in others:
        body, _ = occ.fuse(body, other)
    return body


def cut(body, tools):
    """Subtract a list of tool solids from body in one operation (many-tool subtraction is fine)."""
    if not tools:
        return body
    out, _ = occ.cut(body, tools)
    return out


def rotate_z(solids, deg, x=0.0, y=0.0):
    occ.rotate(solids, x, y, 0, 0, 0, 1, math.radians(deg))
    return solids


def translate(solids, dx=0.0, dy=0.0, dz=0.0):
    occ.translate(solids, dx, dy, dz)
    return solids


# ----------------------------- patterns and cutters -------------------------
def bolt_circle(n, pcd, start_deg=0.0):
    """n points evenly spaced on a pitch circle of diameter pcd: [(x, y), ...]."""
    return [(pcd / 2 * math.cos(math.radians(start_deg + 360.0 * i / n)),
             pcd / 2 * math.sin(math.radians(start_deg + 360.0 * i / n))) for i in range(n)]


def holes(points_xy, d, z, h):
    """Cutter cylinders of diameter d at each (x, y), from z up by h. Make them poke out both ends."""
    out = []
    for px, py in points_xy:
        out += cylinder(d, h, px, py, z)
    return out


def spline_bore(n, minor_d, major_d, z, h, groove_fraction=0.5):
    """Cutters for a straight-sided internal spline: a round bore at the tooth-tip diameter plus
    n grooves out to major_d. Grooves have flat bottoms (they are boxes). groove_fraction is the
    share of the mid-depth circle taken by grooves."""
    tools = cylinder(minor_d, h, z=z)
    width = math.pi * (minor_d + major_d) / 2 / n * groove_fraction
    for i in range(n):
        g = box(major_d / 2 - minor_d / 2 + 1, width, h, minor_d / 2 - 1, -width / 2, z)
        rotate_z(g, 360.0 * i / n)
        tools += g
    return tools


def fillet_edges(body, radius, where):
    """Fillet every edge of `body` for which where(bbox) is true; bbox = (x0, y0, z0, x1, y1, z1).
    Returns the body unchanged (and prints why) if the kernel refuses."""
    occ.synchronize()
    # one part per model, so every edge in the model belongs to this body
    edges = sorted(t for d, t in gmsh.model.getEntities(1) if where(gmsh.model.getBoundingBox(d, t)))
    if not edges:
        print("fillet_edges: no edge matched")
        return body
    try:
        return occ.fillet([body[0][1]], edges, [radius])
    except Exception as exc:
        print("fillet_edges skipped:", exc)
        return body


def circle_edge(z, d, tol=1e-3):
    """Edge filter for fillet_edges: the full circle of diameter d lying flat at height z."""
    return lambda b: abs(b[2] - z) < tol and abs(b[5] - z) < tol and abs((b[3] - b[0]) - d) < tol


# ----------------------------- standard hardware ----------------------------
def hex_bolt(size, length, x=0.0, y=0.0, z_under_head=0.0):
    """Plain-shank hex bolt (no thread modelled), head on top, shank going down from z_under_head.
    `size` is a hardware.Metric. For a modelled thread see partlib.thread if present."""
    shank = cylinder(size.d, length, x, y, z_under_head - length)
    return fuse(shank, hex_prism(size.hex_af, size.head_k, x, y, z_under_head))


def hex_nut(size, x=0.0, y=0.0, z=0.0):
    """Hex nut with a plain hole at the nominal diameter, standing on z."""
    return cut(hex_prism(size.hex_af, size.nut_m, x, y, z), cylinder(size.d, size.nut_m + 2, x, y, z - 1))
