class_name Fence
extends Node3D
## One obstacle. Judges every horse the player rides over it: clear, pole down, or run-out.

signal crossed(fence: Fence, clear: bool, forward: bool)

var kind := "poles"
var h := 0.8
var solid := false
var number := 0
var active := true
var _poles: Array[Node3D] = []
var _rest: Array[Transform3D] = []
var _side := 0.0
var _marker: Label3D
var _glow: MeshInstance3D


static func create(p_kind: String, p_h: float, p_solid := false) -> Fence:
	var f := Fence.new()
	f.kind = p_kind
	f.h = p_h
	f.solid = p_solid
	return f


func _ready() -> void:
	if solid:
		add_child(Kit.scene(kind))
		for x in [-2.15, 2.15]:
			var fl := Kit.scene("jump_flag_white" if x > 0 else "jump_flag_red")
			fl.position.x = x
			add_child(fl)
	else:
		for s in [-1.0, 1.0]:
			var w := Kit.scene("jump_wing")
			w.position.x = 1.8 * s
			w.rotation.y = 0.0 if s < 0 else PI
			add_child(w)
		var n := maxi(1, roundi(h / 0.32))
		for i in n:
			var y := h - 0.05 - i * (h - 0.05) / n
			_bar("jump_plank" if kind == "plank" and i == 0 else "jump_pole", Vector3(0, y - (0.12 if kind == "plank" and i == 0 else 0.0), 0.0))
		if kind == "wall":
			add_child(Kit.scene("jump_wall"))
			for q in _poles.slice(1):
				q.visible = false
		elif kind == "brush":
			var b := Kit.scene("jump_brush")
			b.scale.y = minf(1.0, (h - 0.12) / 0.88)
			add_child(b)
		elif kind == "oxer":
			_bar("jump_pole", Vector3(0, h - 0.02, 0.75))
			for s in [-1.0, 1.0]:
				var w := Kit.scene("jump_wing")
				w.position = Vector3(1.8 * s, 0, 0.75)
				w.rotation.y = 0.0 if s < 0 else PI
				add_child(w)
	_marker = Label3D.new()
	_marker.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_marker.no_depth_test = false
	_marker.font_size = 160
	_marker.pixel_size = 0.006
	_marker.outline_size = 40
	_marker.outline_modulate = Color("1d2736")
	_marker.modulate = Color("ffe2a0")
	_marker.position = Vector3(0, maxf(h, 1.0) + 1.25, 0)
	_marker.visible = false
	add_child(_marker)


func _bar(asset: String, p: Vector3) -> void:
	var b := Kit.scene(asset)
	b.position = p
	add_child(b)
	_poles.append(b)
	_rest.append(b.transform)


func show_number(n: int, next: bool) -> void:
	number = n
	_marker.visible = n > 0
	_marker.text = str(n)
	_marker.modulate = Color("ffd36b") if next else Color(1, 1, 1, 0.55)
	_marker.font_size = 200 if next else 120


func reset() -> void:
	for i in _poles.size():
		if _poles[i] is RigidBody3D:
			continue
		_poles[i].transform = _rest[i]
		_poles[i].visible = true


func _process(_d: float) -> void:
	if not active:
		return
	var pl := Main.player
	if pl == null or not pl.riding:
		_side = 0.0
		return
	var l := global_transform.affine_inverse() * pl.horse.global_position
	if absf(l.z) > 6.0 or absf(l.x) > 4.0:
		_side = 0.0
		return
	var s := signf(l.z)
	if _side != 0.0 and s != _side and absf(l.x) < 1.95:
		var over := pl.horse.air and pl.horse.clearance() > h - 0.04
		var clear := over if not solid else pl.horse.air
		if clear:
			Game.event("jump", "any")
			Game.s.stats.jumps += 1
			Game.add_horse_xp(pl.horse.data, 3.0)
		elif not solid:
			_knock(pl.horse)
		crossed.emit(self, clear, _side < 0.0)
	_side = s


func _knock(horse: Horse) -> void:
	Audio.play_at("pole_knock", global_position + Vector3.UP * 0.5)
	var dir := horse.global_basis.z
	horse.speed *= 0.72
	for i in mini(2, _poles.size()):
		var p := _poles[i]
		if not p.visible:
			continue
		p.visible = false
		var b := RigidBody3D.new()
		b.collision_layer = 8
		b.collision_mask = 1
		b.mass = 6.0
		var cs := CollisionShape3D.new()
		var cy := BoxShape3D.new()
		cy.size = Vector3(3.5, 0.1, 0.1)
		cs.shape = cy
		b.add_child(cs)
		b.add_child(Kit.scene("jump_pole"))
		get_parent().add_child(b)
		b.global_transform = p.global_transform
		b.linear_velocity = dir * (horse.speed * 0.45) + Vector3.UP * 1.2
		b.angular_velocity = Vector3(randf_range(-2, 2), randf_range(-1.5, 1.5), 0)
		get_tree().create_timer(14.0).timeout.connect(func() -> void:
			if is_instance_valid(b):
				b.queue_free()
			reset())
