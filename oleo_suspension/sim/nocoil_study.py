"""A strut with no coil spring (the gas carries the whole corner), front corner, in the deeper model.

    python oleo_suspension/sim/nocoil_study.py

A first look, not a design: nothing here is drawn. It asks what happens to v6's strut when the coil is taken out
and the unit sits on the coil's own seats, with the rod it has now and with a thicker one.

  rod            31.5 mm in a 46.6 mm bore (the Fox parts v6 uses), or 45 mm in a 63 mm bore (a standard cylinder size)
  ride pressure  corner weight / rod area, because nothing else holds the car up
  gas volume     picked for a ride rate (fast, n = 1.3) equal to the standard coil's 32 N/mm, and one softer
  valves         every hole scaled so the same rod speed gives the same force as v6 (hole diameter ~ rod area ^ 3/4);
                 the line's oil inertia and hose swell scaled with it
  travel         v6's: 108.6 mm bump, 106.4 mm droop
"""
import json
import math
import multiprocessing as mp
import time

import numpy as np

import strut_model as M
import v6_studies as VS

D, CASES = VS.D, VS.CASES
G = 9.80665
KG = D["vehicle"]["sprungKg"]
V6 = dict(VS.FINAL, ret=9.0, crack=1.0)
BUMP, DROOP = VS.v6(**V6)[1]["bumpTravelMm"], VS.v6(**V6)[1]["droopTravelMm"]


def nocoil(rod=45.0, bore=63.0, rate=32.0, friction=None, acc_cc=740.0, relief=80.0, damp=1.0, same_line=False):
    """-> shock, vehicle, deep, overrides, facts"""
    ar, ab = math.pi / 4 * rod ** 2, math.pi / 4 * bore ** 2           # mm2
    ar0, ann0 = VS.ROD_MM2, math.pi / 4 * 46.6 ** 2 - VS.ROD_MM2
    bar = KG * G / ar * 10.0                                            # gauge, bar
    gas = 1.3 * (bar + 1.013) * 0.1 * ar ** 2 / rate / 1000.0           # cc for that rate
    s = (ar / ar0) ** 0.75                                              # hole diameters for the same force at the same speed
    fr = friction if friction is not None else V6["friction"] * rod / 31.5
    veh = dict(D["vehicle"], coilRateNmm=0.0, bumpTravelMm=BUMP, droopTravelMm=DROOP)
    b = VS.BASE
    shock = dict(b, pistonDiameterMm=bore, rodDiameterMm=rod, frictionN=fr,
                 gasSpring=dict(b["gasSpring"], rodDiameterMm=rod, pressureRideBar=bar, gasVolumeRideCc=gas),
                 accPath=dict(compressionHoleMm=V6["needle"] * s, returnHoleMm=V6["ret"] * s, returnCrackBar=V6["crack"],
                              blowOffBar=relief, blowOffRiseNsPerM=690))
    deep = dict(M.DEEP, layout="A", grooves="bleed", groove_mm2=V6["bleed"] * ((ab - ar) / ann0) ** 1.5, bleed_dir=V6["bleed_dir"],
                line_hole_mm=V6["line_mm"] * s, acc_max_cc=acc_cc, bore_cc=ab * (BUMP + 16.0) / 1000.0, ring_cc=(ab - ar) * (DROOP + 3.0) / 1000.0,
                line_cc=176.0 * ar / ar0)
    if not same_line:       # a wider line has less oil inertia (length / area) and swells more (about its area)
        deep.update(line_inertance=M.DEEP["line_inertance"] * (ar0 / ar) ** 1.5, hose_cc_per_bar=M.DEEP["hose_cc_per_bar"] * (ar / ar0) ** 1.5)
    p_abs = bar + 1.013
    facts = dict(bar=bar, gas=gas, hole=V6["needle"] * s, line=V6["line_mm"] * s,
                 bump_bar=p_abs * (gas / (gas - ar * BUMP / 1000.0)) ** 1.3 - 1.013 if gas > ar * BUMP / 1000.0 else float("inf"),
                 droop_bar=p_abs * (gas / (gas + ar * DROOP / 1000.0)) ** 1.3 - 1.013, droop_cc=gas + ar * DROOP / 1000.0,
                 mm_per_40k=gas * 40.0 / 298.0 / ar * 1000.0, slow_rate=(bar + 1.013) * 0.1 * ar ** 2 / gas / 1000.0)
    return shock, veh, deep, dict(dampScale=damp), facts


def job(args):
    tag, kind, cname, kw = args
    case = CASES[cname]
    if kind == "stock":
        shock, veh, deep, over, dt = D["shocks"]["stock-lr"], D["vehicle"], dict(M.DEEP), {}, 2e-5
    elif kind == "v6":
        shock, veh, deep, over, _ = VS.v6(**kw)
        dt = 5e-6
    else:
        shock, veh, deep, over, _ = nocoil(**kw)
        dt = 5e-6
    p, tcv, tcf, trv, trf = M.params(shock, veh, case, D["constants"], deep, **over)
    if cname not in VS._ROADS:
        VS._ROADS[cname] = np.fromfile(VS.HERE / case["file"], dtype=np.float64)
    o = M.run(p, tcv, tcf, trv, trf, VS._ROADS[cname], float(D["rateHz"]), dt, case["durationS"], case["scoredFromS"], case["scoredToS"], 1, VS.EMPTY)
    return tag, cname, dict(zip(M.OUT_NAMES, o.tolist()))


CANDS = [
    ("no coil, rod 31.5 (Fox parts), 32 N/mm", dict(rod=31.5, bore=46.6, rate=32.0, acc_cc=490.0)),
    ("no coil, rod 45 in 63, 32 N/mm", dict(rod=45.0, bore=63.0, rate=32.0)),
    ("no coil, rod 45 in 63, 24 N/mm", dict(rod=45.0, bore=63.0, rate=24.0, acc_cc=980.0)),
    ("no coil, rod 45 in 63, 32 N/mm, seal drag 250 N", dict(rod=45.0, bore=63.0, rate=32.0, friction=250.0)),
    ("no coil, rod 50 in 70, 32 N/mm", dict(rod=50.0, bore=70.0, rate=32.0, acc_cc=980.0)),
    ("(check) rod 45 in 63 on v6's own thin line", dict(rod=45.0, bore=63.0, rate=32.0, same_line=True)),
]

if __name__ == "__main__":
    roads = VS.ROADS
    for tag, kw in CANDS:
        f = nocoil(**kw)[4]
        print(f"{tag:46} ride {f['bar']:5.1f} bar  gas {f['gas']:4.0f} cc  full bump (slow) {f['bump_bar']:5.0f} bar  full droop {f['droop_bar']:4.1f} bar,"
              f" {f['droop_cc']:4.0f} cc  needle like {f['hole']:4.1f} mm  line {f['line']:4.1f} mm  +40 K lifts {f['mm_per_40k']:3.0f} mm  slow rate {f['slow_rate']:4.1f} N/mm")
    jobs = [(t, "nocoil", c, kw) for t, kw in CANDS for c in roads] + [("v6 on the coil", "v6", c, V6) for c in roads] + [("stock", "stock", c, {}) for c in roads]
    t0 = time.time()
    with mp.Pool(max(2, mp.cpu_count() - 3)) as pool:
        out = pool.map(job, jobs, chunksize=1)
    print(f"  {len(jobs)} runs in {time.time() - t0:.0f} s")
    res = {}
    for tag, c, r in out:
        res.setdefault(tag, {})[c] = r
    st = res["stock"]
    print(f"\n{'':46} | shake / stock on        | hump          | jolt / stock on                     | worst over all roads")
    print(f"{'candidate':46} | wb50  wb30  wb20  chat | jolt  settle | pot20 sb30  sb15  drop  rock  whoop | peak bar  void cc  bump used  droop used  l/min  mount kN")
    for tag in ["stock", "v6 on the coil"] + [t for t, _ in CANDS]:
        r = res[tag]
        sm = "  ".join(f"{r[c]['rms_g'] / st[c]['rms_g']:4.2f}" for c in VS.SMALL)
        bg = "  ".join(f"{r[c]['peak_g'] / st[c]['peak_g']:4.2f}" for c in VS.BIG)
        print(f"{tag:46} | {sm} | {r['road-hump']['peak_g']:4.2f}  {r['road-hump']['settle_s']:4.2f} s | {bg} | {max(r[c]['peak_p'] for c in roads):7.0f}"
              f"  {max(max(r[c]['void_a_cc'], r[c]['void_b_cc']) for c in roads):7.1f}  {max(r[c]['max_x'] for c in roads):9.0f}  {max(-r[c]['min_x'] for c in roads):10.0f}"
              f"  {max(r[c]['peak_q_lpm'] for c in roads):5.0f}  {max(r[c]['peak_force'] for c in roads) / 1000:8.1f}")
    (VS.OUT / "nocoil_front.json").write_text(json.dumps(res, indent=1))
