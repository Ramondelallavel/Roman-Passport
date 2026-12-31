shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, ambient_light_disabled;
// Copas de árbol: cada hoja es una carta orientada a la cámara. UV2: desplazamiento de la esquina.
#include "comun.gdshaderinc"

uniform sampler2D hojas : source_color, filter_linear_mipmap, repeat_disable;
varying vec3 mundo;
varying vec3 nor;
varying vec4 vc;
varying float tapa;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float esc = length(MODEL_MATRIX[0].xyz);
	vec3 c = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float f = TIME * 1.5 + o.x * 0.6 + o.z * 0.8 + VERTEX.y;
	c.xz += vec2(sin(f), cos(f * 0.83)) * COLOR.r * 0.10;
	vec3 der = INV_VIEW_MATRIX[0].xyz;
	vec3 arr = INV_VIEW_MATRIX[1].xyz;
	c += (der * UV2.x + arr * UV2.y) * esc;
	mundo = c;
	nor = normalize(mat3(MODEL_MATRIX) * NORMAL);
	vc = COLOR;
	tapa = copa(o, CAMERA_POSITION_WORLD, PROJECTION_MATRIX);
	float t = azar(floor(o.xz * 3.0));
	vc.g = mix(vc.g, t, 0.5);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(c, 1.0)).xyz;
}

void fragment() {
	vec4 h = texture(hojas, UV);
	ALPHA = h.a;
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	vec3 c = h.rgb * mix(vec3(0.70, 0.80, 0.70), vec3(0.98, 0.90, 0.78), vc.g) * mix(0.50, 1.05, vc.b);
	if (vc.a < 0.75) {  // aguja de abeto; con la alfa a cero, además, nevada
		c *= vec3(0.40, 0.60, 0.84);
		if (vc.a < 0.25) {
			float ni = smoothstep(0.35, 0.85, nor.y) * smoothstep(0.30, 0.62, azar(floor(UV * 420.0)) * 0.35 + h.g * 1.5 + 0.18);
			c = mix(c * vec3(1.0, 1.15, 1.75), vec3(0.50, 0.60, 0.74) * mix(0.45, 1.0, vc.b) * (0.75 + h.g), ni * 0.88);
		}
	}
	vec4 l = lamparas(mundo);
	NORMAL = normalize((VIEW_MATRIX * vec4(nor, 0.0)).xyz);
	ALBEDO = c;
	EMISSION = c * (ambiente(nor) + l.rgb * 0.8);
	ROUGHNESS = 1.0;
	float v = min(despeja(mundo, CAMERA_POSITION_WORLD, PROJECTION_MATRIX), mix(0.14, 1.0, tapa));
	if (v < 1.0 && trama(FRAGCOORD.xy) > v * 0.92 + 0.06) {
		discard;
	}
}

void light() {
	float nl = dot(normalize((VIEW_MATRIX * vec4(nor, 0.0)).xyz), LIGHT);
	float w = clamp((nl + 0.45) / 1.45, 0.0, 1.0);
	DIFFUSE_LIGHT += w * mix(0.55, 1.0, ATTENUATION) * LIGHT_COLOR / PI;
}
