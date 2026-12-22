"""Sculpted castings: ribs, bosses and walls that melt into each other with real cast radii.

CAD fillets fail on a rough casting (dozens of ribs meeting at odd angles). Here the outside skin is
built as a distance field on a grid on the graphics card, softened as a whole, and turned into a mesh.
Machined faces, bores and bolt holes are then cut exactly with ordinary build123d shapes, so fits do
not depend on the grid.

    from partlib import casting as C
    skin = C.Casting(lo=(-250, -130, 0), hi=(250, 130, 300), voxel=1.2)
    skin.add(C.prism("X", [(-80, 0, 5), (80, 0, 5), (80, 200, 12), (-80, 200, 12)], -250, 250))
    skin.add(C.rod((0, 80, 60), (0, 110, 60), 16))                  # a boss
    skin.carve(C.prism("Y", [...], 70, 120, draft=6, round=4))      # a pocket between ribs
    skin.soften(concave=4, convex=1.5)                              # every inside corner, every outside edge
    body = skin.solid()                                             # a MeshSolid
    body = body - Cylinder(...)                                     # build123d tools, exact
    export.build("block", lambda: body, folder)                     # writes the STL (no STEP: it is a mesh)

Outlines are lists of (u, v) or (u, v, corner radius): u, v are X, Z for axis "Y"; Y, Z for "X"; X, Y for "Z".
Needs an NVIDIA card (cupy, warp) plus scikit-image and manifold3d.
"""
import math

import cupy as cp
import manifold3d as m3
import numpy as np
import warp as wp

FAR = 60.0
_AX = {"X": (0, 1, 2), "Y": (1, 0, 2), "Z": (2, 0, 1)}      # axis -> (its index, u index, v index)


# ---------------------------------------------------------------- shapes: (low corner, high corner, field function)
class Shape:
    """A solid as a distance function: negative inside. f(x, y, z) takes arrays that broadcast together."""

    def __init__(self, lo, hi, f):
        self.lo, self.hi, self.f = np.array(lo, float), np.array(hi, float), f


def outline(points, step=12.0):
    """[(u, v) or (u, v, radius)] -> [(u, v)] with the marked corners as arcs, one point every `step` degrees."""
    pts = [(p[0], p[1], p[2] if len(p) > 2 else 0.0) for p in points]
    out = []
    for i, (bu, bv, r) in enumerate(pts):
        b, a, c = np.array((bu, bv)), np.array(pts[i - 1][:2]), np.array(pts[(i + 1) % len(pts)][:2])
        la, lc = np.linalg.norm(a - b), np.linalg.norm(c - b)
        if r <= 0 or min(la, lc) < 1e-6:
            out.append(b)
            continue
        ua, uc = (a - b) / la, (c - b) / lc
        half = math.acos(max(-1.0, min(1.0, float(ua @ uc)))) / 2
        if half > math.radians(88.0) or half < math.radians(1.0):
            out.append(b)
            continue
        t = min(r / math.tan(half), 0.48 * la, 0.48 * lc)
        r = t * math.tan(half)
        bis = (ua + uc) / np.linalg.norm(ua + uc)
        o = b + bis * r / math.sin(half)
        p0, p1 = b + ua * t - o, b + uc * t - o
        a0 = math.atan2(p0[1], p0[0])
        da = (math.atan2(p1[1], p1[0]) - a0 + math.pi) % (2 * math.pi) - math.pi
        n = max(2, int(math.ceil(abs(math.degrees(da)) / step)))
        out += [o + r * np.array((math.cos(a0 + da * k / n), math.sin(a0 + da * k / n))) for k in range(n + 1)]
    return np.array(out)


def _poly_field(P, u, v):
    """Signed distance of the points (u, v) to a closed polygon."""
    d2 = cp.full(cp.broadcast(u, v).shape, 1e12, cp.float32)
    inside = cp.zeros(d2.shape, bool)
    for (au, av), (bu, bv) in zip(P, np.roll(P, -1, 0)):
        eu, ev = bu - au, bv - av
        L = eu * eu + ev * ev
        if L < 1e-12:
            continue
        wu, wv = u - au, v - av
        t = cp.clip((wu * eu + wv * ev) / L, 0.0, 1.0)
        d2 = cp.minimum(d2, (wu - t * eu) ** 2 + (wv - t * ev) ** 2)
        if av != bv:
            inside ^= ((av > v) != (bv > v)) & (u < (bu - au) * (v - av) / (bv - av) + au)
    d = cp.sqrt(d2)
    return cp.where(inside, -d, d)


def _cap(d, e, r):
    """A side field d and an end field e joined, the edge between them rounded by r."""
    d, e = d + r, e + r
    return cp.sqrt(cp.maximum(d, 0) ** 2 + cp.maximum(e, 0) ** 2) + cp.minimum(cp.maximum(d, e), 0) - r


def prism(axis, points, a0, a1, draft=0.0, wide=1, round=0.0, exact=None, grow=0.0):
    """An outline pushed along an axis from a0 to a1.

    draft (degrees): the sides lean; wide=+1 makes it grow toward the high end, wide=-1 toward the low end.
    exact: where along the axis the outline is as drawn (for a pocket, the face it is cut into);
    by default the narrow end. grow: the outline moved out by this much all round (rounded corners).
    round: radius of the edges at its two ends."""
    ai, ui, vi = _AX[axis]
    a0, a1 = min(a0, a1), max(a0, a1)
    P = outline(points)
    slope = math.tan(math.radians(draft))
    if exact is None:
        exact = a0 if wide > 0 else a1
    spread = grow + slope * max(0.0, (a1 - exact) if wide > 0 else (exact - a0))
    lo, hi = np.zeros(3), np.zeros(3)
    lo[ai], hi[ai] = a0, a1
    lo[ui], lo[vi] = P.min(0) - spread
    hi[ui], hi[vi] = P.max(0) + spread

    def f(*xyz):
        a, u, v = xyz[ai], xyz[ui], xyz[vi]
        d = _poly_field(P, u, v) - grow
        if draft:
            d = (d - slope * ((a - exact) if wide > 0 else (exact - a))) * math.cos(math.radians(draft))
        return _cap(d, cp.maximum(a0 - a, a - a1), round)
    return Shape(lo, hi, f)


def rod(p0, p1, r0, r1=None, round=0.0):
    """A round bar or cone from p0 to p1, with flat ends (edge radius `round`)."""
    r1 = r0 if r1 is None else r1
    p0, p1 = np.array(p0, float), np.array(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    n = (p1 - p0) / L
    k = (r1 - r0) / L
    c = 1.0 / math.sqrt(1.0 + k * k)
    ext = np.sqrt(np.maximum(0.0, 1.0 - n * n))
    lo = np.minimum(p0 - r0 * ext, p1 - r1 * ext)
    hi = np.maximum(p0 + r0 * ext, p1 + r1 * ext)

    def f(x, y, z):
        dx, dy, dz = x - p0[0], y - p0[1], z - p0[2]
        t = dx * n[0] + dy * n[1] + dz * n[2]
        rad = cp.sqrt(cp.maximum(dx * dx + dy * dy + dz * dz - t * t, 0.0))
        return _cap((rad - r0 - k * t) * c, cp.maximum(-t, t - L), round)
    return Shape(lo, hi, f)


def ball(p, r):
    p = np.array(p, float)
    return Shape(p - r, p + r, lambda x, y, z: cp.sqrt((x - p[0]) ** 2 + (y - p[1]) ** 2 + (z - p[2]) ** 2) - r)


def capsule(p0, p1, r0, r1=None):
    """A bar with round ends; the radius may change along it. Good for ribs and webs."""
    r1 = r0 if r1 is None else r1
    p0, p1 = np.array(p0, float), np.array(p1, float)
    e = p1 - p0
    L2 = float(e @ e)
    lo, hi = np.minimum(p0 - r0, p1 - r1), np.maximum(p0 + r0, p1 + r1)

    def f(x, y, z):
        dx, dy, dz = x - p0[0], y - p0[1], z - p0[2]
        t = cp.clip((dx * e[0] + dy * e[1] + dz * e[2]) / L2, 0.0, 1.0)
        return cp.sqrt((dx - t * e[0]) ** 2 + (dy - t * e[1]) ** 2 + (dz - t * e[2]) ** 2) - r0 - (r1 - r0) * t
    return Shape(lo, hi, f)


def hull(points, round=0.0):
    """The convex solid round a set of 3D points, its edges rounded by `round` (inside the points)."""
    from scipy.spatial import ConvexHull
    P = np.array(points, float)
    eq = np.unique(np.round(ConvexHull(P).equations, 6), axis=0)

    def f(x, y, z):
        if not round:
            d = None
            for a, b, c, e in eq:
                q = a * x + b * y + c * z + e
                d = q if d is None else cp.maximum(d, q)
            return d
        # rounded: the planes moved in by the radius, joined with a round maximum
        d = None
        for a, b, c, e in eq:
            q = a * x + b * y + c * z + e
            if d is None:
                d = q
            else:
                u, v = cp.maximum(round + d, 0), cp.maximum(round + q, 0)
                d = cp.minimum(-round, cp.maximum(d, q)) + cp.sqrt(u * u + v * v)
        return d
    return Shape(P.min(0), P.max(0), f)


def box(x0, x1, y0, y1, z0, z1, round=0.0):
    return prism("Z", [(x0, y0, round), (x1, y0, round), (x1, y1, round), (x0, y1, round)], z0, z1, round=round)


def turned(p0, p1, profile):
    """A turned body round the line from p0 toward p1: profile = [(distance along the line from p0, radius) or with a corner
    radius], a closed outline on one side of the line (end it on radius 0 where the body is solid to its middle)."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    n = (p1 - p0) / np.linalg.norm(p1 - p0)
    P = outline(profile, step=6.0)
    t0, t1, r = P[:, 0].min(), P[:, 0].max(), P[:, 1].max()
    ext = r * np.sqrt(np.maximum(0.0, 1.0 - n * n))
    a, b = p0 + n * t0, p0 + n * t1
    low = P[:, 1].min() < 1e-6                                       # the outline touches the axis: mirror it so the axis is not a face
    P = _open_at_axis(P) if low else P

    def f(x, y, z):
        dx, dy, dz = x - p0[0], y - p0[1], z - p0[2]
        s = dx * n[0] + dy * n[1] + dz * n[2]
        rad = cp.sqrt(cp.maximum(dx * dx + dy * dy + dz * dz - s * s, 0.0))
        return _poly_field(P, s, rad)
    return Shape(np.minimum(a, b) - ext, np.maximum(a, b) + ext, f)


def _open_at_axis(P):
    """The outline with its points on the axis pushed below it, so the axis itself does not count as a surface."""
    Q = P.copy()
    Q[Q[:, 1] < 1e-6, 1] = -200.0
    return Q


def tube(points, radii):
    """A bent bar through 3D points (give plenty along a curve); radii: one number, or one per point (it swells and tapers).
    Round ends. For runners, elbows, scrolls and long curved ribs: no bumps where the pieces meet."""
    P = np.array(points, float)
    R = np.full(len(P), float(radii)) if np.isscalar(radii) else np.array(radii, float)
    lo, hi = (P - R[:, None]).min(0), (P + R[:, None]).max(0)

    def f(x, y, z):
        d = None
        for a, b, r0, r1 in zip(P[:-1], P[1:], R[:-1], R[1:]):
            e = b - a
            L2 = float(e @ e)
            if L2 < 1e-9:
                continue
            dx, dy, dz = x - a[0], y - a[1], z - a[2]
            s = cp.clip((dx * e[0] + dy * e[1] + dz * e[2]) / L2, 0.0, 1.0)
            q = cp.sqrt((dx - s * e[0]) ** 2 + (dy - s * e[1]) ** 2 + (dz - s * e[2]) ** 2) - r0 - (r1 - r0) * s
            d = q if d is None else cp.minimum(d, q)
        return d
    return Shape(lo, hi, f)


@wp.kernel
def _signed(mesh: wp.uint64, p: wp.array(dtype=wp.vec3), reach: float, out: wp.array(dtype=wp.float32)):
    i = wp.tid()
    q = wp.mesh_query_point_sign_winding_number(mesh, p[i], reach)
    if q.result:
        out[i] = q.sign * wp.length(wp.mesh_eval_position(mesh, q.face, q.u, q.v) - p[i])
    else:
        out[i] = reach


def part(shape, grow=0.0, tolerance=0.05):
    """An existing solid (a build123d shape, a list of them, or a MeshSolid) as something to add, carve or blend. The way to turn a
    part already drawn in CAD into a casting: take it before its machined faces and holes are cut, add ribs, soften, then cut those."""
    m = to_manifold(shape, tolerance).to_mesh()
    v, t = np.asarray(m.vert_properties)[:, :3].astype(np.float32), np.asarray(m.tri_verts).astype(np.int32)
    mesh = wp.Mesh(points=wp.array(v, dtype=wp.vec3, device="cuda:0"), indices=wp.array(t.ravel(), dtype=wp.int32, device="cuda:0"), support_winding_number=True)

    def f(x, y, z):
        x, y, z = cp.broadcast_arrays(x, y, z)
        dims, n = x.shape, x.size
        out = cp.empty(n, cp.float32)
        for k in range(0, n, 4_000_000):
            pts = cp.ascontiguousarray(cp.stack([c.ravel()[k:k + 4_000_000] for c in (x, y, z)], 1).astype(cp.float32))
            cp.cuda.get_current_stream().synchronize()
            r = wp.zeros(pts.shape[0], dtype=wp.float32, device="cuda:0")
            wp.launch(_signed, dim=pts.shape[0], inputs=[mesh.id, wp.array(ptr=pts.data.ptr, dtype=wp.vec3, shape=(pts.shape[0],), device="cuda:0"), FAR, r], device="cuda:0")
            wp.synchronize()
            out[k:k + 4_000_000] = cp.asarray(r)
        return out.reshape(dims) - grow
    return Shape(v.min(0) - grow, v.max(0) + grow, f)


def both(a, b, round=0.0):
    """What two shapes share."""
    def f(x, y, z):
        p, q = a.f(x, y, z), b.f(x, y, z)
        if not round:
            return cp.maximum(p, q)
        u, v = cp.maximum(round + p, 0), cp.maximum(round + q, 0)
        return cp.minimum(-round, cp.maximum(p, q)) + cp.sqrt(u * u + v * v)
    return Shape(np.maximum(a.lo, b.lo), np.minimum(a.hi, b.hi), f)


def less(a, b, round=0.0):
    """Shape a with shape b taken away."""
    neg = Shape(a.lo, a.hi, lambda x, y, z: -b.f(x, y, z))
    out = both(a, neg, round)
    out.lo, out.hi = a.lo, a.hi
    return out


# ---------------------------------------------------------------- the field
@wp.kernel
def _nearest(mesh: wp.uint64, p: wp.array(dtype=wp.vec3), reach: float, out: wp.array(dtype=wp.float32)):
    i = wp.tid()
    q = wp.mesh_query_point_no_sign(mesh, p[i], reach)
    if q.result:
        out[i] = wp.length(wp.mesh_eval_position(mesh, q.face, q.u, q.v) - p[i])
    else:
        out[i] = reach


class Casting:
    """The rough casting being shaped. add() and carve() take the shapes above; blend is an extra-large
    radius just where that piece meets the rest (do not use it where faces lie flush: it swells there)."""

    def __init__(self, lo, hi, voxel=1.2):
        self.h = float(voxel)
        self.lo = np.array(lo, float) - 5 * self.h
        self.n = tuple(int(k) for k in np.ceil((np.array(hi, float) + 5 * self.h - self.lo) / self.h).astype(int) + 1)
        self.g = [cp.arange(k, dtype=cp.float32) * self.h + np.float32(o) for k, o in zip(self.n, self.lo)]
        self.d = cp.full(self.n, FAR, cp.float32)

    def _window(self, s, pad):
        i0 = np.maximum(0, np.floor((s.lo - pad - self.lo) / self.h).astype(int))
        i1 = np.minimum(self.n, np.ceil((s.hi + pad - self.lo) / self.h).astype(int) + 1)
        if (i1 <= i0).any():
            return None, None
        w = tuple(slice(int(a), int(b)) for a, b in zip(i0, i1))
        x, y, z = (g[k] for g, k in zip(self.g, w))
        return w, (x[:, None, None], y[None, :, None], z[None, None, :])

    def add(self, *shapes, blend=0.0):
        for s in shapes:
            w, c = self._window(s, 14.0 + blend)
            if w is None:
                raise ValueError("a shape lies outside the casting's grid")
            a, b = self.d[w], cp.broadcast_to(s.f(*c), self.d[w].shape).astype(cp.float32)
            if blend:
                u, v = cp.maximum(blend - a, 0), cp.maximum(blend - b, 0)
                self.d[w] = cp.minimum(cp.minimum(a, b), cp.maximum(blend, cp.minimum(a, b)) - cp.sqrt(u * u + v * v))
            else:
                self.d[w] = cp.minimum(a, b)
        return self

    def carve(self, *shapes, blend=0.0):
        for s in shapes:
            w, c = self._window(s, 14.0 + blend)
            if w is None:
                continue
            a, b = self.d[w], -cp.broadcast_to(s.f(*c), self.d[w].shape).astype(cp.float32)
            if blend:
                u, v = cp.maximum(blend + a, 0), cp.maximum(blend + b, 0)
                self.d[w] = cp.maximum(cp.maximum(a, b), cp.minimum(-blend, cp.maximum(a, b)) + cp.sqrt(u * u + v * v))
            else:
                self.d[w] = cp.maximum(a, b)
        return self

    def _distance_to_level(self, level, band):
        """Distance of every grid point in the band (a mask) to the surface field = level."""
        mc = wp.MarchingCubes(*self.n, device="cuda:0")
        hi = self.lo + (np.array(self.n) - 1) * self.h
        mc.domain_bounds_lower_corner, mc.domain_bounds_upper_corner = wp.vec3(*map(float, self.lo)), wp.vec3(*map(float, hi))
        flat = cp.ascontiguousarray(self.d)
        field = wp.array(ptr=flat.data.ptr, dtype=wp.float32, shape=self.n, device="cuda:0")
        mc.surface(field, float(level))
        mesh = wp.Mesh(points=wp.clone(mc.verts), indices=wp.clone(mc.indices))
        idx = cp.nonzero(band.ravel())[0]
        out = cp.full(band.size, FAR, cp.float32)
        ny, nz = self.n[1], self.n[2]
        for k in range(0, idx.size, 6_000_000):
            j = idx[k:k + 6_000_000]
            pts = cp.ascontiguousarray(cp.stack([self.g[0][j // (ny * nz)], self.g[1][(j // nz) % ny], self.g[2][j % nz]], 1).astype(cp.float32))
            p = wp.array(ptr=pts.data.ptr, dtype=wp.vec3, shape=(pts.shape[0],), device="cuda:0")
            r = wp.zeros(pts.shape[0], dtype=wp.float32, device="cuda:0")
            wp.launch(_nearest, dim=pts.shape[0], inputs=[mesh.id, p, FAR, r], device="cuda:0")
            wp.synchronize()
            out[j] = cp.asarray(r)
        del mesh, mc, field
        return out.reshape(self.n)

    def soften(self, concave=4.0, convex=1.5, smooth=0.0):
        """Round every inside corner by `concave` and every outside edge by `convex` (keep convex under
        half the thinnest rib, or the rib is lost). smooth: a light blur, in grid steps (1 is enough), that takes
        out the grain the grid leaves on surfaces built from many overlapping pieces."""
        deep = concave + convex + 3 * self.h
        near = (self.d < concave) & (self.d > -deep)
        d2 = self._distance_to_level(concave, near)                  # how far inside the grown shape
        d2 = cp.where(self.d >= concave, concave - self.d, d2) if concave else d2
        closed = concave - d2                                        # < 0 inside the casting with filled corners
        closed = cp.where((self.d <= -deep), -FAR, closed)
        self.d = closed.astype(cp.float32)
        if convex:
            band = (self.d > -convex) & (self.d < 3 * self.h)
            d3 = self._distance_to_level(-convex, band)
            self.d = cp.where(band, d3 - convex, cp.where(self.d <= -convex, self.d, FAR)).astype(cp.float32)
        if smooth:
            from cupyx.scipy.ndimage import gaussian_filter
            reach = 3 * self.h                                       # flat faces stay where they are: the field is cut off evenly on both sides
            self.d = gaussian_filter(cp.clip(self.d, -reach, reach), smooth).astype(cp.float32)
        cp.get_default_memory_pool().free_all_blocks()
        return self

    def solid(self, simplify=0.03):
        """The casting as a MeshSolid; simplify = how far (mm) the surface may move while flat areas lose triangles."""
        from skimage.measure import marching_cubes
        a = cp.asnumpy(self.d)
        a[[0, -1]] = a[:, [0, -1]] = a[:, :, [0, -1]] = FAR
        a[np.abs(a) < 1e-3 * self.h] = 1e-3 * self.h                 # a face lying exactly on the grid would leave the mesh open
        v, f, _, _ = marching_cubes(a, 0.0, spacing=(self.h,) * 3, allow_degenerate=False)
        v = v.astype(np.float64) + self.lo
        if np.einsum("ij,ij->", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])) < 0:
            f = f[:, ::-1]
        m = _manifold(v, f)
        if simplify:
            m = m.simplify(simplify)
        return MeshSolid(m)


# ---------------------------------------------------------------- a mesh that takes build123d tools
def _manifold(v, f):
    v, inv = np.unique(np.round(np.asarray(v, float), 5), axis=0, return_inverse=True)
    f = inv.reshape(-1)[np.asarray(f)]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    m = m3.Manifold(m3.Mesh64(vert_properties=v, tri_verts=f.astype(np.uint64)))
    if m.status() != m3.Error.NoError:
        raise RuntimeError(f"not a closed mesh: {m.status()}")
    return m


def to_manifold(shape, tolerance=0.03, angular=0.12):
    """A build123d shape (or a list of them, or a MeshSolid) as one manifold3d solid."""
    if isinstance(shape, MeshSolid):
        return shape.m
    if isinstance(shape, (list, tuple)):
        return m3.Manifold.batch_boolean([to_manifold(s, tolerance, angular) for s in shape], m3.OpType.Add)
    out = []
    for s in shape.solids():
        for tol, ang in ((tolerance, angular), (tolerance / 3, angular / 2), (tolerance * 2, angular * 1.5)):
            v, t = s.tessellate(tol, ang)
            try:
                m = _manifold([(p.X, p.Y, p.Z) for p in v], t)
                break
            except RuntimeError as err:
                last = err
        else:
            raise last
        out.append(m if m.volume() > 0 else _manifold([(p.X, p.Y, p.Z) for p in v], np.array(t)[:, ::-1]))
    return out[0] if len(out) == 1 else m3.Manifold.batch_boolean(out, m3.OpType.Add)


def raised(sketch, z0, z1, grow=0.02):
    """A flat build123d sketch (in X-Y; letters, a cast mark) pushed from z0 to z1 as a MeshSolid. Its outline is cleaned and
    thickened by a hair first: letters whose outline touches itself (the R of some fonts) otherwise leave a casting's mesh open."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    def ring(w):
        out = []
        for e in w.order_edges():
            n = max(1, min(24, int(e.length / 0.25))) if e.geom_type.name != "LINE" else 1
            out += [(e.position_at(k / n).X, e.position_at(k / n).Y) for k in range(n)]
        return out
    area = unary_union([Polygon(ring(f.outer_wire()), [ring(w) for w in f.inner_wires()]).buffer(0) for f in sketch.faces()]).buffer(grow).simplify(grow / 4)
    rings = []
    for g in getattr(area, "geoms", [area]):
        g = g if g.exterior.is_ccw else Polygon(list(g.exterior.coords)[::-1], [list(h.coords) for h in g.interiors])
        rings.append(np.array(g.exterior.coords)[:-1])
        rings += [np.array(h.coords)[:-1] if not h.is_ccw else np.array(h.coords)[:-1][::-1] for h in g.interiors]
    m = m3.Manifold.extrude(m3.CrossSection([np.asarray(r, float) for r in rings], m3.FillRule.Positive), z1 - z0).translate((0.0, 0.0, z0))
    return MeshSolid(m)


class MeshSolid:
    """A closed mesh that adds and subtracts build123d shapes exactly, and that export.build() can write."""

    def __init__(self, m):
        self.m = m

    def __add__(self, other):
        return MeshSolid(self.m + to_manifold(other))

    def __sub__(self, other):
        return MeshSolid(self.m - to_manifold(other))

    def __and__(self, other):
        return MeshSolid(self.m ^ to_manifold(other))

    @property
    def volume(self):
        return self.m.volume()

    @property
    def is_valid(self):
        return self.m.status() == m3.Error.NoError and not self.m.is_empty()

    def solids(self, smallest=1.0):
        """Its separate pieces (crumbs under `smallest` mm3 are not counted)."""
        return [MeshSolid(p) for p in self.m.decompose() if p.volume() > smallest]

    def largest(self):
        return max(self.solids(), key=lambda s: s.volume)

    def trimesh(self):
        """The mesh as an STL file will hold it. Exact cuts leave slivers thinner than the file's number format can
        tell apart; they are smoothed away (0.01 mm, more only if needed) until the written mesh is closed."""
        import trimesh
        for tol in (0.01, 0.02, 0.04, 0.08):
            q = self.m.simplify(tol).to_mesh64()
            v = np.asarray(q.vert_properties)[:, :3].astype(np.float32)
            v, same = np.unique(v, axis=0, return_inverse=True)                      # points the file cannot tell apart become one
            f = same.reshape(-1)[np.asarray(q.tri_verts).astype(np.int64)]
            f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]     # needle triangles stay: without them there would be a gap
            m = trimesh.Trimesh(v.astype(np.float64), f, process=False)
            if m.is_watertight and m.is_winding_consistent:
                return m
        raise RuntimeError("the casting's mesh does not close when written as an STL")
