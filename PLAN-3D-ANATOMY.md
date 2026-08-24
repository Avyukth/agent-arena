# PLAN v3 — 3D Harness Anatomy (`anatomy3d.html`)

> **Status: PLAN v3 — awaiting approval. No execution started.**
> v1 → v2: first adversarial review (24 findings, 5 critical — spawn syntax, safety posture,
> contract-first, determinism, vendor closure). v2 → v3: second fresh-eyes review (2 reviewers:
> architecture/perf + product), 15 proposals adopted in full — see PLAN-3D-ANATOMY-REVIEW.md
> for each proposal's rationale and the diffs applied here.
> Build an interactive 3D "body" of a coding-agent harness in three.js, driven by the
> 13-organ × 8-harness dissection, built by codex agents in an NTM tmux swarm, shipped as a
> page of agent-arena (agent.mouchak.ai).

---

## 1. Concept

One semi-abstract, translucent **organism** floating in the void — the harness body — with 13
procedural organ meshes placed anatomically. The model (the "brain") floats above, glowing,
deliberately *outside* the body: the point of the whole page.

- **Opening** (virtual clock, `sequence:'assemble'`): organs converge from explode t=1 into
  Claude Code's body over 2.5 s, labels fade in, the brain ignites outside the body under one
  caption — "The model is the brain. Everything else is the body." Then an **attract loop**
  cycles the eight harnesses every 2.5 s until the first user input, then stops and never
  restarts. Skipped when the URL has a hash or reduced-motion is set.
- **Select a harness** (8 pills, site colors) → the body morphs. Three data layers drive it:
  - **Grades** (13×8 matrix): scale + emissive per organ. Non-linear mapping — *exceptional*
    gets a unique treatment (instanced particle corona), not just +scale; *vestigial* is
    shrunken and dim. There is no "absent" state (the data has none — every organ exists in
    every body).
  - **Metrics** (the high-dynamic-range layer): hands size from tool count (7→96, a real 10×
    spread, sqrt/log scaled), nervous pulse *rate* from hook-event count (11→59), body mass
    from log-LOC (not subtle — Kimi at 52K is a small body, Hermes at 2.4M fills the frame).
    This is where the morph drama lives; the grade matrix alone is too flat (95% of cells sit
    in the top two grades).
  - **Body plan** (the silhouette layer): per-harness `bodyplan:{mass, armor, tether}`.
    `armor` (divergence #1) drives the shell material from opaque plated with a seam lattice
    (Codex 1.0, dsh 0.8, Claude Code 0.7) to bare membrane (Kimi, Pi 0.0; Hermes/OMP/OpenCode
    ≈ 0.2–0.3); `tether` (divergence #4) is a per-harness *base explode offset* with thin
    drawn tethers, so dsh's and Pi's heart/hands/nervous float outside the core as detachable
    plugin-organs (dsh, Pi 1.0; OMP 0.4; OpenCode, Hermes 0.3; Kimi 0.2; Claude Code, Codex
    0.0) — the explode slider stacks on top. Digestive `basic` shrinks the shell's intake
    aperture (Codex and Pi's "surprisingly small mouth"). The bodyplan table is hand-curated
    from ANATOMY.md §5, marked interpretive; verify-diff does not cover it.
- **Compare** (`vs` toggle, shift-click a second pill, or `&vs=` in the URL): harness B
  rendered as an in-place wireframe ghost in B's color at B's morph values (shared camera;
  explode applies to both). Organs whose grade differs or whose metric ratio exceeds 1.5× get
  a pulsing outline and a diff label (`Hands · 28 → 96`); matching organs dim to 40%. B's
  coronas are omitted (outline only) so the particle pool is untouched. The HUD grade strip
  shows both rows with differing cells bracketed. Fallback if Phase 3 runs long: **blink
  compare** — hold `B` to flip A/B with instant morphs (zero new rendering).
- **Hover an organ** → DOM-overlay label (organ + metaphor). Hands, nervous, endocrine and
  skeleton labels expand into a **log-scale ruler** with all eight harnesses ticked (current
  harness lit, compare partner outlined). **Click** → side panel: the organ's cross-harness
  **Analysis** paragraph first (its opening clause bolded as the "so what"), then all 8
  harnesses' grades + standout lines, each row linking to `anatomy.html#o-<organ>`.
- **Fault lines**: five HUD chips from ANATOMY.md §5's divergences. Each sets a compare
  preset on its organ with the divergence text as caption — #1 immune Codex↔Pi, #2 hands
  Hermes↔Pi, #3 lungs Codex↔Claude Code, #4 skeleton dsh↔Codex, #5 endocrine Claude
  Code↔OpenCode. These are the tour's beats.
- **Provenance chip** under the identity line: `<repo> @ <ref> · <date> · verified against
  source`; Claude Code's chip is dashed and states the extracted-bundle caveat (`~v2.1.47 ·
  extracted bundle · Feb 2026`, tooltip: dissected from the shipped bundle, not source; six
  months older than the other seven). Panel header links to the ANATOMY.md section anchor.
- **Explode view**: slider pulls the 13 organs apart radially (stacking on the bodyplan
  tether offsets) with all 13 labels legible and in-frame at t=1 (label collision policy
  required); the skin shell fades to wireframe ghost as t→1.
- **Idle life**: heart beats, lungs breathe, neural pulses travel vessel curves to organs
  (seeded RNG — §2 determinism law), DNA helix rotates, immune lattice shimmers. Subtle —
  alive, not busy.
- **One turn** (`sequence:'turn'`, Phase 5 stretch): a packet travels brain → nervous →
  immune → hands → liver → lungs → memory → brain (~5 s), with per-harness station variants
  from a hand-curated `turn[organ][harness]` enum table (immune: kernel/approval/trust;
  liver: spill/redact/hmac/breaker; lungs: local/server/snapcompact; memory:
  transcript/learning); captions = `standouts[organ][harness]`. Runs in compare mode as two
  packets. A "▶ One turn" button.
- **Guided tour** (Phase 5 stretch): a shell-owned keyframe table `TOUR[i] = {state:
  AppState, caption, dur}` — beats = assemble → the five fault-line presets → explode finale
  → grade-matrix outro. Esc exits and restores pre-tour state; Next/Prev + progress dots;
  arrows bound during tour; controls + explode slider disabled during tour, restored on exit.
  The film (§7, backlog) replays the same table frame-stepped. No new scene API.

## 2. Architecture & build laws

| Decision | Choice (v3) |
|---|---|
| Renderer | three.js **0.170.0**, vendored by the ORCHESTRATOR in Phase 0 (`npm pack three@0.170.0`, SHA-256 of tarball + each file recorded in BUILD-NOTES). Full closure: `vendor/three.module.min.js` (the minified build — ~0.7 MB vs 1.3 MB) + `vendor/addons/controls/OrbitControls.js` + `vendor/addons/postprocessing/{Pass,EffectComposer,RenderPass,ShaderPass,MaskPass,UnrealBloomPass,OutputPass}.js` + `vendor/addons/shaders/{CopyShader,LuminosityHighPassShader,OutputShader}.js`, wired by an **import map**: `{"imports":{"three":"./vendor/three.module.min.js","three/addons/":"./vendor/addons/"}}` |
| State (day-one law) | The shell owns ONE plain-JSON **`AppState`**: `{v:1, harness, vs:null\|id, organ:null\|id, explode:0..1, morph:null\|{fromPose,at}, camera:null\|{theta,phi,r,target}, sequence:null\|{name,u}, tour:null\|{beat}, reducedMotion, seed}`. The scene exposes **`render(state, t)`** as a pure function — same `(state,t)` ⇒ same frame — plus `currentPose()` (13 organs × {scale,emissive,corona}, used by the shell to fill `morph.fromPose` at switch time so double-switches never pop) and `snapshot()` (JSON of per-organ transforms + camera + pulse positions, rounded 1e-4). No scene method mutates state. The shell is a reducer: pill click → `{...state, harness, morph:{fromPose: scene.currentPose(), at:t}}`; first pointer-down on the canvas → `camera:null` (OrbitControls takes over); when `camera` is non-null the shell lerps the controls toward it each frame. Public subset mirrored in the URL hash `#h=&vs=&o=&x=&c=` (`replaceState` ≤4 Hz for continuous inputs, `pushState` for harness/organ); `popstate` and initial hash apply instantly (`morph:null`) regardless of reduced-motion — a deep link is a destination, not a transition. `?test=1` exposes `window.__anatomy = {apply(state), step(t), snapshot()}`. Tour beats, film beats, deep links, context-loss restore and the determinism proof are all "apply an AppState, call render" — none needs a contract change |
| Determinism (day-one law) | All animation is a pure function of the virtual clock; **no `THREE.Clock`, `performance.now`, or `Math.random` inside scene code**; seeded RNG (mulberry32) for pulse targets; poses/sequences are keyframe tables evaluated at `t`. **Clock definition:** the shell accumulates `t += min(Δwall, 1/30)` per RAF frame (real-time speed on 60/120 Hz, pause on hidden tab — no jump, no catch-up); this is the only place wall time is read for animation (the quality governor is the one other sanctioned `performance.now` reader — it lives in the shell and never feeds `t`). All transition timestamps (`morph.at`, tour beat starts) are virtual `t`. Reduced motion never freezes `t`. Test/film adapters set `t` directly via `__anatomy.step(t)`; the RAF adapter is off in test mode |
| Labels | DOM-overlay divs positioned per-frame via `Vector3.project()`, `pointer-events:none`, site tokens (DM Mono/Outfit), hidden when behind camera (z>1), `aria-hidden`. **No canvas text, no CSS2DRenderer, no emoji drawn into textures.** Label layer hidden until `document.fonts.ready`; collision layout computed once then (and on resize), never per frame; projection runs after `controls.update()` and before the composer render (labels must not lag the mesh by a frame); positions rounded `translate3d`, `will-change: transform` |
| Renderer hygiene | ACES tone mapping, `outputColorSpace = SRGBColorSpace`, `setSize(w,h,false)` (the `false` is load-bearing); `ResizeObserver` on the canvas *container* (`contain: layout paint; isolation: isolate`, height `100dvh` with `100vh` fallback), 2 px dead-band; renderer `setSize` immediate, `composer.setSize` **debounced 120 ms** (bloom mip targets reallocate once per resize gesture, never per iOS URL-bar scroll tick); DPR changes (monitor moves) via the same path — renderer never recreated; WebGL2 probed before `createScene` (`webglfailed` reason `'no-webgl2'`, notice says why); `HalfFloatType` bloom targets, GPU allocation ≤64 MB at T2 (logged once via `renderer.info` in P4 gate evidence); `webglcontextlost` → preventDefault + pause, `restored` → rebuild composer + `render(state,t)` (a one-liner under the state law); exactly one WebGL canvas on the page (any film teaser is a `<video>`); zero-allocation render loop; OutputPass AFTER bloom |
| Quality tiers T0–T3 | `dpr 2/½-bloom → 1.5/½ → 1.25/¼ → 1/off`. The device heuristic picks the *starting* tier only (`coarse pointer \|\| width<768 → T2`; else T1; T0 only on dpr≤1.5 desktops); a shell-side **frame-time governor** (60-frame EMA > 20 ms for 2 s → `setTier(lower)`; never steps up; ignores the 2 s after load and after visibility changes) does the rest. Tier is **presentation-only** — DPR, bloom resolution/enable, shadows, pulse *visibility* (`.visible`/instance count) — never state or particle count, so `snapshot()`, goldens and the film are tier-invariant; `?tier=Tn` locks it for tests; `data-tier` on `<html>`. `renderer.compile()` warm-up (coronas + pulses visible) before frame 1. Budgets: ≤60k tris, ≤60 draw calls, pulses + coronas as two `InstancedMesh`es, ≤3 material archetypes (organ / translucent skin / additive sprite) sharing programs. Touch: `touch-action` + gesture-gated preventDefault — one-finger orbit only when the gesture starts on the canvas; the page must scroll past the hero on mobile. Tab-hidden pauses RAF |
| Load budget | `<link rel=modulepreload>` for three + scene.js placed before the import map; `preconnect` fonts.gstatic. Total transfer ≤1.0 MB raw / ≤320 KB gz; `js/*` combined ≤80 KB; `data.js` ≤40 KB; first `render()` ≤1.5 s at 390 px with 4× CPU throttle. Checked by `check.mjs smoke` from the Playwright request log |
| Reduced motion | `state.reducedMotion=true` (shell sets from matchMedia, re-evaluated on change): idle life + autorotate + inertia off, morphs and camera moves instant, opening skipped, no attract loop, tour = stepped stills; `t` keeps advancing. Hash/popstate-applied states are always instant regardless |
| A11y | All data reachable in real DOM (analysis-first panel + a real list of 13 organs); ←/→ cycles organs, Enter selects, Esc exits/restores; throttled `aria-live` announcing the **identity line** on harness switch (not the exceptional count — "not a quality ranking" per anatomy.html) |
| Network | Import map + vendored files only. Page allow-list for the gate (`rg -n "https?://" js/ anatomy3d.html`): `fonts.googleapis.com`, `fonts.gstatic.com`, `googletagmanager.com` (GA parity — deliberate) |
| Data | `js/data.js` **generated mechanically** by `tools/gen-data.mjs` over ANATOMY.md; `tools/verify-data.mjs` re-parses and deep-diffs at every gate. See §4.3 for the schema and extraction rules |
| Fallback | WebGL2-unavailable → styled notice (naming the reason) linking anatomy.html; `<noscript>` same |
| Skill deviations (declared) | Physics skill **Mode S** (showcase; postprocessing budgeted) but **determinism NOT relaxed** (overridden — the virtual-time law has four consumers: opening, tour, one-turn, film). Anatomy skill's single-file law deviated to a multi-file site page; its import-map discipline retained |

## 3. Organ layout sketch (front view)

```
            [ BRAIN — the model, outside the body ]
                     🎨 skin = outer shell (armor 0..1)
        ⚡ nervous — vessel curves linking all organs
   🫁 lungs   🫀 heart   🫁 lungs        (chest; tethered organs float outside on high-tether bodies)
        🧪 liver     💾 memory           (upper abdomen)
   ✋ hands (L/R limbs, sized 7→96)  🛡️ immune (ribcage lattice)
        🍽️ digestive (coiled tube; aperture shrinks when basic)
        🎛️ endocrine (satellite glands)
        🐣 reproductive (pelvis)   🧬 dna (double helix, spine)
            🦴 skeleton = armature everything hangs on
```

## 4. The Contract (Phase 0 artifacts)

Committed by the orchestrator on `feat/anatomy3d` BEFORE any pane starts; panes treat as law:

1. **`BUILD-NOTES-3D.md`** — distilled doctrine from both three.js skills, opening with the
   Mode-S declaration and deviations (§2), then: the AppState + determinism + clock laws, the
   renderer-hygiene block, the DOM-label law, tier/governor spec, load budgets, pitfall radar
   (checked at every gate), and the vendor manifest (version + SHA-256).
2. **`js/scene.js` stub** (cod-A takes ownership at Phase 1) — frozen API:
   `createScene(canvas, data, {tier}) → {render(state,t), currentPose(), snapshot(), resize(w,h,dpr), setTier(tier), dispose()}`
   + events `organhover(id|null)`, `organselect(id)`, `ready`, `webglfailed`. The **`AppState`
   schema** (JSDoc-typed, `v:1`) lives in the stub. The HTML shell owns the RAF loop, the
   state object, the URL hash, and `window.__anatomy = {apply, step, snapshot}` when
   `?test=1`. Canonical IDs: harness slugs `claude, codex, dsh, hermes, kimi, omp, opencode,
   pi` (matching anatomy.html CSS vars); organ slugs = the 13 grade-matrix rows. After P0,
   any contract change is a P0-style orchestrator commit + re-ACK by both panes; no known
   revisions are pending (the AppState design absorbed reduced-motion and tour).
3. **`js/data.js` schema + generator + verify** — shape:
   `{harnesses:{id,name,color,identity,metrics,metricsNum,bodyplan,provenance}, organs:{id,name,emoji,metaphor,analysis,anchor2d,anchorMd}, grades[organ][harness], standouts[organ][harness], divergences[5]:{n,title,text,organ,a,b}, turn[organ][harness]}`.
   Grade enum: `vestigial|basic|developed|exceptional` (no absent). Parsed mechanically:
   grades + standouts + metrics from ANATOMY.md's tables; each `**Analysis.**` paragraph into
   `organs[].analysis`; §5's numbered list into `divergences`; `provenance` from a new **§6
   Provenance** table added to ANATOMY.md in Phase 0 (8 rows: harness, ref, snapshot date,
   method — the hashes currently live only in anatomy.html's footer; ANATOMY.md's false
   "JSONs in this directory" footer is corrected). `metricsNum` extraction rules (fixed, so
   drift is visible): tools/hooks = first integer in the cell; providers = largest integer,
   `open:true` if the cell contains "any"; LOC = sum of `~N[KM] LOC` figures with Claude Code
   pinned to 1000K. Expected output (checked by verify): tools 28/34/59/96/19/32/17/7 · hooks
   15/11/59/37/13/25/21/34 · providers 1/5/open/109/6+open/64/75/40 · LOC(K)
   1000/1400/254/2400/52/960/667/146; sanity anchors: 8 harnesses, 13 organs, 104 grade
   cells, only vestigial cell = reproductive/pi. `bodyplan` and `turn` are **hand-curated**
   (interpretive, derived from §5 + §4), marked as such, excluded from verify-diff. The
   anchor map carries one exception: anatomy.html's reproductive tab id is `o-repro`.
4. **`AGENTS.md`** (repo law for the swarm): ownership map (cod-A: `js/scene.js` +
   `js/organs.js` + `js/tour.js` if created; cod-B: `anatomy3d.html` + `js/panel.js` +
   generated `js/data.js` (runs the generator, never edits it); orchestrator: `vendor/`,
   `tools/`, `tests/`, `BUILD-NOTES-3D.md`, `AGENTS.md`, `feat/anatomy3d` merges); shared
   files (index.html, anatomy.html) only in Phase 4, cod-B first, orchestrator after cod-B's
   commit lands; commit convention `feat(3d): phase N — <summary>`, commit before reporting
   done; **add-by-path law**: `git add <explicit owned paths>` only — `git add -A`, `git add
   .`, `git commit -a`, and touching `.git/index.lock` are forbidden; a commit whose `--stat`
   lists a file outside the pane's column is reverted; network law + allow-list; honest
   credit (no pane closes a gate; a claim without a commit is not done); `tests/golden/`
   rebless requires orchestrator review.

## 5. Execution — NTM swarm (corrected against live contracts)

Environment facts (verified): NTM 1.7.0 (no `--capability-compact`, no `--verify-boot`, no
effort qualifiers — trust only the bare `ntm --robot-capabilities` payload); codex-cli
0.149.0; the configured codex template launches `--dangerously-bypass-approvals-and-sandbox`;
model alias `max` = gpt-5.1-codex-max; `default_codex = "gpt-4"` is a landmine — **every
spawn/add/respawn must carry `:max` explicitly**.

```bash
git switch -c feat/anatomy3d                                     # P0 lands here; main (the GitHub Pages deploy branch) untouched until push approval
ntm spawn agent-arena --label=anatomy3d --cod=2:max --worktrees  # each pane: own worktree + branch ntm/agent-arena--anatomy3d/<pane>, forked post-P0
tmux resize-window -t agent-arena--anatomy3d -x 420 -y 110
for wt in <pane worktrees>; do git -C "$wt" remote set-url --push origin no_push; done  # no pane can ever push
ntm --robot-snapshot                                             # verify boot: pane PIDs + current cmd + worktree paths
```

**Safety posture, stated truthfully**: panes run the configured bypass template (no sandbox,
no approval dialogs — nothing to "watch for"). Containment = disjoint file ownership +
**per-pane git worktrees** (no shared index, no shared working tree — the only way two
bypass-mode processes commit safely) + the add-by-path law + no-push remotes +
orchestrator-only merges into `feat/anatomy3d` at every gate, testing the integration
checkout and never a pane's tree. `main` is modified only by the human-approved wrap bead.

| Pane | Owns | Deliverable |
|---|---|---|
| cod-A "sculptor" | `js/scene.js`, `js/organs.js` (+ `js/tour.js` P5) | Scene, organs, bodyplan + morphs, idle life, compare ghost, sequences — all as pure `render(state,t)` |
| cod-B "physician" | `anatomy3d.html`, `js/panel.js`, generated `js/data.js` | Shell + clock + hash + reducer, pills, panel, fault lines, rulers, keyboard, opening/attract, share stubs, fallback |
| orchestrator | `vendor/`, `tools/`, `tests/`, BUILD-NOTES, AGENTS.md, merges | Contract, data pipeline, check.mjs + goldens, gates, integration, ui-polish |

cod-B may run AHEAD of cod-A across phase boundaries (its work gates on data correctness,
not visuals) — no strict lockstep.

**Dispatch & completion mechanics** (per phase):
- Orders: `ntm --robot-send=agent-arena--anatomy3d --panes=<W.P> --msg-file=<order.md>` with
  `--robot-ack` receipt; user pane excluded by default.
- Phase 0 ACK gate: each pane replies `ACK-3D <first-8-hex sha256 of BUILD-NOTES-3D.md>` plus
  the three pitfall-radar items it judges highest-risk for its files (hash proves the
  committed version was read; picks prove comprehension).
- **Gate merge**: `git merge --no-ff ntm/agent-arena--anatomy3d/<pane>` for both panes into
  `feat/anatomy3d` (conflict-free by ownership); run the gate checks on the integration
  checkout; on pass, fast-forward each pane worktree onto the merge (`git -C <wt> merge
  feat/anatomy3d`) so each pane sees the other's landed work. The integration branch is never
  left red. On fail: rework order to the owning pane with the specific defect.
- Completion = `ntm --robot-activity --activity-type=codex` shows the pane idle **and** its
  `feat(3d): phase N` commit exists **and** the gate passes: **`tools/check.mjs all` green on
  the integration checkout** (data · determinism replay · state goldens · fuzzy pixel goldens
  · smoke — each stage active from the phase that introduces it) PLUS two eyeballed
  screenshots at 1440/390 (Claude-in-Chrome, or Playwright's own if unavailable — the script
  never depends on the interactive browser) PLUS the phase's one human judgment. Poll ~2–3
  min; 30-min per-phase timeout → diagnose (robot-tail) before interrupting.
- End of run: `ntm checkpoint`, then `ntm kill agent-arena--anatomy3d --force` after
  blast-radius verification.

**`tools/check.mjs`** (orchestrator, committed Phase 1, grown per phase):
- `data` — verify-data (P1+).
- `determinism` (P1+) — fresh page ×2 at `?tier=T1&test=1`, apply a fixed AppState script
  (t=0..10; harness switch at 2, explode at 6, focus at 8), `snapshot()` per step,
  byte-identical or name the first diverging key. Runs against the P1 stub → trivially green,
  proving the harness before the scene exists.
- `golden-state` (P2+) — 6 named `(state,t)` frames → `snapshot()` JSON vs
  `tests/golden/state/*.json` (exact; 1e-4 rounding; `UPDATE_GOLDENS=1` + reviewed `git diff`
  to rebless).
- `golden-pixel` (P3+) — 3 named frames (hermes t=3 @1440; pi explode=1 @390; codex
  organ=immune @1440) → PNG vs `tests/golden/pixel/*.png`, pixelmatch ≤0.5% differing pixels
  (**fuzzy by design** — GPU raster isn't bit-stable across Chrome versions; SwiftShader
  forced; `fonts.ready` awaited; DOM label layer hidden for the pixel diff, asserted
  separately). Golden dirs carry `PROVENANCE.md` (Chrome version, command).
- `smoke` (P4) — page loads clean; zero console errors; requests ⊆ allow-list; byte budgets
  from the request log; `data-tier` correct at 1440×900 and 390×844; pill click flips
  identity/HUD/`data-harness`; keyboard path (→, Enter, panel 8 rows, Esc); panel
  spot-asserts (immune/codex "exceptional", reproductive/pi "vestigial"); `?nowebgl` fallback
  renders; hash round-trip (`#h=pi&x=1` loads exploded Pi); verify-data subprocess exit 0.

**Phases** (est. 3–6 h wall-clock for 1–4; cod-A is the bottleneck, art-rework dominated):

0. **Contract & vendor** — orchestrator only: §4 artifacts (AppState contract, extended data
   pipeline incl. analysis/divergences/provenance/metricsNum/bodyplan/turn parsers, ANATOMY.md
   §6 Provenance table + footer fix, AGENTS.md with worktree/add-by-path/ownership law),
   vendored minified three.js closure, `feat/anatomy3d` branch, spawn `--worktrees` + no-push
   remotes. *Gate: files in git; both panes ACK per the hash protocol.*
1. **Scaffold** — cod-A: gray body, 13 placeholder organs on the armature, orbit, DOM labels
   (fonts.ready-gated); cod-B: shell + import map + modulepreload + clock law + hash parsing
   + reducer + generated data.js + fallback; orchestrator: `check.mjs` with `data` +
   `determinism` stages. *Gate: serves clean, console empty, network ⊆ allow-list,
   `check.mjs data determinism` green.*
2. **Morph + bind** — cod-A: grade layer + metrics layer + **body plan** (armor material,
   tether offsets, mass, aperture) in `render(state,t)` via `lerp(fromPose, targetPose,
   ease)`; cod-B: pills + identity line + provenance chip + Copy view/Save PNG; orchestrator:
   first 6 state goldens. *Gate ("drama check", subjective on purpose): pi shows vestigial
   reproductive + tiny hands; hermes huge hands + dense pulses; codex armored + exceptional
   immune corona; **Pi and dsh read as octopi (tethered organs, no shell), Codex reads as
   armored, Kimi is visibly the smallest body**; switching unmistakable at a glance.*
3. **Life + detail + compare** — cod-A: heartbeat/breath/seeded pulses/helix/shimmer,
   raycaster events, explode, **compare ghost + diff outlines**; cod-B: analysis-first panel,
   `vs` toggle + diff HUD, fault-line chips, metric rulers, keyboard, reduced-motion,
   a11y list; orchestrator: pixel goldens. *Gate: labels correct incl. explode t=1 legibility
   after fonts.ready at both widths; `check.mjs determinism` green (scripted, not console);
   panel matches ANATOMY.md for 2 sampled organs; Hermes vs Pi shows
   hands/reproductive/immune outlined and 9 organs dimmed; goldens blessed after review.*
4. **Polish + integrate** — cod-A: bloom (threshold: only organ emissive + brain bloom;
   skin/void under threshold) + OutputPass, tiers via `setTier`, contextlost/restore, resize
   laws, assemble sequence; cod-B: frame-time governor, attract loop, share stubs, nav links
   in index.html + anatomy.html **first** (plus a `hashchange` handler in anatomy.html so
   `#o-<organ>` opens that tab), THEN orchestrator: OG PNGs + 8-second attract-loop gif
   teaser captured at the gate, `smoke` stage + budgets, `ui-polish` passes (never concurrent
   with cod-B on shared files). *Gate: screenshots 1440/390 ×3 harnesses + explode + panel;
   no governor step-down at 1440 (T1 start) nor at 390 emulation with 4× CPU throttle (T2
   start); heap flat over 60 s; pitfall radar; `check.mjs all`; ownership audit.*
5. **(Stretch) One turn + tour** — cod-A: `turn` sequence (station variants from the `turn`
   table), then `TOUR[]` (the fault-line presets sequenced on the virtual clock; Esc/dots/
   arrows per anatomy-skill Tier 1); cod-B: tour captions/dots UI. *Gate: determinism replay
   of both sequences identical twice; Esc restore verified.*

## 6. Skill arsenal

| Skill | Used by | When | Contribution |
|---|---|---|---|
| `threejs-model-anatomy` | orchestrator → BUILD-NOTES | Phase 0 | Genre patterns: parts registry, isolate/explode, DOM-label projection, tour tier spec, import-map discipline |
| `threejs-visualizations-…-real-physics` | orchestrator → BUILD-NOTES + gates | Phase 0 + gates | Mode-S doctrine, renderer non-negotiables, touch/mobile laws, pitfall radar |
| `testing-golden-artifacts` | orchestrator | P2–P4 | Exact state goldens + fuzzy pixel goldens, PROVENANCE files, rebless protocol |
| `ui-polish` | orchestrator | Phase 4 | Iterative polish passes (after cod-B's nav commit lands) |
| `animated-explainer` | orchestrator | post-ship backlog | 2D animated-SVG hero for anatomy.html |
| `dev-browser` / `e2e-testing-for-webapps` | orchestrator | gates (fallback) | Playwright verification patterns |

## 7. The dissection film — HyperFrames (backlog)

Deferred to a follow-up plan. Kept from it: the §2 determinism law (now consumed by four
cheaper features — the opening, the fault-line tour, the one-turn sequence, and deep links)
and the **8-second capture of the attract loop** taken at the P4 gate as the social teaser.
With AppState, the film is a frame-stepping adapter over `TOUR[]` (`beat = {state, t0, t1}`
bound to hyperframes' `data-start`/`data-duration`) — a one-day follow-up whenever wanted,
not a phase of this run. Machine prereqs already verified (Node v24.16.0, ffmpeg 8.1.2);
the hyperframes package itself gets its preflight in that follow-up.

## 8. Risks & mitigations (v3)

- **Grade data too flat for drama** → metrics + bodyplan layers are the primary morph
  drivers; the P2 gate checks "unmistakable at a glance" explicitly.
- **Pane conflicts / index.lock races / cross-pane `git add -A` pollution / accidental
  deploy** → per-pane worktrees, add-by-path law, no-push remotes, orchestrator-only merges
  into `feat/anatomy3d`; `main` touched only by the human wrap bead; Phase-4 shared-file
  edits strictly sequenced.
- **Codex invents its own API/schema** → Phase 0 AppState contract + ACK-hash gate; the
  freeze is real (no revisions pending); divergence caught at the first gate merge diff.
- **Silent data transposition** → mechanical generator + verify-diff + fixed metricsNum
  rules with expected outputs, at every gate.
- **Determinism drift** → `check.mjs determinism` at every gate from Phase 1; goldens from
  Phase 2; any `THREE.Clock`/`Math.random`/`performance.now` in scene code fails the phase.
- **Perf on real phones** → frame-time governor (step-down only), debounced composer resize,
  `100dvh`, WebGL2 probe, memory ceiling, single canvas; gate at 390 px with 4× throttle.
- **Label layout races** → fonts.ready gating + collision layout once; pixel goldens await
  fonts.ready.
- **NTM/codex doc drift** → trust only the live `ntm --robot-capabilities` payload; every
  add/respawn carries `:max`.
- **Stalls** → bypass template = no dialogs; timeout→diagnose→interrupt ladder; cod-B
  decoupled from cod-A's clock; early merges available on request.

## 9. Definition of done

- `anatomy3d.html` self-contained (import map + minified vendor), within the load budgets,
  no governor step-down on the gate machines, phone tier clean.
- 8 harnesses morph per grades AND metrics AND bodyplan; compare mode with diff outlines;
  analysis-first panel; fault-line chips; provenance chips; opening + attract loop; metric
  rulers; 13 organs hover/click with verify-diff-clean data.
- Every view is a URL; back/forward never re-animates; the 8 share stubs unfurl with the
  correct per-harness image.
- `tools/check.mjs all` green on the final integration commit; goldens committed with
  provenance — film-ready by construction.
- Nav cross-links on all three pages (+ anatomy.html hash→tab); WebGL2 fallback names its
  reason; committed in phases on `feat/anatomy3d`; session checkpointed and killed.
- **Merge to `main` and push to the live site only on explicit user approval** (the human
  wrap bead).

---

## Addendum v3.1 — bv-driven concurrency rewire (beads are authoritative)

Applied after two bead polish rounds + a fresh-eyes audit; the bead graph, not §5 above, is
now the execution truth. Summary of what changed vs the 2-pane plan:

1. **Four panes, not two** (`--cod=4:max --worktrees`): A = `js/scene.js` (renderer/camera/
   raycaster/post/tiers), B = shell/panel/data (unchanged), C = `js/organs.js` (meshes,
   registry, targetPose layers, compare ghost), D = `js/life.js` + `js/tour.js` (idle life,
   assemble/turn sequences, TOUR[]). Module seams are pure functions of `(state, t, data)`
   declared in the P0 contract — width without coupling; single-owner files keep worktree
   merges conflict-free.
2. **Work starts on artifact edges, not gate edges**: bv betweenness showed the three gates
   as the graph's top bottlenecks (363/272/242). Subtask start-edges now follow real
   artifacts (organs registry, interp spine, tether offsets, clock/shell); the gates still
   chain, still verify on the integration branch, and still pace umbrella closures + rework —
   quality checkpoints without serializing structurally independent work. Post-rewire, the
   top bottleneck is the P0 spawn/ACK funnel (426) — the one intentional serialization.
3. **Audit corrections folded in** (fresh-eyes round 2): diffOrgans rule tightened to grade
   gap ≥2 OR metric ratio >1.5× (hermes-vs-pi = hands/skeleton/endocrine/reproductive
   outlined — selective by design); gen-data also produces identity/name/emoji/color via
   fixed maps; locK language-token extraction rule; stub snapshot() echoes (state,t); the six
   state goldens are named; label text specced; reducedMotion's reducer half owned; spawn
   hard-depends on verify-data; session cleanup has a P5 precondition.
