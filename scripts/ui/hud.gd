class_name Hud
extends Control
## In-world overlay: rider, horse, gait dial, compass, quest tracker, prompts and competition timer.

var _coins: Label
var _level: Label
var _xp: UiKit.Bar
var _hname: Label
var _bond: UiKit.Bar
var _care: Array[Icon] = []
var _quest_t: Label
var _quest_s: Label
var _quest_box: Control
var _prompt: Control
var _keys := {}
var _act: Control
var _act_t: Label
var _act_b: Label
var _act_s: Label
var _banner: Label
var _region: Label
var _sub: Label
var _clock: Label
var dial := Dial.new()
var compass := Compass.new()
var _top: Tween
var _center: Tween
var _help: Label


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	# rider card, top left
	var g := UiKit.glass(16)
	g.position = Vector2(30, 28)
	add_child(g)
	_level = UiKit.title("1", 30, UiKit.INK)
	_level.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_level.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_level.custom_minimum_size = Vector2(58, 58)
	_level.add_theme_stylebox_override("normal", UiKit.box(UiKit.GOLD, 29))
	_xp = _dark_bar(UiKit.LAV.lightened(0.2), 210, 8)
	_coins = UiKit.label("0", 22, UiKit.PAPER)
	_hname = UiKit.title("", 24, UiKit.PAPER)
	_bond = _dark_bar(UiKit.ROSE.lightened(0.2), 150, 8)
	var icons := UiKit.row(10)
	for k in ["apple", "drop", "brush", "hoof"]:
		var i := Icon.make(k, 22, UiKit.PAPER)
		_care.append(i)
		icons.add_child(i)
	g.add_child(UiKit.row(16, [_level, UiKit.col(7, [_hname, UiKit.row(8, [Icon.make("heart", 18, UiKit.ROSE.lightened(0.3)), _bond, icons]), UiKit.row(8, [_xp, Icon.make("coin", 20, UiKit.GOLD), _coins])])]))
	# compass
	compass.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	compass.offset_left = -330
	compass.offset_right = 330
	compass.offset_top = 26
	compass.offset_bottom = 78
	add_child(compass)
	_clock = UiKit.label("", 19, Color(UiKit.PAPER, 0.9))
	_clock.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_clock.offset_top = 82
	_clock.offset_left = -60
	_clock.offset_right = 60
	_clock.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_shadow(_clock)
	add_child(_clock)
	# quest tracker, top right
	var q := UiKit.glass(16)
	q.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	q.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	q.offset_right = -30
	q.offset_top = 28
	q.offset_left = -430
	_quest_t = UiKit.title("", 25, UiKit.GOLD)
	_quest_t.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_quest_s = UiKit.para("", 21, UiKit.PAPER, 360)
	q.add_child(UiKit.col(5, [_quest_t, _quest_s]))
	add_child(q)
	_quest_box = q
	# gait dial bottom right
	dial.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_RIGHT)
	dial.offset_left = -250
	dial.offset_top = -250
	dial.offset_right = -30
	dial.offset_bottom = -30
	add_child(dial)
	# prompts
	_prompt = UiKit.col(8)
	_prompt.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_prompt.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_prompt.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_prompt.offset_bottom = -120
	add_child(_prompt)
	for a in ["interact", "care"]:
		var key := UiKit.label("", 21, UiKit.INK, UiKit.body(true))
		key.add_theme_stylebox_override("normal", UiKit.box(UiKit.PAPER, 7, UiKit.BRASS, 1, 7))
		key.custom_minimum_size.x = 36
		key.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		var tx := UiKit.label("", 22, UiKit.PAPER)
		var gl := UiKit.glass(10, 12)
		gl.add_child(UiKit.row(12, [key, tx]))
		gl.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		gl.visible = false
		_prompt.add_child(gl)
		_keys[a] = [gl, key, tx]
	# competition panel
	_act = UiKit.glass(16)
	_act.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_act.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_act.offset_top = 112
	_act_t = _mid(UiKit.title("", 25, UiKit.GOLD))
	_act_b = _mid(UiKit.title("", 44, UiKit.PAPER))
	_act_s = _mid(UiKit.label("", 21, UiKit.PAPER))
	_act.add_child(UiKit.col(2, [_act_t, _act_b, _act_s]))
	_act.visible = false
	add_child(_act)
	_banner = _mid(UiKit.title("", 74, UiKit.PAPER))
	_banner.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_banner.offset_left = -700
	_banner.offset_right = 700
	_banner.offset_top = -190
	_banner.offset_bottom = -80
	_shadow(_banner)
	add_child(_banner)
	_region = _mid(UiKit.title("", 58, UiKit.PAPER))
	_region.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_region.offset_left = -600
	_region.offset_right = 600
	_region.offset_top = 170
	_shadow(_region)
	_sub = _mid(UiKit.label("", 24, UiKit.GOLD))
	_sub.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_sub.offset_left = -600
	_sub.offset_right = 600
	_sub.offset_top = 246
	_shadow(_sub)
	_region.modulate.a = 0
	_sub.modulate.a = 0
	add_child(_region)
	add_child(_sub)
	_help = UiKit.label("", 18, Color(UiKit.PAPER, 0.85))
	_help.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	_help.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_help.offset_left = 32
	_help.offset_bottom = -28
	_shadow(_help)
	add_child(_help)
	for s: Signal in [Game.coins_changed, Game.xp_changed, Game.horse_changed]:
		s.connect(refresh)
	Game.quest_changed.connect(func(_q: String) -> void: refresh())
	Game.quest_done.connect(func(_q: String) -> void: refresh())


func _dark_bar(c: Color, w: float, h: float) -> UiKit.Bar:
	var b := UiKit.bar(0, c, w, h)
	b.back = Color(1, 1, 1, 0.16)
	return b


func _mid(l: Label) -> Label:
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return l


func _shadow(l: Label) -> void:
	l.add_theme_color_override("font_shadow_color", Color(0.03, 0.05, 0.1, 0.65))
	l.add_theme_constant_override("shadow_outline_size", maxi(3, l.get_theme_font_size("font_size") / 7))
	l.add_theme_constant_override("shadow_offset_y", 2)


func start() -> void:
	Main.player.prompt_changed.connect(_on_prompt)
	refresh()


func refresh() -> void:
	if not Game.playing and Main.player == null:
		return
	var h := Game.horse()
	_coins.text = str(Game.s.coins)
	_level.text = str(Game.s.level)
	_xp.value = float(Game.s.xp) / Game.xp_need(Game.s.level)
	_hname.text = h.name
	_bond.value = h.bond / 100.0
	var k := 0
	for c in ["food", "water", "clean", "hooves"]:
		var v: float = h.care[c]
		_care[k].set_kind(_care[k].kind, UiKit.PAPER if v > 55 else (UiKit.GOLD if v > 25 else Color("e87a6a")))
		k += 1
	var t: String = Game.s.tracked
	_quest_box.visible = Game.s.quests.has(t) and not _act.visible
	if Game.s.quests.has(t):
		var st := Game.quest_step(t)
		_quest_t.text = QuestDB.ALL[t].title
		_quest_s.text = st.text + ("  (%d/%d)" % [int(Game.s.quests[t].n), st.n] if st.has("n") else "")


func _on_prompt(a: String, b: String) -> void:
	for q: Array in [["interact", a], ["care", b]]:
		var w: Array = _keys[q[0]]
		(w[0] as Control).visible = q[1] != ""
		(w[1] as Label).text = Controls.key(q[0])
		(w[2] as Label).text = q[1]


func activity(title: String, big: String, sub: String) -> void:
	var was := _act.visible
	_act.visible = title != ""
	_act_t.text = title
	_act_b.text = big
	_act_b.visible = big != ""
	_act_s.text = sub
	compass.visible = title == ""
	_clock.visible = title == ""
	if was != _act.visible:
		_act.reset_size()
		refresh()


func banner(text: String, t: float) -> void:
	if _center:
		_center.kill()
	_banner.text = text
	_banner.modulate.a = 1.0
	_banner.pivot_offset = _banner.size / 2
	_banner.scale = Vector2.ONE * 1.12
	_center = create_tween()
	_center.tween_property(_banner, "scale", Vector2.ONE, 0.18).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_CUBIC)
	_center.tween_interval(maxf(0.05, t - 0.35))
	_center.tween_property(_banner, "modulate:a", 0.0, 0.2)


func _headline(a: String, b: String) -> void:
	if _top:
		_top.kill()
	_region.text = a
	_region.offset_top = 270 if _act.visible else 170
	_region.offset_bottom = _region.offset_top + 80
	_sub.offset_top = _region.offset_top + 76
	_sub.offset_bottom = _sub.offset_top + 34
	_sub.text = b
	_top = create_tween()
	_top.tween_property(_region, "modulate:a", 1.0, 0.5)
	_top.parallel().tween_property(_sub, "modulate:a", 1.0, 0.5)
	_top.tween_interval(2.6)
	_top.tween_property(_region, "modulate:a", 0.0, 0.8)
	_top.parallel().tween_property(_sub, "modulate:a", 0.0, 0.8)


func region(r: String) -> void:
	_headline(r, "")


func discovery(l: Dictionary) -> void:
	_headline(l.name, "Discovered   +25 XP")


func quest_done(q: String) -> void:
	var d: Dictionary = QuestDB.ALL[q]
	_headline(d.title, "Quest complete   +%d XP   +%d coins" % [d.xp, d.coins])


func _process(_d: float) -> void:
	if not visible or Main.player == null:
		return
	visible = true
	var p := Main.player
	dial.visible = p.riding
	if p.riding:
		dial.horse = p.horse
		dial.queue_redraw()
	compass.queue_redraw()
	if Engine.get_process_frames() % 30 == 0:
		_clock.text = Main.world.sky.clock()
		modulate.a = 1.0 if Settings.v.hud else 0.0
		var k := Controls.key
		if Game.s.stats.rides < 4 or Game.s.quests.has("basics"):
			_help.text = "%s faster   %s slower, hold to stop   %s %s turn   Shift gallop   Space jump   Mouse look" % [k.call("forward"), k.call("back"), k.call("left"), k.call("right")] if p.riding else "%s %s %s %s walk   Mouse look   %s whistle   %s journal   %s map" % [k.call("forward"), k.call("left"), k.call("back"), k.call("right"), k.call("whistle"), k.call("journal"), k.call("map")]
		else:
			_help.text = ""


## Where the tracked quest wants the player to go (INF when it is not a place).
static func objective() -> Vector3:
	var t: String = Game.s.tracked
	if not Game.s.quests.has(t):
		return Vector3.INF
	var st := Game.quest_step(t)
	match st.t:
		"talk": return World.at(NpcDB.ALL[st.id].at[0], NpcDB.ALL[st.id].at[1])
		"reach":
			var l := World.location(st.id)
			return World.at(l.x, l.z)
		"compete", "medal":
			for n: String in NpcDB.ALL:
				for o: String in NpcDB.ALL[n].offers:
					if st.id in o:
						return World.at(NpcDB.ALL[n].at[0], NpcDB.ALL[n].at[1])
		"befriend": return World.at(Main.WILD[st.id][0], Main.WILD[st.id][1])
		"bond_act", "care", "mount":
			if Main.player and Main.player.horse and not Main.player.riding:
				return Main.player.horse.global_position
		"jump": return World.at(10, 208)
	return Vector3.INF


class Dial extends Control:
	var horse: Horse
	func _draw() -> void:
		if horse == null or not is_instance_valid(horse):
			return
		var c := size * 0.5
		draw_circle(c, 104, UiKit.GLASS, true, -1, true)
		draw_arc(c, 104, 0, TAU, 80, Color(1, 0.92, 0.75, 0.2), 1.5, true)
		# stamina ring
		var s := horse.stamina / 100.0
		draw_arc(c, 90, PI * 0.75, PI * 2.25, 70, Color(1, 1, 1, 0.13), 10, true)
		var sc := UiKit.SAGE.lightened(0.25) if s > 0.35 else (UiKit.GOLD if not horse.exhausted else Color("e87a6a"))
		if s > 0.01:
			draw_arc(c, 90, PI * 0.75, PI * (0.75 + 1.5 * s), 70, sc, 10, true)
		# gait pips
		for i in range(1, 5):
			var a := PI * (0.95 + 0.275 * (i - 0.5))
			var on := horse.gait >= i
			var now := absf(horse.speed) > 0.3 and roundi(horse.gait_blend) == i
			draw_circle(c + Vector2.from_angle(a) * 68, 8.0 if now else 5.0, UiKit.GOLD if on else Color(1, 1, 1, 0.22), true, -1, true)
		var g := "Back" if horse.speed < -0.1 else (Horse.GAIT_NAMES[roundi(horse.gait_blend)] if absf(horse.speed) > 0.3 else "Halt") as String
		_text(c + Vector2(0, 4), g, 30, UiKit.PAPER, UiKit.head())
		_text(c + Vector2(0, 32), "%d km/h" % roundi(absf(horse.speed) * 3.6), 20, Color(UiKit.PAPER, 0.75), UiKit.body())
		_text(c + Vector2(0, 88), "Stamina" if not horse.exhausted else "Tired", 17, Color(UiKit.PAPER, 0.7), UiKit.body())
	func _text(p: Vector2, t: String, s: int, col: Color, f: Font) -> void:
		draw_string(f, p - Vector2(100, 0), t, HORIZONTAL_ALIGNMENT_CENTER, 200, s, col)


class Compass extends Control:
	func _draw() -> void:
		if Main.player == null:
			return
		var w := size.x
		draw_style_box(UiKit.box(UiKit.GLASS, 22, Color(1, 0.92, 0.75, 0.16), 1), Rect2(Vector2.ZERO, size))
		var yaw := Main.player.cam.yaw # camera looks along -dir
		var p := Main.player.global_position
		var put := func(a: float) -> float: return w * 0.5 + angle_difference(-yaw, a) / 1.25 * w * 0.5
		for i in 16:
			var x: float = put.call(i * TAU / 16.0)
			if absf(x - w * 0.5) < w * 0.46:
				var fade := 1.0 - pow(absf(x - w * 0.5) / (w * 0.48), 3.0)
				if i % 2 == 0:
					draw_string(UiKit.head(), Vector2(x - 30, 34), ["N", "NE", "E", "SE", "S", "SW", "W", "NW"][i / 2], HORIZONTAL_ALIGNMENT_CENTER, 60, 24 if i % 4 == 0 else 17, Color(UiKit.PAPER, fade * (1.0 if i % 4 == 0 else 0.6)))
				else:
					draw_line(Vector2(x, 20), Vector2(x, 30), Color(1, 1, 1, 0.3 * fade), 1.5)
		for l: Dictionary in World.data.locations:
			var d := Vector2(l.x - p.x, l.z - p.z)
			if d.length() < 260.0 and d.length() > 30.0:
				var x: float = put.call(atan2(d.x, -d.y))
				if absf(x - w * 0.5) < w * 0.46:
					draw_circle(Vector2(x, 44), 4.0, Color(UiKit.LAV.lightened(0.3) if l.id in Game.s.locations else UiKit.PAPER, 0.9), true, -1, true)
		var o := Hud.objective()
		if o != Vector3.INF:
			var d := Vector2(o.x - p.x, o.z - p.z)
			var x := clampf(put.call(atan2(d.x, -d.y)), 16.0, w - 16.0)
			draw_colored_polygon(Icon.star(8, 13, 4.5, Vector2(x, 14)), UiKit.GOLD)
			draw_string(UiKit.body(true), Vector2(x - 50, size.y + 17), "%d m" % int(d.length()), HORIZONTAL_ALIGNMENT_CENTER, 100, 17, UiKit.GOLD)
