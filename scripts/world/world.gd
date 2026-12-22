class_name World
extends Node3D
## Assembles the valley from the baked maps and data/world.json, and answers "where am I" questions.

static var data: Dictionary = {}
static var current: World
var sky: SkyCycle
var terrain: Terrain
var plants: Plants
var lamps: Array[OmniLight3D] = []
var stalls: Array[Transform3D] = []
var spinners: Array = [] # [node, axis, speed]
var grass_near: Grass
var grass_far: Grass
signal progress(text: String, amount: float)


static func load_data() -> void:
	if data.is_empty():
		data = JSON.parse_string(FileAccess.get_file_as_string("res://data/world.json"))


static func location(id: String) -> Dictionary:
	for l: Dictionary in data.locations:
		if l.id == id:
			return l
	return {}


static func at(x: float, z: float, up := 0.0) -> Vector3:
	return Vector3(x, Terrain.height(x, z) + up, z)


static func region(p: Vector3) -> String:
	if p.x > 640.0 + 40.0 * sin(p.z / 200.0):
		return "Pearlwind Coast"
	if p.z < -430.0:
		return "Greyfell Highlands"
	if p.x < -330.0:
		return "Whisperwood"
	return "Starlight Valley"


## Spread over frames so the loading screen stays alive.
func build() -> void:
	current = self
	load_data()
	progress.emit("Raising the hills", 0.05)
	await get_tree().process_frame
	Terrain.load_maps()
	terrain = Terrain.new()
	add_child(terrain)
	sky = SkyCycle.new()
	add_child(sky)
	progress.emit("Filling the river", 0.25)
	await get_tree().process_frame
	add_child(Water.new())
	add_child(_mountains())
	progress.emit("Raising the stables", 0.35)
	await get_tree().process_frame
	for o: Array in data.objects:
		place(o[0], o[1], o[2], o[3], o[4] if o.size() > 4 else 0.0)
	for b: Array in data.bridges:
		_bridge(b)
	for f: Array in data.fences:
		_fence(f)
	_dressage_arena()
	progress.emit("Planting the woods", 0.55)
	await get_tree().process_frame
	plants = Plants.new()
	plants.density = Settings.plant_density()
	add_child(plants)
	progress.emit("Growing the meadows", 0.85)
	await get_tree().process_frame
	rebuild_grass()


func rebuild_grass() -> void:
	for g: Grass in [grass_near, grass_far]:
		if g:
			g.queue_free()
	var q: float = Settings.grass_density()
	grass_near = null
	grass_far = null
	if q <= 0.0:
		return
	grass_near = Grass.new(10.0, 38.0, 0.0, 17.0 * q, 7, 0.011, 0.34)
	grass_far = Grass.new(22.0, 135.0, 30.0, 4.5 * q, 7, 0.030, 0.40)
	add_child(grass_near)
	add_child(grass_far)


func place(asset: String, x: float, z: float, yaw: float, up := 0.0) -> Node3D:
	var n := Kit.scene(asset)
	n.name = asset
	n.position = at(x, z, up)
	n.rotation.y = deg_to_rad(yaw)
	add_child(n, true)
	var big := asset in ["stable_main", "covered_arena", "manor_house", "windmill", "lighthouse", "ruin_tower", "stone_circle", "barn_hay", "tack_shop", "cottage_a", "cottage_b", "watermill"]
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		if not big:
			m.visibility_range_end = 220.0
	for l: Node3D in n.find_children("light_*", "", true, false):
		var o := OmniLight3D.new()
		var indoor: bool = asset in ["stable_main", "covered_arena", "barn_hay"]
		o.light_color = Color("ffbf7a")
		o.omni_range = 16.0 if asset == "covered_arena" else (60.0 if asset == "lighthouse" else 8.0)
		o.set_meta("base", (2.4 if indoor else 2.0) * (2.5 if asset == "covered_arena" else 1.0))
		o.set_meta("day", 0.75 if indoor else 0.0)
		o.distance_fade_enabled = true
		o.distance_fade_begin = 70.0
		o.distance_fade_length = 25.0
		o.light_specular = 0.3
		if asset == "star_shrine":
			o.light_color = Color("b9a4ff")
			o.set_meta("day", 0.6)
		l.add_child(o)
		lamps.append(o)
	if asset == "stable_main":
		for i in 8:
			stalls.append((n.find_child("stall_%d" % i, true, false) as Node3D).global_transform)
	for s: Array in [["sails", Vector3.BACK, 0.35], ["wheel", Vector3.RIGHT, 0.5]]:
		var q := n.find_child(s[0], true, false)
		if q:
			spinners.append([q, s[1], s[2]])
	return n


func _bridge(b: Array) -> void:
	var n := Kit.scene(b[0])
	n.position = Vector3(b[1], b[4], b[2])
	n.rotation.y = deg_to_rad(b[3])
	add_child(n)


func _fence(f: Array) -> void:
	var pts: Array = f[1]
	var unit := 3.0
	for i in pts.size() - 1:
		var a := Vector2(pts[i][0], pts[i][1])
		var b := Vector2(pts[i + 1][0], pts[i + 1][1])
		var n := maxi(1, roundi(a.distance_to(b) / unit))
		for k in n:
			var p := a.lerp(b, (k + 0.5) / n)
			var skip := false
			for g: Array in f[2]:
				if p.distance_to(Vector2(g[0], g[1])) < g[2]:
					skip = true
			if not skip:
				_span(f[0], a.lerp(b, float(k) / n), a.lerp(b, (k + 1.0) / n), unit)


func _span(asset: String, a: Vector2, b: Vector2, unit: float) -> void:
	var p := at(a.x, a.y)
	var q := at(b.x, b.y)
	var n := Kit.scene(asset)
	var d := q - p
	var x := d / unit
	var flat := Vector3(d.x, 0, d.z).normalized()
	n.transform = Transform3D(Basis(x, Vector3.UP, flat.cross(Vector3.UP)), (p + q) * 0.5)
	add_child(n)
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		m.visibility_range_end = 240.0


func _dressage_arena() -> void:
	var c := Vector2(-62, 205)
	for s in [-1.0, 1.0]:
		for i in 15:
			place("arena_board", c.x + 10.2 * s, c.y - 28.0 + i * 4.0, 90)
		for i in 5:
			if s < 0 or i != 2:
				place("arena_board", c.x - 8.0 + i * 4.0, c.y + 30.2 * s, 0)
	for l: Array in Dressage.LETTERS:
		var n := place("dressage_letter", c.x + l[1] * 1.12, c.y + l[2] + (1.2 * signf(l[2]) if l[1] == 0.0 else 0.0), l[3])
		var t := Label3D.new()
		t.text = l[0]
		t.font_size = 120
		t.pixel_size = 0.0036
		t.modulate = Color("26323c")
		t.outline_size = 0
		t.position = Vector3(0, 0.48, 0.19)
		n.add_child(t)


## Blue distant ranges beyond the playable square (open sea stays open to the east).
func _mountains() -> MeshInstance3D:
	var noise := FastNoiseLite.new()
	noise.seed = 4
	noise.frequency = 0.0016
	noise.fractal_type = FastNoiseLite.FRACTAL_RIDGED
	noise.fractal_octaves = 4
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ring: Array[Vector2] = []
	for i in 61:
		ring.append(Vector2(1024.0 - i * 34.13, -1024))
	for i in range(1, 61):
		ring.append(Vector2(-1024, -1024.0 + i * 34.13))
	for i in range(1, 61):
		ring.append(Vector2(-1024.0 + i * 34.13, 1024))
	var ks := [0.995, 1.03, 1.1, 1.2, 1.32, 1.5, 1.7, 1.95, 2.3, 2.8]
	for j in ks.size():
		for p in ring:
			var q: Vector2 = p * float(ks[j])
			var e := Terrain.height(p.x, p.y) - 3.0
			var sea := smoothstep(560.0, 1000.0, q.x)
			var h := lerpf(e, 90.0 + 330.0 * (noise.get_noise_2d(q.x, q.y) * 0.5 + 0.5) * smoothstep(1.0, 1.9, ks[j]), smoothstep(1.0, 1.35, ks[j]))
			h = lerpf(h, -20.0, sea * smoothstep(1.0, 1.1, ks[j]))
			var snow := smoothstep(260.0, 330.0, h)
			st.set_color(Color("5c6b4c").lerp(Color("77787a"), smoothstep(110.0, 220.0, h)).lerp(Color("e3e8ee"), snow))
			st.add_vertex(Vector3(q.x, h, q.y))
	var w := ring.size()
	for j in ks.size() - 1:
		for i in w - 1:
			var a := j * w + i
			for v: int in [a, a + w, a + 1, a + 1, a + w, a + w + 1]:
				st.add_index(v)
	st.generate_normals()
	var m := StandardMaterial3D.new()
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = true
	m.roughness = 1.0
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


func _process(delta: float) -> void:
	for s: Array in spinners:
		(s[0] as Node3D).rotate_object_local(s[1], s[2] * delta)
	if Engine.get_process_frames() % 20 == 0 and sky:
		Kit.set_night(sky.night)
		for l in lamps:
			l.light_energy = lerpf(l.get_meta("day"), 1.0, sky.night) * float(l.get_meta("base"))
			l.visible = l.light_energy > 0.01
		var cam := get_viewport().get_camera_3d()
		if cam:
			var r := region(cam.global_position)
			var fog: float = {"Whisperwood": 2.6, "Greyfell Highlands": 1.5, "Pearlwind Coast": 1.2}.get(r, 1.0)
			var tint: Color = {"Whisperwood": Color("8fae86"), "Greyfell Highlands": Color("9fb0c8"), "Pearlwind Coast": Color("bfe0ea")}.get(r, Color("ffe9c8"))
			sky.region_fog = lerpf(sky.region_fog, fog, 0.12)
			sky.region_tint = sky.region_tint.lerp(tint, 0.12)
