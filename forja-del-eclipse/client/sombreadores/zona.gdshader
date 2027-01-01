shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled;
// Marcas de suelo: avisos de ataque, zonas duraderas, ondas de impacto y refugios.
#include "comun.gdshaderinc"
global uniform float reloj;

instance uniform vec4 color : source_color = vec4(1.0, 0.3, 0.2, 1.0);
instance uniform vec4 forma = vec4(0.0, 3.0, 0.0, 0.8);   // figura (0 círculo · 1 arco · 2 línea · 3 anillo) · radio o media longitud · radio interior o media anchura · medio ángulo
instance uniform vec4 marcha = vec4(0.0, 1.0, 0.0, 0.0);  // inicio · duración · modo · semilla
// modos: 0 aviso · 1 zona duradera · 2 onda de impacto · 3 refugio · 4 mancha en el suelo · 5 retícula de apuntado

varying vec2 p;
varying vec3 mundo;

void vertex() {
	p = VERTEX.xz * vec2(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[2].xyz));
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	int f = int(forma.x + 0.5);
	int m = int(marcha.z + 0.5);
	float R = forma.y;
	float l = length(p);
	float d;       // distancia al borde (negativa dentro)
	float av;      // avance 0–1 desde el origen de la figura
	if (f == 0) {
		d = l - R;
		av = l / R;
	} else if (f == 1) {
		float a = abs(atan(p.y, p.x)) - forma.w;
		d = max(l - R, a * max(l, 0.3));
		av = l / R;
	} else if (f == 2) {
		d = max(abs(p.x) - R, abs(p.y) - forma.z);
		av = (p.x + R) / (2.0 * R);
	} else {
		d = max(l - R, forma.z - l);
		av = (l - forma.z) / max(R - forma.z, 0.01);
	}
	float t = clamp((reloj - marcha.x) / max(marcha.y, 0.01), 0.0, 1.0);
	float dentro = smoothstep(0.03, -0.03, d);
	vec3 c = color.rgb;
	float a = 0.0;
	float op = 0.0;   // 0 suma luz · 1 cubre
	if (m == 0) {
		float borde = smoothstep(0.17, 0.0, abs(d + 0.09)) ;
		float relleno = smoothstep(t + 0.012, t - 0.012, av);
		float frente = smoothstep(0.10, 0.0, abs(av - t)) * step(av, t + 0.02);
		float rayas = 0.5 + 0.5 * sin((p.x + p.y) * 5.0 - reloj * 5.0);
		a = dentro * (0.20 + 0.05 * rayas + relleno * 0.26 + frente * 0.35) + borde * 0.95;
		a *= smoothstep(0.0, 0.10, t + 0.02);
		float fin = smoothstep(0.86, 1.0, t);
		c = mix(c, vec3(1.0, 0.95, 0.85), fin * 0.34 + borde * 0.12);
		a *= 1.0 + fin * 0.4;
		op = 0.55 + 0.25 * fin;
	} else if (m == 1) {
		vec2 q = mundo.xz * 1.1 + marcha.w;
		float n = ruido(q + vec2(reloj * 0.35, -reloj * 0.22)) * 0.6 + ruido(q * 2.3 - vec2(reloj * 0.5, reloj * 0.3)) * 0.4;
		float borde = smoothstep(0.30, 0.0, abs(d + 0.15));
		float suave = smoothstep(0.0, -0.9, d);
		float amiga = step(color.a, 0.5);   // las del grupo se quedan en segundo plano; las enemigas llevan el borde rojo
		a = dentro * (0.16 + smoothstep(0.42, 0.80, n) * mix(0.44, 0.34, amiga)) * mix(0.55, 1.0, suave) + borde * (0.35 + 0.25 * n) * mix(1.25, 1.0, amiga);
		a *= smoothstep(0.0, 0.06, t) * smoothstep(1.0, 0.93, t);
		c *= mix(0.62, 0.75, amiga) + n * mix(0.60, 0.75, amiga);
		c = mix(c, vec3(1.0, 0.20, 0.10), borde * 0.75 * (1.0 - amiga));
		op = 0.45;
	} else if (m == 2) {
		float e = 1.0 - pow(1.0 - t, 3.0);
		float frente = f == 2 ? smoothstep(0.35, 0.0, abs(p.y) / max(forma.z, 0.01) - 0.55) : smoothstep(0.24, 0.0, abs(av - e * 0.98));
		float n = ruido(p * 2.2 + marcha.w) * 0.6 + 0.4;
		a = dentro * (frente * 0.90 + (1.0 - t) * 0.36 * n) * pow(1.0 - t, 1.3);
		float g = dot(c, vec3(0.3, 0.59, 0.11));
		c = max(vec3(0.0), mix(vec3(g), c, 1.35)) * (1.12 - 0.34 * g);   // los colores casi blancos se tiñen más y brillan menos
		c = mix(c, vec3(1.0), 0.16 * (1.0 - t));
		op = 0.55;
	} else if (m == 3) {
		float borde = smoothstep(0.14, 0.0, abs(d + 0.07));
		float on = smoothstep(0.25, 0.0, abs(fract(av * 1.5 - reloj * 0.6) - 0.5) - 0.1);
		a = dentro * (0.22 + 0.16 * on * (1.0 - av)) + borde * 0.9;
		a *= smoothstep(0.0, 0.08, t);
		op = 0.35;
	} else if (m == 4) {
		float n = ruido(p * 1.7 + marcha.w) * 0.55 + ruido(p * 4.1 - marcha.w) * 0.45;
		a = smoothstep(1.02, 0.25, av + (n - 0.5) * 0.9) * dentro * (1.0 - smoothstep(0.55, 1.0, t)) * color.a;
		c *= 0.6 + 0.5 * n;
		op = 1.0;
	} else {
		float borde = smoothstep(0.10, 0.0, abs(d + 0.05));
		a = dentro * (0.10 + 0.14 * (1.0 - av)) + borde * 0.75;
		op = 0.2;
	}
	a = clamp(a * color.a, 0.0, 1.0);
	if (m != 4) {
		op = mix(op, max(op, 0.80), claridad);
	}
	ALBEDO = c * a * (m == 4 ? 1.0 : mix(1.30, 0.98, claridad));
	ALPHA = a * op;
	FOG = vec4(0.0);
}
