class_name Preview
extends SubViewportContainer
## Turntable for a horse or a person inside a menu. Drag to spin.

var vp := SubViewport.new()
var holder := Node3D.new()
var cam := Camera3D.new()
var spin := 0.6
var model: Node3D
var _drag := false
var _human := false


func _init(sz: Vector2, human := false) -> void:
	_human = human
	custom_minimum_size = sz
	stretch = true
	process_mode = Node.PROCESS_MODE_ALWAYS
	vp.own_world_3d = true
	vp.transparent_bg = true
	vp.msaa_3d = Viewport.MSAA_4X
	add_child(vp)
	vp.add_child(holder)
	var e := WorldEnvironment.new()
	e.environment = Environment.new()
	e.environment.background_mode = Environment.BG_COLOR
	e.environment.background_color = Color(0, 0, 0, 0)
	e.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.environment.ambient_light_color = Color("e6e2f0")
	e.environment.ambient_light_energy = 0.75
	e.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	e.environment.tonemap_exposure = 1.25
	vp.add_child(e)
	for q: Array in [[Vector3(-38, 40, 0), Color("fff0d8"), 2.0, true], [Vector3(-15, -130, 0), Color("a9c4f0"), 0.9, false]]:
		var l := DirectionalLight3D.new()
		l.rotation_degrees = q[0]
		l.light_color = q[1]
		l.light_energy = q[2]
		l.shadow_enabled = q[3]
		vp.add_child(l)
	cam.fov = 28.0
	vp.add_child(cam)
	if human:
		frame_body()
	else:
		cam.position = Vector3(0, 1.45, 7.0)
		cam.look_at_from_position(cam.position, Vector3(0, 1.08, 0))


func frame_body() -> void:
	cam.look_at_from_position(Vector3(0, 1.15, 4.0), Vector3(0, 0.89, 0))


func frame_face() -> void:
	cam.look_at_from_position(Vector3(0, 1.62, 1.35), Vector3(0, 1.57, 0))


func show_horse(d: Dictionary) -> void:
	if not is_node_ready(): # models build themselves on entering the tree
		await ready
	if model:
		model.queue_free()
	var v := HorseVisual.create(d.look)
	v.process_mode = Node.PROCESS_MODE_ALWAYS
	model = v
	holder.add_child(v)
	v.set_tack(Items.tack_look(d.get("tack", {})))
	if d.has("care"):
		v.set_condition(clampf(1.0 - d.care.clean / 70.0, 0.0, 0.9), 0.0, d.care.clean / 100.0)
	v.drive(0, 1, 0, 0.1)
	var s: float = v.info.scale
	cam.look_at_from_position(Vector3(0, 1.45 * s, 5.7 * s), Vector3(0, 1.10 * s, 0))


func show_human(l: Dictionary, helmet := false) -> void:
	if not is_node_ready():
		await ready
	if model is HumanVisual:
		(model as HumanVisual).apply_look(l)
		(model as HumanVisual).set_helmet(helmet)
		return
	var v := HumanVisual.create(l)
	v.process_mode = Node.PROCESS_MODE_ALWAYS
	model = v
	holder.add_child(v)
	v.set_helmet(helmet)
	v.drive_foot(0.0)


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT:
		_drag = e.pressed
	elif e is InputEventMouseMotion and _drag:
		spin += e.relative.x * 0.01


func _process(delta: float) -> void:
	if not _drag:
		spin += delta * (0.0 if _human else 0.12)
	holder.rotation.y = spin
	if model is HorseVisual:
		(model as HorseVisual).drive(0, 1, 0, delta)
