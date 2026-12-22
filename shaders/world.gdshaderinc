// Shared lookups into the baked world maps (1 texel = 1 m, 2048 m square, origin in the middle).
global uniform sampler2D height_map : filter_linear, repeat_disable;
global uniform sampler2D splat_a : filter_linear_mipmap, repeat_disable;     // dirt, cobble, sand, arena
global uniform sampler2D splat_b : filter_linear_mipmap, repeat_disable;     // forest floor, dry meadow, rock, grass density
global uniform sampler2D ground_info : filter_linear_mipmap, repeat_disable; // normal.x, normal.z, forest shade, near water
global uniform float wind_strength;
global uniform vec3 hero_pos;
global uniform float tree_range;

float ground_height(vec2 p) { return textureLod(height_map, (p + 1024.5) / 2049.0, 0.0).r; }
vec2 map_uv(vec2 p) { return (p + 1024.5) / 2048.0; }
vec3 ground_normal(vec4 info) { vec2 n = info.xy * 2.0 - 1.0; return normalize(vec3(n.x, sqrt(max(0.02, 1.0 - dot(n, n))), n.y)); }
float hash12(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float vnoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y); }
// large-scale colour drift so meadows never look tiled; ground and grass blades share it
vec3 meadow_tint(vec2 p) {
	float a = vnoise(p / 83.0), b = vnoise(p / 21.0 + 9.0), c = vnoise(p / 6.5 + 31.0);
	vec3 t = mix(vec3(0.86, 0.98, 0.80), vec3(1.08, 1.03, 0.86), a); t *= mix(0.86, 1.12, b); return t * mix(0.94, 1.06, c);
}
vec3 wind_at(vec2 p, float t) {
	float gust = vnoise(p / 17.0 - vec2(t * 0.55, t * 0.2)); float flutter = sin(t * 3.1 + p.x * 0.9 + p.y * 0.7) * 0.25;
	return vec3(0.9, 0.0, 0.43) * (gust * gust * 1.4 + flutter * gust + 0.12) * wind_strength;
}
