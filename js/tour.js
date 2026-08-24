/**
 * tour.js — OWNER: cod-D.  (Phase-0 walking-skeleton stub.)
 *
 * The guided tour is DATA, not choreography: a list of AppState keyframes the shell plays on
 * the virtual clock. The five middle beats come straight from ANATOMY.md's five divergences
 * (data.divergences) — the document already wrote the tour, so we do not hand-author cameras.
 * The film adapter (backlog) replays this same table frame-stepped, which is why every `state`
 * here must be plain serializable JSON.
 *
 * @typedef {{state: object, caption: string, dur: number}} TourBeat
 */

/** @param {object} data DATA payload → @returns {TourBeat[]} */
export function buildTour(data) {
  const beats = [
    { state: { sequence: { name: 'assemble', u: 0 }, harness: 'claude' },
      caption: 'The model is the brain. Everything else is the body.', dur: 3 },
  ];
  for (const d of data?.divergences || []) {
    beats.push({
      state: { harness: d.a, vs: d.b, organ: d.organ, explode: 0, sequence: null },
      caption: `${d.n}. ${d.title} — ${d.text}`.slice(0, 240),
      dur: 6,
    });
  }
  beats.push({ state: { explode: 1, vs: null, organ: null }, caption: 'Thirteen organ systems.', dur: 4 });
  return beats;
}

export const TOUR = [];
