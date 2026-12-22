class_name UiKit
## Look of the interface: estate stationery. Cream paper, ink-blue type, brass hairlines, and dark glass over the world.

const INK := Color("22304a")
const PAPER := Color("f5eddd")
const PAPER_2 := Color("e9dec8")
const BRASS := Color("b98a3e")
const GOLD := Color("e9bf6a")
const SAGE := Color("6f8562")
const ROSE := Color("a6534d")
const LAV := Color("8a7ab5")
const GLASS := Color(0.09, 0.125, 0.19, 0.78)
const SOFT := Color("6b6a66")
static var _head: Font
static var _body: Font
static var _bold: Font
static var _theme: Theme


static func head() -> Font:
	if _head == null:
		var f := SystemFont.new()
		f.font_names = ["Palatino Linotype", "Book Antiqua", "Georgia", "serif"]
		f.font_weight = 600
		f.multichannel_signed_distance_field = false
		_head = f
	return _head


static func body(bold := false) -> Font:
	if _body == null:
		for w: int in [400, 700]:
			var f := SystemFont.new()
			f.font_names = ["Candara", "Corbel", "Segoe UI", "sans-serif"]
			f.font_weight = w
			if w == 400:
				_body = f
			else:
				_bold = f
	return _bold if bold else _body


static func box(c: Color, r := 10, border := Color.TRANSPARENT, bw := 0, pad := 0.0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = c
	s.set_corner_radius_all(r)
	s.corner_detail = 10
	s.border_color = border
	s.set_border_width_all(bw)
	s.set_content_margin_all(pad)
	s.anti_aliasing_size = 0.8
	return s


static func theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.default_font = body()
	t.default_font_size = 22
	t.set_color("font_color", "Label", INK)
	var b := [["normal", box(PAPER_2, 9, Color(BRASS, 0.45), 1, 12)], ["hover", box(Color("fff8ea"), 9, BRASS, 2, 12)], ["pressed", box(GOLD, 9, BRASS, 2, 12)], ["focus", box(Color.TRANSPARENT, 11, Color("5b7fae"), 3, 12)], ["disabled", box(Color(PAPER_2, 0.45), 9, Color(BRASS, 0.2), 1, 12)]]
	for q: Array in b:
		(q[1] as StyleBoxFlat).content_margin_left = 22
		(q[1] as StyleBoxFlat).content_margin_right = 22
		t.set_stylebox(q[0], "Button", q[1])
		t.set_stylebox(q[0], "OptionButton", q[1])
	for k in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		t.set_color(k, "Button", INK)
	t.set_color("font_disabled_color", "Button", Color(INK, 0.4))
	t.set_font("font", "Button", body(true))
	t.set_stylebox("normal", "LineEdit", box(Color("fffaf0"), 8, BRASS, 1, 12))
	t.set_stylebox("focus", "LineEdit", box(Color.TRANSPARENT, 8, Color("5b7fae"), 3, 12))
	t.set_color("font_color", "LineEdit", INK)
	t.set_color("caret_color", "LineEdit", INK)
	t.set_color("font_placeholder_color", "LineEdit", Color(INK, 0.45))
	t.set_stylebox("slider", "HSlider", _line(Color(INK, 0.18)))
	t.set_stylebox("grabber_area", "HSlider", _line(BRASS))
	t.set_stylebox("grabber_area_highlight", "HSlider", _line(GOLD))
	t.set_icon("grabber", "HSlider", _knob(BRASS))
	t.set_icon("grabber_highlight", "HSlider", _knob(GOLD))
	t.set_stylebox("scroll", "VScrollBar", box(Color(INK, 0.08), 4, Color.TRANSPARENT, 0, 4))
	for k in ["grabber", "grabber_highlight", "grabber_pressed"]:
		t.set_stylebox(k, "VScrollBar", box(Color(BRASS, 0.7), 4, Color.TRANSPARENT, 0, 4))
	t.set_stylebox("panel", "TooltipPanel", box(INK, 6, BRASS, 1, 8))
	t.set_color("font_color", "TooltipLabel", PAPER)
	_theme = t
	return t


static func _line(c: Color) -> StyleBoxFlat:
	var s := box(c, 4)
	s.content_margin_top = 4
	s.content_margin_bottom = 4
	return s


static func _knob(c: Color) -> Texture2D:
	var im := Image.create(26, 26, false, Image.FORMAT_RGBA8)
	for y in 26:
		for x in 26:
			var d := Vector2(x - 12.5, y - 12.5).length()
			im.set_pixel(x, y, Color(c if d < 9.0 else PAPER, clampf(12.0 - d, 0, 1)))
	return ImageTexture.create_from_image(im)


static func label(text: String, size := 22, col := INK, font: Font = null) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	l.add_theme_font_override("font", font if font else body())
	return l


static func title(text: String, size := 40, col := INK) -> Label:
	return label(text, size, col, head())


static func para(text: String, size := 21, col := INK, width := 0.0) -> Label:
	var l := label(text, size, col)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = width
	if width == 0.0:
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return l


static func button(text: String, fn: Callable, w := 0.0, icon := "") -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(w, 50)
	b.pressed.connect(func() -> void:
		Audio.play("ui_click")
		fn.call())
	b.mouse_entered.connect(func() -> void:
		if not b.disabled:
			Audio.play("ui_hover"))
	if icon:
		var i := Icon.make(icon, 24, BRASS)
		i.position = Vector2(14, 13)
		b.add_child(i)
		for k in ["normal", "hover", "pressed", "disabled", "focus"]:
			var s := theme().get_stylebox(k, "Button").duplicate() as StyleBoxFlat
			s.content_margin_left = 48
			b.add_theme_stylebox_override(k, s)
	return b


static func primary(text: String, fn: Callable, w := 0.0) -> Button:
	var b := button(text, fn, w)
	b.add_theme_stylebox_override("normal", _wide(box(INK, 9, BRASS, 1, 12)))
	b.add_theme_stylebox_override("hover", _wide(box(Color("30456b"), 9, GOLD, 2, 12)))
	b.add_theme_stylebox_override("pressed", _wide(box(Color("16203a"), 9, GOLD, 2, 12)))
	b.add_theme_stylebox_override("disabled", _wide(box(Color(INK, 0.35), 9, Color.TRANSPARENT, 0, 12)))
	for k in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
		b.add_theme_color_override(k, PAPER)
	b.add_theme_color_override("font_disabled_color", Color(PAPER, 0.7))
	return b


static func _wide(s: StyleBoxFlat) -> StyleBoxFlat:
	s.content_margin_left = 24
	s.content_margin_right = 24
	return s


static func panel(c := PAPER, pad := 28.0, r := 16) -> PanelContainer:
	var p := PanelContainer.new()
	var s := box(c, r, Color(BRASS, 0.55), 1, pad)
	s.shadow_color = Color(0.03, 0.05, 0.1, 0.35)
	s.shadow_size = 18
	p.add_theme_stylebox_override("panel", s)
	return p


static func card(c := Color("fffaf0"), pad := 16.0) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", box(c, 10, Color(BRASS, 0.3), 1, pad))
	return p


static func glass(pad := 14.0, r := 14) -> PanelContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", box(GLASS, r, Color(1, 0.92, 0.75, 0.16), 1, pad))
	return p


static func row(gap := 12, children: Array = []) -> HBoxContainer:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", gap)
	for c: Control in children:
		h.add_child(c)
	return h


static func col(gap := 10, children: Array = []) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", gap)
	for c: Control in children:
		v.add_child(c)
	return v


static func gap(h := 10.0) -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(h, h)
	return c


static func rule() -> Control:
	var c := ColorRect.new()
	c.color = Color(BRASS, 0.4)
	c.custom_minimum_size.y = 1
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	return c


static func scroll(child: Control) -> ScrollContainer:
	var s := ScrollContainer.new()
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.size_flags_vertical = Control.SIZE_EXPAND_FILL
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	child.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.add_child(child)
	return s


static func bar(v: float, c := SAGE, w := 220.0, h := 12.0) -> Bar:
	var b := Bar.new()
	b.value = v
	b.color = c
	b.custom_minimum_size = Vector2(w, h)
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return b


static func clear(n: Node) -> void:
	for c in n.get_children():
		n.remove_child(c)
		c.queue_free()


class Bar extends Control:
	var value := 0.5: ## 0..1
		set(v):
			value = clampf(v, 0.0, 1.0)
			queue_redraw()
	var color := UiKit.SAGE
	var back := Color(0.13, 0.19, 0.29, 0.18)
	func _draw() -> void:
		var r := size.y * 0.5
		draw_style_box(UiKit.box(back, int(r)), Rect2(Vector2.ZERO, size))
		if value > 0.005:
			draw_style_box(UiKit.box(color, int(r)), Rect2(0, 0, maxf(size.y, size.x * value), size.y))
