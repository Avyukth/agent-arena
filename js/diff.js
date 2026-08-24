/**
 * diff.js — THE ONE DEFINITION OF "DIFFERS" (orchestrator-owned, frozen in Phase 0).
 *
 * WHY THIS IS ITS OWN MODULE:
 * Compare mode paints the same judgement in two places owned by two different agents:
 * cod-C's scene outlines/dims organs, and cod-E's HUD brackets cells and writes diff labels.
 * If each implemented "differs" independently the two would drift and the page would
 * contradict itself. Both import this function; nobody re-derives the rule.
 *
 * THE RULE (tightened during bead polish round 3, after an audit found the naive rule
 * outlined 9 of 13 organs for hermes-vs-pi — "dim everything that isn't the answer" fails
 * when most things are the answer):
 *   an organ differs when
 *     (a) the GRADE SEVERITY GAP is >= 2 levels, or
 *     (b) a mapped METRIC ratio exceeds 1.5x.
 * Worked example, hermes vs pi: hands (96/7 tools), skeleton (2400/146 locK),
 * endocrine (109/40 providers), reproductive (exceptional vs vestigial = gap 3) outline;
 * the other nine dim. Selective by design.
 */

/** Grade severity ladder. There is no 'absent' — the dissection found none. */
export const GRADE_LEVEL = { vestigial: 0, basic: 1, developed: 2, exceptional: 3 };

/** Which organs carry a numeric metric, and which metric tells their story. */
export const ORGAN_METRIC = {
  hands: 'tools',        // 7 (pi) .. 96 (hermes)
  nervous: 'hooks',      // 11 (codex) .. 59 (dsh)
  endocrine: 'providers',// 1 (claude) .. 109 (hermes); open-ended for dsh/kimi
  skeleton: 'locK',      // 52K (kimi) .. 2.4M (hermes)
};

const GRADE_GAP_THRESHOLD = 2;
const METRIC_RATIO_THRESHOLD = 1.5;

function metricValue(harness, metric) {
  const m = harness && harness.metricsNum;
  if (!m) return null;
  const v = m[metric];
  if (v == null) return null;
  if (typeof v === 'object') return typeof v.n === 'number' ? v.n : null; // providers: {n, open}
  return typeof v === 'number' ? v : null;
}

/**
 * @param {object} data  the generated DATA payload
 * @param {string} a     harness slug A
 * @param {string} b     harness slug B (the compare partner)
 * @returns {Object<string, {differs:boolean, reason:'grade'|'metric'|null, label:string|null,
 *                           gradeA:string, gradeB:string, ratio:number|null}>}
 *          keyed by organ slug. `label` is the human diff string ("Hands · 7 → 96") and is
 *          non-null only for metric-carrying organs, so the HUD never invents one.
 */
export function diffOrgans(data, a, b) {
  const out = {};
  if (!data || !a || !b || a === b) {
    for (const organ of Object.keys(data?.grades || {})) {
      out[organ] = { differs: false, reason: null, label: null, gradeA: null, gradeB: null, ratio: null };
    }
    return out;
  }
  // NOTE: data.harnesses/organs are ARRAYS in canonical order (organ order is load-bearing
  // for currentPose()); byHarness/byOrgan are the lookup maps built at import time in data.js.
  const hA = data.byHarness?.[a], hB = data.byHarness?.[b];

  for (const [organ, row] of Object.entries(data.grades || {})) {
    const gradeA = row[a], gradeB = row[b];
    const gap = Math.abs((GRADE_LEVEL[gradeA] ?? 0) - (GRADE_LEVEL[gradeB] ?? 0));

    const metric = ORGAN_METRIC[organ];
    let ratio = null, label = null;
    if (metric) {
      const vA = metricValue(hA, metric), vB = metricValue(hB, metric);
      if (vA != null && vB != null && vA > 0 && vB > 0) {
        ratio = Math.max(vA, vB) / Math.min(vA, vB);
        const name = data.byOrgan?.[organ]?.name || organ;
        label = `${name} · ${vA} → ${vB}`;
      }
    }

    const byGrade = gap >= GRADE_GAP_THRESHOLD;
    const byMetric = ratio != null && ratio > METRIC_RATIO_THRESHOLD;
    out[organ] = {
      differs: byGrade || byMetric,
      reason: byGrade ? 'grade' : (byMetric ? 'metric' : null),
      label: (byGrade || byMetric) ? label : null,
      gradeA, gradeB, ratio,
    };
  }
  return out;
}
