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
#panel .metric-ruler{position:absolute;left:0;bottom:calc(100% + 8px);width:360px;padding:.78rem .82rem;border:1px solid rgba(138,138,165,.3);
  border-radius:13px;background:linear-gradient(145deg,rgba(24,24,35,.985),rgba(12,12,19,.985));box-shadow:0 18px 52px rgba(0,0,0,.48),0 1px 0 rgba(255,255,255,.035) inset;
  opacity:0;visibility:hidden;transform:translateY(5px);transition:opacity .16s ease,transform .16s ease;pointer-events:none}
#panel .has-ruler:hover .metric-ruler,#panel .has-ruler:focus-within .metric-ruler{opacity:1;visibility:visible;transform:none;pointer-events:auto}
#panel .ruler-head{display:flex;align-items:baseline;justify-content:space-between;gap:.7rem;margin-bottom:.52rem}
#panel .ruler-title{color:var(--text);font-size:.69rem;font-weight:650}
#panel .ruler-title small{margin-left:.32rem;color:var(--dim);font:400 .48rem 'DM Mono',monospace;letter-spacing:.1em}
#panel .ruler-range{color:var(--muted);font:500 .54rem 'DM Mono',monospace;white-space:nowrap}
#panel .ruler-track{position:relative;height:48px;margin:0 .45rem 1rem}
#panel .ruler-track::before{content:'';position:absolute;left:0;right:0;top:22px;height:1px;background:linear-gradient(90deg,rgba(138,138,165,.28),rgba(232,232,240,.7))}
#panel .metric-tick{position:absolute;left:var(--tick-left);top:var(--tick-top);display:grid;width:24px;height:28px;place-items:center;border-radius:7px;
  transform:translateX(-50%);color:var(--tick-color);cursor:help}
#panel .tick-mark{position:relative;display:block;width:6px;height:11px;border:1px solid currentColor;border-radius:4px;background:var(--surface)}
#panel .metric-tick.is-current{z-index:2;background:color-mix(in srgb,var(--tick-color) 8%,transparent)}
#panel .metric-tick.is-current .tick-mark{width:9px;height:15px;background:currentColor;box-shadow:0 0 10px currentColor}
#panel .metric-tick.is-partner{z-index:1}#panel .metric-tick.is-partner .tick-mark{box-shadow:0 0 0 2px var(--surface),0 0 0 3px currentColor}
#panel .metric-tick.is-open .tick-mark::after{content:'↗';position:absolute;left:5px;top:-10px;display:grid;width:13px;height:13px;place-items:center;
  border:1px solid currentColor;border-radius:50%;background:var(--surface);color:currentColor;font:600 .48rem/1 'DM Mono',monospace}
#panel .metric-tick:focus-visible{outline:none}
#panel .metric-tick:focus-visible{box-shadow:0 0 0 2px var(--text)}
#panel .tick-tip{position:absolute;left:50%;bottom:calc(100% + 5px);z-index:3;padding:.25rem .38rem;border:1px solid var(--border);
  border-radius:6px;background:var(--bg);box-shadow:0 8px 22px rgba(0,0,0,.42);color:var(--text);font:500 .51rem 'DM Mono',monospace;white-space:nowrap;
  opacity:0;transform:translateX(-50%);pointer-events:none}
#panel .metric-tick.is-edge-start .tick-tip{left:0;transform:none}#panel .metric-tick.is-edge-end .tick-tip{right:0;left:auto;transform:none}
#panel .metric-tick:hover .tick-tip,#panel .metric-tick:focus-visible .tick-tip{opacity:1}
#panel .ruler-ends{position:absolute;left:0;right:0;top:36px;display:flex;justify-content:space-between;color:var(--dim);
  font:400 .48rem 'DM Mono',monospace}
#panel .ruler-foot{display:flex;align-items:flex-start;justify-content:space-between;gap:.55rem}
#panel .ruler-key{display:flex;flex-wrap:wrap;gap:.32rem;color:var(--muted);font:500 .49rem 'DM Mono',monospace}
#panel .ruler-key span{padding:.22rem .34rem;border-radius:5px;background:var(--surface2);color:var(--key-color,var(--muted))}
#panel .ruler-key .key-partner{border:1px solid var(--key-color)}
#panel .ruler-open-note{display:flex;align-items:center;gap:.28rem;color:var(--dim);font:400 .46rem 'DM Mono',monospace;text-align:right}
#panel .ruler-open-note>span:first-child{display:grid;width:15px;height:15px;flex:0 0 auto;place-items:center;border:1px solid var(--muted);border-radius:50%;color:var(--text)}
#panel .ruler-open-note strong{color:var(--text);font-weight:600}#panel .ruler-open-note>span:last-child{max-width:14ch}
#panel .compare-dock{position:absolute;z-index:6;top:1rem;right:1rem;width:min(660px,calc(100vw - 2rem));
  max-height:calc(100dvh - 5.5rem);overflow:auto;padding:.85rem;border:1px solid rgba(138,138,165,.26);border-radius:16px;
  background:linear-gradient(145deg,rgba(24,24,35,.96),rgba(14,14,22,.92));box-shadow:0 22px 70px rgba(0,0,0,.36),0 1px 0 rgba(255,255,255,.04) inset;
  backdrop-filter:blur(22px) saturate(1.15);pointer-events:auto;scrollbar-width:thin;transition:right .2s ease,width .2s ease,opacity .16s ease,visibility .16s ease}
#panel.has-organ .compare-dock{opacity:0;visibility:hidden;pointer-events:none}
#panel .compare-head{display:flex;align-items:center;justify-content:space-between;gap:.8rem;min-width:0}
#panel .compare-heading{display:flex;align-items:center;gap:.7rem;min-width:0}
#panel .vs-mark{display:grid;width:34px;height:34px;flex:0 0 auto;place-items:center;border:1px solid rgba(110,231,183,.38);
  border-radius:10px;background:rgba(110,231,183,.08);color:#6ee7b7;font:700 .62rem 'DM Mono',monospace;letter-spacing:.06em}
#panel .compare-eyebrow{display:block;color:var(--dim);font:500 .49rem 'DM Mono',monospace;letter-spacing:.13em;text-transform:uppercase}
#panel .compare-pair{min-width:0;margin-top:.13rem;overflow:hidden;color:var(--text);font:600 .76rem 'Outfit',sans-serif;text-overflow:ellipsis;white-space:nowrap}
#panel .compare-pair b{color:var(--pair-color,var(--text));font-weight:700}#panel .pair-arrow{margin:0 .28rem;color:var(--dim)}
#panel .compare-toggle{display:inline-flex;min-height:36px;align-items:center;gap:.38rem;padding:.4rem .65rem;border:1px solid var(--border);
  border-radius:10px;background:rgba(255,255,255,.035);color:var(--muted);font:600 .62rem 'Outfit',sans-serif;cursor:pointer;white-space:nowrap}
#panel .compare-toggle:hover{border-color:var(--muted);color:var(--text);background:rgba(255,255,255,.06)}
#panel .compare-toggle[aria-pressed="true"]{border-color:rgba(110,231,183,.38);color:var(--text)}
#panel .compare-intro{max-width:56ch;margin:.72rem 0 .25rem;color:#9d9dae;font-size:.68rem;line-height:1.5}
#panel .diff-overview{margin-top:.82rem;padding-top:.78rem;border-top:1px solid rgba(138,138,165,.2)}
#panel .diff-heading{display:flex;align-items:flex-end;justify-content:space-between;gap:1rem;margin-bottom:.58rem}
#panel .diff-heading h2{margin:.15rem 0 0;color:var(--text);font:400 1.08rem/1.1 'Instrument Serif',serif;letter-spacing:.005em}
#panel .blink-hint{flex:0 0 auto;color:var(--dim);font:400 .5rem 'DM Mono',monospace;white-space:nowrap}
#panel .blink-hint kbd{display:inline-grid;min-width:20px;height:20px;margin-right:.2rem;place-items:center;border:1px solid var(--border);
  border-bottom-color:#5c5c70;border-radius:5px;background:var(--surface2);color:var(--text);font:600 .52rem 'DM Mono',monospace}
#panel .diff-stories{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.4rem}
#panel .diff-story{display:grid;grid-template-columns:auto minmax(0,1fr) auto auto;align-items:center;gap:.52rem;min-height:64px;padding:.52rem .58rem;
  border:1px solid rgba(138,138,165,.23);border-radius:10px;background:rgba(255,255,255,.025);color:var(--text);text-align:left;cursor:pointer}
#panel .diff-story:hover{border-color:rgba(232,232,240,.4);background:rgba(255,255,255,.055);transform:translateY(-1px)}
#panel .diff-story-icon{display:grid;width:28px;height:28px;place-items:center;border-radius:8px;background:var(--surface2);font-size:.82rem}
#panel .diff-story-copy{display:block;min-width:0}#panel .diff-story-copy strong{display:-webkit-box;overflow:hidden;font:600 .6rem/1.35 'DM Mono',monospace;-webkit-box-orient:vertical;-webkit-line-clamp:2}
#panel .diff-story-copy small{display:block;margin-top:.22rem;overflow:hidden;color:var(--dim);font:400 .48rem 'Outfit',sans-serif;text-overflow:ellipsis;white-space:nowrap}
#panel .diff-story-copy small span{color:var(--story-color,var(--muted))}
#panel .diff-magnitude{padding:.2rem .35rem;border-radius:5px;background:rgba(255,255,255,.045);color:var(--muted);font:500 .46rem 'DM Mono',monospace;white-space:nowrap}
#panel .diff-arrow{color:var(--dim);font-size:.65rem}#panel .diff-empty{padding:.8rem;border:1px solid var(--border);border-radius:10px;color:var(--muted);font-size:.64rem;line-height:1.45}
#panel .diff-empty strong{display:block;color:var(--text)}
#panel .compare-disclosure{margin-top:.55rem;border-top:1px solid rgba(138,138,165,.18)}
#panel .disclosure-summary{display:grid;grid-template-columns:auto 1fr auto;min-height:38px;align-items:center;gap:.45rem;padding:.4rem .12rem;
  color:var(--text);font:600 .61rem 'Outfit',sans-serif;list-style:none;cursor:pointer}
#panel .disclosure-summary::-webkit-details-marker{display:none}#panel .disclosure-summary::marker{content:''}
#panel .disclosure-summary small{color:var(--dim);font:400 .49rem 'DM Mono',monospace}
#panel .summary-arrow{justify-self:end;color:var(--dim);font-size:.78rem;transition:transform .18s ease}
#panel details[open]>.disclosure-summary .summary-arrow{transform:rotate(180deg)}
#panel .disclosure-summary:hover{color:#fff}#panel .disclosure-summary:hover .summary-arrow{color:var(--text)}
#panel .disclosure-body{padding:.16rem .08rem .32rem}
#panel .vs-choices{display:flex;gap:.36rem;overflow-x:auto;padding:3px 2px 5px;scrollbar-width:thin}
#panel .vs-choice{flex:0 0 auto;min-height:34px;padding:.3rem .58rem;border:1px solid color-mix(in srgb,var(--h-color,var(--border)) 72%,var(--border));border-radius:18px;
  background:transparent;color:var(--h-color,var(--muted));font:600 .57rem 'Outfit',sans-serif;cursor:pointer}
#panel .vs-choice:hover{background:color-mix(in srgb,var(--h-color) 9%,transparent)}
#panel .vs-choice[aria-pressed="true"]{background:color-mix(in srgb,var(--h-color) 16%,transparent);box-shadow:0 0 0 1px var(--h-color) inset}
#panel .vs-choice:disabled{opacity:.25;cursor:not-allowed}#panel .picker-help{margin:.25rem .1rem 0;color:var(--dim);font:400 .48rem 'DM Mono',monospace}
#panel .grade-strip{padding:.12rem 0 .3rem;overflow-x:auto}
#panel .compare-table{width:100%;min-width:570px;border-collapse:separate;border-spacing:2px;font:400 .55rem 'DM Mono',monospace}
#panel .compare-table th{width:78px;max-width:78px;padding:0 .4rem 0 0;text-align:right;overflow:hidden;color:var(--row-color,var(--muted));
  font:600 .56rem 'Outfit',sans-serif;text-overflow:ellipsis;white-space:nowrap}
#panel .compare-table td{position:relative;height:30px;padding:0;text-align:center;border-radius:5px}
#panel .grade-cell{display:inline-flex;width:100%;height:29px;align-items:center;justify-content:center;gap:3px;padding:0 2px;border:0;border-radius:5px;
  background:transparent;color:var(--muted);font-size:.72rem;cursor:pointer}#panel .grade-cell:hover{background:var(--surface2)}
#panel .grade-dot{width:6px;height:6px;flex:0 0 auto;border:0!important;border-radius:50%;padding:0!important;min-width:0!important}
#panel .grade-dot.g-exc{background:#6ee7b7}#panel .grade-dot.g-dev{background:#38bdf8}
#panel .grade-dot.g-bas{background:#7a7a9a}#panel .grade-dot.g-ves{background:#55556a;outline:1px dashed #8a8aa5}
#panel .compare-table td:not(.is-diff){opacity:.58}#panel .compare-table td.is-diff{background:rgba(232,232,240,.06)}
#panel .compare-table td.is-diff::before,#panel .compare-table td.is-diff::after{position:absolute;top:4px;color:var(--text);font-size:.86rem;line-height:20px}
#panel .compare-table td.is-diff::before{content:'[';left:-1px}#panel .compare-table td.is-diff::after{content:']';right:-1px}
#panel .fault-section{margin-top:.55rem}#panel .fault-chips{display:flex;flex-wrap:wrap;gap:.38rem;padding:2px}
#panel .fault-chip{flex:0 0 auto;min-height:34px;padding:.34rem .55rem;border:1px solid color-mix(in srgb,var(--chip-color,var(--border)) 72%,var(--border));border-radius:18px;
  background:transparent;color:var(--muted);font:500 .55rem 'Outfit',sans-serif;cursor:pointer;white-space:nowrap}
#panel .fault-chip:hover{color:var(--text);background:rgba(255,255,255,.035)}
#panel .fault-chip[aria-pressed="true"]{color:var(--text);background:color-mix(in srgb,var(--chip-color) 15%,transparent);box-shadow:0 0 0 1px var(--chip-color) inset}
#panel .fault-caption{margin-top:.48rem;padding:.62rem .7rem;border-left:2px solid var(--caption-color,var(--accent,#6ee7b7));border-radius:0 8px 8px 0;
  background:rgba(26,26,38,.76);color:#aaaabd;font-size:.64rem;line-height:1.5}#panel .fault-caption strong{display:block;margin-bottom:.18rem;color:var(--text);font-size:.65rem}
#panel .drawer-fault{display:none;margin:1rem 0 0}
#panel .drawer-scrim{display:none}
#panel .organ-drawer{position:absolute;z-index:8;inset:0 0 0 auto;width:min(470px,94vw);overflow:auto;
  padding:1.15rem 1.15rem 3.5rem;background:linear-gradient(160deg,rgba(22,22,32,.985),rgba(13,13,20,.985));border-left:1px solid rgba(138,138,165,.28);
  box-shadow:-28px 0 90px rgba(0,0,0,.44),-1px 0 0 rgba(255,255,255,.025);pointer-events:auto;scrollbar-width:thin}
#panel .organ-drawer[hidden]{display:none!important}
#panel .panel-head{position:sticky;z-index:2;top:-1.15rem;display:grid;grid-template-columns:1fr auto;gap:1rem;
  margin:-1.15rem -1.15rem 1.05rem;padding:1.15rem;background:rgba(18,18,27,.94);border-bottom:1px solid rgba(138,138,165,.2);backdrop-filter:blur(22px) saturate(1.1)}
#panel .panel-kicker{margin-bottom:.35rem;color:var(--accent,#6ee7b7);font:500 .52rem 'DM Mono',monospace;letter-spacing:.15em;text-transform:uppercase}
#panel .organ-title{display:inline-flex;gap:.4rem;align-items:baseline;color:var(--text);text-decoration:none;
  font-family:'Instrument Serif',serif;font-size:1.65rem;line-height:1.05}
#panel .organ-title:hover{text-decoration:underline;text-decoration-color:var(--accent,#6ee7b7);text-underline-offset:4px}
#panel .organ-metaphor{display:block;max-width:42ch;margin-top:.3rem;color:var(--muted);font-size:.72rem;line-height:1.35}
#panel .panel-close{display:grid;width:38px;height:38px;place-items:center;border:1px solid var(--border);border-radius:12px;background:rgba(255,255,255,.035);
  color:var(--muted);font:1rem/1 'Outfit',sans-serif;cursor:pointer}
#panel .panel-close:hover{color:var(--text);border-color:var(--muted)}
#panel .analysis-card{position:relative;padding:1.15rem 1.2rem 1.25rem;margin-bottom:1.35rem;border:1px solid rgba(138,138,165,.22);border-radius:14px;
  background:linear-gradient(145deg,rgba(110,231,183,.075),rgba(22,22,32,.2) 55%);box-shadow:0 1px 0 rgba(255,255,255,.025) inset}
#panel .analysis-card::before{content:'';position:absolute;inset:-1px auto -1px -1px;width:2px;border-radius:14px 0 0 14px;background:linear-gradient(var(--accent,#6ee7b7),transparent 82%)}
#panel .analysis-label{display:block;margin-bottom:.72rem;color:var(--muted);font:500 .52rem 'DM Mono',monospace;letter-spacing:.14em;text-transform:uppercase}
#panel .analysis-copy{max-width:48ch;color:#b7b7c8;font-size:.84rem;line-height:1.7}
#panel .analysis-copy strong{display:block;margin-bottom:.58rem;color:var(--text);font:400 1.17rem/1.28 'Instrument Serif',serif;letter-spacing:.006em}
#panel .analysis-copy em{color:#d1d1df}
#panel .rows-heading{display:flex;align-items:flex-end;justify-content:space-between;gap:1rem;margin:0 .1rem .72rem}
#panel .rows-label{display:block;color:var(--text);font:600 .65rem 'Outfit',sans-serif}
#panel .rows-intro{margin:.18rem 0 0;color:var(--dim);font:400 .49rem 'DM Mono',monospace;letter-spacing:.02em}
#panel .rows-count{flex:0 0 auto;color:var(--dim);font:400 .49rem 'DM Mono',monospace}
#panel .harness-rows{list-style:none;display:grid;gap:.52rem}
#panel .harness-row{display:grid;grid-template-columns:minmax(7.8rem,.72fr) minmax(0,1.45fr);gap:.5rem .8rem;min-height:76px;align-items:center;
  padding:.72rem .78rem;border:1px solid rgba(138,138,165,.2);border-left:2px solid var(--h-color,var(--border));border-radius:10px;
  background:rgba(255,255,255,.022);color:var(--text);text-decoration:none;transition:border-color .18s ease,background .18s ease,transform .18s ease}
#panel .harness-row:hover{border-color:color-mix(in srgb,var(--h-color) 65%,var(--border));background:rgba(255,255,255,.045);transform:translateX(-2px)}
#panel .harness-row.is-current{box-shadow:0 0 0 1px var(--h-color) inset}
#panel .harness-row.is-compare{border-right:2px dashed var(--h-color)}
#panel .row-lead{display:flex;flex-direction:column;align-items:flex-start;gap:.35rem;min-width:0}
#panel .harness-line{display:flex;max-width:100%;align-items:center;gap:.38rem}#panel .harness-name{overflow:hidden;color:var(--h-color);font-weight:650;text-overflow:ellipsis;white-space:nowrap}
#panel .row-role{padding:.12rem .27rem;border:1px solid color-mix(in srgb,var(--h-color) 42%,var(--border));border-radius:4px;color:var(--h-color);font:600 .43rem 'DM Mono',monospace;letter-spacing:.04em;text-transform:uppercase}
#panel .standout{color:#aaaabd;font-size:.7rem;line-height:1.5}
#panel .gb{display:inline-block;min-width:70px;padding:.18rem .45rem;border-radius:12px;
  font-family:'DM Mono',monospace;font-size:.56rem;font-weight:600;letter-spacing:.03em;text-align:center;text-transform:uppercase}
#panel .g-exc{background:rgba(110,231,183,.14);color:#6ee7b7;border:1px solid rgba(110,231,183,.35)}
#panel .g-dev{background:rgba(56,189,248,.1);color:#38bdf8;border:1px solid rgba(56,189,248,.25)}
#panel .g-bas{background:rgba(122,122,154,.1);color:#7a7a9a;border:1px solid rgba(122,122,154,.3)}
#panel .g-ves{background:rgba(85,85,106,.12);color:#8a8aa5;border:1px dashed rgba(122,122,154,.4)}
#panel button:focus-visible,#panel a:focus-visible,#panel summary:focus-visible,.pill:focus-visible{outline:2px solid var(--accent,#6ee7b7);outline-offset:3px}
#panel.panel-root.has-organ{z-index:7}
@media(max-width:900px){#panel.has-organ .compare-dock,#panel.has-organ .organ-nav{visibility:hidden}
  #panel .drawer-fault{display:block}}
@media(max-width:540px){
  #panel .compare-dock{top:auto;right:.55rem;bottom:calc(7.15rem + env(safe-area-inset-bottom));width:calc(100vw - 1.1rem);
    max-height:39dvh;padding:.72rem;overflow:auto;border-radius:16px}
  #panel .compare-head{gap:.55rem}#panel .compare-heading{gap:.55rem}#panel .vs-mark{width:34px;height:34px}
  #panel .compare-pair{font-size:.72rem}#panel .compare-toggle{min-width:54px;justify-content:center}
  #panel .diff-overview{margin-top:.68rem;padding-top:.65rem}#panel .diff-heading{align-items:center;margin-bottom:.5rem}
  #panel .diff-heading h2{font-size:1rem}#panel .blink-hint{font-size:.46rem}
  #panel .diff-stories{display:grid;grid-template-columns:none;grid-auto-columns:min(78vw,300px);grid-auto-flow:column;
    gap:.45rem;overflow-x:auto;padding:3px 3px .42rem;scroll-snap-type:x proximity;scrollbar-width:thin}
  #panel .diff-story{grid-template-columns:auto minmax(0,1fr) auto;min-height:70px;padding:.55rem;scroll-snap-align:start}
  #panel .diff-story-copy strong{overflow:visible;font-size:.58rem;line-height:1.38;text-overflow:clip;white-space:normal}
  #panel .diff-story-copy small{font-size:.48rem}#panel .diff-arrow{display:none}#panel .diff-magnitude{font-size:.44rem}
  #panel .disclosure-summary{min-height:44px;padding:.48rem .08rem}#panel .compare-disclosure{margin-top:.38rem}
  #panel .vs-choices{padding-bottom:.4rem}#panel .fault-chips{flex-wrap:nowrap;overflow-x:auto;padding-bottom:.42rem;scrollbar-width:thin}
  #panel .organ-nav{left:.55rem;right:.55rem;bottom:calc(36dvh + 7.75rem + env(safe-area-inset-bottom));
    max-width:calc(100vw - 1.1rem);overflow-x:auto;overflow-y:visible;scrollbar-width:none}
  #panel .metric-ruler{position:fixed;left:.55rem;bottom:calc(36dvh + 10.95rem + env(safe-area-inset-bottom));
    width:calc(100vw - 1.1rem);padding:.78rem;border-radius:14px}
  #panel .ruler-head{align-items:flex-start}#panel .ruler-title{font-size:.68rem}#panel .ruler-title small{display:block;margin:.18rem 0 0}
  #panel .ruler-track{height:54px;margin-inline:.55rem}#panel .ruler-track::before{top:25px}#panel .ruler-ends{top:41px}
  #panel .metric-tick{width:30px;height:32px}#panel .tick-tip{font-size:.55rem}
  #panel .ruler-foot{display:grid;gap:.42rem}#panel .ruler-key span{padding:.28rem .38rem;font-size:.52rem}
  #panel .ruler-open-note{justify-content:flex-start;text-align:left;font-size:.5rem}#panel .ruler-open-note>span:last-child{max-width:none}
  #panel .organ-button{min-width:44px;height:44px;max-width:44px}
  #panel .compare-toggle,#panel .vs-choice,#panel .fault-chip,#panel .diff-label,#panel .grade-cell{min-width:44px;min-height:44px}
  #panel .compare-table{min-width:660px}#panel .compare-table td{width:44px}
  #panel .drawer-scrim{position:absolute;z-index:7;inset:0;display:block;border:0;background:rgba(2,2,7,.6);pointer-events:auto;cursor:default;
    backdrop-filter:blur(3px)}
  #panel:not(.has-organ) .drawer-scrim{display:none}
  #panel .organ-drawer{inset:auto 0 0;width:100%;height:min(78dvh,720px);padding:0 1rem calc(1.5rem + env(safe-area-inset-bottom));
    border:1px solid rgba(138,138,165,.3);border-bottom:0;border-radius:24px 24px 0 0;box-shadow:0 -22px 80px rgba(0,0,0,.58)}
  #panel .panel-head{top:0;margin:0 -1rem 1rem;padding:1.35rem 1rem .9rem;border-radius:24px 24px 0 0}
  #panel .panel-head::before{content:'';position:absolute;top:7px;left:50%;width:42px;height:4px;border-radius:4px;background:#55556a;transform:translateX(-50%)}
  #panel .panel-kicker{font-size:.5rem}#panel .organ-title{font-size:1.48rem}#panel .panel-close{width:44px;height:44px}
  #panel .analysis-card{padding:1rem;margin-bottom:1.1rem}#panel .analysis-copy{font-size:.88rem;line-height:1.66}
  #panel .analysis-copy strong{font-size:1.14rem}#panel .rows-heading{align-items:center}
  #panel .harness-row{grid-template-columns:1fr;min-height:88px;padding:.78rem}
  #panel .row-lead{flex-direction:row;align-items:center;justify-content:space-between;gap:.6rem}
  #panel .harness-line{min-width:0}#panel .standout{font-size:.77rem}
}
@media(prefers-reduced-motion:reduce){#panel .diff-story,#panel .harness-row,#panel .summary-arrow,#panel .organ-button,#panel .organ-name{transition:none}}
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
    const tickPosition = position(point);
    const edge = tickPosition < 12 ? ' is-edge-start' : (tickPosition > 88 ? ' is-edge-end' : '');
    return `<span class="metric-tick${current}${partner}${open}${edge}" role="img" tabindex="0"
      data-ruler-organ="${escapeHtml(organ.id)}" data-tick-harness="${escapeHtml(point.harness.id)}"
      aria-label="${escapeHtml(`${point.harness.name}: ${value}`)}"
      style="--tick-left:${tickPosition.toFixed(2)}%;--tick-top:${3 + (index % 4) * 7}px;--tick-color:${color(point.harness.color)}">
      <span class="tick-mark" aria-hidden="true"></span><span class="tick-tip">${escapeHtml(point.harness.name)} · ${escapeHtml(value)}</span></span>`;
  }).join('');
  const selected = [state.harness, state.vs].filter(Boolean).map((id) => points.find((point) => point.harness.id === id)).filter(Boolean)
    .map((point) => `<span class="${point.harness.id === state.vs ? 'key-partner' : 'key-current'}"
      style="--key-color:${color(point.harness.color)}">${point.harness.id === state.vs ? 'B' : 'A'} ·
      ${escapeHtml(point.harness.name)} ${escapeHtml(metricValueLabel(metric.key, point))}</span>`).join('');
  const openHarnesses = points.filter((point) => point.open).map((point) => point.harness.name);
  const openLegend = openHarnesses.length ? `<div class="ruler-open-note"><span aria-hidden="true">↗</span>
    <strong>Open-ended</strong><span>${escapeHtml(openHarnesses.join(' · '))}</span></div>` : '';
  return `<div class="metric-ruler" role="group" aria-label="Log-scale ${escapeHtml(metric.label)} ruler">
    <div class="ruler-head"><span class="ruler-title">${escapeHtml(organ.emoji)} ${escapeHtml(organ.name)}
      <small>LOG SCALE · ${escapeHtml(metric.label)}</small></span>
      <span class="ruler-range">${escapeHtml(metricAxisLabel(metric.key, min))} → ${escapeHtml(metricAxisLabel(metric.key, max))}</span></div>
    <div class="ruler-track">${ticks}<div class="ruler-ends" aria-hidden="true"><span>${escapeHtml(metricAxisLabel(metric.key, min))}</span>
      <span>${escapeHtml(metricAxisLabel(metric.key, max))}</span></div></div><div class="ruler-foot"><div class="ruler-key">${selected}</div>${openLegend}</div></div>`;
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
    const role = harness.id === state.harness ? 'A · current' : (harness.id === state.vs ? 'B · compare' : '');
    const href = `anatomy.html#${organ.anchor2d || ''}`;
    return `<li><a class="harness-row${current}${compared}" data-row-harness="${escapeHtml(harness.id)}" style="--h-color:${color(harness.color)}"
      href="${escapeHtml(href)}" aria-label="${escapeHtml(`${harness.name}: ${grade}. ${standout}`)}">
      <span class="row-lead"><span class="harness-line"><span class="harness-name">${escapeHtml(harness.name)}</span>
      ${role ? `<span class="row-role">${escapeHtml(role)}</span>` : ''}</span>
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

function faultLineMarkup(data, state, expanded = false) {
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
  const count = (data.divergences || []).length;
  return `<details class="compare-disclosure fault-section" data-disclosure="faults" ${active || expanded ? 'open' : ''}>
    <summary class="disclosure-summary fault-heading" data-disclosure-summary="faults">
      <span>Fault lines</span><small>${escapeHtml(`${count} field-defining splits`)}</small><span class="summary-arrow" aria-hidden="true">⌄</span>
    </summary><div class="disclosure-body"><div class="fault-chips">${chips}</div>
    ${divergenceCaption(data, active)}</div></details>`;
}

function gradeName(value) {
  const grade = String(value || 'ungraded');
  return `${grade.charAt(0).toUpperCase()}${grade.slice(1)}`;
}

function differenceStories(data, primary, partner, diffs) {
  const differing = (data.organs || []).filter((organ) => diffs?.[organ.id]?.differs);
  if (!differing.length) {
    return `<div class="diff-empty"><strong>No decisive organ gaps.</strong>
      Their grades and mapped metrics remain within the shared comparison rule.</div>`;
  }
  const cards = differing.map((organ) => {
    const result = diffs[organ.id];
    const headline = result.label || `${organ.name} · ${gradeName(result.gradeA)} → ${gradeName(result.gradeB)}`;
    const magnitude = result.reason === 'metric' && Number.isFinite(result.ratio)
      ? `${result.ratio >= 10 ? result.ratio.toFixed(0) : result.ratio.toFixed(1)}× metric gap`
      : 'grade gap';
    return `<button class="diff-story diff-label" type="button" data-organ="${escapeHtml(organ.id)}"
      aria-label="${escapeHtml(`${headline}. ${primary.name} is ${result.gradeA}; ${partner.name} is ${result.gradeB}. Open analysis.`)}">
      <span class="diff-story-icon" aria-hidden="true">${escapeHtml(organ.emoji)}</span>
      <span class="diff-story-copy"><strong>${escapeHtml(headline)}</strong><small>
        <span style="--story-color:${color(primary.color)}">${escapeHtml(primary.name)}</span> ${escapeHtml(result.gradeA)}
        <span aria-hidden="true"> · </span><span style="--story-color:${color(partner.color)}">${escapeHtml(partner.name)}</span> ${escapeHtml(result.gradeB)}
      </small></span><span class="diff-magnitude">${escapeHtml(magnitude)}</span><span class="diff-arrow" aria-hidden="true">→</span>
    </button>`;
  }).join('');
  return `<div class="diff-stories" aria-label="Organs that differ">${cards}</div>`;
}

function compareMarkup(data, state, disclosure = {}) {
  const primary = data.byHarness?.[state?.harness];
  if (!primary) return '';
  const partner = state.vs && state.vs !== state.harness ? data.byHarness?.[state.vs] : null;
  const diffs = partner ? diffOrgans(data, primary.id, partner.id) : null;
  const choices = (data.harnesses || []).map((harness) => `<button class="vs-choice" type="button"
    data-vs="${escapeHtml(harness.id)}" style="--h-color:${color(harness.color)}"
    aria-pressed="${String(partner?.id === harness.id)}" ${harness.id === primary.id ? 'disabled' : ''}
    aria-label="Compare with ${escapeHtml(harness.name)}">${escapeHtml(harness.name)}</button>`).join('');
  const pair = partner ? `<b style="--pair-color:${color(primary.color)}">${escapeHtml(primary.name)}</b>
    <span class="pair-arrow" aria-hidden="true">↔</span><b style="--pair-color:${color(partner.color)}">${escapeHtml(partner.name)}</b>` : '';

  let comparison = '';
  if (partner) {
    const differenceCount = (data.organs || []).filter((organ) => diffs?.[organ.id]?.differs).length;
    comparison = `<section class="diff-overview" aria-labelledby="diff-overview-title">
      <div class="diff-heading"><div><span class="compare-eyebrow">Outlined on the body</span>
        <h2 id="diff-overview-title">${escapeHtml(`${differenceCount} organ${differenceCount === 1 ? '' : 's'} separate these bodies`)}</h2></div>
        <span class="blink-hint"><kbd>B</kbd> hold to blink</span></div>
      ${differenceStories(data, primary, partner, diffs)}</section>
      <details class="compare-disclosure grade-details" data-disclosure="grades" ${disclosure.grades ? 'open' : ''}>
        <summary class="disclosure-summary" data-disclosure-summary="grades"><span>All organ grades</span>
          <small>${escapeHtml(`${(data.organs || []).length} systems · ${differenceCount} bracketed`)}</small>
          <span class="summary-arrow" aria-hidden="true">⌄</span></summary>
        <div class="disclosure-body grade-strip"><table class="compare-table" aria-label="Organ grades for ${escapeHtml(primary.name)} and ${escapeHtml(partner.name)}">
          <tbody>${gradeRow(data, primary, diffs)}${gradeRow(data, partner, diffs)}</tbody></table></div>
      </details>`;
  }

  const partnerOpen = !partner || disclosure.partner;
  return `<section class="compare-shell" aria-label="Compare harnesses"><header class="compare-head">
    <div class="compare-heading"><span class="vs-mark" aria-hidden="true">VS</span><div>
      <span class="compare-eyebrow">Compare bodies</span><div class="compare-pair">${partner ? pair : 'Find the differences that change how an agent works'}</div>
    </div></div>
    <button class="compare-toggle" type="button" data-compare-toggle aria-pressed="${String(Boolean(partner))}">
      <span aria-hidden="true">${partner ? '×' : '+'}</span><span>${partner ? 'Exit' : 'Quick compare'}</span></button></header>
    ${partner ? comparison : `<p class="compare-intro">Put any two harnesses side by side. Only decisive grade or mapped-metric gaps are outlined in 3D.</p>`}
    <details class="compare-disclosure partner-picker" data-disclosure="partner" ${partnerOpen ? 'open' : ''}>
      <summary class="disclosure-summary" data-disclosure-summary="partner"><span>${partner ? 'Change comparison' : 'Choose a second harness'}</span>
        <small>${escapeHtml(`${Math.max(0, (data.harnesses || []).length - 1)} available`)}</small><span class="summary-arrow" aria-hidden="true">⌄</span></summary>
      <div class="disclosure-body"><div class="vs-choices" aria-label="Comparison partner">${choices}</div>
        <p class="picker-help">Tip: Shift-click any harness pill for a faster switch.</p></div></details>
    ${faultLineMarkup(data, state, disclosure.faults)}</section>`;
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
    <button class="drawer-scrim" type="button" tabindex="-1" data-sheet-dismiss aria-label="Close organ analysis"></button>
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
    const control = element?.closest?.('button,a,summary');
    if (!control || !root.contains(control)) return element?.focus ? { kind: 'element', element } : null;
    if (control.matches('.organ-button')) return { kind: 'organ-button', value: control.dataset.organ };
    if (control.matches('.grade-cell')) return { kind: 'grade-cell', value: control.dataset.organ };
    if (control.matches('.diff-label')) return { kind: 'diff-label', value: control.dataset.organ };
    if (control.matches('[data-divergence]')) return { kind: 'divergence', value: control.dataset.divergence };
    if (control.matches('[data-vs]')) return { kind: 'vs', value: control.dataset.vs };
    if (control.matches('[data-row-harness]')) return { kind: 'row', value: control.dataset.rowHarness };
    if (control.matches('[data-disclosure-summary]')) {
      return { kind: 'disclosure', value: control.dataset.disclosureSummary };
    }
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
    if (token.kind === 'disclosure') {
      return matchingControl('[data-disclosure-summary]', 'disclosureSummary', token.value);
    }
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
    if (target.matches('[data-close],[data-sheet-dismiss]')) { close(); return; }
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
        const picker = target.closest('[data-disclosure="partner"]');
        picker?.querySelector('[data-disclosure-summary="partner"]')?.focus({ preventScroll: true });
        picker?.removeAttribute('open');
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
    const disclosure = Object.fromEntries([...compare.querySelectorAll('[data-disclosure]')]
      .map((details) => [details.dataset.disclosure, details.open]));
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
    compare.innerHTML = compareMarkup(data, state, disclosure);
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
      <span class="analysis-label" id="analysis-label">The so what · cross-harness analysis</span>
      <p class="analysis-copy">${analysisMarkup(organ.analysis)}</p>
      ${divergenceCaption(data, activeDivergence(data, state), 'drawer-fault')}</section>
      <div class="rows-heading"><div><span class="rows-label">Adaptations across the field</span>
        <p class="rows-intro">Grade first · standout evidence second</p></div>
        <span class="rows-count">${escapeHtml(`${(data.harnesses || []).length} harnesses`)}</span></div>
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
