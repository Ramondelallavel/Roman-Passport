"""Animaciones de los humanoides: héroes, enemigos, jefes y personajes no jugadores.

Los nombres con @ son la variante de un estilo de combate: el cliente busca «golpe@estilo» y, si no existe, «golpe».
"""
import numpy as np
from anima import Biblioteca, Clip, Esq, K, S, capa, hombros, qs

TORSO = ['spine_01', 'spine_02', 'spine_03', 'neck_01', 'head']
BRAZOS = [f'{h}_{s}' for h in ('clavicle', 'upperarm', 'lowerarm', 'hand') for s in 'lr']
DEDOS = [f'{d}_0{k}_{s}' for d in ('index', 'middle', 'ring', 'pinky', 'thumb') for k in (1, 2, 3) for s in 'lr']
ARRIBA = TORSO + BRAZOS + DEDOS
PIES = ('ball_l', 'ball_r')
JUEGO = ['pelvis'] + TORSO + BRAZOS + [f'{h}_{s}' for h in ('thigh', 'calf', 'foot', 'ball') for s in 'lr']


def respira(P, dur=2.6, k=1.):
    """Reposo a partir de una sola postura."""
    c = Clip(P.e, np.repeat(P.R[:1], int(dur * 30) + 1, 0), np.repeat(P.P[:1], int(dur * 30) + 1, 0), True)
    c.gira('spine_02', x=S(-1.5 * k)).gira('spine_03', x=S(-1.3 * k, fase=-.06)).gira('neck_01', x=S(1.6 * k, fase=-.1))
    for s, g in (('l', 1), ('r', -1)):
        c.gira(f'upperarm_{s}', z=S(1.6 * g * k, fase=-.12)).gira(f'lowerarm_{s}', x=S(-1.4 * k, fase=-.18))
    return c.mueve(y=S(.004 * k, fase=.25, base=-.004 * k))


def clips(E, B, base='idle-a'):
    c, p = E.clip, E.pose
    idle = c('idle-a').bucle()
    I = idle.tramo(0, 2)
    ang, bra = lambda f: p('angry', f), lambda f: p('cheer-two-arms', f)
    L = lambda n, q, pies=PIES, **k: B(n, q, B.pisada(q, pies), **k)  # desplazamientos: miden su propia zancada

    # ── reposos ──
    B('idle', idle)
    B('idle_b', c('idle-shakeoff').desde(I, 6, 10))
    B('guardia', c('idle-sword').bucle())
    B('guardia@escudo', c('idle-shield').bucle())
    B('guardia@1m', c('one-hand-weapon-idle').bucle().gira('spine_02', y=-8))
    g2 = p('two-handed-horizontal-swing', 0)
    B('guardia@2m', respira(g2))
    B('guardia@baston', c('polearm-idle').bucle())
    B('guardia@arco', respira(p('bow', 0).con(idle, ['spine_01', 'spine_02']).gira('spine_03', y=12), 2.4))
    B('guardia@ballesta', c('rifle-idle').bucle())
    B('guardia@puno', c('fighting-idle').bucle())
    B('idle_zombi', c('zombie-idle-2').bucle())
    B('idle_bruto', respira(p('idle-sword', 0).con(p('zombie-idle-2', 0), TORSO, .55), 3.4, 1.8))
    fl = c('levitate-idle').bucle()
    B('flota', fl)
    B('flota_mago', fl.copia().con(p('spell-simple-idle', 0), ['clavicle_l', 'upperarm_l', 'lowerarm_l', 'hand_l'], .75))
    B('habla', c('idle-talking').bucle())
    B('escucha', c('idle-listening').bucle())
    B('brazos', c('idle-foldarms').bucle())
    B('martillea', c('hammering').bucle())
    B('ofrece', respira(p('idle-talking', 40), 3.))

    # ── desplazamientos ──
    jog = c('jog').bucle()
    L('corre', jog)
    L('corre_b', c('run-female').bucle())
    L('corre@escudo', jog.copia().con(p('idle-shield', 0), ['clavicle_l', 'upperarm_l', 'lowerarm_l', 'hand_l'], .8).con(p('one-hand-weapon-idle', 0), ['lowerarm_r', 'hand_r'], .5))
    L('corre@2m', c('polearm-run').bucle())
    L('corre@dual', c('run-anime').bucle())
    L('corre@baston', jog.copia().con(p('polearm-idle', 0), ['lowerarm_r', 'hand_r'], .7))
    L('corre@ballesta', c('rifle-run').bucle())
    L('corre@arco', c('run-female').bucle().con(p('bow', 0), ['upperarm_l', 'lowerarm_l', 'hand_l'], .45))
    L('sprint', c('sprint').bucle())
    L('camina', c('walk-relaxed').bucle())
    L('camina_b', c('walk-female').bucle())
    L('camina_pesado', c('walk-large').bucle().con(p('idle-sword', 0), ['upperarm_l', 'upperarm_r'], .5))
    L('camina_zombi', c('zombie-walk').bucle())
    L('camina_momia', c('zombie-walk-2').bucle())
    L('corre_zombi', c('zombie-run').bucle())
    L('corre_sigilo', c('run-stealth').bucle())
    L('atras', c('walk-backwards').bucle())
    L('lado_i', c('strafe-left').bucle())
    L('lado_d', c('strafe-right').bucle())
    B('vuela', fl.copia().gira('pelvis', x=26).gira('spine_03', x=-8).gira('neck_01', x=-14).gira('thigh_l', x=16).gira('thigh_r', x=22), 3.2)
    B('rueda', c('roll', 1, 42).quieto().v(1.15))
    B('esquiva', c('dodge-left', 1, 24).quieto())
    B('dodge_back', c('dodge-back', 0, 26).quieto())

    # ── una mano ──
    B('1h_a', c('sword-attack', 3, 44).marca(10, 13))
    B('1h_b', c('sword-regular-b', 0, 13).une(c('sword-regular-b-rec', 1, 27), 0).marca(4, 8))
    B('1h_c', c('sword-regular-c', 2, 48).quieto().marca(13, 18))
    B('1h_slam', c('overhandthrow', 2, 37).marca(7, 10))
    B('thrust', c('spear-thrust', 1, 38).gira('spine_02', x=K((0, 0), (.2, -8), (.29, 12), (.5, 8), (1, 0))).marca(8, 11))
    B('stab', c('dagger-stab', 0, 34).gira('spine_02', y=K((0, 0), (.16, -16), (.3, 20), (.5, 14), (1, 0))).mueve(z=K((0, 0), (.16, -.04), (.3, .14), (.55, .10), (1, 0))).marca(5, 10))
    B('dash_slash', c('sword-dash-rm', 0, 48).quieto().marca(5, 9))
    B('flurry@1m', c('sword-regular-combo', 3, 70).quieto().v(1.35).marca(8, 12))

    # ── dos manos ──
    a = c('two-handed-horizontal-swing', 1, 45)
    a.gira('pelvis', y=K((0, 0), (.2, -16), (.36, 16), (.6, 12), (1, 0))).gira('spine_02', y=K((0, 0), (.22, -26), (.37, 30), (.62, 24), (1, 0)), x=K((0, 0), (.36, 9), (.6, 7), (1, 0)))
    a.mueve(y=K((0, 0), (.2, -.03), (.36, -.09), (.6, -.07), (1, 0)))
    B('2h_a', a.marca(9, 14))
    B('2h_b', a.espejo().marca(9, 14))
    z = c('two-handed-overhead-slam', 1, 52)
    z.gira('spine_02', x=K((0, 0), (.3, -16), (.43, 26), (.62, 20), (1, 0))).gira('neck_01', x=K((0, 0), (.3, 6), (.43, -16), (.62, -12), (1, 0)))
    z.mueve(y=K((0, 0), (.3, .02), (.43, -.14), (.62, -.11), (1, 0)))
    B('2h_slam', z.marca(16, 22))
    B('2h_c', z.espejo().v(1.25))
    B('staff_a', c('staff-combo', 4, 34).marca(9, 15))
    B('staff_b', c('staff-combo', 30, 62).marca(6, 12))
    B('staff_c', z.copia().v(1.15))

    # ── dos armas ──
    d = c('dual-wield-combo', 1, 27).marca(8, 14)
    B('dual_a', d)
    B('dual_b', c('dual-wield-combo', 24, 62).marca(6, 13))
    B('dual_c', d.espejo())
    B('dual_x', c('dual-wield-cross-slash', 2, 46).marca(9, 14))
    B('flurry', c('dual-wield-combo', 2, 60).v(1.4).marca(7, 11))
    B('throw@dual', c('knife-throw', 0, 33).marca(6, 10))

    # ── giros ──
    br = p('sword-regular-b', 10)
    piv = {'': br, '@2m': p('two-handed-horizontal-swing', 18).gira('spine_02', x=8)}
    for s, q in piv.items():
        g = Clip(E, np.repeat(q.R[:1], 17, 0), np.repeat(q.P[:1], 17, 0), True)
        B('spin' + s, g.gira('pelvis', y=lambda t: 360 * t).mueve(y=S(.02, base=-.05)))
        g = E.claves((0, I), (7, p('sword-regular-b', 2) if not s else p('two-handed-horizontal-swing', 9)), (12, q), (27, q), (40, I))
        B('spin_slash' + s, g.gira('pelvis', y=K((0, 0), (.17, -35), (.3, 60), (.62, 345), (.72, 360), (1, 360))).marca(7, 13))
    t = c('throw-ball', 3, 46)
    B('throw', t.desde(I, 0, 10).marca(11, 16))
    B('spin_throw', c('throw-ball', 3, 46).desde(I, 0, 10).gira('pelvis', y=K((0, 0), (.05, 0), (.34, 360), (1, 360))).marca(8, 16))

    # ── magia ──
    m = c('spell-simple-enter', 3, 19).une(c('spell-simple-idle', 0, 5), 2).une(c('spell-simple-exit'), 2)
    m.gira('spine_02', y=K((0, 0), (.2, 14), (.36, -16), (.6, -10), (1, 0)), x=K((0, 0), (.2, -6), (.36, 8), (1, 0)))
    B('cast_a', m.marca(8, 14))
    B('cast_b', c('one-hand-slash-combo', 0, 32).gira('spine_02', y=K((0, 0), (.25, -14), (.42, 20), (.7, 12), (1, 0))).marca(8, 13))
    B('cast_c', c('power-burst', 13, 34).une(c('power-burst', 47, 92), 4).desde(I, 5, 12).v(1.15).marca(20, 26))
    B('cast_aoe', E.claves((0, I), (9, bra(29).gira('spine_02', x=-10)), (13, bra(29).gira('spine_02', x=-13)), (18, ang(7).gira('spine_02', x=16).mueve(y=-.10)), (30, ang(8).gira('spine_02', x=13).mueve(y=-.08)), (44, I)).marca(13, 18))
    B('channel', c('two-hand-blast').v(.45).bucle())
    B('channel_alto', respira(bra(29), 1.2, 1.5))
    suelo = p('attack-ground-pound', 20)
    B('summon', E.claves((0, I), (10, suelo), (17, suelo), (27, bra(29).gira('spine_02', x=-12)), (42, bra(38).gira('spine_02', x=-10)), (56, I)).marca(17, 26))
    al = p('cheer-one-arms', 18)
    B('buff', E.claves((0, I), (4, I.copia().mueve(y=-.05).gira('spine_02', x=8)), (11, al), (26, p('cheer-one-arms', 34)), (38, I)).marca(4, 10))
    B('call', E.claves((0, I), (4, I.copia().mueve(y=-.04).gira('spine_02', x=6)), (11, al.espejo()), (28, p('cheer-one-arms', 40).espejo()), (40, I)).marca(4, 10))
    gr = E.claves((0, I), (8, ang(12).gira('spine_02', x=20).gira('neck_01', x=16).mueve(y=-.12)), (12, ang(6).gira('spine_02', x=-16).gira('neck_01', x=-20)), (32, ang(7).gira('spine_02', x=-13).gira('neck_01', x=-17)), (45, I))
    tiembla = K((0, 0), (.24, 0), (.3, 1.6), (.65, 1.2), (.74, 0), (1, 0))
    gr.gira('spine_03', y=lambda u: tiembla(u) * np.sin(u * 95), x=lambda u: tiembla(u) * np.sin(u * 83)).gira('head', z=lambda u: 1.5 * tiembla(u) * np.sin(u * 101))
    B('shout', gr.marca(8, 12))
    B('command', E.claves((0, I), (8, p('sword-attack', 9)), (13, p('sword-attack', 17)), (32, p('sword-attack', 18)), (45, I)).marca(8, 13))
    B('point', c('spell-simple-enter', 3, 19).une(c('spell-simple-idle', 0, 12), 2).une(c('spell-simple-exit'), 2).marca(7, 14))
    ro = p('sword-attack-air-vertical', 60)
    B('plant', E.claves((0, I), (9, p('two-handed-overhead-slam', 16)), (12, p('two-handed-overhead-slam', 17)), (17, ro), (33, p('sword-attack-air-vertical', 90)), (46, I)).marca(12, 17))
    B('transform', E.claves((0, I), (10, p('power-up', 0)), (24, p('power-up', 10)), (30, ang(6).gira('spine_02', x=-20).gira('neck_01', x=-20)), (48, ang(7).gira('spine_02', x=-16).gira('neck_01', x=-16)), (62, I)).gira('spine_03', y=lambda u: 1.6 * np.sin(u * 120) * np.clip(np.sin(np.pi * u), 0, 1)).marca(24, 30))
    vu = fl.tramo(0, 2).con(ang(6), BRAZOS)
    B('ascend', E.claves((0, I), (6, I.copia().mueve(y=-.16).gira('spine_02', x=14)), (16, vu), (24, vu), (44, vu.copia().gira('spine_02', x=-6)), (58, I)).mueve(y=K((0, 0), (.1, 0), (.36, .75), (.72, .8), (.95, 0), (1, 0))).marca(8, 18))
    ag = p('ninjajump-start', 0)
    B('blink', E.claves((0, ag), (4, ag), (14, I)))
    B('vanish', E.claves((0, I), (7, p('crouch-idle', 0)), (12, p('crouch-idle', 10)), (24, I)).gira('pelvis', y=K((0, 0), (.25, -40), (.55, 320), (1, 360))).marca(5, 8))

    # ── arco y ballesta ──
    tira = lambda v, h: c('bow-pull', 3, 34).v(v).une(p('bow-pull', 60, h), 1)
    fin = p('bow-release', 6, 5).une(E.claves((0, p('bow-release', 6)), (12, I)), 1)
    fl_ = tira(1.9, 3).une(fin, 1)
    B('bow_a', fl_.marca(fl_.n - 20, fl_.n - 17))
    fl_ = tira(1.25, 8).une(fin, 1)
    B('bow_b', fl_.marca(fl_.n - 24, fl_.n - 17))
    fl_ = tira(1.5, 6).une(fin, 1)
    B('bow_up', fl_.gira('spine_01', z=K((0, 0), (.4, -9), (.72, -12), (1, 0)), x=K((0, 0), (.4, -22), (.72, -26), (1, 0))).marca(fl_.n - 22, fl_.n - 17))
    r = E.claves((0, p('bow-pull', 14)), (5, p('bow-pull', 30)), (7, p('bow-pull', 40)), (8, p('bow-release', 6)), (12, p('bow-pull', 14)))
    r.ciclo = True
    B('bow_rapid', r.marca(6, 8))
    ap = p('rifle-fire', 0)
    ret = lambda q: q.gira('spine_03', x=K((0, 0), (.25, 0), (.32, -9), (.5, -2), (1, 0))).mueve(z=K((0, 0), (.25, 0), (.32, -.05), (.55, 0), (1, 0)))
    bal = ret(E.claves((0, ap), (8, ap), (12, ap), (36, ap)))
    B('bow_a@ballesta', bal.marca(5, 9))
    bal = ret(E.claves((0, ap), (8, ap), (12, ap), (40, ap)))
    B('bow_b@ballesta', bal.marca(7, 10))
    r = E.claves((0, ap), (6, ap)).gira('spine_03', x=K((0, 0), (.3, -4), (1, 0)))
    r.ciclo = True
    B('bow_rapid@ballesta', r.marca(0, 1))
    B('bow_up@ballesta', E.claves((0, ap), (10, ap), (14, ap), (36, ap)).gira('spine_01', x=K((0, 0), (.26, -34), (.5, -34), (1, 0))).marca(8, 12))

    # ── escudo y defensa ──
    B('block', c('sword-block', 8, 20).v(.4).bucle())
    B('block@escudo', c('defend').bucle())
    B('parry', c('weapon-block', 0, 40).v(1.3).marca(2, 4))
    B('shield_bash', c('shield-oneshot').gira('spine_02', y=K((0, 0), (.1, 16), (.24, -26), (.5, -16), (1, 0))).mueve(z=K((0, 0), (.1, -.05), (.24, .16), (.5, .12), (1, 0))).marca(2, 5))
    sp = c('sprint').bucle()
    B('shield_charge', sp.copia().con(p('shield-dash-rm', 9), ARRIBA, .85), B.pisada(sp, PIES))
    B('charge', sp.copia().gira('spine_01', x=14).gira('neck_01', x=-12), B.pisada(sp, PIES))
    B('charge@2m', sp.copia().con(c('polearm-run'), ARRIBA).gira('spine_01', x=16).gira('neck_01', x=-12), B.pisada(sp, PIES))

    # ── cuerpo a cuerpo de bestias ──
    B('slam', c('attack-ground-pound', 0, 26).une(E.claves((0, p('attack-ground-pound', 27)), (15, I)), 1).marca(9, 19))
    B('leap', c('jump-attack', 8, 66).marca(10, 28))
    za = c('zombie-scratch', 3, 46).marca(12, 16)
    B('zombie_a', za)
    B('zombie_b', za.espejo().gira('spine_02', x=K((0, 0), (.28, -10), (.4, 16), (1, 0))).marca(12, 16))
    B('bite', c('zombie-scratch', 6, 44).v(1.15).con(c('zombie-run', 2, 3), ['upperarm_l', 'upperarm_r', 'lowerarm_l', 'lowerarm_r'], .35).gira('neck_01', x=K((0, 0), (.24, -24), (.36, 26), (.6, 8), (1, 0))).marca(8, 12))
    so = E.claves((0, I), (12, ang(12).gira('spine_02', x=-24).gira('neck_01', x=-14)), (17, ang(5).gira('spine_01', x=24).gira('neck_01', x=-14).mueve(y=-.10)), (46, ang(6).gira('spine_01', x=20).gira('neck_01', x=-12).mueve(y=-.09)), (60, I))
    B('breath', so.gira('neck_01', y=K((0, 0), (.26, 0), (.34, 14), (.55, -14), (.76, 10), (1, 0))).marca(12, 17))
    B('burrow', E.claves((0, I), (8, suelo), (24, suelo)).mueve(y=K((0, 0), (.3, 0), (1, -2.4))).marca(8, 16))

    # ── reacciones ──
    B('dano', c('hit-chest').desde(I, 0, 5))
    B('dano_b', c('hit-head').desde(I, 0, 5))
    B('derribo', c('hit-knockback', 1, 20).quieto())
    B('levanta', c('laytoidle').v(1.4))
    B('aturdido', c('dizzy').bucle())
    B('miedo', c('shiver').v(.6).bucle().con(p('tired-hunched', 0), TORSO, .7))
    B('caido', c('tired-kneeling').v(.5).bucle())
    B('muere', c('death-a', 8, 122).v(1.7))
    B('muere_b', c('death-b', 3, 56).v(1.1))
    B('muere_c', c('death-c', 1, 62).v(1.2))
    B('muere_d', c('death-d', 14, 62).v(1.1))

    # ── interacción ──
    B('reanima', c('fixing-kneeling', 40, 130).bucle(12))
    B('abre', c('chest-open', 4, 38))
    B('recoge', c('pick-up', 4, 66).v(1.4))
    B('pica', c('mining').bucle())
    B('cosecha', c('farm-harvest').bucle())
    B('empuja', c('push').bucle(10))
    B('reza', respira(p('kneel', 80), 3.))
    B('bebe', c('consume', 2, 38))

    # ── gestos ──
    B('g_saluda', c('greeting', 10, 100))
    B('g_reverencia', c('salute', 6, 118).v(1.2))
    B('g_victoria', c('victory'))
    B('g_baile', c('dance-simple').bucle())
    B('g_baile2', c('dance-charleston').bucle())
    B('g_aplaude', c('clapping').bucle())
    B('g_burla', c('insult'))
    B('g_si', c('yes'))
    B('g_no', c('reject', 6, 100).v(1.2))
    B('g_sienta', c('sit-ground-idle').bucle())
    B('g_reza', c('pray').bucle(10))
    B('g_ayuda', c('help-two-arms').bucle())
    B('g_anima', c('cheer-two-arms').bucle())
    B.igual(**{'fly': 'ascend', 'spread': 'shout', '1h_a@2m': '2h_a', '1h_b@2m': '2h_b', '1h_c@2m': '2h_c', '1h_slam@2m': '2h_slam', '2h_a@1m': '1h_a', '2h_b@1m': '1h_b', '2h_slam@1m': '1h_slam', 'point@ballesta': 'bow_b@ballesta',
               'staff_a@dual': 'dual_a', 'staff_b@dual': 'dual_b', 'staff_c@dual': 'dual_x', '2h_slam@dual': 'dual_x', 'flurry@escudo': 'flurry@1m', 'thrust@escudo': 'stab', 'dash_slash@dual': 'dash_slash', 'enter': 'shout'})
    return I


def humano():
    E = Esq.fuente('human')
    B = Biblioteca('human', E, JUEGO)
    clips(E, B)
    for n, c in B.c.items():
        c.extra.update(hombros(c))
        c.extra.update(capa(c, c.vel if c.ciclo else 0.))
    # manos: los dedos no se animan, se elige una postura
    m = {'puno': ('sword-regular-a', 0), 'abierta': ('idle-a', 0), 'garra': ('zombie-scratch', 14), 'relajada': ('walk-relaxed', 0)}
    poses = {}
    for n, (q, f) in m.items():
        R = E.pose(q, f).R[0]
        poses[n] = {h: [round(float(x), 5) for x in R[E.i[h]]] for h in DEDOS if h[:4] not in ('ring', 'pink')}
    return B, poses


# ───────────────────────── estilos ─────────────────────────
# idle: en guardia · calma: fuera de combate · corre / camina: según velocidad · dano, muere…: opcionales
ESTILOS = {
    'escudo': dict(idle='guardia@escudo', calma='idle', corre='corre@escudo', camina='camina'),
    '1m': dict(idle='guardia@1m', calma='idle', corre='corre', camina='camina'),
    '2m': dict(idle='guardia@2m', calma='idle', corre='corre@2m', camina='camina'),
    'dual': dict(idle='guardia', calma='idle', corre='corre@dual', camina='camina'),
    'baston': dict(idle='guardia@baston', calma='guardia@baston', corre='corre@baston', camina='camina'),
    'arco': dict(idle='guardia@arco', calma='idle', corre='corre@arco', camina='camina_b'),
    'ballesta': dict(idle='guardia@ballesta', calma='idle', corre='corre@ballesta', camina='camina'),
    'puno': dict(idle='guardia@puno', calma='idle', corre='corre', camina='camina'),
    'zombi': dict(idle='idle_zombi', corre='camina_zombi', camina='camina_zombi', rapido='corre_zombi', muere='muere_d'),
    'momia': dict(idle='idle_zombi', corre='camina_momia', camina='camina_momia', muere='muere_d'),
    'bruto': dict(idle='idle_bruto', corre='camina_pesado', camina='camina_pesado', rapido='corre', muere='muere'),
    'guerrero': dict(idle='guardia', corre='corre', camina='camina', muere='muere_b'),
    'sigilo': dict(idle='guardia', corre='corre_sigilo', camina='corre_sigilo', muere='muere_c'),
    'mago': dict(idle='idle', corre='camina', camina='camina', rapido='corre_b', muere='muere_c'),
    'flota': dict(idle='flota', corre='vuela', camina='vuela', muere='muere_c'),
    'flota_mago': dict(idle='flota_mago', corre='vuela', camina='vuela', muere='muere_c'),
    'pnj': dict(idle='idle', corre='camina', camina='camina'),
}
