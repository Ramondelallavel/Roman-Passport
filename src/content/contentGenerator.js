/**
 * Generador de contenido: a partir del nombre y la procedencia crea todos los
 * textos del documento ficticio (campos, títulos, lema, itinerario, sellos y
 * marcas de ficción). Es determinista: la semilla se deriva de los datos.
 */

import { hashString, deriveRng } from './random.js';
import {
  toRoman, classicalLatin, upper, formatDate, dayOfYearToDate, MOTTOS, PARAGRAPHS, COLOPHON, FICTION_MARK,
} from './latin.js';
import { inferProvince } from './provinces.js';
import { getStyle } from '../config/styles.js';

/** Etiquetas de los campos según el idioma. */
const LABELS = {
  'la-es': {
    nombre: 'NOMBRE · NOMEN', origo: 'ORIGO · PROCEDENCIA', civitas: 'CIVITAS', provincia: 'PROVINCIA*',
    id: 'IDENTIFICADOR FICTICIO', fecha: 'FECHA DE EMISIÓN FICTICIA', dataHeader: 'NOTITIA VIATORIS',
    textHeader: 'INSCRIPTIO', routeHeader: 'ITINERARIVM', sealsHeader: 'SIGILLA FICTA', backHeader: 'NOTA BENE',
    provNote: '* PROVINCIA INFERIDA: AMBIENTACIÓN HISTÓRICA (C. 120 D.C.)', mp: 'M·P·',
  },
  la: {
    nombre: 'NOMEN', origo: 'ORIGO', civitas: 'CIVITAS', provincia: 'PROVINCIA*',
    id: 'NVMERVS FICTVS', fecha: 'DATVM FICTVM', dataHeader: 'NOTITIA VIATORIS',
    textHeader: 'INSCRIPTIO', routeHeader: 'ITINERARIVM', sealsHeader: 'SIGILLA FICTA', backHeader: 'NOTA BENE',
    provNote: '* PROVINCIA AD FABVLAM INFERTVR (CIRCA ANNVM CXX)', mp: 'M·P·',
  },
  es: {
    nombre: 'NOMBRE', origo: 'PROCEDENCIA', civitas: 'CIUDAD (CIVITAS)', provincia: 'PROVINCIA ROMANA*',
    id: 'IDENTIFICADOR FICTICIO', fecha: 'FECHA DE EMISIÓN FICTICIA', dataHeader: 'DATOS DEL VIAJERO',
    textHeader: 'INSCRIPCIÓN', routeHeader: 'ITINERARIO', sealsHeader: 'SELLOS FICTICIOS', backHeader: 'AVISO',
    provNote: '* PROVINCIA INFERIDA: AMBIENTACIÓN HISTÓRICA (C. 120 D.C.)', mp: 'MILLAS',
  },
  'en-la': {
    nombre: 'NOMEN · NAME', origo: 'ORIGO · ORIGIN', civitas: 'CIVITAS · CITY', provincia: 'PROVINCIA · PROVINCE*',
    id: 'FICTIONAL IDENTIFIER', fecha: 'FICTIONAL ISSUE DATE', dataHeader: 'NOTITIA VIATORIS',
    textHeader: 'INSCRIPTIO', routeHeader: 'ITINERARIVM', sealsHeader: 'SIGILLA FICTA', backHeader: 'NOTA BENE',
    provNote: '* INFERRED PROVINCE: HISTORICAL SETTING (C. AD 120)', mp: 'M·P·',
  },
};

/** Tipos de panel según el número de paneles. */
export function panelKinds(n) {
  const all = ['cover', 'data', 'text', 'route', 'seals', 'back'];
  return all.slice(0, n);
}

export const PANEL_NAMES = {
  cover: 'PORTADA', data: 'DATOS', text: 'INSCRIPCIÓN', route: 'ITINERARIO', seals: 'SELLOS', back: 'CONTRAPORTADA',
};

/** Semilla reproducible a partir de entrada + parámetros que afectan al contenido. */
export function contentSeed(input, config) {
  const key = JSON.stringify([
    input.nombre.trim().toLowerCase(), input.procedencia.trim().toLowerCase(), config.style, config.language,
  ]);
  return hashString(key);
}

/** Convierte un nombre de lugar desconocido a "capitales epigráficas". */
function latinizePlace(str) {
  return classicalLatin(str).replace(/[^A-Z0-9 ·\-]/g, ' ').replace(/\s+/g, ' ').trim();
}

export function generateContent(input, config) {
  const style = getStyle(config.style);
  const lang = config.language;
  const L = LABELS[lang] || LABELS['la-es'];
  const seed = contentSeed(input, config);
  const latinMode = lang !== 'es';

  // --- Nombre y procedencia ---
  const nombreUpper = upper(input.nombre);
  const nombreDisplay = latinMode ? classicalLatin(input.nombre) : nombreUpper;
  const origoDisplay = latinMode ? classicalLatin(input.procedencia) : upper(input.procedencia);

  // --- Provincia inferida ---
  const inf = inferProvince(input.procedencia);
  const prov = inf.province;
  const civitas = inf.civitas || latinizePlace(input.procedencia);
  const provinciaDisplay = prov.id === 'extra'
    ? `${prov.latin} (${inf.regio})`
    : prov.latin;
  const provinciaEs = prov.id === 'extra' ? prov.es : prov.es;

  // --- Identificador ficticio (números romanos, sin formato de pasaporte) ---
  const rngId = deriveRng(seed, 'id');
  const idA = toRoman(rngId.int(1, 39));
  const idB = toRoman(rngId.int(101, 3999));
  const idFicticio = `FICT·${idA}·${idB}`;

  // --- Fecha de emisión ficticia (reinado de Adriano, 117–138 d.C.) ---
  const rngDate = deriveRng(seed, 'date');
  const yearAD = rngDate.int(117, 138);
  const { month, day } = dayOfYearToDate(rngDate.int(0, 364));
  const fecha = formatDate(month, day, yearAD);
  const fechaDisplay = lang === 'es' ? fecha.es : fecha.latin;
  const fechaSecondary = lang === 'la-es' ? fecha.es : lang === 'en-la' ? fecha.en : null;

  // --- Lema y textos decorativos ---
  const rngMotto = deriveRng(seed, 'motto');
  const affine = MOTTOS.filter((m) => m.styles.includes(style.id));
  const motto = rngMotto.pick(affine.length ? affine : MOTTOS);

  // --- Itinerario hasta Roma (decorativo) ---
  const rngRoute = deriveRng(seed, 'route');
  const stops = [civitas, ...(inf.route || [])].filter((s, i, arr) => s && arr.indexOf(s) === i);
  if (civitas === 'ROMA') stops.splice(0, stops.length, 'ROMA', 'OSTIA');
  else if (stops[stops.length - 1] !== 'ROMA') stops.push('ROMA');
  let acc = 0;
  const route = stops.map((name, i) => {
    if (i > 0) acc += rngRoute.int(38, 190);
    return { name, mp: i === 0 ? 0 : acc, mpRoman: i === 0 ? '—' : toRoman(Math.min(acc, 3999)) };
  });

  // --- Sellos ficticios ---
  // Tres sellos distintos: origen, capital provincial (o una escala) y Roma
  const middle = route.length > 2 ? route[Math.floor(route.length / 2)].name : 'OSTIA';
  const sealCities = [civitas, prov.capital, middle, 'ROMA', 'OSTIA']
    .filter((s, i, a) => s && a.indexOf(s) === i)
    .slice(0, 3);
  const seals = sealCities.map((c, i) => ({
    ring: `SIGILLVM FICTVM · ${c} · RECREATIO HISTORICA ·`,
    center: i === 0 ? 'FICTVM' : i === 1 ? 'LVDVS' : 'FABVLA',
  }));

  const title = style.title;
  const fiction = { ...FICTION_MARK };

  const fields = [
    { key: 'nombre', label: L.nombre, value: nombreDisplay, max: 2, emphasis: true },
    { key: 'origo', label: L.origo, value: origoDisplay, max: 2 },
    { key: 'civitas', label: L.civitas, value: civitas, max: 2 },
    { key: 'provincia', label: L.provincia, value: provinciaDisplay, max: 2 },
    { key: 'id', label: L.id, value: idFicticio, max: 1 },
    { key: 'fecha', label: L.fecha, value: fechaDisplay, secondary: fechaSecondary, max: 2 },
  ];

  return {
    seed,
    language: lang,
    style: style.id,
    input: { ...input },
    nombre: nombreDisplay,
    nombreOriginal: nombreUpper,
    origo: origoDisplay,
    civitas,
    provincia: {
      latin: prov.latin,
      display: provinciaDisplay,
      es: provinciaEs,
      en: prov.en,
      matchType: inf.matchType,
      matchedKey: inf.matchedKey,
      confidence: inf.confidence,
      civitasIsCapital: !!inf.civitasIsCapital,
      note: L.provNote,
    },
    idFicticio,
    fecha,
    fechaDisplay,
    fechaSecondary,
    motto,
    paragraphs: PARAGRAPHS,
    colophon: COLOPHON,
    title,
    header: style.header,
    labels: L,
    fields,
    route,
    seals,
    fiction,
    panelKinds: panelKinds(config.panels),
  };
}

/** Resumen legible (para la ficha .txt y la interfaz). */
export function describeContent(c) {
  const lines = [
    `NOMBRE: ${c.nombre}`,
    `ORIGO / PROCEDENCIA: ${c.origo}`,
    `CIVITAS: ${c.civitas}${c.provincia.civitasIsCapital ? ' (capital provincial)' : ''}`,
    `PROVINCIA: ${c.provincia.display} — ${c.provincia.es} [inferida por ${matchTypeName(c.provincia.matchType)}; ambientación histórica c. 120 d.C.]`,
    `IDENTIFICADOR FICTICIO: ${c.idFicticio}`,
    `FECHA DE EMISIÓN FICTICIA: ${c.fecha.latin} (= ${c.fecha.es})`,
    `TEXTO DECORATIVO EN LATÍN: «${c.motto.la}» — ${c.motto.es}`,
    `ITINERARIO: ${c.route.map((r) => r.name).join(' → ')}`,
    `MARCA: ${c.fiction.es} / ${c.fiction.la}`,
  ];
  return lines.join('\n');
}

export function matchTypeName(t) {
  return {
    city: 'ciudad reconocida',
    alias: 'nombre de provincia',
    region: 'región o país',
    extra: 'territorio fuera del Imperio',
    none: 'sin coincidencias (valor por defecto)',
  }[t] || t;
}
