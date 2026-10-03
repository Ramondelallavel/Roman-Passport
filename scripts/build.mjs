#!/usr/bin/env node
/**
 * Empaquetador sin dependencias.
 *
 * Convierte los módulos ES de src/ en un único script (registro de módulos
 * estilo CommonJS) e incrusta el CSS para producir:
 *
 *   dist/officina-tesserarum.html  → aplicación autónoma: se abre con doble
 *                                    clic, sin servidor ni conexión (salvo las
 *                                    fuentes de Google, que tienen respaldo).
 *   dist/artifact.html             → la misma aplicación como fragmento para
 *                                    publicarla como artefacto de Claude.
 *
 * Sólo admite las formas de import/export usadas en este proyecto:
 *   import { a, b as c } from './x.js';   import * as ns from './x.js';
 *   export function|const|let|class nombre ...;   export { a, b };
 */

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const entry = path.join(root, 'src/ui/app.js');

const modules = new Map();

function load(file) {
  if (modules.has(file)) return;
  const src = fs.readFileSync(file, 'utf8');
  const id = path.relative(root, file).replace(/\\/g, '/');
  const deps = [];
  const exportsList = [];
  let code = src;

  code = code.replace(/import\s*\{([^}]*)\}\s*from\s*['"]([^'"]+)['"];?/g, (_, names, spec) => {
    const dep = path.resolve(path.dirname(file), spec);
    deps.push(dep);
    const mapped = names.split(',').map((s) => s.trim()).filter(Boolean).map((s) => s.replace(/\s+as\s+/, ': ')).join(', ');
    return `const { ${mapped} } = __require(${JSON.stringify(path.relative(root, dep).replace(/\\/g, '/'))});`;
  });
  code = code.replace(/import\s*\*\s*as\s+(\w+)\s+from\s*['"]([^'"]+)['"];?/g, (_, ns, spec) => {
    const dep = path.resolve(path.dirname(file), spec);
    deps.push(dep);
    return `const ${ns} = __require(${JSON.stringify(path.relative(root, dep).replace(/\\/g, '/'))});`;
  });
  if (/^\s*import\s/m.test(code)) throw new Error(`Import no soportado en ${id}`);
  code = code.replace(/^export\s+(async\s+function\*?|function\*?|const|let|var|class)\s+([A-Za-z_$][\w$]*)/gm, (_, kw, name) => {
    exportsList.push(name);
    return `${kw} ${name}`;
  });
  code = code.replace(/^export\s*\{([^}]*)\};?/gm, (_, names) => {
    for (const n of names.split(',').map((s) => s.trim()).filter(Boolean)) exportsList.push(n);
    return '';
  });
  if (/^\s*export\s/m.test(code)) throw new Error(`Export no soportado en ${id}`);

  modules.set(file, { id, code, exportsList });
  for (const d of deps) load(d);
}

load(entry);

const parts = [];
parts.push('(function () {');
parts.push("'use strict';");
parts.push('const __defs = {};');
parts.push('const __cache = {};');
parts.push('function __require(id) {');
parts.push('  if (__cache[id]) return __cache[id];');
parts.push('  const exports = {};');
parts.push('  __cache[id] = exports;');
parts.push('  __defs[id](exports);');
parts.push('  return exports;');
parts.push('}');
for (const m of modules.values()) {
  if (m.id === 'src/ui/app.js') continue;
  parts.push(`// ---- ${m.id} ----`);
  parts.push(`__defs[${JSON.stringify(m.id)}] = function (__exports) {`);
  parts.push(m.code);
  parts.push(m.exportsList.map((n) => `__exports.${n} = ${n};`).join('\n'));
  parts.push('};');
}
const app = modules.get(entry);
parts.push('// ---- src/ui/app.js ----');
parts.push(app.code);
parts.push('})();');
const bundle = parts.join('\n').replace(/<\/script/gi, '<\\/script');

const html = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
const css = fs.readFileSync(path.join(root, 'src/ui/styles.css'), 'utf8');
const pick = (start, end) => {
  const a = html.indexOf(start);
  const b = html.indexOf(end);
  if (a < 0 || b < 0) throw new Error(`Marcadores no encontrados: ${start}`);
  return html.slice(a + start.length, b).trim();
};
const head = pick('<!-- APP:HEAD:START -->', '<!-- APP:HEAD:END -->');
const body = pick('<!-- APP:BODY:START -->', '<!-- APP:BODY:END -->');
const pkg = JSON.parse(fs.readFileSync(path.join(root, 'package.json'), 'utf8'));
const banner = `<!-- Officina Tesserarum ${pkg.version} · generado por scripts/build.mjs · no editar a mano -->`;

const standalone = `<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
${banner}
${head}
<style>
${css}
</style>
</head>
<body>
${body}
<script>
${bundle}
</script>
</body>
</html>
`;

// Fragmento para el artefacto: el visor añade doctype/html/head/body.
const titleTag = head.match(/<title>[\s\S]*?<\/title>/)[0];
const fontLinks = (head.match(/<link[^>]+>/g) || []).join('\n');
const artifact = `${titleTag}
${banner}
${fontLinks}
<style>
${css}
</style>
${body}
<script>
${bundle}
</script>
`;

fs.mkdirSync(path.join(root, 'dist'), { recursive: true });
fs.writeFileSync(path.join(root, 'dist/officina-tesserarum.html'), standalone);
fs.writeFileSync(path.join(root, 'dist/artifact.html'), artifact);
console.log(`Módulos: ${modules.size} · dist/officina-tesserarum.html ${(standalone.length / 1024).toFixed(0)} KB · dist/artifact.html ${(artifact.length / 1024).toFixed(0)} KB`);
