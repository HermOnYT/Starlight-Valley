shader_type spatial;
#include "world.gdshaderinc"
// Triplanar stone with moss settling on top; takes a little of the ground colour at its foot.
uniform sampler2D albedo : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D moss : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float scale = 0.3;
varying vec3 wp; varying vec3 wn;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize(mat3(MODEL_MATRIX) * NORMAL); }
void fragment() {
	vec3 n = normalize(wn); vec3 w = pow(abs(n), vec3(4.0)); w /= w.x + w.y + w.z; vec3 q = wp * scale;
	vec3 c = texture(albedo, q.zy).rgb * w.x + texture(albedo, q.xz).rgb * w.y + texture(albedo, q.xy).rgb * w.z;
	vec3 a = (texture(normal_tex, q.zy).xyz * 2.0 - 1.0), b = (texture(normal_tex, q.xz).xyz * 2.0 - 1.0), d = (texture(normal_tex, q.xy).xyz * 2.0 - 1.0);
	vec3 N = normalize(n + vec3(0.0, a.y, a.x) * w.x + vec3(b.x, 0.0, b.y) * w.y + vec3(d.x, d.y, 0.0) * w.z);
	float m = smoothstep(0.55, 0.85, N.y + (vnoise(wp.xz * 1.7) - 0.5) * 0.5) * smoothstep(1.5, 6.0, wp.y) * smoothstep(190.0, 90.0, wp.y); c = mix(c, texture(moss, q.xz * 1.3).rgb * 0.9, m * 0.8);
	c *= mix(0.55, 1.0, COLOR.b) * mix(0.85, 1.1, vnoise(wp.xz / 3.0 + wp.y)); float wet = smoothstep(1.4, 0.4, wp.y); ALBEDO = c * mix(1.0, 0.5, wet); NORMAL = normalize((VIEW_MATRIX * vec4(N, 0.0)).xyz); ROUGHNESS = mix(0.88, 0.4, wet); SPECULAR = 0.3; AO = mix(0.4, 1.0, COLOR.b);
}
