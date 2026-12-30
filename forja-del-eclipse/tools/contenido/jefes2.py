"""Jefes mundiales, de gremio, de evento y secretos."""
from dsl import *
from enemigos import A
from jefes import J, F, JEFES, mec

# ############################################################################### MUNDIALES (hasta 12 jugadores)
J("w_behemot", "Behemot de Raíz", "El Bosque que Camina", "mundial", "bosque", "j_behemot", 1.0, 4.2, 5.0, 1.15, 1.6, [
    F(1.0, "Paso Lento", "pis bar sem raiz", say="*la tierra se inclina*"),
    F(0.5, "Floración", "pis bar sem raiz claros flor", enter=[invoca("m_ent", 3, 90)]),
    F(0.2, "Marchitar", "pis bar sem claros flor", enter=[buff("enfurecido", 9999)])], [
    A("beh_pis", "Pisada", [circulo(5.0, 1.9, off=4, kb=3), anillo(5.0, 10, 1.2, off=4, at=0.7)], cast=1.2, cd=3.4, rng=11, anim="slam", k="pis"),
    A("beh_bar", "Tala", [arco(10, 130, 1.6, kb=4)], cast=1.2, cd=6, rng=9, w=12, anim="2h_a", k="bar"),
    A("beh_sem", "Semillero", [circulo(2.6, 1.5, o="random", rep=18, every=0.12, jit=16, el="nat", at=1.2)], cast=0.8, cd=10, rng=30, w=11, anim="shout", k="sem"),
    A("beh_raiz", "Raíz Viajera", [linea(26, 2.4, 1.8, el="nat", n=5, ang=72, full=True, st=st("enraizado", 1.5))], cast=1.2, cd=11, rng=26, w=12, anim="2h_slam", k="raiz"),
    A("beh_claros", "Claros del Bosque", [mec("safe", n=4, r=3.0, t=5, c=4.0, el="nat", txt="¡A los claros!")], cast=0.8, cd=34, rng=40, w=22, anim="ascend", k="claros"),
    A("beh_flor", "Flores de Sangre", [mec("runes", n=6, t=9, r=2.0, c=3.0, txt="¡Pisad las flores!")], cast=0.8, cd=36, rng=40, w=20, anim="channel", k="flor")],
  "Doce héroes, seis flores: repartíos el terreno. El fuego arde el doble en su corteza.", "Cuando el bosque se cansó de esperar, se levantó y fue a por el mundo.", weak=["fue"], res={"nat": 70}, brk=2.0, big=True, music="jefe_mundial", mat="bosque")
J("w_tiamorr", "Tiamorr, la Tormenta Alada", "Relámpago de las Cumbres", "mundial", "montanas", "j_tiamorr", 1.0, 3.6, 4.8, 1.2, 3.8, [
    F(1.0, "Nubarrón", "mor ali ray plum", say="*truenos*"),
    F(0.5, "Ojo", "mor ali ray plum carga vuelo", say="*el cielo se abre*"),
    F(0.2, "Descarga", "ali ray plum carga vuelo jaula", enter=[buff("frenesi", 9999, n=5)])], [
    A("tia_mor", "Pico Voltaico", [arco(6, 80, 1.6, el="ray", st=st("electrizado", 5, n=2))], cast=0.6, cd=2.4, rng=5.5, anim="bite", k="mor"),
    A("tia_ali", "Aliento de Tormenta", [rayo(20, 3.0, 2.4, 0.5, tick=0.2, el="ray", turn=40)], cast=1.1, cd=10, rng=19, w=13, anim="breath", k="ali"),
    A("tia_ray", "Rayos Errantes", [circulo(2.4, 1.8, o="target", rep=5, every=0.45, jit=1.5, el="ray", at=0.9), circulo(2.4, 1.5, o="random", rep=10, every=0.2, jit=15, el="ray", at=0.9)], cast=0.6, cd=9, rng=30, w=12, anim="shout", k="ray"),
    A("tia_plum", "Plumas de Trueno", [proy(0.8, n=14, ang=360, spd=11, rng=22, el="ray"), proy(0.8, n=14, ang=360, spd=11, rng=22, el="ray", at=0.7, rot=13)], cast=0.8, cd=9, rng=25, w=11, anim="spin", k="plum"),
    A("tia_carga", "Sobrecarga", [mec("spread", t=4.5, r=4.5, c=2.6, el="ray", txt="¡Separaos! Lleváis la carga")], cast=0.7, cd=20, rng=40, w=16, anim="channel", k="carga"),
    A("tia_vuelo", "Frente Tormentoso", [mec("multidash", n=4, len=34, w=5.0, c=2.2, every=1.0, el="ray")], cast=1.0, cd=22, rng=40, w=16, anim="fly", k="vuelo"),
    A("tia_jaula", "Jaula de Faraday", [mec("floor", pat="checker", n=6, rep=5, every=1.2, r=20, c=2.2, el="ray")], cast=0.9, cd=24, rng=40, w=16, anim="ascend", k="jaula")],
  "Cuando os cargue de electricidad, separaos o el rayo saltará de uno a otro.", "Los montañeros le ponen velas. Prefiere pararrayos.", weak=["hie"], res={"ray": 90}, brk=1.6, big=True, music="jefe_mundial", mat="montanas")
J("w_kharzul", "Khar'Zul, Gusano de las Dunas", "Garganta del Desierto", "mundial", "desierto", "j_kharzul", 1.0, 4.0, 5.2, 1.2, 2.6, [
    F(1.0, "Temblor", "mor emer aren vom", say="*la arena tiembla*"),
    F(0.5, "Hambre", "mor emer aren vom sumid crias", enter=[invoca("m_escorpion", 5, 90)]),
    F(0.2, "Garganta", "mor emer vom sumid crias muda", enter=[buff("enfurecido", 9999)])], [
    A("khz_mor", "Mil Dientes", [circulo(4.6, 1.8, off=4.5, st=st("sangrado", 6, n=2))], cast=0.8, cd=2.8, rng=8, anim="bite", k="mor"),
    A("khz_emer", "Emboscada", [salto(26, 2.2, hide=True), circulo(6.0, 2.8, at=2.2, kb=4), anillo(6.0, 11, 1.4, at=2.9)], cast=0.6, cd=11, rng=30, w=15, anim="burrow", aim="point", k="emer"),
    A("khz_aren", "Tormenta de Arena", [mec("wall", n=3, gap=5.5, spd=8, c=2.0, every=2.2)], cast=0.8, cd=16, rng=40, w=12, anim="shout", k="aren"),
    A("khz_vom", "Ácido Digestivo", [arco(14, 60, 1.8, el="nat"), zona(3.4, 7, 0.4, el="nat", off=6), zona(3.4, 7, 0.4, el="nat", off=11)], cast=1.1, cd=10, rng=13, w=12, anim="breath", k="vom"),
    A("khz_sumid", "Sumidero", [mec("drag", dur=5, pull=6, r=20, c=3.4, rf=7, txt="¡Corred hacia fuera!")], cast=0.8, cd=24, rng=40, w=16, anim="channel", k="sumid"),
    A("khz_crias", "Nido", [mec("adds", u="m_vibora", n=8, t=16, buff="enfurecido", txt="¡Acabad con las larvas!")], cast=1.0, cd=36, rng=40, w=16, anim="shout", tele=False, k="crias"),
    A("khz_muda", "Mudar", [mec("interrupt", t=7, brk=1.4, heal=4, c=3.6, txt="¡Atravesad la piel blanda!")], cast=0.4, cd=34, rng=40, w=20, anim="channel", k="muda")],
  "Las vibraciones lo atraen: si te sigue la grieta, aléjate del grupo.", "El desierto no tiene fondo. Lo ha estado cavando él.", weak=["hie"], res={"fue": 50, "fis": 15}, brk=2.0, big=True, music="jefe_mundial", mat="desierto")
J("w_kraken", "Kraken del Cieno", "Los Ocho Ahogados", "mundial", "pantanos", "j_kraken", 1.0, 4.4, 5.2, 1.2, 0.0, [
    F(1.0, "Tentáculos", "lat tin mor rem", say="*algo toca tu pie*"),
    F(0.5, "Abrazo", "lat tin mor rem abra ola", enter=[invoca("m_sanguijuela", 5, 90)]),
    F(0.2, "Fondo", "lat tin mor abra ola negro", enter=[buff("enfurecido", 9999)])], [
    A("krk_lat", "Latigazos", [linea(18, 2.6, 1.7, o="self", n=3, ang=50, kb=3), linea(18, 2.6, 1.7, n=2, ang=50, at=0.8, kb=3)], cast=1.0, cd=3.2, rng=18, anim="slam", k="lat"),
    A("krk_tin", "Tinta", [zona(4.0, 8, 0.35, el="som", o="target", rep=3, every=0.4, st=st("cegado", 2))], cast=0.8, cd=11, rng=30, w=11, anim="breath", k="tin"),
    A("krk_mor", "Pico", [circulo(6.5, 2.2, kb=3)], cast=1.0, cd=5, rng=7, w=14, anim="bite", k="mor"),
    A("krk_rem", "Vórtice", [mec("drag", dur=4, pull=5, r=18, c=3.0, rf=7, txt="¡Nadad!")], cast=0.7, cd=20, rng=40, w=14, anim="channel", k="rem"),
    A("krk_abra", "Abrazo Ahogado", [mec("prison", n=3, t=9, hp=9, c=3.4, sty="tentaculo", txt="¡Cortad los tentáculos!")], cast=0.9, cd=24, rng=40, w=20, anim="throw", k="abra"),
    A("krk_ola", "Olas Cruzadas", [mec("wall", n=4, gap=5, spd=8, c=2.1, every=1.6, el="nat")], cast=0.8, cd=18, rng=40, w=14, anim="shout", k="ola"),
    A("krk_negro", "Noche Submarina", [mec("dark", dur=12, n=4, r=3.4, c=0.8, el="som", txt="¡Seguid las medusas de luz!")], cast=0.8, cd=34, rng=40, w=18, anim="ascend", k="negro")],
  "No se mueve, pero llega a todas partes. Liberad a los atrapados antes de que los arrastre.", "Ocho aldeas, ocho brazos.", weak=["ray"], res={"nat": 60, "hie": 30}, brk=2.0, big=True, still=True, music="jefe_mundial", mat="pantanos")
J("w_ymirion", "Ymirion, Titán de Hielo", "El Primer Invierno", "mundial", "congelado", "j_ymirion", 1.0, 4.4, 5.4, 1.25, 1.8, [
    F(1.0, "Alba Blanca", "gol ond gran lanz", say="FRÍO… OTRA VEZ… POR FIN."),
    F(0.5, "Glaciar", "gol ond gran lanz pila vent", enter=[invoca("m_yeti", 2, 90)]),
    F(0.2, "Era Glacial", "gol ond gran vent cero", enter=[buff("enfurecido", 9999)])], [
    A("ymi_gol", "Mano Helada", [circulo(5.2, 1.9, off=6, el="hie", kb=2, st=st("frio", 5, n=3))], cast=1.1, cd=3.0, rng=11, anim="1h_slam", k="gol"),
    A("ymi_ond", "Fractura", [anillo(0.5, 5, 1.6, el="hie"), anillo(5, 10, 1.6, at=0.7, el="hie"), anillo(10, 15, 1.6, at=1.4, el="hie")], cast=1.1, cd=10, rng=16, w=12, anim="slam", k="ond"),
    A("ymi_gran", "Granizada", [circulo(3.0, 1.7, o="random", rep=20, every=0.14, jit=17, el="hie", at=1.2)], cast=0.7, cd=11, rng=40, w=11, anim="shout", k="gran"),
    A("ymi_lanz", "Lanza de Ymirion", [linea(30, 3.4, 2.6, el="hie", st=st("congelado", 1.5))], cast=1.3, cd=9, rng=30, w=12, anim="throw", k="lanz"),
    A("ymi_pila", "Corazones del Glaciar", [mec("pillars", n=5, hp=12, red=85, u="m_cristal", txt="¡Repartíos los corazones!", vs="fue")], cast=1.0, cd=50, rng=40, w=26, anim="channel", k="pila"),
    A("ymi_vent", "Ventisca Titánica", [mec("rotate", n=3, spd=22, len=22, w=2.0, c=0.9, dur=9, el="hie")], cast=1.0, cd=24, rng=40, w=16, anim="breath", k="vent"),
    A("ymi_cero", "Último Invierno", [mec("hide", n=5, t=5.5, c=4.6, el="hie", txt="¡Refugiaos!")], cast=0.7, cd=32, rng=40, w=24, anim="ascend", k="cero")],
  "Hay cinco corazones de hielo: formad grupos de dos o tres.", "Nevó una vez y le gustó.", weak=["fue"], res={"hie": 95, "fis": 15}, brk=2.2, big=True, music="jefe_mundial", mat="congelado")
J("w_segador", "El Segador Colosal", "Cosechador de Ciudades", "mundial", "muertos", "j_segador", 1.0, 3.8, 5.2, 1.3, 2.6, [
    F(1.0, "La Lista", "seg alm tum reg", say="Vuestros nombres están en la primera página."),
    F(0.5, "La Cosecha", "seg alm tum reg marc reloj", enter=[invoca("m_espectro", 6, 90)]),
    F(0.2, "La Última Hora", "seg alm marc reloj sent", enter=[buff("enfurecido", 9999), dice("Es la hora.")])], [
    A("sgd_seg", "Siega", [arco(11, 170, 1.8, el="som", st=st("sangrado", 6))], cast=1.1, cd=3.0, rng=10, anim="spin_slash", k="seg"),
    A("sgd_alm", "Farolillos", [proy(0.9, n=8, ang=360, spd=5, rng=26, el="som", home=1.4, w=0.9)], cast=0.8, cd=9, rng=30, w=11, anim="cast_aoe", k="alm"),
    A("sgd_tum", "Parcelas", [mec("floor", pat="checker", n=6, rep=4, every=1.3, r=20, c=2.2, el="som")], cast=0.9, cd=18, rng=40, w=13, anim="slam", k="tum"),
    A("sgd_reg", "Hoz Boomerang", [proy(2.0, spd=13, rng=24, w=2.2, el="som", ret=True)], cast=0.9, cd=8, rng=24, w=12, anim="throw", k="reg"),
    A("sgd_marc", "Tu Turno", [mec("focus", t=6, c=5.0, n=2, txt="¡Proteged a los marcados!")], cast=0.7, cd=22, rng=40, w=18, anim="point", k="marc"),
    A("sgd_reloj", "Doce Hoces", [mec("floor", pat="clock", n=12, rep=12, every=0.5, r=20, c=2.4, el="som", txt="¡Sigue las horas!")], cast=0.9, cd=26, rng=40, w=18, anim="spin", k="reloj"),
    A("sgd_sent", "Punto Final", [mec("interrupt", t=7, brk=1.4, c=4.5, el="som", txt="¡Impedid que firme!")], cast=0.4, cd=32, rng=40, w=22, anim="channel", k="sent")],
  "El Quiebre conjunto del grupo impide el Punto Final. Interponeos entre él y los marcados.", "Nadie lo contrató. Hay vocaciones así.", weak=["luz"], res={"som": 80}, brk=1.8, big=True, music="jefe_mundial", mat="muertos")
J("w_vulkanor", "Vulkanor, Corazón de Magma", "La Montaña Despierta", "mundial", "dragon", "j_vulkanor", 1.0, 4.4, 5.6, 1.35, 1.6, [
    F(1.0, "Fumarola", "pun bom ond gri", say="*la montaña respira*"),
    F(0.5, "Erupción", "pun bom ond gri rios nucl", enter=[invoca("m_guardian_magma", 2, 90)]),
    F(0.2, "Caldera", "pun bom gri rios nova", enter=[mec("arena", r=17, dur=9999, c=0.6, el="fue"), buff("enfurecido", 9999)])], [
    A("vul_pun", "Puño de Lava", [circulo(5.4, 2.0, off=6, el="fue", kb=3), zona(3.6, 6, 0.4, el="fue", off=6)], cast=1.1, cd=3.0, rng=11, anim="1h_slam", k="pun"),
    A("vul_bom", "Bombas Volcánicas", [circulo(3.2, 1.9, o="target", rep=6, every=0.35, jit=2, el="fue", at=1.2), circulo(3.0, 1.7, o="random", rep=12, every=0.16, jit=16, el="fue", at=1.2)], cast=0.7, cd=10, rng=40, w=12, anim="shout", k="bom"),
    A("vul_ond", "Onda Magmática", [anillo(0.5, 6, 1.7, el="fue"), anillo(6, 12, 1.7, at=0.8, el="fue"), anillo(0.5, 6, 1.7, at=1.6, el="fue")], cast=1.1, cd=11, rng=16, w=12, anim="slam", k="ond"),
    A("vul_gri", "Grietas", [linea(28, 2.6, 2.0, el="fue", n=6, ang=60, full=True), linea(28, 2.6, 2.0, el="fue", n=6, ang=60, full=True, rot=30, at=1.1)], cast=1.2, cd=12, rng=30, w=12, anim="2h_slam", k="gri"),
    A("vul_rios", "Ríos de Fuego", [mec("floor", pat="stripes", n=8, rep=5, every=1.3, r=20, c=2.3, el="fue")], cast=0.9, cd=20, rng=40, w=15, anim="channel", k="rios"),
    A("vul_nucl", "Válvulas de Obsidiana", [mec("runes", n=6, t=9, r=2.2, c=3.8, txt="¡Sellad las seis válvulas!")], cast=0.8, cd=32, rng=40, w=20, anim="buff", k="nucl"),
    A("vul_nova", "Día de Ceniza", [mec("hide", n=5, t=5.5, c=5.0, el="fue", txt="¡Tras las rocas!")], cast=0.7, cd=30, rng=40, w=26, anim="ascend", k="nova")],
  "Sellad las válvulas entre todos; cada una que falte castiga al grupo entero.", "Latía bajo la fortaleza. Alguien construyó encima.", weak=["hie"], res={"fue": 100, "fis": 15}, brk=2.2, big=True, music="jefe_mundial", mat="dragon")
J("w_devorador", "El Devorador de Soles", "Lo que Mordió el Cielo", "mundial", "eclipse", "j_devorador", 1.0, 4.2, 6.0, 1.45, 2.4, [
    F(1.0, "Mordisco", "mor est ani orb", say="*un silencio enorme*"),
    F(0.6, "Trago", "mor est ani orb hor polar", enter=[invoca("m_ojo", 3, 90)]),
    F(0.25, "Hambre Eterna", "mor est orb hor polar fin", enter=[buff("enfurecido", 9999)])], [
    A("dev_mor", "Bocado de Cielo", [arco(10, 100, 2.0, el="som")], cast=1.0, cd=2.8, rng=9, anim="bite", k="mor"),
    A("dev_est", "Estrellas Rotas", [circulo(3.0, 1.9, o="random", rep=20, every=0.13, jit=17, el="luz", at=1.2)], cast=0.7, cd=10, rng=40, w=12, anim="shout", k="est"),
    A("dev_ani", "Horizonte", [anillo(4, 9, 2.0, el="som"), circulo(4, 2.0, at=0.9, el="som"), anillo(9, 14, 2.0, at=0.9, el="som")], cast=1.1, cd=11, rng=16, w=12, anim="slam", k="ani"),
    A("dev_orb", "Mareas Orbitales", [mec("bullets", pat="spiral", n=6, dur=7, spd=8, rate=5, c=0.8, el="som", alt="luz")], cast=0.8, cd=17, rng=40, w=14, anim="spin", k="orb"),
    A("dev_hor", "Horizonte de Sucesos", [mec("drag", dur=5, pull=6.5, r=22, c=4.0, rf=7.5, el="som", txt="¡No dejéis que os trague!")], cast=0.8, cd=24, rng=40, w=18, anim="channel", k="hor"),
    A("dev_polar", "Marea Solar y Lunar", [mec("polarity", t=6, r=3.6, c=4.2, txt="¡Cada cual con su astro!")], cast=0.8, cd=24, rng=40, w=18, anim="ascend", k="polar"),
    A("dev_fin", "Tragar la Luz", [mec("dark", dur=12, n=4, r=3.4, c=1.0, el="som", txt="¡Quedaos en la luz!")], cast=0.8, cd=32, rng=40, w=22, anim="fly", k="fin")],
  "La batalla más dura del mundo abierto. Coordinad polaridades antes de empezar.", "Le quedaba un sol por probar.", weak=["luz"], res={"som": 90}, brk=2.0, big=True, music="jefe_mundial", mat="eclipse")

# ############################################################################### GREMIO
J("g_baluarte", "Baluarte Viviente", "La Fortaleza que Camina", "gremio", None, "j_baluarte", 1.0, 4.0, 4.0, 1.1, 1.8, [
    F(1.0, "Murallas", "gol esc can lan", say="ALTO. IDENTIFÍQUENSE."),
    F(0.5, "Brecha", "gol esc can lan torre sol", say="BRECHA DETECTADA.", enter=[invoca("m_escarchado", 3, 60)]),
    F(0.2, "Ruina", "gol can lan torre sol", enter=[buff("enfurecido", 9999)])], [
    A("bal_gol", "Ariete", [linea(10, 3, 1.8, kb=4)], cast=0.9, cd=2.8, rng=9, anim="1h_slam", k="gol"),
    A("bal_esc", "Rastrillo", [mec("wall", n=2, gap=4.5, spd=6, c=2.2, every=2.4)], cast=0.8, cd=14, rng=40, w=12, anim="slam", k="esc"),
    A("bal_can", "Salva de Almenas", [circulo(2.8, 1.7, o="random", rep=12, every=0.2, jit=13, el="fue", at=1.2)], cast=0.7, cd=10, rng=40, w=12, anim="shout", k="can"),
    A("bal_lan", "Lanceros de Piedra", [linea(20, 1.8, 1.7, n=6, ang=60, full=True)], cast=1.0, cd=9, rng=20, w=12, anim="slam", k="lan"),
    A("bal_torre", "Torres Gemelas", [mec("pillars", n=2, hp=14, red=80, u="m_totem_cieno", txt="¡Derribad las torres!")], cast=1.0, cd=44, rng=40, w=26, anim="buff", k="torre"),
    A("bal_sol", "Leva", [mec("runes", n=3, t=8, r=2.0, c=3.4, txt="¡Ocupad las almenas!")], cast=0.8, cd=28, rng=40, w=20, anim="channel", k="sol")],
  "Jefe de gremio. El daño de todos los miembros durante la semana se acumula.", "Rendirse no figuraba en los planos.", weak=["ray"], res={"fis": 20, "nat": 60}, brk=2.0, big=True, music="jefe_gremio", mat="montanas")
J("g_belzaroth", "Archidemonio Belzaroth", "El Contrato Vivo", "gremio", None, "j_belzaroth", 1.0, 2.8, 4.4, 1.3, 3.2, [
    F(1.0, "Cláusula Primera", "gol fue firm cad", say="Leed antes de firmar. O no."),
    F(0.5, "Penalización", "gol fue firm cad pent deud", enter=[invoca("m_cultista", 4, 60)]),
    F(0.2, "Ejecución", "gol fue pent deud infier", enter=[buff("enfurecido", 9999)])], [
    A("blz_gol", "Garra y Tridente", [arco(6, 120, 1.3, el="fue"), linea(9, 1.8, 1.7, at=0.5, el="fue")], cast=0.65, cd=2.6, rng=5.5, anim="2h_c", k="gol"),
    A("blz_fue", "Fuego Contractual", [proy(1.1, n=9, ang=160, spd=11, rng=22, el="fue", w=0.7)], cast=0.8, cd=8, rng=22, w=12, anim="breath", k="fue"),
    A("blz_firm", "Firma Aquí", [mec("chase", dur=9, r=3, spd=3.2, c=0.5, n=2, el="fue", txt="¡El contrato te sigue!")], cast=0.7, cd=17, rng=40, w=13, anim="point", k="firm"),
    A("blz_cad", "Codeudores", [mec("tether", d=11, t=6, c=0.6, n=2, txt="¡Romped el vínculo!")], cast=0.7, cd=20, rng=40, w=14, anim="throw", k="cad"),
    A("blz_pent", "Pentáculo", [linea(30, 2.2, 2.0, el="fue", n=5, ang=72, full=True), circulo(5, 2.2, at=1.0, el="fue")], cast=1.2, cd=12, rng=30, w=13, anim="slam", k="pent"),
    A("blz_deud", "Repartir la Deuda", [mec("stack", t=4.5, r=3.4, c=6.0, el="fue", txt="¡Repartid la deuda!")], cast=0.6, cd=22, rng=40, w=18, anim="shout", k="deud"),
    A("blz_infier", "Embargo", [mec("floor", pat="rings", n=5, rep=4, every=1.0, r=19, c=2.3, el="fue")], cast=0.8, cd=20, rng=40, w=16, anim="ascend", k="infier")],
  "Jefe de gremio. Debilidad sagrada: un gremio con paladines firma mejores condiciones.", "Nunca ha mentido. Es lo peor de él.", weak=["luz"], res={"fue": 90, "som": 50}, brk=1.5, big=True, music="jefe_gremio", mat="desierto")
J("g_hidra", "Hidra de Siete Juramentos", "Siete Voces, Siete Venganzas", "gremio", None, "j_hidra7", 1.0, 3.8, 4.8, 1.35, 1.8, [
    F(1.0, "Primer Juramento", "mor esc bar est", say="—Juramos. —Morder. —Siempre."),
    F(0.5, "Cuarto Juramento", "mor esc bar est regen coro", enter=[invoca("m_hombre_lagarto", 4, 60)]),
    F(0.2, "Séptimo Juramento", "mor esc bar regen coro mar", enter=[buff("enfurecido", 9999)])], [
    A("hid_mor", "Siete Bocas", [circulo(2.6, 1.2, o="target", rep=5, every=0.3, jit=1, at=0.7)], cast=0.5, cd=3.2, rng=14, anim="bite", k="mor"),
    A("hid_esc", "Siete Alientos", [proy(1.0, n=7, ang=120, spd=11, rng=22, el="nat", w=0.8, ex=[zona(2, 5, 0.35, el="nat")])], cast=0.8, cd=8, rng=22, w=12, anim="breath", k="esc"),
    A("hid_bar", "Látigos", [arco(11, 120, 1.7, rot=45, kb=3), arco(11, 120, 1.7, rot=-45, at=0.7, kb=3)], cast=1.0, cd=8, rng=10, w=12, anim="spin", k="bar"),
    A("hid_est", "Estampida", [anillo(0.5, 5, 1.7), anillo(5, 10, 1.7, at=0.7)], cast=1.0, cd=10, rng=11, w=11, anim="slam", k="est"),
    A("hid_regen", "Renovar los Votos", [mec("pillars", n=4, hp=11, heal=1.0, u="m_totem_cieno", txt="¡Quemad los muñones!", vs="fue")], cast=1.0, cd=40, rng=40, w=26, anim="channel", k="regen"),
    A("hid_coro", "Coro de Siete", [mec("spread", t=4, r=4.2, c=2.6, el="nat"), mec("stack", t=8, r=3.4, c=6.0, at=4.5, txt="¡Y ahora juntaos!")], cast=0.7, cd=26, rng=40, w=18, anim="shout", k="coro"),
    A("hid_mar", "Marea de Fauces", [mec("wall", n=4, gap=4.6, spd=8, c=2.3, every=1.6, el="nat")], cast=0.8, cd=20, rng=40, w=16, anim="ascend", k="mar")],
  "Jefe de gremio. El fuego impide que renueve sus votos.", "Cada cabeza juró vengar a la anterior.", weak=["fue"], res={"nat": 80}, brk=1.8, big=True, music="jefe_gremio", mat="pantanos")
J("g_coloso", "Coloso de la Forja", "El Intento Fallido de Vharn", "gremio", None, "j_coloso", 1.0, 4.2, 5.2, 1.4, 2.0, [
    F(1.0, "Ignición", "pun ray mar chi", say="MAESTRO… ¿HE SALIDO BIEN?"),
    F(0.5, "Sobrecarga", "pun ray mar chi temp torr", say="¿MAESTRO?"),
    F(0.2, "Rechazo", "pun ray mar temp nova", enter=[buff("enfurecido", 9999), dice("¡MÍRAME!")])], [
    A("col7_pun", "Puño Prototipo", [circulo(5.0, 2.0, off=5.5, el="fue", kb=3)], cast=1.0, cd=2.8, rng=10, anim="1h_slam", k="pun"),
    A("col7_ray", "Ojo de Forja", [rayo(24, 2.2, 3.0, 0.55, tick=0.2, el="fue", turn=36)], cast=1.1, cd=11, rng=24, w=13, anim="channel", k="ray"),
    A("col7_mar", "Compás del Mundo", [anillo(0.5, 5, 1.7, el="fue"), anillo(5, 10, 1.7, at=0.6, el="fue"), anillo(10, 15, 1.7, at=1.2, el="fue")], cast=1.0, cd=10, rng=16, w=12, anim="2h_slam", k="mar"),
    A("col7_chi", "Chatarra Ardiente", [circulo(2.8, 1.8, o="random", rep=16, every=0.15, jit=15, el="fue", at=1.2)], cast=0.7, cd=10, rng=40, w=11, anim="shout", k="chi"),
    A("col7_temp", "Templarse", [mec("interrupt", t=6, brk=1.4, heal=5, c=4.0, el="fue", txt="¡Rompedle la coraza!")], cast=0.4, cd=30, rng=40, w=22, anim="channel", k="temp"),
    A("col7_torr", "Autodefensas", [mec("adds", u="m_cristal", n=4, t=16, buff="fortaleza", txt="¡Destruid las torretas!")], cast=0.9, cd=34, rng=40, w=18, anim="buff", tele=False, k="torr"),
    A("col7_nova", "Fallo Crítico", [mec("safe", n=3, r=3.0, t=5, c=5.0, el="fue", txt="¡Al suelo frío!")], cast=0.6, cd=30, rng=40, w=26, anim="ascend", k="nova")],
  "Jefe de gremio más poderoso. Su coraza solo cede al Quiebre coordinado.", "Vharn hizo un hijo antes de hacer a los hombres. No habla de ello.", weak=["hie"], res={"fue": 90, "fis": 15}, brk=2.2, big=True, music="jefe_gremio", mat="dragon")

# ############################################################################### EVENTO
J("e_espantajo", "Rey Calabaza Sombrío", "El Espantajo de la Cosecha", "evento", None, "j_espantajo", 1.0, 1.8, 1.5, 1.2, 3.6, [
    F(1.0, "Truco", "hoz cala cuer", say="¡Jiji! ¿Truco? ¿O truco?"),
    F(0.5, "Trato", "hoz cala cuer vela maiz", say="¡Trato hecho! ¡Os quedáis!"),
    F(0.2, "Entierro", "hoz cala vela maiz susto", enter=[buff("frenesi", 9999, n=5)])], [
    A("esp_hoz", "Hoz Oxidada", [arco(4.6, 150, 1.4)], cast=0.6, cd=2.2, rng=4, anim="spin_slash", k="hoz"),
    A("esp_cala", "Calabazas Explosivas", [circulo(2.8, 1.7, o="target", rep=4, every=0.4, jit=2, el="fue", at=1.1)], cast=0.5, cd=7, rng=20, w=12, anim="throw", k="cala"),
    A("esp_cuer", "Cuervos", [proy(0.7, n=9, ang=360, spd=9, rng=18, el="som", home=1.2)], cast=0.7, cd=8, rng=20, w=11, anim="shout", k="cuer"),
    A("esp_vela", "Velas de la Víspera", [mec("runes", n=3, t=8, r=1.9, c=3.2, txt="¡Encended las calabazas!")], cast=0.8, cd=26, rng=30, w=18, anim="point", k="vela"),
    A("esp_maiz", "Laberinto de Maíz", [mec("floor", pat="checker", n=5, rep=4, every=1.2, r=16, c=2.1, el="nat")], cast=0.8, cd=18, rng=30, w=14, anim="cast_b", k="maiz"),
    A("esp_susto", "¡BU!", [mec("gaze", t=2.4, c=2.0, stun=2.5, txt="¡No mires su cara!")], cast=0.4, cd=18, rng=30, w=16, anim="ascend", k="susto")],
  "Evento Noche de los Espantajos.", "Le pusieron una sonrisa para que no diera miedo. Mala idea.", weak=["fue"], res={"som": 50, "nat": 40}, brk=1.1, music="jefe_evento", mat="bosque")
J("e_nevastra", "Nevastra, Dama del Solsticio", "La Noche Más Larga", "evento", None, "j_nevastra", 1.0, 1.6, 1.5, 1.25, 3.6, [
    F(1.0, "Regalo", "cop cin tri", say="Todos los regalos se desenvuelven gritando."),
    F(0.5, "Villancico", "cop cin tri coro hie", enter=[invoca("m_escarchado", 3, 60)]),
    F(0.2, "Medianoche", "cop cin tri coro cero", enter=[buff("imparable", 9999)])], [
    A("nev_cop", "Copos Afilados", [proy(0.8, n=7, ang=80, spd=13, rng=18, el="hie", st=st("frio", 4))], cast=0.6, cd=2.6, rng=17, anim="cast_a", tele=False, k="cop"),
    A("nev_cin", "Cinta de Escarcha", [rayo(14, 1.6, 2.4, 0.5, tick=0.2, el="hie", turn=45)], cast=0.9, cd=9, rng=14, w=12, anim="channel", k="cin"),
    A("nev_tri", "Trineo Espectral", [mec("multidash", n=4, len=24, w=3, c=1.8, every=0.8, el="hie")], cast=0.8, cd=14, rng=30, w=13, anim="dash_slash", k="tri"),
    A("nev_coro", "Coro Helado", [mec("stack", t=4.5, r=3.2, c=5.0, el="hie", txt="¡Juntaos para daros calor!")], cast=0.6, cd=20, rng=30, w=16, anim="shout", k="coro"),
    A("nev_hie", "Bolas de Cristal", [mec("prison", n=2, t=8, hp=7, c=3.0, sty="hielo", txt="¡Romped el cristal!", vs="fue")], cast=0.8, cd=22, rng=30, w=16, anim="throw", k="hie"),
    A("nev_cero", "La Noche Más Larga", [mec("dark", dur=11, n=3, r=3.0, c=0.8, el="hie", txt="¡Junto a las hogueras!")], cast=0.8, cd=30, rng=30, w=20, anim="ascend", k="cero")],
  "Evento Solsticio de Escarcha.", "Una vez al año concede un deseo. Siempre el mismo: que acabe.", weak=["fue"], res={"hie": 90}, brk=1.1, music="jefe_evento", mat="congelado")
J("e_luna_sangre", "Señor de la Luna de Sangre", "El Sediento", "evento", None, "j_luna_sangre", 1.0, 1.7, 1.6, 1.35, 4.2, [
    F(1.0, "Aperitivo", "gar lan mur", say="Qué cosecha tan… variada."),
    F(0.5, "Banquete", "gar lan mur sang char", enter=[invoca("m_murcielago", 6, 60)]),
    F(0.2, "Sed", "gar lan sang char luna", enter=[buff("enfurecido", 9999)])], [
    A("lun_gar", "Garras Carmesí", [arco(3.8, 110, 0.7, rep=4, every=0.2, st=st("sangrado", 5), leech=40)], cast=0.45, cd=2.4, rng=3.4, anim="flurry", k="gar"),
    A("lun_lan", "Lanzas de Sangre", [linea(16, 1.4, 1.6, n=5, ang=80), linea(16, 1.4, 1.6, n=4, ang=60, at=0.6)], cast=0.8, cd=8, rng=16, w=12, anim="throw", k="lan"),
    A("lun_mur", "Nube de Murciélagos", [parpadeo(14, tgt="behind"), circulo(4.5, 1.7, at=0.5, el="som")], cast=0.5, cd=8, rng=20, w=12, anim="vanish", k="mur"),
    A("lun_sang", "Tributo", [mec("orbs", n=5, spd=2.2, heal=4, el="som", txt="¡Recoged la sangre antes que él!")], cast=0.8, cd=24, rng=30, w=18, anim="channel", k="sang"),
    A("lun_char", "Charcos", [mec("chase", dur=9, r=2.6, spd=3.2, c=0.5, n=3, el="som")], cast=0.7, cd=18, rng=30, w=13, anim="slam", k="char"),
    A("lun_luna", "Luna Llena", [mec("bullets", pat="rings", n=18, dur=7, spd=6.5, rate=1.3, c=0.8, el="som")], cast=0.9, cd=20, rng=30, w=16, anim="ascend", k="luna")],
  "Evento Luna de Sangre. Se cura con cada golpe: no dejes que te alcance.", "Bebe despacio. Tiene toda la noche, y la noche es suya.", weak=["luz", "fue"], res={"som": 60}, brk=1.0, music="jefe_evento", mat="muertos")
J("e_mercader", "El Mercader Dorado", "Todo Tiene un Precio", "evento", None, "j_mercader", 1.0, 1.9, 1.5, 1.1, 3.4, [
    F(1.0, "Rebajas", "bol mon caj", say="¡Bienvenidos, bienvenidos! ¡No se admiten devoluciones!"),
    F(0.5, "Liquidación", "bol mon caj guar imp", say="¡LIQUIDACIÓN TOTAL!", enter=[invoca("m_mimico", 2, 60)]),
    F(0.2, "Bancarrota", "bol mon imp ruina", enter=[buff("frenesi", 9999, n=5)])], [
    A("mer_bol", "Bolsa de Monedas", [arco(4.4, 110, 1.4, kb=2)], cast=0.6, cd=2.2, rng=4, anim="1h_slam", k="bol"),
    A("mer_mon", "Lluvia de Oro", [circulo(2.2, 1.3, o="random", rep=14, every=0.14, jit=11, at=1.0)], cast=0.6, cd=8, rng=30, w=12, anim="throw", k="mon"),
    A("mer_caj", "Cajas Sorpresa", [mec("adds", u="m_barril", n=5, t=10, buff="frenesi", txt="¡Detonad las cajas lejos!")], cast=0.7, cd=24, rng=30, w=14, anim="cast_aoe", tele=False, k="caj"),
    A("mer_guar", "Guardaespaldas", [invoca("m_capataz", 1, 50, max=2), invoca("m_ballestero", 2, 50, max=4)], cast=0.8, cd=28, rng=30, w=13, anim="shout", tele=False, k="guar"),
    A("mer_imp", "Impuestos", [mec("spread", t=4, r=4, c=2.4, txt="¡Separaos o pagaréis todos!")], cast=0.6, cd=18, rng=30, w=15, anim="point", k="imp"),
    A("mer_ruina", "Rueda de la Fortuna", [mec("rotate", n=5, spd=26, len=18, w=1.2, c=0.9, dur=7)], cast=0.9, cd=20, rng=30, w=17, anim="spin", k="ruina")],
  "Evento Mercado Dorado: suelta el triple de oro.", "Vendió su alma. Dos veces. A distintos compradores.", weak=["ray"], res={}, brk=1.1, goldx=6, music="jefe_evento", mat="desierto")

# ############################################################################### SECRETOS
J("x_astado", "El Rey Astado", "Corona del Bosque Primero", "secreto", "bosque", "j_astado", 1.0, 2.2, 1.4, 1.2, 4.4, [
    F(1.0, "Reverencia", "cor emb aurora", say="Has seguido a las luciérnagas. Bien."),
    F(0.5, "Berrea", "cor emb aurora est circ", say="Ahora corre."),
    F(0.2, "Último Invierno", "cor emb est circ luz", enter=[buff("frenesi", 9999, n=5)])], [
    A("ast_cor", "Cornada", [arco(4.6, 90, 1.5, kb=3)], cast=0.55, cd=2.0, rng=4, anim="bite", k="cor"),
    A("ast_emb", "Embestida del Alba", [embestida(18, 24, 2.0, 2.4, kb=3, el="luz"), linea(18, 2.4, 1.2, at=0.9, el="nat")], cast=0.8, cd=7, rng=18, min=4, w=14, anim="charge", k="emb"),
    A("ast_aurora", "Polen Dorado", [circulo(2.4, 1.5, o="random", rep=10, every=0.18, jit=11, el="nat", at=1.0)], cast=0.6, cd=9, rng=25, w=11, anim="shout", k="aurora"),
    A("ast_est", "Estampida Espectral", [mec("wall", n=4, gap=4.4, spd=9, c=2.2, every=1.6, el="nat")], cast=0.8, cd=18, rng=30, w=15, anim="ascend", k="est"),
    A("ast_circ", "Círculo de Setas", [mec("runes", n=2, t=6, r=1.8, c=3.2, txt="¡Entrad en los corros!")], cast=0.7, cd=24, rng=30, w=16, anim="channel", k="circ"),
    A("ast_luz", "Luz entre las Ramas", [mec("safe", n=2, r=2.4, t=3.8, c=4.4, el="luz", txt="¡A la sombra!")], cast=0.6, cd=26, rng=30, w=20, anim="ascend", k="luz")],
  "Jefe secreto del Bosque. Aparece al seguir a los siete fuegos fatuos dorados.", "Fue rey antes de que hubiera palabra para rey.", weak=["som"], res={"nat": 80, "luz": 40}, brk=1.1, big=True, music="jefe_secreto", mat="bosque")
J("x_urraca", "La Urraca Reina", "Madre de Todos los Robos", "secreto", "montanas", "j_urraca_reina", 1.0, 1.4, 1.2, 1.15, 5.2, [
    F(1.0, "¿Es Tuyo?", "pic plu bomba", say="Oh, ¿esto era tuyo? Era."),
    F(0.5, "¡Era Mío!", "pic plu bomba espejo robo", say="¡Mis cosas! ¡MIS COSAS!", enter=[invoca("m_urraca", 2, 40)]),
    F(0.2, "Todo o Nada", "pic plu espejo robo dan", enter=[buff("frenesi", 9999, n=5)])], [
    A("urq_pic", "Picotazos", [linea(4, 1.2, 0.8, rep=3, every=0.2)], cast=0.4, cd=1.9, rng=3.6, anim="flurry", k="pic"),
    A("urq_plu", "Plumas de Navaja", [proy(0.8, n=8, ang=90, spd=18, rng=17), proy(0.8, n=8, ang=360, spd=12, rng=14, at=0.5)], cast=0.6, cd=6, rng=16, w=12, anim="throw", k="plu"),
    A("urq_bomba", "Huevos Explosivos", [circulo(2.6, 1.7, o="target", rep=5, every=0.25, jit=3, el="fue", at=1.0)], cast=0.4, cd=7, rng=18, w=12, anim="leap", k="bomba"),
    A("urq_espejo", "¿Cuál Soy Yo?", [mec("mirror", n=4, t=14, c=1.6, txt="Busca a la que lleva tu oro")], cast=0.6, cd=30, rng=25, w=18, anim="vanish", k="espejo"),
    A("urq_robo", "Hurto Mayor", [mec("orbs", n=6, spd=3.0, heal=3, txt="¡Recupera tus monedas!")], cast=0.7, cd=20, rng=25, w=16, anim="cast_aoe", k="robo"),
    A("urq_dan", "Danza de los Brillos", [mec("multidash", n=9, len=18, w=1.8, c=1.4, every=0.4)], cast=0.8, cd=18, rng=25, w=18, anim="dash_slash", k="dan")],
  "Jefe secreto. Persigue a tres Urracas Ladronas hasta sus nidos para dar con ella.", "Robó la luna una noche. La devolvió porque hacía ruido.", weak=["ray"], brk=0.8, goldx=8, music="jefe_secreto", mat="montanas")
J("x_farero", "El Niño del Faro", "Última Luz de la Costa Muerta", "secreto", "pantanos", "j_farero", 1.0, 1.3, 1.3, 1.25, 3.2, [
    F(1.0, "Esperar", "haz ola eco", say="¿Papá? ¿Sois vosotros los del barco?"),
    F(0.5, "Desesperar", "haz ola eco niebla", say="¡No os acerquéis a las rocas!"),
    F(0.2, "Apagar", "haz eco niebla luz", enter=[dice("Tengo que… mantenerla… encendida…")])], [
    A("far_haz", "Haz del Faro", [mec("rotate", n=1, spd=70, len=20, w=2.2, c=1.2, dur=6, el="luz")], cast=0.8, cd=9, rng=30, anim="channel", k="haz"),
    A("far_ola", "Marea Alta", [mec("wall", n=2, gap=4.6, spd=6, c=1.9, every=2.4, el="nat")], cast=0.7, cd=12, rng=30, w=12, anim="cast_b", k="ola"),
    A("far_eco", "Voces de la Tripulación", [proy(0.9, n=6, ang=360, spd=6, rng=20, el="som", home=1.4), circulo(3, 1.3, el="luz", kb=2)], cast=0.6, cd=5, rng=25, w=12, anim="cast_aoe", k="eco"),
    A("far_niebla", "Banco de Niebla", [mec("dark", dur=11, n=1, r=3.4, c=0.8, el="som", txt="¡No perdáis la luz de vista!")], cast=0.7, cd=26, rng=30, w=18, anim="shout", k="niebla"),
    A("far_luz", "Último Destello", [mec("gaze", t=2.8, c=2.4, stun=2.0, txt="¡La luz ciega! Date la vuelta")], cast=0.4, cd=18, rng=30, w=18, anim="ascend", k="luz")],
  "Jefe secreto. Enciende las cuatro lámparas de los Pantanos en una misma expedición.", "Mantuvo la luz encendida trescientos años. Ningún barco volvió. Él sí.", weak=["som"], res={"luz": 80}, brk=0.9, music="jefe_secreto_triste", mat="pantanos")
J("x_vharn", "Vharn, el Primer Herrero", "Dios de la Forja", "secreto", "dragon", "j_vharn", 1.0, 2.8, 2.2, 1.5, 3.0, [
    F(1.0, "Examen", "mar chi lin tem", say="Acercaos. Dejad que vea qué he hecho."),
    F(0.7, "Prueba de Fuego", "mar chi lin tem fue run", say="Buen acero. Veamos si aguanta el temple."),
    F(0.4, "Prueba de Voluntad", "mar chi fue run yun est", say="Os di manos. Enseñadme qué habéis hecho con ellas."),
    F(0.15, "Orgullo de Padre", "mar chi yun est fin", enter=[buff("enfurecido", 9999), dice("¡SÍ! ¡ASÍ SE GOLPEA!")])], [
    A("vha_mar", "Martillo Primigenio", [circulo(4.4, 2.0, off=3.4, el="fue", st=st("aturdido", 0.6)), anillo(4.4, 8, 1.4, off=3.4, at=0.6, el="fue")], cast=0.8, cd=2.6, rng=6.5, anim="2h_slam", k="mar"),
    A("vha_chi", "Chispas del Origen", [proy(0.9, n=12, ang=360, spd=8, rng=20, el="fue"), proy(0.9, n=12, ang=360, spd=8, rng=20, el="luz", at=0.8, rot=15)], cast=0.7, cd=8, rng=25, w=11, anim="slam", k="chi"),
    A("vha_lin", "Primera Línea del Mundo", [linea(30, 2.6, 2.2, el="luz", n=4, ang=90, full=True), linea(30, 2.6, 2.2, el="fue", n=4, ang=90, full=True, rot=45, at=0.9)], cast=1.0, cd=10, rng=30, w=12, anim="2h_a", k="lin"),
    A("vha_tem", "Templar", [mec("interrupt", t=6, brk=1.4, heal=5, c=4.0, el="fue", txt="¡Romped su guardia!")], cast=0.4, cd=30, rng=30, w=20, anim="channel", k="tem"),
    A("vha_fue", "Fuelles del Mundo", [mec("floor", pat="rings", n=5, rep=4, every=1.0, r=18, c=2.4, el="fue")], cast=0.8, cd=20, rng=30, w=15, anim="ascend", k="fue"),
    A("vha_run", "Cuatro Runas Primeras", [mec("runes", n=4, t=8, r=2.0, c=4.0, txt="¡Grabad las runas!")], cast=0.8, cd=28, rng=30, w=20, anim="point", k="run"),
    A("vha_yun", "El Yunque del Cielo", [mec("stack", t=5, r=3.4, c=7.0, el="fue", txt="¡Sostened el yunque juntos!")], cast=0.7, cd=24, rng=30, w=20, anim="leap", k="yun"),
    A("vha_est", "Clavar Estrellas", [circulo(3.0, 2.2, o="target", rep=5, every=0.45, el="luz", at=1.1), circulo(2.8, 1.8, o="random", rep=14, every=0.15, jit=13, el="luz", at=1.1)], cast=0.7, cd=12, rng=30, w=14, anim="throw", k="est"),
    A("vha_fin", "Obra Maestra", [mec("safe", n=1, r=3.0, t=5, c=6.0, el="fue", txt="¡Bajo el yunque!"), mec("rotate", n=3, spd=30, len=20, w=1.6, c=0.9, dur=5, el="luz", dmin=2)], cast=0.6, cd=28, rng=30, w=26, anim="ascend", k="fin")],
  "Jefe secreto supremo. Requiere una pieza Ancestral en el altar de la Fragua Primera. Derrotarlo concede su bendición.", "No quiere mataros. Quiere saber si valió la pena.", weak=[], res={"fue": 80, "luz": 50, "fis": 10}, brk=1.6, big=True, music="jefe_vharn", mat="dragon")
J("x_olvidado", "El Olvidado", "¿Quién?", "secreto", "muertos", "j_olvidado", 1.0, 1.6, 1.6, 1.45, 3.8, [
    F(1.0, "¿Nombre?", "man sus rec", say="¿Te conozco? … ¿Me conoces?"),
    F(0.6, "¿Rostro?", "man sus rec esp gri", say="Devuélveme mi cara."),
    F(0.25, "¿Nada?", "man sus esp gri nad", enter=[buff("imparable", 9999)])], [
    A("olv_man", "Manos Vacías", [arco(4.4, 120, 1.5, el="som", st=st("silenciado", 1.0))], cast=0.55, cd=2.1, rng=4, anim="dual_a", k="man"),
    A("olv_sus", "Susurros", [proy(0.9, n=5, ang=360, spd=6, rng=22, el="som", home=2.0), proy(0.9, n=5, ang=360, spd=6, rng=22, el="som", home=2.0, at=0.9, rot=36)], cast=0.6, cd=8, rng=25, w=12, anim="cast_aoe", k="sus"),
    A("olv_rec", "Borrar", [mec("floor", pat="checker", n=6, rep=5, every=1.0, r=16, c=2.3, el="som")], cast=0.7, cd=16, rng=30, w=14, anim="slam", k="rec"),
    A("olv_esp", "Caras Prestadas", [mec("mirror", n=5, t=14, c=1.8, txt="¿Cuál no tiene cara?")], cast=0.6, cd=30, rng=30, w=18, anim="vanish", k="esp"),
    A("olv_gri", "Grito sin Boca", [mec("gaze", t=2.4, c=2.2, stun=3, txt="¡No lo mires!")], cast=0.4, cd=16, rng=30, w=16, anim="shout", k="gri"),
    A("olv_nad", "Nada", [mec("dark", dur=12, n=2, r=2.6, c=1.0, el="som", txt="¡Aférrate a la luz!"), mec("spread", t=5, r=4, c=2.8, at=3, el="som", dmin=1)], cast=0.7, cd=26, rng=30, w=20, anim="ascend", k="nad")],
  "Jefe secreto. Lee las siete lápidas sin nombre de la Ciudad de los Muertos.", "Tacharon su nombre de todos los libros. Él tachó a todos los demás.", weak=["luz"], res={"som": 80, "fis": 25}, brk=1.0, music="jefe_secreto_triste", mat="muertos")
J("x_reflejo", "Tu Propio Reflejo", "El que Viste en el Espejo Negro", "secreto", "eclipse", "j_reflejo", 1.0, 0.9, 1.1, 1.5, 5.0, [
    F(1.0, "Tú", "com luz esq", say="Llevas toda la vida entrenándome."),
    F(0.5, "Mejor que Tú", "com luz esq def fur", say="Sé exactamente cuándo vas a esquivar."),
    F(0.2, "Solo Uno", "com esq def fur dob", enter=[buff("frenesi", 9999, n=5)])], [
    A("ref_com", "Tu Mejor Combo", [arco(3, 110, 0.8, rep=3, every=0.24), linea(5, 1.5, 1.6, at=0.95)], cast=0.4, cd=2.0, rng=2.8, anim="1h_c", k="com"),
    A("ref_luz", "Tu Truco Favorito", [proy(1.0, n=7, ang=70, spd=16, rng=18, el="som")], cast=0.5, cd=5, rng=17, w=12, anim="cast_a", k="luz"),
    A("ref_esq", "Tu Esquiva", [parpadeo(10, tgt="behind"), arco(3.4, 130, 1.9, at=0.35, el="som")], cast=0.3, cd=6, rng=14, w=13, anim="dodge_back", k="esq"),
    A("ref_def", "Tu Paciencia", [paso("parry", dur=1.4, do=[circulo(5, 2.4, el="som", kb=2)])], cast=0.2, cd=9, rng=8, w=12, anim="block", tele=False, k="def", warn="¡Espera! Va a responder"),
    A("ref_fur", "Tu Furia", [mec("multidash", n=7, len=16, w=1.6, c=1.6, every=0.4, el="som")], cast=0.7, cd=16, rng=25, w=16, anim="dash_slash", k="fur"),
    A("ref_dob", "Tus Dudas", [mec("mirror", n=2, t=12, c=1.8, txt="¿Cuál eres tú?")], cast=0.5, cd=26, rng=25, w=16, anim="vanish", k="dob")],
  "Jefe secreto. Copia tu clase y tu aspecto. Entra solo en la sala del Espejo Negro.", "No es malvado. Solo quiere el sitio que ocupas.", weak=[], res={"som": 30}, brk=0.9, copy=True, music="jefe_secreto", mat="eclipse")
