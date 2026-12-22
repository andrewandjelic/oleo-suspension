"""Worked example and regression test for partlib on build123d: the splined flange assembly
with real threaded M8 bolts.

    python partlib/examples/spline_flange_b3d.py [output folder]

With no folder it writes to a temporary one and only reports. Copy this file as the starting
point for a new multi-part design.
"""
import functools
import pathlib
import sys
import tempfile

sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / "partlib").is_dir())))
from build123d import *  # noqa: E402,F401,F403
from partlib import export, fasteners, features, hardware  # noqa: E402

# ----------------------------- PARAMETERS (mm) -----------------------------
# One value per line with a comment: Workshop's Parameters panel shows each as a field.
FLANGE_OD = 90.0        # flange outer diameter
FLANGE_T = 10.0         # flange thickness
HUB_OD = 44.0           # hub outer diameter
HUB_H = 30.0            # hub height, measured from the flange's bottom face
FILLET = 3.0            # fillet where the hub meets the flange
SPLINE_N = 12           # number of spline grooves
SPLINE_MINOR = 20.0     # bore diameter across the tooth tips
SPLINE_MAJOR = 24.0     # diameter across the groove bottoms
BOLT = hardware.metric("M8")     # bolt size
BOLT_N = 4              # number of bolts
BOLT_PCD = 68.0         # bolt pitch circle diameter
BOLT_L = 30.0           # bolt length under the head
HOLE_D = BOLT.clearance("medium")   # clearance fit: close, medium or coarse
PLATE_T = 8.0           # backing plate thickness
PLATE_BORE = 26.0       # backing plate centre hole
# ---------------------------------------------------------------------------

# Stack, bottom to top: bolt tips at Z=0, nuts, backing plate, flange, bolt heads.
Z_PLATE = BOLT_L - PLATE_T - FLANGE_T
Z_FLANGE = Z_PLATE + PLATE_T
Z_HEAD = Z_FLANGE + FLANGE_T
BOLTS_XY = features.bolt_circle(BOLT_N, BOLT_PCD, start_deg=45)


def flange():
    body = features.post(FLANGE_OD, FLANGE_T, z=Z_FLANGE) + features.post(HUB_OD, HUB_H, z=Z_FLANGE)
    # the circle where the hub meets the top of the flange
    root = body.edges().filter_by(GeomType.CIRCLE).filter_by(
        lambda e: abs(e.radius - HUB_OD / 2) < 1e-6 and abs(e.center().Z - Z_HEAD) < 1e-6)
    body = fillet(root, FILLET)
    body -= features.straight_spline_bore(SPLINE_N, SPLINE_MINOR, SPLINE_MAJOR, Z_FLANGE - 1, HUB_H + 2)
    body -= features.holes(BOLTS_XY, HOLE_D, Z_FLANGE - 1, FLANGE_T + 2)
    return body


def plate():
    body = features.post(FLANGE_OD, PLATE_T, z=Z_PLATE)
    body -= features.post(PLATE_BORE, PLATE_T + 2, z=Z_PLATE - 1)
    body -= features.holes(BOLTS_XY, HOLE_D, Z_PLATE - 1, PLATE_T + 2)
    return body


@functools.cache
def bolt():
    return fasteners.hex_bolt(BOLT.name, BOLT_L)     # threaded; built once, placed at every hole


@functools.cache
def nut():
    return fasteners.hex_nut(BOLT.name)


def main(folder, expect=None):
    # export.build takes the function, so a draft run (PARTLIB_ONLY="flange") can skip the rest
    export.build("flange", flange, folder)
    export.build("backing plate", plate, folder)
    for i, (x, y) in enumerate(BOLTS_XY, 1):
        export.build(f"bolt {i}", lambda: Pos(x, y, Z_HEAD) * bolt(), folder)
        export.build(f"nut {i}", lambda: Pos(x, y, Z_PLATE - BOLT.nut_m) * nut(), folder)
    rows, problems = export.check(folder, expect=expect)
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(main(sys.argv[1]))
    with tempfile.TemporaryDirectory() as tmp:
        # test mode: with the default parameters these volumes are known (and match Onshape)
        sys.exit(main(tmp, expect={"flange": 80.22, "backing plate": 44.61}))
