class_name Terrain
extends Node3D
## 2 km height-field: quadtree LOD drawn with one MultiMesh, exact 1 m collision, and height/surface queries for gameplay.

const SIZE := 2048
const N := SIZE + 1
const LEAF := 32.0
const LEVELS := 6
const SETS := ["grass_ground", "meadow_dry", "forest_floor", "dirt_path", "cobble", "sand", "rock_cliff", "arena_sand"]

static var heights: PackedFloat32Array
static var _a: PackedByteArray
static var _b: PackedByteArray
static var textures := {}
var _mm := MultiMesh.new()
var _mat := ShaderMaterial.new()
var _buf := PackedFloat32Array()
var _count := 0
var _ymin := PackedFloat32Array()
var _ymax := PackedFloat32Array()
var lod_scale := 1.0


static func load_maps() -> void:
	if heights:
		return
	var raw := FileAccess.get_file_as_bytes("res://assets/world/height.bin")
	heights = raw.to_float32_array()
	_a = FileAccess.get_file_as_bytes("res://assets/world/splat_a.bin")
	_b = FileAccess.get_file_as_bytes("res://assets/world/splat_b.bin")
	textures.height_map = ImageTexture.create_from_image(Image.create_from_data(N, N, false, Image.FORMAT_RF, raw))
	for p in [["splat_a", _a], ["splat_b", _b], ["ground_info", FileAccess.get_file_as_bytes("res://assets/world/normal.bin")]]:
		var im := Image.create_from_data(SIZE, SIZE, false, Image.FORMAT_RGBA8, p[1])
		im.generate_mipmaps()
		textures[p[0]] = ImageTexture.create_from_image(im)
	for k: String in textures:
		RenderingServer.global_shader_parameter_set(k, textures[k])


static func height(x: float, z: float) -> float:
	var u := clampf(x + 1024.0, 0.0, 2047.999)
	var v := clampf(z + 1024.0, 0.0, 2047.999)
	var i := int(u)
	var j := int(v)
	var k := j * N + i
	var f := u - i
	var g := v - j
	return lerpf(lerpf(heights[k], heights[k + 1], f), lerpf(heights[k + N], heights[k + N + 1], f), g)


static func normal(x: float, z: float) -> Vector3:
	return Vector3(height(x - 0.7, z) - height(x + 0.7, z), 1.4, height(x, z - 0.7) - height(x, z + 0.7)).normalized()


static func surface(x: float, z: float) -> String:
	var k := (clampi(int(z + 1024.0), 0, SIZE - 1) * SIZE + clampi(int(x + 1024.0), 0, SIZE - 1)) * 4
	if _a[k + 1] > 110:
		return "stone"
	if _a[k + 2] > 110 or _a[k + 3] > 110:
		return "sand"
	if _a[k] > 110 or _b[k] > 150:
		return "dirt"
	if _b[k + 2] > 140:
		return "stone"
	return "grass"


static func texture_array(kind: String) -> Texture2DArray:
	var im: Array[Image] = []
	for s: String in SETS:
		im.append(Kit.tex(s + "_" + kind).get_image())
	var t := Texture2DArray.new()
	t.create_from_images(im)
	return t


func _ready() -> void:
	load_maps()
	_mat.shader = preload("res://shaders/terrain.gdshader")
	for k in ["albedo", "normal", "orm"]:
		_mat.set_shader_parameter(k + "_set", texture_array(k))
	_mm.transform_format = MultiMesh.TRANSFORM_3D
	_mm.use_custom_data = true
	_mm.mesh = _patch()
	_mm.instance_count = 600
	_buf.resize(600 * 16)
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = _mm
	mi.material_override = _mat
	mi.custom_aabb = AABB(Vector3(-1024, -20, -1024), Vector3(2048, 420, 2048))
	mi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(mi)
	# coarse min/max per 32 m block for culling
	_ymin.resize(64 * 64)
	_ymax.resize(64 * 64)
	for j in 64:
		for i in 64:
			var lo := 1e9
			var hi := -1e9
			for q in range(0, 33, 8):
				for p in range(0, 33, 8):
					var h := heights[(j * 32 + q) * N + i * 32 + p]
					lo = minf(lo, h)
					hi = maxf(hi, h)
			_ymin[j * 64 + i] = lo - 5.0
			_ymax[j * 64 + i] = hi + 5.0
	var body := StaticBody3D.new()
	body.name = "Ground"
	var cs := CollisionShape3D.new()
	var hm := HeightMapShape3D.new()
	hm.map_width = N
	hm.map_depth = N
	hm.map_data = heights
	cs.shape = hm
	body.add_child(cs)
	add_child(body)


func _patch() -> ArrayMesh:
	var v := PackedVector3Array()
	var ix := PackedInt32Array()
	for j in 33:
		for i in 33:
			v.append(Vector3(i / 32.0, 0, j / 32.0))
	for j in 32:
		for i in 32:
			var a := j * 33 + i
			if (i + j) % 2 == 0:
				ix.append_array([a, a + 1, a + 34, a, a + 34, a + 33])
			else:
				ix.append_array([a, a + 1, a + 33, a + 1, a + 34, a + 33])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_INDEX] = ix
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


func _process(_d: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var c := cam.global_position
	_mat.set_shader_parameter("lod_origin", c)
	_count = 0
	_pick(LEVELS, -1024.0, -1024.0, c, cam.get_frustum())
	_mm.visible_instance_count = _count
	_mm.buffer = _buf


func _range(level: int) -> float:
	return 74.0 * lod_scale * float(1 << level)


func _pick(level: int, x: float, z: float, c: Vector3, fr: Array[Plane]) -> void:
	var s := LEAF * float(1 << level)
	var dx := maxf(maxf(x - c.x, c.x - x - s), 0.0)
	var dz := maxf(maxf(z - c.z, c.z - z - s), 0.0)
	if level > 0 and dx * dx + dz * dz < _range(level - 1) * _range(level - 1):
		var h := s * 0.5
		_pick(level - 1, x, z, c, fr)
		_pick(level - 1, x + h, z, c, fr)
		_pick(level - 1, x, z + h, c, fr)
		_pick(level - 1, x + h, z + h, c, fr)
		return
	# frustum test, kept loose so shadows of hills just off screen survive
	var y0 := -20.0
	var y1 := 320.0
	if level == 0:
		var k := int((z + 1024.0) / 32.0) * 64 + int((x + 1024.0) / 32.0)
		y0 = _ymin[k]
		y1 = _ymax[k]
	for p in fr:
		var q := Vector3(x if p.normal.x > 0 else x + s, y0 if p.normal.y > 0 else y1, z if p.normal.z > 0 else z + s)
		if p.distance_to(q) > 60.0:
			return
	var o := _count * 16
	_buf[o] = s
	_buf[o + 3] = x
	_buf[o + 5] = 1.0
	_buf[o + 10] = s
	_buf[o + 11] = z
	_buf[o + 12] = _range(level) if level < LEVELS else 1e9
	_count += 1
