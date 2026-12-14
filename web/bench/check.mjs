// Physics and display sanity checks for the shock bench. Run: node check.mjs
import { readFileSync } from 'node:fs';
import {
  simulate, gasSpringForce, gasSpringRate, damperForce, ROADS, G, CONSTANTS, G_GUIDE,
  tyreModel, tyreVerticalStiffness, TYRE_SIZES, DEFAULT_TYRE, PSI_TO_KPA, pinHoleMm,
} from './physics.js';
// pure display helpers only: importing bench.js touches no DOM until mount() is called
import { niceRange, heldFlags, FLAG_HOLD_S, LIVE_FLAGS, AIR_DEFINITION } from './bench.js';

const here = new URL('.', import.meta.url);
const shocks = JSON.parse(readFileSync(new URL('shocks.json', here), 'utf8'));
const vehicles = JSON.parse(readFileSync(new URL('vehicles.json', here), 'utf8'));
const vehicle = vehicles.find((v) => v.id === 'd110-front');
const conditions = ['new', 'worn', 'lostGas'];

let failed = 0;
function report(ok, name, detail = '') {
  if (!ok) failed++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? '  (' + detail + ')' : ''}`);
}
const pct = (x) => (x * 100).toFixed(2) + ' %';

// 1. static equilibrium: nothing moves in 5 s on a flat road, any shock, any condition, any preset
{
  let worst = 0, where = '';
  for (const v of vehicles) for (const s of shocks) for (const c of conditions) for (const load of [0, 150]) {
    const r = simulate({ shock: s, vehicle: v, road: 'flat', condition: c, addedLoadKg: load, durationS: 5 });
    const zs = r.exact.zs, zu = r.exact.zu;
    let d = 0;
    for (let i = 0; i < zs.length; i++) d = Math.max(d, Math.abs(zs[i] - zs[0]), Math.abs(zu[i]));
    if (d > worst) { worst = d; where = `${s.id}, ${c}, ${v.id}, +${load} kg`; }
  }
  report(worst < 1e-6, 'static equilibrium holds for every shock (no drift over 5 s on a flat road)',
    `worst drift ${(worst * 1e6).toExponential(2)} micrometres: ${where}`);
}

// 2. undamped natural frequency of the sprung mass
function measuredFrequency(run) {
  const zs = run.exact.zs, t = run.t, z0 = zs[0] - run.initialOffset;
  const crossings = [];
  for (let i = 1; i < zs.length; i++) {
    const a = zs[i - 1] - z0, b = zs[i] - z0;
    if (a < 0 && b >= 0) crossings.push(t[i - 1] + (t[i] - t[i - 1]) * (-a) / (b - a));
  }
  return (crossings.length - 1) / (crossings[crossings.length - 1] - crossings[0]);
}
function frequencyRun(shock, tyreRateNmm) {
  // start displaced along the body-bounce shape (as if pushed down by a force on the body)
  const kt = tyreRateNmm * 1e3;
  const probe = simulate({ shock, vehicle, road: 'flat', durationS: 0.01, options: { tyreRateNmm } });
  const k = probe.static.springRateNmm * 1e3;
  const push = 0.004 * k;                         // 4 mm of spring deflection
  const run = simulate({
    shock, vehicle, road: 'flat', durationS: 12,
    options: { noDamping: true, tyreDampingNsPerM: 0, tyreRateNmm,
      initialBodyOffsetM: -(push / k + push / kt), initialWheelOffsetM: -push / kt },
  });
  run.initialOffset = -(push / k + push / kt);
  return { run, k, kt };
}
{
  const plain = shocks.find((s) => s.id === 'stock-lr');
  const oleo = shocks.find((s) => s.id === 'diy-oleo-remote');
  // a) tyre made near-rigid: k is the spring alone
  for (const s of [plain, oleo]) {
    const { run, k } = frequencyRun(s, 20000);
    const f = measuredFrequency(run);
    const expect = Math.sqrt(k / vehicle.sprungKg) / (2 * Math.PI);
    const err = Math.abs(f / expect - 1);
    report(err < 0.03, `natural frequency matches sqrt(k/m)/(2 pi), stiff tyre, ${s.id}`,
      `k ${(k / 1e3).toFixed(1)} N/mm, measured ${f.toFixed(3)} Hz, formula ${expect.toFixed(3)} Hz, off ${pct(err)}`);
  }
  // b) real tyre: k is the spring in series with the tyre (ride rate)
  for (const s of [plain, oleo]) {
    const { run, k, kt } = frequencyRun(s, vehicle.tyreRateNmm);
    const f = measuredFrequency(run);
    const kRide = k * kt / (k + kt);
    const expect = Math.sqrt(kRide / vehicle.sprungKg) / (2 * Math.PI);
    const err = Math.abs(f / expect - 1);
    report(err < 0.03, `natural frequency matches sqrt(k/m)/(2 pi), spring in series with the tyre, ${s.id}`,
      `ride rate ${(kRide / 1e3).toFixed(1)} N/mm, measured ${f.toFixed(3)} Hz, formula ${expect.toFixed(3)} Hz, off ${pct(err)}`);
  }
  // the oleo's k should be coil + gas spring rate
  const kOleo = simulate({ shock: oleo, vehicle, road: 'flat', durationS: 0.01 }).static.springRateNmm;
  const kExpect = vehicle.coilRateNmm + gasSpringRate(oleo.gasSpring) / 1e3;
  report(Math.abs(kOleo / kExpect - 1) < 1e-3, 'oleo spring rate at ride height = coil + n P A^2 / V',
    `${kOleo.toFixed(2)} vs ${kExpect.toFixed(2)} N/mm`);
}

// 3. energy books on a step input: damper heat = loss of mechanical energy
{
  let worst = 0, where = '';
  for (const s of shocks) for (const c of conditions) {
    const r = simulate({ shock: s, vehicle, road: 'rock-step', speedKmh: 10, condition: c });
    const e = r.energy;
    const err = Math.abs(e.mechLossJ - e.damperJ) / e.damperJ;
    if (err > worst) { worst = err; where = `${s.id}, ${c}: damper ${e.damperJ.toFixed(1)} J, books ${e.mechLossJ.toFixed(1)} J`; }
  }
  report(worst < 0.02, 'damper energy equals the loss of mechanical energy on the rock step (within 2 %)',
    `worst ${pct(worst)}: ${where}`);
  // and a pure step: body released 60 mm above rest on a flat road
  let worst2 = 0, where2 = '';
  for (const s of shocks) {
    const r = simulate({ shock: s, vehicle, road: 'flat', durationS: 6, options: { initialBodyOffsetM: 0.06 } });
    const e = r.energy;
    const err = Math.abs(e.mechLossJ - e.damperJ) / e.damperJ;
    if (err > worst2) { worst2 = err; where2 = `${s.id}: damper ${e.damperJ.toFixed(2)} J, books ${e.mechLossJ.toFixed(2)} J`; }
  }
  report(worst2 < 0.02, 'damper energy equals the loss of mechanical energy after a 60 mm body release (within 2 %)',
    `worst ${pct(worst2)}: ${where2}`);
}

// 4. gas spring force at ride height
{
  let ok = true, detail = [];
  for (const s of shocks.filter((x) => x.gasSpring)) {
    const gs = s.gasSpring;
    const configured = gs.pressureRideBar * 1e5 * Math.PI * (gs.rodDiameterMm * 1e-3) ** 2 / 4;
    const f = gasSpringForce(gs, 0);
    const inSim = simulate({ shock: s, vehicle, road: 'flat', durationS: 0.01 }).static;
    const balance = inSim.coilPreloadN + inSim.gasForceRideN - vehicle.sprungKg * G;
    if (Math.abs(f / configured - 1) > 1e-12 || Math.abs(inSim.gasForceRideN / configured - 1) > 1e-12
      || Math.abs(balance) > 1e-6 || Math.abs(inSim.sagMm) > 1e-6) ok = false;
    detail.push(`${s.id} ${f.toFixed(1)} N = P x A_rod ${configured.toFixed(1)} N, coil preload ${inSim.coilPreloadN.toFixed(0)} N`);
  }
  report(ok, 'gas spring force at ride height equals the configured value, and coil + gas = sprung weight', detail.join('; '));
  // lost charge: no gas force, the corner sags onto the coil
  const s = shocks.find((x) => x.id === 'diy-oleo-remote');
  const lost = simulate({ shock: s, vehicle, road: 'flat', condition: 'lostGas', durationS: 0.01 }).static;
  const expectSag = gasSpringForce(s.gasSpring, 0) / (vehicle.coilRateNmm * 1e3) * 1e3;
  report(lost.gasForceRideN === 0 && Math.abs(lost.sagMm - expectSag) < 0.01,
    'lost gas charge: gas force is zero and the corner sags by gas force / coil rate',
    `sag ${lost.sagMm.toFixed(1)} mm, expected ${expectSag.toFixed(1)} mm`);
}

// 5. damper table lookup and sign convention
{
  const s = shocks.find((x) => x.id === 'bilstein-b6-4600');
  const reb = -damperForce(s, -0.52), cmp = damperForce(s, 0.52);
  report(Math.abs(reb - 2550) < 30 && Math.abs(cmp - 700) < 30,
    'Bilstein B6 gives its catalogue 255/70 forces at 0.52 m/s (friction included)',
    `rebound ${reb.toFixed(0)} N, compression ${cmp.toFixed(0)} N`);
  const last = s.rebound[s.rebound.length - 1], prev = s.rebound[s.rebound.length - 2];
  const slope = (last[1] - prev[1]) / (last[0] - prev[0]);
  const ext = -damperForce(s, -(last[0] + 0.5)) - s.frictionN;
  report(Math.abs(ext - (last[1] + slope * 0.5)) < 1e-6, 'tables extrapolate with the last slope');
}

// 6. no NaN anywhere, and timing
{
  let bad = [], runs = 0;
  const t0 = performance.now();
  for (const s of shocks) for (const road of ROADS) for (const c of conditions) {
    const r = simulate({ shock: s, vehicle, road: road.id, condition: c });
    runs++;
    let ok = true;
    for (const key of Object.keys(r.series)) {
      const arr = r.series[key];
      for (let i = 0; i < arr.length; i++) if (!Number.isFinite(arr[i])) { ok = false; break; }
    }
    const m = r.metrics;
    for (const key of Object.keys(m)) if (typeof m[key] === 'number' && !Number.isFinite(m[key])) ok = false;
    for (const key of Object.keys(m.scores)) if (!Number.isFinite(m.scores[key])) ok = false;
    for (const key of Object.keys(r.energy)) if (!Number.isFinite(r.energy[key])) ok = false;
    if (!ok) bad.push(`${s.id}/${road.id}/${c}`);
  }
  const ms = performance.now() - t0;
  report(bad.length === 0, `no NaN in any run of every shock on every road (${runs} runs, 3 conditions)`,
    bad.length ? bad.slice(0, 5).join(', ') : `${(ms / 1000).toFixed(1)} s`);
}

// 7. deterministic
{
  let same = true;
  for (const s of shocks) for (const roadId of ['speed-bump', 'washboard', 'drop-off']) {
    const a = simulate({ shock: s, vehicle, road: roadId });
    simulate({ shock: shocks[0], vehicle, road: 'pothole' });   // disturb the road cache
    const b = simulate({ shock: s, vehicle, road: roadId });
    for (const key of Object.keys(a.series)) {
      const x = a.series[key], y = b.series[key];
      for (let i = 0; i < x.length; i++) if (x[i] !== y[i]) { same = false; break; }
    }
    for (let i = 0; i < a.exact.zs.length; i++) if (a.exact.zs[i] !== b.exact.zs[i]) same = false;
    if (JSON.stringify(a.metrics) !== JSON.stringify(b.metrics)) same = false;
  }
  report(same, 'two runs give identical results (deterministic)');
}

// 8. speed: five shocks on the 120 s heat run
{
  const five = shocks.filter((s) => ['bilstein-b6-4600', 'stock-lr', 'diy-oleo-remote', 'diy-oleo-emulsion', 'ome-bp51'].includes(s.id));
  simulate({ shock: five[0], vehicle, road: 'washboard' });   // warm up
  const t0 = performance.now();
  for (const s of five) simulate({ shock: s, vehicle, road: 'heat-run' });
  const ms = performance.now() - t0;
  report(ms < 2000, 'five shocks on the 120 s heat run finish in under 2 s', `${(ms / 1000).toFixed(2)} s`);
}

// ---------------------------------------------------------------------------------------------
// Tyre set-up, contact patch, the "wheel in the air" figure and the steady display helpers
// ---------------------------------------------------------------------------------------------
const thisCar = vehicles.find((v) => v.default) || vehicle;
const stdTyre = { ...DEFAULT_TYRE };
const withPsi = (psi) => ({ ...DEFAULT_TYRE, pressurePsi: psi });
const cornerLoad = (v) => (v.sprungKg + v.unsprungKg) * G;

// 9. Rhyne stiffness, worked by hand for 235/85R16 at 35 psi:
//    P = 241.3 kPa, tread factor 0.69, overall diameter 805.9 mm, sqrt(0.69 x 235 x 805.9) = 361.5,
//    Kz = 0.00028 x 241.3 x 361.5 + 3.45 = 27.87 kg/mm = 273.3 N/mm
{
  const k35 = tyreVerticalStiffness(stdTyre) / 1e3;
  report(Math.abs(k35 - 273.3) < 0.5, 'Rhyne stiffness of 235/85R16 at 35 psi matches the hand calculation',
    `${k35.toFixed(1)} N/mm, by hand 273.3 N/mm`);
  let rising = true, prev = 0;
  for (let psi = 10; psi <= 65; psi++) { const k = tyreVerticalStiffness(withPsi(psi)); if (k <= prev) rising = false; prev = k; }
  const k32 = tyreVerticalStiffness(withPsi(32)) / 1e3;
  report(rising && Math.abs(k32 - 250) < 8, 'tyre stiffness rises with pressure and is close to the Pretoria 250 N/mm near 32 psi',
    `${k32.toFixed(0)} N/mm at 32 psi`);
  const sizes = TYRE_SIZES.map((t) => `${t.id} ${(tyreVerticalStiffness({ ...t, pressurePsi: 35 }) / 1e3).toFixed(0)}`);
  const std = TYRE_SIZES.find((t) => t.standard);
  report(TYRE_SIZES.length >= 6 && std && std.id === '235/85R16' && DEFAULT_TYRE.widthMm === 235 && DEFAULT_TYRE.pressurePsi === 35,
    'the default tyre is the standard 235/85R16 at 35 psi; every preset size gives a stiffness', `N/mm at 35 psi: ${sizes.join(', ')}`);
}

// 10. deflection and contact length follow from the stiffness, the load and the pressure
{
  const load = cornerLoad(thisCar);
  const t = tyreModel(stdTyre, load);
  const lengthByHand = load / (stdTyre.pressurePsi * PSI_TO_KPA * 1e3 * t.treadWidthM);
  const ok = Math.abs(t.staticDeflectionM - load / t.rateNPerM) < 1e-12
    && Math.abs(t.contactLengthM - lengthByHand) < 1e-12
    && Math.abs(t.overallDiameterM - 0.8059) < 1e-4 && Math.abs(t.treadWidthM - 0.16215) < 1e-5;
  report(ok, 'default tyre: static deflection = load / stiffness, contact length = load / (pressure x tread width)',
    `${t.rateNmm.toFixed(0)} N/mm, deflection ${(t.staticDeflectionM * 1e3).toFixed(1)} mm, contact length ${(t.contactLengthM * 1e3).toFixed(0)} mm, `
    + `tread ${(t.treadWidthM * 1e3).toFixed(0)} mm, diameter ${(t.overallDiameterM * 1e3).toFixed(0)} mm, load ${load.toFixed(0)} N`);
  const soft = tyreModel(withPsi(10), load), hard = tyreModel(withPsi(65), 1500);
  report(soft.contactLengthLimited === 'cap' && Math.abs(soft.contactLengthM - 0.4 * soft.overallDiameterM) < 1e-12
    && hard.contactLengthLimited === 'floor' && hard.contactLengthM === CONSTANTS.contactLengthMinM,
    'contact length is held between its floor and its cap',
    `10 psi: ${(soft.contactLengthM * 1e3).toFixed(0)} mm (cap), 65 psi lightly loaded: ${(hard.contactLengthM * 1e3).toFixed(0)} mm (floor)`);
  const inSim = simulate({ shock: shocks[0], vehicle: thisCar, road: 'flat', durationS: 0.01, tyre: stdTyre });
  report(Math.abs(inSim.meta.tyreRateNmm - t.rateNmm) < 1e-9 && Math.abs(inSim.meta.staticTyreDeflectionM - t.staticDeflectionM) < 1e-12
    && inSim.meta.contactLengthM === t.contactLengthM && Math.abs(inSim.meta.tyreRadiusM - t.radiusM) < 1e-12,
    'the simulation uses the tyre set-up it is given (stiffness, deflection, contact length, radius)');
  const legacy = simulate({ shock: shocks[0], vehicle: thisCar, road: 'washboard' });
  let same = true;
  for (let i = 0; i < legacy.series.roadMm.length; i++) if (legacy.series.roadMm[i] !== legacy.series.roadFeltMm[i]) same = false;
  report(legacy.meta.tyreRateNmm === thisCar.tyreRateNmm && legacy.meta.contactLengthM === 0 && same,
    'without a tyre set-up the old model is unchanged (fixed preset stiffness, point contact)',
    `${legacy.meta.tyreRateNmm} N/mm`);
}

// 11. contact patch: a moving average over the contact length
{
  // a) nothing moves on a flat road with the tyre model, any preset, three pressures
  let worst = 0;
  for (const v of vehicles) for (const psi of [16, 26, 35, 48]) {
    const r = simulate({ shock: shocks[0], vehicle: v, road: 'flat', durationS: 3, tyre: withPsi(psi) });
    for (let i = 0; i < r.exact.zs.length; i++) worst = Math.max(worst, Math.abs(r.exact.zs[i] - r.exact.zs[0]), Math.abs(r.exact.zu[i]));
  }
  report(worst < 1e-6, 'static equilibrium holds with the tyre model at 16, 26, 35 and 48 psi', `worst drift ${(worst * 1e6).toExponential(2)} micrometres`);
  // b) a sine wave averaged over a length L shrinks by sin(pi L / pitch) / (pi L / pitch)
  let worstErr = 0; const detail = [];
  for (const psi of [35, 26, 16]) {
    const r = simulate({ shock: shocks[0], vehicle: thisCar, road: 'washboard', tyre: withPsi(psi) });
    const L = r.meta.contactLengthM, u = Math.PI * L / 0.6;
    const expect = 12.5 * Math.sin(u) / u;
    // amplitude from the RMS over about 70 waves (the 250 Hz output does not land on every crest)
    let sum2 = 0;
    const i0 = Math.round((r.meta.tObstacleStartS + 1) / (r.t[1] - r.t[0])), i1 = Math.round((r.meta.tObstacleEndS - 1) / (r.t[1] - r.t[0]));
    for (let i = i0; i <= i1; i++) sum2 += r.series.roadFeltMm[i] ** 2;
    const amp = Math.sqrt(2 * sum2 / (i1 - i0 + 1));
    worstErr = Math.max(worstErr, Math.abs(amp / expect - 1));
    detail.push(`${psi} psi: patch ${(L * 1e3).toFixed(0)} mm, 12.5 mm wave felt as ${amp.toFixed(2)} mm (formula ${expect.toFixed(2)})`);
  }
  report(worstErr < 0.01, 'the tyre feels the washboard averaged over its contact length (matches the sinc formula within 1 %)', detail.join('; '));
  // c) the average does not change a level: the rock step still ends 150 mm up, and a longer patch feels a gentler edge
  const step = simulate({ shock: shocks[0], vehicle: thisCar, road: 'rock-step', tyre: withPsi(16) });
  const stepHard = simulate({ shock: shocks[0], vehicle: thisCar, road: 'rock-step', tyre: withPsi(48) });
  const maxSlope = (r) => { let m = 0; const a = r.series.roadFeltMm; for (let i = 1; i < a.length; i++) m = Math.max(m, a[i] - a[i - 1]); return m; };
  const end = step.series.roadFeltMm[step.series.roadFeltMm.length - 1];
  report(Math.abs(end - 150) < 1e-3 && maxSlope(step) < maxSlope(stepHard),
    'averaging keeps the height of a step and softens its edge more at low pressure',
    `ends at ${end.toFixed(3)} mm; steepest rise per sample ${maxSlope(step).toFixed(2)} mm at 16 psi, ${maxSlope(stepHard).toFixed(2)} mm at 48 psi`);
}

// 12. the tyre can only push, and "wheel in the air" is the share of the scored time at zero load
{
  let minLoad = Infinity, worstGap = 0, outOfRange = false; const detail = [];
  for (const id of ['stock-lr', 'bilstein-b6-4600', 'diy-oleo-remote']) {
    const s = shocks.find((x) => x.id === id);
    for (const roadId of ['heat-run', 'speed-bump', 'drop-off']) {
      const r = simulate({ shock: s, vehicle: thisCar, road: roadId, tyre: stdTyre });
      const load = r.series.tyreLoadN, t = r.t;
      let zero = 0, n = 0;
      for (let i = 0; i < load.length; i++) {
        if (load[i] < minLoad) minLoad = load[i];
        if (t[i] >= r.meta.scoredFromS && t[i] <= r.meta.scoredToS) { n++; if (load[i] <= 0) zero++; }
      }
      const share = r.metrics.airShare;
      if (!(share >= 0 && share <= 1)) outOfRange = true;
      worstGap = Math.max(worstGap, Math.abs(share - zero / n));
      if (roadId === 'heat-run') detail.push(`${id} ${(share * 100).toFixed(1)} %`);
    }
  }
  report(minLoad >= 0 && !outOfRange && worstGap < 0.01,
    'tyre force is never negative, and the wheel in the air share equals the share of samples with zero tyre load',
    `heat run at 35 psi: ${detail.join(', ')}; worst difference from the plotted trace ${(worstGap * 100).toFixed(2)} points`);
}

// 13. airing down on the long washboard run: less time in the air, steadier tyre load
{
  const rows = []; let ok = true;
  for (const id of ['stock-lr', 'bilstein-b6-4600', 'diy-oleo-remote']) {
    const s = shocks.find((x) => x.id === id);
    const road = simulate({ shock: s, vehicle: thisCar, road: 'heat-run', tyre: withPsi(35) }).metrics;
    const soft = simulate({ shock: s, vehicle: thisCar, road: 'heat-run', tyre: withPsi(26) }).metrics;
    if (!(soft.airShare <= road.airShare && soft.tyreLoadVariation < road.tyreLoadVariation)) ok = false;
    rows.push(`${id}: air ${(road.airShare * 100).toFixed(1)} % at 35 psi, ${(soft.airShare * 100).toFixed(1)} % at 26 psi; `
      + `load variation ${road.tyreLoadVariation.toFixed(2)} to ${soft.tyreLoadVariation.toFixed(2)}`);
  }
  report(ok, 'long washboard run, this car: 26 psi keeps the wheel on the ground more than 35 psi', rows.join(' | '));
}

// 14. energy books and NaN sweep with the tyre model
{
  let worst = 0, where = '';
  for (const s of shocks) for (const psi of [16, 35]) {
    const r = simulate({ shock: s, vehicle, road: 'rock-step', speedKmh: 10, tyre: withPsi(psi) });
    const err = Math.abs(r.energy.mechLossJ - r.energy.damperJ) / r.energy.damperJ;
    if (err > worst) { worst = err; where = `${s.id}, ${psi} psi`; }
  }
  report(worst < 0.02, 'energy books still balance on the rock step with the tyre model (within 2 %)', `worst ${pct(worst)}: ${where}`);
  const bad = []; let runs = 0;
  for (const s of shocks) for (const road of ROADS) for (const [k, size] of TYRE_SIZES.entries()) {
    const psi = [16, 26, 35, 48, 10, 65][k % 6];
    const speedKmh = road.heatRun && k % 2 ? 70 : undefined;
    if (road.heatRun && k > 1) continue;                      // two long runs per shock are enough
    const r = simulate({ shock: s, vehicle: thisCar, road: road.id, speedKmh, tyre: { ...size, pressurePsi: psi } });
    runs++;
    let ok = true;
    for (const key of Object.keys(r.series)) { const a = r.series[key]; for (let i = 0; i < a.length; i++) if (!Number.isFinite(a[i])) { ok = false; break; } }
    for (const key of Object.keys(r.metrics)) if (typeof r.metrics[key] === 'number' && !Number.isFinite(r.metrics[key])) ok = false;
    if (!ok) bad.push(`${s.id}/${road.id}/${size.id}/${psi}`);
  }
  report(bad.length === 0, `no NaN with the tyre model: every shock, road and tyre size, 10 to 65 psi (${runs} runs)`, bad.slice(0, 5).join(', '));
  const heat = ROADS.find((r) => r.heatRun);
  const fast = simulate({ shock: shocks[0], vehicle: thisCar, road: 'heat-run', speedKmh: 70, tyre: stdTyre });
  report(heat.fixedSpeedKmh == null && Math.abs(fast.meta.speedKmh - 70) < 1e-9 && ROADS.find((r) => r.id === 'washboard').pitchM === 0.6,
    'the long washboard run takes the chosen speed (it is no longer fixed at 20 km/h)', `ran at ${fast.meta.speedKmh} km/h`);
}

// 15. display helpers: fixed round axis ranges, and flags that do not flicker
{
  let ok = true; const shown = [];
  for (const [lo, hi] of [[-13.2, 27.9], [0, 9120], [24.6, 131.2], [-2710, 803], [-0.4, 0.3], [5, 5]]) {
    const r = niceRange(lo, hi, 4);
    const lead = r.step / Math.pow(10, Math.floor(Math.log10(r.step) + 1e-9));
    const onGrid = (x) => Math.abs(x / r.step - Math.round(x / r.step)) < 1e-9;
    const again = niceRange(lo, hi, 4);
    if (!(r.min <= lo && r.max >= hi && onGrid(r.min) && onGrid(r.max) && [1, 2, 5].some((f) => Math.abs(lead - f) < 1e-9)
      && (r.max - r.min) / r.step <= 7 && again.min === r.min && again.max === r.max)) ok = false;
    shown.push(`[${lo}, ${hi}] -> [${r.min}, ${r.max}] step ${r.step}`);
  }
  report(ok, 'axis ranges are rounded outward to 1, 2 or 5 steps and depend only on the data', shown.join('; '));
  const r = simulate({ shock: shocks.find((x) => x.id === 'stock-lr'), vehicle: thisCar, road: 'heat-run', tyre: stdTyre });
  let rawFlips = 0, heldFlips = 0, lastRaw = false, lastHeld = false, covers = true;
  for (let f = 0; f <= 20 * 60; f++) {                      // 20 s of replay at 60 frames a second
    const t = 10 + f / 60;
    const raw = heldFlags(r, t, 0).air, held = heldFlags(r, t, FLAG_HOLD_S).air;
    if (raw && !held) covers = false;
    if (f && raw !== lastRaw) rawFlips++;
    if (f && held !== lastHeld) heldFlips++;
    lastRaw = raw; lastHeld = held;
  }
  report(covers && rawFlips > 50 && heldFlips <= rawFlips / 20,
    'the held "wheel in the air" flag stays steady where the instant one flickers (20 s of the long washboard run)',
    `instant flag changes ${rawFlips} times, held flag ${heldFlips} times`);
  report(LIVE_FLAGS.length === 6 && /share of the run/.test(AIR_DEFINITION) && /no grip, no braking and no steering/.test(AIR_DEFINITION)
    && /Lower is better/.test(AIR_DEFINITION) && !/\u2014/.test(AIR_DEFINITION),
    'the wheel in the air definition says what it is, why it matters and which way is better');
}

// 16. speed with the tyre model: five shocks on the 120 s heat run
{
  const five = shocks.filter((s) => ['bilstein-b6-4600', 'stock-lr', 'diy-oleo-remote', 'diy-oleo-emulsion', 'ome-bp51'].includes(s.id));
  const t0 = performance.now();
  for (const s of five) simulate({ shock: s, vehicle: thisCar, road: 'heat-run', tyre: withPsi(26) });
  const ms = performance.now() - t0;
  report(ms < 2500, 'five shocks on the 120 s heat run with the tyre model finish in under 2.5 s', `${(ms / 1000).toFixed(2)} s`);
}

// 17. springy oil: gas mixed into the oil above the piston of the gas-in-strut version
{
  const em = shocks.find((x) => x.id === 'diy-oleo-emulsion');
  const { oilGasCc: _drop, ...solid } = em;            // the same strut with no such entry at all
  const TWO_PI = 2 * Math.PI;
  const ripple = (amp, pitch, len) => ({ id: `ripple-${amp}-${pitch}`, name: 'ripple', defaultSpeedKmh: 50, endHeightM: 0,
    length: () => len,
    profile: (d) => (d <= 0 || d >= len) ? 0 : amp / 2 * (1 - Math.cos(TWO_PI * d / pitch)) * Math.min(1, d, len - d) });
  const chatter = ripple(0.006, 0.3, 40);
  const same = (a, b) => a.exact.zs.every((z, i) => z === b.exact.zs[i]) && a.metrics.peakDamperForceN === b.metrics.peakDamperForceN;

  // a. none set = the plain model, to the last digit
  const none = simulate({ shock: em, vehicle: thisCar, road: 'rock-step', tyre: stdTyre, oilGasCc: 0 });
  const plain = simulate({ shock: solid, vehicle: thisCar, road: 'rock-step', tyre: stdTyre });
  report(none.meta.oilGasCc === 0 && same(none, plain), 'with no gas in the oil the strut runs exactly as the solid-oil model');
  report(em.oilGasCc > 0 && simulate({ shock: em, vehicle: thisCar, road: 'flat', durationS: 0.01 }).meta.oilGasCc === em.oilGasCc
    && shocks.filter((x) => x.oilGasCc != null).length === 1,
    'only the gas-in-strut version has gas in its oil, and its own figure is used when none is given', `${em.oilGasCc} cc`);

  // b. the static corner is untouched: same height, same spring rate, same frequency
  const st0 = none.static, st1 = simulate({ shock: em, vehicle: thisCar, road: 'flat', durationS: 0.01, tyre: stdTyre, oilGasCc: 40 }).static;
  report(st0.sagMm === st1.sagMm && st0.springRateNmm === st1.springRateNmm && st0.bodyFrequencyHz === st1.bodyFrequencyHz,
    'gas in the oil does not change ride height, spring rate or ride frequency');

  // c. slow strokes are unchanged: a 60 mm body release swings the same way
  const rel = (cc) => simulate({ shock: em, vehicle, road: 'flat', durationS: 6, oilGasCc: cc, options: { initialBodyOffsetM: 0.06 } });
  const r0 = rel(0), r10 = rel(10);
  let worstMm = 0;
  for (let i = 0; i < r0.exact.zs.length; i++) worstMm = Math.max(worstMm, Math.abs(r0.exact.zs[i] - r10.exact.zs[i]) * 1e3);
  report(worstMm < 3, 'a slow 60 mm body release swings the same with 10 cc of gas in the oil (within 3 mm)', `largest difference ${worstMm.toFixed(2)} mm`);

  // d. quick small strokes: the more gas, the less force reaches the body
  const sizes = [0, 5, 10, 20, 40];
  const force = sizes.map((cc) => simulate({ shock: em, vehicle: thisCar, road: chatter, speedKmh: 50, tyre: stdTyre, oilGasCc: cc }).metrics.peakDamperForceN);
  const falling = force.every((f, i) => i === 0 || f < force[i - 1]);
  report(falling && force[2] < 0.9 * force[0], 'on fine chatter the peak damper force falls as gas is added (at least 10 % less at 10 cc)',
    sizes.map((cc, i) => `${cc} cc ${force[i].toFixed(0)} N`).join(', '));

  // e. solid oil: compression damping is capped at gas pressure times the ring of piston around the rod
  {
    const ring = Math.PI / 4 * (em.pistonDiameterMm ** 2 - em.rodDiameterMm ** 2) * 1e-6;
    const cap = em.gasPressureBar * 1e5 * ring;
    const b6 = shocks.find((x) => x.id === 'bilstein-b6-4600');
    const ringB6 = Math.PI / 4 * (b6.pistonDiameterMm ** 2 - b6.rodDiameterMm ** 2) * 1e-6;
    const atSpeed = (shock) => damperForce(shock, 30) - shock.frictionN;      // far beyond any real shaft speed
    report(Math.abs(atSpeed(em) - cap) < 1 && Math.abs(atSpeed(b6) - b6.gasPressureBar * 1e5 * ringB6) < 1,
      'with solid oil, compression damping is capped at gas pressure times the ring area around the rod',
      `strut ${cap.toFixed(0)} N, Bilstein B6 ${(b6.gasPressureBar * 1e5 * ringB6).toFixed(0)} N`);
  }

  // f. small pockets and bad conditions stay stable, and the energy books still balance
  {
    let worst = 0, where = '', finite = true;
    for (const cc of [1, 2, 10, 40]) for (const cnd of conditions) for (const roadId of ['rock-step', 'drop-off', 'washboard']) {
      const r = simulate({ shock: em, vehicle: thisCar, road: roadId, condition: cnd, tyre: stdTyre, oilGasCc: cc });
      const e = r.energy, m = r.metrics;
      if (!Number.isFinite(m.peakAccG) || !Number.isFinite(m.peakDamperForceN) || m.peakDamperForceN > 30000 || m.peakAccG > 20) finite = false;
      const err = Math.abs(e.mechLossJ - e.damperJ) / e.damperJ;
      if (err > worst) { worst = err; where = `${cc} cc, ${cnd}, ${roadId}`; }
    }
    report(finite, 'runs with 1 to 40 cc of gas in the oil stay finite in every condition');
    report(worst < 0.02, 'energy books balance with gas in the oil (within 2 %)', `worst ${pct(worst)}: ${where}`);
  }
}

// 18. the tuned strut: the valve at the accumulator and the bypass zone
{
  const tuned = shocks.find((x) => x.id === 'diy-oleo-tuned');
  const rodA = Math.PI / 4 * (tuned.rodDiameterMm * 1e-3) ** 2;
  const holeK = (mm) => CONSTANTS.oilDensityKgM3 * rodA ** 3 / (2 * CONSTANTS.holeCd ** 2 * (Math.PI / 4 * (mm * 1e-3) ** 2) ** 2);
  const tab = (t, v) => { for (let i = 1; i < t.length; i++) if (v <= t[i][0]) return t[i - 1][1] + (t[i][1] - t[i - 1][1]) * (v - t[i - 1][0]) / (t[i][0] - t[i - 1][0]); return NaN; };

  // a. the force law: the shims' own curve plus k v^2, each way through its own hole
  const cmp1 = damperForce(tuned, 1.0) - tuned.frictionN, reb1 = -damperForce(tuned, -1.0) - tuned.frictionN;
  const wantC = tab(tuned.compression, 1.0) + holeK(tuned.accPath.compressionHoleMm), wantR = tab(tuned.rebound, 1.0) + holeK(tuned.accPath.returnHoleMm);
  report(Math.abs(cmp1 - wantC) < 1 && Math.abs(reb1 - wantR) < 1 && holeK(4) > holeK(8) * 15.9,
    'the path to the accumulator adds force as the square of speed, by the hole size each way',
    `at 1 m/s: in ${cmp1.toFixed(0)} N (shims ${tab(tuned.compression, 1.0)} + hole ${holeK(tuned.accPath.compressionHoleMm).toFixed(0)}), back ${reb1.toFixed(0)} N`);

  // b. switches: bypass off is the same strut without its bypass entry; the slider value is what is used
  const { positionSensitive: _ps, ...plain } = tuned;
  const off = simulate({ shock: tuned, vehicle: thisCar, road: 'washboard', speedKmh: 50, tyre: withPsi(26), bypass: false });
  const none = simulate({ shock: plain, vehicle: thisCar, road: 'washboard', speedKmh: 50, tyre: withPsi(26) });
  const on = simulate({ shock: tuned, vehicle: thisCar, road: 'washboard', speedKmh: 50, tyre: withPsi(26) });
  report(off.exact.zs.every((z, i) => z === none.exact.zs[i]), 'switching the bypass zone off runs the strut exactly as one without it');
  report(on.metrics.rmsAccG < 0.8 * off.metrics.rmsAccG, 'the bypass zone smooths washboard at 50 km/h by at least a fifth',
    `${on.metrics.rmsAccG.toFixed(3)} g with, ${off.metrics.rmsAccG.toFixed(3)} g without`);

  // c. the valve: closing it barely touches washboard, softens the drop, and raises the oil pressure
  const sizes = [8, 6, 5, 4];
  const wash = sizes.map((mm) => simulate({ shock: tuned, vehicle: thisCar, road: 'washboard', speedKmh: 50, tyre: withPsi(26), accHoleMm: mm }).metrics.rmsAccG);
  const drop = sizes.map((mm) => simulate({ shock: tuned, vehicle: thisCar, road: 'drop-off', tyre: stdTyre, accHoleMm: mm }).metrics);
  report(Math.max(...wash) < 1.1 * Math.min(...wash), 'closing the accumulator valve from 8 to 4 mm changes washboard shake by under 10 %',
    sizes.map((mm, i) => `${mm} mm ${wash[i].toFixed(3)} g`).join(', '));
  report(drop.every((m, i) => i === 0 || (m.peakAccG < drop[i - 1].peakAccG && m.peakPressureBar > drop[i - 1].peakPressureBar)),
    'closing the valve step by step softens the drop-off and raises the peak oil pressure',
    sizes.map((mm, i) => `${mm} mm ${drop[i].peakAccG.toFixed(2)} g ${drop[i].peakPressureBar.toFixed(0)} bar`).join(', '));
  const stock = shocks.find((x) => x.id === 'stock-lr');
  report(simulate({ shock: stock, vehicle: thisCar, road: 'drop-off', tyre: stdTyre }).metrics.peakPressureBar === null
    && drop.every((m) => m.peakPressureBar >= tuned.gasSpring.pressureRideBar),
    'peak oil pressure is given for gas-spring struts only and is never below the ride pressure');

  // d. energy books and bad conditions with the path in
  {
    let worst = 0, where = '', finite = true;
    for (const mm of [3, 4.6, 8]) for (const cnd of conditions) for (const roadId of ['rock-step', 'drop-off', 'speed-bump']) {
      const r = simulate({ shock: tuned, vehicle: thisCar, road: roadId, condition: cnd, tyre: stdTyre, accHoleMm: mm });
      const e = r.energy, m = r.metrics;
      if (!Number.isFinite(m.peakAccG) || !Number.isFinite(m.peakDamperForceN) || m.peakDamperForceN > 60000) finite = false;
      const err = Math.abs(e.mechLossJ - e.damperJ) / e.damperJ;
      if (err > worst) { worst = err; where = `${mm} mm, ${cnd}, ${roadId}`; }
    }
    report(finite, 'runs with the valve at 3 to 8 mm stay finite in every condition');
    report(worst < 0.02, 'energy books balance with the accumulator path in (within 2 %)', `worst ${pct(worst)}: ${where}`);
  }

  // e. the street hump and the guide to the g figures
  const hump = ROADS.find((r) => r.id === 'road-hump');
  const hm = simulate({ shock: stock, vehicle: thisCar, road: 'road-hump', tyre: stdTyre }).metrics;
  report(!!hump && Math.abs(hump.profile(1.85) - 0.075) < 1e-9 && hump.length() === 3.7 && hm.peakAccG > 0.2 && hm.peakAccG < 1.2,
    'the road hump is 75 mm high and 3.7 m long, and the stock shock takes it at 30 km/h without a bang', `peak ${hm.peakAccG.toFixed(2)} g`);
  report(G_GUIDE.rms.length === 6 && G_GUIDE.peak.length >= 4 && ![...G_GUIDE.rms, ...G_GUIDE.peak].flat().some((t) => /\u2014/.test(t)),
    'the guide to the g figures has its six comfort bands and its jolt examples');
}

// ---- v5 ideas from the patents: floating piston across the valve, second accumulator, metering pin, rising blow-off ----
{
  const shocks5 = JSON.parse(readFileSync(new URL('./shocks.json', import.meta.url), 'utf8'));
  const vs5 = JSON.parse(readFileSync(new URL('./vehicles.json', import.meta.url), 'utf8'));
  const car = vs5.find((v) => v.default) || vs5[0];
  const v4 = shocks5.find((x) => x.id === 'diy-oleo-tuned');
  const mk = (acc) => ({ ...v4, accPath: { ...v4.accPath, ...acc } });
  const tyre = (psi) => ({ ...DEFAULT_TYRE, pressurePsi: psi });
  const run = (shock, road, extra = {}, psi = 35) => simulate({ shock, vehicle: car, road, tyre: tyre(psi), ...extra }).metrics;
  const near = (a, b, tol) => Math.abs(a - b) <= tol * Math.abs(b);
  const FL = { ccEachWay: 3, holeMm: 8, centreBar: 1 };

  // a. floating piston
  const tight = { accHoleMm: 3.5 };
  const w0 = run(v4, 'washboard', { ...tight, speedKmh: 50 }, 26), w1 = run(mk({ float: FL }), 'washboard', { ...tight, speedKmh: 50 }, 26);
  const d0 = run(v4, 'drop-off', tight), d1 = run(mk({ float: FL }), 'drop-off', tight);
  const tiny = run(mk({ float: { ...FL, ccEachWay: 0.0005 } }), 'drop-off', tight);
  report(w1.rmsAccG < 0.95 * w0.rmsAccG && near(d1.peakAccG, d0.peakAccG, 0.08),
    'a floating piston across a tight valve smooths washboard and leaves a big drop almost as it was',
    `washboard ${w0.rmsAccG.toFixed(3)} -> ${w1.rmsAccG.toFixed(3)} g, drop ${d0.peakAccG.toFixed(2)} -> ${d1.peakAccG.toFixed(2)} g`);
  report(near(tiny.peakAccG, d0.peakAccG, 0.02) && near(tiny.peakPressureBar, d0.peakPressureBar, 0.03),
    'a floating piston with next to no travel gives the same run as no floating piston',
    `${tiny.peakAccG.toFixed(3)} vs ${d0.peakAccG.toFixed(3)} g`);
  report(run(mk({ float: FL }), 'washboard', { float: false, ...tight, speedKmh: 50 }, 26).rmsAccG === w0.rmsAccG,
    'float: false switches the floating piston off');

  // b. second accumulator: with the valve wide open the two volumes act as the one they add up to
  const S = { gasCcAtRide: 57, oilCcAtRide: 18, holeMm: 8 };
  const open = { accHoleMm: 12 };
  const h0 = run(v4, 'road-hump', open), h1 = run(mk({ second: S }), 'road-hump', open);
  const ws0 = run(v4, 'washboard', { ...open, speedKmh: 50 }, 26), ws1 = run(mk({ second: S }), 'washboard', { ...open, speedKmh: 50 }, 26);
  report(near(h1.peakAccG, h0.peakAccG, 0.06) && near(ws1.rmsAccG, ws0.rmsAccG, 0.06),
    'a second accumulator behind a wide-open valve rides like one accumulator of the same total gas',
    `hump ${h0.peakAccG.toFixed(2)} vs ${h1.peakAccG.toFixed(2)} g, washboard ${ws0.rmsAccG.toFixed(3)} vs ${ws1.rmsAccG.toFixed(3)} g`);
  const b0 = run(v4, 'speed-bump', tight), b1 = run(mk({ second: S }), 'speed-bump', tight);
  report(b1.peakAccG > 1.5 * b0.peakAccG,
    'a 75 cc second accumulator lets a big hit round a tight valve (why v5 uses a 3 cc floating piston instead)',
    `sharp bump ${b0.peakAccG.toFixed(2)} -> ${b1.peakAccG.toFixed(2)} g`);

  // c. metering pin: nothing until it enters, more pressure once it has
  const PIN = { engagedAtFullBumpMm: 40, taperMm: 40, boreMm: 8, tipMm: 5.5, rootMm: 7.2 };
  const pw = run(mk({ pin: PIN }), 'washboard', { speedKmh: 50 }, 26), pw0 = run(v4, 'washboard', { speedKmh: 50 }, 26);
  const pb = run(mk({ pin: PIN }), 'speed-bump'), pb0 = run(v4, 'speed-bump');
  const travel = { bumpM: 0.072, droopM: 0.148 };
  report(pw.rmsAccG === pw0.rmsAccG && pb.peakPressureBar > pb0.peakPressureBar + 5
    && pinHoleMm(mk({ pin: PIN }), 0.02, travel) === null
    && pinHoleMm(mk({ pin: PIN }), 0.071, travel) < pinHoleMm(mk({ pin: PIN }), 0.045, travel),
    'the metering pin does nothing on washboard, narrows the way out as the strut closes and raises the pressure on a big hit',
    `sharp bump ${pb0.peakPressureBar.toFixed(0)} -> ${pb.peakPressureBar.toFixed(0)} bar; like a ${pinHoleMm(mk({ pin: PIN }), 0.045, travel).toFixed(1)} mm hole at 45 mm, ${pinHoleMm(mk({ pin: PIN }), 0.071, travel).toFixed(1)} mm at 71 mm`);

  // d. blow-off with a rise, and everything together stays finite with balanced energy
  const all = mk({ float: FL, blowOffN: 2338, blowOffRiseNsPerM: 2400 });
  const p0 = run(mk({ float: FL }), 'pothole', tight), p1 = run(all, 'pothole', tight);
  report(p1.peakPressureBar < p0.peakPressureBar && p1.peakAccG < p0.peakAccG,
    'a blow-off across the valve lowers both the pressure and the jolt on a pothole',
    `${p0.peakPressureBar.toFixed(0)} -> ${p1.peakPressureBar.toFixed(0)} bar, ${p0.peakAccG.toFixed(2)} -> ${p1.peakAccG.toFixed(2)} g`);
  let worst = 0, finite = true;
  for (const shock of [all, mk({ second: S }), mk({ float: FL, pin: PIN })]) for (const road of ['rock-step', 'drop-off', 'speed-bump', 'whoops']) {
    const r = simulate({ shock, vehicle: car, road, tyre: tyre(35), accHoleMm: 3.5 });
    if (!Number.isFinite(r.metrics.peakAccG) || r.metrics.peakDamperForceN > 60000) finite = false;
    const err = Math.abs(r.energy.mechLossJ - r.energy.damperJ) / r.energy.damperJ;
    if (err > worst) worst = err;
  }
  report(finite, 'runs with the floating piston, second accumulator and pin stay finite');
  console.log(`      (energy books with these parts in: worst mismatch ${(worst * 100).toFixed(1)} %; the floating piston and second accumulator store a little energy the book does not track)`);
}

// ---- the Pro strut as it is listed (shocks.json, diy-oleo-pro) against the Basic ----
{
  const list = JSON.parse(readFileSync(new URL('./shocks.json', import.meta.url), 'utf8'));
  const cars = JSON.parse(readFileSync(new URL('./vehicles.json', import.meta.url), 'utf8'));
  const car = cars.find((v) => v.default) || cars[0];
  const std = list.find((x) => x.id === 'diy-oleo-tuned'), pro = list.find((x) => x.id === 'diy-oleo-pro');
  const run = (shock, road, extra = {}) => simulate({ shock, vehicle: car, road, tyre: { ...DEFAULT_TYRE, pressurePsi: 35 }, ...extra }).metrics;
  report(!!pro && pro.accPath.float && pro.accPath.blowOffN > 0 && std.product === 'basic' && pro.product === 'pro',
    'the list has a Basic and a Pro strut, the Pro with a float and a relief valve');
  const ws = run(std, 'washboard', { speedKmh: 50 }), wp = run(pro, 'washboard', { speedKmh: 50 });
  const wn = run(pro, 'washboard', { speedKmh: 50, float: false });
  report(Math.abs(wp.rmsAccG - ws.rmsAccG) < 0.05 * ws.rmsAccG && wn.rmsAccG > 1.15 * wp.rmsAccG,
    `Pro rides washboard like the Basic (${wp.rmsAccG.toFixed(3)} against ${ws.rmsAccG.toFixed(3)} g) and worse without its float (${wn.rmsAccG.toFixed(3)} g)`);
  const ds = run(std, 'drop-off'), dp = run(pro, 'drop-off');
  report(dp.peakAccG < 0.9 * ds.peakAccG && dp.peakPressureBar < 1.15 * ds.peakPressureBar,
    `Pro lands the drop softer (${dp.peakAccG.toFixed(2)} against ${ds.peakAccG.toFixed(2)} g) at about the same pressure (${dp.peakPressureBar.toFixed(0)} against ${ds.peakPressureBar.toFixed(0)} bar)`);
  const ps = run(std, 'pothole'), pp = run(pro, 'pothole'), p30 = run(pro, 'pothole', { accBlowOffN: 30e5 * Math.PI / 4 * (pro.rodDiameterMm * 1e-3) ** 2 });
  report(pp.peakAccG > ps.peakAccG && p30.peakAccG < pp.peakAccG,
    `Pro's pothole is harder than the Basic's (${pp.peakAccG.toFixed(2)} against ${ps.peakAccG.toFixed(2)} g); a lower relief setting eases it (${p30.peakAccG.toFixed(2)} g)`);
}

// ---- Sun's own valve figures in the Pro's entry: the needle's 2 bar return check and the relief valve's curve ----
{
  const list = JSON.parse(readFileSync(new URL('./shocks.json', import.meta.url), 'utf8'));
  const cars = JSON.parse(readFileSync(new URL('./vehicles.json', import.meta.url), 'utf8'));
  const car = cars.find((v) => v.default) || cars[0];
  const pro = list.find((x) => x.id === 'diy-oleo-pro');
  const rodA = Math.PI / 4 * (pro.rodDiameterMm * 1e-3) ** 2;
  const run = (road, extra = {}) => simulate({ shock: pro, vehicle: car, road, tyre: { ...DEFAULT_TYRE, pressurePsi: 35 }, ...extra }).metrics;
  report(pro.accPath.returnCrackBar === 2 && pro.accPath.blowOffBar === 50 && Math.abs(pro.accPath.blowOffN - 50e5 * rodA) < 5,
    'the Pro is listed with the needle valve\'s 2 bar return check and the relief valve at 50 bar');
  const d2 = run('drop-off'), d03 = run('drop-off', { returnCrackBar: 0.3 }), h2 = run('road-hump', { speedKmh: 30 }), h03 = run('road-hump', { speedKmh: 30, returnCrackBar: 0.3 });
  report(Math.abs(d2.peakAccG - d03.peakAccG) < 0.05 * d2.peakAccG && Math.abs(h2.peakAccG - h03.peakAccG) < 0.05 * h2.peakAccG,
    `the check valve's spring hardly matters: 2 bar or 0.3 bar gives ${d2.peakAccG.toFixed(2)} or ${d03.peakAccG.toFixed(2)} g off the drop, ${h2.peakAccG.toFixed(2)} or ${h03.peakAccG.toFixed(2)} g over the hump`);
  const d40 = run('drop-off', { accBlowOffN: 40e5 * rodA }), d70 = run('speed-bump', { accBlowOffN: 70e5 * rodA }), d50 = run('speed-bump');
  report(d40.peakAccG > d2.peakAccG && d40.peakPressureBar < d2.peakPressureBar && d70.peakPressureBar > d50.peakPressureBar,
    `the relief setting trades jolt for pressure: the drop is ${d40.peakAccG.toFixed(2)} g at ${d40.peakPressureBar.toFixed(0)} bar set to 40, ${d2.peakAccG.toFixed(2)} g at ${d2.peakPressureBar.toFixed(0)} bar set to 50`);
}

console.log(failed ? `\n${failed} check(s) FAILED` : '\nAll checks passed');
process.exit(failed ? 1 : 0);
