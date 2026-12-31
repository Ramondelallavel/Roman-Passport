"""Cuerpos, rostros, peinados y barbas de los personajes jugables."""
import numpy as np
from clases import CUERPOS, PAR, cuerpo
from cuerpo import Cuerpo
from esculpe import Modelo, mat, luz, fuego, rot, v3
from piezas import *

REGIONES = ['cabeza', 'cuello', 'pecho', 'vientre', 'cadera', 'brazo', 'antebrazo', 'mano', 'muslo', 'rodilla', 'pierna', 'pie']
# rasgos por variante de rostro (se suman a los del cuerpo)
ROSTROS = {
    1: [{'chin/chin-width-incr': .5, 'chin/chin-height-incr': .3, 'nose/nose-hump-incr': .2, 'eyebrows/eyebrows-trans-down': .5, 'cheek/l-cheek-bones-incr': .4, 'cheek/r-cheek-bones-incr': .4},
        {'head/head-age-incr': .5, 'nose/nose-width2-incr': .4, 'chin/chin-prominent-incr': .5, 'cheek/l-cheek-volume-decr': .5, 'cheek/r-cheek-volume-decr': .5, 'eyebrows/eyebrows-angle-down': .3},
        {'nose/nose-scale-vert-incr': .4, 'nose/nose-point-down': .4, 'chin/chin-triangle': .5, 'eyebrows/eyebrows-angle-down': .5, 'cheek/l-cheek-bones-incr': .6, 'cheek/r-cheek-bones-incr': .6}],
    0: [{'cheek/l-cheek-bones-incr': .4, 'cheek/r-cheek-bones-incr': .4, 'chin/chin-width-decr': .3, 'nose/nose-width1-decr': .4},
        {'chin/chin-triangle': .4, 'nose/nose-point-up': .4, 'cheek/l-cheek-volume-decr': .3, 'cheek/r-cheek-volume-decr': .3, 'eyebrows/eyebrows-angle-down': .4},
        {'chin/chin-width-incr': .4, 'nose/nose-hump-incr': .2, 'cheek/l-cheek-bones-incr': .6, 'cheek/r-cheek-bones-incr': .6, 'head/head-age-incr': .25}],
}
PEINADOS = ['rapado', 'corto', 'melena', 'coleta', 'salvaje', 'cresta', 'trenzas', 'mono', 'largo']


def con_rostro(nombre, f):
    q = dict(CUERPOS[nombre])
    q['det'] = {**q.get('det', {}), **ROSTROS[1 if q['sexo'] else 0][f % 3]}
    return Cuerpo(**q)


def region(a, P):
    """Región de la piel a la que pertenece cada punto (cuerpo en reposo)."""
    e, x, y = a.e, np.abs(P[:, 0]), P[:, 1]
    r = np.full(len(P), 4)
    r[y > a.pelvis[1] + .05 * e] = 3
    r[y > a.pecho[1] - .02 * e] = 2
    r[(y > a.cuello[1] - .02 * e) & (x < .11 * e)] = 1
    r[(y > a.menton + .012 * e) & (x < .15 * e)] = 0
    br = (x > a.hombro[0] + .0 * e) & (y > a.hombro[1] - .16 * e)
    r[br] = 5
    r[br & (x > a.codo[0])] = 6
    r[br & (x > a.brazo(1.92)[0][0])] = 7
    pi = (y < a.cadera[1] - .06 * e) & ~br
    r[pi] = 8
    r[pi & (y < a.rodilla[1] + .07 * e)] = 9
    r[pi & (y < a.rodilla[1] - .07 * e)] = 10
    r[pi & (y < a.tobillo[1] + .05 * e)] = 11
    return r


def piel_cuerpo(nombre, f=0, tex=512, tris=5200, solo_cabeza=False):
    """Piel completa dividida en regiones (para esconder las que tapa la armadura)."""
    c = con_rostro(nombre, f)
    a = Anat(c)
    m = Modelo(f'piel_{nombre}_{f}', cuerpo=c)
    m.oculta_en_cuerpo = False
    sx = CUERPOS[nombre]['sexo']
    p = piel(m, a, mat('piel', '#dcae90', frec=1.4, rel=.8, var=.22, sucio=.28, sombra='#8a5140', luz='#eec3a4', desgaste=.05), malla='cabeza' if solo_cabeza else 'todo')
    viejo = 'edad' in CUERPOS[nombre]
    cejas(m, p, a, '#5a4636' if not viejo else '#9a948a', 1.15 if sx else .8, .35)
    labios(m, p, a, '#b8705f' if sx else '#b4564e')
    b = ojos(m, a, ['#5a86a8', '#6a8a4a', '#7a5a38'][f % 3], malla='cabeza' if solo_cabeza else 'todo')
    if solo_cabeza:
        for q in (p, b):
            q.plano((0, a.cuello[1] + .018 * a.e, 0), (0, -1, 0), op='&')
    else:  # ropa interior
        t = mat('lino', '#6d6250')
        franja_ropa(m, p, a, t, sx)
        if f != 0:
            pass
    m.construye(tris=tris if not solo_cabeza else 1500, tex=tex, densidad=None)
    # las mallas llevan una máscara: G = 1 donde se aplica el tono de piel
    for q in m.mallas:
        dq, _ = __import__('nucleo').duenos(q['V'], q['E'])
        q['C'][:, 1] = (dq[:, 0] == p.mat).astype(float)
        q['C'][:, 3] = 1
    if not solo_cabeza:
        parte_regiones(m, a)
    return m, a


def franja_ropa(m, p, a, t, sx):
    e = a.e
    p.caja((0, a.pelvis[1] - .075 * e, 0), (.4, .125 * e, .4), op='p', mat=t, rel=.004 * e)
    if not sx:
        p.caja((0, a.pecho[1] + .095 * e, 0), (a.hombro[0] * .92, .085 * e, .4), op='p', mat=t, rel=.004 * e)


def parte_regiones(m, a):
    q = m.mallas[0]
    r = region(a, q['V'][q['T']].mean(1))
    sal = []
    for i, n in enumerate(REGIONES):
        T = q['T'][r == i]
        if len(T) == 0:
            continue
        u, k = np.unique(T, return_inverse=True)
        sal.append({**q, 'nombre': n, 'T': k.reshape(-1, 3), **{x: q[x][u] for x in ('V', 'N', 'UV', 'TG', 'J', 'W', 'C')}})
    m.mallas = sal


def cubre(eq, pl, a):
    """Regiones de piel que tapa por completo cada pieza del equipo: {pieza: [regiones]}."""
    import nucleo as nu
    E = eq.campo()
    o = {}
    gr = {}
    for p in eq.partes:
        gr.setdefault(p.malla, []).append(p.n)
    for g, ps in gr.items():
        Eg = eq._sub(E, ps)
        l = []
        for q in pl.mallas:
            _, d = nu.duenos(q['V'], Eg)
            if (d < -.0012).mean() > .985:
                l.append(q['nombre'])
        o[g] = l
    return o


def peinado(sexo, h, tex=256):
    n = 'hombre_fuerte' if sexo else 'mujer_atletica'
    c = con_rostro(n, 0)
    a = Anat(c)
    m = Modelo(f'pelo_{sexo}_{h}', cuerpo=c)
    m.oculta_en_cuerpo = True
    pelo(m, a, mat('pelo', '#b8b0a8', sombra='#5a5450', luz='#f0ece6', frec=1.2, rel=.35), PEINADOS[h])
    m.construye(tris=1500 if h else 500, tex=tex)
    return m, a


def barba_(h, tex=256):
    c = con_rostro('hombre_fuerte', 0)
    a = Anat(c)
    m = Modelo(f'barba_{h}', cuerpo=c)
    barba(m, a, mat('pelo', '#b8b0a8', sombra='#5a5450', luz='#f0ece6', frec=1.2, rel=.35), [.045, .10, .22][h])
    m.construye(tris=900, tex=tex)
    return m, a
