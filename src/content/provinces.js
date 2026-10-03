/**
 * Provincias del Imperio Romano hacia el año 120 d.C. (época de Adriano) y
 * motor de inferencia "procedencia → provincia".
 *
 * Es material de AMBIENTACIÓN HISTÓRICA: las correspondencias entre ciudades
 * modernas y nombres latinos son aproximadas y sirven para decorar el documento
 * ficticio, nunca como dato administrativo.
 *
 * Formato compacto de ciudades: 'NOMBRE LATINO|clave moderna|otra clave'.
 * Las claves se comparan normalizadas (minúsculas, sin acentos).
 */

import { normalizeKey } from './latin.js';

const P = (id, latin, es, en, capital, aliases, regions, cities, route) => ({
  id, latin, es, en, capital, aliases, regions, cities, route,
});

export const PROVINCES = [
  P('tarraconensis', 'HISPANIA TARRACONENSIS', 'Hispania Tarraconense', 'Hispania Tarraconensis', 'TARRACO',
    ['hispania tarraconensis', 'tarraconensis', 'tarraconense', 'hispania citerior', 'citerior', 'hispania'],
    ['espana', 'spain', 'cataluna', 'catalunya', 'catalonia', 'aragon', 'comunidad valenciana', 'pais valencia', 'region de murcia',
      'galicia', 'asturias', 'cantabria', 'pais vasco', 'euskadi', 'navarra', 'la rioja', 'castilla y leon', 'castilla la mancha',
      'comunidad de madrid', 'islas baleares', 'baleares', 'illes balears', 'castilla'],
    ['TARRACO|tarragona|tarraco', 'BARCINO|barcelona|barcino', 'CAESARAVGVSTA|zaragoza|saragossa|caesaraugusta', 'VALENTIA|valencia',
      'SAGVNTVM|sagunto|sagunt', 'CARTHAGO NOVA|cartagena|carthago nova', 'LVCENTVM|alicante|alacant', 'ILICI|elche|elx',
      'DERTOSA|tortosa', 'ILERDA|lleida|lerida', 'GERVNDA|girona|gerona', 'EMPORIAE|empuries|ampurias', 'OSCA|huesca',
      'POMPAELO|pamplona|iruna', 'CALAGVRRIS|calahorra', 'VAREIA|logrono', 'LEGIO|leon', 'ASTVRICA AVGVSTA|astorga',
      'LVCVS AVGVSTI|lugo', 'BRIGANTIVM|a coruna|la coruna|coruna', 'IRIA FLAVIA|santiago de compostela|santiago|padron',
      'AQVAE AVRIENSES|ourense|orense', 'BRACARA AVGVSTA|braga', 'PORTVS CALE|porto|oporto', 'GIGIA|gijon|xixon',
      'OVETVM|oviedo', 'PORTVS VICTORIAE|santander', 'FLAVIOBRIGA|castro urdiales|bilbao', 'OIASSO|irun|san sebastian|donostia',
      'VELEIA|vitoria|gasteiz', 'NVMANTIA|soria|numancia', 'SEGOVIA|segovia', 'PALLANTIA|palencia', 'CLVNIA|burgos',
      'PINTIA|valladolid', 'OCELVM DVRI|zamora', 'COMPLVTVM|alcala de henares', 'MATRITVM|madrid', 'TOLETVM|toledo',
      'SEGOBRIGA|cuenca|segobriga', 'ARRIACA|guadalajara', 'SALTIGI|albacete', 'ORETVM|ciudad real', 'VRCI|almeria',
      'PALMA|palma de mallorca|palma|mallorca', 'POLLENTIA|alcudia|pollensa', 'MAGO|mahon|menorca', 'EBVSVS|ibiza|eivissa',
      'CASTVLO|linares', 'BILBILIS|calatayud', 'TVRIASO|tarazona', 'MVRGI|murcia', 'DIANIVM|denia', 'TERMES|teruel',
      'BAETVLO|badalona', 'IESSO|guissona', 'AVSA|vic', 'EGARA|terrassa', 'IVLIOBRIGA|reinosa'],
    ['NARBO MARTIVS', 'ARELATE', 'GENVA', 'PISAE']),

  P('baetica', 'HISPANIA BAETICA', 'Hispania Bética', 'Hispania Baetica', 'CORDVBA',
    ['hispania baetica', 'baetica', 'betica', 'hispania ulterior'],
    ['andalucia', 'andalusia'],
    ['CORDVBA|cordoba', 'HISPALIS|sevilla|seville', 'ITALICA|santiponce|italica', 'GADES|cadiz', 'MALACA|malaga',
      'ILIBERRIS|granada', 'ASTIGI|ecija', 'VRSO|osuna', 'CARMO|carmona', 'ONVBA|huelva', 'AVRGI|jaen', 'BAELO CLAVDIA|tarifa|bolonia',
      'CARTEIA|algeciras|san roque', 'ANTIKARIA|antequera', 'ACINIPO|ronda', 'SEXI|almunecar', 'ABDERA|adra', 'TVCCI|martos',
      'OBVLCO|porcuna', 'ASIDO|medina sidonia', 'HASTA REGIA|jerez|jerez de la frontera', 'GIBRALTAR|gibraltar', 'IPAGRVM|aguilar de la frontera'],
    ['CARTHAGO NOVA', 'TARRACO', 'NARBO MARTIVS', 'ARELATE']),

  P('lusitania', 'LVSITANIA', 'Lusitania', 'Lusitania', 'EMERITA AVGVSTA',
    ['lusitania', 'hispania lusitania'],
    ['extremadura', 'portugal'],
    ['EMERITA AVGVSTA|merida', 'OLISIPO|lisboa|lisbon', 'EBORA|evora', 'PAX IVLIA|beja', 'OSSONOBA|faro', 'SCALLABIS|santarem',
      'AEMINIVM|coimbra', 'CONIMBRIGA|condeixa', 'NORBA CAESARINA|caceres', 'PAX AVGVSTA|badajoz', 'SALMANTICA|salamanca',
      'AVELA|avila', 'CAPERA|plasencia', 'TVRGALIVM|trujillo', 'METELLINVM|medellin', 'CAESAROBRIGA|talavera de la reina|talavera',
      'SALACIA|alcacer do sal', 'VISEVM|viseu', 'NORBA|coria', 'BALSA|tavira'],
    ['TOLETVM', 'CAESARAVGVSTA', 'TARRACO', 'NARBO MARTIVS']),

  P('italia', 'ITALIA', 'Italia (suelo itálico)', 'Italia', 'ROMA',
    ['italia', 'italy', 'italia romana'],
    ['lacio', 'lazio', 'toscana', 'tuscany', 'lombardia', 'lombardy', 'campania', 'veneto', 'piamonte', 'piemonte', 'emilia romana',
      'emilia romagna', 'liguria', 'umbria', 'marche', 'abruzzo', 'apulia', 'puglia', 'calabria', 'basilicata', 'molise', 'friuli'],
    ['ROMA|roma|rome', 'OSTIA|ostia', 'MEDIOLANVM|milan|milano', 'NEAPOLIS|napoles|napoli|naples', 'POMPEII|pompeya|pompei|pompeii',
      'FLORENTIA|florencia|firenze|florence', 'VERONA|verona', 'BONONIA|bolonia|bologna', 'AVGVSTA TAVRINORVM|turin|torino',
      'GENVA|genova|genoa', 'RAVENNA|ravena|ravenna', 'AQVILEIA|aquileia', 'BRVNDISIVM|brindisi', 'TARENTVM|taranto|tarento',
      'PISAE|pisa', 'PATAVIVM|padua|padova', 'VENETIA|venecia|venezia|venice', 'ARIMINVM|rimini', 'CAPVA|capua', 'ANCONA|ancona',
      'PERVSIA|perugia', 'TERGESTE|trieste', 'COMVM|como', 'BRIXIA|brescia', 'CREMONA|cremona', 'MVTINA|modena', 'PARMA|parma',
      'PLACENTIA|piacenza|plasencia de italia', 'LVCA|lucca', 'SENA IVLIA|siena', 'TIBVR|tivoli', 'RHEGIVM|reggio calabria',
      'BARIVM|bari', 'SALERNVM|salerno', 'HERCVLANEVM|herculano|ercolano', 'PVTEOLI|pozzuoli', 'AVGVSTA PRAETORIA|aosta',
      'TRIDENTVM|trento', 'BERGOMVM|bergamo', 'VICETIA|vicenza', 'PRAENESTE|palestrina', 'POLA|pula|pola'],
    []),

  P('narbonensis', 'GALLIA NARBONENSIS', 'Galia Narbonense', 'Gallia Narbonensis', 'NARBO MARTIVS',
    ['gallia narbonensis', 'narbonensis', 'narbonense', 'galia narbonense', 'provincia romana'],
    ['provenza', 'provence', 'occitania', 'languedoc', 'costa azul', 'cote d azur', 'rosellon'],
    ['NARBO MARTIVS|narbona|narbonne', 'MASSILIA|marsella|marseille', 'NEMAVSVS|nimes', 'ARELATE|arles', 'TOLOSA|toulouse|tolosa de francia',
      'AVENNIO|avinon|avignon', 'FORVM IVLII|frejus', 'NICAEA|niza|nice', 'ANTIPOLIS|antibes', 'AQVAE SEXTIAE|aix en provence',
      'VIENNA|vienne', 'GENAVA|ginebra|geneve|geneva', 'ARAVSIO|orange', 'BAETERRAE|beziers', 'CARCASO|carcasona|carcassonne',
      'RVSCINO|perpinan|perpignan', 'VASIO|vaison la romaine', 'CVLARO|grenoble', 'AGATHA|agde', 'CABELLIO|cavaillon',
      'FORVM VOCONII|le cannet', 'LVTEVA|lodeve', 'MONS PESSVLANVS|montpellier'],
    ['FORVM IVLII', 'GENVA', 'PISAE']),

  P('lugdunensis', 'GALLIA LVGDVNENSIS', 'Galia Lugdunense', 'Gallia Lugdunensis', 'LVGDVNVM',
    ['gallia lugdunensis', 'lugdunensis', 'lugdunense', 'galia lugdunense', 'gallia', 'galia', 'gaul'],
    ['francia', 'france', 'bretana', 'bretagne', 'normandia', 'normandie', 'ile de france', 'borgona', 'bourgogne', 'centro val de loira',
      'pays de la loire', 'auvernia rodano alpes'],
    ['LVGDVNVM|lyon|lugdunum', 'LVTETIA|paris|lutecia', 'CENABVM|orleans', 'ROTOMAGVS|ruan|rouen', 'CAESARODVNVM|tours',
      'AVTRICVM|chartres', 'CONDATE|rennes', 'PORTVS NAMNETVM|nantes', 'AVGVSTODVNVM|autun', 'AGEDINCVM|sens',
      'IVLIOMAGVS|angers', 'VINDINVM|le mans', 'AVGVSTOBONA|troyes', 'CABILLONVM|chalon sur saone', 'DIVIO|dijon',
      'MATISCO|macon', 'CAESAROMAGVS|beauvais', 'NOVIODVNVM|nevers', 'BRIVODVRVM|briare'],
    ['AVGVSTA TAVRINORVM', 'PLACENTIA', 'FLORENTIA']),

  P('aquitania', 'GALLIA AQVITANIA', 'Galia Aquitania', 'Gallia Aquitania', 'BVRDIGALA',
    ['gallia aquitania', 'aquitania', 'galia aquitania'],
    ['nueva aquitania', 'nouvelle aquitaine', 'gascuna', 'gascogne', 'auvergne', 'auvernia', 'limousin', 'lemosin', 'poitou'],
    ['BVRDIGALA|burdeos|bordeaux', 'LIMONVM|poitiers', 'AVGVSTORITVM|limoges', 'AVARICVM|bourges', 'MEDIOLANVM SANTONVM|saintes',
      'AVGVSTONEMETVM|clermont ferrand|clermont', 'AQVAE TARBELLICAE|dax', 'ELIMBERRIS|auch', 'DIVONA|cahors', 'AGINNVM|agen',
      'LACTORA|lectoure', 'LVGDVNVM CONVENARVM|saint bertrand de comminges', 'BENEHARNVM|pau|lescar', 'LAPVRDVM|bayona|bayonne',
      'VESVNNA|perigueux', 'SEGODVNVM|rodez'],
    ['TOLOSA', 'NARBO MARTIVS', 'ARELATE', 'GENVA']),

  P('belgica', 'GALLIA BELGICA', 'Galia Bélgica', 'Gallia Belgica', 'DVROCORTORVM',
    ['gallia belgica', 'belgica', 'galia belgica'],
    ['belgium', 'belgique', 'belgie', 'luxemburgo', 'luxembourg', 'hauts de france', 'champagne', 'lorena', 'lorraine', 'picardia',
      'picardie', 'valonia', 'wallonie', 'flandes', 'vlaanderen', 'gran este', 'grand est'],
    ['DVROCORTORVM|reims', 'AVGVSTA TREVERORVM|treveris|trier|treves', 'DIVODVRVM|metz', 'SAMAROBRIVA|amiens', 'TVLLVM|toul',
      'NEMETACVM|arras', 'TVRNACVM|tournai', 'BAGACVM|bavay', 'VIRODVNVM|verdun', 'DVROCATALAVNVM|chalons en champagne',
      'AVGVSTA SVESSIONVM|soissons', 'GESORIACVM|boulogne sur mer|boulogne', 'NASIVM|nancy', 'OROLAVNVM|arlon', 'BRVXELLA|bruselas|bruxelles|brussel|brussels',
      'GANDAVVM|gante|gent|gand', 'BRVGAE|brujas|brugge|bruges', 'NAMVCVM|namur', 'LEODIVM|lieja|liege'],
    ['LVGDVNVM', 'AVGVSTA TAVRINORVM', 'PLACENTIA']),

  P('germaniainf', 'GERMANIA INFERIOR', 'Germania Inferior', 'Germania Inferior', 'COLONIA AGRIPPINA',
    ['germania inferior'],
    ['paises bajos', 'holanda', 'netherlands', 'nederland', 'renania', 'rhineland', 'renania del norte westfalia'],
    ['COLONIA AGRIPPINA|colonia|koln|cologne|koeln', 'BONNA|bonn', 'COLONIA VLPIA TRAIANA|xanten', 'NOVIOMAGVS|nimega|nijmegen',
      'TRAIECTVM|utrecht', 'TRAIECTVM AD MOSAM|maastricht', 'NOVAESIVM|neuss', 'LVGDVNVM BATAVORVM|leiden',
      'FORVM HADRIANI|la haya|den haag|the hague|voorburg', 'AQVAE GRANNI|aquisgran|aachen', 'CORIOVALLVM|heerlen',
      'ATVATVCA|tongeren|tongres', 'AMSTELODAMVM|amsterdam', 'ROTERODAMVM|rotterdam', 'DVISBVRGVM|duisburg', 'DVSSELDORPIVM|dusseldorf'],
    ['MOGONTIACVM', 'AVGVSTA RAVRICA', 'AVGVSTA PRAETORIA', 'MEDIOLANVM']),

  P('germaniasup', 'GERMANIA SVPERIOR', 'Germania Superior', 'Germania Superior', 'MOGONTIACVM',
    ['germania superior', 'germania'],
    ['alemania', 'germany', 'deutschland', 'alsacia', 'alsace', 'suiza', 'switzerland', 'schweiz', 'suisse', 'svizzera',
      'baden wurtemberg', 'hesse', 'hessen', 'palatinado', 'renania palatinado', 'sarre', 'saarland'],
    ['MOGONTIACVM|maguncia|mainz|mayence', 'ARGENTORATVM|estrasburgo|strasbourg', 'BORBETOMAGVS|worms', 'NOVIOMAGVS NEMETVM|espira|speyer',
      'AVGVSTA RAVRICA|augst|basilea|basel|bale', 'VINDONISSA|windisch', 'AVENTICVM|avenches', 'TVRICVM|zurich',
      'AQVAE MATTIACORVM|wiesbaden', 'VESONTIO|besanzon|besancon', 'ANDEMATVNNVM|langres', 'NIDA|frankfurt|francfort|frankfurt am main',
      'LOPODVNVM|ladenburg', 'AQVAE AVRELIAE|baden baden', 'SVMELOCENNA|rottenburg', 'ARAE FLAVIAE|rottweil', 'EQVESTRIS|nyon',
      'LOSONNA|lausana|lausanne', 'SALODVRVM|solothurn|soleura', 'BERNA|berna|bern', 'HEIDELBERGA|heidelberg', 'STVTGARDIA|stuttgart',
      'SAREPONTVM|saarbrucken', 'COLMARIA|colmar', 'MVLHVSIA|mulhouse'],
    ['AVGVSTA RAVRICA', 'AVGVSTA PRAETORIA', 'MEDIOLANVM', 'BONONIA']),

  P('britannia', 'BRITANNIA', 'Britania', 'Britannia', 'LONDINIVM',
    ['britannia', 'britania'],
    ['inglaterra', 'england', 'gran bretana', 'great britain', 'reino unido', 'united kingdom', 'uk', 'gales', 'wales', 'cymru', 'britain'],
    ['LONDINIVM|londres|london', 'EBORACVM|york', 'AQVAE SVLIS|bath', 'CAMVLODVNVM|colchester', 'DEVA|chester', 'LINDVM|lincoln',
      'GLEVVM|gloucester', 'VEROLAMIVM|st albans|saint albans', 'VENTA BELGARVM|winchester', 'DVROVERNVM|canterbury',
      'ISCA DVMNONIORVM|exeter', 'ISCA SILVRVM|caerleon|newport', 'VIROCONIVM|wroxeter|shrewsbury', 'CORINIVM|cirencester',
      'LVGVVALIVM|carlisle', 'MAMVCIVM|manchester', 'RATAE|leicester', 'DVBRIS|dover', 'NOVIOMAGVS REGNORVM|chichester',
      'DVROBRIVAE|rochester', 'CALLEVA|silchester|reading', 'VINDOLANDA|vindolanda', 'PONS AELIVS|newcastle|newcastle upon tyne',
      'VENTA SILVRVM|caerwent', 'MORIDVNVM|carmarthen', 'DVROVIGVTVM|godmanchester|cambridge', 'BRANNODVNVM|brancaster|norwich',
      'DVRNOVARIA|dorchester', 'SORVIODVNVM|salisbury|old sarum', 'DERVENTIO|derby', 'CATARACTONIVM|catterick', 'BRIGANTIA|leeds',
      'ARTVRIVM|birmingham', 'ABONA|bristol', 'SEGONTIVM|caernarfon', 'CANOVIVM|conwy', 'NIDVM|neath', 'CARDIVM|cardiff', 'MANCVNIVM|liverpool',
      'OXONIA|oxford', 'DANVM|doncaster', 'SHEFFELDIA|sheffield'],
    ['DVBRIS', 'GESORIACVM', 'DVROCORTORVM', 'LVGDVNVM']),

  P('raetia', 'RAETIA', 'Recia', 'Raetia', 'AVGVSTA VINDELICVM',
    ['raetia', 'recia', 'rhaetia'],
    ['baviera', 'bavaria', 'bayern', 'tirol', 'tyrol', 'vorarlberg', 'grisones', 'graubunden'],
    ['AVGVSTA VINDELICVM|augsburgo|augsburg', 'CASTRA REGINA|ratisbona|regensburg', 'CAMBODVNVM|kempten', 'CVRIA|chur|coira',
      'BRIGANTIVM RAETIAE|bregenz', 'CASTRA BATAVA|passau', 'VELDIDENA|innsbruck', 'PONS AENI|rosenheim', 'ABVSINA|eining',
      'GVNTIA|gunzburg', 'MONACVM|munich|munchen|muenchen', 'NORIMBERGA|nuremberg|nurnberg', 'VLMA|ulm', 'CONSTANTIA|constanza|konstanz'],
    ['VELDIDENA', 'TRIDENTVM', 'VERONA', 'BONONIA']),

  P('noricum', 'NORICVM', 'Nórico', 'Noricum', 'VIRVNVM',
    ['noricum', 'norico'],
    ['austria', 'osterreich', 'oesterreich', 'carintia', 'karnten', 'estiria', 'steiermark', 'alta austria'],
    ['IVVAVVM|salzburgo|salzburg', 'VIRVNVM|klagenfurt|virunum', 'LENTIA|linz', 'OVILAVA|wels', 'LAVRIACVM|enns', 'CELEIA|celje',
      'TEVRNIA|spittal', 'FLAVIA SOLVA|leibnitz', 'GRAECIVM|graz', 'AGVNTVM|lienz', 'CETIVM|sankt polten|st polten'],
    ['AQVILEIA', 'PATAVIVM', 'BONONIA']),

  P('pannoniasup', 'PANNONIA SVPERIOR', 'Panonia Superior', 'Pannonia Superior', 'CARNVNTVM',
    ['pannonia superior', 'panonia superior', 'pannonia', 'panonia'],
    ['eslovenia', 'slovenia', 'slovenija', 'eslovaquia', 'slovakia'],
    ['VINDOBONA|viena|vienna|wien', 'CARNVNTVM|petronell|carnuntum', 'SCARBANTIA|sopron', 'SAVARIA|szombathely',
      'EMONA|liubliana|ljubljana', 'POETOVIO|ptuj', 'SISCIA|sisak', 'ANDAVTONIA|zagreb', 'ARRABONA|gyor', 'BRIGETIO|komarom',
      'POSONIVM|bratislava', 'GERVLATA|rusovce', 'NEVIODVNVM|drnovo|krsko'],
    ['EMONA', 'AQVILEIA', 'PATAVIVM', 'BONONIA']),

  P('pannoniainf', 'PANNONIA INFERIOR', 'Panonia Inferior', 'Pannonia Inferior', 'AQVINCVM',
    ['pannonia inferior', 'panonia inferior'],
    ['hungria', 'hungary', 'magyarorszag', 'voivodina', 'eslavonia'],
    ['AQVINCVM|budapest|buda|obuda', 'SOPIANAE|pecs', 'GORSIVM|szekesfehervar|tac', 'SIRMIVM|sremska mitrovica', 'MVRSA|osijek',
      'CIBALAE|vinkovci', 'INTERCISA|dunaujvaros', 'LVGIO|dunaszekcso'],
    ['SAVARIA', 'EMONA', 'AQVILEIA', 'BONONIA']),

  P('dalmatia', 'DALMATIA', 'Dalmacia', 'Dalmatia', 'SALONA',
    ['dalmatia', 'dalmacia', 'illyricum', 'iliria'],
    ['croacia', 'croatia', 'hrvatska', 'bosnia', 'bosnia y herzegovina', 'herzegovina', 'montenegro', 'crna gora'],
    ['SALONA|solin|salona', 'SPALATVM|split|spalato', 'IADER|zadar|zara', 'NARONA|metkovic|vid', 'EPIDAVRVM|cavtat|dubrovnik|ragusa',
      'SCARDONA|skradin', 'TARSATICA|rijeka|fiume', 'PARENTIVM|porec', 'DOCLEA|podgorica', 'SCODRA|shkoder|scutari',
      'SERAIEVVM|sarajevo', 'AQVAE SVLPHVRAE|ilidza', 'BISTVE|zenica', 'MOSTARVM|mostar', 'SIBENICVM|sibenik'],
    ['IADER', 'ANCONA']),

  P('moesiasup', 'MOESIA SVPERIOR', 'Mesia Superior', 'Moesia Superior', 'VIMINACIVM',
    ['moesia superior', 'mesia superior', 'moesia', 'mesia'],
    ['serbia', 'srbija', 'kosovo', 'macedonia del norte', 'north macedonia'],
    ['SINGIDVNVM|belgrado|belgrade|beograd', 'VIMINACIVM|kostolac', 'NAISSVS|nis|nish', 'SCVPI|skopje|uskub', 'RATIARIA|archar',
      'VLPIANA|pristina|lipljan', 'MARGVM|pozarevac', 'HORREVM MARGI|cuprija', 'NOVIOSADVM|novi sad'],
    ['SIRMIVM', 'SISCIA', 'EMONA', 'AQVILEIA']),

  P('moesiainf', 'MOESIA INFERIOR', 'Mesia Inferior', 'Moesia Inferior', 'TOMIS',
    ['moesia inferior', 'mesia inferior'],
    ['bulgaria', 'dobruja', 'dobrogea'],
    ['TOMIS|constanza de rumania|constanta', 'ODESSVS|varna', 'MARCIANOPOLIS|devnya', 'NOVAE|svishtov', 'DVROSTORVM|silistra',
      'NICOPOLIS AD ISTRVM|veliko tarnovo|tarnovo', 'OESCVS|gigen', 'HISTRIA|istria', 'TROESMIS|iglita', 'CALLATIS|mangalia',
      'ABRITVS|razgrad', 'SEXAGINTA PRISTA|ruse', 'MONTANA|montana', 'NOVIODVNVM MOESIAE|isaccea'],
    ['NOVAE', 'NAISSVS', 'SINGIDVNVM', 'AQVILEIA']),

  P('dacia', 'DACIA', 'Dacia', 'Dacia', 'VLPIA TRAIANA SARMIZEGETVSA',
    ['dacia'],
    ['rumania', 'romania', 'transilvania', 'transylvania', 'banato'],
    ['VLPIA TRAIANA SARMIZEGETVSA|sarmizegetusa', 'NAPOCA|cluj|cluj napoca', 'APVLVM|alba iulia', 'POROLISSVM|zalau|moigrad',
      'POTAISSA|turda', 'DROBETA|drobeta|turnu severin|drobeta turnu severin', 'ROMVLA|resca', 'TIBISCVM|caransebes',
      'TIMISIA|timisoara', 'SVCIDAVA|celei', 'ROMVLA MALVA|craiova', 'CORONA|brasov', 'CIBINIVM|sibiu'],
    ['DROBETA', 'VIMINACIVM', 'SINGIDVNVM', 'AQVILEIA']),

  P('thracia', 'THRACIA', 'Tracia', 'Thracia', 'PERINTHVS',
    ['thracia', 'tracia', 'thrace'],
    ['tracia oriental', 'turquia europea', 'rumelia'],
    ['PHILIPPOPOLIS|plovdiv', 'SERDICA|sofia', 'BYZANTIVM|estambul|istanbul|constantinopla|constantinople|bizancio|byzantium',
      'HADRIANOPOLIS|edirne|adrianopolis|andrinopolis', 'PERINTHVS|marmara ereglisi', 'AVGVSTA TRAIANA|stara zagora',
      'MESEMBRIA|nesebar', 'APOLLONIA PONTICA|sozopol', 'ANCHIALVS|pomorie', 'DEVELTVS|burgas', 'PAVTALIA|kyustendil'],
    ['THESSALONICA', 'DYRRACHIVM', 'BRVNDISIVM']),

  P('macedonia', 'MACEDONIA', 'Macedonia', 'Macedonia', 'THESSALONICA',
    ['macedonia'],
    ['albania', 'shqiperia', 'macedonia griega', 'tesalia', 'thessaly', 'epiro norte'],
    ['THESSALONICA|tesalonica|salonica|thessaloniki', 'PHILIPPI|filipos|philippi', 'BEROEA|veria|veroia', 'PELLA|pella', 'DIVM|dion',
      'HERACLEA LYNCESTIS|bitola', 'STOBI|stobi', 'LYCHNIDVS|ohrid', 'AMPHIPOLIS|anfipolis', 'EDESSA MACEDONIAE|edessa',
      'DYRRACHIVM|durres|durazzo', 'APOLLONIA ILLYRICA|fier', 'AVLON|vlore|valona', 'TIRANA|tirana', 'LARISA|larisa|larissa'],
    ['DYRRACHIVM', 'BRVNDISIVM', 'CAPVA']),

  P('epirus', 'EPIRVS', 'Epiro', 'Epirus', 'NICOPOLIS',
    ['epirus', 'epiro', 'epirus vetus'],
    ['islas jonicas'],
    ['NICOPOLIS|preveza|nicopolis', 'BVTHROTVM|butrinto|butrint', 'DODONA|dodona|ioannina|janina', 'AMBRACIA|arta',
      'CORCYRA|corfu|kerkyra'],
    ['BRVNDISIVM', 'CAPVA']),

  P('achaea', 'ACHAEA', 'Acaya', 'Achaea', 'CORINTHVS',
    ['achaea', 'acaya', 'achaia'],
    ['grecia', 'greece', 'hellas', 'ellada', 'peloponeso', 'peloponnese', 'atica', 'attica', 'beocia', 'creta occidental'],
    ['ATHENAE|atenas|athens|athina', 'CORINTHVS|corinto|corinth', 'SPARTA|esparta|sparta', 'DELPHI|delfos|delphi',
      'OLYMPIA|olimpia|olympia', 'PATRAE|patras', 'ARGOS|argos', 'MEGARA|megara', 'THEBAE|tebas|thebes|thiva', 'CHALCIS|calcis|chalkida',
      'NAVPLIA|nauplia|nafplio', 'ELEVSIS|eleusis', 'PIRAEVS|pireo|piraeus', 'EPIDAVRVS|epidauro', 'MESSENE|mesene|kalamata'],
    ['PATRAE', 'BRVNDISIVM', 'CAPVA']),

  P('asia', 'ASIA', 'Asia (provincia)', 'Asia', 'EPHESVS',
    ['asia', 'asia proconsularis', 'asia menor'],
    ['turquia', 'turkey', 'turkiye', 'anatolia', 'jonia', 'ionia', 'lidia', 'caria', 'misia', 'frigia'],
    ['EPHESVS|efeso|ephesus|selcuk', 'SMYRNA|esmirna|izmir|smyrna', 'PERGAMVM|pergamo|pergamon|bergama', 'MILETVS|mileto|miletus',
      'SARDES|sardes|sardis', 'ILIVM|troya|troy|ilion', 'HALICARNASSVS|halicarnaso|bodrum', 'RHODVS|rodas|rhodes',
      'APHRODISIAS|afrodisias', 'HIERAPOLIS|pamukkale|hierapolis', 'LAODICEA AD LYCVM|laodicea|denizli', 'CYZICVS|cicico|erdek',
      'PHILADELPHIA ASIAE|alasehir', 'THYATIRA|akhisar', 'MAGNESIA|manisa', 'TRALLES|aydin', 'SAMOS|samos', 'CHIVS|quios|chios',
      'MYTILENE|lesbos|mitilene', 'COS|cos|kos', 'PRIENE|priene', 'DIDYMA|didima', 'ALEXANDRIA TROAS|dalyan'],
    ['CORINTHVS', 'PATRAE', 'BRVNDISIVM']),

  P('bithynia', 'BITHYNIA ET PONTVS', 'Bitinia y Ponto', 'Bithynia et Pontus', 'NICOMEDIA',
    ['bithynia et pontus', 'bithynia', 'bitinia', 'pontus', 'ponto'],
    ['mar negro'],
    ['NICOMEDIA|izmit|nicomedia', 'NICAEA BITHYNIAE|iznik|nicea', 'PRVSA|bursa', 'CHALCEDON|kadikoy|calcedonia',
      'HERACLEA PONTICA|karadeniz eregli', 'SINOPE|sinop', 'AMISVS|samsun', 'AMASTRIS|amasra', 'APAMEA MYRLEA|mudanya'],
    ['BYZANTIVM', 'THESSALONICA', 'DYRRACHIVM', 'BRVNDISIVM']),

  P('galatia', 'GALATIA', 'Galacia', 'Galatia', 'ANCYRA',
    ['galatia', 'galacia'],
    ['anatolia central'],
    ['ANCYRA|ankara|angora', 'PESSINVS|ballihisar', 'ICONIVM|konya', 'ANTIOCHIA PISIDIAE|yalvac', 'LYSTRA|lystra',
      'GORDIVM|gordion', 'TAVIVM|tavium', 'GERMANICOPOLIS|cankiri'],
    ['NICOMEDIA', 'BYZANTIVM', 'THESSALONICA', 'DYRRACHIVM']),

  P('cappadocia', 'CAPPADOCIA', 'Capadocia', 'Cappadocia', 'CAESAREA MAZACA',
    ['cappadocia', 'capadocia'],
    ['armenia menor'],
    ['CAESAREA MAZACA|kayseri|cesarea de capadocia', 'TYANA|kemerhisar|tyana', 'MELITENE|malatya', 'SATALA|sadak',
      'TRAPEZVS|trebisonda|trabzon', 'SEBASTEA|sivas', 'NYSSA|nevsehir', 'COMANA|sar', 'GOREME|goreme'],
    ['ANCYRA', 'NICOMEDIA', 'BYZANTIVM', 'THESSALONICA']),

  P('cilicia', 'CILICIA', 'Cilicia', 'Cilicia', 'TARSVS',
    ['cilicia'],
    ['cukurova'],
    ['TARSVS|tarso|tarsus', 'ADANA|adana', 'SELEVCIA AD CALYCADNVM|silifke', 'ANAZARBVS|anavarza', 'MOPSVESTIA|yakapinar',
      'ALEXANDRIA AD ISSVM|iskenderun|alejandreta', 'CORYCVS|kizkalesi', 'SOLI POMPEIOPOLIS|mersin'],
    ['ANCYRA', 'NICOMEDIA', 'BYZANTIVM']),

  P('lycia', 'LYCIA ET PAMPHYLIA', 'Licia y Panfilia', 'Lycia et Pamphylia', 'ATTALEIA',
    ['lycia et pamphylia', 'lycia', 'licia', 'pamphylia', 'panfilia'],
    ['costa turquesa'],
    ['ATTALEIA|antalya|adalia', 'PERGE|perge', 'ASPENDVS|aspendos', 'SIDE|side', 'PATARA|patara', 'XANTHVS|xanthos',
      'MYRA|demre|myra', 'PHASELIS|faselis|phaselis', 'TELMESSVS|fethiye', 'OLYMPOS|olimpos', 'ALANIA|alanya'],
    ['RHODVS', 'CORINTHVS', 'BRVNDISIVM']),

  P('syria', 'SYRIA', 'Siria', 'Syria', 'ANTIOCHIA',
    ['syria', 'siria'],
    ['libano', 'lebanon', 'liban', 'fenicia', 'phoenicia', 'hatay'],
    ['ANTIOCHIA|antioquia|antakya|antioch', 'DAMASCVS|damasco|damascus', 'PALMYRA|palmira|tadmur|palmyra', 'BERYTVS|beirut|beyrouth',
      'TYRVS|tiro|tyre', 'SIDON|sidon|saida', 'BYBLVS|biblos|jbeil|byblos', 'HELIOPOLIS|baalbek', 'BEROEA SYRIAE|alepo|aleppo|halab',
      'EMESA|homs', 'APAMEA|apamea', 'LAODICEA AD MARE|latakia|laodicea del mar', 'DVRA EVROPOS|dura europos', 'SAMOSATA|samsat',
      'ZEVGMA|zeugma|gaziantep', 'TRIPOLIS PHOENICIAE|tripoli del libano', 'SELEVCIA PIERIA|samandag'],
    ['SELEVCIA PIERIA', 'RHODVS', 'CORINTHVS', 'BRVNDISIVM']),

  P('iudaea', 'IVDAEA', 'Judea', 'Iudaea', 'CAESAREA MARITIMA',
    ['iudaea', 'judea', 'judaea', 'syria palaestina'],
    ['israel', 'palestina', 'palestine', 'cisjordania', 'galilea', 'galilee', 'samaria'],
    ['HIEROSOLYMA|jerusalen|jerusalem|al quds', 'CAESAREA MARITIMA|cesarea|caesarea', 'IOPPE|jaffa|yafo|tel aviv|tel aviv yafo',
      'SEBASTE|sebastia', 'TIBERIAS|tiberiades|tiberias', 'SCYTHOPOLIS|beit shean|bet shean', 'NEAPOLIS SAMARIAE|nablus',
      'ASCALON|ascalon|ashkelon', 'GAZA|gaza', 'PTOLEMAIS|acre|akko', 'MASADA|masada', 'BETHLEEM|belen|bethlehem', 'HAIFA|haifa'],
    ['TYRVS', 'ANTIOCHIA', 'RHODVS', 'BRVNDISIVM']),

  P('arabia', 'ARABIA PETRAEA', 'Arabia Pétrea', 'Arabia Petraea', 'BOSTRA',
    ['arabia petraea', 'arabia petrea', 'nabatea'],
    ['jordania', 'jordan', 'sinai'],
    ['PETRA|petra', 'BOSTRA|bosra|busra', 'PHILADELPHIA|aman|amman', 'GERASA|jerash|gerasa', 'AILA|aqaba|eilat',
      'MADABA|madaba', 'HEGRA|hegra|al ula|mada in salih', 'GADARA|umm qais'],
    ['DAMASCVS', 'ANTIOCHIA', 'RHODVS', 'BRVNDISIVM']),

  P('aegyptus', 'AEGYPTVS', 'Egipto', 'Aegyptus', 'ALEXANDRIA',
    ['aegyptus', 'egipto romano'],
    ['egipto', 'egypt', 'misr'],
    ['ALEXANDRIA|alejandria|alexandria', 'MEMPHIS|menfis|memphis', 'BABYLON AEGYPTI|el cairo|cairo|al qahira|giza',
      'THEBAE AEGYPTI|luxor|karnak|tebas de egipto', 'SYENE|asuan|aswan', 'PELVSIVM|pelusio', 'OXYRHYNCHVS|oxirrinco|el bahnasa',
      'ANTINOOPOLIS|antinoe|el sheikh ibada', 'PTOLEMAIS HERMIOV|el manshah', 'BERENICE TROGLODYTICA|berenice',
      'CANOPVS|canopo|abukir', 'ARSINOE|fayum|faiyum', 'NAVCRATIS|naucratis', 'HERMOPOLIS MAGNA|ashmunein',
      'PORTVS SAIDI|port said|puerto said', 'CLYSMA|suez'],
    ['GORTYNA', 'SYRACVSAE', 'PVTEOLI', 'OSTIA']),

  P('creta', 'CRETA ET CYRENAICA', 'Creta y Cirenaica', 'Creta et Cyrenaica', 'GORTYNA',
    ['creta et cyrenaica', 'cyrenaica', 'cirenaica'],
    ['creta', 'crete', 'kriti', 'libia oriental'],
    ['GORTYNA|gortina|gortyn', 'CNOSSVS|cnosos|knossos|heraklion|iraklion', 'CYRENE|cirene|cyrene|shahhat',
      'BERENICE|bengasi|benghazi', 'APOLLONIA CYRENAICAE|susa de libia', 'PTOLEMAIS CYRENAICAE|tolmeita',
      'CYDONIA|chania|la canea', 'LYTTVS|lyttos', 'DARNIS|derna', 'RETHYMNA|retimo|rethymno'],
    ['SYRACVSAE', 'PVTEOLI', 'OSTIA']),

  P('africa', 'AFRICA PROCONSVLARIS', 'África Proconsular', 'Africa Proconsularis', 'CARTHAGO',
    ['africa proconsularis', 'africa proconsular', 'africa romana', 'africa'],
    ['tunez', 'tunisia', 'tunisie', 'libia', 'libya', 'tripolitania'],
    ['CARTHAGO|cartago|carthage|tunis|tunez ciudad', 'VTICA|utica', 'HADRVMETVM|susa|sousse', 'THYSDRVS|el jem|el djem',
      'THVGGA|dougga|duga', 'LEPTIS MAGNA|leptis magna|lepcis magna|al khums', 'OEA|tripoli|tripoli de libia|tarabulus',
      'SABRATHA|sabratha|sabrata', 'HIPPO REGIVS|annaba|bona|hipona', 'THEVESTE|tebessa', 'SVFETVLA|sbeitla', 'TACAPAE|gabes',
      'BVLLA REGIA|bulla regia', 'MACTARIS|makthar|maktar', 'NEAPOLIS AFRICAE|nabeul', 'HIPPO DIARRHYTVS|bizerta|bizerte',
      'THAENAE|sfax', 'MEDINA TVNETANA|kairuan|kairouan', 'GIGTHIS|djerba|yerba'],
    ['LILYBAEVM', 'OSTIA']),

  P('numidia', 'NVMIDIA', 'Numidia', 'Numidia', 'CIRTA',
    ['numidia'],
    ['argelia', 'algeria', 'algerie', 'aures'],
    ['CIRTA|constantina|constantine|qusantina', 'LAMBAESIS|lambese|tazoult', 'THAMVGADI|timgad', 'CVICVL|djemila|yamila',
      'SITIFIS|setif', 'CALAMA|guelma', 'MADAVROS|mdaourouch', 'RVSICADE|skikda|philippeville', 'MILEV|mila', 'THVBVRSICV NVMIDARVM|khamissa'],
    ['HIPPO REGIVS', 'CARTHAGO', 'OSTIA']),

  P('caesariensis', 'MAVRETANIA CAESARIENSIS', 'Mauretania Cesariense', 'Mauretania Caesariensis', 'IOL CAESAREA',
    ['mauretania caesariensis', 'mauretania cesariense', 'mauritania cesariense'],
    ['argelia occidental', 'kabilia', 'cabilia'],
    ['IOL CAESAREA|cherchell|cesarea de mauritania', 'ICOSIVM|argel|algiers|alger', 'TIPASA|tipasa|tipaza',
      'PORTVS MAGNVS|oran|bethioua', 'RVSGVNIAE|tamentfoust', 'SALDAE|bejaia|bugia', 'AVZIA|sour el ghozlane',
      'POMARIA|tlemcen', 'RVSAZVS|azeffoun', 'QVIZA|mostaganem'],
    ['CARTHAGO', 'LILYBAEVM', 'OSTIA']),

  P('tingitana', 'MAVRETANIA TINGITANA', 'Mauretania Tingitana', 'Mauretania Tingitana', 'TINGIS',
    ['mauretania tingitana', 'tingitana', 'mauritania tingitana', 'mauretania', 'mauritania'],
    ['marruecos', 'morocco', 'maroc', 'el magreb'],
    ['TINGIS|tanger|tangier|tanja', 'VOLVBILIS|volubilis|mequinez|meknes', 'SALA|rabat|sale', 'LIXVS|larache|lixus',
      'SEPTEM FRATRES|ceuta', 'RVSADIR|melilla', 'TAMVDA|tetuan|tetouan', 'ZILIL|arcila|asilah', 'BANASA|banasa|kenitra',
      'THAMVSIDA|sidi ali ben ahmed'],
    ['GADES', 'CARTHAGO NOVA', 'TARRACO', 'NARBO MARTIVS']),

  P('sicilia', 'SICILIA', 'Sicilia', 'Sicilia', 'SYRACVSAE',
    ['sicilia', 'sicily'],
    ['sicilia'],
    ['SYRACVSAE|siracusa|syracuse', 'PANORMVS|palermo', 'CATINA|catania', 'MESSANA|mesina|messina', 'AGRIGENTVM|agrigento',
      'LILYBAEVM|marsala', 'TAVROMENIVM|taormina', 'SEGESTA|segesta', 'TYNDARIS|tindari', 'DREPANA|trapani', 'HENNA|enna',
      'CENTVRIPAE|centuripe', 'GELA|gela', 'CAMARINA|ragusa de sicilia'],
    ['MESSANA', 'RHEGIVM', 'CAPVA']),

  P('sardinia', 'SARDINIA', 'Cerdeña', 'Sardinia', 'CARALIS',
    ['sardinia', 'cerdena', 'sardegna', 'sardinia et corsica'],
    ['cerdena'],
    ['CARALIS|cagliari|caller', 'NORA|nora|pula de cerdena', 'THARROS|tharros|oristano', 'TVRRIS LIBISONIS|porto torres|sassari',
      'OLBIA|olbia', 'SVLCI|sant antioco', 'NVRACI|nuoro', 'BOSA|bosa'],
    ['OSTIA']),

  P('corsica', 'CORSICA', 'Córcega', 'Corsica', 'ALERIA',
    ['corsica', 'corcega', 'corse'],
    ['corcega'],
    ['ALERIA|aleria', 'MARIANA|mariana|bastia', 'ADIACIVM|ajaccio', 'PORTVS SYRACVSANVS|porto vecchio', 'CALVIVM|calvi'],
    ['POPVLONIA', 'OSTIA']),

  P('cyprus', 'CYPRVS', 'Chipre', 'Cyprus', 'PAPHOS',
    ['cyprus', 'chipre'],
    ['kibris', 'kypros'],
    ['PAPHOS|pafos|paphos', 'SALAMIS|salamina|famagusta', 'CITIVM|larnaca|kition', 'CVRIVM|kourion|limasol|limassol',
      'LEDRA|nicosia|lefkosia', 'AMATHVS|amathus', 'SOLI CYPRI|soli', 'LAPETHVS|kyrenia|lapithos'],
    ['RHODVS', 'CORINTHVS', 'BRVNDISIVM']),

  P('alpes', 'ALPES MARITIMAE', 'Alpes Marítimos', 'Alpes Maritimae', 'CEMENELVM',
    ['alpes maritimae', 'alpes maritimos', 'alpes cottiae', 'alpes poeninae', 'alpes'],
    ['valais', 'saboya', 'savoie', 'alpes de alta provenza', 'valle de aosta'],
    ['CEMENELVM|cimiez', 'SEGVSIO|susa de italia|susa italia', 'FORVM CLAVDII VALLENSIVM|martigny|octodurus', 'EBVRODVNVM|embrun',
      'DINIA|digne|digne les bains', 'SEDVNVM|sion|sitten', 'PORTVS HERCVLIS MONOECI|monaco|montecarlo|monte carlo',
      'BRIGANTIO|briancon', 'CVLARO ALPIVM|chambery'],
    ['AVGVSTA TAVRINORVM', 'PLACENTIA', 'FLORENTIA']),
];

/** Territorios fuera del Imperio (ambientación lúdica). */
export const EXTRA_FINES = [
  { regio: 'HIBERNIA', es: 'Hibernia (fuera del Imperio)', keys: ['irlanda', 'ireland', 'eire', 'dublin', 'cork', 'galway', 'belfast', 'irlanda del norte', 'hibernia'],
    route: ['DEVA', 'LONDINIVM', 'GESORIACVM', 'LVGDVNVM'] },
  { regio: 'CALEDONIA', es: 'Caledonia (fuera del Imperio)', keys: ['escocia', 'scotland', 'edimburgo', 'edinburgh', 'glasgow', 'aberdeen', 'inverness', 'caledonia', 'dundee'],
    route: ['VINDOLANDA', 'EBORACVM', 'LONDINIVM', 'GESORIACVM'] },
  { regio: 'GERMANIA MAGNA', es: 'Germania Magna (fuera del Imperio)', keys: ['berlin', 'hamburgo', 'hamburg', 'dresde', 'dresden', 'leipzig', 'hannover', 'bremen', 'polonia', 'poland', 'polska', 'varsovia', 'warsaw', 'cracovia', 'krakow', 'chequia', 'republica checa', 'czechia', 'praga', 'prague', 'praha', 'dinamarca', 'denmark', 'copenhague', 'copenhagen', 'germania magna', 'baja sajonia', 'sajonia', 'brandeburgo', 'westfalia', 'dortmund', 'essen', 'munster', 'kiel', 'rostock', 'lituania', 'letonia', 'estonia'],
    route: ['COLONIA AGRIPPINA', 'MOGONTIACVM', 'AVGVSTA RAVRICA', 'MEDIOLANVM'] },
  { regio: 'SCANDIA', es: 'Scandia (fuera del Imperio)', keys: ['suecia', 'sweden', 'sverige', 'estocolmo', 'stockholm', 'noruega', 'norway', 'norge', 'oslo', 'finlandia', 'finland', 'helsinki', 'islandia', 'iceland', 'reikiavik', 'reykjavik', 'goteborg', 'bergen', 'escandinavia'],
    route: ['COLONIA AGRIPPINA', 'MOGONTIACVM', 'AVGVSTA RAVRICA', 'MEDIOLANVM'] },
  { regio: 'SARMATIA', es: 'Sarmatia (fuera del Imperio)', keys: ['rusia', 'russia', 'moscu', 'moscow', 'ucrania', 'ukraine', 'kiev', 'kyiv', 'odesa', 'odessa', 'bielorrusia', 'belarus', 'minsk', 'moldavia', 'moldova', 'san petersburgo', 'crimea'],
    route: ['TOMIS', 'BYZANTIVM', 'THESSALONICA', 'BRVNDISIVM'] },
  { regio: 'INSVLAE FORTVNATAE', es: 'Islas Afortunadas (fuera del Imperio)', keys: ['canarias', 'islas canarias', 'tenerife', 'gran canaria', 'las palmas', 'las palmas de gran canaria', 'santa cruz de tenerife', 'lanzarote', 'fuerteventura', 'la palma', 'la gomera', 'el hierro', 'madeira', 'funchal', 'azores'],
    route: ['GADES', 'CARTHAGO NOVA', 'TARRACO', 'NARBO MARTIVS'] },
  { regio: 'PARTHIA', es: 'Partia (fuera del Imperio)', keys: ['iran', 'persia', 'teheran', 'tehran', 'irak', 'iraq', 'bagdad', 'baghdad', 'mosul', 'basora', 'isfahan', 'armenia', 'erevan', 'yerevan', 'tiflis', 'tbilisi', 'azerbaiyan', 'kurdistan', 'mesopotamia'],
    route: ['DVRA EVROPOS', 'ANTIOCHIA', 'RHODVS', 'BRVNDISIVM'] },
  { regio: 'ARABIA FELIX', es: 'Arabia Feliz (fuera del Imperio)', keys: ['yemen', 'arabia saudi', 'arabia saudita', 'saudi arabia', 'riad', 'riyadh', 'la meca', 'yeda', 'jeddah', 'oman', 'mascate', 'emiratos', 'dubai', 'abu dabi', 'qatar', 'doha', 'kuwait', 'bahrein'],
    route: ['AILA', 'PETRA', 'DAMASCVS', 'ANTIOCHIA'] },
  { regio: 'AETHIOPIA', es: 'Etiopía (fuera del Imperio)', keys: ['etiopia', 'ethiopia', 'sudan', 'jartum', 'khartoum', 'nubia', 'eritrea', 'somalia', 'kenia', 'kenya', 'adis abeba'],
    route: ['SYENE', 'ALEXANDRIA', 'SYRACVSAE', 'OSTIA'] },
  { regio: 'GARAMANTES', es: 'País de los Garamantes (fuera del Imperio)', keys: ['sahara', 'fezzan', 'niger', 'mali', 'chad', 'mauritania moderna', 'senegal', 'dakar', 'marrakech', 'marrakesh', 'fez', 'casablanca', 'agadir', 'tombuctu', 'nigeria'],
    route: ['TINGIS', 'GADES', 'CARTHAGO NOVA', 'TARRACO'] },
  { regio: 'INDIA', es: 'India (fuera del Imperio)', keys: ['india', 'delhi', 'nueva delhi', 'bombay', 'mumbai', 'pakistan', 'bangladesh', 'sri lanka', 'taprobane', 'nepal', 'afganistan', 'kabul'],
    route: ['BERENICE TROGLODYTICA', 'ALEXANDRIA', 'SYRACVSAE', 'OSTIA'] },
  { regio: 'SERICA', es: 'Sérica (fuera del Imperio)', keys: ['china', 'pekin', 'beijing', 'shanghai', 'hong kong', 'canton', 'mongolia', 'corea', 'korea', 'seul', 'seoul', 'taiwan', 'japon', 'japan', 'tokio', 'tokyo', 'osaka', 'kioto', 'kyoto', 'vietnam', 'tailandia', 'thailand', 'filipinas', 'indonesia', 'malasia', 'singapur'],
    route: ['PALMYRA', 'ANTIOCHIA', 'RHODVS', 'BRVNDISIVM'] },
  { regio: 'TERRA INCOGNITA', es: 'Tierra ignota (fuera del mundo conocido)', keys: ['mexico', 'ciudad de mexico', 'cdmx', 'guadalajara de mexico', 'monterrey', 'nuevo leon', 'yucatan', 'merida de yucatan', 'argentina', 'buenos aires', 'cordoba argentina', 'rosario', 'colombia', 'bogota', 'medellin de colombia', 'cali', 'peru', 'lima', 'cusco', 'chile', 'santiago de chile', 'valparaiso', 'venezuela', 'caracas', 'cuba', 'la habana', 'estados unidos', 'eeuu', 'usa', 'united states', 'nueva york', 'new york', 'los angeles', 'miami', 'chicago', 'texas', 'california', 'florida', 'canada', 'toronto', 'montreal', 'vancouver', 'brasil', 'brazil', 'sao paulo', 'rio de janeiro', 'uruguay', 'montevideo', 'paraguay', 'asuncion', 'bolivia', 'la paz', 'ecuador', 'quito', 'guayaquil', 'guatemala', 'honduras', 'nicaragua', 'managua', 'panama', 'costa rica', 'san jose de costa rica', 'el salvador', 'san salvador', 'puerto rico', 'san juan de puerto rico', 'republica dominicana', 'santo domingo', 'australia', 'sidney', 'sydney', 'melbourne', 'nueva zelanda', 'new zealand', 'america', 'sudafrica', 'south africa', 'antartida', 'antarctica'],
    route: ['OCEANVS ATLANTICVS', 'GADES', 'TARRACO', 'NARBO MARTIVS'] },
];

// --- Índice de búsqueda -----------------------------------------------------

const PRIORITY = { city: 4, alias: 3, region: 2, extra: 1 };
let INDEX = null;

function buildIndex() {
  const entries = [];
  for (const prov of PROVINCES) {
    for (const spec of prov.cities) {
      const [latin, ...keys] = spec.split('|');
      for (const k of keys) entries.push({ key: normalizeKey(k), type: 'city', prov, civitas: latin });
    }
    for (const a of prov.aliases) entries.push({ key: normalizeKey(a), type: 'alias', prov });
    for (const r of prov.regions) entries.push({ key: normalizeKey(r), type: 'region', prov });
  }
  for (const ex of EXTRA_FINES) {
    for (const k of ex.keys) entries.push({ key: normalizeKey(k), type: 'extra', extra: ex });
  }
  // Más largo primero; a igual longitud, la ciudad gana a la provincia y ésta a la región.
  entries.sort((a, b) => b.key.length - a.key.length || PRIORITY[b.type] - PRIORITY[a.type]);
  return entries;
}

const EXTRA_PROVINCE = {
  id: 'extra', latin: 'EXTRA FINES IMPERII', es: 'Fuera de las fronteras del Imperio', en: 'Beyond the frontiers of the Empire',
  capital: null, aliases: [], regions: [], cities: [], route: [],
};

/**
 * Infiere la provincia romana a partir del texto de procedencia.
 * Devuelve { province, civitas, matchType, matchedKey, regio?, route, confidence }.
 */
export function inferProvince(origin) {
  if (!INDEX) INDEX = buildIndex();
  const text = ` ${normalizeKey(origin)} `;
  for (const e of INDEX) {
    if (!e.key || !text.includes(` ${e.key} `)) continue;
    if (e.type === 'extra') {
      return {
        province: { ...EXTRA_PROVINCE, latin: `EXTRA FINES IMPERII`, regio: e.extra.regio, es: e.extra.es },
        civitas: null, matchType: 'extra', matchedKey: e.key, regio: e.extra.regio,
        route: e.extra.route, confidence: 'media',
      };
    }
    return {
      province: e.prov,
      civitas: e.type === 'city' ? e.civitas : e.prov.capital,
      civitasIsCapital: e.type !== 'city',
      matchType: e.type, matchedKey: e.key, route: e.prov.route,
      confidence: e.type === 'city' ? 'alta' : e.type === 'alias' ? 'alta' : 'media',
    };
  }
  return {
    province: { ...EXTRA_PROVINCE, regio: 'TERRA INCOGNITA', es: 'Tierra ignota (procedencia no reconocida)' },
    civitas: null, matchType: 'none', matchedKey: null, regio: 'TERRA INCOGNITA',
    route: ['OCEANVS', 'GADES', 'TARRACO', 'NARBO MARTIVS'], confidence: 'ninguna',
  };
}

export function listProvinceNames() {
  return PROVINCES.map((p) => p.latin);
}
