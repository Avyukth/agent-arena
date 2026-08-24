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

/** Anatomical layout, front view, roughly in metres. cod-C owns the real values. */
export const LAYOUT = {
  skeleton:     { pos: [0, 0.0, 0], dir: [0, -1, 0] },
  heart:        { pos: [0, 0.55, 0.15], dir: [0, 0.3, 1] },
  lungs:        { pos: [0, 0.6, 0], dir: [1, 0.3, 0] },
  liver:        { pos: [0.3, 0.15, 0.1], dir: [1, 0, 0.4] },
  hands:        { pos: [1.05, 0.1, 0], dir: [1, 0, 0] },
  digestive:    { pos: [0, -0.2, 0.1], dir: [0, -0.5, 1] },
  nervous:      { pos: [0, 0.3, -0.1], dir: [0, 0.2, -1] },
  immune:       { pos: [0, 0.45, 0], dir: [-1, 0.2, 0] },
  memory:       { pos: [-0.3, 0.15, 0.1], dir: [-1, 0, 0.4] },
  reproductive: { pos: [0, -0.65, 0], dir: [0, -1, 0.3] },
  endocrine:    { pos: [-0.25, 0.35, -0.2], dir: [-1, 0.4, -0.4] },
  skin:         { pos: [0, 0.1, 0], dir: [0, 0, 1] },
  dna:          { pos: [0, -0.1, -0.25], dir: [0, 0, -1] },
};

/**
 * Build the organ meshes once.
 * @param {object} THREE  the three.js namespace (scene.js passes it so this module has no import)
 * @returns {{group: object, registry: Array<{id:string, mesh:object, basePos:number[], explodeDir:number[], labelAnchor:object}>}}
 */
export function createOrgans(THREE) {
  const group = new THREE.Group();
  const registry = [];
  const geo = new THREE.SphereGeometry(0.12, 16, 12);
  for (const id of ORGANS) {
    const l = LAYOUT[id];
    const mat = new THREE.MeshStandardMaterial({ color: 0x8a8aa5, roughness: 0.6, metalness: 0.1 });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.set(l.pos[0], l.pos[1], l.pos[2]);
    mesh.userData.organ = id;
    group.add(mesh);
    registry.push({ id, mesh, basePos: l.pos.slice(), explodeDir: l.dir.slice(), labelAnchor: mesh });
  }
  return { group, registry };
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
