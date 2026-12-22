class_name Smoke
extends Node
## Scripted playtest that drives the real game, in the editor or in the exported build:
##   StarlightValley.exe -- --smoke=menu,ride,save --out=C:/some/folder
## Uses its own save file. Prints CHECK lines, saves a screenshot per step, quits with 1 on failure.

var out := ""
var fails := 0


static func arg(key: String, def := "") -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--%s=" % key):
			return a.get_slice("=", 1)
	return def


static func wanted() -> bool:
	return arg("smoke") != ""


func _ready() -> void:
	Game.FILE = "user://smoke_save.json"
	out = arg("out")
	await wait(1.5)
	for n in arg("smoke").split(","):
		print("RUN ", n)
		await call("t_" + n.get_slice(":", 0), n.get_slice(":", 1) if ":" in n else "")
	print("SMOKE DONE, failures: ", fails)
	get_tree().quit(1 if fails else 0)


func wait(t: float) -> Signal:
	return get_tree().create_timer(t).timeout


func check(what: String, ok: bool) -> void:
	print("CHECK ", "ok    " if ok else "FAIL  ", what)
	if not ok:
		fails += 1


func snap(n: String) -> void:
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	if out and DisplayServer.get_name() != "headless":
		get_viewport().get_texture().get_image().save_jpg(out.path_join(n + ".jpg"), 0.9)


func key(action: String, down := true) -> void:
	var e := InputEventAction.new()
	e.action = action
	e.pressed = down
	Input.parse_input_event(e)


func tap(action: String) -> void:
	key(action)
	await wait(0.08)
	key(action, false)


func put(x: float, z: float, yaw := 0.0) -> void:
	var p := Main.player
	var at := World.at(x, z, 0.1)
	p.rotation.y = deg_to_rad(yaw)
	p._face = p.rotation.y
	if p.riding:
		p.horse.global_position = at
		p.horse.rotation.y = p.rotation.y
		p.horse.speed = 0.0
	else:
		p.global_position = at
	await wait(0.1)
	p.cam.snap()
	await wait(0.7)


func ensure_game() -> void:
	if not Game.playing:
		Game.new_game({breed = "hanoverian", coat = "bay", face = "blaze", socks = [0.16, 0, 0.2, 0.2], seed = 0.3}, "Juniper")
		await Main.me.start_game()
		await wait(0.8)


func ensure_mounted() -> void:
	await ensure_game()
	var p := Main.player
	if not p.riding:
		p.mount(p.horse)
		await wait(4.0)
	check("mounted", p.riding)


# ------------------------------------------------------------------ scenarios
func t_menu(_a: String) -> void:
	await wait(1.0)
	await snap("menu")
	Main.ui.open("settings_only")
	await wait(0.6)
	await snap("menu_settings")
	Main.ui.open("credits")
	await wait(0.4)
	await snap("menu_credits")
	Main.ui.open("create")
	await wait(1.2)
	await snap("menu_create")


func t_walk(_a: String) -> void:
	await ensure_game()
	var p := Main.player
	await snap("walk_0")
	var a := p.global_position
	key("forward")
	await wait(1.6)
	await snap("walk_1")
	key("forward", false)
	await wait(0.4)
	check("walked %.1f m" % a.distance_to(p.global_position), a.distance_to(p.global_position) > 3.0)
	check("on the ground", absf(p.global_position.y - Terrain.height(p.global_position.x, p.global_position.z)) < 0.6)


func t_ride(_a: String) -> void:
	await ensure_game()
	await put(4, 150, 180)
	var p := Main.player
	p.horse.global_position = World.at(2.0, 149.0)
	await wait(0.3)
	p.mount(p.horse)
	for i in 4:
		await wait(0.55)
		await snap("mount_%d" % i)
	await wait(1.2)
	check("mounted", p.riding)
	if _a == "quick":
		return
	await put(-60, 300, 85)
	await snap("ride_idle")
	for g in 4:
		await tap("forward")
		await wait(2.4)
		await snap("ride_%d" % (g + 1))
		print("  gait ", p.horse.gait, " speed %.1f" % p.horse.speed)
	check("gallops", p.horse.speed > 8.0)
	var h := p.horse.global_position.y - Terrain.height(p.horse.global_position.x, p.horse.global_position.z)
	await tap("jump")
	await wait(0.3)
	await snap("ride_jump")
	check("jumps", p.horse.global_position.y - Terrain.height(p.horse.global_position.x, p.horse.global_position.z) > h + 0.3)
	key("left")
	await wait(1.4)
	await snap("ride_turn")
	key("left", false)
	key("back")
	await wait(3.0)
	key("back", false)
	await wait(0.6)
	check("stops, speed %.2f" % p.horse.speed, absf(p.horse.speed) < 0.6)
	p.dismount()
	await wait(3.2)
	await snap("dismounted")
	check("dismounted", not p.riding)


func t_pages(_a: String) -> void:
	await ensure_game()
	Game.s.points = 2
	Game.s.coins = 900
	Game.horse().points = 1
	Game.add_horse({breed = "friesian", coat = "black", face = "none", socks = [0, 0, 0, 0], seed = 0.2}, "Midnight")
	Main.me._spawn_horse(1)
	for pg: String in ["journal", "map", "horse", "stable", "inventory", "rider", "skills", "settings", "pause", "care", "shop", "horses"]:
		Main.ui.open(pg)
		await wait(0.9)
		await snap("page_" + pg)
		check("page " + pg, Main.ui.page == pg)
	Main.ui.close_all()
	await wait(0.4)
	check("menus closed", not Main.player.locked)


func t_care(_a: String) -> void:
	await ensure_game()
	var p := Main.player
	await put(6, 150, 180)
	p.horse.global_position = World.at(4.2, 149.0)
	p.horse.home = p.horse.global_position
	for k: String in ["pat", "brush", "hooves", "water", "feed:apple", "bow", "lie"]:
		p.care(k)
		await wait(2.2)
		await snap("care_" + k.get_slice(":", 0))
		while p.busy:
			await wait(0.2)
	check("care raised hooves and water", Game.horse().care.hooves > 95 and Game.horse().care.water > 95)


func t_npc(_a: String) -> void:
	await ensure_game()
	for n in get_tree().get_nodes_in_group("npc"):
		pass
	for id: String in NpcDB.ALL:
		var d: Dictionary = NpcDB.ALL[id]
		var y := deg_to_rad(float(d.at[2]))
		await put(d.at[0] + sin(y) * 2.2 + 0.5, d.at[1] + cos(y) * 2.2, d.at[2] + 180)
		check("%s in reach" % id, not Main.player.near.is_empty())
		if Main.player.near:
			Main.player.near.fn.call()
			await wait(0.9)
			await snap("npc_" + id)
			Main.ui.close_all()
			await wait(0.4)


func t_stable(_a: String) -> void:
	await ensure_game()
	Main.player.horse.global_position = World.at(20, 150)
	for q: Array in [["a", 0, 120, 180], ["b", 0, 104, 0], ["c", 1.5, 110, 90]]:
		await put(q[1], q[2], q[3])
		await snap("stable_" + q[0])


func t_tour(_a: String) -> void:
	await ensure_mounted()
	for l: Dictionary in World.data.locations:
		await put(l.x + 12, l.z + 12, 225)
		await snap("tour_" + l.id)


func t_light(_a: String) -> void:
	await ensure_mounted()
	Main.world.sky.running = false
	var sh: Array = World.data.shrines[0]
	for q: Array in [["dawn_estate", 5.9, 40, 175, -40], ["dawn_highland", 6.6, -40, -760, 200], ["noon_pool", 12.0, 0, 0, 0], ["gold_coast", 18.2, 700, 90, 60], ["sunset_meadow", 19.3, 40, 430, -70], ["night_estate", 22.0, 10, 160, 200], ["night_village", 23.0, 130, 20, 45], ["night_stable", 22.5, 0, 119, 180], ["shrine", 15.0, sh[0] + 5, sh[1] + 5, 225]]:
		if q[0] == "noon_pool":
			var l := World.location("mirror")
			for k: Dictionary in World.data.locations:
				if "Mirror" in k.name:
					l = k
			q[2] = l.x + 16
			q[3] = l.z + 16
			q[4] = 225
		Main.world.sky.hour = q[1]
		await put(q[2], q[3], q[4])
		await wait(1.0)
		await snap("light_" + q[0])


func t_act(id: String) -> void:
	await ensure_mounted()
	Game.s.level = 9
	await Main.me.start_activity(id)
	await wait(2.0)
	check("activity %s started" % id, Main.me.activity != null)
	await snap("act_%s_0" % id)
	var a := Main.me.activity
	if a == null:
		return
	var t := 0.0
	var k := 1
	Engine.time_scale = 2.4
	while Main.me.activity and t < 200.0:
		await get_tree().process_frame
		var d := get_process_delta_time()
		t += d
		_pilot(a, Main.player.horse)
		if t > k * 9.0 and k < 5:
			await snap("act_%s_%d" % [id, k])
			k += 1
	Engine.time_scale = 1.0
	check("activity %s finished in %d s" % [id, t], Main.me.activity == null)
	await wait(1.2)
	await snap("act_%s_end" % id)
	print("  medal ", Game.s.medals.get(id), " record ", Game.s.records.get(id))
	Main.player.auto = {}
	Main.ui.close_all()
	await wait(0.5)


var _lined := -1


## A plain but honest rider: uses the same steer, gait and jump inputs as the player.
func _pilot(a: Activity, h: Horse) -> void:
	if not a.running:
		Main.player.auto = {steer = 0.0, gait = 0}
		return
	var p := Vector2(h.global_position.x, h.global_position.z)
	var goal := Vector3.INF
	var g := 3
	var type: String = a.def.type
	if a._path.size() > 1:
		var ahead := {"dressage": 3, "xc": 1, "trail": 1}[type] as int
		var q := a._path[mini(a._best_i + ahead, a._path.size() - 1)]
		if type == "dressage":
			g = Dressage.TESTS[a.id][a.idx][1]
		elif type == "trail":
			g = 4 if h.stamina > 20.0 else 3
			q = Vector2(a._gates[a.idx].position.x, a._gates[a.idx].position.z) if p.distance_to(Vector2(a._gates[a.idx].position.x, a._gates[a.idx].position.z)) < 14.0 else a._path[mini(a._best_i + 2, a._path.size() - 1)]
		goal = Vector3(q.x, 0, q.y)
	if a.idx < a._fences.size():
		var f := a._fences[a.idx]
		var l := f.global_transform.affine_inverse() * h.global_position
		if type == "jump" and _lined != a.idx:
			var ap := f.global_position - f.global_basis.z * 11.0
			goal = ap
			if l.z > -13.0 and l.z < -7.0 and absf(l.x) < 2.5:
				_lined = a.idx
		if _lined == a.idx or (type == "xc" and l.z < 0.0 and l.z > -16.0 and absf(l.x) < 6.0):
			goal = f.global_position + f.global_basis.z * 5.0
			if l.z > -h.speed * 0.46 - 0.2 and l.z < 0.0:
				h.jump()
			if l.z > 0.5:
				_lined = -1
	if goal == Vector3.INF:
		goal = h.global_position + h.global_basis.z * 5.0
	h._steer_to(goal, g)
	if type == "dressage" and h.gait != 0:
		h.gait = g
	Main.player.auto = {steer = h.steer, gait = h.gait}


func t_save(_a: String) -> void:
	await ensure_game()
	Game.s.coins = 777
	Game.s.name = "Test Rider"
	var pos := Main.player.global_position
	check("save", Game.save())
	var n: int = Game.s.horses.size()
	Main.me.to_menu()
	await wait(0.6)
	Game.s = Game.fresh()
	check("load", Game.load_game())
	await Main.me.start_game()
	await wait(0.6)
	check("coins kept", Game.s.coins == 777)
	check("horses kept", Game.s.horses.size() == n and Main.me.owned.size() == n)
	check("position kept", pos.distance_to(Main.player.global_position) < 1.5)
	await snap("loaded")


func click(text: String) -> bool:
	for b: Button in Main.ui.root.find_children("*", "Button", true, false):
		if b.text == text and b.is_visible_in_tree() and not b.disabled:
			b.pressed.emit()
			return true
	return false


func t_life(_a: String) -> void:
	await ensure_game()
	var me := Main.me
	var p := Main.player
	Game.s.coins = 5000
	Game.s.level = 5
	Main.ui.open("shop")
	await wait(0.3)
	check("switch to tack tab", click("Tack"))
	await wait(0.5)
	await snap("life_tack")
	check("buy tack", click("Buy"))
	await wait(0.3)
	check("clothing tab", click("Clothing"))
	await wait(0.5)
	await snap("life_wear")
	check("buy clothes", click("Buy"))
	check("coins spent, %d left" % Game.s.coins, Game.s.coins < 5000)
	Main.ui.close_all()
	Main.ui.open("horses")
	await wait(0.6)
	check("choose a horse", click("Take home"))
	await wait(0.4)
	await snap("life_confirm")
	check("confirm", click("Yes") or click("Confirm"))
	await wait(0.6)
	await snap("life_naming")
	check("name it", click("That's the one"))
	await wait(0.5)
	check("two horses", Game.s.horses.size() == 2 and me.owned.size() == 2)
	var first := p.horse
	me.switch_horse(1)
	await wait(0.5)
	check("switched", p.horse != first and first.mode == Horse.Mode.STALL)
	await snap("life_switched")
	# befriend
	var w: Dictionary = me.wild["wild_arabian"]
	for i in 3:
		await wait(0.3)
		p.global_position = (w.node as Horse).global_position + Vector3(1.5, 0.3, 1.5)
		me._befriend("wild_arabian")
		await wait(1.6)
		if i == 0:
			await snap("life_befriend")
		await wait(2.0)
	await wait(0.6)
	click("That's the one")
	await wait(0.4)
	check("three horses", Game.s.horses.size() == 3)
	# travel and whistle
	var l := World.location("estate")
	await me.travel(World.at(l.x + 10, l.z + 45))
	check("travelled", p.global_position.distance_to(World.at(l.x + 10, l.z + 45)) < 4.0)
	p.horse.global_position = World.at(l.x + 50, l.z + 70)
	p.whistle()
	await wait(9.0)
	check("horse came when called, %.1f m" % p.horse.global_position.distance_to(p.global_position), p.horse.global_position.distance_to(p.global_position) < 6.0)
	await snap("life_called")
	var sh: Array = World.data.shrines[2]
	await put(sh[0] + 1.6, sh[1] + 1.6, 225)
	await tap("interact")
	check("shrine found", Game.s.shrines.size() == 1)
	Game.horse().points = 1
	Main.ui.open("horse")
	await wait(0.6)
	click("+")
	check("training point spent", Game.horse().points == 0 and Game.horse().trained.speed > 0.0)
	await wait(0.5)
	await snap("life_horse")
	Main.ui.close_all()


func t_whistle(_a: String) -> void:
	await ensure_game()
	Main.player.global_position = World.at(10, 208, 0.1)
	Main.player.horse.global_position = World.at(60, 215)
	Main.player.whistle()
	await wait(12.0)
	var d := Main.player.horse.global_position.distance_to(Main.player.global_position)
	check("horse comes past the arena rails, %.1f m" % d, d < 6.0)


func t_quests(_a: String) -> void:
	await ensure_game()
	var guard := 0
	while not Game.s.quests.is_empty() and guard < 300:
		guard += 1
		for q: String in Game.s.quests.keys():
			var st := Game.quest_step(q)
			if st.t == "medal":
				Game.s.medals[st.id] = "gold"
			Game.event(st.t, st.id, st.get("n", 1))
			break
		await get_tree().process_frame
	var left := QuestDB.ALL.keys().filter(func(q: String) -> bool: return not q in Game.s.done)
	check("all quests can be finished, left: %s" % [left], left.is_empty())
	await snap("quests_done")


func t_perf(_a: String) -> void:
	await ensure_mounted()
	Engine.max_fps = 0
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	for q: Array in [["estate", 6, 160, 180], ["village", 150, 380, 45], ["forest", -520, 260, 270], ["coast", 760, 60, 90], ["highland", -60, -700, 0], ["meadow", 40, 520, 0]]:
		await put(q[1], q[2], q[3])
		var n := 0
		var worst := 0.0
		var t0 := Time.get_ticks_usec()
		var last := t0
		while Time.get_ticks_usec() - t0 < 2000000:
			await get_tree().process_frame
			var now := Time.get_ticks_usec()
			worst = maxf(worst, (now - last) / 1000.0)
			last = now
			n += 1
		print("PERF %s  %.1f ms avg  %.1f ms worst  draws %d" % [q[0], 2000.0 / n, worst, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
