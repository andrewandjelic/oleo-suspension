"""Version 6 in the deeper model: the design changes the review asked for, tried before anything is drawn.

    python oleo_suspension/sim/v6_studies.py [screen | valve | final]

What v6 changes from the strut as drawn (v4), and how each is put into the model:

  oil routing    the line joins the bore UNDER the piston, through a hollow piston bolt       layout "A"
  bypass         no grooves in the tube; jets in the piston instead, open at every height     grooves "bleed"
  ride height    the car's own 32 N/mm coil is kept, so the gas lifts the corner:
                 lift = gas pressure x rod area / coil rate                                   travel and oil volumes
  accumulator    0.5 litre in place of 0.32                                                   acc_max_cc, gas volume
  relief valve   beside the needle valve on every strut                                       reliefBar
  needle valve   cannot close below a floor                                                   accHoleMm (smallest tried)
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
EMPTY = np.zeros((0, len(M.TRACE_COLS)))
_ROADS = {}
BASE = D["shocks"]["diy-oleo-tuned"]
ROD_MM2 = np.pi / 4 * BASE["gasSpring"]["rodDiameterMm"] ** 2
COIL = D["vehicle"]["coilRateNmm"]
ROADS = ["washboard-50-35", "washboard-30-26", "washboard-20-35", "chatter-50-35", "road-hump", "pothole", "pothole@20",
         "speed-bump", "speed-bump@15", "drop-off", "rock-step@15", "whoops@20"]
SMALL = ["washboard-50-35", "washboard-30-26", "washboard-20-35", "chatter-50-35"]
BIG = ["pothole@20", "speed-bump", "speed-bump@15", "drop-off", "rock-step@15", "whoops@20"]


def v6(bar=20.57, gas_cc=230.0, bleed=6.0, bleed_dir=0, needle=5.0, ret=8.0, crack=None, relief=100.0, line_mm=8.0,
       acc_cc=490.0, friction=60.0, damp=1.0, stroke=220.0, coil=None, dh=0.0):
    """One v6 candidate: (shock, vehicle, deep options, overrides, lift in mm)."""
    coil = coil or COIL
    lift = dh + bar * 0.1 * ROD_MM2 / coil                  # mm above standard height: the coil's own height (dh) plus the gas lift
    veh = dict(D["vehicle"], coilRateNmm=coil, bumpTravelMm=D["vehicle"]["bumpTravelMm"] + lift, droopTravelMm=D["vehicle"]["droopTravelMm"] - lift - (220.0 - stroke))
    shock = dict(BASE, frictionN=friction,
                 gasSpring=dict(BASE["gasSpring"], pressureRideBar=bar, gasVolumeRideCc=gas_cc),
                 accPath=dict(compressionHoleMm=needle, returnHoleMm=ret, returnCrackBar=crack, blowOffBar=relief, blowOffRiseNsPerM=690))
    deep = dict(M.DEEP, layout="A", grooves="bleed", groove_mm2=bleed, bleed_dir=bleed_dir, line_hole_mm=line_mm, acc_max_cc=acc_cc,
                bore_cc=150.0 + 1.7055 * lift, ring_cc=140.0 - 0.9262 * lift)
    return shock, veh, deep, dict(dampScale=damp), lift


def job(args):
    tag, kind, cname, kw = args
    case = CASES[cname]
    if kind == "stock":
        shock, veh, deep, over = D["shocks"]["stock-lr"], D["vehicle"], dict(M.DEEP), {}
        dt = 2e-5
    else:
        kw = dict(kw)
        tight, ktop = kw.pop("tight", None), kw.pop("ktop", None)      # a limit strap in place of the strut's own top-out
        shock, veh, deep, over, _lift = v6(**kw)
        if tight:
            veh = dict(veh, droopTravelMm=tight)
        dt = 5e-6
    const = dict(D["constants"], topOutRateNPerM=ktop) if kind != "stock" and ktop else D["constants"]
    p, tcv, tcf, trv, trf = M.params(shock, veh, case, const, deep, **over)
    if cname not in _ROADS:
        _ROADS[cname] = np.fromfile(HERE / case["file"], dtype=np.float64)
    o = M.run(p, tcv, tcf, trv, trf, _ROADS[cname], float(D["rateHz"]), dt, case["durationS"], case["scoredFromS"], case["scoredToS"], 1, EMPTY)
    return tag, cname, dict(zip(M.OUT_NAMES, o.tolist()))


def run(cands, roads=ROADS):
    jobs = [(tag, "v6", c, kw) for tag, kw in cands for c in roads] + [("stock", "stock", c, {}) for c in roads]
    t0 = time.time()
    with mp.Pool(max(2, mp.cpu_count() - 3)) as pool:
        out = pool.map(job, jobs, chunksize=1)
    print(f"  {len(jobs)} runs in {time.time() - t0:.0f} s")
    res = {}
    for tag, c, r in out:
        res.setdefault(tag, {})[c] = r
    return res


def table(res, cands, roads=ROADS):
    st = res["stock"]
    print(f"\n{'':44} | shake / stock on                 | hump          | jolt / stock on                     | worst over all roads")
    print(f"{'candidate':44} | wb50  wb30  wb20  chat | jolt  settle | pot20 sb30  sb15  drop  rock  whoop | peak bar  void cc  droop used")
    for tag, kw in [("stock", None)] + cands:
        r = res[tag]
        sm = "  ".join(f"{r[c]['rms_g'] / st[c]['rms_g']:4.2f}" for c in SMALL)
        bg = "  ".join(f"{r[c]['peak_g'] / st[c]['peak_g']:4.2f}" for c in BIG)
        pk = max(r[c]["peak_p"] for c in roads)
        vd = max(max(r[c]["void_a_cc"], r[c]["void_b_cc"]) for c in roads)
        dr = max(-r[c]["min_x"] for c in roads)
        lim = "" if kw is None else f" of {v6(**kw)[1]['droopTravelMm']:.0f}"
        print(f"{tag:44} | {sm} | {r['road-hump']['peak_g']:4.2f}  {r['road-hump']['settle_s']:4.2f} s | {bg} | {pk:7.0f}  {vd:7.1f}  {dr:6.0f}{lim}")


def study_screen():
    """Gas pressure (which sets the lift), gas volume, and how big the piston jets are and which way they pass."""
    cands = []
    for bar in (20.57, 15.0):
        for gas in (230.0, 300.0):
            for bleed, d in ((0.0, 0), (4.0, 0), (8.0, 0), (12.8, 0), (4.0, 1), (8.0, 1), (12.8, 1)):
                way = "" if bleed == 0 else (" both ways" if d == 0 else " bump only")
                cands.append((f"{bar:.0f} bar {gas:.0f} cc, jets {bleed:.1f} mm2{way}", dict(bar=bar, gas_cc=gas, bleed=bleed, bleed_dir=d)))
    res = run(cands)
    (OUT / "v6_screen.json").write_text(json.dumps(res, indent=1))
    table(res, cands)


CENTRE = dict(bar=15.0, gas_cc=230.0, bleed=4.97, bleed_dir=0, needle=5.0, ret=8.0, relief=80.0, line_mm=7.0, friction=90.0, stroke=215.0)


def study_valve():
    """One thing changed at a time round a centre: 15 bar (37 mm lift), 230 cc of gas, two 0.070 in jets in the piston
    (Fox's catalogue piston), relief valve at 80 bar, needle like a 5 mm hole, 7 mm hole up the piston bolt, 90 N of seal drag."""
    def c(tag, **kw):
        return tag, dict(CENTRE, **kw)
    cands = [c("centre"),
             c("no jets", bleed=0.0), c("one jet (2.5 mm2)", bleed=2.48), c("three jets (7.4 mm2)", bleed=7.45), c("four jets (9.9 mm2)", bleed=9.93),
             c("two jets, rebound only", bleed_dir=-1), c("three jets, rebound only", bleed=7.45, bleed_dir=-1),
             c("relief at 60 bar", relief=60.0), c("relief at 100 bar", relief=100.0), c("no relief valve", relief=None),
             c("needle like 3 mm", needle=3.0), c("needle like 4 mm", needle=4.0), c("needle like 6 mm", needle=6.0),
             c("needle shut, 2.5 mm fixed hole only", needle=2.5),
             c("seal drag 60 N", friction=60.0), c("seal drag 150 N", friction=150.0),
             c("shims 20 % softer", damp=0.8), c("shims 20 % firmer", damp=1.2), c("shims 20 % firmer, three jets", damp=1.2, bleed=7.45),
             c("gas 300 cc", gas_cc=300.0), c("gas 190 cc", gas_cc=190.0), c("20.6 bar (50 mm lift)", bar=20.57),
             c("return path like 10 mm", ret=10.0), c("piston bolt hole 6 mm", line_mm=6.0)]
    res = run(cands)
    (OUT / "v6_valve.json").write_text(json.dumps(res, indent=1))
    table(res, cands)


# The block as drawn: Sun NCCB needle (wide open like a 3.9 mm hole; back through its check like 5.4 mm, opening at
# 2 bar) with a fixed 3.0 mm jet beside it, so forward is like 4.9 mm with the needle open and 3.0 mm with it shut,
# and back is like 6.0 mm. Relief valve RDDA at 80 bar.
FINAL = dict(CENTRE, needle=4.92, ret=6.0, crack=2.0, relief=80.0)
ALL_ROADS = [c["name"] for c in D["cases"] + DS["cases"]]


def study_final():
    """The chosen v6 on every road and speed the bench has, for the design pressure and the voids."""
    def c(tag, **kw):
        return tag, dict(FINAL, **kw)
    cands = [c("v6 as drawn"), c("needle shut (3.0 mm jet only)", needle=3.0), c("relief at 60 bar", relief=60.0),
             c("with a second return check (back like 9 mm)", ret=9.0, crack=1.0), c("seal drag 60 N", friction=60.0), c("seal drag 150 N", friction=150.0)]
    res = run(cands, ALL_ROADS)
    (OUT / "v6_final.json").write_text(json.dumps(res, indent=1))
    table(res, cands, ALL_ROADS)
    st = res["stock"]
    for tag in ("v6 as drawn", "with a second return check (back like 9 mm)"):
        print(f"\n{tag}: every road (stock in brackets)")
        for road in ALL_ROADS:
            r, q = res[tag][road], st[road]
            print(f"  {road:18} shake {r['rms_g']:.3f} ({q['rms_g']:.3f})  jolt {r['peak_g']:5.2f} ({q['peak_g']:5.2f})  peak {r['peak_p']:4.0f} bar  "
                  f"void {max(r['void_a_cc'], r['void_b_cc']):5.1f} cc {(r['cav_a_s'] + r['cav_b_s']) * 1e3:4.0f} ms  bump {r['max_x']:5.1f} droop {-r['min_x']:5.1f}  "
                  f"flow {r['peak_q_lpm']:4.0f} l/min  mount {r['peak_force'] / 1e3:4.1f} kN ({q['peak_force'] / 1e3:4.1f})  settle {r['settle_s']:.2f} ({q['settle_s']:.2f}) s  gas {r['peak_tg_c']:.0f} C")


# Front coils that fit the same seats, from the red90.ca table of genuine springs (rate lb/in, free length in, driver side).
# dh = where the corner would sit on that coil with no gas, against the car's own coil, for the model's corner load.
LOAD_N = D["vehicle"]["sprungKg"] * 9.81
OWN_FREE = 15.13 * 25.4
COILS = {"own coil (modelled 32 N/mm)": (COIL, OWN_FREE),
         "Discovery Tdi front NRC2119, 150 lb/in": (150 * 0.17513, 16.13 * 25.4),
         "Range Rover / Discovery V8 front NRC4306, 133 lb/in": (133 * 0.17513, 16.44 * 25.4)}


def study_coil():
    """Softer front coils under the v6 strut: ride height, total rate and the ride."""
    base = dict(FINAL, ret=9.0, crack=1.0)
    cands = []
    for name, (k, free) in COILS.items():
        dh = (free - LOAD_N / k) - (OWN_FREE - LOAD_N / COIL)
        for bar in (15.0, 20.0) if k < COIL else (15.0,):
            cands.append((f"{name}, {bar:.0f} bar", dict(base, coil=k, dh=dh, bar=bar)))
    k = COILS["Range Rover / Discovery V8 front NRC4306, 133 lb/in"]
    dh = (k[1] - LOAD_N / k[0]) - (OWN_FREE - LOAD_N / COIL)
    cands.append(("133 lb/in coil, 15 bar, three jets", dict(base, coil=k[0], dh=dh, bleed=7.45)))
    cands.append(("133 lb/in coil, 15 bar, shims 20 % firmer", dict(base, coil=k[0], dh=dh, damp=1.2)))
    res = run(cands)
    (OUT / "v6_coil.json").write_text(json.dumps(res, indent=1))
    table(res, cands)
    print()
    for tag, kw in cands:
        _s, veh, _d, _o, lift = v6(**kw)
        pa = (kw["bar"] + 1.0) * 1e5
        kg = 1.3 * pa * (ROD_MM2 * 1e-6) ** 2 / (kw["gas_cc"] * 1e-6) / 1e3
        kt = veh["coilRateNmm"] + kg
        r, q = res[tag], res["stock"]
        print(f"  {tag:58} coil alone {kw['dh']:+5.1f} mm, with gas {lift:+5.1f} mm  bump {veh['bumpTravelMm']:5.1f} droop {veh['droopTravelMm']:5.1f}  "
              f"rate {veh['coilRateNmm']:.1f}+{kg:.1f}={kt:.1f} N/mm  {np.sqrt(kt * 1e3 / D['vehicle']['sprungKg']) / 2 / np.pi:.2f} Hz  "
              f"hump shake {r['road-hump']['rms_g']:.3f} ({q['road-hump']['rms_g']:.3f})  max bump used {max(r[c]['max_x'] for c in r):.0f}")


def study_strap():
    """A limit strap as the droop stop: where it goes tight (mm of droop from ride height) and how stiff it is.
    Kartek's 12 in four-layer strap: webbing rated 14,000 to 15,000 lb, 1 in of stretch allowed per 12 in. The load
    at which that stretch is reached is not stated, so two straps are run: that stretch at the rated load (stiff)
    and at a quarter of it (soft)."""
    base = dict(FINAL, ret=9.0, crack=1.0)
    rated = 14000 * 4.448
    stiff, soft = rated / 25.4 * 1e3, 0.25 * rated / 25.4 * 1e3          # N/m
    full = v6(**base)[1]["droopTravelMm"]
    cands = [(f"{name} strap, tight at {t} mm", dict(base, tight=float(t), ktop=k)) for name, k in (("stiff", stiff), ("soft", soft)) for t in (80, 85, 90)]
    res = run(cands, ALL_ROADS)
    (OUT / "v6_strap.json").write_text(json.dumps(res, indent=1))
    print(f"\nstrut tops out at {full:.1f} mm of droop; strap rates {stiff / 1e6:.2f} and {soft / 1e6:.2f} kN/mm")
    print(f"{'strap':34} | most droop  stretch  strap load  on            | reaches the strut's own stop on")
    for tag, kw in cands:
        r = res[tag]
        c = min(r, key=lambda c: r[c]["min_x"])
        ext = -r[c]["min_x"]
        hits = [x for x in r if -r[x]["min_x"] >= full]
        print(f"{tag:34} | {ext:8.1f}  {ext - kw['tight']:7.1f}  {kw['ktop'] * (ext - kw['tight']) / 1e6:7.1f} kN  {c:13} | {', '.join(hits) or 'none'}")
        loads = sorted(((kw["ktop"] * (-r[x]["min_x"] - kw["tight"]) / 1e6, x) for x in r if -r[x]["min_x"] > kw["tight"]), reverse=True)[:5]
        print(f"{'':34} |   " + "  ".join(f"{x} {f:.1f}" for f, x in loads))


STUDIES = dict(screen=study_screen, valve=study_valve, final=study_final, coil=study_coil, strap=study_strap)

if __name__ == "__main__":
    for name in (sys.argv[1:] or ["screen"]):
        print(f"\n===== {name}")
        STUDIES[name]()
