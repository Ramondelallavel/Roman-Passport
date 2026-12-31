shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled;
// Sombra de contacto y aro de los combatientes (una sola malla repetida). COLOR: aro · INSTANCE_CUSTOM: x sombra, y aro.
global uniform float reloj;
varying vec2 dat;

void vertex() {
	dat = INSTANCE_CUSTOM.xy;
}

void fragment() {
	vec2 u = UV * 2.0 - 1.0;
	float l = length(u);
	float s = smoothstep(0.92, 0.10, l) * dat.x;
	float g = atan(u.y, u.x) + reloj * 0.35;
	float a = smoothstep(0.075, 0.0, abs(l - 0.86)) * (0.55 + 0.45 * smoothstep(-0.25, 0.35, sin(g * 4.0))) + smoothstep(0.35, 0.0, abs(l - 0.80)) * step(l, 0.86) * 0.28;
	a *= dat.y;
	ALBEDO = COLOR.rgb * a;
	ALPHA = clamp(max(s, a * 0.35), 0.0, 1.0);
	FOG = vec4(0.0);
}
