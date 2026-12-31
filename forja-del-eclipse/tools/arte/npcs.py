"""Los habitantes de Ardehm: guías, herreros y mercaderes; y las máquinas del forjarrunas."""
from bestias import *
from monstruos import _m


def _ed(t):
    """Edad de 0 (joven) a 1 (anciano)."""
    t = max(0., (t - .35) / .65)
    return {'young': 1 - t, 'old': t} if t > .02 else 'young'


def _cara(m, a, tono_, iris, pelo_, labio='#8a4a40', malla='cuerpo'):
    p = piel(m, a, tono_, malla=malla)
    ojos(m, a, iris, malla=malla)
    cejas(m, p, a, pelo_)
    labios(m, p, a, labio)
    return p


def guardia():
    m, a = humano('guardia', sexo=0, edad=_ed(.42), musculo=.72, peso=.40, talla=1.78)
    e = a.e
    ac, bo, te = mat('acero', '#8f97a4'), mat('oro', '#c4923c'), mat('tela', '#2f5a48')
    _cara(m, a, '#c69274', '#5a8a6a', '#3a2418')
    camisa(m, a, mat('malla', '#70757d'), 1.9, malla='cuerpo')
    coraza(m, a, ac, bo, 'surcos', 'hoja', luz('#7af0b0', .6), malla='cuerpo')
    gola(m, a, ac, bo, malla='cuerpo')
    hombreras(m, a, 'placas', ac, bo, None, 1.0, 'cuerpo')
    brazales(m, a, ac, bo, 'placas', 'cuerpo')
    guantes(m, a, mat('cuero', '#4a3020'), ac, bo, 'cuerpo')
    pantalon(m, a, mat('cuero', '#3a2c22'), malla='cuerpo')
    cinturon(m, a, mat('cuero', '#4a2c1c'), bo, .065, malla='cuerpo', bolsas=2)
    faldon(m, a, te, bo, .11, .42, emblema='hoja', malla='cuerpo', off=.03)
    grebas(m, a, ac, bo, 'cuerpo')
    botas(m, a, mat('cuero', '#3e281a'), mat('cuero', '#6a4630'), 1.4, malla='cuerpo')
    capa(m, a, te, bo, 1.75, 60, .05, malla='cuerpo', broche=bo)
    pelo(m, a, mat('pelo', '#4a2c1c', luz='#96643c'), 'coleta', 'cuerpo')
    return _m(m, 'pnj', saludo='salute')


def herrera():
    m, a = humano('herrera', sexo=0, edad=_ed(.45), musculo=.95, peso=.52, talla=1.74, esc={'hand': 1.12, 'lowerarm': (1., 1.1)})
    e = a.e
    cu, bo = mat('cuero', '#5a3826', sucio=1), mat('hierro', '#8a8078')
    p = _cara(m, a, '#b67e5e', '#7a5a3a', '#7a2e16')
    q = m.parte(cu, piel='cuerpo', malla='cuerpo')  # parche
    o, r = a.c.ojos['r']
    q.cuerpo(.004 * e, 'cabeza').elipse(o + v3(0, 0, .01) * e, v3(.024, .021, .03) * e, op='&')
    franja(m, a, cu, (0, o[1] + .012 * e, 0), (.32, 1, 0), .009 * e, .004, 'cuerpo', piel_='head', liso='cabeza')
    camisa(m, a, mat('lino', '#9a8a70', sucio=1), .55, malla='cuerpo')
    pantalon(m, a, mat('tela', '#3a3630'), malla='cuerpo', suelto=.01)
    delantal(m, a, cu, bo, 'cuerpo', .80, .19)
    guantes(m, a, mat('cuero', '#6e4a2e'), mat('cuero', '#4a2e1c'), bo, 'cuerpo')
    cinturon(m, a, mat('cuero', '#3a2418'), bo, .06, malla='cuerpo', bolsas=2, off=.03)
    botas(m, a, mat('cuero', '#33231a'), bo, 1.35, malla='cuerpo')
    pelo(m, a, mat('pelo', '#8a3418', luz='#e0823c'), 'trenzas', 'cuerpo')
    arma_en(m, 'maza', 1)
    return _m(m, 'pnj', saludo='hammering')


def herrero():
    m, a = humano('herrero', sexo=1, edad=_ed(.58), musculo=1., peso=.70, talla=1.80, esc={'hand': 1.2, 'lowerarm': (1., 1.18), 'upperarm': (1., 1.12), 'neck_01': (.8, 1.2)})
    e = a.e
    cu, bo = mat('cuero', '#4e3222', sucio=1), mat('hierro', '#7c746c')
    _cara(m, a, '#a06a48', '#4a3a2a', '#2a1c14')
    pantalon(m, a, mat('tela', '#3c342e'), malla='cuerpo', suelto=.012)
    delantal(m, a, cu, bo, 'cuerpo', .82, .22)
    franja(m, a, cu, (0, a.pecho[1] + .06 * e, 0), (.55, .8, 0), .035 * e, .012, 'cuerpo', borde=bo, corta=((0, a.pecho[1] + .05 * e, 0), (a.hombro[0] * .95, .22 * e, .5)))
    guantes(m, a, mat('cuero', '#6e4a2e'), mat('cuero', '#3a2418'), bo, 'cuerpo')
    brazales(m, a, mat('cuero', '#5a3a26'), bo, 'cuero', 'cuerpo')
    cinturon(m, a, mat('cuero', '#33201a'), bo, .075, malla='cuerpo', bolsas=2, forma='martillo', off=.03)
    botas(m, a, mat('cuero', '#2e201a'), bo, 1.4, malla='cuerpo')
    barba(m, a, mat('pelo', '#3a2a20', luz='#8a7460'), .24, 'cuerpo')
    pelo(m, a, mat('pelo', '#3a2a20', luz='#8a7460'), 'corto', 'cuerpo')
    arma_en(m, 'gran_martillo', 1, esc=.8)
    return _m(m, 'pnj', saludo='hammering')


def mercader_():
    m, a = humano('mercader', sexo=1, edad=_ed(.5), musculo=.4, peso=.68, talla=1.68)
    e = a.e
    te, t2, bo = mat('tela', '#6a3a7a'), mat('tela', '#c89a3a'), mat('oro', '#d0a042')
    _cara(m, a, '#c8987a', '#5a4a2a', '#4a3020')
    tunica(m, a, te, bo, 1.45, .13, 1.6, .05, malla='cuerpo', forro=t2, abierta=16)
    pantalon(m, a, mat('tela', '#4a3a2c'), malla='cuerpo', suelto=.015)
    faldon(m, a, t2, bo, .10, .40, malla='cuerpo', off=.05, atras=False)
    cinturon(m, a, mat('cuero', '#5a3420'), bo, .08, malla='cuerpo', bolsas=3, off=.035, forma='sol')
    botas(m, a, mat('cuero', '#4a2e1e'), t2, 1.35, malla='cuerpo', punta=.05)
    barba(m, a, mat('pelo', '#5a3a24', luz='#a87a50'), .10, 'cuerpo')
    c = a.cc
    q = m.parte(te, hueso='head', k=.02 * e)  # gorra con pluma
    q.elipse(c + v3(.01, .075, -.015) * e, v3(.125, .055, .135) * e, rot(z=-10))
    m.parte(bo, hueso='head').toro(c + v3(0, .050, -.008) * e, .098 * e, .010 * e, (0, 1, .1), fz=1.14)
    m.parte(mat('pluma', '#3ad0b0', luz='#d8fff0'), hueso='head').tubo(c + v3(.085, .075, .03) * e, c + v3(.15, .19, -.03) * e, c + v3(.12, .24, -.17) * e, .020 * e, .003)
    # mochila repleta
    z = a.espalda(a.pecho[1]) - .10 * e
    b = m.parte(mat('cuero', '#7a5230'), hueso='spine_02', k=.01, malla='cuerpo+mochila')
    b.caja((0, a.pecho[1] - .02 * e, z), v3(.16, .20, .085) * e, .03 * e).caja((0, a.pecho[1] + .10 * e, z - .02 * e), v3(.17, .085, .09) * e, .03 * e)
    r = m.parte(mat('tela', '#3a6a7a'), hueso='spine_02', malla='cuerpo+mochila')
    r.cil((-.20 * e, a.pecho[1] + .235 * e, z), (.20 * e, a.pecho[1] + .235 * e, z), .055 * e, None, .01)
    r2 = m.parte(mat('tela', '#a8432e'), hueso='spine_02', malla='cuerpo+mochila')
    r2.cil((-.17 * e, a.pecho[1] + .325 * e, z), (.17 * e, a.pecho[1] + .325 * e, z), .040 * e, None, .01)
    k = m.parte(bo, hueso='spine_02', malla='cuerpo+mochila', k=.002)
    for x in (-.08, .08):
        k.toro((x * e, a.pecho[1] + .26 * e, z), .085 * e, .008 * e, (1, 0, 0), fy=1.3)
    k.caja((0, a.pecho[1] + .04 * e, z - .105 * e), v3(.026, .030, .010) * e, .004)
    f = m.parte(mat('hierro', '#6a6058'), hueso='spine_02', malla='cuerpo+mochila', k=.002)  # farol y sartén
    f.cil(v3(.205, a.pecho[1] / e - .12, z / e) * e, v3(.205, a.pecho[1] / e - .02, z / e) * e, .032 * e, .022 * e).toro(v3(.205, a.pecho[1] / e + .005, z / e) * e, .020 * e, .004 * e, (0, 0, 1))
    m.parte(luz('#ffd27a', .9), hueso='spine_02', malla='cuerpo+mochila').cil(v3(.205, a.pecho[1] / e - .10, z / e) * e, v3(.205, a.pecho[1] / e - .045, z / e) * e, .034 * e)
    f.cil(v3(-.21, a.pecho[1] / e - .06, z / e) * e, v3(-.235, a.pecho[1] / e - .06, z / e) * e, .058 * e).caps(v3(-.22, a.pecho[1] / e - .06, z / e) * e, v3(-.22, a.pecho[1] / e + .10, z / e) * e, .009 * e, .009 * e)
    return _m(m, 'pnj', saludo='greeting')


def enano():
    m, a = humano('enano', sexo=1, edad=_ed(.72), musculo=.85, peso=.75, talla=1.42, esc={'thigh': (.70, 1.12), 'calf': (.70, 1.15), 'upperarm': (.94, 1.15), 'lowerarm': (.96, 1.2), 'hand': 1.35, 'head': 1.25, 'clavicle': 1.2, 'neck_01': (.5, 1.2), 'foot': 1.2})
    e = a.e
    ac, bo, te = mat('acero', '#8a8a90'), mat('oro', '#b98a3c'), mat('tela', '#7a2e26')
    gr = mat('pelo', '#a8a49c', luz='#eeeae0', sombra='#5a5650')
    _cara(m, a, '#c08a6c', '#4a6a8a', '#b0aca4')
    camisa(m, a, mat('malla', '#6e7278'), 1.9, malla='cuerpo')
    coraza(m, a, ac, bo, 'rica', 'martillo', luz('#ffb45a', .7), malla='cuerpo')
    hombreras(m, a, 'placas', ac, bo, None, 1.05, 'cuerpo')
    brazales(m, a, ac, bo, 'placas', 'cuerpo')
    cinturon(m, a, mat('cuero', '#4a2c1c'), bo, .08, malla='cuerpo', forma='martillo', bolsas=2)
    pantalon(m, a, mat('cuero', '#3c2c22'), malla='cuerpo')
    faldon(m, a, te, bo, .12, .32, emblema='martillo', malla='cuerpo', off=.03)
    botas(m, a, mat('cuero', '#3a281c'), bo, 1.4, malla='cuerpo')
    b = m.parte(gr, hueso='neck_01', malla='cuerpo+barba', k=.02 * e, s=.03)  # barbaza trenzada
    c = v3(0, a.menton + .02 * e, a.cc[2] + a.cr[2] * .68)
    for x in (-.06, -.02, .02, .06):
        b.tubo(c + v3(x, .02, 0) * e, c + v3(x * 1.1, -.12, .055) * e, c + v3(x * .5, -.27, .035) * e, .036 * e, .016 * e)
    for i in range(3):
        b.elipse(c + v3(0, -.27 - .05 * i, .035) * e, v3(.032 - .005 * i, .030, .028 - .004 * i) * e)
    m.parte(bo, hueso='neck_01', malla='cuerpo+barba').toro(c + v3(0, -.25, .035) * e, .036 * e, .010 * e)
    barba(m, a, gr, .06, 'cuerpo')
    pelo(m, a, gr, 'corto', 'cuerpo')
    return _m(m, 'pnj', saludo='greeting')


def nomada_amiga():
    m, a = humano('nomada_amiga', sexo=0, edad=_ed(.42), musculo=.5, peso=.38, talla=1.72)
    e = a.e
    te, t2, bo = mat('lino', '#e0cfa4'), mat('tela', '#2a7a86'), mat('oro', '#dcae4c')
    _cara(m, a, '#8a5a3c', '#c08a3a', '#1e1410', '#6a2e2a')
    tunica(m, a, te, bo, 1.75, .16, 1.75, .07, malla='cuerpo', forro=t2)
    faldon(m, a, t2, bo, .10, .60, emblema='sol', malla='cuerpo', off=.05)
    cinturon(m, a, mat('cuero', '#6a3e24'), bo, .07, malla='cuerpo', forma='sol', gema=luz('#4ae8d8', .7), off=.03)
    pantalon(m, a, te, malla='cuerpo')
    zapato(m, a, mat('cuero', '#7a5030'), bo, 'cuerpo', punta=.04)
    capucha(m, a, t2, bo, 'cuerpo', honda=.7, punta=.35, sombra=False)
    m.parte(luz('#4ae8d8', .8), hueso='head').elipse((0, a.cc[1] + .066 * e, a.cc[2] + a.cr[2] + .012 * e), v3(.012, .017, .008) * e)
    capa(m, a, t2, bo, 1.8, 58, .10, malla='cuerpo')
    arma_en(m, 'baston', 2)
    return _m(m, 'pnj', saludo='greeting')


def guia():
    m, a = humano('guia', sexo=0, edad=_ed(.62), musculo=.45, peso=.36, talla=1.66)
    e = a.e
    cu, te = mat('cuero', '#4c4030', sucio=1), mat('tela', '#4a5a34', sucio=1)
    bo = mat('hueso', '#c8bc98')
    _cara(m, a, '#b4906e', '#7a9a5a', '#8a8478')
    camisa(m, a, mat('lino', '#7a7458', sucio=1), 1.7, malla='cuerpo')
    peto_cuero(m, a, cu, bo, malla='cuerpo')
    pantalon(m, a, mat('cuero', '#3a3226'), malla='cuerpo')
    cinturon(m, a, mat('cuero', '#33261a'), bo, .06, malla='cuerpo', bolsas=3)
    botas(m, a, mat('cuero', '#3a2e20', rug=.35), cu, 1.72, malla='cuerpo')  # botas altas de pantano
    guantes(m, a, cu, cu, bo, 'cuerpo')
    capa(m, a, te, None, 1.7, 64, .3, malla='cuerpo')
    sombrero(m, a, mat('cuero', '#5a4c34', sucio=1), mat('cuero', '#33261a'), 'cuerpo', alto=.13, ala_=.21)
    pelo(m, a, mat('pelo', '#a8a090', luz='#e0dccc'), 'coleta', 'cuerpo')
    r = m.parte(mat('madera', '#6a5a40'), hueso='hand_r')  # pértiga con farol
    h = a.muneca * v3(-1, 1, 1) + v3(-.075, -.01, .02) * e
    r.caps(h - v3(0, .95, 0) * e, h + v3(0, .85, 0) * e, .015 * e, .013 * e).tubo(h + v3(0, .85, 0) * e, h + v3(0, .98, .06) * e, h + v3(0, .90, .20) * e, .013 * e, .009 * e)
    f = m.parte(mat('hierro', '#5a5048'), hueso='hand_r', k=.002)
    o = h + v3(0, .80, .20) * e
    f.cil(o + v3(0, .055, 0) * e, o + v3(0, .075, 0) * e, .045 * e, .015 * e).cil(o - v3(0, .06, 0) * e, o - v3(0, .045, 0) * e, .042 * e).caps(o + v3(0, .07, 0) * e, o + v3(0, .11, 0) * e, .005 * e, .005 * e)
    for i in range(4):
        d = v3(np.cos(i * 1.571), 0, np.sin(i * 1.571)) * .038 * e
        f.caps(o + d - v3(0, .05, 0) * e, o + d + v3(0, .06, 0) * e, .004 * e, .004 * e)
    m.parte(luz('#d8ff8a', 1.), hueso='hand_r').elipse(o, v3(.026, .038, .026) * e)
    return _m(m, 'pnj', saludo='greeting')


def nordica():
    m, a = humano('nordica', sexo=0, edad=_ed(.40), musculo=.8, peso=.42, talla=1.84)
    e = a.e
    ac, bo, te = mat('acero', '#a4b0bf'), mat('oro', '#c8ccd4', luz='#ffffff'), mat('tela', '#2f527e')
    pe = mat('pelambre', '#d4dae0', esc=.6)
    _cara(m, a, '#dcb49a', '#5aa0d8', '#c8a468')
    camisa(m, a, mat('malla', '#8a94a2'), 1.9, malla='cuerpo')
    coraza(m, a, ac, bo, 'surcos', 'estrella', luz('#8adcff', .8), malla='cuerpo')
    hombreras(m, a, 'piel', pe, ac, None, 1.1, 'cuerpo')
    brazales(m, a, ac, bo, 'placas', 'cuerpo')
    guantes(m, a, mat('cuero', '#5a4a3c'), ac, bo, 'cuerpo')
    pantalon(m, a, mat('tela', '#3a4658'), malla='cuerpo')
    cinturon(m, a, mat('cuero', '#4a3222'), bo, .07, malla='cuerpo', forma='estrella')
    faldar_piel(m, a, pe, .24, 'cuerpo')
    faldon(m, a, te, bo, .10, .50, emblema='estrella', malla='cuerpo', off=.05)
    botas(m, a, mat('cuero', '#5a4030'), mat('cuero', '#7a5a40'), 1.42, malla='cuerpo', pelo=pe)
    capa(m, a, te, None, 1.78, 60, .06, cuello=pe, malla='cuerpo')
    pelo(m, a, mat('pelo', '#d8b878', luz='#fff0c4'), 'trenzas', 'cuerpo')
    arma_en(m, 'lanza', 4)
    return _m(m, 'pnj', saludo='salute')


def anciano():
    m, a = humano('anciano', sexo=1, edad=_ed(.98), musculo=.2, peso=.30, talla=1.68)
    e = a.e
    te, t2, bo = mat('tela', '#4a4658', sucio=1), mat('tela', '#2c2a38'), mat('oro', '#a89868')
    bl = mat('pelo', '#d8d4cc', luz='#ffffff', sombra='#8a8680')
    _cara(m, a, '#c0a08c', '#8ab0b8', '#d8d4cc')
    tunica(m, a, te, bo, 1.88, .16, 1.85, .08, rag=.14, malla='cuerpo', forro=t2)
    esclavina(m, a, t2, bo, 'cuerpo', .26, .12)
    cinturon(m, a, mat('cuero', '#4a3a2a'), bo, .05, malla='cuerpo', bolsas=1, off=.03)
    zapato(m, a, mat('cuero', '#4a3828'), bo, 'cuerpo')
    barba(m, a, bl, .34, 'cuerpo')
    pelo(m, a, bl, 'largo', 'cuerpo')
    h = a.muneca * v3(-1, 1, 1) + v3(-.075, -.01, .02) * e  # cayado con candil
    r = m.parte(mat('madera', '#5a4a38'), hueso='hand_r', k=.01)
    r.caps(h - v3(0, .92, 0) * e, h + v3(0, .55, 0) * e, .017 * e, .015 * e).toro(h + v3(0, .66, 0) * e, .085 * e, .014 * e, (0, 0, 1), arco=140)
    m.parte(luz('#9af0d8', 1.), hueso='hand_r').elipse(h + v3(0, .65, 0) * e, v3(.030, .042, .030) * e)
    llaves = m.parte(bo, hueso='pelvis', k=.002)
    for i in range(3):
        o = v3(.15 + .012 * i, a.pelvis[1] / e - .06, .10 - .02 * i) * e
        llaves.toro(o, .014 * e, .004 * e, (0, 0, 1)).caps(o - v3(0, .014, 0) * e, o - v3(0, .075, 0) * e, .004 * e, .004 * e).caja(o - v3(-.010, .068, 0) * e, v3(.010, .008, .003) * e, .001)
    return _m(m, 'pnj', saludo='pray')


def espectro_amigo():
    m, a = sin_cuerpo('espectro_amigo', sexo=1, edad={'old': .6, 'young': .4}, musculo=1., peso=.62, talla=1.95, esc={'hand': 1.25, 'upperarm': (1., 1.15), 'lowerarm': (1.05, 1.2), 'neck_01': (.7, 1.25)})
    m.c = m.c0
    m.oculta_en_cuerpo = False
    e = a.e
    es, bo, fu = mat('espectro', '#7ab8d8', cluz='#c8f0ff', brillo=.8, luz='#e8fbff'), mat('oro', '#e8c878', emite=.25, cluz='#ffe8a8'), luz('#ffe8a8', 1.)
    p = m.parte(es, piel='cuerpo', malla='cuerpo')
    p.cuerpo(.002 * e, .006).cuerpo(.002 * e, 'cabeza').cuerpo(.002 * e, 'manos').plano((0, a.pelvis[1] - .30 * e, 0), (0, -1, 0), op='&')
    ojos_luz(m, a, '#fff4c8', 1.2)
    delantal(m, a, mat('espectro', '#c89a5a', cluz='#ffd890', brillo=.6), bo, 'cuerpo', .72, .20)
    hombreras(m, a, 'placas', bo, bo, None, 1.1, 'cuerpo')
    brazales(m, a, bo, bo, 'placas', 'cuerpo')
    cinturon(m, a, bo, bo, .08, malla='cuerpo', forma='martillo', gema=fu, off=.03)
    c = v3(0, a.menton + .03 * e, a.cc[2] + a.cr[2] * .62)
    b = m.parte(mat('espectro', '#d8e8f0', cluz='#ffffff', brillo=1.), hueso='neck_01', malla='cuerpo+barba', k=.012 * e)
    for i in range(9):
        x = (i - 4) * .020
        b.tubo(c + v3(x, 0, .02 - abs(x) * .5) * e, c + v3(x * 1.2, -.16, .07) * e, c + v3(x * .5, -.36 + abs(x) * 1.6, .04) * e, .026 * e, .003)
    t = m.parte(es, piel='falda', malla='cuerpo+jirones', k=.02)  # se deshace en jirones
    for i in range(14):
        f = i * .4488
        d = v3(np.cos(f) * .15, 0, np.sin(f) * .12)
        t.tubo(v3(0, a.pelvis[1] - .12 * e, 0) + d * e, v3(0, a.pelvis[1] - .45 * e, 0) + d * 1.4 * e, v3(.05 * np.sin(i * 2.), a.pelvis[1] - (.72 + .10 * (i % 3)) * e, .05 * np.cos(i * 3.)) + d * .8 * e, .075 * e, .004)
    halo(m, a, bo, .20, 'cuerpo', puntas=8)
    return _m(m, 'pnj', vuela=.25, saludo='greeting', alfa=.82, brillo='#ffe8a8')


def golem_hierro():
    m, a = sin_cuerpo('golem_hierro', sexo=1, musculo=1., peso=.7, talla=1.95)
    hi, br, fu = mat('hierro', '#6a625c'), mat('oro', '#a87a3a', sucio=.8), luz('#ffb04a', 1.)
    golem(m, a, hi, br, fu, 'metal', 1.10)
    e = a.e
    y = a.pecho[1]
    m.parte(fuego('#ff9a2a'), hueso='spine_03').cil((0, y, a.frente(y) + .02 * e), (0, y, a.frente(y) + .14 * e), .085 * e)
    r = m.parte(br, hueso='spine_03', k=.004)
    r.toro((0, y, a.frente(y) + .15 * e), .095 * e, .020 * e, (0, 0, 1))
    for i in range(3):
        r.caps((-.09 * e, y + (.045 * i - .045) * e, a.frente(y) + .15 * e), (.09 * e, y + (.045 * i - .045) * e, a.frente(y) + .15 * e), .009 * e, .009 * e)
    for s in (-1, 1):  # chimeneas
        r.cil(v3(.13 * s, y / e + .20, -.18) * e, v3(.16 * s, y / e + .48, -.24) * e, .045 * e, .055 * e).cil(v3(.155 * s, y / e + .40, -.225) * e, v3(.165 * s, y / e + .55, -.25) * e, .040 * e, op='-')
    return _m(m, 'pesado', 1., brillo='#ffb04a')


def torreta():
    r = rig_nuevo('torreta', [('raiz', None, (0, 0, 0)), ('torre', 'raiz', (0, .62, 0)), ('canon', 'torre', (0, .82, .04))])
    m = Modelo('torreta', rig=r, L=1.2)
    m.meta = {'rig': 'torreta', 'marcha': 1}
    hi, br, ma, fu = mat('hierro', '#6a665f'), mat('oro', '#b08240', sucio=.6), mat('madera', '#6a4a2e'), luz('#ffb060', 1.)
    p = m.parte(ma, k=.01, hueso='raiz')
    for i in range(3):
        f = i * 2.094 + .52
        d = v3(np.sin(f), 0, np.cos(f))
        p.caps(v3(0, .60, 0), d * .52 + v3(0, .03, 0), .048, .040)
        m.parte(hi, hueso='raiz').cil(d * .47 + v3(0, .0, 0), d * .53 + v3(0, .10, 0), .062, .050).toro(d * .26 + v3(0, .32, 0), .056, .012, d * .52 - v3(0, .57, 0))
    q = m.parte(hi, hueso='torre', k=.01)
    q.cil((0, .56, 0), (0, .68, 0), .17, .14, .02).caja((0, .80, .0), (.045, .16, .10), .02, sim=False).caja((.14, .80, 0), (.025, .14, .09), .015).caja((-.14, .80, 0), (.025, .14, .09), .015)
    m.parte(br, hueso='torre').toro((0, .62, 0), .165, .018).cil((-.18, .84, .02), (.18, .84, .02), .032)
    c = m.parte(hi, hueso='canon', k=.008)
    c.cil((0, .84, -.24), (0, .86, .36), .095, .072, .01).cil((0, .858, .34), (0, .865, .46), .095, .105, .01).cil((0, .858, .20), (0, .87, .60), .052, op='-', mat=mat('lava', '#3a1a0e', emite=.5, cluz='#ffb04a')).elipse((0, .84, -.26), .098)
    b = m.parte(br, hueso='canon', k=.002)
    for z in (-.16, .02, .20):
        b.toro((0, .85, z), .094 - .022 * (z + .16), .014, (0, .03, 1))
    for i in range(6):
        m.parte(fu, hueso='canon').caja((.092 * np.sin(i * 1.047), .845 + .092 * np.cos(i * 1.047), -.07), (.010, .004, .05), .002, rot(z=-60 * i))
    b.tubo((0, .93, -.22), (0, 1.06, -.26), (0, 1.02, -.36), .020, .012)
    return _m(m, 'torreta', 1., brillo='#ffb060')


PNJ = {'guardia': guardia, 'herrera': herrera, 'herrero': herrero, 'mercader': mercader_, 'enano': enano, 'nomada_amiga': nomada_amiga, 'guia': guia, 'nordica': nordica, 'anciano': anciano, 'espectro_amigo': espectro_amigo}
MAQUINAS = {'golem_hierro': golem_hierro, 'torreta': torreta}
