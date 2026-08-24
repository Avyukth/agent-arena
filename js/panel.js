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

const RULER_METRIC = {
  hands: { key: 'tools', label: 'tools' },
  nervous: { key: 'hooks', label: 'hooks' },
  endocrine: { key: 'providers', label: 'providers' },
  skeleton: { key: 'locK', label: 'KLOC' },
};

const PANEL_CSS = `
#panel.panel-root{width:100%;padding:0;border:0;background:transparent;overflow:visible;visibility:visible;
  transform:none;transition:none;pointer-events:none}
#panel .panel-sr{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0 0 0 0);
  white-space:nowrap;border:0}
#panel .organ-nav{position:absolute;z-index:7;left:1rem;right:1rem;bottom:4.15rem;display:flex;align-items:flex-end;
  gap:.24rem;max-width:max-content;padding:3px;pointer-events:auto}
#panel.has-organ .organ-nav{right:445px}
#panel .organ-entry{position:relative;flex:0 0 auto}
#panel .organ-button{display:flex;height:30px;align-items:center;gap:.28rem;max-width:32px;padding:.28rem .43rem;
  overflow:hidden;border:1px solid var(--border);border-radius:16px;background:rgba(18,18,26,.88);color:var(--muted);
  font:500 .6rem 'Outfit',sans-serif;white-space:nowrap;cursor:pointer;transition:max-width .18s ease,border-color .18s ease,background .18s ease}
#panel .organ-name{max-width:0;overflow:hidden;opacity:0;transition:max-width .18s ease,opacity .18s ease}
#panel .organ-entry:hover .organ-button,#panel .organ-entry:focus-within .organ-button{max-width:145px;color:var(--text);border-color:var(--muted)}
#panel .organ-entry:hover .organ-name,#panel .organ-entry:focus-within .organ-name{max-width:110px;opacity:1}
#panel .organ-button[aria-pressed="true"]{color:var(--text);border-color:var(--accent,#6ee7b7);background:rgba(110,231,183,.09)}
#panel .metric-ruler{position:absolute;left:0;bottom:calc(100% + 7px);width:330px;padding:.68rem;border:1px solid var(--border);
  border-radius:10px;background:rgba(18,18,26,.98);box-shadow:0 12px 34px rgba(0,0,0,.36);opacity:0;visibility:hidden;
  transform:translateY(5px);transition:opacity .16s ease,transform .16s ease;pointer-events:none}
#panel .has-ruler:hover .metric-ruler,#panel .has-ruler:focus-within .metric-ruler{opacity:1;visibility:visible;transform:none;pointer-events:auto}
#panel .ruler-head{display:flex;align-items:baseline;justify-content:space-between;gap:.5rem;margin-bottom:.45rem}
#panel .ruler-title{color:var(--text);font-size:.66rem;font-weight:650}
#panel .ruler-title small{margin-left:.3rem;color:var(--dim);font:400 .49rem 'DM Mono',monospace;letter-spacing:.08em}
#panel .ruler-range{color:var(--muted);font:400 .53rem 'DM Mono',monospace;white-space:nowrap}
#panel .ruler-track{position:relative;height:34px;margin:0 .25rem 1.15rem}
#panel .ruler-track::before{content:'';position:absolute;left:0;right:0;top:17px;height:1px;background:linear-gradient(90deg,var(--border),var(--muted))}
#panel .metric-tick{position:absolute;left:var(--tick-left);top:var(--tick-top);border-radius:4px;
  transform:translateX(-50%);color:var(--tick-color)}
#panel .tick-mark{display:block;width:5px;height:10px;border:1px solid currentColor;border-radius:4px;background:var(--surface)}
#panel .metric-tick.is-current .tick-mark{width:8px;height:14px;background:currentColor;box-shadow:0 0 9px currentColor}
#panel .metric-tick.is-partner .tick-mark{box-shadow:0 0 0 2px var(--surface),0 0 0 3px currentColor}
#panel .metric-tick.is-open .tick-mark::after{content:'↗';position:absolute;left:5px;top:-8px;color:currentColor;font-size:.56rem}
#panel .metric-tick:focus-visible{outline:none}
#panel .metric-tick:focus-visible .tick-mark{outline:2px solid var(--text);outline-offset:3px}
#panel .tick-tip{position:absolute;left:50%;bottom:calc(100% + 4px);z-index:2;padding:.18rem .3rem;border:1px solid var(--border);
  border-radius:4px;background:var(--bg);color:var(--text);font:400 .49rem 'DM Mono',monospace;white-space:nowrap;
  opacity:0;transform:translateX(-50%);pointer-events:none}
#panel .metric-tick:hover .tick-tip,#panel .metric-tick:focus-visible .tick-tip{opacity:1}
#panel .ruler-ends{position:absolute;left:0;right:0;top:25px;display:flex;justify-content:space-between;color:var(--dim);
  font:400 .48rem 'DM Mono',monospace}
#panel .ruler-key{display:flex;flex-wrap:wrap;gap:.32rem;color:var(--muted);font:400 .5rem 'DM Mono',monospace}
#panel .ruler-key span{padding:.18rem .3rem;border-radius:4px;background:var(--surface2);color:var(--key-color,var(--muted))}
#panel .ruler-key .key-partner{border:1px solid var(--key-color)}
#panel .compare-dock{position:absolute;z-index:6;top:1rem;right:1rem;width:min(700px,calc(100vw - 2rem));
  padding:.65rem;border:1px solid var(--border);border-radius:12px;background:rgba(18,18,26,.9);
  box-shadow:0 12px 36px rgba(0,0,0,.24);backdrop-filter:blur(18px);pointer-events:auto;transition:right .2s ease,width .2s ease}
#panel.has-organ .compare-dock{right:445px;width:min(650px,calc(100vw - 465px))}
#panel .compare-head{display:flex;align-items:center;gap:.55rem;min-width:0}
#panel .compare-toggle{display:inline-flex;align-items:center;gap:.35rem;padding:.36rem .65rem;border:1px solid var(--border);
  border-radius:20px;background:var(--surface2);color:var(--text);font:600 .68rem 'Outfit',sans-serif;cursor:pointer;white-space:nowrap}
#panel .compare-toggle[aria-pressed="true"]{border-color:var(--accent,#6ee7b7);box-shadow:0 0 0 1px var(--accent,#6ee7b7) inset}
#panel .compare-pair{min-width:0;overflow:hidden;color:var(--muted);font-size:.69rem;text-overflow:ellipsis;white-space:nowrap}
#panel .compare-pair b{color:var(--pair-color,var(--text));font-weight:650}
#panel .compare-help{margin-left:auto;color:var(--dim);font:400 .55rem 'DM Mono',monospace;white-space:nowrap}
#panel .vs-choices{display:flex;gap:.3rem;margin-top:.5rem;overflow-x:auto;padding:2px;scrollbar-width:thin}
#panel .vs-choice{flex:0 0 auto;padding:.25rem .48rem;border:1px solid var(--h-color,var(--border));border-radius:16px;
  background:transparent;color:var(--h-color,var(--muted));font:600 .59rem 'Outfit',sans-serif;cursor:pointer}
#panel .vs-choice[aria-pressed="true"]{background:color-mix(in srgb,var(--h-color) 18%,transparent);box-shadow:0 0 0 1px var(--h-color) inset}
#panel .vs-choice:disabled{opacity:.26;cursor:not-allowed}
#panel .grade-strip{margin-top:.55rem;padding:.42rem;border-top:1px solid var(--border);overflow-x:auto}
#panel .compare-table{width:100%;min-width:570px;border-collapse:separate;border-spacing:2px;font:400 .55rem 'DM Mono',monospace}
#panel .compare-table th{width:76px;max-width:76px;padding:0 .35rem 0 0;text-align:right;overflow:hidden;
  color:var(--row-color,var(--muted));font:600 .57rem 'Outfit',sans-serif;text-overflow:ellipsis;white-space:nowrap}
#panel .compare-table td{position:relative;height:28px;padding:0;text-align:center;border-radius:4px}
#panel .grade-cell{display:inline-flex;width:100%;height:26px;align-items:center;justify-content:center;gap:3px;padding:0 2px;
  border:0;border-radius:4px;background:transparent;color:var(--muted);font-size:.72rem;cursor:pointer}
#panel .grade-cell:hover{background:var(--surface2)}
#panel .grade-dot{width:6px;height:6px;flex:0 0 auto;border:0!important;border-radius:50%;padding:0!important;min-width:0!important}
#panel .grade-dot.g-exc{background:#6ee7b7}#panel .grade-dot.g-dev{background:#38bdf8}
#panel .grade-dot.g-bas{background:#7a7a9a}#panel .grade-dot.g-ves{background:#55556a;outline:1px dashed #8a8aa5}
#panel .compare-table td.is-diff{background:rgba(232,232,240,.055)}
#panel .compare-table td.is-diff::before,#panel .compare-table td.is-diff::after{position:absolute;top:3px;color:var(--text);font-size:.86rem;line-height:20px}
#panel .compare-table td.is-diff::before{content:'[';left:-1px}#panel .compare-table td.is-diff::after{content:']';right:-1px}
#panel .diff-labels{display:flex;flex-wrap:wrap;gap:.3rem;margin-top:.45rem}
#panel .diff-label{padding:.24rem .44rem;border:1px solid var(--border);border-radius:6px;background:transparent;
  color:var(--text);font:400 .56rem 'DM Mono',monospace;cursor:pointer}
#panel .fault-section{margin-top:.55rem;padding-top:.48rem;border-top:1px solid var(--border)}
#panel .fault-heading{display:flex;align-items:baseline;gap:.45rem;margin-bottom:.35rem;color:var(--text);
  font:600 .63rem 'Outfit',sans-serif}
#panel .fault-heading span{color:var(--dim);font:400 .53rem 'DM Mono',monospace}
#panel .fault-chips{display:flex;flex-wrap:wrap;gap:.32rem;padding:2px}
#panel .fault-chip{flex:0 0 auto;padding:.27rem .48rem;border:1px solid var(--chip-color,var(--border));border-radius:16px;
  background:transparent;color:var(--muted);font:500 .57rem 'Outfit',sans-serif;cursor:pointer;white-space:nowrap}
#panel .fault-chip:hover{color:var(--text)}
#panel .fault-chip[aria-pressed="true"]{color:var(--text);background:color-mix(in srgb,var(--chip-color) 15%,transparent);
  box-shadow:0 0 0 1px var(--chip-color) inset}
#panel .fault-caption{margin-top:.45rem;padding:.52rem .62rem;border-left:2px solid var(--caption-color,var(--accent,#6ee7b7));
  border-radius:0 7px 7px 0;background:rgba(26,26,38,.82);color:#aaaabd;font-size:.65rem;line-height:1.45}
#panel .fault-caption strong{display:block;margin-bottom:.15rem;color:var(--text);font-size:.67rem}
#panel .drawer-fault{display:none;margin:0 0 .8rem}
#panel .organ-drawer{position:absolute;z-index:8;inset:0 0 0 auto;width:min(430px,92vw);overflow:auto;
  padding:1rem 1rem 3rem;background:rgba(18,18,26,.97);border-left:1px solid var(--border);
  box-shadow:-20px 0 60px rgba(0,0,0,.32);pointer-events:auto;scrollbar-width:thin}
#panel .organ-drawer[hidden]{display:none!important}
#panel .panel-head{position:sticky;z-index:2;top:-1rem;display:grid;grid-template-columns:1fr auto;gap:.8rem;
  margin:-1rem -1rem .9rem;padding:1rem;background:rgba(18,18,26,.96);border-bottom:1px solid var(--border);
  backdrop-filter:blur(18px)}
#panel .panel-kicker{font-family:'DM Mono',monospace;font-size:.6rem;letter-spacing:.13em;
  text-transform:uppercase;color:var(--accent,#6ee7b7);margin-bottom:.25rem}
#panel .organ-title{display:inline-flex;gap:.4rem;align-items:baseline;color:var(--text);text-decoration:none;
  font-family:'Instrument Serif',serif;font-size:1.35rem;line-height:1.1}
#panel .organ-title:hover{text-decoration:underline;text-decoration-color:var(--accent,#6ee7b7);text-underline-offset:4px}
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
#panel .harness-row.is-compare{border-right:2px dashed var(--h-color)}
#panel .row-lead{display:flex;flex-direction:column;align-items:flex-start;gap:.35rem;min-width:0}
#panel .harness-name{font-weight:650;color:var(--h-color)}
#panel .standout{color:#aaaabd;font-size:.72rem;line-height:1.45}
#panel .gb{display:inline-block;min-width:70px;padding:.18rem .45rem;border-radius:12px;
  font-family:'DM Mono',monospace;font-size:.56rem;font-weight:600;letter-spacing:.03em;text-align:center;text-transform:uppercase}
#panel .g-exc{background:rgba(110,231,183,.14);color:#6ee7b7;border:1px solid rgba(110,231,183,.35)}
#panel .g-dev{background:rgba(56,189,248,.1);color:#38bdf8;border:1px solid rgba(56,189,248,.25)}
#panel .g-bas{background:rgba(122,122,154,.1);color:#7a7a9a;border:1px solid rgba(122,122,154,.3)}
#panel .g-ves{background:rgba(85,85,106,.12);color:#8a8aa5;border:1px dashed rgba(122,122,154,.4)}
#panel button:focus-visible,#panel a:focus-visible,.pill:focus-visible{outline:2px solid var(--accent,#6ee7b7);outline-offset:3px}
@media(max-width:900px){#panel.has-organ .compare-dock{visibility:hidden}#panel.has-organ .organ-nav{visibility:hidden}
  #panel .compare-help{display:none}#panel .drawer-fault{display:block}}
@media(max-width:540px){#panel .compare-dock{top:auto;right:.55rem;bottom:calc(7.2rem + env(safe-area-inset-bottom));
    width:calc(100vw - 1.1rem);max-height:43vh;overflow:auto}
  #panel .organ-nav{left:.55rem;right:.55rem;bottom:calc(43vh + 7.7rem + env(safe-area-inset-bottom));
    max-width:calc(100vw - 1.1rem);overflow-x:auto;overflow-y:visible}
  #panel .metric-ruler{position:fixed;left:.55rem;bottom:calc(43vh + 10.9rem + env(safe-area-inset-bottom));
    width:calc(100vw - 1.1rem)}
  #panel .organ-button{height:44px;max-width:44px}
  #panel .compare-toggle,#panel .vs-choice,#panel .fault-chip,#panel .diff-label,#panel .grade-cell{min-height:44px}
  #panel .organ-drawer{width:100%;padding-bottom:5rem}#panel .harness-row{grid-template-columns:1fr}}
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

function plainText(value) {
  return String(value ?? '').replace(/\*([^*\n]+)\*/g, '$1').replace(/\s+/g, ' ').trim();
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

function metricDatum(harness, key) {
  const raw = harness?.metricsNum?.[key];
  if (raw && typeof raw === 'object') {
    return { value: Number.isFinite(raw.n) ? raw.n : null, open: Boolean(raw.open) };
  }
  return { value: Number.isFinite(raw) ? raw : null, open: false };
}

function metricValueLabel(key, point) {
  if (point.value == null) return point.open ? 'open-ended' : 'not reported';
  let value = String(point.value);
  if (key === 'locK') value = point.value >= 1000
    ? `${(point.value / 1000).toFixed(point.value % 1000 ? 1 : 0)}M LOC`
    : `${point.value}K LOC`;
  return point.open ? `${value} · open-ended` : value;
}

function metricAxisLabel(key, value) {
  if (key !== 'locK') return String(value);
  return value >= 1000 ? `${(value / 1000).toFixed(value % 1000 ? 1 : 0)}M` : `${value}K`;
}

function metricRulerMarkup(data, organ, state) {
  const metric = RULER_METRIC[organ.id];
  if (!metric) return '';
  const points = (data.harnesses || []).map((harness) => ({
    harness, ...metricDatum(harness, metric.key),
  }));
  const values = points.map((point) => point.value).filter((value) => value > 0);
  if (!values.length) return '';
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = Math.log(max) - Math.log(min);
  const position = (point) => {
    if (point.value == null) return point.open ? 100 : 0;
    if (!span) return 50;
    return Math.max(0, Math.min(100, ((Math.log(point.value) - Math.log(min)) / span) * 100));
  };
  const ticks = points.map((point, index) => {
    const current = point.harness.id === state.harness ? ' is-current' : '';
    const partner = point.harness.id === state.vs ? ' is-partner' : '';
    const open = point.open ? ' is-open' : '';
    const value = metricValueLabel(metric.key, point);
    return `<span class="metric-tick${current}${partner}${open}" role="img" tabindex="0"
      data-ruler-organ="${escapeHtml(organ.id)}" data-tick-harness="${escapeHtml(point.harness.id)}"
      aria-label="${escapeHtml(`${point.harness.name}: ${value}`)}"
      style="--tick-left:${position(point).toFixed(2)}%;--tick-top:${3 + (index % 4) * 6}px;--tick-color:${color(point.harness.color)}">
      <span class="tick-mark" aria-hidden="true"></span><span class="tick-tip">${escapeHtml(point.harness.name)} · ${escapeHtml(value)}</span></span>`;
  }).join('');
  const selected = [state.harness, state.vs].filter(Boolean).map((id) => points.find((point) => point.harness.id === id)).filter(Boolean)
    .map((point) => `<span class="${point.harness.id === state.vs ? 'key-partner' : 'key-current'}"
      style="--key-color:${color(point.harness.color)}">${point.harness.id === state.vs ? 'B' : 'A'} ·
      ${escapeHtml(point.harness.name)} ${escapeHtml(metricValueLabel(metric.key, point))}</span>`).join('');
  return `<div class="metric-ruler" role="group" aria-label="Log-scale ${escapeHtml(metric.label)} ruler">
    <div class="ruler-head"><span class="ruler-title">${escapeHtml(organ.emoji)} ${escapeHtml(organ.name)}
      <small>LOG SCALE · ${escapeHtml(metric.label)}</small></span>
      <span class="ruler-range">${escapeHtml(metricAxisLabel(metric.key, min))} → ${escapeHtml(metricAxisLabel(metric.key, max))}</span></div>
    <div class="ruler-track">${ticks}<div class="ruler-ends" aria-hidden="true"><span>${escapeHtml(metricAxisLabel(metric.key, min))}</span>
      <span>${escapeHtml(metricAxisLabel(metric.key, max))}</span></div></div><div class="ruler-key">${selected}</div></div>`;
}

function organNavMarkup(data, state, cursorId) {
  return (data.organs || []).map((organ) => {
    const ruler = RULER_METRIC[organ.id];
    const rulerHint = ruler
      ? `. Focus reveals a log-scale ${ruler.label} ruler; Tab inspects ${(data.harnesses || []).length} harness ticks.`
      : '';
    return `<div class="organ-entry ${ruler ? 'has-ruler' : ''}">
    <button class="organ-button" type="button" data-organ="${escapeHtml(organ.id)}"
      tabindex="${organ.id === cursorId ? '0' : '-1'}"
      aria-pressed="${String(state.organ === organ.id)}" aria-keyshortcuts="ArrowLeft ArrowRight Enter"
      aria-label="${escapeHtml(`${organ.name} — ${organ.metaphor}${rulerHint}`)}"
      title="${escapeHtml(`${organ.name} — ${organ.metaphor}`)}"><span aria-hidden="true">${escapeHtml(organ.emoji)}</span>
      <span class="organ-name">${escapeHtml(organ.name)}</span></button>${metricRulerMarkup(data, organ, state)}</div>`;
  }).join('');
}

function organRows(data, organ, state) {
  return (data.harnesses || []).map((harness) => {
    const grade = data.grades?.[organ.id]?.[harness.id] || 'ungraded';
    const standout = data.standouts?.[organ.id]?.[harness.id] || '';
    const gradeClass = GRADE_CLASS[grade] || '';
    const current = harness.id === state.harness ? ' is-current' : '';
    const compared = harness.id === state.vs ? ' is-compare' : '';
    const href = `anatomy.html#${organ.anchor2d || ''}`;
    return `<li><a class="harness-row${current}${compared}" data-row-harness="${escapeHtml(harness.id)}" style="--h-color:${color(harness.color)}"
      href="${escapeHtml(href)}" aria-label="${escapeHtml(`${harness.name}: ${grade}. ${standout}`)}">
      <span class="row-lead"><span class="harness-name">${escapeHtml(harness.name)}</span>
      <span class="gb ${gradeClass}">${escapeHtml(grade)}</span></span>
      <span class="standout">${inlineMarkup(standout)} <span aria-hidden="true">→</span></span>
    </a></li>`;
  }).join('');
}

function gradeRow(data, harness, diffs) {
  const cells = (data.organs || []).map((organ) => {
    const grade = data.grades?.[organ.id]?.[harness.id] || 'ungraded';
    const differs = Boolean(diffs?.[organ.id]?.differs);
    return `<td class="${differs ? 'is-diff' : ''}"><button class="grade-cell" type="button"
      data-organ="${escapeHtml(organ.id)}" aria-label="${escapeHtml(`${organ.name}: ${grade}${differs ? ', differs' : ''}`)}"
      title="${escapeHtml(`${organ.name} · ${grade}`)}"><span aria-hidden="true">${escapeHtml(organ.emoji)}</span>
      <span class="grade-dot ${GRADE_CLASS[grade] || ''}" aria-hidden="true"></span></button></td>`;
  }).join('');
  return `<tr><th scope="row" style="--row-color:${color(harness.color)}" title="${escapeHtml(harness.name)}">
    ${escapeHtml(harness.name)}</th>${cells}</tr>`;
}

function activeDivergence(data, state) {
  return (data.divergences || []).find((item) => state?.organ === item.organ && (
    (state.harness === item.a && state.vs === item.b)
    || (state.harness === item.b && state.vs === item.a)
  ));
}

function divergenceCaption(data, item, extraClass = '') {
  if (!item) return '';
  const accent = color(data.byHarness?.[item.a]?.color);
  return `<div class="fault-caption ${extraClass}" style="--caption-color:${accent}">
    <strong>#${escapeHtml(item.n)} · ${escapeHtml(item.title)}</strong>${escapeHtml(item.text)}</div>`;
}

function faultLineMarkup(data, state) {
  const active = activeDivergence(data, state);
  const chips = (data.divergences || []).map((item) => {
    const organ = data.byOrgan?.[item.organ];
    const pressed = active?.n === item.n;
    const accent = color(data.byHarness?.[item.a]?.color);
    const a = data.byHarness?.[item.a]?.name || item.a;
    const b = data.byHarness?.[item.b]?.name || item.b;
    return `<button class="fault-chip" type="button" data-divergence="${escapeHtml(item.n)}"
      style="--chip-color:${accent}" aria-pressed="${String(pressed)}"
      aria-label="Fault line ${escapeHtml(item.n)}: ${escapeHtml(item.title)}. ${escapeHtml(a)} versus ${escapeHtml(b)}">
      <span aria-hidden="true">${escapeHtml(organ?.emoji || '')}</span> #${escapeHtml(item.n)} ${escapeHtml(item.title)}</button>`;
  }).join('');
  return `<section class="fault-section" aria-labelledby="fault-lines-title"><div class="fault-heading" id="fault-lines-title">
    Fault lines <span>five field-defining splits</span></div><div class="fault-chips">${chips}</div>
    ${divergenceCaption(data, active)}</section>`;
}

function compareMarkup(data, state) {
  const primary = data.byHarness?.[state?.harness];
  if (!primary) return '';
  const partner = state.vs && state.vs !== state.harness ? data.byHarness?.[state.vs] : null;
  const diffs = partner ? diffOrgans(data, primary.id, partner.id) : null;
  const choices = (data.harnesses || []).map((harness) => `<button class="vs-choice" type="button"
    data-vs="${escapeHtml(harness.id)}" style="--h-color:${color(harness.color)}"
    aria-pressed="${String(partner?.id === harness.id)}" ${harness.id === primary.id ? 'disabled' : ''}
    aria-label="Compare with ${escapeHtml(harness.name)}">${escapeHtml(harness.name)}</button>`).join('');
  const pair = partner
    ? `<b style="--pair-color:${color(primary.color)}">${escapeHtml(primary.name)}</b>
      <span aria-hidden="true"> ↔ </span><b style="--pair-color:${color(partner.color)}">${escapeHtml(partner.name)}</b>`
    : 'Choose a comparison partner';

  let strip = '';
  if (partner) {
    const labels = (data.organs || []).map((organ) => {
      const result = diffs?.[organ.id];
      return result?.differs && result.label
        ? `<button class="diff-label" type="button" data-organ="${escapeHtml(organ.id)}">${escapeHtml(result.label)}</button>`
        : '';
    }).join('');
    strip = `<div class="grade-strip"><table class="compare-table" aria-label="Organ grades for ${escapeHtml(primary.name)} and ${escapeHtml(partner.name)}">
      <tbody>${gradeRow(data, primary, diffs)}${gradeRow(data, partner, diffs)}</tbody></table>
      <div class="diff-labels" aria-label="Metric differences">${labels}</div></div>`;
  }

  return `<section aria-label="Compare harnesses"><div class="compare-head">
    <button class="compare-toggle" type="button" data-compare-toggle aria-pressed="${String(Boolean(partner))}">
      <span aria-hidden="true">VS</span><span>${partner ? 'Exit compare' : 'Compare'}</span></button>
    <div class="compare-pair">${pair}</div><div class="compare-help">Shift-click pill · hold B</div></div>
    <div class="vs-choices" aria-label="Comparison partner">${choices}</div>${faultLineMarkup(data, state)}${strip}</section>`;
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
    <div class="organ-nav" data-organ-nav role="navigation" aria-label="Organ systems"></div>
    <div class="compare-dock" data-compare></div>
    <div class="panel-sr" data-panel-live aria-live="polite" aria-atomic="true"></div>
    <aside class="organ-drawer" role="dialog" aria-modal="false" aria-labelledby="panel-organ-title" hidden>
      <header class="panel-head">
        <div><div class="panel-kicker">Cross-harness anatomy</div><div data-panel-title></div></div>
        <button class="panel-close" type="button" data-close aria-label="Close organ analysis">×</button>
      </header>
      <div data-panel-body></div>
    </aside>`;

  const organNav = root.querySelector('[data-organ-nav]');
  const compare = root.querySelector('[data-compare]');
  const panelLive = root.querySelector('[data-panel-live]');
  const drawer = root.querySelector('.organ-drawer');
  const title = root.querySelector('[data-panel-title]');
  const body = root.querySelector('[data-panel-body]');
  const organList = document.getElementById('organ-list');
  const organListLabel = organList?.getAttribute('aria-label') ?? null;
  const organListContents = organList ? [...organList.childNodes].map((node) => node.cloneNode(true)) : [];
  const shellLive = document.getElementById('live');
  const shellLiveMode = shellLive?.getAttribute('aria-live') ?? null;
  if (shellLive) { shellLive.setAttribute('aria-live', 'off'); shellLive.textContent = ''; }
  let blinkPair = null;
  let focusReturn = null;
  let pendingPanelFocus = false;
  let liveTimer = 0;
  let pendingIdentity = '';
  let lastHarness = null;
  let lastState = null;
  let organCursor = 0;

  function controlToken(element) {
    const tick = element?.closest?.('.metric-tick');
    if (tick && root.contains(tick)) {
      return { kind: 'metric-tick', organ: tick.dataset.rulerOrgan, harness: tick.dataset.tickHarness };
    }
    const control = element?.closest?.('button,a');
    if (!control || !root.contains(control)) return element?.focus ? { kind: 'element', element } : null;
    if (control.matches('.organ-button')) return { kind: 'organ-button', value: control.dataset.organ };
    if (control.matches('.grade-cell')) return { kind: 'grade-cell', value: control.dataset.organ };
    if (control.matches('.diff-label')) return { kind: 'diff-label', value: control.dataset.organ };
    if (control.matches('[data-divergence]')) return { kind: 'divergence', value: control.dataset.divergence };
    if (control.matches('[data-vs]')) return { kind: 'vs', value: control.dataset.vs };
    if (control.matches('[data-row-harness]')) return { kind: 'row', value: control.dataset.rowHarness };
    if (control.matches('[data-compare-toggle]')) return { kind: 'compare-toggle' };
    if (control.matches('[data-panel-md-link]')) return { kind: 'md-link' };
    if (control.matches('[data-close]')) return { kind: 'close' };
    return { kind: 'element', element: control };
  }

  function matchingControl(selector, datasetKey, value) {
    return [...root.querySelectorAll(selector)].find((element) => element.dataset[datasetKey] === value);
  }

  function controlForToken(token) {
    if (!token) return null;
    if (token.kind === 'element') return token.element;
    if (token.kind === 'organ-button') return matchingControl('.organ-button', 'organ', token.value);
    if (token.kind === 'grade-cell') return matchingControl('.grade-cell', 'organ', token.value);
    if (token.kind === 'diff-label') return matchingControl('.diff-label', 'organ', token.value);
    if (token.kind === 'divergence') return matchingControl('[data-divergence]', 'divergence', token.value);
    if (token.kind === 'vs') return matchingControl('[data-vs]', 'vs', token.value);
    if (token.kind === 'row') return matchingControl('[data-row-harness]', 'rowHarness', token.value);
    if (token.kind === 'metric-tick') {
      return [...root.querySelectorAll('.metric-tick')].find((tick) => (
        tick.dataset.rulerOrgan === token.organ && tick.dataset.tickHarness === token.harness
      ));
    }
    if (token.kind === 'compare-toggle') return root.querySelector('[data-compare-toggle]');
    if (token.kind === 'md-link') return root.querySelector('[data-panel-md-link]');
    if (token.kind === 'close') return root.querySelector('[data-close]');
    return null;
  }

  function focusToken(token, preventScroll = true) {
    if (token?.kind === 'metric-tick') {
      matchingControl('.organ-button', 'organ', token.organ)?.focus(
        preventScroll ? { preventScroll: true } : undefined,
      );
    }
    const control = controlForToken(token);
    if (!control?.isConnected || control.closest?.('[hidden]')) return false;
    control.focus(preventScroll ? { preventScroll: true } : undefined);
    return document.activeElement === control;
  }

  function rememberReturn(element) {
    if (!focusReturn) focusReturn = controlToken(element);
  }

  function announceHarness(harness) {
    pendingIdentity = harness ? `${harness.name}. ${harness.identity}` : '';
    if (liveTimer) return;
    liveTimer = window.setTimeout(() => {
      liveTimer = 0;
      panelLive.textContent = '';
      const message = pendingIdentity;
      queueMicrotask(() => { panelLive.textContent = message; });
    }, 220);
  }

  function updateAccessibleOrganList(harness) {
    if (!organList || !harness) return;
    const fragment = document.createDocumentFragment();
    for (const organ of data.organs || []) {
      const grade = data.grades?.[organ.id]?.[harness.id] || 'ungraded';
      const standout = plainText(data.standouts?.[organ.id]?.[harness.id]);
      const item = document.createElement('li');
      item.textContent = `${organ.name}: ${organ.metaphor}. In ${harness.name}: ${grade}.`
        + (standout ? ` Standout: ${standout}` : '');
      fragment.appendChild(item);
    }
    organList.replaceChildren(fragment);
    organList.setAttribute('aria-label', `${(data.organs || []).length} coding-agent organ systems for ${harness.name}. `
      + 'Use Left and Right Arrow to explore; press Enter for cross-harness analysis.');
  }

  function openOrgan(organ, trigger) {
    if (!data.byOrgan?.[organ]) return;
    if (!api.getState()?.organ) rememberReturn(trigger);
    pendingPanelFocus = true;
    api.dispatch({ organ });
  }

  function close() {
    const target = focusReturn;
    focusReturn = null;
    pendingPanelFocus = false;
    if (api.getState()?.organ) api.dispatch({ organ: null });
    if (target) queueMicrotask(() => focusToken(target));
  }

  function onClick(event) {
    const target = event.target.closest('button,a');
    if (!target) return;
    if (target.matches('[data-close]')) { close(); return; }
    if (target.matches('[data-compare-toggle]')) {
      const state = api.getState();
      if (state.vs) api.dispatch({ vs: null });
      else {
        const list = data.harnesses || [];
        const at = list.findIndex((harness) => harness.id === state.harness);
        const partner = list.length > 1 ? list[(Math.max(0, at) + 1) % list.length] : null;
        if (partner && partner.id !== state.harness) api.dispatch({ vs: partner.id });
      }
      return;
    }
    if (target.matches('[data-vs]')) {
      const state = api.getState();
      const partner = target.dataset.vs;
      if (data.byHarness?.[partner] && partner !== state.harness) {
        api.dispatch({ vs: state.vs === partner ? null : partner });
      }
      return;
    }
    if (target.matches('[data-divergence]')) {
      const item = (data.divergences || []).find((entry) => String(entry.n) === target.dataset.divergence);
      if (item) {
        if (!api.getState()?.organ) rememberReturn(target);
        pendingPanelFocus = true;
        api.dispatch({ harness: item.a, vs: item.b, organ: item.organ });
      }
      return;
    }
    if (target.matches('[data-organ]')) {
      openOrgan(target.dataset.organ, target);
    }
  }

  function onShellPillClick(event) {
    if (!event.shiftKey) return;
    const pill = event.target.closest?.('.pill[data-h]');
    const partner = pill?.dataset.h;
    if (!partner || !data.byHarness?.[partner]) return;
    event.preventDefault();
    event.stopPropagation();
    const state = api.getState();
    api.dispatch({ vs: partner === state.harness || partner === state.vs ? null : partner });
  }

  function focusOrganAt(index) {
    const organs = data.organs || [];
    if (!organs.length) return;
    organCursor = (index + organs.length) % organs.length;
    const id = organs[organCursor].id;
    for (const button of organNav.querySelectorAll('.organ-button')) {
      button.tabIndex = button.dataset.organ === id ? 0 : -1;
    }
    matchingControl('.organ-button', 'organ', id)?.focus();
  }

  function cycleOrgan(delta) {
    const focusedButton = document.activeElement?.closest?.('.organ-button');
    const focusedTick = document.activeElement?.closest?.('.metric-tick');
    const focusedOrgan = focusedButton && organNav.contains(focusedButton)
      ? focusedButton.dataset.organ : focusedTick?.dataset.rulerOrgan;
    if (focusedOrgan) {
      const at = (data.organs || []).findIndex((organ) => organ.id === focusedOrgan);
      if (at >= 0) organCursor = at;
    }
    focusOrganAt(organCursor + delta);
  }

  function editableTarget(target) {
    return target?.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target?.tagName || '');
  }

  function restoreBlink() {
    if (!blinkPair) return;
    const pair = blinkPair;
    blinkPair = null;
    api.dispatch(pair, { animate: false, url: 'none' });
  }

  function onKeydown(event) {
    if (event.key === 'Escape' && api.getState()?.organ) {
      event.preventDefault();
      close();
      return;
    }
    const modified = event.altKey || event.ctrlKey || event.metaKey;
    if (!modified && !editableTarget(event.target) && !api.getState()?.tour
      && (event.key === 'ArrowLeft' || event.key === 'ArrowRight')) {
      event.preventDefault();
      cycleOrgan(event.key === 'ArrowRight' ? 1 : -1);
      return;
    }
    if (!modified && event.key === 'Enter' && !editableTarget(event.target)) {
      const organButton = document.activeElement?.closest?.('.organ-button');
      if (organButton && organNav.contains(organButton)) {
        event.preventDefault();
        openOrgan(organButton.dataset.organ, organButton);
        return;
      }
    }
    if (!modified && event.key.toLowerCase() === 'b' && !event.repeat && !blinkPair && !editableTarget(event.target)) {
      const state = api.getState();
      if (!state.vs || state.vs === state.harness || !data.byHarness?.[state.vs]) return;
      event.preventDefault();
      blinkPair = { harness: state.harness, vs: state.vs };
      api.dispatch({ harness: state.vs, vs: state.harness }, { animate: false, url: 'none' });
    }
  }

  function onKeyup(event) {
    if (event.key.toLowerCase() === 'b') restoreBlink();
  }

  function onVisibilityChange() {
    if (document.hidden) restoreBlink();
  }

  function update(state) {
    const activeToken = root.contains(document.activeElement) ? controlToken(document.activeElement) : null;
    const previousOrgan = lastState?.organ || null;
    if (state?.organ && state.organ !== previousOrgan) {
      const at = (data.organs || []).findIndex((organ) => organ.id === state.organ);
      if (at >= 0) organCursor = at;
    }
    if (organCursor >= (data.organs || []).length) organCursor = 0;
    const cursorId = data.organs?.[organCursor]?.id;
    if (state?.harness !== lastHarness) {
      lastHarness = state?.harness || null;
      const harness = data.byHarness?.[lastHarness];
      announceHarness(harness);
      updateAccessibleOrganList(harness);
    }

    organNav.innerHTML = organNavMarkup(data, state, cursorId);
    compare.innerHTML = compareMarkup(data, state);
    const organ = state?.organ && data.byOrgan?.[state.organ];
    root.classList.toggle('has-organ', Boolean(organ));
    if (!organ) {
      drawer.hidden = true;
      lastState = { organ: null, harness: state?.harness || null };
      if (previousOrgan && focusReturn) {
        const target = focusReturn;
        focusReturn = null;
        queueMicrotask(() => focusToken(target));
      } else if (!previousOrgan && activeToken) {
        focusToken(activeToken);
      }
      return;
    }

    drawer.hidden = false;
    title.innerHTML = `<a class="organ-title" id="panel-organ-title" data-panel-md-link
      href="${escapeHtml(`ANATOMY.md${organ.anchorMd || ''}`)}">
      <span aria-hidden="true">${escapeHtml(organ.emoji)}</span> ${escapeHtml(organ.name)}
      <span aria-hidden="true">↗</span></a>
      <span class="organ-metaphor">${escapeHtml(organ.metaphor)}</span>`;
    body.innerHTML = `<section class="analysis-card" aria-labelledby="analysis-label">
      ${divergenceCaption(data, activeDivergence(data, state), 'drawer-fault')}
      <span class="analysis-label" id="analysis-label">The so what · cross-harness analysis</span>
      <p class="analysis-copy">${analysisMarkup(organ.analysis)}</p></section>
      <div class="rows-label">Every harness · grade and standout adaptation</div>
      <ul class="harness-rows">${organRows(data, organ, state)}</ul>`;
    lastState = { organ: organ.id, harness: state?.harness || null };
    if (pendingPanelFocus) {
      pendingPanelFocus = false;
      root.querySelector('[data-close]')?.focus({ preventScroll: true });
    } else if (activeToken) {
      focusToken(activeToken);
    }
  }

  root.addEventListener('click', onClick);
  document.addEventListener('click', onShellPillClick, true);
  document.addEventListener('keydown', onKeydown);
  document.addEventListener('keyup', onKeyup);
  document.addEventListener('visibilitychange', onVisibilityChange);
  window.addEventListener('blur', restoreBlink);

  return {
    update,
    destroy() {
      if (blinkPair) restoreBlink();
      root.removeEventListener('click', onClick);
      document.removeEventListener('click', onShellPillClick, true);
      document.removeEventListener('keydown', onKeydown);
      document.removeEventListener('keyup', onKeyup);
      document.removeEventListener('visibilitychange', onVisibilityChange);
      window.removeEventListener('blur', restoreBlink);
      if (liveTimer) window.clearTimeout(liveTimer);
      if (shellLive) {
        if (shellLiveMode == null) shellLive.removeAttribute('aria-live');
        else shellLive.setAttribute('aria-live', shellLiveMode);
      }
      if (organList) {
        organList.replaceChildren(...organListContents.map((node) => node.cloneNode(true)));
        if (organListLabel == null) organList.removeAttribute('aria-label');
        else organList.setAttribute('aria-label', organListLabel);
      }
      root.classList.remove('panel-root', 'has-organ');
      root.innerHTML = '';
      blinkPair = null;
      focusReturn = null;
      lastState = null;
    },
  };
}
