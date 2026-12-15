"""Check the deeper model against the page's bench with the added physics switched off: the two should then agree."""
import json, pathlib, sys, time
import numpy as np
import strut_model as M

HERE = pathlib.Path(__file__).resolve().parent
D = json.loads((HERE / "cases.json").read_text())
EMPTY = np.zeros((0, len(M.TRACE_COLS)))


def one(shock_id, case, deep, dt, **over):
    road = np.fromfile(HERE / case["file"], dtype=np.float64)
    p, tcv, tcf, trv, trf = M.params(D["shocks"][shock_id], D["vehicle"], case, D["constants"], deep, **over)
    return M.run(p, tcv, tcf, trv, trf, road, float(D["rateHz"]), dt, case["durationS"], case["scoredFromS"], case["scoredToS"], 1, EMPTY)


if __name__ == "__main__":
    names = sys.argv[1:] or ["washboard-50-35", "washboard-30-26", "chatter-50-35", "road-hump", "pothole", "speed-bump", "drop-off"]
    t0 = time.time()
    print(f"{'case':18}{'shock':18}{'rms g':>8}{'bench':>8}{'peak g':>8}{'bench':>8}{'bump mm':>9}{'bench':>8}{'peak bar':>9}{'bench':>8}")
    worst = 0.0
    for c in D["cases"]:
        if c["name"] not in names:
            continue
        for sid in ("stock-lr", "fox-20-rr", "diy-oleo-tuned", "diy-oleo-pro"):
            o = one(sid, c, M.BENCH_LIKE, 2e-6 if "oleo" in sid else 2e-5)
            b = c["bench"][sid]
            pk = o[M.O_PEAK_P] if "oleo" in sid else float("nan")
            print(f"{c['name']:18}{sid:18}{o[M.O_RMS_G]:8.3f}{b['rmsAccG']:8.3f}{o[M.O_PEAK_G]:8.2f}{b['peakAccG']:8.2f}{o[M.O_MAX_X]:9.1f}{b['peakBumpMm']:8.1f}{pk:9.0f}{(b['peakPressureBar'] or float('nan')):8.0f}")
            worst = max(worst, abs(o[M.O_RMS_G] / b["rmsAccG"] - 1))
    print(f"largest difference in rms: {worst * 100:.1f} %   ({time.time() - t0:.0f} s)")
