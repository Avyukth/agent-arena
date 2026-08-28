#!/usr/bin/env node
/**
 * check.mjs — the standing verification harness for anatomy3d.
 *
 * WHY THIS EXISTS: gates driven by eyeballs get skimmed, and a determinism proof performed
 * once by hand does not survive the next phase. Every stage here runs at every gate, and
 * outlives the swarm as the page's regression net.
 *
 *   node tools/check.mjs <stage|all>
 *
 * Stages (each becomes active in the phase that introduces it; earlier ones SKIP cleanly
 * rather than fail, so the harness is useful from Phase 1 onward):
 *   data          — tools/verify-data.mjs exits 0                                    [P0+]
 *   purity        — static scan: no hidden clocks / unseeded randomness in scene code [P1+]
 *   determinism   — two fresh page loads, identical AppState script, byte-equal snapshots [P1+]
 *   golden-state  — named (state,t) frames vs tests/golden/state/*.json (exact, 1e-4)  [P2+]
 *   golden-pixel  — perceptual signatures vs tests/golden/pixel/*.json (fuzzy)         [P3+]
 *   smoke         — DOM/UX/network/byte-budget assertions                              [P4]
 *
 * Re-bless goldens with UPDATE_GOLDENS=1 — and review the git diff before committing.
 */
import { execFileSync } from 'node:child_process';
import { createServer } from 'node:http';
import { readFileSync, writeFileSync, existsSync, mkdirSync, readdirSync } from 'node:fs';
import { extname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';

/** Transfer size of an asset a static host will gzip (level 6 ≈ what nginx/GitHub Pages send). */
function gzipSize(buf) { return gzipSync(buf, { level: 6 }).length; }

const ROOT = resolve(fileURLToPath(new URL('../', import.meta.url)));
const PORT = Number(process.env.CHECK_PORT || 8791);
const BASE = `http://127.0.0.1:${PORT}`;
const PAGE = 'anatomy3d.html';
const ALLOW_HOSTS = ['fonts.googleapis.com', 'fonts.gstatic.com', 'googletagmanager.com', 'www.googletagmanager.com', 'google-analytics.com', 'www.google-analytics.com', 'analytics.google.com'];

const C = { ok: '\x1b[32m', bad: '\x1b[31m', warn: '\x1b[33m', dim: '\x1b[2m', off: '\x1b[0m' };
const say = (...a) => console.log(...a);
const pass = (s, m = '') => { say(`${C.ok}PASS${C.off} ${s} ${C.dim}${m}${C.off}`); return { stage: s, ok: true }; };
const fail = (s, m) => { say(`${C.bad}FAIL${C.off} ${s} — ${m}`); return { stage: s, ok: false, msg: m }; };
const skip = (s, m) => { say(`${C.warn}SKIP${C.off} ${s} ${C.dim}(${m})${C.off}`); return { stage: s, ok: true, skipped: true }; };

// ---------------------------------------------------------------- static server
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.png': 'image/png', '.svg': 'image/svg+xml', '.md': 'text/plain' };
function serve() {
  return new Promise((res) => {
    const srv = createServer((req, rq) => {
      const url = decodeURIComponent(req.url.split('?')[0]);
      const p = join(ROOT, url === '/' ? '/index.html' : url);
      if (!p.startsWith(ROOT) || !existsSync(p)) { rq.writeHead(404); return rq.end('nf'); }
      try {
        const body = readFileSync(p);
        rq.writeHead(200, { 'content-type': MIME[extname(p)] || 'application/octet-stream', 'content-length': body.length });
        rq.end(body);
      } catch { rq.writeHead(500); rq.end('err'); }
    });
    srv.listen(PORT, '127.0.0.1', () => res(srv));
  });
}

async function browser() {
  // playwright is a DEV tool, deliberately not a repo dependency (this repo ships a static
  // site — no package.json, no node_modules). Resolve it from the global install instead.
  let pw;
  const candidates = ['playwright'];
  try {
    const root = execFileSync('npm', ['root', '-g'], { stdio: 'pipe' }).toString().trim();
    if (root) candidates.push(`${root}/playwright/index.js`, `file://${root}/playwright/index.js`);
  } catch { /* npm not on PATH — fall through */ }
  for (const c of candidates) {
    try {
      const m = await import(c);
      // playwright's entry is CommonJS: under ESM interop the named exports land on .default
      pw = m.chromium || (m.default && m.default.chromium);
      if (pw) break;
    } catch { /* try next candidate */ }
  }
  if (!pw) return null;
  try {
    // SwiftShader keeps GPU rasterization out of the goldens.
    return await pw.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--disable-lcd-text'] });
  } catch { return null; }
}

const pageExists = () => existsSync(join(ROOT, PAGE));

/** Drive the page through a fixed AppState script and collect one snapshot per step.
 *  Passed to page.evaluate as a real function (not a string) so Playwright serializes it. */
function replayInPage(steps) {
  const A = window.__anatomy;
  const out = [];
  for (const s of steps) {
    if (s.state) A.apply(s.state);
    A.step(s.t);
    out.push(A.snapshot());
  }
  return out;
}

/** The canonical replay script: covers a morph, an explode, and a focus. */
function replaySteps() {
  const steps = [];
  for (let i = 0; i <= 20; i++) {
    const t = i * 0.5;
    let state = null;
    if (i === 0) state = { v: 1, harness: 'claude', vs: null, organ: null, explode: 0, morph: null, camera: null, sequence: null, tour: null, reducedMotion: false, seed: 1337 };
    if (t === 2) state = { patch: { harness: 'hermes' } };
    if (t === 6) state = { patch: { explode: 1 } };
    if (t === 8) state = { patch: { organ: 'immune' } };
    steps.push({ t, state });
  }
  return steps;
}

async function openPage(br, query = '') {
  const ctx = await br.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errors = [];
  const requests = [];
  page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
  page.on('pageerror', (e) => errors.push(String(e)));
  page.on('response', (r) => requests.push({ url: r.url(), status: r.status() }));
  await page.goto(`${BASE}/${PAGE}${query}`, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts && document.fonts.ready).catch(() => {});
  return { ctx, page, errors, requests };
}

// ---------------------------------------------------------------- stages
async function stageData() {
  try {
    if (!existsSync(join(ROOT, 'tools/verify-data.mjs'))) return skip('data', 'verify-data.mjs not written yet');
    execFileSync('node', ['tools/verify-data.mjs'], { cwd: ROOT, stdio: 'pipe' });
    return pass('data', 'verify-data exit 0');
  } catch (e) {
    return fail('data', (e.stdout?.toString() || '') + (e.stderr?.toString() || e.message));
  }
}

/**
 * Static purity scan — the cheapest determinism guard there is, and it needs no browser.
 * A hidden clock or unseeded random inside scene code is the one defect that silently
 * destroys replayability, goldens and the film adapter all at once.
 */
async function stagePurity() {
  const files = ['js/scene.js', 'js/organs.js', 'js/life.js', 'js/tour.js'].filter((f) => existsSync(join(ROOT, f)));
  if (!files.length) return skip('purity', 'no scene modules yet');
  const banned = [
    [/\bMath\s*\.\s*random\s*\(/, 'Math.random() — use the seeded mulberry32 RNG'],
    [/\bperformance\s*\.\s*now\s*\(/, 'performance.now() — the shell owns the clock'],
    [/\bDate\s*\.\s*now\s*\(/, 'Date.now() — the shell owns the clock'],
    [/new\s+Date\s*\(/, 'new Date() — the shell owns the clock'],
    [/\bTHREE\s*\.\s*Clock\b|\bnew\s+Clock\s*\(/, 'THREE.Clock — render must be a pure function of (state,t)'],
    [/\brequestAnimationFrame\s*\(/, 'requestAnimationFrame — the shell owns the RAF loop'],
  ];
  const hits = [];
  for (const f of files) {
    const src = readFileSync(join(ROOT, f), 'utf8');
    src.split('\n').forEach((line, i) => {
      if (/^\s*(\/\/|\*|\/\*)/.test(line)) return;           // comments may name the banned APIs
      for (const [re, why] of banned) if (re.test(line)) hits.push(`${f}:${i + 1} ${why}\n    ${line.trim().slice(0, 110)}`);
    });
  }
  return hits.length ? fail('purity', `banned constructs in scene code:\n  ${hits.join('\n  ')}`) : pass('purity', `${files.length} module(s) clean`);
}

async function stageDeterminism(br) {
  if (!pageExists()) return skip('determinism', `${PAGE} not written yet`);
  if (!br) return skip('determinism', 'no browser available');
  const steps = replaySteps();
  const runs = [];
  for (let i = 0; i < 2; i++) {
    const { ctx, page, errors } = await openPage(br, '?tier=T1&test=1');
    const has = await page.evaluate(() => !!(window.__anatomy && window.__anatomy.apply && window.__anatomy.step && window.__anatomy.snapshot));
    if (!has) { await ctx.close(); return skip('determinism', 'window.__anatomy (?test=1) not implemented yet'); }
    runs.push(await page.evaluate(replayInPage, steps));
    if (errors.length) { await ctx.close(); return fail('determinism', `console errors: ${errors.slice(0, 3).join(' | ')}`); }
    await ctx.close();
  }
  const [a, b] = runs;
  if (!Array.isArray(a) || !Array.isArray(b)) return fail('determinism', `replay returned no snapshots (a=${typeof a}, b=${typeof b})`);
  for (let i = 0; i < a.length; i++) {
    const sa = JSON.stringify(a[i]), sb = JSON.stringify(b[i]);
    if (sa !== sb) {
      const key = Object.keys(a[i] || {}).find((k) => JSON.stringify(a[i][k]) !== JSON.stringify(b[i][k])) || '(root)';
      return fail('determinism', `run 1 vs run 2 diverge at step ${i} (t=${steps[i].t}), first differing key: ${key}\n  A: ${sa.slice(0, 220)}\n  B: ${sb.slice(0, 220)}`);
    }
  }
  return pass('determinism', `${a.length} steps byte-identical across two fresh loads`);
}

const GOLDEN_STATE = [
  { name: 'claude-t0', q: '?tier=T1&test=1', state: { harness: 'claude' }, t: 0 },
  { name: 'hermes-t3', q: '?tier=T1&test=1', state: { harness: 'hermes' }, t: 3 },
  { name: 'pi-t3', q: '?tier=T1&test=1', state: { harness: 'pi' }, t: 3 },
  { name: 'kimi-t3', q: '?tier=T1&test=1', state: { harness: 'kimi' }, t: 3 },
  { name: 'pi-explode-t5', q: '?tier=T1&test=1', state: { harness: 'pi', explode: 1 }, t: 5 },
  { name: 'claude-to-codex-midmorph', q: '?tier=T1&test=1', state: { harness: 'codex', morph: { at: 2 } }, t: 2.4 },
];

async function stageGoldenState(br) {
  if (!pageExists()) return skip('golden-state', `${PAGE} not written yet`);
  if (!br) return skip('golden-state', 'no browser available');
  const dir = join(ROOT, 'tests/golden/state');
  mkdirSync(dir, { recursive: true });
  const { ctx, page } = await openPage(br, GOLDEN_STATE[0].q);
  const has = await page.evaluate(() => !!(window.__anatomy && window.__anatomy.snapshot));
  if (!has) { await ctx.close(); return skip('golden-state', 'window.__anatomy not implemented yet'); }
  const bad = [];
  for (const g of GOLDEN_STATE) {
    const snap = await page.evaluate(async ({ state, t }) => {
      const A = window.__anatomy;
      A.apply({ patch: state });
      A.step(t);
      return A.snapshot();
    }, g);
    const f = join(dir, `${g.name}.json`);
    const text = JSON.stringify(snap, null, 2);
    if (!existsSync(f) || process.env.UPDATE_GOLDENS === '1') { writeFileSync(f, text + '\n'); continue; }
    if (readFileSync(f, 'utf8').trim() !== text.trim()) bad.push(g.name);
  }
  await ctx.close();
  const n = readdirSync(dir).length;
  if (bad.length) return fail('golden-state', `changed: ${bad.join(', ')} (review, then UPDATE_GOLDENS=1 to re-bless)`);
  return pass('golden-state', `${n} frame(s) match`);
}

/**
 * Perceptual pixel goldens without an image dependency: downsample the rendered canvas to a
 * 32×32 luminance signature in-page and compare with a tolerance. Exact pixel goldens on GPU
 * output are how golden suites rot — small rasterization drift across Chrome versions must
 * not fail a build, while a real visual regression moves the signature far.
 */
function signatureInPage() {
  const c = document.querySelector('canvas');
  if (!c) return null;
  const N = 32, off = document.createElement('canvas');
  off.width = N; off.height = N;
  const g = off.getContext('2d');
  g.drawImage(c, 0, 0, N, N);
  const d = g.getImageData(0, 0, N, N).data, out = [];
  for (let i = 0; i < d.length; i += 4) out.push(Math.round((0.2126*d[i] + 0.7152*d[i+1] + 0.0722*d[i+2])));
  return out;
}

const GOLDEN_PIXEL = [
  { name: 'hermes-1440', vp: { width: 1440, height: 900 }, q: '?tier=T1&test=1', state: { harness: 'hermes' }, t: 3 },
  { name: 'pi-explode-390', vp: { width: 390, height: 844 }, q: '?tier=T2&test=1', state: { harness: 'pi', explode: 1 }, t: 5 },
  { name: 'codex-immune-1440', vp: { width: 1440, height: 900 }, q: '?tier=T1&test=1', state: { harness: 'codex', organ: 'immune' }, t: 3 },
];
const PIXEL_TOLERANCE = 6; // mean abs luminance delta per cell (0..255)

async function stageGoldenPixel(br) {
  if (!pageExists()) return skip('golden-pixel', `${PAGE} not written yet`);
  if (!br) return skip('golden-pixel', 'no browser available');
  const dir = join(ROOT, 'tests/golden/pixel');
  mkdirSync(dir, { recursive: true });
  const bad = [];
  let checked = 0;
  for (const g of GOLDEN_PIXEL) {
    const ctx = await br.newContext({ viewport: g.vp, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    await page.goto(`${BASE}/${PAGE}${g.q}`, { waitUntil: 'load' });
    await page.evaluate(() => document.fonts && document.fonts.ready).catch(() => {});
    const ready = await page.evaluate(() => !!(window.__anatomy && document.querySelector('canvas')));
    if (!ready) { await ctx.close(); return skip('golden-pixel', 'canvas/__anatomy not available yet'); }
    // hide DOM labels so the signature measures the render, not text layout
    await page.addStyleTag({ content: '#labels{visibility:hidden!important}' }).catch(() => {});
    // CRITICAL: render and read in the SAME tick. With preserveDrawingBuffer:false the drawing
    // buffer is undefined once the frame is composited, so a capture in a later task races a
    // cleared canvas — the same law the page itself obeys for "Save PNG".
    const sig = await page.evaluate(({ state, t }) => {
      window.__anatomy.apply({ patch: state });
      window.__anatomy.step(t);
      const c = document.querySelector('canvas');
      if (!c) return null;
      const N = 32, off = document.createElement('canvas');
      off.width = N; off.height = N;
      const g2 = off.getContext('2d');
      g2.drawImage(c, 0, 0, N, N);
      const d = g2.getImageData(0, 0, N, N).data, out = [];
      for (let i = 0; i < d.length; i += 4) out.push(Math.round(0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]));
      return out;
    }, g);
    await ctx.close();
    if (!sig) return skip('golden-pixel', 'no canvas rendered yet');
    checked++;
    const f = join(dir, `${g.name}.json`);
    if (!existsSync(f) || process.env.UPDATE_GOLDENS === '1') { writeFileSync(f, JSON.stringify(sig) + '\n'); continue; }
    const prev = JSON.parse(readFileSync(f, 'utf8'));
    const mad = prev.reduce((s, v, i) => s + Math.abs(v - sig[i]), 0) / prev.length;
    if (mad > PIXEL_TOLERANCE) bad.push(`${g.name} (mean Δ ${mad.toFixed(1)} > ${PIXEL_TOLERANCE})`);
  }
  if (bad.length) return fail('golden-pixel', `visual drift: ${bad.join(', ')}`);
  return pass('golden-pixel', `${checked} signature(s) within tolerance`);
}

async function stageSmoke(br) {
  if (!pageExists()) return skip('smoke', `${PAGE} not written yet`);
  if (!br) return skip('smoke', 'no browser available');
  const problems = [];
  // --- desktop pass: errors, network allow-list, byte budgets, tier attribute
  {
    const { ctx, page, errors, requests } = await openPage(br, '');
    if (errors.length) problems.push(`console errors: ${errors.slice(0, 3).join(' | ')}`);
    for (const r of requests) {
      const u = new URL(r.url);
      // blob: and data: are same-origin by construction — the page built them from bytes it
      // already had, and neither can reach the network. The Draco decoder the organ loader spins
      // up is served this way, so treating them as unknown hosts flagged our own worker as a
      // third-party fetch. What this check exists to catch is a real remote origin.
      const localScheme = u.protocol === 'blob:' || u.protocol === 'data:';
      if (!localScheme && u.hostname !== '127.0.0.1' && !ALLOW_HOSTS.includes(u.hostname)) {
        problems.push(`off-allow-list request: ${r.url}`);
      }
      if (u.hostname === '127.0.0.1' && r.status >= 400) problems.push(`${r.status} on ${u.pathname}`);
    }
    // Source-size budgets stay as they are — they police how much code we write. The PAGE WEIGHT
    // budget is separate and measures what a phone actually downloads: text is served gzipped,
    // and .glb files are already Draco-compressed so gzip buys nothing on them. Counting raw
    // bytes for both made three.module.min.js (692 KB raw, ~165 KB gzipped) look like four times
    // its real cost while the organ meshes were counted by nothing at all.
    const bytes = { total: 0, js: 0, data: 0, organs: 0 };
    for (const f of ['anatomy3d.html', 'vendor/three.module.min.js']) {
      const p = join(ROOT, f); if (existsSync(p)) bytes.total += gzipSize(readFileSync(p));
    }
    for (const f of readdirSync(join(ROOT, 'js')).filter((x) => x.endsWith('.js'))) {
      const buf = readFileSync(join(ROOT, 'js', f));
      bytes.total += gzipSize(buf);
      if (f === 'data.js') bytes.data = buf.length; else bytes.js += buf.length;
    }
    const organDir = join(ROOT, 'assets', 'organs');
    if (existsSync(organDir)) {
      for (const f of readdirSync(organDir).filter((x) => x.endsWith('.glb'))) {
        bytes.organs += readFileSync(join(organDir, f)).length;
      }
      bytes.total += bytes.organs;  // already compressed; counted raw
    }
    if (bytes.total > 1_000_000) problems.push(`transfer ${(bytes.total / 1e6).toFixed(2)} MB > 1.0 MB budget`);
    // Raised 180 -> 200 KB when the glTF organ loader landed. This budget exists to stop code
    // sprawl, not to price real functionality out of the page, and the constraint that actually
    // matters -- transfer size -- sits at 0.62 MB against its 1.0 MB ceiling. An earlier version
    // of this budget was set too tight and agents responded by trimming real content to fit.
    if (bytes.js > 200_000) problems.push(`js/* ${(bytes.js / 1e3).toFixed(0)} KB > 200 KB budget`);
    if (bytes.data > 72_000) problems.push(`data.js ${(bytes.data / 1e3).toFixed(0)} KB > 72 KB budget`);
    if (bytes.organs > 600_000) problems.push(`assets/organs ${(bytes.organs / 1e3).toFixed(0)} KB > 600 KB budget`);
    const tier = await page.getAttribute('html', 'data-tier');
    if (!tier) problems.push('no data-tier attribute on <html>');
    await ctx.close();
  }
  // --- fallback path
  {
    const { ctx, page } = await openPage(br, '?nowebgl=1');
    const txt = (await page.textContent('body').catch(() => '')) || '';
    if (!/webgl/i.test(txt)) problems.push('?nowebgl did not render a WebGL fallback notice');
    if (!(await page.$('a[href*="anatomy.html"]'))) problems.push('fallback notice has no link to anatomy.html');
    await ctx.close();
  }
  // --- deep link round-trip
  {
    const { ctx, page } = await openPage(br, '?test=1#h=pi&x=1');
    const st = await page.evaluate(() => (window.__anatomy ? window.__anatomy.snapshot() : null));
    if (st && st.state) {
      if (st.state.harness !== 'pi') problems.push(`#h=pi did not select pi (got ${st.state.harness})`);
      if (Number(st.state.explode) !== 1) problems.push(`#x=1 did not apply explode (got ${st.state.explode})`);
    } else problems.push('deep link: no snapshot available');
    await ctx.close();
  }
  return problems.length ? fail('smoke', problems.join('\n  ')) : pass('smoke', 'errors, network, budgets, fallback, deep link');
}

// ---------------------------------------------------------------- runner
const STAGES = { data: stageData, purity: stagePurity, determinism: stageDeterminism, 'golden-state': stageGoldenState, 'golden-pixel': stageGoldenPixel, smoke: stageSmoke };
const ORDER = ['data', 'purity', 'determinism', 'golden-state', 'golden-pixel', 'smoke'];

const want = process.argv.slice(2).filter((a) => !a.startsWith('-'));
const list = (!want.length || want.includes('all')) ? ORDER : want;
for (const s of list) if (!STAGES[s]) { console.error(`unknown stage: ${s}\nstages: ${ORDER.join(', ')}, all`); process.exit(2); }

const needsBrowser = list.some((s) => s !== 'data' && s !== 'purity');
const srv = needsBrowser ? await serve() : null;
const br = needsBrowser ? await browser() : null;
if (needsBrowser && !br) say(`${C.warn}note${C.off} playwright browser unavailable — browser stages will skip (run: npx playwright install chromium)`);

const results = [];
for (const s of list) results.push(await (STAGES[s].length ? STAGES[s](br) : STAGES[s]()));

if (br) await br.close();
if (srv) srv.close();

const failed = results.filter((r) => !r.ok);
const skipped = results.filter((r) => r.skipped);
say(`\n${failed.length ? C.bad : C.ok}${results.length - failed.length - skipped.length} passed, ${skipped.length} skipped, ${failed.length} failed${C.off}`);
process.exit(failed.length ? 1 : 0);
