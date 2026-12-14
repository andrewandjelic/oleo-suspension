import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
const dir = process.argv[2];
const P = await import(pathToFileURL(dir + '/physics.js').href);
const shocks = JSON.parse(readFileSync(dir + '/shocks.json', 'utf8'));
const vs = JSON.parse(readFileSync(dir + '/vehicles.json', 'utf8'));
const vehicle = vs.find((v) => v.default) || vs[0];
const get = (id) => shocks.find((s) => s.id === id);
const v4 = get('diy-oleo-tuned');
const PIN = { engagedAtFullBumpMm: 40, taperMm: 40, boreMm: 8, tipMm: 3, rootMm: 7.2 };
const mk = (o = {}) => ({ ...v4, accPath: { ...v4.accPath, ...(o.acc || {}) }, ...(o.top || {}) });
const S75 = { gasCcAtRide: 57, oilCcAtRide: 18, holeMm: 8 }, S160 = { gasCcAtRide: 120, oilCcAtRide: 40, holeMm: 8 };
const PINB = { engagedAtFullBumpMm: 40, taperMm: 40, boreMm: 8, tipMm: 6, rootMm: 7.6 };
const F = (cc) => ({ ccEachWay: cc, holeMm: 8, centreBar: 1 });
const PINC = { engagedAtFullBumpMm: 40, taperMm: 40, boreMm: 8, tipMm: 5.5, rootMm: 7.2 };
const B = (bar, rise = 1100) => ({ blowOffN: Math.round(bar * 77.93), blowOffRiseNsPerM: rise });
const v5 = (bar, o = {}) => mk({ acc: { returnHoleMm: 4.8, float: F(3), ...B(bar), ...o } });
const rows = [
  ['stock', get('stock-lr'), {}],
  ['fox 2.0 rr', get('fox-20-rr'), {}],
  ['v4 5mm', v4, {}],
  ['v5 3.8 blow30', v5(30), { accHoleMm: 3.8 }],
  ['v5 3.5 blow30', v5(30), { accHoleMm: 3.5 }],
  ['v5 3.5 blow40', v5(40), { accHoleMm: 3.5 }],
  ['v5 3.5 blow50', v5(50), { accHoleMm: 3.5 }],
  ['v5 3.5 blow70', v5(70), { accHoleMm: 3.5 }],
  ['v5 3.2 blow40', v5(40), { accHoleMm: 3.2 }],
  ['v5 2.8 blow40', v5(40), { accHoleMm: 2.8 }],
  ['v5 3.5 blow40 no float', v5(40), { accHoleMm: 3.5, float: false }],
  ['v5 3.5 blow40 float 5cc', v5(40), { accHoleMm: 3.5, floatCc: 5 }],
];
const cases = [['washboard', 50, 26], ['washboard', 30, 26], ['road-hump', 30, 35], ['pothole', 50, 35],
  ['speed-bump', 15, 35], ['drop-off', 10, 35], ['rock-step', 5, 35], ['whoops', 10, 35]];
console.log(''.padEnd(34) + cases.map((c) => (c[0].slice(0, 7) + c[1]).padEnd(17)).join('') + 'settle  Hz');
for (const [name, sh, extra] of rows) {
  let line = name.padEnd(34);
  let settle = '', hz = '';
  for (const [road, kmh, psi] of cases) {
    const r = P.simulate({ shock: sh, vehicle, road, speedKmh: kmh, tyre: { ...P.DEFAULT_TYRE, pressurePsi: psi }, ...extra });
    const m = r.metrics;
    const v = road === 'washboard' ? m.rmsAccG.toFixed(3) : m.peakAccG.toFixed(2);
    line += `${v}${m.hitBumpStop ? '*' : ' '}${m.bottomed ? '!' : ''}${Math.round(m.peakBumpMm ?? m.maxBumpMm ?? 0)}mm${m.peakPressureBar ? '/' + m.peakPressureBar.toFixed(0) + 'b' : ''}`.padEnd(17);
    if (road === 'road-hump') { settle = (m.settleTimeS ?? m.settleS ?? 0).toFixed(2); hz = r.static.bodyFrequencyHz.toFixed(2); }
  }
  console.log(line + settle + '  ' + hz);
}
