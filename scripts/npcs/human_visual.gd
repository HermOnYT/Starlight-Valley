class_name HumanVisual
extends Node3D
## Dressable human used for the player and every NPC. Model faces +Z.

const LOOPS := ["idle", "walk", "run", "ride_idle", "ride_walk", "ride_trot", "ride_canter", "ride_gallop", "brush", "pick_hoof", "talk"]
const GROUPS := {
	top = ["Polo", "Jumper", "Jacket"], bottom = ["Breeches", "Jeans"], boots = ["TallBoots", "ShortBoots"],
	hair = ["Hair_ponytail", "Hair_low", "Hair_braid", "Hair_long", "Hair_bob", "Hair_short", "Hair_bun"],
}
const DEFAULT := {
	skin = "d09a7c", lips = "b0625a", hair = "Hair_ponytail", hair_color = "5a3a22", eyes = "4d7082", beard = 0.0, freckles = 0.4,
	top = "Polo", top_color = "7a9aa6", vest = "", bottom = "Breeches", bottom_color = "e8e0d0", boots = "TallBoots", boots_color = "2e1c14",
	gloves = "", helmet = "2c3440", height = 1.0,
}

var look := {}
var skeleton: Skeleton3D
var player: AnimationPlayer
var tree: AnimationTree
var ik: RiderIK
var helmet_on := false
var mounted := false
var _hair_mat: ShaderMaterial


static func create(p_look: Dictionary) -> HumanVisual:
	var v := HumanVisual.new()
	v.look = DEFAULT.merged(p_look, true)
	return v


func _ready() -> void:
	var model: Node3D = preload("res://assets/models/characters/rider.glb").instantiate()
	add_child(model)
	skeleton = model.find_children("*", "Skeleton3D", true, false)[0]
	player = model.find_children("*", "AnimationPlayer", true, false)[0]
	_hair_mat = ShaderMaterial.new()
	_hair_mat.shader = preload("res://shaders/horse_hair.gdshader")
	_hair_mat.set_shader_parameter("strands", preload("res://assets/textures/horse/hair_strands.png"))
	_build_tree()
	ik = RiderIK.new()
	ik.active = false
	skeleton.add_child(ik)
	apply_look(look)


func part(n: String) -> MeshInstance3D:
	return skeleton.find_child(n, true, false) as MeshInstance3D


func _cloth(col: String, rough := 0.88, scale_ := 14.0, depth := 0.12) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(col)
	m.roughness = rough
	m.normal_enabled = true
	m.normal_texture = preload("res://assets/textures/horse/leather_normal.png")
	m.normal_scale = depth
	m.uv1_scale = Vector3.ONE * scale_
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.rim_enabled = rough > 0.6
	m.rim = 0.06
	m.rim_tint = 0.8
	return m


func apply_look(l: Dictionary) -> void:
	look = DEFAULT.merged(l, true)
	scale = Vector3.ONE * look.height
	var skin := ShaderMaterial.new()
	skin.shader = preload("res://shaders/human_skin.gdshader")
	skin.set_shader_parameter("tone", Color(look.skin))
	skin.set_shader_parameter("lips", Color(look.lips))
	skin.set_shader_parameter("brow", Color(look.hair_color).darkened(0.45))
	skin.set_shader_parameter("beard", look.beard)
	skin.set_shader_parameter("freckles", look.freckles)
	for n in ["Head", "Hands", "Forearms"]:
		part(n).set_surface_override_material(0, skin)
	var eye := ShaderMaterial.new()
	eye.shader = preload("res://shaders/human_eye.gdshader")
	eye.set_shader_parameter("iris", Color(look.eyes))
	eye.set_shader_parameter("skin", Color(look.skin))
	eye.set_shader_parameter("phase", randf())
	part("Eyes").set_surface_override_material(0, eye)
	_hair_mat.set_shader_parameter("root", Color(look.hair_color).darkened(0.35))
	_hair_mat.set_shader_parameter("tip", Color(look.hair_color).lightened(0.10))
	var scalp := StandardMaterial3D.new()
	scalp.albedo_color = Color(look.hair_color).darkened(0.5)
	part("Scalp").set_surface_override_material(0, scalp)
	for g in GROUPS:
		for n: String in GROUPS[g]:
			part(n).visible = n == look[g]
	for n: String in GROUPS.hair:
		part(n).set_surface_override_material(0, _hair_mat)
	part(look.top).set_surface_override_material(0, _cloth(look.top_color))
	var bottom := ShaderMaterial.new()
	bottom.shader = preload("res://shaders/breeches.gdshader")
	bottom.set_shader_parameter("color", Color(look.bottom_color))
	bottom.set_shader_parameter("denim", 1.0 if look.bottom == "Jeans" else 0.0)
	bottom.set_shader_parameter("under_jacket", 1.0 if look.top == "Jacket" else 0.0)
	bottom.set_shader_parameter("cut", {"Polo": 0.968, "Jumper": 0.945}.get(look.top, 2.0))
	part(look.bottom).set_surface_override_material(0, bottom)
	part(look.boots).set_surface_override_material(0, _cloth(look.boots_color, 0.32, 6.0, 0.15))
	part("Forearms").visible = look.top == "Polo"
	part("Vest").visible = look.vest != ""
	if look.vest != "":
		part("Vest").set_surface_override_material(0, _cloth(look.vest, 0.7))
	part("Gloves").visible = look.gloves != ""
	part("Hands").visible = look.gloves == ""
	if look.gloves != "":
		part("Gloves").set_surface_override_material(0, _cloth(look.gloves, 0.6))
	if look.helmet != "":
		part("Helmet").set_surface_override_material(0, _cloth(look.helmet, 0.55, 20.0, 0.2))
	set_helmet(helmet_on)


func set_helmet(on: bool) -> void:
	helmet_on = on and look.helmet != ""
	part("Helmet").visible = helmet_on
	part("Strap").visible = helmet_on
	part("Scalp").visible = not helmet_on
	if helmet_on: # tall styles are tucked into a low tie under the helmet
		for n: String in GROUPS.hair:
			part(n).visible = n == ("Hair_braid" if look.hair == "Hair_braid" else "Hair_low") and look.hair != "Hair_short"
	else:
		for n: String in GROUPS.hair:
			part(n).visible = n == look.hair


# -------------------------------------------------------------- animation
func _build_tree() -> void:
	for a in player.get_animation_list():
		player.get_animation(a).loop_mode = Animation.LOOP_LINEAR if a in LOOPS else Animation.LOOP_NONE
	var bt := AnimationNodeBlendTree.new()
	var foot := AnimationNodeBlendSpace1D.new()
	foot.sync = true
	foot.min_space = 0.0
	foot.max_space = 1.0
	foot.add_blend_point(_clip("walk"), 0.0, -1, "walk")
	foot.add_blend_point(_clip("run"), 1.0, -1, "run")
	var ride := AnimationNodeBlendSpace1D.new()
	ride.sync = true
	ride.min_space = 0.0
	ride.max_space = 4.0
	for i in 4:
		var n: String = ["ride_walk", "ride_trot", "ride_canter", "ride_gallop"][i]
		ride.add_blend_point(_clip(n), float(i + 1), -1, n)
	bt.add_node("foot", foot)
	bt.add_node("ride", ride)
	for p in ["foot", "ride"]:
		bt.add_node(p + "_t", AnimationNodeTimeScale.new())
		bt.connect_node(p + "_t", 0, p)
		bt.add_node(p + "_idle", _clip("idle" if p == "foot" else "ride_idle"))
		bt.add_node(p + "_mix", AnimationNodeBlend2.new())
		bt.connect_node(p + "_mix", 0, p + "_idle")
		bt.connect_node(p + "_mix", 1, p + "_t")
	bt.add_node("mode", AnimationNodeBlend2.new())
	bt.connect_node("mode", 0, "foot_mix")
	bt.connect_node("mode", 1, "ride_mix")
	bt.add_node("act_clip", _clip("wave"))
	var shot := AnimationNodeOneShot.new()
	shot.fadein_time = 0.2
	shot.fadeout_time = 0.3
	bt.add_node("act", shot)
	bt.connect_node("act", 0, "mode")
	bt.connect_node("act", 1, "act_clip")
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


func drive_foot(speed: float) -> void:
	var r := clampf((speed - 1.7) / 2.6, 0.0, 1.0)
	tree.set("parameters/foot/blend_position", r)
	tree.set("parameters/foot_mix/blend_amount", smoothstep(0.05, 0.6, speed))
	tree.set("parameters/foot_t/scale", speed / lerpf(1.40, 2.70, r) / look.height)
	tree.set("parameters/mode/blend_amount", 0.0)


## Rider clips share the horse's normalised stride, so the seat follows the back exactly.
func drive_ride(horse: HorseVisual, gait: float, speed: float) -> void:
	tree.set("parameters/ride/blend_position", clampf(gait, 1.0, 4.0))
	tree.set("parameters/ride_mix/blend_amount", smoothstep(0.05, 0.7, absf(speed)))
	tree.set("parameters/ride_t/scale", horse.stride_rate)
	tree.set("parameters/mode/blend_amount", 1.0)


func act(clip: String) -> float:
	((tree.tree_root as AnimationNodeBlendTree).get_node("act_clip") as AnimationNodeAnimation).animation = clip
	tree.set("parameters/act/request", AnimationNodeOneShot.ONE_SHOT_REQUEST_FIRE)
	return player.get_animation(clip).length


func stop_act() -> void:
	tree.set("parameters/act/request", AnimationNodeOneShot.ONE_SHOT_REQUEST_FADE_OUT)


func hand_pos(side: String) -> Vector3:
	var b := skeleton.find_bone("fingers" + side)
	return skeleton.global_transform * (ik.fingers[side] if ik.active and ik.fingers.has(side) else skeleton.get_bone_global_pose(b).origin)
