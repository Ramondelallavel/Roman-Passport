shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, ambient_light_disabled, shadows_disabled;
// Matas de hierba. INSTANCE_CUSTOM: celda del atlas · tono.
#include "comun.gdshaderinc"

uniform sampler2D hojas : source_color, filter_linear_mipmap, repeat_disable;
varying vec3 mundo;
varying vec2 dat;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float a = (1.0 - UV.y);
	float f = TIME * 1.6 + o.x * 0.9 + o.z * 0.7;
	// la cámara tiene orientación fija: cada mata es una carta vuelta hacia ella y algo recostada
	vec2 e = vec2(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz));
	vec3 der = INV_VIEW_MATRIX[0].xyz * (INSTANCE_CUSTOM.z > 0.5 ? 1.0 : -1.0);
	vec3 arr = normalize(mix(vec3(0.0, 1.0, 0.0), INV_VIEW_MATRIX[1].xyz, 0.55));
	vec3 c = o + der * VERTEX.x * e.x + arr * VERTEX.y * e.y;
	c.xz += vec2(sin(f), cos(f * 0.8)) * a * 0.06;
	vec2 d = c.xz - heroe.xz;
	float k = max(0.0, 1.0 - length(d) / 0.8);
	c.xz += normalize(d + 0.001) * k * a * 0.35;
	c.y -= k * a * 0.15;
	mundo = c;
	dat = vec2(INSTANCE_CUSTOM.z, a);
	UV = UV * 0.25 + INSTANCE_CUSTOM.xy;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(c, 1.0)).xyz;
}

void fragment() {
	vec4 h = texture(hojas, UV);
	ALPHA = h.a;
	ALPHA_SCISSOR_THRESHOLD = 0.4;
	vec3 c = h.rgb * mix(vec3(0.82, 0.90, 0.78), vec3(1.10, 1.04, 0.90), dat.x) * mix(0.62, 1.05, dat.y);
	vec4 l = lamparas(mundo);
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ALBEDO = c * l.a;
	EMISSION = c * (ambiente(vec3(0.0, 1.0, 0.0)) * l.a + l.rgb);
	ROUGHNESS = 1.0;
}
