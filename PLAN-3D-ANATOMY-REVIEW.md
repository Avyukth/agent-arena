# PLAN v2 → v3 — Fresh-eyes review: proposed revisions with rationale and diffs

Method: two clean-context reviewers (architecture/robustness/performance; product/features) read
PLAN-3D-ANATOMY.md v2, the 27 beads, ANATOMY.md, anatomy.html, and the three.js + golden-artifact
skills; the orchestrator synthesized, adjudicated conflicts, and wrote the diffs. All diffs are
against PLAN-3D-ANATOMY.md v2 (commit 1b0083c). Ranked by value ÷ cost. Proposals 1–3 are one
design (pure state → scriptable proof → safe parallelism) and should be adopted together.

---

## 1. Replace the method-call scene API with one serializable `AppState` + `render(state, t)`, mirrored into the URL hash

**Problem.** §4.2 freezes `createScene(canvas, data) → {setHarness(id,{animate}), focusOrgan(id|null), setExplode(t01), update(tSeconds), …}`. An imperative API forces the scene to hide state (an in-flight morph = from/to/started-at inside a closure), so the visible frame depends on call *ordering and timing*, not on `t`. The plan then pays for this repeatedly: bead p4a asks for "one serializable object" the contract doesn't have; p3b needs a contract revision for reduced motion; p5-tour needs a `tourbeat` event contract addition; the P3 determinism proof is "drive the scene manually from the console … twice"; the hyperframes beats have nothing to bind to. Two contract revisions are scheduled before a line of code exists — that is the tell. Separately, there is no URL state at all: a page whose payoff is "look at Hermes' hands vs Pi's" cannot be shared.

**Change.** The shell owns ONE plain-JSON `AppState`; the scene is a pure function of `(state, t)`:

```js
{ v:1, harness:'hermes', vs:null|'pi', organ:null|'immune', explode:0,
  morph:null|{fromPose:number[], at:4.2},      // fromPose = scene.currentPose() copied at switch time; at = virtual t
  camera:null|{theta,phi,r,target},            // null = OrbitControls owns it; non-null = authored pose
  sequence:null|{name:'assemble'|'turn', u:0.3}, tour:null|{beat:3},
  reducedMotion:false, seed:1337 }
```
Contract: `createScene(canvas, data, {tier}) → { render(state,t), currentPose(), snapshot(), resize(w,h,dpr), setTier(tier), dispose() }` + events `organhover`, `organselect`, `ready`, `webglfailed`. The shell is a reducer (pill click → `{...state, harness, morph:{fromPose: scene.currentPose(), at:t}}`; first pointer-down on canvas → `camera:null`). Public subset mirrored in the hash `#h=hermes&vs=pi&o=immune&x=0.6&c=θ,φ,r,tx,ty,tz` (`replaceState` ≤4 Hz for continuous inputs, `pushState` for harness/organ); `popstate` and initial hash apply instantly (`morph:null`). `?test=1` exposes `window.__anatomy = {apply(state), step(t), snapshot()}`. HUD gets "Copy view" and "Save PNG" (render-then-`toBlob` in one tick; `preserveDrawingBuffer` stays false). 8 generated `share/<id>.html` stubs with per-harness OG tags redirect to `#h=<id>`.

**Rationale.** Determinism law + pure state yields, for free and with zero contract revisions: deep links, back/forward, context-loss restore (re-render the same state), a scriptable P3 proof, golden frames, tour beats (`TOUR[i] = {state, caption, dur}`), film beats, reduced motion as a flag, and compare mode (`vs`). Cost: cod-A must compute `pose = lerp(fromPose, targetPose(harness), ease((t−at)/0.8))` instead of hiding a tween — less code, not more. Risk: double-switch mid-morph — solved because `fromPose` is the *current interpolated* pose (that is why `currentPose()` exists).

```diff
@@ §2 Architecture & build laws — after "Determinism (day-one law)" row @@
+| State (day-one law) | The shell owns ONE plain-JSON `AppState` (`harness, vs, organ, explode, morph{fromPose,at}, camera|null, sequence, tour, reducedMotion, seed`); the scene exposes `render(state,t)` as a pure function — same `(state,t)` ⇒ same frame — plus `currentPose()`/`snapshot()`. No scene method mutates state. Public subset mirrored in the URL hash (`#h=&vs=&o=&x=&c=`; `replaceState` ≤4 Hz for continuous inputs, `pushState` for harness/organ); `popstate` + initial hash apply instantly regardless of reduced-motion. Tour beats, film beats, deep links, context-loss restore and the determinism proof are all "apply an AppState, call render" |
@@ §4 The Contract — item 2 @@
-2. **`js/scene.js` stub** (cod-A takes ownership at Phase 1) — frozen API:
-   `createScene(canvas, data) → {setHarness(id,{animate}), focusOrgan(id|null), setExplode(t01), update(tSeconds), resize(w,h,dpr), dispose()}`
-   + events `organhover(id|null)`, `organselect(id)`, `ready`, `webglfailed`. The HTML shell
-   owns the RAF loop.
+2. **`js/scene.js` stub** (cod-A takes ownership at Phase 1) — frozen API:
+   `createScene(canvas, data, {tier}) → {render(state,t), currentPose(), snapshot(), resize(w,h,dpr), setTier(tier), dispose()}`
+   + events `organhover(id|null)`, `organselect(id)`, `ready`, `webglfailed`. The `AppState`
+   schema (JSDoc-typed, `v:1`) lives in the stub. The HTML shell owns the RAF loop, the state
+   object, the URL hash, and `window.__anatomy={apply,step,snapshot}` when `?test=1`.
+5. **URL state + share (cod-B):** hash = the public AppState; HUD "Copy view" / "Save PNG";
+   generated `share/<id>.html` stubs with per-harness OG tags + `og/<id>.png` captured at the
+   P4 gate, redirecting to `anatomy3d.html#h=<id>`.
@@ §1 Concept — Guided tour bullet @@
-- **Guided tour** — moved to Phase 5 (its only hard consumer is the film; it rides the same
-  keyframe timeline).
+- **Guided tour** — Phase 5. A shell-owned keyframe table `TOUR[i] = {state: AppState, caption, dur}`
+  (beats = the fault-line presets of §1, see proposal 10); the film replays the same table
+  frame-stepped. No new scene API.
@@ §9 Definition of done @@
+- Every view is a URL; back/forward never re-animates; the 8 share stubs unfurl with the right image.
```
Beads touched: p0-contract-stubs (rewrite), p2a (render/lerp wording), p3b (delete contract-revision paragraph; `state.reducedMotion` from matchMedia), p4a (contextlost = re-render state), p5-tour (delete `tourbeat`), p2b (+hash, Copy view, share stubs).

---

## 2. Per-pane git worktrees, an integration branch, add-by-path law, no-push panes

**Problem.** §5 spawns two `--dangerously-bypass-approvals-and-sandbox` codex processes into ONE working tree on `main` — the GitHub Pages deploy branch, already 4 commits ahead of origin. Disjoint file ownership prevents content conflicts but nothing protects the shared index or tree: (1) two `git commit`s in the same second → `index.lock` race, and a bypass-mode agent's next move is `rm .git/index.lock`; (2) codex's reflex `git add -A`/`commit -a` sweeps the other pane's half-written files into a mislabeled commit, making the P4 ownership audit fail for a cause nobody created; (3) the gate serves the working tree, so the orchestrator reviews an unknown mix of both panes' committed+uncommitted state; (4) one accidental `git push` from a pane ships an unfinished page to agent.mouchak.ai. Also an ownership contradiction: AGENTS.md gives `tools/` to cod-B while three beads have the orchestrator committing into it — a guaranteed audit failure under an add-by-path law. The installed NTM has the fix built in (`ntm spawn --worktrees`).

**Change.** Phase 0 lands on a new integration branch `feat/anatomy3d`; `main` untouched until the human push bead. Spawn with `--worktrees` (each pane: own dir + branch `ntm/agent-arena--anatomy3d/<pane>`, forked post-P0 so vendor/stub/data/AGENTS.md are present). Gate = orchestrator `git merge --no-ff` both pane branches into `feat/anatomy3d`, test the integration checkout, then fast-forward each pane's branch onto the merge so cod-B sees cod-A's real scene.js after every gate. AGENTS.md law: `git add <explicit owned paths>` only; `-A`, `.`, `commit -a`, touching `index.lock` forbidden. Each pane worktree gets `git remote set-url --push origin no_push`. `tools/` and `tests/` become orchestrator-owned (cod-B runs the generator, never edits it).

**Rationale.** One flag removes an entire class of ghost failures that would each burn a 30-min timeout cycle, makes the gate artefact explicit (a merge commit), and closes the plan's only path to an accidental production deploy. Cost: ~1 min per gate. Risk: cod-B sees cod-A's work only at gate merges — that is what the P0 stub is for; an early merge is a 10-second orchestrator operation if needed.

```diff
@@ §5 command block @@
-tmux resize-window -t agent-arena--anatomy3d -x 420 -y 110   # after spawn
-ntm spawn agent-arena --label=anatomy3d --cod=2:max           # NO effort qualifier (template hardcodes high)
-ntm --robot-snapshot                                          # verify boot: pane PIDs + current cmd
+git switch -c feat/anatomy3d                                    # P0 lands here; main untouched until push approval
+ntm spawn agent-arena --label=anatomy3d --cod=2:max --worktrees # own worktree + branch per pane, forked post-P0
+tmux resize-window -t agent-arena--anatomy3d -x 420 -y 110
+for wt in <pane worktrees>; do git -C $wt remote set-url --push origin no_push; done
+ntm --robot-snapshot                                            # verify boot: PIDs + current cmd + worktree paths
@@ §5 Safety posture @@
-Containment = disjoint file ownership + git (clean
-tree, phase commits, orchestrator reviews diffs at every gate) + the repo-scoped session.
+Containment = disjoint file ownership + per-pane git worktrees (no shared index, no shared tree —
+the only way two bypass-mode processes commit safely) + add-by-path law (`git add -A`/`commit -a`
+forbidden) + no-push remotes in pane worktrees + orchestrator-only merges into `feat/anatomy3d`
+at every gate; `main` (the deploy branch) is modified only by the human-approved wrap bead.
@@ §5 pane table @@
+| orchestrator | `vendor/`, `tools/`, `tests/`, `BUILD-NOTES-3D.md`, `AGENTS.md`, `feat/anatomy3d` merges | contract, data pipeline, check.mjs + goldens, gates, integration |
@@ §5 Dispatch & completion mechanics @@
+- Gate merge: `git merge --no-ff ntm/agent-arena--anatomy3d/<pane>` for both panes into
+  `feat/anatomy3d`; run `tools/check.mjs all` on the integration checkout; on pass, fast-forward
+  each pane worktree onto the merge. The integration branch is never left red.
@@ §8 Risks @@
-- **Pane conflicts** → disjoint ownership; Phase-4 shared-file edits strictly sequenced.
+- **Pane conflicts / index.lock races / cross-pane `git add -A` pollution / accidental deploy** →
+  per-pane worktrees, add-by-path law, no-push remotes, orchestrator-only merges; Phase-4
+  shared-file edits strictly sequenced.
```
Beads touched: p0-spawn-ack (flag + no-push), p0-agents-md (branch model, add-by-path, `tools/`→orchestrator), every gate (merge first), wrap-push-approval (merge `feat/anatomy3d`→`main`, then push).

---

## 3. Script-first gates: `tools/check.mjs` (data · determinism replay · exact state goldens · fuzzy pixel goldens · smoke)

**Problem.** p3-gate's determinism proof is a one-time manual console session, yet Phase 4 (bloom, tint, tiers, contextlost, polish) rewrites the code it verified. p4t's smoke suite arrives only in Phase 4 and tests DOM only. Every gate's primary evidence path is Claude-in-Chrome screenshots — a single unverified dependency. Heavy 6–7-item human checklists get skimmed.

**Change.** One runner, committed by the orchestrator in Phase 1 and grown per phase: `check.mjs data | determinism | golden-state | golden-pixel | smoke | all`. Determinism: fresh page ×2 at `?tier=T1&test=1`, apply a fixed AppState script (t=0..10, switch at 2, explode at 6, focus at 8), `snapshot()` per step, byte-identical or name the first diverging key. State goldens: 6 named `(state,t)` frames vs `tests/golden/state/*.json` (exact, 1e-4 rounding, `UPDATE_GOLDENS=1` + reviewed `git diff` to rebless). Pixel goldens: 3 named frames vs PNGs with pixelmatch ≤0.5 % (fuzzy by design — GPU raster isn't bit-stable across Chrome versions; SwiftShader forced; `fonts.ready` awaited; label layer hidden for the pixel diff). Each golden dir carries `PROVENANCE.md`. Gate = `check.mjs all` green on the integration merge + two eyeballed screenshots + the phase's one human judgment ("feels dramatic", "bloom premium").

**Rationale.** Turns the determinism law from a claim into a detector that runs at every gate and outlives the swarm; removes the interactive-browser SPOF (Playwright takes its own screenshots); gates get lighter and therefore actually run. Cost: ~45 min in P1, +15 min per phase. Requires proposal 1. Risk: goldens blessed blindly — mitigated by mandatory diff review at rebless.

```diff
@@ §5 Completion bullet @@
-  the orchestrator's gate check passes
-  (serve + Claude-in-Chrome screenshots at 1440/390px + console/network read + data
-  verify-diff).
+  the orchestrator's gate check passes: `tools/check.mjs all` green on the integration checkout
+  (data · determinism replay · state goldens · fuzzy pixel goldens · smoke — each stage active
+  from the phase that introduces it) PLUS eyeballed screenshots at 1440/390 (Claude-in-Chrome,
+  or Playwright's own if unavailable — the script never depends on the interactive browser).
@@ §5 Phase 1 @@
+   Orchestrator: commit `tools/check.mjs` with `data` + `determinism` stages (runs against the
+   stub → trivially green, proving the harness before the scene exists).
@@ §5 Phase 3 gate @@
-  t=1 legibility; panel data passes verify-diff; determinism check: two runs at fixed t
-  sequence produce identical state.*
+  t=1 legibility after `fonts.ready`; `check.mjs determinism` green (scripted replay, not
+  console driving); first 6 state goldens blessed after review.*
@@ §6 Skill arsenal @@
+| `testing-golden-artifacts` | orchestrator | P2–P4 | exact state goldens + fuzzy pixel goldens, PROVENANCE, rebless protocol |
@@ §9 @@
-- Determinism check passes (fixed-t reproducibility) — film-ready.
+- `tools/check.mjs all` green on the final commit; goldens committed with provenance — film-ready.
```
Beads touched: p3-gate (item 4 → run the script), p4t (becomes the `smoke` stage), NEW bead `[orch] P1: tools/check.mjs skeleton + determinism stage` blocking p1-gate.

---

## 4. Define the virtual clock precisely (clamped-delta accumulation; reduced motion never freezes `t`)

**Problem.** p1b says `update(t)` gets "seconds since start"; §2 says "tab-hidden pauses RAF". Undefined together: if `t = now − t0`, a hidden tab resumes with `t` jumped 10 minutes (heartbeat/pulse phases teleport; the film adapter must fake wall time); if `t = frames/60`, a 120 Hz display runs the resting heartbeat at 2×. Reduced motion "idle life off, morphs instant" is likewise undefined — implemented by freezing `t`, the tour's stepped stills can't advance. cod-A and cod-B would resolve this differently and meet at the P3 gate.

**Change.** Shell law: `t += min(Δwall, 1/30)` per RAF frame — the only place wall time is read for animation; pause on hidden (cancel RAF, reset `last`); all transition timestamps are virtual `t`; reduced motion sets `state.reducedMotion` (idle amplitudes → 0, morphs → step) and `t` keeps running; test/film adapters set `t` directly via `__anatomy.step(t)`.

**Rationale.** One paragraph prevents a guaranteed P3 failure. Cost: zero. Risk: none.

```diff
@@ §2 Determinism row — append @@
+  **Clock definition:** the shell accumulates `t += min(Δwall, 1/30)` per RAF frame (real-time
+  speed on 60/120 Hz, pause on hidden tab — no jump, no catch-up); this is the only place wall
+  time is read for animation. All transition timestamps are virtual `t`. Reduced motion never
+  freezes `t`. Test/film adapters set `t` directly.
@@ §2 Reduced motion row @@
-| Reduced motion | `prefers-reduced-motion`: idle life + autorotate off, morphs instant-set, tour (if present) becomes stepped stills |
+| Reduced motion | `state.reducedMotion=true` (shell sets from matchMedia, re-evaluated on change): idle life + autorotate + inertia off, morphs and camera moves instant, opening skipped, no attract loop, tour = stepped stills; `t` keeps advancing. Hash/popstate-applied states are always instant |
```
Beads touched: p1b (clock text), p3b (reduced motion = state flag).

---

## 5. Frame-time governor that only steps down; tier is presentation-only, never state

**Problem.** §2/p4a pick the tier by `matchMedia`/pointer/width heuristics — wrong on exactly the devices that matter (a 1440 px Intel-iGPU laptop at DPR 2 gets the desktop bloom chain at 2880×1800 and dies; a modern Android at 390 px gets bloom off for nothing). "60 fps desktop" is measured on the orchestrator's Mac — the one machine that tells you nothing. Hidden hazard: "particle pool halved" changes state → `snapshot()` differs per tier → goldens and the film diverge per device.

**Change.** Tiers T0–T3 (`dpr 2/½-bloom → 1.5/½ → 1.25/¼ → 1/off`). Heuristic picks the starting tier only; a shell governor (60-frame EMA of frame time > 20 ms for 2 s → `setTier(lower)`; never steps up; ignores 2 s after load and after visibility changes) does the rest. Tier affects DPR, bloom resolution, shadows, and pulse *visibility* — never particle count or state. `?tier=Tn` locks it for tests/goldens/film. `renderer.compile()` warm-up before frame 1. Budgets: ≤60k tris, ≤60 draw calls, pulses + coronas as two `InstancedMesh`es, ≤3 material archetypes.

**Rationale.** Correct on hardware nobody in the swarm owns; ~30 lines; preserves golden/film identity. The gate check becomes stronger: "no step-down at 1440 (T1 start) or at 390 emulation with 4× CPU throttle (T2 start)".

```diff
@@ §2 Perf tiers row @@
-| Perf tiers | Desktop: DPR ≤2, half-res bloom, ≤60k tris. **Phone: DPR ≤1.5, bloom off or quarter-res, particle pool halved.** Touch: one-finger orbit must not hijack page scroll (gesture gating). Tab-hidden pauses RAF |
+| Quality tiers T0–T3 | `dpr 2/½-bloom → 1.5/½ → 1.25/¼ → 1/off`. Heuristic picks the *starting* tier only; a shell frame-time governor (60-frame EMA > 20 ms for 2 s → step down; never up; ignores 2 s after load/visibility change) does the rest. Tier is presentation-only — DPR, bloom, shadows, pulse *visibility* — never state or particle count, so `snapshot()`, goldens and the film are tier-invariant; `?tier=Tn` locks it; `data-tier` on `<html>`. `renderer.compile()` warm-up before frame 1. Budgets: ≤60k tris, ≤60 draw calls, two `InstancedMesh`es (pulses, coronas), ≤3 material archetypes. Touch: `touch-action` + gesture-gated preventDefault. Tab-hidden pauses RAF |
@@ §5 Phase 4 gate @@
-*Gate: screenshots 1440/390, 60fps desktop, pitfall-radar checklist, full data verify-diff.*
+*Gate: screenshots 1440/390; no governor step-down at 1440 (T1) nor at 390 emulation with 4× CPU throttle (T2); heap flat over 60 s; pitfall radar; `check.mjs all`.*
```
Beads touched: p4a (tiers via `setTier`, pulse visibility not count; bloom threshold note: only organ emissive + brain bloom, skin/void under threshold), p1b (governor lives in the shell).

---

## 6. Load budgets: minified three, `modulepreload`, label layout gated on `document.fonts.ready`

**Problem.** §2 vendors `three.module.js` (~1.3 MB unminified; min build ~0.7 MB / ~170 KB gz). No `modulepreload` → HTML → scene.js → three is a three-hop waterfall. No byte budget anywhere. Fonts load with `display=swap`, so DOM labels first lay out in the fallback font and reflow — changing label widths, which changes the explode-view collision result: the P3 "all 13 labels legible, non-overlapping" gate is racy.

**Change.** Vendor `three.module.min.js`; `<link rel=modulepreload>` for three + scene.js before the import map; `preconnect fonts.gstatic`. Budgets checked by `check.mjs smoke` from the request log: ≤1.0 MB raw / ≤320 KB gz total; `js/*` ≤80 KB; `data.js` ≤40 KB; first `render()` ≤1.5 s at 390 px 4× throttle. Label layer hidden until `fonts.ready`; collision layout computed once then (and on resize), never per frame; projection after `controls.update()` and before the composer render; rounded `translate3d` + `will-change: transform`.

**Rationale.** Halves the largest payload for zero effort, removes an RTT, and makes the legibility gate deterministic. Cost: 20 min.

```diff
@@ §2 Renderer row @@
-| Renderer | three.js **0.170.0**, … `vendor/three.module.js` + …
+| Renderer | three.js **0.170.0**, … `vendor/three.module.min.js` (SHA-256 recorded) + …
-`{"imports":{"three":"./vendor/three.module.js","three/addons/":"./vendor/addons/"}}`
+`{"imports":{"three":"./vendor/three.module.min.js","three/addons/":"./vendor/addons/"}}`
@@ §2 Labels row — append @@
+Label layer hidden until `document.fonts.ready`; collision layout once then (and on resize),
+never per frame; projection after `controls.update()` and before the composer render; rounded
+`translate3d`, `will-change: transform`.
@@ §2 — new row @@
+| Load budget | `modulepreload` three + scene.js before the import map; `preconnect` fonts.gstatic. ≤1.0 MB raw / 320 KB gz total; `js/*` ≤80 KB; `data.js` ≤40 KB; first `render()` ≤1.5 s at 390 px 4× CPU throttle. Checked by `check.mjs smoke` |
```
Beads touched: p0-vendor-threejs, p1b, p3-gate, p4t.

---

## 7. Mobile failure-mode laws (resize storms, `100dvh`, WebGL2 probe, memory ceiling, single canvas)

**Problem.** §2 says `composer.setSize on resize` but not how resize is driven. On iOS Safari the URL-bar collapse fires resize on every scroll; a naive handler reallocates the 5-target bloom mip chain per scroll tick (the skill's PITFALL #1 "black flashes while scrolling"). three 0.170 is WebGL2-only; a WebGL1-only context throws inside `createScene` with an unexplained notice. No memory ceiling; iOS kills tabs above ~1–1.5 GB silently.

**Change.** `ResizeObserver` on the container (`contain: layout paint; isolation: isolate`, height `100dvh`), 2 px dead-band; renderer `setSize` immediately, `composer.setSize` debounced 120 ms; DPR changes via the same path (never recreate the renderer); WebGL2 probed first (`webglfailed` reason `no-webgl2`); `HalfFloatType` bloom targets, GPU allocation ≤64 MB at T2 logged once via `renderer.info`; `contextrestored` = rebuild composer + `render(state,t)`; exactly one WebGL canvas per page (any film teaser is a `<video>`).

**Rationale.** These are the first-ten-minutes-on-a-phone bugs; ten lines of law now vs. a gate-failing rework loop later.

```diff
@@ §2 Renderer hygiene row @@
-| Renderer hygiene | ACES tone mapping, `outputColorSpace = SRGBColorSpace`, `setSize(w,h,false)` (the `false` is load-bearing), `composer.setSize` on resize, `webglcontextlost` handling, zero-allocation render loop |
+| Renderer hygiene | ACES, `outputColorSpace = SRGBColorSpace`, `setSize(w,h,false)` (the `false` is load-bearing); `ResizeObserver` on the container (`contain: layout paint; isolation: isolate`, height `100dvh`), 2 px dead-band; `composer.setSize` **debounced 120 ms** (targets reallocate once per gesture, never per iOS scroll tick); DPR changes via the same path, renderer never recreated; WebGL2 probed before `createScene` (`webglfailed` reason `no-webgl2`); `HalfFloatType` bloom targets, GPU allocation ≤64 MB at T2; `webglcontextlost` → preventDefault + pause, `restored` → rebuild composer + `render(state,t)`; exactly one WebGL canvas on the page; zero-allocation render loop |
```
Beads touched: p4a, p1b.

---

## 8. Body-plan vector: the silhouette changes per lineage (`bodyplan:{mass, armor, tether}`)

**Problem.** §1: "One semi-abstract, translucent organism … the body morphs" — both data layers only *resize organs*. But the identities say octopus / draft horse in armor / whale / axolotl, and the most quotable text ("almost no rigid skeleton … detachable plugin-organs", "small hard core, no shell") describes body plans, not organ sizes. The metaphor never pays off on screen.

**Change.** Three scalars per harness, each mapped to machinery the plan already builds: **mass** (log LOC 52K→2.4M ⇒ 0.15…1.0) drives shell volume — not subtle; Kimi is visibly a small body, Hermes fills the frame. **armor** (divergence #1 / immune row) drives the shell material from opaque plated with a seam lattice (Codex 1.0, dsh 0.8, Claude Code 0.7) to a bare membrane (Kimi, Pi 0.0; Hermes/OMP/OpenCode ≈ 0.2–0.3). **tether** (divergence #4) is a per-harness *base explode offset* with thin tethers drawn to the core, so dsh's and Pi's heart/hands/nervous float outside the shell as detachable plugin-organs (dsh, Pi 1.0; OMP 0.4; OpenCode, Hermes 0.3; Kimi 0.2; Claude Code, Codex 0.0) — the explode slider stacks on top. Bonus from grade data: digestive `basic` (Codex, Pi) shrinks the shell's intake aperture ("surprisingly small mouth"). The table is hand-curated from §5, marked interpretive, excluded from verify-diff.

**Rationale.** This is the metaphor payoff and makes the 8-way switch legible from across the room. Cost is small because tether reuses explode offsets and armor is a material preset (~1 h cod-A in Phase 2). Risk: tethered organs complicate label collision at explode t=1 — the collision policy already exists.

```diff
@@ §1 Concept — Metrics bullet @@
-    surface count from UI table. This is where the morph drama lives; the grade matrix alone
-    is too flat (95% of cells sit in the top two grades).
+    body mass from log-LOC (not subtle — Kimi at 52K is a small body, Hermes at 2.4M fills the
+    frame). This is where the morph drama lives; the grade matrix alone is too flat.
+  - **Body plan** (the silhouette layer): per-harness `bodyplan:{mass, armor, tether}`. `armor`
+    (divergence #1) drives the shell from opaque plated (Codex 1.0, dsh 0.8, Claude Code 0.7) to
+    bare membrane (Kimi, Pi 0.0); `tether` (divergence #4) is a per-harness base explode offset
+    with drawn tethers so dsh's and Pi's heart/hands/nervous float outside the core as detachable
+    plugin-organs (dsh, Pi 1.0; OMP 0.4; OpenCode, Hermes 0.3; Kimi 0.2; Claude Code, Codex 0.0).
+    Digestive `basic` shrinks the intake aperture (Codex and Pi's "small mouth"). Hand-curated
+    from §5, marked interpretive; verify-diff does not cover it.
@@ §5 Phase 2 gate @@
-  Codex shows exceptional immune; switching feels dramatic.*
+  Codex shows exceptional immune; switching feels dramatic — Pi and dsh read as octopi (tethered
+  organs, no shell), Codex reads as armored, Kimi is visibly the smallest body.*
```
Beads touched: p2a (body plan inside the morph engine), p0-data-pipeline (`bodyplan` table + interpretive flag), p2-gate.

---

## 9. Compare mode: in-place ghost overlay + diff highlighting (`vs`)

**Problem.** §1 shows one body at a time, on a site whose nav says "8 Tools Compared". The only comparative surface is the panel's 8-row list — a table anatomy.html already does better.

**Change.** `state.vs`: harness B rendered as a wireframe ghost of the same organ set, in B's color, at B's morph values, in place (shared camera; explode applies to both). Organs whose grade differs or whose metric ratio exceeds 1.5× get a pulsing outline and a diff label (`Hands · 28 → 96`); matching organs dim to 40 % (the skill's "dim everything that isn't the answer"). B's coronas omitted (outline only) so the particle pool is untouched. UI: `vs` toggle then second pill (shift-click on desktop); the HUD grade strip becomes two rows with differing cells bracketed; URL `&vs=`. Degrade path if cod-A runs long: **blink compare** — hold `B` to flip A/B with instant morphs; zero new rendering, still effective.

**Rationale.** Turns "a viewer" into "the comparison tool"; body-plan differences are most striking as overlays; draw calls 13→26 are trivial against budget. Risk: visual mud when bodies are similar — handled by the dim rule (most pairs differ in 3–5 organs, which is the point).

```diff
@@ §1 Concept — after the Select-a-harness bullet @@
+- **Compare** (`vs` toggle, shift-click, or `&vs=` in the URL): harness B rendered as an in-place
+  wireframe ghost in B's color at B's morph values. Organs whose grade differs or metric ratio
+  exceeds 1.5× get a pulsing outline and a diff label (`Hands · 28 → 96`); matching organs dim to
+  40 %. HUD grade strip shows both rows with differing cells bracketed. Fallback if Phase 3 runs
+  long: blink compare (hold `B` to flip A/B with instant morphs).
@@ §5 Phase 3 @@
-3. **Life + detail** — cod-A: heartbeat/breath/seeded neural pulses/helix + hover/click events;
-   cod-B: side panel + HUD + keyboard + reduced-motion.
+3. **Life + detail + compare** — cod-A: heartbeat/breath/seeded pulses/helix, hover/click events,
+   compare ghost + diff outlines; cod-B: side panel, `vs` toggle + diff HUD, keyboard,
+   reduced-motion. *Gate adds: Hermes vs Pi shows hands/reproductive/immune outlined, 9 dimmed.*
```
Beads touched: p3a, p3b, p3-gate, p2b (HUD strip → diff strip; the standalone 13-cell mirror of the matrix is demoted — anatomy.html already is that).

---

## 10. The "so what": analysis-first panel + five fault-line chips; the tour becomes data-driven

**Problem.** §1's click panel is "all 8 harnesses' grades + standout lines" — the table minus the sentence that explains it. ANATOMY.md has a cross-harness **Analysis** paragraph per organ ("no harness has a semantic index — the field's most striking shared absence") and five named divergences mapping one-to-one onto organs (#1 immune, #2 hands, #3 lungs, #4 skeleton, #5 endocrine). None reaches the page. Meanwhile p5-tour hand-choreographs "8–10 beats" with per-beat camera keyframes — expensive and less true than the beats the document already wrote.

**Change.** Generator parses each `**Analysis.**` paragraph into `organs[].analysis` and §5's list into `divergences[5]`; the panel opens with the analysis (first clause bolded as the "so what"), then the 8 rows, each linking to `anatomy.html#o-<organ>`. A **Fault lines** strip of five HUD chips; each sets a compare preset on its organ with the divergence text as caption: #1 immune Codex↔Pi · #2 hands Hermes↔Pi · #3 lungs Codex↔Claude Code · #4 skeleton dsh↔Codex · #5 endocrine Claude Code↔OpenCode; camera reuses `focusOrgan` framing. The tour = assemble → five fault-line presets → explode finale → matrix outro, as `TOUR[i]={state, caption, dur}` — no hand-tuned camera table except the finale.

**Rationale.** This is what the reader learns; without it the page is decoration on top of anatomy.html. The presets are the tour for a third of the cost and depend only on proposals 1 and 9. Also: the p3b aria-live text "9 of 13 organs exceptional" should announce the identity line instead — anatomy.html itself warns the exceptional count "is not a quality ranking".

```diff
@@ §1 Concept — Hover/Click bullet @@
-- **Hover an organ** → DOM-overlay label (organ + metaphor). **Click** → side panel: all 8
-  harnesses' grades + standout lines for that organ.
+- **Hover an organ** → DOM-overlay label (organ + metaphor). **Click** → side panel: the organ's
+  cross-harness **Analysis** paragraph first (opening clause bolded as the "so what"), then all 8
+  harnesses' grades + standout lines, each row linking to `anatomy.html#o-<organ>`.
+- **Fault lines**: five HUD chips from ANATOMY.md §5's divergences. Each sets a compare preset on
+  its organ with the divergence text as caption — #1 immune Codex↔Pi, #2 hands Hermes↔Pi,
+  #3 lungs Codex↔Claude Code, #4 skeleton dsh↔Codex, #5 endocrine Claude Code↔OpenCode. These
+  are the tour's beats.
@@ §4 item 3 — data shape @@
-   Shape: `{harnesses:{id,name,color,identity,metrics}, organs:{id,name,emoji,metaphor},
-   grades[organ][harness], standouts[organ][harness]}`.
+   Shape: `{harnesses:{id,name,color,identity,metrics,metricsNum,bodyplan,provenance},
+   organs:{id,name,emoji,metaphor,analysis,anchor2d,anchorMd}, grades[organ][harness],
+   standouts[organ][harness], divergences[5]:{n,title,text,organ,a,b}}`. `bodyplan` is
+   hand-curated (interpretive, outside verify-diff); everything else is parsed.
@@ §5 Phase 5 @@
-5. **(Stretch) Tour + dissection film** — keyframe tour (`tourPose(t)`, Esc/dots/arrows per
-   anatomy-skill Tier 1) then the HyperFrames MP4 (§7).
+5. **(Stretch) Tour** — the fault-line presets sequenced on the virtual clock (Esc/dots/arrows per
+   anatomy-skill Tier 1), then the one-turn sequence (proposal 14). Film: backlog (§7).
```
Beads touched: p3b (analysis-first, links, aria-live text), p2b (fault-line chips), p0-data-pipeline (analysis/divergence parsing), p5-tour (data-driven beats). anatomy.html needs a ~6-line `hashchange` → tab opener (`#o-<organ>`; note the reproductive tab id is `o-repro`, so the generator carries a one-entry slug map).

---

## 11. Provenance chips, ANATOMY.md §6 Provenance table, anchors back to the text

**Problem.** The plan never mentions provenance; the data schema has no commit/date field, and the generator *cannot* emit them — the commit hashes live only in anatomy.html's footer, not in ANATOMY.md. ANATOMY.md's footer claims the dissection JSONs are "in this directory" (they are not in the repo). The Claude Code caveat (extracted Feb-2026 bundle vs August source snapshots) appears nowhere on the 3D page.

**Change.** Add a **§6 Provenance** table to ANATOMY.md (8 rows: harness, ref, snapshot date, method) and fix the footer. A single mono chip under the identity line: `codex @ e21bc76 · Aug 2026 · verified against source`; Claude Code's chip is dashed: `~v2.1.47 · extracted bundle · Feb 2026` with a tooltip. Panel header links to the ANATOMY.md section anchor; rows link to `anatomy.html#o-<organ>`.

**Rationale.** This audience's first reflex is "says who?" — a hash beside a claim is the cheapest credibility a page can buy and separates it from "AI wrote a viz". Zero render cost; also repairs a false statement in the data source.

```diff
@@ §1 Concept — after the Hover/Click bullet @@
+- **Provenance chip** under the identity line: `<repo> @ <ref> · <date> · verified against
+  source`; Claude Code's chip is dashed and states the extracted-bundle caveat. Panel header
+  links to the ANATOMY.md section anchor.
@@ §4 item 3 — append @@
+   `provenance` is parsed from a new **§6 Provenance** table in ANATOMY.md (harness, ref, date,
+   method — the hashes currently only in anatomy.html's footer); ANATOMY.md's footer claim about
+   "JSONs in this directory" is corrected.
@@ §5 Phase 4 cod-B @@
-   slider, phone tier, contextlost, scroll gating; cod-B commits nav links in index.html +
-   anatomy.html **first**,
+   slider, phone tier, contextlost, scroll gating; cod-B commits nav links in index.html +
+   anatomy.html **first** (plus a `hashchange` handler in anatomy.html so `#o-<organ>` opens
+   that tab),
```
Beads touched: p0-data-pipeline (§6 table + parser), p2b (chip), p4b (hash handler). Orchestrator adds §6 to ANATOMY.md in Phase 0.

---

## 12. The first ten seconds: assembly opening + attract loop

**Problem.** Nothing describes the load experience; p2b says "Default harness on load: claude". A first-time visitor sees a static green body and eight pills and must guess that clicking a pill is the show. The plan's own thesis — the brain outside the body — is never told.

**Change.** `state.sequence={name:'assemble',u}` on the virtual clock: u=0 organs at explode 1, gray, unlabeled → converge over 2.5 s into Claude Code's body, labels fade in → the brain ignites above the body under one caption: "The model is the brain. Everything else is the body." → pills appear. Then **attract mode**: advance to the next harness every 2.5 s (identity + provenance chip swap) until the first pointer/key/scroll event, then stop and never restart. Skipped when the URL carries a hash or reduced-motion is set.

**Rationale.** The morph *is* the page; the attract loop shows it without asking for a click, and assembly is explode in reverse — nearly free (~45 min cod-B, 20 min cod-A, Phase 4). Deterministic, so it is also the film's first beat and the 8-second social teaser (proposal 15).

```diff
@@ §1 Concept — first bullet @@
+- **Opening** (virtual clock, `sequence:'assemble'`): organs converge from explode t=1 into
+  Claude Code's body over 2.5 s, labels fade in, the brain ignites outside the body under one
+  caption — "The model is the brain. Everything else is the body." Then an **attract loop**
+  cycles the eight harnesses every 2.5 s until the first user input. Skipped when the URL has a
+  hash or reduced-motion is set.
@@ §5 Phase 4 @@
+   cod-B: opening sequence + attract loop; share stubs + OG PNGs captured at the gate.
```
Beads touched: p4a (assemble = reverse explode, cheap), p4b/p2b (attract loop, captions).

---

## 13. Metric rulers + explicit `metricsNum` extraction rules

**Problem.** §1 uses metrics only as morph inputs — the reader sees a big hand, not *how big relative to the field*. And §4.3's "~30-line parser over … metrics tables" cannot produce numbers from strings like "~37 first-class + models.dev (109+)" without stated rules — the data contract has a hole exactly where its drama lives.

**Change.** On hover/focus of hands, nervous, endocrine, skeleton, the DOM label grows a log-scale ruler with eight colored ticks (tools 7…96; hook events 11…59; providers 1…109 with an "open-ended" marker for any-OpenAI-compatible; LOC 52K…2.4M), current harness lit, compare partner outlined. Generator rules written into the plan: tools/hooks = first integer in the cell; providers = largest integer, `open:true` if the cell contains "any"; LOC = sum of `~N[KM] LOC` figures, Claude Code pinned to 1000K. Expected output (checked by verify-diff): tools 28/34/59/96/19/32/17/7 · hooks 15/11/59/37/13/25/21/34 · providers 1/5/open/109/6+open/64/75/40 · LOC(K) 1000/1400/254/2400/52/960/667/146.

**Rationale.** Cheapest way to make the metrics readable rather than only felt; pure DOM; it's the piece engineers screenshot.

```diff
@@ §4 item 3 — append @@
+   `metricsNum` is generated under fixed rules: tools/hooks = first integer in the cell;
+   providers = largest integer, `open:true` if the cell contains "any"; LOC = sum of `~N[KM] LOC`
+   figures with Claude Code pinned to 1000K. Expected (checked by verify-diff): tools
+   28/34/59/96/19/32/17/7 · hooks 15/11/59/37/13/25/21/34 · providers 1/5/open/109/6+open/64/75/40
+   · LOC(K) 1000/1400/254/2400/52/960/667/146.
@@ §1 Hover bullet — append @@
+  Hands, nervous, endocrine and skeleton labels expand into a log-scale ruler with all eight
+  harnesses ticked (compare partner outlined).
```
Beads touched: p0-data-pipeline, p3b.

---

## 14. (Stretch) "One turn through the body": flow, not state

**Problem.** §1's idle life is all ambient; nothing shows what the body *does*. The genre doctrine is "show flow, not state", and the standouts describe exactly what happens to one tool call (Guardian adjudicates, env is scrubbed, output spills to disk, compaction happens server-side, a skill is written to memory).

**Change.** `sequence:'turn'`: a packet leaves the brain → nervous → **immune** gate → **hands** → **liver** → **lungs** → **memory** → brain (~5 s), with per-harness station variants from a hand-curated enum table `turn[organ][harness]` (32 cells): immune `kernel|approval|trust`; liver `spill|redact|hmac|breaker`; lungs `local|server|snapcompact`; memory `transcript|learning`. Caption at each station = `standouts[organ][harness]`. Runs in compare mode as two packets. A "▶ One turn" button.

**Rationale.** The thing a reader would describe to a colleague ("Codex's packet goes *out* of the body to compact"); deterministic by construction; the film's best five seconds. Highest cost here (~2 h cod-A) — hence Phase 5, after proposals 8–9 land.

```diff
@@ §1 Concept — after Idle life @@
+- **One turn** (`sequence:'turn'`, Phase 5): a packet travels brain → nervous → immune → hands →
+  liver → lungs → memory → brain with per-harness station variants from a hand-curated
+  `turn[organ][harness]` enum table (immune kernel/approval/trust; liver spill/redact/hmac/breaker;
+  lungs local/server/snapcompact; memory transcript/learning); captions = standouts. Two packets
+  in compare mode.
```
Beads touched: NEW `[cod-A] P5 stretch: one-turn sequence` after p5-tour.

---

## 15. Cuts and demotions

- **§7 HyperFrames film → backlog** (beads p5-film, p5-hyperframes-preflight). It is the only consumer of two beads and a preflight, and its social payoff arrives at 1 % of the cost from an 8-second capture of the attract loop (Claude-in-Chrome gif tool at the P4 gate). **Keep the determinism law** — it now has three cheaper consumers (opening, tour, one-turn), and proposal 1 makes the film a pure adapter follow-up (`beat = {state, t0, t1}`) whenever wanted.
- **Standalone HUD 13-cell grade strip** (p2b) → the compare diff strip (proposal 9); alone it duplicates anatomy.html's matrix.
- **"Harness tint" as a Phase-4 polish item** → subsumed by the body-plan shell material (proposal 8).
- **Hand-choreographed `tourPose(t)` camera table** → data-driven beats (proposal 10).
- **Per-gate 6–7-item human checklists** → `check.mjs all` + two screenshots + one phase-specific judgment (proposal 3).

```diff
@@ §7 @@
-## 7. The dissection film — HyperFrames
-… (whole section)
+## 7. The dissection film — HyperFrames (backlog)
+Deferred to a follow-up plan. Kept from it: the §2 determinism law (now consumed by the opening,
+the fault-line tour and the one-turn sequence) and an 8-second capture of the attract loop taken
+at the P4 gate as the social teaser. With AppState, the film is a frame-stepping adapter over
+`TOUR[]` — a one-day follow-up, not a phase. Beads p5-film and p5-hyperframes-preflight → backlog.
@@ §5 Phase 4 @@
-4. **Polish + integrate** — bloom tuning (OutputPass after bloom), harness tint, explode
+4. **Polish + integrate** — bloom tuning (OutputPass after bloom), explode
```

---

## Revised phase placement (cod-A is the bottleneck; cod-B has spare capacity and takes the DOM-side features)

| Phase | cod-A | cod-B | orchestrator |
|---|---|---|---|
| 0 | — | — | contract v3 (AppState), extended schema + parsers (analysis, divergences, provenance, metricsNum, bodyplan), ANATOMY.md §6 + footer fix, vendor min build, AGENTS.md (worktrees/add-by-path/ownership), `feat/anatomy3d`, spawn `--worktrees` |
| 1 | body + labels (fonts.ready gated) | shell + clock law + hash + modulepreload + fallback | `check.mjs` data + determinism |
| 2 | grade + metrics morphs **+ body plan** | pills, identity, provenance chip, Copy view | state goldens |
| 3 | life, events, explode, **compare ghost** | analysis-first panel, `vs` + diff HUD, fault-line chips, rulers, keyboard, a11y | pixel goldens; gate merges |
| 4 | bloom/OutputPass, tiers via `setTier`, contextlost, resize laws, assemble sequence | governor, attract loop, share stubs, nav links first, hash→tab in anatomy.html | smoke + budgets, OG PNGs, gif teaser, ui-polish after nav lands |
| 5 (stretch) | one-turn sequence, tour polish | tour captions/dots | — |
| backlog | — | — | hyperframes film; 2D SVG hero |

Net wall-clock: roughly +2 h of cod-A across Phases 2–3, offset by the film and the hand-tuned tour leaving the run; the gates get cheaper. Adopt 1–3 as a unit; 4–7 are each under 30 minutes of plan editing; 8–13 are the features that make the page worth sharing; 14 is the stretch; 15 pays for it.
