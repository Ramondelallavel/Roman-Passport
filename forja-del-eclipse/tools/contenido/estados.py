"""Estados alterados. Los números son por carga (stack)."""


def E(id, name, desc, malo=True, **kw):
    d = {"id": id, "name": name, "desc": desc, "bad": malo}
    d.update(kw)
    return d


ESTADOS = [
    # --- daño en el tiempo ---
    E("quemadura", "Quemadura", "Sufre daño de fuego cada segundo.", dot={"el": "fue", "c": 0.22}, max=5, dur=4, color="#ff7a2a"),
    E("veneno", "Veneno", "Sufre daño de naturaleza cada segundo. Se acumula mucho.", dot={"el": "nat", "c": 0.12}, max=10, dur=6, color="#7ddc3c"),
    E("sangrado", "Sangrado", "Sufre daño físico cada segundo.", dot={"el": "fis", "c": 0.24}, max=5, dur=5, color="#d23b3b"),
    E("maldicion", "Maldición", "Sufre daño de sombra y su defensa se reduce.", dot={"el": "som", "c": 0.18}, max=3, dur=6, mods={"def%": -5}, color="#9b5cff"),
    # --- control ---
    E("frio", "Frío", "Se mueve más despacio. Con 5 cargas queda congelado.", max=5, dur=5, mods={"ms": -9, "as": -4}, conv={"at": 5, "to": "congelado", "dur": 1.6}, color="#8fd8ff"),
    E("congelado", "Congelado", "No puede actuar. Recibe un 25% más de daño.", max=1, dur=1.6, stun=True, cc=True, mods={"red": -25}, color="#c6efff"),
    E("aturdido", "Aturdido", "No puede actuar.", max=1, dur=1.2, stun=True, cc=True, color="#ffe27a"),
    E("derribado", "Derribado", "Ha caído al suelo y no puede actuar.", max=1, dur=1.4, stun=True, cc=True, color="#ffe27a"),
    E("enraizado", "Enraizado", "No puede moverse, pero sí atacar.", max=1, dur=2, root=True, cc=True, color="#6fae4a"),
    E("ralentizado", "Ralentizado", "Se mueve un 35% más despacio.", max=1, dur=2.5, mods={"ms": -35}, color="#a8b7c9"),
    E("silenciado", "Silenciado", "No puede usar habilidades.", max=1, dur=2, silence=True, cc=True, color="#b58cff"),
    E("miedo", "Miedo", "Huye sin control.", max=1, dur=1.8, fear=True, cc=True, color="#7a5cff"),
    E("cegado", "Cegado", "Falla un 35% de sus ataques.", max=1, dur=3, mods={"hit": -35}, color="#4c4c66"),
    E("provocado", "Provocado", "Obligado a atacar a quien lo provocó.", max=1, dur=4, taunt=True, color="#ff5a5a"),
    # --- debilitaciones ---
    E("vulnerable", "Vulnerable", "Recibe un 15% más de daño.", max=1, dur=6, mods={"red": -15}, color="#ff9ab0"),
    E("debilitado", "Debilitado", "Inflige un 20% menos de daño.", max=1, dur=6, mods={"dmg": -20}, color="#8a8a8a"),
    E("armadura_rota", "Armadura rota", "Su defensa baja un 12% por carga.", max=3, dur=8, mods={"def%": -12}, color="#c9a26b"),
    E("electrizado", "Electrizado", "Recibe un 6% más de daño por carga.", max=4, dur=5, mods={"red": -6}, color="#7ab8ff"),
    E("herida_grave", "Herida grave", "Recibe un 50% menos de curación.", max=1, dur=6, mods={"healin": -50}, color="#a02c2c"),
    E("marcado", "Marcado", "Recibe un 20% más de daño.", max=1, dur=8, mods={"red": -20}, color="#ffcc33"),
    E("quebrado", "Quebrado", "Su guardia se ha roto: indefenso y recibe un 35% más de daño.", max=1, dur=6, stun=True, mods={"red": -35}, color="#ffd86b"),
    E("prision", "Prisión", "Atrapado. Los aliados deben romper la prisión.", max=1, dur=8, stun=True, cc=True, color="#8fd8ff"),
    E("polo_sol", "Polaridad solar", "Cargado de luz solar. Busca a los marcados por el Sol.", max=1, dur=12, color="#ffd86b"),
    E("polo_luna", "Polaridad lunar", "Cargado de sombra lunar. Busca a los marcados por la Luna.", max=1, dur=12, color="#8c7bff"),
    # --- beneficios genéricos ---
    E("escudado", "Escudo", "Absorbe daño.", malo=False, max=1, dur=8, color="#ffe9a8"),
    E("regeneracion", "Regeneración", "Recupera vida cada segundo.", malo=False, max=3, dur=6, hot={"hp": 1.6}, color="#8bff9a"),
    E("sigilo", "Sigilo", "Los enemigos no pueden verte. Atacar lo rompe.", malo=False, max=1, dur=4, stealth=True, color="#6b6f8f"),
    E("invulnerable", "Invulnerable", "No recibe daño.", malo=False, max=1, dur=2, invul=True, color="#ffffff"),
    E("imparable", "Imparable", "Inmune a los efectos de control.", malo=False, max=1, dur=6, unstop=True, color="#ffb347"),
    E("frenesi", "Frenesí", "Ataca y se mueve más rápido.", malo=False, max=5, dur=6, mods={"as": 5, "ms": 3}, color="#ff6a3d"),
    E("fortaleza", "Fortaleza", "Recibe menos daño.", malo=False, max=1, dur=6, mods={"red": 20}, color="#c8d2e0"),
    E("enfurecido", "Enfurecido", "Inflige más daño y no puede ser controlado.", malo=False, max=1, dur=9999, mods={"dmg": 35, "as": 15}, unstop=True, color="#ff3b1f"),
    # --- templos de exploración y arena ---
    E("don_fuerza", "Don de la Fuerza", "+25% de daño.", malo=False, max=1, dur=60, mods={"dmg": 25}, color="#ff9b5a"),
    E("don_piedra", "Don de la Piedra", "+30% de defensa y +10% de reducción de daño.", malo=False, max=1, dur=60, mods={"def%": 30, "red": 10}, color="#b9b2a4"),
    E("don_viento", "Don del Viento", "+20% de velocidad de movimiento y ataque.", malo=False, max=1, dur=60, mods={"ms": 20, "as": 20}, color="#9ff0e0"),
    E("don_fortuna", "Don de la Fortuna", "+60% de fortuna y +60% de oro.", malo=False, max=1, dur=90, mods={"mf": 60, "gold": 60}, color="#ffd24a"),
    E("don_saber", "Don del Saber", "+40% de experiencia.", malo=False, max=1, dur=120, mods={"xp": 40}, color="#9bb8ff"),
]
