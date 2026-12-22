shader_type spatial;
render_mode cull_disabled;
uniform vec3 cloth : source_color; uniform vec3 trim : source_color;
uniform sampler2D quilt : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
void fragment() {
	float k = smoothstep(0.35, 0.65, COLOR.r);
	ALBEDO = mix(trim, cloth, k); ROUGHNESS = 0.88; SPECULAR = 0.2;
	RIM = 0.3; RIM_TINT = 0.8;
	NORMAL_MAP = texture(quilt, UV * 3.4).rgb; NORMAL_MAP_DEPTH = 0.8 * k;
}
