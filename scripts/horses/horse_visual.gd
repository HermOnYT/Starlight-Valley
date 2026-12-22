class_name HorseVisual
extends Node3D
## Loads one breed, paints its coat, dresses it and drives its animation graph.
## The model faces +Z; owners rotate this node so that +Z is "forward".

const LOOPS := ["walk", "trot", "canter", "gallop", "back", "turn_l", "turn_r", "idle", "look", "graze", "drink", "eat", "lying", "hoof_up"]
const POSES := ["idle", "look", "graze", "drink", "eat", "lie_down", "lying", "get_up", "hoof_up"]
const GAITS := ["walk", "trot", "canter", "gallop"]
const TACK := ["Pad", "Saddle", "Bridle", "Halter", "Wraps"]

var look := {}
var info := {}
var skeleton: Skeleton3D
var tree: AnimationTree
var player: AnimationPlayer
var modifier: HorseNeckModifier
var pose := "idle"
var phase := 0.0 ## stride phase 0..1, shared with the rider and the hoof sounds
var stride_rate := 0.0

var _coat: ShaderMaterial
var _hair: Array[ShaderMaterial] = []
var _tack_mats := {}
var _action := ""


static func create(p_look: Dictionary) -> HorseVisual:
	var v := HorseVisual.new()
	v.look = p_look
	return v


func _ready() -> void:
	info = HorseDB.info(look.breed)
	var model: Node3D = load("res://assets/models/horses/%s.glb" % look.breed).instantiate()
	add_child(model)
	skeleton = model.find_children("*", "Skeleton3D", true, false)[0]
	player = model.find_children("*", "AnimationPlayer", true, false)[0]
	for m: MeshInstance3D in skeleton.find_children("*", "MeshInstance3D", true, false):
		m.gi_mode = GeometryInstance3D.GI_MODE_DYNAMIC
		m.extra_cull_margin = 1.0
	_build_materials()
	_build_tree()
	modifier = HorseNeckModifier.new()
	skeleton.add_child(modifier)
	set_tack({})


func part(n: String) -> MeshInstance3D:
	return skeleton.find_child(n, true, false) as MeshInstance3D


# ------------------------------------------------------------------ looks
func _build_materials() -> void:
	var tex := "res://assets/textures/horse/"
	_coat = ShaderMaterial.new()
	_coat.shader = preload("res://shaders/horse_coat.gdshader")
	_coat.set_shader_parameter("coat_maps", load(tex + "coat_maps.png"))
	_coat.set_shader_parameter("ticking", load(tex + "coat_ticking.png"))
	_coat.set_shader_parameter("fur_normal", load(tex + "fur_normal.png"))
	part("Body").set_surface_override_material(0, _coat)
	var eye := ShaderMaterial.new()
	eye.shader = preload("res://shaders/horse_eye.gdshader")
	part("Eyes").set_surface_override_material(0, eye)
	for n in ["Mane", "Tail", "Feather"]:
		var p := part(n)
		if p == null:
			continue
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/horse_hair.gdshader")
		m.set_shader_parameter("strands", load(tex + "hair_strands.png"))
		p.set_surface_override_material(0, m)
		_hair.append(m)
	apply_look(look)


func apply_look(l: Dictionary) -> void:
	look = l
	var c: Dictionary = HorseDB.COATS[l.coat]
	var i := 0
	for k in ["body", "shade", "light", "points"]:
		_coat.set_shader_parameter(k, Color(c.c[i]))
		i += 1
	_coat.set_shader_parameter("points_amount", c.pts)
	for k in ["dapple", "patches", "roan", "leopard"]:
		_coat.set_shader_parameter(k, c.get(k, 0.0))
	_coat.set_shader_parameter("skin", Color(c.get("skin", "2c2523")))
	var s: Array = l.get("socks", [0, 0, 0, 0])
	_coat.set_shader_parameter("socks", Vector4(s[0], s[1], s[2], s[3]))
	_coat.set_shader_parameter("blaze", HorseDB.FACES[l.get("face", "none")])
	_coat.set_shader_parameter("seed", Vector2(l.get("seed", 0.0), l.get("seed", 0.0) * 7.3))
	_coat.set_shader_parameter("scale", info.scale)
	var poll := _v3(info.markers.poll)
	var mouth := _v3(info.markers.mouth)
	var d := Vector2(mouth.z - poll.z, mouth.y - poll.y)
	_coat.set_shader_parameter("poll_pos", Vector2(poll.z, poll.y))
	_coat.set_shader_parameter("head_dir", d.normalized())
	_coat.set_shader_parameter("head_len", d.length() / 1.02)
	(part("Eyes").get_surface_override_material(0) as ShaderMaterial).set_shader_parameter("iris", Color(c.get("eye", "4a2814")))
	for j in _hair.size():
		var root := Color(c.mane[0])
		var tip := Color(c.mane[1])
		if j == 2: # feathering follows the socks
			root = Color(c.c[3]) if s.max() < 0.2 else Color("d9d2c6")
			tip = root.lightened(0.15)
		_hair[j].set_shader_parameter("root", root)
		_hair[j].set_shader_parameter("tip", tip)


func set_condition(dirt: float, wet: float, gloss: float) -> void:
	_coat.set_shader_parameter("dirt", dirt)
	_coat.set_shader_parameter("wet", wet)
	_coat.set_shader_parameter("gloss", gloss)


## equip: {saddle, pad, bridle, wraps, halter} -> item colour strings; a missing key hides that part.
func set_tack(equip: Dictionary) -> void:
	for n in TACK:
		var p := part(n)
		p.visible = equip.has(n.to_lower())
		if not p.visible:
			continue
		var col := Color(equip[n.to_lower()])
		for s in p.mesh.get_surface_count():
			p.set_surface_override_material(s, _tack_material(p.mesh.surface_get_material(s).resource_name, col, equip))


func _tack_material(id: String, col: Color, equip: Dictionary) -> Material:
	var key := id + col.to_html()
	if _tack_mats.has(key):
		return _tack_mats[key]
	var m := StandardMaterial3D.new()
	var tex := "res://assets/textures/horse/"
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.albedo_color = col
	m.normal_enabled = true
	match id:
		"tack_leather":
			m.roughness = 0.42
			m.normal_texture = load(tex + "leather_normal.png")
			m.normal_scale = 0.35
			m.uv1_scale = Vector3(5, 5, 5)
		"tack_metal":
			m.albedo_color = Color("c9c6bd")
			m.metallic = 1.0
			m.roughness = 0.24
		"tack_accent":
			m.albedo_color = Color(equip.get("accent", "c9a75a"))
			m.metallic = 0.5
			m.roughness = 0.35
		"tack_pad":
			var sm := ShaderMaterial.new()
			sm.shader = preload("res://shaders/saddle_pad.gdshader")
			sm.set_shader_parameter("cloth", col)
			sm.set_shader_parameter("trim", Color(equip.get("trim", "e9e2d2")))
			sm.set_shader_parameter("quilt", load(tex + "quilt_normal.png"))
			_tack_mats[key] = sm
			return sm
		_:
			m.roughness = 0.9
			m.normal_texture = load(tex + "leather_normal.png")
			m.normal_scale = 0.2
			m.uv1_scale = Vector3(8, 8, 8)
	_tack_mats[key] = m
	return m


# -------------------------------------------------------------- animation
func _build_tree() -> void:
	for a in player.get_animation_list():
		player.get_animation(a).loop_mode = Animation.LOOP_LINEAR if a in LOOPS else Animation.LOOP_NONE
	var bt := AnimationNodeBlendTree.new()
	var gaits := AnimationNodeBlendSpace1D.new()
	gaits.min_space = 0.0
	gaits.max_space = 4.0
	gaits.sync = true
	for i in 4:
		gaits.add_blend_point(_clip(GAITS[i]), float(i + 1), -1, GAITS[i])
	bt.add_node("gaits", gaits)
	bt.add_node("back", _clip("back"))
	bt.add_node("fwd_back", AnimationNodeBlend2.new())
	bt.connect_node("fwd_back", 0, "gaits")
	bt.connect_node("fwd_back", 1, "back")
	bt.add_node("stride", AnimationNodeTimeScale.new())
	bt.connect_node("stride", 0, "fwd_back")
	var tr := AnimationNodeTransition.new()
	tr.xfade_time = 0.7
	bt.add_node("pose", tr)
	for i in POSES.size():
		tr.add_input(POSES[i])
		bt.add_node("p_" + POSES[i], _clip(POSES[i]))
	for i in POSES.size():
		bt.connect_node("pose", i, "p_" + POSES[i])
	var spin := AnimationNodeBlendSpace1D.new()
	spin.sync = true
	spin.add_blend_point(_clip("turn_r"), -1.0, -1, "right")
	spin.add_blend_point(_clip("turn_l"), 1.0, -1, "left")
	bt.add_node("spin", spin)
	bt.add_node("spin_mix", AnimationNodeBlend2.new())
	bt.connect_node("spin_mix", 0, "pose")
	bt.connect_node("spin_mix", 1, "spin")
	bt.add_node("move", AnimationNodeBlend2.new())
	bt.connect_node("move", 0, "spin_mix")
	bt.connect_node("move", 1, "stride")
	bt.add_node("act_clip", _clip("rear"))
	bt.add_node("act_speed", AnimationNodeTimeScale.new())
	bt.connect_node("act_speed", 0, "act_clip")
	var shot := AnimationNodeOneShot.new()
	shot.fadein_time = 0.18
	shot.fadeout_time = 0.28
	bt.add_node("act", shot)
	bt.connect_node("act", 0, "move")
	bt.connect_node("act", 1, "act_speed")
	bt.connect_node("output", 0, "act")
	tree = AnimationTree.new()
	tree.tree_root = bt
	player.get_parent().add_child(tree)
	tree.anim_player = tree.get_path_to(player)
	tree.active = true


func _clip(n: String) -> AnimationNodeAnimation:
	var a := AnimationNodeAnimation.new()
	a.animation = n
	return a


## speed in m/s along the facing direction, gait 0..4 (continuous), turn -1..1 when standing.
func drive(speed: float, gait: float, turn: float, delta: float) -> void:
	var g := clampf(gait, 1.0, 4.0)
	var st: Array = [info.strides.walk, info.strides.trot, info.strides.canter, info.strides.gallop]
	var i := mini(int(g) - 1, 2)
	var stride: float = lerpf(st[i], st[i + 1], g - 1.0 - i)
	var moving := smoothstep(0.05, 0.7, absf(speed))
	if speed < -0.05:
		stride = info.back_stride
	stride_rate = clampf(absf(speed) / stride, 0.0, 2.6)
	phase = fposmod(phase + stride_rate * delta, 1.0)
	tree.set("parameters/gaits/blend_position", g)
	tree.set("parameters/fwd_back/blend_amount", move_toward(tree.get("parameters/fwd_back/blend_amount"), 1.0 if speed < -0.05 else 0.0, delta * 5.0))
	tree.set("parameters/stride/scale", stride_rate)
	tree.set("parameters/move/blend_amount", moving)
	var sp: float = clampf(absf(turn) * 1.4, 0.0, 1.0) * (1.0 - moving)
	tree.set("parameters/spin_mix/blend_amount", move_toward(tree.get("parameters/spin_mix/blend_amount"), sp, delta * 4.0))
	tree.set("parameters/spin/blend_position", signf(turn) if absf(turn) > 0.05 else tree.get("parameters/spin/blend_position"))
	for m in _hair:
		m.set_shader_parameter("wind", 0.35 + absf(speed) * 0.05)
		m.set_shader_parameter("drag", Vector3(0, clampf(speed, 0, 14) * 0.0035, -clampf(speed, 0, 14) * 0.010))


func set_pose(p: String, xfade := 0.7) -> void:
	if p == pose:
		return
	pose = p
	((tree.tree_root as AnimationNodeBlendTree).get_node("pose") as AnimationNodeTransition).xfade_time = xfade
	tree.set("parameters/pose/transition_request", p)


## One-shot clip on top of everything else; returns its duration in seconds.
func act(clip: String, speed := 1.0) -> float:
	((tree.tree_root as AnimationNodeBlendTree).get_node("act_clip") as AnimationNodeAnimation).animation = clip
	tree.set("parameters/act_speed/scale", speed)
	tree.set("parameters/act/request", AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)
	_action = clip
	return player.get_animation(clip).length / speed


func acting() -> bool:
	return tree.get("parameters/act/active")


# ---------------------------------------------------------------- markers
static func _v3(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


## World transform carrying rest-space point `marker` rigidly with `bone`.
func marker(name_: String, bone: String) -> Vector3:
	var b := skeleton.find_bone(bone)
	var pose_ := modifier.head_pose if bone == "head" and modifier.head_pose != Transform3D.IDENTITY else skeleton.get_bone_global_pose(b)
	return skeleton.global_transform * (pose_ * (skeleton.get_bone_global_rest(b).affine_inverse() * _v3(info.markers[name_])))


func bone_xform(bone: String) -> Transform3D:
	var b := skeleton.find_bone(bone)
	return skeleton.global_transform * (skeleton.get_bone_global_pose(b) * skeleton.get_bone_global_rest(b).affine_inverse())
