shader_type sky;
uniform vec3 top : source_color; uniform vec3 horizon : source_color; uniform vec3 ground : source_color; uniform vec3 sun_col : source_color;
uniform vec3 sun_dir = vec3(0, 1, 0); uniform float night = 0.0; uniform float cover = 0.45; uniform float t = 0.0;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable;
float fbm(vec2 p) { return texture(noise, p).r * 0.55 + texture(noise, p * 2.13 + 0.3).r * 0.27 + texture(noise, p * 4.4 + 0.7).r * 0.18; }
float h21(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
void sky() {
	vec3 d = EYEDIR; float h = max(d.y, 0.0); float mu = max(dot(d, sun_dir), 0.0);
	vec3 c = mix(horizon, top, pow(smoothstep(0.0, 0.75, h), 0.62)); c += sun_col * (pow(mu, 6.0) * 0.14 + pow(mu, 48.0) * 0.30) * smoothstep(-0.12, 0.05, sun_dir.y);
	if (night > 0.01) { vec2 q = d.xz / (abs(d.y) + 0.35) * 46.0; vec2 id = floor(q), f = fract(q) - 0.5; float r = h21(id); vec2 o = (vec2(h21(id + 3.1), h21(id + 7.7)) - 0.5) * 0.6; vec2 e = abs(f - o); float st = smoothstep(0.985 - 0.05 * 1.0, 1.0, r) * (smoothstep(0.07, 0.0, length(e)) + smoothstep(0.16, 0.0, e.x + e.y * 7.0) * 0.5 + smoothstep(0.16, 0.0, e.y + e.x * 7.0) * 0.5);
		c += vec3(0.85, 0.92, 1.0) * st * night * smoothstep(0.0, 0.25, h) * (0.7 + 0.3 * sin(t * 40.0 + r * 90.0)); float mw = fbm(d.xz * 0.35 + d.y * 0.2); c += vec3(0.05, 0.06, 0.10) * night * smoothstep(0.35, 0.0, abs(dot(d, normalize(vec3(0.6, 0.35, -0.7))))) * mw * 1.4;
		vec3 md = normalize(vec3(-sun_dir.x, max(0.25, -sun_dir.y), -sun_dir.z)); float m = dot(d, md); c += vec3(0.95, 0.95, 0.85) * night * (smoothstep(0.99965, 0.9998, m) * (0.75 + 0.35 * fbm(d.xz * 9.0)) + pow(max(m, 0.0), 300.0) * 0.12); }
	if (d.y > 0.01) { vec2 p = d.xz / (d.y + 0.14) * 0.085 + vec2(t * 0.006, t * 0.002); float n = fbm(p); float dens = smoothstep(1.0 - cover, 1.0 - cover + 0.24, n + 0.10) * smoothstep(0.015, 0.16, d.y); float lit = clamp((n - fbm(p + sun_dir.xz * 0.018)) * 5.0 + 0.62, 0.0, 1.0);
		vec3 cl = mix(mix(top, horizon, 0.6) * 0.72, sun_col * 0.85 + horizon * 0.42, lit) * mix(1.0, 0.16, night); cl += sun_col * pow(mu, 9.0) * 0.45 * (1.0 - dens * 0.6); c = mix(c, cl, dens * 0.92); }
	if (!AT_CUBEMAP_PASS) c += sun_col * 14.0 * smoothstep(0.99985, 0.99995, dot(d, sun_dir)) * smoothstep(-0.03, 0.02, d.y);
	COLOR = mix(c, ground, smoothstep(0.0, -0.06, d.y));
}
