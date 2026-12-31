shader_type spatial;
render_mode cull_back, diffuse_lambert, specular_schlick_ggx, ambient_light_disabled;
// Piezas de escenario (por instancias). COLOR.r: vaivén con el viento.
#include "comun.gdshaderinc"

uniform sampler2D color : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D pack : filter_linear_mipmap, repeat_enable, hint_default_transparent;
instance uniform vec4 aura : source_color = vec4(0.0);
instance uniform float apaga = 0.0;      // luz propia: 1 = apagada
varying vec3 mundo;

void vertex() {
	vec3 o = MODEL_MATRIX[3].xyz;
	float f = TIME * 1.7 + o.x * 0.7 + o.z * 0.9;
	VERTEX.xz += vec2(sin(f + VERTEX.y), cos(f * 0.8 + VERTEX.y)) * COLOR.r * 0.09;
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 c = texture(color, UV).rgb;
	vec4 p = texture(pack, UV);
	float metal = clamp((0.5 - p.a) * 2.0, 0.0, 1.0);
	float luz = clamp((p.a - 0.5) * 2.2 - 0.05, 0.0, 1.0) * (1.0 - apaga);
	NORMAL_MAP = vec3(p.rg, 1.0);
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec4 l = lamparas(mundo + n * 0.4);
	float pie = mix(0.62, 1.0, smoothstep(-0.05, 0.5, mundo.y));
	ALBEDO = c * (1.0 - 0.5 * metal) * mix(l.a, 1.0, 0.5) * pie;
	ROUGHNESS = p.b;
	SPECULAR = mix(0.2, 0.9, metal);
	vec3 rm = normalize((INV_VIEW_MATRIX * vec4(reflect(-VIEW, normalize(NORMAL)), 0.0)).xyz);
	float borde = pow(1.0 - clamp(dot(normalize(NORMAL), VIEW), 0.0, 1.0), 3.0);
	EMISSION = c * (ambiente(n) * pie + l.rgb * (0.75 + 0.25 * n.y)) * (1.0 - 0.4 * metal) + c * reflejo(rm, p.b) * metal + c * luz * (2.3 - 1.25 * max(c.r, max(c.g, c.b)));
	EMISSION += aura.rgb * aura.a * (borde * 1.6 + 0.12);
	float v = despeja(mundo, CAMERA_POSITION_WORLD, PROJECTION_MATRIX);
	if (v < 1.0 && trama(FRAGCOORD.xy) > v * 0.85 + 0.12 && mundo.y > 0.9) {
		discard;
	}
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	float w = clamp((nl + 0.25) / 1.25, 0.0, 1.0);
	DIFFUSE_LIGHT += w * w * ATTENUATION * LIGHT_COLOR / PI;
}
