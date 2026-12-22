extends Node3D
## godot res://dev/ride.tscn -- <out.png> breed:coat:gait:clip,...
func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var env := WorldEnvironment.new(); env.environment = Environment.new(); var e := env.environment
	e.background_mode = Environment.BG_COLOR; e.background_color = Color("a9b9c4"); e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.ambient_light_color = Color("a9b9c4"); e.ambient_light_energy = 0.7; e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.ssao_enabled = true; add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-40, 150, 0); sun.light_energy = 1.7; sun.shadow_enabled = true; add_child(sun)
	var g := MeshInstance3D.new(); g.mesh = PlaneMesh.new(); g.mesh.size = Vector2(60, 60); var gm := StandardMaterial3D.new(); gm.albedo_color = Color("7a8058"); g.material_override = gm; add_child(g)
	var cam := Camera3D.new(); add_child(cam); cam.fov = 30; var links := []; var i := 0
	for s in a[1].split(","):
		var q := s.split(":")
		if q[0] == "human":
			var hu := HumanVisual.create({top = q[1], hair = q[2], bottom = "Jeans" if i % 2 else "Breeches", boots = "ShortBoots" if i % 2 else "TallBoots", top_color = ["a14a3a", "5d7a5a", "d8c49a", "6a5a80"][i % 4], hair_color = ["3a2416", "a8763c", "1a1210", "7a3018"][i % 4]}); add_child(hu); hu.position.x = i * 1.1; hu.drive_foot(0); links.append([null, hu, 0, 0]); 
			if q.size() > 3: hu.look; hu.act(q[3])
		else:
			var h := HorseVisual.create({breed = q[0], coat = q[1], face = "star", socks = [0.16, 0, 0.26, 0], seed = i * .3}); add_child(h); h.position.x = i * 3.3; h.rotation.y = PI / 2 if a.size() < 3 else deg_to_rad(float(a[2]))
			h.set_tack({saddle = "5a2e18", pad = "2f4a63", bridle = "4a2616"})
			var r := HumanVisual.create({top = "Jacket", top_color = "2c3a52", gloves = "e8e0d0"}); add_child(r); r.set_helmet(true)
			var l := SaddleLink.new(h, r); add_child(l); links.append([h, r, float(q[2]), l])
			if q.size() > 3: h.act(q[3], 0.8); r.act("ride_jump")
		i += 1
	var n := links.size(); var hum: bool = links[0][0] == null
	var c := Vector3((n - 1) * (0.55 if hum else 1.65), 1.0 if hum else 1.25, 0); cam.position = c + Vector3(0, 0.4, 3.0 + n * (0.9 if hum else 2.4)); cam.look_at(c)
	if a.size() > 2 and a[2] == "face": c.y = 1.58; cam.fov = 14; cam.position = c + Vector3(0.25, 0.0, 1.2 + n * 0.75); cam.look_at(c)
	for k in 48:
		for l in links:
			if l[0]:
				var sp: float = [0, 1.7, 3.8, 6.2, 12][int(l[2])]; l[0].drive(sp, l[2], 0, 1 / 60.); l[1].drive_ride(l[0], l[2], sp); l[3].update(1 / 60.)
		await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png(a[0]); get_tree().quit()
