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
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { createGhost, createOrgans, targetPose } from './organs.js';
import { idle as idleLife, sequence as seqLife } from './life.js';
import { diffOrgans } from './diff.js';

/**
 * Canonical harness order. **`data.harnesses` (generated from ANATOMY.md) is AUTHORITATIVE** —
 * this constant is a fallback for code that runs before data is available, and it must be kept
 * in sync when the dissection grows. Consumers that validate user input (the URL hash) should
 * prefer `data.byHarness` so a newly dissected harness is never silently rejected: that is
 * exactly the bug adding Grok as the 9th harness exposed.
 */
export const HARNESSES = ['claude', 'codex', 'dsh', 'grok', 'hermes', 'kimi', 'omp', 'opencode', 'pi'];

export const ORGANS = [
  'skeleton', 'heart', 'lungs', 'liver', 'hands', 'digestive', 'nervous',
  'immune', 'memory', 'reproductive', 'endocrine', 'skin', 'dna',
];

export const ORGAN_INDEX = Object.fromEntries(ORGANS.map((id, i) => [id, i]));

/** Quality tiers. PRESENTATION ONLY — never state, never particle count (goldens stay stable). */
export const TIERS = {
  T0: {
    dpr: 2, bloom: 0.5, pulses: true, coronas: true, shadows: true,
    bloomStrength: 0.32, bloomRadius: 0.26, bloomThreshold: 0.98,
    organGlow: 1.38, brainGlow: 1.3, brainLattice: 0.38,
    pulseOpacity: 0.72, coronaOpacity: 0.42, shellRim: 0.24, organEdge: 0.1,
    hemi: 0.38, key: 1.62, fill: 0.66, rim: 2.35, bounce: 0.28, core: 0.46,
  },
  T1: {
    dpr: 1.5, bloom: 0.5, pulses: true, coronas: true, shadows: true,
    bloomStrength: 0.3, bloomRadius: 0.24, bloomThreshold: 0.98,
    organGlow: 1.38, brainGlow: 1.28, brainLattice: 0.36,
    pulseOpacity: 0.7, coronaOpacity: 0.38, shellRim: 0.23, organEdge: 0.11,
    hemi: 0.4, key: 1.58, fill: 0.68, rim: 2.28, bounce: 0.29, core: 0.48,
  },
  T2: {
    dpr: 1.25, bloom: 0.25, pulses: true, coronas: false, shadows: false,
    bloomStrength: 0.18, bloomRadius: 0.18, bloomThreshold: 1,
    organGlow: 1.42, brainGlow: 1.2, brainLattice: 0.43,
    pulseOpacity: 0.68, coronaOpacity: 0, shellRim: 0.27, organEdge: 0.15,
    hemi: 0.46, key: 1.42, fill: 0.76, rim: 2.08, bounce: 0.34, core: 0.58,
  },
  T3: {
    dpr: 1, bloom: 0, pulses: false, coronas: false, shadows: false,
    bloomStrength: 0, bloomRadius: 0, bloomThreshold: 1,
    organGlow: 1.48, brainGlow: 1.14, brainLattice: 0.5,
    pulseOpacity: 0, coronaOpacity: 0, shellRim: 0.31, organEdge: 0.18,
    hemi: 0.5, key: 1.34, fill: 0.82, rim: 1.95, bounce: 0.38, core: 0.68,
  },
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
const CAMERA_BASE_FOV = 45;
const CAMERA_BASE_TAN = Math.tan(THREE.MathUtils.degToRad(CAMERA_BASE_FOV * 0.5));
const CAMERA_NOMINAL_RADIUS = 5;
const CAMERA_LOG_GAIN = 3;
const CAMERA_TETHER_PADDING = 0.6;
const CAMERA_MIN_RADIUS = 2.7;
const CAMERA_MAX_RADIUS = 6.8;
const CAMERA_DRAG_THRESHOLD_SQ = 16;
const BRAIN_BODY_TOP = 1.215;
const BRAIN_CLEARANCE = 0.3;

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
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0a0a0f);
  scene.fog = new THREE.FogExp2(0x0a0a0f, 0.052);
  const camera = new THREE.PerspectiveCamera(CAMERA_BASE_FOV, 1, 0.1, 100);
  camera.position.set(0, 0.3, 4.2);
  const previousTouchAction = canvas.style.touchAction;
  const previousUserSelect = canvas.style.userSelect;
  const previousWebkitUserSelect = canvas.style.webkitUserSelect;
  const controls = new OrbitControls(camera, canvas);
  // OrbitControls installs `touch-action:none`. Let vertical gestures remain native page
  // scroll while horizontal gestures that BEGIN on this canvas are captured for orbit.
  // The controls bind pointerdown only to their domElement, so a gesture that starts in the
  // surrounding page can never be promoted into an orbit after it crosses the canvas.
  canvas.style.touchAction = 'pan-y pinch-zoom';
  canvas.style.userSelect = 'none';
  canvas.style.webkitUserSelect = 'none';
  controls.touches.ONE = THREE.TOUCH.ROTATE;
  controls.touches.TWO = THREE.TOUCH.DOLLY_PAN;
  controls.enableDamping = true;
  controls.dampingFactor = 0.075;
  controls.enablePan = true;
  controls.rotateSpeed = 0.65;
  controls.zoomSpeed = 0.8;
  controls.panSpeed = 0.55;
  controls.autoRotate = false;
  controls.minDistance = 1.8;
  controls.maxDistance = 9;
  controls.minPolarAngle = 0.18;
  controls.maxPolarAngle = Math.PI - 0.3;
  controls.target.set(0, 0.15, 0);
  controls.update();

  const hemi = new THREE.HemisphereLight(0x7dd3fc, 0x160f24, 0.42);
  scene.add(hemi);
  const key = new THREE.DirectionalLight(0xffecd6, 1.7);
  key.position.set(3.5, 4.5, 4.2);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.camera.left = -3;
  key.shadow.camera.right = 3;
  key.shadow.camera.top = 3;
  key.shadow.camera.bottom = -3;
  key.shadow.camera.near = 0.5;
  key.shadow.camera.far = 14;
  key.shadow.bias = -0.0002;
  scene.add(key);
  const fill = new THREE.DirectionalLight(0x38bdf8, 0.58);
  fill.position.set(-4, 1.5, 3);
  scene.add(fill);
  const rim = new THREE.SpotLight(0x6ee7b7, 2.2, 12, Math.PI / 5, 0.7, 1.2);
  rim.position.set(-2.8, 2.4, -4);
  rim.target.position.set(0, 0.15, 0);
  scene.add(rim, rim.target);
  const bounce = new THREE.DirectionalLight(0xf472b6, 0.24);
  bounce.position.set(0, -3, 1.5);
  scene.add(bounce);
  // A small light inside the volume separates overlapping organs without flattening their
  // individual materials. Low tiers lean on this cue when bloom and shadows are absent.
  const coreLight = new THREE.PointLight(0x6ee7b7, 0.48, 3.4, 1.55);
  coreLight.position.set(0.12, 0.18, 0.42);
  scene.add(coreLight);

  const { group, registry } = createOrgans(THREE);
  const bodyRoot = new THREE.Group();
  bodyRoot.name = 'anatomy-body';
  bodyRoot.add(group);
  scene.add(bodyRoot);
  const organColors = [
    0xa8b2c8, 0xef637b, 0x63c5da, 0xc78f5f, 0x65d6b4, 0xe89b62, 0x7999e8,
    0x6ee7b7, 0xa985e8, 0xe983b4, 0xe8bf65, 0x70a8ba, 0x9b8af2,
  ];
  const organBaseColors = [];
  const organRoughness = [0.26, 0.38, 0.52, 0.46, 0.3, 0.48, 0.24, 0.35, 0.28, 0.42, 0.32, 0.58, 0.22];
  const organMetalness = [0.42, 0.04, 0.02, 0.06, 0.18, 0.03, 0.24, 0.08, 0.16, 0.04, 0.12, 0.02, 0.28];
  const organEdgeUniform = { value: TIERS.T1.organEdge };
  function shadeOrganEdges(material) {
    material.onBeforeCompile = (shader) => {
      shader.uniforms.uOrganEdge = organEdgeUniform;
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <common>',
        '#include <common>\nuniform float uOrganEdge;',
      ).replace(
        '#include <opaque_fragment>',
        `float organFresnel = pow(1.0 - clamp(dot(normalize(normal), normalize(vViewPosition)), 0.0, 1.0), 2.6);
outgoingLight += diffuseColor.rgb * organFresnel * uOrganEdge;
#include <opaque_fragment>`,
      );
    };
    material.customProgramCacheKey = () => 'organ-edge-separation-v1';
  }
  for (let i = 0; i < registry.length; i++) {
    const mesh = registry[i].mesh;
    const material = mesh.material;
    const baseColor = new THREE.Color(organColors[i % organColors.length]);
    organBaseColors.push(baseColor);
    mesh.castShadow = registry[i].id === 'skeleton' || registry[i].id === 'hands';
    mesh.receiveShadow = true;
    if (!Array.isArray(material) && material?.isMeshStandardMaterial) {
      material.color.copy(baseColor).multiplyScalar(0.48);
      material.roughness = organRoughness[i];
      material.metalness = organMetalness[i];
      if (registry[i].id !== 'skin') shadeOrganEdges(material);
    }
  }
  // A shared torso shell keeps the body readable while armor controls membrane → plating.
  const skinGeometry = new THREE.CapsuleGeometry(0.72, 0.82, 8, 18);
  const seamGeometry = new THREE.CapsuleGeometry(0.72, 0.82, 4, 9);
  const skinMaterial = new THREE.MeshPhysicalMaterial({
    color: 0x17232c,
    emissive: 0x020407,
    emissiveIntensity: 0.04,
    roughness: 0.7,
    metalness: 0.02,
    clearcoat: 0.02,
    clearcoatRoughness: 0.65,
    transmission: 0,
    thickness: 0.08,
    ior: 1.08,
    reflectivity: 0.12,
    sheen: 0.2,
    sheenColor: 0x6ee7b7,
    sheenRoughness: 0.5,
    transparent: true,
    opacity: 0.025,
    depthWrite: false,
    side: THREE.DoubleSide,
  });
  const seamMaterial = new THREE.MeshPhysicalMaterial({
    color: 0x6ee7b7,
    emissive: 0x07110e,
    emissiveIntensity: 0.18,
    roughness: 0.28,
    metalness: 0.68,
    transparent: true,
    opacity: 0,
    depthWrite: false,
    wireframe: true,
  });
  const shellArmorUniform = { value: 0 };
  const shellRimUniform = { value: TIERS.T1.shellRim };
  const shellRimColorUniform = { value: new THREE.Color(0x6ee7b7) };
  function shadeArmorShell(material) {
    material.onBeforeCompile = (shader) => {
      shader.uniforms.uShellArmor = shellArmorUniform;
      shader.uniforms.uShellRim = shellRimUniform;
      shader.uniforms.uShellRimColor = shellRimColorUniform;
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <common>',
        '#include <common>\nuniform float uShellArmor;\nuniform float uShellRim;\nuniform vec3 uShellRimColor;',
      ).replace(
        '#include <opaque_fragment>',
        `float shellFacing = clamp(dot(normalize(normal), normalize(vViewPosition)), 0.0, 1.0);
float shellFresnel = pow(1.0 - shellFacing, 2.25);
float shellFrontAlpha = mix(0.14, 0.58, uShellArmor);
float shellEdgeAlpha = mix(0.72, 1.0, uShellArmor);
diffuseColor.a *= mix(shellFrontAlpha, shellEdgeAlpha, shellFresnel);
outgoingLight += uShellRimColor * shellFresnel * uShellRim * (0.45 + uShellArmor * 0.55);
outgoingLight = min(outgoingLight, vec3(0.820));
#include <opaque_fragment>`,
      );
    };
    material.customProgramCacheKey = () => 'armor-shell-fresnel-v1';
  }
  function capMaterialBelowBloom(material, ceiling, cacheKey) {
    material.onBeforeCompile = (shader) => {
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <opaque_fragment>',
        `outgoingLight = min(outgoingLight, vec3(${ceiling.toFixed(3)}));\n#include <opaque_fragment>`,
      );
    };
    material.customProgramCacheKey = () => cacheKey;
  }
  shadeArmorShell(skinMaterial);
  capMaterialBelowBloom(seamMaterial, 0.74, 'seam-bloom-cap-074');
  const organSkinMaterial = registry[ORGAN_INDEX.skin].mesh.material;
  organSkinMaterial.transmission = 0;
  organSkinMaterial.forceSinglePass = true;
  skinMaterial.forceSinglePass = true;
  capMaterialBelowBloom(organSkinMaterial, 0.74, 'organ-skin-bloom-cap-074');
  const skinShell = new THREE.Mesh(skinGeometry, skinMaterial);
  const seamLattice = new THREE.Mesh(seamGeometry, seamMaterial);
  skinShell.name = 'armor-shell';
  seamLattice.name = 'armor-seams';
  skinShell.position.y = 0.08;
  seamLattice.position.y = 0.08;
  seamLattice.scale.setScalar(1.012);
  skinShell.renderOrder = 2;
  seamLattice.renderOrder = 3;
  const skinGroup = new THREE.Group();
  skinGroup.scale.set(1.08, 1, 0.68);
  skinGroup.add(skinShell, seamLattice);
  bodyRoot.add(skinGroup);

  // The brain: a faceted, bilobed thought-core deliberately OUTSIDE the body. Two instanced
  // lobes plus one shared lattice/orbit treatment keep the thesis legible for three draws.
  const brain = new THREE.Group();
  brain.name = 'external-model-brain';
  const brainMaterial = new THREE.MeshStandardMaterial({
    color: 0x26313f, emissive: 0x6ee7b7, emissiveIntensity: 1.28,
    roughness: 0.33, metalness: 0.22, flatShading: true,
  });
  const brainLatticeMaterial = new THREE.MeshBasicMaterial({
    color: 0xa7f3d0, transparent: true, opacity: TIERS.T1.brainLattice,
    wireframe: true, depthWrite: false, blending: THREE.AdditiveBlending,
    toneMapped: false,
  });
  const brainLobeGeometry = new THREE.IcosahedronGeometry(0.165, 2);
  const brainLatticeGeometry = new THREE.IcosahedronGeometry(0.177, 1);
  const brainLobes = new THREE.InstancedMesh(brainLobeGeometry, brainMaterial, 2);
  const brainLattice = new THREE.InstancedMesh(brainLatticeGeometry, brainLatticeMaterial, 2);
  const brainLobeMatrix = new THREE.Matrix4();
  const brainLobePosition = new THREE.Vector3();
  const brainLobeRotation = new THREE.Quaternion();
  const brainLobeScale = new THREE.Vector3(0.94, 1.08, 0.8);
  const brainLatticeScale = new THREE.Vector3(0.99, 1.13, 0.85);
  const brainAxis = new THREE.Vector3(0, 0, 1);
  for (let i = 0; i < 2; i++) {
    const side = i ? 1 : -1;
    brainLobePosition.set(side * 0.122, 0, 0);
    brainLobeRotation.setFromAxisAngle(brainAxis, side * 0.12);
    brainLobeMatrix.compose(brainLobePosition, brainLobeRotation, brainLobeScale);
    brainLobes.setMatrixAt(i, brainLobeMatrix);
    brainLobeMatrix.compose(brainLobePosition, brainLobeRotation, brainLatticeScale);
    brainLattice.setMatrixAt(i, brainLobeMatrix);
  }
  brainLobes.instanceMatrix.needsUpdate = true;
  brainLattice.instanceMatrix.needsUpdate = true;
  brainLobes.raycast = () => {};
  brainLattice.raycast = () => {};
  brainLattice.renderOrder = 22;
  const brainOrbit = new THREE.Mesh(
    new THREE.TorusGeometry(0.275, 0.006, 4, 40),
    brainLatticeMaterial,
  );
  brainOrbit.rotation.set(1.08, 0.24, 0);
  brainOrbit.raycast = () => {};
  brainOrbit.renderOrder = 22;
  brain.add(brainLobes, brainLattice, brainOrbit);
  brain.position.set(0, 1.5, 0);
  bodyRoot.add(brain);

  // Three detachable organs share one fading line buffer, rather than three mesh draws.
  const tetherIds = ['heart', 'hands', 'nervous'];
  const tetherEntries = [];
  const tetherSegmentsPerOrgan = 7;
  for (let i = 0; i < tetherIds.length; i++) {
    const entry = registry[ORGAN_INDEX[tetherIds[i]]];
    tetherEntries.push(entry);
    if (entry.tether) entry.tether.visible = false;
  }
  const tetherVertexCount = tetherEntries.length * tetherSegmentsPerOrgan * 2;
  const tetherPositions = new Float32Array(tetherVertexCount * 3);
  const tetherColors = new Float32Array(tetherVertexCount * 3);
  const tetherGeometry = new THREE.BufferGeometry();
  const tetherPositionAttribute = new THREE.BufferAttribute(tetherPositions, 3);
  const tetherColorAttribute = new THREE.BufferAttribute(tetherColors, 3);
  tetherPositionAttribute.setUsage(THREE.DynamicDrawUsage);
  tetherColorAttribute.setUsage(THREE.DynamicDrawUsage);
  tetherGeometry.setAttribute('position', tetherPositionAttribute);
  tetherGeometry.setAttribute('color', tetherColorAttribute);
  const tetherMaterial = new THREE.LineBasicMaterial({
    color: 0xffffff,
    vertexColors: true,
    transparent: true,
    opacity: 0,
    depthWrite: false,
    toneMapped: true,
  });
  const tetherLines = new THREE.LineSegments(tetherGeometry, tetherMaterial);
  tetherLines.name = 'body-tethers';
  tetherLines.frustumCulled = false;
  tetherLines.raycast = () => {};
  tetherLines.renderOrder = 4;
  bodyRoot.add(tetherLines);

  // Fixed population, one draw: life.js supplies the deterministic rate/target/phase.
  const pulseCount = 12;
  const pulseGeometry = new THREE.OctahedronGeometry(0.03, 0);
  const pulseMaterial = new THREE.MeshBasicMaterial({
    color: 0x6ee7b7,
    transparent: true,
    opacity: TIERS.T1.pulseOpacity,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    toneMapped: false,
  });
  const pulseMesh = new THREE.InstancedMesh(pulseGeometry, pulseMaterial, pulseCount);
  const pulseMatrix = new THREE.Matrix4();
  const pulsePosition = new THREE.Vector3();
  const pulseRotation = new THREE.Quaternion();
  const pulseScale = new THREE.Vector3();
  const pulseSnapshot = new Float32Array(pulseCount * 4);
  pulseMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  pulseMesh.name = 'neural-pulses';
  pulseMesh.frustumCulled = false;
  pulseMesh.raycast = () => {};
  pulseMesh.renderOrder = 23;
  pulseMatrix.makeScale(0, 0, 0);
  for (let i = 0; i < pulseCount; i++) pulseMesh.setMatrixAt(i, pulseMatrix);
  pulseMesh.instanceMatrix.needsUpdate = true;
  bodyRoot.add(pulseMesh);

  let tier = opts.tier && TIERS[opts.tier] ? opts.tier : 'T1';
  let size = {
    w: Math.max(1, canvas.clientWidth || 1),
    h: Math.max(1, canvas.clientHeight || 1),
    dpr: window.devicePixelRatio || 1,
  };
  function updateCameraProjection(w, h) {
    camera.aspect = w / Math.max(1, h);
    camera.fov = camera.aspect < 1
      ? Math.min(82, THREE.MathUtils.radToDeg(2 * Math.atan(CAMERA_BASE_TAN / camera.aspect)))
      : CAMERA_BASE_FOV;
    camera.updateProjectionMatrix();
  }
  updateCameraProjection(size.w, size.h);
  renderer.setPixelRatio(Math.min(size.dpr, TIERS[tier].dpr));
  renderer.setSize(size.w, size.h, false);
  let lastState = null;
  let lastT = 0;
  let contextLost = false;
  let controlsEnabledBeforeLoss = true;
  let disposed = false;
  let hovered = null;
  let dispatchedHover = null;
  let hoverDispatchPending = false;

  const pose = new Array(ORGANS.length * 3).fill(1);
  const scratch = new Array(ORGANS.length * 3).fill(1);
  const byHarness = data?.byHarness || Object.create(null);
  const harnessIds = [];
  const seenHarnesses = Object.create(null);
  for (const row of Array.isArray(data?.harnesses) ? data.harnesses : []) {
    if (!row?.id || seenHarnesses[row.id]) continue;
    seenHarnesses[row.id] = true;
    harnessIds.push(row.id);
  }
  for (const id of Object.keys(byHarness)) {
    if (seenHarnesses[id]) continue;
    seenHarnesses[id] = true;
    harnessIds.push(id);
  }
  const fallbackHarness = harnessIds[0];
  const targetPoses = Object.create(null);
  for (const harness of harnessIds) targetPoses[harness] = targetPose(data, harness);
  const emptyBodyplan = Object.freeze({ mass: 0.5, armor: 0.3, tether: 0 });
  function bodyOuterScale(bodyplan) {
    const mass = Math.min(1, Math.max(0, Number(bodyplan.mass) || 0));
    return 0.78 + mass * 0.34;
  }
  function brainHeightForSkinScale(skinScale) {
    return (BRAIN_BODY_TOP + BRAIN_CLEARANCE) * skinScale;
  }
  // Distance follows log(body scale), rather than body scale itself. That preserves a
  // visible whale→minnow difference while compressing the nearly 3× raw mass span into a
  // camera range where both extremes remain legible. Tether padding keeps octopi in frame.
  const cameraRadiusByHarness = Object.create(null);
  const cameraMinXByHarness = Object.create(null);
  const cameraMaxXByHarness = Object.create(null);
  const cameraMinYByHarness = Object.create(null);
  const cameraMaxYByHarness = Object.create(null);
  const framingBounds = new THREE.Box3();
  for (const harness of harnessIds) {
    const bodyplan = byHarness[harness]?.bodyplan || emptyBodyplan;
    const harnessPose = targetPoses[harness];
    const poseScale = harnessPose?.[ORGAN_INDEX.skin * 3] || 1;
    const effectiveScale = Math.max(0.2, poseScale * bodyOuterScale(bodyplan));
    const tether = Math.min(1, Math.max(0, Number(bodyplan.tether) || 0));
    cameraRadiusByHarness[harness] = Math.min(CAMERA_MAX_RADIUS, Math.max(
      CAMERA_MIN_RADIUS,
      CAMERA_NOMINAL_RADIUS + CAMERA_LOG_GAIN * Math.log(effectiveScale) + CAMERA_TETHER_PADDING * tether,
    ));

    // Centre each data-driven silhouette as well as dollying it. This is computed once,
    // outside render(), from the actual shared anatomy rather than a harness-name table.
    bodyRoot.scale.setScalar(bodyOuterScale(bodyplan));
    for (let i = 0; i < registry.length; i++) {
      const entry = registry[i];
      entry.mesh.scale.setScalar(harnessPose[i * 3]);
      const offset = tether * 0.62;
      entry.mesh.position.set(
        entry.basePos[0] + entry.explodeDir[0] * offset,
        entry.basePos[1] + entry.explodeDir[1] * offset,
        entry.basePos[2] + entry.explodeDir[2] * offset,
      );
    }
    brain.position.y = brainHeightForSkinScale(poseScale);
    bodyRoot.updateMatrixWorld(true);
    framingBounds.setFromObject(bodyRoot, true);
    cameraMinXByHarness[harness] = framingBounds.min.x;
    cameraMaxXByHarness[harness] = framingBounds.max.x;
    cameraMinYByHarness[harness] = framingBounds.min.y;
    cameraMaxYByHarness[harness] = framingBounds.max.y;
  }
  bodyRoot.scale.setScalar(1);
  brain.position.set(0, 1.5, 0);
  for (let i = 0; i < registry.length; i++) {
    registry[i].mesh.scale.setScalar(1);
    registry[i].mesh.position.set(...registry[i].basePos);
  }
  bodyRoot.updateMatrixWorld(true);
  const voidColor = new THREE.Color(0x0a0a0f);
  const highlightColor = new THREE.Color(0xf4f7ff);
  const harnessVisuals = Object.create(null);
  for (const harness of harnessIds) {
    const accent = new THREE.Color(byHarness[harness]?.color || 0x6ee7b7);
    harnessVisuals[harness] = {
      accent,
      shell: accent.clone().lerp(voidColor, 0.82),
      seam: accent.clone().lerp(highlightColor, 0.16),
      tether: accent.clone().lerp(voidColor, 0.28),
      brainCore: accent.clone().lerp(voidColor, 0.68),
      organEmissive: organBaseColors.map((base) => base.clone().lerp(accent, 0.3).lerp(highlightColor, 0.035)),
    };
  }
  const ghost = createGhost(THREE);
  const ghostRoot = new THREE.Group();
  ghostRoot.name = 'compare-ghost-root';
  ghost.group.visible = true;
  ghostRoot.add(ghost.group);
  scene.add(ghostRoot);
  for (let i = 0; i < ghost.registry.length; i++) {
    const entry = ghost.registry[i];
    entry.mesh.material.depthTest = false;
  }
  const ghostDiffFlags = Object.create(null);
  for (let a = 0; a < harnessIds.length; a++) {
    const harnessA = harnessIds[a];
    const byPartner = Object.create(null);
    ghostDiffFlags[harnessA] = byPartner;
    for (let b = 0; b < harnessIds.length; b++) {
      const harnessB = harnessIds[b];
      const differences = diffOrgans(data, harnessA, harnessB);
      const flags = new Uint8Array(ORGANS.length);
      for (let i = 0; i < ORGANS.length; i++) flags[i] = differences[ORGANS[i]]?.differs ? 1 : 0;
      byPartner[harnessB] = flags;
    }
  }
  let ghostMaterialHarness = '';
  let materialHarness = '';
  const labels = ORGANS.map((id) => ({ id, x: 0, y: 0, visible: false }));
  const _v = new THREE.Vector3();                       // preallocated: zero-allocation loop
  const authoredSpherical = new THREE.Spherical();
  const cameraOffset = new THREE.Vector3();
  const cameraTargetFrom = new THREE.Vector3();
  const cameraTargetTo = new THREE.Vector3();
  const cameraFrameTarget = new THREE.Vector3();
  let framedHarness = '';
  let cameraUserOwned = false;
  let cameraDollyActive = false;
  let cameraOpening = false;
  let cameraDollyAt = 0;
  let cameraDollyFrom = 4.2;
  let cameraDollyTo = CAMERA_NOMINAL_RADIUS;
  let cameraPointerId = -1;
  let cameraDragStartX = 0;
  let cameraDragStartY = 0;
  const ray = new THREE.Raycaster();
  const ndc = new THREE.Vector2();
  const rayHits = [];
  const hoverDetail = { id: null };
  const hoverEvent = new CustomEvent('organhover', { detail: hoverDetail });
  const pulseObjects = [];
  const coronaObjects = [];
  bodyRoot.traverse((object) => {
    const meta = object.userData || emptyBodyplan;
    const tag = `${object.name || ''} ${meta.role || ''} ${meta.kind || ''} ${meta.presentation || ''}`.toLowerCase();
    if (meta.pulse === true || tag.includes('pulse')) pulseObjects.push(object);
    if (meta.corona === true || tag.includes('corona')) coronaObjects.push(object);
  });
  let composer = null;
  let bloomPass = null;
  let outputPass = null;
  let composerResizeTimer = 0;

  function disposeComposer() {
    if (!composer) return;
    bloomPass.dispose();
    outputPass.dispose();
    composer.dispose();
    composer = null;
    bloomPass = null;
    outputPass = null;
  }

  function abandonLostComposer() {
    // A lost context already reclaimed these GPU objects; disposing them through the
    // restored context would issue invalid cross-context deletes.
    composer = null;
    bloomPass = null;
    outputPass = null;
  }

  function buildComposer() {
    disposeComposer();
    composer = new EffectComposer(renderer); // Composer and bloom targets are HalfFloatType.
    const renderPass = new RenderPass(scene, camera);
    const settings = TIERS[tier];
    bloomPass = new UnrealBloomPass(
      new THREE.Vector2(size.w, size.h),
      settings.bloomStrength,
      settings.bloomRadius,
      settings.bloomThreshold,
    );
    outputPass = new OutputPass();
    composer.addPass(renderPass);
    composer.addPass(bloomPass);
    composer.addPass(outputPass);             // Color transform is load-bearing and LAST.
    bloomPass.enabled = TIERS[tier].bloom > 0;
    resizeBloomTargets(renderer.getPixelRatio());
  }

  function resizeBloomTargets(pixelRatio) {
    // UnrealBloomPass creates its bright target at half the size passed to setSize().
    const bloomInputScale = TIERS[tier].bloom * 2;
    bloomPass.setSize(
      Math.max(1, Math.round(size.w * pixelRatio * bloomInputScale)),
      Math.max(1, Math.round(size.h * pixelRatio * bloomInputScale)),
    );
  }

  function applyComposerSize() {
    composerResizeTimer = 0;
    if (!composer) return;
    const pixelRatio = Math.min(size.dpr, TIERS[tier].dpr);
    // Pinned EffectComposer r170 exposes this scalar; setPixelRatio() itself calls
    // setSize(), so using both public methods would reallocate the entire chain twice.
    composer._pixelRatio = pixelRatio;
    composer.setSize(size.w, size.h);
    resizeBloomTargets(pixelRatio);
  }

  function scheduleComposerResize() {
    if (contextLost || disposed) return;
    if (composerResizeTimer) clearTimeout(composerResizeTimer);
    composerResizeTimer = setTimeout(applyComposerSize, 120);
  }

  function setObjectsVisible(objects, visible) {
    for (let i = 0; i < objects.length; i++) objects[i].visible = visible;
  }

  function applyTierPresentation() {
    const settings = TIERS[tier];
    renderer.shadowMap.enabled = settings.shadows;
    hemi.intensity = settings.hemi;
    key.intensity = settings.key;
    fill.intensity = settings.fill;
    rim.intensity = settings.rim;
    bounce.intensity = settings.bounce;
    coreLight.intensity = settings.core;
    shellRimUniform.value = settings.shellRim;
    organEdgeUniform.value = settings.organEdge;
    pulseMaterial.opacity = settings.pulseOpacity;
    brainLatticeMaterial.opacity = settings.brainLattice;
    for (let i = 0; i < coronaObjects.length; i++) {
      const material = coronaObjects[i].material;
      if (material?.opacity !== undefined) material.opacity = settings.coronaOpacity;
    }
    if (bloomPass) {
      bloomPass.enabled = settings.bloom > 0;
      bloomPass.strength = settings.bloomStrength;
      bloomPass.radius = settings.bloomRadius;
      bloomPass.threshold = settings.bloomThreshold;
    }
    setObjectsVisible(pulseObjects, settings.pulses);
    setObjectsVisible(coronaObjects, settings.coronas);
    document.documentElement.dataset.tier = tier;
  }

  function warmPresentationShaders() {
    // Hidden tier features still need their programs ready before the first harness switch.
    setObjectsVisible(pulseObjects, true);
    setObjectsVisible(coronaObjects, true);
    renderer.compile(scene, camera);
    applyTierPresentation();
  }

  buildComposer();
  warmPresentationShaders();

  function poseFor(state, t) {
    const target = targetPoses[state.harness] || targetPoses[fallbackHarness];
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

  function cameraRadiusForState(state) {
    const primary = cameraRadiusByHarness[state.harness]
      || cameraRadiusByHarness[fallbackHarness]
      || CAMERA_NOMINAL_RADIUS;
    const partner = state.vs ? cameraRadiusByHarness[state.vs] : 0;
    return Math.max(primary, partner || 0);
  }

  function setCameraTargetForState(state, target) {
    const harness = cameraMinYByHarness[state.harness] === undefined ? fallbackHarness : state.harness;
    let minX = cameraMinXByHarness[harness];
    let maxX = cameraMaxXByHarness[harness];
    let minY = cameraMinYByHarness[harness];
    let maxY = cameraMaxYByHarness[harness];
    if (state.vs && cameraMinYByHarness[state.vs] !== undefined) {
      minX = Math.min(minX, cameraMinXByHarness[state.vs]);
      maxX = Math.max(maxX, cameraMaxXByHarness[state.vs]);
      minY = Math.min(minY, cameraMinYByHarness[state.vs]);
      maxY = Math.max(maxY, cameraMaxYByHarness[state.vs]);
    }
    target.set(
      Number.isFinite(minX + maxX) ? (minX + maxX) * 0.5 : 0,
      Number.isFinite(minY + maxY) ? (minY + maxY) * 0.5 : 0.15,
      0,
    );
  }

  function setCameraFrame(radius, target) {
    const clamped = Math.min(controls.maxDistance, Math.max(controls.minDistance, radius));
    cameraOffset.copy(camera.position).sub(controls.target);
    if (cameraOffset.lengthSq() < 1e-8) cameraOffset.set(0, 0, 1);
    cameraOffset.setLength(clamped);
    controls.target.copy(target);
    camera.position.copy(controls.target).add(cameraOffset);
  }

  function updateAutomaticFraming(state, t) {
    const targetRadius = cameraRadiusForState(state);
    const assembling = state.sequence?.name === 'assemble';
    const harnessChanged = state.harness !== framedHarness;

    if (harnessChanged) {
      framedHarness = state.harness;
      cameraUserOwned = false;
      cameraDollyActive = false;
      cameraOpening = false;
      cameraDollyFrom = camera.position.distanceTo(controls.target);
      cameraDollyTo = targetRadius;
      cameraTargetFrom.copy(controls.target);
      setCameraTargetForState(state, cameraTargetTo);
      if (!state.camera) {
        if (assembling && !state.reducedMotion) {
          cameraOpening = true;
        } else if (state.morph && Number.isFinite(state.morph.at) && !state.reducedMotion) {
          cameraDollyAt = state.morph.at;
          cameraDollyActive = true;
        } else {
          setCameraFrame(cameraDollyTo, cameraTargetTo);
        }
      }
    }

    if (state.camera) {
      cameraDollyActive = false;
      cameraOpening = false;
      return;
    }

    if (assembling && !state.reducedMotion) {
      if (!cameraOpening && !cameraUserOwned) {
        cameraOpening = true;
        cameraDollyFrom = camera.position.distanceTo(controls.target);
        cameraDollyTo = targetRadius;
        cameraTargetFrom.copy(controls.target);
        setCameraTargetForState(state, cameraTargetTo);
      }
      if (!cameraUserOwned) {
        const u = Math.min(1, Math.max(0, Number(state.sequence.u) || 0));
        const e = easeInOut(u);
        cameraFrameTarget.lerpVectors(cameraTargetFrom, cameraTargetTo, e);
        setCameraFrame(cameraDollyFrom + (cameraDollyTo - cameraDollyFrom) * e, cameraFrameTarget);
      }
      return;
    }

    if (cameraOpening) {
      cameraOpening = false;
      if (!cameraUserOwned) setCameraFrame(cameraDollyTo, cameraTargetTo);
    }
    if (!cameraDollyActive || cameraUserOwned) return;
    const u = Math.min(1, Math.max(0, (t - cameraDollyAt) / MORPH_SECONDS));
    const e = easeInOut(u);
    cameraFrameTarget.lerpVectors(cameraTargetFrom, cameraTargetTo, e);
    setCameraFrame(cameraDollyFrom + (cameraDollyTo - cameraDollyFrom) * e, cameraFrameTarget);
    if (u >= 1) cameraDollyActive = false;
  }

  function updateBodyMaterials(state, bodyplan) {
    const armor = Math.min(1, Math.max(0, Number(bodyplan.armor) || 0));
    const plated = armor * armor * (3 - 2 * armor);
    shellArmorUniform.value = plated;
    skinMaterial.opacity = 0.025 + plated * 0.95;
    skinMaterial.roughness = 0.72 - plated * 0.47;
    skinMaterial.metalness = 0.02 + plated * 0.58;
    skinMaterial.clearcoat = 0.03 + plated * 0.74;
    skinMaterial.clearcoatRoughness = 0.68 - plated * 0.48;
    skinMaterial.ior = 1.08 + plated * 0.72;
    skinMaterial.reflectivity = 0.12 + plated * 0.74;
    skinMaterial.sheen = 0.18 + plated * 0.42;
    skinMaterial.emissiveIntensity = 0.018 + plated * 0.052;
    seamMaterial.opacity = plated * 0.64;
    seamMaterial.emissiveIntensity = 0.1 + plated * 0.22;
    seamLattice.visible = plated > 0.002;
    bodyRoot.scale.setScalar(bodyOuterScale(bodyplan));
    registry[ORGAN_INDEX.skin].mesh.userData.armor = armor;

    const tether = Math.min(1, Math.max(0, Number(bodyplan.tether) || 0));
    tetherLines.visible = tether > 0.002;
    tetherMaterial.opacity = tether * (0.4 + tether * 0.42);

    if (materialHarness === state.harness) return;
    materialHarness = state.harness;
    const visual = harnessVisuals[state.harness] || harnessVisuals[fallbackHarness];
    skinMaterial.color.copy(visual.shell);
    skinMaterial.emissive.copy(visual.shell);
    skinMaterial.sheenColor.copy(visual.seam);
    seamMaterial.color.copy(visual.seam);
    seamMaterial.emissive.copy(visual.seam).multiplyScalar(0.24);
    shellRimColorUniform.value.copy(visual.seam);
    brainMaterial.color.copy(visual.brainCore);
    brainMaterial.emissive.copy(visual.accent);
    brainLatticeMaterial.color.copy(visual.seam);
    coreLight.color.copy(visual.accent).lerp(highlightColor, 0.14);
    pulseMaterial.color.copy(visual.accent).multiplyScalar(1.25);
    let colorAt = 0;
    for (let i = 0; i < tetherEntries.length; i++) {
      for (let j = 0; j < tetherSegmentsPerOrgan; j++) {
        const u0 = j / tetherSegmentsPerOrgan;
        const u1 = (j + 1) / tetherSegmentsPerOrgan;
        const intensity0 = 0.05 + u0 * 0.58;
        const intensity1 = 0.05 + u1 * 0.58;
        tetherColors[colorAt++] = visual.tether.r * intensity0;
        tetherColors[colorAt++] = visual.tether.g * intensity0;
        tetherColors[colorAt++] = visual.tether.b * intensity0;
        tetherColors[colorAt++] = visual.tether.r * intensity1;
        tetherColors[colorAt++] = visual.tether.g * intensity1;
        tetherColors[colorAt++] = visual.tether.b * intensity1;
      }
    }
    tetherColorAttribute.needsUpdate = true;
    for (let i = 0; i < registry.length; i++) {
      const material = registry[i].mesh.material;
      if (Array.isArray(material)) {
        for (let j = 0; j < material.length; j++) {
          if (material[j].emissive) material[j].emissive.copy(visual.organEmissive[i]);
        }
      } else if (material?.emissive) {
        material.emissive.copy(visual.organEmissive[i]);
      }
    }
  }

  function updateTethers(bodyplan, explode) {
    if (!tetherLines.visible) return;
    const tether = Math.min(1, Math.max(0, Number(bodyplan.tether) || 0));
    const bow = 0.045 + tether * 0.11 + explode * 0.025;
    let at = 0;
    for (let i = 0; i < tetherEntries.length; i++) {
      const entry = tetherEntries[i];
      const x0 = entry.basePos[0];
      const y0 = entry.basePos[1];
      const z0 = entry.basePos[2];
      const dx = entry.mesh.position.x - x0;
      const dy = entry.mesh.position.y - y0;
      const dz = entry.mesh.position.z - z0;
      for (let j = 0; j < tetherSegmentsPerOrgan; j++) {
        const u0 = j / tetherSegmentsPerOrgan;
        const u1 = (j + 1) / tetherSegmentsPerOrgan;
        const bend0 = Math.sin(Math.PI * u0) * bow;
        const bend1 = Math.sin(Math.PI * u1) * bow;
        tetherPositions[at++] = x0 + dx * u0 + bend0 * (i === 1 ? 0.35 : (i ? -1 : 1));
        tetherPositions[at++] = y0 + dy * u0 + bend0 * (i === 1 ? 1 : -0.2);
        tetherPositions[at++] = z0 + dz * u0 + bend0 * (i === 2 ? 0.4 : -0.25);
        tetherPositions[at++] = x0 + dx * u1 + bend1 * (i === 1 ? 0.35 : (i ? -1 : 1));
        tetherPositions[at++] = y0 + dy * u1 + bend1 * (i === 1 ? 1 : -0.2);
        tetherPositions[at++] = z0 + dz * u1 + bend1 * (i === 2 ? 0.4 : -0.25);
      }
    }
    tetherPositionAttribute.needsUpdate = true;
  }

  function updatePulses(motionPose) {
    const targetIndex = Number.isInteger(motionPose.neuralPulseTarget)
      ? Math.min(registry.length - 1, Math.max(0, motionPose.neuralPulseTarget))
      : ORGAN_INDEX.nervous;
    const target = registry[targetIndex].mesh.position;
    const nervous = registry[ORGAN_INDEX.nervous].mesh.position;
    const phase = Number.isFinite(motionPose.neuralPulsePosition) ? motionPose.neuralPulsePosition : 0;
    const strength = Number.isFinite(motionPose.neuralPulseStrength) ? motionPose.neuralPulseStrength : 0;
    const startX = brain.position.x;
    const startY = brain.position.y - 0.18;
    const startZ = brain.position.z;
    const controlX = nervous.x * 0.72 + target.x * 0.12;
    const controlY = nervous.y * 0.72 + 0.45;
    const controlZ = nervous.z * 0.72 + target.z * 0.12 + 0.12;
    for (let i = 0; i < pulseCount; i++) {
      const u = phase - i * 0.036;
      const stateAt = i * 4;
      if (u < 0 || u > 1 || strength <= 0) {
        pulseScale.setScalar(0);
        pulsePosition.set(startX, startY, startZ);
        pulseSnapshot[stateAt] = startX;
        pulseSnapshot[stateAt + 1] = startY;
        pulseSnapshot[stateAt + 2] = startZ;
        pulseSnapshot[stateAt + 3] = 0;
      } else {
        const eased = u * u * (3 - 2 * u);
        const inverse = 1 - eased;
        const a = inverse * inverse;
        const b = 2 * inverse * eased;
        const c = eased * eased;
        const x = a * startX + b * controlX + c * target.x;
        const y = a * startY + b * controlY + c * target.y;
        const z = a * startZ + b * controlZ + c * target.z;
        const trail = 1 - i / pulseCount;
        const scale = strength * trail * (0.58 + Math.sin(Math.PI * u) * 0.42);
        pulsePosition.set(x, y, z);
        pulseScale.setScalar(scale);
        pulseSnapshot[stateAt] = x;
        pulseSnapshot[stateAt + 1] = y;
        pulseSnapshot[stateAt + 2] = z;
        pulseSnapshot[stateAt + 3] = scale;
      }
      pulseMatrix.compose(pulsePosition, pulseRotation, pulseScale);
      pulseMesh.setMatrixAt(i, pulseMatrix);
    }
    pulseMesh.instanceMatrix.needsUpdate = true;
  }

  function updateGhost(state, t, explode) {
    const partner = state.vs;
    const visible = !!targetPoses[partner] && partner !== state.harness;
    ghostRoot.visible = visible;
    if (!visible) return;

    const ghostPose = targetPoses[partner];
    const bodyplan = byHarness[partner]?.bodyplan || emptyBodyplan;
    const tether = Math.min(1, Math.max(0, Number(bodyplan.tether) || 0));
    const offset = tether * 0.62 + explode * 1.1;
    const flags = ghostDiffFlags[state.harness]?.[partner];
    ghostRoot.scale.setScalar(bodyOuterScale(bodyplan));

    if (ghostMaterialHarness !== partner) {
      ghostMaterialHarness = partner;
      const visual = harnessVisuals[partner] || harnessVisuals[fallbackHarness];
      for (let i = 0; i < ghost.registry.length; i++) {
        const material = ghost.registry[i].mesh.material;
        material.color.copy(visual.accent);
        if (material.emissive) material.emissive.copy(visual.accent);
      }
    }
    for (let i = 0; i < ghost.registry.length; i++) {
      const entry = ghost.registry[i];
      const differs = !!flags?.[i];
      const pulse = differs && !state.reducedMotion
        ? 0.88 + Math.sin(t * 4.8 + i * 0.37) * 0.12
        : (differs ? 1 : 0.4);
      entry.mesh.scale.setScalar(ghostPose[i * 3]);
      entry.mesh.position.set(
        entry.basePos[0] + entry.explodeDir[0] * offset,
        entry.basePos[1] + entry.explodeDir[1] * offset,
        entry.basePos[2] + entry.explodeDir[2] * offset,
      );
      entry.mesh.userData.differs = differs;
      entry.mesh.material.opacity = 0.72 * pulse;
      entry.mesh.material.emissiveIntensity = differs ? 0.42 : 0.08;
    }
  }

  function setOrganEmissive(mesh, intensity) {
    const material = mesh.material;
    if (Array.isArray(material)) {
      for (let i = 0; i < material.length; i++) {
        if (material[i].emissiveIntensity !== undefined) material[i].emissiveIntensity = intensity;
      }
    } else if (material?.emissiveIntensity !== undefined) {
      material.emissiveIntensity = intensity;
    }
  }

  function queueHover(id) {
    if (id === hovered) return;
    hovered = id;
    hoverDispatchPending = true;
    canvas.style.cursor = id ? 'pointer' : '';
  }

  function flushHover() {
    if (!hoverDispatchPending) return;
    hoverDispatchPending = false;
    if (hovered === dispatchedHover) return;
    dispatchedHover = hovered;
    hoverDetail.id = hovered;
    api.dispatchEvent(hoverEvent);
  }

  function organIdForObject(object) {
    let current = object;
    while (current && current !== group) {
      if (current.userData?.organ) return current.userData.organ;
      current = current.parent;
    }
    return null;
  }

  function applyAuthoredCamera(authored) {
    if (!authored) return;
    const target = authored.target;
    controls.target.set(target?.[0] || 0, target?.[1] || 0, target?.[2] || 0);
    authoredSpherical.set(
      Math.min(controls.maxDistance, Math.max(controls.minDistance, authored.r)),
      Math.min(controls.maxPolarAngle, Math.max(controls.minPolarAngle, authored.phi)),
      authored.theta,
    );
    camera.position.setFromSpherical(authoredSpherical).add(controls.target);
  }

  function claimCameraForUser() {
    cameraUserOwned = true;
    cameraDollyActive = false;
    cameraOpening = false;
  }

  function onCameraPointerDown(event) {
    if (cameraPointerId !== -1) return;
    cameraPointerId = event.pointerId;
    cameraDragStartX = event.clientX;
    cameraDragStartY = event.clientY;
  }

  function onCameraPointerMove(event) {
    if (event.pointerId !== cameraPointerId || cameraUserOwned) return;
    const dx = event.clientX - cameraDragStartX;
    const dy = event.clientY - cameraDragStartY;
    if (dx * dx + dy * dy >= CAMERA_DRAG_THRESHOLD_SQ) claimCameraForUser();
  }

  function onCameraPointerEnd(event) {
    if (event.pointerId === cameraPointerId) cameraPointerId = -1;
  }

  function onCameraWheel() {
    claimCameraForUser();
  }

  function onPointerLeave() {
    queueHover(null);
  }

  function onContextLost(event) {
    event.preventDefault();
    if (!contextLost) controlsEnabledBeforeLoss = controls.enabled;
    contextLost = true;
    controls.enabled = false;
    if (composerResizeTimer) clearTimeout(composerResizeTimer);
    composerResizeTimer = 0;
    abandonLostComposer();
  }

  function onContextRestored() {
    if (disposed) return;
    contextLost = false;
    controls.enabled = controlsEnabledBeforeLoss;
    const pixelRatio = Math.min(size.dpr, TIERS[tier].dpr);
    if (renderer.getPixelRatio() !== pixelRatio) renderer.setPixelRatio(pixelRatio);
    renderer.setSize(size.w, size.h, false);
    buildComposer();
    warmPresentationShaders();
    if (lastState) api.render(lastState, lastT);
  }
  canvas.addEventListener('pointerdown', onCameraPointerDown);
  canvas.addEventListener('pointermove', onCameraPointerMove);
  canvas.addEventListener('pointerup', onCameraPointerEnd);
  canvas.addEventListener('pointercancel', onCameraPointerEnd);
  canvas.addEventListener('wheel', onCameraWheel, { passive: true });
  canvas.addEventListener('pointerleave', onPointerLeave);
  canvas.addEventListener('webglcontextlost', onContextLost, false);
  canvas.addEventListener('webglcontextrestored', onContextRestored, false);

  api.render = function render(state, t) {
    if (!state || typeof t !== 'number') throw new TypeError('render(state, t) requires both');
    if (disposed) return;
    lastState = state;
    lastT = t;
    const p = poseFor(state, t);
    for (let i = 0; i < pose.length; i++) pose[i] = p[i];

    const seq = state.sequence ? seqLife(state.sequence.name, state.sequence.u, state, data) : null;
    const bodyplan = byHarness[state.harness]?.bodyplan || emptyBodyplan;
    const armor = Math.min(1, Math.max(0, Number(bodyplan.armor) || 0));
    const settings = TIERS[tier];
    const comparing = !!state.vs && state.vs !== state.harness && !!targetPoses[state.vs];
    // Compare already adds a complete wire ghost plus the diff outlines. Keeping that view
    // bloom-free preserves line precision and holds the worst-case composed frame under 60
    // calls; the tier's bloom setting is restored deterministically on the next solo frame.
    if (bloomPass) bloomPass.enabled = settings.bloom > 0 && !comparing;
    updateBodyMaterials(state, bodyplan);
    const explode = Math.min(2, (state.explode || 0) + (seq ? seq.explodeBias : 0));

    for (let i = 0; i < registry.length; i++) {
      const r = registry[i];
      const s = pose[i * 3];
      r.mesh.scale.setScalar(s);
      const off = (bodyplan.tether || 0) * 0.62 + explode * 1.1;
      r.mesh.position.set(
        r.basePos[0] + r.explodeDir[0] * off,
        r.basePos[1] + r.explodeDir[1] * off,
        r.basePos[2] + r.explodeDir[2] * off,
      );
      const emphasis = r.id === hovered ? 0.75 : r.id === state.organ ? 0.35 : 0;
      const intensity = r.id === 'skin'
        ? 0.08 + armor * 0.16 + emphasis * 0.08
        : pose[i * 3 + 1] * settings.organGlow + emphasis;
      setOrganEmissive(r.mesh, intensity);
    }
    // The anatomical skin is a depth cue, not a second opaque shell. Its synchronous armor
    // hook resets opacity above, so this multiplication is idempotent on every frame.
    organSkinMaterial.opacity *= 0.28 + armor * 0.04;
    seamMaterial.opacity *= 0.78;
    // The exposed model belongs just above the current torso, not at a fixed world gap.
    // Reading the interpolated skin scale also makes this offset morph with the body.
    brain.position.y = brainHeightForSkinScale(pose[ORGAN_INDEX.skin * 3]);
    brain.rotation.y = state.reducedMotion ? 0.12 : 0.12 + Math.sin(t * 0.22) * 0.12;
    brain.rotation.z = state.reducedMotion ? 0 : Math.sin(t * 0.32) * 0.055;
    brainOrbit.rotation.z = state.reducedMotion ? 0 : t * 0.26;
    registry[ORGAN_INDEX.skin].parts.armor.visible = false;
    updateTethers(bodyplan, explode);
    updatePulses(p);
    updateGhost(state, t, explode);
    brainMaterial.emissiveIntensity = settings.brainGlow + (seq ? seq.brainIgnition * 0.72 : 0);
    brainLatticeMaterial.opacity = settings.brainLattice * (
      state.reducedMotion ? 1 : 0.94 + Math.sin(t * 1.4) * 0.06
    );

    controls.enableDamping = !state.reducedMotion;
    updateAutomaticFraming(state, t);
    applyAuthoredCamera(state.camera);
    controls.update();
    camera.updateMatrixWorld();
    scene.updateMatrixWorld();
    updateLabels();
    if (!contextLost) composer.render(0); // Explicit delta keeps the private wall clock unused.
    flushHover();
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
      pulses: Array.from({ length: pulseCount }, (_, i) => ({
        pos: [r4(pulseSnapshot[i * 4]), r4(pulseSnapshot[i * 4 + 1]), r4(pulseSnapshot[i * 4 + 2])],
        scale: r4(pulseSnapshot[i * 4 + 3]),
      })),
      camera: s && s.camera ? { ...s.camera } : null,
    };
  };

  api.getLabelPositions = () => labels;

  api.resize = function (w, h, dpr) {
    size = { w, h, dpr };
    updateCameraProjection(w, h);
    if (contextLost || disposed) return;
    const pixelRatio = Math.min(dpr, TIERS[tier].dpr);
    if (renderer.getPixelRatio() !== pixelRatio) renderer.setPixelRatio(pixelRatio);
    renderer.setSize(w, h, false);   // `false` is LOAD-BEARING: CSS owns layout size
    scheduleComposerResize();
  };

  api.setTier = function (next) {
    if (!TIERS[next] || disposed) return;
    tier = next;
    applyTierPresentation();
    if (contextLost) return;
    const pixelRatio = Math.min(size.dpr, TIERS[tier].dpr);
    if (renderer.getPixelRatio() !== pixelRatio) renderer.setPixelRatio(pixelRatio);
    scheduleComposerResize();
  };

  api.pick = function (clientX, clientY, rect, select) {
    if (!rect || rect.width <= 0 || rect.height <= 0) {
      if (!select) queueHover(null);
      return null;
    }
    ndc.x = ((clientX - rect.left) / rect.width) * 2 - 1;
    ndc.y = -((clientY - rect.top) / rect.height) * 2 + 1;
    ray.setFromCamera(ndc, camera);
    rayHits.length = 0;
    ray.intersectObjects(group.children, true, rayHits);
    const id = rayHits.length ? organIdForObject(rayHits[0].object) : null;
    if (select) { if (id) api.dispatchEvent(new CustomEvent('organselect', { detail: { id } })); return id; }
    queueHover(id);
    return id;
  };

  api.dispose = function () {
    if (disposed) return;
    disposed = true;
    canvas.removeEventListener('pointerdown', onCameraPointerDown);
    canvas.removeEventListener('pointermove', onCameraPointerMove);
    canvas.removeEventListener('pointerup', onCameraPointerEnd);
    canvas.removeEventListener('pointercancel', onCameraPointerEnd);
    canvas.removeEventListener('wheel', onCameraWheel);
    canvas.removeEventListener('pointerleave', onPointerLeave);
    canvas.removeEventListener('webglcontextlost', onContextLost, false);
    canvas.removeEventListener('webglcontextrestored', onContextRestored, false);
    canvas.style.cursor = '';
    if (composerResizeTimer) clearTimeout(composerResizeTimer);
    composerResizeTimer = 0;
    disposeComposer();
    controls.dispose();
    canvas.style.touchAction = previousTouchAction;
    canvas.style.userSelect = previousUserSelect;
    canvas.style.webkitUserSelect = previousWebkitUserSelect;
    scene.traverse((o) => {
      if (o.geometry) o.geometry.dispose();
      if (Array.isArray(o.material)) {
        for (let i = 0; i < o.material.length; i++) o.material[i].dispose();
      } else if (o.material) {
        o.material.dispose();
      }
    });
    renderer.dispose();
    renderer.forceContextLoss();
    scene.clear();
  };

  queueMicrotask(() => api.dispatchEvent(new CustomEvent('ready')));
  return api;
}
