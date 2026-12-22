shader_type spatial;
render_mode cull_disabled, diffuse_burley, alpha_to_coverage;
#include "world.gdshaderinc"
// Distant trees: one upright card per tree, turned to the camera. INSTANCE_CUSTOM = layer, width, height, mirror
uniform sampler2DArray trees : source_color, filter_linear_mipmap, repeat_disable;
varying flat float layer; varying flat float rnd; varying float vy;
void vertex() {
	vec3 o = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz; float s = length(MODEL_MATRIX[1].xyz); rnd = hash12(floor(o.xz * 3.0)); layer = INSTANCE_CUSTOM.r;
	vec3 to = CAMERA_POSITION_WORLD - o; float d = length(to.xz); vec3 z = normalize(vec3(to.x, 0.0, to.z)); vec3 x = vec3(z.z, 0.0, -z.x);
	vec3 w = o + x * VERTEX.x * INSTANCE_CUSTOM.g * s * (rnd > 0.5 ? 1.0 : -1.0) + vec3(0.0, VERTEX.y * INSTANCE_CUSTOM.b * s, 0.0); if (d < tree_range + rnd * 10.0 - 3.0) w = o;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz; vec3 n = normalize(x * VERTEX.x * 0.0 + x * (UV.x - 0.5) * 1.6 * (rnd > 0.5 ? 1.0 : -1.0) + z * 0.7 + vec3(0.0, 0.9 - UV.y * 0.7, 0.0)); NORMAL = normalize(inverse(mat3(MODEL_MATRIX)) * n * s); vy = 1.0 - UV.y;
}
void fragment() {
	vec4 a = texture(trees, vec3(UV, layer)); float mip = textureQueryLod(trees, UV).x; ALPHA = clamp(a.a * (1.0 + max(mip, 0.0) * 0.35), 0.0, 1.0); ALPHA_SCISSOR_THRESHOLD = 0.45; ALPHA_ANTIALIASING_EDGE = 0.25; ALPHA_TEXTURE_COORDINATE = UV * vec2(textureSize(trees, 0).xy);
	ALBEDO = a.rgb * 0.82 * mix(vec3(0.90, 0.96, 0.85), vec3(1.10, 1.04, 0.85), rnd); ROUGHNESS = 0.8; SPECULAR = 0.15; BACKLIGHT = ALBEDO * 0.35; if (!FRONT_FACING) NORMAL = -NORMAL; AO = mix(0.5, 1.0, vy); AO_LIGHT_AFFECT = 0.3;
}
