"""A chamber-level model of the oleo strut on a quarter car, to check the page's bench (web/bench/physics.js).

The bench treats the strut as a force that depends on speed and position. This model follows the oil instead:

  - the pressure under the piston (chamber A, which includes the hollow rod) and round the rod (chamber B, the ring
    between rod and bore), each from how much oil is in it and how stiff oil, trapped air and the hose are;
  - a void wherever a chamber runs out of oil (pressure cannot go below the oil's vapour pressure), and its collapse;
  - the oil in the line to the accumulator as a mass that has to be accelerated (its inertia);
  - the valve at the accumulator as a small network: needle, return check with its spring, relief valve, the floating
    ball with its stops and springs, and the leak past the ball;
  - the gas as a real quantity of nitrogen that heats when squeezed and loses that heat to the shell (so it is stiffer
    on a fast hit than on a slow one), and an accumulator that can run out of oil;
  - the rod seal as a friction that sticks before it slides (LuGre) and grows with the pressure on it;
  - the rubber bushes between the strut and the car, as a spring and damper in series with it.

The piston's shim stacks are still the bench's force tables, turned into a pressure drop against flow, because no
measured curve exists. An ordinary shock (stock, Fox, Bilstein) runs in the same code as a force table behind the same
bushes and friction model, so the comparison is like for like.

Units: SI throughout. x = zu - zs is suspension compression from nominal ride height, positive in bump. Pressures are
absolute. A force is positive when it pushes the body up and the axle down.

    python oleo_suspension/sim/run_studies.py        runs everything and writes sim/results/
"""
import math

import numpy as np
from numba import njit

G = 9.80665
RHO = 850.0          # oil density, kg/m3 (the bench's figure)
CD = 0.7             # flow factor of a sharp-edged hole (the bench's figure)
D0 = 400.0           # Pa: below this pressure difference a hole's flow is taken as linear (keeps the equations smooth)
GAMMA = 1.4          # nitrogen

# ---- the parameter vector ------------------------------------------------------------------------------------------
_NAMES = """MS MU KS PRELOAD KT CT D0T BUMP DROOP XSTOP GAPSTOP KB1 KB3 KMETAL KTOP
MODE AB AR AA VA0 VB0 KOIL CHA CHB PV PATM P0 LAYB APIS CLINE CGROOVE CPORTR
LLINE CIN CRET CRACK PSET RREL RELALONE CLEAK VFMAX FLOATK CFLOAT GDIR
VG0 VGMAX GASMODE GASN TAU TWALL
FRMODE FC0 FCP PREF FSRATIO VSTRIBECK SIGMA0 VTANH
BUSH KBUSH KBUSH3 CBUSH
PSMID PSMIDF PSEND PSENDF PSOFF PSBUMP PSDROOP TOBS
RODFORCE CAVCAP AERON AERRATE AERDECAY AERLOSS DAMPSCALE""".split()
for _i, _n in enumerate(_NAMES):
    globals()[_n] = _i
NP = len(_NAMES)

# ---- the state vector ----------------------------------------------------------------------------------------------
ZS, VS, ZU, VU, EA, EB, QL, VG, TG, VF, ZF, XB, HEAT, AER = range(14)
NS = 14

# ---- what a run returns --------------------------------------------------------------------------------------------
_OUT = """rms_g peak_g max_x min_x peak_p min_pa min_pb void_a_cc void_b_cc cav_a_s cav_b_s air_share peak_force
heat_j peak_q_lpm max_vf_cc peak_tg_c max_vg_cc peak_bush_mm peak_speed tyre_var acc_empty_s settle_s peak_reb_speed""".split()
for _i, _n in enumerate(_OUT):
    globals()["O_" + _n.upper()] = _i
NO = len(_OUT)
OUT_NAMES = _OUT

TRACE_COLS = ["t", "zs", "zu", "x", "pA", "pB", "pg", "Q", "Vf", "Ffric", "Fstrut", "acc", "road", "Tg", "xs"]


@njit(cache=True)
def _orf(d, c):
    """Flow through a hole with loss factor c (Pa per (m3/s)^2) at pressure difference d; signed, linear near zero."""
    return d / math.sqrt(c * (abs(d) + D0))


@njit(cache=True)
def _tab(v, tv, tf):
    """Force at speed v >= 0 from a table, straight lines between points, the last slope carried on."""
    n = tv.shape[0]
    i = 0
    while i < n - 2 and v > tv[i + 1]:
        i += 1
    return tf[i] + (tf[i + 1] - tf[i]) / (tv[i + 1] - tv[i]) * (v - tv[i])


@njit(cache=True)
def _tab_inv(f, tv, tf):
    """Speed at which the table gives force f >= 0."""
    n = tv.shape[0]
    i = 0
    while i < n - 2 and f > tf[i + 1]:
        i += 1
    return tv[i] + (tv[i + 1] - tv[i]) / (tf[i + 1] - tf[i]) * (f - tf[i])


@njit(cache=True)
def _smooth(u):
    if u <= 0.0:
        return 0.0
    if u >= 1.0:
        return 1.0
    return u * u * (3.0 - 2.0 * u)


@njit(cache=True)
def _zone_u(p, x):
    """How far the piston is from the middle of the grooves, as a share of the travel they were laid out for."""
    xg = x - p[PSOFF]
    return xg / p[PSBUMP] if xg >= 0.0 else -xg / p[PSDROOP]


@njit(cache=True)
def _groove_w(p, x):
    """1 while the piston is over the grooves, 0 outside them."""
    return 1.0 - _smooth((_zone_u(p, x) - p[PSMID]) / 0.06 + 0.5)


@njit(cache=True)
def _pos_factor(p, x):
    """The bench's bypass zone: damping is PSMIDF of the curve near ride height and PSENDF near the ends of travel."""
    if p[PSMID] <= 0.0:
        return 1.0
    u = _zone_u(p, x)
    mid = p[PSMID]
    end = 1.0 - p[PSEND]
    return (p[PSMIDF] + (1.0 - p[PSMIDF]) * _smooth((u - mid) / 0.06 + 0.5)
            + (p[PSENDF] - 1.0) * _smooth((u - end) / 0.06 + 0.5))


@njit(cache=True)
def _block_q(dp, vf, p):
    """Flow through the valve at the accumulator for a pressure difference dp across it (positive = towards the
    accumulator). Returns the total flow and the part that moves the floating ball."""
    q = 0.0
    cin = p[CIN]
    cret = p[CRET]
    if dp >= 0.0:
        if cin > 0.0:
            q += _orf(dp, cin)
        if p[PSET] > 0.0 and dp > p[PSET]:
            qr = (dp - p[PSET]) / p[RREL]
            if p[RELALONE] > 0.5:                 # the bench's way: once open, the relief valve is charged with all the flow
                if qr > q:
                    q = qr
            else:                                 # the two are side by side: the needle keeps passing its share
                q += qr
    else:
        if p[CRACK] >= 0.0:                       # needle both ways, plus a check valve that opens at its spring
            if cin > 0.0:
                q += _orf(dp, cin)
            e = -dp - p[CRACK]
            if e > 0.0 and cret > 0.0:
                q -= e / math.sqrt(cret * (e + D0))
        elif cret > 0.0:
            q += _orf(dp, cret)
    if p[CLEAK] > 0.0:
        q += _orf(dp, p[CLEAK])
    qf = 0.0
    if p[VFMAX] > 0.0:
        qf = _orf(dp - p[FLOATK] * vf, p[CFLOAT])
        if (vf >= p[VFMAX] and qf > 0.0) or (vf <= -p[VFMAX] and qf < 0.0):
            qf = 0.0
    return q + qf, qf


@njit(cache=True)
def _block_dp(q, vf, p):
    """The pressure difference across the valve that passes flow q (the inverse of _block_q, by bisection)."""
    lo = -2.0e8
    hi = 2.0e8
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        qm, _qf = _block_q(mid, vf, p)
        if qm < q:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


@njit(cache=True)
def _bush_force(p, xb):
    return p[KBUSH] * xb + p[KBUSH3] * xb * xb * xb


@njit(cache=True)
def _deriv(y, zr, zrd, p, tcv, tcf, trv, trf, xb0, d, aux):
    """Fills d with dy/dt. aux gets [pA, pB, pg, friction, strut force, body acceleration, dp across the valve, tyre force, xs]."""
    x = y[ZU] - y[ZS]
    v = y[VU] - y[VS]
    # coil, bump stop, top-out (as the bench has them)
    fs = p[KS] * x + p[PRELOAD]
    if fs < 0.0:
        fs = 0.0
    e = x - p[XSTOP]
    if e > 0.0:
        fs += p[KB1] * e + p[KB3] * e * e * e
        if e > p[GAPSTOP]:
            fs += p[KMETAL] * (e - p[GAPSTOP])
    e = -p[DROOP] - x
    if e > 0.0:
        fs -= p[KTOP] * e

    bush = p[BUSH] > 0.0
    xs = x - (y[XB] - xb0) if bush else x
    fb = _bush_force(p, y[XB]) if bush else 0.0
    pa = pb = pg = 0.0
    dpv = 0.0
    u = 0.0                                        # rate of change of the bush deflection
    if p[MODE] < 0.5:
        # ---------------------------------------------------------------- the strut, chamber by chamber
        va = p[VA0] - p[AB] * xs
        if va < 5e-6:
            va = 5e-6
        vb = p[VB0] + p[AA] * xs
        if vb < 5e-6:
            vb = 5e-6
        pa = p[PV] + (y[EA] / (va / p[KOIL] + p[CHA]) if y[EA] > 0.0 else 0.0)
        pb = p[PV] + (y[EB] / (vb / p[KOIL] + p[CHB]) if y[EB] > 0.0 else 0.0)
        # gas
        if p[GASMODE] < 0.5:
            pg = p[P0] * (p[VG0] / y[VG]) ** p[GASN]
        else:
            pg = p[P0] * (p[VG0] / y[VG]) * (y[TG] / p[TWALL])
        pacc = pg
        if y[VG] > p[VGMAX]:                       # the accumulator has given up all its oil: its port is shut
            pacc = pg - 1.0e12 * (y[VG] - p[VGMAX])
            if pacc < p[PV]:
                pacc = p[PV]
        # piston: flow from A to B for the pressure across it
        pf = _pos_factor(p, xs) * p[DAMPSCALE]
        dpp = pa - pb
        ap = p[APIS]                               # the area whose flow crosses the piston (ring or whole bore)
        if dpp >= 0.0:
            qp = ap * _tab_inv(dpp * ap / pf, tcv, tcf)
        else:
            qp = -ap * _tab_inv(-dpp * ap / pf, trv, trf)
            if p[CPORTR] > 0.0:                    # the rebound ports cannot pass more than this, however soft the shims
                qmax = math.sqrt(-dpp / p[CPORTR])
                if -qp > qmax:
                    qp = -qmax
        if p[CGROOVE] > 0.0 and p[GDIR] * dpp >= 0.0:   # the bypass as what it is: a hole past the piston (GDIR +1 = compression only)
            qp += _groove_w(p, xs) * _orf(dpp, p[CGROOVE])
        # line and valve
        dpv = _block_dp(y[QL], y[VF], p)
        _qt, qf = _block_q(dpv, y[VF], p)
        fh = pa * p[AB] - pb * p[AA] - p[PATM] * p[AR]
        # seal friction
        fc = p[FC0] + p[FCP] * (pb - p[PREF])
        if fc < 0.3 * p[FC0]:
            fc = 0.3 * p[FC0]
        if p[FRMODE] < 0.5:
            vs_ = v
            ff = fc * math.tanh(vs_ / p[VTANH])
            d[ZF] = 0.0
        else:
            ff = p[SIGMA0] * y[ZF]
            fstrut = fh + ff
            if bush:
                u = (fstrut - fb) / p[CBUSH]
            vs_ = v - u
            gv = fc * (1.0 + (p[FSRATIO] - 1.0) * math.exp(-(vs_ / p[VSTRIBECK]) ** 2))
            d[ZF] = vs_ - p[SIGMA0] * abs(vs_) * y[ZF] / gv
        fstrut = fh + ff
        dpl = dpv + p[CLINE] * y[QL] * abs(y[QL])  # the valve, then the stem, fittings and hose
        if p[LAYB] > 0.5:                          # as drawn: the line joins the ring above the piston
            d[EA] = p[AB] * vs_ - qp
            d[EB] = qp - p[AA] * vs_ - y[QL]
            d[QL] = (pb - pacc - dpl) / p[LLINE]
        else:                                      # as the bench has it: the line joins the bore under the piston
            d[EA] = p[AB] * vs_ - qp - y[QL]
            d[EB] = qp - p[AA] * vs_
            d[QL] = (pa - pacc - dpl) / p[LLINE]
        d[VG] = -y[QL]
        d[VF] = qf
        if p[GASMODE] < 0.5:
            d[TG] = 0.0
        else:
            d[TG] = -(GAMMA - 1.0) * y[TG] / y[VG] * d[VG] - (y[TG] - p[TWALL]) / p[TAU]
        d[HEAT] = abs(dpp * qp) + abs(dpl * y[QL]) + abs(ff * vs_)
        d[AER] = 0.0
    else:
        # ---------------------------------------------------------------- an ordinary shock: a force table
        fc = p[FC0]
        scale = p[DAMPSCALE] * (1.0 - p[AERLOSS] * y[AER])
        if p[FRMODE] < 0.5:
            vs_ = v
            ff = fc * math.tanh(vs_ / p[VTANH])
            d[ZF] = 0.0
        else:
            ff = p[SIGMA0] * y[ZF]
            if bush:                               # c u + Fb = F(v - u): find u
                lo = -60.0
                hi = 60.0
                for _ in range(40):
                    um = 0.5 * (lo + hi)
                    w = v - um
                    if w >= 0.0:
                        h = _tab(w, tcv, tcf) * scale
                        if h > p[CAVCAP]:
                            h = p[CAVCAP]
                    else:
                        h = -_tab(-w, trv, trf) * scale
                    if p[CBUSH] * um + fb - (h + p[RODFORCE] + ff) < 0.0:
                        lo = um
                    else:
                        hi = um
                u = 0.5 * (lo + hi)
            vs_ = v - u
            gv = fc * (1.0 + (p[FSRATIO] - 1.0) * math.exp(-(vs_ / p[VSTRIBECK]) ** 2))
            d[ZF] = vs_ - p[SIGMA0] * abs(vs_) * y[ZF] / gv
        if vs_ >= 0.0:
            h = _tab(vs_, tcv, tcf) * scale
            if h > p[CAVCAP]:
                h = p[CAVCAP]
        else:
            h = -_tab(-vs_, trv, trf) * scale
        fstrut = h + p[RODFORCE] + ff
        d[EA] = 0.0
        d[EB] = 0.0
        d[QL] = 0.0
        d[VG] = 0.0
        d[VF] = 0.0
        d[TG] = 0.0
        d[HEAT] = abs(h * vs_) + abs(ff * vs_)
        sp = abs(vs_)
        if p[AERON] > 0.0:
            d[AER] = (p[AERRATE] * (sp - p[AERON]) * (1.0 - y[AER]) if sp > p[AERON] else 0.0) - y[AER] / p[AERDECAY]
        else:
            d[AER] = 0.0
    d[XB] = u
    ftot = fs + fstrut
    # tyre: a spring with a little damping that can only push
    defl = zr - y[ZU] + p[D0T]
    ft = 0.0
    if defl > 0.0:
        ft = p[KT] * defl + p[CT] * (zrd - y[VU])
        if ft < 0.0:
            ft = 0.0
    d[ZS] = y[VS]
    d[VS] = ftot / p[MS] - G
    d[ZU] = y[VU]
    d[VU] = (ft - ftot) / p[MU] - G
    aux[0] = pa
    aux[1] = pb
    aux[2] = pg
    aux[3] = ff
    aux[4] = fstrut
    aux[5] = d[VS]
    aux[6] = dpv
    aux[7] = ft
    aux[8] = xs


@njit(cache=True)
def run(p, tcv, tcf, trv, trf, road, road_rate, dt, t_end, t0, t1, trace_every, trace):
    """Integrate one run (RK4, fixed step). road is the height under the wheel sampled at road_rate Hz.
    The scored window is t0..t1. If trace has rows, one is written every trace_every steps. Returns the figures in OUT_NAMES."""
    y = np.zeros(NS)
    k1 = np.zeros(NS)
    k2 = np.zeros(NS)
    k3 = np.zeros(NS)
    k4 = np.zeros(NS)
    yt = np.zeros(NS)
    aux = np.zeros(9)
    out = np.zeros(NO)
    # start at rest: the tyre carries the corner, the strut is at ride height with its bushes already squeezed
    xb0 = 0.0
    if p[BUSH] > 0.0:
        f0 = (p[P0] - p[PATM]) * p[AR] if p[MODE] < 0.5 else p[RODFORCE]
        lo = -0.05
        hi = 0.05
        for _ in range(60):
            m = 0.5 * (lo + hi)
            if _bush_force(p, m) < f0:
                lo = m
            else:
                hi = m
        xb0 = 0.5 * (lo + hi)
    y[XB] = xb0
    y[VG] = p[VG0]
    y[TG] = p[TWALL]
    if p[MODE] < 0.5:
        y[EA] = (p[P0] - p[PV]) * (p[VA0] / p[KOIL] + p[CHA])
        y[EB] = (p[P0] - p[PV]) * (p[VB0] / p[KOIL] + p[CHB])
    n = int(round(t_end / dt))
    nroad = road.shape[0]
    hist_every = max(1, int(round(0.004 / dt)))
    hist = np.zeros(n // hist_every + 2)
    nh = 0
    sum2 = 0.0
    nwin = 0
    air = 0
    sumt2 = 0.0
    static_tyre = (p[MS] + p[MU]) * G
    out[O_MIN_PA] = 1e12
    out[O_MIN_PB] = 1e12
    out[O_MAX_X] = -1e9
    out[O_MIN_X] = 1e9
    it = 0
    for i in range(n + 1):
        t = i * dt

        # road at t, t + dt/2, t + dt (straight lines between samples; slope from the neighbours)
        def_r = 0.0
        s = t * road_rate
        j = int(s)
        if j > nroad - 3:
            j = nroad - 3
        fr = s - j
        z_a = road[j] + (road[j + 1] - road[j]) * fr
        zd_a = (road[j + 1] - road[j]) * road_rate
        s = (t + 0.5 * dt) * road_rate
        j = int(s)
        if j > nroad - 3:
            j = nroad - 3
        fr = s - j
        z_b = road[j] + (road[j + 1] - road[j]) * fr
        zd_b = (road[j + 1] - road[j]) * road_rate
        s = (t + dt) * road_rate
        j = int(s)
        if j > nroad - 3:
            j = nroad - 3
        fr = s - j
        z_c = road[j] + (road[j + 1] - road[j]) * fr
        zd_c = (road[j + 1] - road[j]) * road_rate

        _deriv(y, z_a, zd_a, p, tcv, tcf, trv, trf, xb0, k1, aux)
        # ---- bookkeeping on the state at time t
        x = y[ZU] - y[ZS]
        acc = aux[5]
        if t >= t0 and t <= t1:
            sum2 += acc * acc
            nwin += 1
            if aux[7] <= 0.0:
                air += 1
            sumt2 += (aux[7] - static_tyre) ** 2
        if abs(acc) > out[O_PEAK_G]:
            out[O_PEAK_G] = abs(acc)
        if x > out[O_MAX_X]:
            out[O_MAX_X] = x
        if x < out[O_MIN_X]:
            out[O_MIN_X] = x
        if abs(aux[4]) > out[O_PEAK_FORCE]:
            out[O_PEAK_FORCE] = abs(aux[4])
        if abs(y[VU] - y[VS]) > out[O_PEAK_SPEED]:
            out[O_PEAK_SPEED] = abs(y[VU] - y[VS])
        if y[VS] - y[VU] > out[O_PEAK_REB_SPEED]:
            out[O_PEAK_REB_SPEED] = y[VS] - y[VU]
        if i % hist_every == 0:
            hist[nh] = y[ZS]
            nh += 1
        if p[MODE] < 0.5:
            pm = aux[0] if aux[0] > aux[1] else aux[1]
            if pm > out[O_PEAK_P]:
                out[O_PEAK_P] = pm
            if aux[0] < out[O_MIN_PA]:
                out[O_MIN_PA] = aux[0]
            if aux[1] < out[O_MIN_PB]:
                out[O_MIN_PB] = aux[1]
            if -y[EA] > out[O_VOID_A_CC]:
                out[O_VOID_A_CC] = -y[EA]
            if -y[EB] > out[O_VOID_B_CC]:
                out[O_VOID_B_CC] = -y[EB]
            if y[EA] < 0.0:
                out[O_CAV_A_S] += dt
            if y[EB] < 0.0:
                out[O_CAV_B_S] += dt
            if abs(y[QL]) > out[O_PEAK_Q_LPM]:
                out[O_PEAK_Q_LPM] = abs(y[QL])
            if abs(y[VF]) > out[O_MAX_VF_CC]:
                out[O_MAX_VF_CC] = abs(y[VF])
            if y[TG] > out[O_PEAK_TG_C]:
                out[O_PEAK_TG_C] = y[TG]
            if y[VG] > out[O_MAX_VG_CC]:
                out[O_MAX_VG_CC] = y[VG]
            if y[VG] > p[VGMAX]:
                out[O_ACC_EMPTY_S] += dt
        if abs(y[XB] - xb0) > out[O_PEAK_BUSH_MM]:
            out[O_PEAK_BUSH_MM] = abs(y[XB] - xb0)
        if trace.shape[0] > 0 and i % trace_every == 0 and it < trace.shape[0]:
            trace[it, 0] = t
            trace[it, 1] = y[ZS]
            trace[it, 2] = y[ZU]
            trace[it, 3] = x
            trace[it, 4] = aux[0]
            trace[it, 5] = aux[1]
            trace[it, 6] = aux[2]
            trace[it, 7] = y[QL]
            trace[it, 8] = y[VF]
            trace[it, 9] = aux[3]
            trace[it, 10] = aux[4]
            trace[it, 11] = acc
            trace[it, 12] = z_a
            trace[it, 13] = y[TG]
            trace[it, 14] = aux[8]
            it += 1
        if i == n:
            break
        # ---- RK4 step
        for q in range(NS):
            yt[q] = y[q] + 0.5 * dt * k1[q]
        _deriv(yt, z_b, zd_b, p, tcv, tcf, trv, trf, xb0, k2, aux)
        for q in range(NS):
            yt[q] = y[q] + 0.5 * dt * k2[q]
        _deriv(yt, z_b, zd_b, p, tcv, tcf, trv, trf, xb0, k3, aux)
        for q in range(NS):
            yt[q] = y[q] + dt * k3[q]
        _deriv(yt, z_c, zd_c, p, tcv, tcf, trv, trf, xb0, k4, aux)
        for q in range(NS):
            y[q] += dt / 6.0 * (k1[q] + 2.0 * k2[q] + 2.0 * k3[q] + k4[q])
        if y[VF] > p[VFMAX]:
            y[VF] = p[VFMAX]
        if y[VF] < -p[VFMAX]:
            y[VF] = -p[VFMAX]
    # settle time, as the bench counts it: the last moment the body is more than 5 mm from where it ends up
    last = -1
    for k in range(nh - 1, -1, -1):
        if abs(hist[k] - hist[nh - 1]) > 0.005:
            last = k
            break
    ts = (last + 1) * hist_every * dt - p[TOBS]
    out[O_SETTLE_S] = ts if (last >= 0 and ts > 0.0) else 0.0
    out[O_RMS_G] = math.sqrt(sum2 / nwin) / G if nwin > 0 else 0.0
    out[O_PEAK_G] /= G
    out[O_MAX_X] *= 1e3
    out[O_MIN_X] *= 1e3
    out[O_PEAK_P] /= 1e5
    out[O_MIN_PA] /= 1e5
    out[O_MIN_PB] /= 1e5
    out[O_VOID_A_CC] *= 1e6
    out[O_VOID_B_CC] *= 1e6
    out[O_AIR_SHARE] = air / nwin if nwin > 0 else 0.0
    out[O_HEAT_J] = y[HEAT]
    out[O_PEAK_Q_LPM] *= 60000.0
    out[O_MAX_VF_CC] *= 1e6
    out[O_PEAK_TG_C] -= 273.15
    out[O_MAX_VG_CC] *= 1e6
    out[O_PEAK_BUSH_MM] *= 1e3
    out[O_TYRE_VAR] = math.sqrt(sumt2 / nwin) / static_tyre if nwin > 0 else 0.0
    return out


# ---- building the parameter vector from the bench's own entries ------------------------------------------------------
def hole_c(d_mm):
    """Loss factor of a sharp-edged hole d_mm across: dp = c q^2."""
    if not d_mm or d_mm <= 0:
        return 0.0
    a = math.pi / 4 * (d_mm * 1e-3) ** 2
    return RHO / (2 * CD * CD * a * a)


DEEP = dict(                      # what this model adds to the bench; every figure here is an assumption, varied in the studies
    k_oil=1.2e9,                  # Pa: oil with a little trapped air (clean oil is about 1.5e9)
    hose_cc_per_bar=0.0017,       # swell of the hose: 0.6 m of 1/2 in two-wire hose, about 2 cc per metre per 69 bar
    line_inertance=8.0e6,         # kg/m4: rod bore, stem bore, banjo, 0.6 m of hose, fittings and the valve, added up
    p_vapour=0.1e5, p_atm=1.013e5,
    gas_thermal=True, tau=2.0,    # s: how fast the squeezed gas gives its heat to the shell (0.32 l diaphragm accumulator)
    acc_max_cc=315.0,             # gas volume at which the accumulator has no oil left (0.32 l nominal)
    lugre=True, friction_per_bar=1.2,   # N more seal drag per bar on the seal (60 N at 25 bar, 150 N at 100)
    stiction_ratio=1.15, v_stribeck=0.01, sigma0=1.0e6,
    bush=True, k_bush=1.2e6, k_bush3=2.0e11, c_bush=2500.0,   # both ends' rubber in series: 1.2 kN/mm, stiffening, damped
    relief_alone=False,           # True copies the bench: the relief valve's rise is charged on all the flow
    ball_leak_mm2=1.26,           # ring round a 16 mm ball in a bore 0.05 mm bigger
    bore_cc=150.0, ring_cc=140.0, line_cc=176.0,   # oil at ride height: under the piston; round the rod; hollow rod + stem + hose
    layout="A",                   # where the line to the accumulator joins: "A" under the piston (as the bench assumes),
                                  # "B" the ring above the piston (as the CAD is drawn: rod cross-holes above a solid piston stem)
    bleed_dir=0,                  # with grooves="bleed": 0 = both ways, +1 = compression only, -1 = rebound only
    grooves="factor",             # the bypass grooves: "factor" = the bench's flat cut in damping; "orifice" = a 12.8 mm2 hole
                                  # round the piston while it is over them (and no firmer end zone: nothing drawn makes one)
    groove_mm2=12.8,              # four grooves 4 x 0.8 mm
    line_hole_mm=0.0,             # stem, banjo, fittings and hose as one hole in series with the valve (0 = already in the valve's figure)
    reb_port_mm2=0.0,             # the piston's rebound ports (three 4.5 mm = 47.7 mm2); 0 = never the limit
    zone_offset_mm=0.0,           # where the grooves' middle is, measured in bump from the height the car now sits at
    zone_bump_mm=0.0, zone_droop_mm=0.0,   # the travel the grooves were laid out for (0 = this corner's)
)
BENCH_LIKE = dict(DEEP, relief_alone=True, k_oil=1.5e10, hose_cc_per_bar=0.0, line_inertance=2.0e5, p_vapour=0.0, p_atm=0.0,
                  gas_thermal=False, acc_max_cc=1e9, lugre=False, friction_per_bar=0.0, bush=False, ball_leak_mm2=0.0)


def params(shock, vehicle, case, const, deep=DEEP, **over):
    """The parameter vector and the two force tables for one shock on one corner and road case.
    over: accHoleMm, reliefBar, float (False to take the ball out), bypass (False), gasVolumeRideCc, frictionN, dampScale."""
    o = dict(deep)
    o.update({k: v for k, v in over.items() if k in o})
    p = np.zeros(NP)
    ms, mu = vehicle["sprungKg"], vehicle["unsprungKg"]
    bump, droop = vehicle["bumpTravelMm"] * 1e-3, vehicle["droopTravelMm"] * 1e-3
    gap = min(vehicle["bumpStopGapMm"] * 1e-3, bump)
    p[MS], p[MU], p[KS] = ms, mu, vehicle["coilRateNmm"] * 1e3
    p[KT], p[CT], p[D0T] = case["tyreRateNmm"] * 1e3, case["tyreDampingNsPerM"], (ms + mu) * G / (case["tyreRateNmm"] * 1e3)
    p[BUMP], p[DROOP], p[XSTOP], p[GAPSTOP] = bump, droop, bump - gap, gap
    p[TOBS] = case.get("tObstacleEndS", 0.0)
    p[KB1] = const["bumpStopRateNPerM"]
    stop_full = const["bumpStopFullLoadFactor"] * ms * G
    p[KB3] = max(0.0, stop_full - p[KB1] * gap) / gap ** 3 if gap > 0 else 0.0
    p[KMETAL], p[KTOP] = const["metalRateNPerM"], const["topOutRateNPerM"]
    ab = math.pi / 4 * (shock["pistonDiameterMm"] * 1e-3) ** 2
    ar = math.pi / 4 * (shock["rodDiameterMm"] * 1e-3) ** 2
    p[AB], p[AR], p[AA] = ab, ar, ab - ar
    p[PATM], p[PV] = o["p_atm"], o["p_vapour"]
    p[FRMODE] = 1.0 if o["lugre"] else 0.0
    p[FC0] = over.get("frictionN", shock.get("frictionN", 0.0))
    p[FSRATIO], p[VSTRIBECK], p[SIGMA0], p[VTANH] = o["stiction_ratio"], o["v_stribeck"], o["sigma0"], const["frictionSmoothingMs"]
    p[BUSH] = 1.0 if o["bush"] else 0.0
    p[KBUSH], p[KBUSH3], p[CBUSH] = o["k_bush"], o["k_bush3"], o["c_bush"]
    p[DAMPSCALE] = over.get("dampScale", 1.0)
    gs = shock.get("gasSpring")
    if gs and shock.get("accPath"):
        p[MODE] = 0.0
        p0 = gs["pressureRideBar"] * 1e5 + o["p_atm"]
        p[P0] = p0
        p[PRELOAD] = ms * G - gs["pressureRideBar"] * 1e5 * ar
        lay_b = o["layout"] == "B"
        hose_c = o["hose_cc_per_bar"] * 1e-6 / 1e5
        p[LAYB] = 1.0 if lay_b else 0.0
        p[APIS] = ab if lay_b else ab - ar
        p[VA0] = (o["bore_cc"] + (0.0 if lay_b else o["line_cc"])) * 1e-6
        p[VB0] = (o["ring_cc"] + (o["line_cc"] if lay_b else 0.0)) * 1e-6
        p[KOIL] = o["k_oil"]
        p[CHA], p[CHB] = (0.0, hose_c) if lay_b else (hose_c, 0.0)
        p[CLINE] = hole_c(o["line_hole_mm"])
        if o["reb_port_mm2"] > 0:
            p[CPORTR] = RHO / (2 * CD * CD * (o["reb_port_mm2"] * 1e-6) ** 2)
        p[LLINE] = o["line_inertance"]
        ap = shock["accPath"]
        p[CIN] = hole_c(over.get("accHoleMm", ap.get("compressionHoleMm")))
        p[CRET] = hole_c(ap.get("returnHoleMm"))
        p[CRACK] = ap["returnCrackBar"] * 1e5 if ap.get("returnCrackBar") is not None else -1.0
        relief = over.get("reliefBar", ap.get("blowOffBar"))
        if relief:
            p[PSET] = relief * 1e5
            p[RREL] = ap.get("blowOffRiseNsPerM", const["blowOffRiseNsPerM"]) / (ar * ar)
            p[RELALONE] = 1.0 if o["relief_alone"] else 0.0
        fl = ap.get("float")
        if fl and over.get("float", True):
            p[VFMAX] = fl["ccEachWay"] * 1e-6
            p[FLOATK] = fl.get("centreBar", 1) * 1e5 / p[VFMAX]
            p[CFLOAT] = hole_c(fl["holeMm"])
            if o["ball_leak_mm2"] > 0:
                a = o["ball_leak_mm2"] * 1e-6
                p[CLEAK] = RHO / (2 * CD * CD * a * a)
        p[VG0] = over.get("gasVolumeRideCc", gs["gasVolumeRideCc"]) * 1e-6
        p[VGMAX] = o["acc_max_cc"] * 1e-6
        p[GASMODE] = 1.0 if o["gas_thermal"] else 0.0
        p[GASN], p[TAU], p[TWALL] = const["gasExponent"], o["tau"], 298.15
        p[FCP] = o["friction_per_bar"] / 1e5
        p[PREF] = p0
        ps = shock.get("positionSensitive")
        if ps and over.get("bypass", True):
            p[PSMID], p[PSMIDF] = ps.get("midFraction", 0.4), ps.get("midFactor", 0.6)
            p[PSEND], p[PSENDF] = ps.get("endFraction", 0.2), ps.get("endFactor", 1.5)
            p[PSOFF] = o["zone_offset_mm"] * 1e-3
            p[PSBUMP] = o["zone_bump_mm"] * 1e-3 if o["zone_bump_mm"] > 0 else bump
            p[PSDROOP] = o["zone_droop_mm"] * 1e-3 if o["zone_droop_mm"] > 0 else droop
            if o["grooves"] == "orifice":
                p[PSMIDF], p[PSENDF] = 1.0, 1.0
                p[CGROOVE] = RHO / (2 * CD * CD * (o["groove_mm2"] * 1e-6) ** 2)
            elif o["grooves"] == "bleed":         # v6: jets in the piston, open at every height, no groove in the tube
                p[PSMID], p[PSMIDF], p[PSENDF] = 10.0, 1.0, 1.0
                p[GDIR] = float(o["bleed_dir"])
                if o["groove_mm2"] > 0:
                    p[CGROOVE] = RHO / (2 * CD * CD * (o["groove_mm2"] * 1e-6) ** 2)
            elif o["grooves"] == "none":
                p[PSMID] = 0.0
    else:
        p[MODE] = 1.0
        gas_bar = float(shock.get("gasPressureBar") or 0.0)
        p[RODFORCE] = gas_bar * 1e5 * ar
        p[PRELOAD] = ms * G - p[RODFORCE]
        twin = "twin-tube" in (shock.get("construction") or "")
        p[CAVCAP] = 1e12 if twin else max(gas_bar, const["atmosphereBar"]) * 1e5 * max(ab - ar, 0.05 * ab)
        on = shock.get("aerationOnsetMs")
        p[AERON] = float(on) if on is not None else 0.0
        p[AERRATE], p[AERDECAY], p[AERLOSS] = const["aerationRate"], const["aerationDecayS"], const["aerationDampingLoss"]
        p[VG0], p[VGMAX], p[TWALL], p[TAU] = 1.0, 2.0, 298.15, 1.0
    tc = np.array(shock["compression"], dtype=np.float64)
    tr = np.array(shock["rebound"], dtype=np.float64)
    return p, tc[:, 0].copy(), tc[:, 1].copy(), tr[:, 0].copy(), tr[:, 1].copy()
