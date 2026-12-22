shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx, alpha_to_coverage;
// COLOR = tip weight, phase, tint
uniform sampler2D strands : filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 root : source_color = vec3(0.03, 0.02, 0.015);
uniform vec3 tip : source_color = vec3(0.06, 0.04, 0.03);
uniform float streak = 0.35;
uniform float wind = 0.35;
uniform vec3 drag = vec3(0.0); // model-space push from movement
varying float tipw;

void vertex() {
	float w = COLOR.r * COLOR.r; float ph = COLOR.g * 6.2831;
	vec3 g = vec3(sin(TIME * 2.1 + ph + VERTEX.y * 3.0), 0.25 * sin(TIME * 2.7 + ph), cos(TIME * 1.6 + ph + VERTEX.z * 2.0));
	VERTEX += g * w * (0.012 + 0.030 * wind) + drag * w * (0.6 + 0.4 * sin(TIME * 7.0 + ph));
	tipw = COLOR.r;
}

void fragment() {
	vec4 t = texture(strands, UV);
	vec3 c = mix(root, tip, smoothstep(0.1, 0.95, tipw + (t.g - 0.5) * 0.35));
	c *= mix(1.0, 0.45 + 1.15 * t.r, streak + 0.35);
	c *= 0.80 + 0.4 * COLOR.b;
	c *= mix(0.45, 1.0, smoothstep(0.0, 0.18, tipw));
	ALBEDO = c;
	ROUGHNESS = 0.42 + 0.25 * t.g; SPECULAR = 0.35;
	ANISOTROPY = 0.75; ANISOTROPY_FLOW = vec2(0.0, 1.0);
	float mip = textureQueryLod(strands, UV).x;
	ALPHA = clamp(t.a * (1.0 + mip * 0.35), 0.0, 1.0);
	ALPHA_SCISSOR_THRESHOLD = 0.42;
	ALPHA_ANTIALIASING_EDGE = 0.3; ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(strands, 0));
	BACKLIGHT = c * 0.5;
	AO = mix(0.55, 1.0, t.b);
	NORMAL = normalize(vec3(NORMAL.xy, abs(NORMAL.z) + 0.15)); // cards share the sculpt's normals: keep them facing the viewer
}
