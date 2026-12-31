shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
// Agua que sube y cubre la sala.
#include "comun.gdshaderinc"
global uniform float reloj;
uniform vec3 agua : source_color = vec3(0.10, 0.36, 0.34);
varying vec3 w;

void vertex() {
	w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float a = ruido(w.xz * 0.55 + vec2(reloj * 0.35, reloj * 0.22));
	float b = ruido(w.xz * 1.25 - vec2(reloj * 0.28, -reloj * 0.4));
	float s = smoothstep(0.62, 0.78, a * 0.6 + b * 0.5);
	ALBEDO = agua * (0.75 + 0.5 * a) + vec3(0.55, 0.8, 0.75) * s * 0.35;
	ALPHA = 0.66 + s * 0.2;
}
