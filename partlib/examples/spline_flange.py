"""Worked example and regression test for partlib: the splined flange test assembly.

    python partlib/examples/spline_flange.py [output folder]

Rebuilds the same assembly as scratch/spline flange/make_flange.py, but from partlib pieces,
then runs the standard checks. With no folder it writes to a temporary one and only reports.
Copy this file as the starting point for a new multi-part design.
"""
import pathlib
import sys
import tempfile

sys.path.insert(0, str(next(p for p in pathlib.Path(__file__).resolve().parents if (p / "partlib").is_dir())))
from partlib import cad, export, hardware  # noqa: E402

# ----------------------------- PARAMETERS (mm) -----------------------------
FLANGE_OD, FLANGE_T = 90.0, 10.0
HUB_OD, HUB_H, FILLET = 44.0, 30.0, 3.0
SPLINE_N, SPLINE_MINOR, SPLINE_MAJOR = 12, 20.0, 24.0
BOLT = hardware.metric("M8")
BOLT_N, BOLT_PCD, BOLT_L = 4, 68.0, 30.0
HOLE_D = BOLT.clearance("medium")
PLATE_T, PLATE_BORE = 8.0, 26.0
# ---------------------------------------------------------------------------

# Stack, bottom to top: bolt tips at Z=0, nuts, backing plate, flange, bolt heads.
Z_PLATE = BOLT_L - PLATE_T - FLANGE_T
Z_FLANGE = Z_PLATE + PLATE_T
Z_HEAD = Z_FLANGE + FLANGE_T
BOLTS_XY = cad.bolt_circle(BOLT_N, BOLT_PCD, start_deg=45)


def flange():
    body = cad.fuse(cad.cylinder(FLANGE_OD, FLANGE_T, z=Z_FLANGE), cad.cylinder(HUB_OD, HUB_H, z=Z_FLANGE))
    body = cad.fillet_edges(body, FILLET, cad.circle_edge(Z_HEAD, HUB_OD))
    return cad.cut(body, cad.spline_bore(SPLINE_N, SPLINE_MINOR, SPLINE_MAJOR, Z_FLANGE - 1, HUB_H + 2)
                   + cad.holes(BOLTS_XY, HOLE_D, Z_FLANGE - 1, FLANGE_T + 2))


def plate():
    return cad.cut(cad.cylinder(FLANGE_OD, PLATE_T, z=Z_PLATE),
                   cad.cylinder(PLATE_BORE, PLATE_T + 2, z=Z_PLATE - 1)
                   + cad.holes(BOLTS_XY, HOLE_D, Z_PLATE - 1, PLATE_T + 2))


def main(folder):
    with export.session():
        export.part("flange", flange, folder)
        export.part("backing plate", plate, folder)
        for i, (x, y) in enumerate(BOLTS_XY, 1):
            export.part(f"bolt M8x{BOLT_L:g} {i}", lambda x=x, y=y: cad.hex_bolt(BOLT, BOLT_L, x, y, Z_HEAD), folder)
            export.part(f"nut M8 {i}", lambda x=x, y=y: cad.hex_nut(BOLT, x, y, Z_PLATE - BOLT.nut_m), folder)
    expect = {"flange": 80.22, "backing plate": 44.61}
    expect.update({f"bolt M8x{BOLT_L:g} {i}": 2.28 for i in range(1, 5)})
    expect.update({f"nut M8 {i}": 0.653 for i in range(1, 5)})
    rows, problems = export.check(folder, expect=expect)
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(main(sys.argv[1]))
    with tempfile.TemporaryDirectory() as tmp:
        sys.exit(main(tmp))
