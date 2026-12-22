shader_type spatial;
render_mode cull_disabled;
// UV = (x, height) rest position, UV2.x = forward
uniform vec3 color : source_color = vec3(0.8);
uniform float denim = 0.0;
uniform float under_jacket = 0.0;
uniform float cut = 2.0; // tucked under a top whose hem is at this height
void fragment() {
	float z = 1.0 - UV.y, f = UV2.x, x = abs(UV.x);
	if (z > cut) discard;
	if (under_jacket > 0.5 && z > mix(0.86, 0.985, smoothstep(-0.02, 0.04, f) * smoothstep(0.09, 0.05, x))) discard; // hidden by the coat, would poke through when seated
	vec3 c = color; float fade = clamp(fwidth(UV.x) * 900.0, 0.0, 1.0);
	c *= 1.0 + (1.0 - fade) * 0.10 * sin((UV.x + f + z) * 3600.0);
	c = mix(c, c * 1.35, denim * smoothstep(0.05, 0.0, abs(z - 0.62) - 0.06) * smoothstep(0.02, 0.07, f) * 0.6);
	c *= 1.0 - 0.35 * smoothstep(0.0035, 0.0015, abs(f + 0.01)) * smoothstep(0.03, 0.06, x); // side seam
	c *= 1.0 - 0.18 * smoothstep(0.004, 0.0, abs(z - 1.005)); // waistband
	ALBEDO = c; ROUGHNESS = 0.9; SPECULAR = 0.25;
}
