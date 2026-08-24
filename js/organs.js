/**
 * organs.js — OWNER: cod-C.  (Phase-0 walking-skeleton stub: replace the BODIES, never the
 * exported SIGNATURES. Signature changes go through the orchestrator.)
 *
 * Responsibility: the 13 procedural organ meshes, the parts registry, and the per-harness
 * target pose (grades + metrics + bodyplan layers). No state, no clocks, no randomness —
 * everything here is a pure function of (data, harness) or a one-time mesh build.
 *
 * POSE LAYOUT (contract, shared with life.js and scene.js):
 *   a flat number[] of length ORGANS.length * 3, laid out per organ in ORGANS order:
 *     [i*3 + 0] = scale     (1 = nominal)
 *     [i*3 + 1] = emissive  (0..1)
 *     [i*3 + 2] = corona    (0..1; exceptional-grade particle halo strength)
 *   Positions are NOT in the pose: they are derived in scene.js from
 *   registry[i].basePos + explodeDir * (bodyplan.tether + state.explode).
 */
import { ORGANS } from './scene.js';

/**
 * Anatomical layout, front view, in scene units. Long explode vectors on heart, hands and
 * nervous make high-tether bodies read as plugin-organ octopi; the other organs stay nearer
 * the core. `anchor` is local to the organ and feeds the DOM label projection.
 */
export const LAYOUT = {
  skeleton:     { pos: [0, 0.08, -0.18], dir: [0, -0.25, -0.3], anchor: [0, 0.78, 0] },
  heart:        { pos: [-0.06, 0.46, 0.24], dir: [0.72, 0.18, 1.15], anchor: [0.18, 0.16, 0] },
  lungs:        { pos: [0, 0.52, 0.1], dir: [-0.45, 0.28, 0.65], anchor: [-0.34, 0.2, 0] },
  liver:        { pos: [0.29, 0.03, 0.19], dir: [0.95, -0.05, 0.55], anchor: [0.25, 0.05, 0] },
  hands:        { pos: [0, 0.12, 0.04], dir: [0, -0.18, 1.45], anchor: [0.6, 0.08, 0] },
  digestive:    { pos: [0, -0.29, 0.22], dir: [0, -0.82, 0.75], anchor: [0.22, -0.05, 0] },
  nervous:      { pos: [0, 0.08, 0.02], dir: [-0.78, 0.2, 1.2], anchor: [-0.22, 0.72, 0] },
  immune:       { pos: [0, 0.35, 0.26], dir: [0.65, 0.3, 0.45], anchor: [0.43, 0.24, 0] },
  memory:       { pos: [-0.3, 0.03, 0.2], dir: [-0.95, 0.02, 0.58], anchor: [-0.21, 0.09, 0] },
  reproductive: { pos: [0, -0.68, 0.18], dir: [0, -1, 0.55], anchor: [0.18, -0.02, 0] },
  endocrine:    { pos: [0, 0.1, 0.13], dir: [-0.62, 0.52, 0.5], anchor: [-0.27, 0.44, 0] },
  skin:         { pos: [0, 0.08, -0.03], dir: [0, 0, -0.16], anchor: [0.55, 0.7, 0] },
  dna:          { pos: [0, 0.07, -0.29], dir: [0.24, -0.1, -0.85], anchor: [0.18, 0.48, 0] },
};

const ORGAN_COLORS = {
  skeleton: 0xb9cbd7, heart: 0xff5f87, lungs: 0x67d9cf, liver: 0xd99a64,
  hands: 0xf4c86a, digestive: 0xf2a45f, nervous: 0x55d8ff, immune: 0x8de6be,
  memory: 0xc697ff, reproductive: 0xef83c7, endocrine: 0xffe17d,
  skin: 0x63e6d1, dna: 0x8da6ff,
};

const TAU = Math.PI * 2;
const CORONA_PER_ORGAN = 8;
const CORONA_RADII = {
  skeleton: 0.48, heart: 0.2, lungs: 0.39, liver: 0.3, hands: 0.62,
  digestive: 0.32, nervous: 0.48, immune: 0.45, memory: 0.24,
  reproductive: 0.2, endocrine: 0.43, skin: 0.66, dna: 0.3,
};

function clamp01(n) { return Math.min(1, Math.max(0, n)); }

/** Apply a local scale/rotation/translation to a disposable source geometry. */
function place(geo, pos = [0, 0, 0], scale = [1, 1, 1], rot = [0, 0, 0]) {
  geo.scale(scale[0], scale[1], scale[2]);
  if (rot[0]) geo.rotateX(rot[0]);
  if (rot[1]) geo.rotateY(rot[1]);
  if (rot[2]) geo.rotateZ(rot[2]);
  geo.translate(pos[0], pos[1], pos[2]);
  return geo;
}

/** Merge procedural pieces without BufferGeometryUtils (the runtime intentionally has none). */
function merge(THREE, pieces) {
  const flat = pieces.map((source) => {
    if (!source.index) return source;
    const copy = source.toNonIndexed();
    source.dispose();
    return copy;
  });
  let vertices = 0;
  for (const geo of flat) vertices += geo.getAttribute('position').count;
  const positions = new Float32Array(vertices * 3);
  const normals = new Float32Array(vertices * 3);
  let at = 0;
  for (const geo of flat) {
    const p = geo.getAttribute('position');
    const n = geo.getAttribute('normal');
    positions.set(p.array, at * 3);
    if (n) normals.set(n.array, at * 3);
    at += p.count;
    geo.dispose();
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  out.setAttribute('normal', new THREE.BufferAttribute(normals, 3));
  out.computeBoundingSphere();
  return out;
}

function link(THREE, a, b, radius = 0.02, sides = 7) {
  const start = new THREE.Vector3(...a);
  const end = new THREE.Vector3(...b);
  const delta = end.clone().sub(start);
  const geo = new THREE.CylinderGeometry(radius, radius, delta.length(), sides, 1, false);
  geo.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(
    new THREE.Vector3(0, 1, 0), delta.clone().normalize(),
  ));
  geo.translate((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2);
  return geo;
}

function tube(THREE, points, radius = 0.012, segments = 20, sides = 5) {
  const curve = new THREE.CatmullRomCurve3(points.map((p) => new THREE.Vector3(...p)));
  return new THREE.TubeGeometry(curve, segments, radius, sides, false);
}

function skeletonGeometry(THREE) {
  return merge(THREE, [
    place(new THREE.CapsuleGeometry(0.038, 1.12, 5, 8), [0, 0.04, 0]),
    link(THREE, [-0.4, 0.48, 0], [0.4, 0.48, 0], 0.035),
    link(THREE, [-0.38, 0.46, 0], [-0.56, 0.08, 0], 0.027),
    link(THREE, [0.38, 0.46, 0], [0.56, 0.08, 0], 0.027),
    place(new THREE.TorusGeometry(0.18, 0.032, 6, 20), [0, -0.47, 0], [1.15, 0.62, 0.8]),
    link(THREE, [-0.12, -0.5, 0], [-0.16, -0.86, 0], 0.031),
    link(THREE, [0.12, -0.5, 0], [0.16, -0.86, 0], 0.031),
  ]);
}

function heartGeometry(THREE) {
  return merge(THREE, [
    place(new THREE.SphereGeometry(0.14, 14, 10), [-0.085, 0.08, 0], [1, 0.9, 0.78]),
    place(new THREE.SphereGeometry(0.14, 14, 10), [0.085, 0.08, 0], [1, 0.9, 0.78]),
    place(new THREE.ConeGeometry(0.155, 0.3, 16, 2), [0, -0.105, 0], [1, 1, 0.78]),
    tube(THREE, [[-0.04, 0.15, 0], [-0.06, 0.25, 0.01], [0.03, 0.3, 0]], 0.024, 10, 6),
  ]);
}

function lungsGeometry(THREE) {
  return merge(THREE, [
    place(new THREE.CapsuleGeometry(0.14, 0.28, 6, 10), [-0.2, -0.02, 0], [0.9, 1, 0.7], [0, 0, -0.08]),
    place(new THREE.CapsuleGeometry(0.14, 0.28, 6, 10), [0.2, -0.02, 0], [0.9, 1, 0.7], [0, 0, 0.08]),
    link(THREE, [0, 0.36, 0], [0, 0.1, 0], 0.026),
    link(THREE, [0, 0.12, 0], [-0.17, 0.04, 0], 0.022),
    link(THREE, [0, 0.12, 0], [0.17, 0.04, 0], 0.022),
  ]);
}

function liverGeometry(THREE) {
  return merge(THREE, [
    place(new THREE.SphereGeometry(0.22, 18, 12), [0, 0, 0], [1.4, 0.68, 0.82], [0, 0, -0.08]),
    place(new THREE.SphereGeometry(0.13, 14, 9), [-0.19, 0.01, 0], [1.15, 0.72, 0.78]),
  ]);
}

function handsGeometry(THREE) {
  const parts = [];
  for (const side of [-1, 1]) {
    parts.push(link(THREE, [side * 0.24, 0.2, 0], [side * 0.46, 0.1, 0], 0.045, 8));
    parts.push(place(new THREE.CapsuleGeometry(0.075, 0.12, 5, 8), [side * 0.49, 0.07, 0], [0.92, 1, 0.58], [0, 0, side * 0.2]));
    for (let finger = -1; finger <= 1; finger++) {
      const y = 0.07 + finger * 0.057;
      parts.push(link(THREE, [side * 0.51, y, 0], [side * (0.61 - Math.abs(finger) * 0.02), y + finger * 0.014, 0], 0.018, 6));
    }
  }
  return merge(THREE, parts);
}

function digestiveGeometry(THREE) {
  return merge(THREE, [
    place(new THREE.TorusKnotGeometry(0.17, 0.035, 52, 6, 2, 3), [0, -0.06, 0], [1, 1.12, 0.58]),
    tube(THREE, [[0, 0.34, 0], [-0.08, 0.22, 0], [0.03, 0.13, 0]], 0.03, 12, 6),
  ]);
}

function nervousGeometry(THREE) {
  const paths = [
    [[0, 0.82, 0], [0.02, 0.1, 0], [0, -0.78, 0]],
    [[0, 0.54, 0], [-0.2, 0.45, 0], [-0.5, 0.14, 0]],
    [[0, 0.54, 0], [0.2, 0.45, 0], [0.5, 0.14, 0]],
    [[0, 0.3, 0], [-0.25, 0.2, 0], [-0.32, -0.04, 0]],
    [[0, 0.28, 0], [0.24, 0.18, 0], [0.33, -0.04, 0]],
    [[0, -0.18, 0], [-0.18, -0.32, 0], [-0.2, -0.6, 0]],
    [[0, -0.18, 0], [0.18, -0.32, 0], [0.2, -0.6, 0]],
  ];
  return merge(THREE, paths.map((p, i) => tube(THREE, p, i ? 0.009 : 0.014, i ? 14 : 28, 5)));
}

function immuneGeometry(THREE) {
  const parts = [];
  for (let i = 0; i < 6; i++) {
    const width = 0.43 - i * 0.026;
    parts.push(place(new THREE.TorusGeometry(width, 0.011, 4, 28), [0, 0.22 - i * 0.105, 0], [1, 0.44, 0.78]));
  }
  parts.push(link(THREE, [-0.4, 0.2, 0], [-0.29, -0.38, 0], 0.012, 5));
  parts.push(link(THREE, [0.4, 0.2, 0], [0.29, -0.38, 0], 0.012, 5));
  return merge(THREE, parts);
}

function memoryGeometry(THREE) {
  return merge(THREE, [
    place(new THREE.SphereGeometry(0.15, 14, 10), [0, 0, 0], [1.1, 0.88, 0.82]),
    place(new THREE.TorusGeometry(0.16, 0.022, 5, 24), [0, 0.01, 0], [1.2, 0.72, 1]),
    place(new THREE.TorusGeometry(0.12, 0.018, 5, 20), [0, 0.01, 0], [1.15, 0.7, 1], [Math.PI / 2, 0, 0]),
  ]);
}

function reproductiveGeometry(THREE) {
  const profile = [
    new THREE.Vector2(0.02, -0.18), new THREE.Vector2(0.11, -0.1),
    new THREE.Vector2(0.15, 0.02), new THREE.Vector2(0.09, 0.16),
    new THREE.Vector2(0.025, 0.21),
  ];
  return merge(THREE, [
    new THREE.LatheGeometry(profile, 16),
    place(new THREE.SphereGeometry(0.075, 10, 8), [-0.13, -0.05, 0], [1, 1.2, 0.8]),
    place(new THREE.SphereGeometry(0.075, 10, 8), [0.13, -0.05, 0], [1, 1.2, 0.8]),
  ]);
}

function endocrineGeometry(THREE) {
  const glands = [[0, 0.61, 0], [0, 0.38, 0], [-0.2, 0.18, 0], [0.2, 0.18, 0],
    [-0.14, -0.18, 0], [0.14, -0.18, 0], [0, -0.52, 0]];
  return merge(THREE, glands.map((p, i) => place(
    new THREE.IcosahedronGeometry(i === 1 ? 0.064 : 0.045, 1), p, [1, i === 1 ? 0.7 : 1, 0.78],
  )));
}

function skinGeometry(THREE) {
  return place(new THREE.CapsuleGeometry(0.56, 1.15, 8, 16), [0, 0, 0], [1, 1, 0.68]);
}

function dnaGeometry(THREE) {
  const a = [], b = [], parts = [];
  const steps = 24;
  for (let i = 0; i <= steps; i++) {
    const u = i / steps;
    const y = -0.57 + u * 1.14;
    const angle = u * TAU * 2.35;
    a.push([Math.cos(angle) * 0.105, y, Math.sin(angle) * 0.055]);
    b.push([Math.cos(angle + Math.PI) * 0.105, y, Math.sin(angle + Math.PI) * 0.055]);
  }
  parts.push(tube(THREE, a, 0.012, 40, 5), tube(THREE, b, 0.012, 40, 5));
  for (let i = 2; i < steps; i += 4) parts.push(link(THREE, a[i], b[i], 0.008, 5));
  return merge(THREE, parts);
}

const GEOMETRY_BUILDERS = {
  skeleton: skeletonGeometry, heart: heartGeometry, lungs: lungsGeometry,
  liver: liverGeometry, hands: handsGeometry, digestive: digestiveGeometry,
  nervous: nervousGeometry, immune: immuneGeometry, memory: memoryGeometry,
  reproductive: reproductiveGeometry, endocrine: endocrineGeometry,
  skin: skinGeometry, dna: dnaGeometry,
};

function organMaterial(THREE, id) {
  return new THREE.MeshStandardMaterial({
    color: ORGAN_COLORS[id], emissive: ORGAN_COLORS[id], emissiveIntensity: 0.45,
    roughness: id === 'skeleton' ? 0.32 : 0.46,
    metalness: id === 'skeleton' ? 0.48 : 0.12,
  });
}

function addDigestiveAperture(THREE, mesh, material) {
  const mouth = new THREE.Mesh(new THREE.TorusGeometry(0.105, 0.024, 6, 20), material);
  mouth.position.set(0, 0.35, 0);
  mouth.scale.set(1, 0.72, 0.75);
  mouth.name = 'organ:digestive:aperture';
  mesh.add(mouth);
  return mouth;
}

function addSkinArmor(THREE, mesh) {
  const seamMaterial = new THREE.MeshStandardMaterial({
    color: 0xbafcf0, emissive: 0x2dd4bf, emissiveIntensity: 0.28,
    roughness: 0.34, metalness: 0.35, wireframe: true, transparent: true,
    opacity: 0, depthWrite: false,
  });
  const seams = new THREE.Mesh(
    place(new THREE.CapsuleGeometry(0.565, 1.15, 4, 8), [0, 0, 0], [1, 1, 0.68]),
    seamMaterial,
  );
  seams.scale.setScalar(1.018);
  seams.renderOrder = 21;
  seams.name = 'organ:skin:armor-seams';
  mesh.add(seams);

  // scene.js writes the skin's pose emissive before rendering. Until it supplies the exact
  // bodyplan value through userData.armor, this deterministic decoder keeps Phase 1 useful.
  mesh.userData.armor = null;
  mesh.onBeforeRender = () => {
    const explicit = mesh.userData.armor;
    const armor = Number.isFinite(explicit)
      ? clamp01(explicit)
      : clamp01((mesh.material.emissiveIntensity - 0.08) / 0.76);
    mesh.material.opacity = 0.075 + armor * 0.3;
    mesh.material.roughness = 0.24 + armor * 0.44;
    mesh.material.metalness = armor * 0.42;
    seams.material.opacity = armor * 0.72;
    seams.visible = armor > 0.015;
  };
  return seams;
}

function addTether(THREE, group, root, start) {
  const material = new THREE.MeshStandardMaterial({
    color: 0x8de6d3, emissive: 0x2dd4bf, emissiveIntensity: 0.35,
    roughness: 0.55, metalness: 0.08, transparent: true, opacity: 0.52,
  });
  const tether = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.006, 1, 6, 1), material);
  const origin = new THREE.Vector3(...start);
  const delta = new THREE.Vector3();
  const midpoint = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);
  tether.frustumCulled = false;
  tether.raycast = () => {};
  tether.name = `tether:${root.userData.organ}`;
  tether.onBeforeRender = () => {
    delta.copy(root.position).sub(origin);
    const length = delta.length();
    midpoint.copy(origin).addScaledVector(delta, 0.5);
    tether.position.copy(midpoint);
    tether.scale.set(1, Math.max(length, 0.0001), 1);
    if (length > 0.0001) tether.quaternion.setFromUnitVectors(up, delta.normalize());
  };
  group.add(tether);
  return tether;
}

function addCoronas(THREE, group, registry) {
  const count = ORGANS.length * CORONA_PER_ORGAN;
  const geometry = new THREE.OctahedronGeometry(0.022, 0);
  const material = new THREE.MeshBasicMaterial({
    color: 0xffffff, vertexColors: true, transparent: true, opacity: 0.92,
    depthWrite: false, blending: THREE.AdditiveBlending,
  });
  const coronas = new THREE.InstancedMesh(geometry, material, count);
  const matrix = new THREE.Matrix4();
  const position = new THREE.Vector3();
  const scale = new THREE.Vector3();
  const rotation = new THREE.Quaternion();
  const color = new THREE.Color();
  coronas.name = 'organ-coronas';
  coronas.frustumCulled = false;
  coronas.raycast = () => {};
  coronas.renderOrder = 24;

  for (let i = 0; i < registry.length; i++) {
    const entry = registry[i];
    entry.coronaRange = [i * CORONA_PER_ORGAN, CORONA_PER_ORGAN];
    entry.mesh.userData.coronaStrength = null;
    color.setHex(ORGAN_COLORS[entry.id]);
    for (let j = 0; j < CORONA_PER_ORGAN; j++) {
      coronas.setColorAt(i * CORONA_PER_ORGAN + j, color);
      matrix.makeScale(0, 0, 0);
      coronas.setMatrixAt(i * CORONA_PER_ORGAN + j, matrix);
    }
  }
  if (coronas.instanceColor) coronas.instanceColor.needsUpdate = true;

  // Fixed population; only instance scale changes. This keeps tier changes and replay
  // snapshots particle-count invariant while still giving exceptional grades a real halo.
  coronas.onBeforeRender = () => {
    for (let i = 0; i < registry.length; i++) {
      const root = registry[i].mesh;
      const explicit = root.userData.coronaStrength;
      const strength = Number.isFinite(explicit)
        ? clamp01(explicit)
        : (registry[i].id === 'skin' ? 0 : clamp01((root.material.emissiveIntensity - 0.82) / 0.28));
      const radius = CORONA_RADII[registry[i].id];
      for (let j = 0; j < CORONA_PER_ORGAN; j++) {
        const angle = TAU * (j / CORONA_PER_ORGAN + i * 0.077);
        const ripple = 0.88 + (j % 3) * 0.09;
        position.set(
          root.position.x + Math.cos(angle) * radius * root.scale.x * ripple,
          root.position.y + Math.sin(angle * 2) * radius * 0.58 * root.scale.y,
          root.position.z + Math.sin(angle) * radius * 0.58 * root.scale.z,
        );
        const size = strength * (0.72 + (j % 2) * 0.28);
        scale.setScalar(size);
        matrix.compose(position, rotation, scale);
        coronas.setMatrixAt(i * CORONA_PER_ORGAN + j, matrix);
      }
    }
    coronas.instanceMatrix.needsUpdate = true;
  };
  group.add(coronas);
  return coronas;
}

/**
 * Build the organ meshes once.
 * @param {object} THREE  the three.js namespace (scene.js passes it so this module has no import)
 * @returns {{group: object, registry: Array<{id:string, mesh:object, basePos:number[],
 * explodeDir:number[], labelAnchor:object, parts:object, coronaRange:number[]}>, coronas:object}}
 */
export function createOrgans(THREE) {
  const group = new THREE.Group();
  const registry = [];
  for (const id of ORGANS) {
    const l = LAYOUT[id];
    const material = id === 'skin'
      ? new THREE.MeshPhysicalMaterial({
        color: ORGAN_COLORS.skin, emissive: 0x061713, emissiveIntensity: 0.1,
        roughness: 0.28, metalness: 0, transparent: true, opacity: 0.1,
        transmission: 0.04, thickness: 0.08, side: THREE.DoubleSide, depthWrite: false,
      })
      : organMaterial(THREE, id);
    const mesh = new THREE.Mesh(GEOMETRY_BUILDERS[id](THREE), material);
    mesh.position.set(l.pos[0], l.pos[1], l.pos[2]);
    mesh.userData.organ = id;
    mesh.name = `organ:${id}`;
    const labelAnchor = new THREE.Object3D();
    labelAnchor.position.set(l.anchor[0], l.anchor[1], l.anchor[2]);
    labelAnchor.name = `label:${id}`;
    mesh.add(labelAnchor);
    const parts = {};
    if (id === 'digestive') parts.aperture = addDigestiveAperture(THREE, mesh, material);
    if (id === 'skin') {
      mesh.renderOrder = 20;
      parts.shell = mesh;
      parts.armor = addSkinArmor(THREE, mesh);
    }
    group.add(mesh);
    registry.push({
      id, mesh, basePos: l.pos.slice(), explodeDir: l.dir.slice(), labelAnchor, parts,
      coronaRange: null, tether: null,
    });
  }

  const coronas = addCoronas(THREE, group, registry);
  for (const id of ['heart', 'hands', 'nervous']) {
    const entry = registry[ORGANS.indexOf(id)];
    entry.tether = addTether(THREE, group, entry.mesh, entry.basePos);
  }
  return { group, registry, coronas };
}

/**
 * The per-harness target pose: grades + metrics + bodyplan, combined.
 * @param {object} data     the DATA payload (arrays + byHarness/byOrgan maps)
 * @param {string} harness  canonical slug
 * @returns {number[]}      length ORGANS.length * 3, see POSE LAYOUT above
 */
export function targetPose(data, harness) {
  const out = new Array(ORGANS.length * 3).fill(0);
  const h = data?.byHarness?.[harness];
  for (let i = 0; i < ORGANS.length; i++) {
    const id = ORGANS[i];
    const grade = data?.grades?.[id]?.[harness];
    const scale = grade === 'exceptional' ? 1.25 : grade === 'developed' ? 1.0 : grade === 'basic' ? 0.8 : 0.55;
    out[i * 3 + 0] = scale * (h?.bodyplan?.mass != null ? 0.75 + 0.5 * h.bodyplan.mass : 1);
    out[i * 3 + 1] = grade === 'exceptional' ? 0.9 : grade === 'developed' ? 0.5 : 0.25;
    out[i * 3 + 2] = grade === 'exceptional' ? 1 : 0;
  }
  return out;
}

/** Wireframe ghost of harness B for compare mode. cod-C implements in Phase 3. */
export function createGhost(THREE) {
  const group = new THREE.Group();
  group.visible = false;
  return { group, registry: [] };
}
