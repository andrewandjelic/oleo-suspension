"""v8's base valve: what stack of Fox shims gives the curve the simulation wants. Ring-plate sum (axisymmetric, loose
shims bending together, no friction between them), so good to perhaps +-40 %: a shock dyno sets the real stack.
    python oleo_suspension/sim/v8_shims.py"""
import math, numpy as np
E, NU, RHO, CD = 206e3, .3, 850., .7
R_IN, R_OUT, SPAN, CLAMP = 14.0, 19.0, 58.0, 11.0          # overwritten below from the drawing
import re, pathlib
src = (pathlib.Path(__file__).resolve().parent.parent/"v4"/"oleo_strut_detailed.py").read_text(encoding="utf-8")
g = lambda k: float(re.search(rf"(?m)^{k} = ([\d.]+)", src).group(1))
try: R_IN, R_OUT, SPAN = g("KIDNEY_R_IN"), g("KIDNEY_R_OUT"), g("KIDNEY_SPAN")
except AttributeError: m = re.search(r"(?m)^KIDNEY_R_IN, KIDNEY_R_OUT, KIDNEY_SPAN = ([\d.]+), ([\d.]+), ([\d.]+)", src); R_IN, R_OUT, SPAN = map(float, m.groups())
A = 3*math.radians(SPAN)/2*(R_OUT**2-R_IN**2); PER = 3*(math.radians(SPAN)*R_OUT+2*(R_OUT-R_IN)); RM = (R_IN+R_OUT)/2
def lift(F, ods, ts, n=400):
    """Lift at the ports' middle radius and the worst bending stress for a force F (N) spread on a ring at RM."""
    a = max(ods)/2; r = np.linspace(CLAMP, a, n); h = r[1]-r[0]
    D = np.array([sum(E*t**3/(12*(1-NU**2)) for o, t in zip(ods, ts) if o/2 >= x-1e-9) for x in r])
    Q = np.where(r < RM, F/(2*math.pi*r), 0.0)
    M = np.zeros((n, n)); b = np.zeros(n); M[0, 0] = 1        # slope phi = 0 at the clamp
    for i in range(1, n-1):
        Dm, Dp = (D[i-1]+D[i])/2, (D[i]+D[i+1])/2; rm, rp = r[i]-h/2, r[i]+h/2
        M[i, i-1] += rm*Dm*(1/h-NU/(2*rm))/h; M[i, i] += (-rm*Dm*(1/h+NU/(2*rm))-rp*Dp*(1/h-NU/(2*rp)))/h; M[i, i+1] += rp*Dp*(1/h+NU/(2*rp))/h
        M[i, i] -= D[i]/r[i]; M[i, i+1] -= NU*D[i]/(2*h); M[i, i-1] += NU*D[i]/(2*h); b[i] = -Q[i]*r[i]
    M[-1, -1] = 1/h+NU/r[-1]; M[-1, -2] = -1/h
    phi = -np.linalg.solve(M, b); w = np.concatenate([[0], np.cumsum((phi[1:]+phi[:-1])/2*h)])
    dphi = np.gradient(phi, r); s = max(E/(1-NU**2)*max(ts)/2*abs(dphi+NU*phi/r))
    return abs(np.interp(RM, r, w)), s
def exact(F, a, b, t):
    """Closed form: flat ring clamped at b, line load F at its free edge a (Kirchhoff plate)."""
    D = E*t**3/(12*(1-NU**2)); k = F/(8*math.pi*D)            # phi = C1 r + C2/r - k r (2 ln r - 1)
    part = lambda r: k*r*(2*math.log(r)-1); dpart = lambda r: k*(2*math.log(r)+1)
    m = np.array([[b, 1/b], [1+NU, (NU-1)/a**2]]); c1, c2 = np.linalg.solve(m, [part(b), dpart(a)+NU*part(a)/a])
    r = np.linspace(b, a, 4001); f = np.array([c1*x+c2/x-part(x) for x in r]); return abs(np.sum((f[1:]+f[:-1])/2)*(r[1]-r[0]))
def table(stacks, clamp):
    global CLAMP
    CLAMP = clamp
    for nm, ods, t in stacks:
        w1, s1 = lift(100., ods, [t]*len(ods)); o = []
        for p in (10, 30, 60, 90):
            F = p*.1*A; w = w1*F/100; q = CD*min(PER*w, A)*1e-6*math.sqrt(2*p*1e5/RHO)*6e4; o.append(f"{p} bar {w:.2f} mm {q:.0f} l/min {s1*F/100:.0f} MPa")
        print(f"{nm:22} {len(ods)*t:.1f} mm | "+" | ".join(o))
if __name__ == "__main__":
    print(f"ports: three kidneys {A:.0f} mm2 in all, edge {PER:.0f} mm")
    keep = RM, CLAMP; RM, CLAMP = 19.999, 10.0
    print("check, flat ring b/a 0.5 loaded at its edge: this sum %.3f mm, closed form %.3f" % (lift(100., [40.], [.381])[0], exact(100., 20., 10., .381)))
    RM, CLAMP = keep
    L = [40.64, 36.2, 34.29, 27.94]
    table([("list, 4 x .015", L, .381), ("list, 4 x .020", L, .508), ("2,1,1,1 x .020", [40.64]+L, .508), ("3,1,1,1 x .020", [40.64]*2+L, .508),
           ("3,2,1,1 x .020", [40.64]*3+[36.2]*2+[34.29, 27.94], .508), ("4,2,2,1 x .020", [40.64]*4+[36.2]*2+[34.29]*2+[27.94], .508)], 11.0)
