# PLAN v2 — 3D Harness Anatomy (`anatomy3d.html`)

> **Status: PLAN v2 — awaiting approval. No execution started.**
> v1 reviewed by two fresh-context adversarial agents (technical + orchestration): 24 findings,
> 5 critical, all folded in below. Build an interactive 3D "body" of a coding-agent harness in
> three.js, driven by the 13-organ × 8-harness dissection, built by codex agents in an NTM
> tmux swarm, shipped as a page of agent-arena (agent.mouchak.ai).

---

## 1. Concept

One semi-abstract, translucent **organism** floating in the void — the harness body — with 13
procedural organ meshes placed anatomically. The model (the "brain") floats above, glowing,
deliberately *outside* the body: the point of the whole page.

- **Select a harness** (8 pills, site colors) → the body morphs. Two data layers drive it:
  - **Grades** (13×8 matrix): scale + emissive per organ. Non-linear mapping — *exceptional*
    gets a unique treatment (particle corona), not just +scale; *vestigial* is shrunken and dim.
    There is no "absent" state (the data has none — every organ exists in every body).
  - **Metrics** (the high-dynamic-range layer): hands size from tool count (7→96, a real 10×
    spread), nervous pulse *rate* from hook-event count (11→59), body mass from LOC, skin
    surface count from UI table. This is where the morph drama lives; the grade matrix alone
    is too flat (95% of cells sit in the top two grades).
- **Hover an organ** → DOM-overlay label (organ + metaphor). **Click** → side panel: all 8
  harnesses' grades + standout lines for that organ.
- **Explode view**: slider pulls the 13 organs apart radially with all 13 labels legible and
  in-frame at t=1 (label collision policy required).
- **Idle life**: heart beats, lungs breathe, neural pulses travel vessel curves to organs
  (seeded RNG — see §2 determinism law), DNA helix rotates, immune lattice shimmers. Subtle.
- **Guided tour** — moved to Phase 5 (its only hard consumer is the film; it rides the same
  keyframe timeline).

## 2. Architecture & build laws

| Decision | Choice (v2 — review-corrected) |
|---|---|
| Renderer | three.js **0.170.0**, vendored by the ORCHESTRATOR in Phase 0 (`npm pack three@0.170.0`, SHA-256 recorded in BUILD-NOTES). Full closure, not 3 files: `vendor/three.module.js` + `vendor/addons/controls/OrbitControls.js` + `vendor/addons/postprocessing/{Pass,EffectComposer,RenderPass,ShaderPass,MaskPass,UnrealBloomPass,OutputPass}.js` + `vendor/addons/shaders/{CopyShader,LuminosityHighPassShader,OutputShader}.js`, wired by an **import map**: `{"imports":{"three":"./vendor/three.module.js","three/addons/":"./vendor/addons/"}}` |
| Determinism (day-one law) | All animation is a pure function of one virtual clock: shell owns RAF and calls `scene.update(t)`; **no `THREE.Clock`, `performance.now`, or `Math.random` inside scene code**; seeded RNG (mulberry32) for pulse targets; tour/idle poses are keyframe tables evaluated at `t`. RAF is one adapter; hyperframes' frame-stepper is another. Retrofitting this later means rewriting Phase 3 — so it's law from Phase 1 |
| Labels | DOM-overlay divs positioned per-frame via `Vector3.project()`, `pointer-events:none`, site tokens (DM Mono/Outfit), hidden when behind camera (z>1), `aria-hidden`. **No canvas text, no CSS2DRenderer, no emoji drawn into textures** |
| Renderer hygiene | ACES tone mapping, `outputColorSpace = SRGBColorSpace`, `setSize(w,h,false)` (the `false` is load-bearing), `composer.setSize` on resize, `webglcontextlost` handling, zero-allocation render loop |
| Perf tiers | Desktop: DPR ≤2, half-res bloom, ≤60k tris. **Phone: DPR ≤1.5, bloom off or quarter-res, particle pool halved.** Touch: one-finger orbit must not hijack page scroll (gesture gating). Tab-hidden pauses RAF |
| Reduced motion | `prefers-reduced-motion`: idle life + autorotate off, morphs instant-set, tour (if present) becomes stepped stills |
| A11y | All data reachable in real DOM (panel + a real list of 13 organs); ←/→ cycles organs, Enter selects, Esc exits/restores; throttled `aria-live` announcement on harness switch |
| Network | Import map + vendored files only. Allow-list for the gate (`rg -n "https?://" js/ anatomy3d.html`): `fonts.googleapis.com`, `fonts.gstatic.com`, `googletagmanager.com` (GA parity with the other two pages — deliberate) |
| Data | `js/data.js` **generated mechanically** by a ~30-line parser over ANATOMY.md's grade matrix + metrics tables; a verify script re-parses and diffs at every gate (208 hand-transcribed cells is where silent transposition lives) |
| Fallback | WebGL-unavailable → styled notice linking anatomy.html; `<noscript>` same |
| Skill deviations (declared) | Physics skill **Mode S** (showcase; postprocessing budgeted) but **determinism NOT relaxed** (overridden by the hyperframes requirement). Anatomy skill's single-file law deviated to a 5-file site page; its import-map discipline retained |

## 3. Organ layout sketch (front view)

```
            [ BRAIN — the model, outside the body ]
                     🎨 skin = outer shell
        ⚡ nervous — vessel curves linking all organs
   🫁 lungs   🫀 heart   🫁 lungs        (chest, paired lobes)
        🧪 liver     💾 memory           (upper abdomen)
   ✋ hands (L/R limbs)  🛡️ immune (ribcage lattice)
        🍽️ digestive (coiled tube)      (lower abdomen)
        🎛️ endocrine (satellite glands) 
        🐣 reproductive (pelvis)   🧬 dna (double helix, spine)
            🦴 skeleton = armature everything hangs on
```

## 4. The Contract (Phase 0 artifacts — the review's #1 lesson)

Committed by the orchestrator BEFORE any pane starts; panes treat as law:

1. **`BUILD-NOTES-3D.md`** — distilled doctrine from both three.js skills, opening with the
   Mode-S declaration and deviations (§2), the determinism law, renderer hygiene block,
   pitfall radar, and the vendor manifest (version + SHA-256).
2. **`js/scene.js` stub** (cod-A takes ownership at Phase 1) — frozen API:
   `createScene(canvas, data) → {setHarness(id,{animate}), focusOrgan(id|null), setExplode(t01), update(tSeconds), resize(w,h,dpr), dispose()}`
   + events `organhover(id|null)`, `organselect(id)`, `ready`, `webglfailed`. The HTML shell
   owns the RAF loop.
3. **`js/data.js` schema + generator** — canonical slugs: harnesses `claude, codex, dsh,
   hermes, kimi, omp, opencode, pi` (matching anatomy.html CSS vars); organs = the 13 matrix
   rows. Shape: `{harnesses:{id,name,color,identity,metrics}, organs:{id,name,emoji,metaphor},
   grades[organ][harness], standouts[organ][harness]}`. Generator + verify-diff script committed.
4. **`AGENTS.md`** (repo law for the swarm): ownership map, commit convention
   (`feat(3d): phase N — …` per pane per phase), no-network law + allow-list, pointer to
   BUILD-NOTES, honest-credit rule (no pane closes its own phase).

## 5. Execution — NTM swarm (corrected against live contracts)

Environment facts (verified): NTM 1.7.0 (no `--capability-compact`, no `--verify-boot`, no
effort qualifiers — trust only the bare `ntm --robot-capabilities` payload); codex-cli 0.149.0;
configured codex template launches `--dangerously-bypass-approvals-and-sandbox`; model alias
`max` = gpt-5.1-codex-max; `default_codex = "gpt-4"` is a landmine — **every spawn/add/respawn
must carry `:max` explicitly**.

```bash
tmux resize-window -t agent-arena--anatomy3d -x 420 -y 110   # after spawn
ntm spawn agent-arena --label=anatomy3d --cod=2:max           # NO effort qualifier (template hardcodes high)
ntm --robot-snapshot                                          # verify boot: pane PIDs + current cmd
```

**Safety posture, stated truthfully**: panes run the configured bypass template (no sandbox, no
approval dialogs — nothing to "watch for"). Containment = disjoint file ownership + git (clean
tree, phase commits, orchestrator reviews diffs at every gate) + the repo-scoped session. The
alternative (`-a never -s workspace-write`) is available but not the configured default; the
orchestrator does not silently change the user's template.

| Pane | Owns | Deliverable |
|---|---|---|
| cod-A "sculptor" | `js/scene.js`, `js/organs.js` | Scene, organs, morphs, animations (virtual-time), raycaster emitting the contract events |
| cod-B "physician" | `js/data.js` (+generator), `anatomy3d.html`, `js/panel.js` | Data pipeline, page shell + import map, pills, panel, HUD, keyboard, fallback |

`vendor/` is orchestrator-owned (Phase 0). cod-B may run AHEAD of cod-A across phase
boundaries (its work gates on data correctness, not visuals) — no strict lockstep.

**Dispatch & completion mechanics** (per phase):
- Orders: `ntm --robot-send=agent-arena--anatomy3d --panes=<W.P> --msg-file=<order.md>` with
  `--robot-ack` receipt; user pane excluded by default.
- Phase 0 ACK gate: each pane replies `ACK-3D <first-8-hex sha256 of BUILD-NOTES-3D.md>` plus
  the three pitfall-radar items it judges highest-risk for its files (hash proves the committed
  version was read; picks prove comprehension).
- Completion = `ntm --robot-activity --activity-type=codex` shows the pane idle **and** a
  `feat(3d): phase N` commit exists from it **and** the orchestrator's gate check passes
  (serve + Claude-in-Chrome screenshots at 1440/390px + console/network read + data
  verify-diff). Poll ~2–3 min; 30-min per-phase timeout → diagnose before interrupt.
- End of run: `ntm checkpoint`, then `ntm kill agent-arena--anatomy3d --force` after
  blast-radius verification.

**Phases** (est. 3–6 h wall-clock for 1–4, art-rework dominated):

0. **Contract & vendor** — orchestrator only: §4 artifacts + vendored three.js closure,
   committed. *Gate: files in git; both panes ACK per above.*
1. **Scaffold** — cod-B: shell + import map + generated data.js + verify script green; cod-A:
   gray body, 13 placeholder organs on the armature, orbit + DOM labels. *Gate: serves clean,
   no console errors, no network beyond allow-list.*
2. **Morph + bind** — cod-A: grade→(scale/emissive/corona) + metrics→(hands size, pulse rate,
   body mass) morphs with eased transitions on the virtual clock; cod-B: pills + identity line
   wired. *Gate: Pi shows vestigial reproductive + 7-tool hands; Hermes shows 96-tool hands;
   Codex shows exceptional immune; switching feels dramatic.*
3. **Life + detail** — cod-A: heartbeat/breath/seeded neural pulses/helix + hover/click events;
   cod-B: side panel + HUD + keyboard + reduced-motion. *Gate: labels correct incl. explode
   t=1 legibility; panel data passes verify-diff; determinism check: two runs at fixed t
   sequence produce identical state.*
4. **Polish + integrate** — bloom tuning (OutputPass after bloom), harness tint, explode
   slider, phone tier, contextlost, scroll gating; cod-B commits nav links in index.html +
   anatomy.html **first**, THEN orchestrator runs `ui-polish` passes (no concurrent edits to
   shared files). *Gate: screenshots 1440/390, 60fps desktop, pitfall-radar checklist, full
   data verify-diff.*
5. **(Stretch) Tour + dissection film** — keyframe tour (`tourPose(t)`, Esc/dots/arrows per
   anatomy-skill Tier 1) then the HyperFrames MP4 (§7). 2D anatomy.html animated-SVG hero is
   a **post-ship follow-up**, not in this run.

## 6. Skill arsenal

| Skill | Used by | When | Contribution |
|---|---|---|---|
| `threejs-model-anatomy` | orchestrator → BUILD-NOTES | Phase 0 | Genre patterns: parts registry, isolate/explode, DOM-label projection, tour tier spec, import-map discipline |
| `threejs-visualizations-…-real-physics` | orchestrator → BUILD-NOTES + gates | Phase 0 + gates | Mode-S doctrine, renderer non-negotiables, touch/mobile laws, pitfall radar |
| `ui-polish` | orchestrator | Phase 4 | Iterative polish passes |
| `animated-explainer` | orchestrator | post-ship | 2D animated-SVG hero for anatomy.html |
| `dev-browser` / `e2e-testing-for-webapps` | orchestrator | gates (fallback) | Playwright verification if Claude-in-Chrome unavailable |

## 7. The dissection film — HyperFrames

[heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) (Apache-2.0, HTML→
deterministic MP4 via headless Chrome + FFmpeg). Machine prereqs verified: Node v24.16.0 ✓,
ffmpeg 8.1.2 ✓; Phase-5 preflight adds `npx hyperframes --help` resolution check (the one
unverified link). The §2 determinism law is what makes this a rendering adapter swap instead
of a rewrite: the tour timeline drives `scene.update(t)` from `data-start`/`data-duration`
beats → ~45–60s film (title → body forms → organ tour → 8-harness morph montage → grade-matrix
outro) → page hero teaser + OG/social video.

## 8. Risks & mitigations (v2)

- **Grade data too flat for drama** → metrics layer (§1) is the primary morph driver; gates
  check "feels dramatic" explicitly at Phase 2.
- **Codex invents its own API/schema** → Phase 0 contract stubs + ACK-hash gate; divergence
  caught at first gate diff review.
- **Silent data transposition** → mechanical generator + verify-diff at every gate.
- **Pane conflicts** → disjoint ownership; Phase-4 shared-file edits strictly sequenced.
- **Perf on phones** → phone tier + fill-rate budget; gate at 390px.
- **NTM/codex doc drift** → trust only live `ntm --robot-capabilities` payload; every
  add/respawn carries `:max`.
- **Stalls** → bypass template = no dialogs; timeout→diagnose→interrupt ladder; cod-B decoupled
  from cod-A's clock.

## 9. Definition of done

- `anatomy3d.html` self-contained (import map + vendor), 60fps desktop, phone tier clean.
- 8 harnesses morph per grades AND metrics; 13 organs hover/click with verify-diff-clean data.
- Determinism check passes (fixed-t reproducibility) — film-ready.
- Nav cross-links on all three pages; WebGL fallback; committed in phases; session
  checkpointed and killed. **Push to the live site only on explicit user approval.**
