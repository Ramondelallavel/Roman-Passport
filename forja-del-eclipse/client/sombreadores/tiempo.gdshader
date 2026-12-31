shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
// Lo que flota en el aire alrededor del héroe. COLOR = azar de cada mota; UV = esquina.
global uniform float reloj;
global uniform vec3 heroe;
uniform vec4 tono_a : source_color = vec4(1.0);
uniform vec4 tono_b : source_color = vec4(1.0);
uniform vec3 marcha = vec3(0.0, -1.0, 0.0);   // metros por segundo
uniform float vaiven = 0.6;
uniform float tam = 0.10;
uniform int dibujo = 0;                         // 0 mota · 1 hoja · 2 lluvia · 3 estrella · 4 llama (ánima)
uniform float suma = 1.0;                       // 1 = luz que se suma, 0 = materia que tapa
uniform float parpadeo = 0.0;
uniform vec3 caja = vec3(30.0, 11.0, 30.0);
varying vec4 tinte;
varying float giro;

void vertex() {
	vec4 a = COLOR;
	float t = reloj;
	float v = 0.65 + 0.7 * a.a;
	vec3 p = a.rgb * caja + marcha * t * v;
	float f = a.a * 40.0 + a.r * 17.0;
	p += vaiven * vec3(sin(t * (0.6 + a.g) + f), 0.45 * sin(t * (0.9 + a.b) + f * 1.7), cos(t * (0.5 + a.b) + f));
	vec3 c = heroe;
	vec3 q;
	q.xz = c.xz + mod(p.xz - c.xz + caja.xz * 0.5, caja.xz) - caja.xz * 0.5;
	q.y = mod(p.y, caja.y) - 0.1;
	vec2 bd = abs(q.xz - c.xz) / (caja.xz * 0.5);
	float al = smoothstep(1.0, 0.82, max(bd.x, bd.y)) * smoothstep(0.0, 0.6, q.y) * smoothstep(caja.y, caja.y - 1.6, q.y);
	if (parpadeo > 0.0) {
		al *= mix(1.0, pow(0.5 + 0.5 * sin(t * (1.6 + 2.2 * a.g) + f), 2.0), parpadeo);
	}
	al *= smoothstep(2.0, 6.0, distance(q, CAMERA_POSITION_WORLD));
	float s = tam * (0.6 + 0.8 * a.g);
	vec3 der = INV_VIEW_MATRIX[0].xyz;
	vec3 arr = INV_VIEW_MATRIX[1].xyz;
	vec2 e = (UV - 0.5) * 2.0;
	if (dibujo == 1) {
		float g = t * (1.2 + a.b * 1.6) + f;
		e.x *= cos(g);
		float w = sin(t * 0.8 + f) * 1.2;
		e = mat2(vec2(cos(w), sin(w)), vec2(-sin(w), cos(w))) * e;
	} else if (dibujo == 2) {
		arr = normalize(-marcha);
		der = normalize(cross(arr, INV_VIEW_MATRIX[2].xyz));
		e *= vec2(0.10, 4.2);
	}
	q += (der * e.x + arr * e.y) * s;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(q, 1.0)).xyz;
	tinte = mix(tono_a, tono_b, a.b);
	tinte.a *= al;
	giro = f;
}

void fragment() {
	vec2 e = (UV - 0.5) * 2.0;
	float r = length(e);
	float k;
	vec3 c = tinte.rgb;
	if (dibujo == 1) {
		float w = 0.62 * (1.0 - e.y * e.y);
		k = smoothstep(w, w * 0.7, abs(e.x));
		c *= 0.8 + 0.35 * smoothstep(0.10, 0.0, abs(e.x));
	} else if (dibujo == 2) {
		k = (1.0 - abs(e.x)) * smoothstep(1.0, 0.0, abs(e.y));
	} else if (dibujo == 3) {
		k = clamp(0.05 / (abs(e.x) * abs(e.y) * 9.0 + 0.045) * smoothstep(1.0, 0.1, r), 0.0, 1.0);
	} else if (dibujo == 4) {
		float y = e.y * 0.5 + 0.5;
		float x = e.x + 0.35 * sin(reloj * 3.0 + giro + y * 3.0) * (1.0 - y);
		k = smoothstep(0.55 * y + 0.05, 0.0, abs(x)) * smoothstep(0.0, 0.25, y) * smoothstep(1.0, 0.75, y);
		k += pow(max(0.0, 1.0 - r), 2.0) * 0.4;
	} else {
		k = pow(max(0.0, 1.0 - r), 1.5) + smoothstep(0.42, 0.25, r) * 0.6;
	}
	k = clamp(k, 0.0, 1.0) * tinte.a;
	ALBEDO = c * k;
	ALPHA = k * (1.0 - suma);
}
