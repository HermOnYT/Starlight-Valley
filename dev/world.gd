extends Node3D
## godot res://dev/world.tscn -- <prefix> <hour> x,z,up,yaw,pitch ...   -> prefix_0.png ...
func _ready() -> void:
	var a := OS.get_cmdline_user_args(); var cam := Camera3D.new(); cam.far = 6000; cam.fov = 62; add_child(cam); cam.make_current(); var w := World.new(); add_child(w); var t0 := Time.get_ticks_msec()
	await w.build(); print("BUILD ", Time.get_ticks_msec() - t0); w.sky.hour = float(a[1]); w.sky.running = false; w.sky.apply(); var f := Node3D.new(); add_child(f); w.plants.focus = f
	for i in range(2, a.size()):
		var q := a[i].split(","); cam.position = World.at(float(q[0]), float(q[1]), float(q[2])); cam.rotation = Vector3(deg_to_rad(float(q[4])), deg_to_rad(float(q[3])), 0); f.position = cam.position
		for k in 14: await get_tree().process_frame
		var t := Time.get_ticks_usec()
		for k in 20: await get_tree().process_frame
		print("SHOT %s ms/frame %.1f gpu %.1f prims %d draws %d" % [a[i], (Time.get_ticks_usec() - t) / 20000.0, RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)])
		RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
		get_viewport().get_texture().get_image().save_png("%s_%d.png" % [a[0], i - 2])
	get_tree().quit()
