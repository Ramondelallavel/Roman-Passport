shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
// Cielo del campamento: degradado, estrellas, nubes, eclipse con corona y siluetas de montes y castillo.
global uniform float reloj;
uniform vec3 alto_c : source_color = vec3(0.08, 0.10, 0.18);
uniform vec3 medio_c : source_color = vec3(0.45, 0.30, 0.22);
uniform vec3 bajo_c : source_color = vec3(0.23, 0.29, 0.28);    // igual que la niebla
uniform vec3 corona : source_color = vec3(1.0, 0.62, 0.26);
uniform float noche = 0.6;
uniform vec2 astro = vec2(0.10, 0.115);                        // azimut y elevación, en radianes
uniform float radio = 0.050;
uniform int capas = 3;
varying vec3 dir;

float azar(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float ruido(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(azar(i), azar(i + vec2(1.0, 0.0)), f.x), mix(azar(i + vec2(0.0, 1.0)), azar(i + vec2(1.0, 1.0)), f.x), f.y);
}

float fbm(vec2 p) {
	return ruido(p) * 0.55 + ruido(p * 2.07 + 7.1) * 0.29 + ruido(p * 4.31 + 3.7) * 0.16;
}

void vertex() {
	dir = VERTEX;
}

// Castillo: torres con tejado, dentro de la segunda fila de montes.
float torre(vec2 p, float c, float w, float h) {
	float x = abs(p.x - c);
	float cuerpo = step(x, w) * step(p.y, h);
	float vuelo = step(x, w * 1.35) * step(h - 0.004, p.y) * step(p.y, h + 0.003);
	float tejado = step(p.y, h + w * 3.0 * (1.0 - x / (w * 1.25))) * step(h, p.y) * step(x, w * 1.25);
	return max(cuerpo, max(vuelo, tejado));
}

void fragment() {
	vec3 d = normalize(dir);
	float az = atan(dot(d, vec3(0.70711, 0.0, -0.70711)), dot(d, vec3(-0.70711, 0.0, -0.70711)));
	float el = asin(clamp(d.y, -1.0, 1.0));
	vec2 p = vec2(az, el);
	float a = length(p - astro);
	float cerca = exp(-a * 5.5);
	vec3 c = mix(bajo_c, medio_c, smoothstep(0.0, 0.10, el));
	c = mix(c, alto_c, smoothstep(0.05, 0.36, el));
	c += corona * cerca * 0.42;
	// estrellas
	vec2 q = p * 62.0;
	vec2 ce = floor(q);
	float s = azar(ce);
	vec2 o = fract(q) - 0.5 - (vec2(azar(ce + 3.1), azar(ce + 7.7)) - 0.5) * 0.7;
	c += vec3(0.85, 0.9, 1.0) * noche * step(0.86, s) * smoothstep(0.10, 0.0, length(o)) * (0.55 + 0.45 * sin(reloj * (1.0 + 2.0 * s) + s * 90.0)) * smoothstep(0.03, 0.14, el) * smoothstep(radio, radio * 2.2, a);
	// eclipse
	float g = atan(p.y - astro.y, p.x - astro.x);
	float rayo = 0.55 * ruido(vec2(g * 3.2 + 9.0, reloj * 0.10)) + 0.45 * ruido(vec2(g * 8.5 - 4.0, reloj * 0.17));
	float f = max(0.0, a - radio) / radio;
	float halo = exp(-f * (2.1 + 2.6 * rayo)) * (0.55 + 0.75 * rayo);
	float aro = smoothstep(0.10, 0.0, f) * 1.4;
	c += corona * halo * 1.25 * step(radio, a) + mix(corona, vec3(1.0), 0.65) * aro * step(radio, a);
	float negro = smoothstep(radio * 1.012, radio * 0.985, a);
	float borde = smoothstep(radio * 0.80, radio, a);
	c = mix(c, vec3(0.012, 0.010, 0.02) + corona * borde * borde * 0.20, negro);
	// nubes
	float nb = fbm(vec2(az * 5.0 + reloj * 0.006, el * 24.0 - az * 1.5));
	float nu = smoothstep(0.50, 0.78, nb) * smoothstep(0.30, 0.10, el) * smoothstep(0.0, 0.04, el);
	c = mix(c, mix(medio_c * 0.55, corona, cerca * 0.75), nu * 0.55);
	// siluetas
	for (int i = 0; i < capas; i++) {
		float k = float(i) / 2.0;
		float h = mix(0.080, 0.020, k) + (fbm(vec2(az * mix(5.0, 11.0, k) + float(i) * 17.3, float(i) * 3.0)) - 0.5) * mix(0.095, 0.050, k);
		float m = smoothstep(h + 0.0022, h - 0.0022, el);
		vec3 mc = mix(mix(medio_c, bajo_c, 0.55) * 0.62 + corona * cerca * 0.10, bajo_c * 0.50, k);
		if (i == 1) {
			vec2 t = vec2(az, el - h);
			float ca = max(max(torre(t, -0.235, 0.0085, 0.070), torre(t, -0.262, 0.0065, 0.050)), max(torre(t, -0.206, 0.0070, 0.055), torre(t, -0.180, 0.0055, 0.038)));
			ca = max(ca, max(torre(t, -0.290, 0.0060, 0.034), step(abs(az + 0.234), 0.052) * step(t.y, 0.022 + 0.003 * step(0.5, fract(az * 210.0)))));
			ca *= step(0.0, t.y);
			c = mix(c, mc * 0.72, ca);
			vec2 v = vec2(az * 260.0, el * 300.0);
			float luz = step(0.90, azar(floor(v) + 11.0)) * step(abs(fract(v.x) - 0.5), 0.22) * step(abs(fract(v.y) - 0.5), 0.30);
			c += vec3(1.0, 0.62, 0.22) * luz * ca * 0.9;
		}
		c = mix(c, mc, m);
	}
	// la bruma se come el horizonte, para casar con el borde del terreno
	c = mix(c, bajo_c, smoothstep(0.034, -0.004, el));
	ALBEDO = c;
}
