import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Drawing, bulgeArc, entityBox } from '../src/geometry/drawing.js';
import { measureText, drawText, normalizeForFont } from '../src/geometry/strokeFont.js';
import { fitText } from '../src/geometry/textLayout.js';
import { computeLayout } from '../src/geometry/layout.js';
import { normalizeConfig } from '../src/config/defaults.js';

test('bulge: centro y radio de un cuarto de círculo', () => {
  const k = Math.tan(Math.PI / 8);
  const a = bulgeArc([0, 0], [1, 1], k);
  assert.ok(Math.abs(a.r - 1) < 1e-9);
  assert.ok(Math.abs(a.cx - 0) < 1e-9 && Math.abs(a.cy - 1) < 1e-9);
});

test('extensión exacta de un rectángulo redondeado', () => {
  const d = new Drawing();
  d.addLayer({ name: 'A' });
  const e = d.pen('A').roundRect(0, 0, 100, 50, 5);
  const b = entityBox(e);
  assert.deepEqual([b.x0, b.y0, b.x1, b.y1].map((v) => Math.round(v * 1e6) / 1e6 + 0), [0, 0, 100, 50]);
});

test('tipografía de trazo único: medida coherente con la geometría', () => {
  const d = new Drawing();
  d.addLayer({ name: 'T' });
  const w = drawText(d.pen('T'), 'TESSERA ITINERIS', { x: 0, y: 0, size: 5 });
  const b = d.bbox();
  assert.ok(Math.abs(w - measureText(normalizeForFont('TESSERA ITINERIS'), 5)) < 1e-9);
  assert.ok(b.x1 - b.x0 <= w + 0.01 && b.x1 - b.x0 > w * 0.95);
  assert.ok(b.y1 <= 5.01 && b.y0 >= -0.01);
  assert.equal(normalizeForFont('Ñoño & Æsir'), 'ÑOÑO ET AESIR');
});

test('ajuste de textos: reduce, reparte en líneas y respeta la caja', () => {
  const long = 'DOCUMENTO FICTICIO — RECREACIÓN HISTÓRICA — SIN VALIDEZ OFICIAL';
  const fit = fitText(long, { width: 60, size: 2.4, minSize: 1.5, maxLines: 3, serif: false });
  assert.ok(fit.fits);
  assert.ok(fit.lines.length >= 2);
  for (const l of fit.lines) assert.ok(measureText(l, fit.size, { serif: false }) * fit.compress <= 60 + 1e-6);
  // los saltos se hacen en los separadores « — »
  assert.ok(fit.lines.every((l) => !l.startsWith('—') && !l.endsWith('—')));
  const tiny = fitText('SENATVS POPVLVSQVE ROMANVS', { width: 10, size: 3, minSize: 2.5, maxLines: 1 });
  assert.equal(tiny.fits, false);
});

test('maquetación: acordeón y enrollado con compensación', () => {
  const z = computeLayout(normalizeConfig({ panels: 4, panelWidth: 80, height: 120 }).config);
  assert.equal(z.width, 320);
  assert.deepEqual(z.folds.map((f) => f.dir), ['MONTE', 'VALLE', 'MONTE']);
  assert.deepEqual(z.folds.map((f) => f.x), [80, 160, 240]);
  const r = computeLayout(normalizeConfig({ panels: 4, panelWidth: 80, foldType: 'roll', foldCompensation: 2 }).config);
  assert.deepEqual(r.panels.map((p) => p.w), [80, 80, 78, 76]);
  assert.ok(r.folds.every((f) => f.dir === 'VALLE'));
  assert.deepEqual(r.folds.map((f) => f.order), [3, 2, 1]);
  const s = computeLayout(normalizeConfig({ scale: 0.5 }).config);
  assert.equal(s.width, 135);
  assert.equal(s.height, 65);
});

test('contorno con muescas: cerrado y anclajes de pliegue en el contorno', () => {
  const L = computeLayout(normalizeConfig({ foldNotches: true, cornerRadius: 0 }).config);
  assert.equal(L.outline.anchors.length, 2);
  for (const a of L.outline.anchors) {
    assert.ok(a.bottom[1] > 0 && a.top[1] < L.height);
    assert.ok(L.outline.pts.some((p) => p[0] === a.bottom[0] && p[1] === a.bottom[1]));
  }
});
