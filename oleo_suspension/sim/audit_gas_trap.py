"""Audit of v7: gas caught in the ring round the rod (under the seal head), and the pull on the piston stem.
Gas is put in as a springy volume at ride pressure (linear, so it understates large swings). python audit_gas_trap.py"""
import multiprocessing as mp, numpy as np
import strut_model as M, v6_studies as VS, v7_study as V7
DR = dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=6.7)
T = {n: i for i, n in enumerate(M.TRACE_COLS)}
def job(a):
    cc, cn = a; case = VS.CASES[cn]
    sh, veh, deep, over, _ = V7.build("front", **DR)
    p, *t = M.params(sh, veh, case, VS.D["constants"], deep, **over)
    p[M.CHB] += cc*1e-6/(1.3*16.0e5)
    dt = 5e-6; tr = np.zeros((int(case["durationS"]/dt/20)+5, len(M.TRACE_COLS)))
    o = dict(zip(M.OUT_NAMES, M.run(p, *t, np.fromfile(VS.HERE/case["file"]), float(VS.D["rateHz"]), dt, case["durationS"], case["scoredFromS"], case["scoredToS"], 20, tr).tolist()))
    tr = tr[tr[:, T["pg"]] > 0]
    ring = p[M.AA]
    pull = (tr[:, T["pB"]]-tr[:, T["pA"]])*ring                      # rebound: piston pulled down the stem against its nut
    top = np.maximum(0, -tr[:, T["x"]]-p[M.DROOP])*p[M.KTOP]        # the strut's own top-out, which peak_force leaves out
    o.update(pull=pull.max(), top=top.max(), both=(np.maximum(pull, 0)+top).max(), push=-pull.min(), fmin=tr[:, T["Fstrut"]].min(), fmax=tr[:, T["Fstrut"]].max(), watts=o["heat_j"]/case["durationS"])
    return cc, cn, o
if __name__ == "__main__":
    ccs = [0, 2, 5, 10, 20]
    with mp.Pool(max(2, mp.cpu_count()-3)) as pool: R = pool.map(job, [(c, r) for c in ccs for r in VS.ROADS], chunksize=1)
    res = {}
    for c, r, o in R: res.setdefault(c, {})[r] = o
    for c in ccs:
        r = res[c]
        print(f"{c:3} cc trapped | shake "+" ".join(f"{r[k]['rms_g']:.3f}" for k in VS.SMALL)+f" | hump {r['road-hump']['peak_g']:.2f} settle {r['road-hump']['settle_s']:.2f} | jolt "+" ".join(f"{r[k]['peak_g']:.1f}" for k in VS.BIG)+f" | droop {max(-r[k]['min_x'] for k in VS.ROADS):.0f}")
    r = res[0]
    print("road: rebound pull on stem kN, top-out kN, together, compression kN, strut force min/max kN, heat W")
    for k in VS.ROADS: o = r[k]; print(f"  {k:18}", *(f"{o[q]/1000:6.1f}" for q in ("pull", "top", "both", "push", "fmin", "fmax")), f"{o['watts']:6.0f}")
