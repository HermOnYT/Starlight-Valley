class_name SkyCycle
extends Node3D
## Sun, sky, fog and exposure for the time of day, with a different mood per region.

const DAY_MINUTES := 26.0
# sun height -> [sun colour, sun energy, zenith, horizon, ambient energy, fog density x1000]
const KEYS := [
	[-0.35, Color("9ab8f2"), 1.15, Color("0f1b42"), Color("2b4170"), 3.6, 0.55],
	[-0.08, Color("b094c4"), 0.85, Color("33468a"), Color("d08e7e"), 3.3, 0.9],
	[0.04, Color("ffb27c"), 0.95, Color("416bb0"), Color("ffc08a"), 1.15, 1.0],
	[0.20, Color("ffd0a0"), 1.65, Color("3b6fb4"), Color("f3cf9f"), 0.95, 0.95],
	[0.45, Color("ffe6c4"), 2.05, Color("2f6fc0"), Color("b9d3e6"), 0.95, 0.55],
	[1.00, Color("fff2dc"), 2.20, Color("2a68bd"), Color("a9cbe6"), 1.0, 0.45],
]
var hour := 9.5
var running := true
var env := Environment.new()
var sun := DirectionalLight3D.new()
var region_fog := 1.0
var region_tint := Color.WHITE
var night := 0.0
var _mat := ShaderMaterial.new()
var _refresh := 0.0


func _ready() -> void:
	_mat.shader = preload("res://shaders/sky.gdshader")
	_mat.set_shader_parameter("noise", preload("res://assets/textures/clouds.png"))
	var sky := Sky.new()
	sky.sky_material = _mat
	sky.radiance_size = Sky.RADIANCE_SIZE_128
	sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.tonemap_exposure = 1.22
	env.tonemap_agx_contrast = 1.42
	env.glow_enabled = true
	env.glow_intensity = 0.35
	env.glow_bloom = 0.03
	env.glow_hdr_threshold = 1.1
	env.fog_enabled = true
	env.fog_aerial_perspective = 0.55
	env.fog_sky_affect = 0.0
	env.fog_sun_scatter = 0.18
	env.ssao_enabled = true
	env.ssao_radius = 1.2
	env.ssao_intensity = 1.8
	env.adjustment_enabled = true
	env.adjustment_saturation = 1.06
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 190.0
	sun.directional_shadow_split_1 = 0.06
	sun.directional_shadow_split_2 = 0.17
	sun.directional_shadow_split_3 = 0.42
	sun.directional_shadow_blend_splits = true
	sun.shadow_bias = 0.04
	sun.shadow_normal_bias = 1.4
	sun.shadow_blur = 1.1
	sun.light_angular_distance = 0.4
	add_child(sun)
	apply()


func _process(delta: float) -> void:
	if running:
		hour = fposmod(hour + delta * 24.0 / (DAY_MINUTES * 60.0) * (1.0 + night), 24.0)
	_refresh -= delta
	if _refresh <= 0.0:
		_refresh = 0.05
		apply()


func apply() -> void:
	# 6:00 sunrise in the east, 19:00-ish golden hour, a sun that never climbs straight overhead
	var a := (hour - 6.0) / 24.0 * TAU
	var dir := Vector3(cos(a), sin(a) * 0.86 + 0.06, 0.52).normalized()
	var h := dir.y
	var i := 0
	while i < KEYS.size() - 2 and h > KEYS[i + 1][0]:
		i += 1
	var t := clampf((h - KEYS[i][0]) / (KEYS[i + 1][0] - KEYS[i][0]), 0.0, 1.0)
	var mix_ := func(k: int) -> Variant: return lerp(KEYS[i][k], KEYS[i + 1][k], t)
	night = smoothstep(0.02, -0.18, h)
	var horizon: Color = mix_.call(3)
	var col: Color = mix_.call(1)
	var moon := h < -0.06
	var ld := Vector3(-dir.x, maxf(0.35, -dir.y), -dir.z).normalized() if moon else Vector3(dir.x, maxf(dir.y, 0.05), dir.z).normalized()
	sun.look_at_from_position(ld * 10.0, Vector3.ZERO, Vector3.UP)
	sun.light_color = col
	sun.light_energy = float(mix_.call(2)) * smoothstep(0.0, 0.05, absf(h + 0.06))
	_mat.set_shader_parameter("top", mix_.call(3))
	horizon = mix_.call(4)
	_mat.set_shader_parameter("horizon", horizon)
	_mat.set_shader_parameter("ground", horizon.darkened(0.45))
	_mat.set_shader_parameter("sun_col", col * smoothstep(-0.12, 0.02, h))
	_mat.set_shader_parameter("sun_dir", dir)
	_mat.set_shader_parameter("night", night)
	_mat.set_shader_parameter("t", hour * 60.0 / 4.0)
	env.ambient_light_energy = float(mix_.call(5)) * 1.45
	env.ambient_light_color = (mix_.call(3) as Color).lerp(horizon, 0.35)
	env.ambient_light_sky_contribution = lerpf(1.0, 0.25, smoothstep(0.10, -0.10, h))
	env.fog_light_color = horizon.lerp(region_tint, 0.18 * (1.0 - night))
	env.fog_light_energy = lerpf(0.9, 0.55, night)
	env.fog_density = float(mix_.call(6)) * 0.001 * region_fog


func clock() -> String:
	return "%02d:%02d" % [int(hour), int(fposmod(hour, 1.0) * 60.0)]
