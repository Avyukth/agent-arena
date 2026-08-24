/**
 * panel.js — OWNER: cod-E.
 *
 * All explanatory and comparison UI lives here. The shell owns AppState; this module only
 * renders the state it receives and requests changes through api.dispatch().
 */
import { diffOrgans } from './diff.js';

const GRADE_CLASS = {
  exceptional: 'g-exc', developed: 'g-dev', basic: 'g-bas', vestigial: 'g-ves',
};

const PANEL_CSS = `
#panel.panel-root{width:100%;padding:0;border:0;background:transparent;overflow:visible;pointer-events:none}
#panel .organ-drawer{position:absolute;z-index:8;inset:0 0 0 auto;width:min(430px,92vw);overflow:auto;
  padding:1rem 1rem 3rem;background:rgba(18,18,26,.97);border-left:1px solid var(--border);
  box-shadow:-20px 0 60px rgba(0,0,0,.32);pointer-events:auto;scrollbar-width:thin}
#panel .organ-drawer[hidden]{display:none!important}
#panel .panel-head{position:sticky;z-index:2;top:-1rem;display:grid;grid-template-columns:1fr auto;gap:.8rem;
  margin:-1rem -1rem .9rem;padding:1rem;background:rgba(18,18,26,.96);border-bottom:1px solid var(--border);
  backdrop-filter:blur(18px)}
#panel .panel-kicker{font-family:'DM Mono',monospace;font-size:.6rem;letter-spacing:.13em;
  text-transform:uppercase;color:var(--claude);margin-bottom:.25rem}
#panel .organ-title{display:inline-flex;gap:.4rem;align-items:baseline;color:var(--text);text-decoration:none;
  font-family:'Instrument Serif',serif;font-size:1.35rem;line-height:1.1}
#panel .organ-title:hover{text-decoration:underline;text-decoration-color:var(--claude);text-underline-offset:4px}
#panel .organ-metaphor{display:block;margin-top:.22rem;color:var(--muted);font-size:.72rem}
#panel .panel-close{width:2rem;height:2rem;border:1px solid var(--border);border-radius:50%;background:var(--surface2);
  color:var(--muted);font:1rem/1 'Outfit',sans-serif;cursor:pointer}
#panel .panel-close:hover{color:var(--text);border-color:var(--muted)}
#panel .analysis-card{padding:1rem;margin-bottom:1rem;border:1px solid var(--border);border-radius:12px;
  background:linear-gradient(145deg,rgba(110,231,183,.07),rgba(18,18,26,.2))}
#panel .analysis-label{display:block;margin-bottom:.5rem;color:var(--muted);font-family:'DM Mono',monospace;
  font-size:.59rem;letter-spacing:.12em;text-transform:uppercase}
#panel .analysis-copy{color:#b8b8c9;font-size:.82rem;line-height:1.62}
#panel .analysis-copy strong{color:var(--text);font-weight:650}
#panel .analysis-copy em{color:#d1d1df}
#panel .rows-label{margin:0 0 .55rem;color:var(--muted);font-family:'DM Mono',monospace;
  font-size:.59rem;letter-spacing:.1em;text-transform:uppercase}
#panel .harness-rows{list-style:none;display:grid;gap:.5rem}
#panel .harness-row{display:grid;grid-template-columns:minmax(7.5rem,.8fr) minmax(0,1.4fr);gap:.45rem .7rem;
  padding:.7rem;border:1px solid var(--border);border-left:2px solid var(--h-color,var(--border));
  border-radius:9px;background:rgba(26,26,38,.62);color:var(--text);text-decoration:none;transition:.18s ease}
#panel .harness-row:hover{border-color:var(--h-color);background:var(--surface2);transform:translateX(-2px)}
#panel .harness-row.is-current{box-shadow:0 0 0 1px var(--h-color) inset}
#panel .row-lead{display:flex;flex-direction:column;align-items:flex-start;gap:.35rem;min-width:0}
#panel .harness-name{font-weight:650;color:var(--h-color)}
#panel .standout{color:#aaaabd;font-size:.72rem;line-height:1.45}
#panel .gb{display:inline-block;min-width:70px;padding:.18rem .45rem;border-radius:12px;
  font-family:'DM Mono',monospace;font-size:.56rem;font-weight:600;letter-spacing:.03em;text-align:center;text-transform:uppercase}
#panel .g-exc{background:rgba(110,231,183,.14);color:#6ee7b7;border:1px solid rgba(110,231,183,.35)}
#panel .g-dev{background:rgba(56,189,248,.1);color:#38bdf8;border:1px solid rgba(56,189,248,.25)}
#panel .g-bas{background:rgba(122,122,154,.1);color:#7a7a9a;border:1px solid rgba(122,122,154,.3)}
#panel .g-ves{background:rgba(85,85,106,.12);color:#8a8aa5;border:1px dashed rgba(122,122,154,.4)}
#panel button:focus-visible,#panel a:focus-visible,.pill:focus-visible{outline:2px solid var(--claude);outline-offset:3px}
@media(max-width:540px){#panel .organ-drawer{width:100%;padding-bottom:5rem}#panel .harness-row{grid-template-columns:1fr}}
`;

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[c]);
}

function inlineMarkup(value) {
  return escapeHtml(value).replace(
    /(^|[\s(])\*([^*\n]+)\*(?=[\s.,;:)\-—]|$)/g,
    '$1<em>$2</em>',
  );
}

/** Split at the first natural clause boundary, retaining punctuation with the lead. */
function analysisMarkup(value) {
  const text = String(value || '').trim();
  const marks = [
    { token: ' — ', keep: 0 }, { token: ': ', keep: 1 },
    { token: '; ', keep: 1 }, { token: '. ', keep: 1 },
  ];
  let boundary = text.length;
  let keep = 0;
  for (const mark of marks) {
    const at = text.indexOf(mark.token);
    if (at >= 0 && at < boundary) { boundary = at; keep = mark.keep; }
  }
  const lead = text.slice(0, boundary + keep);
  const rest = text.slice(boundary + keep);
  return `<strong>${inlineMarkup(lead)}</strong>${inlineMarkup(rest)}`;
}

function color(value) {
  return /^#[\da-f]{6}$/i.test(value || '') ? value : '#e8e8f0';
}

function organRows(data, organ, state) {
  return (data.harnesses || []).map((harness) => {
    const grade = data.grades?.[organ.id]?.[harness.id] || 'ungraded';
    const standout = data.standouts?.[organ.id]?.[harness.id] || '';
    const gradeClass = GRADE_CLASS[grade] || '';
    const current = harness.id === state.harness ? ' is-current' : '';
    const href = `anatomy.html#${organ.anchor2d || ''}`;
    return `<li><a class="harness-row${current}" style="--h-color:${color(harness.color)}"
      href="${escapeHtml(href)}" aria-label="${escapeHtml(`${harness.name}: ${grade}. ${standout}`)}">
      <span class="row-lead"><span class="harness-name">${escapeHtml(harness.name)}</span>
      <span class="gb ${gradeClass}">${escapeHtml(grade)}</span></span>
      <span class="standout">${escapeHtml(standout)} <span aria-hidden="true">→</span></span>
    </a></li>`;
  }).join('');
}

/**
 * @param {HTMLElement} root panel container owned by this module
 * @param {object} data DATA payload
 * @param {{dispatch:(patch:object, options?:object)=>void, getState:()=>object}} api
 * @returns {{update(state:object):void, destroy():void}}
 */
export function mountPanel(root, data, api) {
  root.classList.add('panel-root');
  root.innerHTML = `<style>${PANEL_CSS}</style>
    <aside class="organ-drawer" role="dialog" aria-modal="false" aria-labelledby="panel-organ-title" hidden>
      <header class="panel-head">
        <div><div class="panel-kicker">Cross-harness anatomy</div><div data-panel-title></div></div>
        <button class="panel-close" type="button" data-close aria-label="Close organ analysis">×</button>
      </header>
      <div data-panel-body></div>
    </aside>`;

  const drawer = root.querySelector('.organ-drawer');
  const title = root.querySelector('[data-panel-title]');
  const body = root.querySelector('[data-panel-body]');
  let currentOrgan = null;

  function close() {
    if (api.getState()?.organ) api.dispatch({ organ: null });
  }

  function onClick(event) {
    if (event.target.closest('[data-close]')) close();
  }

  function onKeydown(event) {
    if (event.key === 'Escape' && api.getState()?.organ) {
      event.preventDefault();
      close();
    }
  }

  function update(state) {
    const organ = state?.organ && data.byOrgan?.[state.organ];
    if (!organ) {
      drawer.hidden = true;
      currentOrgan = null;
      return;
    }

    drawer.hidden = false;
    title.innerHTML = `<a class="organ-title" id="panel-organ-title"
      href="${escapeHtml(`ANATOMY.md${organ.anchorMd || ''}`)}">
      <span aria-hidden="true">${escapeHtml(organ.emoji)}</span> ${escapeHtml(organ.name)}
      <span aria-hidden="true">↗</span></a>
      <span class="organ-metaphor">${escapeHtml(organ.metaphor)}</span>`;
    body.innerHTML = `<section class="analysis-card" aria-labelledby="analysis-label">
      <span class="analysis-label" id="analysis-label">The so what · cross-harness analysis</span>
      <p class="analysis-copy">${analysisMarkup(organ.analysis)}</p></section>
      <div class="rows-label">Every harness · grade and standout adaptation</div>
      <ul class="harness-rows">${organRows(data, organ, state)}</ul>`;
    currentOrgan = organ.id;
  }

  root.addEventListener('click', onClick);
  document.addEventListener('keydown', onKeydown);

  return {
    update,
    destroy() {
      root.removeEventListener('click', onClick);
      document.removeEventListener('keydown', onKeydown);
      root.classList.remove('panel-root');
      root.innerHTML = '';
      currentOrgan = null;
    },
  };
}
