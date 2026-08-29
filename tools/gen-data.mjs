#!/usr/bin/env node
/**
 * gen-data.mjs — the ONLY writer of js/data.js.
 *
 * THE PIPELINE. `node tools/gen-data.mjs` reads two inputs and writes one output:
 * ANATOMY.md (the source of truth: §1 identities, §2 grade matrix, §3 organ tables +
 * Analysis paragraphs, §4 Key Metrics, §5 divergences, §6 provenance) is PARSED, and
 * tools/curated.json (bodyplan + turn — editorial readings a parser cannot make) is
 * merged in VERBATIM. The result is js/data.js, an ESM module exporting `DATA`.
 * Everything the 3D page shows is therefore either parsed — and so drift-visible via
 * `node tools/verify-data.mjs`, which re-parses ANATOMY.md and deep-diffs the parsed
 * portion of js/data.js — or explicitly hand-curated and quarantined from that diff.
 * NEVER hand-edit js/data.js: change ANATOMY.md or curated.json and regenerate.
 * Output is deterministic (all object keys sorted): same input => byte-identical file.
 *
 * Node ESM, zero dependencies.
 */

import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { dirname, join } from 'node:path';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
export const ANATOMY_PATH = join(ROOT, 'ANATOMY.md');
export const CURATED_PATH = join(ROOT, 'tools', 'curated.json');
export const OUT_PATH = join(ROOT, 'js', 'data.js');

/* ------------------------------------------------------------------ *
 * FIXED MAPS — canonical slugs (contract bead), colors (anatomy.html
 * CSS vars --claude..--pi), organ emoji (anatomy.html grade-matrix rows).
 * ------------------------------------------------------------------ */

/** Canonical harness order. Every array/column in DATA follows it. */
export const HARNESSES = [
  { id: 'claude', name: 'Claude Code', color: '#6ee7b7' },
  { id: 'codex', name: 'Codex', color: '#38bdf8' },
  { id: 'dsh', name: 'dsh', color: '#fb923c' },
  { id: 'grok', name: 'Grok Build', color: '#94a3b8' },
  { id: 'hermes', name: 'Hermes', color: '#f472b6' },
  { id: 'kimi', name: 'Kimi CLI', color: '#fb7185' },
  { id: 'omp', name: 'Oh My Pi', color: '#fbbf24' },
  { id: 'opencode', name: 'OpenCode', color: '#818cf8' },
  { id: 'pi', name: 'Pi', color: '#a78bfa' },
];
export const HARNESS_IDS = HARNESSES.map((h) => h.id);

/** Every label ANATOMY.md uses for a harness, lowercased -> canonical id. */
const HARNESS_ALIASES = {
  'claude code': 'claude',
  claude: 'claude',
  'openai codex cli': 'codex',
  'codex cli': 'codex',
  codex: 'codex',
  'deepseek harness (dsh)': 'dsh',
  'deepseek harness': 'dsh',
  dsh: 'dsh',
  'grok build': 'grok',
  grok: 'grok',
  'hermes agent': 'hermes',
  hermes: 'hermes',
  'kimi cli': 'kimi',
  kimi: 'kimi',
  'oh my pi (omp)': 'omp',
  'oh my pi': 'omp',
  omp: 'omp',
  opencode: 'opencode',
  'pi coding agent': 'pi',
  pi: 'pi',
};

/** Canonical organ order = the 13 grade-matrix rows. Emoji from anatomy.html. */
export const ORGANS = [
  { id: 'skeleton', emoji: '🦴' },
  { id: 'heart', emoji: '🫀' },
  { id: 'lungs', emoji: '🫁' },
  { id: 'liver', emoji: '🧪' },
  { id: 'hands', emoji: '✋' },
  { id: 'digestive', emoji: '🍽️' },
  { id: 'nervous', emoji: '⚡' },
  { id: 'immune', emoji: '🛡️' },
  { id: 'memory', emoji: '💾' },
  { id: 'reproductive', emoji: '🐣' },
  { id: 'endocrine', emoji: '🎛️' },
  { id: 'skin', emoji: '🎨' },
  { id: 'dna', emoji: '🧬' },
];
export const ORGAN_IDS = ORGANS.map((o) => o.id);

/** 2D page anchors (anatomy.html tab-panel ids) — `o-<id>`, one exception. */
const ANCHOR_2D_OVERRIDE = { reproductive: 'o-repro' };

/** §4 metric row label -> key. */
const METRIC_KEYS = {
  Language: 'language',
  Size: 'size',
  'Built-in tools': 'tools',
  'Hook events': 'hooks',
  Providers: 'providers',
  Sandbox: 'sandbox',
  Subagents: 'subagents',
  UI: 'ui',
};

/** §5: which organ each of the five divergences is about, and the two poles. */
const DIVERGENCE_MAP = {
  1: { organ: 'immune', a: 'codex', b: 'pi' },
  2: { organ: 'hands', a: 'hermes', b: 'pi' },
  3: { organ: 'lungs', a: 'codex', b: 'claude' },
  4: { organ: 'skeleton', a: 'dsh', b: 'codex' },
  5: { organ: 'endocrine', a: 'claude', b: 'opencode' },
};

const GRADES = ['vestigial', 'basic', 'developed', 'exceptional'];

/* ------------------------------------------------------------------ *
 * Small parsing helpers
 * ------------------------------------------------------------------ */

const fail = (msg) => {
  throw new Error(`gen-data: ${msg}`);
};

const unbold = (s) => s.replace(/\*\*/g, '').trim();

function harnessId(label) {
  const key = unbold(label).toLowerCase();
  const id = HARNESS_ALIASES[key];
  if (!id) fail(`unknown harness label ${JSON.stringify(label)}`);
  return id;
}

function organId(label) {
  const key = unbold(label).toLowerCase();
  const id = ORGAN_IDS.find((o) => o === key);
  if (!id) fail(`unknown organ label ${JSON.stringify(label)}`);
  return id;
}

/** GitHub-flavoured heading slug, for anchorMd. */
function mdSlug(headingText) {
  return (
    '#' +
    headingText
      .toLowerCase()
      .replace(/[^\p{Letter}\p{Number} -]/gu, '')
      .trim()
      .replace(/ /g, '-')
  );
}

/** Split one markdown table row into trimmed cells. */
function rowCells(line) {
  const t = line.trim().replace(/^\|/, '').replace(/\|$/, '');
  return t.split('|').map((c) => c.trim());
}

const isTableLine = (l) => l.trim().startsWith('|');
const isSeparatorRow = (l) => /^\|[\s:|-]+\|$/.test(l.trim());

/**
 * Read the first markdown table at/after `from`.
 * @returns {{header: string[], rows: string[][], end: number}}
 */
function readTable(lines, from, what) {
  let i = from;
  while (i < lines.length && !isTableLine(lines[i])) i++;
  if (i >= lines.length) fail(`no table found for ${what}`);
  const header = rowCells(lines[i]);
  i++;
  if (!isSeparatorRow(lines[i])) fail(`malformed table (no separator) for ${what}`);
  i++;
  const rows = [];
  for (; i < lines.length && isTableLine(lines[i]); i++) {
    const cells = rowCells(lines[i]);
    if (cells.every((c) => c === '')) continue; // §3.6 has a trailing blank row
    rows.push(cells);
  }
  return { header, rows, end: i };
}

/** Index of the line whose text starts with `prefix` (exact heading match). */
function findLine(lines, predicate, what) {
  const i = lines.findIndex(predicate);
  if (i === -1) fail(`could not find ${what}`);
  return i;
}

/** Map an 8-column table header (col 0 = row label) to canonical harness ids. */
function headerIds(header, what) {
  const ids = header.slice(1).map(harnessId);
  if (ids.length !== 9) fail(`${what}: expected 9 harness columns, got ${ids.length}`);
  const dupes = ids.filter((id, i) => ids.indexOf(id) !== i);
  if (dupes.length) fail(`${what}: duplicate harness columns ${dupes.join(',')}`);
  return ids;
}

/* ------------------------------------------------------------------ *
 * §4 metricsNum — FIXED extraction rules (see bead p0-data-pipeline.2)
 * ------------------------------------------------------------------ */

/** tools, hooks: the first integer in the cell. */
export function firstInt(cell, what) {
  const m = cell.match(/\d+/);
  if (!m) fail(`${what}: no integer in ${JSON.stringify(cell)}`);
  return parseInt(m[0], 10);
}

/**
 * providers:
 *  - free-standing "only" => a single-provider body; the other integers in the
 *    cell count transports, not providers (Claude Code's "Claude only, 4 backends"
 *    is 1 provider over 4 backends). NB "Responses-only" is hyphen-attached and
 *    qualifies the wire protocol, not the provider count — it must not match.
 *  - otherwise => n = the largest integer (null if the cell has none),
 *    open = the cell admits arbitrary endpoints ("any" / "OpenAI-compatible").
 */
export function parseProviders(cell) {
  if (/(?:^|[\s(])only\b/i.test(cell)) return { n: 1, open: false };
  const ints = (cell.match(/\d+/g) || []).map((x) => parseInt(x, 10));
  const open = /\bany\b/i.test(cell) || /openai-compatible/i.test(cell);
  return { n: ints.length ? Math.max(...ints) : null, open };
}

const LOC_FIGURE = /(\d+(?:\.\d+)?)\s*([KM])\s*\+?\s*(?:LOC|TS|Rust|Py|JS)\b/g;

function sumLocK(text) {
  let sum = 0;
  let hit = false;
  for (const m of text.matchAll(LOC_FIGURE)) {
    hit = true;
    sum += parseFloat(m[1]) * (m[2] === 'M' ? 1000 : 1);
  }
  return hit ? Math.round(sum) : null;
}

/**
 * locK: sum of the N[KM] figures OUTSIDE parentheses that immediately precede
 * "LOC" or a language token (TS/Rust/Py/JS) — so Hermes' "~2.4M LOC (1.8M Py +
 * 570K TS)" is 2400 and not double-counted, Oh My Pi's "~750K TS + ~210K Rust"
 * is 960 even with no LOC token, and non-LOC figures ("230 pkgs", "84MB") are
 * ignored. Fallback: if nothing outside the parentheses qualifies, use the
 * parenthesised figures — that is Claude Code, whose only size figure is the
 * bundle-derived "(~1M+ LOC equiv.)" => 1000.
 */
export function parseLocK(cell, what) {
  const outside = cell.replace(/\([^)]*\)/g, ' ');
  const n = sumLocK(outside);
  if (n !== null) return n;
  const inside = (cell.match(/\([^)]*\)/g) || []).join(' ');
  const fallback = sumLocK(inside);
  if (fallback === null) fail(`${what}: no LOC figure in ${JSON.stringify(cell)}`);
  return fallback;
}

/* ------------------------------------------------------------------ *
 * The parser: ANATOMY.md -> the PARSED portion of DATA
 * ------------------------------------------------------------------ */

/**
 * @param {string} md raw ANATOMY.md
 * @returns {{harnesses:Object[], organs:Object[], grades:Object, standouts:Object, divergences:Object[]}}
 */
export function parseAnatomy(md) {
  const lines = md.split('\n');

  /* --- §1: body-type bullets -> identity ------------------------- */
  const identity = {};
  const s1 = findLine(lines, (l) => l.startsWith('## 1. '), '"## 1." heading');
  const s2 = findLine(lines, (l) => l.startsWith('## 2. '), '"## 2." heading');
  for (let i = s1; i < s2; i++) {
    const m = lines[i].match(/^- \*\*(.+?)\*\*\s+—\s+"(.+)"\s*$/);
    if (!m) continue;
    identity[harnessId(m[1])] = m[2].trim();
  }
  for (const id of HARNESS_IDS) {
    if (!identity[id]) fail(`§1: no identity bullet for ${id}`);
  }

  /* --- §2: grade matrix ------------------------------------------ */
  const gm = readTable(lines, s2, '§2 grade matrix');
  const gmIds = headerIds(gm.header, '§2 grade matrix');
  const grades = {};
  for (const row of gm.rows) {
    const organ = organId(row[0]);
    if (grades[organ]) fail(`§2: duplicate organ row ${organ}`);
    grades[organ] = {};
    for (let c = 0; c < gmIds.length; c++) {
      const g = unbold(row[c + 1] ?? '');
      if (!GRADES.includes(g)) fail(`§2: bad grade ${JSON.stringify(g)} at ${organ}/${gmIds[c]}`);
      grades[organ][gmIds[c]] = g;
    }
  }
  if (Object.keys(grades).length !== 13) fail(`§2: expected 13 organ rows, got ${Object.keys(grades).length}`);

  /* --- §3: organ sections -> name, metaphor, standouts, analysis -- */
  const organMeta = {};
  const standouts = {};
  for (let i = 0; i < lines.length; i++) {
    const h = lines[i].match(/^### (\d+)\.(\d+)\s+(.+?)\s+—\s+(.+?)\s*$/);
    if (!h || h[1] !== '3') continue;
    const heading = lines[i].replace(/^###\s+/, '').trim();
    const organ = organId(h[3]);
    organMeta[organ] = {
      name: h[3].trim(),
      metaphor: h[4].trim(),
      anchor2d: ANCHOR_2D_OVERRIDE[organ] ?? `o-${organ}`,
      anchorMd: mdSlug(heading),
      analysis: '',
    };

    const tbl = readTable(lines, i, `§3 ${organ} table`);
    if (tbl.header.length !== 3) fail(`§3 ${organ}: expected 3 columns, got ${tbl.header.length}`);
    standouts[organ] = {};
    for (const row of tbl.rows) {
      if (!row[0]) continue;
      standouts[organ][harnessId(row[0])] = unbold(row[2] ?? '');
    }
    const missing = HARNESS_IDS.filter((id) => !standouts[organ][id]);
    if (missing.length) fail(`§3 ${organ}: missing standout for ${missing.join(',')}`);

    for (let j = tbl.end; j < lines.length && !lines[j].startsWith('###') && !lines[j].startsWith('## '); j++) {
      const m = lines[j].match(/^\*\*Analysis\.\*\*\s+(.+)$/);
      if (m) {
        organMeta[organ].analysis = m[1].trim();
        break;
      }
    }
    if (!organMeta[organ].analysis) fail(`§3 ${organ}: no **Analysis.** paragraph`);
    i = tbl.end;
  }
  for (const id of ORGAN_IDS) {
    if (!organMeta[id]) fail(`§3: no section for organ ${id}`);
  }

  /* --- §4: key metrics ------------------------------------------- */
  const s4 = findLine(lines, (l) => l.startsWith('## 4. '), '"## 4." heading');
  const km = readTable(lines, s4, '§4 key metrics');
  const kmIds = headerIds(km.header, '§4 key metrics');
  const metrics = Object.fromEntries(HARNESS_IDS.map((id) => [id, {}]));
  for (const row of km.rows) {
    const label = unbold(row[0]);
    const key = METRIC_KEYS[label];
    if (!key) fail(`§4: unknown metric row ${JSON.stringify(label)}`);
    for (let c = 0; c < kmIds.length; c++) metrics[kmIds[c]][key] = (row[c + 1] ?? '').trim();
  }
  for (const id of HARNESS_IDS) {
    const missing = Object.values(METRIC_KEYS).filter((k) => !metrics[id][k]);
    if (missing.length) fail(`§4: ${id} missing ${missing.join(',')}`);
  }
  const metricsNum = {};
  for (const id of HARNESS_IDS) {
    metricsNum[id] = {
      tools: firstInt(metrics[id].tools, `§4 tools/${id}`),
      hooks: firstInt(metrics[id].hooks, `§4 hooks/${id}`),
      providers: parseProviders(metrics[id].providers),
      locK: parseLocK(metrics[id].size, `§4 size/${id}`),
    };
  }

  /* --- §5: the five divergences ---------------------------------- */
  const s5 = findLine(lines, (l) => l.startsWith('## 5. '), '"## 5." heading');
  const s6 = findLine(lines, (l) => l.startsWith('## 6. '), '"## 6." heading');
  const divergences = [];
  for (let i = s5; i < s6; i++) {
    const m = lines[i].match(/^(\d+)\.\s+\*\*(.+?)\*\*\s*(.*)$/);
    if (!m) continue;
    const n = parseInt(m[1], 10);
    let text = m[3].trim();
    for (let j = i + 1; j < s6 && lines[j].trim() && !/^\d+\.\s/.test(lines[j]); j++) {
      text += ' ' + lines[j].trim();
      i = j;
    }
    const map = DIVERGENCE_MAP[n];
    if (!map) fail(`§5: unexpected divergence number ${n}`);
    divergences.push({ n, title: m[2].replace(/\.$/, '').trim(), text, ...map });
  }
  if (divergences.length !== 5) fail(`§5: expected 5 divergences, got ${divergences.length}`);
  divergences.sort((a, b) => a.n - b.n);

  /* --- §6: provenance -------------------------------------------- */
  const pv = readTable(lines, s6, '§6 provenance');
  const wantCols = ['Harness', 'Ref', 'Snapshot', 'Method'];
  if (pv.header.map(unbold).join('|') !== wantCols.join('|')) {
    fail(`§6: expected columns ${wantCols.join(' | ')}, got ${pv.header.join(' | ')}`);
  }
  const provenance = {};
  for (const row of pv.rows) {
    provenance[harnessId(row[0])] = {
      ref: unbold(row[1]),
      date: unbold(row[2]),
      method: unbold(row[3]),
    };
  }
  for (const id of HARNESS_IDS) {
    if (!provenance[id]) fail(`§6: no provenance row for ${id}`);
  }

  /* --- assemble the parsed portion ------------------------------- */
  return {
    harnesses: HARNESSES.map((h) => ({
      id: h.id,
      name: h.name,
      color: h.color,
      identity: identity[h.id],
      metrics: metrics[h.id],
      metricsNum: metricsNum[h.id],
      provenance: provenance[h.id],
    })),
    organs: ORGANS.map((o) => ({
      id: o.id,
      name: organMeta[o.id].name,
      emoji: o.emoji,
      metaphor: organMeta[o.id].metaphor,
      analysis: organMeta[o.id].analysis,
      anchor2d: organMeta[o.id].anchor2d,
      anchorMd: organMeta[o.id].anchorMd,
    })),
    grades,
    standouts,
    divergences,
  };
}

/**
 * Project a full DATA object down to the parsed portion, so verify-data.mjs can
 * deep-diff it against a fresh parse. bodyplan and turn are curated: excluded.
 */
export function parsedPortion(data) {
  return {
    harnesses: data.harnesses.map(({ bodyplan, ...rest }) => rest),
    organs: data.organs,
    grades: data.grades,
    standouts: data.standouts,
    divergences: data.divergences,
  };
}

/* ------------------------------------------------------------------ *
 * Merge + emit
 * ------------------------------------------------------------------ */

export function buildData(md, curated) {
  const parsed = parseAnatomy(md);
  for (const key of ['bodyplan', 'turn']) {
    if (!curated[key]) fail(`curated.json: missing ${key}`);
  }
  for (const [axis, byHarness] of Object.entries(curated.bodyplan)) {
    const missing = HARNESS_IDS.filter((id) => !(id in byHarness));
    if (missing.length) fail(`curated.json: bodyplan.${axis} missing ${missing.join(',')}`);
  }
  for (const [organ, byHarness] of Object.entries(curated.turn)) {
    if (!ORGAN_IDS.includes(organ)) fail(`curated.json: turn.${organ} is not an organ`);
    const missing = HARNESS_IDS.filter((id) => !(id in byHarness));
    if (missing.length) fail(`curated.json: turn.${organ} missing ${missing.join(',')}`);
  }
  return {
    ...parsed,
    harnesses: parsed.harnesses.map((h) => ({
      ...h,
      bodyplan: Object.fromEntries(
        Object.entries(curated.bodyplan).map(([axis, byHarness]) => [axis, byHarness[h.id]]),
      ),
    })),
    turn: curated.turn,
  };
}

/** JSON.stringify with every object's keys sorted — byte-stable output. */
export function stableStringify(value, indent = 2, depth = 1) {
  const pad = ' '.repeat(indent * depth);
  const padEnd = ' '.repeat(indent * (depth - 1));
  if (value === null || typeof value !== 'object') return JSON.stringify(value);
  if (Array.isArray(value)) {
    if (!value.length) return '[]';
    return `[\n${value.map((v) => pad + stableStringify(v, indent, depth + 1)).join(',\n')}\n${padEnd}]`;
  }
  const keys = Object.keys(value).sort();
  if (!keys.length) return '{}';
  const body = keys
    .map((k) => `${pad}${JSON.stringify(k)}: ${stableStringify(value[k], indent, depth + 1)}`)
    .join(',\n');
  return `{\n${body}\n${padEnd}}`;
}

export function render(data) {
  return [
    '// GENERATED FILE — DO NOT EDIT BY HAND.',
    '// Source: ANATOMY.md (parsed) + tools/curated.json (hand-curated: bodyplan, turn).',
    '// Regenerate: node tools/gen-data.mjs   Check:  node tools/verify-data.mjs',
    '',
    `export const DATA = ${stableStringify(data)};`,
    '',
    'export default DATA;',
    '',
    '// Lookup maps — built at import time (no duplication in the file). Arrays above stay the',
    '// canonical ORDER (organ order is load-bearing for currentPose()); these are for access.',
    'export const byHarness = Object.fromEntries(DATA.harnesses.map((h) => [h.id, h]));',
    'export const byOrgan = Object.fromEntries(DATA.organs.map((o) => [o.id, o]));',
    'DATA.byHarness = byHarness;',
    'DATA.byOrgan = byOrgan;',
    '',
  ].join('\n');
}

export function main() {
  const md = readFileSync(ANATOMY_PATH, 'utf8');
  const curated = JSON.parse(readFileSync(CURATED_PATH, 'utf8'));
  const data = buildData(md, curated);
  writeFileSync(OUT_PATH, render(data));
  const exc = HARNESS_IDS.map(
    (id) => `${id} ${ORGAN_IDS.filter((o) => data.grades[o][id] === 'exceptional').length}`,
  ).join(' · ');
  console.log(`gen-data: wrote js/data.js — 9 harnesses × 13 organs (117 grade cells)`);
  console.log(`gen-data: exceptional organs — ${exc}`);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) main();
