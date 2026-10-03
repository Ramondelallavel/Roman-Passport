import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Drawing } from '../src/geometry/drawing.js';
import { writeDXF, decodeCp1252, lineweightCode } from '../src/dxf/dxfWriter.js';
import { parseDXF, validateDXF } from '../src/validation/dxfValidator.js';
import { crc32, createZipStore, createZip } from '../src/export/zip.js';

function sample() {
  const d = new Drawing('t');
  d.addLinetype({ name: 'PLIEGUE_VALLE', description: 'valle', pattern: [3, -1.5] });
  d.addLayer({ name: 'CORTE', color: 1 });
  d.addLayer({ name: 'TEXTO', color: 7 });
  d.addLayer({ name: 'PLEGADO', color: 3, linetype: 'PLIEGUE_VALLE' });
  d.pen('CORTE').roundRect(0, 0, 100, 50, 4);
  d.pen('PLEGADO').line([50, 0], [50, 50]);
  d.pen('TEXTO').circle([20, 20], 3);
  d.pen('TEXTO').arc([70, 20], 5, 0, 120);
  d.pen('TEXTO').text('CÉDULA · Ñ', [10, 40], 2.5, { halign: 5, p2: [40, 40] });
  return d;
}

for (const version of ['R2000', 'R12']) {
  test(`DXF ${version}: estructura válida y relectura idéntica`, () => {
    const d = sample();
    const out = writeDXF(d, { version, units: 'mm' });
    const rep = validateDXF(out, d, { version, units: 'mm' });
    assert.ok(rep.ok, JSON.stringify(rep.errors));
    const text = decodeCp1252(out.bytes);
    assert.ok(text.includes(version === 'R12' ? 'AC1009' : 'AC1015'));
    assert.ok(text.includes('CÉDULA · Ñ'), 'los acentos se escriben en cp1252');
    assert.ok(text.trimEnd().endsWith('EOF'));
    assert.ok(/^[\x00-\x7f]*$/.test(out.text), 'la versión para portapapeles es ASCII puro');
    if (version === 'R2000') assert.ok(text.includes('$INSUNITS'));
    else assert.ok(!text.includes('$INSUNITS'));
  });
}

test('DXF: conversión de unidades (pulgadas)', () => {
  const d = sample();
  const out = writeDXF(d, { version: 'R2000', units: 'in' });
  assert.ok(Math.abs(out.extents.x1 - 100 / 25.4) < 1e-9);
  assert.ok(validateDXF(out, d, { version: 'R2000', units: 'in' }).ok);
});

test('el validador detecta un DXF corrupto', () => {
  const d = sample();
  const out = writeDXF(d, { version: 'R2000' });
  const broken = out.text.replace(/\r\n  0\r\nEOF\r\n$/, '\r\n');
  const rep = validateDXF({ text: broken, extents: out.extents }, d, { version: 'R2000' });
  assert.equal(rep.ok, false);
  const p = parseDXF('  0\r\nSECTION\r\nabc\r\n');
  assert.ok(p.errors.length > 0);
});

test('grosores de línea DXF normalizados', () => {
  assert.equal(lineweightCode(0.2), 20);
  assert.equal(lineweightCode(0.22), 20);
  assert.equal(lineweightCode(0.05), 5);
  assert.equal(lineweightCode(1), 100);
});

test('ZIP: CRC32 estándar y estructura legible', async () => {
  assert.equal(crc32(new TextEncoder().encode('123456789')), 0xcbf43926);
  const zip = createZipStore([{ name: 'a.txt', data: 'hola' }, { name: 'b.dxf', data: 'x'.repeat(1000) }]);
  const dv = new DataView(zip.buffer);
  assert.equal(dv.getUint32(0, true), 0x04034b50);
  assert.equal(dv.getUint32(zip.length - 22, true), 0x06054b50);
  assert.equal(dv.getUint16(zip.length - 22 + 10, true), 2);
  const z2 = await createZip([{ name: 'b.dxf', data: 'x'.repeat(1000) }]);
  assert.ok(z2.length < 400, 'se comprime con DEFLATE cuando está disponible');
});
