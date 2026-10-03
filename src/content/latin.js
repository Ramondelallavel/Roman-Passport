/**
 * Utilidades de latín epigráfico: números romanos, calendario romano,
 * ortografía clásica (U→V, J→I) y repertorio de lemas decorativos.
 */

const ROMAN = [
  [1000, 'M'], [900, 'CM'], [500, 'D'], [400, 'CD'], [100, 'C'], [90, 'XC'],
  [50, 'L'], [40, 'XL'], [10, 'X'], [9, 'IX'], [5, 'V'], [4, 'IV'], [1, 'I'],
];

export function toRoman(n) {
  if (!Number.isInteger(n) || n < 1 || n > 3999) throw new RangeError(`Número romano fuera de rango: ${n}`);
  let out = '';
  for (const [v, s] of ROMAN) {
    while (n >= v) {
      out += s;
      n -= v;
    }
  }
  return out;
}

/** Elimina diacríticos (á→a, ñ→n...). */
export function stripDiacritics(str) {
  return str.normalize('NFD').replace(/[̀-ͯ]/g, '');
}

/** Normaliza para comparar: minúsculas, sin acentos, sin signos. */
export function normalizeKey(str) {
  return stripDiacritics(String(str).toLowerCase())
    .replace(/[^a-z0-9]+/g, ' ')
    .trim()
    .replace(/\s+/g, ' ');
}

/** Mayúsculas conservando acentos y eñes (para textos en castellano). */
export function upper(str) {
  return String(str).toLocaleUpperCase('es-ES');
}

/**
 * Ortografía epigráfica clásica: mayúsculas, sin diacríticos,
 * U→V, J→I, W→VV (como en las inscripciones latinas).
 */
export function classicalLatin(str) {
  return stripDiacritics(String(str).toUpperCase())
    .replace(/U/g, 'V')
    .replace(/J/g, 'I')
    .replace(/W/g, 'VV');
}

// --- Calendario romano -------------------------------------------------------

const MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
// Nonas el día 7 en marzo, mayo, julio y octubre; el 5 en el resto. Idus = nonas + 8.
const NONES = [5, 5, 7, 5, 7, 5, 7, 5, 5, 7, 5, 5];
const LATIN_MONTHS = ['IAN.', 'FEB.', 'MART.', 'APR.', 'MAI.', 'IVN.', 'IVL.', 'AVG.', 'SEPT.', 'OCT.', 'NOV.', 'DEC.'];
const ES_MONTHS = ['ENERO', 'FEBRERO', 'MARZO', 'ABRIL', 'MAYO', 'JUNIO', 'JULIO', 'AGOSTO', 'SEPTIEMBRE', 'OCTUBRE', 'NOVIEMBRE', 'DICIEMBRE'];
const EN_MONTHS = ['JANUARY', 'FEBRUARY', 'MARCH', 'APRIL', 'MAY', 'JUNE', 'JULY', 'AUGUST', 'SEPTEMBER', 'OCTOBER', 'NOVEMBER', 'DECEMBER'];

/** Día del año (0..364, año no bisiesto) → {month (0..11), day (1..31)}. */
export function dayOfYearToDate(doy) {
  let m = 0;
  while (doy >= MONTH_DAYS[m]) {
    doy -= MONTH_DAYS[m];
    m++;
  }
  return { month: m, day: doy + 1 };
}

/**
 * Fecha en notación romana (cuenta regresiva a Kalendas, Nonas o Idus).
 * Ej.: 26 de abril → "A.D. VI KAL. MAI."
 */
export function romanDate(month, day) {
  const nones = NONES[month];
  const ides = nones + 8;
  const M = LATIN_MONTHS[month];
  const NEXT = LATIN_MONTHS[(month + 1) % 12];
  if (day === 1) return `KAL. ${M}`;
  if (day < nones) return day === nones - 1 ? `PRID. NON. ${M}` : `A.D. ${toRoman(nones - day + 1)} NON. ${M}`;
  if (day === nones) return `NON. ${M}`;
  if (day < ides) return day === ides - 1 ? `PRID. ID. ${M}` : `A.D. ${toRoman(ides - day + 1)} ID. ${M}`;
  if (day === ides) return `ID. ${M}`;
  const len = MONTH_DAYS[month];
  if (day === len) return `PRID. KAL. ${NEXT}`;
  return `A.D. ${toRoman(len - day + 2)} KAL. ${NEXT}`;
}

/** Año ab Urbe condita a partir del año d.C. */
export function aucFromAD(year) {
  return year + 753;
}

export function formatDate(month, day, yearAD) {
  const auc = aucFromAD(yearAD);
  return {
    latin: `${romanDate(month, day)} ${toRoman(auc)} A.V.C.`,
    latinShort: romanDate(month, day),
    aucRoman: toRoman(auc),
    es: `${day} DE ${ES_MONTHS[month]} DEL AÑO ${yearAD} D.C.`,
    en: `${day} ${EN_MONTHS[month]} AD ${yearAD}`,
    yearAD,
    auc,
    month: month + 1,
    day,
  };
}

// --- Lemas y textos decorativos ----------------------------------------------

/** Lemas latinos con traducción. `styles` indica afinidad con cada estilo. */
export const MOTTOS = [
  { la: 'CIVIS ROMANVS SVM', es: 'SOY CIUDADANO ROMANO', en: 'I AM A ROMAN CITIZEN', src: 'CICERO', styles: ['marmol', 'senado', 'pergamino'] },
  { la: 'FESTINA LENTE', es: 'APRESÚRATE DESPACIO', en: 'MAKE HASTE SLOWLY', src: 'SVETONIVS', styles: ['marmol', 'pergamino', 'tabula'] },
  { la: 'PER ASPERA AD ASTRA', es: 'POR LO ÁSPERO HACIA LAS ESTRELLAS', en: 'THROUGH HARDSHIPS TO THE STARS', src: 'SENECA', styles: ['militar', 'pergamino'] },
  { la: 'VIA TRITA VIA TVTA', es: 'CAMINO TRILLADO, CAMINO SEGURO', en: 'A BEATEN PATH IS A SAFE PATH', src: 'PROVERBIVM', styles: ['tabula', 'marmol'] },
  { la: 'NAVIGARE NECESSE EST', es: 'NAVEGAR ES NECESARIO', en: 'TO SAIL IS NECESSARY', src: 'POMPEIVS', styles: ['tabula', 'militar'] },
  { la: 'SOLVITVR AMBVLANDO', es: 'SE RESUELVE CAMINANDO', en: 'IT IS SOLVED BY WALKING', src: 'DIOGENES', styles: ['tabula', 'pergamino'] },
  { la: 'FORTES FORTVNA IVVAT', es: 'LA FORTUNA AYUDA A LOS VALIENTES', en: 'FORTUNE FAVOURS THE BRAVE', src: 'TERENTIVS', styles: ['militar'] },
  { la: 'SI VIS PACEM PARA BELLVM', es: 'SI QUIERES LA PAZ, PREPARA LA GUERRA', en: 'IF YOU WANT PEACE, PREPARE FOR WAR', src: 'VEGETIVS', styles: ['militar'] },
  { la: 'SALVS POPVLI SVPREMA LEX ESTO', es: 'LA SALUD DEL PUEBLO SEA LA LEY SUPREMA', en: 'LET THE GOOD OF THE PEOPLE BE THE SUPREME LAW', src: 'CICERO', styles: ['senado'] },
  { la: 'SENATVS POPVLVSQVE ROMANVS', es: 'EL SENADO Y EL PUEBLO ROMANO', en: 'THE SENATE AND PEOPLE OF ROME', src: 'FORMVLA', styles: ['senado', 'marmol'] },
  { la: 'VERBA VOLANT SCRIPTA MANENT', es: 'LAS PALABRAS VUELAN, LO ESCRITO PERMANECE', en: 'SPOKEN WORDS FLY, WRITTEN ONES REMAIN', src: 'PROVERBIVM', styles: ['pergamino', 'tabula'] },
  { la: 'DVM SPIRO SPERO', es: 'MIENTRAS RESPIRO, ESPERO', en: 'WHILE I BREATHE, I HOPE', src: 'CICERO', styles: ['pergamino', 'marmol'] },
  { la: 'OMNES VIAE ROMAM DVCVNT', es: 'TODOS LOS CAMINOS LLEVAN A ROMA', en: 'ALL ROADS LEAD TO ROME', src: 'PROVERBIVM', styles: ['tabula', 'marmol', 'senado'] },
];

/** Párrafo decorativo: refuerza explícitamente el carácter ficticio. */
export const PARAGRAPHS = [
  {
    la: 'HAEC TESSERA FICTA LVDIS ET MEMORIAE ANTIQVITATIS DICATA EST NEC VLLAM AVCTORITATEM PVBLICAM HABET',
    es: 'ESTA TÉSERA FICTICIA ESTÁ DEDICADA AL JUEGO Y A LA MEMORIA DE LA ANTIGÜEDAD Y NO TIENE AUTORIDAD PÚBLICA ALGUNA',
    en: 'THIS FICTIONAL TOKEN IS DEDICATED TO GAMES AND TO THE MEMORY OF ANTIQUITY AND HOLDS NO PUBLIC AUTHORITY',
  },
  {
    la: 'VIATOR PERGE IN PACE PER VIAS IMPERII',
    es: 'VIAJERO, SIGUE EN PAZ POR LAS CALZADAS DEL IMPERIO',
    en: 'TRAVELLER, GO IN PEACE ALONG THE ROADS OF THE EMPIRE',
  },
];

export const COLOPHON = {
  la: 'SCRIPTVM IN OFFICINA FABVLARVM',
  es: 'ESCRITO EN EL TALLER DE LAS FÁBULAS',
  en: 'WRITTEN IN THE WORKSHOP OF TALES',
};

/** Marca de ficción obligatoria. */
export const FICTION_MARK = {
  es: 'DOCUMENTO FICTICIO — RECREACIÓN HISTÓRICA — SIN VALIDEZ OFICIAL',
  la: 'DOCVMENTVM FICTVM — SINE VALORE OFFICIALI',
  en: 'FICTIONAL DOCUMENT — HISTORICAL REENACTMENT — NO OFFICIAL VALIDITY',
};
