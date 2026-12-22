shader_type spatial;
#include "world.gdshaderinc"
// Trunks and branches: bends exactly like foliage.gdshader so leaves stay attached.
uniform sampler2D albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D orm : filter_linear_mipmap, repeat_enable;
uniform vec3 tint : source_color = vec3(1.0);
uniform float sway = 0.35;
void vertex() {
	vec3 o = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz; vec3 w = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; float r = hash12(floor(o.xz * 3.0));
	vec3 g = wind_at(o.xz, TIME) * 0.6; w += g * COLOR.r * sway + g * 0.0009 * max(w.y - o.y, 0.0) * (w.y - o.y);
	if (distance(o.xz, CAMERA_POSITION_WORLD.xz) > tree_range + r * 10.0) w = o;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
}
void fragment() {
	vec3 o = texture(orm, UV).rgb; ALBEDO = texture(albedo, UV).rgb * tint * mix(0.4, 1.0, COLOR.b); NORMAL_MAP = texture(normal_tex, UV).rgb; ROUGHNESS = o.g; AO = o.r * mix(0.5, 1.0, COLOR.b); SPECULAR = 0.25;
}
