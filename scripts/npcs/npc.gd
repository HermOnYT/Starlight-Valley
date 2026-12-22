class_name Npc
extends Node3D
## A villager who stands somewhere, turns to greet the player, and talks.

var id := ""
var def := {}
var visual: HumanVisual
var _yaw := 0.0
var _line := 0
var _fidget := 4.0


func _ready() -> void:
	def = NpcDB.ALL[id]
	visual = HumanVisual.create(def.look)
	add_child(visual)
	position = World.at(def.at[0], def.at[1])
	_yaw = deg_to_rad(def.at[2])
	rotation.y = _yaw
	var b := StaticBody3D.new()
	b.collision_layer = 2
	var cs := CollisionShape3D.new()
	var c := CapsuleShape3D.new()
	c.radius = 0.28
	c.height = 1.7
	cs.shape = c
	cs.position.y = 0.85
	b.add_child(cs)
	add_child(b)
	Interact.add({at = self, r = 3.0, text = "Talk to " + def.name.get_slice(" ", 0), fn = talk, mounted = true, prio = 0.6})


func quest_mark() -> String:
	for q: String in Game.s.get("quests", {}):
		var st := Game.quest_step(q)
		if st.t == "talk" and st.id == id:
			return q
	return ""


func _process(delta: float) -> void:
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var far := cam.global_position.distance_squared_to(global_position) > 90.0 * 90.0
	visual.visible = not far
	visual.tree.active = not far
	if far:
		return
	var want := _yaw
	if Main.player and Main.player.global_position.distance_to(global_position) < 4.5:
		var d := Main.player.global_position - global_position
		want = atan2(d.x, d.z) + (0.4 if Main.player.cam.partner == self else 0.0) # half towards the camera
	rotation.y = lerp_angle(rotation.y, want, 1.0 - exp(-3.0 * delta))
	visual.drive_foot(0.0)
	_fidget -= delta
	if _fidget < 0.0:
		_fidget = randf_range(5.0, 12.0)
		if def.idle == "talk":
			visual.act("talk")


func talk() -> void:
	visual.act("talk")
	var lines: Array = []
	var q := quest_mark()
	if q:
		var ql: Array = def.q.get(q, [])
		# a giver with several visits in one quest speaks a different part each time
		var visits := 0
		var at := 0
		for i in QuestDB.ALL[q].steps.size():
			var st: Dictionary = QuestDB.ALL[q].steps[i]
			if st.t == "talk" and st.id == id:
				if i < int(Game.s.quests[q].step):
					at += 1
				visits += 1
		lines = ql if visits < 2 else [ql[mini(at, ql.size() - 1)]]
	else:
		for k: String in Game.s.quests:
			if def.q.has(k) and QuestDB.ALL[k].giver == id:
				lines = [def.q[k][-1]]
	if lines.is_empty():
		lines = [def.greet[_line % def.greet.size()]]
	_line += 1
	Main.ui.talk(self, lines)
	Main.player.cam.partner = self
	Game.event("talk", id)
