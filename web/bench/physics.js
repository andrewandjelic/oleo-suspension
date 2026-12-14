// Shock bench physics: a quarter-car model of one Land Rover Defender corner.
// Pure functions, no DOM. Works in the browser and in Node (ES module).
//
// Coordinates
//   zs  body (sprung mass) height, m, up positive, 0 = nominal ride height on a flat road
//   zu  wheel centre (unsprung mass) height, m, up positive, 0 = static position on a flat road
//   zr  road height under the tyre, m
//   x   suspension compression = zu - zs, m, relative to nominal ride height (positive = bump)
//   v   shaft speed = dx/dt, m/s (positive = compression)
//
// Force convention: every suspension force is "the force that pushes the body up and the axle
// down". A damper force is positive in compression and negative in rebound.
//
// Tyre: a linear spring with a little damping that can only push (the force is zero once the
// tyre leaves the road). With config.tyre the spring rate comes from the tyre size and pressure
// (tyreModel below) and the road is averaged over the length of the contact patch. Without it
// the vehicle preset's fixed rate is used and the tyre touches the road at one point.

export const G = 9.80665;

export const CONSTANTS = Object.freeze({
  simHz: 2000,                 // fixed-step RK4
  outHz: 250,                  // decimated output
  gasExponent: 1.3,            // polytropic exponent of the gas spring
  gasMinVolumeFraction: 0.05,  // gas volume never goes below this fraction of the ride volume
  ambientC: 25,
  fadeStartC: 40,
  fadeFloor: 0.45,
  frictionSmoothingMs: 0.005,  // tanh(v / 0.005)
  aerationRate: 0.6,           // 1/m: da/dt = rate * (|v| - onset) * (1 - a) - a / decay
  aerationDecayS: 4,
  aerationDampingLoss: 0.5,    // damping x (1 - 0.5 a)
  nonGasAerationOnsetMs: 0.45, // onset used when a gas shock has lost its charge
  atmosphereBar: 1.0,          // floor for the cavitation limit when the gas charge is gone
  oilDensityKgM3: 850,         // shock oil, for the pressure lost through a hole
  holeCd: 0.7,                 // flow factor of a sharp-edged hole
  blowOffRiseNsPerM: 150,      // how fast the force still climbs once a blow-off valve is open
  tyreDampingNsPerM: 350,     // my estimate, the same at every pressure
  tyreRadiusM: 0.40,
  contactLengthMinM: 0.08,     // floor and cap on the contact patch length
  contactLengthMaxOfDiameter: 0.4,
  bumpStopRateNPerM: 60e3,     // initial rate of the rubber bump stop
  bumpStopFullLoadFactor: 4,   // stop force at metal contact = this x static corner weight
  metalRateNPerM: 1500e3,      // beyond metal contact
  topOutRateNPerM: 500e3,
  leadInS: 0.4,                // flat road before the obstacle
  tailS: 4,                    // flat road after the obstacle
  metricWindowAfterS: 2,       // RMS figures cover the obstacle plus this long after it
  settleBandM: 0.005,
  wornDampingFactor: 0.6,
  wornFrictionFactor: 0.5,
  // gas mixed into the oil (see "Springy oil" below)
  oilGasMinCc: 1,              // smallest pocket the model takes; less than this counts as none
  oilGasMinRatio: 0.3,         // the pocket is never squeezed below this fraction of its volume
});

export const CONDITIONS = Object.freeze([
  { id: 'new', name: 'New' },
  { id: 'worn', name: 'Worn' },
  { id: 'lostGas', name: 'Lost gas charge' },
]);

const TWO_PI = Math.PI * 2;
const areaFromDiameterMm = (d) => Math.PI * (d * 1e-3) * (d * 1e-3) / 4;

// ---------------------------------------------------------------------------------------------
// Roads. profile(s, p) gives the road height in metres at distance s (m) from the start of the
// obstacle; s < 0 is the flat lead-in. p = { speed (m/s), tyreRadius (m) }.
// ---------------------------------------------------------------------------------------------

const WASH_AMPL = 0.0125;   // 25 mm peak to peak
const WASH_PITCH = 0.6;

function washboard(s, length) {
  if (s <= 0 || s >= length) return 0;
  // one pitch of fade-in and fade-out so the run starts and ends on the flat
  const ramp = Math.min(1, s / WASH_PITCH, (length - s) / WASH_PITCH);
  return WASH_AMPL * ramp * Math.sin(TWO_PI * s / WASH_PITCH);
}

export const ROADS = Object.freeze([
  {
    id: 'speed-bump',
    name: 'Sharp speed bump',
    description: '100 mm high, 400 mm long cosine bump: a tall car-park bump, far harsher than a street hump at any speed',
    defaultSpeedKmh: 30,
    endHeightM: 0,
    length: () => 0.4,
    profile: (s) => (s <= 0 || s >= 0.4) ? 0 : 0.05 * (1 - Math.cos(TWO_PI * s / 0.4)),
  },
  {
    id: 'road-hump',
    name: 'Road hump',
    description: '75 mm high, 3.7 m long rounded hump, the usual street kind',
    defaultSpeedKmh: 30,
    endHeightM: 0,
    length: () => 3.7,
    profile: (s) => (s <= 0 || s >= 3.7) ? 0 : 0.0375 * (1 - Math.cos(TWO_PI * s / 3.7)),
  },
  {
    id: 'pothole',
    name: 'Pothole',
    description: '80 mm deep, 600 mm long, sharp edges with a 50 mm ramp',
    defaultSpeedKmh: 50,
    endHeightM: 0,
    length: () => 0.6,
    profile: (s) => {
      if (s <= 0 || s >= 0.6) return 0;
      if (s < 0.05) return -0.08 * (s / 0.05);
      if (s > 0.55) return -0.08 * ((0.6 - s) / 0.05);
      return -0.08;
    },
  },
  {
    id: 'washboard',
    name: 'Washboard',
    description: 'corrugations 25 mm peak to peak, 600 mm pitch, 60 m long',
    defaultSpeedKmh: 30,
    pitchM: WASH_PITCH,
    endHeightM: 0,
    length: () => 60,
    profile: (s) => washboard(s, 60),
  },
  {
    id: 'rock-step',
    name: 'Rock step up',
    description: '150 mm step, edge smoothed by the tyre radius',
    defaultSpeedKmh: 5,
    endHeightM: 0.15,
    length: (p) => Math.sqrt(p.tyreRadius ** 2 - (p.tyreRadius - 0.15) ** 2),
    profile: (s, p) => {
      const R = p.tyreRadius, h = 0.15;
      const d0 = Math.sqrt(R * R - (R - h) * (R - h));
      if (s <= 0) return 0;
      if (s >= d0) return h;
      const d = d0 - s;                       // wheel centre to the step edge
      return Math.sqrt(R * R - d * d) - (R - h);
    },
  },
  {
    id: 'whoops',
    name: 'Whoops',
    description: '4 sine bumps 200 mm high, 3 m pitch',
    defaultSpeedKmh: 10,
    endHeightM: 0,
    length: () => 12,
    profile: (s) => (s <= 0 || s >= 12) ? 0 : 0.1 * (1 - Math.cos(TWO_PI * s / 3)),
  },
  {
    id: 'drop-off',
    name: 'Drop off',
    description: 'wheel falls 250 mm off a ledge',
    defaultSpeedKmh: 10,
    endHeightM: -0.25,
    length: (p) => Math.sqrt(p.tyreRadius ** 2 - (p.tyreRadius - 0.25) ** 2),
    profile: (s, p) => {
      const R = p.tyreRadius, h = 0.25;
      const d1 = Math.sqrt(R * R - (R - h) * (R - h));
      if (s <= 0) return 0;
      if (s >= d1) return -h;
      return Math.sqrt(R * R - s * s) - R;   // the tyre rolls round the ledge corner
    },
  },
  {
    id: 'cattle-grid',
    name: 'Cattle grid / sharp chatter',
    description: '15 mm bars at 150 mm pitch, 6 m long',
    defaultSpeedKmh: 15,
    endHeightM: 0,
    length: () => 6,
    profile: (s) => {
      if (s <= 0 || s >= 6) return 0;
      const u = s % 0.15;
      return u < 0.06 ? 0.0075 * (1 - Math.cos(TWO_PI * u / 0.06)) : 0;
    },
  },
  {
    id: 'heat-run',
    name: 'Long washboard heat run',
    description: 'the same corrugations for 120 s, to show temperature and fade. The usual 20 km/h '
      + 'is close to the speed where the wheel bounces hardest on this pitch, the worst case for heat',
    defaultSpeedKmh: 20,
    heatRun: true,
    pitchM: WASH_PITCH,
    endHeightM: 0,
    length: (p) => p.speed * 120,
    profile: (s, p) => washboard(s, p.speed * 120),
  },
]);

export const FLAT_ROAD = Object.freeze({
  id: 'flat', name: 'Flat road', description: 'no obstacle', defaultSpeedKmh: 30,
  endHeightM: 0, length: () => 0, profile: () => 0,
});

export function roadById(id) {
  if (id && typeof id === 'object') return id;
  if (id === 'flat') return FLAT_ROAD;
  const r = ROADS.find((x) => x.id === id);
  if (!r) throw new Error(`unknown road "${id}"`);
  return r;
}

// ---------------------------------------------------------------------------------------------
// Tyre
// ---------------------------------------------------------------------------------------------

export const PSI_TO_KPA = 6.894757;
export const psiToBar = (psi) => psi * PSI_TO_KPA / 100;

// Sizes common on Defenders. 7.50R16 has no metric marking: it is entered as 215 mm wide with a
// 92 % profile (about 802 mm tall), which is an estimate.
export const TYRE_SIZES = Object.freeze([
  { id: '7.50R16', name: '7.50R16', widthMm: 215, aspect: 92, rimIn: 16 },
  { id: '235/85R16', name: '235/85R16 (standard)', widthMm: 235, aspect: 85, rimIn: 16, standard: true },
  { id: '265/75R16', name: '265/75R16', widthMm: 265, aspect: 75, rimIn: 16 },
  { id: '255/85R16', name: '255/85R16', widthMm: 255, aspect: 85, rimIn: 16 },
  { id: '285/75R16', name: '285/75R16', widthMm: 285, aspect: 75, rimIn: 16 },
  { id: '315/75R16', name: '315/75R16 (35x12.5R16)', widthMm: 315, aspect: 75, rimIn: 16 },
]);

// Quick pressure choices. basis says where each figure comes from.
//   handbook: Land Rover "Tire Specification and Pressure" table (publication LRL103499101, 2009),
//     Defender 110, 2007 model year onwards, 7.50R16 and 235/85R16: normal load front 2.1 bar
//     (30 psi), rear 3.3 bar (48 psi); gross vehicle weight front 2.1 bar, rear 4.5 bar (65 psi).
//   guide: 4X4 Australia, "How to manage tyre pressures": rough gravel 26 to 32 psi, rock
//     crawling from 22 psi, soft sand down to 16 psi, light-truck tyres.
//   common practice: an all-round road figure between the handbook front and rear values.
export const TYRE_PRESSURE_PRESETS = Object.freeze([
  { id: 'road', name: 'Road', psi: 35, basis: 'common practice' },
  { id: 'handbook-front', name: 'Handbook front', psi: 30, basis: 'handbook' },
  { id: 'handbook-rear', name: 'Handbook rear', psi: 48, basis: 'handbook' },
  { id: 'corrugations', name: 'Gravel and corrugations', psi: 26, basis: 'guide' },
  { id: 'rocks', name: 'Rocks', psi: 22, basis: 'guide' },
  { id: 'sand', name: 'Sand', psi: 16, basis: 'guide' },
]);

export const DEFAULT_TYRE = Object.freeze({ widthMm: 235, aspect: 85, rimIn: 16, pressurePsi: 35 });

/**
 * Vertical stiffness of a belted radial tyre, N/m, from its size and pressure.
 *
 * Rhyne, T. B., "Development of a Vertical Stiffness Relationship for Belted Radial Tires",
 * Tire Science and Technology 33(3), 2005, pp. 136-155, doi 10.2346/1.2174340:
 *
 *   Kz [kg/mm] = 0.00028 P sqrt((-0.004 AR + 1.03) SN (SN AR / 50 + DR)) + 3.45
 *
 * P = pressure in kPa, SN = section width in mm, AR = aspect ratio in %, DR = rim diameter in mm.
 * (-0.004 AR + 1.03) SN is the paper's estimate of the tread width and SN AR / 50 + DR is the
 * overall diameter. The constants are as commonly quoted; they have NOT been checked against the
 * paper itself (it is behind a paywall). The relation was fitted to road tyres near their rated
 * pressure, so below about 20 psi it is used outside the range it was made for.
 */
export function tyreVerticalStiffness(tyre) {
  const P = tyre.pressurePsi * PSI_TO_KPA;
  const SN = tyre.widthMm, AR = tyre.aspect, DR = tyre.rimIn * 25.4;
  const kgPerMm = 0.00028 * P * Math.sqrt((-0.004 * AR + 1.03) * SN * (SN * AR / 50 + DR)) + 3.45;
  return kgPerMm * G * 1e3;
}

/**
 * Everything the simulation needs to know about a tyre carrying loadN (the static corner load).
 * tyre = { widthMm, aspect, rimIn, pressurePsi }.
 *
 * Contact length = load / (pressure x tread width), kept between 80 mm and 0.4 of the overall
 * diameter. Tread width is the estimate inside Rhyne's relation. This is the plain "the air
 * carries the load" estimate: it ignores tread grooves (which lengthen the patch) and carcass
 * stiffness (which shortens it).
 */
export function tyreModel(tyre, loadN) {
  const t = { ...DEFAULT_TYRE, ...tyre };
  const pressurePa = t.pressurePsi * PSI_TO_KPA * 1e3;
  const overallDiameterM = (t.rimIn * 25.4 + t.widthMm * t.aspect / 50) * 1e-3;
  const treadWidthM = Math.max(0.3, -0.004 * t.aspect + 1.03) * t.widthMm * 1e-3;
  const rateNPerM = tyreVerticalStiffness(t);
  const rawLength = loadN / (pressurePa * treadWidthM);
  const minL = CONSTANTS.contactLengthMinM;
  const maxL = CONSTANTS.contactLengthMaxOfDiameter * overallDiameterM;
  const contactLengthM = Math.min(maxL, Math.max(minL, rawLength));
  return {
    widthMm: t.widthMm, aspect: t.aspect, rimIn: t.rimIn,
    pressurePsi: t.pressurePsi, pressureBar: psiToBar(t.pressurePsi),
    overallDiameterM, radiusM: overallDiameterM / 2, treadWidthM,
    rateNPerM, rateNmm: rateNPerM * 1e-3,
    loadN,
    staticDeflectionM: loadN / rateNPerM,
    contactLengthM,
    contactLengthLimited: rawLength < minL ? 'floor' : rawLength > maxL ? 'cap' : null,
    dampingNsPerM: CONSTANTS.tyreDampingNsPerM,
  };
}

// ---------------------------------------------------------------------------------------------
// Gas spring
// ---------------------------------------------------------------------------------------------

/**
 * Force of the gas spring (N) at suspension compression x (m, positive = bump).
 * F = P_ride * A_rod * (V_ride / (V_ride - A_rod * x)) ^ n, with the volume floored at 5 % of
 * the ride volume.
 * @param {{rodDiameterMm:number, pressureRideBar:number, gasVolumeRideCc:number}} gasSpring
 * @param {number} x compression in metres
 * @param {number} [n] polytropic exponent, default 1.3
 */
export function gasSpringForce(gasSpring, x = 0, n = CONSTANTS.gasExponent) {
  const A = areaFromDiameterMm(gasSpring.rodDiameterMm);
  const V0 = gasSpring.gasVolumeRideCc * 1e-6;
  const P = gasSpring.pressureRideBar * 1e5;
  let ratio = 1 - A * x / V0;
  if (ratio < CONSTANTS.gasMinVolumeFraction) ratio = CONSTANTS.gasMinVolumeFraction;
  return P * A * Math.pow(ratio, -n);
}

/** Spring rate of the gas spring at ride height, N/m. */
export function gasSpringRate(gasSpring, n = CONSTANTS.gasExponent) {
  const A = areaFromDiameterMm(gasSpring.rodDiameterMm);
  return n * gasSpring.pressureRideBar * 1e5 * A * A / (gasSpring.gasVolumeRideCc * 1e-6);
}

// ---------------------------------------------------------------------------------------------
// Shock model (compiled form used by the integrator, the dyno card and damperForce)
// ---------------------------------------------------------------------------------------------

const isTwinTube = (shock) => /twin-tube/.test(shock.construction || '');
const noDampingEarly = (options) => !!(options && options.noDamping);

function compileTable(table) {
  const pts = (table && table.length ? table : [[0, 0]]).map((p) => [Number(p[0]), Number(p[1])]);
  if (pts[0][0] !== 0 || pts[0][1] !== 0) pts.unshift([0, 0]);
  const n = pts.length;
  const v = new Float64Array(n), f = new Float64Array(n), slope = new Float64Array(n);
  for (let i = 0; i < n; i++) { v[i] = pts[i][0]; f[i] = pts[i][1]; }
  for (let i = 0; i < n - 1; i++) slope[i] = (f[i + 1] - f[i]) / (v[i + 1] - v[i]);
  slope[n - 1] = n > 1 ? slope[n - 2] : 0;   // extrapolate with the last slope
  return { v, f, slope, n };
}

function lookup(tab, speed) {
  const v = tab.v, n = tab.n;
  let i = 0;
  while (i < n - 1 && speed > v[i + 1]) i++;
  return tab.f[i] + tab.slope[i] * (speed - v[i]);
}

function smoothstep(u) {
  if (u <= 0) return 0;
  if (u >= 1) return 1;
  return u * u * (3 - 2 * u);
}

/**
 * Turn a catalogue entry plus a condition into the numbers the integrator uses.
 * travel = { bumpM, droopM } is only needed for position-sensitive (bypass) shocks.
 */
export function compileShock(shock, condition = 'new', travel = null, options = {}) {
  const lostGas = condition === 'lostGas';
  const worn = condition === 'worn';
  const pistonArea = areaFromDiameterMm(shock.pistonDiameterMm);
  const rodArea = areaFromDiameterMm(shock.rodDiameterMm);
  const designGasBar = Number(shock.gasPressureBar) || 0;
  const gasBar = lostGas ? 0 : designGasBar;
  const twin = isTwinTube(shock);

  // Static rod force. A shock with a gas spring uses the gas spring formula; an ordinary
  // gas-charged damper pushes out with P_gas * A_rod.
  const gs = shock.gasSpring || null;
  let gsA = 0, gsV0 = 1, gsF0 = 0, rodForce = 0, designRideForce = 0;
  if (gs) {
    gsA = areaFromDiameterMm(gs.rodDiameterMm);
    gsV0 = Number(options.gasVolumeRideCc ?? gs.gasVolumeRideCc) * 1e-6;   // more accumulator = more gas = softer
    designRideForce = gs.pressureRideBar * 1e5 * gsA;
    gsF0 = lostGas ? 0 : designRideForce;
  } else {
    designRideForce = designGasBar * 1e5 * rodArea;
    rodForce = lostGas ? 0 : designRideForce;
  }

  // Aeration: only shocks with an onset can aerate. A gas shock that lost its charge aerates
  // like a non-gas twin tube.
  let aerationOnset = shock.aerationOnsetMs == null ? Infinity : Number(shock.aerationOnsetMs);
  if (lostGas && designGasBar > 0 && Number.isFinite(aerationOnset)) {
    aerationOnset = Math.min(aerationOnset, CONSTANTS.nonGasAerationOnsetMs);
  }

  // Cavitation: monotubes, reservoir shocks and oleo struts. In compression the oil above the
  // piston (the ring between rod and bore) is what loses pressure, and it cannot go below zero,
  // so compression damping is capped at P_gas * (A_piston - A_rod), never less than one
  // atmosphere on that ring.
  const cavitates = !twin;
  const ringArea = Math.max(pistonArea - rodArea, 0.05 * pistonArea);
  const cavitationCap = cavitates
    ? Math.max(gasBar, CONSTANTS.atmosphereBar) * 1e5 * ringArea : Infinity;

  // Springy oil: gas mixed into the oil above the piston (an emulsion strut). Only shocks whose
  // catalogue entry has oilGasCc take part; options.oilGasCc overrides the entry's figure.
  let oilGasV0 = 0;
  if (shock.oilGasCc != null && !noDampingEarly(options)) {
    const cc = Number(options.oilGasCc ?? shock.oilGasCc) || 0;
    if (cc >= CONSTANTS.oilGasMinCc) oilGasV0 = cc * 1e-6;
  }

  // A bypass zone can be switched off for a run (options.bypass === false).
  const ps = options.bypass === false ? null : (shock.positionSensitive || null);
  const noDamping = !!options.noDamping;

  // Path between the strut and its accumulator, as one sharp-edged hole each way. Every bit of oil
  // the rod pushes out has to pass it, so the pressure it costs, times the rod area, is a damping
  // force that grows with the square of speed: F = k v^2, k = rho A_rod^3 / (2 Cd^2 A_hole^2).
  // compressionHoleMm is the way in (the valve), returnHoleMm the way back (past the check valve),
  // blowOffN an optional force at which a relief opens. options.accHoleMm overrides the way in.
  let accKc = 0, accKr = 0, accBlowN = 0, accHoleMm = 0, accBlowRise = CONSTANTS.blowOffRiseNsPerM, accRetCrackN = -1;
  const ap = shock.accPath || null;
  if (ap && !noDamping) {
    const holeK = (dMm) => {
      const A = areaFromDiameterMm(dMm);
      return A > 0 ? CONSTANTS.oilDensityKgM3 * rodArea ** 3 / (2 * CONSTANTS.holeCd ** 2 * A * A) : 0;
    };
    accHoleMm = Number(options.accHoleMm ?? ap.compressionHoleMm) || 0;
    accKc = holeK(accHoleMm);
    accKr = holeK(Number(ap.returnHoleMm) || 0);
    accBlowN = Number(options.accBlowOffN ?? ap.blowOffN) || 0;
    // a real relief valve's pressure keeps climbing with flow once it is open; N per m/s of shaft speed
    if (ap.blowOffRiseNsPerM != null) accBlowRise = Number(ap.blowOffRiseNsPerM);
    // returnCrackBar: the way back is a spring-loaded check valve beside the needle, not a plain hole.
    // Oil returns through the needle alone until the check's spring gives (options.returnCrackBar overrides).
    const crack = options.returnCrackBar ?? ap.returnCrackBar;
    if (crack != null) accRetCrackN = Number(crack) * 1e5 * rodArea;
  }

  // Metering pin: a tapered pin on the body's end cap that enters the bore of the hollow piston stem
  // as the strut closes. All the oil for the accumulator leaves through that bore, so the ring left
  // round the pin is one more hole in series, and it shrinks with travel: a hydraulic bump stop.
  // It works both ways (the oil has to come back past it too). options.pin === false takes it out,
  // options.pinRootMm overrides the diameter at the pin's thick end.
  let pinCoef = 0, pinEnterM = 0, pinTaperM = 1, pinBore2 = 0, pinTipMm = 0, pinRootMm = 0;
  const pin = ap && !noDamping && options.pin !== false ? (ap.pin || null) : null;
  if (pin && travel) {
    pinCoef = CONSTANTS.oilDensityKgM3 * rodArea ** 3 / (2 * CONSTANTS.holeCd ** 2);
    pinEnterM = travel.bumpM - Number(pin.engagedAtFullBumpMm) * 1e-3;
    pinTaperM = Number(pin.taperMm) * 1e-3;
    pinBore2 = Number(pin.boreMm) ** 2;
    pinTipMm = Number(pin.tipMm);
    pinRootMm = Math.min(Number(options.pinRootMm ?? pin.rootMm), Number(pin.boreMm) - 0.1);
  }

  // Second, small accumulator teed in on the strut's side of the valve, behind its own hole. Quick
  // small strokes go in and out of it without passing the valve; slow and large ones still have to
  // go through the valve to the main accumulator. Its gas is part of gasVolumeRideCc.
  // options.second === false takes it out.
  let acc2V = 0, acc2OilV = 0, acc2C = 0;
  const second = ap && gs && !lostGas && !noDamping && options.second !== false ? (ap.second || null) : null;
  if (second) {
    acc2V = Math.min(Number(options.secondGasCc ?? second.gasCcAtRide) * 1e-6, 0.8 * gsV0);
    acc2OilV = Number(second.oilCcAtRide) * 1e-6;
    const A2 = areaFromDiameterMm(Number(second.holeMm));
    acc2C = CONSTANTS.oilDensityKgM3 / (2 * CONSTANTS.holeCd ** 2 * A2 * A2);
  }

  // Floating piston across the valve (Citroen's floating damper done with a shuttle): a small
  // free piston in a bore that joins the two sides of the valve. It lets ccEachWay of oil cross
  // without passing the valve, then sits on its stop and everything goes through the valve.
  // A light spring each side centres it (centreBar at the stop). options.float === false takes it out.
  let floatV = 0, floatC = 0, floatK = 0;
  const flt = ap && gs && !lostGas && !noDamping && !second && options.float !== false ? (ap.float || null) : null;
  if (flt) {
    floatV = Number(options.floatCc ?? flt.ccEachWay) * 1e-6;
    const Af = areaFromDiameterMm(Number(flt.holeMm));
    floatC = CONSTANTS.oilDensityKgM3 / (2 * CONSTANTS.holeCd ** 2 * Af * Af);
    floatK = floatV > 0 ? Number(flt.centreBar ?? 1) * 1e5 / floatV : 0;
    if (!(floatV > 0)) floatC = 0;
  }

  return {
    id: shock.id,
    condition,
    reb: compileTable(shock.rebound),
    cmp: compileTable(shock.compression),
    dampScale: noDamping ? 0 : (worn ? CONSTANTS.wornDampingFactor : 1),
    friction: (noDamping || options.noFriction) ? 0
      : (Number(shock.frictionN) || 0) * (worn ? CONSTANTS.wornFrictionFactor : 1),
    pistonArea, rodArea, gasBar, designGasBar,
    hasGasSpring: !!gs && !lostGas,
    gsA, gsV0, gsF0, rodForce, designRideForce,
    gasN: CONSTANTS.gasExponent,
    aerates: Number.isFinite(aerationOnset),
    aerationOnset,
    cavitates, cavitationCap,
    ringArea, oilGasV0,
    accKc, accKr, accBlowN, accBlowRise, accHoleMm, accRetCrackN,
    pinCoef, pinEnterM, pinTaperM, pinBore2, pinTipMm, pinRootMm,
    acc2V, acc2OilV, acc2C, floatV, floatC, floatK,
    oilGasPressure: Math.max(gasBar, CONSTANTS.atmosphereBar) * 1e5,
    thermalMass: Number(shock.thermalMassJperK) || 1500,
    cooling: Number(shock.coolingWperK) || 0,
    fadePerK: Number(shock.fadePerK) || 0,
    positionSensitive: !!ps && !!travel,
    psMidFraction: ps ? (ps.midFraction ?? 0.4) : 0,
    psMidFactor: ps ? (ps.midFactor ?? 0.6) : 1,
    psEndFraction: ps ? (ps.endFraction ?? 0.2) : 0,
    psEndFactor: ps ? (ps.endFactor ?? 1.5) : 1,
    bumpM: travel ? travel.bumpM : 0.1,
    droopM: travel ? travel.droopM : 0.1,
  };
}

/** Fade factor at a damper temperature (deg C). */
export function fadeFactor(shock, tempC) {
  const f = 1 - (Number(shock.fadePerK) || 0) * Math.max(0, tempC - CONSTANTS.fadeStartC);
  return f < CONSTANTS.fadeFloor ? CONSTANTS.fadeFloor : f;
}

const PS_BLEND = 0.06;   // width of the smooth change between bypass zones, as a fraction of travel

function positionFactor(c, x) {
  const u = x >= 0 ? x / c.bumpM : -x / c.droopM;
  const mid = c.psMidFraction, end = 1 - c.psEndFraction;
  return c.psMidFactor
    + (1 - c.psMidFactor) * smoothstep((u - mid) / PS_BLEND + 0.5)
    + (c.psEndFactor - 1) * smoothstep((u - end) / PS_BLEND + 0.5);
}

// Force from the path to the accumulator at shaft speed v (size only, it always opposes the motion).
// On the way in a blow-off can limit it. The way back is limited by the caller: it cannot take
// more than the gas pressure there is.
function accPathForce(c, v, speed, x) {
  const pin = c.pinCoef ? pinK(c, x) * speed * speed : 0;
  if (v > 0) {
    if (!c.accKc) return pin;
    let f = c.accKc * speed * speed;
    // the blow-off sits across the valve only: it cannot relieve what the pin holds back
    if (c.accBlowN > 0) { const top = c.accBlowN + c.accBlowRise * speed; if (f > top) f = top; }
    return f + pin;
  }
  if (c.accRetCrackN >= 0) return checkedReturn(speed, c.accKc, c.accKr, c.accRetCrackN) + pin;
  return (c.accKr ? c.accKr * speed * speed : 0) + pin;
}

// Loss on the way back when a needle (kNeedle q^2) has a spring-loaded check valve beside it that
// opens at `crack` and then costs kCheck q^2 more. Below the crack all the oil goes through the
// needle; above it the two share the flow so that both see the same loss.
function checkedReturn(q, kNeedle, kCheck, crack) {
  if (!(kCheck > 0)) return kNeedle * q * q;
  if (!(kNeedle > 0)) return crack + kCheck * q * q;
  const dn = kNeedle * q * q;
  if (dn <= crack) return dn;
  const a2 = 1 / kNeedle, b2 = 1 / kCheck;
  const s = (q * q + b2 * crack) / (Math.sqrt(a2) * q + Math.sqrt(b2 * (q * q - (a2 - b2) * crack)));
  return s * s;
}

const PIN_LEAD_M = 0.004;   // the pin's rounded nose: its effect comes in over this much travel

/** Loss factor of the ring round the metering pin at travel x (N per (m/s)^2); 0 before it enters. */
function pinK(c, x) {
  const s = x - c.pinEnterM;
  if (s <= 0) return 0;
  const t = s >= c.pinTaperM ? 1 : s / c.pinTaperM;
  const d = c.pinTipMm + (c.pinRootMm - c.pinTipMm) * t;
  const A = Math.PI / 4 * (c.pinBore2 - d * d) * 1e-6;
  return c.pinCoef / (A * A) * smoothstep(s / PIN_LEAD_M);
}

/** Size of the single hole that would lose as much as the ring round the pin at travel x, mm (null = pin not in). */
export function pinHoleMm(shock, xM, travel, options = {}) {
  const c = compileShock(shock, 'new', travel, options);
  const k = c.pinCoef ? pinK(c, xM) : 0;
  return k > 0 ? Math.sqrt(Math.sqrt(c.pinCoef / k) * 4 / Math.PI) * 1e3 : null;
}

function damperEval(c, v, tempC, aeration, x) {
  const speed = v < 0 ? -v : v;
  let fade = 1 - c.fadePerK * (tempC > CONSTANTS.fadeStartC ? tempC - CONSTANTS.fadeStartC : 0);
  if (fade < CONSTANTS.fadeFloor) fade = CONSTANTS.fadeFloor;
  let hyd = lookup(v < 0 ? c.reb : c.cmp, speed) * c.dampScale * fade
    * (1 - CONSTANTS.aerationDampingLoss * aeration);
  if (c.positionSensitive) hyd *= positionFactor(c, x);
  let cavitating = false;
  const path = accPathForce(c, v, speed, x);
  const cap = c.cavitationCap + (v > 0 ? path / c.rodArea * c.ringArea : 0);
  if (v > 0 && hyd > cap) { hyd = cap; cavitating = true; }
  hyd += path;
  const friction = c.friction * Math.tanh(v / CONSTANTS.frictionSmoothingMs);
  const hydraulic = v < 0 ? -hyd : hyd;
  return { force: hydraulic + friction, hydraulic, friction, fade, cavitating };
}

const compiledCache = new WeakMap();
function cachedCompile(shock, condition, travel) {
  const key = `${condition}|${travel ? travel.bumpM : ''}|${travel ? travel.droopM : ''}`;
  let m = compiledCache.get(shock);
  if (!m) { m = new Map(); compiledCache.set(shock, m); }
  let c = m.get(key);
  if (!c) { c = compileShock(shock, condition, travel); m.set(key, c); }
  return c;
}

function travelOf(state) {
  if (state.bumpTravelMm && state.droopTravelMm) {
    return { bumpM: state.bumpTravelMm * 1e-3, droopM: state.droopTravelMm * 1e-3 };
  }
  if (state.vehicle) {
    return { bumpM: state.vehicle.bumpTravelMm * 1e-3, droopM: state.vehicle.droopTravelMm * 1e-3 };
  }
  return null;
}

/**
 * Damper force (N) of a catalogue shock at shaft speed v (m/s, positive = compression).
 * Positive force resists compression, negative force resists rebound. Seal friction is included.
 * state (all optional): { tempC, aeration (0..1), x (m, for bypass shocks), condition,
 *   bumpTravelMm, droopTravelMm | vehicle }
 */
export function damperForce(shock, v, state = {}) {
  return damperForceDetail(shock, v, state).force;
}

/** Same as damperForce but returns { force, hydraulic, friction, fade, cavitating }. */
export function damperForceDetail(shock, v, state = {}) {
  const c = cachedCompile(shock, state.condition || 'new', travelOf(state));
  return damperEval(c, v, state.tempC ?? CONSTANTS.ambientC, state.aeration ?? 0, state.x ?? 0);
}

// ---------------------------------------------------------------------------------------------
// Road sampling (shared by every shock run on the same road, so it is cached)
// ---------------------------------------------------------------------------------------------

let roadCache = { key: '', grid: null };

// z is the road height the tyre feels: the profile averaged over the contact patch (a moving
// average contactLength long, centred under the wheel). A patch that is long compared with a
// bump swallows it. contactLength = 0 gives the old point contact. raw is the profile itself.
function roadGrid(road, speed, tyreRadius, nSteps, h, leadIn, contactLength = 0) {
  const key = `${road.id}|${speed}|${tyreRadius}|${nSteps}|${h}|${leadIn}|${contactLength}`;
  if (roadCache.key === key && roadCache.road === road) return roadCache.grid;
  const p = { speed, tyreRadius };
  const n = 2 * nSteps + 1;            // half-step grid for RK4
  const zd = new Float64Array(n);
  const hh = h / 2;
  const ds = speed * hh;               // road distance between samples
  const filter = contactLength > 0 && ds > 0;
  const w = filter ? contactLength / 2 / ds : 0;      // half the patch, in samples
  const m = filter ? Math.ceil(w) + 1 : 0;            // extra samples each side
  const ext = new Float64Array(n + 2 * m);
  for (let k = 0; k < ext.length; k++) ext[k] = road.profile(speed * ((k - m) * hh - leadIn), p);
  const raw = ext.subarray(m, m + n);
  let z = raw;
  if (filter) {
    // running integral of the profile (trapezoids), then the mean between the patch ends
    const cum = new Float64Array(ext.length);
    for (let k = 1; k < ext.length; k++) cum[k] = cum[k - 1] + 0.5 * (ext[k - 1] + ext[k]);
    const cumAt = (u) => {
      const i = Math.floor(u), f = u - i;
      return cum[i] + f * (ext[i] + 0.5 * f * (ext[i + 1] - ext[i]));
    };
    z = new Float64Array(n);
    for (let i = 0; i < n; i++) z[i] = (cumAt(i + m + w) - cumAt(i + m - w)) / (2 * w);
  }
  for (let i = 1; i < n - 1; i++) zd[i] = (z[i + 1] - z[i - 1]) / (2 * hh);
  if (n > 1) { zd[0] = (z[1] - z[0]) / hh; zd[n - 1] = (z[n - 1] - z[n - 2]) / hh; }
  const grid = { z, zd, raw };
  roadCache = { key, road, grid };
  return grid;
}

// ---------------------------------------------------------------------------------------------
// Simulation
// ---------------------------------------------------------------------------------------------

/**
 * Run one shock over one road.
 *
 * config = {
 *   shock,                 catalogue entry (shocks.json)
 *   vehicle,               preset (vehicles.json)
 *   road,                  road id or road object (see ROADS)
 *   speedKmh,              defaults to the road's default
 *   condition,             'new' | 'worn' | 'lostGas'
 *   addedLoadKg,           extra sprung mass; it sags the corner, the coil is not re-shimmed
 *   coilRateNmm,           overrides the preset's coil rate
 *   ambientC, startTempC,
 *   durationS,             overrides the automatic run length
 *   oilGasCc,              gas mixed into the oil above the piston, cc at ride height. Only used by
 *                          shocks whose entry has oilGasCc (emulsion struts); 0 = solid oil.
 *   tyre,                  { widthMm, aspect, rimIn, pressurePsi }: stiffness, radius and contact
 *                          length from tyreModel(). Left out: the preset's fixed tyre rate and
 *                          radius, point contact.
 *   options: { noDamping, noFriction, tyreRateNmm, tyreDampingNsPerM, tyreRadiusM, contactLengthM,
 *              coilCanPull, initialBodyOffsetM, initialWheelOffsetM, leadInS, tailS }
 * }
 *
 * Returns { t, series, metrics, energy, static, meta }.
 */
export function simulate(config) {
  const shock = config.shock, vehicle = config.vehicle;
  if (!shock || !vehicle) throw new Error('simulate needs a shock and a vehicle');
  const opt = config.options || {};
  const road = roadById(config.road ?? 'speed-bump');
  const condition = config.condition || 'new';
  const speedKmh = road.fixedSpeedKmh ?? config.speedKmh ?? road.defaultSpeedKmh;
  const speed = speedKmh / 3.6;

  // --- masses and springs -------------------------------------------------------------------
  const msPreset = vehicle.sprungKg;
  const ms = msPreset + (config.addedLoadKg || 0);
  const mu = vehicle.unsprungKg;
  const ks = (config.coilRateNmm ?? vehicle.coilRateNmm) * 1e3;
  const tyreStatic = (ms + mu) * G;         // static load on the tyre
  const tyre = config.tyre ? tyreModel(config.tyre, tyreStatic) : null;
  const kt = opt.tyreRateNmm != null ? opt.tyreRateNmm * 1e3
    : tyre ? tyre.rateNPerM : vehicle.tyreRateNmm * 1e3;
  const ct = opt.tyreDampingNsPerM ?? (tyre ? tyre.dampingNsPerM : CONSTANTS.tyreDampingNsPerM);
  const tyreRadius = opt.tyreRadiusM ?? (tyre ? tyre.radiusM : null) ?? vehicle.tyreRadiusM
    ?? CONSTANTS.tyreRadiusM;
  // the patch length is fixed at its static value for the whole run
  const contactLength = opt.contactLengthM ?? (tyre ? tyre.contactLengthM : 0);
  const bump = vehicle.bumpTravelMm * 1e-3;
  const droop = vehicle.droopTravelMm * 1e-3;
  const gap = Math.min(vehicle.bumpStopGapMm * 1e-3, bump);
  const xStop = bump - gap;                 // the rubber bump stop starts here
  const kb1 = CONSTANTS.bumpStopRateNPerM;
  const stopFull = CONSTANTS.bumpStopFullLoadFactor * msPreset * G;
  const kb3 = gap > 0 ? Math.max(0, stopFull - kb1 * gap) / (gap * gap * gap) : 0;
  const kMetal = CONSTANTS.metalRateNPerM;
  const kTop = CONSTANTS.topOutRateNPerM;
  const coilCanPull = !!opt.coilCanPull;

  const c = compileShock(shock, condition, { bumpM: bump, droopM: droop }, {
    ...opt,
    ...(config.oilGasCc != null ? { oilGasCc: config.oilGasCc } : {}),
    ...(config.accHoleMm != null ? { accHoleMm: config.accHoleMm } : {}),
    ...(config.accBlowOffN != null ? { accBlowOffN: config.accBlowOffN } : {}),
    ...(config.bypass != null ? { bypass: config.bypass } : {}),
    ...(config.pin != null ? { pin: config.pin } : {}),
    ...(config.second != null ? { second: config.second } : {}),
    ...(config.float != null ? { float: config.float } : {}),
    ...(config.floatCc != null ? { floatCc: config.floatCc } : {}),
    ...(config.secondGasCc != null ? { secondGasCc: config.secondGasCc } : {}),
    ...(config.pinRootMm != null ? { pinRootMm: config.pinRootMm } : {}),
    ...(config.gasVolumeRideCc != null ? { gasVolumeRideCc: config.gasVolumeRideCc } : {}),
  });

  // The coil is preloaded so that coil + design gas force = preset sprung weight at ride height.
  const coilPreload = msPreset * G - c.designRideForce;

  const gasN = c.gasN, gsA = c.gsA, gsV0 = c.gsV0, gsF0 = c.gsF0, hasGS = c.hasGasSpring;
  const rodForce = c.rodForce;
  const minRatio = CONSTANTS.gasMinVolumeFraction;

  function springForce(x) {
    let F = ks * x + coilPreload;
    if (F < 0 && !coilCanPull) F = 0;
    if (hasGS) {
      let r = 1 - gsA * x / gsV0;
      if (r < minRatio) r = minRatio;
      F += gsF0 * Math.pow(r, -gasN);
    } else {
      F += rodForce;
    }
    const p = x - xStop;
    if (p > 0) {
      F += kb1 * p + kb3 * p * p * p;
      if (p > gap) F += kMetal * (p - gap);
    }
    const r2 = -droop - x;
    if (r2 > 0) F -= kTop * r2;
    return F;
  }

  function springEnergy(x) {
    // integral of springForce from 0 to x
    let E = 0;
    const Fc = ks * x + coilPreload;
    if (coilCanPull) E += 0.5 * ks * x * x + coilPreload * x;
    else E += (Fc > 0 ? Fc * Fc : 0) / (2 * ks) - (coilPreload > 0 ? coilPreload * coilPreload : 0) / (2 * ks);
    if (hasGS) {
      const xc = (1 - minRatio) * gsV0 / gsA;
      const xe = x < xc ? x : xc;
      E += gsF0 * gsV0 / gsA / (gasN - 1) * (Math.pow(1 - gsA * xe / gsV0, 1 - gasN) - 1);
      if (x > xc) E += gsF0 * Math.pow(minRatio, -gasN) * (x - xc);
    } else {
      E += rodForce * x;
    }
    const p = x - xStop;
    if (p > 0) {
      E += 0.5 * kb1 * p * p + 0.25 * kb3 * p * p * p * p;
      if (p > gap) E += 0.5 * kMetal * (p - gap) * (p - gap);
    }
    const r2 = -droop - x;
    if (r2 > 0) E += 0.5 * kTop * r2 * r2;
    return E;
  }

  // --- static equilibrium -------------------------------------------------------------------
  // springForce is monotonic in x, so bisection finds where it carries the sprung weight.
  const weight = ms * G;
  let lo = -droop - 0.2, hi = bump + 0.2;
  for (let i = 0; i < 200; i++) {
    const mid = 0.5 * (lo + hi);
    if (springForce(mid) < weight) lo = mid; else hi = mid;
  }
  const xEq = 0.5 * (lo + hi);
  const d0 = tyreStatic / kt;               // static tyre deflection, so zu = 0 at rest
  const eps = 1e-5;
  const springRateEq = (springForce(xEq + eps) - springForce(xEq - eps)) / (2 * eps);
  const rideRate = springRateEq * kt / (springRateEq + kt);

  // --- time base ----------------------------------------------------------------------------
  const h = 1 / CONSTANTS.simHz;
  const decim = Math.round(CONSTANTS.simHz / CONSTANTS.outHz);
  const leadIn = opt.leadInS ?? CONSTANTS.leadInS;
  const tail = opt.tailS ?? CONSTANTS.tailS;
  const obstacleLength = road.length({ speed, tyreRadius });
  const tObsStart = leadIn;
  const tObsEnd = leadIn + (speed > 0 ? obstacleLength / speed : 0);
  const duration = config.durationS ?? (tObsEnd + tail);
  const nSteps = Math.max(decim, Math.round(duration / h / decim) * decim);
  const grid = roadGrid(road, speed, tyreRadius, nSteps, h, leadIn, contactLength);
  const rz = grid.z, rzd = grid.zd, rRaw = grid.raw;

  const nOut = nSteps / decim + 1;
  const t = new Float64Array(nOut);
  const sBody = new Float32Array(nOut), sWheel = new Float32Array(nOut), sRoad = new Float32Array(nOut);
  const sFelt = new Float32Array(nOut);
  const sTravel = new Float32Array(nOut), sShaft = new Float32Array(nOut);
  const sForce = new Float32Array(nOut), sTyre = new Float32Array(nOut);
  const sTemp = new Float32Array(nOut), sFade = new Float32Array(nOut), sAer = new Float32Array(nOut);
  const sAcc = new Float32Array(nOut);
  const sCav = new Uint8Array(nOut);
  // exact double copies of the two positions, for the settle time and the determinism check
  const zsOut = new Float64Array(nOut), zuOut = new Float64Array(nOut);

  // --- state --------------------------------------------------------------------------------
  const ambient = config.ambientC ?? CONSTANTS.ambientC;
  let zs = -xEq + (opt.initialBodyOffsetM || 0);
  let zu = 0 + (opt.initialWheelOffsetM || 0);
  let vs = 0, vu = 0;
  let T = config.startTempC ?? ambient;
  let a = 0;
  let e = 0;            // springy oil: see below
  let Ed = 0, Et = 0, Wr = 0;

  // shock numbers as locals for the hot loop
  const reb = c.reb, cmp = c.cmp;
  const dampScale = c.dampScale, fric = c.friction, fadePerK = c.fadePerK;
  const fadeStart = CONSTANTS.fadeStartC, fadeFloor = CONSTANTS.fadeFloor;
  const aerLoss = CONSTANTS.aerationDampingLoss, aerRate = CONSTANTS.aerationRate;
  const aerDecay = 1 / CONSTANTS.aerationDecayS;
  const aerates = c.aerates, aerOnset = c.aerationOnset;
  const cavCap = c.cavitationCap;
  const posSens = c.positionSensitive;
  const hasPath = c.accKc > 0 || c.accKr > 0 || c.pinCoef > 0;
  const ringOverRod = c.ringArea / c.rodArea;
  const thermalMass = c.thermalMass, cooling = c.cooling;
  const invFs = 1 / CONSTANTS.frictionSmoothingMs;
  // Springy oil. Part of the gas (oilV0 of the gas spring's ride volume) sits as a pocket in the
  // oil above the piston instead of under it. Under the piston the pressure is the gas spring's;
  // above it, the pocket's. Their difference on the ring area is the damping force, and that
  // force is what pushes oil through the shims. So the shims are driven by the pocket, not
  // directly by the shaft: a gas spring in series with the damper. Slow strokes are unchanged
  // (the two pressures stay level and together act as the one gas spring); quick small strokes
  // mostly squeeze and stretch the pocket. State e = how far the piston has run ahead of the oil
  // through it, m: the pocket holds oilV0 + ring * e, the main gas loses ring * e.
  const oilSpring = c.oilGasV0 > 0 && dampScale > 0;

  // Second accumulator. State a2q = oil it holds beyond what it holds at ride height, m3. The two
  // accumulators meet at the strut's end of the valve; a2Solve finds how the rod's flow splits
  // between them so that both routes agree on the pressure there, and returns that pressure.
  const a2Float = c.floatV > 0;
  const a2 = (c.acc2V > 0 || a2Float) && hasGS && !(c.oilGasV0 > 0);
  const a2V2 = c.acc2V, a2V1 = gsV0 - c.acc2V, a2P0 = hasGS ? gsF0 / gsA : 0, a2C2 = a2Float ? c.floatC : c.acc2C;
  const a2In = c.accKc / gsA ** 3, a2Out = c.accKr / gsA ** 3;
  const a2Blow = c.accBlowN / gsA, a2Rise = c.accBlowRise / (gsA * gsA), a2Crack = c.accRetCrackN >= 0 ? c.accRetCrackN / gsA : -1;
  const a2Cmin = Math.min(a2C2, a2In > 0 ? a2In : Infinity, a2Out > 0 ? a2Out : Infinity);
  let a2q = 0, a2Q2 = 0, a2P1 = 0, a2Ps = 0;
  function a2Valve(Q1) {
    if (Q1 >= 0) {
      let d = a2In * Q1 * Q1;
      if (a2Blow > 0) { const top = a2Blow + a2Rise * Q1; if (d > top) d = top; }
      return d;
    }
    if (a2Crack >= 0) return -checkedReturn(-Q1, a2In, a2Out, a2Crack);
    return -a2Out * Q1 * Q1;
  }
  function a2Solve(x, v) {
    let P1, P2;
    if (a2Float) {
      // the oil the floating piston takes in on one side it pushes out on the other, towards the gas
      let r1 = 1 - gsA * x / gsV0; if (r1 < minRatio) r1 = minRatio;
      P1 = a2P0 * Math.pow(r1, -gasN);
      P2 = P1 + c.floatK * a2q;
    } else {
      let r2 = 1 - a2q / a2V2; if (r2 < minRatio) r2 = minRatio;
      P2 = a2P0 * Math.pow(r2, -gasN);
      let r1 = 1 - (gsA * x - a2q) / a2V1; if (r1 < minRatio) r1 = minRatio;
      P1 = a2P0 * Math.pow(r1, -gasN);
    }
    const Q = gsA * v;
    const dP = P2 > P1 ? P2 - P1 : P1 - P2;
    const span = (Q < 0 ? -Q : Q) + Math.sqrt(dP / a2Cmin) + 1e-9;
    let lo = -span, hi = span;
    for (let i = 0; i < 44; i++) {
      const m = 0.5 * (lo + hi);
      const f = P2 + a2C2 * m * (m < 0 ? -m : m) - P1 - a2Valve(Q - m);
      if (f < 0) lo = m; else hi = m;
    }
    let Q2 = 0.5 * (lo + hi);
    if (a2Float) { if ((Q2 > 0 && a2q >= c.floatV) || (Q2 < 0 && a2q <= -c.floatV)) Q2 = 0; }   // on its stop
    else if (Q2 < 0 && a2q <= -c.acc2OilV) Q2 = 0;     // it has no more oil to give
    a2Q2 = Q2; a2P1 = P1;
    a2Ps = P1 + a2Valve(Q - Q2);
    if (a2Ps < 0) a2Ps = 0;
  }
  const oilA = c.ringArea;
  const oilV0 = hasGS ? Math.min(c.oilGasV0, 0.5 * gsV0) : c.oilGasV0;
  const oilP0 = hasGS ? gsF0 / gsA : c.oilGasPressure;       // pressure at ride height, Pa
  const gsVm = oilSpring && hasGS ? gsV0 - oilV0 : gsV0;      // gas left under the piston
  const oilAg = oilSpring && hasGS ? oilA : 0;
  const oilMin = CONSTANTS.oilGasMinRatio, atmPa = CONSTANTS.atmosphereBar * 1e5;
  const eFloor = (oilMin - 1) * oilV0 / oilA;                 // pocket squeezed as far as it goes
  // where the two pressures are level at compression x
  const eLevel = (x) => {
    if (!hasGS) return 0;
    const q = -oilV0 * gsA * x / (gsV0 * oilA);
    return q < eFloor ? eFloor : q;
  };
  // speed of oil through the shims that makes hydraulic force Fh (the force tables read backwards)
  function valveSpeed(Fh, scale) {
    const tb = Fh < 0 ? reb : cmp;
    const want = (Fh < 0 ? -Fh : Fh) / scale;
    const tf = tb.f, tnb = tb.n - 1;
    let k = 0;
    while (k < tnb && want > tf[k + 1]) k++;
    const sl = tb.slope[k];
    if (!(sl > 1e-9)) return NaN;
    const m = tb.v[k] + (want - tf[k]) / sl;
    return Fh < 0 ? -m : m;
  }
  // One step of the pocket: q = eNow + dx - dt * (oil speed through the shims at q), with the
  // strut at compression xAt. Solved for q (Newton's method kept inside a bracket), so a small
  // stiff pocket cannot make the run unstable. The left side rises steadily with q.
  function stepOil(eNow, dx, xAt, dt, T_, a_) {
    let fade = 1 - fadePerK * (T_ > fadeStart ? T_ - fadeStart : 0);
    if (fade < fadeFloor) fade = fadeFloor;
    let scale = dampScale * fade * (1 - aerLoss * a_);
    if (posSens) scale *= positionFactor(c, xAt);
    const base = eNow + dx;
    const level = eLevel(xAt);
    let lo = base < level ? base : level, hi = base < level ? level : base;
    if (lo < eFloor) lo = eFloor;
    if (hi <= lo) return lo;
    let q = eNow < lo ? lo : (eNow > hi ? hi : eNow);
    for (let it = 0; it < 40; it++) {
      // pressures under and above the piston at q, and how fast each changes with q
      let pU = oilP0, dpU = 0;
      if (hasGS) {
        const r = 1 - (gsA * xAt + oilA * q) / gsVm;
        if (r > minRatio) { pU = oilP0 * Math.pow(r, -gasN); dpU = gasN * pU * oilA / (gsVm * r); }
        else pU = oilP0 * Math.pow(minRatio, -gasN);
      }
      const rp = 1 + oilA * q / oilV0;
      let pA, dpA = 0;
      if (rp > oilMin) { pA = oilP0 * Math.pow(rp, -gasN); dpA = -gasN * pA * oilA / (oilV0 * rp); }
      else pA = oilP0 * Math.pow(oilMin, -gasN);
      const Fh = (pU - pA) * oilA;
      // oil speed through the shims for that force: the force table read backwards
      const tb = Fh < 0 ? reb : cmp;
      const want = (Fh < 0 ? -Fh : Fh) / scale;
      const tf = tb.f, tnb = tb.n - 1;
      let k = 0;
      while (k < tnb && want > tf[k + 1]) k++;
      const sl = tb.slope[k];
      let vd = 0, dvd = 0;
      if (sl > 1e-9) {
        const m = tb.v[k] + (want - tf[k]) / sl;
        vd = Fh < 0 ? -m : m;
        dvd = (dpU - dpA) * oilA / (sl * scale);
      }
      const g = q - base + dt * vd;
      if (g > 0) hi = q; else lo = q;
      if (g < 1e-11 && g > -1e-11) break;
      let qn = q - g / (1 + dt * dvd);
      if (!(qn > lo && qn < hi)) qn = 0.5 * (lo + hi);
      if (hi - lo < 1e-12) { q = qn; break; }
      q = qn;
    }
    return q;
  }

  // The pocket starts with the two pressures level, wherever the corner starts. From then on it
  // is kept half a time step ahead of the body and wheel, so the force they feel during a step
  // comes from the pocket as it is in the middle of that step.
  if (oilSpring) {
    const x0 = zu - zs, v0 = vu - vs, hStep = 1 / CONSTANTS.simHz;
    e = stepOil(eLevel(x0), 0.5 * hStep * v0, x0 + 0.25 * hStep * v0, 0.5 * hStep, T, a);
  }

  // derivative outputs (closure variables: no allocation in the loop)
  let dVs = 0, dVu = 0, dT = 0, dA = 0, pD = 0, pT = 0, pR = 0;
  let oFd = 0, oFt = 0, oFade = 1, oCav = 0, oAcc = 0, oP = 0;

  function deriv(zs_, vs_, zu_, vu_, T_, a_, e_, zr, zrd) {
    const x = zu_ - zs_;
    const v = vu_ - vs_;
    // springs and stops
    let F = ks * x + coilPreload;
    if (F < 0 && !coilCanPull) F = 0;
    let pRel = 1;                       // gas pressure under the piston / its ride value
    if (a2) {
      a2Solve(x, v);
      pRel = a2P1 / a2P0;
      F += gsF0 * pRel;
    } else if (hasGS) {
      let r = 1 - (gsA * x + oilAg * e_) / gsVm;
      if (r < minRatio) r = minRatio;
      pRel = Math.pow(r, -gasN);
      F += gsF0 * pRel;
    } else {
      F += rodForce;
    }
    const p = x - xStop;
    if (p > 0) {
      F += kb1 * p + kb3 * p * p * p;
      if (p > gap) F += kMetal * (p - gap);
    }
    const r2 = -droop - x;
    if (r2 > 0) F -= kTop * r2;
    // damper
    const speedAbs = v < 0 ? -v : v;
    let fade = 1 - fadePerK * (T_ > fadeStart ? T_ - fadeStart : 0);
    if (fade < fadeFloor) fade = fadeFloor;
    const u = v * invFs;
    const fr = u > 20 ? fric : (u < -20 ? -fric : fric * Math.tanh(u));
    let Fh = 0, cav = 0, Pd = 0, pTop = 0;
    if (oilSpring) {
      let scale = dampScale * fade * (1 - aerLoss * a_);
      if (posSens) scale *= positionFactor(c, x);
      let rp = 1 + oilA * e_ / oilV0;
      const pinned = rp <= oilMin * (1 + 1e-9);
      if (pinned) rp = oilMin;
      const pAbove = oilP0 * Math.pow(rp, -gasN);
      Fh = (oilP0 * pRel - pAbove) * oilA;           // + in compression, - in rebound
      let vd = valveSpeed(Fh, scale);
      // no usable table, or the pocket is squeezed flat: all the shaft's movement goes through the shims
      if (vd !== vd || (pinned && v < vd)) vd = v;
      if (pAbove < atmPa) cav = 1;
      pTop = oilP0 * pRel > pAbove ? oilP0 * pRel : pAbove;
      Pd = Fh * vd + fr * v;                         // heat: oil through the shims, plus seal drag
    } else {
      const tab = v < 0 ? reb : cmp;
      const tv = tab.v, tn = tab.n - 1;
      let i = 0;
      while (i < tn && speedAbs > tv[i + 1]) i++;
      let hyd = (tab.f[i] + tab.slope[i] * (speedAbs - tv[i])) * dampScale * fade * (1 - aerLoss * a_);
      if (posSens) hyd *= positionFactor(c, x);
      // the path to the accumulator: on the way in it raises the pressure in the whole strut, which
      // also lets the piston do more; on the way back it can take no more than the gas pressure
      if (a2) {
        // signed: what the pressure at the strut's end of the valve adds to the main gas force,
        // plus what the metering pin holds back
        const gasNow = gsF0 * pRel;
        let pathS = (a2Ps - a2P1) * gsA;
        if (c.pinCoef) { const pf = pinK(c, x) * speedAbs * speedAbs; pathS += v < 0 ? -pf : pf; }
        if (pathS < -gasNow) { pathS = -gasNow; cav = 1; }
        const capNow = (gasNow + pathS) * ringOverRod;
        if (v > 0 && hyd > capNow) { hyd = capNow; cav = 1; }
        Fh = (v < 0 ? -hyd : hyd) + pathS;
        const pMain = (gasNow + pathS) / gsA;
        const pRing = pMain + (v > 0 ? -hyd : hyd) / c.ringArea;
        pTop = pMain > pRing ? pMain : pRing;
        Pd = (Fh + fr) * v;
      } else {
      let path = hasPath ? accPathForce(c, v, speedAbs, x) : 0;
      const gasNow = hasGS ? gsF0 * pRel : 0;
      if (v < 0 && path > gasNow) { path = gasNow; if (hasPath) cav = 1; }
      // the limit follows the gas pressure, which climbs as a gas-spring strut closes up
      const capNow = cavCap * pRel + (v > 0 ? path * ringOverRod : 0);
      if (v > 0 && hyd > capNow) { hyd = capNow; cav = 1; }
      Fh = v < 0 ? -hyd - path : hyd + path;
      if (hasGS) {
        const pMain = (gasNow + (v > 0 ? path : -path)) / gsA;       // under the piston
        const pRing = pMain + (v > 0 ? -hyd : hyd) / c.ringArea;      // round the rod
        pTop = pMain > pRing ? pMain : pRing;
      }
      Pd = (Fh + fr) * v;
      }
    }
    const Fd = Fh + fr;
    const Fs = F + Fd;
    // tyre: a spring with a little damping that can only push
    const defl = zr - zu_ + d0;
    const deflRate = zrd - vu_;
    let Ft = 0;
    if (defl > 0) {
      Ft = kt * defl + ct * deflRate;
      if (Ft < 0) Ft = 0;
    }
    dVs = Fs / ms - G;
    dVu = (Ft - Fs) / mu - G;
    dT = (Pd - cooling * (T_ - ambient)) / thermalMass;
    dA = aerates
      ? aerRate * (speedAbs > aerOnset ? speedAbs - aerOnset : 0) * (1 - a_) - a_ * aerDecay : 0;
    pD = Pd;
    pT = defl > 0 ? (Ft - kt * defl) * deflRate : 0;   // heat made in the tyre
    pR = Ft * zrd;                                     // work done by the road
    oFd = Fd; oFt = Ft; oFade = fade; oCav = cav; oAcc = dVs; oP = pTop;
  }

  function mechEnergy(zr) {
    const defl = zr - zu + d0;
    return 0.5 * ms * vs * vs + 0.5 * mu * vu * vu + G * (ms * zs + mu * zu)
      + springEnergy(zu - zs) + (defl > 0 ? 0.5 * kt * defl * defl : 0);
  }

  // --- running statistics (taken at the full 2000 Hz) ---------------------------------------
  const tWinEnd = Math.min(duration, tObsEnd + CONSTANTS.metricWindowAfterS);
  let peakAcc = 0, sumAcc2 = 0, sumTyre2 = 0, nWin = 0;
  let maxX = xEq, minX = xEq, peakFd = 0, peakV = 0, minFade = 1, maxAer = 0, peakP = 0;
  let cavSteps = 0, airSteps = 0, airStepsWin = 0, coilLooseSteps = 0, cavHold = 0, maxT = T;

  const mech0 = mechEnergy(rz[0]);
  const h2 = h / 2, h6 = h / 6;

  for (let step = 0; step <= nSteps; step++) {
    const j = 2 * step;
    deriv(zs, vs, zu, vu, T, a, e, rz[j], rzd[j]);

    // statistics and output for the state at the start of this step
    const time = step * h;
    const x = zu - zs;
    const v = vu - vs;
    const accAbs = oAcc < 0 ? -oAcc : oAcc;
    if (accAbs > peakAcc) peakAcc = accAbs;
    if (time >= tObsStart && time <= tWinEnd) {
      sumAcc2 += oAcc * oAcc;
      const dF = oFt - tyreStatic;
      sumTyre2 += dF * dF;
      nWin++;
      if (oFt <= 0) airStepsWin++;
    }
    if (x > maxX) maxX = x;
    if (x < minX) minX = x;
    const fdAbs = oFd < 0 ? -oFd : oFd;
    if (fdAbs > peakFd) peakFd = fdAbs;
    if (oP > peakP) peakP = oP;
    const vAbs = v < 0 ? -v : v;
    if (vAbs > peakV) peakV = vAbs;
    if (oFade < minFade) minFade = oFade;
    if (a > maxAer) maxAer = a;
    if (T > maxT) maxT = T;
    if (oCav) { cavSteps++; cavHold = 1; }
    if (oFt <= 0) airSteps++;
    if (!coilCanPull && ks * x + coilPreload < 0) coilLooseSteps++;

    if (step % decim === 0) {
      const k = step / decim;
      t[k] = time;
      zsOut[k] = zs; zuOut[k] = zu;
      sBody[k] = zs * 1e3; sWheel[k] = zu * 1e3; sRoad[k] = rRaw[j] * 1e3; sFelt[k] = rz[j] * 1e3;
      sTravel[k] = x * 1e3; sShaft[k] = v;
      sForce[k] = oFd; sTyre[k] = oFt;
      sTemp[k] = T; sFade[k] = oFade; sAer[k] = a; sAcc[k] = oAcc / G;
      sCav[k] = cavHold; cavHold = 0;
    }
    if (step === nSteps) break;

    // RK4
    const k1zs = vs, k1vs = dVs, k1zu = vu, k1vu = dVu, k1T = dT, k1a = dA;
    const k1D = pD, k1Tt = pT, k1R = pR;
    deriv(zs + h2 * k1zs, vs + h2 * k1vs, zu + h2 * k1zu, vu + h2 * k1vu, T + h2 * k1T, a + h2 * k1a,
      e, rz[j + 1], rzd[j + 1]);
    const k2zs = vs + h2 * k1vs, k2vs = dVs, k2zu = vu + h2 * k1vu, k2vu = dVu, k2T = dT, k2a = dA;
    const k2D = pD, k2Tt = pT, k2R = pR;
    deriv(zs + h2 * k2zs, vs + h2 * k2vs, zu + h2 * k2zu, vu + h2 * k2vu, T + h2 * k2T, a + h2 * k2a,
      e, rz[j + 1], rzd[j + 1]);
    const k3zs = vs + h2 * k2vs, k3vs = dVs, k3zu = vu + h2 * k2vu, k3vu = dVu, k3T = dT, k3a = dA;
    const k3D = pD, k3Tt = pT, k3R = pR;
    deriv(zs + h * k3zs, vs + h * k3vs, zu + h * k3zu, vu + h * k3vu, T + h * k3T, a + h * k3a,
      e, rz[j + 2], rzd[j + 2]);
    zs += h6 * (k1zs + 2 * k2zs + 2 * k3zs + (vs + h * k3vs));
    zu += h6 * (k1zu + 2 * k2zu + 2 * k3zu + (vu + h * k3vu));
    vs += h6 * (k1vs + 2 * k2vs + 2 * k3vs + dVs);
    vu += h6 * (k1vu + 2 * k2vu + 2 * k3vu + dVu);
    T += h6 * (k1T + 2 * k2T + 2 * k3T + dT);
    a += h6 * (k1a + 2 * k2a + 2 * k3a + dA);
    if (a < 0) a = 0; else if (a > 1) a = 1;
    Ed += h6 * (k1D + 2 * k2D + 2 * k3D + pD);
    Et += h6 * (k1Tt + 2 * k2Tt + 2 * k3Tt + pT);
    Wr += h6 * (k1R + 2 * k2R + 2 * k3R + pR);
    if (oilSpring) { const vNow = vu - vs; e = stepOil(e, h * vNow, zu - zs, h, T, a); }
    if (a2) {
      a2Solve(zu - zs, vu - vs);
      a2q += a2Q2 * h;
      if (a2Float) { if (a2q > c.floatV) a2q = c.floatV; else if (a2q < -c.floatV) a2q = -c.floatV; }
      else if (a2q < -c.acc2OilV) a2q = -c.acc2OilV;
    }
  }

  const mechEnd = mechEnergy(rz[2 * nSteps]);

  const result = {
    t,
    series: {
      bodyMm: sBody, wheelMm: sWheel, roadMm: sRoad, roadFeltMm: sFelt, travelMm: sTravel,
      shaftSpeedMs: sShaft,
      damperForceN: sForce, tyreLoadN: sTyre, tempC: sTemp, fade: sFade, aeration: sAer,
      bodyAccG: sAcc, cavitation: sCav,
    },
    exact: { zs: zsOut, zu: zuOut },
    energy: {
      mechStartJ: mech0, mechEndJ: mechEnd, roadWorkJ: Wr, tyreDampingJ: Et, damperJ: Ed,
      // what the damper must have taken out, from the energy books
      mechLossJ: mech0 + Wr - Et - mechEnd,
    },
    static: {
      sagMm: xEq * 1e3,                         // how far below nominal ride height the corner sits
      onBumpStop: xEq > xStop + 1e-6,
      bodyStartMm: -xEq * 1e3,
      coilPreloadN: coilPreload,
      gasForceRideN: hasGS ? gsF0 : rodForce,   // gas force at nominal ride height, this condition
      designGasForceRideN: c.designRideForce,
      springRateNmm: springRateEq * 1e-3,       // coil + gas spring (+ stop) where it sits
      rideRateNmm: rideRate * 1e-3,             // in series with the tyre
      bodyFrequencyHz: Math.sqrt(rideRate / ms) / TWO_PI,
      tyreStaticN: tyreStatic,
      sprungKg: ms, unsprungKg: mu,
    },
    stats: {
      peakAcc, sumAcc2, sumTyre2, nWin, maxX, minX, peakFd, peakV, minFade, maxAer, maxT, peakP,
      cavSteps, airSteps, airStepsWin, coilLooseSteps, endT: T, endAeration: a, h,
    },
    meta: {
      shockId: shock.id, vehicleId: vehicle.id, roadId: road.id, condition,
      speedKmh, speedMs: speed, tyreRadiusM: tyreRadius,
      durationS: nSteps * h, tObstacleStartS: tObsStart, tObstacleEndS: tObsEnd,
      roadEndHeightM: road.endHeightM || 0,
      bumpTravelMm: bump * 1e3, droopTravelMm: droop * 1e3, bumpStopAtMm: xStop * 1e3,
      aerates: c.aerates, cavitates: c.cavitates, hasGasSpring: !!shock.gasSpring,
      oilGasCc: oilSpring ? oilV0 * 1e6 : 0,
      staticTyreDeflectionM: d0,
      tyreRateNmm: kt * 1e-3, tyreDampingNsPerM: ct, contactLengthM: contactLength,
      tyre: tyre ? { ...tyre } : null,
      // the figures on the scorecard cover the obstacle and this long after it
      scoredFromS: tObsStart, scoredToS: tWinEnd,
      wheelHopHz: Math.sqrt((kt + springRateEq) / mu) / TWO_PI,
    },
  };
  result.metrics = metrics(result);
  return result;
}

// ---------------------------------------------------------------------------------------------
// Metrics and scores
// ---------------------------------------------------------------------------------------------

/** Turn a simulate() result into the figures on the scorecard. */
export function metrics(run) {
  const s = run.stats, m = run.meta, st = run.static;
  const t = run.t, n = t.length;
  const zs = run.exact.zs;

  // settle time: last moment the body is more than 5 mm from where it ends up, counted from the
  // end of the obstacle
  const target = -st.sagMm * 1e-3 + m.roadEndHeightM;
  const band = CONSTANTS.settleBandM;
  let last = -1;
  for (let i = n - 1; i >= 0; i--) {
    if (Math.abs(zs[i] - target) > band) { last = i; break; }
  }
  let settleS = 0, settled = true;
  if (last === n - 1) { settled = false; settleS = Math.max(0, t[n - 1] - m.tObstacleEndS); }
  else if (last >= 0) settleS = Math.max(0, t[last + 1] - m.tObstacleEndS);

  const rmsAcc = s.nWin ? Math.sqrt(s.sumAcc2 / s.nWin) : 0;
  const tyreVar = s.nWin ? Math.sqrt(s.sumTyre2 / s.nWin) / st.tyreStaticN : 0;
  const peakBumpMm = Math.max(0, s.maxX) * 1e3;
  const peakDroopMm = Math.max(0, -s.minX) * 1e3;
  const hitBumpStop = s.maxX * 1e3 > m.bumpStopAtMm + 0.01;
  const bottomed = s.maxX * 1e3 >= m.bumpTravelMm;
  const toppedOut = s.minX * 1e3 < -m.droopTravelMm - 0.01;
  const airtimeS = s.airSteps * s.h;
  // share of the scored stretch (the obstacle and the 2 s after it) with no load on the tyre
  const airShare = s.nWin ? s.airStepsWin / s.nWin : 0;
  const cavitationS = s.cavSteps * s.h;

  const out = {
    peakAccG: s.peakAcc / G,
    rmsAccG: rmsAcc / G,
    peakBumpMm, peakDroopMm,
    travelUse: Math.max(peakBumpMm / m.bumpTravelMm, peakDroopMm / m.droopTravelMm),
    hitBumpStop, bottomed, toppedOut,
    settleS, settled,
    tyreLoadVariation: tyreVar,
    airtimeS,
    airShare,
    energyJ: run.energy.damperJ,
    peakDamperForceN: s.peakFd,
    peakPressureBar: s.peakP > 0 ? s.peakP / 1e5 : null,   // highest oil pressure in a gas-spring strut
    peakShaftSpeedMs: s.peakV,
    endTempC: s.endT,
    peakTempC: s.maxT,
    minFade: s.minFade,
    maxAeration: s.maxAer,
    cavitationS,
    coilLooseS: s.coilLooseSteps * s.h,
    staticSagMm: st.sagMm,
    onBumpStopAtRest: st.onBumpStop,
    flags: {
      aeration: s.maxAer > 0.1,
      cavitation: cavitationS > 0.004,
      bottomed: hitBumpStop,
      metalContact: bottomed,
      topped: toppedOut,
      airborne: airtimeS > 0.01,
      coilLoose: s.coilLooseSteps * s.h > 0.01,
      sagging: st.sagMm > 3,
      faded: s.minFade < 0.9,
    },
  };
  out.scores = scores(out);
  out.warnings = warnings(out);
  return out;
}

export const SCORE_FORMULAS = Object.freeze({
  comfort: '10 / (1 + 0.5 x peak g / 1.0 + 0.5 x RMS g / 0.25)',
  control: '10 / (1 + 0.5 x settle time / 0.8 s + 0.5 x (share of travel used / 0.6)^2)',
  grip: '10 / (1 + 0.5 x tyre load variation / 0.30 + 0.5 x share of the run in the air / 5 %)',
});

/** 0 to 10 scores. Each halves when its two ingredients sit at the reference values. */
export function scores(m) {
  const comfort = 10 / (1 + 0.5 * m.peakAccG / 1.0 + 0.5 * m.rmsAccG / 0.25);
  const control = 10 / (1 + 0.5 * m.settleS / 0.8 + 0.5 * (m.travelUse / 0.6) ** 2);
  const grip = 10 / (1 + 0.5 * m.tyreLoadVariation / 0.30 + 0.5 * m.airShare / 0.05);
  return { comfort, control, grip };
}

/** Warning flags as plain words. */
export function warnings(m) {
  const w = [];
  if (m.flags.sagging) {
    w.push(m.onBumpStopAtRest
      ? `sits ${m.staticSagMm.toFixed(0)} mm low, resting on the bump stop`
      : `sits ${m.staticSagMm.toFixed(0)} mm low`);
  }
  if (m.flags.metalContact) w.push('bottomed out, metal to metal');
  else if (m.flags.bottomed) w.push('hit the bump stop');
  if (m.flags.topped) w.push('topped out');
  if (m.flags.airborne) {
    w.push(`wheel in the air ${m.airtimeS.toFixed(2)} s (${(m.airShare * 100).toFixed(0)} % of the run)`);
  }
  if (m.flags.aeration) w.push('aerating');
  if (m.flags.cavitation) w.push('cavitating');
  if (m.flags.faded) w.push(`faded to ${(m.minFade * 100).toFixed(0)} % damping`);
  if (m.flags.coilLoose) w.push('coil ran out of preload in droop (it would lift off its seat)');
  if (!m.settled) w.push('body still moving at the end of the run');
  return w;
}

// ---------------------------------------------------------------------------------------------
// Helpers for the dyno card
// ---------------------------------------------------------------------------------------------

/**
 * Force-speed curve of a shock for the dyno card: arrays of speed, rebound force and compression
 * force (both as positive magnitudes), with seal friction left out.
 */
export function dynoCurve(shock, { condition = 'new', maxSpeed = 1.5, points = 151, tempC = CONSTANTS.ambientC, options = null } = {}) {
  const c = options ? compileShock(shock, condition, null, options) : cachedCompile(shock, condition, null);
  const v = new Float64Array(points), reb = new Float64Array(points), cmp = new Float64Array(points);
  let cavitatesFrom = null;
  for (let i = 0; i < points; i++) {
    const s = maxSpeed * i / (points - 1);
    v[i] = s;
    reb[i] = -damperEval(c, -s, tempC, 0, 0).hydraulic;
    const d = damperEval(c, s, tempC, 0, 0);
    cmp[i] = d.hydraulic;
    if (d.cavitating && cavitatesFrom == null) cavitatesFrom = s;
  }
  return { v, rebound: reb, compression: cmp, cavitatesFromMs: cavitatesFrom };
}

// What the g figures feel like. The bands are the comfort ranges of ISO 2631-1 (vibration felt by
// a seated person), turned from m/s2 into g. They are as commonly quoted, not read from the standard.
export const G_GUIDE = Object.freeze({
  rms: [
    ['under 0.03 g', 'not uncomfortable'],
    ['0.03 to 0.06 g', 'a little uncomfortable'],
    ['0.05 to 0.10 g', 'fairly uncomfortable'],
    ['0.08 to 0.16 g', 'uncomfortable'],
    ['0.13 to 0.25 g', 'very uncomfortable'],
    ['over 0.2 g', 'extremely uncomfortable'],
  ],
  peak: [
    ['0.1 g', 'a lift starting to move: you notice it'],
    ['0.3 to 0.5 g', 'a street hump at the posted speed: the body heaves, nothing bangs'],
    ['1 g', 'for an instant you weigh double, or nothing: loose things leave the seat'],
    ['2 g and up', 'a bang: the suspension has run onto its bump stop'],
  ],
});

export const nmmToLbIn = (nmm) => nmm * 5.710147;
export const lbInToNmm = (lbin) => lbin / 5.710147;
