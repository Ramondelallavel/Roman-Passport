shader_type spatial;
render_mode blend_mix, depth_draw_never, specular_disabled, ambient_light_disabled, diffuse_lambert;
// Agua, cieno y lava. COLOR.r: profundidad (0 en la orilla).
#include "comun.gdshaderinc"

uniform vec3 tono : source_color = vec3(0.1, 0.3, 0.35);
uniform float lava = 0.0;
uniform sampler2D ondas : filter_linear_mipmap, repeat_enable;
varying vec3 mundo;
varying float hon;

void vertex() {
	mundo = VERTEX;
	hon = COLOR.r;
}

void fragment() {
	vec2 p = mundo.xz;
	float a = texture(ondas, p * 0.11 + TIME * vec2(0.013, 0.009)).r;
	float b = texture(ondas, p * 0.17 - TIME * vec2(0.011, 0.016) + a * 0.10).r;
	float o = (a + b) * 0.5;
	vec4 l = lamparas(mundo);
	float orilla = smoothstep(0.50, 0.78, hon + (o - 0.5) * 0.35);
	if (lava > 0.5) {
		float costra = smoothstep(0.40, 0.62, o + (1.0 - orilla) * 0.10);
		vec3 c = mix(vec3(1.0, 0.86, 0.35), tono, smoothstep(0.28, 0.45, o));
		c = mix(c * 1.35, vec3(0.13, 0.035, 0.02), costra * 0.88);
		ALBEDO = vec3(0.0);
		EMISSION = c + tono * 0.55 * (1.0 - orilla);
		ALPHA = smoothstep(0.02, 0.35, hon);
	} else {
		float brillo = smoothstep(0.60, 0.72, b) * smoothstep(0.45, 0.62, a);
		vec3 c = tono * mix(1.5, 0.62, orilla) * (0.75 + 0.6 * o);
		ALBEDO = c * 0.5;
		EMISSION = c * (ambiente(vec3(0.0, 1.0, 0.0)) * 0.9 + l.rgb) + (amb_cielo.rgb * 0.55 + sol_color.rgb * 0.30 + l.rgb * 0.6) * brillo * 0.55;
		float espuma = smoothstep(0.10, 0.0, abs(hon + (o - 0.5) * 0.45 - 0.42));
		EMISSION += (amb_cielo.rgb + l.rgb) * espuma * 0.35;
		ALPHA = smoothstep(0.08, 0.7, hon) * 0.93;
	}
	ROUGHNESS = 1.0;
}
