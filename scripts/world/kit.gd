class_name Kit
extends RefCounted
## Loads our GLB kit and swaps the contract material names (docs/ASSET_CONTRACT.md) for real materials.

const DIRS := ["buildings", "props", "jumps", "vegetation", "rocks"]
const SMALL := {"fern_a": 48.0, "flower_poppy": 62.0, "flower_daisy": 62.0, "flower_cornflower": 62.0, "flower_buttercup": 62.0, "flower_lavender": 110.0, "heather_a": 80.0, "reeds_a": 110.0, "beach_grass_a": 80.0, "bush_a": 150.0, "bush_b": 150.0, "bush_c": 150.0, "lily_pads_a": 150.0}
const TREES := ["oak_a", "oak_b", "oak_c", "birch_a", "birch_b", "pine_a", "pine_b", "pine_c", "willow_a", "apple_blossom_a", "dead_tree_a", "sapling_a"]

static var _mats := {}
static var _fixed := {}
static var _paths := {}


static func path(asset: String) -> String:
	if not _paths.has(asset):
		for d in DIRS:
			var p := "res://assets/models/%s/%s.glb" % [d, asset]
			if ResourceLoader.exists(p):
				_paths[asset] = p
				break
	return _paths[asset]


static func scene(asset: String) -> Node3D:
	var n: Node3D = (load(path(asset)) as PackedScene).instantiate()
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		_fix(m.mesh, asset)
	return n


## The render mesh alone, for MultiMeshes.
static func mesh(asset: String) -> Mesh:
	var n := scene(asset)
	var m: Mesh = (n.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
	n.free()
	return m


static func collision(asset: String) -> Shape3D:
	var n := scene(asset)
	var c := n.find_children("*", "CollisionShape3D", true, false)
	var s: Shape3D = (c[0] as CollisionShape3D).shape if c else null
	n.free()
	return s


static func _fix(m: Mesh, asset: String) -> void:
	if _fixed.has(m):
		return
	_fixed[m] = true
	for i in m.get_surface_count():
		var old := m.surface_get_material(i)
		if old:
			m.surface_set_material(i, material(old.resource_name, asset))


static func tex(name_: String) -> Texture2D:
	return load("res://assets/textures/%s.png" % name_)


static func material(n: String, asset := "") -> Material:
	var veg := asset in TREES
	var key := n + (("|" + asset) if SMALL.has(asset) else ("|tree" if veg else ""))
	if _mats.has(key):
		return _mats[key]
	var m: Material
	if n.begins_with("leaf_"):
		m = _leaf(n.trim_prefix("leaf_"), asset, veg)
	elif n.begins_with("sv_"):
		var bits := n.trim_prefix("sv_").split("__")
		var tint := Color(bits[1]) if bits.size() > 1 else Color.WHITE
		if veg:
			var s := ShaderMaterial.new()
			s.shader = preload("res://shaders/bark.gdshader")
			s.set_shader_parameter("albedo", tex(bits[0] + "_albedo"))
			s.set_shader_parameter("normal_tex", tex(bits[0] + "_normal"))
			s.set_shader_parameter("orm", tex(bits[0] + "_orm"))
			s.set_shader_parameter("tint", tint)
			m = s
		elif bits[0].begins_with("rock_"):
			var s := ShaderMaterial.new()
			s.shader = preload("res://shaders/rock.gdshader")
			s.set_shader_parameter("albedo", tex("rock_cliff_albedo"))
			s.set_shader_parameter("normal_tex", tex("rock_cliff_normal"))
			s.set_shader_parameter("moss", tex("grass_ground_albedo"))
			s.set_shader_parameter("scale", 0.42 if asset.begins_with("rock_") else 0.22)
			m = s
		else:
			var o := ORMMaterial3D.new()
			o.albedo_texture = tex(bits[0] + "_albedo")
			o.albedo_color = tint
			o.normal_enabled = true
			o.normal_texture = tex(bits[0] + "_normal")
			o.orm_texture = tex(bits[0] + "_orm")
			m = o
	else:
		var s := StandardMaterial3D.new()
		var b := n.split("_")
		match b[0]:
			"glass":
				s.albedo_color = Color(0.20, 0.27, 0.32, 0.55)
				s.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				s.roughness = 0.06
				s.metallic_specular = 0.7
			"emit":
				s.albedo_color = Color(b[1])
				s.emission_enabled = true
				s.emission = Color(b[1])
				s.emission_energy_multiplier = 2.2
			"plain":
				s.albedo_color = Color(b[1])
				s.roughness = 0.8
				for q in b.slice(2):
					if q.begins_with("r"):
						s.roughness = float(q.substr(1)) / 100.0
					elif q.begins_with("m"):
						s.metallic = float(q.substr(1)) / 100.0
			_:
				push_warning("Unmapped material " + n)
		m = s
	m.resource_name = n
	_mats[key] = m
	return m


static func _leaf(n: String, asset: String, veg: bool) -> ShaderMaterial:
	var bits := n.split("__")
	var s := ShaderMaterial.new()
	s.shader = preload("res://shaders/foliage.gdshader")
	s.set_shader_parameter("albedo", load("res://assets/textures/foliage/%s.png" % bits[0]))
	if bits.size() > 1:
		s.set_shader_parameter("tint", Color(bits[1]))
	s.set_shader_parameter("is_tree", veg)
	s.set_shader_parameter("sway", 0.35 if veg else (0.0 if bits[0] == "lily" else 0.28))
	s.set_shader_parameter("small_range", SMALL.get(asset, 0.0))
	return s


## Emissive window/lantern glow follows the time of day.
static func set_night(k: float) -> void:
	for key: String in _mats:
		if key.begins_with("emit_"):
			(_mats[key] as StandardMaterial3D).emission_energy_multiplier = lerpf(0.35, 3.2, k)
