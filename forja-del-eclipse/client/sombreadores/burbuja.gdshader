shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_back, shadows_disabled, fog_disabled;
// Escudos, cúpulas y orbes de energía.
#include "comun.gdshaderinc"
global uniform float reloj;
instance uniform vec4 color : source_color = vec4(0.5, 0.8, 1.0, 1.0);
instance uniform vec4 marcha = vec4(0.0, 0.0, 0.0, 0.0);   // inicio · duración (0 = permanente) · relleno · semilla

varying vec3 lp;
void vertex() {
	lp = VERTEX;
}
void fragment() {
	float t = marcha.y > 0.0 ? clamp((reloj - marcha.x) / marcha.y, 0.0, 1.0) : 0.5;
	float f = pow(1.0 - clamp(dot(normalize(NORMAL), VIEW), 0.0, 1.0), 2.2);
	float n = ruido(lp.xy * 7.0 + vec2(reloj * 0.6, marcha.w)) * ruido(lp.zy * 9.0 - vec2(0.0, reloj * 0.9)) ;
	float k = f * 1.15 + n * 0.55 + marcha.z;
	k *= marcha.y > 0.0 ? smoothstep(0.0, 0.08, t) * smoothstep(1.0, 0.88, t) : 1.0;
	ALBEDO = color.rgb * k * color.a * mix(1.0, 0.7, claridad);
}
