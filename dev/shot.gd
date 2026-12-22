extends Node3D
## Look-dev harness: godot res://dev/shot.tscn -- horses|head|anim <out.png> [args]
func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var env := WorldEnvironment.new(); env.environment = Environment.new()
	var e := env.environment
	e.background_mode = Environment.BG_SKY; e.sky = Sky.new(); var pm := ProceduralSkyMaterial.new(); e.sky.sky_material = pm
	pm.sky_top_color = Color("4f86c6"); pm.sky_horizon_color = Color("cfdcE6"); pm.ground_horizon_color = Color("8d8a72"); pm.ground_bottom_color = Color("5a5a40")
	e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.ssao_enabled = true; e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; e.ambient_light_energy = 1.0
	add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-38, 125, 0); sun.light_color = Color("fff0d8"); sun.light_energy = 1.7; sun.shadow_enabled = true; add_child(sun)
	var g := MeshInstance3D.new(); g.mesh = PlaneMesh.new(); g.mesh.size = Vector2(60, 60); var gm := StandardMaterial3D.new(); gm.albedo_color = Color("6e7a48"); g.material_override = gm; add_child(g)
	var cam := Camera3D.new(); add_child(cam); cam.fov = 32
	var list := []; for s in a[2].split(","): list.append(s.split(":"))
	var i := 0; var cols := int(a[3]) if a.size() > 3 else 4
	for s in list:
		var l := {breed = s[0], coat = s[1], face = s[2] if s.size() > 2 else "blaze", socks = [0.16, 0.0, 0.3, 0.26] if s[0] != "friesian" else [0, 0, 0, 0], seed = i * 0.37}
		if s[0] == "clydesdale": l.socks = [0.46, 0.44, 0.52, 0.5]
		var h := HorseVisual.create(l); add_child(h); h.position = Vector3((i % cols) * 3.1, 0, -(i / cols) * 3.2); h.rotation.y = deg_to_rad(90 if a[0] == "horses" else 50)
		if s.size() > 3: h.set_tack({saddle = "5a2e18", pad = "2f4a63", bridle = "4a2616", wraps = "2f4a63"})
		if s.size() > 4: h.act(s[4])
		i += 1
	var n: int = mini(list.size(), cols); var c := Vector3((n - 1) * 1.55, 1.1, 0)
	if a[0] == "horses": cam.position = c + Vector3(0, 1.0, 5.2 + n * 1.7); cam.look_at(c + Vector3(0, 0.1, -(list.size() - 1) / cols * 1.2))
	else:
		var az := deg_to_rad(float(a[4]) if a.size() > 4 else 60.0); var h0: HorseVisual = get_children().filter(func(x): return x is HorseVisual)[0]; h0.rotation.y = 0
		var t := HorseVisual._v3(h0.info.markers.eye) * Vector3(0, 1, 1) + Vector3(0, -0.08, 0.05); cam.fov = 24; cam.position = t + Vector3(sin(az), 0.08, cos(az)) * 3.0; cam.look_at(t)
	for k in 50: await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png(a[1]); get_tree().quit()
