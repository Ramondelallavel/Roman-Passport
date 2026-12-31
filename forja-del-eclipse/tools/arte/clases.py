"""Aspecto de las diez clases: cuerpos y cinco niveles de equipo por clase."""
import numpy as np
from cuerpo import Cuerpo
from esculpe import Modelo, mat, luz, fuego, rot, v3
from piezas import *

# cuerpo principal y alternativo de cada clase (el equipo se modela sobre el principal y se adapta al otro)
CUERPOS = {
    'hombre_enorme': dict(sexo=1, musculo=1., peso=.72, talla=2.02, esc={'hand': 1.12, 'neck_01': (.92, 1.12)}, det={'torso/torso-vshape-incr': .5}),
    'hombre_fuerte': dict(sexo=1, musculo=.86, peso=.54, talla=1.88, esc={'hand': 1.1}, det={'torso/torso-vshape-incr': .3}),
    'hombre_agil': dict(sexo=1, musculo=.72, peso=.4, talla=1.84, esc={'hand': 1.08}),
    'hombre_delgado': dict(sexo=1, musculo=.55, peso=.36, talla=1.82, esc={'hand': 1.08}),
    'hombre_anciano': dict(sexo=1, edad={'young': .35, 'old': .65}, musculo=.42, peso=.3, talla=1.80, esc={'hand': 1.12}),
    'mujer_agil': dict(sexo=0, musculo=.66, peso=.38, talla=1.72, esc={'hand': 1.1}),
    'mujer_atletica': dict(sexo=0, musculo=.72, peso=.42, talla=1.76, esc={'hand': 1.1}),
    'mujer_fuerte': dict(sexo=0, musculo=.88, peso=.5, talla=1.82, esc={'hand': 1.1}),
    'mujer_enorme': dict(sexo=0, musculo=1., peso=.66, talla=1.94, esc={'hand': 1.12}),
    'mujer_anciana': dict(sexo=0, edad={'young': .45, 'old': .55}, musculo=.45, peso=.34, talla=1.70, esc={'hand': 1.12}),
}
PAR = {'barbaro': ('hombre_enorme', 'mujer_enorme'), 'caballero': ('hombre_fuerte', 'mujer_fuerte'), 'asesino': ('mujer_agil', 'hombre_agil'), 'mago': ('hombre_delgado', 'mujer_agil'),
       'cazador': ('mujer_atletica', 'hombre_agil'), 'paladin': ('mujer_fuerte', 'hombre_fuerte'), 'nigromante': ('hombre_anciano', 'mujer_anciana'), 'druida': ('mujer_atletica', 'hombre_agil'),
       'forjarrunas': ('hombre_fuerte', 'mujer_fuerte'), 'segador': ('hombre_agil', 'mujer_atletica')}
_c = {}


def cuerpo(n):
    if n not in _c:
        _c[n] = Cuerpo(**CUERPOS[n])
    return _c[n]


H = '#5d6067'


def barbaro(m, a, t):
    cu, cu2 = mat('cuero', '#6a4226' if t < 4 else '#3a2620'), mat('cuero', '#3a2618')
    hi = mat('hierro', ['#6b6660', '#74706a', '#6a6c74', '#46444c', '#2c2830'][t - 1])
    bo = mat('oro', ['#8a7a5e', '#9a8258', '#a97f3f', '#a8562e', '#d8912f'][t - 1])
    pe = mat('pelambre', ['#7a6248', '#6d553c', '#584434', '#3d3436', '#5a2a22'][t - 1], esc=.55)
    te = mat('tela', ['#6b5038', '#7a3a2a', '#7a2a22', '#5a1a1c', '#7a1a18'][t - 1])
    fu = luz(['#ff7a2a', '#ff7a2a', '#ff7a2a', '#ff3c1e', '#ff8a1e'][t - 1], .9)
    e = a.e
    # pecho: correas cruzadas
    yp = a.pecho[1] + .10 * e
    franja(m, a, cu, (0, yp, 0), (.72, .69, 0), .062 * e, .010, borde=bo if t > 1 else None, corta=((0, a.pecho[1], 0), (a.hombro[0] * .92, .25 * e, .5)))
    if t > 1:
        franja(m, a, cu, (0, yp, 0), (-.72, .69, 0), .062 * e, .012, borde=bo, corta=((0, a.pecho[1], 0), (a.hombro[0] * .92, .25 * e, .5)))
        z = a.frente(yp) + .02 * e
        if t < 3:
            hebilla(m, a, hi, (0, yp, z), .05, disco(.05 * e), None, hueso='spine_03')
        else:
            calavera(m, (0, yp, z + .012 * e), .062 * e, mat('hueso') if t < 5 else bo, 'pecho', 'spine_03', ojos_=fu if t > 3 else None)
    if t >= 4:  # media coraza abdominal
        q = m.parte(hi, malla='pecho', hueso='spine_01', s=.02)
        for i in range(3):
            q = m.parte(hi, malla='pecho', hueso=['spine_01', 'spine_02', 'spine_02'][i], s=.02)
            y = a.cintura[1] + (-.03 + .05 * i) * e
            q.cuerpo((.018 + .003 * i) * e, .014).plano((0, y + .03 * e, 0), (0, 1, 0), op='&').plano((0, y - .028 * e, 0), (0, -1, 0), op='&').plano((0, y - .018 * e, 0), (0, 1, 0), op='p', mat=bo, rel=.004 * e)
    cinturon(m, a, cu2, bo if t > 1 else hi, .075 + .006 * t, forma='sol' if t > 2 else 'rombo', gema=fu if t > 3 else None, bolsas=2 if t < 4 else 0, borde=hi if t > 1 else None, off=.022)
    # hombros
    if t == 1:
        hombreras(m, a, 'cuero', cu, hi, None, 1.0, lados=(1, 0))
        franja(m, a, cu, (a.hombro[0] + .10 * e, 0, 0), (1, 0, 0), .035 * e, .008, 'hombreras')
    elif t == 2:
        hombreras(m, a, 'piel', pe, bo, None, 1.05)
    elif t == 3:
        hombreras(m, a, 'piel', pe, bo, None, 1.12)
        hombreras(m, a, 'placas', hi, bo, 'pinchos', 1.0)
    elif t == 4:
        hombreras(m, a, 'piel', pe, bo, None, 1.2)
        hombreras(m, a, 'grande', hi, bo, 'cuernos', 1.08, gema=fu)
    else:
        hombreras(m, a, 'piel', pe, bo, None, 1.22)
        hombreras(m, a, 'grande', hi, bo, 'calavera', 1.16)
        hombreras(m, a, 'placas', hi, bo, 'pinchos', 1.06)
    # brazos
    brazales(m, a, cu if t < 3 else hi, bo if t > 1 else hi, 'cuero' if t < 3 else 'placas', extra='pinchos' if t > 3 else None, t0=1.2)
    if t in (2, 3, 4, 5):
        brazales(m, a, cu2, pe, 'piel', t0=1.12, t1=1.3)
    if t >= 3:
        guantes(m, a, cu2, hi, bo, garras=mat('hueso') if t == 5 else None)
    else:
        vendas(m, a, mat('venda', '#8a7a62'), 1.8, 1.99)
        guantes(m, a, cu2)
    # piernas
    pantalon(m, a, mat('cuero', '#4c3626'), 1.6, .007, suelto=.10)
    faldon(m, a, te, bo if t > 1 else None, .12, .40 + .03 * t, rag=.10 if t != 5 else .16)
    if t > 1:
        faldar_piel(m, a, pe, .19 + .02 * t)
    if t > 2:
        escarcelas(m, a, hi, bo, .2)
    if t > 3:
        rodilleras(m, a, hi, bo, pincho=True)
    botas(m, a, cu2, cu if t < 3 else hi, 1.38, pelo=pe, correas=2)
    if t >= 4:
        grebas(m, a, hi, bo)
    # cabeza
    if t == 1:
        diadema(m, a, cu)
    elif t == 2:
        casco_abierto(m, a, hi, bo, carrillera=False, cuernos=mat('hueso', '#cbb890'), tam_c=.8)
    elif t == 3:
        casco_abierto(m, a, hi, bo, cuernos=mat('hueso', '#d2c09a'), tam_c=1.25)
    elif t == 4:
        yelmo_cerrado(m, a, hi, bo, visera='te', cuernos=mat('hueso', '#a8937a'), brillo='#ff3c1e')
        cornamenta(m, a, mat('hueso', '#a8937a'), estilo='demonio', tam=.9)
    else:
        yelmo_cerrado(m, a, hi, bo, visera='te', cuernos=mat('hueso', '#2e2428', cluz='#ff7a1e'), brillo='#ff8a1e')
        cornamenta(m, a, bo, estilo='carnero', tam=1.15)
        cornamenta(m, a, bo, estilo='demonio', tam=1.15)


def caballero(m, a, t):
    ac = mat('acero' if t > 1 else 'hierro', ['#767a80', '#8b929c', '#93a0b4', '#a3b2c8', '#343848'][t - 1])
    bo = mat('oro' if t > 1 else 'hierro', ['#6d6a62', '#9a7a48', '#b0883c', '#c99a3c', '#8f7bff'][t - 1])
    te = mat('tela', ['#4a5a78', '#2f4f86', '#26407a', '#1f3f9a', '#1c1838'][t - 1])
    cu, ma = mat('cuero', '#3a2a20'), mat('malla', '#6d737d' if t < 5 else '#3a3d4c')
    az = luz(['#59b8ff', '#59b8ff', '#59b8ff', '#59c8ff', '#9a7bff'][t - 1], .85)
    e = a.e
    camisa(m, a, ma, 1.1 if t == 1 else 1.6)
    if t == 1:
        peto_cuero(m, a, te, bo, .014, puntadas=False)
        glifo(m.partes[-1], (0, a.pecho[1] + .06 * e, a.frente(a.pecho[1] + .06 * e)), .07 * e, bo, tipo=4, e=e, gr=.006)
    else:
        coraza(m, a, ac, bo, {2: 'lisa', 3: 'surcos', 4: 'rica', 5: 'rica'}[t], {2: None, 3: 'cruz', 4: 'estrella', 5: 'luna'}[t], az if t > 3 else None)
        gola(m, a, ac, bo, .05 if t < 4 else .065)
    cinturon(m, a, cu, bo, forma='rombo' if t < 4 else 'sol', gema=az if t > 3 else None, bolsas=2 if t < 3 else 0)
    if t == 1:
        hombreras(m, a, 'cuero', cu, ac)
    elif t < 4:
        hombreras(m, a, 'placas', ac, bo, 'cresta' if t == 3 else None, .98 + .04 * t)
    else:
        hombreras(m, a, 'grande', ac, bo, 'cresta' if t == 4 else 'pinchos', 1.05 if t == 4 else 1.12, gema=az)
        hombreras(m, a, 'placas', ac, bo, None, 1.0)
    brazales(m, a, cu if t == 1 else ac, bo, 'cuero' if t == 1 else 'placas', gema=az if t == 5 else None, extra='aleta' if t == 5 else None)
    if t > 1:
        codales(m, a, ac, bo, aleta=t > 2)
    guantes(m, a, cu, ac if t > 1 else None, bo)
    pantalon(m, a, ma if t > 1 else mat('tela', '#4a4238'))
    if t > 1:
        escarcelas(m, a, ac, bo, .2 + .01 * t)
    if t > 2:
        quijotes(m, a, ac, bo)
    faldon(m, a, te, bo if t > 1 else None, .11, .34 + .03 * t, emblema='estrella' if t > 2 else None, rag=0 if t < 5 else .12)
    if t == 1:
        botas(m, a, cu, mat('cuero', '#5b4430'))
    else:
        rodilleras(m, a, ac, bo, aleta=t > 2)
        grebas(m, a, ac, bo, extra='alas' if t == 5 else None)
    if t == 1:
        casco_abierto(m, a, ac, bo, carrillera=False)
    elif t == 2:
        casco_abierto(m, a, ac, bo, cresta=True)
    elif t == 3:
        yelmo_cerrado(m, a, ac, bo, cresta=True)
    elif t == 4:
        yelmo_cerrado(m, a, ac, bo, cresta=mat('pluma', '#2a5ac8'), brillo='#59c8ff')
    else:
        yelmo_cerrado(m, a, ac, bo, visera='ranura', brillo='#a98cff', corona=bo, cresta=mat('espectro', '#5a3ad8', cluz='#b49cff', brillo=.9))
    if t > 2:
        capa(m, a, te, bo, largo=[0, 0, 1.35, 1.8, 1.9][t - 1], broche=bo, rag=0 if t < 5 else .12)


def asesino(m, a, t):
    cu = mat('cuero', ['#4a3830', '#3f3036', '#35283a', '#2b2234', '#1c1826'][t - 1])
    c2 = mat('cuero', ['#2f2420', '#2a2024', '#241c28', '#1c1622', '#120f1a'][t - 1])
    bo = mat('hierro' if t < 4 else 'acero', ['#6a625a', '#75707a', '#8a86a0', '#a79cc8', '#8d6bff'][t - 1])
    te = mat('tela', ['#4a3c46', '#55304f', '#5a2a66', '#4a1f66', '#2a1450'][t - 1])
    vi = luz(['#b45cff', '#b45cff', '#c05cff', '#c84cff', '#a05cff'][t - 1], .9)
    e = a.e
    camisa(m, a, mat('lino', '#4c4650') if t == 1 else te, 1.5 if t < 3 else 1.9)
    peto_cuero(m, a, cu, bo if t > 1 else c2)
    if t > 1:
        franja(m, a, c2, (0, a.pecho[1] + .06 * e, 0), (.75, .66, 0), .04 * e, .019, borde=bo, corta=((0, a.pecho[1] + .0 * e, 0), (a.hombro[0] * .85, .24 * e, .5)))
    if t > 2:  # placas ligeras
        yp = a.pecho[1] + .115 * e
        q = m.parte(bo if t > 3 else c2, malla='pecho', hueso='spine_03', s=.01)
        q.cuerpo(.021 * e, .014)
        f = poli((0, .055), (.06, .10), (.125, .085), (.105, -.02), (.04, -.055), (0, -.13), esp=True) * e
        q.prisma(f, (0, yp, .3), .3, op='&').prisma(f, (0, yp, .3), .3, op='p', modo=2, off=.007 * e, mat=bo if t < 4 else te, rel=.003 * e)
        if t > 3:
            glifo(q, (0, yp - .01 * e, .2), .045 * e, vi, tipo=3, e=e, prof=.3)
    cinturon(m, a, c2, bo, .05, bolsas=4 if t < 4 else 2, gema=vi if t > 3 else None)
    franja(m, a, c2, (0, a.pelvis[1] + .03 * e, 0), (.28, .96, 0), .032 * e, .024, borde=None, liso=.012)
    if t == 1:
        franja(m, a, c2, (a.hombro[0] + .07 * e, 0, 0), (1, 0, 0), .05 * e, .012, 'hombreras')
    elif t < 4:
        hombreras(m, a, 'cuero', cu, bo, None, .92 + .04 * t, lados=(1, 1) if t == 3 else (1, 0))
    else:
        hombreras(m, a, 'placas', c2, bo, 'pinchos' if t == 4 else None, 1.0)
        if t == 5:
            q = m.parte(bo, malla='hombreras', hueso='hombro_l', s=.01, sim=True)
            for i in range(3):
                q.prisma(luna(.095 - .016 * i) * e, a.hombro + v3(.03 + .03 * i, .085 - .02 * i, 0) * e, .006 * e, rot(y=90, z=-20 - 14 * i), bisel=.5)
    if t < 3:
        vendas(m, a, mat('venda', '#6d6066'), 1.12, 1.95)
    brazales(m, a, cu, bo, 'cuero', t0=1.25, extra='aleta' if t > 2 else None, gema=vi if t == 5 else None)
    guantes(m, a, c2, garras=bo if t > 3 else None)
    pantalon(m, a, mat('tela', '#2f2a34'), suelto=.06)
    faldon(m, a, te, bo if t > 2 else None, .075, .36 + .04 * t, rag=.14, atras=t > 1)
    if t > 1:
        escarcelas(m, a, cu, bo, .15 + .01 * t)
    franja(m, a, c2, (0, a.pierna(.45)[0][1], 0), (.05, 1, 0), .03 * e, .015, 'pantalones', corta=((.3, .6, 0), (.29, .5, .5)))
    botas(m, a, c2, cu if t < 3 else bo, 1.1 if t > 2 else 1.3, correas=3, punta=.02)
    if t > 2:
        rodilleras(m, a, cu, bo, aleta=False)
    if t == 1:
        bufanda(m, a, te, colas=1)
        media_mascara(m, a, te)
    else:
        capucha(m, a, te if t < 4 else c2, bo if t > 2 else None, punta=.5 + .1 * t)
        media_mascara(m, a, c2, bo)
        if t > 2:
            bufanda(m, a, te, colas=2, largo=.45 + .06 * t)
        q = m.parte(vi, malla='yelmo', hueso='head', s=.01, sim=True)
        if t > 3:
            q.elipse(a.c.ojos['l'][0] + v3(.002, 0, .016) * e, v3(.017, .0065, .006) * e, rot(z=12))
    if t >= 4:
        capa(m, a, te, bo, 1.5 if t == 4 else 1.75, 56, .3, sep=.02)


def mago(m, a, t):
    te = mat('tela', ['#4a5a7a', '#33508e', '#28429a', '#2238a8', '#1a1840'][t - 1])
    t2 = mat('tela', ['#5d5648', '#8a7a5c', '#d8cdb4', '#e6dcc4', '#3a2a78'][t - 1])
    bo = mat('oro' if t > 1 else 'soga', ['#8a7148', '#a88444', '#bd9240', '#d4a640', '#e0b858'][t - 1])
    cr = luz(['#56b4ff', '#56b4ff', '#5cc4ff', '#66d4ff', '#b48cff'][t - 1], .9)
    e = a.e
    tunica(m, a, te, bo if t > 1 else None, 1.78 if t < 5 else 1.85, .13 + .015 * t, 1.75 if t < 3 else 1.88, .035 + .012 * t, rag=.05 if t == 1 else 0, abierta=0 if t < 4 else 20)
    if t > 3:
        pantalon(m, a, t2, 1.9, .006)
        tunica(m, a, t2, bo, 1.6, .10, 0, off=.008)
    cinturon(m, a, mat('cuero', '#4a3426') if t > 1 else bo, bo if t > 1 else None, .05, forma='estrella' if t > 2 else 'rombo', gema=cr if t > 1 else None, bolsas=2 if t < 3 else 0)
    if t > 1:
        faldon(m, a, t2, bo, .06, .55 + .03 * t, atras=False, emblema=None, malla='pecho', off=.045)
    if t > 2:
        q = [p for p in m.partes if p.malla == 'pecho'][0]
        for i in range(3):
            pass
    if t == 1:
        esclavina(m, a, te, None, largo=.15, rag=.1)
    elif t == 2:
        esclavina(m, a, te, bo, largo=.19)
    elif t == 3:
        esclavina(m, a, t2, bo, largo=.24)
        esclavina(m, a, te, bo, largo=.17)
        cristales(m, cr, a.hombro + v3(.03, .055, 0) * e, .11 * e, 4, 'hombreras', 'hombro_l', (.35, 1, 0), sim=True)
    else:
        esclavina(m, a, t2, bo, largo=.25)
        collar_alto(m, a, te, bo, .17 + .03 * (t - 4), 0 if t == 4 else 5)
        hombreras(m, a, 'placas', bo, bo, None, .98)
        cristales(m, cr, a.hombro + v3(.05, .075, 0) * e, (.14 + .03 * (t - 4)) * e, 5, 'hombreras', 'hombro_l', (.45, 1, 0), sim=True)
    if t < 3:
        vendas(m, a, mat('venda', '#8d836e'), 1.5, 1.98)
    else:
        brazales(m, a, bo, t2, 'placas', gema=cr)
    guantes(m, a, mat('cuero', '#4a382c' if t < 5 else '#1c1830'), garras=None)
    botas(m, a, mat('cuero', '#4a3628'), mat('cuero', '#6a5038'), 1.4, punta=.03)
    pantalon(m, a, mat('tela', '#3a3844'), 1.9, .005)
    if t == 1:
        capucha(m, a, te, None, punta=.3)
    elif t == 2:
        sombrero(m, a, te, bo)
    elif t == 3:
        capucha(m, a, te, bo, punta=.7)
        diadema(m, a, bo, cr, puntas=1)
    elif t == 4:
        sombrero(m, a, te, bo, alto=.42, ala_=.23)
        halo(m, a, bo, .17, z=-.12, y=.03)
    else:
        capucha(m, a, te, bo, punta=.8)
        diadema(m, a, bo, cr, puntas=5)
        halo(m, a, cr, .21, puntas=12, z=-.16, y=.04)
    if t == 5:
        capa(m, a, te, bo, 1.9, 60, .08, sep=.05)


def cazador(m, a, t):
    te = mat('tela', ['#5a6040', '#3f5a36', '#2f5030', '#274830', '#12302e'][t - 1])
    cu = mat('cuero', ['#6a4a30', '#5f4028', '#523620', '#40301e', '#231e22'][t - 1])
    c2 = mat('cuero', ['#46301f', '#3c281a', '#332216', '#2a1e14', '#151216'][t - 1])
    bo = mat('hierro' if t < 3 else 'oro', ['#6d655a', '#7d7568', '#9a7a44', '#a98a48', '#46d8b0'][t - 1])
    pe = mat('pelambre', ['#8a7a60', '#8a7a60', '#7a6448', '#6a5a4a', '#2a3a3c'][t - 1], esc=.5)
    ve = luz(['#7cff6a', '#7cff6a', '#7cff6a', '#8cff5a', '#4affc8'][t - 1], .85)
    e = a.e
    camisa(m, a, te if t < 3 else mat('lino', '#5b5a44'), 1.7)
    if t < 3:
        peto_cuero(m, a, cu, c2)
    else:
        peto_cuero(m, a, mat('escama', '#4a5236' if t < 5 else '#1c3434', frec=.8, rel=.9), bo)
        q = m.parte(cu, malla='pecho', hueso='spine_03', s=.01)
        yp = a.pecho[1] + .10 * e
        f = poli((0, .10), (.05, .125), (.13, .09), (.11, -.02), (0, -.075), esp=True) * e
        q.cuerpo(.022 * e, .014).prisma(f, (0, yp, .3), .3, op='&').prisma(f, (0, yp, .3), .3, op='p', modo=2, off=.008 * e, mat=bo, rel=.0035 * e)
        glifo(q, (0, yp + .02 * e, .2), .04 * e, bo if t < 4 else ve, tipo=0 if t < 5 else 3, e=e, prof=.3)
    franja(m, a, c2, (0, a.pecho[1] + .05 * e, 0), (-.72, .69, 0), .045 * e, .026, borde=bo if t > 1 else None, corta=((0, a.pecho[1] + .0 * e, 0), (a.hombro[0] * .9, .26 * e, .5)))
    cinturon(m, a, c2, bo, .055, forma='hoja', bolsas=4, gema=ve if t > 3 else None)
    if t == 1:
        hombreras(m, a, 'cuero', cu, c2, None, .9, lados=(1, 0))
    elif t == 2:
        hombreras(m, a, 'cuero', cu, bo, None, 1.0)
    elif t == 3:
        hombreras(m, a, 'piel', pe, bo, None, .86)
        hombreras(m, a, 'cuero', cu, bo, None, 1.04, lados=(1, 0))
    else:
        hombreras(m, a, 'cuero', cu, bo, None, 1.05)
        hojas(m, a, mat('pluma', '#3f5a34' if t == 4 else '#1c5a54', esc=.6), a.hombro + v3(.05, .015, 0) * e, v3(.115, .085, .11) * e, 26, 'hombreras', 'hombro_l', .105, hacia=(.7, -.7, 0))
        if t == 5:
            q = m.parte(bo, malla='hombreras', hueso='hombro_l', s=.01, sim=True)
            for i in range(2):
                q.prisma(ala(.27 - .06 * i, 5), a.hombro + v3(.0, .06 + .03 * i, -.03 - .035 * i) * e, .0055 * e, rot(y=30 + 14 * i, z=36 - 6 * i, x=-12), bisel=.3)
    brazales(m, a, cu, bo, 'cuero', gema=ve if t == 5 else None)
    if t > 2:
        codales(m, a, cu, bo, aleta=False)
    guantes(m, a, c2)
    pantalon(m, a, mat('cuero', '#4a4030') if t < 5 else mat('cuero', '#1f1c22'), suelto=.05)
    if t > 1:
        faldon(m, a, te, bo if t > 2 else None, .13, .28 + .03 * t, rag=.10, delante=False)
        escarcelas(m, a, cu, bo, .17 + .01 * t)
    botas(m, a, c2, cu if t < 4 else bo, 1.12 if t > 1 else 1.35, correas=3, pelo=pe if t in (3, 4) else None)
    if t > 3:
        rodilleras(m, a, cu, bo, aleta=False)
    if t == 1:
        bufanda(m, a, te, colas=1, largo=.35)
        diadema(m, a, cu, ancho=.012)
    else:
        capucha(m, a, te, bo if t > 2 else None, punta=.6)
        if t > 2:
            q = m.parte(mat('pluma', '#c8b27a' if t < 5 else '#4affc8', esc=.6), malla='yelmo', hueso='head', s=.01)
            for i in range(2 if t < 5 else 4):
                o = a.cc + v3(a.cr[0] / e + .03, .05, -.02 - .02 * i) * e
                q.prisma(EMBLEMAS['hoja'](.075 * e), o + v3(.01, .05 - .006 * i, -.055 - .012 * i) * e, .003 * e, rot(y=80, x=0, z=0) @ rot(z=38 + 10 * i), curva=.1 * e, bisel=.3)
        if t == 4:
            cornamenta(m, a, mat('hueso', '#8a7452'), estilo='astas', tam=.8)
        if t == 5:
            cornamenta(m, a, bo, estilo='astas', tam=.95)
            media_mascara(m, a, c2, bo)
    if t > 1:
        capa(m, a, te, bo if t > 2 else None, 1.25 + .13 * t, 60, .12, sep=.02)


def paladin(m, a, t):
    ac = mat('acero', ['#8a8780', '#a89f90', '#d6d2c8', '#eee6d6', '#f2dca0'][t - 1])
    bo = mat('oro', ['#8f7748', '#b08a3e', '#cf9a30', '#e6b040', '#ffc845'][t - 1])
    te = mat('tela', ['#b0a48c', '#c9bfa6', '#e0d8c2', '#f0e8d2', '#fff2d0'][t - 1], sombra='#6a5a48')
    t2 = mat('tela', ['#8a6a3a', '#9a6a2e', '#a8322e', '#b02a2a', '#d88a1e'][t - 1])
    cu, ma = mat('cuero', '#5a4028'), mat('malla', '#8a867c')
    so = luz('#ffdf7a' if t < 5 else '#fff0a8', .9)
    e = a.e
    camisa(m, a, ma, 1.2 if t == 1 else 1.6)
    if t == 1:
        peto_cuero(m, a, te, bo, .014, puntadas=False)
        glifo(m.partes[-1], (0, a.pecho[1] + .08 * e, .2), .065 * e, t2, tipo=2, e=e, gr=.008, prof=.3)
    else:
        coraza(m, a, ac, bo, {2: 'lisa', 3: 'pectoral', 4: 'rica', 5: 'rica'}[t], 'sol' if t > 2 else 'cruz', so if t > 3 else None)
        gola(m, a, ac, bo, .05 + .006 * t)
    cinturon(m, a, cu, bo, .06, forma='sol', gema=so if t > 3 else None)
    if t == 1:
        hombreras(m, a, 'cuero', cu, bo)
    elif t == 2:
        hombreras(m, a, 'placas', ac, bo, None, 1.0)
    elif t == 3:
        hombreras(m, a, 'grande', ac, bo, None, 1.0)
    else:
        hombreras(m, a, 'grande', ac, bo, 'alas', 1.06 + .05 * (t - 4), gema=so)
    brazales(m, a, ac if t > 1 else cu, bo, 'placas' if t > 1 else 'cuero', gema=so if t > 3 else None)
    if t > 1:
        codales(m, a, ac, bo, aleta=t > 2)
    guantes(m, a, cu, ac if t > 1 else None, bo)
    pantalon(m, a, ma)
    faldon(m, a, te, bo, .115, .42 + .035 * t, emblema='sol' if t > 1 else 'cruz')
    if t > 1:
        escarcelas(m, a, ac, bo, .2)
    if t > 2:
        quijotes(m, a, ac, bo)
    if t == 1:
        botas(m, a, cu, mat('cuero', '#7a5a38'))
    else:
        rodilleras(m, a, ac, bo)
        grebas(m, a, ac, bo, extra='alas' if t > 3 else None)
    if t == 1:
        diadema(m, a, bo)
        gola(m, a, cu, bo, .04, malla='yelmo')
    elif t == 2:
        casco_abierto(m, a, ac, bo, cresta=True)
    elif t == 3:
        casco_abierto(m, a, ac, bo, nasal=True, cresta=True)
        q = m.parte(bo, malla='yelmo', hueso='head', s=.02, sim=True)
        q.prisma(ala(.15 * e, 5), a.cc + v3(a.cr[0] / e + .016, .03, -.005) * e, .0055 * e, rot(y=72, z=50), bisel=.35)
    else:
        yelmo_cerrado(m, a, ac, bo, visera='te', alas=True, brillo='#ffe08a', cresta=True, corona=bo if t == 5 else None)
        halo(m, a, so, .19 + .03 * (t - 4), puntas=0 if t == 4 else 16, z=-.15, y=.05)
    if t > 2:
        capa(m, a, te if t == 5 else t2, bo, 1.4 + .1 * t, broche=bo)


def nigromante(m, a, t):
    te = mat('tela', ['#4a4a44', '#3a4a3c', '#26382f', '#1c2c28', '#141a26'][t - 1])
    t2 = mat('tela', ['#5e584a', '#5a5a42', '#4a4a38', '#3a3a30', '#2a2440'][t - 1])
    hu = mat('hueso', ['#b8a888', '#c4b694', '#cfc3a0', '#d8cdae', '#e0d8c0'][t - 1])
    bo = mat('hierro' if t < 4 else 'oro', ['#5c5a52', '#66664e', '#6e7258', '#8a9a62', '#7affc0'][t - 1])
    ve = luz(['#7dffb0', '#7dffb0', '#6affa8', '#5affa0', '#6affd8'][t - 1], .9)
    e = a.e
    tunica(m, a, te, bo if t > 1 else None, 1.8, .13 + .014 * t, 1.8, .045 + .012 * t, rag=.16, n=11)
    if t > 2:
        costillas(m, a, hu)
    cinturon(m, a, mat('cuero', '#2f2820'), None, .05, bolsas=2 if t < 4 else 0)
    if t > 1:
        calavera(m, (0, a.pelvis[1] + .078 * e, a.frente(a.pelvis[1] + .075 * e) + .03 * e), .05 * e, hu, 'pecho', 'pelvis', ojos_=ve if t > 2 else None)
        faldon(m, a, t2, bo if t > 2 else None, .07, .52 + .03 * t, atras=False, rag=.18, malla='pecho', off=.042)
    if t == 1:
        esclavina(m, a, t2, None, largo=.17, rag=.22)
    elif t == 2:
        esclavina(m, a, te, bo, largo=.21, rag=.18)
        hojas(m, a, hu, a.hombro + v3(.03, .03, 0) * e, v3(.10, .06, .10) * e, 9, 'hombreras', 'hombro_l', .09, hacia=(1, .3, 0), forma='llama', gr=.006)
    else:
        esclavina(m, a, te, bo, largo=.2, rag=.2)
        calavera(m, a.hombro + v3(.045, .062, .02) * e, (.095 + .008 * t) * e, hu, 'hombreras', 'hombro_l', rot(y=42, x=-14, z=-14), sim=True, ojos_=ve)
        if t > 3:
            q = m.parte(hu, malla='hombreras', hueso='hombro_l', s=.01, sim=True)
            for i in range(4):
                b = a.hombro + v3(.03 + .02 * i, .12 - .02 * i, -.05 - .012 * i) * e
                q.tubo(b, b + v3(.05, .08, -.03) * e, b + v3(.055 + .03 * i, .19 - .025 * i, .0) * e, .015 * e, .001)
            collar_alto(m, a, te, bo, .17 + .03 * (t - 4), 7)
    if t < 3:
        vendas(m, a, mat('venda', '#7a705a'), 1.3, 1.98)
    else:
        brazales(m, a, hu, bo, 'placas', extra='pinchos' if t > 3 else None, gema=ve if t == 5 else None)
    guantes(m, a, mat('cuero', '#2a251f'), garras=hu if t > 2 else None)
    pantalon(m, a, mat('tela', '#2c2c2a'), 1.9, .005)
    botas(m, a, mat('cuero', '#2c241c'), mat('cuero', '#4a3e30'), 1.4)
    capucha(m, a, te, bo if t > 1 else None, punta=.6 + .1 * t, honda=1.05)
    if t > 2:  # máscara de calavera
        q = m.parte(hu, malla='yelmo', hueso='head', s=.02, k=.01 * e)
        c = a.cc
        calavera(m, c + v3(0, -.005, .035) * e, .098 * e, hu, 'yelmo', 'head', ojos_=ve, mandibula=t < 5)
        q.elipse(c + v3(0, .02, 0) * e, .01 * e)
    if t == 4:
        cornamenta(m, a, hu, estilo='carnero', tam=.95)
    if t == 5:
        cornamenta(m, a, hu, estilo='demonio', tam=1.2)
        halo(m, a, ve, .2, puntas=10, z=-.16, y=.05)
        capa(m, a, te, bo, 1.9, 60, .25, sep=.05)


def druida(m, a, t):
    te = mat('tela', ['#6a5c40', '#5a6236', '#46592e', '#3a5428', '#d8cfae'][t - 1])
    cu = mat('cuero', ['#6a4a2e', '#5c4026', '#4c3620', '#3f2e1c', '#8a7448'][t - 1])
    co = mat('corteza', ['#5a452f', '#57432d', '#4c3b28', '#43352a', '#cfc2a0'][t - 1], esc=.4)
    ho = mat('pluma', ['#5a7030', '#5f8030', '#5a8a2c', '#4c9030', '#e0c050'][t - 1], esc=.7)
    bo = mat('oro' if t > 2 else 'soga', ['#8a7148', '#8f7a4a', '#9a8442', '#a8923e', '#e6c65a'][t - 1])
    sa = luz(['#b6ff5a', '#b6ff5a', '#a8ff4a', '#9cff4a', '#fff08a'][t - 1], .85)
    pe = mat('pelambre', '#8a7656' if t < 5 else '#efe6d0', esc=.5)
    e = a.e
    if t < 3:
        camisa(m, a, te, 1.0)
        peto_cuero(m, a, cu, bo)
    else:
        camisa(m, a, te, 1.6)
        peto_cuero(m, a, co, bo, .017, puntadas=False)
        hojas(m, a, ho, (0, a.pecho[1] + .10 * e, a.torso(a.pecho[1] + .1 * e)[0]), v3(a.torso(a.pecho[1] + .1 * e)[1] + .014 * e, .15 * e, a.torso(a.pecho[1] + .1 * e)[2] + .02 * e), 30, 'pecho', 'spine_03', .085, sim=False)
    if t > 3:
        q = m.parte(sa, malla='pecho', hueso='spine_03', s=.01)
        q.elipse((0, a.pecho[1] + .10 * e, a.frente(a.pecho[1] + .10 * e) + .03 * e), v3(.028, .036, .02) * e)
    cinturon(m, a, bo if t < 3 else cu, bo if t > 2 else None, .05, forma='hoja', bolsas=4, gema=sa if t > 3 else None)
    if t == 1:
        hombreras(m, a, 'piel', pe, bo, None, .8, lados=(1, 0))
    elif t == 2:
        hojas(m, a, ho, a.hombro + v3(.03, .01, 0) * e, v3(.115, .075, .11) * e, 22, 'hombreras', 'hombro_l', .10, hacia=(.7, -.7, 0))
        hombreras(m, a, 'cuero', cu, bo, None, .92)
    else:
        hojas(m, a, ho, a.hombro + v3(.05, -.005, 0) * e, v3(.125, .085, .12) * e, 26, 'hombreras', 'hombro_l', .115, hacia=(.7, -.7, 0))
        hombreras(m, a, 'grande', co, bo, 'cuernos' if t > 3 else None, .9 + .03 * t, gema=sa if t > 3 else None)
    if t < 3:
        vendas(m, a, mat('venda', '#8a7a58'), 1.1, 1.95)
    brazales(m, a, co if t > 1 else cu, bo, 'placas' if t > 2 else 'cuero', t0=1.25, gema=sa if t > 3 else None)
    guantes(m, a, cu, garras=mat('hueso') if t > 2 else None)
    pantalon(m, a, mat('cuero', '#5a4630') if t < 5 else mat('tela', '#a8986c'), 1.7, suelto=.08)
    faldon(m, a, te, bo if t > 1 else None, .12, .36 + .04 * t, rag=.2)
    p0 = a.pelvis[1] + .02 * e
    hojas(m, a, ho if t > 1 else cu, (0, p0, a.torso(p0)[0]), v3(a.torso(p0)[1] + .035 * e, .05 * e, a.torso(p0)[2] + .035 * e), 24 + 4 * t, 'pantalones', 'pelvis', .12 + .012 * t, sim=False)
    botas(m, a, cu, bo, 1.25, pelo=pe, correas=3)
    if t > 2:
        rodilleras(m, a, co, bo, aleta=False)
    if t == 1:
        diadema(m, a, bo)
        hojas(m, a, ho, a.cc + v3(0, .06, 0) * e, v3(a.cr[0] + .012 * e, .03 * e, a.cr[2] + .012 * e), 10, 'yelmo', 'head', .055, sim=False, hacia=(0, .3, -1))
    else:
        capucha(m, a, te, bo if t > 2 else None, punta=.4) if t in (2, 4) else diadema(m, a, bo, sa, puntas=3)
        cornamenta(m, a, mat('hueso', '#8a6c46') if t < 5 else bo, estilo='astas', tam=.55 + .17 * t)
        hojas(m, a, ho, a.cc + v3(0, .075, -.01) * e, v3(a.cr[0] + .03 * e, .035 * e, a.cr[2] + .02 * e), 14, 'yelmo', 'head', .065, sim=False, hacia=(0, .2, -1))
        if t == 5:
            halo(m, a, sa, .2, puntas=0, z=-.14, y=.06)
    if t > 2:
        capa(m, a, mat('tela', '#3a4a26') if t < 5 else te, bo, 1.3 + .1 * t, 58, .25, sep=.02)


def forjarrunas(m, a, t):
    hi = mat('hierro' if t < 4 else 'runas', ['#6a625a', '#7a6a56', '#6c6864', '#54504e', '#3a2f2c'][t - 1], cluz='#ff9a2e', brillo=1.0)
    ho = mat('hierro', ['#6a625a', '#7a6a56', '#6c6864', '#54504e', '#3a2f2c'][t - 1])
    bo = mat('oro', ['#8a6a44', '#b07a3a', '#b8843a', '#c98a34', '#ffb03a'][t - 1])
    cu, c2 = mat('cuero', ['#7a4c2a', '#6c4224', '#5a3820', '#4a2e1c', '#33201a'][t - 1]), mat('cuero', '#3a261a')
    ru = luz(['#ff9a2e', '#ff9a2e', '#ff9a2e', '#ffa02e', '#ffc04a'][t - 1], .95)
    e = a.e
    camisa(m, a, mat('lino', '#7a6a54') if t < 3 else mat('malla', '#5c5650'), .6 if t < 3 else 1.6)
    if t < 3:
        peto_cuero(m, a, cu, c2, .015)
        delantal(m, a, cu, bo, largo=.6)
    if t == 2:
        coraza(m, a, ho, bo, 'lisa', 'martillo', lamas=0)
    if t > 2:
        coraza(m, a, hi, bo, 'pectoral', 'martillo', ru if t > 3 else None, off=.03)
        gola(m, a, ho, bo, .07, 1.35)
        delantal(m, a, cu, bo, largo=.66) if t == 3 else faldon(m, a, cu, bo, .14, .5, emblema='martillo')
    if t > 2:
        q = m.partes[-1]
    cinturon(m, a, c2, bo, .085, forma='martillo' if t < 3 else 'sol', bolsas=4 if t < 4 else 2, gema=ru if t > 2 else None, borde=bo, off=.03 if t > 2 else .022)
    if t == 1:
        hombreras(m, a, 'cuero', cu, ho, None, 1.0, lados=(1, 0))
    elif t == 2:
        hombreras(m, a, 'placas', ho, bo, None, 1.08)
    else:
        hombreras(m, a, 'grande', hi, bo, None, 1.1 + .07 * (t - 3), gema=ru)
        c = a.hombro
        q = m.parte(ho, malla='hombreras', hueso='hombro_l', s=.01, sim=True)
        q.caja(c + v3(.04, .105 + .01 * t, 0) * e, v3(.055, .035, .085) * e, .012 * e, rot(z=-18))
        glifo(q, c + v3(.04, .135 + .01 * t, 0) * e, .03 * e, ru, rot(x=-90) @ rot(z=0), t, e, .004, True, .05)
        if t == 5:
            hombreras(m, a, 'pinchos', ho, bo, None, 1.15)
    brazales(m, a, hi if t > 1 else cu, bo, 'placas' if t > 1 else 'cuero', t0=1.08, gema=ru if t > 2 else None)
    guantes(m, a, c2, ho if t > 1 else None, bo)
    if t > 2:
        codales(m, a, ho, bo)
    pantalon(m, a, mat('cuero', '#4c3a2a'), suelto=.10)
    if t > 1:
        escarcelas(m, a, hi, bo, .22)
    if t > 2:
        quijotes(m, a, ho, bo)
    if t < 3:
        botas(m, a, c2, ho, 1.3, correas=3)
    else:
        rodilleras(m, a, hi, bo, aleta=False)
        grebas(m, a, hi, bo)
    if t < 3:
        gafas(m, a, bo, luz('#ffb05a', .35), frente=True)
        if t == 2:
            casco_abierto(m, a, ho, bo, nasal=False, carrillera=False)
    else:
        yelmo_cerrado(m, a, ho, bo, visera='te' if t < 5 else 'ranura', brillo='#ffa02e', cresta=True, corona=bo if t == 5 else None)
        q = m.parte(bo, malla='yelmo', hueso='head', s=.02, k=.01 * e)  # barba de metal
        for i in range(5):
            x = (i - 2) * .026
            o = a.cc + v3(x, -.115, a.cr[2] / e + .006 - abs(x) * .5) * e
            q.caps(o, o + v3(0, -.075 - .03 * (2 - abs(i - 2)), .004) * e, .0135 * e, .006 * e)
        if t == 5:
            cornamenta(m, a, bo, estilo='carnero', tam=1.0)


def segador(m, a, t):
    te = mat('tela', ['#3f3a46', '#352c44', '#2c2240', '#241a3c', '#120e22'][t - 1])
    cu = mat('cuero', ['#3f342f', '#352b30', '#2b2430', '#221c2a', '#14111c'][t - 1])
    ac = mat('acero', ['#5f5c66', '#5c5870', '#55507a', '#4a4478', '#2a2450'][t - 1])
    bo = mat('oro' if t > 2 else 'hierro', ['#6d6874', '#7d7690', '#9a86c8', '#a884ff', '#d0a4ff'][t - 1])
    vi = luz(['#c06bff', '#c06bff', '#c06bff', '#c86bff', '#d88cff'][t - 1], .95)
    e = a.e
    camisa(m, a, te, 1.9)
    tunica(m, a, te, bo if t > 1 else None, 1.45, .10, 0, rag=.16, abierta=38, off=.010)
    peto_cuero(m, a, cu, bo, .016)
    if t > 1:
        coraza(m, a, ac, bo, 'lisa' if t < 4 else 'pectoral', None if t < 3 else 'luna', vi if t > 3 else None, lamas=1 if t < 4 else 3)
    cinturon(m, a, cu, bo, .055, forma='luna' if t > 2 else 'rombo', bolsas=2)
    franja(m, a, cu, (0, a.pelvis[1] + .03 * e, 0), (-.3, .95, 0), .035 * e, .026, liso=.012)
    if t == 1:
        hombreras(m, a, 'cuero', cu, bo, None, .95, lados=(0, 1))
    elif t == 2:
        hombreras(m, a, 'placas', ac, bo, None, 1.08, lados=(0, 1))
        hombreras(m, a, 'cuero', cu, bo, None, .9, lados=(1, 0))
    else:
        hombreras(m, a, 'placas', ac, bo, 'pinchos', 1.0 + .03 * t)
        if t > 3:
            q = m.parte(bo, malla='hombreras', hueso='hombro_l', s=.01, sim=True)
            for i in range(2 + (t == 5)):
                q.prisma(luna((.12 - .018 * i) * (1 + .15 * (t - 4))) * e, a.hombro + v3(.025 + .035 * i, .10 - .02 * i, 0) * e, .007 * e, rot(y=90, z=-18 - 14 * i), bisel=.5)
    brazales(m, a, ac if t > 1 else cu, bo, 'placas' if t > 1 else 'cuero', extra='aleta' if t > 2 else None, gema=vi if t > 3 else None)
    guantes(m, a, cu, ac if t > 2 else None, bo, garras=bo if t > 3 else None)
    pantalon(m, a, mat('tela', '#26222c'), suelto=.05)
    if t > 1:
        escarcelas(m, a, ac, bo, .18)
    if t < 3:
        botas(m, a, cu, bo, 1.15, correas=3, punta=.02)
    else:
        rodilleras(m, a, ac, bo, pincho=t > 3)
        grebas(m, a, ac, bo)
    if t == 1:
        bufanda(m, a, te, colas=2, largo=.5)
        media_mascara(m, a, cu)
    elif t < 5:
        capucha(m, a, te, bo if t > 2 else None, punta=.8)
        media_mascara(m, a, ac, bo)
        q = m.parte(vi, malla='yelmo', hueso='head', s=.01, sim=True)
        if t > 2:
            q.elipse(a.c.ojos['l'][0] + v3(.002, 0, .016) * e, v3(.017, .0065, .006) * e, rot(z=12))
    else:
        yelmo_cerrado(m, a, ac, bo, visera='ranura', brillo='#d88cff', corona=bo)
        cornamenta(m, a, bo, estilo='demonio', tam=1.1)
        halo(m, a, vi, .21, z=-.17, y=.05, gr=.011, disco_=mat('liso', '#05030a', rug=.95, sucio=0))
    if t > 1:
        capa(m, a, te, bo if t > 2 else None, 1.4 + .1 * t, 58, .28, sep=.03)


CLASES = dict(barbaro=barbaro, caballero=caballero, asesino=asesino, mago=mago, cazador=cazador, paladin=paladin, nigromante=nigromante, druida=druida, forjarrunas=forjarrunas, segador=segador)


def conjunto(cls, t, tris=9000, tex=1024):
    """Construye el equipo de una clase y nivel sobre su cuerpo principal."""
    c = cuerpo(PAR[cls][0])
    a = Anat(c)
    m = Modelo(f'{cls}_{t}', cuerpo=c, semilla=t)
    CLASES[cls](m, a, t)
    return m.construye(tris=tris, tex=tex, densidad={'yelmo': 1.5, 'hombreras': 1.15})
