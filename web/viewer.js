// 3D viewer for the strut: every part is its own node in model/strut.glb (tools/web_export.py).
// Explode, X-ray, section, wheel travel, and a click on any part says what it is.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const SHELLS = ['body tube', 'accumulator', 'coil spring', 'front turret', 'chassis spring seat', 'rod', 'seal head', 'end cap', 'eye cap'];
const GROUPS = { rod: 'Rod and piston', body: 'Body', mount: 'Mounts', gas: 'Gas side', car: 'On the car' };

// ---- parts that change shape with wheel travel are rebuilt from their sizes, not stretched

// The coil: a round wire on a helix whose pitch differs by section (closed end coils, open coils, the
// dual-rate spring's tight coils). Stretching the drawn coil would flatten its wire.
function coilPitches(sp, length) {
  const [low, open, tight, top] = sp.turns;
  const rise = (len) => len - sp.wire;
  const openRide = (rise(sp.length) - sp.shut * (low + tight + top)) / open;   // tight coils are shut at ride height
  const x = sp.free - length, xRide = sp.free - sp.length;
  const tightGives = Math.min(sp.tight_travel, x * (1 - sp.soft / sp.firm));  // their share while they are still open
  const openGives = x - tightGives;
  return [[low, sp.shut], [open, openRide + (xRide - sp.tight_travel - openGives) / open],
    [tight, sp.shut + (sp.tight_travel - tightGives) / tight], [top, sp.shut]];
}

class CoilCurve extends THREE.Curve {
  constructor(radius, wire, sections) {
    super();
    Object.assign(this, { radius, wire, sections, turns: sections.reduce((n, s) => n + s[0], 0) });
  }
  rise(t) {
    let z = 0;
    for (const [n, pitch] of this.sections) {
      if (t <= n) return z + t * pitch;
      z += n * pitch; t -= n;
    }
    return z;
  }
  getPoint(u, target = new THREE.Vector3()) {
    const t = u * this.turns, blend = 0.2;
    const a = Math.max(0, t - blend), b = Math.min(this.turns, t + blend);
    const z = (this.rise(a) + this.rise(b)) / 2 + (t - (a + b) / 2) * (this.rise(b) - this.rise(a)) / (b - a);
    const turn = 2 * Math.PI * t + 0.7;       // the wire's ends kept off the section plane
    return target.set(this.radius * Math.cos(turn), this.radius * Math.sin(turn), this.wire / 2 + z);
  }
}

function coilGeometry(sp, length, bottom) {
  const curve = new CoilCurve((sp.od - sp.wire) / 2, sp.wire, coilPitches(sp, length));
  const tube = new THREE.TubeGeometry(curve, Math.round(curve.turns * 40), sp.wire / 2, 14, false);
  const caps = [0, 1].map((u) => {
    const cap = new THREE.CircleGeometry(sp.wire / 2, 14);
    const out = curve.getTangent(u).multiplyScalar(u ? 1 : -1);
    cap.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), out));
    const at = curve.getPoint(u);
    cap.translate(at.x, at.y, at.z);
    return cap;
  });
  const whole = mergeGeometries([tube, ...caps].map((g) => (g.index ? g.toNonIndexed() : g)));
  whole.translate(0, 0, bottom);
  return whole;
}

// The accumulator's diaphragm: a rubber dome clamped at the shell's seam, gas under it and oil over it.
// Its height follows the gas volume; when the gas has pushed it right up it lies against the shell.
function diaphragmShape(gas, cc) {
  const steps = 40, ro = gas.ro;
  const roof = (r) => {
    const i = Math.min(steps - 1, Math.floor(r / ro * steps)), f = r / ro * steps - i;
    return gas.roof[i][1] + (gas.roof[i + 1][1] - gas.roof[i][1]) * f;
  };
  const surface = (r, dome) => Math.min(gas.z_seam + dome * Math.sqrt(Math.max(0, 1 - (r / ro) ** 2)), roof(r));
  const volume = (dome) => {
    let v = 0;
    for (let i = 0; i < 200; i++) { const r = ro * (i + 0.5) / 200; v += 2 * Math.PI * r * (surface(r, dome) - gas.z_seam); }
    return gas.cc_below_seam + v * ro / 200 / 1000;
  };
  const want = Math.min(gas.cc_full * 0.998, gas.cc_full * cc / gas.cc_nominal);
  let lo = -20, hi = 400;
  for (let i = 0; i < 40; i++) { const mid = (lo + hi) / 2; if (volume(mid) < want) lo = mid; else hi = mid; }
  const dome = (lo + hi) / 2;
  const flat = (r) => surface(Math.max(r, gas.plate_r), dome);            // the crown is flat under the valve plate
  return { crown: flat(0), full: want >= gas.cc_full * 0.99, outline: (r) => flat(r) };
}

function diaphragmGeometry(gas, shape) {
  const pts = [new THREE.Vector2(gas.ro, gas.z_seam - 4.5)];
  for (let i = 0; i <= 32; i++) { const r = gas.ro * (1 - i / 32); pts.push(new THREE.Vector2(Math.max(r, 0.001), shape.outline(r))); }
  for (let i = 0; i <= 32; i++) {
    const r = gas.ro * i / 32;
    pts.push(new THREE.Vector2(Math.max(r * (gas.ro - gas.t) / gas.ro, 0.001), shape.outline(r) - gas.t));
  }
  pts.push(new THREE.Vector2(gas.ro - gas.t, gas.z_seam - 4.5), pts[0].clone());
  const g = new THREE.LatheGeometry(pts, 56);
  g.rotateX(Math.PI / 2);          // the lathe turns about Y; the model's axis is Z
  g.translate(gas.x, 0, 0);
  return g;
}

function el(tag, attrs = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === 'class') node.className = v; else if (k === 'text') node.textContent = v; else node.setAttribute(k, v);
  }
  for (const kid of kids) node.append(kid);
  return node;
}

function slider(label, min, max, value, step, unit) {
  const input = el('input', { type: 'range', min, max, value, step });
  const out = el('output', { text: '' });
  const wrap = el('label', { class: 'v-slider' }, el('span', { text: label }), input, out);
  const show = () => { out.textContent = unit(Number(input.value)); };
  input.addEventListener('input', show);
  show();
  return { wrap, input, show };
}

function toggle(label, on = false) {
  const input = el('input', { type: 'checkbox' });
  input.checked = on;
  return { wrap: el('label', { class: 'v-toggle' }, input, el('span', { text: label })), input };
}

// variant '' = the Basic strut (model/strut.glb), '-pro' = the Pro (model/strut-pro.glb), '-v6' and '-v6-piston' = v6. Calling it again on the
// same host swaps the model: the old renderer is stopped and its canvas removed first.
export async function mountViewer(host, base = new URL('.', import.meta.url), variant = '') {
  if (host.viewer) {
    host.viewer.renderer.setAnimationLoop(null);
    host.viewer.renderer.dispose();
    host.viewer = null;
  }
  host.replaceChildren();
  host.classList.add('viewer');
  const stage = el('div', { class: 'v-stage' });
  const status = el('p', { class: 'v-status', text: 'Loading the model…' });
  const info = el('aside', { class: 'v-info', 'aria-live': 'polite' });
  const bar = el('div', { class: 'v-bar' });
  host.append(stage, bar, info);
  stage.append(status);

  const meta = await fetch(new URL(`model/parts${variant}.json`, base)).then((r) => r.json());
  const byName = new Map(meta.parts.map((p) => [p.name, p]));
  const travel = meta.travel;

  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, stencil: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.localClippingEnabled = true;
  stage.append(renderer.domElement);
  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  const key = new THREE.DirectionalLight(0xffffff, 1.6);
  key.position.set(2, 3, 2.5);
  scene.add(key);
  const camera = new THREE.PerspectiveCamera(28, 1, 0.01, 50);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.12;

  // the model's frame is millimetres with Z up; three.js is metres with Y up
  const root = new THREE.Group();
  root.rotation.x = -Math.PI / 2;
  root.scale.setScalar(0.001);
  scene.add(root);
  root.updateMatrixWorld(true);

  const loader = new GLTFLoader();
  loader.setMeshoptDecoder(MeshoptDecoder);
  const gltf = await loader.loadAsync(new URL(`model/strut${variant}.glb`, base).href);
  gltf.scene.updateMatrixWorld(true);
  const clip = new THREE.Plane(new THREE.Vector3(0, 0, -1), 0);     // keeps the half behind the strut's axis
  const parts = [];
  for (const p of meta.parts) {
    const node = gltf.scene.getObjectByName(THREE.PropertyBinding.sanitizeNodeName(p.name));
    if (!node) { console.warn('part missing from the model:', p.name); continue; }
    const holder = new THREE.Group();
    root.add(holder);
    const placed = node.matrixWorld.clone();  // where the file puts it, whatever gltfpack did to its parents
    holder.add(node);
    placed.decompose(node.position, node.quaternion, node.scale);
    const mats = [], meshes = [];
    node.traverse((o) => {
      if (!o.isMesh) return;
      o.material = o.material.clone();
      o.material.envMapIntensity = 1.0;
      o.userData.part = p.name;
      mats.push(o.material);
      meshes.push(o);
    });
    parts.push({ ...p, holder, mats, meshes, shell: SHELLS.includes(p.name) });
  }
  status.remove();
  const part = (name) => parts.find((p) => p.name === name);

  // the coil and the diaphragm are drawn here from their sizes, in place of the model's fixed shapes
  function reshaped(name) {
    const p = part(name);
    if (!p) return null;
    const mat = p.mats[0];
    for (const m of p.meshes) m.removeFromParent();
    const mesh = new THREE.Mesh(new THREE.BufferGeometry(), mat);
    mesh.userData.part = name;
    p.holder.add(mesh);
    p.meshes = [mesh];
    p.mats = [mat];
    p.alwaysDouble = true;
    return mesh;
  }
  const coil = meta.spring ? reshaped('coil spring') : null;
  const dia = meta.gas ? reshaped('accumulator diaphragm') : null;
  const plate = part('accumulator valve plate');
  const cushion = part('bottom-out cushion');
  const shapeKey = { coil: null, dia: null };
  function swap(mesh, geometry) {
    mesh.geometry.dispose();
    mesh.geometry = geometry;
    for (const s of mesh.userData.stencil || []) s.geometry = geometry;
  }

  // ---- section: each cut part gets a flat cap in its own colour, so the cut reads as solid metal
  // (stencil count of the part's back and front faces along each line of sight, per part)
  let capped = false;
  function buildCaps() {
    capped = true;
    parts.forEach((p, i) => {
      const order = 2 * i + 2;
      p.stencil = [];
      for (const mesh of p.meshes) {
        mesh.userData.stencil = [[THREE.BackSide, THREE.IncrementWrapStencilOp], [THREE.FrontSide, THREE.DecrementWrapStencilOp]].map(([side, op]) => {
          const m = new THREE.MeshBasicMaterial({ side, clippingPlanes: [clip], depthWrite: false, depthTest: false, colorWrite: false,
            stencilWrite: true, stencilFunc: THREE.AlwaysStencilFunc, stencilFail: op, stencilZFail: op, stencilZPass: op });
          const s = new THREE.Mesh(mesh.geometry, m);
          s.renderOrder = order;
          mesh.add(s);
          return s;
        });
        p.stencil.push(...mesh.userData.stencil);
      }
      const src = p.mats[0];
      const capMat = new THREE.MeshStandardMaterial({ color: src.color, metalness: src.metalness * 0.55, roughness: Math.max(src.roughness, 0.6),
        side: THREE.DoubleSide, stencilWrite: true, stencilRef: 0, stencilFunc: THREE.NotEqualStencilFunc,
        stencilFail: THREE.ReplaceStencilOp, stencilZFail: THREE.ReplaceStencilOp, stencilZPass: THREE.ReplaceStencilOp });
      p.cap = new THREE.Mesh(new THREE.PlaneGeometry(3, 3), capMat);
      p.cap.renderOrder = order + 1;
      p.cap.onAfterRender = (r) => r.clearStencil();
      scene.add(p.cap);
    });
  }

  // ---- controls
  const sExplode = slider('Explode', 0, 100, 0, 1, (v) => `${v} %`);
  const sTravel = slider('Wheel travel', -travel.droop, travel.bump, 0, 1,
    (v) => (Math.abs(v) < 0.5 ? 'ride height' : v > 0 ? `${Math.round(v)} mm bump` : `${Math.round(-v)} mm droop`));
  const tXray = toggle('X-ray');
  const tSection = toggle('Section');
  const tCar = toggle('Car parts', true);
  const tCycle = toggle('Cycle the travel');
  const reset = el('button', { type: 'button', class: 'v-reset', text: 'Reset view' });
  bar.append(sExplode.wrap, sTravel.wrap, tXray.wrap, tSection.wrap, tCar.wrap, tCycle.wrap, reset);

  const state = { explode: 0, travel: 0, picked: null, hovered: null };
  let dirty = true;

  function apply() {
    const e = state.explode;
    const t = state.travel * (1 - e);
    const s = (travel.spring_length - t) / travel.spring_length;
    const section = tSection.input.checked;
    if (section && !capped) buildCaps();
    if (coil) {                               // bottom on the axle seat; it cannot grow past its free length
      const bottom = meta.spring.bottom + t;
      const length = Math.min(meta.spring.free, travel.spring_top - bottom);
      if (shapeKey.coil !== length + '/' + bottom) {
        shapeKey.coil = length + '/' + bottom;
        swap(coil, coilGeometry(meta.spring, length, bottom));
      }
    }
    let crown = 0;
    if (dia) {                                // the rod's oil goes in on bump and comes back out on droop
      const cc = meta.gas.cc_ride - meta.gas.rod_area_mm2 * t / 1000;
      const shape = diaphragmShape(meta.gas, cc);
      crown = shape.crown - meta.gas.crown;
      if (shapeKey.dia !== cc) { shapeKey.dia = cc; swap(dia, diaphragmGeometry(meta.gas, shape)); }
    }
    for (const p of parts) {
      const h = p.holder;
      h.position.set(p.explode[0] * e, p.explode[1] * e, p.explode[2] * e);
      h.scale.set(1, 1, 1);
      if (p === cushion && meta.cushion) {      // squashes between the rod's flange and the seal head
        const c = meta.cushion;
        const k = (c.free - Math.max(0, t - c.meets_at)) / c.free;
        h.scale.set(1 / Math.sqrt(Math.max(k, 0.5)), 1 / Math.sqrt(Math.max(k, 0.5)), k);
        // the front's cushion hangs under the fixed flange; the rear's rides up on the rod and squashes from the top
        h.position.z += c.bottom === undefined ? c.top * (1 - k) : c.bottom * (1 - k) + t;
      } else if (p === plate) {
        h.position.z += crown;
      } else if (p.name === 'coil spring' && !coil) {
        h.scale.z = s;
        h.position.z += travel.spring_top * (1 - s);
      } else if (p.moves) {
        h.position.z += t;
      }
      if (p.slide) h.position.z += p.slide * t;   // v6's floating piston: mm per mm of wheel travel
      const hidden = p.group === 'car' && (!tCar.input.checked || e > 0.02);
      h.visible = !hidden;
      const ghost = tXray.input.checked && p.shell;
      for (const m of p.mats) {
        m.transparent = ghost;
        m.opacity = ghost ? 0.16 : 1;
        m.depthWrite = !ghost;
        m.clippingPlanes = section ? [clip] : null;
        m.side = section || p.alwaysDouble ? THREE.DoubleSide : THREE.FrontSide;
        m.emissive.setHex(state.picked === p.name ? 0x1c5a3a : state.hovered === p.name ? 0x16301f : 0x000000);
        m.emissiveIntensity = state.picked === p.name ? 0.55 : 0.35;
        m.needsUpdate = true;
      }
      if (capped) {
        const on = section && !hidden && !ghost;
        p.cap.visible = on;
        for (const st of p.stencil) st.visible = on;
        p.cap.material.emissive.setHex(state.picked === p.name ? 0x1c5a3a : 0x000000);
        p.cap.material.emissiveIntensity = 0.45;
      }
    }
    dirty = true;
  }

  function frame(e) {
    // assembled: about 0.56 m tall and 0.4 m wide with the valve and accumulator out to one side; exploded: a tall column
    const view = { x: 0.115, y: 0, height: 0.6, width: 0.46, ...(meta.view || {}) };   // the rear strut is wider and starts higher
    const height = view.height + (meta.exploded_height / 1000 - view.height) * e;
    const width = view.width + 0.08 * e;
    const target = new THREE.Vector3(view.x + 0.035 * e, (1 - e) * (view.y + view.height / 2) + e * (meta.exploded_height / 2000) - 0.02, 0);
    const t = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    const dist = Math.max(height / 2 / t, width / 2 / (t * camera.aspect)) * 1.12;
    const dir = new THREE.Vector3(0.42, 0.22, 1).normalize();
    controls.target.copy(target);
    camera.position.copy(target).addScaledVector(dir, dist);
    controls.update();
    dirty = true;
  }

  function showInfo(name) {
    info.replaceChildren();
    const p = byName.get(name);
    if (!p) {
      info.append(el('p', { class: 'v-hint', text: 'Click a part to see what it is. Drag to turn, scroll to zoom.' }));
      return;
    }
    info.append(
      el('p', { class: 'v-group', text: GROUPS[p.group] }),
      el('h3', { text: p.title }),
      el('p', { text: p.what }),
      el('dl', {},
        el('dt', { text: 'Finish' }), el('dd', { text: p.finish }),
        el('dt', { text: 'Source' }), el('dd', { text: p.source }),
        el('dt', { text: 'Size' }), el('dd', { text: `${p.size.map((v) => v.toFixed(0)).join(' × ')} mm` })),
    );
  }
  showInfo(null);

  sExplode.input.addEventListener('input', () => { state.explode = sExplode.input.value / 100; apply(); frame(state.explode); });
  sTravel.input.addEventListener('input', () => { state.travel = Number(sTravel.input.value); tCycle.input.checked = false; apply(); });
  for (const t of [tXray, tSection, tCar]) t.input.addEventListener('change', apply);
  reset.addEventListener('click', () => {
    sExplode.input.value = 0; sTravel.input.value = 0; sExplode.show(); sTravel.show();
    tXray.input.checked = tSection.input.checked = tCycle.input.checked = false; tCar.input.checked = true;
    state.explode = 0; state.travel = 0; state.picked = null;
    showInfo(null); apply(); frame(0);
  });

  // ---- picking
  const ray = new THREE.Raycaster();
  const mouse = new THREE.Vector2();
  function pick(ev) {
    const r = renderer.domElement.getBoundingClientRect();
    mouse.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(mouse, camera);
    for (const hit of ray.intersectObject(root, true)) {
      if (!hit.object.visible || !hit.object.userData.part) continue;
      let shown = true;
      hit.object.traverseAncestors((a) => { if (!a.visible) shown = false; });
      if (!shown) continue;
      if (tSection.input.checked && clip.distanceToPoint(hit.point) < 0) continue;
      if (tXray.input.checked && SHELLS.includes(hit.object.userData.part)) continue;
      return hit.object.userData.part;
    }
    return null;
  }
  let down = null;
  renderer.domElement.addEventListener('pointerdown', (ev) => { down = [ev.clientX, ev.clientY]; });
  renderer.domElement.addEventListener('pointerup', (ev) => {
    if (!down || Math.hypot(ev.clientX - down[0], ev.clientY - down[1]) > 5) return;
    state.picked = pick(ev);
    showInfo(state.picked);
    apply();
  });
  renderer.domElement.addEventListener('pointermove', (ev) => {
    if (ev.buttons) return;
    const name = pick(ev);
    if (name !== state.hovered) {
      state.hovered = name;
      renderer.domElement.style.cursor = name ? 'pointer' : 'grab';
      renderer.domElement.title = name ? byName.get(name).title : '';
      apply();
    }
  });

  // ---- size and the render loop (draws only when something changed)
  function resize() {
    const w = stage.clientWidth, h = stage.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    frame(state.explode);
  }
  new ResizeObserver(resize).observe(stage);
  controls.addEventListener('change', () => { dirty = true; });
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)');
  renderer.setAnimationLoop((ms) => {
    if (tCycle.input.checked && !calm.matches && state.explode === 0) {
      const mid = (travel.bump - travel.droop) / 2, amp = (travel.bump + travel.droop) / 2;
      state.travel = Math.round(mid + amp * Math.sin(ms / 900));
      sTravel.input.value = state.travel;
      sTravel.show();
      apply();
    }
    controls.update();
    if (dirty) { renderer.render(scene, camera); dirty = false; }
  });
  apply();
  resize();
  host.viewer = { state, parts, apply, frame, camera, controls, renderer, scene };
  return host.viewer;
}
