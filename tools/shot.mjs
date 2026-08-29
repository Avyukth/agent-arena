/**
 * shot.mjs — serve the page and screenshot it, so a human can LOOK at what actually renders.
 *
 * The build log said "exported cleanly" on two hearts that rendered as potatoes, and the page
 * can load with zero console errors while showing organs in the wrong place, wrong scale, or
 * flat white. A screenshot is the only evidence that settles it.
 *
 *   node tools/shot.mjs [outDir] [hash ...]
 */
import { createServer } from 'node:http';
import { readFileSync, existsSync, mkdirSync } from 'node:fs';
import { extname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(fileURLToPath(new URL('../', import.meta.url)));
const OUT = process.argv[2] || '/tmp/shots';
const HASHES = process.argv.slice(3);
const VIEWS = HASHES.length ? HASHES : ['#h=claude', '#h=codex', '#h=pi'];
const PORT = Number(process.env.SHOT_PORT || 8899);

const MIME = {
  '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript',
  '.json': 'application/json', '.glb': 'model/gltf-binary', '.wasm': 'application/wasm',
  '.css': 'text/css', '.png': 'image/png', '.svg': 'image/svg+xml',
};

const server = createServer((req, res) => {
  const p = join(ROOT, decodeURIComponent(req.url.split('?')[0].split('#')[0]));
  if (!existsSync(p) || p.includes('..')) { res.writeHead(404); return res.end('nope'); }
  res.writeHead(200, { 'Content-Type': MIME[extname(p)] || 'application/octet-stream' });
  res.end(readFileSync(p));
});

await new Promise((r) => server.listen(PORT, '127.0.0.1', r));
mkdirSync(OUT, { recursive: true });

// playwright is a dev tool, deliberately not a repo dependency (this repo ships a static site
// with no package.json), so resolve it from the global install the way check.mjs does. Its
// entry is CommonJS, so under ESM interop the named exports land on .default.
const { execFileSync } = await import('node:child_process');
let chromium = null;
const candidates = ['playwright'];
try {
  const root = execFileSync('npm', ['root', '-g'], { stdio: 'pipe' }).toString().trim();
  if (root) candidates.push(`${root}/playwright/index.js`, `file://${root}/playwright/index.js`);
} catch { /* npm not on PATH */ }
for (const c of candidates) {
  try {
    const m = await import(c);
    chromium = m.chromium || (m.default && m.default.chromium);
    if (chromium) break;
  } catch { /* try next */ }
}
if (!chromium) { console.error('[shot] no playwright chromium'); process.exit(2); }

const browser = await chromium.launch();
const errors = [];
for (const hash of VIEWS) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  page.on('console', (c) => c.type() === 'error' && errors.push(`${hash}: ${c.text()}`));
  page.on('pageerror', (e) => errors.push(`${hash}: ${e.message}`));
  await page.goto(`http://127.0.0.1:${PORT}/anatomy3d.html${hash}`, { waitUntil: 'load' });
  // The organs load asynchronously; give the scene time to swap real geometry in and settle.
  await page.waitForTimeout(6000);
  const name = hash.replace(/[^a-z0-9]+/gi, '_') || 'default';
  await page.screenshot({ path: join(OUT, `page${name}.png`) });
  console.log(`[shot] wrote page${name}.png`);
  await ctx.close();
}
await browser.close();
server.close();
if (errors.length) { console.log('[shot] CONSOLE ERRORS:'); errors.slice(0, 8).forEach((e) => console.log('  ' + e)); }
else console.log('[shot] no console errors');
