shader_type spatial;
render_mode diffuse_lambert, specular_disabled, ambient_light_disabled;
// Suelo transitable: cuatro capas (base, variante, camino, madera) mezcladas por altura.
#include "comun.gdshaderinc"

uniform sampler2DArray capas : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D control : filter_linear, repeat_disable;   // R variante · G camino · B puente · A variación
uniform float escala = 4.0;
uniform vec3 tinte : source_color = vec3(1.0);
varying vec3 mundo;
varying float hondo;

void vertex() {
	mundo = VERTEX;
	hondo = 1.0 - COLOR.r;
}

void fragment() {
	vec2 p = mundo.xz / escala;
	vec4 a = texture(capas, vec3(p, 0.0));
	vec4 b = texture(capas, vec3(p * 0.93 + 0.37, 1.0));
	vec4 c = texture(capas, vec3(p * 1.05, 2.0));
	vec2 q = mundo.xz + (vec2(a.a, b.a) - 0.5) * 0.9;
	vec4 k = texture(control, q / mapa_dim);
	float wb = smoothstep(0.30, 0.62, k.r + (b.a - a.a) * 0.55);
	vec4 r = mix(a, b, wb);
	float wc = smoothstep(0.32, 0.62, k.g + (c.a - r.a) * 0.45);
	r = mix(r, c, wc);
	float kp = texture(control, mundo.xz / mapa_dim).b;
	if (kp > 0.02) {
		vec4 m = texture(capas, vec3(mundo.xz * mat2(vec2(0.7071, 0.7071), vec2(-0.7071, 0.7071)) / 2.6, 3.0));
		r = mix(r, m, smoothstep(0.45, 0.55, kp));
	}
	vec3 col = r.rgb * tinte * (0.80 + 0.42 * k.a);
	vec4 l = lamparas(mundo);
	col *= mix(1.0, 0.45, hondo);
	ALBEDO = col * l.a;
	EMISSION = col * (ambiente(vec3(0.0, 1.0, 0.0)) * l.a + l.rgb);
	ROUGHNESS = 1.0;
}
