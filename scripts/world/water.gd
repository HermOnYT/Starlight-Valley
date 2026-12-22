class_name Water
extends Node3D
## River ribbon, ponds and sea, plus water-level queries.

static var _river: Array = []
static var _ponds: Array = []


static func level_at(x: float, z: float) -> float:
	var best := -1e3
	if x > 560.0:
		best = 0.0
	for p: Array in _ponds:
		if Vector2(x - p[0], z - p[1]).length_squared() < p[2] * p[2]:
			best = maxf(best, p[3])
	if x > -170.0 and z < 420.0:
		for r: Array in _river:
			var dx: float = x - r[0]
			var dz: float = z - r[1]
			if absf(dx) < 30.0 and dx * dx + dz * dz < (r[3] + 1.5) * (r[3] + 1.5):
				return maxf(best, r[2])
	return best


static func depth(x: float, z: float) -> float:
	return maxf(0.0, level_at(x, z) - Terrain.height(x, z))


static func material(ocean: bool, speed := 0.9) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/water.gdshader")
	m.set_shader_parameter("ripples", preload("res://assets/textures/water_normal.png"))
	m.set_shader_parameter("ocean", ocean)
	m.set_shader_parameter("speed", speed)
	return m


func _ready() -> void:
	_river = World.data.river
	_ponds = World.data.ponds
	var v := PackedVector3Array()
	var u := PackedVector2Array()
	var c := PackedColorArray()
	var n := PackedVector3Array()
	var ix := PackedInt32Array()
	var along := 0.0
	for i in _river.size():
		var r: Array = _river[i]
		var a: Array = _river[maxi(i - 1, 0)]
		var b: Array = _river[mini(i + 1, _river.size() - 1)]
		var t := Vector2(b[0] - a[0], b[1] - a[1])
		var run := maxf(t.length(), 0.01)
		t /= run
		if i > 0:
			along += Vector2(r[0] - a[0], r[1] - a[1]).length()
		var w: float = r[3] + 2.6
		var fall := clampf((a[2] - b[2]) / run * 5.0 - 0.25, 0.0, 1.0)
		for k in 7:
			var s := k / 3.0 - 1.0
			v.append(Vector3(r[0] - t.y * w * s, r[2], r[1] + t.x * w * s))
			u.append(Vector2(s * w, along))
			c.append(Color(fall, 0, 0))
			n.append(Vector3.UP)
			if i > 0 and k > 0:
				var q := v.size() - 1
				ix.append_array([q - 8, q - 7, q, q - 8, q, q - 1])
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = v
	arr[Mesh.ARRAY_TEX_UV] = u
	arr[Mesh.ARRAY_COLOR] = c
	arr[Mesh.ARRAY_NORMAL] = n
	arr[Mesh.ARRAY_INDEX] = ix
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	_add(m, material(false), Vector3.ZERO)
	for p: Array in _ponds:
		var pm := CylinderMesh.new()
		pm.height = 0.001
		pm.top_radius = p[2]
		pm.bottom_radius = 0.01
		var pond := material(false, 0.12)
		_add(pm, pond, Vector3(p[0], p[3], p[1]))
	var sea := PlaneMesh.new()
	sea.size = Vector2(1500, 2600)
	sea.subdivide_width = 180
	sea.subdivide_depth = 300
	_add(sea, material(true), Vector3(1310, 0, 0))
	var far := PlaneMesh.new()
	far.size = Vector2(9000, 14000)
	_add(far, material(true), Vector3(560 + 1500 + 4500, -0.15, 0))


func _add(m: Mesh, mat: Material, p: Vector3) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = m
	mi.material_override = mat
	mi.position = p
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
