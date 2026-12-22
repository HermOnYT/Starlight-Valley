class_name CameraRig
extends Node3D
## Third-person camera: free orbit, drifts back behind a moving horse, widens with speed, never enters walls or hills.

var target: Node3D
var horse: Horse
var yaw := PI
var pitch := -0.22
var zoom := 1.0
var enabled := true
var partner: Node3D ## who the player is talking to
var cam := Camera3D.new()
var _idle := 9.0
var _dist := 5.0
var _focus := Vector3.ZERO
var _shake := 0.0
var _speed := 0.0


func _ready() -> void:
	top_level = true
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	cam.far = 7000.0
	cam.near = 0.12
	cam.fov = 60.0
	add_child(cam)
	cam.make_current()


func _unhandled_input(e: InputEvent) -> void:
	if not enabled or Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		return
	if e is InputEventMouseMotion:
		var k: float = 0.0026 * Settings.v.sensitivity
		yaw -= e.relative.x * k
		pitch = clampf(pitch + e.relative.y * k * (1.0 if Settings.v.invert_y else -1.0), -1.15, 0.45)
		_idle = 0.0
	elif e is InputEventMouseButton and e.pressed:
		if e.button_index == MOUSE_BUTTON_WHEEL_UP:
			zoom = maxf(0.45, zoom * 0.9)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			zoom = minf(2.0, zoom * 1.1)


## Over-the-shoulder view that leaves room for the dialogue panel.
func _conversation(delta: float) -> void:
	var face := partner.global_position + Vector3.UP * 1.50
	var d := target.global_position - partner.global_position
	d.y = 0.0
	var out := d.normalized().rotated(Vector3.UP, 0.55)
	var want := face + out * 2.15 + Vector3.UP * 0.06
	var k := 1.0 - exp(-7.0 * delta)
	cam.global_position = cam.global_position.lerp(want, k)
	cam.look_at(cam.global_position + (-cam.global_basis.z).slerp((face + Vector3.DOWN * 0.24 - cam.global_position).normalized(), k))
	cam.fov = lerpf(cam.fov, 42.0, k)


func snap() -> void:
	_focus = _anchor()
	_dist = 5.0
	if target:
		yaw = target.global_rotation.y + PI


func _anchor() -> Vector3:
	if horse:
		return horse.get_global_transform_interpolated().origin + Vector3.UP * (1.45 * float(horse.visual.info.scale) + 0.45)
	return target.get_global_transform_interpolated().origin + Vector3.UP * 1.45


func _process(delta: float) -> void:
	if target == null or not enabled:
		return
	if partner:
		if Main.ui.page == "talk":
			_conversation(delta)
			return
		partner = null
		snap()
	_idle += delta
	var stick := Input.get_vector("look_left", "look_right", "look_up", "look_down")
	if stick.length() > 0.12:
		yaw -= stick.x * 2.6 * delta * Settings.v.sensitivity
		pitch = clampf(pitch - stick.y * 1.8 * delta * Settings.v.sensitivity * (-1.0 if Settings.v.invert_y else 1.0), -1.15, 0.45)
		_idle = 0.0
	var a := _anchor()
	var sp := absf(horse.speed) if horse else 0.0
	_speed = lerpf(_speed, sp, 1.0 - exp(-2.5 * delta))
	if horse and _idle > 1.1 and sp > 0.6:
		var behind := horse.get_global_transform_interpolated().basis.get_euler().y + PI
		var k := smoothstep(1.1, 2.6, _idle) * (1.2 + sp * 0.12)
		yaw = lerp_angle(yaw, behind + horse.yaw_rate * 0.12, 1.0 - exp(-k * delta))
		pitch = lerpf(pitch, -0.20 - horse._slope * 0.25, 1.0 - exp(-0.8 * delta))
	# vertical smoothing hides the stride, horizontal stays tight
	_focus.x = lerpf(_focus.x, a.x, 1.0 - exp(-22.0 * delta))
	_focus.z = lerpf(_focus.z, a.z, 1.0 - exp(-22.0 * delta))
	_focus.y = lerpf(_focus.y, a.y, 1.0 - exp(-7.0 * delta))
	if _focus.distance_squared_to(a) > 64.0:
		_focus = a
	var dir := Vector3(sin(yaw) * cos(pitch), -sin(pitch), cos(yaw) * cos(pitch))
	var side := Vector3(cos(yaw), 0, -sin(yaw)) * (0.35 if horse else 0.42) * zoom
	var want := (4.9 + _speed * 0.09 if horse else 3.0) * zoom * float(Settings.v.camera_distance)
	var q := PhysicsShapeQueryParameters3D.new()
	var sph := SphereShape3D.new()
	sph.radius = 0.22
	q.shape = sph
	q.collision_mask = 1
	q.transform.origin = _focus
	q.motion = side + dir * want
	var hit := get_world_3d().direct_space_state.cast_motion(q)
	var free := want * (hit[0] if hit else 1.0)
	_dist = free if free < _dist else lerpf(_dist, free, 1.0 - exp(-3.0 * delta))
	var pos := _focus + (side + dir * want) / want * _dist
	pos.y = maxf(pos.y, Terrain.height(pos.x, pos.z) + 0.35)
	var wl := Water.level_at(pos.x, pos.z)
	pos.y = maxf(pos.y, wl + 0.35)
	_shake = lerpf(_shake, smoothstep(8.0, 13.0, _speed), 1.0 - exp(-3.0 * delta))
	var t := Time.get_ticks_msec() * 0.001
	pos += Vector3(sin(t * 11.0), cos(t * 13.0), 0) * 0.008 * _shake
	cam.global_position = pos
	cam.look_at(_focus + side * 0.6 + Vector3.UP * 0.1)
	cam.fov = lerpf(cam.fov, 60.0 + smoothstep(5.0, 13.0, _speed) * 11.0, 1.0 - exp(-3.0 * delta))
