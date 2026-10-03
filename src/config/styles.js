/**
 * Definición de los cinco estilos. Cada estilo decide los motivos decorativos
 * (cenefa, emblema, columnas...), los títulos latinos y la paleta con la que se
 * simula el material en la vista previa. La geometría exportada no depende de
 * los colores: sólo de los motivos.
 */

export const STYLES = {
  marmol: {
    id: 'marmol',
    name: 'Mármol romano',
    description: 'Greca (meandro), columnas jónicas y águila dentro de corona de laurel.',
    title: { la: ['TESSERA', 'ITINERIS'], es: 'CÉDULA DE VIAJE ROMANA FICTICIA', en: 'FICTIONAL ROMAN TRAVEL TOKEN' },
    header: 'IMPERIVM ROMANVM',
    band: 'meander',
    cornerOrnament: 'rosette',
    emblem: 'eagleWreath',
    columns: 'ionic',
    divider: 'hedera',
    material: { base: '#e9e7e1', vein: '#b9b6ae', ink: '#33404c', edge: '#8d8a84', accent: '#6b7a86' },
  },
  pergamino: {
    id: 'pergamino',
    name: 'Pergamino',
    description: 'Marco de esquinas cóncavas con hojas de hiedra y corona de laurel.',
    title: { la: ['LIBELLVS', 'ITINERIS'], es: 'LIBRILLO DE VIAJE ROMANO FICTICIO', en: 'FICTIONAL ROMAN TRAVEL BOOKLET' },
    header: 'PROVINCIAE IMPERII',
    band: 'concave',
    cornerOrnament: 'hedera',
    emblem: 'eagleWreath',
    columns: null,
    divider: 'sprig',
    material: { base: '#e6d3a8', vein: '#c9ae78', ink: '#5a3b1d', edge: '#9a7a46', accent: '#7c5a30' },
  },
  militar: {
    id: 'militar',
    name: 'Militar romano',
    description: 'Dentículos, águila legionaria sobre rayo y gladios cruzados.',
    title: { la: ['DIPLOMA', 'ITINERIS'], es: 'SALVOCONDUCTO ROMANO FICTICIO', en: 'FICTIONAL ROMAN SAFE-CONDUCT' },
    header: 'LEGIO FICTA',
    band: 'dentil',
    cornerOrnament: 'square',
    emblem: 'eagleGladii',
    columns: 'doric',
    divider: 'line',
    material: { base: '#7d5f3e', vein: '#5f4529', ink: '#1f140b', edge: '#3f2c18', accent: '#2a1b0e' },
  },
  senado: {
    id: 'senado',
    name: 'Senado romano',
    description: 'Contario (cuentas y carretes), corona de laurel con S·P·Q·R y columnas jónicas.',
    title: { la: ['LITTERAE', 'COMMEATVS'], es: 'CARTA DE PASO ROMANA FICTICIA', en: 'FICTIONAL ROMAN LETTER OF PASSAGE' },
    header: 'SENATVS POPVLVSQVE ROMANVS',
    band: 'beadReel',
    cornerOrnament: 'rosette',
    emblem: 'wreathSPQR',
    columns: 'ionic',
    divider: 'sprig',
    material: { base: '#f1ece0', vein: '#d9d0bd', ink: '#4a1f4f', edge: '#a89a7c', accent: '#8a6d1f' },
  },
  tabula: {
    id: 'tabula',
    name: 'Tabula histórica',
    description: 'Marco biselado de tablilla de bronce, tabula ansata y mapa itinerario.',
    title: { la: ['TABVLA', 'ITINERARIA'], es: 'TABLILLA DE VIAJE ROMANA FICTICIA', en: 'FICTIONAL ROMAN TRAVEL TABLET' },
    header: 'ITER PER PROVINCIAS',
    band: 'bevel',
    cornerOrnament: 'rivet',
    emblem: 'eagleSmallWreath',
    columns: null,
    divider: 'hedera',
    material: { base: '#8c6a3c', vein: '#6e5129', ink: '#2b1d0c', edge: '#4b3518', accent: '#c9a65b' },
  },
};

export function getStyle(id) {
  return STYLES[id] || STYLES.marmol;
}

/** Nombres legibles de los niveles de ornamentación. */
export const ORNAMENT_LEVELS = ['Sobrio', 'Clásico', 'Ornamentado', 'Imperial'];

export const LANGUAGE_NAMES = {
  'la-es': 'Latín + castellano',
  la: 'Latín',
  es: 'Castellano',
  'en-la': 'English + Latin',
};
