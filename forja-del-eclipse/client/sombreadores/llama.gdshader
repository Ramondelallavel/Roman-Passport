shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Fuegos del escenario (una sola malla repetida). INSTANCE_CUSTOM.x = semilla.
#include "comun.gdshaderinc"
global uniform float reloj;
varying float sem;

void vertex() {
	sem = INSTANCE_CUSTOM.x;
	vec3 o = MODEL_MATRIX[3].xyz;
	float e = length(MODEL_MATRIX[1].xyz);
	vec3 der = INV_VIEW_MATRIX[0].xyz;
	vec3 arr = normalize(mix(vec3(0.0, 1.0, 0.0), INV_VIEW_MATRIX[1].xyz, 0.35));
	vec3 q = o + (der * (UV.x - 0.5) * 0.95 + arr * (1.0 - UV.y) * 1.25) * e;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(q, 1.0)).xyz;
}

void fragment() {
	float y = 1.0 - UV.y;
	float x = (UV.x - 0.5) * 2.0;
	float t = reloj * 1.7 + sem * 17.0;
	float n = ruido(vec2(x * 1.7 + sem * 9.0, y * 2.4 - t * 1.6)) * 0.6 + ruido(vec2(x * 3.9 - sem * 5.0, y * 4.6 - t * 2.7)) * 0.4;
	x += (n - 0.5) * 0.7 * y;
	float ancho = mix(0.62, 0.05, pow(y, 0.75)) * smoothstep(0.0, 0.12, y + 0.05);
	float k = smoothstep(ancho, ancho * 0.25, abs(x)) * smoothstep(1.0, 0.45, y + (n - 0.5) * 0.6);
	float cor = smoothstep(ancho * 0.6, 0.0, abs(x)) * smoothstep(0.55, 0.05, y);
	vec3 c = COLOR.rgb;
	vec3 r = mix(c * vec3(1.0, 0.55, 0.45), c * 1.25, k) + cor * mix(c, vec3(1.0, 0.95, 0.8), 0.6);
	float halo = pow(max(0.0, 1.0 - length(vec2(UV.x - 0.5, y - 0.28) * vec2(2.0, 1.5))), 2.0) * 0.22;
	ALBEDO = r * k * (0.75 + 0.35 * n) * 1.25 + c * halo;
}
