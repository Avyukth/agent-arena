/**
 * organload.js — OWNER: cod-E.  Loads the exported HRA organ .glb files and hands them to the
 * scene.
 *
 * Responsibility: turn a manifest of organ ids -> .glb urls into `BufferGeometry` in the page's
 * body frame, from OUR OWN ORIGIN, with a synchronous placeholder available the instant the
 * page asks so nothing waits on the network. No state beyond the load cache, no clocks, no
 * `Math.random`, no RAF — `tools/check.mjs` runs 21 steps byte-identical across two fresh
 * loads and the load path must not be what breaks that.
 *
 * SOURCE OF THE GEOMETRY. Organs are no longer modelled procedurally; they are decimated from
 * the Human Reference Atlas (HuBMAP) 3D Reference Object Library, sculpted from NLM Visible
 * Human cryosection data. See `ATTRIBUTION` at the bottom of this file — CC-BY 4.0 REQUIRES
 * that credit appear on the page, and at the time of writing it does not.
 *
 * ── THREE THINGS THAT WILL BITE WHOEVER WIRES THIS UP ────────────────────────────────────────
 *
 * 1. PER-PART COLOUR LIVES IN COLOR_0, SO THE MATERIAL MUST OPT IN.
 *    Every organ carries its per-part colour as a COLOR_0 vertex attribute — the heart alone
 *    has five (ventricle, septum, atrium, papillary, valve). A material WITHOUT
 *    `vertexColors: true` ignores all of it and renders the organ in `material.color`, i.e.
 *    white by default. Use `tissueMaterial()` below, or set the flag yourself.
 *    The reverse also bites: `vertexColors: true` against a geometry with NO colour attribute
 *    renders black. This module therefore SYNTHESISES a white COLOR_0 for any organ that
 *    arrives without one, so a vertex-colour material is always safe. `record.vertexColors`
 *    reports whether the colour was real or synthesised.
 *
 * 2. ONE BODY FRAME, ONE OFFSET, NO PER-ORGAN REPOSITIONING.
 *    Every HRA model is registered to the same body frame (1.83 m male, origin at mid-body),
 *    and `export_yup=True` already lands them in the page's +x left / +y up / +z front
 *    convention. Relative placement between organs is therefore correct and free. All that
 *    separates them from the page's sternal-notch origin is ONE constant height offset,
 *    `BODY_Y_OFFSET`, applied here in exactly one place.
 *    Do NOT reposition organs individually, and do NOT apply the hand-curated per-organ
 *    coordinates from ANATOMY-REFERENCE.md — those are retired for anything HRA-sourced.
 *    Moving organs one at a time destroys the only thing this pipeline gives away for nothing.
 *
 * 3. SURFACE FINISH IS GLOSSY AND SATURATED.
 *    Wet specular, strong clearcoat, saturated reds and purples. An earlier direction called
 *    for matte and desaturated; that was withdrawn. `tissueMaterial()` encodes the correct one.
 *
 * ── THE ASYNC PROBLEM ────────────────────────────────────────────────────────────────────────
 * Organ load is async but the opening sequence and the `?test=1` determinism hook are not
 * allowed to break while it runs, so there are two entry points:
 *
 *   placeholders(THREE, manifest)   -> synchronous. A record for every organ in the manifest,
 *                                      ready to build meshes from on the very first frame.
 *   loadOrgans(THREE, manifest, {onOrgan})
 *                                   -> Promise of the real records; `onOrgan` fires per organ
 *                                      as it arrives so the page swaps them in one at a time.
 *
 * DETERMINISM: `loadOrgans` resolves its map in MANIFEST ORDER regardless of which glb arrives
 * first, and every geometry is a fixed committed file, so two page loads produce identical
 * geometry by construction. `onOrgan` necessarily fires in arrival order — a `?test=1` run
 * should `await ready()` before snapshotting, and is then looking at the same meshes every run.
 *
 * @typedef {object} OrganRecord
 * @property {string} id                organ id, as keyed in the manifest
 * @property {object} geometry          THREE.BufferGeometry, page body frame, metres
 * @property {boolean} placeholder      true while this is the stand-in, false once the glb landed
 * @property {number[]} center          bounding-box centre [x, y, z]
 * @property {number[]} size            bounding-box size [w, h, d]
 * @property {number} triangles         indexed triangle count
 * @property {boolean} vertexColors     true if the file carried COLOR_0; false if synthesised
 * @property {number} colorZones        distinct COLOR_0 values found (1 = flat, >1 = per-part)
 * @property {string|null} url          resolved glb url, or null for a bare placeholder
 * @property {Error|null} error         set if the glb failed to load and the placeholder stands
 */

/** Scene units per centimetre. 1 scene unit = 1 metre, matching the HRA models' own units. */
export const CM = 0.01;

/**
 * The single constant that moves the HRA body frame onto the page's sternal-notch origin.
 *
 * Derivation: the HRA reference body is 1.83 m with its origin at mid-body height, so mid-body
 * sits 0.915 m above the feet. On the page's landmark table the top of the head is +0.31 m
 * above the sternal notch, which puts the feet at −1.52 m and mid-body at −0.605 m.
 *
 * Checked against three built organs rather than trusted: with this offset the brain centre
 * lands at +0.225 (landmark table says +0.22), the lungs at −0.062 (says −0.08) and the heart
 * at −0.129 (says −0.11). Three independent landmarks agreeing to a few centimetres is what
 * makes this a measurement and not a guess.
 */
export const BODY_Y_OFFSET = -0.605;

/**
 * Page organ id -> glb. The page registry (`ORGANS` in scene.js) is the source of ids; a file
 * that does not exist yet degrades to a placeholder rather than breaking the page, so this list
 * can stay ahead of the builds. Where an organ's file is named differently from its page id —
 * the page's `nervous` and `memory` are cut from `brain` and `hippocampus` — the orchestrator
 * passes its own manifest rather than this one.
 */
export const DEFAULT_MANIFEST = Object.freeze({
  skeleton: 'assets/organs/skeleton.glb',
  heart: 'assets/organs/heart.glb',
  lungs: 'assets/organs/lungs.glb',
  liver: 'assets/organs/liver.glb',
  hands: 'assets/organs/hands.glb',
  digestive: 'assets/organs/digestive.glb',
  nervous: 'assets/organs/nervous.glb',
  immune: 'assets/organs/immune.glb',
  memory: 'assets/organs/memory.glb',
  reproductive: 'assets/organs/reproductive.glb',
  endocrine: 'assets/organs/endocrine.glb',
  skin: 'assets/organs/skin.glb',
  dna: 'assets/organs/dna.glb',
});

/**
 * Placeholder footprints, in centimetres, in the page frame — MEASURED from the exported glbs,
 * not authored from an anatomy table. A placeholder that matches the real organ's footprint
 * means a swap-in changes an organ's SHAPE and nothing else: no pop, no re-layout, label
 * anchors stay put.
 *
 * To extend: serve the repo and open `/tools/organload-check.html`, which prints each loaded
 * organ's measured size and centre in exactly this form. Organs absent here get a neutral blob
 * at the body origin, which is correct-but-dull rather than wrong.
 */
export const MEASURED_BOUNDS = Object.freeze({
  brain: { at: [0.0, 22.5, -0.1], box: [13.6, 14.6, 16.7] },
  heart: { at: [1.9, -12.9, 3.8], box: [12.4, 10.6, 10.5] },
  lungs: { at: [0.5, -6.2, 0.3], box: [25.9, 31.5, 19.0] },
});

const FALLBACK_BOUNDS = { at: [0, -10, 0], box: [10, 10, 10] };

/** `url|offset` -> {promise, settled}. Keyed by resolved url AND offset, so two callers asking
 *  for different body offsets cannot silently receive each other's geometry. */
const cache = new Map();
/** In-flight loads, so `ready()` can be awaited without holding the caller's promise. */
const inflight = new Set();

let loaderPromise = null;
let gltfLoader = null;
let dracoLoader = null;

/** Where our vendored decoder and assets live, relative to THIS MODULE — never a CDN. */
const SITE_ROOT = new URL('../', import.meta.url);
const DRACO_PATH = new URL('vendor/draco/', SITE_ROOT).href;

function resolveUrl(url) {
  return new URL(url, SITE_ROOT).href;
}

/** A manifest value may be a bare url string, or `{url, at, box}` overriding the footprint. */
function resolveEntry(id, value) {
  const entry = typeof value === 'string' ? { url: value } : (value || {});
  const bounds = MEASURED_BOUNDS[id] || FALLBACK_BOUNDS;
  return {
    url: entry.url ? resolveUrl(entry.url) : null,
    at: entry.at || bounds.at,
    box: entry.box || bounds.box,
  };
}

/* ---------------------------------------------------------------------------------- material */

/**
 * The tissue material archetype. Glossy and saturated: wet specular, a strong clearcoat for the
 * serous film, and a faint warm emissive standing in for subsurface scattering.
 *
 * `vertexColors: true` is the point of this function — without it every organ renders in
 * `color` (white) and all the baked per-part colour is thrown away.
 *
 * `transmission` is deliberately absent: any nonzero value makes the renderer render the whole
 * scene into an extra framebuffer every frame (BUILD-NOTES 12.9).
 *
 * @param {object} THREE
 * @param {object} [overrides] merged over the archetype
 */
export function tissueMaterial(THREE, overrides = {}) {
  return new THREE.MeshPhysicalMaterial({
    vertexColors: true,
    color: 0xffffff,          // multiplies COLOR_0; keep white or the bake is tinted
    roughness: 0.34,          // wet, not matte
    metalness: 0.0,
    clearcoat: 0.85,          // the glossy serous film — the whole look
    clearcoatRoughness: 0.12,
    sheen: 0.25,
    sheenColor: new THREE.Color(0xff8f7a),
    sheenRoughness: 0.6,
    emissive: new THREE.Color(0x2a0a0c),
    emissiveIntensity: 0.25,  // shadows glow warm: cheap fake SSS
    ...overrides,
  });
}

/* ------------------------------------------------------------------ synchronous placeholders */

/**
 * A cheap stand-in with the organ's measured footprint: a rounded blob, deliberately low-poly
 * and deliberately NOT organ-shaped — a good-looking placeholder is one somebody leaves in.
 * It carries a flat white COLOR_0 so it can share the vertex-colour material.
 */
export function placeholderGeometry(THREE, id, bounds) {
  const b = bounds || MEASURED_BOUNDS[id] || FALLBACK_BOUNDS;
  const geometry = new THREE.IcosahedronGeometry(0.5, 1);
  geometry.scale(b.box[0] * CM, b.box[1] * CM, b.box[2] * CM);
  geometry.translate(b.at[0] * CM, b.at[1] * CM, b.at[2] * CM);
  whiten(THREE, geometry);
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
  return geometry;
}

/** Give a geometry a flat white COLOR_0 so a `vertexColors: true` material cannot render it
 *  black. Called for placeholders and for any glb that arrives without baked colour. */
function whiten(THREE, geometry) {
  const n = geometry.getAttribute('position').count;
  geometry.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3).fill(1), 3));
}

/** How many distinct COLOR_0 values a geometry carries. 1 means the per-part bake was lost —
 *  the failure mode that made every earlier organ read as a single flat blob. */
function countColorZones(geometry) {
  const attr = geometry.getAttribute('color');
  if (!attr) return 0;
  const seen = new Set();
  for (let i = 0; i < attr.count; i++) {
    seen.add(`${Math.round(attr.getX(i) * 255)},`
      + `${Math.round(attr.getY(i) * 255)},${Math.round(attr.getZ(i) * 255)}`);
    if (seen.size > 64) break;      // enough to prove it is not flat; do not scan 14k verts
  }
  return seen.size;
}

function recordFromGeometry(THREE, id, geometry, url, placeholder, error, hadColor) {
  if (!geometry.boundingBox) geometry.computeBoundingBox();
  const bb = geometry.boundingBox;
  const size = new THREE.Vector3();
  const centre = new THREE.Vector3();
  bb.getSize(size);
  bb.getCenter(centre);
  const index = geometry.getIndex();
  const position = geometry.getAttribute('position');
  const triangles = index ? index.count / 3 : (position ? position.count / 3 : 0);
  return {
    id,
    geometry,
    placeholder,
    center: [centre.x, centre.y, centre.z],
    size: [size.x, size.y, size.z],
    triangles,
    vertexColors: !!hadColor,
    colorZones: countColorZones(geometry),
    url: url || null,
    error: error || null,
  };
}

/** Synchronous placeholder record for one organ. Safe on the very first frame. */
export function placeholderOrgan(THREE, id, value) {
  const entry = resolveEntry(id, value);
  const geometry = placeholderGeometry(THREE, id, entry);
  return recordFromGeometry(THREE, id, geometry, entry.url, true, null, false);
}

/** Synchronous placeholder records for a whole manifest, in manifest order. */
export function placeholders(THREE, manifest = DEFAULT_MANIFEST) {
  const out = {};
  for (const id of Object.keys(manifest)) out[id] = placeholderOrgan(THREE, id, manifest[id]);
  return out;
}

/** Already-loaded record for `id`, or null. A synchronous peek — never triggers a load. */
export function peek(id, manifest = DEFAULT_MANIFEST, offsetY = BODY_Y_OFFSET) {
  const entry = resolveEntry(id, manifest[id]);
  const hit = entry.url && cache.get(`${entry.url}|${offsetY}`);
  return (hit && hit.settled) || null;
}

/* --------------------------------------------------------------------------------- glb loading */

/**
 * Build the GLTF + Draco loaders once. Imported dynamically so that merely importing this
 * module costs the page nothing: the addons are only parsed when an organ is actually wanted.
 */
function loaders() {
  if (loaderPromise) return loaderPromise;
  loaderPromise = Promise.all([
    import('three/addons/loaders/GLTFLoader.js'),
    import('three/addons/loaders/DRACOLoader.js'),
  ]).then(([{ GLTFLoader }, { DRACOLoader }]) => {
    dracoLoader = new DRACOLoader();
    dracoLoader.setDecoderPath(DRACO_PATH);       // our own origin; see the header note
    dracoLoader.setDecoderConfig({ type: 'wasm' });
    gltfLoader = new GLTFLoader();
    gltfLoader.setDRACOLoader(dracoLoader);
    return gltfLoader;
  });
  return loaderPromise;
}

/**
 * Flatten a loaded glTF scene to one geometry in the file's own frame.
 *
 * `convert.py` joins every part into a single mesh, so this is usually a one-mesh fast path.
 * A file with several meshes or node transforms has to be baked down or the parts land in the
 * wrong places. Attributes are normalised to position/normal/color first: `mergeGeometries`
 * returns null — SILENTLY — when one input carries an attribute another lacks, so we assert.
 */
async function flattenScene(THREE, scene, id) {
  const meshes = [];
  scene.updateMatrixWorld(true);
  scene.traverse((node) => { if (node.isMesh && node.geometry) meshes.push(node); });
  if (!meshes.length) throw new Error(`organload: ${id} contains no meshes`);

  if (meshes.length === 1) {
    const geometry = meshes[0].geometry;
    geometry.applyMatrix4(meshes[0].matrixWorld);
    return geometry;
  }

  const anyColor = meshes.some((m) => m.geometry.getAttribute('color'));
  const parts = meshes.map((mesh) => {
    const g = mesh.geometry.clone();
    g.applyMatrix4(mesh.matrixWorld);
    for (const name of Object.keys(g.attributes)) {
      if (name !== 'position' && name !== 'normal' && name !== 'color') g.deleteAttribute(name);
    }
    if (!g.getAttribute('normal')) g.computeVertexNormals();
    if (anyColor && !g.getAttribute('color')) whiten(THREE, g);
    if (!g.getIndex()) {
      const n = g.getAttribute('position').count;
      g.setIndex(Array.from({ length: n }, (_, i) => i));
    }
    return g;
  });

  const { mergeGeometries } = await import('three/addons/utils/BufferGeometryUtils.js');
  const merged = mergeGeometries(parts, false);
  for (const g of parts) g.dispose();
  if (!merged) throw new Error(`organload: ${id} parts have incompatible attributes`);
  return merged;
}

/**
 * Load one organ. Cached by resolved url and body offset, so concurrent and repeat callers
 * share one fetch. A failure RESOLVES — it does not reject — to the placeholder with `.error`
 * set, because a missing organ must degrade to a stand-in rather than take the page down.
 *
 * @returns {Promise<OrganRecord>}
 */
export function loadOrgan(THREE, id, value, offsetY = BODY_Y_OFFSET) {
  const entry = resolveEntry(id, value);
  if (!entry.url) return Promise.resolve(placeholderOrgan(THREE, id, value));

  const key = `${entry.url}|${offsetY}`;
  const hit = cache.get(key);
  if (hit) return hit.promise;

  const promise = loaders()
    .then((loader) => new Promise((resolve, reject) => {
      loader.load(entry.url, resolve, undefined, reject);
    }))
    .then((gltf) => flattenScene(THREE, gltf.scene, id))
    .then((geometry) => {
      const hadColor = !!geometry.getAttribute('color');
      if (!hadColor) whiten(THREE, geometry);   // never let a vertexColors material go black
      // THE one repositioning step. Everything else about the HRA frame is already right.
      if (offsetY) geometry.translate(0, offsetY, 0);
      geometry.computeBoundingBox();
      geometry.computeBoundingSphere();
      return recordFromGeometry(THREE, id, geometry, entry.url, false, null, hadColor);
    })
    .catch((err) => {
      const fallback = placeholderOrgan(THREE, id, value);
      fallback.error = err instanceof Error ? err : new Error(String(err));
      return fallback;
    })
    .then((record) => {
      const slot = cache.get(key);
      if (slot) slot.settled = record;
      return record;
    });

  cache.set(key, { promise, settled: null });
  inflight.add(promise);
  promise.then(() => inflight.delete(promise), () => inflight.delete(promise));
  return promise;
}

/**
 * Load every organ in the manifest, in parallel.
 *
 * @param {object} THREE
 * @param {Object<string, string|object>} [manifest]
 * @param {{onOrgan?: (record: OrganRecord) => void, offsetY?: number}} [options]
 *        `onOrgan` fires once per organ AS IT ARRIVES so the page can swap each organ in on its
 *        own rather than waiting for the slowest file; it fires in arrival order, while the
 *        resolved map is always in manifest order. `offsetY` overrides `BODY_Y_OFFSET`; pass 0
 *        to get the raw HRA frame.
 * @returns {Promise<Object<string, OrganRecord>>}
 */
export function loadOrgans(THREE, manifest = DEFAULT_MANIFEST, options = {}) {
  const ids = Object.keys(manifest);
  const onOrgan = typeof options.onOrgan === 'function' ? options.onOrgan : null;
  const offsetY = options.offsetY === undefined ? BODY_Y_OFFSET : options.offsetY;
  const jobs = ids.map((id) => loadOrgan(THREE, id, manifest[id], offsetY).then((record) => {
    if (onOrgan) onOrgan(record);
    return record;
  }));
  return Promise.all(jobs).then((records) => {
    const out = {};
    ids.forEach((id, i) => { out[id] = records[i]; });
    return out;
  });
}

/**
 * Resolves when every load started so far has settled. This is the hook a `?test=1` run should
 * await before snapshotting: after it, the scene holds the real committed geometry and two runs
 * are identical. Resolves immediately when nothing is in flight.
 */
export function ready() {
  return Promise.all(Array.from(inflight)).then(() => undefined);
}

/**
 * Drop the cache and release the Draco worker pool. Geometries handed out earlier are NOT
 * disposed — the page owns those once it has built meshes from them.
 */
export function disposeOrganCache() {
  cache.clear();
  inflight.clear();
  if (dracoLoader) dracoLoader.dispose();
  dracoLoader = null;
  gltfLoader = null;
  loaderPromise = null;
}

/**
 * CC-BY 4.0 obliges us to credit the source of this geometry wherever it is shown. Nothing in
 * the page currently does. Render this somewhere visible — the About panel or a footer line is
 * enough — and the licence is satisfied.
 */
export const ATTRIBUTION = Object.freeze({
  text: 'Anatomical geometry from the Human Reference Atlas (HuBMAP) 3D Reference Object '
    + 'Library, derived from the NLM Visible Human Project. Licensed CC BY 4.0.',
  href: 'https://humanatlas.io/',
  license: 'CC BY 4.0',
  licenseHref: 'https://creativecommons.org/licenses/by/4.0/',
});
