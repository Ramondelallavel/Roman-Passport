"""Ilustraciones propias con Blender (Cycles): portada y mapa del mundo a partir de los modelos del juego.
Las figuras llegan ya posadas desde Godot (client/herramientas/posa.tscn)."""
import json, math, os
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
SAL = AQUI + '/salida'


def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(c, 0, None)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def hexa(h):
    h = h.lstrip('#')
    return lin(np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255)


# ───────────────────────── ruido en 2D ─────────────────────────
def ruido(h, w, esc, sem, oct_=5, gana=.5, x0=0., y0=0., wx=None, wy=None, estira=(1., 1.)):
    """fBm de gradiente en una imagen de h×w; esc = celdas a lo ancho. wx/wy deforman el dominio."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w * esc * estira[0] + x0, yy / w * esc * estira[1] + y0
    if wx is not None:
        u = u + wx
    if wy is not None:
        v = v + wy
    s, a, t = np.zeros((h, w), np.float32), 1., 0.
    for k in range(oct_):
        s += a * _gradiente(u * 2 ** k, v * 2 ** k, sem + k * 31)
        t += a
        a *= gana
    return s / t


def _gradiente(u, v, sem):
    al = np.random.default_rng(sem)
    P = al.permutation(256).astype(np.int32)
    ang = al.random(256).astype(np.float32) * 2 * np.pi
    gx, gy = np.cos(ang), np.sin(ang)
    i, j = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
    f, g = u - i, v - j
    q = lambda di, dj: P[(P[(i + di) & 255] + j + dj) & 255]
    d = lambda k, x, y: gx[k] * x + gy[k] * y
    a, b, c, e = d(q(0, 0), f, g), d(q(1, 0), f - 1, g), d(q(0, 1), f, g - 1), d(q(1, 1), f - 1, g - 1)
    s, t = f * f * f * (f * (f * 6 - 15) + 10), g * g * g * (g * (g * 6 - 15) + 10)
    return ((a + (b - a) * s) * (1 - t) + (c + (e - c) * s) * t) * 1.5


def ss(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ───────────────────────── Blender ─────────────────────────
def nueva(ancho, alto, muestras=96, transparente=True, hilos=0):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = muestras
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = .02
    s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.cycles.max_bounces = 5
    s.cycles.diffuse_bounces = 2
    s.cycles.glossy_bounces = 3
    s.cycles.transparent_max_bounces = 12
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.cycles.sample_clamp_indirect = 4
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = ancho, alto, 100
    s.render.film_transparent = transparente
    s.view_settings.view_transform = 'Standard'
    s.render.image_settings.file_format = 'OPEN_EXR'
    s.render.image_settings.color_depth = '16'
    if hilos:
        s.render.threads_mode, s.render.threads = 'FIXED', hilos
    s.world = bpy.data.worlds.new('mundo')
    s.world.use_nodes = True
    return s


def pinta(s, ruta):
    """Renderiza y devuelve la imagen lineal RGBA (premultiplicada)."""
    import bpy
    s.render.filepath = ruta
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(ruta if ruta.endswith('.exr') else ruta + '.exr', check_existing=False)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1].copy()


def imagen(nombre, a, color=True):
    import bpy
    h, w = a.shape[:2]
    im = bpy.data.images.new(nombre, w, h, alpha=True, float_buffer=False, is_data=not color)
    b = np.ones((h, w, 4), np.float32)
    b[..., :a.shape[2] if a.ndim == 3 else 3] = a if a.ndim == 3 else a[..., None]
    im.pixels.foreach_set(b[::-1].ravel())
    im.pack()
    return im


def malla(nombre, V, T, N=None, UV=None, C=None, mat=None, ejes=True, suave=True):
    """Objeto de Blender a partir de matrices. ejes: convierte de Godot (Y arriba) a Blender (Z arriba)."""
    import bpy
    V = np.asarray(V, np.float32)
    if ejes:
        V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
        N = None if N is None else np.stack([N[:, 0], -N[:, 2], N[:, 1]], 1)
    T = np.asarray(T, np.int32)
    if T.shape[1] == 3:
        T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
    me = bpy.data.meshes.new(nombre)
    me.vertices.add(len(V))
    me.vertices.foreach_set('co', V.ravel())
    me.loops.add(T.size)
    me.loops.foreach_set('vertex_index', T.ravel())
    me.polygons.add(len(T))
    me.polygons.foreach_set('loop_start', np.arange(0, T.size, T.shape[1], dtype=np.int32))
    if suave:
        me.polygons.foreach_set('use_smooth', np.ones(len(T), bool))
    me.update(calc_edges=True)
    if UV is not None:
        q = np.asarray(UV, np.float32)[T.ravel()].copy()
        q[:, 1] = 1 - q[:, 1]
        me.uv_layers.new(name='UV').data.foreach_set('uv', q.ravel())
    if C is not None:
        me.color_attributes.new('C', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.asarray(C, np.float32).ravel())
    me.validate(clean_customdata=False)
    if N is not None:
        me.normals_split_custom_set_from_vertices(np.asarray(N, np.float32))
    o = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(o)
    if mat is not None:
        me.materials.append(mat)
    return o


class Mat:
    """Atajo para montar materiales por nodos."""

    def __init__(self, nombre):
        import bpy
        self.m = bpy.data.materials.new(nombre)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.sal = self.n('OutputMaterial')

    def n(self, tipo, **o):
        x = self.t.nodes.new('ShaderNode' + tipo)
        for k, v in o.items():
            if k in x.bl_rna.properties and not k.startswith('in_'):
                setattr(x, k, v)
        return x

    def une(self, a, b):
        self.t.links.new(a, b)

    def fin(self, sh):
        self.une(sh.outputs[0], self.sal.inputs['Surface'])
        return self.m


def _tex(ruta):
    from PIL import Image
    return np.asarray(Image.open(ruta)).astype(np.float32) / 255


_cache = {}


def material_figura(q, brillo=4., pelo_luz=1.):
    """Material de una pieza exportada por posa.gd, con los mismos criterios que los sombreadores del juego."""
    import bpy
    k = json.dumps([q['tex'], q['tinte'], q['piel'], q['cab'], q['pelo'], q['mate'], brillo])
    if k in _cache:
        return _cache[k]
    c, p = lin(_tex(f'{SAL}/{q["tex"]}_c.png')[..., :3]), _tex(f'{SAL}/{q["tex"]}_n.png')
    if p.shape[0] != c.shape[0]:
        from PIL import Image
        p = np.asarray(Image.open(f'{SAL}/{q["tex"]}_n.png').resize((c.shape[1], c.shape[0]))).astype(np.float32) / 255
    a = p[..., 3:4]
    met, luz = np.clip((.5 - a) * 2, 0, 1), np.clip((a - .5) * 2.2 - .05, 0, 1)
    lum = c @ np.array([.3, .59, .11])
    M = Mat(q['tex'].replace('/', '_'))
    b = M.n('BsdfPrincipled')
    if q['pelo']:
        cab = np.array(q['cab'])
        at = M.n('Attribute', attribute_name='C')
        sep = M.n('SeparateColor')
        M.une(at.outputs['Color'], sep.inputs['Color'])
        base = cab * (lum[..., None] / .214) ** .75 * .72 * pelo_luz
        ti = M.n('TexImage', image=imagen('pelo', srgb(base)))
        ow = M.n('TexImage', image=imagen('pelo_propio', srgb(c)))
        mx = M.n('MixRGB', blend_type='MIX')
        M.une(at.outputs['Alpha'], mx.inputs[0]); M.une(ti.outputs[0], mx.inputs[1]); M.une(ow.outputs[0], mx.inputs[2])
        ao = M.n('MapRange'); ao.inputs[3].default_value = .35
        M.une(sep.outputs[0], ao.inputs[0])
        mu = M.n('MixRGB', blend_type='MULTIPLY'); mu.inputs[0].default_value = 1
        M.une(mx.outputs[0], mu.inputs[1]); M.une(ao.outputs[0], mu.inputs[2])
        M.une(mu.outputs[0], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = .42
        b.inputs['Anisotropic'].default_value = .6
        b.inputs['Specular IOR Level'].default_value = .35
    else:
        if q['mate'] > .5:
            g = np.array(q['cab']) * .38 * (.35 + 1.5 * np.clip(lum[..., None], 0, 1) ** .4545) ** 2.2
            c = c * np.array(q['piel']) * (1 - met) + c * met
            ve = np.clip((a - .5) * 2, 0, 1)
            c = c * (1 - ve) + g * ve
            met, luz = met * 0, luz * 0
            b.inputs['Subsurface Weight'].default_value = .12
            b.inputs['Subsurface Radius'].default_value = (.02, .008, .004)
            b.inputs['Subsurface Scale'].default_value = .5
        t = np.array(q['tinte'])
        c = c * (1 - t[3] * (1 - luz)) + t[:3] * (lum[..., None] * 1.5 + .03) * t[3] * (1 - luz)
        ti = M.n('TexImage', image=imagen('c', srgb(c)))
        M.une(ti.outputs[0], b.inputs['Base Color'])
        rm = M.n('TexImage', image=imagen('rm', np.concatenate([np.clip(p[..., 2:3], .16, 1), met, luz], 2), False))
        se = M.n('SeparateColor')
        M.une(rm.outputs[0], se.inputs['Color']); M.une(se.outputs[0], b.inputs['Roughness']); M.une(se.outputs[1], b.inputs['Metallic'])
        if luz.max() > .1:
            M.une(ti.outputs[0], b.inputs['Emission Color'])
            mu = M.n('Math', operation='MULTIPLY'); mu.inputs[1].default_value = brillo
            M.une(se.outputs[2], mu.inputs[0]); M.une(mu.outputs[0], b.inputs['Emission Strength'])
    nm = np.concatenate([p[..., :2], np.ones_like(a)], 2)
    ni = M.n('TexImage', image=imagen('n', nm, False))
    nn = M.n('NormalMap'); nn.inputs['Strength'].default_value = 1.15
    M.une(ni.outputs[0], nn.inputs['Color']); M.une(nn.outputs[0], b.inputs['Normal'])
    _cache[k] = M.fin(b)
    return _cache[k]


def figura(ruta, pos=(0, 0, 0), giro=0., escala=1., pule=1, viento=None, brillo=4.):
    """Coloca una figura posada. giro en grados (0 = mira a cámara, hacia −Y). viento: (x, y) m de desplazamiento del pelo suelto."""
    import bpy
    j, b = json.load(open(ruta + '.json')), open(ruta + '.bin', 'rb').read()
    raiz = bpy.data.objects.new(os.path.basename(ruta), None)
    bpy.context.scene.collection.objects.link(raiz)
    for q in j['mallas']:
        o, nv, ni = int(q['pos']), int(q['nv']), int(q['ni'])
        f = lambda n, k: np.frombuffer(b, np.float32, n * k, o).reshape(n, k)
        V = f(nv, 3).copy(); o += nv * 12
        N = f(nv, 3).copy(); o += nv * 12
        UV = f(nv, 2).copy(); o += nv * 8
        C = None
        if q['c']:
            C = f(nv, 4).copy(); o += nv * 16
        T = np.frombuffer(b, np.int32, ni, o).reshape(-1, 3)[:, ::-1]
        if viento is not None and q['pelo']:
            s = C[:, 2:3]
            fase = np.sin(V[:, 1:2] * 23 + V[:, 0:1] * 9)
            V = V + np.array([[viento[0], .10 * abs(viento[0]), viento[1]]]) * s * (1 + .22 * fase)
        ob = malla(q['n'], V, T, N, UV, C, material_figura(q, brillo))
        ob.parent = raiz
        if pule and not q['pelo']:
            su = ob.modifiers.new('pule', 'SUBSURF'); su.levels = su.render_levels = pule; su.subdivision_type = 'SIMPLE'
            sm = ob.modifiers.new('suave', 'CORRECTIVE_SMOOTH') if False else None
    raiz.location = pos
    raiz.rotation_euler = (0, 0, math.radians(giro))
    raiz.scale = (escala,) * 3
    return raiz


def camara(s, pos, mira, fov=35., rueda=0.):
    import bpy
    from mathutils import Vector
    c = bpy.data.cameras.new('camara')
    c.sensor_fit = 'HORIZONTAL'
    c.angle = math.radians(fov)
    o = bpy.data.objects.new('camara', c)
    s.collection.objects.link(o)
    o.location = pos
    q = (Vector(mira) - Vector(pos)).to_track_quat('-Z', 'Y')
    o.rotation_euler = q.to_euler()
    if rueda:
        o.rotation_euler.rotate_axis('Z', math.radians(rueda))
    s.camera = o
    return o


def foco(tipo, pos, mira, color, fuerza, tam=1.):
    import bpy
    from mathutils import Vector
    l = bpy.data.lights.new('foco', tipo)
    l.color, l.energy = [float(x) for x in color], fuerza
    if tipo == 'SUN':
        l.angle = tam
    elif tipo == 'AREA':
        l.size = tam
    else:
        l.shadow_soft_size = tam
    o = bpy.data.objects.new('foco', l)
    bpy.context.scene.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    return o


# ───────────────────────── piezas de escenario y construcción ─────────────────────────
_conj = {}


def conjunto(c):
    """Mallas de un conjunto del juego: nombre → (V, N, UV, T, follaje)."""
    if c not in _conj:
        import gltf
        L = gltf.Lector(f'{SAL}/mundo/{c}.glb')
        d = {}
        for m in L.j['meshes']:
            p = m['primitives'][0]
            a = p['attributes']
            d[m['name']] = (L.acceso(a['POSITION']), L.acceso(a['NORMAL']), L.acceso(a['TEXCOORD_0']), np.asarray(L.acceso(p['indices'])).reshape(-1, 3), L.j['materials'][p.get('material', 0)]['name'] == 'follaje')
        _conj[c] = d
    return _conj[c]


def material_pieza(c, brillo=3., tinte=None, tono=1.):
    """Material pintado de un conjunto, con emisión (alfa > ,5) y metal (alfa < ,5)."""
    k = ('p', c, brillo, tinte, tono)
    if k in _cache:
        return _cache[k]
    a, p = lin(_tex(f'{SAL}/mundo/{c}_c.png')[..., :3]) * tono, _tex(f'{SAL}/mundo/{c}_n.png')
    al = p[..., 3:4]
    met, luz = np.clip((.5 - al) * 2, 0, 1), np.clip((al - .5) * 2.2 - .05, 0, 1)
    if tinte is not None:
        t = np.array(tinte)
        a = a * (1 - t[3] * (1 - luz)) + t[:3] * (a @ np.array([.3, .59, .11]))[..., None] * 1.6 * t[3] * (1 - luz)
    M = Mat('pieza_' + c)
    b = M.n('BsdfPrincipled')
    ti = M.n('TexImage', image=imagen('c', srgb(a)))
    rm = M.n('TexImage', image=imagen('rm', np.concatenate([np.clip(p[..., 2:3], .2, 1), met, luz], 2), False))
    se = M.n('SeparateColor')
    M.une(ti.outputs[0], b.inputs['Base Color'])
    M.une(rm.outputs[0], se.inputs['Color']); M.une(se.outputs[0], b.inputs['Roughness']); M.une(se.outputs[1], b.inputs['Metallic'])
    M.une(ti.outputs[0], b.inputs['Emission Color'])
    mu = M.n('Math', operation='MULTIPLY'); mu.inputs[1].default_value = brillo
    M.une(se.outputs[2], mu.inputs[0]); M.une(mu.outputs[0], b.inputs['Emission Strength'])
    ni = M.n('TexImage', image=imagen('n', np.concatenate([p[..., :2], np.ones_like(al)], 2), False))
    nn = M.n('NormalMap')
    M.une(ni.outputs[0], nn.inputs['Color']); M.une(nn.outputs[0], b.inputs['Normal'])
    _cache[k] = M.fin(b)
    return _cache[k]


def material_follaje(tono=1., tinte=None):
    k = ('f', tono, tinte)
    if k in _cache:
        return _cache[k]
    import glob
    a = _tex(f'{SAL}/suelo/follaje.png' if os.path.exists(f'{SAL}/suelo/follaje.png') else f'{SAL}/follaje/follaje.png')
    c = lin(a[..., :3]) * tono
    if tinte is not None:
        t = np.array(tinte)
        c = c * (1 - t[3]) + t[:3] * (c @ np.array([.3, .59, .11]))[..., None] * 2 * t[3]
    M = Mat('follaje')
    b = M.n('BsdfPrincipled'); b.inputs['Roughness'].default_value = .75
    b.inputs['Transmission Weight'].default_value = 0
    ti = M.n('TexImage', image=imagen('hojas', np.concatenate([srgb(c), a[..., 3:4]], 2)))
    M.une(ti.outputs[0], b.inputs['Base Color'])
    tr = M.n('BsdfTransparent'); mx = M.n('MixShader')
    th = M.n('Math', operation='GREATER_THAN'); th.inputs[1].default_value = .45
    M.une(ti.outputs[1], th.inputs[0])
    tl = M.n('BsdfTranslucent'); M.une(ti.outputs[0], tl.inputs['Color'])
    m2 = M.n('MixShader'); m2.inputs[0].default_value = .35
    M.une(b.outputs[0], m2.inputs[1]); M.une(tl.outputs[0], m2.inputs[2])
    M.une(th.outputs[0], mx.inputs[0]); M.une(tr.outputs[0], mx.inputs[1]); M.une(m2.outputs[0], mx.inputs[2])
    _cache[k] = M.fin(mx)
    return _cache[k]


_mallas = {}


def pieza(c, nombre, pos, giro=0., escala=1., brillo=3., tinte=None, tono=1., tinte_hojas=None, tono_hojas=None, ladeo=(0., 0.), alto=1.):
    """Coloca una pieza del juego (con su copa si la tiene); las repetidas comparten malla."""
    import bpy
    r = []
    for n in (nombre, nombre + '_hojas'):
        if n not in conjunto(c):
            continue
        V, N, UV, T, fo = conjunto(c)[n]
        k = (c, n, brillo, tinte, tono, tinte_hojas, tono_hojas)
        if k not in _mallas:
            mt = material_follaje(tono_hojas or tono, tinte_hojas) if fo else material_pieza(c, brillo, tinte, tono)
            o = malla(c + '_' + n, V, T, N, UV, None, mt)
            _mallas[k] = o.data
        else:
            o = bpy.data.objects.new(n, _mallas[k])
            bpy.context.scene.collection.objects.link(o)
        o.location = pos
        o.rotation_euler = (math.radians(ladeo[0]), math.radians(ladeo[1]), math.radians(giro))
        o.scale = (escala, escala, escala * alto)
        r.append(o)
    return r


def material_roca(claro, oscuro, esc=1., relieve=.6, grietas=0., estira=1., marca=None, lava=(1, .28, .05), fuerza=14., nieve=0., col_nieve=(.72, .80, .95), rug=.85):
    """Roca por nodos: manchas, relieve, grietas encendidas y nieve en lo que mira al cielo."""
    M = Mat('roca')
    b = M.n('BsdfPrincipled'); b.inputs['Roughness'].default_value = rug
    co = M.n('TexCoord'); mp = M.n('Mapping'); mp.inputs['Scale'].default_value = (esc, esc, esc * estira)
    M.une(co.outputs['Object'], mp.inputs['Vector'])
    n1 = M.n('TexNoise'); n1.inputs['Scale'].default_value = 1.3; n1.inputs['Detail'].default_value = 9; n1.inputs['Roughness'].default_value = .62
    M.une(mp.outputs[0], n1.inputs['Vector'])
    ra = M.n('ValToRGB'); ra.color_ramp.elements[0].position = .34; ra.color_ramp.elements[1].position = .68
    ra.color_ramp.elements[0].color = (*oscuro, 1); ra.color_ramp.elements[1].color = (*claro, 1)
    M.une(n1.outputs[0], ra.inputs[0])
    sal = ra.outputs[0]
    bu = M.n('Bump'); bu.inputs['Strength'].default_value = relieve; bu.inputs['Distance'].default_value = .25 / esc
    n2 = M.n('TexNoise'); n2.inputs['Scale'].default_value = 4.5; n2.inputs['Detail'].default_value = 8; n2.inputs['Roughness'].default_value = .65
    M.une(mp.outputs[0], n2.inputs['Vector']); M.une(n2.outputs[0], bu.inputs['Height']); M.une(bu.outputs[0], b.inputs['Normal'])
    if nieve > 0:
        ge = M.n('NewGeometry'); sx = M.n('SeparateXYZ'); M.une(ge.outputs['Normal'], sx.inputs[0])
        ad = M.n('Math', operation='ADD'); M.une(sx.outputs[2], ad.inputs[0])
        mm = M.n('Math', operation='MULTIPLY_ADD'); mm.inputs[1].default_value = .5; mm.inputs[2].default_value = -.25
        M.une(n1.outputs[0], mm.inputs[0]); M.une(mm.outputs[0], ad.inputs[1])
        mr = M.n('MapRange'); mr.inputs[1].default_value = 1 - nieve; mr.inputs[2].default_value = 1.12 - nieve
        M.une(ad.outputs[0], mr.inputs[0])
        mx = M.n('MixRGB'); mx.inputs[2].default_value = (*col_nieve, 1)
        M.une(mr.outputs[0], mx.inputs[0]); M.une(sal, mx.inputs[1]); sal = mx.outputs[0]
    M.une(sal, b.inputs['Base Color'])
    if grietas > 0:
        vo = M.n('TexVoronoi', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = 1.1
        wa = M.n('MixRGB', blend_type='ADD'); wa.inputs[0].default_value = .35
        M.une(mp.outputs[0], wa.inputs[1]); M.une(n1.outputs[1], wa.inputs[2]); M.une(wa.outputs[0], vo.inputs['Vector'])
        m1 = M.n('MapRange'); m1.inputs[1].default_value = .045; m1.inputs[2].default_value = .0
        M.une(vo.outputs[0], m1.inputs[0])
        n3 = M.n('TexNoise'); n3.inputs['Scale'].default_value = .55; n3.inputs['Detail'].default_value = 3
        M.une(mp.outputs[0], n3.inputs['Vector'])
        m3 = M.n('MapRange'); m3.inputs[1].default_value = .62 - grietas * .25; m3.inputs[2].default_value = .78 - grietas * .2
        M.une(n3.outputs[0], m3.inputs[0])
        mu = M.n('Math', operation='MULTIPLY'); M.une(m1.outputs[0], mu.inputs[0]); M.une(m3.outputs[0], mu.inputs[1])
        mf = M.n('Math', operation='MULTIPLY'); mf.inputs[1].default_value = fuerza; M.une(mu.outputs[0], mf.inputs[0])
        b.inputs['Emission Color'].default_value = (*lava, 1)
        M.une(mf.outputs[0], b.inputs['Emission Strength'])
    if marca:   # lava pintada en los vértices: del rojo oscuro del borde al amarillo del centro
        at = M.n('Attribute', attribute_name=marca)
        fl = M.n('TexNoise'); fl.inputs['Scale'].default_value = 3.2; fl.inputs['Detail'].default_value = 5
        M.une(mp.outputs[0], fl.inputs['Vector'])
        sb = M.n('MapRange'); sb.inputs[1].default_value = .25; sb.inputs[2].default_value = .75; sb.inputs[3].default_value = -.30; sb.inputs[4].default_value = .22
        M.une(fl.outputs[0], sb.inputs[0])
        su = M.n('Math', operation='ADD'); M.une(at.outputs['Fac'], su.inputs[0]); M.une(sb.outputs[0], su.inputs[1])
        rl = M.n('ValToRGB'); e = rl.color_ramp.elements
        e[0].position = .38; e[0].color = (0, 0, 0, 1); e[1].position = 1.; e[1].color = (1, .42, .09, 1)
        q = e.new(.50); q.color = (.35, .02, .004, 1); q = e.new(.72); q.color = (1, .13, .015, 1)
        M.une(su.outputs[0], rl.inputs[0]); M.une(rl.outputs[0], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = fuerza
    return M.fin(b)


def material_luz(color, fuerza):
    M = Mat('luz')
    e = M.n('Emission'); e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = fuerza
    return M.fin(e)


def material_liso(color, rug=.8, metal=0., relieve=0., esc=1.):
    M = Mat('liso')
    b = M.n('BsdfPrincipled'); b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = metal
    b.inputs['Base Color'].default_value = (*color, 1)
    if relieve:
        n2 = M.n('TexNoise'); n2.inputs['Scale'].default_value = esc; n2.inputs['Detail'].default_value = 6
        co = M.n('TexCoord'); M.une(co.outputs['Object'], n2.inputs['Vector'])
        bu = M.n('Bump'); bu.inputs['Strength'].default_value = relieve
        M.une(n2.outputs[0], bu.inputs['Height']); M.une(bu.outputs[0], b.inputs['Normal'])
    return M.fin(b)


def rejilla(X, Y, Z, mat, nombre='terreno', marca=None):
    h, w = Z.shape
    i = np.arange(h * w).reshape(h, w)
    T = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    o = malla(nombre, np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1), T, mat=mat, ejes=False)
    if marca is not None:
        o.data.attributes.new('lava', 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(marca, np.float32).ravel())
    return o


class Obra:
    """Acumula sólidos sencillos (sillería, agujas, almenas) en una sola malla, y ventanas en otra."""

    def __init__(self, sem=1):
        self.V, self.T, self.n = [], [], 0
        self.W, self.F, self.m = [], [], 0
        self.al = np.random.default_rng(sem)

    def _mete(self, V, T):
        self.V.append(np.asarray(V, float)); self.T += [[a + self.n for a in t] for t in T]; self.n += len(V)

    def caja(self, c, t, giro=0., punta=1.):
        """c = centro de la base, t = (ancho, fondo, alto); punta estrecha la parte de arriba."""
        x, y, z = t[0] / 2, t[1] / 2, t[2]
        V = np.array([[-x, -y, 0], [x, -y, 0], [x, y, 0], [-x, y, 0], [-x * punta, -y * punta, z], [x * punta, -y * punta, z], [x * punta, y * punta, z], [-x * punta, y * punta, z]])
        a = math.radians(giro); R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        self._mete(V @ R.T + np.array(c), [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7], [3, 2, 1, 0]])

    def torno(self, c, perfil, lados=8, giro=0.):
        """Cuerpo de revolución facetado: perfil = [(radio, altura)…]."""
        a = np.linspace(0, 2 * np.pi, lados, endpoint=False) + math.radians(giro)
        V = np.concatenate([np.stack([np.cos(a) * r, np.sin(a) * r, np.full(lados, h)], 1) for r, h in perfil]) + np.array(c)
        T = []
        for k in range(len(perfil) - 1):
            T += [[k * lados + i, k * lados + (i + 1) % lados, (k + 1) * lados + (i + 1) % lados, (k + 1) * lados + i] for i in range(lados)]
        T.append([(len(perfil) - 1) * lados + i for i in range(lados)])
        self._mete(V, T)

    def ventana(self, p, n, w, h):
        """Hueco encendido en una pared de normal horizontal n."""
        n = np.array([n[0], n[1], 0.]) / math.hypot(n[0], n[1]); u = np.array([-n[1], n[0], 0])
        p = np.array(p) + n * .03 * w
        z = np.array([0, 0, 1.])
        self.W += [p - u * w / 2, p + u * w / 2, p + u * w / 2 + z * h * .7, p + z * h, p - u * w / 2 + z * h * .7]
        self.F.append([self.m + k for k in range(5)]); self.m += 5

    def torre(self, c, r, h, aguja=0., lados=8, ventanas=3, pinaculos=True, mira=(0, -1), rota=0.):
        al = self.al
        g = al.random() * 360 / lados
        self.torno(c, [(r * 1.22, 0), (r * 1.05, h * .12), (r, h * .16), (r * .95, h * .80), (r * 1.02, h * .84), (r * 1.20, h * .90), (r * 1.20, h * .955), (r * 1.08, h * .96)], lados, g)
        z = c[2] + h * .955
        if rota:  # torre quebrada: dientes desiguales
            for k in range(lados * 2):
                a = 2 * np.pi * k / (lados * 2)
                self.caja((c[0] + math.cos(a) * r * 1.0, c[1] + math.sin(a) * r * 1.0, z - h * .02), (r * .42, r * .42, h * rota * al.random() ** 1.5 * (1 + math.cos(a + g))), math.degrees(a), .7)
        else:
            for k in range(lados * 2):
                a = 2 * np.pi * (k + .5) / (lados * 2)
                self.caja((c[0] + math.cos(a) * r * 1.1, c[1] + math.sin(a) * r * 1.1, z), (r * .2, r * .2, h * .05), math.degrees(a))
            if aguja:
                self.torno((c[0], c[1], z), [(r * 1.0, 0), (r * .98, aguja * .05), (r * .62, aguja * .30), (r * .30, aguja * .62), (r * .03, aguja)], lados, g)
                if pinaculos:
                    for k in range(4):
                        a = 2 * np.pi * (k + .5) / 4 + .3
                        self.torno((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, z), [(r * .16, 0), (r * .16, aguja * .12), (r * .01, aguja * .34)], 5)
        for k in range(ventanas):
            a = math.atan2(mira[1], mira[0]) + (al.random() - .5) * 2.2
            self.ventana((c[0] + math.cos(a) * r * 1.0, c[1] + math.sin(a) * r * 1.0, c[2] + h * (.24 + .5 * (k + al.random() * .5) / max(1, ventanas))), (math.cos(a), math.sin(a)), r * .20, h * .055)

    def muro(self, a, b, z, h, g):
        a, b = np.array(a, float), np.array(b, float)
        d = b - a; L = math.hypot(*d); gi = math.degrees(math.atan2(d[1], d[0])); m = (a + b) / 2
        self.caja((m[0], m[1], z), (L, g, h), gi)
        n = max(2, int(L / (g * .8)))
        for k in range(n):
            p = a + d * (k + .5) / n
            self.caja((p[0], p[1], z + h), (L / n * .55, g, h * .12), gi)

    def puente(self, a, b, z, hondo, ancho, ojos=5):
        """Puente de arcos entre dos puntos; los pilares bajan `hondo`."""
        a, b = np.array(a, float), np.array(b, float)
        d = b - a; L = math.hypot(*d); gi = math.degrees(math.atan2(d[1], d[0])); u = d / L
        self.caja((*((a + b) / 2), z), (L, ancho, L * .012), gi)
        w = L / ojos
        for k in range(ojos + 1):
            p = a + u * w * k
            self.caja((p[0], p[1], z - hondo), (w * .16, ancho * 1.05, hondo), gi)
        for k in range(ojos):
            for q in range(9):  # dovelas del arco
                t0 = (q + .5) / 9
                p = a + u * (w * (k + .08) + w * .84 * t0)
                y = 1 - math.sqrt(max(0, 1 - (2 * t0 - 1) ** 2))
                self.caja((p[0], p[1], z - w * (.06 + .42 * y)), (w * .84 / 9 * 1.02, ancho, w * (.06 + .42 * y)), gi)
        for s in (-1, 1):
            o = np.array([-u[1], u[0]]) * s * ancho * .48
            self.caja((*((a + b) / 2 + o), z), (L, ancho * .06, L * .022), gi)

    def agranda(self, c, k, ancho=None):
        """Escala todo lo construido alrededor de un punto."""
        c, e = np.array(c, float), np.array([ancho or k, ancho or k, k])
        self.V = [(v - c) * e + c for v in self.V]; self.W = [(np.array(p) - c) * e + c for p in self.W]

    def levanta(self, mat, mat_ventana=None):
        import bpy
        V = np.concatenate(self.V)
        me = bpy.data.meshes.new('obra'); me.from_pydata(V.tolist(), [], self.T); me.update()
        o = bpy.data.objects.new('obra', me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat)
        if self.F and mat_ventana is not None:
            mv = bpy.data.meshes.new('ventanas'); mv.from_pydata([list(map(float, p)) for p in self.W], [], self.F); mv.update()
            w = bpy.data.objects.new('ventanas', mv); bpy.context.scene.collection.objects.link(w); mv.materials.append(mat_ventana)
            w.parent = o
        return o


def distancia(s, ruta):
    """Distancia a la cámara por píxel (inf donde no hay nada)."""
    import bpy
    M = Mat('dist')
    c = M.n('CameraData'); m = M.n('Math', operation='MULTIPLY'); m.inputs[1].default_value = .001
    e = M.n('Emission'); M.une(c.outputs['View Distance'], m.inputs[0]); M.une(m.outputs[0], e.inputs['Strength'])
    mt = M.fin(e)
    vl = s.view_layers[0]
    vl.material_override = mt
    n, d = s.cycles.samples, s.cycles.use_denoising
    s.cycles.samples, s.cycles.use_denoising = 8, False
    a = pinta(s, ruta)
    vl.material_override = None
    s.cycles.samples, s.cycles.use_denoising = n, d
    return np.where(a[..., 3] > .02, a[..., 0] / np.maximum(a[..., 3], .02) * 1000, np.inf)


# ───────────────────────── retoque ─────────────────────────
def borra(a, s):
    from scipy.ndimage import gaussian_filter
    return gaussian_filter(a, (s, s, 0) if a.ndim == 3 else s)


def rayos(a, cx, cy, largo=.5, pasos=48, cae=.96):
    """Desenfoque radial desde un punto (rayos de luz entre las nubes y las siluetas)."""
    from scipy.ndimage import map_coordinates
    h, w = a.shape[:2]
    e = 4
    b = a[::e, ::e]
    hh, ww = b.shape[:2]
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    px, py = cx * ww, cy * hh
    s, t, g = np.zeros_like(b), 0., 1.
    for k in range(pasos):
        f = 1 - largo * k / pasos
        for c in range(b.shape[2]):
            s[..., c] += g * map_coordinates(b[..., c], [py + (yy - py) * f, px + (xx - px) * f], order=1, mode='nearest')
        t += g; g *= cae
    from PIL import Image
    return np.stack([np.asarray(Image.fromarray((s[..., c] / t).astype(np.float32)).resize((w, h), Image.BICUBIC)) for c in range(b.shape[2])], -1)


def resplandor(a, umbral=1., fuerza=.6, radios=(4, 12, 36, 90)):
    b = np.clip(a - umbral, 0, 6)
    k = a.shape[1] / 2048
    return a + sum(borra(b, r * k) for r in radios) / len(radios) * fuerza


def kuwahara(a, r=4, q=8., mez=1.):
    """Filtro de Kuwahara suave: aspecto de pincelada conservando los bordes."""
    from scipy.ndimage import uniform_filter
    n = r + 1
    o, a = a, np.pad(a, ((r, r), (r, r), (0, 0)), 'edge')
    lu = a @ np.array([.3, .59, .11], np.float32)
    num, den = np.zeros_like(a), np.zeros(a.shape[:2], np.float32)
    m = np.stack([uniform_filter(a[..., c], n, mode='nearest') for c in range(3)], -1)
    ml, m2 = uniform_filter(lu, n, mode='nearest'), uniform_filter(lu * lu, n, mode='nearest')
    sd = np.sqrt(np.maximum(0, m2 - ml * ml))
    d = r / 2
    for dy, dx in ((-d, -d), (-d, d), (d, -d), (d, d), (0, -d), (0, d), (-d, 0), (d, 0)):
        iy, ix = int(round(dy)), int(round(dx))
        s = np.roll(sd, (-iy, -ix), (0, 1))
        w = 1 / (1e-4 + s) ** q
        num += np.roll(m, (-iy, -ix), (0, 1)) * w[..., None]; den += w
    return o * (1 - mez) + (num / den[..., None])[r:-r, r:-r] * mez


def pavesas(h, w, n, sem, color, fuerza=3., zona=(0, 0, 1, 1), tam=(.6, 2.4), sube=.4):
    """Chispas encendidas con estela corta; devuelve capa aditiva."""
    al = np.random.default_rng(sem)
    a = np.zeros((h, w, 3), np.float32)
    k = w / 2048
    for _ in range(n):
        x = (zona[0] + (zona[2] - zona[0]) * al.random()) * w
        y = (zona[1] + (zona[3] - zona[1]) * al.random()) * h
        r = (tam[0] + (tam[1] - tam[0]) * al.random() ** 3) * k
        ang = -np.pi / 2 + (al.random() - .5) * 2.0
        L = r * (1 + 5 * al.random() * sube)
        R = int(L + r * 3) + 2
        y0, y1, x0, x1 = int(max(0, y - R)), int(min(h, y + R)), int(max(0, x - R)), int(min(w, x + R))
        if y1 <= y0 or x1 <= x0:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        u = (xx - x) * math.cos(ang) + (yy - y) * math.sin(ang); v = -(xx - x) * math.sin(ang) + (yy - y) * math.cos(ang)
        d = np.hypot(np.maximum(np.abs(u) - L * .5, 0), v)
        a[y0:y1, x0:x1] += (np.exp(-(d / r) ** 2) * fuerza * (.3 + .7 * al.random()))[..., None] * color
    return a


def sobre(f, g):
    """g (premultiplicada, con alfa) encima de f."""
    return g[..., :3] + f * (1 - g[..., 3:4])


def guarda(a, ruta, q=93):
    from PIL import Image
    Image.fromarray((np.clip(srgb(a), 0, 1) * 255 + .5).astype(np.uint8)).save(ruta, quality=q, subsampling=0)


def pelicula(x, blanco=5.):
    """Curva filmica suave."""
    return x * (1 + x / blanco ** 2) / (1 + x * .85)
