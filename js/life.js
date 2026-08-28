/**
 * life.js — OWNER: cod-D. Exported signatures are frozen; motion metadata rides on the
 * reusable pose array or the sequence frame returned by the existing contract.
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
const MIN_PULSE_HZ = 0.28;         // Codex: one spawn about every 3.6 seconds
const MAX_PULSE_HZ = 2.4;          // dsh: rapid fire, one spawn about every 0.42 seconds
const NEURAL_PULSE_CAPACITY = 4;   // fixed InstancedMesh capacity; inactive slots have intensity 0
const TURN_SECONDS = 5;
const TURN_ROUTE = ['brain', 'nervous', 'immune', 'hands', 'liver', 'lungs', 'memory', 'brain'];
// Unequal legs keep the whole trip at five seconds while giving the signature lungs beat
// 1.1 seconds to leave the body, compact, and visibly return smaller.
const TURN_LEG_END = [0.09, 0.24, 0.35, 0.5, 0.72, 0.87, 1];

const phase01 = (n) => n - Math.floor(n);
const clamp01 = (n) => Number.isFinite(n) ? Math.max(0, Math.min(1, n)) : 0;

function smoothstep(from, to, n) {
  const u = clamp01((n - from) / (to - from));
  return u * u * (3 - 2 * u);
}

function smootherstep(from, to, n) {
  const u = clamp01((n - from) / (to - from));
  return u * u * u * (u * (u * 6 - 15) + 10);
}

function plateau(n, riseFrom, riseTo, fallFrom, fallTo) {
  return smootherstep(riseFrom, riseTo, n) * (1 - smootherstep(fallFrom, fallTo, n));
}

function approvalPath(n) {
  if (n < 0.34) return 0.58 * smootherstep(0, 0.34, n);
  if (n < 0.68) return 0.58;
  return 0.58 + 0.42 * smootherstep(0.68, 1, n);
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

/** Write one fixed pulse slot as primitive array metadata; returns 1 only while visible. */
function writeNeuralPulse(pose, slot, pulseIndex, age, travelSeconds, organCount, seed, harness, motion, intensityScale) {
  const phase = pulseIndex >= 0 ? clamp01(age / travelSeconds) : 0;
  const position = smoothstep(0, 1, phase);
  const visible = pulseIndex >= 0 && age <= travelSeconds;
  const envelope = visible
    ? smoothstep(0, 0.1, phase) * (1 - smoothstep(0.78, 1, phase))
    : 0;
  const intensity = motion * intensityScale * envelope;
  const target = pulseIndex >= 0
    ? Math.min(organCount - 1, Math.floor(mulberrySample(seedFor(seed, harness, pulseIndex)) * organCount))
    : 0;

  if (slot === 0) {
    pose.neuralPulse0Index = pulseIndex;
    pose.neuralPulse0Target = target;
    pose.neuralPulse0Phase = phase;
    pose.neuralPulse0Position = position;
    pose.neuralPulse0Intensity = intensity;
  } else if (slot === 1) {
    pose.neuralPulse1Index = pulseIndex;
    pose.neuralPulse1Target = target;
    pose.neuralPulse1Phase = phase;
    pose.neuralPulse1Position = position;
    pose.neuralPulse1Intensity = intensity;
  } else if (slot === 2) {
    pose.neuralPulse2Index = pulseIndex;
    pose.neuralPulse2Target = target;
    pose.neuralPulse2Phase = phase;
    pose.neuralPulse2Position = position;
    pose.neuralPulse2Intensity = intensity;
  } else {
    pose.neuralPulse3Index = pulseIndex;
    pose.neuralPulse3Target = target;
    pose.neuralPulse3Phase = phase;
    pose.neuralPulse3Position = position;
    pose.neuralPulse3Intensity = intensity;
  }
  return intensity > 0 ? 1 : 0;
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
 * without allocating a side structure. Four fixed `neuralPulse{0..3}*` slots expose each
 * pulse's seeded target organ index, raw phase, eased brain-to-organ position, and intensity.
 * `neuralPulseCount`/`Capacity` stay fixed at four; `neuralPulseActiveCount` carries the
 * metric-driven visible count. Legacy unnumbered `neuralPulse*` properties alias slot 0.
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
  const leftBreath = motion ? 0.04 * (0.5 - 0.5 * Math.cos(TAU * breathPhase) - 0.5) : 0;
  const rightBreath = motion ? 0.04 * (0.5 - 0.5 * Math.cos(TAU * phase01(breathPhase + 0.045)) - 0.5) : 0;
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
  const pulseRate = hookMix <= 0
    ? MIN_PULSE_HZ
    : hookMix >= 1 ? MAX_PULSE_HZ : MIN_PULSE_HZ + (MAX_PULSE_HZ - MIN_PULSE_HZ) * hookMix;
  const travelSeconds = 1.25 - 0.25 * hookMix;
  const intensityScale = 0.72 + 0.28 * hookMix;
  const pulseClock = Math.max(0, t) * pulseRate;
  const pulseIndex = Math.floor(pulseClock);
  const spawnPhase = pulseClock - pulseIndex;
  const organCount = Math.max(1, Math.floor(pose.length / 3));
  const seed = state?.seed ?? 0;
  let activeCount = 0;
  activeCount += writeNeuralPulse(pose, 0, pulseIndex, spawnPhase / pulseRate, travelSeconds, organCount, seed, harness, motion, intensityScale);
  activeCount += writeNeuralPulse(pose, 1, pulseIndex - 1, (spawnPhase + 1) / pulseRate, travelSeconds, organCount, seed, harness, motion, intensityScale);
  activeCount += writeNeuralPulse(pose, 2, pulseIndex - 2, (spawnPhase + 2) / pulseRate, travelSeconds, organCount, seed, harness, motion, intensityScale);
  activeCount += writeNeuralPulse(pose, 3, pulseIndex - 3, (spawnPhase + 3) / pulseRate, travelSeconds, organCount, seed, harness, motion, intensityScale);

  pose.neuralPulseCapacity = NEURAL_PULSE_CAPACITY;
  pose.neuralPulseActiveCount = activeCount;
  pose.neuralPulseCount = NEURAL_PULSE_CAPACITY;
  pose.neuralPulseRate = pulseRate;
  pose.neuralPulseTravelSeconds = travelSeconds;
  pose.neuralPulseSpawnPhase = spawnPhase;
  pose.neuralPulseIndex = pose.neuralPulse0Index;
  pose.neuralPulseTarget = pose.neuralPulse0Target;
  pose.neuralPulsePhase = pose.neuralPulse0Phase;
  pose.neuralPulsePosition = pose.neuralPulse0Position;
  pose.neuralPulseIntensity = pose.neuralPulse0Intensity;
  pose.neuralPulseStrength = pose.neuralPulse0Intensity;

  return pose;
}

/**
 * Scripted sequences, evaluated at progress u ∈ [0,1]. Pure: arguments fully determine output.
 * 'assemble' — organs converge from explode 1 into the current pose; the brain ignites at u≈0.9.
 * 'turn'     — one tool call travels brain → nervous → immune → hands → liver → lungs →
 *              memory → brain. Seven legs, and the last one is the point: the packet RETURNS
 *              to the brain, which is why TURN_ROUTE opens and closes on the same station and
 *              why TURN_LEG_END has seven entries for eight route entries.
 *
 *              'brain' here is NOT the body's nervous system. It is the external thought-core
 *              scene.js builds as 'external-model-brain', sited deliberately OUTSIDE the body —
 *              the whole piece's thesis, per tour.js: "The model is the brain. Everything else
 *              is the body." That is also what `brainIgnition` below lights on the final leg,
 *              consumed by scene.js as brainMaterial.emissiveIntensity.
 *
 *              Consequence, and it is intended: 'brain' is not in the ORGANS registry and has
 *              no data.turn / data.standouts entry, so the first and last legs resolve
 *              `variant` and `caption` to null. The variant branches are all `=== 'literal'`
 *              tests, so null is a clean "no special effect" default. Do not "fix" this by
 *              substituting 'nervous': it would put the tour's opening and closing beats inside
 *              the body, and it would kill brainIgnition permanently — while NOT supplying a
 *              variant either, because data.turn covers only immune, liver, lungs and memory.
 *
 * Assembly also exposes `colorProgress` (0 = neutral gray, 1 = harness color) and
 * `labelOpacity`, allowing scene.js to keep the reverse-explode choreography in this module.
 * `organIntensity` and `brainIntensity` are absolute 0..1 presentation ramps, not offsets.
 *
 * @returns {{
 *   explodeBias:number,
 *   brainIgnition:number,
 *   colorProgress?:number,
 *   labelOpacity?:number,
 *   organIntensity?:number,
 *   brainIntensity?:number,
 *   assemblyProgress?:number,
 *   convergenceProgress?:number,
 *   neutralMix?:number,
 *   duration?:number,
 *   station?:string,
 *   stationProgress?:number,
 *   stationDuration?:number,
 *   stationIndex?:number,
 *   progress?:number,
 *   variant?:string|null,
 *   caption?:string|null,
 *   packet:null|{
 *     organ:string, from:string, to:string, u:number, progress:number,
 *     stationProgress:number, variant:string|null, intensity:number, scale:number,
 *     opacity:number, gate:string|null, gateProgress:number, hold:number, stamp:number,
 *     spill:number, redact:number, substitute:number, breakerCount:number,
 *     breakerPulse:number, compression:number, outside:number, tile:number,
 *     fade:number, persistentSeed:number, externalPhase:string, serverNode:number,
 *     serverCompaction:number, returnedSmaller:number
 *   }
 * }}
 */
export function sequence(name, u, state, data) {
  if (name === 'assemble') {
    const progress = clamp01(u);
    const convergenceProgress = smootherstep(0, 0.8, progress);
    const colorProgress = smootherstep(0.24, 0.84, progress);
    const brainIgnition = smootherstep(0.87, 1, progress);
    return {
      explodeBias: 1 - convergenceProgress,
      brainIgnition,
      brainIntensity: 0.05 + 0.95 * brainIgnition,
      organIntensity: 0.1 + 0.9 * smootherstep(0.06, 0.78, progress),
      colorProgress,
      labelOpacity: smootherstep(0.72, 0.95, progress),
      assemblyProgress: progress,
      convergenceProgress,
      neutralMix: 1 - colorProgress,
      packet: null,
    };
  }
  if (name === 'turn') {
    const progress = clamp01(u);
    const legCount = TURN_ROUTE.length - 1;
    let leg = 0;
    while (leg < legCount - 1 && progress >= TURN_LEG_END[leg]) leg += 1;
    const legStart = leg === 0 ? 0 : TURN_LEG_END[leg - 1];
    const legEnd = TURN_LEG_END[leg];
    const legProgress = clamp01((progress - legStart) / (legEnd - legStart));
    const from = TURN_ROUTE[leg];
    const to = TURN_ROUTE[leg + 1];
    const harness = typeof state?.harness === 'string' ? state.harness : '';
    const variant = data?.turn?.[to]?.[harness] ?? null;
    const caption = data?.standouts?.[to]?.[harness] ?? null;
    const liverVariant = data?.turn?.liver?.[harness] ?? null;
    const lungsVariant = data?.turn?.lungs?.[harness] ?? null;
    const memoryVariant = data?.turn?.memory?.[harness] ?? null;
    let packetPosition = smootherstep(0, 1, legProgress);
    let packetIntensity = 1;
    let packetScale = 1;
    let packetOpacity = 1;
    let gate = null;
    let gateProgress = 0;
    let hold = 0;
    let stamp = 0;
    let spill = 0;
    let redact = 0;
    let substitute = 0;
    let breakerCount = 0;
    let breakerPulse = 0;
    let compression = 0;
    let outside = 0;
    let tile = 0;
    let fade = 0;
    let persistentSeed = 0;
    let externalPhase = 'none';
    let serverNode = 0;
    let serverCompaction = 0;
    let returnedSmaller = 0;

    // Changes to the packet are cumulative: a redacted or compacted packet must not spring
    // back to full size at the next organ, and a learned seed remains after memory.
    if (leg > 3) {
      if (liverVariant === 'spill') {
        spill = 1;
      } else if (liverVariant === 'redact') {
        redact = 1;
        packetScale *= 0.86;
      } else if (liverVariant === 'breaker') {
        breakerCount = 4;
      }
    }
    if (leg > 4) {
      if (lungsVariant === 'local') {
        compression = 1;
        packetScale *= 0.56;
      } else if (lungsVariant === 'server') {
        compression = 1;
        serverCompaction = 1;
        returnedSmaller = 1;
        externalPhase = 'complete';
        packetScale *= 0.45;
      } else if (lungsVariant === 'snapcompact') {
        tile = 1;
        packetScale *= 0.7;
      }
    }
    if (leg > 5) {
      if (memoryVariant === 'transcript') {
        fade = 1;
        packetOpacity = 0.18;
      } else if (memoryVariant === 'learning') {
        persistentSeed = 1;
      }
    }

    if (to === 'immune') {
      if (variant === 'kernel') {
        gate = 'lattice';
        gateProgress = smootherstep(0.24, 0.76, legProgress);
        stamp = plateau(legProgress, 0.3, 0.44, 0.62, 0.78);
        packetIntensity += 0.4 * stamp;
      } else if (variant === 'approval') {
        gate = 'membrane';
        packetPosition = approvalPath(legProgress);
        gateProgress = smootherstep(0.24, 0.8, legProgress);
        hold = plateau(legProgress, 0.27, 0.36, 0.66, 0.75);
        packetIntensity -= 0.28 * hold;
      } else if (variant === 'trust') {
        gate = 'none';
      }
    } else if (to === 'liver') {
      if (variant === 'spill') {
        spill = smootherstep(0.42, 0.88, legProgress);
      } else if (variant === 'redact') {
        redact = smootherstep(0.28, 0.78, legProgress);
        packetScale *= 1 - 0.14 * redact;
      } else if (variant === 'hmac') {
        substitute = plateau(legProgress, 0.2, 0.34, 0.72, 0.88);
        packetScale *= 1 - 0.08 * substitute;
      } else if (variant === 'breaker') {
        const ticks = legProgress * 5;
        breakerCount = Math.min(4, Math.floor(ticks));
        const tickPhase = ticks - Math.floor(ticks);
        breakerPulse = Math.sin(Math.PI * tickPhase);
        breakerPulse *= breakerPulse;
      }
    } else if (to === 'lungs') {
      if (variant === 'local') {
        compression = smootherstep(0.28, 0.84, legProgress);
        packetScale *= 1 - 0.44 * compression;
      } else if (variant === 'server') {
        const outbound = smootherstep(0.04, 0.3, legProgress);
        const returning = smootherstep(0.68, 0.96, legProgress);
        outside = outbound * (1 - returning);
        serverNode = plateau(legProgress, 0.06, 0.18, 0.88, 0.98);
        serverCompaction = smootherstep(0.36, 0.62, legProgress);
        compression = serverCompaction;
        returnedSmaller = returning;
        packetScale *= 1 - 0.55 * compression;
        externalPhase = legProgress < 0.3
          ? 'outbound'
          : legProgress < 0.68 ? 'compacting' : legProgress < 0.96 ? 'returning' : 'complete';
      } else if (variant === 'snapcompact') {
        tile = smootherstep(0.24, 0.72, legProgress);
        packetScale *= 1 - 0.3 * tile;
      }
    } else if (to === 'memory') {
      if (variant === 'transcript') {
        fade = smootherstep(0.42, 0.96, legProgress);
        packetOpacity -= 0.82 * fade;
      } else if (variant === 'learning') {
        persistentSeed = smootherstep(0.5, 0.9, legProgress);
      }
    }

    return {
      explodeBias: 0,
      brainIgnition: to === 'brain' ? smootherstep(0.72, 1, legProgress) : 0,
      brainIntensity: 1,
      organIntensity: 1,
      colorProgress: 1,
      labelOpacity: 1,
      duration: TURN_SECONDS,
      station: to,
      stationProgress: legProgress,
      stationDuration: TURN_SECONDS * (legEnd - legStart),
      stationIndex: leg,
      progress,
      variant,
      caption,
      packet: {
        organ: to,
        from,
        to,
        u: packetPosition,
        progress,
        stationProgress: legProgress,
        variant,
        intensity: packetIntensity,
        scale: packetScale,
        opacity: packetOpacity,
        gate,
        gateProgress,
        hold,
        stamp,
        spill,
        redact,
        substitute,
        breakerCount,
        breakerPulse,
        compression,
        outside,
        tile,
        fade,
        persistentSeed,
        externalPhase,
        serverNode,
        serverCompaction,
        returnedSmaller,
      },
    };
  }
  return { explodeBias: 0, brainIgnition: 0, packet: null };
}
