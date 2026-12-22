class_name Main
extends Node3D
## Boot, menu backdrop, spawning, and the slow ticking life of the valley.

static var player: Player
static var ui: UI
static var world: World
static var arena: Arena
static var me: Main

const WILD := {"wild_icelandic": [214.0, -742.0, {breed = "icelandic", coat = "blue_roan", face = "star", socks = [0, 0, 0.16, 0], seed = 0.31}, "Bram's Grey"], "wild_arabian": [705.0, 236.0, {breed = "arabian", coat = "white_grey", face = "none", socks = [0, 0, 0, 0], seed = 0.7}, "Tideborn"]}
var owned := {} # horse id -> Horse node
var boarders := {} # stall slot -> Horse
var activity: Activity
var menu_cam := Camera3D.new()
var menu_set: Array[Node] = []
var wild := {}
var _tick := 0.0
var _region := ""
var _menu_t := 0.0
var _trust := {}


func _ready() -> void:
	me = self
	Controls.setup()
	Game.s = Game.fresh()
	ui = UI.new()
	add_child(ui)
	ui.loading("Opening the gates", 0.0)
	await get_tree().process_frame
	await get_tree().process_frame
	world = World.new()
	world.progress.connect(ui.loading)
	add_child(world)
	add_child(menu_cam)
	menu_cam.far = 7000.0
	menu_cam.make_current()
	menu_cam.position = World.at(-19, 172, 2) if Terrain.heights else Vector3(-19, 22, 172)
	await world.build()
	arena = Arena.new()
	add_child(arena)
	_life()
	Settings.apply()
	to_menu()
	ui.loading("", 1.0)
	if Smoke.wanted():
		add_child(Smoke.new())


# ------------------------------------------------------------------ menu
func to_menu() -> void:
	Game.playing = false
	if player:
		_despawn()
	menu_cam.make_current()
	world.sky.hour = 17.35
	world.sky.running = false
	world.plants.focus = menu_cam
	_menu_scene()
	Audio.music("theme_main")
	Audio.ambience({meadow_day = 0.7})
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	ui.show_menu()


func _menu_scene() -> void:
	var h := Horse.create({look = {breed = "andalusian", coat = "grey", face = "none", socks = [0.2, 0, 0.2, 0.2], seed = 0.42}, name = "", tack = {saddle = "saddle_chestnut", bridle = "bridle_chestnut", pad = "pad_star"}})
	h.position = World.at(-26, 176.6)
	h.rotation.y = deg_to_rad(118)
	h.mode = Horse.Mode.STALL
	add_child(h)
	h.set_process(false)
	h.visual.set_tack(Items.tack_look(h.data.tack))
	var r := HumanVisual.create({top = "Jacket", top_color = "27344d", bottom_color = "e6decd", gloves = "8a5f3c", hair_color = "4a2c1a"})
	add_child(r)
	r.set_helmet(true)
	r.drive_ride(h.visual, 1, 0)
	menu_set = [h, r]
	var l := SaddleLink.new(h.visual, r)
	r.ik.active = true
	add_child(l)
	menu_set.append(l)
	_menu_t = 0.0


func _menu_tick(delta: float) -> void:
	_menu_t += delta
	var a := deg_to_rad(28.0 + sin(_menu_t * 0.05) * 11.0)
	var c := World.at(-26, 176.6, 1.45)
	menu_cam.fov = 38.0
	menu_cam.position = c + Vector3(sin(a) * 6.4, 0.25 + sin(_menu_t * 0.09) * 0.12, cos(a) * 6.4)
	menu_cam.look_at(c + Vector3(-1.75 * cos(a), 0.12, 1.75 * sin(a)))
	if menu_set:
		(menu_set[0] as Horse).visual.drive(0, 1, 0, delta)
		(menu_set[1] as HumanVisual).drive_ride((menu_set[0] as Horse).visual, 1, 0)
		if fmod(_menu_t, 9.0) < delta:
			(menu_set[0] as Horse).visual.set_pose(["look", "idle"].pick_random())


# ------------------------------------------------------------------ life
func _life() -> void:
	for id: String in NpcDB.ALL:
		var n := Npc.new()
		n.id = id
		add_child(n)
	for i in World.data.shrines.size():
		var s := Shrine.new()
		s.index = i
		add_child(s)
	var rng := RandomNumberGenerator.new()
	rng.seed = 21
	for q: Array in [["clydesdale", -124, 205, 17], ["welsh_pony", -130, 190, 17], ["quarter_horse", -118, 222, 14], ["friesian", -138, 112, 20], ["appaloosa", -132, 128, 14]]:
		var h := Horse.create({look = HorseDB.random_look(q[0], rng), name = "", halter = true})
		h.position = World.at(q[1], q[2])
		h.home = h.position
		h.roam = q[3]
		h.rotation.y = rng.randf() * TAU
		add_child(h)
	# riders out on the tracks
	_rider("thoroughbred", "bay", _road_loop(["drive"]), 2, {top = "Jacket", top_color = "5c2028", hair = "Hair_bun", hair_color = "1c1310", skin = "8a5a3e"}, false)
	_rider("hanoverian", "chestnut", _road_loop(["forest"]), 3, {top = "Jumper", top_color = "5e4666", hair = "Hair_ponytail", hair_color = "a8763c"}, false)
	_rider("icelandic", "flaxen", _road_loop(["coast"]), 2, {top = "Polo", top_color = "7a9aa6", hair = "Hair_braid", hair_color = "7a3018", freckles = 1.0}, false)
	var oval := PackedVector2Array()
	for i in 28:
		var a := TAU * i / 28.0
		oval.append(Vector2(58 + cos(a) * 9.0, 120 + sin(a) * 23.0))
	_rider("andalusian", "white_grey", oval, 3, {top = "Jacket", top_color = "191a1e", bottom_color = "eeeae2", hair = "Hair_bun", hair_color = "3a2416"}, true)
	# places to drink
	for o: Array in World.data.objects:
		if o[0] == "trough_water":
			var p := World.at(o[1], o[2])
			Interact.add({at = p, r = 3.2, mounted = true, text = "Let your horse drink", when = func() -> bool: return player != null and player.riding and Game.horse().care.water < 98.0, fn = _drink})


func _drink() -> void:
	player.busy = true
	player.horse.gait = 0
	player.horse.speed = 0.0
	player.horse.mode = Horse.Mode.STALL
	player.horse._think = 9.0
	player.horse.visual.set_pose("drink", 0.8)
	Audio.play_at("water_pour", player.global_position)
	await get_tree().create_timer(4.0).timeout
	player.horse.visual.set_pose("idle", 0.8)
	await get_tree().create_timer(0.8).timeout
	Game.horse().care.water = 100.0
	player.horse.mode = Horse.Mode.RIDDEN
	player.busy = false
	Game.event("care", "water")


func _road_loop(names: Array) -> PackedVector2Array:
	var o := PackedVector2Array()
	for n: String in names:
		for p: Array in World.data.roads[n]:
			o.append(Vector2(p[0], p[1]))
	return o


func _rider(breed: String, coat: String, path: PackedVector2Array, gait: int, look: Dictionary, loop: bool) -> void:
	var h := Horse.create({look = {breed = breed, coat = coat, face = "star", socks = [0.16, 0, 0.2, 0], seed = randf()}, name = "", tack = {saddle = "saddle_black", bridle = "bridle_black", pad = ["pad_cream", "pad_sage", "pad_rose", "pad_ink"].pick_random()}})
	h.path = path
	h.path_i = path.size() / 2
	h.path_loop = loop
	h.path_gait = gait
	h.mode = Horse.Mode.PATH
	h.position = World.at(path[h.path_i].x, path[h.path_i].y)
	add_child(h)
	var r := HumanVisual.create(look)
	add_child(r)
	r.set_helmet(true)
	r.ik.active = true
	h.link = SaddleLink.new(h.visual, r)
	add_child(h.link)


# ------------------------------------------------------------------ spawn
func start_game() -> void:
	await ui.fade(true)
	for n in menu_set:
		n.queue_free()
	menu_set.clear()
	ui.close_all()
	var p := Vector3(Game.s.pos[0], 0, Game.s.pos[2])
	world.sky.hour = Game.s.hour
	world.sky.running = true
	player = Player.new()
	player.position = Vector3(p.x, maxf(Game.s.pos[1], Terrain.height(p.x, p.z)) + 0.05, p.z)
	player.rotation.y = deg_to_rad(Game.s.yaw)
	player._face = player.rotation.y
	add_child(player)
	world.plants.focus = player
	for i in Game.s.horses.size():
		_spawn_horse(i)
	_spawn_boarders()
	_spawn_wild()
	Game.happened.connect(_on_event)
	Game.playing = true
	ui.start_hud()
	player.cam.snap()
	_region = ""
	await get_tree().create_timer(0.4).timeout
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	await ui.fade(false)


func _despawn() -> void:
	if activity:
		activity.cancel()
	if Game.happened.is_connected(_on_event):
		Game.happened.disconnect(_on_event)
	for h: Horse in owned.values():
		if h.link:
			h.link.queue_free()
		h.queue_free()
	owned.clear()
	for h: Dictionary in wild.values():
		Interact.remove(h.e)
		(h.node as Horse).queue_free()
	wild.clear()
	for e in Interact.all.duplicate():
		if e.has("stall"):
			Interact.remove(e)
	player.queue_free()
	player = null


func _spawn_horse(i: int) -> Horse:
	var d: Dictionary = Game.s.horses[i]
	var h := Horse.create(d, true)
	owned[d.id] = h
	add_child(h)
	if i == Game.s.active:
		var f := Basis(Vector3.UP, player.rotation.y)
		var q := player.global_position + f * Vector3(-2.4, 0, 1.6)
		h.global_position = Vector3(q.x, maxf(Terrain.height(q.x, q.z), player.global_position.y - 0.4), q.z)
		h.rotation.y = player.rotation.y + 0.5
		h.home = h.global_position
		player.horse = h
	else:
		_to_stall(h)
	Interact.add({at = h, r = 2.9, stall = true, prio = 0.0, text = func() -> String: return ("Mount " if h == player.horse else "Take out ") + str(d.name),
		when = func() -> bool: return not player.riding and activity == null, fn = func() -> void:
			if h == player.horse:
				player.mount(h)
			else:
				switch_horse(Game.s.horses.find(d))})
	return h


func _to_stall(h: Horse, slot := -1) -> void:
	if slot < 0:
		slot = int(h.data.stall) % 8
	var t: Transform3D = world.stalls[slot]
	h.global_position = t.origin
	h.rotation.y = t.basis.get_euler().y
	h.speed = 0.0
	h.gait = 0
	h.mode = Horse.Mode.STALL
	h.visual.set_pose("idle")
	h.refresh()
	if boarders.has(slot):
		boarders[slot].queue_free()
		boarders.erase(slot)


## Other people's horses keep the empty boxes lively until the player needs them.
func _spawn_boarders() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var used: Array = Game.s.horses.map(func(d: Dictionary) -> int: return int(d.stall))
	for q: Array in [[7, "thoroughbred"], [6, "andalusian"], [5, "quarter_horse"], [3, "appaloosa"], [2, "welsh_pony"]]:
		if q[0] in used or boarders.has(q[0]):
			continue
		var h := Horse.create({look = HorseDB.random_look(q[1], rng), name = "", halter = true})
		add_child(h)
		_to_stall(h, q[0])
		boarders[q[0]] = h


func switch_horse(i: int) -> void:
	if i == Game.s.active or player.riding or activity:
		if player.riding:
			Game.toast.emit("Dismount before switching horses", "horse")
		return
	var old := player.horse
	Game.s.active = i
	var h: Horse = owned[Game.s.horses[i].id]
	_to_stall(old)
	player.horse = h
	h.mode = Horse.Mode.IDLE
	h.visual.set_pose("idle")
	var f := Basis(Vector3.UP, player.cam.yaw + PI)
	var q := player.global_position + f * Vector3(1.8, 0, 2.6)
	if h.global_position.distance_to(player.global_position) < 6.0:
		q = World.at(2.0, 131.0)
		player.global_position = World.at(4.5, 132.0, 0.1)
	h.global_position = Vector3(q.x, maxf(Terrain.height(q.x, q.z), player.global_position.y - 0.3), q.z)
	h.rotation.y = player.rotation.y
	h.home = h.global_position
	h.roam = 0.0
	h.refresh()
	Audio.play_at("horse_nicker", h.global_position)
	Game.horse_changed.emit()
	Game.toast.emit("You are now riding %s" % h.data.name, "horse")


func add_owned(look: Dictionary, name_: String) -> void:
	Game.add_horse(look, name_)
	_spawn_horse(Game.s.horses.size() - 1)
	Game.save()


func travel(p: Vector3) -> void:
	if activity:
		return
	await ui.fade(true)
	var yaw := player.rotation.y
	if player.riding:
		player.horse.global_position = p
		player.horse.speed = 0.0
		player.horse.gait = 0
	else:
		player.global_position = p + Vector3.UP * 0.1
		player.velocity = Vector3.ZERO
		var q := p + Basis(Vector3.UP, yaw) * Vector3(-2.6, 0, 0.8)
		if player.horse.mode != Horse.Mode.STALL:
			player.horse.global_position = World.at(q.x, q.z)
			player.horse.mode = Horse.Mode.IDLE
			player.horse.home = player.horse.global_position
	await get_tree().process_frame
	await get_tree().process_frame
	player._last = player.global_position
	player.cam.snap()
	await get_tree().create_timer(0.35).timeout
	await ui.fade(false)


# ------------------------------------------------------------------ wild horses
func _spawn_wild() -> void:
	for id: String in WILD:
		if Game.s.done.has(id):
			continue
		var w: Array = WILD[id]
		var h := Horse.create({look = w[2], name = w[3]})
		h.position = World.at(w[0], w[1])
		h.home = h.position
		h.roam = 12.0
		add_child(h)
		_trust[id] = 0
		var e := {at = h, r = 3.6, stall = true, text = func() -> String: return "Offer a treat (%d of 3)" % (_trust[id] + 1), when = func() -> bool: return not player.riding and (id != "wild_icelandic" or Game.s.quests.has("wild_grey")), fn = func() -> void: _befriend(id)}
		wild[id] = {node = h, e = e}
		Interact.add(e)


func _befriend(id: String) -> void:
	var treat := ""
	for t: String in ["carrot", "apple", "star_biscuit"]:
		if Game.s.inv.get(t, 0) > 0:
			treat = t
			break
	if treat == "":
		Game.toast.emit("You need an apple, a carrot or a star biscuit", "error")
		return
	var h: Horse = wild[id].node
	Game.s.inv[treat] = int(Game.s.inv[treat]) - 1
	if Game.s.inv[treat] <= 0:
		Game.s.inv.erase(treat)
	player.busy = true
	player.visual.act("feed")
	h._goal = Vector3.INF
	h._think = 9.0
	h.visual.set_pose("idle", 0.3)
	h.visual.modifier.look_target = player.global_position + Vector3.UP * 1.3
	await get_tree().create_timer(1.2).timeout
	h.visual.act("nuzzle")
	Audio.play_at("eat_crunch", h.global_position + Vector3.UP * 1.4)
	await get_tree().create_timer(1.8).timeout
	player.busy = false
	h.visual.modifier.look_target = Vector3.INF
	_trust[id] += 1
	if _trust[id] < 3:
		Audio.play_at("horse_snort", h.global_position + Vector3.UP)
		var a := randf() * TAU
		h._goal = h.global_position + Vector3(cos(a), 0, sin(a)) * 8.0
		h._think = 3.0
		Game.toast.emit("It steps away, watching you. Follow slowly.", "horse")
		return
	Interact.remove(wild[id].e)
	var look: Dictionary = h.data.look
	var nm: String = h.data.name
	h.queue_free()
	wild.erase(id)
	Game.s.done.append(id)
	Audio.play("bond_up")
	Game.event("befriend", id)
	add_owned(look, nm)
	ui.name_horse(Game.s.horses[-1], "A new friend! %s will be waiting in your stable. What will you call them?" % HorseDB.BREEDS[look.breed].name)


# ------------------------------------------------------------------ activities
func start_activity(id: String) -> void:
	if activity:
		return
	if not player.riding:
		Game.toast.emit("Mount your horse first", "horse")
		return
	if Game.s.level < ActivityDB.ALL[id].get("level", 1):
		Game.toast.emit("Needs rider level %d" % ActivityDB.ALL[id].level, "error")
		return
	activity = Activity.create(id)
	add_child(activity)
	activity.finished.connect(func(r: Dictionary) -> void:
		var a := activity
		activity = null
		_region = ""
		if r and ui:
			ui.results(r)
			Game.save()
		get_tree().create_timer(0.1).timeout.connect(a.queue_free))


func _on_event(type: String, _id: String, _n: float) -> void:
	if type == "before_save" and player:
		var p := player.global_position
		Game.s.pos = [p.x, p.y, p.z]
		Game.s.yaw = rad_to_deg(player.rotation.y)
		Game.s.hour = world.sky.hour


func _process(delta: float) -> void:
	if not Game.playing or player == null:
		if world and world.plants and menu_set:
			_menu_tick(delta)
		return
	_tick += delta
	if _tick < 0.5:
		return
	var hours := _tick * 24.0 / (SkyCycle.DAY_MINUTES * 60.0)
	_tick = 0.0
	for h: Dictionary in Game.s.horses:
		h.care.food = maxf(0.0, h.care.food - 2.2 * hours)
		h.care.water = maxf(0.0, h.care.water - 3.0 * hours)
		h.care.clean = maxf(0.0, h.care.clean - 0.8 * hours)
	var p := player.global_position
	for l: Dictionary in World.data.locations:
		if Vector2(p.x - l.x, p.z - l.z).length() < l.r * 0.75:
			Game.discover(l)
	var night := world.sky.night
	var r := World.region(p)
	var indoors := absf(p.x) < 8.0 and absf(p.z - 112.0) < 13.0
	var river := clampf(1.0 - _river_dist(p) / 45.0, 0.0, 1.0)
	Audio.ambience({meadow_day = (1.0 - night) * (0.2 if indoors else 1.0) * (1.0 if r == "Starlight Valley" else 0.35), night_crickets = night * (0.3 if indoors else 1.0), forest = 1.0 - night * 0.6 if r == "Whisperwood" else 0.0,
		wind_highland = 1.0 if r == "Greyfell Highlands" else (0.35 if r == "Pearlwind Coast" else 0.0), ocean_waves = smoothstep(560.0, 740.0, p.x), stream = river * river, stable_interior = 1.0 if indoors else 0.0})
	RenderingServer.global_shader_parameter_set("wind_strength", {"Greyfell Highlands": 1.0, "Pearlwind Coast": 0.85, "Whisperwood": 0.4}.get(r, 0.55))
	if activity == null:
		Audio.music("evening" if night > 0.4 or world.sky.hour > 18.0 else {"Whisperwood": "forest_calm", "Greyfell Highlands": "coast_highland", "Pearlwind Coast": "coast_highland"}.get(r, "valley_day"))
	if r != _region:
		if activity:
			pass
		elif _region != "" or not Game.s.quests.has("welcome"):
			ui.hud.region(r)
		_region = r


func _river_dist(p: Vector3) -> float:
	var b := 1e9
	for r: Array in World.data.river:
		b = minf(b, Vector2(p.x - r[0], p.z - r[1]).length())
	return b


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST and Game.playing:
		Game.save()
