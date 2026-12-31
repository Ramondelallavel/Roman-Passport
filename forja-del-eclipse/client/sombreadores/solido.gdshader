shader_type spatial;
render_mode cull_disabled, diffuse_lambert, specular_disabled, ambient_light_disabled, shadows_disabled;
// Objetos de efecto sin textura (flechas, rocas, estacas, huesos): color por vértice y luz del mapa.
// COLOR.a < 1 indica brillo propio. INSTANCE_CUSTOM (solo repetidos): x retardo · y duración · z giro.
#include "comun.gdshaderinc"
global uniform float reloj;
instance uniform vec4 color : source_color = vec4(1.0);          // tinte
instance uniform vec4 marcha = vec4(0.0, 0.0, 0.0, 0.0);         // inicio · modo (1 = brota del suelo) · altura · desvanece (0–1)
varying float luz;
varying float vida;

void vertex() {
	luz = 1.0 - COLOR.a;
	vida = 1.0;
	if (marcha.y > 0.5) {
		float t = (reloj - marcha.x - INSTANCE_CUSTOM.x) / max(INSTANCE_CUSTOM.y, 0.01);
		float s = smoothstep(0.0, 0.10, t);
		float sale = 1.0 - pow(1.0 - s, 3.0) + 0.12 * sin(s * PI);
		float baja = smoothstep(0.78, 1.0, t);
		VERTEX.y += -marcha.z * (1.0 - sale) - marcha.z * baja * 1.1;
		VERTEX *= step(0.0, t) * step(t, 1.0);
		vida = 1.0 - baja;
	}
}

void fragment() {
	vec3 c = COLOR.rgb * color.rgb;
	vec3 n = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 m = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	vec4 l = lamparas(m);
	ALBEDO = c;
	EMISSION = c * (ambiente(n) * mix(l.a, 1.0, 0.6) + l.rgb) + c * luz * 2.4 * color.a;
	if (marcha.w > 0.0 && trama(FRAGCOORD.xy) < marcha.w) {
		discard;
	}
}
