class_name Shrine
extends Node3D
## Hidden star shrine: chimes when the rider is near, lights up when found.

var index := 0
var _star: MeshInstance3D
var _chime := 0.0


func _ready() -> void:
	var n := Main.world.place("star_shrine", World.data.shrines[index][0], World.data.shrines[index][1], index * 47.0)
	position = n.position
	_star = MeshInstance3D.new()
	_star.mesh = Icon.star_mesh(0.42, Color("f4eeff"), Color("a58cf5"))
	_star.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_star.position.y = 2.5
	add_child(_star)
	Interact.add({at = self, r = 3.0, text = "Touch the shrine", mounted = true, when = func() -> bool: return not index in found(), fn = find})


static func found() -> Array:
	return Game.s.shrines.map(func(x: Variant) -> int: return int(x))


func find() -> void:
	Game.s.shrines.append(index)
	Audio.play("discover")
	Game.toast.emit("Star shrine %d of %d" % [Game.s.shrines.size(), World.data.shrines.size()], "star")
	Game.add_xp(40)
	Game.add_coins(25)
	Game.event("shrine", "any")


func _process(delta: float) -> void:
	if Main.player == null:
		return
	var d := Main.player.global_position.distance_to(global_position)
	if d > 90.0:
		return
	var got: bool = index in found()
	_star.position.y = 2.5 + sin(Time.get_ticks_msec() * 0.0016) * 0.1
	_star.rotation.y += delta * 0.8
	_star.scale = Vector3.ONE * (0.45 if got else 1.0)
	_chime -= delta
	if not got and d < 45.0 and _chime < 0.0:
		_chime = lerpf(1.6, 4.5, d / 45.0)
		Audio.play_at("coin", global_position, 6.0, 0.02)
