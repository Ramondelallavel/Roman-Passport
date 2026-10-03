#!/usr/bin/env node
/**
 * Generador por línea de comandos (mismo motor que la aplicación web).
 *
 *   node scripts/generate.mjs --nombre "Marcus Valerius" --procedencia "Hispania Tarraconensis" \
 *        [--estilo marmol] [--paneles 3] [--ancho 90] [--alto 130] [--escala 1] [--texto 3.2] \
 *        [--ornamentacion 2] [--idioma la-es] [--grosor 0.2] [--unidades mm] [--margen 5] \
 *        [--plegado zigzag|roll] [--dxf R2000|R12] [--modo-texto geometry|text|both] \
 *        [--linea-plegado continuous|dashed] [--muescas] [--out carpeta] [--zip]
 */

import fs from 'node:fs';
import path from 'node:path';
import { generateDocument } from '../src/core/pipeline.js';
import { buildFileSet, baseName } from '../src/export/files.js';
import { createZip } from '../src/export/zip.js';

const MAP = {
  estilo: 'style', paneles: 'panels', ancho: 'panelWidth', alto: 'height', escala: 'scale', texto: 'textSize',
  ornamentacion: 'ornament', idioma: 'language', grosor: 'lineWidth', unidades: 'units', margen: 'margin',
  plegado: 'foldType', compensacion: 'foldCompensation', dxf: 'dxfVersion', 'modo-texto': 'textMode',
  'linea-plegado': 'foldLineStyle', radio: 'cornerRadius',
};

function parseArgs(argv) {
  const input = {};
  const config = {};
  const opts = { out: null, zip: false };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (!a.startsWith('--')) continue;
    const key = a.slice(2);
    const val = argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[++i] : 'true';
    if (key === 'nombre' || key === 'procedencia') input[key] = val;
    else if (key === 'out') opts.out = val;
    else if (key === 'zip') opts.zip = true;
    else if (key === 'muescas') config.foldNotches = true;
    else if (key === 'help' || key === 'ayuda') opts.help = true;
    else if (MAP[key]) config[MAP[key]] = Number.isNaN(Number(val)) ? val : Number(val);
    else console.warn(`Opción desconocida: --${key}`);
  }
  return { input, config, opts };
}

const { input, config, opts } = parseArgs(process.argv.slice(2));
if (opts.help) {
  console.log(fs.readFileSync(new URL(import.meta.url)).toString().split('\n').slice(2, 10).join('\n'));
  process.exit(0);
}

const result = generateDocument(input, config);
if (result.stage === 'entrada') {
  console.error('No se puede generar el documento:');
  for (const e of result.errors) console.error(`  · ${e}`);
  process.exit(2);
}

const icon = (s) => (s === 'ok' ? '✓' : s === 'warn' ? '!' : '✗');
console.log(`\n${result.content.title.la.join(' ')} — ${result.content.nombre} (${result.content.provincia.display})`);
console.log(`Hoja ${result.layout.width} × ${result.layout.height} mm · ${result.layout.panels.length} paneles · DXF ${result.config.dxfVersion}`);
for (const [name, rep] of Object.entries(result.reports)) {
  console.log(`\n[${name}] ${rep.ok ? 'VÁLIDO' : 'ERRORES'}`);
  for (const c of rep.checks) console.log(`  ${icon(c.status)} ${c.label} — ${c.detail}`);
}
if (result.warnings.length) console.log(`\nAvisos:\n  ${result.warnings.join('\n  ')}`);

if (!result.ok) {
  console.error('\nLa validación ha fallado: no se escriben archivos.');
  process.exit(1);
}

const outDir = opts.out || path.join('examples', baseName(result));
fs.mkdirSync(outDir, { recursive: true });
const files = buildFileSet(result);
for (const f of files) fs.writeFileSync(path.join(outDir, f.name), f.data);
if (opts.zip) {
  const zip = await createZip(files);
  fs.writeFileSync(path.join(outDir, `${baseName(result)}.zip`), zip);
  files.push({ name: `${baseName(result)}.zip` });
}
console.log(`\nArchivos en ${outDir}:`);
for (const f of files) console.log(`  · ${f.name}`);
console.log(`\nHuella DXF: ${result.fingerprint} · ${result.timings.total} ms`);
