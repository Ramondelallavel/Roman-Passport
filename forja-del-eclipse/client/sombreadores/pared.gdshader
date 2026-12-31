shader_type spatial;
render_mode diffuse_lambert, specular_disabled, ambient_light_disabled;
// Muros, cortados y costados de puente. COLOR.r: 0 muro · .5 abismo · 1 madera.
#include "comun.gdshaderinc"

uniform sampler2D muro : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D madera : source_color, filter_linear_mipmap, repeat_enable;
uniform vec3 fondo : source_color = vec3(0.02);
varying vec3 mundo;
varying vec3 nor;
varying float clase;

void vertex() {
	mundo = VERTEX;
	nor = NORMAL;
	clase = COLOR.r;
}

void fragment() {
	vec2 w = abs(nor.xz);
	w = pow(w, vec2(4.0));
	w /= w.x + w.y;
	vec2 ux = vec2(mundo.z, -mundo.y) / 3.0;
	vec2 uz = vec2(mundo.x, -mundo.y) / 3.0;
	vec4 c;
	if (clase > 0.75) {
		c = texture(madera, ux * 1.6) * w.x + texture(madera, uz * 1.6) * w.y;
	} else {
		c = texture(muro, ux) * w.x + texture(muro, uz) * w.y;
	}
	vec4 l = lamparas(mundo + nor * 0.6);
	float pie = smoothstep(-0.1, 0.7, mundo.y);
	float oc = clase > 0.25 && clase < 0.75 ? 1.0 : mix(0.55, 1.0, pie);
	vec3 col = c.rgb * oc;
	float hon = clamp(-mundo.y / 4.6, 0.0, 1.0);
	ALBEDO = col * (1.0 - hon);
	EMISSION = mix(col * (ambiente(nor) * 0.95 + l.rgb), fondo, hon);
	ROUGHNESS = 1.0;
	float v = despeja(mundo, CAMERA_POSITION_WORLD, PROJECTION_MATRIX);
	if (v < 1.0 && trama(FRAGCOORD.xy) > v * 0.85 + 0.15 && mundo.y > 0.3) {
		discard;
	}
}
