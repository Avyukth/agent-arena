/**
 * life.js — OWNER: cod-D.  (Phase-0 walking-skeleton stub: replace the BODIES, never the
 * exported SIGNATURES.)
 *
 * Responsibility: everything that MOVES — idle life (heartbeat, breathing, neural pulses,
 * helix rotation, immune shimmer) and the scripted sequences ('assemble', 'turn').
 *
 * THE HARD LAW FOR THIS FILE: every export is a PURE FUNCTION of its arguments. No
 * THREE.Clock, no performance.now, no Date.now, no Math.random, no requestAnimationFrame.
 * Time arrives as the `t` argument. Randomness comes from the seeded RNG below. This file is
 * scanned mechanically at every gate (`node tools/check.mjs purity`).
 */

/** Seeded PRNG — the ONLY source of randomness in scene code. Same seed ⇒ same sequence. */
export function mulberry32(a) {
  return function () {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Stable integer hash so pulse targets depend on (seed, harness, index), never on call order. */
export function seedFor(seed, harness, i) {
  let h = seed >>> 0;
  for (let k = 0; k < harness.length; k++) h = (Math.imul(h ^ harness.charCodeAt(k), 16777619) >>> 0);
  return (h ^ Math.imul(i + 1, 2654435761)) >>> 0;
}

const TAU = Math.PI * 2;
const HEART_HZ = 1.1;              // 66 bpm
const BREATH_HZ = 0.2;             // 12 breaths/minute
const DNA_TURNS_PER_SECOND = 0.07; // one unhurried revolution about every 14 seconds
const MIN_HOOKS = 11;
const MAX_HOOKS = 59;
const MIN_PULSE_HZ = 0.35;
const MAX_PULSE_HZ = 2;
const TURN_SECONDS = 5;
const TURN_ROUTE = ['brain', 'nervous', 'immune', 'hands', 'liver', 'lungs', 'memory', 'brain'];

const phase01 = (n) => n - Math.floor(n);
const clamp01 = (n) => Number.isFinite(n) ? Math.max(0, Math.min(1, n)) : 0;

function smoothstep(from, to, n) {
  const u = clamp01((n - from) / (to - from));
  return u * u * (3 - 2 * u);
}

/** A quick systolic contraction followed by a smaller, broader diastolic refill. */
function cardiacPulse(phase) {
  let x;
  if (phase < 0.16) {
    x = Math.sin(Math.PI * phase / 0.16);
    return x * x * x * x;
  }
  if (phase >= 0.22 && phase < 0.52) {
    x = Math.sin(Math.PI * (phase - 0.22) / 0.3);
    return 0.28 * x * x;
  }
  return 0;
}

/** First sample of mulberry32, inlined so the render loop does not allocate its closure. */
function mulberrySample(a) {
  a |= 0; a = (a + 0x6D2B79F5) | 0;
  let t = Math.imul(a ^ (a >>> 15), 1 | a);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
}

/**
 * Idle-life modifiers, applied ON TOP of the target pose by scene.js.
 * Must return the SAME array instance it was given (zero-allocation render loop).
 *
 * @param {number[]} pose   the interpolated pose to modify in place (see organs.js POSE LAYOUT)
 * @param {number} t        virtual seconds
 * @param {object} state    AppState (respect state.reducedMotion → amplitudes 0)
 * @param {object} data     DATA payload (metricsNum.hooks drives pulse rate)
 * @param {object} idx      { organIndex: {heart:1, lungs:2, ...} } precomputed by scene.js
 * Motion-only values which do not fit the frozen [scale, emissive, corona] layout are exposed
 * as primitive properties on the same array. scene.js can read `lungLeftInflation`,
 * `lungRightInflation`, `dnaRotation`, `immuneShimmer`, and the `neuralPulse*` descriptor
 * without allocating a side structure. `neuralPulseTarget` is an organ index and
 * `neuralPulsePosition` is normalized brain-to-organ progress.
 *
 * @returns {number[]}      the same `pose` array (identity and numeric length are unchanged)
 */
export function idle(pose, t, state, data, idx) {
  const index = idx?.organIndex || idx;
  const heart = Number.isInteger(index?.heart) ? index.heart : 1;
  const lungs = Number.isInteger(index?.lungs) ? index.lungs : 2;
  const immune = Number.isInteger(index?.immune) ? index.immune : 7;
  const motion = state?.reducedMotion ? 0 : 1;

  const heartPulse = motion * cardiacPulse(phase01(t * HEART_HZ));
  pose[heart * 3] *= 1 + 0.045 * heartPulse;
  pose.heartPulse = heartPulse;

  const breathPhase = phase01(t * BREATH_HZ);
  const leftBreath = 0.04 * (0.5 - 0.5 * Math.cos(TAU * breathPhase) - 0.5) * motion;
  const rightBreath = 0.04 * (0.5 - 0.5 * Math.cos(TAU * phase01(breathPhase + 0.045)) - 0.5) * motion;
  pose[lungs * 3] *= 1 + (leftBreath + rightBreath) * 0.5;
  pose.lungLeftInflation = leftBreath;
  pose.lungRightInflation = rightBreath;

  pose.dnaRotation = motion * TAU * phase01(t * DNA_TURNS_PER_SECOND);

  const shimmer = motion * 0.055 * (0.5 + 0.5 * Math.sin(TAU * phase01(t * 0.37 + 0.19)));
  const immuneEmissive = pose[immune * 3 + 1];
  pose[immune * 3 + 1] = immuneEmissive + shimmer * (1 - immuneEmissive);
  pose.immuneShimmer = shimmer;

  const harness = typeof state?.harness === 'string' ? state.harness : '';
  const metric = data?.byHarness?.[harness]?.metricsNum?.hooks;
  const hooks = Number.isFinite(metric) ? metric : MIN_HOOKS;
  const hookMix = Math.max(0, Math.min(1, (hooks - MIN_HOOKS) / (MAX_HOOKS - MIN_HOOKS)));
  const pulseRate = MIN_PULSE_HZ + (MAX_PULSE_HZ - MIN_PULSE_HZ) * hookMix;
  const pulseClock = Math.max(0, t) * pulseRate;
  const pulseIndex = Math.floor(pulseClock);
  const pulsePosition = pulseClock - pulseIndex;
  const organCount = Math.max(1, Math.floor(pose.length / 3));
  const target = Math.min(
    organCount - 1,
    Math.floor(mulberrySample(seedFor(state?.seed ?? 0, harness, pulseIndex)) * organCount),
  );
  pose.neuralPulseRate = pulseRate;
  pose.neuralPulseIndex = pulseIndex;
  pose.neuralPulseTarget = target;
  pose.neuralPulsePhase = pulsePosition;
  pose.neuralPulsePosition = pulsePosition;
  pose.neuralPulseStrength = motion;

  return pose;
}

/**
 * Scripted sequences, evaluated at progress u ∈ [0,1]. Pure: (name, u) fully determines output.
 * 'assemble' — organs converge from explode 1 into the current pose; the brain ignites at u≈0.9.
 * 'turn'     — one tool call travels brain → nervous → immune → hands → liver → lungs → memory.
 *
 * Assembly also exposes `colorProgress` (0 = neutral gray, 1 = harness color) and
 * `labelOpacity`, allowing scene.js to keep the reverse-explode choreography in this module.
 *
 * @returns {{
 *   explodeBias:number,
 *   brainIgnition:number,
 *   colorProgress?:number,
 *   labelOpacity?:number,
 *   duration?:number,
 *   station?:string,
 *   progress?:number,
 *   variant?:string|null,
 *   packet:null|{organ:string, from:string, to:string, u:number, progress:number, variant:string|null}
 * }}
 */
export function sequence(name, u, state, data) {
  if (name === 'assemble') {
    const progress = clamp01(u);
    return {
      explodeBias: 1 - smoothstep(0, 0.8, progress),
      brainIgnition: smoothstep(0.88, 1, progress),
      colorProgress: smoothstep(0.32, 0.82, progress),
      labelOpacity: smoothstep(0.68, 0.94, progress),
      packet: null,
    };
  }
  if (name === 'turn') {
    const progress = clamp01(u);
    const legCount = TURN_ROUTE.length - 1;
    const routeProgress = progress * legCount;
    const leg = Math.min(legCount - 1, Math.floor(routeProgress));
    const legProgress = routeProgress - leg;
    const from = TURN_ROUTE[leg];
    const to = TURN_ROUTE[leg + 1];
    const harness = typeof state?.harness === 'string' ? state.harness : '';
    const variant = data?.turn?.[to]?.[harness] ?? null;
    return {
      explodeBias: 0,
      brainIgnition: 0,
      colorProgress: 1,
      labelOpacity: 1,
      duration: TURN_SECONDS,
      station: to,
      progress,
      variant,
      packet: {
        organ: to,
        from,
        to,
        u: smoothstep(0, 1, legProgress),
        progress,
        variant,
      },
    };
  }
  return { explodeBias: 0, brainIgnition: 0, packet: null };
}
