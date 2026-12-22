"""Hoses, cables and other bendy lines that lie the way real ones do.

A rubber hose drawn as straight runs with rounded corners looks wrong at once. A real one leaves each fitting straight, then takes the
gentlest curve that joins the two, leaning on whatever is in the way. `settle` finds that curve; `hose` turns it into a solid.

    from partlib import hoses
    near = hoses.Obstacles.from_files(["a.stl", "b.stl"])                    # what it must not touch
    line = hoses.settle((0, 0, 0), (0, 0, 1), (120, 30, 80), (1, 0, 0),       # end, the way it leaves; other end, the way it ARRIVES (into the fitting)
                        via=[((60, 10, 90), 6.0)], od=11, avoid=near, clear=2)   # points read off a photo, each with how far it may be off (mm)
    body = hoses.hose(line, 11, 6)                                            # a MeshSolid: adds and subtracts build123d shapes, writes an STL
    print(line.report)

Bent steel pipe is different: straight runs with bends of one radius. Keep FilletPolyline for that.
Needs an NVIDIA card (warp) for `avoid`, like casting.py.
"""
import math

import manifold3d as m3
import numpy as np


class Line(np.ndarray):
    """The settled centre line, [n, 3], evenly spaced; .report says how it came out."""

    def __new__(cls, points, report=""):
        o = np.asarray(points, float).view(cls)
        o.report = report
        return o

    def __array_finalize__(self, o):
        self.report = getattr(o, "report", "")


# ------------------------------------------------------------------------------------------------ what is in the way
class Obstacles:
    """Solids to stay clear of. Signed distance and the direction away from the nearest surface, for many points at once."""

    def __init__(self, v, f):
        import warp as wp
        wp.config.quiet = True
        self.wp = wp
        self.v, self.f = np.asarray(v, np.float32), np.asarray(f, np.int32)
        self.mesh = wp.Mesh(points=wp.array(self.v, dtype=wp.vec3, device="cuda:0"), indices=wp.array(self.f.ravel(), dtype=wp.int32, device="cuda:0"), support_winding_number=True)

    @classmethod
    def from_files(cls, files, lo=None, hi=None, skip=()):
        """Closed STL files. lo, hi: only what lies in this box (much faster); skip: parts of names to leave out."""
        import pathlib
        import trimesh
        V, F, n = [], [], 0
        for p in map(pathlib.Path, files):
            if any(s in p.stem for s in skip):
                continue
            m = trimesh.load(p)
            if lo is not None and ((m.bounds[1] < np.array(lo)).any() or (m.bounds[0] > np.array(hi)).any()):
                continue
            V.append(m.vertices)
            F.append(m.faces + n)
            n += len(m.vertices)
        return cls(np.vstack(V), np.vstack(F)) if V else None

    def distance(self, p):
        """(signed distance, unit vector the point should move along to get further away) for points [n, 3]."""
        wp = self.wp
        p = np.asarray(p, np.float32)
        d, q = wp.zeros(len(p), dtype=wp.float32, device="cuda:0"), wp.zeros(len(p), dtype=wp.vec3, device="cuda:0")
        wp.launch(_kernel(wp), dim=len(p), inputs=[self.mesh.id, wp.array(p, dtype=wp.vec3, device="cuda:0"), d, q], device="cuda:0")
        d, q = d.numpy(), q.numpy()
        g = (p - q) * np.sign(d)[:, None]
        return d, g / np.maximum(np.linalg.norm(g, axis=1), 1e-6)[:, None]


_K = {}


def _kernel(wp):
    if "k" not in _K:
        def nearest(mesh: wp.uint64, p: wp.array(dtype=wp.vec3), d: wp.array(dtype=wp.float32), q: wp.array(dtype=wp.vec3)):
            i = wp.tid()
            r = wp.mesh_query_point_sign_winding_number(mesh, p[i], 400.0)
            if r.result:
                c = wp.mesh_eval_position(mesh, r.face, r.u, r.v)
                d[i] = r.sign * wp.length(c - p[i])
                q[i] = c
            else:
                d[i] = 400.0
                q[i] = p[i] + wp.vec3(0.0, 0.0, 400.0)
        _K["k"] = wp.kernel(nearest)
    return _K["k"]


# ------------------------------------------------------------------------------------------------ the curve
def _unit(v):
    v = np.array([v.X, v.Y, v.Z] if hasattr(v, "X") else v, float)
    return v / np.linalg.norm(v)


def _point(p):
    return np.array([p.X, p.Y, p.Z] if hasattr(p, "X") else p, float)


def settle(start, leaves, end, arrives, via=(), seen=(), od=10.0, avoid=None, clear=1.5, length=None, min_radius=None, cuffs=(0.0, 0.0), slack=0.0, nodes=70, rounds=160):
    """The gentlest curve from `start` (leaving along `leaves`) to `end` (arriving along `arrives`).

    via: [(point, sigma)], in order from the start; it passes within about sigma (mm) of each, less closely if that would kink it.
    seen: [(project, [(u, v), ...], sigma)]: what photos show. project turns points [n, 3] into pixels [n, 2] (a solved camera), the pixels lie on
    the middle of the hose, anywhere along it and in any order, sigma is in pixels. Two photos from different sides fix the route without
    having to know which pixel in one is which in the other.
    avoid, clear: Obstacles, and the air to keep between them and the hose's skin (its last od at each end is let off: it sits on a fitting there).
    cuffs: straight length at each end, where it is pushed onto its fitting. length: hold the hose to this length; slack: make it this
    fraction longer than the gentlest one, so that it hangs or bows. min_radius: tightest bend of the centre line (default 1.5 od)."""
    p0, p1, t0, t1 = _point(start), _point(end), _unit(leaves), _unit(arrives)
    c0, c1 = (max(c, 0.25 * od) for c in cuffs)
    a, b = p0 + t0 * c0, p1 - t1 * c1
    V = [(_point(p), float(s)) for p, s in via]
    r_min = min_radius or 1.5 * od
    # first guess: a smooth cubic through the via points
    from scipy.interpolate import CubicSpline
    knots = np.array([a] + [p for p, _ in V] + [b])
    s = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(knots, axis=0), axis=1), 1.0))]
    x = CubicSpline(s, knots, bc_type=((1, t0), (1, t1)))(np.linspace(0, s[-1], nodes))
    n, I = nodes, np.eye(3)
    L = np.linalg.norm(np.diff(x, axis=0), axis=1).sum()
    free = np.arange(2, n - 2)
    col = {int(i): k for k, i in enumerate(free)}
    for it in range(rounds):
        h = L / (n - 1)
        x[0], x[1], x[-1], x[-2] = a, a + t0 * h, b, b - t1 * h
        A, B = [], []

        def row(terms, rhs, w):
            """terms: {node: 3x3 or row vector}; unknowns are the new positions."""
            m = next(iter(terms.values()))
            k = np.atleast_2d(m).shape[0]
            J, r = np.zeros((k, 3 * len(free))), np.array(rhs, float).reshape(k)
            for i, M in terms.items():
                M = np.atleast_2d(M)
                if i in col:
                    J[:, 3 * col[i]:3 * col[i] + 3] += M
                else:
                    r = r - M @ x[i]
            A.append(J * w)
            B.append(r * w)
        # bending: second differences, heavier where the bend is tighter than allowed
        d2 = x[:-2] - 2 * x[1:-1] + x[2:]
        k = np.linalg.norm(d2, axis=1) / h ** 2
        for i in range(1, n - 1):
            w = 30.0 / h ** 1.5 * (1.0 + 6.0 * max(0.0, k[i - 1] * r_min - 0.85))
            row({i - 1: I, i: -2 * I, i + 1: I}, np.zeros(3), w)
        # even spacing at the present length
        d1 = np.diff(x, axis=0)
        u = d1 / np.maximum(np.linalg.norm(d1, axis=1), 1e-9)[:, None]
        for i in range(n - 1):
            row({i: -u[i], i + 1: u[i]}, [h], 3.0)
        # points read off photos
        seg = 0
        for p, sig in V:
            j = seg + int(np.argmin(np.linalg.norm(x[seg:] - p, axis=1)))
            seg = min(j, n - 2)
            t = _unit(x[min(j + 1, n - 1)] - x[max(j - 1, 0)])
            row({j: I - np.outer(t, t)}, (I - np.outer(t, t)) @ p, 2.0 / sig)
        for project, uv, sig in seen:
            pix = project(x)
            turn = np.stack([(project(x + e) - pix) for e in np.eye(3) * 0.5], -1) / 0.5            # pixels per mm, [n, 2, 3]
            for q in np.atleast_2d(np.asarray(uv, float)):
                j = int(np.clip(np.argmin(np.linalg.norm(pix - q, axis=1)), 1, n - 2))
                t = pix[j + 1] - pix[j - 1]
                m = np.array([-t[1], t[0]]) / max(np.linalg.norm(t), 1e-9)                       # across the hose in the picture
                gap_ = float(m @ (q - pix[j]))
                J = m @ turn[j]
                w = 2.0 / sig / (1.0 + (abs(gap_) / (12 * sig)) ** 2)                               # a pick that is far off counts for less
                row({j: J[None]}, [J @ x[j] + np.clip(gap_, -40, 40)], w)
        # keep clear
        worst = 99.0
        if avoid is not None:
            dist, g = avoid.distance(x)
            run = np.r_[0, np.cumsum(np.linalg.norm(d1, axis=1))]
            for i in free:
                if min(run[i] + c0, run[-1] - run[i] + c1) < 1.2 * od:
                    continue
                gap = dist[i] - od / 2
                worst = min(worst, gap)
                if gap < clear + 3.0:
                    row({int(i): g[i][None]}, [g[i] @ x[i] + max(0.0, clear + 0.4 - gap)], 4.0 if gap < clear + 0.4 else 0.4)
        # stay near the last answer, less and less
        for i in free:
            row({int(i): I}, x[i], 0.25)
        new = np.linalg.lstsq(np.vstack(A), np.concatenate(B), rcond=None)[0].reshape(-1, 3)
        step = new - x[free]
        big = np.linalg.norm(step, axis=1).max()
        x[free] += step * min(1.0, 6.0 / max(big, 1e-9))
        now = np.linalg.norm(np.diff(x, axis=0), axis=1).sum()
        if length:
            L = length - c0 - c1
        else:
            L = 0.5 * L + 0.5 * now * (1.0 - 0.002) if it < rounds * 0.6 else L * (1.0 + slack / (rounds * 0.4))
        if big < 0.01 and it > rounds * 0.7:
            break
    pts = np.vstack([p0, x, p1])
    keep = np.r_[True, np.linalg.norm(np.diff(pts, axis=0), axis=1) > 0.05]
    pts = pts[keep]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    fine = CubicSpline(s, pts, bc_type=((1, t0), (1, t1)))(np.linspace(0, s[-1], max(12, int(s[-1] / max(0.8, od / 9)))))
    d1 = np.gradient(fine, axis=0)
    d2 = np.gradient(d1, axis=0)
    kap = np.linalg.norm(np.cross(d1, d2), axis=1) / np.maximum(np.linalg.norm(d1, axis=1), 1e-9) ** 3
    inside = kap[2:-2]
    off = [float(np.linalg.norm(fine - p, axis=1).min()) for p, _ in V]
    text = f"length {s[-1]:.0f}, tightest bend radius {1 / max(inside.max(), 1e-9):.0f}"
    if avoid is not None:
        dist, _ = avoid.distance(fine)
        run = np.linspace(0, s[-1], len(fine))
        far = (run > 1.2 * od) & (run < s[-1] - 1.2 * od)
        text += f", nearest neighbour {dist[far].min() - od / 2:.1f} away" if far.any() else ""
    for project, uv, sig in seen:
        pix = project(fine)
        miss = [float(np.linalg.norm(pix - q, axis=1).min()) for q in np.atleast_2d(np.asarray(uv, float))]
        text += f", off this photo's picks by {np.median(miss):.0f} px (worst {max(miss):.0f})"
    if V:
        text += ", off the photo points by " + " ".join(f"{o:.0f}" for o in off)
    return Line(fine, text)


# ------------------------------------------------------------------------------------------------ the solid
def hose(line, od, bore=0.0, sides=36, swell=()):
    """A round tube along a line of points as a closed MeshSolid, its ends cut square. od: one number or one per point.
    swell: [(from start or, negative, from end, over this length, extra diameter)]: where it is stretched over a barb."""
    from . import casting
    P = np.asarray(line, float)
    n = len(P)
    R = np.full(n, float(od) / 2) if np.isscalar(od) else np.asarray(od, float) / 2
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for at, over, extra in swell:
        q = run - at if at >= 0 else run[-1] + at - run
        R = R + extra / 2 * np.clip(1.5 - np.abs(q) / (over / 2), 0, 1) ** 0.7
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    # carry one frame along without twist
    u = np.cross(T[0], [0, 0, 1.0] if abs(T[0][2]) < 0.9 else [1.0, 0, 0])
    U = [u / np.linalg.norm(u)]
    for k in range(1, n):
        v = U[-1] - T[k] * (U[-1] @ T[k])
        U.append(v / np.linalg.norm(v))
    U = np.array(U)
    W = np.cross(T, U)
    ang = np.arange(sides) * 2 * math.pi / sides

    def ring(r):
        return P[:, None] + r[:, None, None] * (np.cos(ang)[None, :, None] * U[:, None] + np.sin(ang)[None, :, None] * W[:, None])
    a = np.arange(n - 1)[:, None] * sides + np.arange(sides)[None]
    b = np.arange(n - 1)[:, None] * sides + (np.arange(sides)[None] + 1) % sides
    wall = np.stack([np.stack([a, b, b + sides], -1), np.stack([a, b + sides, a + sides], -1)], 2).reshape(-1, 3)
    V, F = [ring(R).reshape(-1, 3)], [wall]
    k, j = np.arange(sides), (np.arange(sides) + 1) % sides
    last = (n - 1) * sides
    if bore:
        m = n * sides
        V.append(ring(np.full(n, bore / 2)).reshape(-1, 3))
        F.append(wall[:, ::-1] + m)
        F += [np.stack([k, m + k, m + j], 1), np.stack([k, m + j, j], 1), np.stack([last + k, last + j, m + last + j], 1), np.stack([last + k, m + last + j, m + last + k], 1)]
    else:
        m = n * sides
        V.append(P[[0, -1]])
        F += [np.stack([np.full(sides, m), j, k], 1), np.stack([np.full(sides, m + 1), last + k, last + j], 1)]
    v, f = np.vstack(V), np.vstack(F)
    if np.einsum("ij,ij->", v[f[:, 0]], np.cross(v[f[:, 1]], v[f[:, 2]])) < 0:
        f = f[:, ::-1]
    s = casting._manifold(v, f)
    if s.num_tri() == 0 or s.volume() <= 0:
        raise RuntimeError("the hose came out empty")
    return casting.MeshSolid(m3.Manifold.batch_boolean([s], m3.OpType.Add))
