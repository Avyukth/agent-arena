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
 *   Positions are NOT in the pose: applyBodyplan() combines the plugin-only tetherDir with
 *   the general explodeDir so harness anatomy and the user's explode control stay additive.
 */
import { ORGANS } from './scene.js';
import { diffOrgans } from './diff.js';
import {
  CM, MEASURED_BOUNDS, loadOrgans, placeholderGeometry, tissueMaterial,
} from './organload.js';

/**
 * WHY THE ASYNC LOAD CANNOT BREAK DETERMINISM. `createOrgans` is synchronous, loading a .glb
 * is not, and `snapshot()` includes every organ's `mesh.position` — so a mesh that MOVED when
 * its file arrived would make two runs diverge on network timing alone.
 * The rule: POSITION IS NEVER A FUNCTION OF LOADING. `basePos` comes from `organTables()`, a
 * static table measured from the committed files, and is set on frame 0 for the placeholder.
 * When the glb lands only `mesh.geometry` is swapped, translated by -anchor so it sits exactly
 * where the placeholder did. Arrival order therefore touches nothing that is snapshotted, and
 * `ready()` needs no gate on the network.
 *
 * BODY_FIT: the assembled HRA body is exactly 1.83 units tall (skin.glb spans y -0.915..+0.915)
 * against the retired procedural body's 2.27, and scene.js's camera sees 3.481 units — so
 * 2.27/1.83 = 1.24 restores the previous framing rather than shrinking the body by a fifth.
 * `bodyScaleForMass` still multiplies it per harness. Nothing else is applied per organ.
 */
const BODY_FIT = 1.24;

/**
 * TWO FRAMES ARE IN PLAY, and this reconciles them.
 *
 * The nine HRA-sourced meshes (skin, nervous, lungs, heart, liver, digestive, reproductive,
 * brain, vasculature) are registered to the atlas body frame, origin at MID-BODY. The six
 * procedural ones — HRA has no skeleton, hands, thyroid gland or stomach, so those were built
 * by hand — were authored to the page's DECLARED frame from BUILD-NOTES 12.2, origin at the
 * STERNAL NOTCH. Both are correct by their own lights; they differ by one constant.
 *
 * That constant is 0.605 m, the same figure derived and checked for BODY_Y_OFFSET. Adding it
 * lands every procedural asset where it belongs: skeleton 0.046..0.742 (pelvis to shoulders,
 * against lungs topping out at 0.700), hands -0.164..0.617 (shoulder to mid-thigh), endocrine
 * 0.304..0.818 (pancreas to thyroid), immune -0.020..0.703 (inguinal to cervical nodes).
 * Before this the skeleton topped out at 0.137 — below the liver — which is what made the
 * ribcage sit under the abdominal organs at any tether.
 *
 * This is a bridge, not a feature. Each id leaves this table when its asset is rebuilt from
 * HRA or re-exported in the atlas frame.
 */
// THERE IS NO LONGER A FRAME CONVERSION ON THIS PAGE, and that is worth stating because there
// were two, and reconciling them was the hardest code here.
//
// Both are gone because both were fixed upstream, which is the right place:
//
//   Sternal-notch -> atlas, for skeleton and hands. They were the only assets built to the page's
//     declared 175 cm sternal-notch frame (BUILD-NOTES 12.2), so the conversion was a similarity
//     between two bodies of different heights: matching crown to crown gave scale 183/175 =
//     1.04571 and offset 0.915 - 0.31*1.04571 = 0.59083, with the feet landing at exactly -0.915
//     as the check.
//
//     That the assets really WERE sternal-notch framed was established from their contents, not
//     from the filename: rendered on its own, the old skeleton.glb put its clavicles at y =
//     -0.005 in its own frame — i.e. AT the notch, which is what the notch is — and its pubic
//     symphysis at -0.50, matching the landmark table's (0, -50, +4). That check is the reason
//     to believe the conversion rather than merely to have one, and it is the step to repeat if
//     a hand-framed asset ever appears again.
//
//     Both assets have since moved to Z-Anatomy, so the set emptied and the code went with it.
//     The derivation is kept here because it is the reasoning, not the constants, that would be
//     expensive to rediscover.
//
//   Z-Anatomy -> atlas, a pure 79.1 cm translation from anatomy/Z-REGISTRATION.md. This module
//     applied it for exactly one commit, while the three Z meshes still shipped in the raw Z
//     frame (measured centres skeleton +1.158, hands +1.052, lungs +1.314). convert.py now
//     applies it at build time — measured again after that landed: 0.367, 0.261, 0.523, which is
//     the same numbers arrived at by the better route. A page-side copy would now double it.
//
// So every mesh in assets/organs is already in the atlas frame, and the only thing left is the
// one asset that is in no frame at all.

/**
 * Assets in neither frame, which therefore need an explicit site rather than a conversion.
 *
 *  dna  tools/blender/dna.py builds the helix ORIGIN-CENTRED on purpose and says so: it expects
 *       the page to place it, and its comment still points at the retired LAYOUT.dna.pos
 *       ([0, 0.07, -0.29], "behind the thorax"). That layout is gone, so the site is restated
 *       here in the atlas frame: mid-thorax, behind the heart and lungs (which sit at y 0.476
 *       and 0.543). It is a metaphor organ, so this is a placement decision, not anatomy.
 */
const FRAME_FIX = {
  dna: [0, 0.50, -0.12],
};

/** Page organ id -> the file that carries it. Only ids whose filename differs need a line. */
const ORGAN_FILES = {};

/**
 * Anchors, footprints and the manifest, from the measured bounds of the committed files.
 * Built LAZILY on first use, never at module scope: organs.js and scene.js import each other,
 * so ORGANS is still in its temporal dead zone while this module evaluates. Reading it at the
 * top level threw "Cannot access 'ORGANS' before initialization" and left the page stuck on
 * its loading screen with a completely empty console.
 */
let tables = null;
function organTables() {
  if (tables) return tables;
  const at = {};
  const box = {};
  const manifest = {};
  const local = {};
  for (const id of ORGANS) {
    const file = ORGAN_FILES[id] || id;
    const b = MEASURED_BOUNDS[file] || { at: [0, 0, 0], box: [10, 10, 10] };
    const fix = FRAME_FIX[id] || [0, 0, 0];
    // where the loaded geometry's own centre sits...
    local[id] = [0, 1, 2].map((i) => b.at[i] * CM * BODY_FIT);
    // ...and where the mesh must sit. Identical now for every organ but dna.
    at[id] = [0, 1, 2].map((i) => (b.at[i] * CM + fix[i]) * BODY_FIT);
    box[id] = b.box.map((n) => n * CM * BODY_FIT);
    manifest[id] = "assets/organs/" + file + ".glb";
  }
  tables = { at, box, manifest, local };
  return tables;
}

/** Recentre a loaded organ onto its anchor, exactly once. The body and the compare ghost hold
 *  the SAME cached record, so whichever callback fires first must be the one that does it. */
function localise(rec) {
  if (!rec.localised) {
    const c = organTables().local[rec.id];
    rec.geometry.translate(-c[0], -c[1], -c[2]);
    rec.geometry.computeBoundingSphere();
    rec.localised = true;
  }
  return rec.geometry;
}

/**
 * Anatomical layout, front view, in scene units. `dir` is the user's general explode vector;
 * `tether` is the body-plan offset for the three detachable plugin organs. Keeping those
 * vectors separate lets a high-tether body read as an octopus without dismembering its core.
 * `anchor` is local to the organ and feeds the DOM label projection.
 */
export const LAYOUT = {
  skeleton:     { dir: [0, -0.18, -0.24] },
  heart:        { dir: [-1.65, 0.22, 0.9], tether: [-1.65, 0.22, 0.9] },
  lungs:        { dir: [-0.24, 0.2, 0.42] },
  liver:        { dir: [0.5, -0.04, 0.34] },
  hands:        { dir: [1.55, -0.12, 0.75], tether: [1.55, -0.12, 0.75] },
  digestive:    { dir: [0, -0.5, 0.45] },
  nervous:      { dir: [-1.05, 0.75, 0.75], tether: [-1.05, 0.75, 0.75] },
  immune:       { dir: [0.4, 0.18, 0.3] },
  memory:       { dir: [-0.48, 0.02, 0.36] },
  reproductive: { dir: [0, -0.62, 0.38] },
  endocrine:    { dir: [-0.38, 0.34, 0.32] },
  skin:         { dir: [0, 0, -0.08] },
  dna:          { dir: [0.14, -0.06, -0.5] },
};

const ORGAN_COLORS = {
  skeleton: 0xb9cbd7, heart: 0xff5f87, lungs: 0x67d9cf, liver: 0xd99a64,
  hands: 0xf4c86a, digestive: 0xf2a45f, nervous: 0x55d8ff, immune: 0x8de6be,
  memory: 0xc697ff, reproductive: 0xef83c7, endocrine: 0xffe17d,
  skin: 0x63e6d1, dna: 0x8da6ff,
};

const TAU = Math.PI * 2;
const CORONA_PER_ORGAN = 8;
const BODY_SCALE_MIN = 0.46;
const BODY_SCALE_SPAN = 0.78;

function clamp01(n) { return Math.min(1, Math.max(0, n)); }

/** Corona radius follows the organ's real footprint, so the halo fits whatever mesh landed
 *  instead of a table hand-tuned to the retired geometry. */
function coronaRadius(id) {
  const b = organTables().box[id] || [0.3, 0.3, 0.3];
  return Math.max(0.16, Math.max(b[0], b[1], b[2]) * 0.62);
}

function smooth01(n) {
  const u = clamp01(n);
  return u * u * (3 - 2 * u);
}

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

// The 13 procedural geometry builders that used to live here are gone. They were the
// approach that failed the naming test; every organ is now a committed .glb decimated from
// the Human Reference Atlas and loaded by js/organload.js. "$(place)" and "$(merge)" above survive
// because the skin armour shell still uses them.


// Anatomical colour now lives in the mesh (COLOR_0), so the material must not tint it: "$(color)"
// stays white and ORGAN_COLORS survives only as the page's identity accent for outlines,
// coronas and labels. Bone reads as bone by being less wet than viscera.
function organMaterial(THREE, id) {
  return tissueMaterial(THREE, id === 'skeleton'
    ? { roughness: 0.55, clearcoat: 0.25, emissive: new THREE.Color(0x14100a) }
    : {});
}

function addCompareOutline(THREE, mesh, id) {
  const outline = new THREE.Mesh(mesh.geometry, new THREE.MeshBasicMaterial({
    color: ORGAN_COLORS[id], transparent: true, opacity: 0,
    wireframe: true, depthWrite: false, depthTest: false,
    blending: THREE.AdditiveBlending,
  }));
  outline.scale.setScalar(1.045);
  outline.visible = false;
  outline.frustumCulled = false;
  outline.raycast = () => {};
  outline.renderOrder = 25;
  outline.name = `compare-outline:${id}`;
  mesh.add(outline);
  return outline;
}

function addSkinArmor(THREE, mesh) {
  const seamMaterial = new THREE.MeshStandardMaterial({
    color: 0x8ff5e4, emissive: 0x0b5e53, emissiveIntensity: 0.12,
    roughness: 0.34, metalness: 0.35, wireframe: true, transparent: true,
    opacity: 0, depthWrite: false, depthTest: false,
  });
  // Shares the skin mesh's geometry rather than owning a capsule, so it becomes the real body
  // silhouette the moment skin.glb lands (see the swap in createOrgans).
  const seams = new THREE.Mesh(mesh.geometry, seamMaterial);
  seams.scale.setScalar(1.018);
  seams.renderOrder = 21;
  seams.name = 'organ:skin:armor-seams';
  mesh.add(seams);

  // scene.js writes the skin's pose emissive before rendering. Until it supplies the exact
  // bodyplan value through userData.armor, this deterministic decoder keeps Phase 1 useful.
  mesh.userData.armor = null;
  mesh.userData.syncArmor = () => {
    const explicit = mesh.userData.armor;
    const armor = Number.isFinite(explicit)
      ? clamp01(explicit)
      // scene.js multiplies the pose channel by 1.7. Decode that deterministic fallback;
      // the small grade contribution is intentionally swallowed by the dead zone.
      : clamp01((mesh.material.emissiveIntensity / 1.7 - 0.035) / 0.34);
    const plating = Math.pow(armor, 1.15);
    mesh.userData.baseOpacity = 0.018 + plating * 0.7;
    mesh.material.opacity = mesh.userData.baseOpacity * finite(mesh.userData.compareDim, 1);
    mesh.material.roughness = 0.2 + armor * 0.46;
    mesh.material.metalness = 0.03 + armor * 0.5;
    mesh.material.transmission = (1 - armor) * 0.07;
    mesh.material.depthWrite = false;
    seams.material.opacity = Math.pow(armor, 1.25) * 0.88;
    seams.visible = armor > 0.04;
  };
  return seams;
}

function addTether(THREE, group, root, start) {
  const material = new THREE.MeshStandardMaterial({
    color: 0x8de6d3, emissive: 0x2dd4bf, emissiveIntensity: 0.8,
    roughness: 0.48, metalness: 0.08, transparent: true, opacity: 0.76,
    depthWrite: false, depthTest: false,
  });
  const tether = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 1, 6, 1), material);
  const origin = new THREE.Vector3(...start);
  const delta = new THREE.Vector3();
  const midpoint = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);
  tether.frustumCulled = false;
  tether.raycast = () => {};
  tether.renderOrder = 23;
  tether.name = `tether:${root.userData.organ}`;
  tether.userData.sync = () => {
    delta.copy(root.position).sub(origin);
    const length = delta.length();
    midpoint.copy(origin).addScaledVector(delta, 0.5);
    tether.position.copy(midpoint);
    if (length > 0.0001) {
      tether.scale.set(1, length, 1);
      tether.quaternion.setFromUnitVectors(up, delta.normalize());
    } else {
      tether.scale.setScalar(0);
      tether.quaternion.identity();
    }
  };
  group.add(tether);
  return tether;
}

function addCoronas(THREE, group, registry) {
  const count = ORGANS.length * CORONA_PER_ORGAN;
  const geometry = new THREE.OctahedronGeometry(0.022, 0);
  const material = new THREE.MeshBasicMaterial({
    color: 0xffffff, transparent: true, opacity: 0.78,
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

  // Fixed population; only instance scale changes. Each registry hook runs synchronously
  // when scene.js assigns that organ's pose material, before WebGL uploads this buffer.
  function syncOrgan(i) {
    const root = registry[i].mesh;
    const explicit = root.userData.coronaStrength;
    const strength = Number.isFinite(explicit)
      ? clamp01(explicit)
      : (registry[i].id === 'skin' ? 0 : clamp01((root.material.emissiveIntensity - 0.82) / 0.18));
    const compareDim = finite(root.userData.compareDim, 1);
    const radius = coronaRadius(registry[i].id);
    for (let j = 0; j < CORONA_PER_ORGAN; j++) {
      const angle = TAU * (j / CORONA_PER_ORGAN + i * 0.077);
      const ripple = 0.88 + (j % 3) * 0.09;
      position.set(
        root.position.x + Math.cos(angle) * radius * root.scale.x * ripple,
        root.position.y + Math.sin(angle * 2) * radius * 0.58 * root.scale.y,
        root.position.z + Math.sin(angle) * radius * 0.58 * root.scale.z,
      );
      const size = strength * compareDim * (0.72 + (j % 2) * 0.28);
      scale.setScalar(size);
      matrix.compose(position, rotation, scale);
      coronas.setMatrixAt(i * CORONA_PER_ORGAN + j, matrix);
    }
    coronas.instanceMatrix.needsUpdate = true;
  }
  for (let i = 0; i < registry.length; i++) registry[i].syncCorona = () => syncOrgan(i);
  group.add(coronas);
  return coronas;
}

function attachedObject(mesh, name) {
  let root = mesh;
  while (root.parent) root = root.parent;
  return root.getObjectByName?.(name) || null;
}

function syncOuterSkinPresentation(entry) {
  if (entry.id !== 'skin') return;
  let presentation = entry.outerSkinPresentation;
  if (!presentation?.shell?.parent) {
    const shell = attachedObject(entry.mesh, 'armor-shell');
    const seams = attachedObject(entry.mesh, 'armor-seams');
    if (!shell || !seams) return;
    presentation = { shell, seams };
    entry.outerSkinPresentation = presentation;
  }

  // scene.js builds its showcase shell from CapsuleGeometry(0.72, 0.82) inside a group squashed
  // to (1.08, 1, 0.68) and nudged +0.08 in y — all tuned for the retired stylised body. Now that
  // skin.glb is a real 1.83 m human silhouette, that capsule is the one thing making the page
  // read as "organs in a pill". scene.js is not ours to edit, but this hook has always been the
  // organ side of the skin's presentation, so it adopts the real geometry and neutralises the
  // capsule-era transform. Idempotent, and it re-runs for free when the glb swaps in.
  if (presentation.shell.geometry !== entry.mesh.geometry
      && entry.mesh.geometry.getAttribute('position').count > 200) {
    presentation.shell.geometry = entry.mesh.geometry;
    presentation.seams.geometry = entry.mesh.geometry;
    presentation.shell.position.y = 0;
    presentation.seams.position.y = 0;
    const shellGroup = presentation.shell.parent;
    if (shellGroup && shellGroup.scale) shellGroup.scale.set(1, 1, 1);
  }

  const armor = clamp01(finite(entry.mesh.userData.armor, 0));
  const plated = smooth01(armor);
  const direction = entry.explodeDir;
  const dx = entry.mesh.position.x - entry.basePos[0];
  const dy = entry.mesh.position.y - entry.basePos[1];
  const dz = entry.mesh.position.z - entry.basePos[2];
  const directionLengthSq = direction[0] * direction[0]
    + direction[1] * direction[1]
    + direction[2] * direction[2];
  const totalOffset = directionLengthSq > 0.000001
    ? Math.max(0, (dx * direction[0] + dy * direction[1] + dz * direction[2]) / directionLengthSq)
    : 0;
  const opened = smooth01(totalOffset / 1.1);
  const compareDim = finite(entry.mesh.userData.compareDim, 1);
  const shellFade = 1 - opened * 0.95;

  // scene.js owns the showcase shell, but the organ skin owns its anatomical state. The
  // shell is reset from armor immediately before this synchronous pose hook runs, so these
  // assignments remain an idempotent function of the current skin position and armor.
  presentation.shell.material.opacity = (0.025 + plated * 0.95) * shellFade * compareDim;
  presentation.seams.material.opacity = plated * 0.76 * (1 - opened * 0.18) * compareDim;
  presentation.seams.visible = plated > 0.002;
  entry.mesh.material.opacity = finite(entry.mesh.userData.baseOpacity, 0.1)
    * shellFade * compareDim;
}

function setMainCompare(entry, active, differs, pulse = 1, color = null) {
  const selected = active && differs;
  const dim = active && !differs ? 0.4 : 1;
  const material = entry.mesh.material;
  entry.mesh.userData.compareActive = active;
  entry.mesh.userData.compareDim = dim;
  entry.mesh.userData.differs = selected;

  if (entry.id === 'skin') {
    entry.mesh.userData.syncArmor?.();
    syncOuterSkinPresentation(entry);
  } else {
    const transparent = dim < 1;
    if (material.transparent !== transparent) {
      material.transparent = transparent;
      material.needsUpdate = true;
    }
    material.opacity = dim;
    material.depthWrite = !transparent;
  }

  const outline = entry.parts.outline;
  if (outline) {
    outline.visible = selected;
    if (color) outline.material.color.copy(color);
    outline.material.opacity = selected ? 0.46 + clamp01(pulse) * 0.32 : 0;
  }
  if (entry.tether) entry.tether.material.opacity = 0.76 * dim;
  entry.syncCorona?.();
}

function bindPoseUpdates(entry, bodyRoot, syncOuterSkin = true) {
  const material = entry.mesh.material;
  let emissiveIntensity = material.emissiveIntensity;
  entry.syncVisuals = () => {
    if (entry.id === 'skin') {
      // The skin scale pose channel is the body's mass channel. Promote it to the common
      // anatomical root so positions, organs, labels, tethers and coronas grow together,
      // then leave the skin at unit local scale to avoid applying mass twice.
      const scale = Number.isFinite(entry.mesh.scale.x) ? entry.mesh.scale.x : 1;
      bodyRoot.scale.setScalar(Math.min(1.3, Math.max(0.45, scale)));
      bodyRoot.userData.bodyScale = bodyRoot.scale.x;
      entry.mesh.scale.setScalar(1);
    }
    entry.mesh.userData.syncArmor?.();
    if (syncOuterSkin) syncOuterSkinPresentation(entry);
    if (entry.parts.outline) {
      const ghostRoot = entry.compareGhostRoot
        || attachedObject(entry.mesh, 'compare-ghost-root');
      if (ghostRoot) entry.compareGhostRoot = ghostRoot;
      if ((!ghostRoot || !ghostRoot.visible) && entry.mesh.userData.compareActive) {
        setMainCompare(entry, false, false);
      }
    }
    entry.tether?.userData.sync?.();
    entry.syncCorona?.();
  };
  // The frozen scene seam assigns scale, position, then emissive. Using the last assignment
  // as a synchronous commit point updates every derived part before renderer traversal;
  // onBeforeRender buffer/transform writes would appear one GPU frame late.
  Object.defineProperty(material, 'emissiveIntensity', {
    configurable: true,
    enumerable: true,
    get() { return emissiveIntensity; },
    set(value) { emissiveIntensity = value; entry.syncVisuals(); },
  });
}

function positionRegistry(registry, bodyplan, explode = 0) {
  const tether = clamp01(finite(bodyplan?.tether, 0));
  const userExplode = Math.min(2, Math.max(0, finite(explode, 0)));
  for (let i = 0; i < registry.length; i++) {
    const entry = registry[i];
    entry.mesh.position.set(
      entry.basePos[0] + entry.tetherDir[0] * tether * 0.42 + entry.explodeDir[0] * userExplode * 1.1,
      entry.basePos[1] + entry.tetherDir[1] * tether * 0.42 + entry.explodeDir[1] * userExplode * 1.1,
      entry.basePos[2] + entry.tetherDir[2] * tether * 0.42 + entry.explodeDir[2] * userExplode * 1.1,
    );
    entry.tether?.userData.sync?.();
  }
}

/**
 * Build the organ meshes once.
 * @param {object} THREE  the three.js namespace (scene.js passes it so this module has no import)
 * @returns {{group: object, bodyRoot: object,
 * registry: Array<{id:string, mesh:object, basePos:number[], explodeDir:number[],
 * tetherDir:number[], labelAnchor:object, parts:object, coronaRange:number[]}>, coronas:object,
 * applyBodyplan:Function, updateCompare:Function}}
 */
export function createOrgans(THREE) {
  const group = new THREE.Group();
  const bodyRoot = new THREE.Group();
  const registry = [];
  group.name = 'organ-system';
  bodyRoot.name = 'organ-body-root';
  bodyRoot.userData.bodyScale = 1;
  group.add(bodyRoot);
  for (const id of ORGANS) {
    const l = LAYOUT[id];
    const material = id === 'skin'
      ? new THREE.MeshPhysicalMaterial({
        color: ORGAN_COLORS.skin, emissive: 0x061713, emissiveIntensity: 0.1,
        roughness: 0.28, metalness: 0, transparent: true, opacity: 0.1,
        transmission: 0.04, thickness: 0.08, side: THREE.DoubleSide, depthWrite: false,
      })
      : organMaterial(THREE, id);
    // Placeholder on frame 0: the organ's real footprint, at its real anchor, but local-origin
    // so `mesh.position` alone carries the placement — see the determinism note at the top.
    const box = organTables().box[id];
    const anchor = organTables().at[id];
    const mesh = new THREE.Mesh(
      placeholderGeometry(THREE, id, { at: [0, 0, 0], box: box.map((n) => n / CM) }), material,
    );
    mesh.position.set(anchor[0], anchor[1], anchor[2]);
    mesh.userData.organ = id;
    mesh.name = `organ:${id}`;
    const labelAnchor = new THREE.Object3D();
    // Label sits at the organ's own top-front corner, so it tracks whatever geometry lands.
    labelAnchor.position.set(box[0] * 0.32, box[1] * 0.46, box[2] * 0.4);
    labelAnchor.name = `label:${id}`;
    mesh.add(labelAnchor);
    const parts = {};
    if (id === 'skin') {
      mesh.renderOrder = 20;
      parts.shell = mesh;
      parts.armor = addSkinArmor(THREE, mesh);
    }
    parts.outline = addCompareOutline(THREE, mesh, id);
    bodyRoot.add(mesh);
    registry.push({
      id, mesh, basePos: anchor.slice(), explodeDir: l.dir.slice(),
      tetherDir: (l.tether || [0, 0, 0]).slice(), labelAnchor, parts,
      coronaRange: null, tether: null,
    });
  }

  // Swap the real geometry in as each file lands. Only `geometry` changes — never a position,
  // never a material, never the registry shape — so nothing a snapshot can see depends on the
  // order these arrive in. A file that fails resolves to its placeholder and simply stays.
  const loading = loadOrgans(THREE, organTables().manifest, {
    scale: BODY_FIT,
    onOrgan(rec) {
      if (rec.placeholder) return;
      const entry = registry[ORGANS.indexOf(rec.id)];
      if (!entry) return;
      const geometry = localise(rec);
      const old = entry.mesh.geometry;
      entry.mesh.geometry = geometry;
      if (entry.parts.outline) entry.parts.outline.geometry = geometry;
      if (entry.parts.shell) entry.parts.shell.geometry = geometry;
      if (entry.parts.armor) entry.parts.armor.geometry = geometry;
      if (old !== geometry) old.dispose();
      entry.syncVisuals?.();
    },
  });

  const coronas = addCoronas(THREE, bodyRoot, registry);
  for (const id of ['heart', 'hands', 'nervous']) {
    const entry = registry[ORGANS.indexOf(id)];
    entry.tether = addTether(THREE, bodyRoot, entry.mesh, entry.basePos);
  }
  for (const entry of registry) bindPoseUpdates(entry, bodyRoot);

  function applyBodyplan(bodyplan, explode = 0) {
    const mass = clamp01(finite(bodyplan?.mass, 0.5));
    bodyRoot.scale.setScalar(bodyScaleForMass(mass));
    bodyRoot.userData.bodyScale = bodyRoot.scale.x;
    const skin = registry[ORGANS.indexOf('skin')];
    skin.mesh.scale.setScalar(1);
    skin.mesh.userData.armor = clamp01(finite(bodyplan?.armor, 0.3));
    skin.mesh.userData.syncArmor();
    positionRegistry(registry, bodyplan, explode);
  }

  function updateCompare(data, harnessA, harnessB, t = 0) {
    const active = !!data?.byHarness?.[harnessB] && harnessA !== harnessB;
    const differences = diffOrgans(data, harnessA, harnessB);
    const primaryColor = new THREE.Color(data?.byHarness?.[harnessA]?.color || '#ffffff');
    const pulseT = finite(t, 0);
    for (let i = 0; i < registry.length; i++) {
      const entry = registry[i];
      const differs = active && !!differences[entry.id]?.differs;
      const pulse = differs ? 0.72 + Math.sin(pulseT * 4.8 + i * 0.37) * 0.25 : 0;
      setMainCompare(entry, active, differs, pulse, primaryColor);
    }
    return differences;
  }

  Object.defineProperty(group.userData, 'registry', { value: registry, enumerable: false });
  group.userData.applyBodyplan = applyBodyplan;
  group.userData.updateCompare = updateCompare;
  group.userData.organsLoaded = loading;
  return { group, bodyRoot, registry, coronas, applyBodyplan, updateCompare, loading };
}

const GRADE_POSE = {
  exceptional: { scale: 1.18, emissive: 1, corona: 1 },
  developed:   { scale: 1, emissive: 0.48, corona: 0 },
  basic:       { scale: 0.72, emissive: 0.18, corona: 0 },
  vestigial:   { scale: 0.42, emissive: 0.05, corona: 0 },
};

function finite(n, fallback) { return typeof n === 'number' && Number.isFinite(n) ? n : fallback; }

function logUnit(value, lo, hi) {
  const safe = Math.min(hi, Math.max(lo, finite(value, lo)));
  return Math.log(safe / lo) / Math.log(hi / lo);
}

function metricValue(metrics, key) {
  return key === 'providers.n' ? metrics?.providers?.n : metrics?.[key];
}

/** Log-normalize a numeric metric against every harness present in the payload. */
function metricUnit(data, key, value) {
  let lo = Infinity;
  let hi = -Infinity;
  for (const candidate of data?.harnesses || []) {
    const metric = metricValue(candidate?.metricsNum, key);
    if (typeof metric !== 'number' || !Number.isFinite(metric) || metric <= 0) continue;
    lo = Math.min(lo, metric);
    hi = Math.max(hi, metric);
  }
  if (!Number.isFinite(lo) || !Number.isFinite(hi) || hi <= lo) return 0.5;
  return logUnit(value, lo, hi);
}

function bodyScaleForMass(mass) {
  return BODY_SCALE_MIN + clamp01(mass) * BODY_SCALE_SPAN;
}

/**
 * The per-harness target pose: grades + metrics + bodyplan, combined.
 * @param {object} data     the DATA payload (arrays + byHarness/byOrgan maps)
 * @param {string} harness  canonical slug
 * @returns {number[]}      length ORGANS.length * 3, see POSE LAYOUT above
 */
export function targetPose(data, harness) {
  const out = new Array(ORGANS.length * 3).fill(0);
  const h = data?.byHarness?.[harness] || {};
  const metrics = h.metricsNum || {};
  const bodyplan = h.bodyplan || {};

  // Layer 1 — BODYPLAN. The deliberately wide 0.58..1.24 range makes Kimi read small
  // before any organ-level grade is considered. The value rides in skin.scale and is
  // promoted by createOrgans() to the common body root: positions and organs grow together.
  // `mass` is curated from log-LOC; raw locK is only a fallback for older payloads.
  const fallbackMass = 0.15 + metricUnit(data, 'locK', metrics.locK) * 0.85;
  const mass = clamp01(finite(bodyplan.mass, fallbackMass));
  const bodyScale = bodyScaleForMass(mass);
  const armor = clamp01(finite(bodyplan.armor, 0.3));

  // Layer 2 — METRICS. Extrema come from the complete payload so newly dissected harnesses
  // automatically participate. Log normalization keeps the resulting 0.4x..2.2x hands in
  // frame. Hooks modulate neural brightness; life.js reads the same metric for pulse cadence.
  const handsScale = 0.4 + metricUnit(data, 'tools', metrics.tools) * 1.8;
  const skeletonScale = 0.62 + metricUnit(data, 'locK', metrics.locK) * 0.83;
  const endocrineScale = 0.55 + metricUnit(data, 'providers.n', metrics.providers?.n) * 1;
  const hooksUnit = metricUnit(data, 'hooks', metrics.hooks);
  const smallAperture = bodyplan.aperture === 'small';

  for (let i = 0; i < ORGANS.length; i++) {
    const id = ORGANS[i];
    const grade = GRADE_POSE[data?.grades?.[id]?.[harness]] || GRADE_POSE.developed;
    let metricScale = 1;
    if (id === 'hands') metricScale = handsScale;
    if (id === 'skeleton') metricScale = skeletonScale;
    if (id === 'endocrine') metricScale = endocrineScale;
    if (id === 'digestive' && smallAperture) metricScale *= 0.64;

    // Layer 3 — GRADES. Multiplication happens last on purpose: widening bodyplan/metric
    // ranges remains the first lever if a morph ever feels too samey.
    const maxScale = id === 'hands' ? 2.2 : 2.9;
    out[i * 3] = id === 'skin'
      ? bodyScale
      : Math.min(maxScale, Math.max(0.24, metricScale * grade.scale));
    out[i * 3 + 1] = id === 'skin'
      // Keep even Codex below the bloom threshold: armor should read as a dark plated
      // surface with crisp seams, not as a featureless glowing capsule.
      ? Math.min(0.44, 0.02 + armor * 0.34 + grade.emissive * 0.03)
      : (id === 'nervous' ? Math.min(1, grade.emissive * (0.84 + hooksUnit * 0.16)) : grade.emissive);
    out[i * 3 + 2] = grade.corona;
  }
  return out;
}

/**
 * Wireframe ghost of harness B. `update` applies B's complete target pose, body mass,
 * armor-weighted shell, plugin-only base tethers and user explode. Diff emphasis comes
 * exclusively from diffOrgans(), shared with the HUD; no corona pool is constructed here.
 */
export function createGhost(THREE) {
  const group = new THREE.Group();
  const bodyRoot = new THREE.Group();
  const registry = [];
  let mainRegistry = null;
  group.name = 'compare-ghost';
  group.visible = false;
  bodyRoot.name = 'compare-ghost-body-root';
  group.add(bodyRoot);
  for (const id of ORGANS) {
    const l = LAYOUT[id];
    // MeshStandardMaterial is already one of the three shared archetypes used by the body.
    // Its emissive channel keeps the outline legible under the dark studio rig and matches
    // scene.js's frozen ghost-material contract.
    const material = new THREE.MeshStandardMaterial({
      color: 0xffffff, emissive: 0xffffff, emissiveIntensity: 0.08,
      roughness: 0.46, metalness: 0.08, wireframe: true,
      transparent: true, opacity: 0.28, depthWrite: false, depthTest: false,
    });
    // The ghost is a wireframe of the SAME organ, so it shares the body's anchors and its
    // loaded geometry and must not diverge from it.
    const anchor = organTables().at[id];
    const mesh = new THREE.Mesh(placeholderGeometry(THREE, id, {
      at: [0, 0, 0], box: organTables().box[id].map((n) => n / CM),
    }), material);
    mesh.position.set(anchor[0], anchor[1], anchor[2]);
    mesh.userData.organ = id;
    mesh.name = `ghost:${id}`;
    mesh.renderOrder = 18;
    mesh.raycast = () => {};
    const parts = {};
    bodyRoot.add(mesh);
    registry.push({
      id, mesh, basePos: anchor.slice(), explodeDir: l.dir.slice(),
      tetherDir: (l.tether || [0, 0, 0]).slice(), labelAnchor: mesh,
      parts, coronaRange: null, tether: null,
    });
  }
  loadOrgans(THREE, organTables().manifest, {
    scale: BODY_FIT,
    onOrgan(rec) {
      if (rec.placeholder) return;
      const entry = registry[ORGANS.indexOf(rec.id)];
      if (!entry) return;
      const geometry = localise(rec);
      const old = entry.mesh.geometry;
      entry.mesh.geometry = geometry;
      if (old !== geometry) old.dispose();
    },
  });
  for (const id of ['heart', 'hands', 'nervous']) {
    const entry = registry[ORGANS.indexOf(id)];
    entry.tether = addTether(THREE, bodyRoot, entry.mesh, entry.basePos);
    entry.tether.name = `ghost-tether:${id}`;
    entry.tether.renderOrder = 19;
  }

  function resolveMainRegistry(mesh) {
    if (mainRegistry?.[0]?.mesh?.parent) return mainRegistry;
    const organSystem = attachedObject(mesh, 'organ-system');
    const candidate = organSystem?.userData?.registry;
    mainRegistry = Array.isArray(candidate) ? candidate : null;
    return mainRegistry;
  }

  // The current scene loop drives the public registry directly to avoid adding another
  // abstraction to its hot path. These accessors keep compare emphasis with the organ
  // builder that owns the outlines: the scene supplies diffOrgans-derived flags and pulse
  // opacity, and the corresponding primary organ mirrors them synchronously.
  for (let i = 0; i < registry.length; i++) {
    const entry = registry[i];
    const material = entry.mesh.material;
    let differs = false;
    let opacity = material.opacity;
    const syncPrimary = () => {
      const primary = resolveMainRegistry(entry.mesh)?.[i];
      if (!primary) return;
      const color = primary.mesh.material.emissive || primary.mesh.material.color;
      setMainCompare(primary, true, differs, clamp01(opacity / 0.72), color);
    };
    Object.defineProperty(entry.mesh.userData, 'differs', {
      configurable: true,
      enumerable: true,
      get() { return differs; },
      set(value) { differs = !!value; syncPrimary(); },
    });
    Object.defineProperty(material, 'opacity', {
      configurable: true,
      enumerable: true,
      get() { return opacity; },
      set(value) { opacity = finite(value, 0); syncPrimary(); },
    });
    bindPoseUpdates(entry, bodyRoot, false);
    if (entry.tether) {
      const syncVisuals = entry.syncVisuals;
      entry.syncVisuals = () => {
        syncVisuals();
        entry.tether.material.color.copy(material.color);
        entry.tether.material.emissive.copy(material.emissive);
        entry.tether.material.opacity = Math.min(0.68, material.opacity * 0.86);
      };
    }
  }

  function update(data, harnessA, harnessB, t = 0, explode = 0) {
    const visible = !!data?.byHarness?.[harnessB] && harnessA !== harnessB;
    group.visible = visible;
    if (!visible) {
      const primary = resolveMainRegistry(group);
      if (primary) for (const entry of primary) setMainCompare(entry, false, false);
      return diffOrgans(data, harnessA, harnessB);
    }
    const pose = targetPose(data, harnessB);
    const differences = diffOrgans(data, harnessA, harnessB);
    const h = data.byHarness[harnessB];
    const armor = clamp01(finite(h.bodyplan?.armor, 0));
    const pulseT = finite(t, 0);
    bodyRoot.scale.setScalar(1);
    positionRegistry(registry, h.bodyplan, explode);

    for (let i = 0; i < registry.length; i++) {
      const entry = registry[i];
      const differs = !!differences[entry.id]?.differs;
      const pulse = differs ? 0.88 + Math.sin(pulseT * 4.8 + i * 0.37) * 0.12 : 0.4;
      entry.mesh.scale.setScalar(pose[i * 3]);
      entry.mesh.material.color.set(h.color || '#ffffff');
      entry.mesh.material.emissive.set(h.color || '#ffffff');
      const baseOpacity = entry.id === 'skin' ? 0.22 + armor * 0.36 : 0.72;
      entry.mesh.material.opacity = baseOpacity * pulse;
      entry.mesh.userData.differs = differs;
      entry.mesh.material.emissiveIntensity = differs ? 0.42 : 0.08;
      if (entry.tether) {
        entry.tether.material.color.set(h.color || '#ffffff');
        entry.tether.material.emissive.set(h.color || '#ffffff');
        entry.tether.material.opacity = 0.62 * pulse;
      }
    }
    return differences;
  }

  group.userData.update = update;
  return { group, bodyRoot, registry, update };
}
