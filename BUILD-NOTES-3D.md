# BUILD-NOTES-3D.md — binding build law for `anatomy3d.html`

You are one of five agents building an interactive three.js page in parallel worktrees.
**This file is law.** `PLAN-3D-ANATOMY.md` is background; your bead is your task; this file is
how the code must be written. Where they disagree, this file wins. Distilled from two
three.js practice guides plus two adversarial reviews of the plan.

---

## 0. Mode declaration and accepted deviations

- **Mode S (showcase)**: postprocessing is budgeted, not banned. Visual quality matters.
- **Determinism is NOT relaxed** (the showcase mode normally relaxes it — we override). Four
  features consume it: the opening sequence, the guided tour, the one-turn sequence, and the
  determinism test that guards every gate.
- **Multi-file deviation accepted**: the anatomy-explorer genre prefers a single HTML file;
  this is a page of a real site, so it is split by module seam (§2). Import-map discipline is
  retained in full.

## 1. THE STATE LAW

The shell owns ONE plain-JSON `AppState` (schema and canonical slugs: `js/scene.js`). The
scene is a **pure function of `(state, t)`**: identical `(state, t)` ⇒ identical frame.

- No scene method mutates state. The shell is the only reducer.
- `currentPose()` returns the **current interpolated** pose; the shell copies it into
  `morph.fromPose` at switch time. That is why a second harness switch mid-morph is
  continuous instead of popping.
- `snapshot()` is the test surface: per-organ transforms + camera + pulse positions, rounded
  to 1e-4, and **tier-invariant** (§6).
- `getLabelPositions()` is a read, not a mutation: the shell calls it after `render()`.
- The public subset of state is mirrored in the URL hash (`#h=&vs=&o=&x=&c=`). A hash applied
  on load or via `popstate` is applied **instantly** (`morph:null`) — a deep link is a
  destination, not a transition, and back/forward must never re-animate.

## 2. MODULE SEAMS (single-owner files — never edit another agent's file)

| File | Owner | Exports / responsibility |
|---|---|---|
| `js/scene.js` | cod-A | renderer, camera, controls, raycaster, post chain, tiers; composes the others inside `render(state,t)` |
| `js/organs.js` | cod-C | `registry`, `targetPose(data, harness)`, compare ghost set |
| `js/life.js` | cod-D | pure pose modifiers: `idle(t, state, data)`, `sequence(name, u, ...)` |
| `js/tour.js` | cod-D | `TOUR[]` keyframe table |
| `js/diff.js` | orchestrator (frozen) | `diffOrgans()` — the ONE definition of "differs" |
| `anatomy3d.html` | cod-B | shell: RAF, AppState, reducer, URL hash, label layer, governor, opening |
| `js/panel.js` | cod-E | organ panel, compare HUD, fault-line chips, rulers, keyboard/a11y |
| `js/data.js` | generated | never hand-edit; regenerate with `node tools/gen-data.mjs` |
| `tools/`, `tests/`, `vendor/` | orchestrator | pipeline, checks, goldens, vendored three.js |

Every seam is a pure function of `(state, t, data)`. No module holds mutable state. This is
what lets five agents work at once without coupling.

## 3. THE DETERMINISM + CLOCK LAW

- **Banned inside scene/organs/life/tour code**: `THREE.Clock`, `performance.now()`,
  `Date.now()`, `new Date()`, `Math.random()`. Any of these fails the phase gate.
- Randomness = seeded **mulberry32**, keyed on `(state.seed, harness, index)`:
  ```js
  function mulberry32(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);
    t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};}
  ```
- **Clock definition (shell, the only place wall time is read for animation)**:
  ```js
  let t = 0, last = null;
  function frame(now){
    if (last !== null) t += Math.min((now - last)/1000, 1/30); // clamped: hidden tab pauses,
    last = now;                                                 // never jumps, never catches up
    scene.render(state, t); paintLabels(scene.getLabelPositions());
    raf = requestAnimationFrame(frame);
  }
  ```
  `visibilitychange` → hidden: cancel RAF and set `last = null`; visible: resume.
- All transition timestamps (`morph.at`, sequence starts, tour beats) are **virtual `t`**.
- Test/film adapters set `t` directly through `window.__anatomy.step(t)`; RAF is off then.
- The quality governor is the one other sanctioned `performance.now()` reader. It lives in
  the shell and **never feeds `t`**.

## 4. RENDERER HYGIENE (non-negotiable)

- `WebGL2` probed before construction; failure ⇒ `webglfailed` with `detail.reason`.
- `ACESFilmicToneMapping`; `renderer.outputColorSpace = SRGBColorSpace`.
- `renderer.setSize(w, h, false)` — **the `false` is load-bearing** (CSS owns layout size).
- Post chain order: `RenderPass → UnrealBloomPass → OutputPass`. **OutputPass must be last**
  or colors are wrong under ACES + sRGB.
- Bloom threshold high enough that only organ emissive and the brain bloom; the translucent
  skin and the void must stay under threshold. (The UI is DOM and cannot bloom.)
- `ResizeObserver` on the **container** (`contain: layout paint; isolation: isolate`, height
  `100dvh` with `100vh` fallback), 2 px dead-band. Renderer `setSize` immediately;
  **`composer.setSize` debounced 120 ms** — otherwise the iOS URL-bar collapse reallocates the
  bloom mip chain on every scroll tick (black flashes, GC churn).
- DPR changes go through the same path; **never recreate the renderer**.
- `HalfFloatType` bloom targets; GPU allocation ≤ 64 MB at T2.
- `webglcontextlost` → `preventDefault()` + pause; `webglcontextrestored` → rebuild the
  composer and call `render(state, t)`. Under the state law that is a one-liner.
- **Exactly one WebGL canvas on the page.** Any video teaser is a `<video>` element.
- Zero-allocation render loop: pre-allocate vectors/arrays; no `new` in `render`.

## 5. DOM-LABEL LAW

- Labels are absolutely-positioned **HTML divs**, `pointer-events:none`, `aria-hidden`,
  styled with the site tokens. **No canvas text, no CSS2DRenderer, no emoji in textures**
  (emoji rasterization varies by platform).
- Positions come from `scene.getLabelPositions()` after `render()`, using the
  post-`controls.update()` camera, so labels never lag the mesh by a frame during orbit.
- `visible:false` when the anchor is behind the camera (projected z > 1).
- Apply with rounded `translate3d(...)` + `will-change: transform`.
- The label layer stays hidden until `document.fonts.ready`; collision layout runs **once**
  then (and on resize), never per frame. Label text = organ name + metaphor
  ("Hands — the tool suite"); name only at ≤390 px.

## 6. QUALITY TIERS + GOVERNOR

| Tier | DPR cap | Bloom |
|---|---|---|
| T0 | 2 | half-res |
| T1 | 1.5 | half-res |
| T2 | 1.25 | quarter-res |
| T3 | 1 | off |

- The device heuristic picks only the **starting** tier (`coarse pointer || width < 768` → T2;
  else T1; T0 only on `dpr ≤ 1.5` desktops).
- The shell governor: 60-frame EMA of frame time; EMA > 20 ms sustained 2 s ⇒ `setTier(lower)`.
  **Never steps up.** Ignores the first 2 s after load and 2 s after a visibility change.
- Tier affects **presentation only** — DPR, bloom resolution/enable, shadows, and pulse/corona
  *visibility*. It must never change state or particle **count**: `snapshot()` is
  tier-invariant, so goldens and the film are too. `?tier=Tn` locks the tier and disables the
  governor. Keep `data-tier` on `<html>` current.
- `renderer.compile()` warm-up with coronas and pulses visible before frame 1.
- Budgets: ≤ 60k triangles, ≤ 60 draw calls, two `InstancedMesh`es (pulses, coronas),
  ≤ 3 material archetypes (organ / translucent skin / additive sprite).
- Touch: set `touch-action` and gate gestures so one-finger orbit engages only when the
  gesture starts on the canvas — the page must still scroll past the hero on mobile.

## 7. LOAD BUDGET

- `<link rel="modulepreload">` for `vendor/three.module.min.js` **and** `js/scene.js`, placed
  **before** the import map; `preconnect` to `fonts.gstatic.com`.
- Import map exactly:
  ```html
  <script type="importmap">
  {"imports":{"three":"./vendor/three.module.min.js","three/addons/":"./vendor/addons/"}}
  </script>
  ```
- Ceilings (asserted by `check.mjs smoke`): total ≤ 1.0 MB raw / ≤ 320 KB gz; `js/*` ≤ 180 KB (raw; gzips to ~25 KB — the ceiling catches runaway generation, it must never make anyone trim real work);
  `js/data.js` ≤ 72 KB (pretty-printed on purpose — a data file whose correctness is everything must diff reviewably; it gzips to ~13 KB). The ceiling exists to catch runaway generation, NOT to make anyone trim real content: if the dissection grows, raise it; first `render()` ≤ 1.5 s at 390 px with 4× CPU throttle.
- **No network at runtime** beyond the allow-list: `fonts.googleapis.com`,
  `fonts.gstatic.com`, `googletagmanager.com`. No CDN imports, ever.

## 8. REDUCED MOTION

`state.reducedMotion` (shell sets it from `matchMedia`, re-evaluated on change):
idle amplitudes → 0, autorotate and inertia off, morphs and camera moves instant
(`morph:null`), opening skipped, no attract loop, tour becomes stepped stills.
**`t` keeps advancing** — never freeze the clock.

## 9. ACCESSIBILITY

All data must be reachable without the canvas: the organ panel is real DOM, plus a real
(visually hidden) ordered list of the 13 organs. ←/→ cycle organs, Enter selects, Esc
closes/restores. A throttled `aria-live="polite"` region announces the **identity line** on
harness switch — never the "N of 13 exceptional" count (that is not a quality ranking).
Visible focus rings on pills, chips and panel rows.

## 10. PITFALL RADAR (walked at every gate)

1. `OutputPass` missing or not last ⇒ washed-out / wrong colors.
2. `setSize(w,h,true)` ⇒ canvas fights CSS layout. Must be `false`.
3. `composer.setSize` on every resize event ⇒ black flashes while scrolling on iOS.
4. Labels drawn to canvas ⇒ blurry at DPR, unstyleable, invisible to a11y.
5. Any hidden clock or unseeded random ⇒ determinism stage fails the phase.
6. Allocation inside `render` ⇒ GC saw-tooth; heap must be flat over 60 s idle.
7. Tier changing particle **count** ⇒ goldens and film diverge per device.
8. Bloom threshold too low ⇒ the skin and void blow out.
9. Forgetting `document.fonts.ready` before label layout ⇒ explode-view collisions are racy.
10. Multiple WebGL contexts ⇒ mobile Safari kills the page.
11. `git add -A` in a shared repo ⇒ another agent's half-written files in your commit.

## 11. VENDOR MANIFEST

three.js **0.170.0**, vendored by the orchestrator in Phase 0 (panes never fetch).
`vendor/three.module.min.js` (676 KB) has **zero** relative imports — verified, self-contained.
The addons import only the bare specifier `three` (resolved by the import map) and sibling
files inside `vendor/addons/`. SHA-256 digests: `vendor/SHA256SUMS`.

---

## 12. ANATOMICAL GEOMETRY (v2 — the recognizability rebuild)

The first version of the body used primitives: a torus knot for the digestive tract, capsules
for lungs, a squashed sphere for the liver. They read as coloured blobs. This section is the
law for replacing them with geometry a viewer **recognizes as human anatomy**.

**THE BAR — the naming test.** Hide the labels. Someone who has seen a biology textbook must
be able to name each organ. Anything that fails that test is not done, however pretty it is.

### 12.1 Reference documents (these are the spec — read before modelling)
- `../harness-exploration/anatomy/ANATOMY-REFERENCE.md` — real dimensions and mass, position
  and tilt in the body frame, silhouette descriptions, the 3–5 recognition features per organ,
  medical-illustration colours, the contact map and the occlusion order.
- `../harness-exploration/anatomy/ORGAN-MODELING-GUIDE.md` — the procedural technique per
  organ with runnable r170 code, the triangle budget, and the pitfalls list.

### 12.2 Coordinate frame and scale
Origin = **sternal notch**. **+x = anatomical LEFT, +y = superior (up), +z = anterior (front)**,
reference units centimetres. Scene conversion is fixed at **`CM = 0.01` scene units per cm**, so
a 170 cm body is 1.7 units tall and the existing camera framing still works. Every organ's
position and tilt comes from the reference table — never eyeballed.

### 12.3 Facts the first version got wrong (do not repeat these)
- **The heart is not a valentine.** It is a blunt cone whose apex points down-forward-**left at
  ~45°**, sited at (+9, −16, +4) cm. The aortic arch candy-canes over the top with three
  branches; the pulmonary trunk crosses **in front of** the aorta.
- **Relative scale is sacred.** Liver 22×16×11 cm / 1.5 kg versus heart 12×8.5×6 / 300 g — and
  each lung is ~24 cm tall, *taller than the liver*. Organs must not all be sphere-sized.
- **Lungs are asymmetric**: right is shorter and wider with **3 lobes** (2 fissures); left is
  taller and narrower with **2 lobes** and the **cardiac notch** bitten out of it.
- **Digestive is a frame around coils**: a fat, haustra-lumped colon (Ø6 cm) surrounding thin
  smooth small-bowel coils (Ø2.8 cm). Explicitly no torus knots.
- **Kidneys are retroperitoneal** at z ≈ −8 cm, behind everything, hilum facing antero-medially,
  the right one 2–3 cm lower because the liver pushes it down.
- **Colour convention carries recognition**: nerves cream-yellow, lymphatics green, bone ivory.

### 12.4 Two mapping corrections
- The page's **“memory” organ becomes the HIPPOCAMPUS** — the actual memory structure, curved
  like a seahorse in the medial temporal lobe. Anatomically correct and a better metaphor.
- **“dna”** stays a double helix but is built properly: antiparallel backbones with correct
  handedness, visible major and minor grooves, base-pair rungs.

### 12.5 Triangle and draw-call budget (from the guide, §9) — REVISED, see 12.5.1
heart 9k · brain 12k · lungs + bronchial tree 8k · liver + gallbladder 5k · stomach 2k ·
intestines 6.5k · kidneys + ureters 2.7k · remaining systems ≈13k → **≤60k triangles total,
≤14 draw calls for the body.** Silhouette beats surface: 1k triangles with the right outline
reads better than 10k of noise. Cut tube `sides` before `stations`. Count *indexed* triangles
after welding.

### 12.5.1 What the budget actually turned out to be

Measured with `tools/blender/tally.py` once the real meshes landed — 13 organs:

```
nervous 17,995 · skin 16,000 · lungs 12,000 · vasculature 11,997 · digestive 11,000
endocrine 9,999 · heart 8,999 · immune 7,998 · dna 6,748 · reproductive 6,500
skeleton 5,944 · liver 5,000 · hands 2,928
TOTAL 123,108 triangles · 358.6 KB Draco-compressed
```

That is **2.05× the 60k figure above**, and the honest reading is that 60k was calibrated for
procedural geometry, not for imaging-derived anatomy. Two separate questions hide inside one
number, and they have different answers:

- **Bytes over the wire — the real mobile constraint — are fine.** 359 KB for the whole body,
  against a 1 MB page budget. Draco is doing its job.
- **Triangles are not a plausible bottleneck at this scale.** 123k triangles across ~13 draw
  calls is small for any WebGL2 device; the quality tiers and frame-time governor remain the
  defence for genuinely weak hardware.

So the budget is **raised to 130k triangles and 600 KB of organ bytes**, rather than degrading
the anatomy to hit a number set for a different technique. **The byte ceiling is now enforced**
in `tools/check.mjs` (`assets/organs` was previously outside every budget, counted by nothing).
The triangle figure is measured by `tally.py`, not enforced — if it starts drifting toward the
ceiling, enforce it rather than quietly raising it again.

The guide's real lesson still stands and is not about the number: **silhouette beats surface.**
The 5,000-triangle liver reads better than several organs with three times its budget.

### 12.6 The geometry pipeline law (universal, from the guide)
Delete `normal`/`uv` → `mergeVertices` → displace → **`computeVertexNormals` LAST**.
Everything seeded; nothing built per frame.

### 12.7 Determinism (unchanged, and it now covers geometry)
Geometry is built **once at load** and never in `render`. No `Math.random` anywhere — use the
shared seeded PRNG. Two fresh page loads must produce byte-identical `snapshot()` output, which
`node tools/check.mjs determinism` enforces at every gate.

### 12.8 THE ORGAN BUILDER CONTRACT (frozen — orchestrator change + re-ACK only)
Each organ module lives in `js/organs/<group>.js` and exports pure builder functions:

```js
/**
 * @param {object} THREE  the three.js namespace (passed in; modules do not import it)
 * @param {OrganCtx} ctx  shared toolkit + constants
 * @returns {OrganSpec}
 */
export function buildHeart(THREE, ctx) { /* ... */ }

// OrganCtx = {
//   geom,      // the js/geom.js toolkit: loft, deform, profileFromPoints, noise, finalize
//   rng,       // seeded PRNG factory: rng('heart') -> () => [0,1)
//   CM,        // 0.01 — scene units per centimetre
//   colors,    // medical-illustration palette keyed by organ id
//   budget,    // { tris } for this organ, from 12.5
// }
// OrganSpec = {
//   geometry,            // BufferGeometry in the body frame, already positioned in cm*CM
//   color,               // base colour (hex)
//   parts?,              // optional named sub-geometries for a group (e.g. lungs: {left,right,tree})
//   labelAnchor?,        // Vector3 in local space; defaults to the bounding-sphere centre
//   material?,           // only if this organ genuinely needs its own archetype
// }
```

`js/organs.js` remains the assembler and keeps the registry entry shape
`{ id, mesh, basePos, explodeDir, labelAnchor }` **exactly**, so `scene.js`, `life.js`,
`tour.js` and all three morph layers (grades, metrics, bodyplan) keep working untouched.

Groups vs single meshes: lungs = 2 lobed sacs + bronchial tree; nervous = brain + cord + nerve
tree; skeleton = ribcage + spine + pelvis + limbs; immune = spleen + thymus + node chains +
vessels; endocrine = thyroid + adrenals + pancreas + pituitary.

### 12.9 Materials
One shared `MeshPhysicalMaterial` archetype for tissue — clearcoat ≈0.6 for the wet serous
film, sheen for the rim, a faint red emissive as cheap fake-SSS, `vertexColors` on so organs
can carry per-vertex shading (the dark-sulci trick that makes shallow brain folds read deep).
**Avoid `transmission`** — it forces an extra full scene render per frame. Use opacity for
membranes. The per-harness `armor` shell behaviour is unchanged.

### 12.10 Vendored additions for this work
`vendor/addons/utils/BufferGeometryUtils.js` (merge/weld — imports only from `three`),
`vendor/addons/objects/MarchingCubes.js` (metaball organs; raise `maxPolyCount`, copy out via
`drawRange.count`, bake once), `vendor/addons/geometries/ConvexGeometry.js` +
`vendor/addons/math/ConvexHull.js`. All resolve through the existing import map; digests in
`vendor/SHA256SUMS`.

### 12.11 PIPELINE CHANGE — organs are modelled in Blender, not hand-rolled in three.js

Blender 5.2 LTS is installed at `/Applications/Blender.app/Contents/MacOS/Blender` and runs
headless Python. That is a strictly better tool for this job than procedural three.js:
metaball→mesh fusion, voxel remesh, exact decimation to a triangle budget, and glTF export.

**The no-model-files rule is AMENDED, not broken.** Its purpose was self-containment — no
runtime network dependency. A committed `.glb` served from our own origin satisfies that
completely. What remains forbidden is fetching assets from third parties.

**Pipeline** (all committed, all reproducible):
```
tools/blender/<organ>.py   →  Blender --background --python  →  assets/organs/<organ>.glb
tools/blender/preview.py   →  headless turntable PNGs        →  LOOK AT IT
```
Draco compression is on: the heart went 279 KB → 21.9 KB (9.75:1). Thirteen organs land around
380 KB total, plus one shared Draco decoder.

**VISION IN THE LOOP IS MANDATORY.** Every organ must be rendered and *looked at* before it is
called done — via `preview.py`, or in the page through Playwright MCP. Two proof iterations on
the heart both failed the naming test (v1: a lumpy bean with the vessels swallowed by an
over-coarse remesh; v2: vessels present but rendering as flat slabs, surface wrecked by
decimating 122k→9k). Both failures were invisible in the build logs, which reported a
successful export with the right triangle count. **A clean export log is not evidence.**

**Known-bad settings to avoid** (learned from those iterations):
- Voxel remesh coarser than the smallest feature erases it — vessels vanish at `voxel_size`
  0.16 on a 10 cm heart. Remesh near the target density instead of remeshing fine and
  decimating away 93% of it.
- `bpy.ops.object.convert()` needs the object **selected**, not merely active, or it silently
  no-ops and the part never joins.
- Budget in **triangles**, not faces — the glTF exporter triangulates, so 7.7k quads ship as
  15.5k triangles, double the stated budget.
- Metaball radii large relative to their spacing fuse every chamber into one undifferentiated
  mass. Tighter radii plus higher stiffness keep lobes readable.

**Triangle budget is unchanged** (§12.5) but is now enforced at export time by decimation.
Geometry determinism is *stronger* under this pipeline: the mesh is a fixed committed file, so
two page loads are identical by construction.

**Loading**: `GLTFLoader` + `DRACOLoader` must be vendored (orchestrator task) and the decoder
served from our own origin. Organ load is async — the boot sequence must handle it without
breaking the opening sequence or the `?test=1` determinism hook.

### 12.12 VISUAL REFERENCE — Anatomy Atelier

Target style: **https://anatomyatelier.vercel.app/**.

> **Rules 3 and 4 of this section were WRONG and are corrected below.** They were written from
> a thumbnail rather than from the reference itself, and they were issued to five agents as
> binding style law. The reference is glossy, saturated and photographically detailed; I told
> everyone to make it matte, muted and desaturated. That is not a judgement call that went the
> wrong way — it is a fact I asserted without checking. The corrected rules are 3′ and 4′.

1. **Organs are multi-coloured.** Their heart shows four distinct material zones in one organ:
   myocardium, great vessels, fat pads/auricles, coronary vessels. A single flat colour per
   organ is the main reason primitive organs read as blobs. Bake per-part colour (vertex
   colours or named parts) into every exported glb.
2. **Surface vessel detail carries recognition.** The coronary tree running across their heart
   says "organ, not rock" before the viewer even registers the chambers. Add the equivalent per
   organ — hilar vessels on lungs and kidneys, portal vessels on the liver.
3′. **Glossy, wet finish** — not matte, not clay. Visible specular highlight; the surface reads
   as a moist membrane. Roughness around 0.4, not 0.8.
4′. **Saturated palette** — deep reds and purples, not dusty rose. Photographic striation on the
   myocardium, raised coronary tubes, cut vessels showing open lumens.
5. **Soft even light.** Their background is cream and ours is `#0a0a0f`, so we adapt: keep the
   diffuse key, raise the fill so organs do not go muddy against black, add a rim to separate
   the silhouette.

### 12.13 GEOMETRY SOURCE — real anatomy, not procedural modelling

**§12.11's procedural approach is superseded.** It could not clear the naming test. Fifteen
organs were built with metaballs and lofted primitives; essentially all failed — the heart read
as a squid, the brain as a lumpy potato with a split. This is not a tuning problem. Recognizable
anatomy comes from imaging data or from an illustrator's hands, and neither is reproducible by
placing spheres from a text description. The user's verdict was blunt and correct.

**The pipeline around it survives intact and was worth building** — Blender headless, Draco at
9.75:1, the vendored glTF loader, the render-and-look gate, the four traps in §12.11. Only the
*source of the geometry* changes.

Organs are now built from the **Human Reference Atlas** (HuBMAP) 3D Reference Object Library:
meshes sculpted from NLM Visible Human cryosection data, expert-reviewed, split into named
anatomical submeshes. **CC-BY 4.0** — attribution is required on the page (§12.14); there is no
share-alike and no non-commercial clause.

```
tools/blender/inspect.py     list a reference model's named parts before writing a recipe
tools/blender/organs.json    per-organ recipe: {src, budget, include?, exclude?, colors}
tools/blender/convert.py     select parts → bake per-part vertex colour → join → decimate → Draco
tools/blender/checkcolor.py  prove the colours actually reached the exported file
tools/blender/preview.py     turntable PNGs; `vertex` mode shows colour, `form` mode shows shape
```

Measured: heart 164,107 → 8,999 tris (25 KB) and **still reads as a heart** — interventricular
groove, atria, auricle, vessel stumps with open lumens. Brain 13,996 tris with real gyri, sulci
and the longitudinal fissure. Both clear the bar no procedural organ reached.

**Two traps specific to this source:**
- The reference models ship their own all-white colour attribute. Add yours as a second layer
  and the exporter writes the wrong one — the organ exports white. Strip existing layers first.
- Colour patterns match too broadly. `"bronch"` matches `bronchopulmonary_segment`, which is
  lung *parenchyma*, not airway. Order specific rules before general ones and read the build's
  `colours {...}` tally.

**The shared body frame is the big win.** Every HRA model is registered to one frame — a 1.83 m
male, origin at mid-body. Verified centres: brain z=0.830, lungs 0.543, thymus 0.538, heart
0.476, liver 0.367, spleen 0.370, kidney 0.303, small intestine 0.233. `export_yup=True` maps
Blender `(x,y,z)` to glTF `(x, z, −y)`, and −y is anterior, so exports already sit in the page's
`+x left / +y up / +z front` convention. **One constant height offset, and no per-organ
placement at all.** The hand-curated coordinates in `ANATOMY-REFERENCE.md` are retired for every
HRA-sourced organ; re-applying them destroys the registration.

**Known gaps — HRA has no full skeleton, no hands, no thyroid gland, no stomach.** The
procedural work stands for those (the procedural skeleton *passed* its naming test). Note that
`VH_M_thyroid_cartilage` is the Adam's apple, part of the larynx — it is not a thyroid gland,
and matching that name must not be reported as one.

### 12.14 ATTRIBUTION — required, blocking for deploy

The organ meshes are CC-BY 4.0 and the page **must** carry attribution before it is published:

> 3D organ models from the Human Reference Atlas (HuBMAP Consortium), derived from the National
> Library of Medicine's Visible Human Project. Used under CC-BY 4.0.

This is a licence obligation, not a courtesy. It ships in the page footer and in `ANATOMY.md`
§6 Provenance.
