shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx;
// UV = rest position (forward, height) in metres, UV2 = (lateral, region). COLOR = AO, dark points, bare skin, outer-ear.
uniform sampler2D coat_maps : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D ticking : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D fur_normal : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 body : source_color = vec3(0.36, 0.15, 0.06);
uniform vec3 shade : source_color = vec3(0.20, 0.07, 0.03); // topline / muscle shading
uniform vec3 light : source_color = vec3(0.50, 0.26, 0.12); // belly, flanks, muzzle sides
uniform vec3 points : source_color = vec3(0.02, 0.015, 0.012);
uniform float points_amount = 1.0;
uniform vec3 white : source_color = vec3(0.86, 0.83, 0.78);
uniform vec3 skin : source_color = vec3(0.07, 0.055, 0.05);
uniform float dapple = 0.0;
uniform float patches = 0.0;     // 0 none .. 1 mostly white
uniform float roan = 0.0;
uniform float leopard = 0.0;     // spotted blanket reach, 1 = whole body
uniform float grey_out = 0.0;
uniform vec4 socks = vec4(0.0);  // FL FR HL HR heights in metres
uniform float blaze = 0.0;       // 0 none, .25 star, .5 stripe, .75 blaze, 1 bald
uniform vec2 seed = vec2(0.0);
uniform vec2 poll_pos; uniform vec2 head_dir; uniform float head_len = 0.6; uniform float scale = 1.0;
uniform float dirt : hint_range(0, 1) = 0.0;
uniform float wet : hint_range(0, 1) = 0.0;
uniform float gloss : hint_range(0, 1) = 0.6;

void fragment() {
	float f = UV.x, z = 1.0 - UV.y, x = UV2.x, region = 1.0 - UV2.y;
	float s = 1.0 / scale;
	float ao = COLOR.r;
	vec2 bp = vec2(f, z - abs(x));
	float leg = 1.0 - smoothstep(0.72, 1.0, z * s);
	vec4 m0 = texture(coat_maps, bp * 2.6);
	vec4 m1 = texture(coat_maps, bp.yx * 2.6);
	float fur = mix(m0.r, m1.r, leg);
	vec2 dw = (vec2(textureLod(coat_maps, bp * 1.3, 2.0).b, textureLod(coat_maps, bp.yx * 1.3 + 0.4, 2.0).b) - 0.5) * 0.10;
	float dap = textureLod(coat_maps, (bp + dw + seed) * 1.75, max(textureQueryLod(coat_maps, bp * 1.75).x, 2.0)).g;
	dap = smoothstep(0.02, 0.9, dap) * smoothstep(0.30, 0.62, textureLod(coat_maps, bp * 0.7 + seed, 3.0).b);
	vec2 pp = vec2(f * 0.42, z * 0.42 + x * 0.55) + seed;
	float patch_n = texture(coat_maps, pp).b + (texture(coat_maps, pp * 4.0).b - 0.5) * 0.16;
	float spot = texture(coat_maps, (vec2(f, z + x * 0.8) + seed) * 0.62).a;
	float tick = texture(ticking, bp * 5.0).r;

	// base coat: darker topline, lighter belly and flanks
	float top = smoothstep(1.15, 1.62, z * s) * (1.0 - smoothstep(0.5, 0.9, f * s));
	float belly = smoothstep(1.18, 0.86, z * s) * (1.0 - leg);
	vec3 c = mix(body, shade, clamp(top * 0.55 + (1.0 - ao) * 0.6, 0.0, 1.0));
	c = mix(c, light, belly * 0.55 + COLOR.b * 0.25);
	c *= 0.86 + 0.28 * fur;
	// dapples fade towards legs and neck
	float dz = smoothstep(0.75, 1.05, z * s) * (1.0 - smoothstep(0.75, 1.1, f * s));
	c = mix(c, light * 1.12, dapple * dap * dz * 0.62);
	c = mix(c, shade, dapple * (1.0 - dap) * dz * 0.22);
	// dark points
	float pt = clamp(COLOR.g * points_amount, 0.0, 1.0);
	c = mix(c, points, pt);
	c = mix(c, vec3(dot(c, vec3(0.35, 0.5, 0.15))) * vec3(1.0, 0.98, 0.95), grey_out * (1.0 - pt));

	// --- white patterns -------------------------------------------------
	float wm = 0.0, pink = 0.0;
	wm = max(wm, roan * step(0.60, tick + 0.22 * fur) * (1.0 - pt * 0.9) * smoothstep(0.1, 0.35, z * s) * (1.0 - smoothstep(0.9, 1.25, f * s) * 0.8));
	if (patches > 0.0) { float e = 0.72 - patches * 0.40; wm = max(wm, smoothstep(e, e + 0.02, patch_n + 0.10 * (1.0 - smoothstep(0.2, 0.7, z * s)))); }
	if (leopard > 0.0) {
		float reach = smoothstep(-0.9 + leopard * 2.4, -1.25 + leopard * 2.4, f * s + (patch_n - 0.5) * 0.9) * smoothstep(0.55, 0.85, z * s + (patch_n - 0.5) * 0.5);
		wm = max(wm, reach); c = mix(c, points * 0.6 + body * 0.35, reach * spot); wm = mix(wm, 0.0, reach * spot);
	}
	float edge = (texture(coat_maps, bp * 3.1 + 0.3).b - 0.5) * 0.10 + (fur - 0.5) * 0.045;
	float sh = f > 0.0 ? (x > 0.0 ? socks.x : socks.y) : (x > 0.0 ? socks.z : socks.w);
	if (sh > 0.0 && z * s < 0.75) wm = max(wm, 1.0 - smoothstep(sh - 0.012, sh + 0.012, z * s + edge));
	// face marking along the head axis
	vec2 hp = vec2(f, z) - poll_pos; float ht = dot(hp, head_dir) / head_len; float hv = dot(hp, vec2(-head_dir.y, head_dir.x)) * s;
	if (blaze > 0.0 && ht > 0.0 && hp.x > 0.0) {
		float w = 0.0;
		if (blaze < 0.3) w = 0.030 * (1.0 - smoothstep(0.045, 0.085, abs(ht - 0.27)));
		else if (blaze < 0.6) w = 0.014 * smoothstep(0.14, 0.24, ht) + 0.012 * smoothstep(0.7, 0.9, ht);
		else if (blaze < 0.9) w = mix(0.030, 0.021, smoothstep(0.28, 0.55, ht)) * smoothstep(0.08, 0.2, ht) + 0.014 * smoothstep(0.72, 0.95, ht);
		else w = mix(0.045, 0.062, smoothstep(0.1, 0.4, ht)) * smoothstep(0.05, 0.15, ht);
		w += edge * 0.35 * step(0.001, w);
		float bz = (1.0 - smoothstep(w - 0.004, w + 0.004, abs(x) * s)) * step(-0.01, hv) * step(0.001, w);
		wm = max(wm, bz); pink = bz * smoothstep(0.84, 0.93, ht);
	}
	c = mix(c, white * (0.88 + 0.2 * fur), wm);
	// bare skin: muzzle, eyelids, nostrils
	vec3 sk = mix(skin, vec3(0.62, 0.36, 0.32), pink);
	c = mix(c, sk, COLOR.b * mix(0.75, 0.9, pink));
	float rough = mix(0.62, 0.40, gloss) + 0.12 * (1.0 - fur) + wm * 0.10;
	float hoof = step(0.5, region) * step(region, 1.5);
	if (hoof > 0.5) {
		float ring = 0.5 + 0.5 * sin(z * 420.0 + fur * 5.0);
		vec3 hc = mix(vec3(0.10, 0.085, 0.07), vec3(0.46, 0.36, 0.25), wm);
		c = hc * (0.8 + 0.18 * ring + 0.25 * (fur - 0.5)); rough = 0.45;
	}
	if (region > 1.5) c = mix(c, mix(shade, vec3(0.45, 0.33, 0.26), 0.35), 0.6) * mix(0.45, 1.0, ao);
	// grooming state
	float mud = texture(coat_maps, bp * 0.9 + 0.17).b + (tick - 0.5) * 0.3;
	float low = 1.0 - smoothstep(0.25, 1.2, z * s);
	float dm = smoothstep(0.62, 0.42, mud) * smoothstep(0.0, 1.0, dirt * (0.45 + low * 1.1)) ;
	c = mix(c, vec3(0.20, 0.145, 0.09) * (0.8 + 0.4 * tick), clamp(dm, 0.0, 0.85)); rough = mix(rough, 0.92, dm);
	c *= mix(1.0, 0.62, wet); rough = mix(rough, 0.22, wet);

	ALBEDO = c * mix(0.62, 1.0, ao);
	AO = ao; AO_LIGHT_AFFECT = 0.35;
	ROUGHNESS = rough; SPECULAR = 0.38;
	RIM = 0.22 * (1.0 - dirt); RIM_TINT = 0.75;
	NORMAL_MAP = mix(texture(fur_normal, bp * 3.2).rgb, texture(fur_normal, bp.yx * 3.2).rgb, leg);
	NORMAL_MAP_DEPTH = hoof > 0.5 ? 0.2 : 0.16;
}
