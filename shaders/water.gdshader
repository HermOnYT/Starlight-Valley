shader_type spatial;
render_mode cull_disabled, specular_schlick_ggx, depth_draw_opaque;
#include "world.gdshaderinc"
uniform sampler2D ripples : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D depth_tex : hint_depth_texture, repeat_disable, filter_nearest;
uniform sampler2D screen_tex : hint_screen_texture, repeat_disable, filter_linear_mipmap;
uniform bool ocean = false;
uniform float speed = 0.9;
uniform vec3 deep : source_color = vec3(0.02, 0.115, 0.135);
uniform vec3 shallow : source_color = vec3(0.10, 0.30, 0.28);
varying vec3 wp; varying float fall;
float swell(vec2 p, float t) { return sin(p.x * 0.11 + t * 0.7) * 0.10 + sin(p.x * 0.06 + p.y * 0.09 + t * 0.5) * 0.10 + sin(p.x * 0.31 - p.y * 0.12 + t * 1.1) * 0.035; }
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; fall = speed < 0.2 ? 0.0 : COLOR.r;
	if (ocean) { float d = distance(wp.xz, CAMERA_POSITION_WORLD.xz); VERTEX.y += swell(wp.xz, TIME) * smoothstep(500.0, 60.0, d); wp.y += swell(wp.xz, TIME); }
}
void fragment() {
	vec2 flow = ocean ? vec2(-0.02, 0.012) * TIME : vec2(0.0); vec2 p = wp.xz; float dist = length(VERTEX); vec3 n1, n2;
	if (ocean) { n1 = texture(ripples, p * 0.055 + flow).xyz; n2 = texture(ripples, p.yx * 0.021 - flow * 0.7).xyz; }
	else { vec2 q = vec2(UV.x, UV.y); n1 = texture(ripples, vec2(q.x * 0.16, q.y * 0.10 - TIME * 0.075 * speed)).xyz; n2 = texture(ripples, vec2(q.x * 0.09 + 0.4, q.y * 0.06 - TIME * 0.040 * speed)).xyz; }
	vec2 nn = (n1.xy + n2.xy - 1.0) * (ocean ? mix(0.24, 0.03, smoothstep(6.0, 130.0, dist)) : mix(speed < 0.2 ? 0.10 : 0.30 + fall, 0.05, smoothstep(10.0, 200.0, dist))); vec3 N = normalize(vec3(nn.x, 1.0, nn.y));
	float dz = textureLod(depth_tex, SCREEN_UV, 0.0).r; vec4 up = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, dz, 1.0); float thick = max(0.0, -up.z / up.w + VERTEX.z);
	vec2 suv = SCREEN_UV + nn * 0.045 * clamp(thick, 0.0, 1.0) / (1.0 + dist * 0.08); float dz2 = textureLod(depth_tex, suv, 0.0).r; vec4 u2 = INV_PROJECTION_MATRIX * vec4(suv * 2.0 - 1.0, dz2, 1.0); float th2 = -u2.z / u2.w + VERTEX.z; if (th2 < 0.0) { suv = SCREEN_UV; th2 = thick; }
	vec3 behind = textureLod(screen_tex, suv, 0.0).rgb; float bedd = max(0.0, wp.y - ground_height(p)); float dep = min(th2, bedd * 2.5 + th2 * 0.25); vec3 trans = exp(-dep * vec3(1.25, 0.50, 0.42)); vec3 body = mix(shallow, deep, 1.0 - exp(-dep * 0.55));
	float edge = ocean ? bedd : min(bedd, thick * 0.8); float fn = texture(ripples, p * 0.23 + vec2(TIME * 0.03)).x + texture(ripples, p.yx * 0.11 - vec2(TIME * 0.02)).y;
	float foam = smoothstep(0.34, 0.0, edge + (fn - 1.0) * 0.7) * 0.75;
	if (ocean) { float s = sin(bedd * 4.2 + TIME * 0.9 + vnoise(p / 14.0) * 5.0); foam = max(foam, smoothstep(0.80, 1.0, s) * smoothstep(1.7, 0.1, bedd) * smoothstep(0.85, 1.15, fn)); }
	else foam = max(foam, smoothstep(0.22, 0.75, fall + (fn - 1.0) * 1.1) * 0.9);
	float soft = smoothstep(0.0, 0.10, edge); vec3 V = VIEW; vec3 vn = normalize((VIEW_MATRIX * vec4(N, 0.0)).xyz); float fr = pow(1.0 - max(dot(vn, V), 0.0), 5.0) * 0.96 + 0.02;
	ALBEDO = mix(body * (1.0 - trans) * 0.8, vec3(0.86, 0.90, 0.90), foam); EMISSION = behind * trans * (1.0 - fr) * (1.0 - foam); NORMAL = vn; ROUGHNESS = mix(mix(0.06, 0.24, smoothstep(10.0, 160.0, dist)), 0.7, foam); SPECULAR = 0.55; METALLIC = 0.0; ALPHA = soft;
}
