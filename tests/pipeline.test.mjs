import { test } from 'node:test';
import assert from 'node:assert/strict';
import { generateDocument } from '../src/core/pipeline.js';
import { buildFileSet } from '../src/export/files.js';
import { STYLE_IDS } from '../src/config/defaults.js';

const MARCUS = { nombre: 'Marcus Valerius', procedencia: 'Hispania Tarraconensis' };

test('ejemplo de referencia: Marcus Valerius, Hispania Tarraconensis', () => {
  const r = generateDocument(MARCUS, {});
  assert.ok(r.ok, r.errors.join('\n'));
  assert.equal(r.content.provincia.latin, 'HISPANIA TARRACONENSIS');
  assert.equal(r.content.civitas, 'TARRACO');
  assert.equal(r.layout.width, 270);
  assert.equal(r.layout.height, 130);
  const layers = r.design.layers.map((l) => l.name);
  for (const l of ['CORTE', 'GRABADO', 'TEXTO', 'PLEGADO', 'DECORACION', 'MARGEN', 'MARCA_FICCION']) assert.ok(layers.includes(l));
  const files = buildFileSet(r);
  assert.ok(files.some((f) => f.name.endsWith('.dxf') && f.kind === 'dxf'));
  assert.ok(files.some((f) => f.name.endsWith('_plano-plegado.dxf')));
});

test('reproducibilidad: mismos datos → mismos bytes', () => {
  const a = generateDocument(MARCUS, { style: 'tabula', panels: 5 });
  const b = generateDocument(MARCUS, { style: 'tabula', panels: 5 });
  assert.equal(a.fingerprint, b.fingerprint);
  assert.deepEqual(a.dxf.design.bytes, b.dxf.design.bytes);
  assert.deepEqual(a.dxf.plan.bytes, b.dxf.plan.bytes);
  const c = generateDocument({ ...MARCUS, nombre: 'Marcus Valerius Maximus' }, { style: 'tabula', panels: 5 });
  assert.notEqual(a.fingerprint, c.fingerprint);
});

test('errores claros cuando faltan datos (sin generar archivos)', () => {
  const r = generateDocument({ nombre: '', procedencia: '' }, {});
  assert.equal(r.ok, false);
  assert.equal(r.stage, 'entrada');
  assert.equal(r.inputErrors.length, 2);
  assert.equal(r.dxf, undefined);
});

test('todas las combinaciones de estilo, paneles y ornamentación son válidas', () => {
  for (const style of STYLE_IDS) {
    for (const panels of [2, 4, 6]) {
      for (const ornament of [0, 3]) {
        const r = generateDocument(MARCUS, { style, panels, ornament, language: ['la-es', 'la', 'es', 'en-la'][panels % 4] });
        assert.ok(r.ok, `${style}/${panels}/${ornament}: ${r.errors.join('; ')}`);
      }
    }
  }
});

test('opciones de fabricación: R12, pulgadas, TEXT, enrollado, muescas y perforado', () => {
  const cfgs = [
    { dxfVersion: 'R12', units: 'in', textMode: 'text', foldType: 'roll', foldNotches: true },
    { units: 'cm', textMode: 'both', foldLineStyle: 'dashed', scale: 0.6 },
    { scale: 2, textSize: 6, margin: 12, cornerRadius: 0 },
  ];
  for (const cfg of cfgs) {
    const r = generateDocument({ nombre: 'María José Fernández de la Peña', procedencia: 'San Sebastián' }, cfg);
    assert.ok(r.ok, `${JSON.stringify(cfg)}: ${r.errors.join('; ')}`);
  }
});

test('nombres largos se ajustan sin salir de los paneles', () => {
  const r = generateDocument({ nombre: 'Gaius Iulius Caesar Augustus Germanicus Pius Felix Maximus', procedencia: 'Colonia Claudia Ara Agrippinensium' }, { panels: 2, panelWidth: 60, height: 90 });
  assert.ok(r.ok, r.errors.join('; '));
  const fit = r.reports.geometry.checks.find((c) => c.id === 'text_fit');
  assert.equal(fit.status === 'error', false);
});

test('la marca de ficción aparece en todos los paneles', () => {
  const r = generateDocument(MARCUS, { panels: 6 });
  const c = r.reports.geometry.checks.find((x) => x.id === 'fiction_mark');
  assert.equal(c.status, 'ok');
  assert.match(c.detail, /6 de 6/);
});
