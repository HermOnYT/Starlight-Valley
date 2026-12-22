class_name Grass
extends Node3D
## Grass tiles snapped around the camera. All tiles share one MultiMesh; the shader fits each tuft to the ground.

var tile := 12.0
var radius := 34.0
var inner := 0.0
var per_m2 := 9.0
var blades := 6
var width := 0.018
var blade_h := 0.42
var _tiles: Array[MultiMeshInstance3D] = []
var _last := Vector2i(99999, 0)


func _init(p_tile: float, p_radius: float, p_inner: float, p_density: float, p_blades: int, p_width: float, p_h: float) -> void:
	tile = p_tile
	radius = p_radius
	inner = p_inner
	per_m2 = p_density
	blades = p_blades
	width = p_width
	blade_h = p_h


func _ready() -> void:
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _tuft(rng)
	mm.instance_count = int(tile * tile * per_m2)
	for i in mm.instance_count:
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(rng.randf() * tile, 0, rng.randf() * tile)))
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/grass.gdshader")
	mat.set_shader_parameter("far_fade", radius)
	mat.set_shader_parameter("near_fade", inner)
	var r := ceili(radius / tile)
	for j in range(-r, r + 1):
		for i in range(-r, r + 1):
			if Vector2(maxf(absf(i) - 1, 0), maxf(absf(j) - 1, 0)).length() * tile > radius:
				continue
			var m := MultiMeshInstance3D.new()
			m.multimesh = mm
			m.material_override = mat
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			m.set_meta("o", Vector2i(i, j))
			add_child(m)
			_tiles.append(m)


func _tuft(rng: RandomNumberGenerator) -> ArrayMesh:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var u := PackedVector2Array()
	var u2 := PackedVector2Array()
	var ix := PackedInt32Array()
	var seg := 3 if inner == 0.0 else 2
	for b in blades:
		var a := rng.randf() * TAU
		var o := Vector3(rng.randf_range(-1, 1), 0, rng.randf_range(-1, 1)) * (0.5 / sqrt(per_m2))
		var side := Vector3(cos(a), 0, sin(a)) * width
		var lean := Vector3(-sin(a), 0, cos(a)) * rng.randf_range(0.10, 0.42)
		var h := blade_h * rng.randf_range(0.55, 1.15)
		var base := v.size()
		for s in seg + 1:
			var t := float(s) / seg
			var c := o + lean * t * t * h * 1.6 + Vector3(0, h * (t - 0.18 * t * t), 0)
			var w := 1.0 - t * t * 0.9
			if s == seg:
				v.append(c)
				n.append(Vector3.UP)
				u.append(Vector2(0.5, 1))
				u2.append(Vector2(0, t))
			else:
				for q in [-1.0, 1.0]:
					v.append(c + side * q * w)
					n.append(Vector3.UP)
					u.append(Vector2(q * 0.5 + 0.5, t))
					u2.append(Vector2(0, t))
		for s in seg:
			var k := base + s * 2
			if s == seg - 1:
				ix.append_array([k, k + 1, k + 2])
			else:
				ix.append_array([k, k + 1, k + 3, k, k + 3, k + 2])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_NORMAL] = n
	arr[Mesh.ARRAY_TEX_UV] = u
	arr[Mesh.ARRAY_TEX_UV2] = u2
	arr[Mesh.ARRAY_INDEX] = ix
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m


func _process(_d: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var p := cam.global_position
	var c := Vector2i(floori(p.x / tile), floori(p.z / tile))
	if c == _last:
		return
	_last = c
	for m in _tiles:
		var q: Vector2i = c + (m.get_meta("o") as Vector2i)
		var x := q.x * tile
		var z := q.y * tile
		m.visible = absf(x + tile * 0.5) < 1020.0 and absf(z + tile * 0.5) < 1020.0
		if not m.visible:
			continue
		var lo := 1e9
		var hi := -1e9
		for k in 9:
			var h := Terrain.height(x + (k % 3) * tile * 0.5, z + (k / 3) * tile * 0.5)
			lo = minf(lo, h)
			hi = maxf(hi, h)
		m.position = Vector3(x, 0, z)
		m.custom_aabb = AABB(Vector3(-0.5, lo - 2.0, -0.5), Vector3(tile + 1.0, hi - lo + 4.5, tile + 1.0))
