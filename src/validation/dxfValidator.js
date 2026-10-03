/**
 * Validador del archivo DXF generado. Vuelve a leer el archivo con un lector
 * propio (independiente del escritor) y comprueba su estructura y contenido
 * antes de ofrecerlo para descarga:
 *
 *   - pares código/valor bien formados y tipos numéricos correctos
 *   - secciones en orden, tablas con recuentos exactos, EOF final
 *   - versión ($ACADVER) y unidades ($INSUNITS en R2000)
 *   - capas y tipos de línea referenciados declarados
 *   - POLYLINE/VERTEX/SEQEND (R12) y recuentos de LWPOLYLINE (R2000)
 *   - handles únicos y propietarios existentes (R2000), $HANDSEED correcto
 *   - ida y vuelta: mismo nº de entidades por capa y misma extensión
 */

import { decodeCp1252 } from '../dxf/dxfWriter.js';
import { UNIT_INFO } from '../config/defaults.js';

const FLOAT_RANGES = [[10, 59], [110, 149], [210, 239], [460, 469], [1010, 1059]];
const INT_RANGES = [[60, 99], [160, 179], [270, 289], [370, 389], [400, 409], [420, 429], [440, 459], [1060, 1071], [290, 299]];
const inRanges = (c, ranges) => ranges.some(([a, b]) => c >= a && c <= b);
const ALLOWED_ENTITIES = new Set(['LINE', 'LWPOLYLINE', 'POLYLINE', 'VERTEX', 'SEQEND', 'CIRCLE', 'ARC', 'TEXT']);

/** Lector DXF ASCII mínimo: devuelve los pares y errores de formato. */
export function parseDXF(input) {
  const text = typeof input === 'string' ? input : decodeCp1252(input);
  const lines = text.split(/\r?\n/);
  if (lines.length && lines[lines.length - 1] === '') lines.pop();
  const errors = [];
  const pairs = [];
  if (lines.length % 2 !== 0) errors.push(`Número impar de líneas (${lines.length}): pares código/valor incompletos`);
  for (let i = 0; i + 1 < lines.length; i += 2) {
    const codeStr = lines[i].trim();
    if (!/^-?\d+$/.test(codeStr)) {
      errors.push(`Línea ${i + 1}: código de grupo no numérico «${codeStr.slice(0, 20)}»`);
      if (errors.length > 20) break;
      continue;
    }
    const code = Number(codeStr);
    const value = lines[i + 1];
    if (inRanges(code, FLOAT_RANGES) && !Number.isFinite(Number(value.trim()))) errors.push(`Línea ${i + 2}: valor real no válido «${value}» (código ${code})`);
    if (inRanges(code, INT_RANGES) && !/^\s*-?\d+\s*$/.test(value)) errors.push(`Línea ${i + 2}: valor entero no válido «${value}» (código ${code})`);
    pairs.push([code, value]);
    if (errors.length > 50) break;
  }
  return { pairs, errors, lineCount: lines.length };
}

/** Agrupa los pares en secciones y objetos (cada objeto empieza con código 0). */
function structure(pairs) {
  const sections = [];
  let cur = null;
  let obj = null;
  const errors = [];
  let eof = false;
  for (let i = 0; i < pairs.length; i++) {
    const [c, v] = pairs[i];
    if (c === 0 && v === 'SECTION') {
      if (cur) errors.push('SECTION anidada sin ENDSEC');
      const next = pairs[i + 1];
      if (!next || next[0] !== 2) errors.push('SECTION sin nombre (código 2)');
      cur = { name: next ? next[1] : '?', objects: [] };
      i++;
      obj = null;
      continue;
    }
    if (c === 0 && v === 'ENDSEC') {
      if (!cur) errors.push('ENDSEC sin SECTION');
      else sections.push(cur);
      cur = null;
      obj = null;
      continue;
    }
    if (c === 0 && v === 'EOF') {
      if (cur) errors.push('EOF dentro de una sección');
      if (i !== pairs.length - 1) errors.push('Hay contenido después de EOF');
      eof = true;
      break;
    }
    if (!cur) {
      errors.push(`Grupo fuera de sección: ${c}/${v}`);
      continue;
    }
    if (c === 0) {
      obj = { type: v, groups: [] };
      cur.objects.push(obj);
    } else if (obj) obj.groups.push([c, v]);
    else if (cur.name === 'HEADER') {
      cur.header = cur.header || [];
      cur.header.push([c, v]);
    }
  }
  if (!eof) errors.push('Falta el marcador EOF final');
  if (cur) errors.push(`Sección ${cur.name} sin cerrar`);
  return { sections, errors };
}

const first = (o, code) => {
  const g = o.groups.find(([c]) => c === code);
  return g ? g[1] : undefined;
};
const all = (o, code) => o.groups.filter(([c]) => c === code).map(([, v]) => v);

function headerVars(section) {
  const vars = {};
  const h = section?.header || [];
  let name = null;
  for (const [c, v] of h) {
    if (c === 9) {
      name = v;
      vars[name] = [];
    } else if (name) vars[name].push([c, v]);
  }
  return vars;
}

export function validateDXF(output, drawing, { version, units } = {}) {
  const checks = [];
  const add = (id, label, ok, detail, warn = false) => checks.push({ id, label, status: ok ? 'ok' : warn ? 'warn' : 'error', detail });
  const r2000 = version !== 'R12';

  // 1. Formato
  const parsed = parseDXF(output.bytes || output.text);
  add('dxf_format', 'Formato DXF ASCII bien formado', parsed.errors.length === 0,
    parsed.errors.length ? parsed.errors.slice(0, 3).join(' · ') : `${parsed.pairs.length} pares código/valor`);
  // ASCII / longitud de cadenas
  let maxLen = 0;
  for (const [, v] of parsed.pairs) if (v.length > maxLen) maxLen = v.length;
  add('dxf_strings', 'Longitud de cadenas dentro del límite', maxLen <= (r2000 ? 2049 : 255), `Cadena más larga: ${maxLen} caracteres`);

  // 2. Secciones
  const { sections, errors: sErr } = structure(parsed.pairs);
  const names = sections.map((s) => s.name);
  const expected = r2000 ? ['HEADER', 'CLASSES', 'TABLES', 'BLOCKS', 'ENTITIES', 'OBJECTS'] : ['HEADER', 'TABLES', 'BLOCKS', 'ENTITIES'];
  const orderOk = JSON.stringify(names) === JSON.stringify(expected);
  add('dxf_sections', 'Secciones completas y en orden, con EOF', sErr.length === 0 && orderOk,
    sErr.length ? sErr.slice(0, 3).join(' · ') : names.join(' → ') + ' → EOF');
  const sec = Object.fromEntries(sections.map((s) => [s.name, s]));

  // 3. Cabecera
  const vars = headerVars(sec.HEADER);
  const acadver = vars.$ACADVER?.[0]?.[1];
  const wantVer = r2000 ? 'AC1015' : 'AC1009';
  let headerOk = acadver === wantVer;
  let headerDetail = `$ACADVER ${acadver}`;
  if (r2000) {
    const insunits = Number(vars.$INSUNITS?.[0]?.[1]);
    const wantUnits = { mm: 4, cm: 5, in: 1 }[units || 'mm'];
    headerOk = headerOk && insunits === wantUnits;
    headerDetail += ` · $INSUNITS ${insunits} (${units || 'mm'})`;
  } else headerDetail += ' · R12 sin $INSUNITS (archivo en ' + (units || 'mm') + ')';
  add('dxf_header', 'Versión y unidades declaradas', headerOk, headerDetail);

  // 4. Tablas
  const tables = {};
  let tableErr = 0;
  const tObjs = sec.TABLES?.objects || [];
  for (let i = 0; i < tObjs.length; i++) {
    const o = tObjs[i];
    if (o.type === 'TABLE') {
      const name = first(o, 2);
      const count = Number(first(o, 70));
      const entries = [];
      let j = i + 1;
      while (j < tObjs.length && tObjs[j].type !== 'ENDTAB') {
        entries.push(tObjs[j]);
        j++;
      }
      if (j >= tObjs.length) tableErr++;
      if (entries.length !== count) tableErr++;
      if (entries.some((e) => e.type !== name)) tableErr++;
      tables[name] = entries;
      i = j;
    }
  }
  const needTables = r2000 ? ['VPORT', 'LTYPE', 'LAYER', 'STYLE', 'VIEW', 'UCS', 'APPID', 'DIMSTYLE', 'BLOCK_RECORD'] : ['VPORT', 'LTYPE', 'LAYER', 'STYLE', 'VIEW', 'UCS', 'APPID', 'DIMSTYLE'];
  const missingT = needTables.filter((t) => !tables[t]);
  add('dxf_tables', 'Tablas completas con recuentos exactos', tableErr === 0 && missingT.length === 0,
    missingT.length ? `Faltan: ${missingT.join(', ')}` : tableErr ? `${tableErr} incoherencias de recuento` : `${needTables.length} tablas; ${tables.LAYER.length} capas, ${tables.LTYPE.length} tipos de línea`);

  // 5. Entidades
  const eObjs = sec.ENTITIES?.objects || [];
  const layerNames = new Set((tables.LAYER || []).map((l) => first(l, 2)));
  const ltNames = new Set((tables.LTYPE || []).map((l) => String(first(l, 2)).toUpperCase()));
  ltNames.add('BYLAYER');
  ltNames.add('BYBLOCK');
  let badType = 0;
  let badLayer = 0;
  let badLt = 0;
  let polyErr = 0;
  const counts = {};
  const box = { x0: Infinity, y0: Infinity, x1: -Infinity, y1: -Infinity };
  const ext = (x, y) => {
    box.x0 = Math.min(box.x0, x);
    box.y0 = Math.min(box.y0, y);
    box.x1 = Math.max(box.x1, x);
    box.y1 = Math.max(box.y1, y);
  };
  let openCut = 0;
  for (let i = 0; i < eObjs.length; i++) {
    const o = eObjs[i];
    if (!ALLOWED_ENTITIES.has(o.type)) badType++;
    const layer = first(o, 8);
    if (!layerNames.has(layer)) badLayer++;
    const lt = first(o, 6);
    if (lt && !ltNames.has(String(lt).toUpperCase())) badLt++;
    if (o.type === 'VERTEX' || o.type === 'SEQEND') continue;
    counts[layer] = (counts[layer] || 0) + 1;
    if (o.type === 'LINE') {
      ext(+first(o, 10), +first(o, 20));
      ext(+first(o, 11), +first(o, 21));
    } else if (o.type === 'CIRCLE' || o.type === 'ARC') {
      const r = +first(o, 40);
      if (!(r > 0)) polyErr++;
      if (o.type === 'CIRCLE') {
        ext(+first(o, 10) - r, +first(o, 20) - r);
        ext(+first(o, 10) + r, +first(o, 20) + r);
      } else ext(+first(o, 10), +first(o, 20));
    } else if (o.type === 'LWPOLYLINE') {
      const n = Number(first(o, 90));
      const xs = all(o, 10);
      const ys = all(o, 20);
      if (xs.length !== n || ys.length !== n || n < 2) polyErr++;
      xs.forEach((x, k) => ext(+x, +ys[k]));
      if (layer === 'CORTE' && (Number(first(o, 70)) & 1) !== 1) openCut++;
    } else if (o.type === 'POLYLINE') {
      if (first(o, 66) === undefined) polyErr++;
      let j = i + 1;
      let nv = 0;
      while (j < eObjs.length && eObjs[j].type === 'VERTEX') {
        ext(+first(eObjs[j], 10), +first(eObjs[j], 20));
        nv++;
        j++;
      }
      if (nv < 2 || !eObjs[j] || eObjs[j].type !== 'SEQEND') polyErr++;
      if (layer === 'CORTE' && (Number(first(o, 70)) & 1) !== 1) openCut++;
    } else if (o.type === 'TEXT') {
      if (first(o, 1) === undefined || !(Number(first(o, 40)) > 0)) polyErr++;
    }
  }
  add('dxf_entities', 'Entidades válidas (tipos, capas y tipos de línea declarados)', !badType && !badLayer && !badLt && !polyErr,
    badType || badLayer || badLt || polyErr
      ? `tipos no válidos ${badType}, capas no declaradas ${badLayer}, tipos de línea no declarados ${badLt}, estructuras incorrectas ${polyErr}`
      : `${Object.values(counts).reduce((a, b) => a + b, 0)} entidades en ${Object.keys(counts).length} capas`);
  add('dxf_cut_closed', 'Polilíneas de CORTE marcadas como cerradas', openCut === 0, openCut ? `${openCut} abiertas` : 'Bandera de cierre (70 = 1) presente');

  // 6. Handles (R2000)
  if (r2000) {
    const handles = new Map();
    let dup = 0;
    const owners = [];
    for (const s of sections) {
      for (const o of s.objects) {
        const hd = first(o, 5) ?? first(o, 105);
        if (hd !== undefined) {
          if (handles.has(hd)) dup++;
          handles.set(hd, o.type);
        }
        for (const ow of all(o, 330)) owners.push(ow);
      }
    }
    const missingOwner = owners.filter((ow) => ow !== '0' && !handles.has(ow)).length;
    const seed = parseInt(vars.$HANDSEED?.[0]?.[1] || '0', 16);
    let maxH = 0;
    for (const x of handles.keys()) maxH = Math.max(maxH, parseInt(x, 16));
    add('dxf_handles', 'Handles únicos y referencias válidas', !dup && !missingOwner && seed > maxH,
      `${handles.size} handles · duplicados ${dup} · propietarios inexistentes ${missingOwner} · $HANDSEED ${seed.toString(16).toUpperCase()} > ${maxH.toString(16).toUpperCase()}`);
  }

  // 7. Ida y vuelta frente al modelo
  const expectedCounts = drawing.countByLayer();
  const diff = Object.keys({ ...expectedCounts, ...counts }).filter((l) => (expectedCounts[l] || 0) !== (counts[l] || 0) && l !== '0');
  add('dxf_roundtrip', 'Relectura idéntica al modelo (entidades por capa)', diff.length === 0,
    diff.length ? `Diferencias en: ${diff.join(', ')}` : Object.entries(counts).map(([k, v]) => `${k} ${v}`).join(' · '));
  // Extensión de vértices releída frente a la del modelo (misma regla de cálculo)
  const F = UNIT_INFO[units || 'mm'].factor;
  const mb = { x0: Infinity, y0: Infinity, x1: -Infinity, y1: -Infinity };
  const mext = (x, y) => {
    mb.x0 = Math.min(mb.x0, x * F);
    mb.y0 = Math.min(mb.y0, y * F);
    mb.x1 = Math.max(mb.x1, x * F);
    mb.y1 = Math.max(mb.y1, y * F);
  };
  for (const en of drawing.entities) {
    if (en.type === 'LINE') {
      mext(en.a[0], en.a[1]);
      mext(en.b[0], en.b[1]);
    } else if (en.type === 'CIRCLE') {
      mext(en.c[0] - en.r, en.c[1] - en.r);
      mext(en.c[0] + en.r, en.c[1] + en.r);
    } else if (en.type === 'ARC') mext(en.c[0], en.c[1]);
    else if (en.type === 'POLYLINE') for (const pt of en.pts) mext(pt[0], pt[1]);
  }
  const extOk = Number.isFinite(box.x0) && ['x0', 'y0', 'x1', 'y1'].every((k) => Math.abs(box[k] - mb[k]) < 1e-4);
  add('dxf_extents', 'Coordenadas releídas = modelo geométrico', extOk,
    Number.isFinite(box.x0) ? `${(box.x1 - box.x0).toFixed(3)} × ${(box.y1 - box.y0).toFixed(3)} ${units || 'mm'} (extensión de vértices)` : 'sin geometría');

  const errors = checks.filter((c) => c.status === 'error');
  return {
    ok: errors.length === 0, checks, errors, warnings: checks.filter((c) => c.status === 'warn'),
    info: { version: r2000 ? 'R2000 (AC1015)' : 'R12 (AC1009)', bytes: (output.bytes || output.text).length, pairs: parsed.pairs.length },
  };
}
