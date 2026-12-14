// Tuning calculator for the oleo strut: gas spring, shared load with the coil, accumulator pre-charge and a
// first damping target, for one corner of the car. All figures at 20 °C unless a line says otherwise.
//
//   gas force         F = P x A_rod                       the rod's section is the only area the gas pushes on
//   pressure in use   P(x) = P_ride x (V_ride / (V_ride - A_rod x)) ^ n      x = bump travel, n = 1.3 (fast)
//   gas rate at ride  k = n x P x A_rod^2 / V_ride
//   pre-charge        p0 = P_ride x V_ride / V0            (slow fill, constant temperature, absolute pressures)
//   charge at droop   the same law to the gas volume with the wheel hanging: what the gauge is set to
//   damping           c = zeta x 2 sqrt(k m)               split 3 : 1 rebound : compression

const N_FAST = 1.3;            // nitrogen squeezed quickly: between isothermal (1.0) and adiabatic (1.4)
const G = 9.80665;
const T0 = 293.15;             // 20 °C
const ATM = 1.013;             // bar: the two set-on-a-gauge figures use absolute pressure in the gas law
const T_HOT = 353.15;          // 80 °C: a hard-worked damper, and the HYDAC diaphragm's upper limit
const FOX_FILL_BAR = 34.5;     // Fox's stated fill limit for its air shocks, 500 psi
const HYDAC_BAR = 210;
const HYDAC_RATIO = 8;         // permitted p2 : p0 for the welded SBO210
const REF_SPEED = 0.52;        // m/s: the speed Bilstein's valving codes are quoted at
const RODS = [[30.0, '30 mm (metric chrome bar)'], [31.5, '31.5 mm (Fox 1-1/4 in air shock shaft)'],
  [35.0, '35 mm'], [38.1, '38.1 mm (1-1/2 in)'], [41.3, '41.3 mm (1-5/8 in)'], [44.45, '44.5 mm (1-3/4 in)']];
const CHAMBERS = [[160, 'HYDAC 0.16 l'], [320, 'HYDAC 0.32 l'], [500, 'HYDAC 0.5 l'], [750, 'HYDAC 0.75 l'],
  [0, 'In the strut body (no accumulator)']];
const SERIES = [
  { key: 'total', name: 'Total', color: '#0072B2', dash: '' },
  { key: 'gas', name: 'Gas spring', color: '#D55E00', dash: '9 4' },
  { key: 'coil', name: 'Coil', color: '#009E73', dash: '2 3' },
];
const STACKS = [      // first shim thickness to try for a rebound force at 0.52 m/s; not a prediction
  [1500, '0.008 in (0.20 mm)'], [2200, '0.010 in (0.25 mm)'], [3000, '0.012 in (0.30 mm)'], [Infinity, '0.015 in (0.38 mm)']];

const fmt = (v, d = 0) => v.toLocaleString('en-US', { maximumFractionDigits: d, minimumFractionDigits: d });
const lbin = (nmm) => nmm * 5.7101;
const psi = (bar) => bar * 14.5038;

export function solve(inp) {
  const area = Math.PI * (inp.rodMm / 2) ** 2;                       // mm2
  const weight = (inp.sprungKg + inp.loadKg) * G;                    // N on this corner's spring
  const coil = inp.coilKept ? inp.coilNmm : 0;
  const pRide = inp.coilKept ? inp.pressureBar : weight / area * 10; // bar (N/mm2 x 10)
  const gasRide = pRide / 10 * area;
  const vRide = inp.gasCc * 1000;                                    // mm3
  const coilRide = weight - gasRide;                                 // what is left for the coil
  const pAt = (x, n = N_FAST, t = T0) => {
    const v = vRide - area * x;
    return v > 0 ? pRide * (t / T0) * (vRide / v) ** n : Infinity;
  };
  const gasAt = (x, n, t) => pAt(x, n, t) / 10 * area;
  const coilAt = (x) => (coil ? Math.max(0, coilRide + coil * x) : 0);
  const gasRate = N_FAST * (pRide / 10) * area * area / vRide;        // N/mm
  const rate = gasRate + coil;
  const mass = inp.sprungKg + inp.loadKg;
  const freq = Math.sqrt(rate * 1000 / mass) / (2 * Math.PI);
  // how far the corner rises when everything is at 80 °C (slow change: constant-temperature law at the new temperature)
  let lo = -inp.droopMm, hi = 0;
  for (let i = 0; i < 50; i++) {
    const mid = (lo + hi) / 2;
    if (gasAt(mid, 1.0, T_HOT) + coilAt(mid) > weight) hi = mid; else lo = mid;
  }
  const hotRise = -(lo + hi) / 2;
  const v0 = inp.chamberCc * 1000;
  const vDroop = vRide + area * inp.droopMm;
  const precharge = v0 ? (pRide + ATM) * vRide / v0 - ATM : null;
  const chargeDroop = (pRide + ATM) * vRide / vDroop - ATM;          // slow fill with the wheel hanging, oil already in
  const cCrit = 2 * Math.sqrt(rate * 1000 * mass);                   // N s/m
  const c = inp.zeta * cCrit;
  const out = {
    area, weight, pRide, gasRide, coilRide, share: gasRide / weight, gasRate, coil, rate, freq,
    pBump: pAt(inp.bumpMm), pDroop: pAt(-inp.droopMm), pHot: pRide * T_HOT / T0, hotRise,
    forceBump: gasAt(inp.bumpMm) + coilAt(inp.bumpMm), forceDroop: gasAt(-inp.droopMm) + coilAt(-inp.droopMm),
    precharge, chargeDroop, vDroop, v0, oilSwept: area * (inp.bumpMm + inp.droopMm) / 1000,
    cCrit, cRebound: 1.5 * c, cCompression: 0.5 * c, fRebound: 1.5 * c * REF_SPEED, fCompression: 0.5 * c * REF_SPEED,
    gasAt, coilAt, pAt, warnings: [],
  };
  const w = out.warnings;
  if (!inp.coilKept && pRide > FOX_FILL_BAR) w.push(`With no coil this rod needs ${fmt(pRide)} bar at ride height, above the ${fmt(FOX_FILL_BAR, 1)} bar (500 psi) Fox allows in its air shocks. Use a bigger rod or keep a coil.`);
  if (inp.coilKept && pRide > FOX_FILL_BAR) w.push(`Ride pressure is above the ${fmt(FOX_FILL_BAR, 1)} bar (500 psi) Fox allows in its air shocks, whose seals and seal head this design uses.`);
  if (inp.coilKept && coilRide < 0) w.push('The gas alone carries more than the corner weighs: the corner would sit above ride height. Lower the pressure.');
  if (!Number.isFinite(out.pBump)) w.push('The rod displaces more oil than there is gas: the strut goes solid before full bump. Use more gas volume.');
  else if (out.pBump > HYDAC_BAR) w.push(`Pressure at full bump (${fmt(out.pBump)} bar) is above the accumulator's ${HYDAC_BAR} bar rating.`);
  else if (out.pBump > 3 * FOX_FILL_BAR) w.push(`Pressure at full bump is ${fmt(out.pBump)} bar. Fox gives no pressure rating for the seal head and tube; anything built for this has to be water tested at 1.5 times that.`);
  if (v0 && vDroop > v0 * 0.98) w.push(`At full droop the gas would need ${fmt(vDroop / 1000)} cc but the accumulator holds ${fmt(v0 / 1000)} cc: it empties and the valve plate shuts before full droop. Use less gas at ride height or a bigger accumulator.`);
  if (v0 && precharge && Number.isFinite(out.pBump) && out.pBump / precharge > HYDAC_RATIO) w.push(`Full-bump pressure is ${fmt(out.pBump / precharge, 1)} times the pre-charge; HYDAC permits ${HYDAC_RATIO} : 1 for this accumulator.`);
  if (out.hotRise > 25) w.push(`Hot (80 °C) the corner rises about ${fmt(out.hotRise)} mm. A coil carrying part of the load cuts this down.`);
  if (freq > 1.9) w.push(`A ride frequency of ${fmt(freq, 2)} Hz is harsh for a road car; more gas volume lowers it.`);
  return out;
}

function h(tag, attrs = {}, ...kids) {
  const svg = ['svg', 'path', 'line', 'text', 'g', 'rect', 'circle'].includes(tag);
  const node = svg ? document.createElementNS('http://www.w3.org/2000/svg', tag) : document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === 'text') node.textContent = v; else if (k === 'class') node.setAttribute('class', v); else node.setAttribute(k, v);
  }
  for (const kid of kids) if (kid != null) node.append(kid);
  return node;
}

function field(label, control, hint) {
  return h('label', { class: 'c-field' }, h('span', { class: 'c-label', text: label }), control,
    hint ? h('span', { class: 'c-hint', text: hint }) : null);
}

function range(min, max, step, value, show) {
  const input = h('input', { type: 'range', min, max, step, value });
  const out = h('output');
  const wrap = h('span', { class: 'c-range' }, input, out);
  const paint = () => { out.textContent = show(Number(input.value)); };
  input.addEventListener('input', paint);
  paint();
  return { wrap, input, paint };
}

function drawChart(svg, tip, inp, out) {
  const W = 720, H = 372, m = { l: 62, r: 96, t: 30, b: 44 };
  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.replaceChildren();
  const xs = [];
  for (let x = -inp.droopMm; x <= inp.bumpMm + 1e-9; x += 2) xs.push(x);
  const rows = xs.map((x) => {
    const gas = out.gasAt(x), coil = out.coilAt(x);
    return { x, gas, coil, total: gas + coil };
  }).filter((r) => Number.isFinite(r.gas));
  const yMax = Math.max(out.weight * 1.6, ...rows.map((r) => r.total)) * 1.05;
  const yTop = Math.min(yMax, out.weight * 6);
  const sx = (x) => m.l + (x + inp.droopMm) / (inp.bumpMm + inp.droopMm) * (W - m.l - m.r);
  const sy = (y) => H - m.b - Math.min(y, yTop) / yTop * (H - m.t - m.b);
  const step = [500, 1000, 2000, 2500, 5000, 10000].find((s) => yTop / s <= 6) || 20000;
  for (let y = 0; y <= yTop; y += step) {
    svg.append(h('line', { x1: m.l, x2: W - m.r, y1: sy(y), y2: sy(y), class: 'c-grid' }),
      h('text', { x: m.l - 8, y: sy(y) + 4, class: 'c-tick', 'text-anchor': 'end', text: fmt(y) }));
  }
  for (let x = Math.ceil(-inp.droopMm / 50) * 50; x <= inp.bumpMm; x += 50) {
    svg.append(h('text', { x: sx(x), y: H - m.b + 18, class: 'c-tick', 'text-anchor': 'middle', text: x === 0 ? 'ride' : fmt(x) }));
  }
  svg.append(h('line', { x1: sx(0), x2: sx(0), y1: m.t, y2: H - m.b, class: 'c-grid' }),
    h('line', { x1: m.l, x2: W - m.r, y1: sy(out.weight), y2: sy(out.weight), class: 'c-ref' }),
    h('text', { x: m.l + 6, y: sy(out.weight) - 6, class: 'c-tick', text: 'corner weight' }),
    h('text', { x: (m.l + W - m.r) / 2, y: H - 6, class: 'c-axis', 'text-anchor': 'middle', text: 'Wheel travel from ride height, mm (droop is negative)' }),
    h('text', { x: 14, y: 13, class: 'c-axis', text: 'Force at the strut, N' }));
  const ends = [];
  for (const s of SERIES) {
    if (s.key === 'coil' && !out.coil) continue;
    if (s.key === 'total' && !out.coil) continue;
    const d = rows.map((r, i) => `${i ? 'L' : 'M'}${sx(r.x).toFixed(1)} ${sy(r[s.key]).toFixed(1)}`).join(' ');
    svg.append(h('path', { d, fill: 'none', stroke: s.color, 'stroke-width': 2, 'stroke-dasharray': s.dash, 'stroke-linejoin': 'round' }));
    ends.push({ s, y: sy(rows[rows.length - 1][s.key]) });
  }
  ends.sort((a, b) => a.y - b.y);
  for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 14) ends[i].y = ends[i - 1].y + 14;
  for (const e of ends) svg.append(h('text', { x: W - m.r + 8, y: e.y + 4, class: 'c-end', text: e.s.name }));
  // hover: a crosshair and the three values at that travel
  const cross = h('line', { y1: m.t, y2: H - m.b, class: 'c-cross', visibility: 'hidden' });
  const hit = h('rect', { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: 'transparent' });
  svg.append(cross, hit);
  const move = (ev) => {
    const box = svg.getBoundingClientRect();
    const px = (ev.clientX - box.left) / box.width * W;
    const x = Math.max(-inp.droopMm, Math.min(inp.bumpMm, (px - m.l) / (W - m.l - m.r) * (inp.bumpMm + inp.droopMm) - inp.droopMm));
    const gas = out.gasAt(x), coil = out.coilAt(x);
    cross.setAttribute('x1', sx(x)); cross.setAttribute('x2', sx(x)); cross.setAttribute('visibility', 'visible');
    tip.hidden = false;
    tip.replaceChildren(h('strong', { text: Math.abs(x) < 1 ? 'Ride height' : x > 0 ? `${fmt(x)} mm bump` : `${fmt(-x)} mm droop` }),
      h('span', { text: `Gas ${Number.isFinite(gas) ? fmt(gas) : 'solid'} N at ${Number.isFinite(gas) ? fmt(out.pAt(x)) : '-'} bar` }),
      out.coil ? h('span', { text: `Coil ${fmt(coil)} N` }) : null,
      out.coil ? h('span', { text: `Total ${Number.isFinite(gas) ? fmt(gas + coil) : '-'} N` }) : null);
    tip.style.left = `${Math.min(box.width - 190, Math.max(0, (sx(x) / W) * box.width + 12))}px`;
  };
  hit.addEventListener('pointermove', move);
  hit.addEventListener('pointerleave', () => { cross.setAttribute('visibility', 'hidden'); tip.hidden = true; });
}

export async function mountCalc(host, base = new URL('.', import.meta.url)) {
  host.classList.add('calc');
  const vehicles = await fetch(new URL('bench/vehicles.json', base)).then((r) => r.json());
  const vSel = h('select');
  for (const v of vehicles) vSel.append(h('option', { value: v.id, text: v.name }));
  const load = range(0, 400, 10, 0, (v) => `${v} kg`);
  const coilSel = h('select', {}, h('option', { value: 'kept', text: 'Kept: the strut shares the load' }),
    h('option', { value: 'removed', text: 'Removed: the strut carries everything' }));
  const coilRate = range(10, 80, 0.5, 32, (v) => `${fmt(v, 1)} N/mm (${fmt(lbin(v))} lb/in)`);
  const rodSel = h('select');
  for (const [d, name] of RODS) rodSel.append(h('option', { value: d, text: name }));
  rodSel.value = 31.5;
  const pressure = range(0, 34, 0.5, 25, (v) => `${fmt(v, 1)} bar (${fmt(psi(v))} psi)`);
  const chamber = h('select');
  for (const [cc, name] of CHAMBERS) chamber.append(h('option', { value: cc, text: name }));
  chamber.value = 320;
  const gas = range(80, 700, 10, 190, (v) => `${v} cc`);
  const zeta = range(0.2, 0.45, 0.01, 0.3, (v) => fmt(v, 2));
  const form = h('form', { class: 'c-form' },
    field('Corner', vSel),
    field('Added load on this corner', load.wrap, 'Passengers, roof tent, tools: the share that lands on this wheel.'),
    field('Coil spring', coilSel),
    field('Coil rate', coilRate.wrap),
    field('Rod diameter', rodSel, 'The rod is the spring: a thicker rod carries more at the same pressure.'),
    field('Gas pressure at ride height', pressure.wrap, 'Set by how much oil is pumped in once the gas is charged.'),
    field('Gas chamber', chamber),
    field('Gas volume at ride height', gas.wrap, 'Less gas makes the spring stiffer and the rise towards full bump steeper.'),
    field('Damping ratio aimed for', zeta.wrap, '0.25 to 0.35 suits a road-and-trail 4x4.'));
  form.addEventListener('submit', (ev) => ev.preventDefault());
  const tiles = h('div', { class: 'c-tiles' });
  const warn = h('ul', { class: 'c-warn' });
  const svg = h('svg', { class: 'c-chart', role: 'img', 'aria-label': 'Force against wheel travel for the gas spring, the coil and both together' });
  const tip = h('div', { class: 'c-tip', hidden: '' });
  const legend = h('p', { class: 'c-legend' });
  const table = h('table', { class: 'c-table' });
  const valving = h('div', { class: 'c-valving' });
  const figure = h('figure', { class: 'c-figure' }, h('figcaption', { text: 'Force against wheel travel, 20 °C, fast movement (n = 1.3)' }),
    h('div', { class: 'c-plot' }, svg, tip), legend);
  host.append(form, h('div', { class: 'c-out' }, tiles, warn, figure,
    h('h4', { text: 'What the gas volume does' }), h('div', { class: 'c-scroll' }, table), h('h4', { text: 'Damping to aim for' }), valving));

  function read() {
    const v = vehicles.find((x) => x.id === vSel.value);
    return {
      sprungKg: v.sprungKg, bumpMm: v.bumpTravelMm, droopMm: v.droopTravelMm, loadKg: Number(load.input.value),
      coilKept: coilSel.value === 'kept', coilNmm: Number(coilRate.input.value), rodMm: Number(rodSel.value),
      pressureBar: Number(pressure.input.value), chamberCc: Number(chamber.value), gasCc: Number(gas.input.value),
      zeta: Number(zeta.input.value), vehicle: v,
    };
  }

  function tile(label, value, note) {
    return h('div', { class: 'c-tile' }, h('span', { class: 'c-tile-label', text: label }), h('strong', { text: value }),
      note ? h('span', { class: 'c-tile-note', text: note }) : null);
  }

  function update() {
    const inp = read();
    coilRate.input.disabled = !inp.coilKept;
    pressure.input.disabled = !inp.coilKept;
    const out = solve(inp);
    const solid = !Number.isFinite(out.pBump);
    tiles.replaceChildren(
      tile('Gas force at ride height', `${fmt(out.gasRide)} N`, `${fmt(out.gasRide / G)} kg, ${fmt(out.share * 100)} % of the corner's ${fmt(out.weight / G)} kg`),
      tile('Pressure at ride height', `${fmt(out.pRide, 1)} bar`, `${fmt(psi(out.pRide))} psi; ${fmt(out.pHot, 1)} bar at 80 °C`),
      tile('Pressure at full bump', solid ? 'solid' : `${fmt(out.pBump)} bar`, solid ? 'no gas left' : `${fmt(psi(out.pBump))} psi; ${fmt(out.pDroop, 1)} bar at full droop`),
      tile('Spring rate at ride height', `${fmt(out.rate, 1)} N/mm`, `${fmt(lbin(out.rate))} lb/in: gas ${fmt(out.gasRate, 1)}${out.coil ? ` + coil ${fmt(out.coil, 1)}` : ''}`),
      tile('Ride frequency', `${fmt(out.freq, 2)} Hz`, 'body bounce on this corner, tyre left out'),
      tile('Force at full bump', solid ? 'solid' : `${fmt(out.forceBump / out.weight, 1)} × weight`, solid ? '' : `${fmt(out.forceBump)} N at ${inp.bumpMm} mm`),
      tile('Charge with the wheel hanging', `${fmt(out.chargeDroop, 1)} bar`, `${fmt(psi(out.chargeDroop))} psi of nitrogen at full droop, oil already in`),
      tile('Equal to a dry pre-charge of', out.precharge ? `${fmt(out.precharge, 1)} bar` : 'none', out.precharge ? `${fmt(psi(out.precharge))} psi with no oil in the accumulator` : 'gas sits on the oil in the body'),
      tile('Rise when hot', `${fmt(out.hotRise)} mm`, 'ride height at 80 °C against 20 °C'),
    );
    warn.replaceChildren(...out.warnings.map((t) => h('li', { text: t })));
    warn.hidden = !out.warnings.length;
    drawChart(svg, tip, inp, out);
    legend.replaceChildren(...SERIES.filter((s) => out.coil || s.key === 'gas').map((s) => h('span', {},
      h('svg', { class: 'c-key', viewBox: '0 0 34 8' }, h('line', { x1: 1, x2: 33, y1: 4, y2: 4, stroke: s.color, 'stroke-width': 2, 'stroke-dasharray': s.dash })),
      s.name)));
    table.replaceChildren(h('thead', {}, h('tr', {}, ...['Gas at ride height', 'Rate from the gas', 'Full droop', 'Ride height', 'Full bump', 'Pre-charge'].map((t) => h('th', { text: t })))));
    const body = h('tbody');
    for (const cc of [120, 190, 250, 320, 500]) {
      const o = solve({ ...inp, gasCc: cc });
      const cells = [`${cc} cc`, `${fmt(o.gasRate, 1)} N/mm (${fmt(lbin(o.gasRate))} lb/in)`, `${fmt(o.gasAt(-inp.droopMm) / G)} kg`,
        `${fmt(o.gasRide / G)} kg`, Number.isFinite(o.pBump) ? `${fmt(o.gasAt(inp.bumpMm) / G)} kg` : 'solid',
        o.precharge ? (o.vDroop > o.v0 ? 'too small' : `${fmt(o.precharge, 1)} bar`) : '-'];
      const tr = h('tr', cc === inp.gasCc ? { class: 'c-now' } : {}, ...cells.map((t) => h('td', { text: t })));
      body.append(tr);
    }
    table.append(body, h('caption', { text: `Load the gas alone carries on the ${fmt(inp.rodMm, 1)} mm rod at ${fmt(out.pRide, 1)} bar ride pressure, ${inp.vehicle.name.toLowerCase()}.` }));
    const stack = STACKS.find(([limit]) => out.fRebound < limit)[1];
    valving.replaceChildren(
      h('p', { text: `Critical damping for ${fmt(inp.sprungKg + inp.loadKg)} kg on ${fmt(out.rate, 1)} N/mm is ${fmt(out.cCrit)} N·s/m. At a ratio of ${fmt(inp.zeta, 2)}, split three to one between rebound and compression:` }),
      h('ul', {},
        h('li', { text: `Rebound ${fmt(out.cRebound)} N·s/m, about ${fmt(out.fRebound)} N at ${REF_SPEED} m/s.` }),
        h('li', { text: `Compression ${fmt(out.cCompression)} N·s/m, about ${fmt(out.fCompression)} N at ${REF_SPEED} m/s.` }),
        h('li', { text: `In Bilstein's code that is roughly ${fmt(out.fRebound / 10)}/${fmt(out.fCompression / 10)}. Their Defender-sized catalogue valvings are 255/70 and 360/80.` }),
        h('li', { text: `First rebound stack to try: ${stack} leaves in the pyramid drawn in the model. This is a starting point to be checked on a shock dyno or by driving, not a prediction.` })),
      h('p', { class: 'c-note', text: 'Real shim stacks are digressive: stiffer than this at low speed and softer at high speed. With the big rod most of the compression flow leaves through the rod to the accumulator, so a restrictor or clicker at the accumulator port is the easy place to tune compression.' }));
  }

  function preset() {
    const v = vehicles.find((x) => x.id === vSel.value);
    coilRate.input.value = v.coilRateNmm;
    coilRate.paint();
    update();
  }
  vSel.addEventListener('change', preset);
  form.addEventListener('input', update);
  form.addEventListener('change', update);
  preset();
  return { read, update };
}
