/**
 * scene.js — THE FROZEN CONTRACT (Phase 0 stub; cod-A takes ownership in Phase 1).
 *
 * WHY THIS FILE EXISTS BEFORE ANY SCENE CODE:
 * Five agents build this page in parallel git worktrees. They cannot negotiate interfaces
 * mid-flight, so every interface is decided here, once, and frozen. After Phase 0 a signature
 * change requires an orchestrator commit + re-ACK by every pane.
 *
 * THE STATE LAW (the single most load-bearing decision in the project):
 * The SHELL owns one plain-JSON AppState. The scene is a PURE FUNCTION of (state, t):
 * the same (state, t) must always produce the same frame. No scene method mutates state;
 * no scene code reads wall-clock time or Math.random. This is what makes deep links,
 * back/forward, context-loss restore, the guided tour, the film adapter, reduced motion and
 * the determinism proof all reduce to "apply an AppState, call render".
 *
 * MODULE SEAMS (single-owner files; all seams are pure functions of (state, t, data)):
 *   js/scene.js  (cod-A) — renderer, camera, raycaster, post chain, tiers; composes the rest
 *   js/organs.js (cod-C) — { registry, targetPose(data, harness), ghostSet(...) }
 *   js/life.js   (cod-D) — pure pose modifiers: idle(t, state, data), sequence(name, u, ...)
 *   js/tour.js   (cod-D) — TOUR[] keyframe table
 *   js/diff.js   (orchestrator) — diffOrgans(): the ONE definition of "differs"
 *   anatomy3d.html (cod-B) — shell: RAF, AppState, reducer, URL hash, label layer, governor
 *   js/panel.js  (cod-E) — panel, compare HUD, fault-line chips, rulers, keyboard/a11y
 *
 * @typedef {Object} AppState
 * @property {1} v                       Schema version.
 * @property {string} harness            Canonical harness slug (see HARNESSES).
 * @property {string|null} vs            Compare partner slug, or null.
 * @property {string|null} organ         Focused/selected organ slug, or null.
 * @property {number} explode            0..1; stacks additively on per-harness tether offsets.
 * @property {{fromPose:number[],at:number}|null} morph
 *        In-flight transition. `fromPose` is the value of currentPose() captured by the shell
 *        at switch time (NOT the previous target) — that is what makes a double-switch
 *        mid-morph continuous instead of popping. `at` is the virtual t of the switch.
 * @property {{theta:number,phi:number,r:number,target:number[]}|null} camera
 *        null = OrbitControls owns the camera. Non-null = an authored pose; the shell lerps
 *        the controls toward it and sets this back to null on the user's first canvas drag.
 * @property {{name:'assemble'|'turn', u:number}|null} sequence  Scripted sequence + progress.
 * @property {{beat:number}|null} tour   Active guided-tour beat index.
 * @property {boolean} reducedMotion     Idle amplitudes -> 0, morphs/camera instant. Never freezes t.
 * @property {number} seed               Seed for the deterministic RNG (pulse targets).
 */

export const HARNESSES = ['claude', 'codex', 'dsh', 'hermes', 'kimi', 'omp', 'opencode', 'pi'];

export const ORGANS = [
  'skeleton', 'heart', 'lungs', 'liver', 'hands', 'digestive', 'nervous',
  'immune', 'memory', 'reproductive', 'endocrine', 'skin', 'dna',
];

/** The canonical starting state. The shell clones this, then applies any URL hash. */
export function initialState(overrides = {}) {
  return {
    v: 1, harness: 'claude', vs: null, organ: null, explode: 0,
    morph: null, camera: null, sequence: null, tour: null,
    reducedMotion: false, seed: 1337, ...overrides,
  };
}

/** Round for snapshot stability across platforms (1e-4). */
const r4 = (n) => Math.round(n * 1e4) / 1e4;

/**
 * Construct the scene.
 *
 * @param {HTMLCanvasElement} canvas
 * @param {object} data                 The generated data.js payload.
 * @param {{tier?:string}} [opts]       Starting quality tier ('T0'..'T3'); presentation only.
 * @returns {{
 *   render(state: AppState, t: number): void,
 *   currentPose(): number[],
 *   snapshot(): object,
 *   getLabelPositions(): Array<{id:string,x:number,y:number,visible:boolean}>,
 *   resize(w:number, h:number, dpr:number): void,
 *   setTier(tier:string): void,
 *   dispose(): void,
 *   addEventListener: EventTarget['addEventListener'],
 *   removeEventListener: EventTarget['removeEventListener'],
 * }}
 *
 * Events (dispatched on the returned object):
 *   'ready'        — construction succeeded; safe to render.
 *   'webglfailed'  — detail: {reason:'no-webgl2'|'context-create-failed'|string}. The shell
 *                    shows the fallback notice naming this reason.
 *   'organhover'   — detail: {id: string|null}. Throttled to at most one per frame.
 *   'organselect'  — detail: {id: string}.
 */
export function createScene(canvas, data, opts = {}) {
  const bus = new EventTarget();

  // --- Stub state ------------------------------------------------------------------------
  // The stub renders nothing, but it ECHOES the last (state, t) it was rendered with. That is
  // deliberate and required: it makes the Phase-1 determinism stage and the hash round-trip
  // check meaningful BEFORE the real scene exists (a constant-returning stub would let both
  // pass vacuously). cod-A replaces the body of these methods, never their signatures.
  let last = { state: null, t: 0 };
  let tier = opts.tier || 'T1';
  let size = { w: 0, h: 0, dpr: 1 };
  const pose = new Array(ORGANS.length * 3).fill(0);
  const labels = ORGANS.map((id) => ({ id, x: 0, y: 0, visible: false }));

  const api = {
    render(state, t) {
      if (!state || typeof t !== 'number') throw new TypeError('render(state, t) requires both');
      last = { state, t };
      // Stub pose: a pure, deterministic function of (state, t) so replays are comparable.
      for (let i = 0; i < ORGANS.length; i++) {
        const phase = (state.seed % 97) / 97 + i * 0.13;
        pose[i * 3 + 0] = r4(1 + 0.0 * Math.sin(phase)); // scale
        pose[i * 3 + 1] = r4(0.0);                        // emissive
        pose[i * 3 + 2] = r4(0.0);                        // corona
      }
    },
    currentPose() { return pose.slice(); },
    snapshot() {
      const s = last.state;
      return {
        stub: true,
        t: r4(last.t),
        state: s ? {
          harness: s.harness, vs: s.vs, organ: s.organ, explode: r4(s.explode),
          sequence: s.sequence ? { name: s.sequence.name, u: r4(s.sequence.u) } : null,
          reducedMotion: !!s.reducedMotion, seed: s.seed,
        } : null,
        organs: ORGANS.map((id, i) => ({
          id, scale: pose[i * 3], emissive: pose[i * 3 + 1], corona: pose[i * 3 + 2],
        })),
        camera: s && s.camera ? { ...s.camera } : null,
        tier,
      };
    },
    getLabelPositions() { return labels; },
    resize(w, h, dpr) { size = { w, h, dpr }; },
    setTier(next) { tier = next; },
    dispose() { last = { state: null, t: 0 }; },
    addEventListener: bus.addEventListener.bind(bus),
    removeEventListener: bus.removeEventListener.bind(bus),
    dispatchEvent: bus.dispatchEvent.bind(bus),
    get _size() { return size; },
  };

  queueMicrotask(() => api.dispatchEvent(new CustomEvent('ready')));
  return api;
}
