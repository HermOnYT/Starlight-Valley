class_name Horse
extends CharacterBody3D
## One horse in the world: ridden by the player, ridden by an NPC along a path, grazing, following, or standing in its stall.
## Feet follow the ground by ray casts; the body only collides sideways, so slopes and steps stay smooth.

signal jumped(peak: float)
signal landed
signal halted

enum Mode { IDLE, RIDDEN, FOLLOW, PATH, STALL, ACT }
const G := 11.0
const BEATS := {1: [0.0, 0.25, 0.5, 0.75], 2: [0.0, 0.5], 3: [0.05, 0.25, 0.45], 4: [0.0, 0.10, 0.28, 0.40]}
const GAIT_NAMES := ["Halt", "Walk", "Trot", "Canter", "Gallop"]

var data := {} ## save dictionary for owned horses, otherwise only {look, name}
var visual: HorseVisual
var link: SaddleLink
var mode := Mode.IDLE
var gait := 0 ## requested: -1 back, 0 halt .. 4 gallop
var steer := 0.0 ## -1 right .. 1 left
var speed := 0.0
var gait_blend := 0.0
var yaw_rate := 0.0
var stamina := 100.0
var exhausted := false
var air := false
var vy := 0.0
var air_time := 0.0
var home := Vector3.ZERO
var roam := 0.0 ## grazing radius
var follow: Node3D
var path: PackedVector2Array
var path_i := 0
var path_gait := 2
var path_loop := true
var brake := 0.0
var wading := 0.0
var trot_dist := 0.0
var last_y := 0.0
var _pitch := 0.0
var _roll := 0.0
var _phase := 0.0
var _ground := 0.0
var _slope := 0.0
var _think := 0.0
var _goal := Vector3.INF
var _snort := 6.0
var _dust: GPUParticles3D
var _spray: GPUParticles3D
var _own := false
var _act_left := 0.0
var _surface := "grass"
var _far := false
var _stuck := 0.0
var _come_dist := 14.0


static func create(p_data: Dictionary, owned := false) -> Horse:
	var h := Horse.new()
	h.data = p_data
	h._own = owned
	return h


func _ready() -> void:
	motion_mode = CharacterBody3D.MOTION_MODE_FLOATING
	collision_layer = 4
	collision_mask = 1 | 2
	visual = HorseVisual.create(data.look)
	add_child(visual)
	var cs := CollisionShape3D.new()
	var cap := CapsuleShape3D.new()
	cap.radius = 0.40
	cap.height = 2.1 * float(visual.info.scale)
	cs.shape = cap
	cs.rotation.x = PI / 2
	cs.position = Vector3(0, 1.02 * float(visual.info.scale), 0.05)
	add_child(cs)
	_dust = _particles(Color(0.62, 0.54, 0.42, 0.35), 0.5, 0.35)
	_spray = _particles(Color(0.85, 0.93, 0.96, 0.6), 0.16, 1.7)
	refresh()
	last_y = global_position.y
	_think = randf() * 5.0
	_snort = randf_range(3.0, 14.0)


func _particles(c: Color, size: float, up: float) -> GPUParticles3D:
	var p := GPUParticles3D.new()
	p.amount = 26
	p.lifetime = 0.9
	p.emitting = false
	var m := ParticleProcessMaterial.new()
	m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	m.emission_box_extents = Vector3(0.3, 0.05, 0.9)
	m.direction = Vector3(0, 1, -0.4)
	m.spread = 38.0
	m.initial_velocity_min = up * 0.6
	m.initial_velocity_max = up * 1.8
	m.gravity = Vector3(0, -0.6 if up < 1.0 else -9.0, 0)
	m.scale_min = 0.5
	m.scale_max = 1.4
	var fade := Curve.new()
	fade.add_point(Vector2(0, 0.4))
	fade.add_point(Vector2(0.35, 1))
	fade.add_point(Vector2(1, 0))
	var ft := CurveTexture.new()
	ft.curve = fade
	m.scale_curve = ft
	p.process_material = m
	var q := QuadMesh.new()
	q.size = Vector2.ONE * size
	var mat := StandardMaterial3D.new()
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = c
	mat.roughness = 1.0
	var gt := GradientTexture2D.new()
	gt.fill = GradientTexture2D.FILL_RADIAL
	gt.fill_from = Vector2(0.5, 0.5)
	gt.fill_to = Vector2(0.5, 0.0)
	var g := Gradient.new()
	g.set_color(0, Color.WHITE)
	g.set_color(1, Color(1, 1, 1, 0))
	gt.gradient = g
	mat.albedo_texture = gt
	q.material = mat
	p.draw_pass_1 = q
	add_child(p)
	return p


## Re-applies tack, dirt and shine from the save data.
func refresh() -> void:
	var tack: Dictionary = data.get("tack", {})
	var ridden := mode == Mode.RIDDEN or mode == Mode.PATH
	var t := {}
	if tack:
		t = Items.tack_look(tack)
		if not ridden and mode == Mode.STALL:
			t = {halter = "35506a"}
	elif data.get("halter", false):
		t = {halter = "5d4634"}
	visual.set_tack(t)
	if data.has("care"):
		visual.set_condition(clampf(1.0 - data.care.clean / 70.0, 0.0, 0.9), 0.0, clampf(data.care.clean / 100.0, 0.2, 1.0))


func max_speed() -> float:
	return (8.9 + 0.42 * (Game.stat(data, "speed") if _own else 6.0)) * lerpf(0.94, 1.03, float(visual.info.scale) / 1.12)


func gait_speed(g: int) -> float:
	var s: float = visual.info.scale
	match g:
		-1: return -0.9 * s
		1: return 1.65 * s + 0.1
		2: return 3.75 * s + 0.25
		3: return 5.6 * s + 1.0
		4: return max_speed() * (0.78 if exhausted else 1.0)
	return 0.0


## Runs per rendered frame (not per physics tick) so horse, rider and camera stay locked together at any refresh rate.
func _process(delta: float) -> void:
	delta = minf(delta, 0.05)
	var cam := get_viewport().get_camera_3d()
	var dist := cam.global_position.distance_to(global_position) if cam else 0.0
	_far = dist > 140.0 and mode != Mode.RIDDEN
	visual.visible = not _far
	visual.tree.active = not _far
	if _far and mode != Mode.PATH:
		return
	match mode:
		Mode.IDLE: _idle(delta)
		Mode.FOLLOW: _follow(delta)
		Mode.PATH: _along(delta)
		Mode.STALL: _stall(delta)
		Mode.ACT:
			gait = 0
			steer = 0.0
			_act_left -= delta
			if _act_left <= 0.0:
				mode = Mode.RIDDEN if link else Mode.IDLE
	_move(delta)
	visual.drive(speed, gait_blend, steer if absf(speed) < 0.3 else 0.0, delta)
	visual.modifier.turn = clampf(yaw_rate * 0.55, -1.0, 1.0)
	_sounds(delta)
	_dust.emitting = speed > 5.0 and not air and _surface in ["dirt", "sand"] and wading < 0.05 and not _far
	_spray.emitting = wading > 0.06 and speed > 1.0 and not air
	if link:
		link.lean = clampf(-yaw_rate * speed * 0.05, -1.0, 1.0)
		link.visible = not _far


# ------------------------------------------------------------------ movement
func _move(delta: float) -> void:
	var agility: float = (Game.stat(data, "agility") if _own else 6.0) / 10.0
	var feel: float = Game.s.skills.feel if _own else 0.0
	var balance: float = Game.s.skills.balance if _own else 0.0
	var want := gait_speed(gait)
	var tired := lerpf(1.0, 0.8, smoothstep(0.15, 0.5, wading)) # water holds the legs back
	want *= tired * (1.0 - clampf(_slope, 0.0, 0.7) * 0.55)
	if not air:
		var rate := 2.4 + agility * 1.2
		if absf(want) < absf(speed) or signf(want) != signf(speed):
			rate = 3.0 + brake * 6.0
		speed = move_toward(speed, want, rate * delta)
		if gait == 0 and absf(speed) < 0.05 and brake > 0.0:
			halted.emit()
	# blended gait follows real speed so transitions pass through every pace
	var sp := absf(speed)
	var g := 0.0
	for i in range(1, 5):
		var a := gait_speed(i - 1) if i > 1 else 0.0
		var b := gait_speed(i) if i < 4 else max_speed()
		if sp >= a:
			g = i - 1 + clampf((sp - a) / maxf(b - a, 0.01), 0.0, 1.0)
	# snap to clean paces: horses do not travel between a trot and a canter
	var snapped := floorf(g) + smoothstep(0.30, 0.70, g - floorf(g))
	gait_blend = lerpf(gait_blend, maxf(snapped, 1.0) if sp > 0.05 else 1.0, 1.0 - exp(-7.0 * delta))
	var turn_max := lerpf(1.75, 0.62 + 0.42 * agility, smoothstep(1.0, 10.5, sp)) * (1.0 + 0.07 * balance)
	yaw_rate = lerpf(yaw_rate, steer * turn_max * (0.35 if air else 1.0), 1.0 - exp(-(5.0 if sp < 4.0 else 3.2) * delta))
	rotation.y += yaw_rate * delta * (-1.0 if speed < -0.1 else 1.0)
	if _own:
		var pace := maxi(0, roundi(gait_blend)) if sp > 0.3 else 0
		var pool := 70.0 + Game.stat(data, "stamina") * 9.0
		var soul := 1.25 if data.bond >= 85.0 else 1.0
		var drain: float = [-7.0, -4.5, -1.6, 0.55, 6.2][pace] * (1.0 + clampf(_slope, -0.2, 0.6))
		if drain > 0.0:
			drain /= (1.0 + 0.10 * feel) * soul
		else:
			drain *= (1.0 + 0.12 * feel) * (0.6 + 0.7 * Game.mood(data))
		stamina = clampf(stamina - drain * delta * 100.0 / pool, 0.0, 100.0)
		if stamina <= 0.0 and not exhausted:
			exhausted = true
			if gait == 4:
				gait = 3
		elif stamina > 25.0:
			exhausted = false
	var f := global_basis.z
	f.y = 0.0
	f = f.normalized()
	var p := global_position
	# look ahead for things a sensible horse refuses
	if sp > 0.2 and not air:
		var dirn := f * signf(speed)
		var q := p + dirn * (1.5 + sp * 0.12)
		var rise := _height(q) - _ground
		var deep := Water.depth(q.x, q.z) > 1.25 and _height(q) < Water.level_at(q.x, q.z)
		if rise > 1.35 + sp * 0.1 or deep or absf(q.x) > 1000.0 or absf(q.z) > 1000.0:
			speed = move_toward(speed, 0.0, 22.0 * delta)
			if absf(speed) < 0.5:
				gait = 0
	velocity = f * speed
	velocity.y = 0.0
	var before := global_position
	move_and_slide()
	if get_slide_collision_count() > 0 and not air:
		var real := (global_position - before).length() / delta
		speed = signf(speed) * minf(absf(speed), real + 0.6)
		_stuck = _stuck + delta if real < 0.25 else 0.0
		if _stuck > 1.6:
			gait = 0
		elif gait > 0:
			# step around whatever is in the way instead of pushing against it
			var n := get_slide_collision(0).get_normal()
			if n.dot(f) < -0.25:
				var side := f.cross(n).y
				rotation.y -= (signf(side) if absf(side) > 0.05 else signf(steer + 0.01)) * 1.5 * delta
	else:
		_stuck = 0.0
	p = global_position
	var s: float = visual.info.scale
	var hf := _height(p + f * 0.72 * s)
	var hb := _height(p - f * 0.72 * s)
	var hm := _height(p)
	_ground = maxf((hf + hb) * 0.5, hm - 0.15)
	_slope = lerpf(_slope, (hf - hb) / (1.44 * s), 1.0 - exp(-8.0 * delta))
	_surface = Terrain.surface(p.x, p.z) if absf(hm - Terrain.height(p.x, p.z)) < 0.2 else ("wood" if World.region(p) != "Starlight Valley" else "stone")
	wading = maxf(0.0, Water.level_at(p.x, p.z) - _ground)
	if air:
		air_time += delta
		vy -= G * delta
		p.y += vy * delta
		if p.y <= _ground and vy < 0.0:
			p.y = _ground
			air = false
			Audio.play_at("jump_land", p)
			landed.emit()
	else:
		var y := lerpf(p.y, _ground, 1.0 - exp(-16.0 * delta))
		if p.y - _ground > 0.9:
			air = true
			vy = 0.0
		else:
			p.y = y
	global_position = p
	_pitch = lerpf(_pitch, -atan(_slope) * (0.25 if air else 0.92), 1.0 - exp(-9.0 * delta))
	_roll = lerpf(_roll, clampf(yaw_rate * speed * 0.018, -0.16, 0.16), 1.0 - exp(-6.0 * delta))
	visual.rotation = Vector3(_pitch, 0, -_roll)


func _height(p: Vector3) -> float:
	if _far:
		return Terrain.height(p.x, p.z)
	var q := PhysicsRayQueryParameters3D.create(Vector3(p.x, global_position.y + 1.7, p.z), Vector3(p.x, global_position.y - 6.0, p.z), 1)
	var r := get_world_3d().direct_space_state.intersect_ray(q)
	return r.position.y if r else Terrain.height(p.x, p.z)


func can_jump() -> bool:
	return not air and speed > 2.4 and wading < 0.6


func jump() -> void:
	if not can_jump():
		return
	var peak: float = 0.92 + clampf((speed - 3.0) * 0.055, 0.0, 0.42) + ((Game.s.skills.eye * 0.035 + Game.stat(data, "agility") * 0.012) if _own else 0.05)
	vy = sqrt(2.0 * G * peak)
	air = true
	air_time = 0.0
	visual.act("jump", 0.80 / (2.0 * vy / G))
	if link:
		link.rider.act("ride_jump")
	Audio.play_at("jump_takeoff", global_position)
	stamina = maxf(0.0, stamina - 2.5)
	jumped.emit(peak)


func act(clip: String, speed_ := 1.0) -> float:
	mode = Mode.ACT
	speed = 0.0
	gait = 0
	_act_left = visual.act(clip, speed_)
	return _act_left


# ------------------------------------------------------------------ minds
func _idle(delta: float) -> void:
	_think -= delta
	if _goal != Vector3.INF:
		if visual.pose == "idle":
			_steer_to(_goal, 1)
		if Vector2(_goal.x - global_position.x, _goal.z - global_position.z).length() < 1.2 or _think < -14.0:
			_goal = Vector3.INF
			gait = 0
			steer = 0.0
			_think = randf_range(5.0, 14.0)
			visual.set_pose(["graze", "graze", "idle", "look"].pick_random(), 1.2)
		return
	gait = 0
	steer = 0.0
	if _think < 0.0:
		_think = randf_range(6.0, 16.0)
		if roam > 0.0 and randf() < 0.55:
			visual.set_pose("idle", 0.9)
			var a := randf() * TAU
			_goal = home + Vector3(cos(a), 0, sin(a)) * randf() * roam
			_think = 3.0
		else:
			visual.set_pose(["graze", "idle", "look", "graze"].pick_random() if roam > 0.0 else ["idle", "look"].pick_random(), 1.2)
			if randf() < 0.15 and speed == 0.0 and visual.pose == "idle":
				visual.act(["shake", "paw"].pick_random())


func _stall(delta: float) -> void:
	gait = 0
	steer = 0.0
	_think -= delta
	if _think < 0.0:
		_think = randf_range(7.0, 18.0)
		visual.set_pose(["idle", "look", "eat", "idle"].pick_random(), 1.2)


func _follow(_delta: float) -> void:
	if follow == null:
		mode = Mode.IDLE
		return
	visual.set_pose("idle", 0.4)
	if _stuck > 1.2 and follow is Player: # a fence is in the way: come in from closer by
		_stuck = 0.0
		_come_dist = maxf(3.0, _come_dist * 0.5)
		(follow as Player).fetch_horse(_come_dist)
	var d := Vector2(follow.global_position.x - global_position.x, follow.global_position.z - global_position.z).length()
	if d < 2.6:
		gait = 0
		steer = 0.0
		if speed < 0.1:
			mode = Mode.IDLE
			roam = 0.0
			home = global_position
			_think = 8.0
			visual.act("nuzzle", 1.0)
			Audio.play_at("horse_nicker", global_position)
	else:
		_steer_to(follow.global_position, 4 if d > 26.0 else (3 if d > 14.0 else (2 if d > 7.0 else 1)))


func _along(_delta: float) -> void:
	if path.is_empty():
		return
	var t := path[path_i]
	if Vector2(t.x - global_position.x, t.y - global_position.z).length() < 3.2 + speed * 0.25:
		path_i += 1
		if path_i >= path.size():
			if path_loop:
				path_i = 0
			else:
				path.reverse()
				path_i = 1
	_steer_to(Vector3(path[path_i].x, 0, path[path_i].y), path_gait)
	# yield to the player instead of ploughing through
	var pl := get_tree().get_first_node_in_group("hero") as Node3D
	if pl and not _far:
		var rel := global_transform.affine_inverse() * pl.global_position
		if rel.z > 0.0 and rel.z < 5.5 and absf(rel.x) < 1.6:
			gait = 0
	if _far:
		speed = gait_speed(path_gait)


func _steer_to(target: Vector3, g: int) -> void:
	var l := global_transform.affine_inverse() * Vector3(target.x, global_position.y, target.z)
	var a := atan2(l.x, l.z)
	steer = clampf(a * 1.8, -1.0, 1.0)
	gait = (1 if absf(a) < 2.2 else 0) if absf(a) > 0.9 else g


func call_to(n: Node3D) -> void:
	follow = n
	_come_dist = 14.0
	visual.set_pose("idle", 0.4)
	mode = Mode.FOLLOW


# ------------------------------------------------------------------ sound
func _sounds(delta: float) -> void:
	if _far:
		return
	var ph := visual.phase
	if absf(speed) > 0.3 and not air:
		var g := clampi(roundi(gait_blend), 1, 4)
		for b: float in BEATS[g]:
			if (_phase < b and ph >= b) or (_phase > ph and (b > _phase or b <= ph)):
				var surf := "water" if wading > 0.08 else _surface
				Audio.play_at("hoof_" + surf, global_position, [-13.0, -9.0, -6.0, -3.5][g - 1] - (0.0 if mode == Mode.RIDDEN else 3.0))
				if link and mode == Mode.RIDDEN and randf() < 0.10:
					Audio.play_at(["tack_creak", "tack_jingle"].pick_random(), global_position + Vector3.UP * 1.6, -5.0)
	_phase = ph
	_snort -= delta * (1.0 + absf(speed) * 0.12)
	if _snort < 0.0:
		_snort = randf_range(9.0, 24.0)
		var c := "horse_breath" if speed > 4.0 else (["horse_snort", "horse_snort", "horse_nicker", "horse_chew"].pick_random() as String)
		Audio.play_at(c, global_position + global_basis.z * 1.3 + Vector3.UP * 1.5, -4.0)


## 0..1 height margin used by fences: how far the hooves are above the ground.
func clearance() -> float:
	return global_position.y - _ground + (0.36 if air else 0.0)
