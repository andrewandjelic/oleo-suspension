"""Version 6, rear corner of the 90, in the deeper model: how long the rear strut should be and what gas pressure suits it.

    python oleo_suspension/sim/v6_rear_study.py [screen | tune | load]

The rear strut is the front one turned over (body up on an eye, rod down), with the hose port in the eye cap, so the
oil still joins the bore on the piston's full side. What is different at the rear, and how it is put in the model:

  coil         the 90's rear NRC9448 / NRC9449: 225 lb/in = 39.4 N/mm (red90.ca table, reference/damper-data.md 7e)
  corner load  240 kg sprung at kerb. ASSUMED: it is what that coil carries at its fitted height of about 330 mm
               (free 389 / 376 mm, driver / passenger side: 237 / 184 kg) with a little added for what the car carries
  ride length  402 mm, eye centre to lower shoulder, at standard height on the lowered top mounts. ASSUMED, not measured
  dead length  158 mm (closed length less stroke), as drawn in v6/oleo_rear_v6.py: the front's 115, less its 4 mm cap
               flange, plus 47 from the tube's end to the eye's centre (SAE-8 port, 5 mm of metal, half the eye bush)
  lift         gas pressure x rod area / coil rate: 1.98 mm per bar
  stock shock  the same lowered mounts with a standard-length shock (348.0 / 557.5): 54 mm of bump, 155.5 of droop
"""
import json
import multiprocessing as mp
import pathlib
import sys
import time

import numpy as np

import strut_model as M
import v6_studies as VS

D, CASES, OUT = VS.D, VS.CASES, VS.OUT
ROD_MM2 = VS.ROD_MM2
COIL_R = 225 * 0.17513          # N/mm
KERB_KG, LADEN_KG = 240.0, 400.0
RIDE_STD = 402.0                # assumed
DEAD = 158.0
STOCK_CLOSED, STOCK_OPEN = 348.0, 557.5
GAS_CC = 230.0
REAR = dict(D["vehicle"], id="this-car-rear", name="This car: 90 with lowered shock mounts, rear corner", sprungKg=KERB_KG, coilRateNmm=COIL_R,
            bumpTravelMm=RIDE_STD - STOCK_CLOSED, droopTravelMm=STOCK_OPEN - RIDE_STD)
BASE = dict(VS.FINAL, ret=9.0, crack=1.0)       # the front as drawn, with the second return check


def settle(bar, extra_kg):
    """How far the corner sinks under extra load with the gas left alone (slow, so the gas keeps its temperature):
    -> (mm, gauge pressure there, gas volume there)."""
    lo, hi = 0.0, 150.0
    for _ in range(60):
        d = (lo + hi) / 2
        vol = GAS_CC - ROD_MM2 * d * 1e-3
        p = (bar + 1.0) * GAS_CC / vol - 1.0
        f = COIL_R * d + (p - bar) * 0.1 * ROD_MM2
        lo, hi = (d, hi) if f < extra_kg * 9.80665 else (lo, d)
    return d, p, vol


def rear(stroke=215.0, bar=15.0, damp=0.8, kg=KERB_KG, sunk=0.0, gas_cc=GAS_CC, line_mm=7.0, **kw):
    """One rear candidate: (shock, vehicle, deep options, overrides, lift, bump travel, droop travel)."""
    k = dict(BASE, **kw)
    lift = bar * 0.1 * ROD_MM2 / COIL_R if not sunk else 0.0
    closed, open_ = DEAD + stroke, DEAD + 2 * stroke
    ride = RIDE_STD + (kw.get("lift_mm", lift) if not sunk else kw["ride_lift"] - sunk)
    bump, droop = ride - closed, open_ - ride
    veh = dict(REAR, sprungKg=kg, bumpTravelMm=bump, droopTravelMm=droop)
    b = VS.BASE
    shock = dict(b, frictionN=k["friction"], gasSpring=dict(b["gasSpring"], pressureRideBar=bar, gasVolumeRideCc=gas_cc),
                 accPath=dict(compressionHoleMm=k["needle"], returnHoleMm=k["ret"], returnCrackBar=k["crack"], blowOffBar=k["relief"], blowOffRiseNsPerM=690))
    deep = dict(M.DEEP, layout="A", grooves="bleed", groove_mm2=k["bleed"], bleed_dir=k["bleed_dir"], line_hole_mm=line_mm, acc_max_cc=490.0,
                bore_cc=1.7055 * (bump + 16.0), ring_cc=0.9262 * (droop + 3.0), line_cc=50.0)
    return shock, veh, deep, dict(dampScale=damp), ride - RIDE_STD, bump, droop


def job(args):
    tag, kind, cname, kw = args
    case = CASES[cname]
    if kind == "stock":
        shock, veh, deep, over, dt = D["shocks"]["stock-lr"], dict(REAR, sprungKg=kw.get("kg", KERB_KG)), dict(M.DEEP), {}, 2e-5
        if kw.get("sunk"):
            veh = dict(veh, bumpTravelMm=veh["bumpTravelMm"] - kw["sunk"], droopTravelMm=veh["droopTravelMm"] + kw["sunk"])
    else:
        shock, veh, deep, over, *_ = rear(**kw)
        dt = 5e-6
    p, tcv, tcf, trv, trf = M.params(shock, veh, case, D["constants"], deep, **over)
    road = np.fromfile(VS.HERE / case["file"], dtype=np.float64)
    o = M.run(p, tcv, tcf, trv, trf, road, float(D["rateHz"]), dt, case["durationS"], case["scoredFromS"], case["scoredToS"], 1, VS.EMPTY)
    return tag, cname, dict(zip(M.OUT_NAMES, o.tolist()))


def run(cands, roads=VS.ROADS, stocks=(("stock", {}),)):
    jobs = [(tag, "v6", c, kw) for tag, kw in cands for c in roads] + [(tag, "stock", c, kw) for tag, kw in stocks for c in roads]
    t0 = time.time()
    with mp.Pool(max(2, mp.cpu_count() - 3)) as pool:
        out = pool.map(job, jobs, chunksize=1)
    print(f"  {len(jobs)} runs in {time.time() - t0:.0f} s")
    res = {}
    for tag, c, r in out:
        res.setdefault(tag, {})[c] = r
    return res


def table(res, cands, roads=VS.ROADS, stock="stock"):
    st = res[stock]
    print(f"\n{'':46} | travel      | shake / stock on        | hump          | jolt / stock on                     | worst over all roads")
    print(f"{'candidate':46} | bump droop  | wb50  wb30  wb20  chat | jolt  settle | pot20 sb30  sb15  drop  rock  whoop | peak bar  void cc  bump used  droop used  mount kN")
    rows = [(stock, None)] + list(cands)
    for tag, kw in rows:
        r = res[tag]
        sm = "  ".join(f"{r[c]['rms_g'] / st[c]['rms_g']:4.2f}" for c in VS.SMALL)
        bg = "  ".join(f"{r[c]['peak_g'] / st[c]['peak_g']:4.2f}" for c in VS.BIG)
        pk = max(r[c]["peak_p"] for c in roads)
        vd = max(max(r[c]["void_a_cc"], r[c]["void_b_cc"]) for c in roads)
        bu, dr = max(r[c]["max_x"] for c in roads), max(-r[c]["min_x"] for c in roads)
        mt = max(r[c]["peak_force"] for c in roads) / 1e3
        tr = "  54   156 " if kw is None else "{5:4.0f}  {6:4.0f} ".format(*rear(**kw))
        print(f"{tag:46} | {tr} | {sm} | {r['road-hump']['peak_g']:4.2f}  {r['road-hump']['settle_s']:4.2f} s | {bg} | {pk:7.0f}  {vd:7.1f}  {bu:8.0f}  {dr:9.0f}  {mt:7.1f}")


def study_screen():
    """Stroke (which sets the closed length) against gas pressure (which sets the lift), at kerb weight."""
    cands = [(f"stroke {s:.0f}, {bar:.1f} bar", dict(stroke=s, bar=bar)) for s in (215.0, 200.0, 190.0) for bar in (15.0, 18.5, 22.0)]
    res = run(cands)
    (OUT / "v6_rear_screen.json").write_text(json.dumps(res, indent=1))
    table(res, cands)


# 200 mm of stroke: closed 358, open 558, against 348.0 / 557.5 for the Bilstein that is on the car. 18.5 bar: the same 37 mm of
# lift as the front has at 15 bar. Port and hose one size up on the front's (SAE-8, 1/2 in hose: like a 9 mm hole).
PICK = dict(stroke=200.0, bar=18.5, line_mm=9.0)


def study_tune():
    """Round the chosen stroke and pressure: damping for the lighter corner, the hose port's size, jets, seal drag."""
    def c(tag, **kw):
        return tag, dict(PICK, **kw)
    cands = [c("as chosen (shims at 80 %)"), c("shims as the front (100 %)", damp=1.0), c("shims at 65 %", damp=0.65),
             c("port and hose as the front (like 7 mm)", line_mm=7.0), c("three jets", bleed=7.45), c("one jet", bleed=2.48),
             c("seal drag 60 N", friction=60.0), c("seal drag 150 N", friction=150.0), c("relief at 60 bar", relief=60.0),
             c("gas 300 cc", gas_cc=300.0)]
    res = run(cands, VS.ALL_ROADS)
    (OUT / "v6_rear_tune.json").write_text(json.dumps(res, indent=1))
    table(res, cands, VS.ALL_ROADS)
    tag, st = cands[0][0], res["stock"]
    print(f"\n{tag}: every road (stock in brackets)")
    for road in VS.ALL_ROADS:
        r, q = res[tag][road], st[road]
        print(f"  {road:18} shake {r['rms_g']:.3f} ({q['rms_g']:.3f})  jolt {r['peak_g']:5.2f} ({q['peak_g']:5.2f})  peak {r['peak_p']:4.0f} bar  "
              f"void {max(r['void_a_cc'], r['void_b_cc']):5.1f} cc  bump {r['max_x']:5.1f} droop {-r['min_x']:5.1f}  flow {r['peak_q_lpm']:4.0f} l/min  "
              f"mount {r['peak_force'] / 1e3:4.1f} kN ({q['peak_force'] / 1e3:4.1f})  settle {r['settle_s']:.2f} ({q['settle_s']:.2f}) s")


def study_load():
    """160 kg more on the corner (the 90's rear axle limit is 1,380 kg, about 575 kg sprung a corner): left as it
    sinks, or pumped back up to height."""
    bar, extra = PICK["bar"], LADEN_KG - KERB_KG
    lift = bar * 0.1 * ROD_MM2 / COIL_R
    d, p, vol = settle(bar, extra)
    up = extra * 9.80665 / (0.1 * ROD_MM2)
    d_stock = extra * 9.80665 / COIL_R
    print(f"\n{extra:.0f} kg more on the corner: the stock corner sinks {d_stock:.1f} mm; the strut's corner sinks {d:.1f} mm (gas {bar:.1f} -> {p:.1f} bar, {vol:.0f} cc);"
          f" pumped up by {up:.1f} bar to {bar + up:.1f} bar it stands at its kerb height again")
    cands = [("kerb weight", dict(PICK)),
             ("laden, gas left alone", dict(PICK, kg=LADEN_KG, bar=p, gas_cc=vol, sunk=d, ride_lift=lift, damp=0.8)),
             ("laden, pumped back up to height", dict(PICK, kg=LADEN_KG, bar=bar + up, lift_mm=lift)),
             ("laden, pumped up, shims as the front", dict(PICK, kg=LADEN_KG, bar=bar + up, lift_mm=lift, damp=1.0)),
             ("laden, pumped up, relief at 60 bar", dict(PICK, kg=LADEN_KG, bar=bar + up, lift_mm=lift, relief=60.0)),
             ("laden, pumped up, port as the front (7 mm)", dict(PICK, kg=LADEN_KG, bar=bar + up, lift_mm=lift, line_mm=7.0))]
    res = run(cands, VS.ALL_ROADS, stocks=(("stock", {}), ("stock laden", dict(kg=LADEN_KG, sunk=d_stock))))
    (OUT / "v6_rear_load.json").write_text(json.dumps(res, indent=1))
    table(res, cands[:1], VS.ALL_ROADS)
    table(res, cands[1:], VS.ALL_ROADS, stock="stock laden")


STUDIES = dict(screen=study_screen, tune=study_tune, load=study_load)

if __name__ == "__main__":
    for name in (sys.argv[1:] or ["screen"]):
        print(f"\n===== {name}")
        STUDIES[name]()
