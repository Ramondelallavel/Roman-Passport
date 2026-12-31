shader_type canvas_item;
render_mode blend_premul_alpha;
// Bordes rojos por daño o vida baja, oscuridad con un claro alrededor del héroe y fundido a negro.
uniform float dano = 0.0;
uniform float baja = 0.0;
uniform float negro = 0.0;
uniform float oscuro = 0.0;
uniform vec2 foco = vec2(0.5, 0.55);
uniform float asp = 1.78;

void fragment() {
	vec2 p = UV - 0.5;
	float v = smoothstep(0.34, 0.78, length(p * vec2(1.02, 0.94)));
	float k = clamp(v * (baja * (0.55 + 0.35 * sin(TIME * 5.0)) + dano), 0.0, 0.85);
	vec3 c = vec3(0.62, 0.02, 0.01) * k;
	float a = k;
	float d = length((UV - foco) * vec2(asp, 1.0));
	float o = oscuro * smoothstep(0.17, 0.50, d) * 0.95;
	c *= 1.0 - o;
	a = o + a * (1.0 - o);
	c *= 1.0 - negro;
	a = negro + a * (1.0 - negro);
	COLOR = vec4(c, a);
}
