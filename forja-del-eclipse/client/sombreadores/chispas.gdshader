shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled;
// Partículas sin coste de CPU: cada cuadro calcula su trayectoria a partir de su semilla y del reloj.
// Malla: VERTEX.xy esquina (−1..1) · UV2 semilla · UV coordenadas del cuadro.
#include "comun.gdshaderinc"
global uniform float reloj;
instance uniform vec4 color : source_color = vec4(1.0);
instance uniform vec4 color_b : source_color = vec4(1.0, 0.4, 0.1, 0.0);   // color final · alfa: opacidad (0 suma luz)
instance uniform vec4 marcha = vec4(0.0, 0.8, 0.0, 0.0);   // inicio · vida · modo · semilla (negativa: bucle)
instance uniform vec4 fisica = vec4(4.0, 6.0, 0.12, 0.5);  // velocidad · gravedad · tamaño · radio de salida
instance uniform vec4 extra = vec4(0.0, 1.0, 0.0, 0.0);    // dibujo · apertura (0–1) · alargado · proporción visible
// modos: 0 estallido · 1 ascenso · 2 converge · 3 lluvia · 4 cono hacia +X · 5 remolino · 6 anillo que se abre
// dibujos: 0 punto suave · 1 chispa · 2 esquirla · 3 humo · 4 destello · 5 hoja/pluma

varying float edad;
varying float az;
varying float ang;

void vertex() {
	int m = int(marcha.z + 0.5);
	vec4 s = vec4(UV2, fract(UV2.x * 37.13 + UV2.y * 11.7), fract(UV2.x * 91.7 + UV2.y * 53.1));
	s = fract(s + abs(marcha.w) * vec4(0.731, 0.219, 0.413, 0.877));
	bool bucle = marcha.w < 0.0;
	float vida = marcha.y * (0.65 + 0.35 * s.z);
	float t0 = reloj - marcha.x;
	float t = bucle ? fract(t0 / vida + s.w) * vida : t0 - s.w * marcha.y * 0.10;
	edad = clamp(t / vida, 0.0, 1.0);
	float v = fisica.x * (0.45 + 0.55 * s.y);
	float g = fisica.y;
	float a = s.x * TAU;
	float freno = (1.0 - exp(-2.4 * t)) / 2.4;
	vec3 q;
	vec3 w;
	if (m == 0) {
		float e = mix(0.15, 1.0, s.z) * extra.y * PI * 0.5;
		vec3 dirp = vec3(cos(a) * sin(e), cos(e), sin(a) * sin(e));
		q = dirp * (fisica.w * s.w + v * freno) - vec3(0.0, 0.5 * g * t * t, 0.0);
		w = dirp * v * exp(-2.4 * t) - vec3(0.0, g * t, 0.0);
		q.y = max(q.y, 0.03);
	} else if (m == 1) {
		float r = sqrt(s.y) * fisica.w;
		q = vec3(cos(a) * r, v * t + 0.5 * g * t * t, sin(a) * r);
		q.xz += vec2(sin(t * 3.0 + s.z * 9.0), cos(t * 2.6 + s.w * 9.0)) * 0.10;
		w = vec3(0.0, 1.0, 0.0);
	} else if (m == 2) {
		float r = fisica.w * (0.7 + 0.3 * s.y) * (1.0 - edad * edad);
		float e = (s.z - 0.35) * PI * 0.8;
		vec3 dirp = vec3(cos(a + edad * 1.6) * cos(e), sin(e), sin(a + edad * 1.6) * cos(e));
		q = dirp * r;
		w = -dirp;
	} else if (m == 3) {
		float r = sqrt(s.y) * fisica.w;
		float h = 7.0;
		q = vec3(cos(a) * r - h * 0.12 * (1.0 - edad), h * (1.0 - edad), sin(a) * r);
		w = vec3(0.12, -1.0, 0.0);
	} else if (m == 4) {
		float b = (s.x - 0.5) * extra.y * PI;
		float e = (s.z - 0.4) * 0.5 * extra.y;
		vec3 dirp = normalize(vec3(cos(b), e, sin(b)));
		q = dirp * (fisica.w * s.w * 0.3 + v * t) + vec3(0.0, 0.5 * g * t * t, 0.0);
		q.y = max(q.y, -0.9);
		w = dirp;
	} else if (m == 5) {
		float r = fisica.w * (0.55 + 0.45 * s.y);
		float b = a + t * v / max(fisica.w, 0.1);
		q = vec3(cos(b) * r, s.z * g + t * 0.4, sin(b) * r);
		w = vec3(-sin(b), 0.1, cos(b));
	} else {
		float r = fisica.w + v * freno * 1.4;
		q = vec3(cos(a) * r, 0.1 + 0.5 * s.z * extra.y + 0.5 * g * t * t, sin(a) * r);
		w = vec3(cos(a), 0.0, sin(a));
	}
	float tam = fisica.z * (0.6 + 0.8 * s.y);
	int dib = int(extra.x + 0.5);
	if (dib == 3) {
		tam *= 0.6 + 1.5 * edad;
	} else {
		tam *= smoothstep(0.0, 0.10, edad) * smoothstep(1.0, 0.45, edad);
	}
	if (extra.w > 0.0 && s.w > extra.w) {
		tam = 0.0;
	}
	if (!bucle && (t < 0.0 || t0 > marcha.y * 1.1)) {
		tam = 0.0;
	}
	az = s.z;
	ang = s.w * TAU + (dib == 5 || dib == 2 ? t * (s.x - 0.5) * 12.0 : (s.x - 0.5) * t);
	vec3 pw = (MODEL_MATRIX * vec4(q, 1.0)).xyz;
	vec3 esq;
	if (extra.z > 0.0) {   // alargada en la dirección del movimiento
		vec3 dw = normalize(mat3(MODEL_MATRIX) * w + vec3(1e-4));
		vec3 lado = normalize(cross(dw, CAMERA_POSITION_WORLD - pw));
		esq = lado * VERTEX.x * tam + dw * VERTEX.y * tam * (1.0 + extra.z);
		ang = 0.0;
	} else {
		esq = (INV_VIEW_MATRIX[0].xyz * VERTEX.x + INV_VIEW_MATRIX[1].xyz * VERTEX.y) * tam;
	}
	VERTEX = (inverse(MODEL_MATRIX) * vec4(pw + esq, 1.0)).xyz;
}

void fragment() {
	int dib = int(extra.x + 0.5);
	vec2 u = UV * 2.0 - 1.0;
	float cs = cos(ang), sn = sin(ang);
	u = vec2(u.x * cs - u.y * sn, u.x * sn + u.y * cs);
	float l = length(u);
	float k;
	float centro = 0.0;
	if (dib == 0) {
		k = smoothstep(1.0, 0.0, l);
		k *= k;
		centro = smoothstep(0.45, 0.0, l);
	} else if (dib == 1) {
		k = smoothstep(1.0, 0.0, abs(u.x)) * smoothstep(1.0, 0.2, abs(u.y));
		k *= k;
		centro = k * 0.8;
	} else if (dib == 2) {
		float d = abs(u.x) * 1.9 + abs(u.y);
		k = smoothstep(1.0, 0.9, d) * (0.65 + 0.35 * step(0.0, u.x));
	} else if (dib == 3) {
		float n = ruido(u * 2.0 + az * 20.0) * 0.6 + ruido(u * 4.3 - az * 9.0) * 0.4;
		k = smoothstep(1.0, 0.25, l + (n - 0.5) * 0.7) * (1.0 - edad) * smoothstep(0.0, 0.15, edad) * 0.6;
	} else if (dib == 4) {
		k = max(smoothstep(0.10, 0.0, abs(u.x)) * smoothstep(1.0, 0.0, abs(u.y)), smoothstep(0.10, 0.0, abs(u.y)) * smoothstep(1.0, 0.0, abs(u.x))) + smoothstep(0.35, 0.0, l);
		centro = smoothstep(0.3, 0.0, l);
	} else {
		k = smoothstep(0.38, 0.30, abs(u.x) + u.y * u.y * 0.3) * smoothstep(1.0, 0.95, abs(u.y));
	}
	vec3 c = mix(color.rgb, color_b.rgb, smoothstep(0.15, 0.9, edad));
	c = mix(c, vec3(1.0), centro * 0.30 * (1.0 - color_b.a));
	k = clamp(k * color.a, 0.0, 1.0);
	ALBEDO = c * k * mix(mix(1.55, 1.05, claridad), 1.0, color_b.a);
	// Incluso lo que da luz tapa un poco: así, muchas chispas juntas acaban en su color y no en una mancha blanca.
	ALPHA = k * max(color_b.a, mix(0.42, 0.75, claridad));
	FOG = vec4(0.0);
}
