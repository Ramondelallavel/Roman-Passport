// Luz ambiente de la escena (fijada por el mundo), luz fija del mapa y utilidades compartidas.
global uniform vec4 amb_cielo : source_color;
global uniform vec4 amb_suelo : source_color;
global uniform vec4 sol_color : source_color;
global uniform sampler2D mapa_luz : filter_linear, repeat_disable;   // rgb lámparas · a sombra fija
global uniform vec2 mapa_dim;
global uniform vec3 heroe;              // posición del jugador: aclara lo que lo tapa y lleva una luz tenue
global uniform float candil;            // fuerza de esa luz tenue: ayuda en las cuevas y sobra a pleno día
global uniform vec4 foco_a;             // luces de efectos: xyz posición · w radio
global uniform vec4 foco_a_color : source_color;
global uniform vec4 foco_b;
global uniform vec4 foco_b_color : source_color;
global uniform float claridad;          // 0 suelo oscuro · 1 nieve: sobre lo claro los efectos cubren en vez de sumar luz

float azar(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

float ruido(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(azar(i), azar(i + vec2(1.0, 0.0)), f.x), mix(azar(i + vec2(0.0, 1.0)), azar(i + vec2(1.0, 1.0)), f.x), f.y);
}

vec3 ambiente(vec3 n) {
	return mix(amb_suelo.rgb, amb_cielo.rgb, n.y * 0.5 + 0.5);
}

float _haz(vec3 p, vec4 f) {
	float d = length(p - f.xyz) / max(f.w, 0.001);
	float k = max(0.0, 1.0 - d * d);
	return k * k;
}

// Lámparas del mapa + focos de efectos + candil del jugador. En w, la sombra fija.
vec4 lamparas(vec3 p) {
	vec4 l = texture(mapa_luz, p.xz / mapa_dim);
	l.rgb *= 1.7;
	l.rgb += (foco_a_color.rgb * foco_a_color.a * _haz(p, foco_a) + foco_b_color.rgb * foco_b_color.a * _haz(p, foco_b)) * (4.0 - 2.8 * claridad);
	l.rgb /= 1.0 + max(0.0, max(l.r, max(l.g, l.b)) - 0.9) * 0.75;   // varias luces juntas no queman la imagen
	float d = length(p.xz - heroe.xz) / 7.0;
	l.rgb += vec3(1.0, 0.86, 0.66) * candil * max(0.0, 1.0 - d * d);
	return l;
}

// Trama de 4×4 para abrir huecos en lo que tapa al jugador.
float trama(vec2 f) {
	vec2 q = floor(mod(f, 4.0));
	float a = mod(q.x, 2.0) * 2.0 + mod(q.y, 2.0) * 3.0;
	a = mod(q.x, 2.0) == mod(q.y, 2.0) ? mod(q.x, 2.0) * 1.0 : 2.0 + mod(q.y, 2.0);
	vec2 h = floor(q * 0.5);
	float b = h.x == h.y ? h.x : 2.0 + h.y;
	return (a * 4.0 + b + 0.5) / 16.0;
}

// 1 = visible; baja hacia 0 en el cilindro entre la cámara y el jugador.
float despeja(vec3 p, vec3 cam, mat4 proy) {
	if (proy[3][3] > 0.5) {
		return 1.0;   // pasada de sombras
	}
	vec3 h = heroe + vec3(0.0, 0.9, 0.0);
	vec3 v = h - cam;
	float L = length(v);
	v /= L;
	float t = dot(p - cam, v);
	if (t > L - 0.9) {
		return 1.0;
	}
	float d = length(p - cam - v * t);
	return smoothstep(0.9, 2.3, d + smoothstep(L - 2.4, L - 0.9, t) * 1.5);
}

// Para la copa entera de un árbol: 0 = el jugador queda detrás, 1 = no estorba. «base»: pie del tronco.
float copa(vec3 base, vec3 cam, mat4 proy) {
	if (proy[3][3] > 0.5) {
		return 1.0;
	}
	vec2 c = normalize(cam.xz - heroe.xz);
	vec2 q = base.xz - heroe.xz;
	return smoothstep(2.6, 4.6, length(q - c * clamp(dot(q, c), 0.8, 6.5)));
}

// Reflejo de un cielo: horizonte claro, franja cálida del sol y suelo oscuro.
vec3 reflejo_de(vec3 r, float rug, vec3 cie, vec3 sue, vec3 so) {
	float f = mix(9.0, 2.0, rug);
	float cielo = 1.0 / (1.0 + exp(-r.y * f));
	float sol = pow(clamp(dot(r, normalize(vec3(-0.55, 0.78, -0.25))), 0.0, 1.0), mix(28.0, 3.0, rug));
	float banda = exp(-pow((r.y - 0.25) * mix(4.5, 1.6, rug), 2.0));
	return sue * (1.0 - cielo) * 0.8 + cie * (cielo * 0.9 + banda * 1.1) + so * sol * mix(0.9, 0.35, rug);
}

vec3 reflejo(vec3 r, float rug) {
	return reflejo_de(r, rug, amb_cielo.rgb, amb_suelo.rgb, sol_color.rgb);
}
