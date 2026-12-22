class_name Plants
extends Node3D
## Scattered vegetation and rocks: per-cell MultiMeshes, distant tree cards, and colliders created only around the player.

const CELL := 96.0
const SMALL_CELL := 48.0
var density := 1.0
var _solid := {} # cell -> Array of [asset, Transform3D]
var _bodies := {}
var _shapes := {}
var _space_focus := Vector3(1e9, 0, 0)
var focus: Node3D


func _ready() -> void:
	var world: Dictionary = World.data
	var raw := FileAccess.get_file_as_bytes("res://assets/world/scatter.bin").to_float32_array()
	var frames: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/models/vegetation/impostors.json"))
	var imp := {}
	var imgs: Array[Image] = []
	for t: String in Kit.TREES:
		imgs.append((load("res://assets/textures/foliage/imp_%s.png" % t) as Texture2D).get_image())
	var arr := Texture2DArray.new()
	arr.create_from_images(imgs)
	var im := ShaderMaterial.new()
	im.shader = preload("res://shaders/impostor.gdshader")
	im.set_shader_parameter("trees", arr)
	var card := _card()
	for asset: String in world.scatter:
		var o: int = world.scatter[asset][0]
		var n: int = world.scatter[asset][1]
		var small: bool = Kit.SMALL.has(asset)
		var tree := asset in Kit.TREES
		var cs := SMALL_CELL if small else CELL
		var cells := {}
		var layer := Kit.TREES.find(asset)
		var solid := not small and asset != "sapling_a"
		for i in range(o, o + n):
			var k := i * 5
			var x := raw[k]
			var z := raw[k + 2]
			var s := raw[k + 4]
			if small and density < 1.0 and fposmod(x * 7.31 + z * 3.17, 1.0) > density:
				continue
			var b := Basis(Vector3.UP, raw[k + 3])
			if asset.begins_with("rock_") or small:
				var up := Terrain.normal(x, z)
				b = Basis(Quaternion(Vector3.UP, Vector3.UP.lerp(up, 0.7).normalized())) * b
			var xf := Transform3D(b.scaled(Vector3.ONE * s), Vector3(x, raw[k + 1], z))
			var c := Vector2i(floori(x / cs), floori(z / cs))
			if not cells.has(c):
				cells[c] = []
			cells[c].append(xf)
			if tree:
				var ci := Vector2i(floori(x / 128.0), floori(z / 128.0))
				if not imp.has(ci):
					imp[ci] = []
				imp[ci].append([xf, Color(layer, frames[asset].w, frames[asset].h, 0)])
			if solid:
				var cc := Vector2i(floori(x / 32.0), floori(z / 32.0))
				if not _solid.has(cc):
					_solid[cc] = []
				_solid[cc].append([asset, xf])
		var mesh := Kit.mesh(asset)
		for c: Vector2i in cells:
			var list: Array = cells[c]
			var mi := _multi(mesh, list)
			if small:
				mi.visibility_range_end = Kit.SMALL[asset] + SMALL_CELL * 0.8
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if asset.begins_with("bush") else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			elif tree:
				mi.set_meta("tree", true)
				mi.visibility_range_end = 115.0 + CELL * 0.75
			elif asset.begins_with("rock_") or asset.begins_with("fallen") or asset.begins_with("stump"):
				mi.visibility_range_end = 260.0
			else:
				mi.visibility_range_end = 1500.0
	for c: Vector2i in imp:
		var list: Array = imp[c]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = card
		mm.instance_count = list.size()
		var box := AABB(list[0][0].origin, Vector3.ZERO)
		for i in list.size():
			mm.set_instance_transform(i, list[i][0])
			mm.set_instance_custom_data(i, list[i][1])
			box = box.expand(list[i][0].origin)
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = im
		mi.custom_aabb = AABB(box.position - Vector3(9, 1, 9), box.size + Vector3(18, 26, 18))
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		add_child(mi)


func _multi(mesh: Mesh, list: Array) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = mesh
	mm.instance_count = list.size()
	for i in list.size():
		mm.set_instance_transform(i, list[i])
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(mi)
	return mi


func _card() -> ArrayMesh:
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = PackedVector3Array([Vector3(-0.5, 0, 0), Vector3(0.5, 0, 0), Vector3(0.5, 1, 0), Vector3(-0.5, 1, 0)])
	arr[Mesh.ARRAY_NORMAL] = PackedVector3Array([Vector3.BACK, Vector3.BACK, Vector3.BACK, Vector3.BACK])
	arr[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 1), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0)])
	arr[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


func _physics_process(_d: float) -> void:
	if focus == null or focus.global_position.distance_squared_to(_space_focus) < 64.0:
		return
	_space_focus = focus.global_position
	var c := Vector2i(floori(_space_focus.x / 32.0), floori(_space_focus.z / 32.0))
	for k: Vector2i in _bodies.keys():
		if maxi(absi(k.x - c.x), absi(k.y - c.y)) > 3:
			(_bodies[k] as Node).queue_free()
			_bodies.erase(k)
	for j in range(-2, 3):
		for i in range(-2, 3):
			var k := c + Vector2i(i, j)
			if _solid.has(k) and not _bodies.has(k):
				_bodies[k] = _make_body(_solid[k])


func _make_body(list: Array) -> StaticBody3D:
	var b := StaticBody3D.new()
	b.collision_layer = 2
	b.collision_mask = 0
	for q: Array in list:
		if not _shapes.has(q[0]):
			_shapes[q[0]] = Kit.collision(q[0])
		var s: Shape3D = _shapes[q[0]]
		if s == null:
			continue
		var cs := CollisionShape3D.new()
		cs.shape = s
		cs.transform = q[1]
		b.add_child(cs)
	add_child(b)
	return b
