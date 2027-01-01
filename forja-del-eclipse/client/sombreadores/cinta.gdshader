shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Cinta orientada a la cámara a lo largo del eje X: rayos continuos, proyectiles, relámpagos, hilos y columnas de luz.
#include "comun.gdshaderinc"
global uniform float reloj;
instance uniform vec4 color : source_color = vec4(1.0);
instance uniform vec4 talla = vec4(5.0, 0.6, 0.0, 0.0);   // longitud · anchura · modo · semilla
instance uniform vec4 marcha = vec4(0.0, 0.0, 0.0, 0.0);  // inicio · duración (0 = permanente) · — · —
// modos: 0 rayo · 1 proyectil · 2 relámpago · 3 columna de luz · 4 hilo · 5 estela

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	vec3 ex = normalize(MODEL_MATRIX[0].xyz);
	float x = UV.x * talla.x;
	int m = int(talla.z + 0.5);
	if (m == 1) {
		x -= talla.x * 0.78;
	}
	vec3 q = o + ex * x;
	vec3 lado = normalize(cross(ex, CAMERA_POSITION_WORLD - q));
	float w = (UV.y - 0.5) * talla.y;
	if (m == 2) {
		float k = floor(UV.x * 14.0 + 0.5);
		float s = floor(reloj * 24.0) + talla.w;
		float z = (azar(vec2(k, s)) - 0.5) * talla.x * 0.13 * step(0.5, k) * step(k, 13.5);
		float y = (azar(vec2(k + 31.0, s)) - 0.5) * talla.x * 0.09 * step(0.5, k) * step(k, 13.5);
		q += lado * z + vec3(0.0, y, 0.0);
	} else if (m == 4) {
		q.y -= sin(UV.x * PI) * 0.12 * min(talla.x, 6.0) * 0.4;
	}
	VERTEX = (inverse(MODEL_MATRIX) * vec4(q + lado * w, 1.0)).xyz;
}

void fragment() {
	int m = int(talla.z + 0.5);
	float t = marcha.y > 0.0 ? clamp((reloj - marcha.x) / marcha.y, 0.0, 1.0) : 0.0;
	float v = abs(UV.y - 0.5) * 2.0;
	float k = 0.0;
	float nucleo = 0.0;
	float vida = 1.0;
	if (m == 0) {
		float n = ruido(vec2(UV.x * talla.x * 1.4 - reloj * 9.0, UV.y * 3.0 + talla.w));
		float n2 = ruido(vec2(UV.x * talla.x * 3.1 - reloj * 15.0, UV.y * 7.0 - talla.w));
		nucleo = smoothstep(0.30 + 0.12 * n2, 0.0, v);
		k = nucleo * 0.50 + smoothstep(1.0, 0.20, v + (n2 - 0.5) * 0.25) * (0.16 + 0.55 * n);
		k *= smoothstep(0.0, 0.03, UV.x) * smoothstep(1.0, 0.93, UV.x);
		vida = marcha.y > 0.0 ? smoothstep(0.0, 0.08, t) * smoothstep(1.0, 0.90, t) : 1.0;
	} else if (m == 1) {
		float cab = smoothstep(0.0, 0.78, UV.x);
		float punta = 1.0 - smoothstep(0.78, 1.0, UV.x);
		float ancho = mix(0.12, 1.0, pow(cab, 2.2)) * sqrt(max(punta, 0.0));
		float q = v / max(ancho, 0.02);
		nucleo = smoothstep(0.55, 0.0, q) * smoothstep(0.35, 0.85, UV.x);
		k = smoothstep(1.0, 0.0, q) * (0.25 + 0.75 * cab) + nucleo;
	} else if (m == 2) {
		nucleo = smoothstep(0.35, 0.0, v);
		k = nucleo * 1.6 + smoothstep(1.0, 0.1, v) * 0.55;
		vida = marcha.y > 0.0 ? 1.0 - smoothstep(0.35, 1.0, t) : 1.0;
	} else if (m == 3) {
		float n = ruido(vec2(UV.y * 5.0 + talla.w, UV.x * 2.0 - reloj * 1.2));
		nucleo = smoothstep(0.35, 0.0, v);
		k = (smoothstep(1.0, 0.0, v) * (0.30 + 0.40 * n) + nucleo * 0.35) * smoothstep(1.0, 0.15, UV.x);
		vida = marcha.y > 0.0 ? smoothstep(0.0, 0.10, t) * smoothstep(1.0, 0.55, t) : 1.0;
	} else if (m == 4) {
		float n = 0.5 + 0.5 * sin(UV.x * talla.x * 5.0 - reloj * 10.0);
		nucleo = smoothstep(0.4, 0.0, v);
		k = smoothstep(1.0, 0.2, v) * 0.5 + nucleo * (0.5 + 0.8 * n);
	} else {
		k = smoothstep(1.0, 0.0, v) * pow(UV.x, 1.5);
		vida = 1.0 - t;
	}
	k *= vida * color.a;
	ALBEDO = mix(color.rgb, vec3(1.0), nucleo * 0.6) * k * mix(1.4, 0.95, claridad);
	ALPHA = clamp(k, 0.0, 1.0) * 0.75 * claridad;
}
