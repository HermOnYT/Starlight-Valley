shader_type spatial;
// UV = (x, height) rest position, UV2.x = forward
uniform vec3 tone : source_color = vec3(0.80, 0.56, 0.44);
uniform vec3 brow : source_color = vec3(0.10, 0.06, 0.04);
uniform vec3 lips : source_color = vec3(0.66, 0.32, 0.29);
uniform float beard = 0.0;
uniform float freckles = 0.0;
float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 43758.5); }
void fragment() {
	float x = abs(UV.x), z = 1.0 - UV.y, f = UV2.x;
	vec3 c = tone; float face = smoothstep(0.02, 0.05, f) * smoothstep(1.49, 1.50, z);
	c = mix(c, c * vec3(1.05, 0.78, 0.74), face * (smoothstep(0.026, 0.0, length(vec2(x - 0.044, (z - 1.578) * 1.2))) * 0.55 + smoothstep(0.016, 0.0, length(vec2(x, z - 1.577))) * 0.45));
	// brows: tapered arcs
	float bx = (x - 0.0155) / 0.031; float by = 1.6262 + 0.0060 * sin(clamp(bx, 0.0, 1.0) * 2.3) - 0.0030 * bx;
	float bw = mix(0.0030, 0.0010, clamp(bx, 0.0, 1.0)); float b = smoothstep(bw, bw * 0.4, abs(z - by)) * step(0.0, bx) * smoothstep(1.05, 0.9, bx) * face;
	c = mix(c, brow, b * (0.70 + 0.25 * sin(x * 5200.0 + z * 3000.0)));
	// lash line around the lids
	vec2 e = vec2((x - 0.0305) / 0.0172, (z - 1.6100) / 0.0108); float er = length(e);
	c = mix(c, brow * 0.6, face * smoothstep(1.16, 1.02, er) * (0.25 + 0.65 * smoothstep(-0.1, 0.4, e.y)));
	c = mix(c, c * vec3(0.90, 0.80, 0.78), face * smoothstep(1.9, 1.1, er) * 0.5);
	// lips
	float lx = x / 0.0235; float up = 1.5502 + 0.0072 * (1.0 - lx * lx) - 0.0018 * smoothstep(0.25, 0.0, lx); float lo = 1.5502 - 0.0092 * (1.0 - lx * lx);
	float lp = smoothstep(0.0008, -0.0004, z - up) * smoothstep(-0.0008, 0.0004, z - lo) * step(lx, 1.0) * step(0.07, f); c = mix(c, lips, lp * 0.72);
	float bd = beard * smoothstep(1.575, 1.555, z) * smoothstep(1.49, 1.515, z) * step(0.0, f) * (1.0 - lp) * (0.75 + 0.25 * hash(floor(UV * 1400.0))); c = mix(c, brow, bd * 0.8);
	c = mix(c, c * vec3(0.80, 0.62, 0.50), freckles * face * step(0.90, hash(floor(vec2(UV.x, z) * 420.0))) * smoothstep(0.03, 0.0, abs(z - 1.585)) * 0.6);
	ALBEDO = c; ROUGHNESS = mix(0.55, 0.34, lp); SPECULAR = 0.4; SSS_STRENGTH = 0.12; RIM = 0.12; RIM_TINT = 0.7;
}
