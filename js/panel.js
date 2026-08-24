/**
 * panel.js — OWNER: cod-E.  (Phase-0 walking-skeleton stub: replace the BODIES, never the
 * exported SIGNATURES.)
 *
 * Responsibility: every DOM widget that is not the canvas or the shell chrome —
 *   - the organ panel (ANALYSIS paragraph first, then all 8 harnesses' grade + standout)
 *   - compare UI (vs toggle, two-row diff HUD with differing cells bracketed)
 *   - the five fault-line chips (compare presets built from data.divergences)
 *   - log-scale metric rulers on hands / nervous / endocrine / skeleton labels
 *   - keyboard navigation and the aria-live region
 *
 * It never touches the scene and never mutates state directly: it calls `api.dispatch(patch)`
 * and re-renders from the state it is handed. All compare decisions come from diffOrgans() in
 * js/diff.js — never re-derive the rule here, or the HUD and the scene will disagree.
 */
import { diffOrgans } from './diff.js';

/**
 * @param {HTMLElement} root  container the panel owns
 * @param {object} data       DATA payload
 * @param {{dispatch:(patch:object)=>void, getState:()=>object}} api
 * @returns {{update(state:object):void, destroy():void}}
 */
export function mountPanel(root, data, api) {
  root.innerHTML = '<div class="panel-empty" hidden></div>';
  const box = root.firstElementChild;

  function update(state) {
    if (!state?.organ) { box.hidden = true; return; }
    const organ = data.byOrgan?.[state.organ];
    if (!organ) { box.hidden = true; return; }
    const d = state.vs ? diffOrgans(data, state.harness, state.vs) : null;
    const rows = data.harnesses.map((h) => {
      const g = data.grades?.[organ.id]?.[h.id] || '';
      const mark = d && d[organ.id]?.differs && (h.id === state.harness || h.id === state.vs) ? ' ‹diff›' : '';
      return `<li><b style="color:${h.color}">${h.name}</b> — ${g}${mark}</li>`;
    }).join('');
    box.hidden = false;
    box.innerHTML = `<h3>${organ.emoji} ${organ.name} — ${organ.metaphor}</h3>
      <p class="analysis">${(organ.analysis || '').slice(0, 400)}</p><ul>${rows}</ul>`;
  }

  return { update, destroy() { root.innerHTML = ''; } };
}
