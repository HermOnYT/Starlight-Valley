shader_type spatial;
render_mode cull_disabled, diffuse_burley, alpha_to_coverage;
#include "world.gdshaderinc"
// COLOR: R sway, G phase, B baked occlusion. Card normals already follow the crown.
uniform sampler2D albedo : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap, repeat_disable;
uniform vec3 tint : source_color = vec3(1.0);
uniform float sway = 0.35;
uniform bool is_tree = false;
uniform float small_range = 0.0; // > 0: shrink away beyond this distance
uniform float translucency = 0.55;
varying vec3 vcol; varying float ao;

void vertex() {
	vec3 o = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz; vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; float t = TIME; float r = hash12(floor(o.xz * 3.0));
	vec3 g = wind_at(o.xz, t) * (is_tree ? 0.6 : 1.0); float ph = COLOR.g * 6.2831 + r * 6.0;
	vec3 off = g * COLOR.r * sway + vec3(sin(t * 2.3 + ph), sin(t * 3.1 + ph * 1.7) * 0.6, cos(t * 2.0 + ph)) * COLOR.r * sway * 0.10 * (0.3 + length(g));
	if (is_tree) off += g * 0.0009 * max(w.y - o.y, 0.0) * (w.y - o.y);
	if (!is_tree) { vec2 a = w.xz - hero_pos.xz; float hd = length(a); off.xz += normalize(a + 0.001) * smoothstep(1.4, 0.3, hd) * COLOR.r * 0.35; }
	w += off;
	float d = distance(o.xz, CAMERA_POSITION_WORLD.xz); if (is_tree && d > tree_range + r * 10.0) w = o; if (small_range > 0.0) w = mix(o, w, smoothstep(small_range, small_range * 0.8, d + r * 5.0));
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz; ao = COLOR.b;
	vcol = mix(vec3(0.90, 0.96, 0.85), vec3(1.12, 1.05, 0.85), r) * mix(0.88, 1.12, COLOR.g);
}
void fragment() {
	vec4 a = texture(albedo, UV); vec3 fn = normalize(cross(dFdx(VERTEX), dFdy(VERTEX))); float edge = abs(dot(fn, normalize(VERTEX)));
	float mip = textureQueryLod(albedo, UV).x; ALPHA = clamp(a.a * (1.0 + max(mip, 0.0) * 0.28), 0.0, 1.0) * smoothstep(0.04, 0.22, edge); ALPHA_SCISSOR_THRESHOLD = 0.42; ALPHA_ANTIALIASING_EDGE = 0.25; ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(albedo, 0));
	vec3 c = a.rgb * tint * vcol * mix(0.30, 1.0, ao); ALBEDO = c; ROUGHNESS = 0.62; SPECULAR = 0.25; BACKLIGHT = c * translucency * ao; AO = mix(0.35, 1.0, ao); AO_LIGHT_AFFECT = 0.35;
	if (!FRONT_FACING) NORMAL = -NORMAL;
}
