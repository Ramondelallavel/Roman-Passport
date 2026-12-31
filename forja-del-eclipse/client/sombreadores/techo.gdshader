shader_type spatial;
render_mode diffuse_lambert, specular_disabled, ambient_light_disabled;
// Coronación de los terrenos bloqueados: ladera con vegetación en exteriores, corte oscuro en interiores.
#include "comun.gdshaderinc"

uniform sampler2D capa : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D roca : source_color, filter_linear_mipmap, repeat_enable;
uniform float oscuro = 0.0;
uniform float claro = 0.85;
uniform vec3 fondo : source_color = vec3(0.02);
varying vec3 mundo;
varying vec3 nor;

void vertex() {
	mundo = VERTEX;
	nor = NORMAL;
}

void fragment() {
	vec4 a = texture(capa, mundo.xz / 4.2);
	if (oscuro > 0.5) {
		float borde = exp(-0.0 * mundo.y);
		vec3 c = mix(a.rgb * 0.22, fondo, 0.55) * borde;
		ALBEDO = c;
		EMISSION = c * (ambiente(vec3(0.0, 1.0, 0.0)) + 0.35);
	} else {
		vec4 r = texture(roca, vec2(mundo.x + mundo.z, mundo.y * 1.6 + mundo.x - mundo.z) / 4.4);
		vec3 n = normalize(nor);
		float s = smoothstep(0.80, 0.60, n.y + (a.a - r.a) * 0.18);
		vec3 c = mix(a.rgb * claro, r.rgb, s);
		vec4 l = lamparas(mundo);
		ALBEDO = c * l.a;
		EMISSION = c * (ambiente(n) * l.a + l.rgb);
	}
	ROUGHNESS = 1.0;
	float v = despeja(mundo, CAMERA_POSITION_WORLD, PROJECTION_MATRIX);
	if (v < 1.0 && trama(FRAGCOORD.xy) > v * 0.85 + 0.15 && mundo.y > 0.7) {
		discard;
	}
}
