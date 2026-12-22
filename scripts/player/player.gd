class_name Player
extends CharacterBody3D
## The rider: walking, mounting, riding input and hands-on horse care.

signal prompt_changed(text: String, secondary: String)

const WALK := 1.75
const RUN := 4.6
var visual: HumanVisual
var cam: CameraRig
var horse: Horse ## the horse that belongs to the player and is out in the world
var riding := false
var busy := false
var locked := false ## menus, dialogue
var auto := {} ## scripted input for tests: {steer, gait}
var near := {}
var _hold := 0.0
var _hold_back := 0.0
var _step := 0.0
var _scan := 0.0
var _prompt := "~"
var _travel := 0.0
var _last := Vector3.ZERO
var _coll: CollisionShape3D
var _face := 0.0


func _ready() -> void:
	add_to_group("hero")
	collision_layer = 4
	collision_mask = 1 | 2
	floor_max_angle = deg_to_rad(52)
	floor_snap_length = 0.45
	_coll = CollisionShape3D.new()
	var c := CapsuleShape3D.new()
	c.radius = 0.27
	c.height = 1.7
	_coll.shape = c
	_coll.position.y = 0.87
	add_child(_coll)
	visual = HumanVisual.create(look())
	add_child(visual)
	cam = CameraRig.new()
	add_child(cam)
	cam.target = self
	Game.look_changed.connect(func() -> void: visual.apply_look(look()))
	_last = global_position


func look() -> Dictionary:
	return Items.wear_look(Game.s.outfit, Game.s.look)


func _unhandled_input(e: InputEvent) -> void:
	if locked or busy:
		return
	if e.is_action_pressed("interact") and near:
		near.fn.call()
	elif e.is_action_pressed("care"):
		if riding:
			dismount()
		elif horse and horse.global_position.distance_to(global_position) < 3.4:
			Main.ui.open("care")
	elif e.is_action_pressed("whistle"):
		whistle()
	elif e.is_action_pressed("jump") and riding:
		horse.jump()
	elif riding:
		if e.is_action_pressed("forward"):
			horse.gait = mini(horse.gait + 1, 4 if not horse.exhausted else 3)
			horse.brake = 0.0
			_hold = 0.0
		elif e.is_action_pressed("back"):
			horse.gait = maxi(horse.gait - 1, 0)
			_hold_back = 0.0
		elif e.is_action_pressed("sprint") and not horse.exhausted:
			horse.gait = 4
			horse.brake = 0.0
		else:
			for i in 4:
				if e.is_action_pressed("trick_%d" % (i + 1)):
					trick(i)


func _process(delta: float) -> void:
	delta = minf(delta, 0.05)
	if riding:
		_ride(delta)
	elif not busy:
		_walk(delta)
	if Game.playing:
		var moved := Vector2(global_position.x - _last.x, global_position.z - _last.z).length()
		_last = global_position
		if moved < 2.0 and riding:
			_distance(moved, delta)
	RenderingServer.global_shader_parameter_set("hero_pos", global_position)
	_scan -= delta
	if _scan <= 0.0:
		_scan = 0.1
		_look_for_things()


func _walk(delta: float) -> void:
	var v := Vector2.ZERO if locked else Input.get_vector("left", "right", "forward", "back")
	var run := not Input.is_action_pressed("sprint")
	var want := Vector3.ZERO
	if v.length() > 0.1:
		want = (Basis(Vector3.UP, cam.yaw) * Vector3(v.x, 0, v.y)).normalized() * (RUN if run and v.length() > 0.6 else WALK)
		_face = atan2(want.x, want.z)
	var deep := Water.depth(global_position.x + want.x * 0.3, global_position.z + want.z * 0.3)
	if deep > 1.05:
		want = Vector3.ZERO
	want *= 1.0 - clampf(deep, 0.0, 1.0) * 0.55
	var h := Vector3(velocity.x, 0, velocity.z).move_toward(want, delta * 15.0)
	velocity = Vector3(h.x, velocity.y - 14.0 * delta, h.z)
	if is_on_floor():
		velocity.y = maxf(velocity.y, -1.0)
	rotation.y = lerp_angle(rotation.y, _face, 1.0 - exp(-11.0 * delta))
	move_and_slide()
	if global_position.y < Terrain.height(global_position.x, global_position.z) - 1.5:
		global_position.y = Terrain.height(global_position.x, global_position.z) + 0.5
	var sp := Vector2(velocity.x, velocity.z).length()
	visual.drive_foot(sp)
	_step += sp * delta
	if _step > (1.35 if sp > 2.5 else 0.72):
		_step = 0.0
		Audio.play_at("step_hard" if Terrain.surface(global_position.x, global_position.z) == "stone" else "step_grass", global_position, -8.0)


# ------------------------------------------------------------------ riding
func _ride(delta: float) -> void:
	global_transform = Transform3D(Basis(Vector3.UP, horse.rotation.y), horse.global_position)
	if auto:
		horse.steer = auto.get("steer", 0.0)
		horse.gait = auto.get("gait", 0)
	elif horse.mode == Horse.Mode.RIDDEN:
		var v := 0.0 if locked else Input.get_axis("right", "left")
		horse.steer = move_toward(horse.steer, v, delta * 5.0)
		if locked:
			horse.gait = 0
			horse.brake = 1.0
		else:
			if Input.is_action_pressed("forward"):
				_hold += delta
				if _hold > 0.75:
					_hold = 0.0
					horse.gait = mini(horse.gait + 1, 3)
			if Input.is_action_pressed("back"):
				_hold_back += delta
				horse.brake = 1.0
				if _hold_back > 0.35 and horse.gait > 0:
					horse.gait = 0
				if _hold_back > 0.7 and horse.speed < 0.1:
					horse.gait = -1
			else:
				horse.brake = 0.0
				if horse.gait < 0:
					horse.gait = 0
	visual.drive_ride(horse.visual, horse.gait_blend, horse.speed)


func _distance(d: float, delta: float) -> void:
	_travel += d
	if d > 0.01:
		var g := clampi(roundi(horse.gait_blend), 1, 4)
		Game.event("gait", ["", "walk", "trot", "canter", "gallop"][g], d)
		Game.s.stats.distance += d
		var h := Game.horse()
		h.care.clean = maxf(0.0, h.care.clean - d * 0.004)
		h.care.hooves = maxf(0.0, h.care.hooves - d * 0.005)
		if horse.wading > 0.35:
			h.care.clean = minf(100.0, h.care.clean + d * 0.3)
	elif horse.gait == 0 and _travel > 3.0 and horse.speed < 0.05:
		Game.event("stop", "any")
	if _travel > 120.0:
		_travel = 4.0
		Game.add_horse_xp(Game.horse(), 5.0)
		Game.add_bond(Game.horse(), 0.35)
		horse.refresh()


func mount(h: Horse) -> void:
	if busy or riding:
		return
	busy = true
	horse = h
	h.mode = Horse.Mode.RIDDEN
	h.gait = 0
	h.steer = 0.0
	h.visual.set_pose("idle", 0.3)
	h.refresh()
	_coll.disabled = true
	velocity = Vector3.ZERO
	visual.set_helmet(true)
	# walk to the near side, then swing up
	var hb := h.global_basis.orthonormalized()
	var stand := h.global_position + hb.x * (float(h.visual.info.markers.barrel) + 0.42) + hb.z * 0.18
	stand.y = global_position.y
	var from := global_transform
	var to := Transform3D(Basis(Vector3.UP, h.rotation.y), stand)
	var t := 0.0
	var dur := clampf(from.origin.distance_to(stand) / 2.2, 0.15, 0.9)
	visual.drive_foot(1.4)
	while t < dur:
		t += get_process_delta_time()
		global_transform = from.interpolate_with(to, smoothstep(0.0, dur, t))
		await get_tree().process_frame
	visual.drive_foot(0.0)
	var link := SaddleLink.new(h.visual, visual)
	get_parent().add_child(link)
	visual.ik.active = false
	var len_ := visual.act("mount")
	Audio.play_at("tack_creak", h.global_position + Vector3.UP)
	cam.horse = h
	t = 0.0
	visual.top_level = true
	while t < len_ - 0.12:
		t += get_process_delta_time()
		var seat := link.seat_transform()
		var k := smoothstep(0.32 * len_, 0.80 * len_, t)
		visual.global_transform = Transform3D(seat.basis, to.origin.lerp(seat.origin, k) + Vector3.UP * sin(k * PI) * 0.10)
		await get_tree().process_frame
	h.link = link
	link.update(0.0)
	riding = true
	busy = false
	visual.drive_ride(h.visual, 1.0, 0.0)
	Game.s.stats.rides += 1
	Game.event("mount", "any")


func dismount() -> void:
	if not riding or busy or horse.speed > 1.2 or horse.air:
		if riding and horse.speed > 1.2:
			horse.gait = 0
			horse.brake = 1.0
		return
	busy = true
	horse.gait = 0
	horse.speed = 0.0
	horse.steer = 0.0
	var link := horse.link
	horse.link = null
	visual.ik.active = false
	var len_ := visual.act("dismount")
	var hb := horse.global_basis.orthonormalized()
	var stand := horse.global_position + hb.x * (float(horse.visual.info.markers.barrel) + 0.48) + hb.z * 0.1
	stand.y = maxf(Terrain.height(stand.x, stand.z), horse.global_position.y - 0.2)
	riding = false
	visual.drive_foot(0.0)
	var t := 0.0
	while t < len_ - 0.1:
		t += get_process_delta_time()
		var seat := link.seat_transform()
		var k := smoothstep(0.30 * len_, 0.85 * len_, t)
		visual.global_transform = Transform3D(seat.basis, seat.origin.lerp(stand, k))
		await get_tree().process_frame
	link.queue_free()
	visual.top_level = false
	visual.transform = Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * float(visual.look.height)), Vector3.ZERO)
	global_transform = Transform3D(Basis(Vector3.UP, horse.rotation.y), stand + Vector3.UP * 0.05)
	_face = horse.rotation.y
	visual.set_helmet(false)
	_coll.disabled = false
	cam.horse = null
	horse.mode = Horse.Mode.IDLE
	horse.home = horse.global_position
	horse.roam = 0.0
	busy = false
	reset_physics_interpolation()
	Game.event("dismount", "any")


func whistle() -> void:
	if riding or horse == null:
		return
	Audio.play("horse_nicker", 2.0, 1.2)
	visual.act("wave")
	var d := horse.global_position.distance_to(global_position)
	var reach := 60.0 + 60.0 * Game.bond_tier(Game.horse())
	if d < 3.0:
		return
	if d > reach or horse.mode == Horse.Mode.STALL:
		# too far to hear: the stable hands bring the horse along the nearest path
		fetch_horse(14.0)
	horse.call_to(self)
	Game.toast.emit("%s is on the way" % horse.data.name, "horse")


## Puts the horse just out of view behind the camera.
func fetch_horse(dist: float) -> void:
	var a := cam.yaw + 0.5
	var p := global_position + Vector3(sin(a), 0, cos(a)) * dist
	if Water.depth(p.x, p.z) > 0.8:
		p = global_position + Vector3(2, 0, 2)
	horse.global_position = World.at(p.x, p.z)
	horse.rotation.y = a + PI


func trick(i: int) -> void:
	if not riding or horse.speed > 0.4 or horse.mode != Horse.Mode.RIDDEN:
		return
	var need: int = [2, 3, 99, 0][i]
	if i == 2:
		return
	if Game.bond_tier(horse.data) < need:
		Game.toast.emit("%s does not trust you enough for that yet" % horse.data.name, "heart")
		return
	if i == 3:
		visual.act("ride_pat")
		Game.event("bond_act", "pat")
		return
	horse.act(["bow", "rear"][i])
	if i == 1:
		Audio.play_at("horse_whinny", horse.global_position + Vector3.UP * 2)
	Game.event("trick", ["bow", "rear"][i])


# ------------------------------------------------------------------ care
## Plays out one care action beside the horse and applies its effect. kind: pat, brush, hooves, water, feed:<item>, bow, lie
func care(kind: String) -> void:
	if busy or riding or horse == null:
		return
	busy = true
	var h := horse
	var d: Dictionary = h.data
	h.mode = Horse.Mode.STALL if h.mode == Horse.Mode.STALL else Horse.Mode.IDLE
	h.set_process(false)
	h.visual.drive(0, 1, 0, 0.1)
	var hb := h.global_basis.orthonormalized()
	var barrel: float = h.visual.info.markers.barrel
	var s: float = h.visual.info.scale
	var spot := h.global_position + hb.x * (barrel + 0.40) + hb.z * 0.12
	var face := h.rotation.y - PI / 2
	var item := kind.get_slice(":", 1) if ":" in kind else ""
	if item or kind == "pat":
		spot = h.global_position + hb.z * 1.75 * s + hb.x * 0.42
		face = h.rotation.y + PI
	elif kind == "hooves":
		spot = h.global_position + hb.x * 0.62 * s + hb.z * 0.62 * s
		face = h.rotation.y + PI
	elif kind in ["water", "bow", "lie"]:
		spot = h.global_position + hb.z * 2.0 * s + hb.x * 1.0
		face = h.rotation.y + PI * 1.15
	spot.y = global_position.y
	var from := global_transform
	var t := 0.0
	visual.drive_foot(1.6)
	while t < 0.45:
		t += get_process_delta_time()
		global_transform = from.interpolate_with(Transform3D(Basis(Vector3.UP, face), spot), smoothstep(0.0, 0.45, t))
		await get_tree().process_frame
	_face = face
	visual.drive_foot(0.0)
	h.visual.modifier.look_target = global_position + Vector3.UP * 1.4 if kind in ["pat", "brush"] else Vector3.INF
	var care_: Dictionary = d.care
	var bond := 0.0
	match kind.get_slice(":", 0):
		"pat":
			visual.act("pat")
			h.visual.act("nuzzle")
			Audio.play_at("horse_nicker", h.global_position + Vector3.UP * 1.5)
			await _wait(2.4)
			bond = 1.2
			Game.event("bond_act", "pat")
		"brush":
			var start: float = care_.clean
			for i in 4:
				visual.act("brush")
				Audio.play_at("brush", h.global_position + Vector3.UP)
				for k in 5:
					care_.clean = minf(100.0, care_.clean + (100.0 - start) / 20.0)
					h.refresh()
					await _wait(0.22)
			visual.stop_act()
			bond = 2.2
			Game.event("care", "brush")
		"hooves":
			h.visual.set_pose("hoof_up", 0.6)
			visual.act("pick_hoof")
			for i in 4:
				Audio.play_at("hoofpick", h.global_position + Vector3.UP * 0.5)
				await _wait(0.85)
				if i == 1:
					visual.act("pick_hoof")
			visual.stop_act()
			h.visual.set_pose("idle", 0.6)
			care_.hooves = 100.0
			bond = 1.8
			Game.event("care", "hooves")
		"water":
			var b := Kit.scene("bucket")
			get_parent().add_child(b)
			b.global_position = h.global_position + hb.z * 1.52 * s
			b.global_position.y = h.global_position.y
			Audio.play_at("water_pour", b.global_position)
			h.visual.set_pose("drink", 0.9)
			await _wait(4.2)
			h.visual.set_pose("idle", 0.9)
			await _wait(0.8)
			b.queue_free()
			care_.water = 100.0
			bond = 1.0
			Game.event("care", "water")
		"feed":
			var it: Dictionary = Items.ALL[item]
			Game.s.inv[item] = int(Game.s.inv.get(item, 0)) - 1
			if Game.s.inv[item] <= 0:
				Game.s.inv.erase(item)
			visual.act("feed")
			h.visual.act("nuzzle", 0.8)
			for i in 3:
				await _wait(0.8)
				Audio.play_at("eat_crunch" if item in ["apple", "carrot", "star_biscuit"] else "horse_chew", h.global_position + hb.z * 1.4 + Vector3.UP)
			care_.food = minf(100.0, care_.food + it.food)
			h.stamina = minf(100.0, h.stamina + it.get("energy", 0))
			bond = it.bond
			Game.event("care", "feed")
		"bow":
			visual.act("wave")
			h.visual.act("bow")
			await _wait(3.3)
			bond = 0.6
		"lie":
			visual.act("wave")
			h.visual.set_pose("lie_down", 0.4)
			await _wait(h.visual.player.get_animation("lie_down").length - 0.1)
			h.visual.set_pose("lying", 0.3)
			await _wait(7.0)
			h.visual.set_pose("get_up", 0.3)
			await _wait(h.visual.player.get_animation("get_up").length - 0.1)
			h.visual.set_pose("idle", 0.4)
			bond = 1.0
			care_.clean = maxf(0.0, care_.clean - 4.0)
	h.visual.modifier.look_target = Vector3.INF
	h.set_process(true)
	h.refresh()
	Game.add_bond(d, bond)
	Game.add_xp(3)
	busy = false


func _wait(t: float) -> Signal:
	return get_tree().create_timer(t).timeout


func _look_for_things() -> void:
	near = {}
	var a := ""
	var b := ""
	if not busy and not locked:
		near = Interact.nearest(global_position, riding)
		if near:
			a = Interact.label(near)
		if riding:
			b = "Dismount" if horse.speed < 1.2 else ""
		elif horse and horse.global_position.distance_to(global_position) < 3.4:
			b = "Care for " + horse.data.name
	if a + "|" + b != _prompt:
		_prompt = a + "|" + b
		prompt_changed.emit(a, b)
