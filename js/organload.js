/**
 * organload.js — OWNER: cod-E. Loads the exported HRA organ .glb files for js/organs.js.
 * No state but the load cache, no clocks, no Math.random, no RAF.
 *
 * Geometry is decimated from the Human Reference Atlas (HuBMAP) by tools/blender/convert.py.
 * The CC-BY 4.0 credit is a licence CONDITION: rendered by the #credit footer in
 * anatomy3d.html, word-for-word identical to ANATOMY.md 6.1.
 *
 * THREE THINGS THAT BITE:
 * 1. COLOUR IS IN COLOR_0, AND BOTH DIRECTIONS BITE. Per-part colour ships as a vertex
 *    attribute (the heart has five zones). A material WITHOUT vertexColors ignores it and
 *    renders the organ in material.color — white. A material WITH it over a geometry that has
 *    no colour attribute renders black. So: use tissueMaterial(), and this module synthesises
 *    a white COLOR_0 for anything arriving without one. record.colorZones catches a silently
 *    lost per-part bake (1 zone = flat blob).
 * 2. ONE BODY FRAME. Every HRA model is registered to it and export_yup already lands them in
 *    the page's +x left / +y up / +z front convention, so relative placement is correct and
 *    free. Only the uniform offsetY/scale are applied. Never move one organ alone.
 * 3. FINISH IS GLOSSY AND SATURATED, not matte. An earlier direction said otherwise; withdrawn.
 *
 * FRAMING. The assembled body is exactly 1.83 units tall (skin.glb spans y -0.915..+0.915),
 * centred at y = 0, against the retired procedural body's 2.27 and a camera that sees 3.481 —
 * so organs.js applies 2.27/1.83 = 1.24 as BODY_FIT. The models' own mid-body origin is what
 * the page wants: origin-at-the-sternal-notch would centre the body at -0.605 against a camera
 * looking at +0.15 and drop the legs off frame. BODY_Y_OFFSET is kept for anyone who wants the
 * page's declared convention; the assembly passes offsetY 0.
 *
 * DETERMINISM. loadOrgans resolves in MANIFEST order however the network reorders arrivals.
 * Positions must never come from a loaded bounding box — see the note in organs.js.
 *
 * @typedef {object} OrganRecord
 * @property {string} id
 * @property {object} geometry       BufferGeometry, body frame, metres
 * @property {boolean} placeholder   true until the real glb lands
 * @property {number[]} center       bounding-box centre [x,y,z]
 * @property {number[]} size         bounding-box size [w,h,d]
 * @property {number} triangles
 * @property {boolean} vertexColors  false if COLOR_0 was synthesised rather than baked
 * @property {number} colorZones     distinct COLOR_0 values (1 = flat, so the bake was lost)
 * @property {string|null} url
 * @property {Error|null} error      set when the glb failed and the placeholder stands
 */

/** Scene units per centimetre. 1 unit = 1 metre, matching the HRA models. */
export const CM = 0.01;

/** HRA mid-body origin -> the page's sternal-notch origin. Derived from the 1.83 m body and
 *  the landmark table, then checked: brain +22.5 cm (table +22), lungs -6.2 (-8), heart -12.9
 *  (-11). The assembly does not use it. */
export const BODY_Y_OFFSET = -0.605;

/** Footprints in cm, MEASURED from the committed glbs, not authored from an anatomy table.
 *
 *  MEASURE IN WORLD SPACE. GLTFLoader applies node matrices and flattenScene bakes them in, so
 *  the loader reports world-space bounds — but a glb's accessor min/max are LOCAL, and the two
 *  disagree for any file carrying a node transform. Reading accessors made the three Z-Anatomy
 *  meshes look rotated and shifted sideways when they were neither; only
 *  `frames.py`, which multiplies by matrix_world, tells the truth. Regenerate with:
 *      Blender --background --python tools/blender/frames.py -- assets/organs/*.glb
 *  and map Blender (x, y, z) -> page (x, z, -y).
 *  `/tools/organload-check.html` prints new ones in exactly this form. */
export const MEASURED_BOUNDS = Object.freeze({
  digestive: { at: [1.3, 19.6, 2.6], box: [26, 47, 22.6] },
  dna: { at: [0, 0, 0], box: [3.1, 28, 3.1] },
  endocrine: { at: [0.6, 46.3, -0.9], box: [20.7, 46.9, 12] },
  hands: { at: [0, 26.1, 2], box: [66.9, 70.7, 15.8] },
  heart: { at: [1.9, 47.6, 3.8], box: [12.4, 10.6, 10.5] },
  immune: { at: [-0.1, 36.8, -1], box: [36.2, 59, 14.7] },
  liver: { at: [-3.8, 36.7, 1.4], box: [18.9, 17.2, 19.7] },
  lungs: { at: [0, 52.3, 1.1], box: [26.1, 29.4, 18.6] },
  memory: { at: [0, 82.6, 0.3], box: [9.4, 7, 3.9] },
  nervous: { at: [0, 59.3, -0.1], box: [13.6, 61.8, 16.7] },
  reproductive: { at: [1.4, 4.9, 1.2], box: [18.7, 17.1, 11.1] },
  skeleton: { at: [0, 36.7, 0.1], box: [34.6, 72.5, 22.5] },
  skin: { at: [0, 0, -0.2], box: [104.7, 183, 31.7] },
});

const FALLBACK = { at: [0, 0, 0], box: [10, 10, 10] };

/** `url|offset|scale` -> {promise, settled}: keyed by both transforms, so callers wanting
 *  different framing cannot silently receive each other's geometry. */
const cache = new Map();
const inflight = new Set();
let loaderPromise = null;
let dracoLoader = null;

/** Vendored decoder and assets, resolved relative to THIS MODULE — never a CDN. */
const SITE_ROOT = new URL('../', import.meta.url);
const DRACO_PATH = new URL('vendor/draco/', SITE_ROOT).href;

/** A manifest value may be a url string or `{url, at, box}` overriding the footprint. */
function resolveEntry(id, value) {
  const e = typeof value === 'string' ? { url: value } : (value || {});
  const b = MEASURED_BOUNDS[id] || FALLBACK;
  return {
    url: e.url ? new URL(e.url, SITE_ROOT).href : null,
    at: e.at || b.at,
    box: e.box || b.box,
  };
}

/** Glossy, saturated tissue: wet specular, clearcoat for the serous film, warm emissive as
 *  cheap SSS. `vertexColors` is the point of it. No `transmission` — any nonzero value costs
 *  an extra full scene render every frame (BUILD-NOTES 12.9). */
export function tissueMaterial(THREE, overrides = {}) {
  return new THREE.MeshPhysicalMaterial({
    vertexColors: true,
    color: 0xffffff,            // multiplies COLOR_0; keep white or the bake is tinted
    roughness: 0.34,
    metalness: 0.0,
    clearcoat: 0.85,
    clearcoatRoughness: 0.12,
    sheen: 0.25,
    sheenColor: new THREE.Color(0xff8f7a),
    sheenRoughness: 0.6,
    emissive: new THREE.Color(0x2a0a0c),
    emissiveIntensity: 0.25,
    ...overrides,
  });
}

/** Flat white COLOR_0, so a `vertexColors: true` material can never render black. */
function whiten(THREE, geometry) {
  const n = geometry.getAttribute('position').count;
  geometry.setAttribute('color', new THREE.BufferAttribute(new Float32Array(n * 3).fill(1), 3));
}

/** Distinct COLOR_0 values; 1 means the per-part bake was lost and the organ is a flat blob. */
function countColorZones(geometry) {
  const a = geometry.getAttribute('color');
  if (!a) return 0;
  const seen = new Set();
  for (let i = 0; i < a.count && seen.size <= 64; i++) {
    seen.add(`${Math.round(a.getX(i) * 255)},${Math.round(a.getY(i) * 255)},`
      + `${Math.round(a.getZ(i) * 255)}`);
  }
  return seen.size;
}

/** Deliberately low-poly and NOT organ-shaped — a good-looking placeholder is one somebody
 *  leaves in. Carries white COLOR_0 so it shares the vertex-colour material. */
export function placeholderGeometry(THREE, id, bounds) {
  const b = bounds || MEASURED_BOUNDS[id] || FALLBACK;
  const g = new THREE.IcosahedronGeometry(0.5, 1);
  g.scale(b.box[0] * CM, b.box[1] * CM, b.box[2] * CM);
  g.translate(b.at[0] * CM, b.at[1] * CM, b.at[2] * CM);
  whiten(THREE, g);
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return g;
}

function record(THREE, id, geometry, url, placeholder, error, hadColor) {
  if (!geometry.boundingBox) geometry.computeBoundingBox();
  const size = new THREE.Vector3();
  const centre = new THREE.Vector3();
  geometry.boundingBox.getSize(size);
  geometry.boundingBox.getCenter(centre);
  const index = geometry.getIndex();
  const pos = geometry.getAttribute('position');
  return {
    id,
    geometry,
    placeholder,
    center: [centre.x, centre.y, centre.z],
    size: [size.x, size.y, size.z],
    triangles: index ? index.count / 3 : (pos ? pos.count / 3 : 0),
    vertexColors: !!hadColor,
    colorZones: countColorZones(geometry),
    url: url || null,
    error: error || null,
  };
}

/** Synchronous placeholder record. Safe on the very first frame. */
export function placeholderOrgan(THREE, id, value) {
  const e = resolveEntry(id, value);
  return record(THREE, id, placeholderGeometry(THREE, id, e), e.url, true, null, false);
}

/** Already-loaded record for `id`, or null. Never triggers a load. */
export function peek(id, manifest, offsetY = 0, scale = 1) {
  const e = resolveEntry(id, manifest[id]);
  const hit = e.url && cache.get(`${e.url}|${offsetY}|${scale}`);
  return (hit && hit.settled) || null;
}

/** Built once, and imported dynamically so importing this module costs the page nothing until
 *  an organ is actually wanted. */
function loaders() {
  if (loaderPromise) return loaderPromise;
  loaderPromise = Promise.all([
    import('three/addons/loaders/GLTFLoader.js'),
    import('three/addons/loaders/DRACOLoader.js'),
  ]).then(([{ GLTFLoader }, { DRACOLoader }]) => {
    dracoLoader = new DRACOLoader();
    dracoLoader.setDecoderPath(DRACO_PATH);        // our own origin
    dracoLoader.setDecoderConfig({ type: 'wasm' });
    const loader = new GLTFLoader();
    loader.setDRACOLoader(dracoLoader);
    return loader;
  });
  return loaderPromise;
}

/** Flatten a loaded scene to one geometry. convert.py joins every part, so this is normally
 *  the one-mesh fast path; a multi-mesh file must be baked down by world matrix or its parts
 *  land in the wrong places. Attributes are normalised first because `mergeGeometries` returns
 *  null SILENTLY on a mismatched attribute set — hence the assert. */
async function flattenScene(THREE, scene, id) {
  const meshes = [];
  scene.updateMatrixWorld(true);
  scene.traverse((n) => { if (n.isMesh && n.geometry) meshes.push(n); });
  if (!meshes.length) throw new Error(`organload: ${id} contains no meshes`);
  if (meshes.length === 1) {
    const g = meshes[0].geometry;
    g.applyMatrix4(meshes[0].matrixWorld);
    return g;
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

/** Load one organ, cached by url and framing. A failure RESOLVES to the placeholder with
 *  `.error` set; a missing organ must degrade, not take the page down.
 *  @returns {Promise<OrganRecord>} */
export function loadOrgan(THREE, id, value, offsetY = 0, scale = 1) {
  const e = resolveEntry(id, value);
  if (!e.url) return Promise.resolve(placeholderOrgan(THREE, id, value));
  const key = `${e.url}|${offsetY}|${scale}`;
  const hit = cache.get(key);
  if (hit) return hit.promise;

  const promise = loaders()
    .then((loader) => new Promise((res, rej) => loader.load(e.url, res, undefined, rej)))
    .then((gltf) => flattenScene(THREE, gltf.scene, id))
    .then((geometry) => {
      const hadColor = !!geometry.getAttribute('color');
      if (!hadColor) whiten(THREE, geometry);
      // The only two transforms, in this order, identical for every organ. Scaling after the
      // offset would move organs relative to each other and break the shared registration.
      if (scale !== 1) geometry.scale(scale, scale, scale);
      if (offsetY) geometry.translate(0, offsetY, 0);
      geometry.computeBoundingBox();
      geometry.computeBoundingSphere();
      return record(THREE, id, geometry, e.url, false, null, hadColor);
    })
    .catch((err) => {
      const fallback = placeholderOrgan(THREE, id, value);
      fallback.error = err instanceof Error ? err : new Error(String(err));
      return fallback;
    })
    .then((r) => {
      const slot = cache.get(key);
      if (slot) slot.settled = r;
      return r;
    });

  cache.set(key, { promise, settled: null });
  inflight.add(promise);
  promise.then(() => inflight.delete(promise), () => inflight.delete(promise));
  return promise;
}

/** Load the whole manifest in parallel. `onOrgan` fires per organ AS IT ARRIVES, in arrival
 *  order; the resolved map is always in manifest order.
 *  @returns {Promise<Object<string, OrganRecord>>} */
export function loadOrgans(THREE, manifest, options = {}) {
  const ids = Object.keys(manifest);
  const onOrgan = typeof options.onOrgan === 'function' ? options.onOrgan : null;
  const offsetY = options.offsetY || 0;
  const scale = options.scale === undefined ? 1 : options.scale;
  const jobs = ids.map((id) => loadOrgan(THREE, id, manifest[id], offsetY, scale).then((r) => {
    if (onOrgan) onOrgan(r);
    return r;
  }));
  return Promise.all(jobs).then((rs) => {
    const out = {};
    ids.forEach((id, i) => { out[id] = rs[i]; });
    return out;
  });
}

/** Resolves when every load started so far has settled. Immediate when nothing is in flight. */
export function ready() {
  return Promise.all(Array.from(inflight)).then(() => undefined);
}

/** Drop the cache and release the Draco workers. Geometries already handed out are NOT
 *  disposed — the page owns those once it has built meshes from them. */
export function disposeOrganCache() {
  cache.clear();
  inflight.clear();
  if (dracoLoader) dracoLoader.dispose();
  dracoLoader = null;
  loaderPromise = null;
}
