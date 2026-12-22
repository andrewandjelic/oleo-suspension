"""Version 8 in the deeper model: v7 with a Fox 2.0 piston and shims as the valve in the bottle's floor, and a
floating piston between oil and gas.   python oleo_suspension/sim/v8_study.py [tune | pick | rear] [all]

  base valve     bleed holes always open (area, mm2), plus shims that open at p_open bar and then need `slope` bar more
                 for every 100 l/min through them. A straight line; a real stack bends a little from it.
  return         the piston's three rebound ports (4.5 mm, 47.7 mm2 = one 7.8 mm hole) behind one light shim
  floating piston  its O-ring drag, times rod area / bore area (0.17), added to the rod seals' drag: about 10 N"""
import json, math, multiprocessing as mp, sys
import numpy as np
import strut_model as M, v6_studies as VS, v7_study as V7, v6_rear_study as VR, v6_bigtube_study as VB
AR = math.pi/4*31.5e-3**2
def valve(shock, bleed, p_open, slope, ret=7.8, extra=10.0, drag=None):
    rise = slope*1e5/(100/60000)*AR*AR
    ap = dict(shock["accPath"], compressionHoleMm=math.sqrt(4*bleed/math.pi), blowOffBar=p_open, blowOffRiseNsPerM=rise,
              returnHoleMm=ret, returnCrackBar=1.0)
    return dict(shock, accPath=ap, frictionN=(drag or shock["frictionN"])+extra)
def build(corner, piston_jets=1.0, **kw):
    if corner == "front":
        sh, veh, deep, over, _ = V7.build("front", bore=46.6, rod=31.5, gas_cc=230.0, stud=6.7, bleed=piston_jets)
    else:
        sh, veh, deep, over, _ = VB.build("rear", "2.0 as drawn", laden=corner == "rear laden")
        deep = dict(deep, acc_max_cc=1e9, groove_mm2=deep["groove_mm2"]*piston_jets)
    return valve(sh, **kw), veh, deep, over
def job(a):
    corner, tag, cn, kw = a; case = VS.CASES[cn]
    if kw in ("stock-lr", "bilstein-b6-4600"):
        dt, sh, deep, over = 2e-5, VS.D["shocks"][kw], dict(M.DEEP), {}
        veh = VS.D["vehicle"] if corner == "front" else dict(VR.REAR, sprungKg=VR.KERB_KG)
    elif kw == "v7":
        dt = 5e-6; sh, veh, deep, over, _ = V7.build("front", bore=46.6, rod=31.5, gas_cc=230.0, stud=6.7)
    else:
        dt = 5e-6; sh, veh, deep, over = build(corner, **kw)
    p, *t = M.params(sh, veh, case, VS.D["constants"], deep, **over)
    o = M.run(p, *t, np.fromfile(VS.HERE/case["file"]), float(VS.D["rateHz"]), dt, case["durationS"], case["scoredFromS"], case["scoredToS"], 1, VS.EMPTY)
    return corner, tag, cn, dict(zip(M.OUT_NAMES, o.tolist()))
def run(cands, roads, corners=("front",), name=None):
    with mp.Pool(max(2, mp.cpu_count()-3)) as pool:
        R = pool.map(job, [(k, t, r, kw) for k in corners for t, kw in cands for r in roads], chunksize=1)
    res = {}
    for k, t, c, o in R: res.setdefault(k, {}).setdefault(t, {})[c] = o
    for k in corners:
        print(f"\n{k:34}| shake g wb50 wb30 wb20 chat    | hump settle | jolt g pot50 pot20 sb30 sb15 drop rock whoop | bar  void mountkN l/min")
        for t, _ in cands:
            r = res[k][t]
            print(f"{t:34}| "+" ".join(f"{r[c]['rms_g']:.3f}" for c in VS.SMALL)+f" | {r['road-hump']['peak_g']:.2f} {r['road-hump']['settle_s']:.2f} | "
                  +" ".join(f"{r[c]['peak_g']:4.1f}" for c in ["pothole"]+VS.BIG)+f" | {max(r[c]['peak_p'] for c in roads):4.0f} {max(max(r[c]['void_a_cc'], r[c]['void_b_cc']) for c in roads):5.1f} "
                  f"{max(r[c]['peak_force'] for c in roads)/1000:5.1f} {max(r[c]['peak_q_lpm'] for c in roads):4.0f}")
    if name: (VS.OUT/f"v8_{name}.json").write_text(json.dumps(res, indent=1))
    return res
REF = [("stock LR shock", "stock-lr"), ("Bilstein B6", "bilstein-b6-4600"), ("v7 as drawn", "v7")]
def c(bleed, p_open, slope, pj=1.0, **k): return dict(bleed=float(bleed), p_open=float(p_open), slope=float(slope), piston_jets=pj, **k)
TUNE = REF[1:] + [(f"bleed {b}, opens {o}, +{q}/100; pj {j}", c(b, o, q, j)) for b, o, q, j in
        ((20, 30, 50, 1.0), (20, 30, 50, 1.5), (30, 30, 50, 1.0), (30, 30, 50, 1.5), (30, 50, 50, 1.5), (30, 50, 100, 1.5), (40, 30, 50, 1.5), (30, 50, 100, 1.25))]
PICK = c(30, 5, 80, 1.5)            # shims with no preload, as Fox stacks them
SENS = [("pick: bleed 30, opens 5, +80/100", PICK), ("  shims 40 % softer", dict(PICK, slope=48.)), ("  shims 40 % stiffer", dict(PICK, slope=112.)),
        ("  shims stuck shut (bleed only)", dict(PICK, slope=1e6)), ("  jets as v6 (2, not 3)", dict(PICK, piston_jets=1.0)),
        ("  rod seals 60 N", dict(PICK, drag=60.)), ("  rod seals 150 N", dict(PICK, drag=150.)), ("  bottle piston drag 30 N", dict(PICK, extra=30.))]
REAR = [("stock LR shock", "stock-lr"), ("Bilstein B6", "bilstein-b6-4600"), ("pick", PICK), ("  shims 40 % stiffer", dict(PICK, slope=112.))]
FIRM = [("stock LR shock", "stock-lr")] + [(f"bleed {b}, opens 5, +{q}/100; pj {j}", c(b, 5, q, j)) for b, q, j in
        ((20, 150, 1.5), (20, 300, 1.5), (15, 200, 1.5), (15, 200, 1.0), (12, 200, 1.5), (12, 300, 1.5))]
FRONT2 = [(f"bleed {b}, opens 5, +{q}/100; pj {j}", c(b, 5, q, j)) for b, q, j in ((30, 150, 1.5), (25, 150, 1.5), (25, 200, 1.5), (20, 200, 1.5))]
if __name__ == "__main__":
    if "void" in sys.argv:                                # what opens the void under the front piston
        run([("front as drawn", c(25, 5, 160, 1.5)), ("  return ports 6 mm, not 4.5", c(25, 5, 160, 1.5, ret=10.4)), ("  two jets, not three", c(25, 5, 160, 1.0)),
             ("  rod seals 60 N", c(25, 5, 160, 1.5, drag=60.))], VS.ROADS, name="void"); sys.exit()
    if "load" in sys.argv:                                # the rear's worst roads, empty and loaded
        L = [(f"bleed {b}, opens 5, +{q}/100", c(b, 5, q, 1.5)) for b, q in ((20, 160), (20, 95), (25, 95), (25, 70), (30, 95))]
        run(L, VS.ROADS+["whoops@30", "rock-step@20"], ("rear", "rear laden"), name="load"); sys.exit()
    if "firm" in sys.argv: run(FIRM, VS.ROADS, ("rear",), name="firm")
    if "front2" in sys.argv: run(FRONT2, VS.ROADS, name="front2")
    if "firm" in sys.argv or "front2" in sys.argv: sys.exit()
    w = next((x for x in ("tune", "sens", "rear", "all") if x in sys.argv), "tune")
    if w == "tune": run(TUNE, VS.ROADS, name="tune")
    if w == "sens": run(SENS, VS.ROADS, name="sens")
    if w == "rear":
        run(REAR, VS.ROADS, ("rear",), name="rear"); run(REAR[2:], VS.ROADS, ("rear laden",), name="rear_laden")
    if w == "all":                                        # the pick on every road and speed the bench has
        # as drawn: 5 x 0.015 in shims (about +160 bar per 100 l/min, v8_shims.py); bolt bled 5.6 mm front, 5.0 mm rear
        for k, b in (("front", 25), ("rear", 20), ("rear laden", 20)):
            run([("v8", c(b, 5, 160, 1.5))], VS.ALL_ROADS, (k,), name="all_"+k.replace(" ", "_"))
