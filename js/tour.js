/**
 * tour.js — OWNER: cod-D.
 *
 * The guided tour is DATA, not choreography: a list of AppState keyframes the shell plays on
 * the virtual clock. The five middle beats come straight from ANATOMY.md's five divergences
 * (data.divergences) — the document already wrote the tour, so we do not hand-author cameras.
 * The film adapter (backlog) replays this same table frame-stepped, which is why every `state`
 * here must be plain serializable JSON.
 *
 * @typedef {{state: object, caption: string, dur: number}} TourBeat
 */

import { DATA } from './data.js';

/** @param {object} data DATA payload → @returns {TourBeat[]} */
export function buildTour(data) {
  const harnesses = Array.isArray(data?.harnesses) ? data.harnesses : [];
  const fallbackHarnesses = data?.byHarness && typeof data.byHarness === 'object'
    ? Object.keys(data.byHarness)
    : [];
  const anchorHarness = typeof harnesses[0]?.id === 'string'
    ? harnesses[0].id
    : (fallbackHarnesses[0] || '');
  const harnessCount = harnesses.length || fallbackHarnesses.length;
  const organCount = Array.isArray(data?.organs) ? data.organs.length : 0;
  const beats = [
    {
      state: {
        harness: anchorHarness, vs: null, organ: null, explode: 0,
        sequence: { name: 'assemble', u: 0 },
      },
      caption: 'The model is the brain. Everything else is the body.',
      dur: 2.5,
    },
  ];
  const divergences = Array.isArray(data?.divergences) ? data.divergences : [];
  for (let i = 0; i < Math.min(5, divergences.length); i++) {
    const d = divergences[i];
    beats.push({
      state: { harness: d.a, vs: d.b, organ: d.organ, explode: 0, sequence: null },
      caption: d.text,
      dur: 6,
    });
  }
  beats.push({
    state: { harness: anchorHarness, vs: null, organ: null, explode: 1, sequence: null },
    caption: `${organCount} organ systems. ${harnessCount} bodies. No single body plan.`,
    dur: 4,
  });
  beats.push({
    state: {
      harness: anchorHarness, vs: null, organ: null, explode: 0,
      sequence: { name: 'assemble', u: 1 },
    },
    caption: 'The model is the brain. The harness is the body.',
    dur: 4,
  });
  return beats;
}

function freezeTour(beats) {
  for (const beat of beats) {
    if (beat.state.sequence) Object.freeze(beat.state.sequence);
    Object.freeze(beat.state);
    Object.freeze(beat);
  }
  return Object.freeze(beats);
}

/** Canonical immutable table for direct consumers; buildTour remains the testable data seam. */
export const TOUR = freezeTour(buildTour(DATA));
