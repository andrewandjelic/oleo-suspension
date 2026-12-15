"""Second round with the deeper model: the strut as it is actually drawn, and as it would sit on the car's own coil.

    python oleo_suspension/sim/gap_studies.py [study ...]      studies: ladder sweep lifted fixes

Round one (run_studies.py) kept the page's assumptions and added physics. This round changes the assumptions the
reviews found to be wrong:

  line      the Pro's bench figures left out the stem, banjo, fittings and hose (together like a 6.4 mm hole)
  grooves   the bypass grooves are a 12.8 mm2 hole round the piston, not a flat 45 % cut in damping, and nothing
            drawn makes the firmer zone the bench has near the ends of travel
  layout    the CAD joins the line to the ring ABOVE the piston (cross-holes in the rod over a solid piston stem);
            the bench and round one took it to be under the piston. As drawn, all of the bore's oil crosses the
            piston both ways, through three 4.5 mm rebound ports, and rebound can pull the oil under the piston apart
  lifted    on the car's own 32 N/mm coil the corner settles about 50 mm higher (122 mm bump / 98 mm droop, gas at
            20.6 bar, 229 cc), with the grooves 50 mm from where the piston now rides
"""
import json
import multiprocessing as mp
import pathlib
import sys
import time

import numpy as np

import strut_model as M

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "results"
D = json.loads((HERE / "cases.json").read_text())
DS = json.loads((HERE / "cases_sweep.json").read_text())
CASES = {c["name"]: c for c in D["cases"] + DS["cases"]}
STRUTS = ("diy-oleo-tuned", "diy-oleo-pro")
LABEL = {"stock-lr": "stock", "fox-20-rr": "Fox 2.0", "diy-oleo-tuned": "Basic", "diy-oleo-pro": "Pro"}
EMPTY = np.zeros((0, len(M.TRACE_COLS)))
_ROADS = {}

LINE = dict(line_hole_mm=6.36)                         # stem + banjo + fittings + hose, in series with the valve
GROOVES = dict(grooves="orifice")
AS_DRAWN = dict(layout="B", reb_port_mm2=47.7)
LIFT_MM = 50.0
LIFTED_DEEP = dict(bore_cc=150.0 + 1.7055 * LIFT_MM, ring_cc=140.0 - 0.9262 * LIFT_MM,
                   zone_offset_mm=LIFT_MM, zone_bump_mm=72.0, zone_droop_mm=148.0)
LIFTED_RECUT = dict(LIFTED_DEEP, zone_offset_mm=0.0)   # the grooves cut where the piston really rides
LIFTED_VEHICLE = dict(bumpTravelMm=72.0 + LIFT_MM, droopTravelMm=148.0 - LIFT_MM)
LIFTED_GAS = dict(pressureRideBar=20.57, gasVolumeRideCc=190.0 + 0.7793 * LIFT_MM)


def variants(sid):
    """The ladder: each rung keeps everything above it."""
    line = LINE if sid == "diy-oleo-pro" else {}       # the Basic's valve figures already include its line
    v = [("round one", {}, False)]
    if line:
        v.append(("+ the Pro's line", dict(line), False))
    v.append(("+ grooves as a hole", dict(line, **GROOVES), False))
    v.append(("+ oil joins above the piston (as drawn)", dict(line, **GROOVES, **AS_DRAWN), False))
    v.append(("as drawn, on the car's own coil", dict(line, **GROOVES, **AS_DRAWN, **LIFTED_DEEP), True))
    v.append(("same, grooves cut at the real height", dict(line, **GROOVES, **AS_DRAWN, **LIFTED_RECUT), True))
    return v


def job(args):
    tag, sid, cname, deep_change, lifted, over = args
    case = CASES[cname]
    shock = D["shocks"][sid]
    vehicle = D["vehicle"]
    if lifted and sid in STRUTS:
        vehicle = dict(vehicle, **LIFTED_VEHICLE)
        shock = dict(shock, gasSpring=dict(shock["gasSpring"], **LIFTED_GAS))
    deep = dict(M.DEEP, **deep_change)
    p, tcv, tcf, trv, trf = M.params(shock, vehicle, case, D["constants"], deep, **over)
    if cname not in _ROADS:
        _ROADS[cname] = np.fromfile(HERE / case["file"], dtype=np.float64)
    dt = over.get("dt", 5e-6 if sid in STRUTS else 2e-5)
    o = M.run(p, tcv, tcf, trv, trf, _ROADS[cname], float(D["rateHz"]), dt, case["durationS"], case["scoredFromS"], case["scoredToS"], 1, EMPTY)
    return tag, sid, cname, dict(zip(M.OUT_NAMES, o.tolist()))


def pool_map(jobs):
    t0 = time.time()
    with mp.Pool(max(2, mp.cpu_count() - 3)) as pool:
        res = pool.map(job, jobs, chunksize=1)
    print(f"  {len(jobs)} runs in {time.time() - t0:.0f} s")
    return res


def save(name, obj):
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(obj, indent=1))


def line(r):
    return (f"shake {r['rms_g']:.3f} g  jolt {r['peak_g']:5.2f} g  peak {r['peak_p']:4.0f} bar  lowest: under piston {r['min_pa']:5.1f}, ring {r['min_pb']:5.1f} bar  "
            f"void {max(r['void_a_cc'], r['void_b_cc']):5.1f} cc for {(r['cav_a_s'] + r['cav_b_s']) * 1e3:4.0f} ms  bump {r['max_x']:5.1f} droop {-r['min_x']:5.1f} mm  settles {r['settle_s']:.2f} s")


KEY = ["washboard-50-35", "washboard-30-26", "washboard-20-35", "chatter-50-35", "road-hump", "pothole", "speed-bump", "speed-bump@15", "drop-off", "rock-step", "whoops@20"]


def study_ladder():
    """One changed assumption at a time, each kept, on the roads the page quotes."""
    jobs = []
    for sid in STRUTS:
        for tag, change, lifted in variants(sid):
            for c in KEY:
                jobs.append((tag, sid, c, change, lifted, {}))
    for c in KEY:
        jobs.append(("stock", "stock-lr", c, {}, False, {}))
    res = {}
    for tag, sid, c, r in pool_map(jobs):
        res.setdefault(sid, {}).setdefault(tag, {})[c] = r
    save("ladder", res)
    for c in KEY:
        b = CASES[c]["bench"]
        s = res["stock-lr"]["stock"][c]
        print(f"\n{c}   stock: {line(s)}")
        for sid in STRUTS:
            print(f" {LABEL[sid]}   (page's bench: shake {b[sid]['rmsAccG']:.3f}, jolt {b[sid]['peakAccG']:.2f} g, peak {b[sid]['peakPressureBar']:.0f} bar)")
            for tag in res[sid]:
                print(f"   {tag:42} {line(res[sid][tag][c])}")


SWEEP = [c["name"] for c in DS["cases"]]


def study_sweep():
    """The same obstacles across speeds: the page's bench, round one, and the strut as drawn."""
    jobs = []
    for c in SWEEP:
        jobs.append(("stock", "stock-lr", c, {}, False, {}))
        for sid in STRUTS:
            ln = LINE if sid == "diy-oleo-pro" else {}
            jobs.append(("round one", sid, c, {}, False, {}))
            jobs.append(("as drawn", sid, c, dict(ln, **GROOVES, **AS_DRAWN), False, {}))
    res = {}
    for tag, sid, c, r in pool_map(jobs):
        res.setdefault(c, {}).setdefault(sid, {})[tag] = r
    save("sweep", res)
    print(f"\n{'':16}{'stock':>8} |{'Basic: bench':>13}{'round 1':>9}{'as drawn':>10}{'':>22} |{'Pro: bench':>11}{'round 1':>9}{'as drawn':>10}")
    for what, key, bkey, f in (("hardest jolt, g", "peak_g", "peakAccG", "{:8.2f}"), ("peak oil pressure, bar", "peak_p", "peakPressureBar", "{:8.0f}"), ("body shake, rms g", "rms_g", "rmsAccG", "{:8.3f}")):
        print(f"\n{what}")
        for c in SWEEP:
            b = CASES[c]["bench"]
            row = f"{c:16}" + (f.format(res[c]["stock-lr"]["stock"][key]) if key != "peak_p" else f"{'':8}") + " |"
            for sid in STRUTS:
                a = res[c][sid]["as drawn"]
                row += f"{f.format(b[sid][bkey]):>13}{f.format(res[c][sid]['round one'][key]):>9}{f.format(a[key]):>10}"
                if sid == STRUTS[0]:
                    row += f"  void {max(a['void_a_cc'], a['void_b_cc']):4.1f} cc {(a['cav_a_s'] + a['cav_b_s']) * 1e3:3.0f} ms |"
                else:
                    row += f"  void {max(a['void_a_cc'], a['void_b_cc']):4.1f} cc {(a['cav_a_s'] + a['cav_b_s']) * 1e3:3.0f} ms"
            print(row)


def study_fixes():
    """What the obvious cures do, each on the strut as drawn (Basic): a relief valve; oil taken under the piston
    through a hollow piston bolt; bigger rebound ports; a second, softer coil instead of the lift."""
    roads = ["washboard-50-35", "washboard-30-26", "road-hump", "pothole", "pothole@20", "speed-bump", "speed-bump@15", "drop-off", "rock-step@15", "whoops@20"]
    base = dict(GROOVES, **AS_DRAWN)
    cures = [
        ("as drawn", base, {}),
        ("+ relief valve at 60 bar", base, {"reliefBar": 60}),
        ("+ rebound ports 3x bigger", dict(base, reb_port_mm2=143.0), {}),
        ("oil under the piston through an 8 mm bolt hole", dict(GROOVES, layout="A", line_hole_mm=8.0), {}),
        ("  the same + relief valve at 60 bar", dict(GROOVES, layout="A", line_hole_mm=8.0), {"reliefBar": 60}),
        ("no grooves at all, as drawn", dict(AS_DRAWN, grooves="none"), {}),
    ]
    jobs = [(tag, "diy-oleo-tuned", c, ch, False, ov) for tag, ch, ov in cures for c in roads]
    jobs += [("stock", "stock-lr", c, {}, False, {}) for c in roads]
    res = {}
    for tag, sid, c, r in pool_map(jobs):
        res.setdefault(tag, {})[c] = r
    save("fixes", res)
    for c in roads:
        print(f"\n{c}")
        for tag in ["stock"] + [x[0] for x in cures]:
            print(f"   {tag:48} {line(res[tag][c])}")


STUDIES = dict(ladder=study_ladder, sweep=study_sweep, fixes=study_fixes)

if __name__ == "__main__":
    for name in (sys.argv[1:] or list(STUDIES)):
        print(f"\n===== {name}")
        STUDIES[name]()
