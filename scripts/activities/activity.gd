class_name Activity
extends Node3D
## Runs one competition from countdown to results. One subclass-free script: each type has its own begin/tick pair.

signal finished(result: Dictionary)

var id := ""
var def := {}
var running := false
var time := 0.0
var faults := 0
var idx := 0
var notes := [] # rows for the result sheet
var _fences: Array[Fence] = []
var _gates: Array[Node3D] = []
var _path := PackedVector2Array()
var _guide := MeshInstance3D.new()
var _arrow := MeshInstance3D.new()
var _best_i := 0
var _dev := 0.0
var _good := 0.0
var _n := 0.0
var _halt := 0.0
var _marks: Array[float] = []
var _length := 0.0
var _miss := 0.0
var _splash := false
var _ended := false


static func create(p_id: String) -> Activity:
	var a := Activity.new()
	a.id = p_id
	a.def = ActivityDB.ALL[p_id]
	return a


func _ready() -> void:
	add_child(_guide)
	_guide.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.vertex_color_use_as_albedo = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	_guide.material_override = m
	await _run()


func _run() -> void:
	var h := Main.player.horse
	Main.player.locked = true
	await Main.ui.fade(true)
	var sp := ActivityDB.start_point(id)
	var yaw := 0.0
	match def.type:
		"jump":
			Main.arena.set_course(id)
			_fences = Main.arena.fences
			yaw = deg_to_rad(def.start[2])
		"xc":
			_fences = Main.arena.xc
			yaw = deg_to_rad(def.start[2])
			for i in range(0, World.data.xc.size()):
				_path.append(Vector2(World.data.xc[i][0], World.data.xc[i][1]))
		"dressage":
			yaw = PI
			_next_movement()
		"trail":
			_path = ActivityDB.trail_points(id)
			var d := _path[2] - _path[0]
			yaw = atan2(d.x, d.y)
			_make_gates()
	for i in _fences.size():
		_fences[i].reset()
		_fences[i].show_number(i + 1, i == 0)
		_fences[i].crossed.connect(_on_fence)
	if _path.size() > 1 and def.type != "dressage":
		for i in _path.size() - 1:
			_length += _path[i].distance_to(_path[i + 1])
	h.global_position = sp
	h.rotation.y = yaw
	h.speed = 0.0
	h.gait = 0
	h.yaw_rate = 0.0
	h.stamina = 100.0
	h.exhausted = false
	h.air = false
	Main.player.global_position = sp
	Main.player._last = sp
	await get_tree().process_frame
	Main.player.cam.snap()
	_draw_guide()
	await Main.ui.fade(false)
	Main.ui.hud.activity(def.name, "", "")
	Audio.music("competition")
	for i in 3:
		Audio.play("countdown_tick")
		Main.ui.hud.banner(str(3 - i), 0.85)
		await get_tree().create_timer(0.9).timeout
		if _ended:
			return
	Audio.play("countdown_go")
	Main.ui.hud.banner("Ride!", 0.9)
	Main.player.locked = false
	running = true


func _process(delta: float) -> void:
	if not running:
		return
	time += delta
	var h := Main.player.horse
	if not Main.player.riding:
		cancel()
		return
	var p := Vector2(h.global_position.x, h.global_position.z)
	match def.type:
		"jump": Main.ui.hud.activity(def.name, _clock(time), "Fence %d of %d   Faults %d" % [mini(idx + 1, _fences.size()), _fences.size(), faults])
		"xc": _tick_xc(p)
		"dressage": _tick_dressage(p, delta)
		"trail": _tick_trail(p)
	if def.type != "dressage" and Engine.get_process_frames() % 6 == 0:
		_draw_guide()


func _clock(t: float) -> String:
	return "%d:%04.1f" % [int(t) / 60, fmod(t, 60.0)]


# ------------------------------------------------------------------ fences
func _on_fence(f: Fence, clear: bool, forward: bool) -> void:
	if not running or idx >= _fences.size() or f != _fences[idx]:
		return
	if not forward:
		return
	if not clear:
		faults += 4
		Main.ui.hud.banner("Pole down  +4", 1.0)
	else:
		Audio.play("ui_open", 3.0, 1.0 + idx * 0.04)
	f.show_number(idx + 1, false)
	f._marker.visible = false
	idx += 1
	if idx < _fences.size():
		_fences[idx].show_number(idx + 1, true)
	elif def.type == "jump":
		await get_tree().create_timer(0.9).timeout
		_end_jump()


func _end_jump() -> void:
	var over := maxf(0.0, time - float(def.par))
	var tf := ceili(over / 4.0)
	var total := faults + tf
	notes = [["Jumping faults", str(faults)], ["Time", _clock(time)], ["Time allowed", _clock(def.par)], ["Time faults", str(tf)]]
	_finish("%d faults" % total if total else "Clear round", "gold" if total == 0 else ("silver" if total <= 4 else ("bronze" if total <= 12 else "")), -total * 100.0 - time, "%d faults in %s" % [total, _clock(time)])


func _tick_xc(p: Vector2) -> void:
	var opt := _length / 6.3
	_advance_path(p, 16)
	if Main.player.horse.wading > 0.2 and not _splash and _best_i > _path.size() * 0.35:
		_splash = true
		Audio.play("splash_big")
	# a fence ridden past without jumping counts as a run-out
	if idx < _fences.size():
		var fz := Vector2(_fences[idx].global_position.x, _fences[idx].global_position.z)
		var bi := _path_index(fz)
		if _best_i > bi + 2 and p.distance_to(fz) > 9.0:
			faults += 20
			Main.ui.hud.banner("Fence missed  +20", 1.4)
			_fences[idx]._marker.visible = false
			idx += 1
			if idx < _fences.size():
				_fences[idx].show_number(idx + 1, true)
	Main.ui.hud.activity(def.name, _clock(time), "Fence %d of %d   Penalties %d   Optimum %s" % [mini(idx + 1, _fences.size()), _fences.size(), faults, _clock(opt)])
	if _best_i >= _path.size() - 4 and idx >= _fences.size():
		var tp := ceili(maxf(0.0, time - opt) * 0.4)
		if not _splash:
			faults += 20
		var total := faults + tp
		notes = [["Fences", "%d penalties" % faults], ["Water", "Through" if _splash else "Missed  +20"], ["Time", _clock(time)], ["Optimum time", _clock(opt)], ["Time penalties", str(tp)]]
		_finish("%d penalties" % total if total else "Clear inside the time", "gold" if total <= 4 else ("silver" if total <= 20 else ("bronze" if total <= 50 else "")), -total * 100.0 - time, "%d penalties in %s" % [total, _clock(time)])


func _path_index(p: Vector2) -> int:
	var b := 0
	for i in _path.size():
		if _path[i].distance_squared_to(p) < _path[b].distance_squared_to(p):
			b = i
	return b


func _advance_path(p: Vector2, window: int) -> float:
	var bd := 1e9
	var b := _best_i
	for i in range(_best_i, mini(_best_i + window, _path.size())):
		var d := _path[i].distance_to(p)
		if d < bd:
			bd = d
			b = i
	if bd < 14.0:
		_best_i = b
	return bd


# ------------------------------------------------------------------ trails
func _make_gates() -> void:
	var gap := maxi(4, int(_path.size() / 11.0))
	var i := gap
	while i < _path.size() + gap - 1:
		var k := mini(i, _path.size() - 1)
		var d := (_path[k] - _path[k - 1]).normalized()
		var g := Node3D.new()
		add_child(g)
		g.position = World.at(_path[k].x, _path[k].y)
		g.rotation.y = atan2(d.x, d.y)
		for s in [-1.0, 1.0]:
			var f := Kit.scene("flag_banner" if k == _path.size() - 1 else ("jump_flag_white" if s > 0 else "jump_flag_red"))
			f.position = Vector3(2.9 * s, 0, 0)
			var fw := World.at(g.to_global(f.position).x, g.to_global(f.position).z)
			f.position.y = fw.y - g.position.y
			g.add_child(f)
		var l := Label3D.new()
		l.text = "✦"
		l.font_size = 300
		l.pixel_size = 0.005
		l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		l.modulate = Color("ffdc8a")
		l.outline_modulate = Color("ffffff30")
		l.position.y = 2.9
		g.add_child(l)
		g.visible = false
		_gates.append(g)
		if k == _path.size() - 1:
			break
		i += gap
	_gates[0].visible = true


func _tick_trail(p: Vector2) -> void:
	var g := _gates[idx]
	_advance_path(p, 14)
	var gold := _length / 8.4
	Main.ui.hud.activity(def.name, _clock(time), "Gate %d of %d   Gold %s" % [idx + 1, _gates.size(), _clock(gold)])
	if p.distance_to(Vector2(g.position.x, g.position.z)) < 5.0:
		g.visible = false
		idx += 1
		Audio.play("coin", 4.0, 1.0 + 0.05 * idx)
		if idx >= _gates.size():
			var m := "gold" if time <= gold else ("silver" if time <= _length / 6.6 else ("bronze" if time <= _length / 4.6 else ""))
			notes = [["Time", _clock(time)], ["Distance", "%d m" % int(_length)], ["Gold", _clock(gold)], ["Silver", _clock(_length / 6.6)], ["Bronze", _clock(_length / 4.6)]]
			_finish(_clock(time), m, -time, _clock(time))
			return
		_gates[idx].visible = true


# ------------------------------------------------------------------ dressage
func _next_movement() -> void:
	var t: Array = Dressage.TESTS[id]
	_best_i = 0
	_dev = 0.0
	_good = 0.0
	_n = 0.0
	_halt = 0.0
	_miss = 0.0
	if t[idx][1] > 0:
		_path = Dressage.path(t[idx][2])
	_draw_guide()


func _tick_dressage(p: Vector2, delta: float) -> void:
	var t: Array = Dressage.TESTS[id]
	var mv: Array = t[idx]
	var h := Main.player.horse
	var pace: String = ["Halt", "Walk", "Trot", "Canter"][mv[1]]
	var avg := 0.0
	for m in _marks:
		avg += m
	Main.ui.hud.activity(mv[0], pace, "Movement %d of %d   Score %s" % [idx + 1, t.size(), ("%.1f%%" % (avg * 10.0 / _marks.size())) if _marks else "--"])
	if mv[1] == 0:
		_miss += delta
		if absf(h.speed) < 0.15:
			if _halt == 0.0:
				h.gait = 0
				Main.player.visual.act("ride_pat")
			_halt += delta
		if _halt > 2.2:
			var off := p.distance_to(Dressage.CENTRE + Vector2(0, 0.5))
			_mark(clampf(10.0 - maxf(0.0, off - 1.2) * 1.1 - maxf(0.0, _miss - 5.0) * 0.7, 2.0, 10.0))
		elif _miss > 14.0:
			_mark(2.0)
		return
	var d := _advance_path(p, 9)
	_n += delta
	_dev += minf(d, 5.0) * delta
	var g := roundi(h.gait_blend) if absf(h.speed) > 0.4 else 0
	if g == mv[1]:
		_good += delta
	if Engine.get_process_frames() % 5 == 0:
		_draw_guide()
	if d > 8.0:
		_miss += delta
	if _best_i >= _path.size() - 3 or _miss > 5.0:
		var accuracy := clampf(10.0 - maxf(0.0, _dev / maxf(_n, 0.1) - 0.35) * 3.2, 0.0, 10.0)
		var pace_ok := clampf((_good / maxf(_n - 1.2, 0.1)) * 10.0, 0.0, 10.0)
		_mark(0.0 if _miss > 5.0 else clampf(accuracy * 0.55 + pace_ok * 0.45, 1.0, 10.0))


func _mark(v: float) -> void:
	_marks.append(v)
	var words := ["Not performed", "Very bad", "Bad", "Fairly bad", "Insufficient", "Marginal", "Satisfactory", "Fairly good", "Good", "Very good", "Excellent"]
	Main.ui.hud.banner("%.1f  %s" % [v, words[clampi(roundi(v), 0, 10)]], 1.3)
	Audio.play("ui_click", 6.0, 0.9 + v * 0.03)
	idx += 1
	if idx >= Dressage.TESTS[id].size():
		var s := 0.0
		for m in _marks:
			s += m
		var pc := s * 10.0 / _marks.size()
		for i in _marks.size():
			notes.append([Dressage.TESTS[id][i][0], "%.1f" % _marks[i]])
		_finish("%.1f%%" % pc, "gold" if pc >= 75.0 else ("silver" if pc >= 65.0 else ("bronze" if pc >= 52.0 else "")), pc, "%.1f%%" % pc)
	else:
		_next_movement()


## Soft ribbon on the ground showing the next stretch to ride.
func _draw_guide() -> void:
	if _path.size() < 2 or (def.type == "dressage" and Dressage.TESTS[id][idx][1] == 0):
		_guide.mesh = null
		return
	var im := ImmediateMesh.new()
	var col: Color = [Color("ffffff"), Color("b9a7f0"), Color("a9d4ff"), Color("ffd98a"), Color("ffffff")][Dressage.TESTS[id][idx][1]] if def.type == "dressage" else Color("ffe3a0")
	var wide := 0.16 if def.type == "dressage" else 0.28
	var n := mini(_path.size() - _best_i, 40 if def.type == "dressage" else 9)
	if n < 2:
		_guide.mesh = null
		return
	im.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for k in n:
		var i := _best_i + k
		var a := _path[maxi(i - 1, 0)]
		var b := _path[mini(i + 1, _path.size() - 1)]
		var s := (b - a).normalized().orthogonal() * wide
		var c := Color(col, 0.75 * (1.0 - float(k) / n))
		for q in [-1.0, 1.0]:
			im.surface_set_color(c)
			im.surface_add_vertex(World.at(_path[i].x + s.x * q, _path[i].y + s.y * q, 0.07))
	im.surface_end()
	_guide.mesh = im


# ------------------------------------------------------------------ end
func _finish(score: String, medal: String, rank: float, record: String) -> void:
	if _ended:
		return
	running = false
	_ended = true
	var k: float = {"gold": 1.0, "silver": 0.7, "bronze": 0.45, "": 0.2}[medal]
	var coins := int(def.coins * k)
	var xp := int(def.xp * (0.4 + 0.6 * k))
	var best: Array = Game.s.records.get(id, [])
	var new_best: bool = best.is_empty() or rank > float(best[0])
	if new_best:
		Game.s.records[id] = [rank, record]
	var order := ["", "bronze", "silver", "gold"]
	if order.find(medal) > order.find(Game.s.medals.get(id, "")):
		Game.s.medals[id] = medal
	Game.add_coins(coins)
	Game.add_xp(xp)
	Game.add_horse_xp(Main.player.horse.data, xp * 0.6)
	Game.add_bond(Main.player.horse.data, 2.0)
	Main.player.horse.gait = mini(Main.player.horse.gait, 1)
	Audio.play("bell")
	if medal:
		Audio.play("crowd_applause")
	Game.event("compete", id)
	if medal:
		Game.event("medal", id)
	_cleanup()
	finished.emit({id = id, title = def.name, score = score, medal = medal, coins = coins, xp = xp, rows = notes, best = new_best, record = Game.s.records[id][1]})


func cancel() -> void:
	if _ended:
		return
	running = false
	_ended = true
	_cleanup()
	finished.emit({})


func _cleanup() -> void:
	Main.player.locked = false
	for f in _fences:
		f.show_number(0, false)
		if f.crossed.is_connected(_on_fence):
			f.crossed.disconnect(_on_fence)
		f.reset()
	Main.ui.hud.activity("", "", "")
