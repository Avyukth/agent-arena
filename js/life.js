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

/**
 * Idle-life modifiers, applied ON TOP of the target pose by scene.js.
 * Must return the SAME array instance it was given (zero-allocation render loop).
 *
 * @param {number[]} pose   the interpolated pose to modify in place (see organs.js POSE LAYOUT)
 * @param {number} t        virtual seconds
 * @param {object} state    AppState (respect state.reducedMotion → amplitudes 0)
 * @param {object} data     DATA payload (metricsNum.hooks drives pulse rate)
 * @param {object} idx      { organIndex: {heart:1, lungs:2, ...} } precomputed by scene.js
 * @returns {number[]}      the same `pose` array
 */
export function idle(pose, t, state, data, idx) {
  if (state?.reducedMotion) return pose;
  const heart = idx?.heart ?? 1, lungs = idx?.lungs ?? 2;
  pose[heart * 3] *= 1 + 0.06 * Math.sin(t * 2 * Math.PI * 1.1);      // ~66 bpm
  pose[lungs * 3] *= 1 + 0.04 * Math.sin(t * 2 * Math.PI * 0.25);     // slow breath
  return pose;
}

/**
 * Scripted sequences, evaluated at progress u ∈ [0,1]. Pure: (name, u) fully determines output.
 * 'assemble' — organs converge from explode 1 into the current pose; the brain ignites at u≈0.9.
 * 'turn'     — one tool call travels brain → nervous → immune → hands → liver → lungs → memory.
 *
 * @returns {{explodeBias:number, brainIgnition:number, packet:null|{organ:string, u:number}}}
 */
export function sequence(name, u, state, data) {
  if (name === 'assemble') {
    const e = Math.max(0, 1 - u * 1.15);
    return { explodeBias: e * e, brainIgnition: Math.max(0, (u - 0.85) / 0.15), packet: null };
  }
  if (name === 'turn') {
    const stops = ['nervous', 'immune', 'hands', 'liver', 'lungs', 'memory'];
    const i = Math.min(stops.length - 1, Math.floor(u * stops.length));
    return { explodeBias: 0, brainIgnition: 0, packet: { organ: stops[i], u: (u * stops.length) % 1 } };
  }
  return { explodeBias: 0, brainIgnition: 0, packet: null };
}
