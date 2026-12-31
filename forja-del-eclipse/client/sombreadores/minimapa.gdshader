shader_type canvas_item;
// Minimapa redondo, girado como la cámara. `mapa`: un punto por metro; `visto`: zonas exploradas.
uniform sampler2D mapa : filter_linear, repeat_disable;
uniform sampler2D visto : filter_linear, repeat_disable;
uniform vec2 centro = vec2(32.0);
uniform vec2 dim = vec2(64.0);
uniform vec2 cuadros = vec2(8.0);
uniform float radio = 26.0;
uniform vec4 fondo : source_color = vec4(0.03, 0.035, 0.06, 1.0);

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float l = length(p);
	vec2 w = centro + vec2(p.x + p.y, p.y - p.x) * 0.70710678 * radio;
	vec2 uv = w / dim;
	vec3 c = texture(mapa, uv).rgb;
	float k = smoothstep(0.25, 0.75, texture(visto, w / (cuadros * 8.0)).r);
	vec2 e = step(vec2(0.0), uv) * step(uv, vec2(1.0));
	c = mix(fondo.rgb, c, k * e.x * e.y);
	c *= 1.0 - 0.45 * smoothstep(0.55, 1.0, l);
	COLOR = vec4(c, smoothstep(1.0, 0.975, l) * 0.95);
}
