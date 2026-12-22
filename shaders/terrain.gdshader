shader_type spatial;
render_mode diffuse_burley;
#include "world.gdshaderinc"
// Quadtree patches (CDLOD): each instance is a 32x32 grid scaled to its node; vertices slide onto the coarser grid before a level changes.
uniform sampler2DArray albedo_set : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray normal_set : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2DArray orm_set : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 lod_origin;
const float SCALE[8] = float[](0.36, 0.33, 0.30, 0.42, 0.68, 0.30, 0.16, 0.45);
varying vec3 wpos;

void vertex() {
	float size = MODEL_MATRIX[0].x; float range = INSTANCE_CUSTOM.r; // node size in metres, distance at which it is fully morphed
	vec2 g = VERTEX.xz * 32.0; vec2 w = MODEL_MATRIX[3].xz + VERTEX.xz * size; float h = ground_height(w);
	float d = distance(vec3(w.x, h, w.y), lod_origin); float k = clamp((d / range - 0.62) / 0.30, 0.0, 1.0);
	g -= fract(g * 0.5) * 2.0 * k; w = MODEL_MATRIX[3].xz + g / 32.0 * size; h = ground_height(w);
	wpos = vec3(w.x, h, w.y); VERTEX = vec3(g.x / 32.0, h - MODEL_MATRIX[3].y, g.y / 32.0);
}

void layer(int i, vec2 uv, vec2 dx, vec2 dy, float w, inout vec4 alb, inout vec3 nrm, inout vec2 orm, inout float sum) {
	vec3 a = textureGrad(albedo_set, vec3(uv, float(i)), dx, dy).rgb; vec3 o = textureGrad(orm_set, vec3(uv, float(i)), dx, dy).rgb;
	float hgt = dot(a, vec3(0.5)) * 0.6 + o.r * 0.5; w *= pow(clamp(hgt, 0.05, 1.0), 2.0 * (1.0 - w) + 0.2);
	alb += vec4(a, 1.0) * w; nrm += (textureGrad(normal_set, vec3(uv, float(i)), dx, dy).xyz * 2.0 - 1.0) * w; orm += o.rg * w; sum += w;
}

void fragment() {
	vec2 p = wpos.xz, muv = map_uv(p); vec4 A = texture(splat_a, muv), B = texture(splat_b, muv), info = texture(ground_info, muv);
	vec3 N = ground_normal(info); float dist = length(VERTEX); vec2 dx = dFdx(p), dy = dFdy(p);
	float rock = clamp(B.b + smoothstep(0.80, 0.66, N.y) * (1.0 - A.r), 0.0, 1.0);
	float w[8]; float rest = 1.0;
	w[6] = rock; rest *= 1.0 - rock; w[7] = A.a * rest; rest *= 1.0 - A.a; w[4] = A.g * rest; rest *= 1.0 - A.g; w[3] = A.r * rest; rest *= 1.0 - A.r;
	w[5] = A.b * rest; rest *= 1.0 - A.b; w[2] = B.r * rest; rest *= 1.0 - B.r; w[1] = B.g * rest; w[0] = rest * (1.0 - B.g);
	vec4 alb = vec4(0.0); vec3 nm = vec3(0.0); vec2 orm = vec2(0.0); float sum = 0.0; float far = smoothstep(25.0, 90.0, dist);
	for (int i = 0; i < 6; i++) if (w[i] > 0.02) {
		vec2 uv = p * SCALE[i]; layer(i, uv, dx * SCALE[i], dy * SCALE[i], w[i] * (1.0 - far * 0.65), alb, nm, orm, sum);
		if (far > 0.01) layer(i, uv.yx * 0.19 + 0.37, dy.yx * SCALE[i] * 0.19, dx.yx * SCALE[i] * 0.19, w[i] * far * 0.65, alb, nm, orm, sum);
	}
	if (w[7] > 0.02) layer(7, p * SCALE[7], dx * SCALE[7], dy * SCALE[7], w[7], alb, nm, orm, sum);
	if (w[6] > 0.02) { // cliffs are projected from the side
		vec3 q = wpos * SCALE[6]; vec3 qx = dFdx(q), qy = dFdy(q); vec3 tw = pow(abs(N), vec3(5.0)); tw /= tw.x + tw.y + tw.z;
		if (tw.x > 0.05) layer(6, q.zy, qx.zy, qy.zy, w[6] * tw.x, alb, nm, orm, sum);
		if (tw.y > 0.05) layer(6, q.xz, qx.xz, qy.xz, w[6] * tw.y, alb, nm, orm, sum);
		if (tw.z > 0.05) layer(6, q.xy, qx.xy, qy.xy, w[6] * tw.z, alb, nm, orm, sum);
	}
	vec3 c = alb.rgb / sum; nm /= sum; orm /= sum; vec3 mt = meadow_tint(p); float green = clamp(w[0] + w[1] * 0.8, 0.0, 1.0);
	c *= mix(vec3(mix(0.88, 1.1, vnoise(p / 11.0))), mt, green);
	c = mix(c, c * vec3(0.52, 0.66, 0.40), green * B.a); // shaded soil between the blades
	c *= mix(vec3(1.0), vec3(0.74, 0.90, 0.56), green * B.a * smoothstep(14.0, 60.0, dist)); // stand in for blades beyond the grass ring
	float wet = smoothstep(0.55, 1.0, info.a) * (1.0 - rock * 0.4) + smoothstep(1.1, 0.3, wpos.y); wet = clamp(wet, 0.0, 1.0);
	c *= mix(1.0, 0.58, wet * 0.8); // damp banks and shoreline
	vec3 Nd = normalize(N + (vec3(nm.x, 0.0, -nm.y)) * mix(1.1, 0.45, smoothstep(10.0, 120.0, dist)));
	ALBEDO = c; NORMAL = normalize((VIEW_MATRIX * vec4(Nd, 0.0)).xyz); ROUGHNESS = mix(clamp(orm.y, 0.55, 1.0), 0.35, wet * 0.7); SPECULAR = mix(0.3, 0.05, green);
	AO = orm.x * mix(1.0, 0.72, w[2]); AO_LIGHT_AFFECT = 0.25;
}
