shader_type spatial;
// The eyeball also carries its lids, so people blink without extra geometry.
uniform vec3 iris : source_color = vec3(0.20, 0.34, 0.42);
uniform vec3 skin : source_color = vec3(0.80, 0.56, 0.44);
uniform vec3 lash : source_color = vec3(0.05, 0.03, 0.02);
uniform float phase = 0.0;
void fragment() {
	vec2 p = vec2(UV.x - 0.5, 0.5 - UV.y) * 2.0; float r = length(p);
	float t = mod(TIME + phase * 7.0, 3.7 + phase * 1.6); float blink = smoothstep(0.0, 0.07, t) * smoothstep(0.20, 0.10, t);
	float arc = 1.0 - pow(min(abs(p.x) / 0.74, 1.0), 2.2);
	float up = mix(mix(-0.06, 0.27, arc), -0.24, blink), lo = mix(-0.08, -0.31, arc);
	vec3 c = mix(vec3(0.74, 0.70, 0.67), vec3(0.55, 0.42, 0.38), smoothstep(0.35, 0.8, abs(p.x)));
	float a = atan(p.y, p.x); vec3 ic = mix(iris * 1.5, iris * 0.55, smoothstep(0.15, 0.33, r)) * (0.85 + 0.15 * sin(a * 31.0));
	c = mix(c, ic, smoothstep(0.345, 0.32, r)); c = mix(c, vec3(0.02), smoothstep(0.05, 0.0, abs(r - 0.335)) * 0.6); c = mix(c, vec3(0.004), smoothstep(0.155, 0.13, r));
	c *= mix(0.45, 1.0, smoothstep(0.0, 0.16, up - p.y));
	float lid = max(smoothstep(-0.02, 0.02, p.y - up), smoothstep(-0.02, 0.02, lo - p.y));
	vec3 lc = skin * vec3(0.94, 0.84, 0.80); lc = mix(lc, lc * 0.72, smoothstep(0.05, 0.0, abs(p.y - up - 0.24)) * 0.7);
	lc = mix(lc, lash, smoothstep(0.10, 0.02, p.y - up) * step(up, p.y)); lc = mix(lc, skin * vec3(0.75, 0.5, 0.45), smoothstep(0.08, 0.0, lo - p.y) * step(p.y, lo));
	ALBEDO = mix(c, lc, lid); ROUGHNESS = mix(0.07, 0.55, lid); SPECULAR = mix(0.6, 0.35, lid);
}
