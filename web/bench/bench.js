// Shock bench UI. Vanilla ES module, canvas 2D, no dependencies.
//
//   import { mount } from './bench/bench.js';
//   mount(document.getElementById('bench'), { base: './bench/' });
//
// mount() returns a promise of { destroy, getState }.

import {
  simulate, ROADS, roadById, CONDITIONS, CONSTANTS, SCORE_FORMULAS, G_GUIDE, dynoCurve, nmmToLbIn,
  TYRE_SIZES, TYRE_PRESSURE_PRESETS, DEFAULT_TYRE, tyreModel, psiToBar, G,
} from './physics.js';

const OPENING_ROAD = ROADS.find((r) => r.id === 'road-hump') || ROADS[0];

const MAX_SHOCKS = 5;

// Five line styles, each a colour plus a dash pattern, so no line is told apart by colour alone.
// The set passes the colour-vision checks for every pair on a white page.
const STYLES = [
  { color: '#0072B2', dash: [], word: 'solid' },
  { color: '#D55E00', dash: [9, 4], word: 'dashed' },
  { color: '#009E73', dash: [2, 3], word: 'dotted' },
  { color: '#882255', dash: [10, 3, 2, 3], word: 'dash-dot' },
  { color: '#E69F00', dash: [14, 3, 2, 3, 2, 3], word: 'dash-dot-dot' },
];

const INK = '#141615', INK2 = '#5a605d', RULE = '#d9dcd9', BG = '#ffffff', WASH = '#eef0ee';

const QUALITY_WORDS = {
  'published': 'published data',
  'scaled from published': 'scaled from published data',
  'estimated from class': 'estimate (class-typical)',
  'estimated': 'estimate',
};

// where each quick pressure figure comes from (see TYRE_PRESSURE_PRESETS in physics.js)
const PRESSURE_BASIS = {
  'common practice': 'common practice',
  handbook: 'Land Rover tyre pressure table, Defender 110, normal load',
  guide: 'a published 4x4 guide, not maker\'s advice',
};

let instanceCount = 0;

// ---------------------------------------------------------------------------------------------
// small helpers
// ---------------------------------------------------------------------------------------------

function el(tag, props, ...kids) {
  const e = document.createElement(tag);
  if (props) {
    for (const k of Object.keys(props)) {
      const v = props[k];
      if (v == null || v === false) continue;
      if (k === 'class') e.className = v;
      else if (k === 'text') e.textContent = v;
      else if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
      else e.setAttribute(k, v === true ? '' : String(v));
    }
  }
  for (const kid of kids.flat(Infinity)) {
    if (kid == null || kid === false) continue;
    e.append(kid);
  }
  return e;
}

function swatch(style, width = 36) {
  const NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('width', String(width));
  svg.setAttribute('height', '10');
  svg.setAttribute('viewBox', `0 0 ${width} 10`);
  svg.setAttribute('class', 'sb-swatch');
  svg.setAttribute('aria-hidden', 'true');
  const line = document.createElementNS(NS, 'line');
  line.setAttribute('x1', '1'); line.setAttribute('x2', String(width - 1));
  line.setAttribute('y1', '5'); line.setAttribute('y2', '5');
  line.setAttribute('stroke', style.color);
  line.setAttribute('stroke-width', '2.5');
  if (style.dash.length) line.setAttribute('stroke-dasharray', style.dash.join(' '));
  svg.append(line);
  return svg;
}

function qualityBadge(q) {
  return el('span', { class: 'sb-badge', 'data-quality': q, text: QUALITY_WORDS[q] || q });
}

function niceStep(span, target) {
  const raw = span / Math.max(1, target);
  const pow = Math.pow(10, Math.floor(Math.log10(raw)));
  const f = raw / pow;
  return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * pow;
}

function ticks(min, max, target) {
  const step = niceStep(max - min, target);
  const out = [];
  for (let v = Math.ceil(min / step - 1e-9) * step; v <= max + step * 1e-9; v += step) {
    out.push(Math.abs(v) < step * 1e-9 ? 0 : v);
  }
  return { step, values: out };
}

function fmt(v, digits = 0) {
  if (v == null || !Number.isFinite(v)) return '-';
  const s = v.toFixed(digits);
  return s === '-0' || /^-0\.0+$/.test(s) ? s.slice(1) : s;
}

function fmtTick(v, step) {
  const d = step >= 1 ? 0 : Math.min(3, Math.ceil(-Math.log10(step) - 1e-9));
  return fmt(v, d);
}

/**
 * A fixed axis range for a whole run: lo and hi pushed out to round numbers, with the tick step.
 * The traces use it once per set of runs, before the replay starts, so an axis never rescales.
 */
// Sun's curve for the NCCB needle valve: flow at 7 bar against turns open. The bench's "hole" is the
// hole that passes the same flow (20 l/min at 7 bar is a 3.9 mm hole), so this gives the turns for a hole.
const NEEDLE_TURNS = [[0.5, 0], [1, 1], [2, 5.5], [3, 11], [4, 16], [4.7, 20], [5, 20.5]];
function needleTurns(holeMm) {
  const q = 20 * (holeMm / 3.9) ** 2;
  for (let i = 1; i < NEEDLE_TURNS.length; i++) {
    const [t0, q0] = NEEDLE_TURNS[i - 1], [t1, q1] = NEEDLE_TURNS[i];
    if (q <= q1) return t0 + (t1 - t0) * Math.max(0, q - q0) / (q1 - q0);
  }
  return 5;
}

export function niceRange(lo, hi, target = 4) {
  if (!Number.isFinite(lo) || !Number.isFinite(hi)) { lo = 0; hi = 1; }
  if (hi - lo < 1e-9) hi = lo + 1;
  const step = niceStep(hi - lo, target);
  const min = Math.floor(lo / step + 1e-9) * step;
  const max = Math.ceil(hi / step - 1e-9) * step;
  return { min: Math.abs(min) < step * 1e-9 ? 0 : min, max: Math.abs(max) < step * 1e-9 ? 0 : max, step };
}

// Live flags. A flag that comes and goes many times a second (a wheel hopping on corrugations)
// is held for FLAG_HOLD_S so it reads as one steady word, not a flicker.
export const FLAG_HOLD_S = 0.5;
export const LIVE_FLAGS = Object.freeze([
  { id: 'air', text: 'wheel in the air' },
  { id: 'stop', text: 'on the bump stop' },
  { id: 'metal', text: 'metal to metal' },
  { id: 'top', text: 'topped out' },
  { id: 'cav', text: 'cavitating' },
  { id: 'aer', text: 'aerating' },
]);

/** Which flags were raised at any moment in the holdS up to time t of a simulate() result. */
export function heldFlags(result, t, holdS = FLAG_HOLD_S) {
  const s = result.series, meta = result.meta;
  const n = s.travelMm.length;
  const dt = n > 1 ? result.t[1] - result.t[0] : 1;
  const i1 = Math.max(0, Math.min(n - 1, Math.round(t / dt)));
  const i0 = Math.max(0, Math.min(i1, Math.round((t - holdS) / dt)));
  const on = { air: false, stop: false, metal: false, top: false, cav: false, aer: false };
  for (let i = i0; i <= i1; i++) {
    const x = s.travelMm[i];
    if (x >= meta.bumpTravelMm) on.metal = true;
    else if (x > meta.bumpStopAtMm) on.stop = true;
    if (x < -meta.droopTravelMm) on.top = true;
    if (s.tyreLoadN[i] <= 0) on.air = true;
    if (s.cavitation[i]) on.cav = true;
    if (s.aeration[i] > 0.1) on.aer = true;
  }
  return on;
}

// The one definition of the "air" figure, used wherever it is shown.
export const AIR_DEFINITION = 'Wheel in the air is the share of the run during which the tyre carries '
  + 'no load, because it has left the ground. While it is in the air that wheel gives no grip, no '
  + 'braking and no steering. Lower is better: 0 % means the tyre stayed on the road for the whole '
  + 'run. The run is counted from the start of the obstacle to 2 s after its end.';

function sampleAt(arr, t, dt) {
  const f = t / dt;
  let i = Math.floor(f);
  if (i < 0) return arr[0];
  if (i >= arr.length - 1) return arr[arr.length - 1];
  const u = f - i;
  return arr[i] * (1 - u) + arr[i + 1] * u;
}

function prepCanvas(canvas, cssHeight) {
  const dpr = Math.min(3, (typeof window !== 'undefined' && window.devicePixelRatio) || 1);
  const w = Math.max(120, Math.floor(canvas.clientWidth || canvas.parentNode.clientWidth || 600));
  const h = cssHeight;
  if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
    canvas.style.height = h + 'px';
  }
  const ctx = canvas.getContext('2d');
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { ctx, w, h, dpr };
}

// ---------------------------------------------------------------------------------------------
// mount
// ---------------------------------------------------------------------------------------------

/**
 * Mount the bench into rootElement.
 * options: { base: url of this folder (default: where bench.js lives),
 *            shocks, vehicles: pass the catalogues directly instead of fetching them }
 */
export async function mount(rootElement, options = {}) {
  const root = rootElement;
  const uid = `sb${++instanceCount}`;
  root.classList.add('shock-bench');
  root.textContent = '';
  const loading = el('p', { class: 'sb-loading', role: 'status', text: 'Loading the shock bench…' });
  root.append(loading);

  let shocks, vehicles;
  try {
    let base = null;
    const load = async (name) => {
      if (!base) {
        // a relative base is taken against the page; the default is the folder bench.js is in
        base = new URL(String(options.base ?? new URL('.', import.meta.url)), document.baseURI);
        if (!base.pathname.endsWith('/')) base.pathname += '/';
      }
      const res = await fetch(new URL(name, base));
      if (!res.ok) throw new Error(`${name}: HTTP ${res.status}`);
      return res.json();
    };
    [shocks, vehicles] = await Promise.all([
      options.shocks ?? load('shocks.json'),
      options.vehicles ?? load('vehicles.json'),
    ]);
  } catch (err) {
    root.textContent = '';
    root.append(el('p', { class: 'sb-error', role: 'alert',
      text: `The shock bench could not load its data files (${err.message}). `
        + 'Open the page through a web server, not straight from the disk.' }));
    throw err;
  }
  root.textContent = '';

  const fontFamily = (typeof getComputedStyle === 'function' && getComputedStyle(root).fontFamily) || 'sans-serif';
  const font = (px, weight = '') => `${weight ? weight + ' ' : ''}${px}px ${fontFamily}`;
  const reducedMotion = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  // while the replay runs, the figures in the table and on the panels change at this steady rate
  const READOUT_MS = reducedMotion ? 1000 : 250;

  // ---- state ---------------------------------------------------------------------------------
  const shockById = new Map(shocks.map((s) => [s.id, s]));
  const defaultVehicle = vehicles.find((v) => v.default) || vehicles[0];
  const defaultIds = [
    ...shocks.filter((s) => s.ownersCar),
    ...shocks.filter((s) => !s.ownersCar && s.construction === 'twin-tube hydraulic'),
    ...shocks.filter((s) => !s.ownersCar && s.gasSpring && s.product),     // the two products first
    ...shocks.filter((s) => !s.ownersCar && s.gasSpring && !s.product),
  ].slice(0, MAX_SHOCKS).map((s) => s.id);

  // the strut with gas and oil sharing one body: the amount of gas mixed into its oil can be set
  const oilShock = shocks.find((s) => s.oilGasCc != null) || null;

  // the tuned strut: its valve at the accumulator can be opened and closed, its bypass zone switched off
  const valveShock = shocks.find((s) => s.accPath && s.accPath.adjustable && !s.accPath.float) || null;
  const bypassShock = shocks.find((s) => s.projectDesign && s.positionSensitive) || null;
  // the Pro strut: its needle, its relief valve's setting and its floating ball
  const proShock = shocks.find((s) => s.accPath && s.accPath.float) || null;
  const proRodArea = proShock ? Math.PI / 4 * (proShock.rodDiameterMm * 1e-3) ** 2 : 0;
  const runOptions = (shock) => ({
    ...(shock.oilGasCc != null ? { oilGasCc: state.oilGasCc } : {}),
    ...(shock === valveShock ? { accHoleMm: state.accHoleMm } : {}),
    ...(shock === proShock ? { accHoleMm: state.proHoleMm, accBlowOffN: state.proBlowBar * 1e5 * proRodArea, float: state.proFloat } : {}),
    ...(shock.projectDesign && shock.positionSensitive ? { bypass: state.bypass } : {}),
  });

  const state = {
    vehicleId: defaultVehicle.id,
    addedLoadKg: 0,
    accHoleMm: valveShock ? Number(valveShock.accPath.compressionHoleMm) : 0,
    bypass: true,
    proHoleMm: proShock ? Number(proShock.accPath.compressionHoleMm) : 0,
    proBlowBar: proShock ? Number(proShock.accPath.blowOffBar) : 0,
    proFloat: true,
    oilGasCc: oilShock ? Number(oilShock.oilGasCc) : 0,
    coilRateNmm: defaultVehicle.coilRateNmm,
    roadId: OPENING_ROAD.id,                 // open on an everyday road, not on the harshest one
    speedKmh: OPENING_ROAD.defaultSpeedKmh,
    tyreSizeId: (TYRE_SIZES.find((t) => t.standard) || TYRE_SIZES[0]).id,
    tyre: { ...DEFAULT_TYRE },   // one tyre and one pressure for every road
    condition: 'new',
    slots: Array.from({ length: MAX_SHOCKS }, (_, i) => defaultIds[i] || null),
    dynoSpeed: 0.52,
    windowS: 0,          // 0 = whole run
    playing: false,
    playT: 0,
    rate: 1,
    hoverT: null,
  };
  let runs = [];          // [{ shock, style, slot, result }]
  let duration = 1;
  let sampleDt = 1 / CONSTANTS.outHz;
  let runsVersion = 0;
  let runToken = 0;
  let destroyed = false;
  const cache = new Map();

  const vehicle = () => vehicles.find((v) => v.id === state.vehicleId);
  const road = () => roadById(state.roadId);
  const tyreNow = () => {
    const v = vehicle();
    return tyreModel(state.tyre, (v.sprungKg + state.addedLoadKg + v.unsprungKg) * G);
  };
  const selected = () => state.slots
    .map((id, slot) => (id ? { shock: shockById.get(id), style: STYLES[slot], slot } : null))
    .filter(Boolean);

  // ---- section 1: controls -------------------------------------------------------------------
  const vehicleSelect = el('select', { id: `${uid}-vehicle` },
    vehicles.map((v) => el('option', { value: v.id, text: v.name })));
  vehicleSelect.value = state.vehicleId;
  const vehicleInfo = el('p', { class: 'sb-small' });

  const loadInput = el('input', { id: `${uid}-load`, type: 'range', min: 0, max: 400, step: 10, value: 0 });
  const loadValue = el('span', { class: 'sb-value' });

  const coilInput = el('input', { id: `${uid}-coil`, type: 'range', min: 15, max: 120, step: 0.5, value: state.coilRateNmm });
  const coilValue = el('span', { class: 'sb-value' });
  const coilReset = el('button', { type: 'button', class: 'sb-link', text: 'back to the preset' });
  const oilInput = el('input', { id: `${uid}-oilgas`, type: 'range', min: 0, max: 40, step: 1, value: state.oilGasCc });
  const oilValue = el('span', { class: 'sb-value' });
  const oilNote = el('p', { class: 'sb-small' });
  const oilField = oilShock ? el('div', { class: 'sb-field' },
    el('label', { for: `${uid}-oilgas`, text: 'Gas mixed into the oil, cc' }), oilValue, oilInput, oilNote) : null;
  const vp = valveShock ? valveShock.accPath : null;
  const valveInput = el('input', { id: `${uid}-valve`, type: 'range', min: vp ? vp.minHoleMm : 3, max: vp ? vp.maxHoleMm : 8, step: 0.1, value: state.accHoleMm });
  const valveValue = el('span', { class: 'sb-value' });
  const valveNote = el('p', { class: 'sb-small' });
  const valveField = valveShock ? el('div', { class: 'sb-field' },
    el('label', { for: `${uid}-valve`, text: 'Accumulator valve opening, mm' }), valveValue, valveInput, valveNote) : null;
  const pp = proShock ? proShock.accPath : null;
  const proValveInput = el('input', { id: `${uid}-pro-valve`, type: 'range', min: pp ? pp.minHoleMm : 2.5, max: pp ? pp.maxHoleMm : 3.8, step: 0.1, value: state.proHoleMm });
  const proValveValue = el('span', { class: 'sb-value' });
  const proBlowInput = el('input', { id: `${uid}-pro-blow`, type: 'range', min: pp ? pp.blowOffMinBar : 20, max: pp ? pp.blowOffMaxBar : 105, step: 1, value: state.proBlowBar });
  const proBlowValue = el('span', { class: 'sb-value' });
  const proFloatInput = el('input', { id: `${uid}-pro-float`, type: 'checkbox', checked: true });
  const proNote = el('p', { class: 'sb-small' });
  const proField = proShock ? el('div', { class: 'sb-field' },
    el('label', { for: `${uid}-pro-valve`, text: 'Pro: needle valve opening, mm' }), proValveValue, proValveInput,
    el('label', { for: `${uid}-pro-blow`, text: 'Pro: relief valve setting, bar' }), proBlowValue, proBlowInput,
    el('label', { class: 'sb-check', for: `${uid}-pro-float` }, proFloatInput, ' Pro: floating ball'), proNote) : null;
  const bypassInput = el('input', { id: `${uid}-bypass`, type: 'checkbox', checked: true });
  const bypassNote = el('p', { class: 'sb-small' });
  const bypassField = bypassShock ? el('div', { class: 'sb-field' },
    el('label', { class: 'sb-check', for: `${uid}-bypass` }, bypassInput, ' Bypass zone round ride height'), bypassNote) : null;

  const roadSelect = el('select', { id: `${uid}-road` },
    ROADS.map((r) => el('option', { value: r.id, text: r.name })));
  const roadInfo = el('p', { class: 'sb-small' });

  const speedInput = el('input', { id: `${uid}-speed`, type: 'range', min: 5, max: 120, step: 1, value: state.speedKmh });
  const speedValue = el('span', { class: 'sb-value' });
  const speedNote = el('p', { class: 'sb-small' });

  // tyre set-up
  const corrugationPreset = TYRE_PRESSURE_PRESETS.find((p) => p.id === 'corrugations');
  const roadTyreText = el('span');
  const roadTyreButton = el('button', { type: 'button', class: 'sb-link',
    text: `use ${corrugationPreset.psi} psi (${corrugationPreset.name.toLowerCase()})` });
  const roadTyreHint = el('p', { class: 'sb-small' }, roadTyreText, ' ', roadTyreButton);
  const tyreSizeSelect = el('select', { id: `${uid}-tyresize` },
    TYRE_SIZES.map((t) => el('option', { value: t.id, text: t.name })),
    el('option', { value: 'custom', text: 'Custom size' }));
  tyreSizeSelect.value = state.tyreSizeId;
  const numberField = (key, label, min, max, step) => {
    const input = el('input', { id: `${uid}-tyre-${key}`, type: 'number', min, max, step, value: state.tyre[key], inputmode: 'decimal' });
    return { key, min, max, input, box: el('div', null, el('label', { for: `${uid}-tyre-${key}`, text: label }), input) };
  };
  const tyreCustom = [
    numberField('widthMm', 'Width, mm', 145, 400, 5),
    numberField('aspect', 'Aspect ratio, %', 50, 100, 1),
    numberField('rimIn', 'Rim, inches', 14, 20, 0.5),
  ];
  const tyreCustomRow = el('div', { class: 'sb-tyre-custom' }, tyreCustom.map((f) => f.box));
  const tyreSizeNote = el('p', { class: 'sb-small' });
  const pressureInput = el('input', { id: `${uid}-psi`, type: 'range', min: 10, max: 65, step: 1, value: state.tyre.pressurePsi });
  const pressureValue = el('span', { class: 'sb-value' });
  const pressureButtons = TYRE_PRESSURE_PRESETS.map((preset) => ({
    preset, button: el('button', { type: 'button', class: 'sb-chip', text: `${preset.name} ${preset.psi}`,
      title: `${preset.psi} psi (${fmt(psiToBar(preset.psi), 2)} bar). Basis: ${PRESSURE_BASIS[preset.basis] || preset.basis}.` }),
  }));
  const tyreOut = { rate: el('td'), defl: el('td'), patch: el('td'), dia: el('td') };
  const tyreOutNote = el('p', { class: 'sb-small' });

  const conditionRadios = CONDITIONS.map((c) => {
    const input = el('input', { type: 'radio', name: `${uid}-condition`, value: c.id });
    if (c.id === state.condition) input.checked = true;
    return { input, label: el('label', null, input, el('span', { text: c.name })) };
  });
  const conditionNote = el('p', { class: 'sb-small' });

  const shockCount = el('span', { class: 'sb-value' });
  const shockOptions = shocks.map((s) => {
    const input = el('input', { type: 'checkbox', value: s.id });
    const swatchHolder = el('span', { class: 'sb-swatch-holder' });
    const price = s.priceUsdEach != null ? `about $${fmt(s.priceUsdEach)} each` : (s.priceNote || 'no price found');
    const li = el('li', { class: 'sb-shock-option' },
      el('label', null, input, el('span', null,
        swatchHolder, ' ', s.name, ' ',
        s.ownersCar ? el('span', { class: 'sb-tag', text: 'on this car ' }) : null,
        s.projectDesign ? el('span', { class: 'sb-tag', text: 'our design ' }) : null,
        qualityBadge(s.dataQuality))),
      el('span', { class: 'sb-shock-meta', text: `${s.construction} · ${fmt(s.pistonDiameterMm, 1)} mm piston · ${price}` }));
    return { shock: s, input, swatchHolder, li };
  });

  const noticeBox = el('div', { class: 'sb-notice', role: 'status', hidden: true });
  const statusLine = el('p', { class: 'sb-status', role: 'status', 'aria-live': 'polite' });

  const controls = el('section', { class: 'sb-section', 'aria-label': 'Set-up' },
    el('h3', { class: 'sb-h', text: 'Set-up' }),
    el('p', { class: 'sb-sub', text: 'One corner of the car, one obstacle, up to five shock absorbers driven over it side by side.' }),
    el('div', { class: 'sb-controls' },
      el('div', { class: 'sb-field' },
        el('label', { for: `${uid}-vehicle`, text: 'Vehicle corner' }), vehicleSelect, vehicleInfo),
      el('div', { class: 'sb-field' },
        el('label', { for: `${uid}-load`, text: 'Added load, kg' }), loadValue, loadInput,
        el('p', { class: 'sb-small', text: 'Extra weight on this corner. The coil is not re-shimmed, so the corner sits lower.' })),
      el('div', { class: 'sb-field' },
        el('label', { for: `${uid}-coil`, text: 'Coil rate' }),
        el('div', { class: 'sb-row' }, coilValue, coilReset), coilInput,
        el('p', { class: 'sb-small', text: 'A different coil is fitted to give the same ride height.' })),
      oilField, valveField, proField, bypassField,
      el('div', { class: 'sb-field' },
        el('label', { for: `${uid}-road`, text: 'Road' }), roadSelect, roadInfo, roadTyreHint),
      el('div', { class: 'sb-field' },
        el('label', { for: `${uid}-speed`, text: 'Speed, km/h' }), speedValue, speedInput, speedNote),
      el('fieldset', { class: 'sb-field' },
        el('legend', { text: 'Condition of the shocks' }),
        el('div', { class: 'sb-radios' }, conditionRadios.map((c) => c.label)), conditionNote),
      el('fieldset', { class: 'sb-field sb-wide sb-tyre' },
        el('legend', { text: 'Tyre and pressure (used for every road)' }),
        el('div', { class: 'sb-tyre-grid' },
          el('div', { class: 'sb-field' },
            el('label', { for: `${uid}-tyresize`, text: 'Tyre size' }), tyreSizeSelect, tyreCustomRow, tyreSizeNote),
          el('div', { class: 'sb-field' },
            el('label', { for: `${uid}-psi`, text: 'Pressure' }), pressureValue, pressureInput,
            el('div', { class: 'sb-chips', role: 'group', 'aria-label': 'Pressure presets, psi' },
              pressureButtons.map((b) => b.button)),
            el('p', { class: 'sb-small', text: 'Handbook figures are Land Rover\'s for a 110 at normal load. Gravel, rocks and sand are starting points from a published 4x4 guide, not maker\'s advice. Low pressures are for low speeds.' })),
          el('div', { class: 'sb-field' },
            el('table', { class: 'sb-tyre-out' },
              el('caption', { text: 'What this tyre does on this corner' }),
              el('tbody', null,
                el('tr', null, el('th', { scope: 'row', text: 'Vertical stiffness' }), tyreOut.rate),
                el('tr', null, el('th', { scope: 'row', text: 'Static deflection' }), tyreOut.defl),
                el('tr', null, el('th', { scope: 'row', text: 'Contact length' }), tyreOut.patch),
                el('tr', null, el('th', { scope: 'row', text: 'Overall diameter' }), tyreOut.dia))),
            tyreOutNote)),
        el('p', { class: 'sb-small', text: 'The tyre is modelled as a spring that can only push. Its stiffness comes from the size and pressure (Rhyne 2005). It feels the road averaged over the contact length, so a soft tyre with a long footprint swallows short bumps. When the wheel leaves the ground the tyre force is zero. Tyre damping is small and the same at every pressure. Details and sources are in the notes at the bottom.' })),
      el('fieldset', { class: 'sb-field sb-wide' },
        el('legend', null, `Shocks to compare (up to ${MAX_SHOCKS}) `, shockCount),
        el('ul', { class: 'sb-shock-list' }, shockOptions.map((o) => o.li)))),
    noticeBox, statusLine);

  // ---- section 2: dyno card ------------------------------------------------------------------
  const dynoCanvas = el('canvas', { role: 'img', 'aria-label': 'Force against shaft speed for the selected shocks' });
  const dynoSpeedInput = el('input', { id: `${uid}-dynospeed`, type: 'range', min: 0.02, max: 1.5, step: 0.01, value: state.dynoSpeed });
  const dynoSpeedValue = el('span', { class: 'sb-value' });
  const dynoLegend = el('ul', { class: 'sb-legend' });
  const dynoTableBody = el('tbody');
  const dynoSection = el('section', { class: 'sb-section', 'aria-label': 'Dyno card' },
    el('h3', { class: 'sb-h', text: 'Dyno card: damping force against shaft speed' }),
    el('p', { class: 'sb-sub', text: 'Rebound (extending) is drawn upward, compression downward, 0 to 1.5 m/s, at 25 °C, in the chosen condition, without seal friction. The label beside each shock says where its curve comes from.' }),
    dynoCanvas,
    dynoLegend,
    el('div', { class: 'sb-player' },
      el('div', { class: 'sb-scrub' },
        el('label', { for: `${uid}-dynospeed` }, 'Read the curves at ', dynoSpeedValue), dynoSpeedInput)),
    el('div', { class: 'sb-scroll', tabindex: 0, role: 'region', 'aria-label': 'Forces at the chosen shaft speed' },
      el('table', { class: 'sb-readout' },
        el('thead', null, el('tr', null,
          el('th', { scope: 'col', text: 'Shock' }),
          el('th', { scope: 'col' }, 'Rebound', el('span', { class: 'sb-unit', text: 'N' })),
          el('th', { scope: 'col' }, 'Compression', el('span', { class: 'sb-unit', text: 'N' })),
          el('th', { scope: 'col' }, 'Rebound : compression'))),
        dynoTableBody)));

  // ---- section 3: animation ------------------------------------------------------------------
  const animCanvas = el('canvas', { role: 'img', 'aria-label': 'Side view of the corner for each selected shock, replaying the run' });
  const playButton = el('button', { type: 'button', class: 'sb-primary', text: 'Play' });
  const rateRadios = [[1, 'real time (1x)'], [0.25, 'slow motion (0.25x)']].map(([rate, label]) => {
    const input = el('input', { type: 'radio', name: `${uid}-rate`, value: rate });
    if (rate === state.rate) input.checked = true;
    return { input, rate, label: el('label', null, input, el('span', { text: label })) };
  });
  const scrubInput = el('input', { id: `${uid}-scrub`, type: 'range', min: 0, max: 1, step: 0.004, value: 0 });
  const timeValue = el('span', { class: 'sb-value' });
  const animSection = el('section', { class: 'sb-section', 'aria-label': 'Animated side view' },
    el('h3', { class: 'sb-h', text: 'The run, side by side' }),
    el('p', { class: 'sb-sub', text: 'Each panel is the same corner with a different shock: body, coil, shock, bump stop, axle and wheel, with the road passing under it. A schematic, not a drawing of the car.' }),
    animCanvas,
    el('div', { class: 'sb-player' },
      playButton,
      el('fieldset', null, el('legend', { class: 'sb-vh', text: 'Playback speed' }),
        el('div', { class: 'sb-radios' }, rateRadios.map((r) => r.label))),
      el('div', { class: 'sb-scrub' },
        el('label', { for: `${uid}-scrub` }, 'Time ', timeValue), scrubInput)));

  // ---- section 4: traces ---------------------------------------------------------------------
  const windowSelect = el('select', { id: `${uid}-window` },
    el('option', { value: 0, text: 'the whole run' }),
    el('option', { value: 4, text: '4 s around the time marker' }),
    el('option', { value: 1, text: '1 s around the time marker' }));
  const TRACES = [
    { key: 'bodyMm', title: 'Body height', unit: 'mm, above the normal ride height; grey line = road', height: 150, road: true },
    { key: 'travelMm', title: 'Suspension travel', unit: 'mm, bump up, droop down', height: 150, travel: true },
    { key: 'damperForceN', title: 'Damper force', unit: 'N, compression up, rebound down', height: 140, zero: true },
    { key: 'tyreLoadN', title: 'Tyre load', unit: 'N; at zero the wheel is in the air and has no grip', height: 130, tyre: true },
    { key: 'tempC', title: 'Damper temperature', unit: '°C, whole run; the band marks the stretch shown above', height: 130, heatOnly: true, wholeRun: true },
  ];
  for (const tr of TRACES) {
    tr.canvas = el('canvas', { role: 'img', 'aria-label': `${tr.title} against time for the selected shocks` });
    tr.sub = el('span', { text: ` ${tr.unit}` });
    tr.box = el('div', { class: 'sb-trace' },
      el('div', { class: 'sb-trace-title' }, tr.title, tr.sub), tr.canvas);
    tr.layer = null; tr.layerKey = '';
    tr.dashKey = ''; tr.dashCum = new Map();
  }
  const readoutCaption = el('p', { class: 'sb-small', id: `${uid}-readout-cap` });
  const readoutBody = el('tbody');
  const traceSection = el('section', { class: 'sb-section', 'aria-label': 'Traces' },
    el('h3', { class: 'sb-h', text: 'Traces' }),
    el('p', { class: 'sb-sub', text: 'All on one time axis. Move the pointer over a trace to read the values there (click to move the time marker), or use the time slider above.' }),
    el('div', { class: 'sb-row' },
      el('label', { for: `${uid}-window`, text: 'Show' }), windowSelect),
    TRACES.map((t) => t.box),
    readoutCaption,
    el('div', { class: 'sb-scroll', tabindex: 0, role: 'region', 'aria-label': 'Values at the time marker' },
      el('table', { class: 'sb-readout sb-live', 'aria-describedby': `${uid}-readout-cap` },
        el('thead', null, el('tr', null,
          el('th', { scope: 'col', class: 'sb-col-name', text: 'Shock' }),
          el('th', { scope: 'col', class: 'sb-col-num' }, 'Body height', el('span', { class: 'sb-unit', text: 'mm' })),
          el('th', { scope: 'col', class: 'sb-col-num' }, 'Travel', el('span', { class: 'sb-unit', text: 'mm' })),
          el('th', { scope: 'col', class: 'sb-col-num' }, 'Shaft speed', el('span', { class: 'sb-unit', text: 'm/s' })),
          el('th', { scope: 'col', class: 'sb-col-num' }, 'Damper force', el('span', { class: 'sb-unit', text: 'N' })),
          el('th', { scope: 'col', class: 'sb-col-num' }, 'Tyre load', el('span', { class: 'sb-unit', text: 'N' })),
          el('th', { scope: 'col', class: 'sb-col-num' }, 'Temperature', el('span', { class: 'sb-unit', text: '°C' })),
          el('th', { scope: 'col', class: 'sb-col-num' }, 'Damping left', el('span', { class: 'sb-unit', text: '% of cold' })),
          el('th', { scope: 'col', class: 'sb-text sb-col-flags' }, 'Flags',
            el('span', { class: 'sb-unit', text: `in the ${fmt(FLAG_HOLD_S, 1)} s up to then` })))),
        readoutBody)));

  // ---- section 5: scorecard ------------------------------------------------------------------
  const scoreBody = el('tbody');
  const scoreCaption = el('p', { class: 'sb-sub', id: `${uid}-score-cap` });
  const COLS = [
    ['Comfort', '0 to 10'], ['Control', '0 to 10'], ['Grip', '0 to 10'],
    ['Peak body', 'g'], ['RMS body', 'g'], ['Peak bump', 'mm'], ['Peak droop', 'mm'],
    ['Settle time', 's'], ['Tyre load variation', 'RMS / static'],
    ['Wheel in the air', 's'], ['Wheel in the air', '% of the run'],
    ['Energy into the shock', 'J'], ['Peak damper force', 'N'], ['Peak oil pressure', 'bar'], ['Peak shaft speed', 'm/s'],
    ['End temperature', '°C'], ['Least damping left', '% of cold'], ['Body bounce', 'Hz'],
  ];
  const scoreSection = el('section', { class: 'sb-section', 'aria-label': 'Scorecard' },
    el('h3', { class: 'sb-h', text: 'Scorecard' }),
    scoreCaption,
    el('div', { class: 'sb-scroll', tabindex: 0, role: 'region', 'aria-label': 'Scorecard table' },
      el('table', { class: 'sb-scorecard', 'aria-describedby': `${uid}-score-cap` },
        el('thead', null, el('tr', null,
          el('th', { scope: 'col', text: 'Shock' }),
          COLS.map(([a, b]) => el('th', { scope: 'col', title: a === 'Wheel in the air' ? AIR_DEFINITION : null },
            a, el('span', { class: 'sb-unit', text: b }))),
          el('th', { scope: 'col', class: 'sb-text', text: 'Warnings' }))),
        scoreBody)),
    el('p', { class: 'sb-define' }, el('strong', { text: 'Wheel in the air. ' }),
      AIR_DEFINITION.replace(/^Wheel in the air is/, 'This is'),
      ' The seconds column gives the same thing as a time. A wheel hops when corrugations arrive close to its own bounce rate. A softer tyre and more damping both calm it.'),
    el('div', { class: 'sb-define' },
      el('p', null, el('strong', { text: 'What the g figures feel like. ' }),
        'RMS body is the average shake over the run; it is the figure to read on chatter and washboard. Peak body is the single hardest jolt; it is the figure to read on a bump, a pothole or a drop.'),
      el('div', { class: 'sb-gguide' },
        el('table', { class: 'sb-gtable' },
          el('caption', { text: 'Average shake (RMS)' }),
          el('tbody', null, G_GUIDE.rms.map(([a, b]) => el('tr', null, el('th', { scope: 'row', text: a }), el('td', { text: b }))))),
        el('table', { class: 'sb-gtable' },
          el('caption', { text: 'Hardest jolt (peak)' }),
          el('tbody', null, G_GUIDE.peak.map(([a, b]) => el('tr', null, el('th', { scope: 'row', text: a }), el('td', { text: b })))))),
      el('p', null, 'The shake bands are the comfort ranges of ISO 2631-1, turned into g. They were written for vibration measured at the seat and weighted for what people feel most, a slow 4 to 8 Hz heave. The bench reports the raw movement of the body corner, and washboard buzz at 20 Hz and up counts for less at the seat, so read them one band kinder on washboard. Peaks above about 2 g here are bump-stop strikes, and their size rests on an estimated bump-stop stiffness. Use both to compare shocks, not as what a passenger would measure. '),
      el('p', null, el('strong', { text: 'Peak oil pressure. ' }),
        'The highest pressure anywhere in a gas-spring strut during the run. It matters for the valve at the accumulator: the more it is closed, the more pressure a hard hit puts on the body tube, the seal head and the hose.')),
    el('details', null,
      el('summary', { text: 'How the scores work' }),
      el('p', { text: 'Each score runs from 0 to 10, higher is better. Each is 10 divided by one plus two penalties, so a score of 5 means the two ingredients sit at their reference values. They compare shocks on the same run; they are not absolute ratings.' }),
      el('ul', null,
        el('li', null, el('strong', { text: 'Comfort' }), ' = ', el('code', { text: SCORE_FORMULAS.comfort }),
          '. Body acceleration: the worst moment and the RMS over the obstacle plus the 2 s after it.'),
        el('li', null, el('strong', { text: 'Control' }), ' = ', el('code', { text: SCORE_FORMULAS.control }),
          '. Settle time is how long after the obstacle the body takes to stay within 5 mm of rest. Share of travel used is the worse of peak bump / bump available and peak droop / droop available, measured from the normal ride height.'),
        el('li', null, el('strong', { text: 'Grip' }), ' = ', el('code', { text: SCORE_FORMULAS.grip }),
          '. Tyre load variation is the RMS change in tyre force divided by the static load (lower = the tyre presses on the ground more evenly). The share in the air is the wheel in the air figure: the part of the run when the tyre carried no load and so gave no grip. Using the share, not the seconds, keeps a two-minute run and a single bump on the same scale.'))));

  // ---- section 6: notes ----------------------------------------------------------------------
  const curveList = el('ul');
  const link = (href, text) => el('a', { href, target: '_blank', rel: 'noopener noreferrer', text });
  const basis = (word) => el('span', { class: 'sb-badge', text: word });
  const hopNote = el('span');
  const tyreNotes = el('ul', null,
    el('li', null, el('strong', { text: 'Tyre spring. ' }),
      'The tyre is a linear spring that can only push. Its stiffness comes from the size and pressure through Rhyne\'s relation for belted radial tyres: ',
      el('code', { text: 'Kz [kg/mm] = 0.00028 x P x sqrt((1.03 - 0.004 x AR) x SN x (SN x AR / 50 + DR)) + 3.45' }),
      ', with P the pressure in kPa, SN the section width in mm, AR the aspect ratio in % and DR the rim diameter in mm. ',
      basis('published relation'), ' ',
      link('https://doi.org/10.2346/1.2174340', 'T. B. Rhyne, Tire Science and Technology 33(3), 2005, pages 136 to 155'),
      '. The constants are as commonly quoted, not checked against the paper. The relation was fitted to road tyres near normal pressure, so below about 20 psi it is used outside its range.'),
    el('li', null, el('strong', { text: 'Cross-check. ' }),
      'For 235/85R16 at 35 psi the relation gives 273 N/mm. A University of Pretoria Defender 110 model uses 250 N/mm, which the relation gives at about 32 psi. Before the tyre set-up was added, this bench used that fixed 250 N/mm at every pressure and let the tyre touch the road at a single point.'),
    el('li', null, el('strong', { text: 'Contact patch. ' }),
      'The tyre feels the road height averaged over its contact length. Contact length = load / (pressure x tread width), kept between 80 mm and 0.4 of the tyre diameter. Tread width is the estimate inside Rhyne\'s relation, (1.03 - 0.004 x AR) x section width. ',
      basis('estimate'),
      ' The two limits are a choice made here. It assumes the air carries the whole load. It ignores tread grooves, which lengthen the patch, and carcass stiffness, which shortens it. The length stays at its static value during a run.'),
    el('li', null, el('strong', { text: 'Leaving the ground. ' }),
      'The tyre force never goes negative. When the wheel rises faster than the road, the force is zero until the tyre lands. That time is the wheel in the air figure.'),
    el('li', null, el('strong', { text: 'Tyre damping. ' }),
      `${fmt(CONSTANTS.tyreDampingNsPerM)} N s/m at every size and pressure. `, basis('estimate'),
      ' Real tyre damping is small. It was not scaled with pressure.'),
    el('li', null, el('strong', { text: 'Tyre size. ' }),
      'Size changes the stiffness, the contact length and the rolling radius. It does not change the unsprung mass or the ride height here, though a bigger tyre is heavier. 7.50R16 has no metric marking; it is entered as 215 mm wide with a 92 % profile, about 802 mm tall. ',
      basis('estimate')),
    el('li', null, el('strong', { text: 'Pressures. ' }),
      'One pressure is used for every road until you change it. Road, 35 psi: an all-round figure. ', basis('common practice'),
      ' Handbook front 30 psi (2.1 bar) and rear 48 psi (3.3 bar): ',
      link('https://www.freel2.com/gallery/albums/userpics/11383/tire_specification_and_pressure.pdf', 'Land Rover tyre pressure table, publication LRL103499101'),
      ', Defender 110 from the 2007 model year on 7.50R16 or 235/85R16 at normal load. At gross vehicle weight the same table gives 65 psi (4.5 bar) at the rear. ', basis('maker\'s figures'),
      ' Earlier handbooks are often quoted as 28 psi front; that was not checked. Gravel and corrugations 26 psi, rocks 22 psi, sand 16 psi: starting points from ',
      link('https://www.4x4australia.com.au/gear/how-to-manage-tyre-pressures', '4X4 Australia, How to manage tyre pressures'),
      ' (rough gravel 26 to 32 psi, rock crawling from 22 psi, soft sand down to 16 psi, light-truck tyres). ', basis('published guide, not maker\'s advice'),
      ' Many drivers go lower, for example 22 to 25 psi on corrugations, 18 psi on rocks and 15 psi on sand. ', basis('common practice'),
      ' Low pressures are for low speeds: a soft tyre heats up fast.'),
    el('li', null, el('strong', { text: 'Corrugations. ' }),
      'The washboard is a sine wave, 25 mm peak to peak at a 0.6 m pitch. Road studies describe real corrugations as roughly 0.3 to 1.0 m apart and 20 to 50 mm high (seen as search summaries). ',
      hopNote,
      ' Most drivers either crawl or cross at 60 to 80 km/h, where the wheel skims the crests. ', basis('common practice'),
      ' The long heat run starts at 20 km/h because that is close to the worst case; its speed can now be changed.'));
  const notesSection = el('section', { class: 'sb-section sb-notes', 'aria-label': 'What this is and is not' },
    el('h3', { class: 'sb-h', text: 'What this is and is not' }),
    el('p', { text: 'This is a simplified quarter-car model: one corner of the body, one wheel, a linear coil, a tyre treated as a spring that can lift off, a bump stop, and a damper described by a force against speed table. It leaves out the other three wheels, body pitch and roll, bush compliance and the leverage of the real shock mounts. A real tyre wraps over sharp edges; here that is only roughly covered by averaging the road over the contact length. A whole corner falling 250 mm or hitting a step is harsher here than in the car, where the other wheels hold the body up. Use it to compare shocks with each other, not to predict a measured number.' }),
    el('p', { text: 'The tyre, the pressures and the corrugated road. Each line says what is assumed and on what basis:' }),
    tyreNotes,
    oilShock ? el('p', null, el('strong', { text: 'Springy oil. ' }),
      `In "${oilShock.name}" the gas and the oil share one body, so some gas ends up in the oil above the piston. The model puts a pocket of gas there, taken out of the gas spring's own volume, at the gas spring's pressure. The piston squeezes and stretches that pocket, and the pocket's pressure is what pushes oil through the shims: a gas spring in series with the damper. Slow strokes are unchanged. Quick small strokes mostly work the pocket, so less force reaches the body, but the damper also answers later, and a hard hit that stretches the pocket leaves a gap to close before rebound damping returns. How much gas sits there in a real strut is not published and will change as it is driven; the slider sets it. `,
      basis('estimate'),
      ' The other shocks, the accumulator version of the strut included, are run with solid oil: their compression damping is simply capped at gas pressure times the ring of piston around the rod, with no gap to close afterwards, so on the hardest hits the two strut versions are not treated quite alike.') : null,
    el('p', { text: 'Most damping curves here are not dyno data. Where each one comes from:' }),
    curveList,
    el('p', { text: 'Real shocks differ by part number and valving: two shocks with the same name on the box can be valved very differently for different vehicles. The heating, fade, aeration and cavitation models are simple rules of thumb with estimated constants, and the bump-stop stiffness is an estimate, so peak g figures on the stops are indicative only. The coil is modelled as able to push only: if it runs out of preload in droop the run is flagged, because a real coil would lift off its seat there unless it is retained. The two DIY oleo struts are a design on paper, not a tested part.' }));

  for (const s of shocks) {
    const src = (s.sources || []).map((x, i) => [i ? ', ' : ' Sources: ',
      el('a', { href: x.url, target: '_blank', rel: 'noopener noreferrer', text: x.label })]);
    curveList.append(el('li', null, el('strong', { text: s.name }), ' ', qualityBadge(s.dataQuality), ' ', s.notes || '', src));
  }

  root.append(controls, dynoSection, animSection, traceSection, scoreSection, notesSection);

  // ---- control wiring ------------------------------------------------------------------------
  function syncControls() {
    const v = vehicle(), r = road();
    vehicleInfo.textContent = '';
    vehicleInfo.append(qualityBadge(v.dataQuality), ` Sprung ${fmt(v.sprungKg)} kg, unsprung ${fmt(v.unsprungKg, 1)} kg, `
      + `bump ${fmt(v.bumpTravelMm)} mm, droop ${fmt(v.droopTravelMm)} mm, bump stop over the last ${fmt(v.bumpStopGapMm)} mm. `
      + `The tyre is set under Tyre and pressure. ${v.note || ''}`);
    // tyre
    const tm = tyreNow();
    const psi = state.tyre.pressurePsi;
    const custom = state.tyreSizeId === 'custom';
    tyreSizeSelect.value = state.tyreSizeId;
    tyreCustomRow.hidden = !custom;
    for (const f of tyreCustom) if (document.activeElement !== f.input) f.input.value = state.tyre[f.key];
    tyreSizeNote.textContent = `${fmt(state.tyre.widthMm)} mm wide, ${fmt(state.tyre.aspect)} % profile, ${fmt(state.tyre.rimIn, state.tyre.rimIn % 1 ? 1 : 0)} inch rim`
      + (state.tyreSizeId === '7.50R16' ? ' (an estimate: this size has no metric marking).' : '.');
    pressureInput.value = psi;
    pressureValue.textContent = `${fmt(psi)} psi (${fmt(psiToBar(psi), 2)} bar)`;
    for (const b of pressureButtons) b.button.setAttribute('aria-pressed', b.preset.psi === psi ? 'true' : 'false');
    tyreOut.rate.textContent = `${fmt(tm.rateNmm)} N/mm`;
    tyreOut.defl.textContent = `${fmt(tm.staticDeflectionM * 1e3, 1)} mm`;
    tyreOut.patch.textContent = `${fmt(tm.contactLengthM * 1e3)} mm`;
    tyreOut.dia.textContent = `${fmt(tm.overallDiameterM * 1e3)} mm`;
    tyreOutNote.textContent = `Carrying ${fmt(tm.loadN)} N (${fmt(tm.loadN / G)} kg) at rest.`
      + (tm.contactLengthLimited === 'cap' ? ' Contact length is at its cap of 0.4 of the diameter.'
        : tm.contactLengthLimited === 'floor' ? ' Contact length is at its 80 mm floor.' : '')
      + (psi < 20 ? ' Below about 20 psi the stiffness relation is used outside its range.' : '');
    // wheel hop: the unsprung mass bouncing between the tyre and the coil
    const hopHz = Math.sqrt((tm.rateNPerM + state.coilRateNmm * 1e3) / v.unsprungKg) / (2 * Math.PI);
    const hopKmh = hopHz * 0.6 * 3.6;
    hopNote.textContent = `With the tyre set now the wheel bounces at about ${fmt(hopHz, 1)} Hz, so it is shaken hardest near ${fmt(hopKmh)} km/h on this pitch.`;
    loadValue.textContent = `${fmt(state.addedLoadKg)} kg added (sprung mass ${fmt(v.sprungKg + state.addedLoadKg)} kg)`;
    if (oilShock) {
      oilInput.value = state.oilGasCc;
      oilValue.textContent = state.oilGasCc >= CONSTANTS.oilGasMinCc ? `${fmt(state.oilGasCc)} cc above the piston` : 'none: solid oil';
      const picked = state.slots.includes(oilShock.id);
      oilNote.textContent = `Only "${oilShock.name}" uses this. Gas bubbles make its oil springy, so quick small strokes work the bubbles instead of the shims. `
        + `${fmt(Number(oilShock.oilGasCc))} cc is an assumption: nobody publishes a figure.`
        + (picked ? '' : ' Tick that strut below to see the effect.');
    }
    if (valveShock) {
      valveInput.value = state.accHoleMm;
      const kN = CONSTANTS.oilDensityKgM3 * (Math.PI / 4 * (valveShock.rodDiameterMm * 1e-3) ** 2) ** 3
        / (2 * CONSTANTS.holeCd ** 2 * (Math.PI / 4 * (state.accHoleMm * 1e-3) ** 2) ** 2);
      valveValue.textContent = `like a ${fmt(state.accHoleMm, 1)} mm hole: ${fmt(Math.round(kN / 10) * 10)} N at 1 m/s, ${fmt(Math.round(4 * kN / 10) * 10)} N at 2 m/s`;
      valveNote.textContent = `Only "${valveShock.name}" uses this. Every bit of oil the rod pushes out goes through this valve on its way to the accumulator, so closing it adds compression damping that grows with the square of speed: little on washboard, a lot on a hard hit. Oil comes back past a check valve. `
        + (state.slots.includes(valveShock.id) ? 'Watch the peak oil pressure in the scorecard as you close it.' : 'Tick that strut below to see the effect.');
    }
    if (proShock) {
      proValveInput.value = state.proHoleMm;
      proBlowInput.value = state.proBlowBar;
      proFloatInput.checked = state.proFloat;
      const kP = CONSTANTS.oilDensityKgM3 * proRodArea ** 3 / (2 * CONSTANTS.holeCd ** 2 * (Math.PI / 4 * (state.proHoleMm * 1e-3) ** 2) ** 2);
      proValveValue.textContent = `about ${fmt(needleTurns(state.proHoleMm), 1)} of its 5 turns open, like a ${fmt(state.proHoleMm, 1)} mm hole: ${fmt(Math.round(kP / 10) * 10)} N at 1 m/s`;
      proBlowValue.textContent = `opens at ${fmt(state.proBlowBar)} bar across the needle, about ${fmt(Math.round(state.proBlowBar * 1e5 * proRodArea / 10) * 10)} N`;
      proNote.textContent = `Only "${proShock.name}" uses these three. The needle is the knob (5 turns from shut to fully open); the relief valve opens round it when the pressure across it reaches the setting, which caps the jolt and the oil pressure on a sharp hit; `
        + `the floating ball lets ${fmt(pp.float.ccEachWay)} cc cross each way before the needle sees any flow, so washboard misses the valve. `
        + (state.slots.includes(proShock.id) ? 'Untick the floating ball on washboard to see what it is worth.' : 'Tick that strut below to see the effect.');
    }
    if (bypassShock) {
      bypassInput.checked = state.bypass;
      const ps = bypassShock.positionSensitive;
      bypassNote.textContent = `The Basic and Pro struts use this. Oil can slip past the piston for the first ${fmt(ps.midFraction * 100)} % of travel either way, so damping there is ${fmt(ps.midFactor * 100)} % of the curve drawn; in the last ${fmt(ps.endFraction * 100)} % it is ${fmt(ps.endFactor * 100)} %. Untick it to run the same strut without.`;
    }
    coilInput.value = state.coilRateNmm;
    const preset = Math.abs(state.coilRateNmm - v.coilRateNmm) < 0.26;
    coilValue.textContent = `${fmt(state.coilRateNmm, 1)} N/mm = ${fmt(nmmToLbIn(state.coilRateNmm))} lb/in${preset ? ' (preset)' : ''}`;
    coilReset.hidden = preset;
    roadInfo.textContent = r.description + '.';
    roadTyreHint.hidden = !r.pitchM;
    if (r.pitchM) {
      roadTyreText.textContent = `Tyres at ${fmt(psi)} psi. Most drivers air down for corrugations.`;
      roadTyreButton.hidden = psi <= corrugationPreset.psi;
    }
    const fixed = r.fixedSpeedKmh != null;
    speedInput.disabled = fixed;
    speedInput.value = fixed ? r.fixedSpeedKmh : state.speedKmh;
    const kmh = fixed ? r.fixedSpeedKmh : state.speedKmh;
    speedValue.textContent = `${fmt(kmh)} km/h (${fmt(kmh / 3.6, 1)} m/s)`;
    speedNote.textContent = fixed ? 'Fixed for this run.'
      : `Usual speed for this road: ${r.defaultSpeedKmh} km/h.`
        + (r.pitchM ? ` On this ${fmt(r.pitchM, 1)} m pitch the wheel is shaken hardest near ${fmt(hopHz * r.pitchM * 3.6)} km/h with this tyre. Most drivers crawl or cross at 60 to 80 km/h.` : '');
    conditionNote.textContent = state.condition === 'worn'
      ? 'Worn: damping x 0.6, seal friction x 0.5.'
      : state.condition === 'lostGas'
        ? 'No gas pressure: gas shocks froth like plain twin tubes, monotubes cavitate early, and a strut that carries load on its gas sags onto the coil.'
        : 'As new.';
    const n = state.slots.filter(Boolean).length;
    shockCount.textContent = n >= MAX_SHOCKS ? `(${n} of ${MAX_SHOCKS}: untick one to add another)` : `(${n} of ${MAX_SHOCKS})`;
    for (const o of shockOptions) {
      const slot = state.slots.indexOf(o.shock.id);
      o.input.checked = slot >= 0;
      o.input.disabled = slot < 0 && n >= MAX_SHOCKS;
      o.swatchHolder.textContent = '';
      if (slot >= 0) o.swatchHolder.append(swatch(STYLES[slot], 28));
    }
  }

  let debounceTimer = 0;
  function changed(immediate) {
    syncControls();
    clearTimeout(debounceTimer);
    if (immediate) runAll(); else debounceTimer = setTimeout(runAll, 90);
  }

  vehicleSelect.addEventListener('change', () => {
    state.vehicleId = vehicleSelect.value;
    state.coilRateNmm = vehicle().coilRateNmm;
    changed(true);
  });
  loadInput.addEventListener('input', () => { state.addedLoadKg = Number(loadInput.value); changed(false); });
  oilInput.addEventListener('input', () => { state.oilGasCc = Number(oilInput.value); changed(false); });
  valveInput.addEventListener('input', () => { state.accHoleMm = Number(valveInput.value); changed(false); });
  bypassInput.addEventListener('change', () => { state.bypass = bypassInput.checked; changed(true); });
  proValveInput.addEventListener('input', () => { state.proHoleMm = Number(proValveInput.value); changed(false); });
  proBlowInput.addEventListener('input', () => { state.proBlowBar = Number(proBlowInput.value); changed(false); });
  proFloatInput.addEventListener('change', () => { state.proFloat = proFloatInput.checked; changed(true); });
  coilInput.addEventListener('input', () => { state.coilRateNmm = Number(coilInput.value); changed(false); });
  coilReset.addEventListener('click', () => { state.coilRateNmm = vehicle().coilRateNmm; changed(true); coilInput.focus(); });
  roadSelect.addEventListener('change', () => {
    const wasLong = !!road().heatRun;
    state.roadId = roadSelect.value;
    state.speedKmh = road().defaultSpeedKmh;
    // a 120 s run is a solid band at full width, so open it on a 4 s stretch
    if (!!road().heatRun !== wasLong) { state.windowS = road().heatRun ? 4 : 0; windowSelect.value = String(state.windowS); }
    changed(true);
  });
  speedInput.addEventListener('input', () => { state.speedKmh = Number(speedInput.value); changed(false); });
  tyreSizeSelect.addEventListener('change', () => {
    state.tyreSizeId = tyreSizeSelect.value;
    const size = TYRE_SIZES.find((t) => t.id === state.tyreSizeId);
    if (size) state.tyre = { ...state.tyre, widthMm: size.widthMm, aspect: size.aspect, rimIn: size.rimIn };
    changed(true);
  });
  for (const f of tyreCustom) {
    f.input.addEventListener('input', () => {
      const x = Number(f.input.value);
      if (f.input.value === '' || !Number.isFinite(x) || x < f.min || x > f.max) return;   // wait for a usable number
      state.tyre = { ...state.tyre, [f.key]: x };
      changed(false);
    });
    f.input.addEventListener('change', () => { f.input.value = state.tyre[f.key]; });
  }
  const setPressure = (psi, immediate) => {
    state.tyre = { ...state.tyre, pressurePsi: Math.max(10, Math.min(65, Math.round(psi))) };
    changed(immediate);
  };
  pressureInput.addEventListener('input', () => setPressure(Number(pressureInput.value), false));
  for (const b of pressureButtons) b.button.addEventListener('click', () => setPressure(b.preset.psi, true));
  roadTyreButton.addEventListener('click', () => { setPressure(corrugationPreset.psi, true); pressureInput.focus(); });
  for (const c of conditionRadios) {
    c.input.addEventListener('change', () => { if (c.input.checked) { state.condition = c.input.value; changed(true); } });
  }
  for (const o of shockOptions) {
    o.input.addEventListener('change', () => {
      const id = o.shock.id, at = state.slots.indexOf(id);
      if (o.input.checked && at < 0) {
        const free = state.slots.indexOf(null);
        if (free >= 0) state.slots[free] = id;
      } else if (!o.input.checked && at >= 0) {
        state.slots[at] = null;
      }
      changed(true);
    });
  }

  // ---- simulation ----------------------------------------------------------------------------
  const nextPaint = () => new Promise((resolve) => {
    if (typeof requestAnimationFrame === 'function') requestAnimationFrame(() => setTimeout(resolve, 0));
    else setTimeout(resolve, 0);
  });

  async function runAll() {
    const token = ++runToken;
    const sel = selected();
    const v = vehicle(), r = road();
    const speedKmh = r.fixedSpeedKmh ?? state.speedKmh;
    const long = !!r.heatRun;
    const out = [];
    const t0 = performance.now();
    let computed = 0;
    for (let i = 0; i < sel.length; i++) {
      const s = sel[i];
      const ty = state.tyre;
      const extra = runOptions(s.shock);
      const key = [s.shock.id, v.id, state.addedLoadKg, state.coilRateNmm, r.id, speedKmh, state.condition,
        ty.widthMm, ty.aspect, ty.rimIn, ty.pressurePsi, JSON.stringify(extra)].join('|');
      let result = cache.get(key);
      if (!result) {
        if (long) {
          statusLine.textContent = `Simulating ${i + 1} of ${sel.length}: ${s.shock.name}…`;
          await nextPaint();
          if (token !== runToken || destroyed) return;
        }
        result = simulate({
          shock: s.shock, vehicle: v, road: r.id, speedKmh, condition: state.condition,
          addedLoadKg: state.addedLoadKg, coilRateNmm: state.coilRateNmm, tyre: { ...ty },
          ...extra,
        });
        computed++;
        cache.set(key, result);
        if (cache.size > 24) cache.delete(cache.keys().next().value);
      }
      out.push({ ...s, result });
    }
    if (token !== runToken || destroyed) return;
    const ms = performance.now() - t0;
    statusLine.textContent = sel.length === 0 ? 'Tick at least one shock to run the bench.'
      : computed ? `Simulated ${computed} run${computed > 1 ? 's' : ''} in ${fmt(ms)} ms.` : '';
    runs = out;
    runsVersion++;
    afterRuns();
  }

  function afterRuns() {
    const first = runs[0];
    duration = first ? first.result.meta.durationS : 1;
    sampleDt = first && first.result.t.length > 1 ? first.result.t[1] - first.result.t[0] : 1 / CONSTANTS.outHz;
    state.playT = 0;
    state.hoverT = null;
    readT = 0; panelT = 0; lastReadTs = null;
    scrubInput.max = duration;
    scrubInput.value = 0;
    computeRanges();
    renderNotice();
    renderDyno();
    renderScorecard();
    renderReadoutRows();
    for (const tr of TRACES) tr.box.hidden = !!tr.heatOnly && !road().heatRun;
    layoutCanvases();
    setPlaying(runs.length > 0 && !reducedMotion && duration <= 20);
    requestDraw();
  }

  function renderNotice() {
    const items = [];
    for (const r of runs) {
      const st = r.result.static;
      if (st.sagMm > 3) {
        const lostSpring = state.condition === 'lostGas' && r.shock.gasSpring;
        const lostRod = state.condition === 'lostGas' && !r.shock.gasSpring && r.shock.gasPressureBar > 0;
        const why = lostSpring ? 'It has no gas spring force left, so the coil alone carries the corner'
          : lostRod ? 'Its gas charge no longer helps hold the car up'
            : `The added ${fmt(state.addedLoadKg)} kg compresses the spring`;
        items.push(`${r.shock.name}: sits ${fmt(st.sagMm)} mm below the normal ride height${st.onBumpStop ? ', resting on the bump stop' : ''}. ${why}; `
          + `${fmt(Math.max(0, vehicle().bumpTravelMm - st.sagMm))} mm of bump travel is left.`);
      }
    }
    noticeBox.textContent = '';
    noticeBox.hidden = items.length === 0;
    if (items.length) {
      noticeBox.append(el('strong', { text: state.condition === 'lostGas' ? 'Lost gas charge: the car sits low.' : 'The corner sits low.' }),
        el('ul', null, items.map((t) => el('li', { text: t }))));
    }
  }

  // ---- dyno card -----------------------------------------------------------------------------
  let dynoCurves = [];
  function renderDyno() {
    const sel = selected();
    dynoCurves = sel.map((s) => ({ ...s, curve: dynoCurve(s.shock, { condition: state.condition, options: s.shock === valveShock ? runOptions(s.shock) : null }) }));
    // legend
    dynoLegend.textContent = '';
    const seen = new Map();
    for (const d of dynoCurves) {
      const sig = Array.from(d.curve.rebound).join(',') + '|' + Array.from(d.curve.compression).join(',');
      const twin = seen.get(sig);
      if (!twin) seen.set(sig, d.shock.name);
      const notes = [];
      if (twin) notes.push(`Same curve as ${twin}: the two lines lie on top of each other.`);
      if (d.shock.positionSensitive) {
        const ps = d.shock.positionSensitive;
        notes.push(`Bypass shock: the base curve is drawn; mid-travel is ${fmt(ps.midFactor ?? 0.6, 2)} of it, the last ${fmt((ps.endFraction ?? 0.2) * 100)} % of travel ${fmt(ps.endFactor ?? 1.5, 1)} times.`);
      }
      if (d.shock.accPath) notes.push('The compression line includes the oil forced through the path to the accumulator.');
      if (d.curve.cavitatesFromMs != null) notes.push(`Compression is capped from ${fmt(d.curve.cavitatesFromMs, 2)} m/s: it cavitates.`);
      dynoLegend.append(el('li', null,
        swatch(d.style), el('span', { text: d.shock.name }), qualityBadge(d.shock.dataQuality),
        notes.length ? el('span', { class: 'sb-legend-note', text: notes.join(' ') }) : null));
    }
    if (!dynoCurves.length) dynoLegend.append(el('li', { text: 'No shock selected.' }));
    drawDyno();
  }

  const DM = { left: 58, right: 14, top: 12, bottom: 34 };
  function drawDyno() {
    const { ctx, w, h } = prepCanvas(dynoCanvas, Math.max(240, Math.min(380, Math.round((dynoCanvas.clientWidth || 600) * 0.48))));
    ctx.clearRect(0, 0, w, h);
    let maxR = 1000, maxC = 500;
    for (const d of dynoCurves) {
      const n = d.curve.v.length - 1;
      maxR = Math.max(maxR, d.curve.rebound[n]);
      maxC = Math.max(maxC, d.curve.compression[n]);
    }
    const step = niceStep(maxR + maxC, Math.max(4, Math.floor((h - DM.top - DM.bottom) / 34)));
    const yMax = Math.ceil(maxR / step) * step, yMin = -Math.ceil(maxC / step) * step;
    const pw = w - DM.left - DM.right, ph = h - DM.top - DM.bottom;
    const X = (v) => DM.left + v / 1.5 * pw;
    const Y = (f) => DM.top + (yMax - f) / (yMax - yMin) * ph;
    ctx.font = font(11);
    ctx.lineWidth = 1;
    ctx.textBaseline = 'middle';
    ctx.textAlign = 'right';
    for (let f = yMin; f <= yMax + 1e-6; f += step) {
      ctx.strokeStyle = Math.abs(f) < 1e-6 ? INK2 : RULE;
      ctx.beginPath(); ctx.moveTo(DM.left, Math.round(Y(f)) + 0.5); ctx.lineTo(w - DM.right, Math.round(Y(f)) + 0.5); ctx.stroke();
      ctx.fillStyle = INK2;
      ctx.fillText(fmt(Math.abs(f)), DM.left - 6, Y(f));
    }
    ctx.textAlign = 'center';
    ctx.textBaseline = 'top';
    for (let v = 0; v <= 1.5001; v += 0.25) {
      ctx.strokeStyle = RULE;
      ctx.beginPath(); ctx.moveTo(Math.round(X(v)) + 0.5, DM.top); ctx.lineTo(Math.round(X(v)) + 0.5, h - DM.bottom); ctx.stroke();
      ctx.fillStyle = INK2;
      ctx.fillText(fmt(v, 2), X(v), h - DM.bottom + 5);
    }
    ctx.fillText('shaft speed, m/s', DM.left + pw / 2, h - 14);
    ctx.textAlign = 'left';
    ctx.textBaseline = 'top';
    ctx.fillStyle = INK;
    ctx.font = font(11, '600');
    ctx.fillText('Rebound, N', DM.left + 6, DM.top + 4);
    ctx.textBaseline = 'bottom';
    ctx.fillText('Compression, N', DM.left + 6, h - DM.bottom - 4);
    // curves
    ctx.lineWidth = 2;
    ctx.lineJoin = 'round';
    for (const d of dynoCurves) {
      ctx.strokeStyle = d.style.color;
      ctx.setLineDash(d.style.dash);
      for (const [arr, sign] of [[d.curve.rebound, 1], [d.curve.compression, -1]]) {
        ctx.beginPath();
        for (let i = 0; i < arr.length; i++) {
          const x = X(d.curve.v[i]), y = Y(sign * arr[i]);
          if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y);
        }
        ctx.stroke();
      }
    }
    ctx.setLineDash([]);
    // reading line
    const xs = Math.round(X(state.dynoSpeed)) + 0.5;
    ctx.strokeStyle = INK; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(xs, DM.top); ctx.lineTo(xs, h - DM.bottom); ctx.stroke();
    for (const d of dynoCurves) {
      const i = Math.round(state.dynoSpeed / 1.5 * (d.curve.v.length - 1));
      for (const f of [d.curve.rebound[i], -d.curve.compression[i]]) {
        ctx.fillStyle = BG; ctx.beginPath(); ctx.arc(xs, Y(f), 5, 0, 6.2832); ctx.fill();
        ctx.fillStyle = d.style.color; ctx.beginPath(); ctx.arc(xs, Y(f), 3.5, 0, 6.2832); ctx.fill();
      }
    }
    // table
    dynoSpeedValue.textContent = `${fmt(state.dynoSpeed, 2)} m/s`;
    dynoTableBody.textContent = '';
    for (const d of dynoCurves) {
      const i = Math.round(state.dynoSpeed / 1.5 * (d.curve.v.length - 1));
      const r = d.curve.rebound[i], c = d.curve.compression[i];
      dynoTableBody.append(el('tr', null,
        el('th', { scope: 'row' }, swatch(d.style, 28), ' ', d.shock.name),
        el('td', { text: fmt(r) }), el('td', { text: fmt(c) }),
        el('td', { text: c > 1 ? `${fmt(r / c, 1)} : 1` : '-' })));
    }
  }
  dynoSpeedInput.addEventListener('input', () => { state.dynoSpeed = Number(dynoSpeedInput.value); drawDyno(); });
  function dynoPointer(ev) {
    const rect = dynoCanvas.getBoundingClientRect();
    const pw = rect.width - DM.left - DM.right;
    const v = Math.min(1.5, Math.max(0.02, (ev.clientX - rect.left - DM.left) / pw * 1.5));
    state.dynoSpeed = Math.round(v * 100) / 100;
    dynoSpeedInput.value = state.dynoSpeed;
    drawDyno();
  }
  dynoCanvas.addEventListener('pointermove', dynoPointer);
  dynoCanvas.addEventListener('pointerdown', dynoPointer);

  // ---- scorecard -----------------------------------------------------------------------------
  function renderScorecard() {
    scoreBody.textContent = '';
    const r = road();
    const kmh = r.fixedSpeedKmh ?? state.speedKmh;
    scoreCaption.textContent = runs.length
      ? `${vehicle().name}; ${r.name} at ${fmt(kmh)} km/h; tyres ${fmt(state.tyre.widthMm)}/${fmt(state.tyre.aspect)}R${fmt(state.tyre.rimIn, state.tyre.rimIn % 1 ? 1 : 0)} at ${fmt(state.tyre.pressurePsi)} psi `
        + `(${fmt(runs[0].result.meta.tyreRateNmm)} N/mm); shocks ${CONDITIONS.find((c) => c.id === state.condition).name.toLowerCase()}. `
        + 'Every figure is for the whole run and does not change while the replay plays.'
      : 'No shock selected.';
    for (const run of runs) {
      const m = run.result.metrics, st = run.result.static;
      const cells = [
        [fmt(m.scores.comfort, 1), 'sb-score'], [fmt(m.scores.control, 1), 'sb-score'], [fmt(m.scores.grip, 1), 'sb-score'],
        [fmt(m.peakAccG, 2)], [fmt(m.rmsAccG, 2)], [fmt(m.peakBumpMm)], [fmt(m.peakDroopMm)],
        [m.settled ? fmt(m.settleS, 2) : `over ${fmt(m.settleS, 1)}`],
        [fmt(m.tyreLoadVariation, 2)], [fmt(m.airtimeS, 2)], [fmt(m.airShare * 100, 1)],
        [fmt(m.energyJ)], [fmt(m.peakDamperForceN)], [m.peakPressureBar != null ? fmt(m.peakPressureBar) : '\u2013'], [fmt(m.peakShaftSpeedMs, 2)],
        [fmt(m.endTempC, 1)], [fmt(m.minFade * 100)], [fmt(st.bodyFrequencyHz, 2)],
      ];
      scoreBody.append(el('tr', null,
        el('th', { scope: 'row' }, swatch(run.style, 28), ' ', run.shock.name, ' ', qualityBadge(run.shock.dataQuality)),
        cells.map(([text, cls]) => el('td', { class: cls || null, text })),
        el('td', { class: 'sb-text', text: m.warnings.length ? m.warnings.join('; ') : 'none' })));
    }
  }

  // ---- traces --------------------------------------------------------------------------------
  const TM = { left: 58, right: 14, top: 6, bottom: 6, bottomLast: 24 };

  function computeRanges() {
    for (const tr of TRACES) {
      let lo = Infinity, hi = -Infinity;
      for (const run of runs) {
        const arr = run.result.series[tr.key];
        for (let i = 0; i < arr.length; i++) { const y = arr[i]; if (y < lo) lo = y; if (y > hi) hi = y; }
      }
      tr.refs = [];
      if (!runs.length) { lo = 0; hi = 1; }
      const meta = runs.length ? runs[0].result.meta : null;
      if (tr.road && meta) {
        const arr = runs[0].result.series.roadMm;
        for (let i = 0; i < arr.length; i++) { const y = arr[i]; if (y < lo) lo = y; if (y > hi) hi = y; }
      }
      if (tr.travel && meta) {
        const stop = meta.bumpStopAtMm, metal = meta.bumpTravelMm, top = -meta.droopTravelMm;
        if (hi > stop - 15) { tr.refs.push({ y: stop, label: 'bump stop starts' }); hi = Math.max(hi, stop); }
        if (hi > metal - 12) { tr.refs.push({ y: metal, label: 'metal to metal' }); hi = Math.max(hi, metal); }
        if (lo < top + 15) { tr.refs.push({ y: top, label: 'top-out' }); lo = Math.min(lo, top); }
        tr.sub.textContent = ` ${tr.unit}; bump stop from ${fmt(stop)} mm, metal at ${fmt(metal)} mm, top-out at ${fmt(top)} mm`;
      }
      if (tr.zero) { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
      if (tr.tyre && runs.length) {
        lo = 0;
        const stat = runs[0].result.static.tyreStaticN;
        tr.refs.push({ y: stat, label: 'static load' });
        hi = Math.max(hi, stat * 1.2);
      }
      if (tr.key === 'tempC') {
        lo = Math.min(lo, CONSTANTS.ambientC); hi = Math.max(hi, 45);
        tr.refs.push({ y: CONSTANTS.fadeStartC, label: 'fade starts' });
      }
      const minSpan = tr.key === 'tempC' ? 10 : tr.key.endsWith('N') ? 400 : 10;
      if (hi - lo < minSpan) { const mid = (hi + lo) / 2; lo = mid - minSpan / 2; hi = mid + minSpan / 2; if (tr.tyre) { lo = 0; } }
      // round outward to nice numbers once, for the whole run of every selected shock
      const pad = (hi - lo) * 0.04;
      const nr = niceRange(tr.tyre ? 0 : lo - pad, hi + pad, 4);
      tr.yMin = tr.tyre ? 0 : nr.min;
      tr.yMax = nr.max;
      tr.yStep = nr.step;
    }
  }

  function timeWindow() {
    if (!state.windowS || state.windowS >= duration) return [0, duration];
    let a = state.playT - state.windowS / 2;
    a = Math.max(0, Math.min(duration - state.windowS, a));
    return [a, a + state.windowS];
  }

  // Length along a drawn line from its first sample, in pixels. A dashed line in a scrolling
  // window starts its dashes from here, so the dashes stay on the curve instead of crawling.
  function dashLengths(tr, run, arr, sx, sy) {
    const key = `${runsVersion}|${sx}|${sy}`;
    if (tr.dashKey !== key) { tr.dashKey = key; tr.dashCum.clear(); }
    let cum = tr.dashCum.get(run.slot);
    if (!cum) {
      cum = new Float64Array(arr.length);
      const dx = sampleDt * sx;
      for (let i = 1; i < arr.length; i++) {
        const dy = (arr[i] - arr[i - 1]) * sy;
        cum[i] = cum[i - 1] + Math.sqrt(dx * dx + dy * dy);
      }
      tr.dashCum.set(run.slot, cum);
    }
    return cum;
  }

  function drawSeries(ctx, arr, tMin, tMax, X, Y, plotW, dashed = null) {
    const i0 = Math.max(0, Math.floor(tMin / sampleDt));
    const i1 = Math.min(arr.length - 1, Math.ceil(tMax / sampleDt));
    const n = i1 - i0 + 1;
    if (n < 2) return;
    ctx.lineDashOffset = 0;
    if (dashed && i0 > 0 && n <= plotW * 2) {
      const period = dashed.run.style.dash.reduce((a, b) => a + b, 0);
      if (period > 0) ctx.lineDashOffset = dashLengths(dashed.tr, dashed.run, arr, dashed.sx, dashed.sy)[i0] % period;
    }
    ctx.beginPath();
    if (n <= plotW * 2) {
      for (let i = i0; i <= i1; i++) {
        const x = X(i * sampleDt), y = Y(arr[i]);
        if (i === i0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
    } else {
      // many samples per pixel: draw the low and high of each pixel column
      const perPx = n / plotW;
      for (let c = 0; c < plotW; c++) {
        const a = i0 + Math.floor(c * perPx), b = Math.min(i1, i0 + Math.floor((c + 1) * perPx));
        let lo = arr[a], hi = arr[a], iLo = a, iHi = a;
        for (let i = a + 1; i <= b; i++) {
          const y = arr[i];
          if (y < lo) { lo = y; iLo = i; } else if (y > hi) { hi = y; iHi = i; }
        }
        const x = X((a + b) / 2 * sampleDt);
        const y1 = Y(iLo < iHi ? lo : hi), y2 = Y(iLo < iHi ? hi : lo);
        if (c === 0) ctx.moveTo(x, y1); else ctx.lineTo(x, y1);
        ctx.lineTo(x, y2);
      }
    }
    ctx.stroke();
    ctx.lineDashOffset = 0;
  }

  function visibleTraces() { return TRACES.filter((t) => !t.box.hidden); }

  function renderTraceLayer(tr, w, h, dpr, tMin, tMax, isLast) {
    if (!tr.layer) tr.layer = document.createElement('canvas');
    tr.layer.width = Math.round(w * dpr); tr.layer.height = Math.round(h * dpr);
    const ctx = tr.layer.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);
    const bottom = isLast ? TM.bottomLast : TM.bottom;
    const pw = w - TM.left - TM.right, ph = h - TM.top - bottom;
    const X = (t) => TM.left + (t - tMin) / (tMax - tMin) * pw;
    const Y = (y) => TM.top + (tr.yMax - y) / (tr.yMax - tr.yMin) * ph;
    ctx.font = font(11);
    ctx.lineWidth = 1;
    // grid: the y ticks sit on the fixed, rounded range worked out in computeRanges
    const yt = { step: tr.yStep, values: [] };
    const nTicks = Math.round((tr.yMax - tr.yMin) / tr.yStep);
    for (let i = 0; i <= nTicks; i++) {
      const v = tr.yMin + i * tr.yStep;
      yt.values.push(Math.abs(v) < tr.yStep * 1e-9 ? 0 : v);
    }
    ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    for (const v of yt.values) {
      ctx.strokeStyle = v === 0 ? INK2 : RULE;
      ctx.beginPath(); ctx.moveTo(TM.left, Math.round(Y(v)) + 0.5); ctx.lineTo(w - TM.right, Math.round(Y(v)) + 0.5); ctx.stroke();
      ctx.fillStyle = INK2;
      ctx.fillText(fmtTick(v, yt.step), TM.left - 6, Y(v));
    }
    const xt = ticks(tMin, tMax, Math.max(4, Math.floor(pw / 80)));
    ctx.textAlign = 'center'; ctx.textBaseline = 'top';
    for (const v of xt.values) {
      ctx.strokeStyle = RULE;
      ctx.beginPath(); ctx.moveTo(Math.round(X(v)) + 0.5, TM.top); ctx.lineTo(Math.round(X(v)) + 0.5, h - bottom); ctx.stroke();
      if (isLast) { ctx.fillStyle = INK2; ctx.fillText(`${fmtTick(v, xt.step)} s`, X(v), h - bottom + 5); }
    }
    if (!runs.length) return;
    // the stretch of time the obstacle is under the wheel
    const meta = runs[0].result.meta;
    if (meta.tObstacleEndS > meta.tObstacleStartS) {
      const xa = Math.max(TM.left, X(meta.tObstacleStartS)), xb = Math.min(w - TM.right, X(meta.tObstacleEndS));
      if (xb > xa) { ctx.fillStyle = 'rgba(20,22,21,0.045)'; ctx.fillRect(xa, TM.top, xb - xa, ph); }
    }
    ctx.save();
    ctx.beginPath(); ctx.rect(TM.left, TM.top, pw, ph); ctx.clip();
    // reference lines
    ctx.font = font(10.5);
    ctx.textAlign = 'right'; ctx.textBaseline = 'bottom';
    for (const ref of tr.refs) {
      ctx.strokeStyle = INK; ctx.setLineDash([1, 3]);
      ctx.beginPath(); ctx.moveTo(TM.left, Math.round(Y(ref.y)) + 0.5); ctx.lineTo(w - TM.right, Math.round(Y(ref.y)) + 0.5); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = INK;
      const ty = Y(ref.y) - 2 < TM.top + 12 ? Y(ref.y) + 13 : Y(ref.y) - 2;
      ctx.fillText(ref.label, w - TM.right - 4, ty);
    }
    ctx.lineJoin = 'round';
    if (tr.road) {
      ctx.strokeStyle = '#9aa09c'; ctx.lineWidth = 1.25; ctx.setLineDash([]);
      drawSeries(ctx, runs[0].result.series.roadMm, tMin, tMax, X, Y, pw);
    }
    ctx.lineWidth = 2;
    const sx = pw / (tMax - tMin), sy = ph / (tr.yMax - tr.yMin);
    for (const run of runs) {
      ctx.strokeStyle = run.style.color;
      ctx.setLineDash(run.style.dash);
      drawSeries(ctx, run.result.series[tr.key], tMin, tMax, X, Y, pw,
        run.style.dash.length ? { tr, run, sx, sy } : null);
    }
    ctx.setLineDash([]);
    ctx.restore();
  }

  function drawTraces() {
    const win = timeWindow();
    const cursorT = state.hoverT ?? state.playT;
    const vis = visibleTraces();
    let lastShared = -1;
    vis.forEach((tr, idx) => { if (!tr.wholeRun) lastShared = idx; });
    vis.forEach((tr, idx) => {
      const [tMin, tMax] = tr.wholeRun ? [0, duration] : win;
      const isLast = tr.wholeRun || idx === lastShared;      // these carry the time labels
      const cssH = tr.height + (isLast ? TM.bottomLast - TM.bottom : 0);
      const { ctx, w, h, dpr } = prepCanvas(tr.canvas, cssH);
      const key = `${runsVersion}|${w}|${h}|${dpr}|${tMin}|${tMax}|${isLast}`;
      if (tr.layerKey !== key) { renderTraceLayer(tr, w, h, dpr, tMin, tMax, isLast); tr.layerKey = key; }
      ctx.clearRect(0, 0, w, h);
      ctx.drawImage(tr.layer, 0, 0, w, h);
      if (!runs.length) return;
      const bottom = isLast ? TM.bottomLast : TM.bottom;
      const pw = w - TM.left - TM.right, ph = h - TM.top - bottom;
      if (tr.wholeRun && (win[0] > 0 || win[1] < duration)) {
        const xa = TM.left + win[0] / duration * pw, xb = TM.left + win[1] / duration * pw;
        ctx.fillStyle = 'rgba(20,22,21,0.10)';
        ctx.fillRect(xa, TM.top, Math.max(2, xb - xa), ph);
      }
      if (cursorT < tMin || cursorT > tMax) return;
      const x = TM.left + (cursorT - tMin) / (tMax - tMin) * pw;
      ctx.strokeStyle = INK; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(Math.round(x) + 0.5, TM.top); ctx.lineTo(Math.round(x) + 0.5, TM.top + ph); ctx.stroke();
      for (const run of runs) {
        const yv = sampleAt(run.result.series[tr.key], cursorT, sampleDt);
        const y = TM.top + (tr.yMax - yv) / (tr.yMax - tr.yMin) * ph;
        if (y < TM.top - 2 || y > TM.top + ph + 2) continue;
        ctx.fillStyle = BG; ctx.beginPath(); ctx.arc(x, y, 5, 0, 6.2832); ctx.fill();
        ctx.fillStyle = run.style.color; ctx.beginPath(); ctx.arc(x, y, 3.5, 0, 6.2832); ctx.fill();
      }
    });
  }

  // Every cell of the live table has a fixed width and every flag has its own reserved place,
  // so nothing below the table moves while the replay runs.
  let readoutCells = [];
  // the times the table and the panel figures are read at, and when they last changed
  let readT = 0, panelT = 0, lastReadTs = null;
  function renderReadoutRows() {
    readoutBody.textContent = '';
    readoutCells = runs.map((run) => {
      const tds = Array.from({ length: 7 }, () => el('td'));
      const chips = LIVE_FLAGS.map((f) => ({ id: f.id, node: el('span', { class: 'sb-flag', text: f.text }) }));
      readoutBody.append(el('tr', null, el('th', { scope: 'row' }, swatch(run.style, 28), ' ', run.shock.name), tds,
        el('td', { class: 'sb-text sb-flags' }, chips.map((c) => [c.node, ' ']))));
      return { run, tds, chips };
    });
  }

  function liveFlags(run, t) {
    const on = heldFlags(run.result, t);
    return LIVE_FLAGS.filter((f) => on[f.id]).map((f) => f.text);
  }

  function updateReadout() {
    const t = readT;
    readoutCaption.textContent = `Values at ${fmt(t, 2)} s (${state.hoverT != null ? 'under the pointer' : 'at the time marker'}). `
      + `While the replay plays they change ${fmt(1000 / READOUT_MS)} time${READOUT_MS >= 1000 ? '' : 's'} a second. A flag stays up for ${fmt(FLAG_HOLD_S, 1)} s after its cause.`;
    for (const { run, tds, chips } of readoutCells) {
      const s = run.result.series;
      tds[0].textContent = fmt(sampleAt(s.bodyMm, t, sampleDt), 1);
      tds[1].textContent = fmt(sampleAt(s.travelMm, t, sampleDt), 1);
      tds[2].textContent = fmt(sampleAt(s.shaftSpeedMs, t, sampleDt), 2);
      tds[3].textContent = fmt(sampleAt(s.damperForceN, t, sampleDt));
      tds[4].textContent = fmt(sampleAt(s.tyreLoadN, t, sampleDt));
      tds[5].textContent = fmt(sampleAt(s.tempC, t, sampleDt), 1);
      tds[6].textContent = fmt(sampleAt(s.fade, t, sampleDt) * (1 - CONSTANTS.aerationDampingLoss * sampleAt(s.aeration, t, sampleDt)) * 100);
      const on = heldFlags(run.result, t);
      for (const c of chips) c.node.classList.toggle('sb-on', !!on[c.id]);
    }
  }

  function tracePointer(tr, ev, seek) {
    if (!runs.length) return;
    const rect = tr.canvas.getBoundingClientRect();
    const [tMin, tMax] = tr.wholeRun ? [0, duration] : timeWindow();
    const pw = rect.width - TM.left - TM.right;
    const u = (ev.clientX - rect.left - TM.left) / pw;
    const t = Math.max(tMin, Math.min(tMax, tMin + u * (tMax - tMin)));
    if (seek) { setPlaying(false); state.playT = t; state.hoverT = state.windowS ? null : t; }
    else state.hoverT = t;
    requestDraw();
  }
  for (const tr of TRACES) {
    tr.canvas.addEventListener('pointermove', (ev) => tracePointer(tr, ev, false));
    tr.canvas.addEventListener('pointerdown', (ev) => tracePointer(tr, ev, true));
    tr.canvas.addEventListener('pointerleave', () => { state.hoverT = null; requestDraw(); });
  }
  windowSelect.addEventListener('change', () => { state.windowS = Number(windowSelect.value); state.hoverT = null; requestDraw(); });

  // ---- animation -----------------------------------------------------------------------------
  const PANEL_H = 290;
  const SCENE = { xMin: -0.47, xMax: 0.88, yMin: -0.34, yMax: 1.30 };   // metres, wheel centre at x = 0
  let animLayout = { cols: 1, rows: 1, panelW: 200 };

  function layoutCanvases() {
    const n = Math.max(1, runs.length);
    const w = Math.max(120, Math.floor(animCanvas.clientWidth || animCanvas.parentNode.clientWidth || 600));
    const cols = Math.max(1, Math.min(n, Math.floor(w / 150)));
    const rows = Math.ceil(n / cols);
    animLayout = { cols, rows, panelW: w / cols };
    prepCanvas(animCanvas, rows * PANEL_H);
  }

  function drawSpring(ctx, x, yTop, yBot, halfW, coils) {
    const n = coils * 2;
    ctx.beginPath();
    ctx.moveTo(x, yBot);
    for (let i = 0; i <= n; i++) {
      const y = yBot + (yTop - yBot) * (i + 0.5) / (n + 1);
      ctx.lineTo(x + (i % 2 ? halfW : -halfW), y);
    }
    ctx.lineTo(x, yTop);
    ctx.stroke();
  }

  function drawPanel(ctx, run, px, py, pw, t, tRead) {
    const res = run.result, meta = res.meta, s = res.series;
    const scale = Math.min(pw / (SCENE.xMax - SCENE.xMin), (PANEL_H - 44) / (SCENE.yMax - SCENE.yMin));
    const sceneW = (SCENE.xMax - SCENE.xMin) * scale;
    const ox = px + (pw - sceneW) / 2 - SCENE.xMin * scale;      // pixel x of the wheel centre
    const oy = py + PANEL_H - 8 + SCENE.yMin * scale;            // pixel y of road level 0
    const X = (m) => ox + m * scale;
    const Y = (m) => oy - m * scale;
    const R = meta.tyreRadiusM;
    const zu = sampleAt(s.wheelMm, t, sampleDt) * 1e-3;
    const zs = sampleAt(s.bodyMm, t, sampleDt) * 1e-3;
    const travel = zu - zs;
    const dist = meta.speedMs * (t - meta.tObstacleStartS);       // road distance under the wheel centre
    const rd = roadById(meta.roadId);
    const rp = { speed: meta.speedMs, tyreRadius: R };
    const wheelY = R - meta.staticTyreDeflectionM + zu;           // wheel centre height
    const axleTop = wheelY + 0.035;
    const railBottom = R - meta.staticTyreDeflectionM + 0.34 + zs;
    const archBottom = railBottom + 0.19;

    ctx.save();
    ctx.beginPath(); ctx.rect(px + 1, py + 1, pw - 2, PANEL_H - 2); ctx.clip();

    // wheel
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = INK;
    ctx.fillStyle = '#c9cdca';
    ctx.beginPath(); ctx.arc(X(0), Y(wheelY), R * scale, 0, 6.2832); ctx.fill(); ctx.stroke();
    ctx.fillStyle = BG;
    ctx.beginPath(); ctx.arc(X(0), Y(wheelY), R * 0.56 * scale, 0, 6.2832); ctx.fill(); ctx.stroke();
    const ang = dist / R;
    ctx.beginPath();
    for (let k = 0; k < 5; k++) {
      const a = ang + k * 1.2566;
      ctx.moveTo(X(0) + Math.cos(a) * R * 0.12 * scale, Y(wheelY) + Math.sin(a) * R * 0.12 * scale);
      ctx.lineTo(X(0) + Math.cos(a) * R * 0.56 * scale, Y(wheelY) + Math.sin(a) * R * 0.56 * scale);
    }
    ctx.stroke();

    // road (drawn over the tyre, so the tyre looks pressed flat where it touches)
    ctx.beginPath();
    const x0 = px, x1 = px + pw;
    ctx.moveTo(x0, py + PANEL_H);
    for (let x = x0; x <= x1 + 2; x += 2) ctx.lineTo(x, Y(rd.profile(dist + (x - ox) / scale, rp)));
    ctx.lineTo(x1, py + PANEL_H);
    ctx.closePath();
    ctx.fillStyle = WASH; ctx.fill();
    ctx.beginPath();
    for (let x = x0; x <= x1 + 2; x += 2) {
      const y = Y(rd.profile(dist + (x - ox) / scale, rp));
      if (x === x0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.strokeStyle = INK; ctx.lineWidth = 1.5; ctx.stroke();
    // marks every 0.25 m that travel with the road
    ctx.strokeStyle = INK2; ctx.lineWidth = 1;
    const sLeft = dist + (x0 - ox) / scale, sRight = dist + (x1 - ox) / scale;
    ctx.beginPath();
    for (let m = Math.ceil(sLeft / 0.25) * 0.25; m <= sRight; m += 0.25) {
      const x = ox + (m - dist) * scale, y = Y(rd.profile(m, rp));
      ctx.moveTo(x, y + 3); ctx.lineTo(x - 4, y + 9);
    }
    ctx.stroke();

    // axle beam
    ctx.fillStyle = '#8d938f'; ctx.strokeStyle = INK; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.rect(X(-0.05), Y(axleTop), 0.90 * scale, 0.07 * scale); ctx.fill(); ctx.stroke();
    ctx.fillStyle = INK; ctx.beginPath(); ctx.arc(X(0), Y(wheelY), R * 0.11 * scale, 0, 6.2832); ctx.fill();

    // body: wheel arch plate and chassis rail
    ctx.fillStyle = '#e3e6e3'; ctx.strokeStyle = INK;
    ctx.beginPath();
    ctx.moveTo(X(-0.46), Y(archBottom + 0.12));
    ctx.lineTo(X(0.86), Y(archBottom + 0.12));
    ctx.lineTo(X(0.86), Y(railBottom));
    ctx.lineTo(X(0.47), Y(railBottom));
    ctx.lineTo(X(0.47), Y(archBottom));
    ctx.lineTo(X(-0.46), Y(archBottom));
    ctx.closePath(); ctx.fill(); ctx.stroke();

    // bump stop: hangs from the rail, touches the axle when the stop starts to work
    const stopLen = Math.max(0.02, 0.305 - meta.bumpStopAtMm * 1e-3);
    const squash = Math.max(0, travel - meta.bumpStopAtMm * 1e-3);
    ctx.fillStyle = INK;
    ctx.beginPath(); ctx.rect(X(0.49), Y(railBottom), 0.05 * scale, Math.max(2, (stopLen - squash) * scale)); ctx.fill();

    // coil spring
    ctx.strokeStyle = INK; ctx.lineWidth = 2; ctx.lineJoin = 'round';
    drawSpring(ctx, X(0.635), Y(railBottom), Y(axleTop), 0.055 * scale, 6);

    // shock: body on the axle, rod up to the rail, in the colour of its line
    const oleo = !!run.shock.gasSpring;
    const bodyLen = 0.19, bodyW = (oleo ? 0.062 : 0.05) * scale, rodW = Math.max(1.5, (oleo ? 0.034 : 0.014) * scale);
    ctx.strokeStyle = run.style.color; ctx.lineWidth = rodW;
    ctx.beginPath(); ctx.moveTo(X(0.785), Y(railBottom)); ctx.lineTo(X(0.785), Y(axleTop + bodyLen * 0.5)); ctx.stroke();
    ctx.fillStyle = run.style.color;
    ctx.beginPath(); ctx.rect(X(0.785) - bodyW / 2, Y(axleTop + bodyLen), bodyW, bodyLen * scale); ctx.fill();
    ctx.strokeStyle = INK; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.rect(X(0.785) - bodyW / 2, Y(axleTop + bodyLen), bodyW, bodyLen * scale); ctx.stroke();

    ctx.restore();

    // text: name with its line style, then live figures and flags
    ctx.strokeStyle = run.style.color; ctx.lineWidth = 2.5; ctx.setLineDash(run.style.dash);
    ctx.beginPath(); ctx.moveTo(px + 8, py + 12.5); ctx.lineTo(px + 36, py + 12.5); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = INK; ctx.font = font(11.5, '600'); ctx.textAlign = 'left'; ctx.textBaseline = 'middle';
    let name = run.shock.name;
    const maxW = pw - 50;
    if (ctx.measureText(name).width > maxW) {
      while (name.length > 4 && ctx.measureText(name + '…').width > maxW) name = name.slice(0, -1);
      name += '…';
    }
    ctx.fillText(name, px + 42, py + 13);
    ctx.font = font(11); ctx.fillStyle = INK2;
    // the figures change at the slow readout rate, not every frame
    const trMm = Math.round(sampleAt(s.travelMm, tRead, sampleDt));
    ctx.fillText(`travel ${trMm > 0 ? '+' : trMm < 0 ? '-' : ''}${Math.abs(trMm)} mm, ${fmt(sampleAt(s.tempC, tRead, sampleDt))} °C`, px + 8, py + 29);
    const flags = liveFlags(run, t);
    if (flags.length) {
      ctx.fillStyle = INK; ctx.font = font(11, '700');
      ctx.fillText(flags.join(', ').toUpperCase(), px + 8, py + 44);
    }
    // panel frame
    ctx.strokeStyle = RULE; ctx.lineWidth = 1;
    ctx.strokeRect(px + 0.5, py + 0.5, pw - 1, PANEL_H - 1);
  }

  function drawAnim() {
    const { ctx, w, h } = prepCanvas(animCanvas, animLayout.rows * PANEL_H);
    ctx.clearRect(0, 0, w, h);
    if (!runs.length) {
      ctx.fillStyle = INK2; ctx.font = font(13); ctx.textAlign = 'left'; ctx.textBaseline = 'top';
      ctx.fillText('Tick a shock above to see it run.', 8, 12);
      return;
    }
    const pw = w / animLayout.cols;
    runs.forEach((run, i) => {
      drawPanel(ctx, run, (i % animLayout.cols) * pw, Math.floor(i / animLayout.cols) * PANEL_H, pw, state.playT, panelT);
    });
  }

  // ---- frame loop ----------------------------------------------------------------------------
  let rafId = 0, lastTs = null, scrubbing = false;

  function setPlaying(on) {
    if (on && state.playT >= duration - 1e-6) state.playT = 0;
    state.playing = !!on;
    playButton.textContent = state.playing ? 'Pause' : 'Play';
    playButton.setAttribute('aria-pressed', state.playing ? 'true' : 'false');
    lastTs = null;
    if (on) requestDraw();
  }

  function frame(ts) {
    rafId = 0;
    if (destroyed) return;
    if (state.playing) {
      if (lastTs != null) {
        state.playT += Math.min(0.1, (ts - lastTs) / 1000) * state.rate;
        if (state.playT >= duration) { state.playT = duration; setPlaying(false); }
      }
      lastTs = ts;
    }
    // figures: at once when paused, scrubbed or pointed at; at a slow steady rate while playing
    const tick = lastReadTs == null || ts - lastReadTs >= READOUT_MS;
    if (tick) lastReadTs = ts;
    if (!state.playing || tick) {
      panelT = state.playT;
      timeValue.textContent = `${fmt(state.playT, state.playing ? 1 : 2)} s of ${fmt(duration, 2)} s`;
    }
    if (!state.playing || state.hoverT != null || tick) {
      readT = state.hoverT ?? state.playT;
      updateReadout();
    }
    drawAnim();
    drawTraces();
    if (!scrubbing) scrubInput.value = state.playT;
    if (state.playing) requestDraw();
  }

  function requestDraw() {
    if (!rafId && !destroyed) rafId = requestAnimationFrame(frame);
  }

  playButton.addEventListener('click', () => setPlaying(!state.playing));
  for (const r of rateRadios) {
    r.input.addEventListener('change', () => { if (r.input.checked) state.rate = r.rate; });
  }
  scrubInput.addEventListener('input', () => {
    scrubbing = true;
    setPlaying(false);
    state.playT = Number(scrubInput.value);
    requestDraw();
  });
  scrubInput.addEventListener('change', () => { scrubbing = false; });

  // ---- resize --------------------------------------------------------------------------------
  let lastWidth = 0;
  const onResize = () => {
    const w = root.clientWidth;
    if (w === lastWidth) return;
    lastWidth = w;
    layoutCanvases();
    drawDyno();
    requestDraw();
  };
  let resizeObserver = null;
  if (typeof ResizeObserver === 'function') {
    resizeObserver = new ResizeObserver(onResize);
    resizeObserver.observe(root);
  } else if (typeof window !== 'undefined') {
    window.addEventListener('resize', onResize);
  }

  // ---- go ------------------------------------------------------------------------------------
  roadSelect.value = state.roadId;
  syncControls();
  await runAll();

  return {
    destroy() {
      destroyed = true;
      clearTimeout(debounceTimer);
      if (rafId) cancelAnimationFrame(rafId);
      if (resizeObserver) resizeObserver.disconnect();
      else if (typeof window !== 'undefined') window.removeEventListener('resize', onResize);
      root.textContent = '';
      root.classList.remove('shock-bench');
    },
    getState: () => ({ ...state, slots: [...state.slots] }),
    getRuns: () => runs.map((r) => ({ shockId: r.shock.id, metrics: r.result.metrics, static: r.result.static })),
  };
}

export default mount;
