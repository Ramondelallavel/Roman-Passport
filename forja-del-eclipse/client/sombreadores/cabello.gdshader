shader_type spatial;
render_mode cull_disabled, depth_draw_opaque, diffuse_lambert, specular_schlick_ggx, ambient_light_disabled;
// Cabello y barbas por mechones. Vértice: R oclusión · B soltura (vaivén) · A color propio (cintas y anillas).
#include "comun.gdshaderinc"
global uniform float reloj;

uniform sampler2D color : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D pack : filter_linear_mipmap, repeat_disable, hint_default_transparent;
uniform vec3 pelo = vec3(0.05, 0.03, 0.02);      // color lineal

instance uniform vec4 aura : source_color = vec4(0.0);
instance uniform vec4 estado : source_color = vec4(0.0);
instance uniform vec4 vivo = vec4(0.0, 1.0, 0.0, 0.0);
instance uniform vec2 velado = vec2(0.0);

varying vec3 mundo;
varying vec3 hebra;
varying vec4 brillo;

void vertex() {
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float s = COLOR.b * 0.011;
	float f = reloj * 1.7 + VERTEX.y * 11.0 + dot(mundo.xz, vec2(0.7, 1.1));
	VERTEX.x += sin(f) * s;
	VERTEX.z += cos(f * 0.83 + VERTEX.x * 9.0) * s;
}

void fragment() {
	float ver = 1.0 - velado.x;
	if (ver < 0.999 && trama(FRAGCOORD.xy) > ver) {
		discard;
	}
	vec3 q = texture(color, UV).rgb;
	vec4 p = texture(pack, UV);
	float propio = step(0.5, COLOR.a);
	float ao = COLOR.r;
	float v = clamp(UV.y, 0.0, 1.0);
	float tira = pow(q.g / 0.214, 0.75);
	vec3 c = mix(pelo * tira * pow(0.70 + 0.46 * v, 2.2) * 0.50, q, propio);
	float metal = clamp((0.5 - p.a) * 2.0, 0.0, 1.0) * propio;
	c *= mix(0.42, 1.0, ao);
	float g = dot(c, vec3(0.3, 0.59, 0.11));
	c = mix(c, estado.rgb * (0.35 + g * 1.3), estado.a);
	NORMAL_MAP = vec3(p.rg, 1.0);
	NORMAL_MAP_DEPTH = 0.9;
	vec3 n = normalize(NORMAL);
	hebra = normalize(BINORMAL + n * (q.g - 0.2) * 0.5);
	brillo = vec4(mix(c * 1.9 + vec3(0.020), c * 0.6, propio), mix(ao, 0.0, propio));
	float borde = pow(1.0 - clamp(abs(dot(n, VIEW)), 0.0, 1.0), 3.0);
	ALBEDO = c * (1.0 - 0.55 * metal);
	ROUGHNESS = mix(0.55, p.b, propio);
	METALLIC = 0.0;
	SPECULAR = 0.25 + 0.75 * metal;
	vec3 nm = normalize((INV_VIEW_MATRIX * vec4(n, 0.0)).xyz);
	vec3 rm = normalize((INV_VIEW_MATRIX * vec4(reflect(-VIEW, n), 0.0)).xyz);
	vec3 cie = amb_cielo.rgb, sue = amb_suelo.rgb, so = sol_color.rgb;
	vec4 l = vec4(0.0, 0.0, 0.0, 1.0);
	if (velado.y > 0.5) {
		cie = vec3(0.40, 0.47, 0.62);
		sue = vec3(0.15, 0.12, 0.12);
		so = vec3(1.0, 0.78, 0.52);
	} else {
		l = lamparas(mundo + nm * 0.35);
		cie = mix(cie, vec3(dot(cie, vec3(0.3, 0.55, 0.15))), 0.45) * 1.08;
		sue = mix(sue, vec3(dot(sue, vec3(0.3, 0.55, 0.15))), 0.35) * 1.15;
	}
	vec3 amb = mix(sue, cie, nm.y * 0.5 + 0.5);
	amb = amb * mix(l.a, 1.0, 0.6) + l.rgb * (0.7 + 0.3 * nm.y);
	vec3 e = c * amb * (1.12 - 0.45 * metal) * mix(0.45, 1.0, ao);
	e += c * reflejo_de(rm, p.b, cie, sue, so) * metal * 1.15;
	// brillo del cielo a lo largo de la hebra
	vec3 hm = normalize((INV_VIEW_MATRIX * vec4(hebra, 0.0)).xyz);
	float an = 1.0 - abs(dot(hm, normalize(vec3(0.0, 1.0, 0.0) + (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz)));
	e += cie * brillo.rgb * an * an * an * brillo.a * 0.30;
	e += (amb * 0.55 + so * 0.10) * borde * 0.35 * ao;
	e += aura.rgb * (borde * 1.8 + 0.10) * aura.a;
	e = mix(e, vec3(1.0, 0.93, 0.85) * (0.55 + 0.45 * borde), vivo.x);
	if (vivo.z > 0.001) {
		float d = ruido(mundo.xy * 31.0) * 0.6 + ruido(mundo.yz * 67.0) * 0.4;
		if (d < vivo.z) {
			discard;
		}
		e += mix(vec3(1.0, 0.45, 0.12), aura.rgb, aura.a) * smoothstep(0.09, 0.0, d - vivo.z) * 2.5;
	}
	EMISSION = e * (1.0 - vivo.w);
	ALBEDO *= 1.0 - vivo.w;
	brillo.rgb *= 1.0 - vivo.w;
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	float w = clamp((nl + 0.45) / 1.45, 0.0, 1.0);
	DIFFUSE_LIGHT += w * mix(w, 1.0, 0.35) * mix(0.25, 1.0, ATTENUATION) * LIGHT_COLOR / PI;
	vec3 h = normalize(LIGHT + VIEW);
	float t = dot(normalize(hebra + NORMAL * 0.12), h);
	float u = dot(normalize(hebra - NORMAL * 0.10), h);
	float s = pow(max(0.0, 1.0 - t * t), 34.0) * 0.55 + pow(max(0.0, 1.0 - u * u), 9.0) * 0.28;
	SPECULAR_LIGHT += brillo.rgb * s * brillo.a * smoothstep(-0.15, 0.45, nl) * mix(0.2, 1.0, ATTENUATION) * LIGHT_COLOR / PI * 1.7;
}
