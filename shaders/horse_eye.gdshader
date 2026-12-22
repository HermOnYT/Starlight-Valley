shader_type spatial;
uniform vec3 iris : source_color = vec3(0.16, 0.07, 0.025);
void fragment() {
	vec2 p = (UV - 0.5) * 2.0; float r = length(p);
	float pupil = smoothstep(1.05, 0.9, length(p / vec2(0.40, 0.26)));
	float ang = atan(p.y, p.x); float fib = 0.75 + 0.25 * sin(ang * 46.0 + r * 9.0) * sin(ang * 17.0);
	vec3 c = mix(iris * 1.6, iris * 0.7, smoothstep(0.25, 0.72, r)) * fib;
	c = mix(c, vec3(0.006, 0.006, 0.012), pupil);
	c = mix(c, vec3(0.02, 0.012, 0.01), smoothstep(0.70, 0.80, r));
	c = mix(c, vec3(0.30, 0.24, 0.21), smoothstep(0.92, 1.0, r) * 0.5);
	ALBEDO = c; ROUGHNESS = 0.06; SPECULAR = 0.7; CLEARCOAT = 1.0; CLEARCOAT_ROUGHNESS = 0.02;
}
