# PLAN — 3D Harness Anatomy (`anatomy3d.html`)

> **Status: PLAN — awaiting approval. No execution started.**
> Build an interactive 3D "body" of a coding-agent harness in JS (three.js), driven by the
> 13-organ × 8-harness dissection data, built by **codex agents in an NTM tmux swarm**,
> shipped as a page of agent-arena (agent.mouchak.ai).

---

## 1. Concept

One semi-abstract, translucent **organism** floating in the void — the harness body — with
13 procedural organ meshes placed anatomically. The model (the "brain") sits above/inside,
faintly glowing, deliberately *outside* the body's organs: the point of the whole page.

- **Select a harness** (8 pills, site colors) → the body *morphs*: each organ re-scales and
  re-glows by that harness's grade (exceptional = large + bright emissive; developed = medium;
  basic = small; vestigial = tiny/dim; absent = wireframe ghost). Body shell tints to the
  harness color. Identity line ("a draft horse in body armor…") shows under the title.
- **Hover an organ** → floating label (organ + metaphor, e.g. "🫁 Lungs — context breathing").
- **Click an organ** → side panel: that organ's grade badges for all 8 harnesses + each
  harness's standout line (same data as anatomy.html, compacted).
- **Idle life**: heart beats (scale pulse), lungs breathe (slow inflate), nervous system fires
  particle pulses along vessel curves to random organs, DNA double-helix slowly rotates at the
  core, immune shield shimmers. Subtle — the body should feel *alive*, not busy.
- **Compare glance**: a "grades" HUD row mirrors the matrix for the selected harness.
- **Explode view**: a slider pulls the 13 organs apart along radial axes with labels — the
  classic anatomy-textbook exploded diagram, in 3D (pattern from the `threejs-model-anatomy`
  skill's parts registry).
- **Guided tour** (stretch, same skill's top tier): a "Tour" button runs camera choreography —
  organ by organ, 8–10 beats, each beat framing one organ while the panel narrates its
  cross-harness story. Deterministic timeline so it doubles as the hyperframes video (Phase 5).

## 2. Architecture & constraints

| Decision | Choice | Why |
|---|---|---|
| Renderer | three.js, **vendored** ES module (`vendor/three.module.js` + OrbitControls + UnrealBloomPass), version-pinned | GitHub Pages static hosting; no CDN dependency, no build step |
| Modules | Plain ES modules: `anatomy3d.html`, `js/scene.js`, `js/organs.js`, `js/data.js`, `js/panel.js` | Servable as-is; clean file split for two parallel agents |
| Geometry | 100% procedural (spheres, capsules, torus knots, tube curves, instanced particles) — **no model files** | Self-contained, small, and the abstraction fits the metaphor |
| Data | `js/data.js` generated from `ANATOMY.md` (grades, standouts, identities, metrics, colors) | Single source of truth already in-repo and verified |
| Design | AgentBench system: bg #0a0a0f, Outfit/Instrument Serif/DM Mono, per-harness CSS vars, same nav | Coherent with index.html + anatomy.html |
| Perf | Pixel-ratio cap 2, bloom half-res, ≤60k triangles, instancing for particles; pause RAF when tab hidden | 60fps on a laptop, doesn't melt phones |
| Fallback | WebGL-unavailable → styled notice linking anatomy.html; `<noscript>` same | Page never dead-ends |
| A11y | All data reachable via the click panel (real DOM, not canvas text); keyboard cycling of organs (←/→) | Canvas-only UIs are black holes |

## 3. Organ layout sketch (front view)

```
            [ BRAIN — the model, outside the body ]
                     🎨 skin = outer shell
        ⚡ nervous — vessel curves linking all organs
   🫁 lungs   🫀 heart   🫁 lungs        (chest, paired lobes)
        🧪 liver     💾 memory           (upper abdomen)
   ✋ hands (L/R limbs)  🛡️ immune (halo/ribcage lattice)
        🍽️ digestive (coiled tube)      (lower abdomen)
        🎛️ endocrine (small satellites) (scattered glands)
        🐣 reproductive (pelvis)   🧬 dna (double helix, core/spine)
            🦴 skeleton = armature everything hangs on
```

## 4. Execution — NTM swarm of codex agents

**Session**: `agent-arena--anatomy3d` in `/Users/amrit/Documents/Projects/Rust/mouchak/agent-arena`
(own git repo ✓). Spawn **2 codex panes** (`--cod=2:gpt-5.x:high` per live capability catalog),
window resized to 420×110 before dispatch.

Disjoint file ownership (no lock contention):

| Pane | Owns | Deliverable |
|---|---|---|
| cod-A "sculptor" | `js/scene.js`, `js/organs.js`, `vendor/` | Scene, camera, lights, bloom, 13 procedural organs + armature + animations, morph-by-grade API: `setHarness(id)`, `focusOrgan(id)` |
| cod-B "physician" | `js/data.js`, `anatomy3d.html`, `js/panel.js` | Data distilled from ANATOMY.md (13×8 grades/standouts verified against the tables), page shell in AgentBench style, selector pills, side panel, HUD, fallback |

**Phases** (marching orders sent via `ntm --robot-send`, verified per NTM action loop):

0. **Build laws** — orchestrator: load `threejs-model-anatomy` + `threejs-visualizations-*`
   skills, distill genre patterns, quality doctrine, and pitfall radar into `BUILD-NOTES-3D.md`
   (committed), referenced by every marching order. *Gate: file exists, panes acknowledge it.*
1. **Scaffold** — cod-B: page shell + data.js complete; cod-A: vendored three.js + gray body
   with 13 labeled placeholder organs, orbit controls. *Gate: page loads from
   `python3 -m http.server`, no console errors.*
2. **Morph + bind** — cod-A: grade→(scale, emissive, ghost) morph with eased transitions;
   cod-B: pills + identity line wired to `setHarness`. *Gate: switching harnesses visibly
   morphs; Pi shows vestigial reproductive; Codex shows exceptional immune.*
3. **Life + detail** — cod-A: heartbeat/breath/neural pulses/helix; raycaster hover + click;
   cod-B: side panel + keyboard nav + HUD. *Gate: hover labels correct, click panel data
   matches ANATOMY.md spot-checks.*
4. **Polish + integrate** — bloom tuning, harness tint, explode slider, guided tour, mobile
   check, nav links added to index.html + anatomy.html, footer methodology note. Orchestrator in
   parallel: animated-SVG organism hero for the 2D anatomy.html (`animated-explainer`) and
   `ui-polish` passes over both pages. *Gate: Chrome screenshot review at 1440px and 390px;
   60fps in performance panel; pitfall-radar checklist; data spot-check passes.*
5. **(Optional) Dissection film** — hyperframes MP4 per §4.6.

**Orchestration discipline** (per NTM doctrine): snapshot before each dispatch; codex panes
commit after each phase (`feat(3d): phase N — …`); I run the verify gates (serve + Claude-in-Chrome
screenshots + console/network read) and send rework orders with specific defects; no pane
closes a phase on its own claim.

## 4.5 Skill arsenal (what gets loaded, by whom, when)

Codex panes cannot load Claude skills — so the orchestrator (Claude) loads them and distills
their doctrine into an in-repo `BUILD-NOTES-3D.md` that the panes read as law (referenced from
marching orders). Mapping:

| Skill | Used by | When | What it contributes |
|---|---|---|---|
| `threejs-model-anatomy` | orchestrator → BUILD-NOTES | before Phase 1 | The exact genre: parts-registry anatomy explorer (hover/isolate/**explode slider**), ambition ladder (we target the guided-walkthrough tier), camera choreography patterns, pinned import-map discipline |
| `threejs-visualizations-with-good-quality-and-real-physics` | orchestrator → BUILD-NOTES + gates | before Phase 1 + at gates | Showcase-scene quality doctrine, touch/mobile 3D controls, HUD patterns, pitfall radar (checked at every phase gate) |
| `animated-explainer` | orchestrator directly | Phase 4 | **2D upgrade**: zero-dependency animated SVG organism for anatomy.html's hero (beating heart, breathing lungs in pure CSS/SVG) + animated organ glyphs — motion for the 2D page too |
| `ui-polish` | orchestrator directly | Phase 4 | Iterative Stripe-level polish passes over both pages before ship |
| `dev-browser` / `e2e-testing-for-webapps` | orchestrator | gates (fallback) | Playwright-based screenshot/console verification if Claude-in-Chrome is unavailable |

## 4.6 Phase 5 (optional) — the dissection film, via HyperFrames

[heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) (Apache-2.0) renders
HTML+JS animation into **deterministic MP4** via headless Chrome + FFmpeg, with first-class
Three.js/GSAP timeline adapters and no build step — exactly the shape of our scene. It is *not*
for the interactive page; it is a rendering backend for a cinematic byproduct:

- Reuse `js/scene.js` + the guided-tour timeline as a hyperframes composition
  (`data-start`/`data-duration` beats driving `setHarness()` + camera).
- Render a ~45–60s "Anatomy of a Harness" film: title card → body forms → organ-by-organ tour →
  8-harness morph montage → grade-matrix outro.
- Embed as the anatomy page's hero teaser + use as the OG/social share video for agent.mouchak.ai.
- Prereqs checked at execution time: Node 22+, headless Chrome, ffmpeg (`npx hyperframes init/preview/render`).
- Strictly after Phase 4 ships; skipped without blocking anything if prereqs or quality gates fail.

## 5. Risks & mitigations

- **Codex reaches for a CDN** → marching orders forbid network imports; gate checks `rg -n "https?://" js/ anatomy3d.html` allows only fonts.googleapis (matching site).
- **Art quality is subjective** → phase gates use screenshots; I iterate with concrete art direction (reference palette + "alive, not busy") rather than re-prompting vaguely.
- **Pane conflicts** → disjoint file ownership above; integration edits to index/anatomy nav done only in phase 4 by cod-B.
- **Perf on phones** → DPR cap + bloom toggle + `matchMedia` reduced-motion respect.
- **Approval stalls in panes** → codex spawned workspace-write, on-request approvals; I watch via robot snapshot for waiting dialogs.

## 6. Definition of done

- `anatomy3d.html` live-servable from repo root, self-contained, 60fps desktop.
- All 8 harnesses morph correctly per the grade matrix; all 13 organs hover/click with accurate data.
- Nav cross-links on all three pages; WebGL fallback works.
- Committed on `main` in clean phases. **Push to GitHub Pages (live site) only on explicit user approval.**
