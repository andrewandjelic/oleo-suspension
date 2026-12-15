"""Version 6 with a bigger body and rod, front and rear, in the deeper model.

    python oleo_suspension/sim/v6_bigtube_study.py

v6 as drawn is a Fox 2.0 size: 46.6 mm bore, 31.5 mm rod. The candidates keep everything the car feels the same
(the coil, the lift, the travel, the shim stack's force) and change only the sizes inside:

  bore only      a bigger piston on the same rod: the gas side is untouched
  bore and rod   the rod is the gas spring, so a thicker rod lifts the same 36.6 mm at a lower pressure
  valves         every hole scaled so the same rod speed gives the same force (hole diameter ~ rod area ^ 3/4,
                 piston jets ~ ring area ^ 3/2), relief and check pressures scaled to the same force,
                 the line's oil inertia and hose swell scaled with its bore
  gas volume     "scaled" keeps the gas spring's rate (so a bigger accumulator); "same" keeps v6's 230 cc
"""
import json
import math
import multiprocessing as mp
import sys
import time

import numpy as np

import strut_model as M
import v6_studies as VS
import v6_rear_study as VR

D, CASES = VS.D, VS.CASES
BORE0, ROD0 = 46.6, 31.5
SIZES = {  # name: (bore mm, rod mm). Fox's steel 2.5 body is 2.310 in bore; its 2.5 air shock shaft is 1.625 in
    "2.0 as drawn": (BORE0, ROD0),
    "2.5 bore, same rod": (58.67, ROD0),
    "2.5 bore, 1-5/8 rod": (58.67, 41.275),
    "2.5 bore, 1-1/2 rod": (58.67, 38.1),
    # the rod sweep: each rod in the nearest bore a catalogue tube or Fox body has
    "rod 1-1/2 in 2.250": (57.15, 38.1),
    "rod 1-5/8 in 2.310": (58.67, 41.275),
    "rod 1-3/4 in 2.500": (63.5, 44.45),
    "rod 2 in 2.750": (69.85, 50.8),
    "rod 2 in 3.000": (76.2, 50.8),
}
RODS = [("2.0 as drawn", dict(size="2.0 as drawn"))] + [(k, dict(size=k, gas="same")) for k in
        ("rod 1-1/2 in 2.250", "rod 1-5/8 in 2.310", "rod 1-3/4 in 2.500", "rod 2 in 2.750", "rod 2 in 3.000")]


def resize(shock, veh, deep, over, bore, rod, gas="scaled"):
    """The same strut with another bore and rod. -> shock, veh, deep, over, facts"""
    ar0, ab0 = math.pi / 4 * ROD0 ** 2, math.pi / 4 * BORE0 ** 2
    ar, ab = math.pi / 4 * rod ** 2, math.pi / 4 * bore ** 2
    a, ann = ar / ar0, (ab - ar) / (ab0 - ar0)
    gs, ap = shock["gasSpring"], shock["accPath"]
    bar = gs["pressureRideBar"] / a
    v0 = gs["gasVolumeRideCc"]
    vol = v0 * a * a * (bar + 1.013) / (gs["pressureRideBar"] + 1.013) if gas == "scaled" else v0
    s = a ** 0.75
    shock = dict(shock, pistonDiameterMm=bore, rodDiameterMm=rod, frictionN=shock["frictionN"] * rod / ROD0,
                 gasSpring=dict(gs, rodDiameterMm=rod, pressureRideBar=bar, gasVolumeRideCc=vol),
                 accPath=dict(ap, compressionHoleMm=ap["compressionHoleMm"] * s, returnHoleMm=ap["returnHoleMm"] * s,
                              returnCrackBar=None if ap.get("returnCrackBar") is None else ap["returnCrackBar"] / a,
                              blowOffBar=ap["blowOffBar"] / a))
    droop_cc = vol + ar * veh["droopTravelMm"] / 1000.0
    deep = dict(deep, groove_mm2=deep["groove_mm2"] * ann ** 1.5, line_hole_mm=deep["line_hole_mm"] * s,
                bore_cc=deep["bore_cc"] * ab / ab0, ring_cc=deep["ring_cc"] * ann, line_cc=deep["line_cc"] * a,
                line_inertance=deep["line_inertance"] * a ** -1.5, hose_cc_per_bar=deep["hose_cc_per_bar"] * a ** 1.5,
                acc_max_cc=max(deep["acc_max_cc"], 740.0 if droop_cc > 470.0 else 0.0))
    facts = dict(bar=bar, gas=vol, droop_cc=droop_cc, needle=ap["compressionHoleMm"] * s, line=deep["line_hole_mm"], relief=ap["blowOffBar"] / a,
                 friction=shock["frictionN"])
    return shock, veh, deep, over, facts


def build(corner, size, gas="scaled", laden=False):
    bore, rod = SIZES[size]
    if corner == "front":
        shock, veh, deep, over, _ = VS.v6(**dict(VS.FINAL, ret=9.0, crack=1.0))      # as drawn: with the CNCC's return check
    else:
        kw = dict(VR.PICK)
        if laden:
            up = (VR.LADEN_KG - VR.KERB_KG) * 9.80665 / (0.1 * VR.ROD_MM2)
            kw.update(kg=VR.LADEN_KG, bar=VR.PICK["bar"] + up, lift_mm=VR.PICK["bar"] * 0.1 * VR.ROD_MM2 / VR.COIL_R)
        shock, veh, deep, over, *_ = VR.rear(**kw)
    return resize(shock, veh, deep, over, bore, rod, gas)


def job(args):
    tag, corner, cname, kw = args
    case = CASES[cname]
    if kw is None:                                              # the stock shock on that corner
        if corner == "front":
            shock, veh, deep, over, dt = D["shocks"]["stock-lr"], D["vehicle"], dict(M.DEEP), {}, 2e-5
        else:
            laden = corner == "rear laden"
            veh = dict(VR.REAR, sprungKg=VR.LADEN_KG if laden else VR.KERB_KG)
            if laden:
                sunk = (VR.LADEN_KG - VR.KERB_KG) * 9.80665 / VR.COIL_R
                veh = dict(veh, bumpTravelMm=veh["bumpTravelMm"] - sunk, droopTravelMm=veh["droopTravelMm"] + sunk)
            shock, deep, over, dt = D["shocks"]["stock-lr"], dict(M.DEEP), {}, 2e-5
    else:
        shock, veh, deep, over, _ = build("front" if corner == "front" else "rear", laden=corner == "rear laden", **kw)
        dt = 5e-6
    p, tcv, tcf, trv, trf = M.params(shock, veh, case, D["constants"], deep, **over)
    road = np.fromfile(VS.HERE / case["file"], dtype=np.float64)
    o = M.run(p, tcv, tcf, trv, trf, road, float(D["rateHz"]), dt, case["durationS"], case["scoredFromS"], case["scoredToS"], 1, VS.EMPTY)
    return f"{corner} | {tag}", cname, dict(zip(M.OUT_NAMES, o.tolist()))


CANDS = [("2.0 as drawn", dict(size="2.0 as drawn")),
         ("2.5 bore, same rod", dict(size="2.5 bore, same rod")),
         ("2.5 bore, 1-5/8 rod, gas scaled", dict(size="2.5 bore, 1-5/8 rod")),
         ("2.5 bore, 1-5/8 rod, v6's 230 cc of gas", dict(size="2.5 bore, 1-5/8 rod", gas="same")),
         ("2.5 bore, 1-1/2 rod, gas scaled", dict(size="2.5 bore, 1-1/2 rod"))]

if __name__ == "__main__":
    if "rods" in sys.argv:      # thicker rods, all on v6's 230 cc of gas (the 0.5 l ball)
        CANDS[:] = RODS
    roads = VS.ALL_ROADS if "all" in sys.argv else VS.ROADS
    corners = ["front", "rear", "rear laden"]
    for corner in corners:
        for tag, kw in CANDS:
            f = build("front" if corner == "front" else "rear", laden=corner == "rear laden", **kw)[4]
            print(f"{corner:10} {tag:40} ride {f['bar']:5.1f} bar  gas {f['gas']:4.0f} cc ({f['droop_cc']:4.0f} at full droop)  needle like {f['needle']:4.1f} mm"
                  f"  line {f['line']:4.1f} mm  relief {f['relief']:4.0f} bar  seal drag {f['friction']:4.0f} N")
    jobs = [(t, c, r, kw) for c in corners for t, kw in CANDS + [("stock", None)] for r in roads]
    t0 = time.time()
    with mp.Pool(max(2, mp.cpu_count() - 3)) as pool:
        out = pool.map(job, jobs, chunksize=1)
    print(f"  {len(jobs)} runs in {time.time() - t0:.0f} s")
    res = {}
    for tag, c, r in out:
        res.setdefault(tag, {})[c] = r
    for corner in corners:
        st = res[f"{corner} | stock"]
        print(f"\n{corner:46} | shake / stock on        | hump          | jolt / stock on                     | worst over all roads")
        print(f"{'candidate':46} | wb50  wb30  wb20  chat | jolt  settle | pot20 sb30  sb15  drop  rock  whoop | peak bar  void cc  bump used  droop used  l/min  mount kN")
        for tag in ["stock"] + [t for t, _ in CANDS]:
            r = res[f"{corner} | {tag}"]
            sm = "  ".join(f"{r[c]['rms_g'] / st[c]['rms_g']:4.2f}" for c in VS.SMALL)
            bg = "  ".join(f"{r[c]['peak_g'] / st[c]['peak_g']:4.2f}" for c in VS.BIG)
            print(f"{tag:46} | {sm} | {r['road-hump']['peak_g']:4.2f}  {r['road-hump']['settle_s']:4.2f} s | {bg} | {max(r[c]['peak_p'] for c in roads):7.0f}"
                  f"  {max(max(r[c]['void_a_cc'], r[c]['void_b_cc']) for c in roads):7.1f}  {max(r[c]['max_x'] for c in roads):9.0f}  {max(-r[c]['min_x'] for c in roads):10.0f}"
                  f"  {max(r[c]['peak_q_lpm'] for c in roads):5.0f}  {max(r[c]['peak_force'] for c in roads) / 1000:8.1f}")
    (VS.OUT / ("v6_bigtube_rods.json" if "rods" in sys.argv else "v6_bigtube.json")).write_text(json.dumps(res, indent=1))
