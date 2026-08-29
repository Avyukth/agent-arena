/**
 * provenance.mjs — which atlas does each SHIPPED mesh actually derive from, and therefore what
 * must the page credit and under what licence may we publish our own derived meshes?
 *
 * This exists because the answer drifted silently: four shipped meshes picked up BodyParts3D
 * geometry through their recipes while the footer still credited only HRA. An obligation that
 * depends on someone remembering to report a source will eventually be missed, so it is derived
 * from the recipes instead of from memory.
 *
 * It matters more now. HRA and BodyParts3D are CC-BY — attribution only. Z-Anatomy is
 * CC-BY-SA 4.0, and its licence is explicit: "You must distribute any derivative work based on
 * part or whole of the data from this database under the same license." So the trigger is
 * PROJECT-LEVEL, not per-organ — one adopted Z-Anatomy organ puts the ENTIRE published mesh set
 * under share-alike. That is a change to what we may claim about our own work.
 *
 * Strings are verbatim from anatomy/LICENCES.md, which is the single source for the wording and
 * was checked against each project's own licence text. Do not paraphrase them here.
 *
 *   node tools/provenance.mjs            report sources, licence and the required credit lines
 *   node tools/provenance.mjs --check    exit 1 if anatomy3d.html is missing anything required
 */
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(fileURLToPath(new URL('../', import.meta.url)));
const ORGANS = join(ROOT, 'assets/organs');
const RECIPES = join(ROOT, 'tools/blender/recipes');

const HRA_CREDIT = '3D organ models from the Human Reference Atlas (HuBMAP Consortium), '
  + "derived from the National Library of Medicine's Visible Human Project. Used under "
  + 'CC-BY 4.0.';
const BP3D_CREDIT = 'BodyParts3D, © The Database Center for Life Science licensed under '
  + 'CC Attribution 4.0 International';
const Z_CREDIT = 'Z-Anatomy - The libre 3D atlas of anatomy - CC-BY-SA 4.0';
// Z-Anatomy's own models derive from BodyParts3D, and its licence file states the older
// share-alike terms for them. Required alongside Z_CREDIT whenever Z-Anatomy ships.
const Z_BP3D_CREDIT = 'BodyParts3D - The Database Center for Life Science - CC-BY-SA 2.1 Japan';

/** Which atlas a recipe `src` entry comes from. Order matters: most specific first. */
const SOURCES = [
  // The z_ prefix must be matched after a path separator as well as at the start: recipes point
  // at "z/z_skeleton.glb", so an anchored /^z_/ missed every Z-Anatomy mesh and this tool
  // reported CC-BY while three share-alike organs were shipping. A licence check that
  // under-reports is worse than none, so this pattern errs toward matching.
  { id: 'zanatomy', match: (s) => /(^|[\/\\])z_|zanatomy/i.test(s), name: 'Z-Anatomy', shareAlike: true },
  { id: 'bp3d', match: (s) => /bp3d\//i.test(s), name: 'BodyParts3D', shareAlike: false },
  // VH_M_*, Allen_M_*, SBU_M_*, NIH_M_*, 3d-vh-*
  { id: 'hra', match: () => true, name: 'Human Reference Atlas / Visible Human', shareAlike: false },
];

const shipped = existsSync(ORGANS)
  ? readdirSync(ORGANS).filter((f) => f.endsWith('.glb')).map((f) => f.replace('.glb', ''))
  : [];

const rows = [];
const used = new Set();
for (const id of shipped.sort()) {
  const recipe = join(RECIPES, `${id}.json`);
  if (!existsSync(recipe)) {
    rows.push({ id, sources: ['(procedural — ours)'] });
    continue;
  }
  const names = new Set();
  for (const s of [].concat(JSON.parse(readFileSync(recipe, 'utf8')).src || [])) {
    const hit = SOURCES.find((x) => x.match(s));
    names.add(hit.name);
    used.add(hit.id);
  }
  rows.push({ id, sources: [...names] });
}

const shareAlike = used.has('zanatomy');
const required = [];
if (used.has('hra')) required.push(HRA_CREDIT);
if (used.has('bp3d')) required.push(BP3D_CREDIT);
if (used.has('zanatomy')) required.push(Z_CREDIT, Z_BP3D_CREDIT);

let out = 'organ         source(s)\n';
for (const r of rows) out += `${r.id.padEnd(13)} ${r.sources.join(' + ')}\n`;
out += `\nOUR PUBLISHED MESH SET MUST BE LICENSED: ${shareAlike ? 'CC-BY-SA 4.0' : 'CC-BY 4.0'}\n`;
out += shareAlike
  ? '  A Z-Anatomy-derived mesh ships. Share-alike is inherited at PROJECT level, so every\n'
    + '  mesh we publish — not just that one — must be CC-BY-SA 4.0, and the page must say so.\n'
  : '  No Z-Anatomy-derived mesh ships, so attribution-only terms still stand.\n';
out += '\nREQUIRED CREDIT LINES:\n';
for (const c of required) out += `  - ${c}\n`;

process.stdout.write(out);
if (!process.argv.includes('--check')) process.exit(0);

// strip markup first: the credit lines carry inline <a> tags around the licence names, so a
// raw substring test would report a present credit as missing.
const page = readFileSync(join(ROOT, 'anatomy3d.html'), 'utf8')
  .replace(/<[^>]+>/g, '').replace(/\s+/g, ' ');
const missing = required.filter((c) => !page.includes(c.replace(/\s+/g, ' ')));
if (shareAlike && !/CC-?BY-?SA/i.test(page)) {
  missing.push('a statement that OUR derived models are CC-BY-SA 4.0');
}
if (missing.length) {
  process.stdout.write(`\nFAIL provenance — anatomy3d.html is missing ${missing.length}:\n`);
  for (const m of missing) process.stdout.write(`  - ${m}\n`);
  process.exit(1);
}
process.stdout.write('\nPASS provenance — every required credit appears in anatomy3d.html\n');
