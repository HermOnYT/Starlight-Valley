class_name GamePages
## In-game menu pages: journal, map, horse, stable, bags, wardrobe, skills, and the care panel.

static func _grow(c: Control) -> Control:
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return c


# ------------------------------------------------------------------ journal
static func journal(sel: Variant) -> Control:
	var active: Array = Game.s.quests.keys()
	var q: String = sel if sel is String else (Game.s.tracked if Game.s.tracked in active else (active[0] if active else ""))
	var list := UiKit.col(8)
	list.add_child(UiKit.title("Quests", 34))
	for id: String in active:
		var on := id == q
		var b := UiKit.primary(QuestDB.ALL[id].title, func() -> void: pass) if on else UiKit.button(QuestDB.ALL[id].title, Main.ui.open.bind("journal", id))
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		list.add_child(b)
	if active.is_empty():
		list.add_child(UiKit.para("Nothing pending. The valley is yours to wander.", 21, UiKit.SOFT))
	var fin: Array = Game.s.done.filter(func(x: String) -> bool: return QuestDB.ALL.has(x))
	if fin:
		list.add_child(UiKit.gap(8))
		list.add_child(UiKit.label("Finished", 20, UiKit.BRASS))
		for id: String in fin:
			list.add_child(UiKit.row(8, [Icon.make("check", 18, UiKit.SAGE), UiKit.label(QuestDB.ALL[id].title, 20, UiKit.SOFT)]))
	var ls := UiKit.scroll(list)
	ls.size_flags_horizontal = Control.SIZE_FILL
	ls.custom_minimum_size.x = 400
	var d := UiKit.col(14)
	if q:
		var def: Dictionary = QuestDB.ALL[q]
		d.add_child(UiKit.title(def.title, 44))
		d.add_child(UiKit.label("From " + NpcDB.ALL[def.giver].name, 21, UiKit.BRASS))
		d.add_child(UiKit.para(def.text, 24))
		d.add_child(UiKit.rule())
		var at := int(Game.s.quests[q].step)
		for i in def.steps.size():
			var st: Dictionary = def.steps[i]
			var t: String = st.text
			if i == at and st.has("n"):
				t += "  (%d/%d)" % [int(Game.s.quests[q].n), st.n]
			if i <= at:
				d.add_child(UiKit.row(12, [Icon.make("check" if i < at else "star", 24, UiKit.SAGE if i < at else UiKit.BRASS), UiKit.label(t, 23, UiKit.SOFT if i < at else UiKit.INK)]))
		d.add_child(UiKit.rule())
		var rw := "Reward:  %d coins,  %d XP" % [def.coins, def.xp]
		for i: String in def.get("items", {}):
			rw += ",  " + (("%d x " % def.items[i]) if def.items[i] > 1 else "") + Items.ALL[i].name
		d.add_child(UiKit.para(rw, 21, UiKit.SOFT))
		d.add_child(UiKit.gap(6))
		var tracked: bool = Game.s.tracked == q
		var bt := UiKit.primary("Tracking" if tracked else "Track this quest", func() -> void:
			Game.s.tracked = q
			Main.ui.open("journal", q), 260)
		bt.disabled = tracked
		bt.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		d.add_child(bt)
	var rec := UiKit.col(6)
	rec.custom_minimum_size.x = 390
	rec.add_child(UiKit.title("Competition record", 28))
	for a: String in ActivityDB.ALL:
		var mc: Color = {"gold": Color("d9a83c"), "silver": Color("9aa3ad"), "bronze": Color("b0713f")}.get(Game.s.medals.get(a, ""), Color(UiKit.INK, 0.15))
		var r: Array = Game.s.records.get(a, [])
		rec.add_child(UiKit.row(10, [Icon.make("medal", 34, mc), UiKit.col(0, [UiKit.label(ActivityDB.ALL[a].name, 21), UiKit.label(r[1] if r else ActivityDB.ALL[a].place, 18, UiKit.SOFT)])]))
	rec.add_child(UiKit.gap(6))
	rec.add_child(UiKit.label("Ridden %.1f km   Fences cleared %d" % [Game.s.stats.distance / 1000.0, Game.s.stats.jumps], 19, UiKit.SOFT))
	return UiKit.row(40, [ls, _grow(d), rec])


# ------------------------------------------------------------------ map
static func map() -> Control:
	var side := UiKit.col(8)
	side.custom_minimum_size.x = 380
	side.add_child(UiKit.title("Starlight Valley", 34))
	side.add_child(UiKit.para("%d of %d places found. Click a place you know to travel there." % [Game.s.locations.size(), World.data.locations.size()], 20, UiKit.SOFT))
	side.add_child(UiKit.row(10, [Icon.make("star", 24, UiKit.LAV), UiKit.label("Star shrines  %d / %d" % [Game.s.shrines.size(), World.data.shrines.size()], 21)]))
	side.add_child(UiKit.rule())
	var last := ""
	var list := UiKit.col(4)
	for l: Dictionary in World.data.locations:
		if l.region != last:
			last = l.region
			list.add_child(UiKit.label(last, 20, UiKit.BRASS, UiKit.body(true)))
		var known: bool = l.id in Game.s.locations
		list.add_child(UiKit.label("   " + (l.name if known else "Unexplored"), 20, UiKit.INK if known else Color(UiKit.INK, 0.4)))
	side.add_child(UiKit.scroll(list))
	var m := MapView.new()
	m.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	m.size_flags_vertical = Control.SIZE_EXPAND_FILL
	return UiKit.row(34, [m, side])


class MapView extends Control:
	var tex: Texture2D = load("res://assets/ui/world_map.png")
	var zoom := 1.0
	var mid := Vector2.ZERO
	var _drag := false
	var _moved := 0.0
	func _ready() -> void:
		clip_contents = true
	func _scale() -> float:
		return minf(size.x, size.y) / 2048.0 * zoom
	func _pt(x: float, z: float) -> Vector2:
		return size * 0.5 + (Vector2(x, z) - mid) * _scale()
	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton:
			if e.button_index == MOUSE_BUTTON_WHEEL_UP and e.pressed:
				zoom = minf(5.0, zoom * 1.15)
			elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN and e.pressed:
				zoom = maxf(1.0, zoom / 1.15)
			elif e.button_index == MOUSE_BUTTON_LEFT:
				if not e.pressed and _moved < 6.0:
					_click(e.position)
				_drag = e.pressed
				_moved = 0.0
		elif e is InputEventMouseMotion and _drag:
			mid -= e.relative / _scale()
			_moved += e.relative.length()
		mid = mid.clamp(Vector2.ONE * -1024.0 * (1.0 - 0.6 / zoom), Vector2.ONE * 1024.0 * (1.0 - 0.6 / zoom))
		queue_redraw()
	func _click(p: Vector2) -> void:
		for l: Dictionary in World.data.locations:
			if l.id in Game.s.locations and p.distance_to(_pt(l.x, l.z)) < 24.0:
				MainPages.confirm("Travel to %s?" % l.name, "You and your horse will arrive a moment later.", func() -> void:
					Main.ui.close_all()
					var q := _landing(l)
					Main.me.travel(q))
				return
	func _landing(l: Dictionary) -> Vector3:
		var best := Vector2(l.x, l.z)
		var bd := 1e9
		for r: String in World.data.roads:
			for p: Array in World.data.roads[r]:
				var d := Vector2(p[0] - l.x, p[1] - l.z).length()
				if absf(d - 14.0) < bd and Water.depth(p[0], p[1]) <= 0.0:
					bd = absf(d - 14.0)
					best = Vector2(p[0], p[1])
		if bd > 80.0:
			best = Vector2(l.x, l.z)
		return World.at(best.x, best.y)
	func _draw() -> void:
		var s := 2048.0 * _scale()
		draw_rect(Rect2(Vector2.ZERO, size), UiKit.PAPER_2)
		draw_texture_rect(tex, Rect2(_pt(-1024, -1024), Vector2(s, s)), false, Color(1.02, 0.98, 0.90))
		draw_rect(Rect2(_pt(-1024, -1024), Vector2(s, s)), Color(0.96, 0.90, 0.76, 0.14))
		for q: Array in [["Whisperwood", -640, 230], ["Greyfell Highlands", -60, -790], ["Pearlwind Coast", 850, 90], ["Skylark Downs", 40, 620]]:
			var w := UiKit.head().get_string_size(q[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 30).x
			draw_string_outline(UiKit.head(), _pt(q[1], q[2]) - Vector2(w / 2, 0), q[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 30, 6, Color(0.1, 0.15, 0.2, 0.35))
			draw_string(UiKit.head(), _pt(q[1], q[2]) - Vector2(w / 2, 0), q[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 30, Color(1, 0.97, 0.88, 0.85))
		for l: Dictionary in World.data.locations:
			var known: bool = l.id in Game.s.locations
			var p := _pt(l.x, l.z)
			draw_circle(p, 9, UiKit.INK if known else Color(UiKit.INK, 0.35), true, -1, true)
			draw_circle(p, 6, UiKit.GOLD if known else Color(UiKit.PAPER, 0.5), true, -1, true)
			if known:
				draw_string_outline(UiKit.body(true), p + Vector2(13, 6), l.name, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, 6, Color(UiKit.PAPER, 0.9))
				draw_string(UiKit.body(true), p + Vector2(13, 6), l.name, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, UiKit.INK)
		for i: int in Shrine.found():
			draw_colored_polygon(Icon.star(8, 10, 3.5, _pt(World.data.shrines[i][0], World.data.shrines[i][1])), UiKit.LAV)
		var o := Hud.objective()
		if o != Vector3.INF:
			draw_colored_polygon(Icon.star(8, 22, 8, _pt(o.x, o.z)), UiKit.INK)
			draw_colored_polygon(Icon.star(8, 17, 6, _pt(o.x, o.z)), Color("ffcf5e"))
		var pl := Main.player
		if pl.horse and not pl.riding:
			draw_circle(_pt(pl.horse.global_position.x, pl.horse.global_position.z), 7, UiKit.ROSE, true, -1, true)
		var f := pl.global_basis.z
		var dir := Vector2(f.x, f.z).normalized()
		var c := _pt(pl.global_position.x, pl.global_position.z)
		draw_colored_polygon(PackedVector2Array([c + dir * 18, c - dir * 10 + dir.orthogonal() * 11, c - dir * 5, c - dir * 10 - dir.orthogonal() * 11]), Color("ffffff"))
		draw_polyline(PackedVector2Array([c + dir * 18, c - dir * 10 + dir.orthogonal() * 11, c - dir * 5, c - dir * 10 - dir.orthogonal() * 11, c + dir * 18]), UiKit.INK, 2.5, true)


# ------------------------------------------------------------------ horse
static func horse(i: int) -> Control:
	var h: Dictionary = Game.s.horses[i]
	var b: Dictionary = HorseDB.BREEDS[h.look.breed]
	var pv := Preview.new(Vector2(620, 480))
	_grow(pv)
	pv.size_flags_vertical = Control.SIZE_EXPAND_FILL
	pv.show_horse(h)
	var nav := UiKit.row(8)
	if Game.s.horses.size() > 1:
		nav.add_child(UiKit.button("Previous", Main.ui.open.bind("horse", posmod(i - 1, Game.s.horses.size())), 120))
		nav.add_child(UiKit.button("Next", Main.ui.open.bind("horse", posmod(i + 1, Game.s.horses.size())), 120))
	nav.add_child(UiKit.button("Rename", func() -> void: Main.ui.name_horse(h, "%s has been a good name. What should it be now?" % h.name), 120))
	var left := UiKit.col(8, [UiKit.title(h.name, 46), UiKit.label("%s   %s   %d years   %s" % [b.name, HorseDB.COATS[h.look.coat].name, h.age, b.temper], 22, UiKit.BRASS), pv, nav])
	var info := UiKit.col(9)
	info.custom_minimum_size.x = 440
	info.add_child(UiKit.row(10, [UiKit.title("Level %d" % h.level, 30), _grow(UiKit.bar(h.xp / Game.horse_xp_need(h.level), UiKit.LAV, 200))]))
	var tier := Game.bond_tier(h)
	info.add_child(UiKit.row(10, [Icon.make("heart", 26, UiKit.ROSE), UiKit.label(Game.BOND_TIERS[tier][1], 23), _grow(UiKit.bar(h.bond / 100.0, UiKit.ROSE, 160))]))
	if tier + 1 < Game.BOND_TIERS.size():
		info.add_child(UiKit.para("Next: %s. %s." % [Game.BOND_TIERS[tier + 1][1], Game.BOND_TIERS[tier + 1][2]], 18, UiKit.SOFT))
	info.add_child(UiKit.rule())
	for k: String in ["speed", "stamina", "agility"]:
		var v := Game.stat(h, k)
		var l := UiKit.label(k.capitalize(), 21)
		l.custom_minimum_size.x = 96
		var rw := UiKit.row(10, [l, _grow(UiKit.bar(v / 16.0, UiKit.SAGE, 150)), UiKit.label("%.1f" % v, 21, UiKit.INK, UiKit.body(true))])
		if h.points > 0:
			var t := UiKit.primary("+", func() -> void:
				h.points -= 1
				h.trained[k] = float(h.trained[k]) + 0.5
				Audio.play("bond_up")
				Main.ui.open("horse", i))
			t.custom_minimum_size = Vector2(44, 36)
			rw.add_child(t)
		info.add_child(rw)
	if h.points > 0:
		info.add_child(UiKit.label("%d training point%s to spend" % [h.points, "" if h.points == 1 else "s"], 20, UiKit.BRASS))
	info.add_child(UiKit.rule())
	for q: Array in [["Food", "food", "apple"], ["Water", "water", "drop"], ["Coat", "clean", "brush"], ["Hooves", "hooves", "hoof"]]:
		var l := UiKit.label(q[0], 20)
		l.custom_minimum_size.x = 66
		info.add_child(UiKit.row(10, [Icon.make(q[2], 22, UiKit.BRASS), l, _grow(UiKit.bar(h.care[q[1]] / 100.0, UiKit.SAGE if h.care[q[1]] > 40 else UiKit.ROSE, 200))]))
	var tk := UiKit.col(6)
	tk.custom_minimum_size.x = 330
	tk.add_child(UiKit.title("Equipment", 30))
	for slot: String in ["saddle", "bridle", "pad", "wraps"]:
		tk.add_child(UiKit.label({"saddle": "Saddle", "bridle": "Bridle", "pad": "Saddle pad", "wraps": "Leg wraps"}[slot], 19, UiKit.SOFT))
		var f := HFlowContainer.new()
		f.add_theme_constant_override("h_separation", 7)
		f.add_theme_constant_override("v_separation", 7)
		var ids := Items.of_slot("tack", slot).filter(func(x: String) -> bool: return x in Game.s.owned)
		if slot == "wraps":
			ids.push_front("")
		for id: String in ids:
			f.add_child(_swatch(id, h.tack.get(slot, "") == id, func() -> void:
				if id:
					h.tack[slot] = id
				else:
					h.tack.erase(slot)
				(Main.me.owned[h.id] as Horse).refresh()
				Main.ui.open("horse", i)))
		tk.add_child(f)
	tk.add_child(UiKit.gap(4))
	tk.add_child(UiKit.para("Odette in Larkmere sells more tack. Some saddles improve speed, stamina or agility.", 18, UiKit.SOFT))
	return UiKit.row(34, [_grow(left), info, tk])


static func _swatch(id: String, on: bool, fn: Callable) -> Button:
	var b := Button.new()
	b.custom_minimum_size = Vector2(54, 54)
	var it: Dictionary = Items.ALL.get(id, {name = "None", color = ""})
	var c := Color(it.color) if it.color else Color(UiKit.PAPER_2)
	for k in ["normal", "hover", "pressed"]:
		var s := UiKit.box(c, 9, UiKit.INK if on else (UiKit.BRASS if k != "normal" else Color(UiKit.BRASS, 0.5)), 4 if on else (2 if k != "normal" else 1))
		b.add_theme_stylebox_override(k, s)
	if it.has("trim"):
		var t := ColorRect.new()
		t.color = Color(it.trim)
		t.position = Vector2(8, 40)
		t.size = Vector2(38, 5)
		t.mouse_filter = Control.MOUSE_FILTER_IGNORE
		b.add_child(t)
	if it.color == "":
		b.text = "-"
	b.tooltip_text = it.name + ({"speed": "\nAdds speed", "stamina": "\nAdds stamina", "agility": "\nAdds agility"}.get(it.get("bonus", ""), "") as String)
	b.pressed.connect(func() -> void:
		Audio.play("ui_click")
		fn.call())
	return b


# ------------------------------------------------------------------ stable
static func stable() -> Control:
	var g := GridContainer.new()
	g.columns = 4
	g.add_theme_constant_override("h_separation", 16)
	g.add_theme_constant_override("v_separation", 16)
	for slot in 8:
		var h := {}
		var idx := -1
		for i in Game.s.horses.size():
			if int(Game.s.horses[i].stall) == slot:
				h = Game.s.horses[i]
				idx = i
		var c := UiKit.card(Color("fffaf0") if h else Color(UiKit.PAPER_2, 0.6), 14)
		_grow(c)
		c.custom_minimum_size.y = 330
		if h:
			var pv := Preview.new(Vector2(250, 168))
			_grow(pv)
			pv.show_horse(h)
			var act: bool = idx == Game.s.active
			var bt := UiKit.primary("Riding now" if act else "Choose", func() -> void:
				Main.ui.close_all()
				Main.me.switch_horse(idx))
			bt.disabled = act
			_grow(bt)
			c.add_child(UiKit.col(5, [UiKit.title(h.name, 27), UiKit.label("%s, level %d" % [HorseDB.BREEDS[h.look.breed].name, h.level], 18, UiKit.SOFT), pv, UiKit.row(8, [bt, UiKit.button("Details", Main.ui.open.bind("horse", idx))])]))
		else:
			var l := UiKit.label("Stall %d\nEmpty" % (slot + 1), 22, Color(UiKit.INK, 0.4))
			l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
			c.add_child(l)
		g.add_child(c)
	return UiKit.col(16, [UiKit.row(20, [UiKit.title("Your stable", 38), UiKit.label("%d of 8 stalls in use. Piper in Larkmere knows horses looking for a home." % Game.s.horses.size(), 21, UiKit.SOFT)]), UiKit.scroll(g)])


# ------------------------------------------------------------------ bags
static func inventory() -> Control:
	var v := UiKit.col(14)
	v.add_child(UiKit.row(16, [UiKit.title("Feed and treats", 34), Icon.make("coin", 30, UiKit.BRASS), UiKit.label(str(Game.s.coins), 26)]))
	var g := GridContainer.new()
	g.columns = 3
	g.add_theme_constant_override("h_separation", 14)
	g.add_theme_constant_override("v_separation", 14)
	for id: String in Items.ALL:
		if Items.ALL[id].kind != "feed":
			continue
		var n := int(Game.s.inv.get(id, 0))
		var it: Dictionary = Items.ALL[id]
		var c := UiKit.card()
		_grow(c)
		c.modulate.a = 1.0 if n else 0.5
		c.add_child(UiKit.col(4, [UiKit.row(10, [UiKit.title(it.name, 25), UiKit.label("x %d" % n, 23, UiKit.BRASS, UiKit.body(true))]), UiKit.para(it.text, 19, UiKit.SOFT, 380), UiKit.label("Food +%d   Bond +%d" % [it.food, it.bond], 19)]))
		g.add_child(c)
	v.add_child(g)
	v.add_child(UiKit.para("Use feed from the care panel: stand beside your horse and press %s." % Controls.key("care"), 20, UiKit.SOFT))
	v.add_child(UiKit.rule())
	v.add_child(UiKit.title("Belongings", 34))
	var f := HFlowContainer.new()
	f.add_theme_constant_override("h_separation", 10)
	f.add_theme_constant_override("v_separation", 10)
	for id: String in Game.s.owned:
		var it: Dictionary = Items.ALL[id]
		if it.color == "":
			continue
		var cr := ColorRect.new()
		cr.color = Color(it.color)
		cr.custom_minimum_size = Vector2(26, 26)
		cr.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var c := UiKit.card(Color("fffaf0"), 10)
		c.add_child(UiKit.row(10, [cr, UiKit.label(it.name, 20)]))
		f.add_child(c)
	v.add_child(f)
	return UiKit.scroll(v)


# ------------------------------------------------------------------ wardrobe
static func rider() -> Control:
	var pv := Preview.new(Vector2(460, 600), true)
	pv.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var st := {helmet = false}
	var show := func() -> void:
		pv.show_human(Items.wear_look(Game.s.outfit, Game.s.look), st.helmet)
		Game.look_changed.emit()
	show.call()
	var left := UiKit.col(8, [UiKit.title(Game.s.name, 40), UiKit.label("Rider level %d" % Game.s.level, 21, UiKit.BRASS), pv, UiKit.row(8, [UiKit.button("Face", pv.frame_face, 110), UiKit.button("Outfit", pv.frame_body, 110), UiKit.button("Helmet", func() -> void:
		st.helmet = not st.helmet
		show.call(), 120)])])
	var w := UiKit.col(7)
	w.add_child(UiKit.title("Outfit", 32))
	for q: Array in [["top", "Tops and jackets"], ["vest", "Vest"], ["bottom", "Trousers"], ["boots", "Boots"], ["gloves", "Gloves"], ["helmet", "Helmet"]]:
		w.add_child(UiKit.label(q[1], 20, UiKit.SOFT))
		var f := HFlowContainer.new()
		f.add_theme_constant_override("h_separation", 8)
		f.add_theme_constant_override("v_separation", 8)
		var fill := func(fill_: Callable) -> void:
			UiKit.clear(f)
			for id: String in Items.of_slot("wear", q[0]):
				if id in Game.s.owned:
					f.add_child(_swatch(id, Game.s.outfit[q[0]] == id, func() -> void:
						Game.s.outfit[q[0]] = id
						if q[0] == "helmet":
							st.helmet = true
						show.call()
						fill_.call(fill_)))
		fill.call(fill)
		w.add_child(f)
	w.add_child(UiKit.para("Hover over a piece to see its name. New clothes are sold at the tack shop.", 18, UiKit.SOFT))
	return UiKit.row(40, [left, _grow(UiKit.scroll(w)), _grow(UiKit.scroll(UiKit.col(8, [UiKit.title("Appearance", 32), MainPages.face_editor(Game.s.look, show)])))])


# ------------------------------------------------------------------ skills
static func skills() -> Control:
	var v := UiKit.col(16)
	v.add_child(UiKit.row(20, [UiKit.title("Rider level %d" % Game.s.level, 40), UiKit.bar(float(Game.s.xp) / Game.xp_need(Game.s.level), UiKit.LAV, 420, 14), UiKit.label("%d / %d XP" % [Game.s.xp, Game.xp_need(Game.s.level)], 21, UiKit.SOFT)]))
	v.add_child(UiKit.label("Skill points: %d" % Game.s.points, 25, UiKit.BRASS, UiKit.body(true)))
	var g := GridContainer.new()
	g.columns = 2
	g.add_theme_constant_override("h_separation", 18)
	g.add_theme_constant_override("v_separation", 18)
	for k: String in Game.SKILLS:
		var d: Dictionary = Game.SKILLS[k]
		var n := int(Game.s.skills[k])
		var pips := UiKit.row(6)
		for i in int(d.max):
			pips.add_child(Icon.make("star", 28, UiKit.BRASS if i < n else Color(UiKit.INK, 0.15)))
		var b := UiKit.primary("Learn", func() -> void:
			Game.s.points -= 1
			Game.s.skills[k] = n + 1
			Audio.play("level_up")
			Main.ui.open("skills"), 130)
		b.disabled = Game.s.points < 1 or n >= d.max
		b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
		var c := UiKit.card(Color("fffaf0"), 24)
		_grow(c)
		c.add_child(UiKit.col(10, [UiKit.title(d.name, 30), UiKit.para(d.text, 21, UiKit.SOFT), pips, b]))
		g.add_child(c)
	v.add_child(g)
	v.add_child(UiKit.para("You earn a point with every rider level. Quests, medals, discoveries and good care all give XP.", 20, UiKit.SOFT))
	return v


# ------------------------------------------------------------------ care
static func care() -> Control:
	var h := Game.horse()
	var r := Control.new()
	r.mouse_filter = Control.MOUSE_FILTER_PASS
	var p := UiKit.panel(UiKit.PAPER, 26)
	p.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT)
	p.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	p.grow_vertical = Control.GROW_DIRECTION_BOTH
	p.offset_right = -50
	p.custom_minimum_size.x = 430
	r.add_child(p)
	var v := UiKit.col(9, [UiKit.title(h.name, 34), UiKit.row(8, [Icon.make("heart", 24, UiKit.ROSE), UiKit.label(Game.BOND_TIERS[Game.bond_tier(h)][1], 21), UiKit.bar(h.bond / 100.0, UiKit.ROSE, 190)])])
	p.add_child(v)
	var act := func(kind: String) -> void:
		Main.ui.close_all()
		Main.player.care(kind)
	for q: Array in [["Pat", "pat", "heart", -1.0], ["Brush coat", "brush", "brush", h.care.clean], ["Clean hooves", "hooves", "hoof", h.care.hooves], ["Offer water", "water", "drop", h.care.water]]:
		var b := UiKit.button(q[0], act.bind(q[1]), 210, q[2])
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		var rw := UiKit.row(12, [b])
		if q[3] >= 0.0:
			rw.add_child(UiKit.bar(q[3] / 100.0, UiKit.SAGE if q[3] > 40 else UiKit.ROSE, 130))
		v.add_child(rw)
	v.add_child(UiKit.row(10, [UiKit.label("Feed", 21, UiKit.BRASS), UiKit.bar(h.care.food / 100.0, UiKit.SAGE if h.care.food > 40 else UiKit.ROSE, 200)]))
	var any := false
	for id: String in Items.ALL:
		if Items.ALL[id].kind == "feed" and int(Game.s.inv.get(id, 0)) > 0:
			any = true
			var b := UiKit.button("%s  x %d" % [Items.ALL[id].name, int(Game.s.inv[id])], act.bind("feed:" + id), 300, "apple")
			b.alignment = HORIZONTAL_ALIGNMENT_LEFT
			v.add_child(b)
	if not any:
		v.add_child(UiKit.para("Your bags are empty. Odette sells feed in Larkmere.", 19, UiKit.SOFT))
	var tier := Game.bond_tier(h)
	if tier >= 2:
		v.add_child(UiKit.label("Together", 21, UiKit.BRASS))
		var rw := UiKit.row(8, [UiKit.button("Bow", act.bind("bow"), 110)])
		if tier >= 4:
			rw.add_child(UiKit.button("Lie down", act.bind("lie"), 130))
		v.add_child(rw)
	v.add_child(UiKit.button("Done", Main.ui.close, 120))
	return r
