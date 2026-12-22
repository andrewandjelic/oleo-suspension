"""Version 7: can the gas go on the strut itself, with nothing on a hose? Tried in the deeper model before drawing.

    python oleo_suspension/sim/v7_study.py [sizes | tune | final | bottle | drawn | drawn2] [all]

  sizes, tune, final   the first idea: the gas inside a bigger hollow rod, the valve in the rod's mouth. These runs
                       assume the rod can hold the gas. It cannot (v7/design-notes.md), so they show only what a
                       bigger rod would do to the pressures and the ride if the gas had somewhere to go.
  bottle               where the gas can go: a rigid bottle on the strut's top stud, so all the oil passes the stud's
                       bore. Also a plunger with no recoil chamber, which is what "everything in one tube" comes to.
  drawn, drawn2        v7 as drawn: v6's rod, piston and body, a bottle on top; drawn2 has the oil way as it is drawn.

How each is put into the model (it is v6's own oil circuit, shortened):

  gas            gasVolumeRideCc; acc_max_cc huge, because a bottle above the valve cannot "run out of oil" the way
                 an accumulator's bladder bottoms out (the oil level falling below the valve is not modelled)
  oil line       the rod's bore, and with a bottle the top stud's bore too: their oil inertia, no hose swell
  valve          v6's three cartridges as one plate: a jet, a check (free return) and a sprung blow-off
  sizes          every hole scaled with the rod and the ring, as in v6_bigtube_study.resize
  coil and lift  as v6: the car's own coil, the gas lifting the same 36.6 mm (front) at a pressure set by the rod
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
import v6_bigtube_study as VB

D, CASES = VS.D, VS.CASES
ROD_BORE = {31.5: 25.4, 38.1: 19.05, 41.275: 28.6}     # the hollow rod's bore, mm: Fox 2.0 shaft 1.000 in; CRC CPOD1500X750
                                                        # chrome tube 0.750 in; Fox 2.5 shaft not published (assumed)
STUD_LEN = 0.09                                         # m of oil way through the top stud, where the gas is in a bottle above it
ROD_LEN = 0.33                                          # m of rod bore above the mouth


def build(corner, bore, rod, gas_cc, laden=False, lift=1.0, jet=1.0, relief=1.0, bleed=1.0, damp=None, friction=None, k_oil=None,
          stud=None, ret=1.0, vent=False):
    """One v7 candidate. lift scales the gas pressure (so the lift); jet, relief, bleed scale v6's settings."""
    if corner == "front":
        shock, veh, deep, over, _ = VS.v6(**dict(VS.FINAL, ret=9.0, crack=1.0, bar=VS.FINAL["bar"] * lift))
    else:
        kw = dict(VR.PICK, bar=VR.PICK["bar"] * lift)
        if laden:
            up = (VR.LADEN_KG - VR.KERB_KG) * 9.80665 / (0.1 * VR.ROD_MM2)
            kw.update(kg=VR.LADEN_KG, bar=kw["bar"] + up, lift_mm=kw["bar"] * 0.1 * VR.ROD_MM2 / VR.COIL_R)
        shock, veh, deep, over, *_ = VR.rear(**kw)
    shock, veh, deep, over, facts = VB.resize(shock, veh, deep, over, bore, rod, "same")
    idr = ROD_BORE[rod] * 1e-3
    a_in = math.pi / 4 * idr ** 2
    rod_cc = a_in * ROD_LEN * 1e6
    ap = shock["accPath"]
    shock = dict(shock, gasSpring=dict(shock["gasSpring"], gasVolumeRideCc=gas_cc),
                 accPath=dict(ap, compressionHoleMm=ap["compressionHoleMm"] * jet, blowOffBar=ap["blowOffBar"] * relief))
    if friction is not None:
        shock["frictionN"] = friction
    deep = dict(deep, line_inertance=M.RHO * ROD_LEN / a_in, hose_cc_per_bar=0.0, line_hole_mm=idr * 1e3,
                line_cc=max(10.0, rod_cc - gas_cc), acc_max_cc=1e9, groove_mm2=deep["groove_mm2"] * bleed)
    shock["accPath"]["returnHoleMm"] *= ret
    if stud:        # the gas is in a bottle on top of the strut: all the oil passes the top stud's bore, and the rod stays full of oil
        deep.update(line_hole_mm=stud, line_cc=rod_cc, line_inertance=M.RHO * (ROD_LEN / a_in + STUD_LEN / (math.pi / 4 * (stud * 1e-3) ** 2)))
    if vent:        # a plunger with no recoil chamber: the ring round the rod is open to the bore
        deep.update(groove_mm2=400.0)
    if k_oil:
        deep["k_oil"] = k_oil
    if damp is not None:
        over = dict(over, dampScale=over.get("dampScale", 1.0) * damp)
    ar = math.pi / 4 * rod ** 2
    bump_cc = ar * veh["bumpTravelMm"] / 1000.0
    p_ride = shock["gasSpring"]["pressureRideBar"]
    facts.update(gas=gas_cc, rod_cc=rod_cc, bump_cc=bump_cc, bar=p_ride,
                 rate=1.3 * (p_ride + 1.013) * 1e5 * (ar * 1e-6) ** 2 / (gas_cc * 1e-6) / 1e3,
                 full_bump_bar=((p_ride + 1.013) * (gas_cc / max(1.0, gas_cc - bump_cc)) ** 1.3 - 1.013) if gas_cc > bump_cc else float("inf"),
                 jet=shock["accPath"]["compressionHoleMm"], relief=shock["accPath"]["blowOffBar"], friction=shock["frictionN"])
    return shock, veh, deep, over, facts


def job(args):
    tag, corner, cname, kw = args
    case = CASES[cname]
    if kw is None:
        if corner == "front":
            shock, veh, deep, over, dt = D["shocks"]["stock-lr"], D["vehicle"], dict(M.DEEP), {}, 2e-5
        else:
            laden = corner == "rear laden"
            veh = dict(VR.REAR, sprungKg=VR.LADEN_KG if laden else VR.KERB_KG)
            if laden:
                sunk = (VR.LADEN_KG - VR.KERB_KG) * 9.80665 / VR.COIL_R
                veh = dict(veh, bumpTravelMm=veh["bumpTravelMm"] - sunk, droopTravelMm=veh["droopTravelMm"] + sunk)
            shock, deep, over, dt = D["shocks"]["stock-lr"], dict(M.DEEP), {}, 2e-5
    elif kw.get("v6"):
        shock, veh, deep, over, _ = VB.build("front" if corner == "front" else "rear", "2.0 as drawn", laden=corner == "rear laden")
        dt = 5e-6
    elif kw.get("remote"):      # v6's strut and hose, the valve and gas in an upright bottle: no bladder to run out of oil
        shock, veh, deep, over, _ = VB.build("front" if corner == "front" else "rear", "2.0 as drawn", laden=corner == "rear laden")
        deep = dict(deep, acc_max_cc=1e9)
        if kw.get("friction"):
            shock = dict(shock, frictionN=kw["friction"])
        dt = 5e-6
    else:
        shock, veh, deep, over, _ = build("front" if corner == "front" else "rear", laden=corner == "rear laden", **kw)
        dt = 5e-6
    p, tcv, tcf, trv, trf = M.params(shock, veh, case, D["constants"], deep, **over)
    road = np.fromfile(VS.HERE / case["file"], dtype=np.float64)
    o = M.run(p, tcv, tcf, trv, trf, road, float(D["rateHz"]), dt, case["durationS"], case["scoredFromS"], case["scoredToS"], 1, VS.EMPTY)
    return f"{corner} | {tag}", cname, dict(zip(M.OUT_NAMES, o.tolist()))


SLIM, PLUNGER, FOX25 = (46.6, 38.1), (46.6, 41.275), (58.67, 41.275)
STUDIES = {
    "sizes": [("v6 as drawn (hose + accumulator)", dict(v6=True)),
              ("v6 sizes, gas in the rod, 230 cc", dict(bore=46.6, rod=31.5, gas_cc=230.0)),
              ("slim: 1-1/2 rod in v6 tube, 230 cc", dict(bore=46.6, rod=38.1, gas_cc=230.0)),
              ("slim: 1-1/2 rod in v6 tube, 160 cc", dict(bore=46.6, rod=38.1, gas_cc=160.0)),
              ("plunger: 1-5/8 rod in v6 tube, 230 cc", dict(bore=46.6, rod=41.275, gas_cc=230.0)),
              ("Fox 2.5: 1-5/8 rod, 2.310 bore, 230 cc", dict(bore=58.67, rod=41.275, gas_cc=230.0)),
              ("Fox 2.5: 1-5/8 rod, 2.310 bore, 320 cc", dict(bore=58.67, rod=41.275, gas_cc=320.0))],
    # a 2.000 in honed tube is 2-1/4 in (57.15 mm) outside, the same as v6's body, so it passes the turret as v6 does
    "tune": [("v6 as drawn (hose + accumulator)", dict(v6=True)),
             ("A  1-1/2 rod, 2.0 bore, 165 cc", dict(bore=50.8, rod=38.1, gas_cc=165.0)),
             ("B  1-5/8 rod, 2.0 bore, 210 cc", dict(bore=50.8, rod=41.275, gas_cc=210.0)),
             ("B, seal drag 90 N (v6's figure)", dict(bore=50.8, rod=41.275, gas_cc=210.0, friction=90.0)),
             ("B, seal drag 60 N", dict(bore=50.8, rod=41.275, gas_cc=210.0, friction=60.0)),
             ("B, piston jets x 1.5", dict(bore=50.8, rod=41.275, gas_cc=210.0, bleed=1.5)),
             ("B, piston jets x 2.2", dict(bore=50.8, rod=41.275, gas_cc=210.0, bleed=2.2)),
             ("B, mouth jet x 1.25", dict(bore=50.8, rod=41.275, gas_cc=210.0, jet=1.25)),
             ("B, lift x 0.7 (26 mm)", dict(bore=50.8, rod=41.275, gas_cc=210.0, lift=0.7)),
             ("B, oil 10x springier (foam)", dict(bore=50.8, rod=41.275, gas_cc=210.0, k_oil=1.2e8)),
             ("B, jets x 1.5 + drag 90", dict(bore=50.8, rod=41.275, gas_cc=210.0, bleed=1.5, friction=90.0)),
             ("A, jets x 1.5 + drag 90", dict(bore=50.8, rod=38.1, gas_cc=165.0, bleed=1.5, friction=90.0))],
    # the pick (1-5/8 hollow rod, 2.000 bore, 210 cc of gas in the rod) on every road, with the two things not known:
    # how big the piston jets end up, and what the seals really drag (118 N = v6's assumed 90 N scaled to this rod)
    "final": [("v6 as drawn (hose + accumulator)", dict(v6=True)),
              ("v7, jets as v6, drag 118 N", dict(bore=50.8, rod=41.275, gas_cc=210.0)),
              ("v7, jets x 1.25, drag 118 N", dict(bore=50.8, rod=41.275, gas_cc=210.0, bleed=1.25)),
              ("v7, jets x 1.5, drag 118 N", dict(bore=50.8, rod=41.275, gas_cc=210.0, bleed=1.5)),
              ("v7, jets x 1.25, drag 90 N", dict(bore=50.8, rod=41.275, gas_cc=210.0, bleed=1.25, friction=90.0)),
              ("v7, jets x 1.25, drag 60 N", dict(bore=50.8, rod=41.275, gas_cc=210.0, bleed=1.25, friction=60.0))],
    # where the gas can go when the rod cannot hold it: a rigid bottle on the strut's top stud (the oil passes the stud's bore)
    "bottle": [("v6 as drawn (hose + accumulator)", dict(v6=True)),
               ("bottle on top, v6 internals, 7.5 stud", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=7.5)),
               ("bottle on top, v6 internals, 8.5 stud", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=8.5)),
               ("same, seal drag 60 N", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=8.5, friction=60.0)),
               ("bottle on top, 1-1/2 rod, 8.5 stud", dict(bore=46.6, rod=38.1, gas_cc=230.0, stud=8.5)),
               ("bottle on top, 1-1/2 rod, 12 stud", dict(bore=46.6, rod=38.1, gas_cc=230.0, stud=12.0)),
               ("bottle on top, 1-5/8 rod 2.0 bore, 8.5", dict(bore=50.8, rod=41.275, gas_cc=230.0, stud=8.5)),
               ("plunger, no recoil chamber, 1-1/2 rod", dict(bore=46.6, rod=38.1, gas_cc=230.0, damp=0.05, vent=True, ret=0.5)),
               ("plunger, no recoil, return x 0.35", dict(bore=46.6, rod=38.1, gas_cc=230.0, damp=0.05, vent=True, ret=0.35))],
    # v7 as drawn: v6's own rod, piston and body, the gas in a bottle screwed to the top stud, the valve in the bottle's base
    "drawn": [("v6 as drawn (hose + accumulator)", dict(v6=True)),
              ("v7: bottle on top, 230 cc", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=8.5)),
              ("v7 with a smaller bottle, 160 cc", dict(bore=46.6, rod=31.5, gas_cc=160.0, stud=8.5)),
              ("v7, seal drag 60 N", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=8.5, friction=60.0)),
              ("v7, seal drag 150 N", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=8.5, friction=150.0))],
    # the same with the oil way as it is drawn: v6's 7.5 mm piston stem and the 8.5 mm top stem in line pass what one
    # 6.7 mm hole does (areas add as 1/A^2); a 5.5 mm top stem is in for what a cramped stem would cost
    "drawn2": [("v6 as drawn (hose + accumulator)", dict(v6=True)),
               ("v7 as drawn (7.5 + 8.5 in line)", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=6.7)),
               ("v7, 160 cc bottle", dict(bore=46.6, rod=31.5, gas_cc=160.0, stud=6.7)),
               ("v7, seal drag 60 N", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=6.7, friction=60.0)),
               ("v7, oil 10x springier (some foam)", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=6.7, k_oil=1.2e8))],
    # tuned for small bumps, his priority (he rarely drives fast into big hits): softer low-speed damping (bigger piston
    # jets and bottle jet), less seal drag, and a firm setting of the same strut (an adjuster closing the jet) for comparison
    "comfort": [("v6 as drawn (hose + accumulator)", dict(v6=True)),
                ("v7 as drawn", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=6.7)),
                ("v7, piston jets x 1.5", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=6.7, bleed=1.5)),
                ("v7, bottle jet x 1.3", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=6.7, jet=1.3)),
                ("v7, seal drag 60 N", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=6.7, friction=60.0)),
                ("v7 comfort: jets x1.5, x1.3, drag 90", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=6.7, bleed=1.5, jet=1.3)),
                ("v7 comfort + drag 60 N", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=6.7, bleed=1.5, jet=1.3, friction=60.0)),
                ("v7 comfort, firm (bottle jet x 0.8)", dict(bore=46.6, rod=31.5, gas_cc=230.0, stud=6.7, bleed=1.5, jet=0.8))],
    # the rear as drawn in v7/oleo_rear_v7.py: v6's rear strut and hose, the bottle standing on its own
    "rear_remote": [("v6 rear as drawn (block + ball)", dict(v6=True)),
                    ("v7 rear: remote bottle", dict(remote=True)),
                    ("v7 rear, seal drag 60 N", dict(remote=True, friction=60.0))],
}


def run(cands, roads, corners=("front", "rear", "rear laden"), name=None):
    for corner in corners:
        for tag, kw in cands:
            if kw.get("v6") or kw.get("remote"):
                continue
            f = build("front" if corner == "front" else "rear", laden=corner == "rear laden", **kw)[4]
            print(f"{corner:10} {tag:42} ride {f['bar']:5.1f} bar  gas {f['gas']:4.0f} cc (rod holds {f['rod_cc']:3.0f}, bump takes {f['bump_cc']:3.0f})"
                  f"  gas rate {f['rate']:4.1f} N/mm  full bump {f['full_bump_bar']:5.0f} bar  jet {f['jet']:4.1f} mm  relief {f['relief']:3.0f} bar  drag {f['friction']:3.0f} N")
    jobs = [(t, c, r, kw) for c in corners for t, kw in cands + [("stock", None)] for r in roads]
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
        for tag in ["stock"] + [t for t, _ in cands]:
            r = res[f"{corner} | {tag}"]
            sm = "  ".join(f"{r[c]['rms_g'] / st[c]['rms_g']:4.2f}" for c in VS.SMALL)
            bg = "  ".join(f"{r[c]['peak_g'] / st[c]['peak_g']:4.2f}" for c in VS.BIG)
            print(f"{tag:46} | {sm} | {r['road-hump']['peak_g']:4.2f}  {r['road-hump']['settle_s']:4.2f} s | {bg} | {max(r[c]['peak_p'] for c in roads):7.0f}"
                  f"  {max(max(r[c]['void_a_cc'], r[c]['void_b_cc']) for c in roads):7.1f}  {max(r[c]['max_x'] for c in roads):9.0f}  {max(-r[c]['min_x'] for c in roads):10.0f}"
                  f"  {max(r[c]['peak_q_lpm'] for c in roads):5.0f}  {max(r[c]['peak_force'] for c in roads) / 1000:8.1f}")
    if name:
        (VS.OUT / f"v7_{name}.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    which = next((a for a in sys.argv[1:] if a in STUDIES), "sizes")
    run(STUDIES[which], VS.ALL_ROADS if "all" in sys.argv else VS.ROADS, name=which,
        **({"corners": ("rear", "rear laden")} if which == "rear_remote" else {"corners": ("front",)} if which == "comfort" else {}))
