/**
 * scene.js — THE FROZEN CONTRACT + baseline implementation.  OWNER: cod-A.
 *
 * WHY THE CONTRACT EXISTS: five agents build this page in parallel worktrees. They cannot
 * negotiate interfaces mid-flight, so every interface was decided once, in Phase 0, and
 * frozen. **Change a BODY freely; changing an exported SIGNATURE requires an orchestrator
 * commit + re-ACK by every pane.**
 *
 * THE STATE LAW (the most load-bearing decision in the project):
 * The SHELL owns one plain-JSON AppState. The scene is a PURE FUNCTION of (state, t):
 * the same (state, t) must always produce the same frame. No scene method mutates state; no
 * scene code reads wall-clock time or Math.random. That single property is what makes deep
 * links, back/forward, context-loss restore, the guided tour, the film adapter, reduced
 * motion and the mechanical determinism proof all reduce to "apply an AppState, call render".
 *
 * MODULE SEAMS (single-owner files; every seam is a pure function of (state, t, data)):
 *   js/scene.js  (cod-A) — renderer, camera, controls, raycaster, post chain, tiers; composes
 *   js/organs.js (cod-C) — { createOrgans(THREE), targetPose(data, harness), createGhost }
 *   js/life.js   (cod-D) — { idle(pose,t,state,data,idx), sequence(name,u,state,data) }
 *   js/tour.js   (cod-D) — { buildTour(data) }
 *   js/diff.js   (orchestrator, frozen) — diffOrgans(): the ONE definition of "differs"
 *   anatomy3d.html (cod-B) — shell: RAF/clock, AppState, reducer, URL hash, labels, governor
 *   js/panel.js  (cod-E) — panel, compare HUD, fault-line chips, rulers, keyboard/a11y
 *
 * POSE LAYOUT (shared with organs.js and life.js): flat number[] of ORGANS.length * 3 —
 *   [i*3+0] scale, [i*3+1] emissive, [i*3+2] corona, in ORGANS order.
 *
 * @typedef {Object} AppState
 * @property {1} v
 * @property {string} harness             Canonical harness slug (see HARNESSES).
 * @property {string|null} vs             Compare partner slug, or null.
 * @property {string|null} organ          Focused/selected organ slug, or null.
 * @property {number} explode             0..1; stacks additively on per-harness tether offsets.
 * @property {{fromPose:number[],at:number}|null} morph
 *        In-flight transition. `fromPose` is the value of currentPose() captured by the SHELL
 *        at switch time (NOT the previous target) — that is what makes a second switch
 *        mid-morph continuous instead of popping. `at` is the virtual t of the switch.
 * @property {{theta:number,phi:number,r:number,target:number[]}|null} camera
 *        null = OrbitControls owns the camera. Non-null = an authored pose the shell lerps
 *        toward, cleared on the user's first canvas drag.
 * @property {{name:'assemble'|'turn', u:number}|null} sequence
 * @property {{beat:number}|null} tour
 * @property {boolean} reducedMotion      Idle amplitudes → 0, morphs instant. Never freezes t.
 * @property {number} seed                Seed for the deterministic RNG.
 */
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { createOrgans, targetPose } from './organs.js';
import { idle as idleLife, sequence as seqLife } from './life.js';

export const HARNESSES = ['claude', 'codex', 'dsh', 'hermes', 'kimi', 'omp', 'opencode', 'pi'];

export const ORGANS = [
  'skeleton', 'heart', 'lungs', 'liver', 'hands', 'digestive', 'nervous',
  'immune', 'memory', 'reproductive', 'endocrine', 'skin', 'dna',
];

export const ORGAN_INDEX = Object.fromEntries(ORGANS.map((id, i) => [id, i]));

/** Quality tiers. PRESENTATION ONLY — never state, never particle count (goldens stay stable). */
export const TIERS = {
  T0: { dpr: 2, bloom: 0.5 }, T1: { dpr: 1.5, bloom: 0.5 },
  T2: { dpr: 1.25, bloom: 0.25 }, T3: { dpr: 1, bloom: 0 },
};

/** The canonical starting state. The shell clones this, then applies any URL hash. */
export function initialState(overrides = {}) {
  return {
    v: 1, harness: 'claude', vs: null, organ: null, explode: 0,
    morph: null, camera: null, sequence: null, tour: null,
    reducedMotion: false, seed: 1337, ...overrides,
  };
}

const r4 = (n) => Math.round(n * 1e4) / 1e4;
const easeInOut = (u) => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
const MORPH_SECONDS = 0.8;

/**
 * Construct the scene.
 * @param {HTMLCanvasElement} canvas
 * @param {object} data                the generated DATA payload
 * @param {{tier?:string}} [opts]
 * @returns {object} the frozen API (see below) — also an EventTarget.
 *
 * API: render(state,t) · currentPose() · snapshot() · getLabelPositions() ·
 *      resize(w,h,dpr) · setTier(tier) · dispose()
 * Events: 'ready' · 'webglfailed' {detail:{reason}} · 'organhover' {detail:{id|null}} ·
 *         'organselect' {detail:{id}}
 */
export function createScene(canvas, data, opts = {}) {
  const bus = new EventTarget();
  const api = {
    addEventListener: bus.addEventListener.bind(bus),
    removeEventListener: bus.removeEventListener.bind(bus),
    dispatchEvent: bus.dispatchEvent.bind(bus),
  };

  // --- WebGL2 probe BEFORE construction: the fallback notice must be able to name the reason.
  const probe = canvas.getContext('webgl2');
  if (!probe || opts.forceFail) {
    Object.assign(api, {
      render() {}, currentPose: () => [], snapshot: () => ({ failed: true }),
      getLabelPositions: () => [], resize() {}, setTier() {}, dispose() {},
    });
    queueMicrotask(() => api.dispatchEvent(new CustomEvent('webglfailed', { detail: { reason: 'no-webgl2' } })));
    return api;
  }

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false, powerPreference: 'high-performance' });
  } catch (e) {
    queueMicrotask(() => api.dispatchEvent(new CustomEvent('webglfailed', { detail: { reason: 'context-create-failed' } })));
    Object.assign(api, { render() {}, currentPose: () => [], snapshot: () => ({ failed: true }), getLabelPositions: () => [], resize() {}, setTier() {}, dispose() {} });
    return api;
  }
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.3;
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0a0a0f);
  const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
  camera.position.set(0, 0.3, 4.2);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.075;
  controls.enablePan = true;
  controls.rotateSpeed = 0.65;
  controls.zoomSpeed = 0.8;
  controls.panSpeed = 0.55;
  controls.minDistance = 1.8;
  controls.maxDistance = 9;
  controls.minPolarAngle = 0.18;
  controls.maxPolarAngle = Math.PI - 0.3;
  controls.target.set(0, 0.15, 0);
  controls.update();

  scene.add(new THREE.AmbientLight(0xffffff, 0.5));
  const key = new THREE.DirectionalLight(0xffffff, 1.6); key.position.set(2, 3, 4); scene.add(key);
  const rim = new THREE.DirectionalLight(0x6ee7b7, 0.8); rim.position.set(-3, 1, -2); scene.add(rim);

  const { group, registry } = createOrgans(THREE);
  scene.add(group);

  // The brain: the model, deliberately OUTSIDE the body — the thesis of the whole page.
  const brain = new THREE.Mesh(
    new THREE.IcosahedronGeometry(0.2, 2),
    new THREE.MeshStandardMaterial({ color: 0xe8e8f0, emissive: 0x6ee7b7, emissiveIntensity: 0.4, roughness: 0.3 }),
  );
  brain.position.set(0, 1.5, 0);
  scene.add(brain);

  let tier = opts.tier && TIERS[opts.tier] ? opts.tier : 'T1';
  let size = { w: 1, h: 1, dpr: 1 };
  let lastState = null;
  let lastT = 0;
  let hovered = null;

  const pose = new Array(ORGANS.length * 3).fill(1);
  const scratch = new Array(ORGANS.length * 3).fill(1);
  const targetPoses = Object.create(null);
  for (const harness of HARNESSES) targetPoses[harness] = targetPose(data, harness);
  const emptyBodyplan = Object.freeze({ tether: 0 });
  const labels = ORGANS.map((id) => ({ id, x: 0, y: 0, visible: false }));
  const _v = new THREE.Vector3();                       // preallocated: zero-allocation loop
  const ray = new THREE.Raycaster();
  const ndc = new THREE.Vector2();

  function poseFor(state, t) {
    const target = targetPoses[state.harness] || targetPoses[HARNESSES[0]];
    if (state.morph && state.morph.fromPose && state.morph.fromPose.length === target.length && !state.reducedMotion) {
      const u = Math.min(1, Math.max(0, (t - state.morph.at) / MORPH_SECONDS));
      const e = easeInOut(u);
      for (let i = 0; i < target.length; i++) scratch[i] = state.morph.fromPose[i] + (target[i] - state.morph.fromPose[i]) * e;
    } else {
      for (let i = 0; i < target.length; i++) scratch[i] = target[i];
    }
    idleLife(scratch, t, state, data, ORGAN_INDEX);
    return scratch;
  }

  api.render = function render(state, t) {
    if (!state || typeof t !== 'number') throw new TypeError('render(state, t) requires both');
    lastState = state;
    lastT = t;
    const p = poseFor(state, t);
    for (let i = 0; i < pose.length; i++) pose[i] = p[i];

    const seq = state.sequence ? seqLife(state.sequence.name, state.sequence.u, state, data) : null;
    const bodyplan = data?.byHarness?.[state.harness]?.bodyplan || emptyBodyplan;
    const explode = Math.min(2, (state.explode || 0) + (seq ? seq.explodeBias : 0));

    for (let i = 0; i < registry.length; i++) {
      const r = registry[i];
      const s = pose[i * 3];
      r.mesh.scale.setScalar(s);
      const off = (bodyplan.tether || 0) * 0.35 + explode * 1.1;
      r.mesh.position.set(
        r.basePos[0] + r.explodeDir[0] * off,
        r.basePos[1] + r.explodeDir[1] * off,
        r.basePos[2] + r.explodeDir[2] * off,
      );
      if (r.mesh.material.emissiveIntensity !== undefined) r.mesh.material.emissiveIntensity = pose[i * 3 + 1];
    }
    brain.material.emissiveIntensity = 0.4 + (seq ? seq.brainIgnition * 0.8 : 0);

    controls.update();
    updateLabels();
    renderer.render(scene, camera);
  };

  function updateLabels() {
    for (let i = 0; i < registry.length; i++) {
      registry[i].labelAnchor.getWorldPosition(_v);
      _v.project(camera);
      const L = labels[i];
      L.visible = _v.z <= 1;
      L.x = Math.round((_v.x * 0.5 + 0.5) * size.w);
      L.y = Math.round((-_v.y * 0.5 + 0.5) * size.h);
    }
  }

  api.currentPose = () => pose.slice();

  api.snapshot = () => {
    const s = lastState;
    return {
      t: r4(lastT),
      state: s ? {
        harness: s.harness, vs: s.vs, organ: s.organ, explode: r4(s.explode || 0),
        sequence: s.sequence ? { name: s.sequence.name, u: r4(s.sequence.u) } : null,
        reducedMotion: !!s.reducedMotion, seed: s.seed,
      } : null,
      organs: registry.map((r, i) => ({
        id: r.id,
        pos: [r4(r.mesh.position.x), r4(r.mesh.position.y), r4(r.mesh.position.z)],
        scale: r4(pose[i * 3]), emissive: r4(pose[i * 3 + 1]), corona: r4(pose[i * 3 + 2]),
      })),
      camera: s && s.camera ? { ...s.camera } : null,
    };
  };

  api.getLabelPositions = () => labels;

  api.resize = function (w, h, dpr) {
    size = { w, h, dpr };
    camera.aspect = w / Math.max(1, h);
    camera.updateProjectionMatrix();
    renderer.setPixelRatio(Math.min(dpr, TIERS[tier].dpr));
    renderer.setSize(w, h, false);   // `false` is LOAD-BEARING: CSS owns layout size
  };

  api.setTier = function (next) {
    if (!TIERS[next]) return;
    tier = next;
    renderer.setPixelRatio(Math.min(size.dpr, TIERS[tier].dpr));
  };

  api.pick = function (clientX, clientY, rect, select) {
    ndc.x = ((clientX - rect.left) / rect.width) * 2 - 1;
    ndc.y = -((clientY - rect.top) / rect.height) * 2 + 1;
    ray.setFromCamera(ndc, camera);
    const hit = ray.intersectObjects(group.children, false)[0];
    const id = hit ? hit.object.userData.organ : null;
    if (select) { if (id) api.dispatchEvent(new CustomEvent('organselect', { detail: { id } })); return id; }
    if (id !== hovered) { hovered = id; api.dispatchEvent(new CustomEvent('organhover', { detail: { id } })); }
    return id;
  };

  api.dispose = function () {
    controls.dispose();
    scene.traverse((o) => { if (o.geometry) o.geometry.dispose(); if (o.material) o.material.dispose(); });
    renderer.dispose();
  };

  queueMicrotask(() => api.dispatchEvent(new CustomEvent('ready')));
  return api;
}
