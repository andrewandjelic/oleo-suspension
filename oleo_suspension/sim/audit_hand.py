"""Audit of v7 (22 December 2026): hand sums on the sizes as drawn. No simulation. python audit_hand.py"""
import math
pi = math.pi
rod, bore = 31.5, 46.6
AR, AB = pi/4*rod**2, pi/4*bore**2
print(f"areas: rod {AR:.0f}  bore {AB:.0f}  ring {AB-AR:.0f} mm2;  lift per bar {AR*0.1/32:.2f} mm")

print("\n1. pressure limit (disc springs 20 x 10.2 x 1.1, free height 1.55, three in series)")
E, mu, De, Di, t, h0 = 206000., .3, 20., 10.2, 1.1, .45
d = De/Di; K1 = 1/pi*((d-1)/d)**2/((d+1)/(d-1)-2/math.log(d))
F = lambda s: 4*E/(1-mu**2)*t**4/(K1*De**2)*(s/t)*((h0/t-s/t)*(h0/t-s/(2*t))+1)
print(f"   one spring: flat at {h0} mm with {F(h0):.0f} N; three in series: {3*h0:.2f} mm in all")
ports = 6*pi/4*6**2; disc = pi/4*(33**2-10.2**2)
for name, A in (("ports only", ports), ("whole disc", disc)):
    need = 8.0*A
    print(f"   80 bar on {name} ({A:.0f} mm2) = {need:.0f} N ->", "MORE than the springs give flat" if need > F(h0) else
          f"preload deflection {next(s/1000 for s in range(451) if F(s/1000)>=need):.2f} of {h0} each, lift left {3*(h0-next(s/1000 for s in range(451) if F(s/1000)>=need)):.2f} mm")
rho, cd = 850, .7
for q in (60, 95, 145):
    Q = q/60000
    for dp in (80, 107):
        print(f"   {q} l/min at {dp} bar needs {Q/(cd*math.sqrt(2*dp*1e5/rho))*1e6:.1f} mm2 of opening = {Q/(cd*math.sqrt(2*dp*1e5/rho))*1e6/(pi*33):.2f} mm of lift at the disc's rim", end=";")
    print()

print("\n2. sealing lands on the valve plate (radii, mm)")
print(f"   check ring {33/2}..{44/2}; return ports {19.5-2.5}..{19.5+2.5}: land inside {19.5-2.5-16.5}, outside {22-22.0}; recess radius 22.5, ring can shift {22.5-22} ")
print(f"   blow-off disc to {33/2}; ports to {13+3}: land {16.5-16}")
print(f"   retaining ring inner reach: lugs clear {41.66/2:.1f}; return ports run to 22.0 -> the lugs/ring overlap the ports' outer {22-41.66/2:.1f} mm")

print("\n3. pressure loads at 142 bar under the plate, 20 bar above")
Fp = 12.2*pi/4*45**2
print(f"   plate pushed up with {Fp/1000:.1f} kN; ring rated 79, groove 45.8 kN (groove figure is for steel; 6061 has about {276/310:.2f} of a 45 ksi steel's yield)")
s = 1.2375*12.2*22.5**2/8**2
print(f"   plate bending, solid: {s:.0f} MPa; with holes (x2.5) {2.5*s:.0f} MPa")
for P in (142, 150, 167, 225, 250):
    p = P/10
    for nm, ri, ro in (("body wall", 23.3, 57.15/2), ("body under threads", 25.0, 57.15/2)):
        lame = p*(ro**2+ri**2)/(ro**2-ri**2)
        print(f"   {P} bar {nm}: hoop at bore {lame:.0f} MPa", end=";")
    print(f"  end load {p*AB/1000:.1f} kN; M50x1.5 thread shear over 15 mm {p*pi/4*50**2/(pi*49*0.5*15):.0f} MPa")

print("\n4. narrow steel sections")
for nm, od, idd, F_ in (("piston stem 1/2-20 root, 7.5 bore", 11.1, 7.5, 12400), ("top stem M16 root, 8.5 bore", 13.55, 8.5, 12400)):
    A = pi/4*(od**2-idd**2); print(f"   {nm}: {A:.0f} mm2, {F_/A:.0f} MPa at 12.4 kN, root about x3 = {3*F_/A:.0f}")
Z = pi/32*(13.55**4-8.5**4)/13.55
for g in (3, 10): print(f"   bottle 1.7 kg, centre 95 mm above the nut, {g} g sideways: {1.7*9.81*g*.095:.0f} Nm -> {1.7*9.81*g*95/Z:.0f} MPa in the M16 root")

print("\n5. gas over oil, front bottle (76 bore)")
Ab = pi/4*76**2
for nm, gas in (("ride", 230), ("full droop", 313)):
    spare = 340.7-gas; pocket = 9.6
    depth = (spare-pocket)*1000/Ab
    # height of oil over the valve plate's return ports (r 22) incl. pocket 4.73 mm
    H = depth+4.73
    print(f"   {nm}: {spare:.0f} cc over the plate, {H:.1f} mm deep over the plate; a port at r 22 is bared by a tilt of {math.degrees(math.atan(H/22)):.0f} deg")
oil_strut = 150+140+160+30
for dT in (-35, 50, 80):
    print(f"   oil {dT:+d} C: volume {oil_strut*7.5e-4*dT:+.0f} cc of about {oil_strut} cc")
print("   droop at -15 C with the charge set at 20 C: depth", round((340.7-313-9.6-oil_strut*7.5e-4*35)*1000/Ab+4.73,1), "mm")
for lpm in (14, 60, 145):
    Q = lpm/60000; v = Q/(Ab*1e-6); hh = (110.7-9.6)*1e-3/Ab*1e6*1e-3
    print(f"   {lpm} l/min: mean rise {v:.2f} m/s through the bottle; jet leaves the slots at {min(Q/(18.86e-6*cd),140):.0f} m/s under {hh*1000:.0f} mm of oil, 9 mm from the pocket wall")
print("\n6. nitrogen into the oil: about 0.085 volume per volume per bar (absolute)")
P = 16.0; Vg = 230.; tot = P*Vg; k = .085*oil_strut
Pn = tot/(Vg+k)
print(f"   {oil_strut} cc of oil takes up gas until {Pn:.1f} bar abs at fixed volume: {15-(Pn-1):.1f} bar lost, {(15-(Pn-1))*2.43:.0f} mm lower before the strut follows")
print("\n7. heat: corner height, gas and oil at the same temperature, load fixed (coil 32 N/mm)")
def rise(T, ox=7.5e-4):
    lo, hi = -40., 150.
    for _ in range(60):
        x = (lo+hi)/2   # mm the strut has lengthened
        Vg2 = 230+AR*x/1000-oil_strut*ox*(T-20)
        p = 16.013*230/Vg2*(T+273.15)/293.15
        if (p-1.013)*0.1*AR-32*x > 1169: lo = x
        else: hi = x
    return x, p-1.013
for T in (-15, 20, 50, 70, 100): print(f"   {T:4d} C: {rise(T)[0]:+.0f} mm, {rise(T)[1]:.1f} bar  (gas alone, my earlier way: {rise(T,0)[0]:+.0f} mm)")
print("\n8. body in the turret at full bump")
z_top = 377.8+108.5-337.83
gap = 58.6
print(f"   body reaches {z_top:.0f} mm up a 185 mm turret; gap {gap}, body 57.15: {(gap-57.15)/2:.2f} mm a side")
L = 517.8-486.3
for a in (1, 2, 3, 4): print(f"   strut leaning {a} deg about the top bush: body's top edge moves {L*math.sin(math.radians(a)):.1f} mm, its seat-level part {(517.8-337.8)*math.sin(math.radians(a)):.1f} mm")
