shader_type canvas_item;
// Minimapa redondo, girado como la cámara. `mapa`: un punto por metro; alfa = se conoce.
uniform sampler2D mapa : filter_linear, repeat_disable;
uniform vec2 centro = vec2(32.0);
uniform vec2 dim = vec2(64.0);
uniform float radio = 26.0;
uniform vec4 fondo : source_color = vec4(0.03, 0.035, 0.06, 1.0);

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float l = length(p);
	vec2 w = vec2(p.x + p.y, p.y - p.x) * 0.70710678 * radio;
	vec2 uv = (centro + w) / dim;
	vec4 c = texture(mapa, uv);
	if (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) {
		c = vec4(0.0);
	}
	vec3 r = mix(fondo.rgb, c.rgb, c.a);
	r *= 1.0 - 0.45 * smoothstep(0.55, 1.0, l);
	COLOR = vec4(r, smoothstep(1.0, 0.975, l) * 0.94);
}
