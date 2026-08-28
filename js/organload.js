/**
 * organload.js — OWNER: cod-E.  Loads the Blender-built organ .glb files for the anatomy page.
 *
 * Responsibility: turn a manifest of organ ids -> .glb urls into `BufferGeometry`, from OUR OWN
 * ORIGIN, with a synchronous placeholder available the instant the page asks so nothing has to
 * wait on the network. No state beyond the load cache, no clocks, no `Math.random`, no RAF.
 *
 * WHY A LOADER AT ALL: BUILD-NOTES section 12.11 moved organ modelling into Blender. The
 * no-model-files rule was amended, not broken — a committed .glb served from our own origin is
 * still fully self-contained. What stays forbidden is fetching from third parties, so the Draco
 * decoder is resolved from `vendor/draco/` relative to THIS MODULE, never a CDN.
 *
 * THE ASYNC PROBLEM, AND HOW THIS SOLVES IT
 * Organ load is async but the opening sequence and the `?test=1` determinism hook are not
 * allowed to break while it runs. So there are two entry points:
 *
 *   placeholders(THREE, manifest)   -> synchronous. A complete, correctly-sized, correctly-sited
 *                                      record for every organ in the manifest, ready to build
 *                                      meshes from on the very first frame.
 *   loadOrgans(THREE, manifest, {onOrgan})
 *                                   -> Promise of the real records; `onOrgan` fires per organ as
 *                                      it arrives so the page can swap them in one at a time.
 *
 * Placeholders use each organ's real body-frame bounding box, so a swap-in changes the SHAPE of
 * an organ, never its size or position — no pop, no re-layout, and the label anchors do not move.
 *
 * DETERMINISM: `loadOrgans` resolves its map in MANIFEST ORDER regardless of which glb arrives
 * first, and every geometry is a fixed committed file, so two page loads produce identical
 * geometry by construction. `onOrgan` necessarily fires in arrival order — a `?test=1` run
 * should `await ready()` (or await the `loadOrgans` promise) before snapshotting, and then it is
 * looking at the same meshes every time.
 *
 * @typedef {object} OrganRecord
 * @property {string} id                organ id, as keyed in the manifest
 * @property {object} geometry          THREE.BufferGeometry, body frame, scene units (cm * 0.01)
 * @property {boolean} placeholder      true while this is the stand-in, false once the glb landed
 * @property {number[]} center          bounding-box centre [x, y, z] in scene units
 * @property {number[]} size            bounding-box size [w, h, d] in scene units
 * @property {number} triangles         indexed triangle count
 * @property {boolean} vertexColors     whether the geometry carries a COLOR_0 attribute
 * @property {string|null} url          resolved glb url, or null for a bare placeholder
 * @property {Error|null} error         set if the glb failed to load and the placeholder stands
 */

/** Scene units per centimetre — fixed by BUILD-NOTES section 12.2. */
export const CM = 0.01;

/** The organs this module ships geometry for. Ids match the page's organ registry. */
export const DEFAULT_MANIFEST = Object.freeze({
  heart: 'assets/organs/heart.glb',
  immune: 'assets/organs/immune.glb',
  endocrine: 'assets/organs/endocrine.glb',
  reproductive: 'assets/organs/reproductive.glb',
});

/**
 * Body-frame bounding boxes in CENTIMETRES, from ANATOMY-REFERENCE.md section 16, used to size
 * and site the placeholders. `box` is [width(x), height(y), depth(z)]; `at` is the centre.
 * A manifest entry may override either (see `resolveEntry`), and an unknown id falls back to a
 * modest blob at the origin rather than throwing — the page must never fail to render.
 */
export const ORGAN_BOUNDS = Object.freeze({
  heart: { at: [1.5, -11, 2], box: [8.5, 12, 6] },
  immune: { at: [0, -22, -2], box: [40, 72, 16] },
  endocrine: { at: [2, -4, -2], box: [17, 52, 15] },
  reproductive: { at: [0, -46, -2], box: [27, 14, 15] },
  brain: { at: [0, 22, -1], box: [14, 9.5, 16.5] },
  lungs: { at: [0, -8, -1], box: [26, 25, 15] },
  liver: { at: [-6, -17, 1], box: [22, 16, 11] },
  digestive: { at: [0, -30, 4], box: [26, 30, 14] },
  kidneys: { at: [0, -27, -8], box: [17, 11, 3] },
  skeleton: { at: [0, -14, -4], box: [30, 70, 24] },
  nervous: { at: [0, 0, -6], box: [24, 60, 14] },
  memory: { at: [0, 17.5, -2], box: [9, 4, 5] },
  hands: { at: [0, -30, 2], box: [46, 20, 8] },
  skin: { at: [0, -20, 0], box: [40, 80, 24] },
  dna: { at: [0, -10, -10], box: [6, 30, 6] },
});

const FALLBACK_BOUNDS = { at: [0, 0, 0], box: [8, 8, 8] };

/** url -> Promise<OrganRecord>. Keyed by RESOLVED url so two manifests naming the same file
 *  share one fetch. */
const cache = new Map();
/** In-flight loads, so `ready()` can be awaited without holding the caller's promise. */
const inflight = new Set();

let loaderPromise = null;
let gltfLoader = null;
let dracoLoader = null;

/** Where our vendored decoder and assets live, relative to this module — never a CDN. */
const SITE_ROOT = new URL('../', import.meta.url);
const DRACO_PATH = new URL('vendor/draco/', SITE_ROOT).href;

function resolveUrl(url) {
  return new URL(url, SITE_ROOT).href;
}

/** A manifest value may be a bare url string or `{url, at, box}` overriding the bounds table. */
function resolveEntry(id, value) {
  const entry = typeof value === 'string' ? { url: value } : (value || {});
  const bounds = ORGAN_BOUNDS[id] || FALLBACK_BOUNDS;
  return {
    url: entry.url ? resolveUrl(entry.url) : null,
    at: entry.at || bounds.at,
    box: entry.box || bounds.box,
  };
}

/* ------------------------------------------------------------------ synchronous placeholders */

/**
 * A cheap stand-in with the organ's real footprint: a rounded box (an octahedron-ish icosphere
 * squashed to the bounding box) so it reads as "an organ is here, still loading" rather than as
 * a finished shape someone might mistake for the model.
 *
 * Deliberately low-poly and deliberately NOT organ-specific: making a good-looking placeholder
 * would invite leaving it in.
 *
 * @param {object} THREE the three.js namespace (passed in; this module does not import it)
 * @param {string} id
 * @param {{at?: number[], box?: number[]}} [bounds]
 * @returns {object} THREE.BufferGeometry, already sited in the body frame in scene units
 */
export function placeholderGeometry(THREE, id, bounds) {
  const b = bounds || ORGAN_BOUNDS[id] || FALLBACK_BOUNDS;
  const geometry = new THREE.IcosahedronGeometry(0.5, 1);
  geometry.scale(b.box[0] * CM, b.box[1] * CM, b.box[2] * CM);
  geometry.translate(b.at[0] * CM, b.at[1] * CM, b.at[2] * CM);
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
  return geometry;
}

function recordFromGeometry(THREE, id, geometry, url, placeholder, error) {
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
    vertexColors: !!geometry.getAttribute('color'),
    url: url || null,
    error: error || null,
  };
}

/**
 * Synchronous placeholder record for one organ. Safe to call on the very first frame.
 * @returns {OrganRecord}
 */
export function placeholderOrgan(THREE, id, value) {
  const entry = resolveEntry(id, value);
  const geometry = placeholderGeometry(THREE, id, entry);
  return recordFromGeometry(THREE, id, geometry, entry.url, true, null);
}

/**
 * Synchronous placeholder records for a whole manifest, in manifest order.
 * @returns {Object<string, OrganRecord>}
 */
export function placeholders(THREE, manifest = DEFAULT_MANIFEST) {
  const out = {};
  for (const id of Object.keys(manifest)) out[id] = placeholderOrgan(THREE, id, manifest[id]);
  return out;
}

/** Already-loaded record for `id`, or null. A synchronous peek — never triggers a load. */
export function peek(id, manifest = DEFAULT_MANIFEST) {
  const entry = resolveEntry(id, manifest[id]);
  const hit = entry.url && cache.get(entry.url);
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
 * Our organ files are a single mesh at identity, but a file with several meshes (or with node
 * transforms) has to be baked down or the parts land in the wrong places. Attributes are
 * normalised to position/normal/color first: `mergeGeometries` returns null — SILENTLY — when
 * one input carries an attribute another lacks (modeling-guide pitfall 11), so we assert.
 */
async function flattenScene(THREE, scene, id) {
  const meshes = [];
  scene.updateMatrixWorld(true);
  scene.traverse((node) => { if (node.isMesh && node.geometry) meshes.push(node); });
  if (!meshes.length) throw new Error(`organload: ${id} contains no meshes`);

  if (meshes.length === 1) {
    const geometry = meshes[0].geometry;
    geometry.applyMatrix4(meshes[0].matrixWorld);
    geometry.computeBoundingBox();
    geometry.computeBoundingSphere();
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
    if (anyColor && !g.getAttribute('color')) {
      const n = g.getAttribute('position').count;
      g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3).fill(1), 3));
    }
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
  merged.computeBoundingBox();
  merged.computeBoundingSphere();
  return merged;
}

/**
 * Load one organ. Cached by resolved url, so concurrent and repeat callers share one fetch.
 * A failure resolves — it does not reject — to the placeholder with `.error` set, because a
 * missing organ must degrade to a stand-in rather than take the page down.
 *
 * @returns {Promise<OrganRecord>}
 */
export function loadOrgan(THREE, id, value) {
  const entry = resolveEntry(id, value);
  if (!entry.url) return Promise.resolve(placeholderOrgan(THREE, id, value));

  const hit = cache.get(entry.url);
  if (hit) return hit.promise;

  const promise = loaders()
    .then((loader) => new Promise((resolve, reject) => {
      loader.load(entry.url, resolve, undefined, reject);
    }))
    .then((gltf) => flattenScene(THREE, gltf.scene, id))
    .then((geometry) => recordFromGeometry(THREE, id, geometry, entry.url, false, null))
    .catch((err) => {
      const fallback = placeholderOrgan(THREE, id, value);
      fallback.error = err instanceof Error ? err : new Error(String(err));
      return fallback;
    })
    .then((record) => {
      const slot = cache.get(entry.url);
      if (slot) slot.settled = record;
      return record;
    });

  cache.set(entry.url, { promise, settled: null });
  inflight.add(promise);
  promise.then(() => inflight.delete(promise), () => inflight.delete(promise));
  return promise;
}

/**
 * Load every organ in the manifest, in parallel.
 *
 * @param {object} THREE the three.js namespace
 * @param {Object<string, string|object>} [manifest]
 * @param {{onOrgan?: (record: OrganRecord) => void}} [options]
 *        `onOrgan` fires once per organ AS IT ARRIVES, so the page can swap each organ in on its
 *        own rather than waiting for the slowest file. It fires in arrival order; the resolved
 *        map is always in manifest order.
 * @returns {Promise<Object<string, OrganRecord>>}
 */
export function loadOrgans(THREE, manifest = DEFAULT_MANIFEST, options = {}) {
  const ids = Object.keys(manifest);
  const onOrgan = typeof options.onOrgan === 'function' ? options.onOrgan : null;
  const jobs = ids.map((id) => loadOrgan(THREE, id, manifest[id]).then((record) => {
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
