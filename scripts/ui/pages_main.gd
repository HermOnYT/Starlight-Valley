class_name MainPages
## Title screen, new-game creator, pause, settings and credits.

const SKINS := ["f0cdb4", "e2b08f", "d09a7c", "b67b57", "8a5a3e", "5b3a28"]
const HAIRS := ["17100d", "3a2416", "5a3a22", "8a5a30", "a8763c", "d3ac6a", "a3501f", "7a3018", "8d8078", "c9c2b8"]
const EYES := ["4d7082", "5b7a4e", "3b281c", "6b5a2e", "708a99"]
const STYLES := [["Hair_ponytail", "Ponytail"], ["Hair_low", "Low tie"], ["Hair_braid", "Braid"], ["Hair_long", "Long"], ["Hair_bob", "Bob"], ["Hair_short", "Short"], ["Hair_bun", "Bun"]]
const STARTERS := [["hanoverian", "bay"], ["arabian", "chestnut"], ["quarter_horse", "palomino"], ["welsh_pony", "white_grey"]]


static func menu() -> Control:
	var r := Control.new()
	var g := TextureRect.new()
	var gt := GradientTexture2D.new()
	var gr := Gradient.new()
	gr.set_color(0, Color(0.05, 0.08, 0.14, 0.78))
	gr.set_color(1, Color(0.05, 0.08, 0.14, 0.0))
	gr.add_point(0.35, Color(0.05, 0.08, 0.14, 0.52))
	gr.add_point(0.7, Color(0.05, 0.08, 0.14, 0.13))
	gt.gradient = gr
	g.texture = gt
	g.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	g.anchor_right = 0.55
	g.mouse_filter = Control.MOUSE_FILTER_IGNORE
	r.add_child(g)
	var v := UiKit.col(14)
	v.set_anchors_and_offsets_preset(Control.PRESET_CENTER_LEFT)
	v.grow_vertical = Control.GROW_DIRECTION_BOTH
	v.offset_left = 130
	r.add_child(v)
	v.add_child(logo())
	v.add_child(UiKit.gap(36))
	if Game.has_save():
		v.add_child(_big("Continue", func() -> void:
			if Game.load_game():
				Main.me.start_game()
			else:
				Main.ui.toast("The save file could not be read", "error"), true))
	v.add_child(_big("New Game" if Game.has_save() else "Play", func() -> void:
		if Game.has_save():
			confirm("Start a new game?", "Your current save will be replaced when the new game begins.", func() -> void: Main.ui.open("create"))
		else:
			Main.ui.open("create"), not Game.has_save()))
	v.add_child(_big("Settings", func() -> void: Main.ui.open("menu_settings")))
	v.add_child(_big("Credits", func() -> void: Main.ui.open("credits")))
	v.add_child(_big("Exit", func() -> void: Main.me.get_tree().quit()))
	var ver := UiKit.label("Version " + str(ProjectSettings.get_setting("application/config/version")), 17, Color(UiKit.PAPER, 0.6))
	ver.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_LEFT)
	ver.offset_left = 132
	ver.offset_top = -50
	r.add_child(ver)
	return r


static func logo() -> Control:
	var c := UiKit.col(0)
	var a := UiKit.title("Starlight", 118, UiKit.PAPER)
	var b := UiKit.title("Valley", 72, UiKit.GOLD)
	for l: Label in [a, b]:
		l.add_theme_color_override("font_shadow_color", Color(0.02, 0.04, 0.1, 0.5))
		l.add_theme_constant_override("shadow_offset_y", 3)
		l.add_theme_constant_override("shadow_outline_size", 12)
	a.add_theme_constant_override("line_spacing", -20)
	var line := ColorRect.new()
	line.color = Color(UiKit.GOLD, 0.8)
	line.custom_minimum_size = Vector2(150, 2)
	line.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	c.add_child(a)
	c.add_child(UiKit.row(22, [line, Icon.make("star", 40, UiKit.GOLD), b]))
	return c


static func _big(t: String, fn: Callable, main := false) -> Button:
	var b := UiKit.primary(t, fn, 330) if main else UiKit.button(t, fn, 330)
	b.custom_minimum_size.y = 60
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.add_theme_font_override("font", UiKit.head())
	b.add_theme_font_size_override("font_size", 28)
	b.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	if main:
		for k in ["normal", "hover", "pressed"]:
			var s := b.get_theme_stylebox(k).duplicate() as StyleBoxFlat
			s.bg_color = UiKit.GOLD if k == "normal" else UiKit.GOLD.lightened(0.2)
			b.add_theme_stylebox_override(k, s)
		for k in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
			b.add_theme_color_override(k, UiKit.INK)
	else:
		for k in ["normal", "hover", "pressed"]:
			var s := UiKit.box(Color(0.1, 0.14, 0.22, 0.55) if k == "normal" else Color(0.2, 0.28, 0.42, 0.85), 9, Color(UiKit.PAPER, 0.25) if k == "normal" else UiKit.GOLD, 1, 12)
			s.content_margin_left = 24
			b.add_theme_stylebox_override(k, s)
		for k in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
			b.add_theme_color_override(k, UiKit.PAPER)
	return b


static func confirm(title: String, text: String, yes: Callable) -> void:
	var d := Main.ui.dim(0.6)
	d.process_mode = Node.PROCESS_MODE_ALWAYS
	var p := UiKit.panel()
	p.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	p.grow_horizontal = Control.GROW_DIRECTION_BOTH
	p.grow_vertical = Control.GROW_DIRECTION_BOTH
	d.add_child(p)
	p.add_child(UiKit.col(16, [UiKit.title(title, 34), UiKit.para(text, 22, UiKit.INK, 520), UiKit.row(12, [UiKit.primary("Yes", func() -> void:
		d.queue_free()
		yes.call(), 140), UiKit.button("No", d.queue_free, 140)])]))
	Main.ui.root.add_child(d)


static func _sheet(title: String, body: Control, w := 980.0, h := 780.0) -> Control:
	var r := Main.ui.dim(0.35)
	var p := UiKit.panel(UiKit.PAPER, 38)
	p.custom_minimum_size = Vector2(w, h)
	p.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	p.grow_horizontal = Control.GROW_DIRECTION_BOTH
	p.grow_vertical = Control.GROW_DIRECTION_BOTH
	r.add_child(p)
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	p.add_child(UiKit.col(18, [UiKit.title(title, 42), UiKit.rule(), body, UiKit.button("Back", Main.ui.close, 160)]))
	return r


static func settings_only() -> Control:
	return _sheet("Settings", settings(), 1100, 860)


static func credits() -> Control:
	var v := UiKit.col(14)
	for q: Array in [["Starlight Valley", "An original equestrian adventure. Every horse, building, tree, sound and tune was made for this game."], ["World, code and art direction", "Built with Godot Engine 4.8 and GDScript."], ["Horses, people, buildings and plants", "Sculpted, rigged and animated with Python in Blender 5.3. The generators and .blend files ship with the source."], ["Music and sound", "Synthesised from scratch with numpy. No samples were used."], ["Godot Engine", "Copyright (c) 2014-present Godot Engine contributors. Copyright (c) 2007-2014 Juan Linietsky, Ariel Manzur. Released under the MIT licence: godotengine.org/license"]]:
		v.add_child(UiKit.title(q[0], 26, UiKit.BRASS))
		v.add_child(UiKit.para(q[1], 21))
	return _sheet("Credits", UiKit.scroll(v))


static func pause() -> Control:
	var r := Main.ui.dim(0.5)
	var p := UiKit.panel(UiKit.PAPER, 40)
	p.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	p.grow_horizontal = Control.GROW_DIRECTION_BOTH
	p.grow_vertical = Control.GROW_DIRECTION_BOTH
	r.add_child(p)
	var v := UiKit.col(12, [UiKit.title("Paused", 44)])
	p.add_child(v)
	v.add_child(UiKit.primary("Resume", Main.ui.close, 340))
	if Main.me.activity:
		v.add_child(UiKit.button("Leave the competition", func() -> void:
			Main.ui.close_all()
			Main.me.activity.cancel(), 340))
	else:
		for t: Array in [["Journal", "journal"], ["Map", "map"], ["Settings", "settings"]]:
			v.add_child(UiKit.button(t[0], func() -> void: Main.ui.open(t[1]), 340))
		v.add_child(UiKit.button("Save game", func() -> void: Main.ui.toast("Game saved" if Game.save() else "Saving failed", "check"), 340))
		v.add_child(UiKit.button("Save and return to title", func() -> void:
			Game.save()
			Main.ui.close_all()
			Main.me.to_menu(), 340))
		v.add_child(UiKit.button("Save and exit", func() -> void:
			Game.save()
			Main.me.get_tree().quit(), 340))
	return r


# ------------------------------------------------------------------ settings
static func settings() -> Control:
	var g := GridContainer.new()
	g.columns = 2
	g.add_theme_constant_override("h_separation", 40)
	g.add_theme_constant_override("v_separation", 14)
	var head := func(t: String) -> void:
		g.add_child(UiKit.title(t, 27, UiKit.BRASS))
		g.add_child(UiKit.gap(1))
	var add := func(t: String, c: Control) -> void:
		var l := UiKit.label(t, 22)
		l.custom_minimum_size.x = 330
		g.add_child(l)
		g.add_child(c)
	head.call("Picture")
	add.call("Quality", _choice("quality", ["Low", "Medium", "High", "Ultra"], [0, 1, 2, 3]))
	add.call("Fullscreen", _choice("fullscreen", ["On", "Off"], [true, false]))
	add.call("Vertical sync", _choice("vsync", ["On", "Off"], [true, false]))
	add.call("Resolution scale", _choice("render_scale", ["60%", "75%", "100%"], [0.6, 0.75, 1.0]))
	add.call("Frame limit", _choice("fps_limit", ["None", "60", "120"], [0, 60, 120]))
	head.call("Sound")
	for q: Array in [["Master volume", "master"], ["Music", "music"], ["Effects", "sfx"], ["Ambience", "ambience"]]:
		add.call(q[0], _slider(q[1], 0.0, 1.0))
	head.call("Controls and camera")
	add.call("Look sensitivity", _slider("sensitivity", 0.3, 2.5))
	add.call("Camera distance", _slider("camera_distance", 0.7, 1.6))
	add.call("Invert vertical look", _choice("invert_y", ["Off", "On"], [false, true]))
	add.call("Show interface", _choice("hud", ["On", "Off"], [true, false]))
	head.call("Keys")
	for q: Array in [["Walk or change pace", "W / S"], ["Turn", "A / D"], ["Gallop (riding), stroll (on foot)", "Shift"], ["Jump", "Space"], ["Interact, mount", "E"], ["Care for horse, dismount", "F"], ["Whistle", "Q"], ["Bow, rear, pat (riding)", "1, 2, 4"], ["Journal, Map, Horse, Stable, Bags", "J, M, H, K, I"], ["Zoom", "Mouse wheel"]]:
		add.call(q[0], UiKit.label(q[1], 22, UiKit.INK, UiKit.body(true)))
	return UiKit.scroll(g)


static func _choice(k: String, names: Array, vals: Array) -> Control:
	var r := UiKit.row(8)
	var fill := func(f: Callable) -> void:
		UiKit.clear(r)
		for i in names.size():
			var on: bool = Settings.v[k] == vals[i]
			var set_ := func() -> void:
				Settings.put(k, vals[i])
				if k == "quality" and Main.world and Main.world.plants:
					Main.world.rebuild_grass()
				f.call(f)
			var b := UiKit.primary(names[i], set_, 96) if on else UiKit.button(names[i], set_, 96)
			b.custom_minimum_size.y = 44
			r.add_child(b)
	fill.call(fill)
	return r


static func _slider(k: String, a: float, b: float) -> Control:
	var s := HSlider.new()
	s.min_value = a
	s.max_value = b
	s.step = 0.05
	s.value = Settings.v[k]
	s.custom_minimum_size = Vector2(360, 34)
	var l := UiKit.label("%d%%" % roundi(s.value * 100), 20)
	s.value_changed.connect(func(x: float) -> void:
		Settings.put(k, x)
		l.text = "%d%%" % roundi(x * 100))
	return UiKit.row(16, [s, l])


# ------------------------------------------------------------------ creator
static func swatches(cols: Array, cur: String, fn: Callable, sz := 42) -> Control:
	var f := HFlowContainer.new()
	f.add_theme_constant_override("h_separation", 8)
	f.add_theme_constant_override("v_separation", 8)
	var bs: Array[Button] = []
	var paint := func(sel: String) -> void:
		for i in bs.size():
			for k in ["normal", "hover", "pressed"]:
				bs[i].add_theme_stylebox_override(k, UiKit.box(Color(cols[i]), sz / 2, UiKit.INK if cols[i] == sel else Color(UiKit.BRASS, 0.5 if k == "normal" else 1.0), 4 if cols[i] == sel else 1))
	for c: String in cols:
		var b := Button.new()
		b.custom_minimum_size = Vector2(sz, sz)
		b.pressed.connect(func() -> void:
			Audio.play("ui_click")
			paint.call(c)
			fn.call(c))
		bs.append(b)
		f.add_child(b)
	paint.call(cur)
	return f


static func face_editor(l: Dictionary, changed: Callable) -> Control:
	var v := UiKit.col(10)
	var set_ := func(k: String, x: Variant) -> void:
		l[k] = x
		changed.call()
	v.add_child(UiKit.label("Skin", 20, UiKit.SOFT))
	v.add_child(swatches(SKINS, l.skin, func(c: String) -> void:
		l.lips = Color(c).lerp(Color("9c3f3c"), 0.42).to_html(false)
		set_.call("skin", c)))
	v.add_child(UiKit.label("Hair", 20, UiKit.SOFT))
	var f := HFlowContainer.new()
	f.add_theme_constant_override("h_separation", 6)
	f.add_theme_constant_override("v_separation", 6)
	for s: Array in STYLES:
		var b := UiKit.button(s[1], func() -> void: set_.call("hair", s[0]))
		b.custom_minimum_size.y = 42
		b.add_theme_font_size_override("font_size", 19)
		f.add_child(b)
	v.add_child(f)
	v.add_child(swatches(HAIRS, l.hair_color, func(c: String) -> void: set_.call("hair_color", c)))
	v.add_child(UiKit.label("Eyes", 20, UiKit.SOFT))
	v.add_child(swatches(EYES, l.eyes, func(c: String) -> void: set_.call("eyes", c)))
	for q: Array in [["Freckles", "freckles", 0.0, 1.0], ["Beard", "beard", 0.0, 1.0], ["Height", "height", 0.92, 1.08]]:
		var s := HSlider.new()
		s.min_value = q[2]
		s.max_value = q[3]
		s.step = 0.01
		s.value = l[q[1]]
		s.custom_minimum_size = Vector2(240, 30)
		s.value_changed.connect(func(x: float) -> void: set_.call(q[1], x))
		var t := UiKit.label(q[0], 20, UiKit.SOFT)
		t.custom_minimum_size.x = 100
		v.add_child(UiKit.row(10, [t, s]))
	return v


static func create() -> Control:
	Game.s = Game.fresh()
	var r := Main.ui.dim(0.45)
	var p := UiKit.panel(UiKit.PAPER, 34)
	p.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	p.offset_left = 110
	p.offset_right = -110
	p.offset_top = 46
	p.offset_bottom = -46
	r.add_child(p)
	var st := {breed = "hanoverian", coat = "bay"}
	var left := UiKit.col(10)
	left.custom_minimum_size.x = 420
	var hv := Preview.new(Vector2(330, 560), true)
	var show := func() -> void: hv.show_human(Items.wear_look(Game.s.outfit, Game.s.look))
	var nm := LineEdit.new()
	nm.placeholder_text = "Your name"
	nm.max_length = 18
	left.add_child(UiKit.title("You", 36))
	left.add_child(nm)
	left.add_child(UiKit.scroll(face_editor(Game.s.look, show)))
	var right := UiKit.col(10)
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.add_child(UiKit.title("Your first horse", 36))
	var hn := LineEdit.new()
	hn.text = "Juniper"
	hn.max_length = 18
	right.add_child(hn)
	var hp := Preview.new(Vector2(560, 390))
	hp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hp.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var hint := UiKit.para("", 20, UiKit.SOFT)
	hint.custom_minimum_size.y = 54
	var coats := HFlowContainer.new()
	coats.add_theme_constant_override("h_separation", 6)
	coats.add_theme_constant_override("v_separation", 6)
	var tack := {saddle = "saddle_chestnut", bridle = "bridle_chestnut", pad = "pad_slate"}
	var look := func() -> Dictionary: return {breed = st.breed, coat = st.coat, face = "star", socks = [0.16, 0.0, 0.26, 0.16], seed = 0.37}
	var breeds := UiKit.row(8)
	var upd := func(self_: Callable) -> void:
		UiKit.clear(breeds)
		for q: Array in STARTERS:
			var pick := func() -> void:
				st.breed = q[0]
				st.coat = q[1]
				self_.call(self_)
			var t: String = HorseDB.BREEDS[q[0]].name.replace("American ", "")
			var bt := UiKit.primary(t, pick) if q[0] == st.breed else UiKit.button(t, pick)
			bt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			bt.add_theme_font_size_override("font_size", 20)
			breeds.add_child(bt)
		hp.show_horse({look = look.call(), tack = tack})
		var b: Dictionary = HorseDB.BREEDS[st.breed]
		hint.text = "%s. %s" % [b.temper, b.hint]
		UiKit.clear(coats)
		for c: String in HorseDB.BREED_COATS[st.breed]:
			var bt := UiKit.primary(HorseDB.COATS[c].name, func() -> void: pass) if c == st.coat else UiKit.button(HorseDB.COATS[c].name, func() -> void:
				st.coat = c
				self_.call(self_))
			bt.custom_minimum_size.y = 42
			bt.add_theme_font_size_override("font_size", 19)
			coats.add_child(bt)
	right.add_child(breeds)
	right.add_child(hp)
	right.add_child(hint)
	right.add_child(coats)
	right.add_child(UiKit.gap(4))
	var go := UiKit.row(12, [UiKit.button("Back", Main.ui.close, 140), UiKit.primary("Begin in Starlight Valley", func() -> void:
		Game.s.name = nm.text.strip_edges() if nm.text.strip_edges() else "Rider"
		Game.new_game(look.call(), hn.text.strip_edges() if hn.text.strip_edges() else "Juniper")
		Main.me.start_game(), 320)])
	go.alignment = BoxContainer.ALIGNMENT_END
	right.add_child(go)
	var mid := UiKit.col(8, [UiKit.gap(30), hv, UiKit.row(8, [UiKit.button("Face", hv.frame_face, 120), UiKit.button("Outfit", hv.frame_body, 120)])])
	p.add_child(UiKit.row(26, [left, mid, right]))
	show.call()
	upd.call(upd)
	return r
