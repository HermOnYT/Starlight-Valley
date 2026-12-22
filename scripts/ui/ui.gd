class_name UI
extends CanvasLayer
## Screen manager: fades, loading, HUD, menu shell and dialogs. The pages themselves live in pages_*.gd.

const TABS := [["journal", "Journal", "quest"], ["map", "Map", "pin"], ["horse", "Horse", "horse"], ["stable", "Stable", "barn"], ["inventory", "Bags", "bag"], ["rider", "Wardrobe", "rider"], ["skills", "Skills", "star"], ["settings", "Settings", "gear"]]
const KEYS := {"map": "map", "journal": "journal", "inventory": "inventory", "horse_menu": "horse", "stable_menu": "stable"}

var root := Control.new()
var hud: Hud
var page := ""
var page_node: Control
var _black := ColorRect.new()
var _load: Control
var _load_bar: UiKit.Bar
var _load_text: Label
var _toasts := VBoxContainer.new()
var _tab_fn := {}


func _ready() -> void:
	layer = 10
	process_mode = Node.PROCESS_MODE_ALWAYS
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.theme = UiKit.theme()
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	hud = Hud.new()
	hud.visible = false
	root.add_child(hud)
	_toasts.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	_toasts.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_toasts.offset_right = -30
	_toasts.offset_left = -470
	_toasts.offset_top = 300
	_toasts.add_theme_constant_override("separation", 8)
	_toasts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_black.color = Color("0c121c")
	_black.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_black.modulate.a = 0.0
	add_child(_toasts)
	_toasts.theme = UiKit.theme()
	add_child(_black)
	Game.toast.connect(toast)
	Game.location_found.connect(func(l: Dictionary) -> void: hud.discovery(l))
	Game.quest_done.connect(func(q: String) -> void: hud.quest_done(q))


# ------------------------------------------------------------------ basics
func loading(text: String, v: float) -> void:
	if _load == null:
		_load = ColorRect.new()
		(_load as ColorRect).color = Color("141d2c")
		_load.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		_load.theme = UiKit.theme()
		add_child(_load)
		var c := UiKit.col(18)
		c.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
		c.grow_horizontal = Control.GROW_DIRECTION_BOTH
		c.grow_vertical = Control.GROW_DIRECTION_BOTH
		var ic := Icon.make("star", 74, UiKit.GOLD)
		ic.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		var t := UiKit.title("Starlight Valley", 64, UiKit.PAPER)
		t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_load_text = UiKit.label("", 22, Color(UiKit.PAPER, 0.7))
		_load_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_load_bar = UiKit.bar(0.0, UiKit.GOLD, 460, 6)
		_load_bar.back = Color(1, 1, 1, 0.12)
		for n: Control in [ic, t, _load_bar, _load_text]:
			c.add_child(n)
		_load.add_child(c)
	_load_text.text = text
	_load_bar.value = v
	if v >= 1.0:
		var l := _load
		_load = null
		var tw := create_tween()
		tw.tween_interval(0.25)
		tw.tween_property(l, "modulate:a", 0.0, 0.8)
		tw.tween_callback(l.queue_free)


func fade(dark: bool) -> void:
	var tw := create_tween()
	tw.tween_property(_black, "modulate:a", 1.0 if dark else 0.0, 0.35)
	await tw.finished


func toast(text: String, icon := "star") -> void:
	var g := UiKit.glass(12, 10)
	var c := {"heart": UiKit.ROSE.lightened(0.3), "error": UiKit.ROSE.lightened(0.25)}.get(icon, UiKit.GOLD) as Color
	g.add_child(UiKit.row(12, [Icon.make(icon, 26, c), UiKit.para(text, 20, UiKit.PAPER, 350)]))
	g.size_flags_horizontal = Control.SIZE_SHRINK_END
	g.modulate.a = 0.0
	_toasts.add_child(g)
	while _toasts.get_child_count() > 5:
		var o := _toasts.get_child(0)
		_toasts.remove_child(o)
		o.queue_free()
	var tw := g.create_tween()
	tw.tween_property(g, "modulate:a", 1.0, 0.2)
	tw.tween_interval(4.2)
	tw.tween_property(g, "modulate:a", 0.0, 0.5)
	tw.tween_callback(g.queue_free)
	if icon == "error":
		Audio.play("ui_error")


func start_hud() -> void:
	hud.visible = true
	hud.start()


# ------------------------------------------------------------------ pages
func show_menu() -> void:
	hud.visible = false
	_set_page("menu", MainPages.menu())


func open(p: String, arg: Variant = null) -> void:
	if Main.player and Main.player.busy:
		return
	var n: Control
	match p:
		"pause": n = MainPages.pause()
		"care": n = GamePages.care()
		"shop": n = ShopPages.shop()
		"horses": n = ShopPages.horses()
		"create": n = MainPages.create()
		"credits": n = MainPages.credits()
		"settings_only": n = MainPages.settings_only()
		_: n = _shell(p, arg)
	Audio.play("ui_open")
	_set_page(p, n)


func _set_page(p: String, n: Control) -> void:
	if page_node:
		page_node.queue_free()
	page = p
	page_node = n
	n.process_mode = Node.PROCESS_MODE_ALWAYS
	n.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.add_child(n)
	n.modulate.a = 0.0
	n.create_tween().tween_property(n, "modulate:a", 1.0, 0.18)
	if Game.playing:
		Main.player.locked = true
		get_tree().paused = p not in ["talk", "care"]
		hud.visible = p in ["talk", "care"]
	_toasts.visible = p in ["talk", "care", "menu"]
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_focus_first.call_deferred(n)


func _focus_first(n: Control) -> void:
	if is_instance_valid(n) and n == page_node and Input.get_connected_joypads():
		for b: Button in n.find_children("*", "Button", true, false):
			if b.visible and not b.disabled:
				b.grab_focus()
				return


func close() -> void:
	if page in ["menu", ""]:
		return
	if not Game.playing:
		show_menu()
		return
	Audio.play("ui_close")
	close_all()


func close_all() -> void:
	if page_node:
		page_node.queue_free()
		page_node = null
	page = ""
	_toasts.visible = true
	get_tree().paused = false
	if Game.playing and Main.player:
		hud.visible = true
		hud.refresh()
		Main.player.locked = Main.me.activity != null and not Main.me.activity.running
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("pause"):
		if page == "" and Game.playing:
			open("pause")
		elif page == "naming":
			pass
		else:
			close()
		get_viewport().set_input_as_handled()
		return
	if not Game.playing or Main.me.activity:
		return
	for a: String in KEYS:
		if e.is_action_pressed(a):
			if page == KEYS[a]:
				close()
			elif page == "" or _is_tab(page):
				open(KEYS[a])
			get_viewport().set_input_as_handled()


func _is_tab(p: String) -> bool:
	for t: Array in TABS:
		if t[0] == p:
			return true
	return false


func dim(a := 0.45) -> ColorRect:
	var d := ColorRect.new()
	d.color = Color(0.05, 0.08, 0.13, a)
	d.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	return d


## Shared frame of the in-game menus: tab strip on top, one sheet of paper below.
func _shell(p: String, arg: Variant) -> Control:
	var r := dim(0.55)
	var m := MarginContainer.new()
	m.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for s in ["left", "right"]:
		m.add_theme_constant_override("margin_" + s, 130)
	m.add_theme_constant_override("margin_top", 46)
	m.add_theme_constant_override("margin_bottom", 50)
	r.add_child(m)
	var v := UiKit.col(14)
	m.add_child(v)
	var strip := UiKit.row(6)
	for t: Array in TABS:
		var on: bool = t[0] == p
		var b := UiKit.primary(t[1], open.bind(t[0])) if on else UiKit.button(t[1], open.bind(t[0]))
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.add_theme_font_size_override("font_size", 21)
		strip.add_child(b)
	strip.add_child(UiKit.button("Back", close, 90))
	v.add_child(strip)
	var pan := UiKit.panel(UiKit.PAPER, 34)
	pan.size_flags_vertical = Control.SIZE_EXPAND_FILL
	v.add_child(pan)
	var body: Control
	match p:
		"journal": body = GamePages.journal(arg)
		"map": body = GamePages.map()
		"horse": body = GamePages.horse(arg if arg != null else Game.s.active)
		"stable": body = GamePages.stable()
		"inventory": body = GamePages.inventory()
		"rider": body = GamePages.rider()
		"skills": body = GamePages.skills()
		"settings": body = MainPages.settings()
	pan.add_child(body)
	return r


# ------------------------------------------------------------------ dialogs
func talk(npc: Npc, lines: Array) -> void:
	var r := Control.new()
	r.mouse_filter = Control.MOUSE_FILTER_PASS
	var p := UiKit.panel(UiKit.PAPER, 28)
	p.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	p.grow_horizontal = Control.GROW_DIRECTION_BOTH
	p.grow_vertical = Control.GROW_DIRECTION_BEGIN
	p.offset_bottom = -56
	p.custom_minimum_size = Vector2(980, 0)
	r.add_child(p)
	var v := UiKit.col(12)
	p.add_child(v)
	var nm := UiKit.row(14, [UiKit.title(npc.def.name, 32), UiKit.label(npc.def.role, 20, UiKit.BRASS)])
	v.add_child(nm)
	var text := UiKit.para(lines[0], 25)
	text.custom_minimum_size.y = 70
	v.add_child(text)
	var opts := HFlowContainer.new()
	opts.add_theme_constant_override("h_separation", 10)
	opts.add_theme_constant_override("v_separation", 10)
	v.add_child(opts)
	var st := {i = 0}
	var fill := func(fill_: Callable) -> void:
		UiKit.clear(opts)
		if st.i < lines.size() - 1:
			opts.add_child(UiKit.primary("Continue", func() -> void:
				st.i += 1
				text.text = lines[st.i]
				npc.visual.act("talk")
				fill_.call(fill_)))
			return
		for o: String in npc.def.offers:
			match o.get_slice(":", 0):
				"shop": opts.add_child(UiKit.primary("Browse the shop", open.bind("shop")))
				"horses": opts.add_child(UiKit.primary("Meet the horses", open.bind("horses")))
				"compete":
					for a: String in o.get_slice(":", 1).split(","):
						var d: Dictionary = ActivityDB.ALL[a]
						var need: int = d.get("level", 1)
						var b := UiKit.button(d.name + ("  (level %d)" % need if Game.s.level < need else ""), func() -> void:
							close_all()
							if not Main.player.riding:
								toast("Come back mounted and we can start", "horse")
							else:
								Main.me.start_activity(a))
						b.tooltip_text = d.text
						b.disabled = Game.s.level < need
						opts.add_child(b)
		opts.add_child(UiKit.button("Goodbye", close))
	fill.call(fill)
	_set_page("talk", r)


func name_horse(h: Dictionary, text: String) -> void:
	var r := dim(0.5)
	var p := UiKit.panel()
	p.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	p.grow_horizontal = Control.GROW_DIRECTION_BOTH
	p.grow_vertical = Control.GROW_DIRECTION_BOTH
	r.add_child(p)
	var e := LineEdit.new()
	e.text = h.name
	e.max_length = 18
	e.custom_minimum_size = Vector2(420, 52)
	var done := func() -> void:
		if e.text.strip_edges():
			h.name = e.text.strip_edges()
		Game.horse_changed.emit()
		Game.save()
		page = "x"
		close_all()
	e.text_submitted.connect(func(_t: String) -> void: done.call())
	p.add_child(UiKit.col(18, [UiKit.title("Name your horse", 36), UiKit.para(text, 22, UiKit.INK, 560), UiKit.row(12, [e, UiKit.primary("That's the one", done)])]))
	_set_page("naming", r)
	e.grab_focus.call_deferred()


func results(d: Dictionary) -> void:
	var r := dim(0.5)
	var p := UiKit.panel(UiKit.PAPER, 40)
	p.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	p.grow_horizontal = Control.GROW_DIRECTION_BOTH
	p.grow_vertical = Control.GROW_DIRECTION_BOTH
	r.add_child(p)
	var v := UiKit.col(14)
	v.custom_minimum_size.x = 640
	p.add_child(v)
	var mc: Color = {"gold": Color("d9a83c"), "silver": Color("9aa3ad"), "bronze": Color("b0713f")}.get(d.medal, Color(UiKit.INK, 0.25))
	var ic := Icon.make("medal", 110, mc)
	ic.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(ic)
	for q: Array in [[d.title, 26, UiKit.BRASS], [d.score, 52, UiKit.INK], [{"gold": "Gold medal", "silver": "Silver medal", "bronze": "Bronze medal", "": "Completed"}[d.medal] + ("   New personal best" if d.best else "   Best: " + d.record), 24, UiKit.SAGE]]:
		var l := UiKit.title(q[0], q[1], q[2])
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		v.add_child(l)
	v.add_child(UiKit.rule())
	var rows := UiKit.col(4)
	for q: Array in d.rows:
		var a := UiKit.label(q[0], 20)
		a.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		rows.add_child(UiKit.row(20, [a, UiKit.label(q[1], 20, UiKit.INK, UiKit.body(true))]))
	v.add_child(rows)
	v.add_child(UiKit.rule())
	var rew := UiKit.row(26, [Icon.make("coin", 30, UiKit.BRASS), UiKit.label("+%d" % d.coins, 26), Icon.make("star", 30, UiKit.LAV), UiKit.label("+%d XP" % d.xp, 26)])
	rew.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_child(rew)
	var b := UiKit.row(14, [UiKit.button("Ride again", func() -> void:
		close_all()
		Main.me.start_activity(d.id), 200), UiKit.primary("Finish", close, 200)])
	b.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_child(b)
	_set_page("results", r)
