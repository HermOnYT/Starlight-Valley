class_name Arena
extends Node3D
## Owns the jumps in the main arena and the fixed cross-country fences, so both can be practised at any time.

var course := ""
var fences: Array[Fence] = []
var xc: Array[Fence] = []


func _ready() -> void:
	set_course("jump_1")
	for j: Array in World.data.xc_jumps:
		var f := Fence.create(j[0], 0.9, true)
		f.position = World.at(j[1], j[2])
		f.rotation.y = deg_to_rad(j[3])
		add_child(f)
		xc.append(f)


func set_course(id: String) -> void:
	for f in fences:
		f.queue_free()
	fences.clear()
	course = id
	var a: Dictionary = ActivityDB.ALL[id]
	for q: Array in a.fences:
		var f := Fence.create(q[3], a.height)
		f.position = World.at(q[0], q[1])
		f.rotation.y = deg_to_rad(q[2])
		add_child(f)
		fences.append(f)
