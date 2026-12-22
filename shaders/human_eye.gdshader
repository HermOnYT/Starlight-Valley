shader_type spatial;
uniform vec3 iris : source_color = vec3(0.20, 0.34, 0.42);
void fragment() {
	float r = length(UV - 0.5) * 2.0;
	vec3 c = mix(vec3(0.80, 0.77, 0.74), vec3(0.62, 0.50, 0.46), smoothstep(0.6, 1.0, r));
	float a = atan(UV.y - 0.5, UV.x - 0.5); vec3 ic = mix(iris * 1.35, iris * 0.6, smoothstep(0.18, 0.40, r)) * (0.85 + 0.15 * sin(a * 31.0));
	c = mix(c, ic, smoothstep(0.42, 0.39, r)); c = mix(c, vec3(0.03), smoothstep(0.05, 0.0, abs(r - 0.41)) * 0.7); c = mix(c, vec3(0.005), smoothstep(0.19, 0.16, r));
	ALBEDO = c; ROUGHNESS = 0.07; SPECULAR = 0.6;
}
