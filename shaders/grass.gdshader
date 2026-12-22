shader_type spatial;
render_mode cull_disabled, diffuse_burley;
#include "world.gdshaderinc"
// One tile mesh of tufts is reused all over; every tuft finds its own height, density, colour and lean from the world maps.
uniform float far_fade = 34.0;
uniform float near_fade = 0.0;
uniform float tall = 1.0;
varying vec3 tint; varying float tipv; varying float shade;

void vertex() {
	vec4 inst = MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0); vec2 p = inst.xz; float r = hash12(floor(p * 13.7)); float r2 = hash12(floor(p * 9.1) + 7.0);
	vec2 muv = map_uv(p); vec4 A = textureLod(splat_a, muv, 0.0), B = textureLod(splat_b, muv, 0.0), info = textureLod(ground_info, muv, 1.0);
	float dens = B.a; float d = distance(p, CAMERA_POSITION_WORLD.xz); float keep = step(r, dens * 1.05) * smoothstep(far_fade, far_fade * 0.72, d + r2 * far_fade * 0.12) * (near_fade > 0.0 ? smoothstep(near_fade * 0.75, near_fade, d + r2 * 3.0) : 1.0);
	float patchy = vnoise(p / 5.0); float hgt = tall * mix(0.55, 1.25, patchy) * mix(0.75, 1.2, r2) * mix(1.0, 1.25, B.g) * mix(0.6, 1.0, dens) * keep;
	float a = r2 * 6.2831; mat2 R = mat2(vec2(cos(a), sin(a)), vec2(-sin(a), cos(a)));
	vec3 v = VERTEX; v.xz = R * v.xz * mix(0.8, 1.0, keep) * step(0.01, keep); float t = UV2.y; v.y *= hgt;
	vec3 wnd = wind_at(p + v.xz, TIME); v.xz += wnd.xz * t * t * 0.26 * hgt; v.y -= length(wnd.xz) * t * t * 0.06 * hgt;
	vec2 away = p + v.xz - hero_pos.xz; float hd = length(away); float push = smoothstep(1.3, 0.3, hd) * step(abs(hero_pos.y - ground_height(p)), 1.5); v.xz += normalize(away + 0.001) * push * t * 0.35; v.y *= 1.0 - 0.55 * push;
	float gh = ground_height(p + v.xz * 0.6); vec3 N = ground_normal(info);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p.x + v.x, gh + v.y - 0.02, p.y + v.z, 1.0)).xyz;
	NORMAL = normalize(N * 1.6 + vec3(v.x, 0.0, v.z) * 0.5); tipv = t; vec3 mt = meadow_tint(p);
	tint = mix(vec3(0.118, 0.198, 0.056), vec3(0.300, 0.285, 0.115), clamp(B.g * 0.85 + (r2 - 0.5) * 0.25, 0.0, 1.0)) * mt * mix(0.85, 1.15, r); tint = mix(tint, tint * vec3(0.7, 0.85, 0.7), info.b * 0.6);
}
void fragment() {
	vec3 c = tint * mix(0.50, 1.35, smoothstep(0.0, 1.0, tipv)); c = mix(c, c * vec3(1.18, 1.08, 0.72), smoothstep(0.6, 1.0, tipv) * 0.6);
	ALBEDO = c; ROUGHNESS = 0.72; SPECULAR = 0.22; BACKLIGHT = c * 0.75 * tipv; AO = mix(0.6, 1.0, tipv); AO_LIGHT_AFFECT = 0.5;
	if (!FRONT_FACING) NORMAL = -NORMAL;
}
