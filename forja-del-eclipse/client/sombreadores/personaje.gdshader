shader_type spatial;
render_mode cull_back, depth_draw_opaque, diffuse_lambert, specular_schlick_ggx, ambient_light_disabled;
// Personajes, armas y criaturas. Textura "pack": RG relieve · B rugosidad · A metal (<.5) / luz propia (>.5).
#include "comun.gdshaderinc"

uniform sampler2D color : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D pack : filter_linear_mipmap, repeat_enable, hint_default_transparent;
uniform vec4 tinte : source_color = vec4(1.0, 1.0, 1.0, 0.0);   // color · fuerza (piezas por región o rareza)
uniform float mate = 0.0;                                        // 1 = piel de un héroe: el alfa del pack separa piel, ojos y vello
uniform vec3 piel : source_color = vec3(1.0);                    // tono de piel
uniform vec3 pelo = vec3(0.05, 0.03, 0.02);                      // color lineal del cabello (cejas, barba de días, cráneo rapado)
uniform float hueco = 0.0;                                       // criaturas enormes: se abren cuando tapan al jugador

instance uniform vec4 aura : source_color = vec4(0.0);           // contorno de luz · fuerza
instance uniform vec4 estado : source_color = vec4(0.0);         // velo de estado (hielo, veneno…) · fuerza
instance uniform vec4 vivo = vec4(0.0, 1.0, 0.0, 0.0);           // golpe · luz propia · disolución · sombra
instance uniform vec2 velado = vec2(0.0);                        // transparencia por trama · luz de estudio (vitrinas y retratos)

varying vec3 mundo;

void vertex() {
	mundo = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float ver = 1.0 - velado.x;
	if (hueco > 0.5) {
		ver = min(ver, mix(0.22, 1.0, despeja(mundo, CAMERA_POSITION_WORLD, PROJECTION_MATRIX)));
	}
	if (ver < 0.999 && trama(FRAGCOORD.xy) > ver) {
		discard;
	}
	vec3 c = texture(color, UV).rgb;
	vec4 p = texture(pack, UV);
	float metal = clamp((0.5 - p.a) * 2.0, 0.0, 1.0);
	float luz = clamp((p.a - 0.5) * 2.2 - 0.05, 0.0, 1.0);
	float g = dot(c, vec3(0.3, 0.59, 0.11));
	if (mate > 0.5) {   // alfa .5 toma el tono de piel · 0 conserva su color (ojos, ropa) · 1 toma el del cabello
		c = mix(c * piel, c, metal);
		c = mix(c, pelo * 0.38 * pow(0.35 + 1.5 * pow(g, 0.4545), 2.2), clamp((p.a - 0.5) * 2.0, 0.0, 1.0));
		g = dot(c, vec3(0.3, 0.59, 0.11));
		metal = 0.0;
		luz = 0.0;
	}
	c = mix(c, tinte.rgb * (g * 1.5 + 0.03), tinte.a * (1.0 - luz));
	NORMAL_MAP = vec3(p.rg, 1.0);
	NORMAL_MAP_DEPTH = 1.0;
	float r = mix(p.b, 1.0, mate * 0.3);
	c = mix(c, estado.rgb * (0.35 + g * 1.3), estado.a);
	vec3 n = normalize(NORMAL);
	float borde = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 3.0);
	ALBEDO = c * (1.0 - 0.55 * metal);
	ROUGHNESS = r;
	METALLIC = 0.0;
	SPECULAR = mix(0.25, 1.0, metal);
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
		// los cuerpos conservan sus colores aunque la luz del lugar sea muy azul, verde o roja
		cie = mix(cie, vec3(dot(cie, vec3(0.3, 0.55, 0.15))), 0.45) * 1.08;
		sue = mix(sue, vec3(dot(sue, vec3(0.3, 0.55, 0.15))), 0.35) * 1.15;
	}
	vec3 amb = mix(sue, cie, nm.y * 0.5 + 0.5);
	amb = amb * mix(l.a, 1.0, 0.6) + l.rgb * (0.7 + 0.3 * nm.y);
	vec3 e = c * amb * (1.12 - 0.45 * metal);
	e += c * reflejo_de(rm, r, cie, sue, so) * metal * 1.15;
	e += c * luz * 1.4 * vivo.y;
	e += (amb * 0.55 + so * 0.10) * borde * (0.35 + 0.65 * (1.0 - r));
	e += aura.rgb * (borde * 1.8 + 0.10) * aura.a;
	e = mix(e, vec3(1.0, 0.93, 0.85) * (0.55 + 0.45 * borde), vivo.x);
	if (vivo.z > 0.001) {
		float d = ruido(UV * 14.0) * 0.6 + ruido(UV * 37.0) * 0.4;
		if (d < vivo.z) {
			discard;
		}
		e += mix(vec3(1.0, 0.45, 0.12), aura.rgb, aura.a) * smoothstep(0.09, 0.0, d - vivo.z) * 2.5;
	}
	EMISSION = e * (1.0 - vivo.w);
	ALBEDO *= 1.0 - vivo.w;
}

void light() {
	float nl = dot(NORMAL, LIGHT);
	float w = clamp((nl + 0.35) / 1.35, 0.0, 1.0);
	DIFFUSE_LIGHT += w * mix(w, 1.0, 0.35) * mix(0.25, 1.0, ATTENUATION) * LIGHT_COLOR / PI;
	vec3 h = normalize(LIGHT + VIEW);
	float s = exp2(10.0 * (1.0 - ROUGHNESS) + 1.0);
	SPECULAR_LIGHT += pow(clamp(dot(NORMAL, h), 0.0, 1.0), s) * s * 0.012 * SPECULAR_AMOUNT * ATTENUATION * LIGHT_COLOR / PI * step(0.0, nl);
}
