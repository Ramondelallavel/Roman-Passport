shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Estela de un golpe cuerpo a cuerpo. Malla: tira con UV.x a lo largo y UV.y de dentro afuera.
#include "comun.gdshaderinc"
global uniform float reloj;
instance uniform vec4 color : source_color = vec4(1.0);
instance uniform vec4 arco = vec4(1.8, 2.5, 0.0, 0.25);   // ángulo con signo · radio · inicio · duración
instance uniform vec4 extra = vec4(0.35, 0.0, 0.0, 0.0);  // radio interior relativo · inclinación · semilla · vueltas

varying float t;

void vertex() {
	t = clamp((reloj - arco.z) / arco.w, 0.0, 1.0);
	float a = (UV.x - 0.5) * arco.x;
	float r = arco.y * mix(extra.x, 1.0, UV.y) * (0.86 + 0.14 * smoothstep(0.0, 0.5, t));
	VERTEX = vec3(cos(a) * r, sin(a) * r * extra.y, sin(a) * r);
}

void fragment() {
	float e = 1.0 - pow(1.0 - t, 2.2);
	float x = UV.x;                       // el filo recorre el arco de 0 a 1
	float cabeza = e * 1.35;
	float cola = smoothstep(cabeza - 0.75, cabeza, x) * step(x, cabeza);
	float filo = smoothstep(0.35, 0.95, UV.y) * smoothstep(1.0, 0.94, UV.y);
	float hilo = smoothstep(0.80, 0.95, UV.y) * smoothstep(1.0, 0.96, UV.y);
	float n = ruido(vec2(UV.x * 9.0 + extra.z, UV.y * 4.0 - reloj * 3.0));
	float k = cola * (filo * (0.45 + 0.5 * n) + hilo * 1.3) * (1.0 - smoothstep(0.55, 1.0, t));
	k *= color.a;
	ALBEDO = mix(color.rgb, vec3(1.0), hilo * 0.5) * k * mix(1.5, 0.95, claridad);
	ALPHA = clamp(k, 0.0, 1.0) * 0.75 * claridad;
}
