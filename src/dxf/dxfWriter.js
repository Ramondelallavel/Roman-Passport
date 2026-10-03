/**
 * Exportador DXF propio (ASCII), sin dependencias.
 *
 *  - R12  (AC1009): máxima compatibilidad (AutoCAD, LibreCAD, QCAD, LightBurn,
 *    RDWorks, Inkscape...). Polilíneas como POLYLINE/VERTEX/SEQEND con bulges.
 *    R12 no admite $INSUNITS ni grosores de línea: el archivo está en la unidad
 *    elegida y el grosor se asigna en el software de corte.
 *  - R2000 (AC1015): estructura completa con handles, propietarios, CLASSES y
 *    OBJECTS (diccionarios y presentaciones), LWPOLYLINE, unidades ($INSUNITS)
 *    y grosor por capa (código 370).
 *
 * Entrada: un Drawing (mm). La conversión de unidades se hace aquí.
 * Salida: { text (ASCII puro, para copiar), bytes (Uint8Array cp1252), stats }.
 */

import { UNIT_INFO } from '../config/defaults.js';
import { entityBox, emptyBox } from '../geometry/drawing.js';

// --- Codificación -----------------------------------------------------------

const CP1252_EXTRA = {
  0x20ac: 0x80, 0x201a: 0x82, 0x0192: 0x83, 0x201e: 0x84, 0x2026: 0x85, 0x2020: 0x86, 0x2021: 0x87, 0x02c6: 0x88,
  0x2030: 0x89, 0x0160: 0x8a, 0x2039: 0x8b, 0x0152: 0x8c, 0x017d: 0x8e, 0x2018: 0x91, 0x2019: 0x92, 0x201c: 0x93,
  0x201d: 0x94, 0x2022: 0x95, 0x2013: 0x96, 0x2014: 0x97, 0x02dc: 0x98, 0x2122: 0x99, 0x0161: 0x9a, 0x203a: 0x9b,
  0x0153: 0x9c, 0x017e: 0x9e, 0x0178: 0x9f,
};
const CP1252_REVERSE = Object.fromEntries(Object.entries(CP1252_EXTRA).map(([u, b]) => [b, Number(u)]));

function cp1252Byte(code) {
  if (code < 0x80) return code;
  if (code >= 0xa0 && code <= 0xff) return code;
  return CP1252_EXTRA[code] ?? -1;
}

/** Decodifica bytes cp1252 a texto (usado por el validador). */
export function decodeCp1252(bytes) {
  let out = '';
  const CHUNK = 8192;
  for (let i = 0; i < bytes.length; i += CHUNK) {
    const part = bytes.subarray(i, Math.min(bytes.length, i + CHUNK));
    const codes = new Array(part.length);
    for (let j = 0; j < part.length; j++) {
      const b = part[j];
      codes[j] = b >= 0x80 && b < 0xa0 ? CP1252_REVERSE[b] ?? 0xfffd : b;
    }
    out += String.fromCharCode.apply(null, codes);
  }
  return out;
}

/** Valor de texto DXF: sin saltos de línea; fuera de cp1252 → \U+XXXX. */
function sanitizeText(str) {
  let out = '';
  for (const ch of String(str).replace(/[\r\n]+/g, ' ')) {
    const code = ch.codePointAt(0);
    if (code < 0x20) continue;
    if (cp1252Byte(code) >= 0) out += ch;
    else out += code > 0xffff ? '?' : `\\U+${code.toString(16).toUpperCase().padStart(4, '0')}`;
  }
  return out;
}

function toBytes(text) {
  const bytes = new Uint8Array(text.length);
  for (let i = 0; i < text.length; i++) {
    const b = cp1252Byte(text.charCodeAt(i));
    bytes[i] = b >= 0 ? b : 0x3f;
  }
  return bytes;
}

/** Versión 100 % ASCII (para el portapapeles): no-ASCII → \U+XXXX. */
function toAscii(text) {
  return text.replace(/[^\x00-\x7f]/g, (c) => `\\U+${c.charCodeAt(0).toString(16).toUpperCase().padStart(4, '0')}`);
}

// --- Utilidades de formato ---------------------------------------------------

function num(v) {
  if (!Number.isFinite(v)) throw new Error(`Valor numérico no válido en DXF: ${v}`);
  let s = v.toFixed(6);
  if (s.includes('.')) s = s.replace(/0+$/, '').replace(/\.$/, '.0');
  if (s === '-0.0') s = '0.0';
  return s;
}

/** Grosores de línea válidos en DXF (centésimas de mm). */
const LINEWEIGHTS = [0, 5, 9, 13, 15, 18, 20, 25, 30, 35, 40, 50, 53, 60, 70, 80, 90, 100, 106, 120, 140, 158, 200, 211];
export function lineweightCode(mm) {
  const v = Math.round(mm * 100);
  let best = LINEWEIGHTS[0];
  for (const lw of LINEWEIGHTS) if (Math.abs(lw - v) < Math.abs(best - v)) best = lw;
  return best;
}

class GroupWriter {
  constructor() {
    this.lines = [];
  }
  g(code, value) {
    this.lines.push(String(code).padStart(3, ' '), typeof value === 'number' ? num(value) : String(value));
    return this;
  }
  i(code, value) {
    this.lines.push(String(code).padStart(3, ' '), String(Math.round(value)));
    return this;
  }
  s(code, value) {
    this.lines.push(String(code).padStart(3, ' '), sanitizeText(value));
    return this;
  }
  toString() {
    return `${this.lines.join('\r\n')}\r\n`;
  }
}

// --- Escritor -----------------------------------------------------------------

export function writeDXF(drawing, opts = {}) {
  const version = opts.version === 'R12' ? 'R12' : 'R2000';
  const unit = UNIT_INFO[opts.units || 'mm'] || UNIT_INFO.mm;
  const F = unit.factor;
  const r2000 = version === 'R2000';
  const w = new GroupWriter();
  let handleSeed = 1;
  const H = () => (handleSeed++).toString(16).toUpperCase();

  // Extensiones (en unidades de salida)
  const box = emptyBox();
  for (const e of drawing.entities) entityBox(e, box);
  if (!Number.isFinite(box.x0)) Object.assign(box, { x0: 0, y0: 0, x1: 1, y1: 1 });
  const ext = { x0: box.x0 * F, y0: box.y0 * F, x1: box.x1 * F, y1: box.y1 * F };

  // Handles reservados (R2000)
  const h = {};
  if (r2000) {
    for (const k of ['root', 'groupDict', 'layoutDict', 'mlineDict', 'plotDict', 'placeholder', 'layoutModel', 'layoutPaper', 'mlineStd',
      'tVport', 'tLtype', 'tLayer', 'tStyle', 'tView', 'tUcs', 'tAppid', 'tDimstyle', 'tBlockRecord',
      'vpActive', 'ltByBlock', 'ltByLayer', 'ltContinuous', 'styleStd', 'appAcad', 'dimStd',
      'brModel', 'brPaper', 'blkModel', 'endModel', 'blkPaper', 'endPaper']) h[k] = H();
  }
  const linetypes = drawing.linetypes || [];
  const ltHandles = linetypes.map(() => (r2000 ? H() : null));
  const layers = [{ name: '0', color: 7, linetype: 'CONTINUOUS', lineweight: 0.25, plot: true, on: true }, ...drawing.layers.filter((l) => l.name !== '0')];
  const layerHandles = layers.map(() => (r2000 ? H() : null));
  const entityHandles = drawing.entities.map(() => (r2000 ? H() : null));
  const handseed = r2000 ? H() : null;

  const ltName = (n) => {
    if (!r2000) return n.toUpperCase();
    if (n.toUpperCase() === 'CONTINUOUS') return 'Continuous';
    return n;
  };

  // ---------------- HEADER ----------------
  w.g(0, 'SECTION').g(2, 'HEADER');
  w.g(9, '$ACADVER').g(1, r2000 ? 'AC1015' : 'AC1009');
  if (r2000) w.g(9, '$ACADMAINTVER').i(70, 6);
  w.g(9, '$DWGCODEPAGE').g(3, 'ANSI_1252');
  w.g(9, '$INSBASE').g(10, 0).g(20, 0).g(30, 0);
  w.g(9, '$EXTMIN').g(10, ext.x0).g(20, ext.y0).g(30, 0);
  w.g(9, '$EXTMAX').g(10, ext.x1).g(20, ext.y1).g(30, 0);
  w.g(9, '$LIMMIN').g(10, ext.x0).g(20, ext.y0);
  w.g(9, '$LIMMAX').g(10, ext.x1).g(20, ext.y1);
  w.g(9, '$ORTHOMODE').i(70, 0);
  w.g(9, '$LTSCALE').g(40, 1);
  w.g(9, '$TEXTSIZE').g(40, 2.5 * F);
  w.g(9, '$TEXTSTYLE').g(7, r2000 ? 'Standard' : 'STANDARD');
  w.g(9, '$CLAYER').g(8, '0');
  w.g(9, '$CELTYPE').g(6, r2000 ? 'ByLayer' : 'BYLAYER');
  w.g(9, '$CECOLOR').i(62, 256);
  w.g(9, '$LUNITS').i(70, 2);
  w.g(9, '$LUPREC').i(70, 4);
  w.g(9, '$AUNITS').i(70, 0);
  w.g(9, '$AUPREC').i(70, 2);
  w.g(9, '$PDMODE').i(70, 0);
  w.g(9, '$PDSIZE').g(40, 0);
  if (r2000) {
    w.g(9, '$CELWEIGHT').i(370, -1);
    w.g(9, '$HANDSEED').g(5, handseed);
    w.g(9, '$TILEMODE').i(70, 1);
    w.g(9, '$PSLTSCALE').i(70, 1);
    w.g(9, '$CMLSTYLE').g(2, 'Standard');
    w.g(9, '$MEASUREMENT').i(70, unit.measurement);
    w.g(9, '$LWDISPLAY').i(290, 1);
    w.g(9, '$INSUNITS').i(70, unit.insunits);
    w.g(9, '$PSTYLEMODE').i(290, 1);
    w.g(9, '$EXTNAMES').i(290, 1);
  } else {
    w.g(9, '$HANDLING').i(70, 0);
  }
  w.g(0, 'ENDSEC');

  // ---------------- CLASSES (R2000) ----------------
  if (r2000) {
    w.g(0, 'SECTION').g(2, 'CLASSES');
    for (const [dxfName, cpp] of [['ACDBDICTIONARYWDFLT', 'AcDbDictionaryWithDefault'], ['ACDBPLACEHOLDER', 'AcDbPlaceHolder'], ['LAYOUT', 'AcDbLayout']]) {
      w.g(0, 'CLASS').g(1, dxfName).g(2, cpp).g(3, 'ObjectDBX Classes').i(90, 0).i(280, 0).i(281, 0);
    }
    w.g(0, 'ENDSEC');
  }

  // ---------------- TABLES ----------------
  w.g(0, 'SECTION').g(2, 'TABLES');
  const table = (name, handle, count, extraSubclass = null) => {
    w.g(0, 'TABLE').g(2, name);
    if (r2000) {
      w.g(5, handle).g(330, '0').g(100, 'AcDbSymbolTable');
    }
    w.i(70, count);
    if (r2000 && extraSubclass) w.g(100, extraSubclass);
  };
  const record = (type, handle, owner, subclass) => {
    w.g(0, type);
    if (r2000) {
      w.g(type === 'DIMSTYLE' ? 105 : 5, handle).g(330, owner).g(100, 'AcDbSymbolTableRecord').g(100, subclass);
    }
  };

  // VPORT: vista inicial ajustada a la extensión del dibujo
  table('VPORT', h.tVport, 1);
  record('VPORT', h.vpActive, h.tVport, 'AcDbViewportTableRecord');
  const vw = Math.max(1, ext.x1 - ext.x0);
  const vh = Math.max(1, ext.y1 - ext.y0);
  w.g(2, r2000 ? '*Active' : '*ACTIVE').i(70, 0)
    .g(10, 0).g(20, 0).g(11, 1).g(21, 1)
    .g(12, (ext.x0 + ext.x1) / 2).g(22, (ext.y0 + ext.y1) / 2)
    .g(13, 0).g(23, 0).g(14, 10 * F).g(24, 10 * F).g(15, 10 * F).g(25, 10 * F)
    .g(16, 0).g(26, 0).g(36, 1).g(17, 0).g(27, 0).g(37, 0)
    .g(40, Math.max(vh * 1.15, (vw * 1.15) / 1.6)).g(41, 1.6).g(42, 50).g(43, 0).g(44, 0).g(50, 0).g(51, 0)
    .i(71, 0).i(72, 1000).i(73, 1).i(74, 3).i(75, 0).i(76, 0).i(77, 0).i(78, 0);
  if (r2000) w.i(281, 0).i(65, 1).g(146, 0);
  w.g(0, 'ENDTAB');

  // LTYPE
  table('LTYPE', h.tLtype, (r2000 ? 3 : 1) + linetypes.length);
  const simpleLt = (name, handle) => {
    record('LTYPE', handle, h.tLtype, 'AcDbLinetypeTableRecord');
    w.g(2, name).i(70, 0).g(3, name === 'Continuous' || name === 'CONTINUOUS' ? 'Solid line' : '').i(72, 65).i(73, 0).g(40, 0);
  };
  if (r2000) {
    simpleLt('ByBlock', h.ltByBlock);
    simpleLt('ByLayer', h.ltByLayer);
    simpleLt('Continuous', h.ltContinuous);
  } else {
    // En R12 BYBLOCK/BYLAYER son implícitos: sólo se declara CONTINUOUS
    simpleLt('CONTINUOUS', null);
  }
  linetypes.forEach((lt, i) => {
    record('LTYPE', ltHandles[i], h.tLtype, 'AcDbLinetypeTableRecord');
    const pat = lt.pattern.map((v) => v * F);
    const total = pat.reduce((a, b) => a + Math.abs(b), 0);
    w.g(2, ltName(lt.name)).i(70, 0).s(3, lt.description || '').i(72, 65).i(73, pat.length).g(40, total);
    for (const v of pat) {
      w.g(49, v);
      if (r2000) w.i(74, 0);
    }
  });
  w.g(0, 'ENDTAB');

  // LAYER
  table('LAYER', h.tLayer, layers.length);
  layers.forEach((l, i) => {
    record('LAYER', layerHandles[i], h.tLayer, 'AcDbLayerTableRecord');
    const color = l.on === false ? -Math.abs(l.color) : Math.abs(l.color);
    w.g(2, l.name).i(70, 0).i(62, color).g(6, ltName(l.linetype || 'CONTINUOUS'));
    if (r2000) {
      if (l.plot === false) w.i(290, 0);
      w.i(370, lineweightCode(l.lineweight ?? 0.25));
      w.g(390, h.placeholder);
    }
  });
  w.g(0, 'ENDTAB');

  // STYLE
  table('STYLE', h.tStyle, 1);
  record('STYLE', h.styleStd, h.tStyle, 'AcDbTextStyleTableRecord');
  w.g(2, r2000 ? 'Standard' : 'STANDARD').i(70, 0).g(40, 0).g(41, 1).g(50, 0).i(71, 0).g(42, 2.5 * F).g(3, 'txt').g(4, '');
  w.g(0, 'ENDTAB');

  // VIEW, UCS
  table('VIEW', h.tView, 0);
  w.g(0, 'ENDTAB');
  table('UCS', h.tUcs, 0);
  w.g(0, 'ENDTAB');

  // APPID
  table('APPID', h.tAppid, 1);
  record('APPID', h.appAcad, h.tAppid, 'AcDbRegAppTableRecord');
  w.g(2, 'ACAD').i(70, 0);
  w.g(0, 'ENDTAB');

  // DIMSTYLE
  table('DIMSTYLE', h.tDimstyle, 1, 'AcDbDimStyleTable');
  record('DIMSTYLE', h.dimStd, h.tDimstyle, 'AcDbDimStyleTableRecord');
  w.g(2, r2000 ? 'Standard' : 'STANDARD').i(70, 0).g(3, '').g(4, '');
  if (!r2000) w.g(5, '').g(6, '').g(7, '');
  w.g(40, 1).g(41, 2.5 * F).g(42, 0.625 * F).g(43, 3.75 * F).g(44, 1.25 * F).g(45, 0).g(46, 0).g(47, 0).g(48, 0)
    .g(140, 2.5 * F).g(141, 2.5 * F).g(142, 0).g(143, 0.03937007874).g(144, 1).g(145, 0).g(146, 1).g(147, 0.625 * F);
  w.i(71, 0).i(72, 0).i(73, 0).i(74, 0).i(75, 0).i(76, 0).i(77, 1).i(78, 8);
  w.i(170, 0).i(171, 3).i(172, 1).i(173, 0).i(174, 0).i(175, 0).i(176, 0).i(177, 0).i(178, 0);
  if (r2000) {
    w.i(179, 2).i(271, 2).i(272, 2).i(273, 2).i(274, 3).i(275, 0).i(276, 0).i(277, 2).i(278, 44).i(279, 0)
      .i(280, 0).i(281, 0).i(282, 0).i(283, 0).i(284, 8).i(285, 0).i(286, 0).i(288, 0).i(289, 3).i(371, -2).i(372, -2);
  }
  w.g(0, 'ENDTAB');

  // BLOCK_RECORD (R2000)
  if (r2000) {
    table('BLOCK_RECORD', h.tBlockRecord, 2);
    record('BLOCK_RECORD', h.brModel, h.tBlockRecord, 'AcDbBlockTableRecord');
    w.g(2, '*Model_Space').g(340, h.layoutModel);
    record('BLOCK_RECORD', h.brPaper, h.tBlockRecord, 'AcDbBlockTableRecord');
    w.g(2, '*Paper_Space').g(340, h.layoutPaper);
    w.g(0, 'ENDTAB');
  }
  w.g(0, 'ENDSEC');

  // ---------------- BLOCKS ----------------
  w.g(0, 'SECTION').g(2, 'BLOCKS');
  if (r2000) {
    for (const [blk, end, br, name] of [[h.blkModel, h.endModel, h.brModel, '*Model_Space'], [h.blkPaper, h.endPaper, h.brPaper, '*Paper_Space']]) {
      w.g(0, 'BLOCK').g(5, blk).g(330, br).g(100, 'AcDbEntity').g(8, '0').g(100, 'AcDbBlockBegin')
        .g(2, name).i(70, 0).g(10, 0).g(20, 0).g(30, 0).g(3, name).g(1, '');
      w.g(0, 'ENDBLK').g(5, end).g(330, br).g(100, 'AcDbEntity').g(8, '0').g(100, 'AcDbBlockEnd');
    }
  }
  w.g(0, 'ENDSEC');

  // ---------------- ENTITIES ----------------
  w.g(0, 'SECTION').g(2, 'ENTITIES');
  const stats = { LINE: 0, POLYLINE: 0, CIRCLE: 0, ARC: 0, TEXT: 0, vertices: 0 };
  drawing.entities.forEach((e, idx) => {
    const head = (type) => {
      w.g(0, type);
      if (r2000) w.g(5, entityHandles[idx]).g(330, h.brModel).g(100, 'AcDbEntity');
      w.g(8, e.layer);
      if (e.linetype && e.linetype.toUpperCase() !== 'BYLAYER') w.g(6, ltName(e.linetype));
      if (e.color) w.i(62, e.color);
    };
    const X = (v) => v * F;
    switch (e.type) {
      case 'LINE':
        head('LINE');
        if (r2000) w.g(100, 'AcDbLine');
        w.g(10, X(e.a[0])).g(20, X(e.a[1])).g(30, 0).g(11, X(e.b[0])).g(21, X(e.b[1])).g(31, 0);
        stats.LINE++;
        break;
      case 'CIRCLE':
        head('CIRCLE');
        if (r2000) w.g(100, 'AcDbCircle');
        w.g(10, X(e.c[0])).g(20, X(e.c[1])).g(30, 0).g(40, X(e.r));
        stats.CIRCLE++;
        break;
      case 'ARC':
        head('ARC');
        if (r2000) w.g(100, 'AcDbCircle');
        w.g(10, X(e.c[0])).g(20, X(e.c[1])).g(30, 0).g(40, X(e.r));
        if (r2000) w.g(100, 'AcDbArc');
        w.g(50, e.a0).g(51, e.a1);
        stats.ARC++;
        break;
      case 'POLYLINE': {
        const n = e.pts.length;
        if (r2000) {
          head('LWPOLYLINE');
          w.g(100, 'AcDbPolyline').i(90, n).i(70, e.closed ? 1 : 0).g(43, 0);
          for (let i = 0; i < n; i++) {
            w.g(10, X(e.pts[i][0])).g(20, X(e.pts[i][1]));
            const b = e.bulges ? e.bulges[i] : 0;
            if (b) w.g(42, b);
          }
        } else {
          head('POLYLINE');
          w.i(66, 1).g(10, 0).g(20, 0).g(30, 0).i(70, e.closed ? 1 : 0);
          for (let i = 0; i < n; i++) {
            w.g(0, 'VERTEX').g(8, e.layer).g(10, X(e.pts[i][0])).g(20, X(e.pts[i][1])).g(30, 0);
            const b = e.bulges ? e.bulges[i] : 0;
            if (b) w.g(42, b);
          }
          w.g(0, 'SEQEND').g(8, e.layer);
        }
        stats.POLYLINE++;
        stats.vertices += n;
        break;
      }
      case 'TEXT': {
        head('TEXT');
        if (r2000) w.g(100, 'AcDbText');
        const fit = e.halign === 5 && e.p2;
        const aligned = !fit && (e.halign || e.valign);
        const p = e.p;
        w.g(10, X(p[0])).g(20, X(p[1])).g(30, 0).g(40, X(e.h)).s(1, e.text);
        if (e.rot) w.g(50, e.rot);
        if (e.wf && e.wf !== 1) w.g(41, e.wf);
        if (e.oblique) w.g(51, e.oblique);
        w.g(7, r2000 ? 'Standard' : 'STANDARD');
        if (fit) {
          w.i(72, 5).g(11, X(e.p2[0])).g(21, X(e.p2[1])).g(31, 0);
        } else if (aligned) {
          if (e.halign) w.i(72, e.halign);
          w.g(11, X(p[0])).g(21, X(p[1])).g(31, 0);
        }
        if (r2000) w.g(100, 'AcDbText');
        if (!fit && e.valign) w.i(73, e.valign);
        stats.TEXT++;
        break;
      }
      default:
        throw new Error(`Tipo de entidad no soportado: ${e.type}`);
    }
  });
  w.g(0, 'ENDSEC');

  // ---------------- OBJECTS (R2000) ----------------
  if (r2000) {
    w.g(0, 'SECTION').g(2, 'OBJECTS');
    w.g(0, 'DICTIONARY').g(5, h.root).g(330, '0').g(100, 'AcDbDictionary').i(281, 1)
      .g(3, 'ACAD_GROUP').g(350, h.groupDict)
      .g(3, 'ACAD_LAYOUT').g(350, h.layoutDict)
      .g(3, 'ACAD_MLINESTYLE').g(350, h.mlineDict)
      .g(3, 'ACAD_PLOTSTYLENAME').g(350, h.plotDict);
    w.g(0, 'DICTIONARY').g(5, h.groupDict).g(330, h.root).g(100, 'AcDbDictionary').i(281, 1);
    w.g(0, 'DICTIONARY').g(5, h.layoutDict).g(330, h.root).g(100, 'AcDbDictionary').i(281, 1)
      .g(3, 'Layout1').g(350, h.layoutPaper).g(3, 'Model').g(350, h.layoutModel);
    w.g(0, 'DICTIONARY').g(5, h.mlineDict).g(330, h.root).g(100, 'AcDbDictionary').i(281, 1).g(3, 'Standard').g(350, h.mlineStd);
    w.g(0, 'ACDBDICTIONARYWDFLT').g(5, h.plotDict).g(330, h.root).g(100, 'AcDbDictionary').i(281, 1)
      .g(3, 'Normal').g(350, h.placeholder).g(100, 'AcDbDictionaryWithDefault').g(340, h.placeholder);
    w.g(0, 'ACDBPLACEHOLDER').g(5, h.placeholder).g(330, h.plotDict);
    const layout = (handle, name, flag, tab, br) => {
      w.g(0, 'LAYOUT').g(5, handle).g(330, h.layoutDict).g(100, 'AcDbPlotSettings')
        .g(1, '').g(4, 'A3').g(6, '').g(40, 7.5).g(41, 20).g(42, 7.5).g(43, 20).g(44, 420).g(45, 297)
        .g(46, 0).g(47, 0).g(48, 0).g(49, 0).g(140, 0).g(141, 0).g(142, 1).g(143, 1)
        .i(70, flag).i(72, 1).i(73, 0).i(74, 5).g(7, '').i(75, 16).i(76, 0).i(77, 2).i(78, 300).g(147, 1).g(148, 0).g(149, 0)
        .g(100, 'AcDbLayout').g(1, name).i(70, 1).i(71, tab)
        .g(10, 0).g(20, 0).g(11, 420).g(21, 297).g(12, 0).g(22, 0).g(32, 0)
        .g(14, ext.x0).g(24, ext.y0).g(34, 0).g(15, ext.x1).g(25, ext.y1).g(35, 0)
        .g(146, 0).g(13, 0).g(23, 0).g(33, 0).g(16, 1).g(26, 0).g(36, 0).g(17, 0).g(27, 1).g(37, 0).i(76, 1).g(330, br);
    };
    layout(h.layoutModel, 'Model', 1024, 0, h.brModel);
    layout(h.layoutPaper, 'Layout1', 0, 1, h.brPaper);
    w.g(0, 'MLINESTYLE').g(5, h.mlineStd).g(102, '{ACAD_REACTORS').g(330, h.mlineDict).g(102, '}').g(330, h.mlineDict)
      .g(100, 'AcDbMlineStyle').g(2, 'Standard').i(70, 0).g(3, '').i(62, 256).g(51, 90).g(52, 90).i(71, 2)
      .g(49, 0.5).i(62, 256).g(6, 'BYLAYER').g(49, -0.5).i(62, 256).g(6, 'BYLAYER');
    w.g(0, 'ENDSEC');
  }
  w.g(0, 'EOF');

  const raw = w.toString();
  return {
    version,
    acadver: r2000 ? 'AC1015' : 'AC1009',
    units: opts.units || 'mm',
    text: toAscii(raw),
    bytes: toBytes(raw),
    stats: { ...stats, entities: drawing.entities.length, layers: layers.length, handseed },
    extents: ext,
  };
}
