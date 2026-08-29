#!/usr/bin/env node
/**
 * verify-data.mjs — the standing data test. Run by tools/check.mjs at every gate.
 *
 * Two independent guards over js/data.js:
 *  1. DRIFT. Re-parse ANATOMY.md and deep-diff it against the PARSED portion of
 *     js/data.js (grades, standouts, analysis, metrics, metricsNum, divergences,
 *     provenance, identities, anchors). bodyplan and turn come from
 *     tools/curated.json — interpretive, deliberately NOT diffed.
 *  2. SANITY ANCHORS. Hard-coded facts about the dissection that must survive any
 *     future edit to ANATOMY.md; if one of these changes, it is a decision, not a typo.
 *
 * Exits non-zero printing the offending path (e.g. `grades.hands.hermes`).
 * Node ESM, zero dependencies.
 */

import { readFileSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { dirname, join } from 'node:path';

import { ANATOMY_PATH, parseAnatomy, parsedPortion, HARNESS_IDS, ORGAN_IDS } from './gen-data.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DATA_URL = pathToFileURL(join(ROOT, 'js', 'data.js')).href;

/* ------------------------------------------------------------------ *
 * Deep diff — collects every mismatch as a dotted path
 * ------------------------------------------------------------------ */

/** Prefer `id` over numeric index when naming an array element. */
const step = (path, key, value) => {
  const label = value && typeof value === 'object' && typeof value.id === 'string' ? value.id : key;
  return path ? `${path}.${label}` : String(label);
};

const kind = (v) => (v === null ? 'null' : Array.isArray(v) ? 'array' : typeof v);
const show = (v) => {
  const s = typeof v === 'string' ? v : JSON.stringify(v);
  return s === undefined ? 'undefined' : s.length > 120 ? `${s.slice(0, 117)}...` : s;
};

export function deepDiff(expected, actual, path = '', out = []) {
  if (kind(expected) !== kind(actual)) {
    out.push(`${path || '<root>'}: expected ${kind(expected)}, found ${kind(actual)}`);
    return out;
  }
  if (expected === null || typeof expected !== 'object') {
    if (expected !== actual) {
      out.push(`${path || '<root>'}: expected ${show(expected)}, found ${show(actual)}`);
    }
    return out;
  }
  if (Array.isArray(expected)) {
    if (expected.length !== actual.length) {
      out.push(`${path}: expected ${expected.length} entries, found ${actual.length}`);
      return out;
    }
    expected.forEach((v, i) => deepDiff(v, actual[i], step(path, i, v), out));
    return out;
  }
  const keys = [...new Set([...Object.keys(expected), ...Object.keys(actual)])].sort();
  for (const k of keys) {
    if (!(k in expected)) {
      out.push(`${step(path, k, actual[k])}: unexpected key (not in ANATOMY.md)`);
    } else if (!(k in actual)) {
      out.push(`${step(path, k, expected[k])}: missing from js/data.js`);
    } else {
      deepDiff(expected[k], actual[k], path ? `${path}.${k}` : k, out);
    }
  }
  return out;
}

/* ------------------------------------------------------------------ *
 * Sanity anchors (bead p0-data-pipeline.4)
 * ------------------------------------------------------------------ */

const DIVERGENCE_ANCHORS = [
  { n: 1, organ: 'immune', a: 'codex', b: 'pi' },
  { n: 2, organ: 'hands', a: 'hermes', b: 'pi' },
  { n: 3, organ: 'lungs', a: 'codex', b: 'claude' },
  { n: 4, organ: 'skeleton', a: 'dsh', b: 'codex' },
  { n: 5, organ: 'endocrine', a: 'claude', b: 'opencode' },
];

export function checkAnchors(data) {
  const errs = [];
  const check = (cond, path, msg) => {
    if (!cond) errs.push(`${path}: ${msg}`);
  };
  const byId = Object.fromEntries((data.harnesses ?? []).map((h) => [h.id, h]));
  const organById = Object.fromEntries((data.organs ?? []).map((o) => [o.id, o]));

  // shape
  check(data.harnesses?.length === 9, 'harnesses', `expected 9 harnesses, found ${data.harnesses?.length}`);
  check(data.organs?.length === 13, 'organs', `expected 13 organs, found ${data.organs?.length}`);
  check(
    data.harnesses?.map((h) => h.id).join(',') === HARNESS_IDS.join(','),
    'harnesses[].id',
    `canonical slug order broken: ${data.harnesses?.map((h) => h.id).join(',')}`,
  );
  check(
    data.organs?.map((o) => o.id).join(',') === ORGAN_IDS.join(','),
    'organs[].id',
    `canonical organ order broken: ${data.organs?.map((o) => o.id).join(',')}`,
  );

  // 117 grade cells, exactly one vestigial: reproductive/pi
  let cells = 0;
  const vestigial = [];
  for (const organ of ORGAN_IDS) {
    for (const h of HARNESS_IDS) {
      const g = data.grades?.[organ]?.[h];
      if (typeof g !== 'string') {
        errs.push(`grades.${organ}.${h}: missing grade`);
        continue;
      }
      if (g === 'absent') errs.push(`grades.${organ}.${h}: "absent" must not appear — no organ is absent`);
      cells++;
      if (g === 'vestigial') vestigial.push(`${organ}/${h}`);
    }
  }
  check(cells === 117, 'grades', `expected 117 grade cells, found ${cells}`);
  check(
    vestigial.join(',') === 'reproductive/pi',
    'grades[vestigial]',
    `the only vestigial cell must be reproductive/pi, found ${vestigial.join(',') || 'none'}`,
  );

  // metricsNum contract
  check(byId.hermes?.metricsNum?.tools === 96, 'harnesses.hermes.metricsNum.tools', `expected 96, found ${byId.hermes?.metricsNum?.tools}`);
  check(byId.pi?.metricsNum?.tools === 7, 'harnesses.pi.metricsNum.tools', `expected 7, found ${byId.pi?.metricsNum?.tools}`);
  check(byId.claude?.metricsNum?.providers?.n === 1, 'harnesses.claude.metricsNum.providers.n', `the "only" rule must yield 1, found ${byId.claude?.metricsNum?.providers?.n}`);
  check(byId.dsh?.metricsNum?.providers?.n === null, 'harnesses.dsh.metricsNum.providers.n', `expected null, found ${byId.dsh?.metricsNum?.providers?.n}`);
  check(byId.dsh?.metricsNum?.providers?.open === true, 'harnesses.dsh.metricsNum.providers.open', 'expected true (any OpenAI-compatible endpoint)');
  check(byId.hermes?.metricsNum?.locK === 2400, 'harnesses.hermes.metricsNum.locK', `expected 2400 (no double-count of the parenthesised split), found ${byId.hermes?.metricsNum?.locK}`);
  check(byId.grok?.metricsNum?.tools === 50, 'harnesses.grok.metricsNum.tools', `expected 50 (registered identifiers, not the 18 served), found ${byId.grok?.metricsNum?.tools}`);
  check(byId.grok?.metricsNum?.hooks === 15, 'harnesses.grok.metricsNum.hooks', `expected 15 (canonical events), found ${byId.grok?.metricsNum?.hooks}`);
  check(byId.grok?.metricsNum?.providers?.n === 2, 'harnesses.grok.metricsNum.providers.n', `expected 2 (built-in models; wire-protocol names must not add integers), found ${byId.grok?.metricsNum?.providers?.n}`);
  check(byId.grok?.metricsNum?.providers?.open === true, 'harnesses.grok.metricsNum.providers.open', 'expected true (any OpenAI-compatible endpoint)');
  check(byId.grok?.metricsNum?.locK === 1690, 'harnesses.grok.metricsNum.locK', `expected 1690 (~1.69M LOC Rust), found ${byId.grok?.metricsNum?.locK}`);

  // divergences
  check(data.divergences?.length === 5, 'divergences', `expected 5, found ${data.divergences?.length}`);
  for (const want of DIVERGENCE_ANCHORS) {
    const got = data.divergences?.find((d) => d.n === want.n);
    if (!got) {
      errs.push(`divergences[#${want.n}]: missing`);
      continue;
    }
    for (const k of ['organ', 'a', 'b']) {
      check(got[k] === want[k], `divergences[#${want.n}].${k}`, `expected ${want[k]}, found ${got[k]}`);
    }
    check(!!got.title, `divergences[#${want.n}].title`, 'empty');
    check(!!got.text, `divergences[#${want.n}].text`, 'empty');
  }

  // provenance + identity
  check(
    /bundle/i.test(byId.claude?.provenance?.method ?? ''),
    'harnesses.claude.provenance.method',
    `must record the extracted-bundle caveat, found ${show(byId.claude?.provenance?.method)}`,
  );
  for (const id of HARNESS_IDS) {
    check(!!byId[id], `harnesses.${id}`, 'missing');
    check(!!byId[id]?.identity, `harnesses.${id}.identity`, 'empty');
    check(/^#[0-9a-f]{6}$/.test(byId[id]?.color ?? ''), `harnesses.${id}.color`, `expected a hex color, found ${show(byId[id]?.color)}`);
    for (const k of ['ref', 'date', 'method']) {
      check(!!byId[id]?.provenance?.[k], `harnesses.${id}.provenance.${k}`, 'empty');
    }
  }

  // organ presentation fields
  for (const id of ORGAN_IDS) {
    for (const k of ['name', 'emoji', 'metaphor', 'analysis', 'anchor2d', 'anchorMd']) {
      check(!!organById[id]?.[k], `organs.${id}.${k}`, 'empty');
    }
    for (const h of HARNESS_IDS) {
      check(!!data.standouts?.[id]?.[h], `standouts.${id}.${h}`, 'empty');
    }
  }
  check(organById.reproductive?.anchor2d === 'o-repro', 'organs.reproductive.anchor2d', `expected o-repro, found ${organById.reproductive?.anchor2d}`);

  // curated tables present and complete (shape only — values are interpretive)
  for (const axis of ['mass', 'armor', 'tether', 'aperture']) {
    for (const id of HARNESS_IDS) {
      check(
        byId[id]?.bodyplan?.[axis] !== undefined,
        `harnesses.${id}.bodyplan.${axis}`,
        'missing (curated: tools/curated.json)',
      );
    }
  }
  for (const organ of ['immune', 'liver', 'lungs', 'memory']) {
    for (const id of HARNESS_IDS) {
      check(!!data.turn?.[organ]?.[id], `turn.${organ}.${id}`, 'missing (curated: tools/curated.json)');
    }
  }

  return errs;
}

/* ------------------------------------------------------------------ */

export async function main() {
  const { DATA } = await import(DATA_URL);
  const expected = parseAnatomy(readFileSync(ANATOMY_PATH, 'utf8'));

  const drift = deepDiff(expected, parsedPortion(DATA));
  const anchors = checkAnchors(DATA);

  if (drift.length) {
    console.error(`verify-data: js/data.js has DRIFTED from ANATOMY.md (${drift.length} path(s)):`);
    for (const d of drift.slice(0, 25)) console.error(`  ✗ ${d}`);
    if (drift.length > 25) console.error(`  … and ${drift.length - 25} more`);
    console.error('  fix: edit ANATOMY.md, then `node tools/gen-data.mjs` (never hand-edit js/data.js)');
  }
  if (anchors.length) {
    console.error(`verify-data: ${anchors.length} sanity anchor(s) failed:`);
    for (const a of anchors) console.error(`  ✗ ${a}`);
  }
  if (drift.length || anchors.length) process.exit(1);

  console.log('verify-data: OK — js/data.js matches ANATOMY.md');
  console.log('  9 harnesses · 13 organs · 117 grade cells · 5 divergences · 1 vestigial (reproductive/pi)');
  console.log('  parsed: grades, standouts, analysis, metrics, metricsNum, divergences, provenance, identity, anchors');
  console.log('  curated (not diffed): harnesses[].bodyplan, turn — tools/curated.json');
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await main();
