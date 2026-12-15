"""Runs the deeper strut model (strut_model.py) and writes sim/results/*.json.

    python oleo_suspension/sim/run_studies.py [study ...]      studies: roads ablation settings friction montecarlo traces

Every run is one corner of the car over one of the bench's roads (sim/cases.json, written by export_roads.mjs).
"""
import json
import math
import multiprocessing as mp
import pathlib
import sys
import time

import numpy as np

import strut_model as M

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "results"
D = json.loads((HERE / "cases.json").read_text())
CASES = {c["name"]: c for c in D["cases"]}
STRUTS = ("diy-oleo-tuned", "diy-oleo-pro")
LABEL = {"stock-lr": "stock", "fox-20-rr": "Fox 2.0", "bilstein-b6-4600": "Bilstein B6", "diy-oleo-tuned": "Basic", "diy-oleo-pro": "Pro"}
_ROADS = {}
EMPTY = np.zeros((0, len(M.TRACE_COLS)))


def road_of(case):
    if case["name"] not in _ROADS:
        _ROADS[case["name"]] = np.fromfile(HERE / case["file"], dtype=np.float64)
    return _ROADS[case["name"]]


def job(args):
    """One run. args = (tag, shock id, case name, deep settings, overrides)."""
    tag, sid, cname, deep, over = args
    case = CASES[cname]
    shock = D["shocks"][sid]
    if "table" in over:                                  # a changed damping curve
        shock = dict(shock, **over["table"])
    p, tcv, tcf, trv, trf = M.params(shock, D["vehicle"], case, D["constants"], deep, **over)
    if "midFactor" in over and p[M.PSMID] > 0:
        p[M.PSMIDF] = over["midFactor"]
    dt = over.get("dt", 1e-5 if sid in STRUTS else 2e-5)
    o = M.run(p, tcv, tcf, trv, trf, road_of(case), float(D["rateHz"]), dt, case["durationS"], case["scoredFromS"], case["scoredToS"], 1, EMPTY)
    return tag, sid, cname, o.tolist()


def trace(sid, cname, deep=M.DEEP, every=20, **over):
    case = CASES[cname]
    p, tcv, tcf, trv, trf = M.params(D["shocks"][sid], D["vehicle"], case, D["constants"], deep, **over)
    dt = 1e-5 if sid in STRUTS else 2e-5
    n = int(round(case["durationS"] / dt)) // every + 2
    tr = np.zeros((n, len(M.TRACE_COLS)))
    o = M.run(p, tcv, tcf, trv, trf, road_of(case), float(D["rateHz"]), dt, case["durationS"], case["scoredFromS"], case["scoredToS"], every, tr)
    return o, tr[: int(round(case["durationS"] / dt)) // every + 1]


def pool_map(jobs):
    t0 = time.time()
    with mp.Pool(max(2, mp.cpu_count() - 3)) as pool:
        res = pool.map(job, jobs, chunksize=1)
    print(f"  {len(jobs)} runs in {time.time() - t0:.0f} s")
    return res


def as_dict(o):
    return dict(zip(M.OUT_NAMES, o))


def save(name, obj):
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(obj, indent=1))


# ---------------------------------------------------------------------------------------------------------------------
def study_roads():
    """Every road, every shock, with all the added physics on; beside the bench's own figure."""
    names = list(CASES)
    jobs = [("deep", sid, c, M.DEEP, {}) for c in names for sid in D["shocks"]]
    res = {}
    for tag, sid, c, o in pool_map(jobs):
        res.setdefault(c, {})[sid] = as_dict(o)
    save("roads", {"deep": res, "bench": {c: CASES[c]["bench"] for c in names}})
    print(f"\n{'road':18}" + "".join(f"{LABEL[s]:>22}" for s in D["shocks"]))
    print(f"{'body rms g':18}" + "".join(f"{'bench -> deep':>22}" for _ in D["shocks"]))
    for c in names:
        print(f"{c:18}" + "".join(f"{CASES[c]['bench'][s]['rmsAccG']:>12.3f} -> {res[c][s]['rms_g']:.3f}" for s in D["shocks"]))
    print(f"\n{'hardest jolt, g':18}")
    for c in names:
        print(f"{c:18}" + "".join(f"{CASES[c]['bench'][s]['peakAccG']:>12.2f} -> {res[c][s]['peak_g']:.2f} " for s in D["shocks"]))
    print("\nstruts: peak oil pressure (bench -> deep), lowest pressure under the piston, largest void, time with a void, accumulator empty")
    for c in names:
        for s in STRUTS:
            r = res[c][s]
            print(f"{c:18}{LABEL[s]:7}{CASES[c]['bench'][s]['peakPressureBar']:6.0f} -> {r['peak_p']:4.0f} bar   min A {r['min_pa']:5.1f}  min B {r['min_pb']:5.1f} bar   "
                  f"void A {r['void_a_cc']:5.1f} cc {r['cav_a_s'] * 1e3:5.0f} ms   void B {r['void_b_cc']:5.1f} cc {r['cav_b_s'] * 1e3:5.0f} ms   empty {r['acc_empty_s'] * 1e3:4.0f} ms   "
                  f"peak flow {r['peak_q_lpm']:4.0f} l/min  ball {r['max_vf_cc']:.1f} cc  bush {r['peak_bush_mm']:.1f} mm")


ABL = [
    ("bench physics", {}),
    ("+ relief valve beside the needle", dict(relief_alone=False)),
    ("+ oil and hose give", dict(k_oil=M.DEEP["k_oil"], hose_cc_per_bar=M.DEEP["hose_cc_per_bar"])),
    ("+ oil's inertia in the line", dict(line_inertance=M.DEEP["line_inertance"])),
    ("+ voids allowed, real gas", dict(p_vapour=M.DEEP["p_vapour"], p_atm=M.DEEP["p_atm"], gas_thermal=True, acc_max_cc=M.DEEP["acc_max_cc"])),
    ("+ seal that sticks, grows with pressure", dict(lugre=True, friction_per_bar=M.DEEP["friction_per_bar"])),
    ("+ rubber bushes", dict(bush=True, lugre=True)),
    ("+ leak past the ball", dict(ball_leak_mm2=M.DEEP["ball_leak_mm2"])),
]
KEY = ["washboard-50-35", "washboard-30-26", "chatter-50-35", "road-hump", "pothole", "speed-bump", "drop-off"]


def study_ablation():
    """Switch on one added effect at a time (each on its own, on top of the bench's physics), then all together."""
    jobs = []
    for label, change in ABL:
        deep = dict(M.BENCH_LIKE, **change)
        for c in KEY:
            for sid in ("stock-lr",) + STRUTS:
                if sid == "stock-lr" and label not in ("bench physics", "+ seal that sticks, grows with pressure", "+ rubber bushes"):
                    continue
                jobs.append((label, sid, c, deep, {"dt": 2e-6} if sid in STRUTS and deep["k_oil"] > 5e9 else {}))
    for c in KEY:
        for sid in ("stock-lr",) + STRUTS:
            jobs.append(("everything", sid, c, M.DEEP, {}))
    res = {}
    for tag, sid, c, o in pool_map(jobs):
        res.setdefault(tag, {}).setdefault(c, {})[sid] = as_dict(o)
    save("ablation", res)
    for metric, fmt in (("rms_g", "{:8.3f}"), ("peak_g", "{:8.2f}")):
        print(f"\n{metric}: each effect on its own, on top of the bench's physics")
        for sid in ("stock-lr",) + STRUTS:
            print(f" {LABEL[sid]}\n  {'':42}" + "".join(f"{c[:11]:>12}" for c in KEY))
            for label in [a[0] for a in ABL] + ["everything"]:
                if sid not in res[label][KEY[0]]:
                    continue
                print(f"  {label:42}" + "".join(("    " + fmt).format(res[label][c][sid][metric]) for c in KEY))


def study_settings():
    """The knob (and the Pro's relief valve) against voids and pressure, on the roads that pull the wheel down fast."""
    roads = ["drop-off", "pothole", "rock-step", "whoops", "speed-bump", "washboard-20-35", "washboard-50-35"]
    jobs = []
    for c in roads:
        for h in (3.0, 4.0, 5.0, 6.0):
            jobs.append((f"basic {h}", "diy-oleo-tuned", c, M.DEEP, {"accHoleMm": h}))
        for h in (2.5, 3.0, 3.5, 3.9):
            for r in (30, 50, 80):
                jobs.append((f"pro {h} {r}", "diy-oleo-pro", c, M.DEEP, {"accHoleMm": h, "reliefBar": r}))
        jobs.append(("pro no ball", "diy-oleo-pro", c, M.DEEP, {"float": False}))
        jobs.append(("basic no grooves", "diy-oleo-tuned", c, M.DEEP, {"bypass": False}))
    res = {}
    for tag, sid, c, o in pool_map(jobs):
        res.setdefault(tag, {})[c] = as_dict(o)
    save("settings", res)
    for tag in res:
        print(f"\n{tag}")
        for c in roads:
            r = res[tag][c]
            print(f"  {c:18} rms {r['rms_g']:.3f}  jolt {r['peak_g']:5.2f} g  peak {r['peak_p']:4.0f} bar  min under piston {r['min_pa']:5.1f} bar  "
                  f"void A {r['void_a_cc']:5.1f} cc for {r['cav_a_s'] * 1e3:4.0f} ms  void B {r['void_b_cc']:5.1f} cc for {r['cav_b_s'] * 1e3:4.0f} ms  bump {r['max_x']:5.1f} droop {-r['min_x']:5.1f} mm")


def study_friction():
    """Seal drag, and how much it sticks, against the small-bump roads."""
    roads = ["chatter-50-35", "chatter-80-35", "ripple-80-35", "washboard-50-35", "washboard-50-26", "cattle-grid"]
    jobs = []
    for c in roads:
        for sid in ("stock-lr", "fox-20-rr"):
            jobs.append(("as listed", sid, c, M.DEEP, {}))
        for sid in STRUTS:
            for f0 in (30, 60, 120, 200):
                for ratio in (1.0, 1.15, 1.6):
                    jobs.append((f"{f0} N x{ratio}", sid, c, dict(M.DEEP, stiction_ratio=ratio), {"frictionN": f0}))
            jobs.append(("60 N, no rise with pressure", sid, c, dict(M.DEEP, friction_per_bar=0.0), {}))
            jobs.append(("60 N, 3 N per bar", sid, c, dict(M.DEEP, friction_per_bar=3.0), {}))
    res = {}
    for tag, sid, c, o in pool_map(jobs):
        res.setdefault(sid, {}).setdefault(tag, {})[c] = as_dict(o)
    save("friction", res)
    print(f"\nbody rms g on the small-bump roads\n{'':40}" + "".join(f"{c[:14]:>16}" for c in roads))
    for sid in res:
        for tag in res[sid]:
            print(f"{LABEL[sid]:8}{tag:32}" + "".join(f"{res[sid][tag][c]['rms_g']:16.4f}" for c in roads))


RANGES = dict(                       # what is not known, and the span each is drawn from (uniform)
    k_oil=(0.6e9, 1.6e9), hose_cc_per_bar=(0.0008, 0.0035), line_inertance=(4e6, 1.6e7), tau=(0.5, 6.0),
    friction_per_bar=(0.3, 3.0), stiction_ratio=(1.0, 1.8), k_bush=(0.6e6, 3.0e6), c_bush=(1000.0, 5000.0),
    ball_leak_mm2=(0.3, 3.0),
)
OVER_RANGES = dict(frictionN=(30.0, 150.0), dampScale=(0.7, 1.4), midFactor=(0.4, 0.9), gasVolumeRideCc=(175.0, 205.0))
STOCK_RANGES = dict(frictionN=(20.0, 80.0), dampScale=(0.8, 1.25))
MC_ROADS = ["washboard-50-35", "washboard-30-26", "chatter-50-35", "road-hump", "pothole", "drop-off"]


def study_montecarlo(n=300, seed=7):
    """Draw every unknown from its span, run stock, Basic and Pro on the same draw, and see how often each claim holds."""
    rng = np.random.default_rng(seed)
    draws, jobs = [], []
    for i in range(n):
        dz = {k: float(rng.uniform(*v)) for k, v in RANGES.items()}
        ov = {k: float(rng.uniform(*v)) for k, v in OVER_RANGES.items()}
        so = {k: float(rng.uniform(*v)) for k, v in STOCK_RANGES.items()}
        draws.append({**dz, **{"strut_" + k: v for k, v in ov.items()}, **{"stock_" + k: v for k, v in so.items()}})
        deep = dict(M.DEEP, **dz)
        for c in MC_ROADS:
            jobs.append((i, "stock-lr", c, deep, so))
            for sid in STRUTS:
                jobs.append((i, sid, c, deep, ov))
    res = {}
    for tag, sid, c, o in pool_map(jobs):
        res.setdefault(c, {}).setdefault(sid, {})[tag] = as_dict(o)
    table = {}
    for c in MC_ROADS:
        st = np.array([res[c]["stock-lr"][i]["rms_g"] for i in range(n)])
        stp = np.array([res[c]["stock-lr"][i]["peak_g"] for i in range(n)])
        table[c] = {}
        for sid in STRUTS:
            r = np.array([res[c][sid][i]["rms_g"] for i in range(n)])
            pk = np.array([res[c][sid][i]["peak_g"] for i in range(n)])
            pp = np.array([res[c][sid][i]["peak_p"] for i in range(n)])
            va = np.array([res[c][sid][i]["void_a_cc"] for i in range(n)])
            ratio = r / st
            # which unknown moves the result most: rank correlation of each draw with the ratio
            corr = {}
            rk = np.argsort(np.argsort(ratio))
            for k in draws[0]:
                x = np.array([d[k] for d in draws])
                corr[k] = float(np.corrcoef(np.argsort(np.argsort(x)), rk)[0, 1])
            table[c][sid] = dict(
                smoother_than_stock=float((ratio < 1).mean()), ratio_p5=float(np.percentile(ratio, 5)), ratio_p50=float(np.median(ratio)),
                ratio_p95=float(np.percentile(ratio, 95)), softer_jolt_than_stock=float((pk < stp).mean()),
                jolt_ratio_p50=float(np.median(pk / stp)), jolt_ratio_p5=float(np.percentile(pk / stp, 5)), jolt_ratio_p95=float(np.percentile(pk / stp, 95)),
                peak_bar_p50=float(np.median(pp)), peak_bar_p95=float(np.percentile(pp, 95)), peak_bar_max=float(pp.max()),
                void_share=float((va > 0.5).mean()), void_cc_p95=float(np.percentile(va, 95)),
                drivers=sorted(corr.items(), key=lambda kv: -abs(kv[1]))[:4])
        b = np.array([res[c][STRUTS[0]][i]["peak_g"] for i in range(n)])
        q = np.array([res[c][STRUTS[1]][i]["peak_g"] for i in range(n)])
        table[c]["pro_softer_jolt_than_basic"] = float((q < b).mean())
        b = np.array([res[c][STRUTS[0]][i]["rms_g"] for i in range(n)])
        q = np.array([res[c][STRUTS[1]][i]["rms_g"] for i in range(n)])
        table[c]["pro_smoother_than_basic"] = float((q < b).mean())
    save("montecarlo", {"n": n, "ranges": {**RANGES, **{"strut " + k: v for k, v in OVER_RANGES.items()}, **{"stock " + k: v for k, v in STOCK_RANGES.items()}}, "table": table})
    for c in MC_ROADS:
        print(f"\n{c}")
        for sid in STRUTS:
            t = table[c][sid]
            print(f"  {LABEL[sid]:6} smoother than stock in {t['smoother_than_stock'] * 100:3.0f} % of draws; shake / stock {t['ratio_p5']:.2f} .. {t['ratio_p50']:.2f} .. {t['ratio_p95']:.2f};  "
                  f"softer jolt in {t['softer_jolt_than_stock'] * 100:3.0f} %, jolt / stock {t['jolt_ratio_p5']:.2f} .. {t['jolt_ratio_p50']:.2f} .. {t['jolt_ratio_p95']:.2f};  "
                  f"peak {t['peak_bar_p50']:.0f} (95 %: {t['peak_bar_p95']:.0f}, max {t['peak_bar_max']:.0f}) bar;  void in {t['void_share'] * 100:.0f} %")
            print("         moved most by: " + ", ".join(f"{k} ({v:+.2f})" for k, v in t["drivers"]))
        print(f"  Pro smoother than Basic in {table[c]['pro_smoother_than_basic'] * 100:.0f} %, softer jolt in {table[c]['pro_softer_jolt_than_basic'] * 100:.0f} %")


def study_traces():
    """Time histories of the events worth drawing."""
    OUT.mkdir(exist_ok=True)
    for sid, c in (("diy-oleo-pro", "drop-off"), ("diy-oleo-tuned", "drop-off"), ("diy-oleo-pro", "pothole"), ("diy-oleo-tuned", "pothole"),
                   ("diy-oleo-pro", "speed-bump"), ("diy-oleo-tuned", "speed-bump"), ("diy-oleo-pro", "washboard-50-35"), ("diy-oleo-tuned", "washboard-50-35"),
                   ("stock-lr", "washboard-50-35"), ("stock-lr", "drop-off")):
        o, tr = trace(sid, c)
        np.save(OUT / f"trace {LABEL[sid]} {c}.npy", tr.astype(np.float32))
        print(f"  {LABEL[sid]:6} {c:18} rms {o[M.O_RMS_G]:.3f} jolt {o[M.O_PEAK_G]:.2f}")


STUDIES = dict(roads=study_roads, ablation=study_ablation, settings=study_settings, friction=study_friction,
               montecarlo=study_montecarlo, traces=study_traces)

if __name__ == "__main__":
    for name in (sys.argv[1:] or list(STUDIES)):
        print(f"\n===== {name}")
        STUDIES[name]()
