class_name Interact
extends RefCounted
## Tiny registry of things the player can use. Entries: {at: Node3D|Vector3, r, text: String|Callable, fn: Callable, when: Callable?, mounted: bool?}

static var all: Array[Dictionary] = []


static func add(e: Dictionary) -> Dictionary:
	all.append(e)
	return e


static func remove(e: Dictionary) -> void:
	all.erase(e)


static func where(e: Dictionary) -> Vector3:
	return e.at if e.at is Vector3 else (e.at as Node3D).global_position


static func nearest(p: Vector3, mounted: bool) -> Dictionary:
	var best := {}
	var bd := 1e9
	for e in all:
		if e.at is Object and not is_instance_valid(e.at):
			continue
		if mounted and not e.get("mounted", false):
			continue
		var d := where(e).distance_to(p)
		var r: float = e.r + (1.4 if mounted else 0.0)
		if d < r and d - e.get("prio", 0.0) < bd and (not e.has("when") or e.when.call()):
			bd = d - e.get("prio", 0.0)
			best = e
	return best


static func label(e: Dictionary) -> String:
	return e.text.call() if e.text is Callable else e.text
