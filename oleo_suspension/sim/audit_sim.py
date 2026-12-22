"""Audit of v7 (22 December 2026): is the comparison fair? Front corner, deeper model. python audit_sim.py
 - the car wears Bilstein B6s, not the stock Land Rover shock every ratio has been quoted against
 - v6/v7 sit 36.6 mm higher; the same lift from a longer coil, with an ordinary shock, is the honest comparison
 - time step halved, to see the figures are settled"""
import json, multiprocessing as mp
import numpy as np
import strut_model as M, v6_studies as VS, v7_study as V7
D, CASES = VS.D, VS.CASES
LIFT = 36.6
DR = dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=6.7)
C = {"stock LR shock": ("stock-lr", 0, {}), "stock LR shock + 37 mm lift coil": ("stock-lr", LIFT, {}),
     "Bilstein B6": ("bilstein-b6-4600", 0, {}), "Bilstein B6 + 37 mm lift coil": ("bilstein-b6-4600", LIFT, {}),
     "v7 as drawn": DR, "v7 as drawn, half time step": dict(DR, _dt=2.5e-6), "v7 comfort (jets), drag 90": dict(DR, bleed=1.5, jet=1.3),
     "v7 comfort (jets), drag 60": dict(DR, bleed=1.5, jet=1.3, friction=60.0), "v7 comfort (jets), drag 150": dict(DR, bleed=1.5, jet=1.3, friction=150.0)}
VEH = {"as used (110 figures: 433 kg, 32 N/mm)": {}, "lighter 90 guess (400 kg, 27 N/mm)": dict(sprungKg=400, coilRateNmm=27)}
def job(a):
    vn, tag, cn = a; c = C[tag]; case = CASES[cn]; ov = VEH[vn]
    if isinstance(c, tuple):
        sh, veh, deep, over, dt = D["shocks"][c[0]], dict(D["vehicle"], **ov), dict(M.DEEP), {}, 2e-5
        veh["bumpTravelMm"] += c[1]; veh["droopTravelMm"] -= c[1]
    else:
        kw = dict(c); dt = kw.pop("_dt", 5e-6)
        sh, veh, deep, over, _ = V7.build("front", **kw)
        if ov:
            lift2 = 15.0*0.1*779.3/ov["coilRateNmm"]; veh = dict(veh, **ov)
            veh["bumpTravelMm"] += lift2-LIFT; veh["droopTravelMm"] -= lift2-LIFT
    p, *t = M.params(sh, veh, case, D["constants"], deep, **over)
    o = M.run(p, *t, np.fromfile(VS.HERE/case["file"]), float(D["rateHz"]), dt, case["durationS"], case["scoredFromS"], case["scoredToS"], 1, VS.EMPTY)
    return vn, tag, cn, dict(zip(M.OUT_NAMES, o.tolist()))
if __name__ == "__main__":
    jobs = [(v, t, c) for v in VEH for t in C for c in VS.ROADS]
    with mp.Pool(max(2, mp.cpu_count()-3)) as pool: R = pool.map(job, jobs, chunksize=1)
    res = {}
    for v, t, c, r in R: res.setdefault(v, {}).setdefault(t, {})[c] = r
    for v in res:
        print("\n"+v); print(f"{'':36}| shake g: wb50  wb30  wb20  chat  | hump g settle | jolt g: pot50 pot20 sb30 sb15 drop rock whoop | bump used")
        for t, r in res[v].items():
            print(f"{t:36}| "+"  ".join(f"{r[c]['rms_g']:.3f}" for c in VS.SMALL)+f" | {r['road-hump']['peak_g']:.2f} {r['road-hump']['settle_s']:.2f} | "
                  +"  ".join(f"{r[c]['peak_g']:.1f}" for c in ["pothole"]+VS.BIG)+f" | {max(r[c]['max_x'] for c in VS.ROADS):.0f}")
    (VS.OUT/"audit_v7.json").write_text(json.dumps(res, indent=1))
