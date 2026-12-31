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
	// la misma capa a otra escala, a manchas anchas: así no se nota que la textura se repite
	vec4 a2 = texture(capas, vec3(p * 0.71 + vec2(0.31, 0.17), 0.0));
	float z = sin(mundo.x * 0.31 + sin(mundo.z * 0.23) * 1.7) * sin(mundo.z * 0.27 + sin(mundo.x * 0.19) * 1.3);
	a = mix(a, a2, smoothstep(-0.16, 0.16, z + (a2.a - a.a) * 0.35));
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
	l.rgb *= 1.0 - 0.60 * smoothstep(0.25, 0.80, max(col.r, max(col.g, col.b)));   // la nieve y la arena no se queman
	col *= mix(1.0, 0.45, hondo);
	ALBEDO = col * l.a * (1.0 - 0.45 * clamp(max(l.r, l.b) - 0.15, 0.0, 1.0) * smoothstep(0.25, 0.70, max(col.r, col.b)));
	EMISSION = col * (ambiente(vec3(0.0, 1.0, 0.0)) * l.a + l.rgb);
	ROUGHNESS = 1.0;
}
