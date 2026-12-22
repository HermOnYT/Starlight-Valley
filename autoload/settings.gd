extends Node
## Player settings, stored separately from the save game.

const FILE := "user://settings.cfg"
const DEFAULTS := {
	quality = 2, fullscreen = true, vsync = true, render_scale = 1.0, master = 0.9, music = 0.6, sfx = 0.9, ambience = 0.8,
	sensitivity = 1.0, invert_y = false, hud = true, camera_distance = 1.0, fps_limit = 0,
}
signal changed
var v := DEFAULTS.duplicate()


func _ready() -> void:
	var c := ConfigFile.new()
	if c.load(FILE) == OK:
		for k: String in DEFAULTS:
			var x: Variant = c.get_value("s", k, DEFAULTS[k])
			if typeof(x) == typeof(DEFAULTS[k]):
				v[k] = x
	apply.call_deferred()


func put(k: String, x: Variant) -> void:
	v[k] = x
	var c := ConfigFile.new()
	for q: String in v:
		c.set_value("s", q, v[q])
	c.save(FILE)
	apply()


func plant_density() -> float:
	return [0.35, 0.65, 1.0, 1.0][v.quality]


func grass_density() -> float:
	return [0.25, 0.55, 1.0, 1.35][v.quality]


func apply() -> void:
	if not OS.has_feature("editor") or v.fullscreen != DEFAULTS.fullscreen:
		var want := DisplayServer.WINDOW_MODE_FULLSCREEN if v.fullscreen else DisplayServer.WINDOW_MODE_WINDOWED
		if DisplayServer.window_get_mode() != want and not OS.get_cmdline_args().has("--resolution") and DisplayServer.get_name() != "headless":
			DisplayServer.window_set_mode(want)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_ENABLED if v.vsync else DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = v.fps_limit
	var vp := get_viewport()
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2 if v.render_scale < 0.99 else Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = v.render_scale
	vp.msaa_3d = [Viewport.MSAA_DISABLED, Viewport.MSAA_2X, Viewport.MSAA_4X, Viewport.MSAA_4X][v.quality]
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if v.quality == 0 else Viewport.SCREEN_SPACE_AA_DISABLED
	RenderingServer.directional_shadow_atlas_set_size([2048, 3072, 4096, 6144][v.quality], true)
	RenderingServer.global_shader_parameter_set("tree_range", [48.0, 70.0, 95.0, 125.0][v.quality])
	for b in [["Master", v.master], ["Music", v.music], ["SFX", v.sfx], ["Ambience", v.ambience]]:
		var i := AudioServer.get_bus_index(b[0])
		if i >= 0:
			AudioServer.set_bus_volume_db(i, linear_to_db(maxf(b[1], 0.0001)))
	if World.current and World.current.sky:
		var e := World.current.sky.env
		e.ssao_enabled = v.quality > 0
		e.ssil_enabled = v.quality > 2
		e.volumetric_fog_enabled = false
		World.current.sky.sun.directional_shadow_max_distance = [90.0, 130.0, 190.0, 260.0][v.quality]
		World.current.terrain.lod_scale = [0.7, 0.85, 1.0, 1.25][v.quality]
	changed.emit()
