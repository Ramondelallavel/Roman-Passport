shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Superficie de un portal.
#include "comun.gdshaderinc"
global uniform float reloj;
instance uniform vec4 color : source_color = vec4(0.55, 0.45, 1.0, 1.0);
varying vec3 lp;
void vertex() {
	lp = VERTEX;
}
void fragment() {
	vec2 p = vec2(lp.x, lp.y - 1.94) / 1.2;
	float l = length(p);
	float a = atan(p.y, p.x);
	float n = ruido(vec2(a * 1.6 + l * 4.0 - reloj * 0.9, l * 5.0 + reloj * 1.3)) * 0.6 + ruido(vec2(a * 3.2 - reloj * 0.6, l * 9.0 - reloj * 2.0)) * 0.4;
	float k = smoothstep(0.35, 0.95, n + (0.75 - l) * 0.25) * 1.2 + smoothstep(0.7, 1.05, l) * 0.6 + 0.10;
	ALBEDO = mix(color.rgb, vec3(1.0), smoothstep(0.8, 1.1, n) * 0.6) * k * color.a;
}
