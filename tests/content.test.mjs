import { test } from 'node:test';
import assert from 'node:assert/strict';
import { toRoman, romanDate, classicalLatin, formatDate } from '../src/content/latin.js';
import { inferProvince } from '../src/content/provinces.js';
import { generateContent } from '../src/content/contentGenerator.js';
import { normalizeConfig, validateInput } from '../src/config/defaults.js';

test('números romanos', () => {
  assert.equal(toRoman(1), 'I');
  assert.equal(toRoman(4), 'IV');
  assert.equal(toRoman(873), 'DCCCLXXIII');
  assert.equal(toRoman(1994), 'MCMXCIV');
  assert.equal(toRoman(3999), 'MMMCMXCIX');
  assert.throws(() => toRoman(0));
});

test('calendario romano (kalendas, nonas e idus)', () => {
  assert.equal(romanDate(3, 26), 'A.D. VI KAL. MAI.'); // 26 de abril
  assert.equal(romanDate(3, 21), 'A.D. XI KAL. MAI.'); // 21 de abril (Parilia)
  assert.equal(romanDate(2, 15), 'ID. MART.'); // idus de marzo
  assert.equal(romanDate(2, 14), 'PRID. ID. MART.');
  assert.equal(romanDate(0, 1), 'KAL. IAN.');
  assert.equal(romanDate(4, 6), 'PRID. NON. MAI.'); // nonas de mayo el día 7
  assert.equal(romanDate(11, 31), 'PRID. KAL. IAN.');
  assert.equal(formatDate(3, 21, 120).latin, 'A.D. XI KAL. MAI. DCCCLXXIII A.V.C.');
});

test('ortografía epigráfica', () => {
  assert.equal(classicalLatin('Julius Augustus'), 'IVLIVS AVGVSTVS');
  assert.equal(classicalLatin('Núñez'), 'NVNEZ');
});

test('inferencia de provincias', () => {
  const cases = [
    ['Hispania Tarraconensis', 'HISPANIA TARRACONENSIS', 'TARRACO', 'alias'],
    ['Sevilla', 'HISPANIA BAETICA', 'HISPALIS', 'city'],
    ['Mérida', 'LVSITANIA', 'EMERITA AVGVSTA', 'city'],
    ['Londres', 'BRITANNIA', 'LONDINIVM', 'city'],
    ['Estambul', 'THRACIA', 'BYZANTIVM', 'city'],
    ['Andalucía', 'HISPANIA BAETICA', 'CORDVBA', 'region'],
  ];
  for (const [input, prov, civ, type] of cases) {
    const r = inferProvince(input);
    assert.equal(r.province.latin, prov, input);
    assert.equal(r.civitas, civ, input);
    assert.equal(r.matchType, type, input);
  }
  assert.equal(inferProvince('Córdoba, Argentina').regio, 'TERRA INCOGNITA');
  assert.equal(inferProvince('Tenerife').regio, 'INSVLAE FORTVNATAE');
  assert.equal(inferProvince('Xyzzy').matchType, 'none');
});

test('validación de datos de entrada con mensajes claros', () => {
  const r = validateInput({ nombre: '', procedencia: ' ' });
  assert.equal(r.errors.length, 2);
  assert.match(r.errors[0].message, /Falta el nombre/);
  assert.match(r.errors[1].message, /Falta la procedencia/);
  assert.equal(validateInput({ nombre: 'Marcus Valerius', procedencia: 'Roma' }).errors.length, 0);
  assert.match(validateInput({ nombre: 'x'.repeat(61), procedencia: 'Roma' }).errors[0].message, /demasiado largo/);
});

test('validación de la configuración', () => {
  const { errors } = normalizeConfig({ panels: 9, style: 'gotico', scale: 'abc' });
  assert.ok(errors.some((e) => /Número de paneles/.test(e)));
  assert.ok(errors.some((e) => /Estilo/.test(e)));
  assert.ok(errors.some((e) => /Escala/.test(e)));
});

test('contenido determinista y adaptado a la entrada', () => {
  const { config } = normalizeConfig({});
  const a = generateContent({ nombre: 'Marcus Valerius', procedencia: 'Hispania Tarraconensis' }, config);
  const b = generateContent({ nombre: 'Marcus Valerius', procedencia: 'Hispania Tarraconensis' }, config);
  const c = generateContent({ nombre: 'Livia Drusilla', procedencia: 'Sevilla' }, config);
  assert.deepEqual(a, b);
  assert.notEqual(a.idFicticio, c.idFicticio);
  assert.equal(a.nombre, 'MARCVS VALERIVS');
  assert.equal(c.provincia.latin, 'HISPANIA BAETICA');
  assert.match(a.idFicticio, /^FICT·[IVXLCDM]+·[IVXLCDM]+$/);
  assert.ok(a.fecha.yearAD >= 117 && a.fecha.yearAD <= 138);
  assert.equal(a.fiction.es, 'DOCUMENTO FICTICIO — RECREACIÓN HISTÓRICA — SIN VALIDEZ OFICIAL');
  assert.equal(a.seals.length, 3);
  assert.equal(a.route[a.route.length - 1].name, 'ROMA');
});
