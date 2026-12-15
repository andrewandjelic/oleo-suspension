// Writes the bench's own roads, as the tyre feels them, for the deeper strut model (strut_model.py):
//   roads/<case>.f64   road height under the wheel, metres, sampled at RATE Hz (the bench's contact-patch average)
//   cases.json         one entry per case: the file, the speed, the tyre, the corner, the scoring window,
//                      and what the page's bench gives for each shock on it (the figures to compare with)
// Run:  node oleo_suspension/sim/export_roads.mjs
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
const bench = path.join(here, '..', 'web', 'bench');
const P = await import(pathToFileURL(path.join(bench, 'physics.js')).href);
const shocks = JSON.parse(readFileSync(path.join(bench, 'shocks.json'), 'utf8'));
const vehicles = JSON.parse(readFileSync(path.join(bench, 'vehicles.json'), 'utf8'));
const vehicle = vehicles.find((v) => v.default);
const RATE = 20000;
const TWO_PI = 2 * Math.PI;
const tyreOf = (psi) => ({ widthMm: 235, aspect: 85, rimIn: 16, pressurePsi: psi });
const ripple = (amp, pitch, len, id) => ({ id, name: id, defaultSpeedKmh: 50, endHeightM: 0, length: () => len,
  profile: (s) => (s <= 0 || s >= len) ? 0 : amp / 2 * (1 - Math.cos(TWO_PI * s / pitch)) * Math.min(1, s / 1, (len - s) / 1) });

const CASES = [
  ['washboard-30-26', 'washboard', 30, 26], ['washboard-50-26', 'washboard', 50, 26], ['washboard-50-35', 'washboard', 50, 35],
  ['washboard-20-35', 'washboard', 20, 35], ['washboard-70-26', 'washboard', 70, 26],
  ['chatter-50-35', ripple(0.006, 0.3, 40, 'chatter'), 50, 35], ['chatter-80-35', ripple(0.006, 0.3, 40, 'chatter'), 80, 35],
  ['ripple-80-35', ripple(0.003, 1.5, 60, 'ripple'), 80, 35],
  ['road-hump', 'road-hump', null, 35], ['pothole', 'pothole', null, 35], ['speed-bump', 'speed-bump', null, 35],
  ['drop-off', 'drop-off', null, 35], ['rock-step', 'rock-step', null, 35], ['whoops', 'whoops', null, 35],
  ['cattle-grid', 'cattle-grid', null, 35],
];
// node export_roads.mjs sweep  writes cases_sweep.json instead: the same obstacles over a range of speeds
const SWEEP = process.argv[2] === 'sweep';
if (SWEEP) {
  CASES.length = 0;
  for (const k of [10, 15, 20, 30, 40, 50]) CASES.push([`speed-bump@${k}`, 'speed-bump', k, 35]);
  for (const k of [15, 20, 30, 50, 70]) CASES.push([`pothole@${k}`, 'pothole', k, 35]);
  for (const k of [5, 10, 15, 20]) CASES.push([`rock-step@${k}`, 'rock-step', k, 35]);
  for (const k of [10, 20, 30]) CASES.push([`whoops@${k}`, 'whoops', k, 35]);
  for (const k of [5, 10, 20]) CASES.push([`drop-off@${k}`, 'drop-off', k, 35]);
  for (const k of [20, 30, 40]) CASES.push([`road-hump@${k}`, 'road-hump', k, 35]);
  for (const k of [15, 20, 25, 30, 40, 50]) CASES.push([`washboard@${k}`, 'washboard', k, 35]);
}
const SHOCKS = ['stock-lr', 'fox-20-rr', 'bilstein-b6-4600', 'diy-oleo-tuned', 'diy-oleo-pro'];

function felt(road, speed, tyreRadius, contactLength, duration, leadIn) {
  // the same contact-patch average as physics.js roadGrid(), on a finer grid
  const n = Math.round(duration * RATE) + 1;
  const hh = 1 / RATE, ds = speed * hh;
  const w = contactLength / 2 / ds, m = Math.ceil(w) + 1;
  const p = { speed, tyreRadius };
  const ext = new Float64Array(n + 2 * m);
  for (let k = 0; k < ext.length; k++) ext[k] = road.profile(speed * ((k - m) * hh - leadIn), p);
  const cum = new Float64Array(ext.length);
  for (let k = 1; k < ext.length; k++) cum[k] = cum[k - 1] + 0.5 * (ext[k - 1] + ext[k]);
  const cumAt = (u) => { const i = Math.floor(u), f = u - i; return cum[i] + f * (ext[i] + 0.5 * f * (ext[i + 1] - ext[i])); };
  const z = new Float64Array(n);
  for (let i = 0; i < n; i++) z[i] = (cumAt(i + m + w) - cumAt(i + m - w)) / (2 * w);
  return z;
}

const out = { rateHz: RATE, vehicle, constants: { ...P.CONSTANTS, G: P.G }, shocks: {}, cases: [] };
for (const id of SHOCKS) out.shocks[id] = shocks.find((s) => s.id === id);
for (const [name, roadId, kmh, psi] of CASES) {
  const road = P.roadById(roadId);
  const tyre = tyreOf(psi);
  const ref = {};
  let meta = null;
  for (const id of SHOCKS) {
    const r = P.simulate({ shock: out.shocks[id], vehicle, road, ...(kmh ? { speedKmh: kmh } : {}), tyre });
    const m = r.metrics;
    meta = r.meta;
    ref[id] = { rmsAccG: m.rmsAccG, peakAccG: m.peakAccG, peakBumpMm: m.peakBumpMm, peakDroopMm: m.peakDroopMm, settleS: m.settleS,
      peakPressureBar: m.peakPressureBar, airShare: m.airShare, cavitationS: m.cavitationS, hitBumpStop: m.hitBumpStop,
      peakShaftSpeedMs: m.peakShaftSpeedMs, energyJ: m.energyJ, sagMm: r.static.sagMm };
  }
  const z = felt(road, meta.speedMs, meta.tyreRadiusM, meta.contactLengthM, meta.durationS, P.CONSTANTS.leadInS);
  writeFileSync(path.join(here, 'roads', name + '.f64'), Buffer.from(z.buffer));
  out.cases.push({ name, file: `roads/${name}.f64`, samples: z.length, speedKmh: meta.speedKmh, psi,
    durationS: meta.durationS, scoredFromS: meta.scoredFromS, scoredToS: meta.scoredToS, tObstacleEndS: meta.tObstacleEndS,
    roadEndHeightM: meta.roadEndHeightM, tyreRateNmm: meta.tyreRateNmm, tyreDampingNsPerM: meta.tyreDampingNsPerM,
    staticTyreDeflectionM: meta.staticTyreDeflectionM, bench: ref });
  console.log(name.padEnd(18), `${meta.speedKmh} km/h`, `${meta.durationS.toFixed(2)} s`, 'basic rms', ref['diy-oleo-tuned'].rmsAccG.toFixed(3), 'pro', ref['diy-oleo-pro'].rmsAccG.toFixed(3), 'stock', ref['stock-lr'].rmsAccG.toFixed(3));
}
writeFileSync(path.join(here, SWEEP ? 'cases_sweep.json' : 'cases.json'), JSON.stringify(out, null, 1));
