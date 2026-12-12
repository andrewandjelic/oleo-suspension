"""Check a round (turned) part against a side-on photo: draw the model's outline over the photo.

    python -I tools/profile_overlay.py <photo> <out.png> --stl "<part.stl>" [--stl ...]
           --pin zA:u,v --pin zB:u,v [--axis x,y] [--along z|x|y] [--crop x0,y0,x1,y1] [--scale 3]

A catalogue photo of a shock, an accumulator or a valve is taken from far away with a long lens,
so it is close to a flat side view. Two "pins" tie the photo to the model: each says "the point
on the part's axis at model height zA is at pixel u,v". They set the scale, the turn and the
shift. Nothing else is fitted, so any mismatch in the picture is a real difference in shape.

The outline comes from the STL: the largest radius about the axis at every height. Several --stl
files are drawn together (an assembly along one axis). --axis is where the axis crosses the
model's other two coordinates (default 0,0); --along is the axis direction (default z).

It prints the scale (mm per pixel) and, with --measure u,v, what radius and height a pixel is at.

Run with -I because photos are downloaded files; the user site-packages are added back by hand.
"""
import argparse
import site
import sys

sys.path.append(site.getusersitepackages())

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

COLOURS = [(0, 255, 255), (255, 0, 255), (255, 255, 0), (0, 255, 0), (255, 128, 0), (120, 160, 255)]


def outline(stl, along, axis_xy, step=0.5):
    """(z, r) pairs: largest radius about the axis in each `step` mm slice of the mesh."""
    import trimesh
    m = trimesh.load(stl, force="mesh")
    # sample the surface as well as the corners, so long flat faces still fill every slice
    pts = np.vstack([m.vertices, m.sample(200000)])
    k = "xyz".index(along)
    others = [i for i in range(3) if i != k]
    z = pts[:, k]
    r = np.hypot(pts[:, others[0]] - axis_xy[0], pts[:, others[1]] - axis_xy[1])
    edges = np.arange(z.min(), z.max() + step, step)
    idx = np.clip(np.digitize(z, edges) - 1, 0, len(edges) - 1)
    rmax = np.zeros(len(edges))
    np.maximum.at(rmax, idx, r)
    keep = rmax > 0
    return edges[keep] + step / 2, rmax[keep]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photo")
    ap.add_argument("out")
    ap.add_argument("--stl", action="append", required=True)
    ap.add_argument("--pin", action="append", required=True, help="z:u,v (two of them)")
    ap.add_argument("--axis", default="0,0")
    ap.add_argument("--along", default="z")
    ap.add_argument("--crop", default="")
    ap.add_argument("--scale", type=float, default=3.0)
    ap.add_argument("--measure", action="append", default=[])
    a = ap.parse_args()

    pins = []
    for p in a.pin:
        z, uv = p.split(":")
        pins.append((float(z), np.array([float(t) for t in uv.split(",")])))
    (za, pa), (zb, pb) = pins[:2]
    along_px = (pb - pa) / (zb - za)                  # pixels per mm along the axis, as a vector
    px_per_mm = np.linalg.norm(along_px)
    unit = along_px / px_per_mm
    normal = np.array([-unit[1], unit[0]])
    print(f"scale {1 / px_per_mm:.4f} mm per pixel; axis turned {np.degrees(np.arctan2(unit[1], unit[0])):.1f} deg")

    def to_px(z, r):
        return pa + (z - za) * along_px + r * px_per_mm * normal

    for mtext in a.measure:
        uv = np.array([float(t) for t in mtext.split(",")])
        d = uv - pa
        print(f"pixel {mtext}: height {za + d @ unit / px_per_mm:.1f} mm, radius {abs(d @ normal) / px_per_mm:.1f} mm")

    im = Image.open(a.photo).convert("RGB")
    x0, y0, x1, y1 = [float(t) for t in a.crop.split(",")] if a.crop else (0, 0, im.width, im.height)
    s = a.scale
    view = im.crop((int(x0), int(y0), int(x1), int(y1)))
    view = view.resize((int(view.width * s), int(view.height * s)), Image.LANCZOS)
    draw = ImageDraw.Draw(view)
    axis_xy = [float(t) for t in a.axis.split(",")]
    for n, stl in enumerate(a.stl):
        z, r = outline(stl, a.along, axis_xy)
        col = COLOURS[n % len(COLOURS)]
        for sign in (1, -1):
            line = [tuple(((to_px(zi, sign * ri) - (x0, y0)) * s).tolist()) for zi, ri in zip(z, r)]
            draw.line(line, fill=col, width=1)
        for zi in (z[0], z[-1]):                      # close the ends
            ends = [tuple(((to_px(zi, sg * r[0 if zi == z[0] else -1]) - (x0, y0)) * s).tolist()) for sg in (1, -1)]
            draw.line(ends, fill=col, width=1)
        print(f"{stl}: height {z[0]:.1f} to {z[-1]:.1f} mm, largest radius {r.max():.1f} mm")
    view.save(a.out)
    print(a.out, view.size)


if __name__ == "__main__":
    main()
