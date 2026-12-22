class_name ShopPages
## Odette's tack shop and Piper's horses for sale.

const TABS := [["feed", "Feed"], ["tack", "Tack"], ["wear", "Clothing"]]
static var _tab := "feed"


static func _frame(title: String, sub: String) -> Array:
	var r := Main.ui.dim(0.5)
	var p := UiKit.panel(UiKit.PAPER, 34)
	p.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	p.offset_left = 190
	p.offset_right = -190
	p.offset_top = 60
	p.offset_bottom = -60
	r.add_child(p)
	var v := UiKit.col(14)
	p.add_child(v)
	var sp := Control.new()
	sp.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_child(UiKit.row(16, [UiKit.title(title, 42), UiKit.label(sub, 21, UiKit.BRASS), sp, Icon.make("coin", 32, UiKit.BRASS), UiKit.label(str(Game.s.coins), 30, UiKit.INK, UiKit.body(true)), UiKit.button("Leave", Main.ui.close, 110)]))
	return [r, v]


static func shop() -> Control:
	var f := _frame("Marsh and Daughter", "Tack, feed and good advice")
	var v: VBoxContainer = f[1]
	var tabs := UiKit.row(8)
	for t: Array in TABS:
		var go := func() -> void:
			_tab = t[0]
			Main.ui.open("shop")
		tabs.add_child(UiKit.primary(t[1], go, 170) if _tab == t[0] else UiKit.button(t[1], go, 170))
	v.add_child(tabs)
	v.add_child(UiKit.rule())
	var g := GridContainer.new()
	g.columns = 4
	g.add_theme_constant_override("h_separation", 14)
	g.add_theme_constant_override("v_separation", 14)
	for id: String in Items.ALL:
		var it: Dictionary = Items.ALL[id]
		if it.kind != _tab or it.get("reward", false) or it.price == 0:
			continue
		var own: bool = it.kind != "feed" and id in Game.s.owned
		var c := UiKit.card()
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var top: Control
		if it.has("color"):
			var sw := ColorRect.new()
			sw.color = Color(it.color)
			sw.custom_minimum_size = Vector2(0, 56)
			if it.has("trim"):
				var tr := ColorRect.new()
				tr.color = Color(it.trim)
				tr.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
				tr.offset_top = -9
				sw.add_child(tr)
			top = sw
		else:
			top = UiKit.para(it.text, 18, UiKit.SOFT, 260)
			top.custom_minimum_size.y = 56
		var note: String = "Have %d" % int(Game.s.inv.get(id, 0)) if it.kind == "feed" else ("Adds " + it.bonus if it.has("bonus") else ("Rider level %d" % it.level if it.has("level") else ""))
		var b := UiKit.primary("Owned" if own else "Buy", func() -> void:
			var err := Game.buy(id)
			if err:
				Main.ui.toast(err, "error")
			else:
				Main.ui.open("shop"))
		b.disabled = own or Game.s.level < it.get("level", 0) or Game.s.coins < it.price
		var pr := UiKit.row(8, [Icon.make("coin", 22, UiKit.BRASS), UiKit.label(str(it.price), 22, UiKit.INK, UiKit.body(true))])
		pr.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		c.add_child(UiKit.col(7, [top, UiKit.label(it.name, 22), UiKit.label(note, 18, UiKit.SOFT), UiKit.row(8, [pr, b])]))
		g.add_child(c)
	v.add_child(UiKit.scroll(g))
	return f[0]


static func horses() -> Control:
	var f := _frame("Ashdown Horses", "Every one of them looking for the right rider")
	var v: VBoxContainer = f[1]
	var g := GridContainer.new()
	g.columns = 3
	g.add_theme_constant_override("h_separation", 16)
	g.add_theme_constant_override("v_separation", 16)
	var rng := RandomNumberGenerator.new()
	rng.seed = 77 + Game.s.horses.size() * 13
	var names := ["Bramble", "Marlowe", "Saffron", "Orion", "Tansy", "Rook", "Isolde", "Fennel", "Atlas", "Willow", "Copper", "Vesper"]
	var i := 0
	for breed: String in HorseDB.BREEDS:
		var b: Dictionary = HorseDB.BREEDS[breed]
		var look := HorseDB.random_look(breed, rng)
		var nm: String = names[(i * 5 + Game.s.horses.size()) % names.size()]
		i += 1
		var pv := Preview.new(Vector2(300, 220))
		pv.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		pv.show_horse({look = look})
		var c := UiKit.card()
		c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var need: int = 1 + int(b.price / 700)
		var ok: bool = Game.s.level >= need and Game.s.coins >= b.price and Game.s.horses.size() < 8
		var bt := UiKit.primary("Take home" if Game.s.level >= need else "Rider level %d" % need, func() -> void:
			MainPages.confirm("Bring %s home?" % nm, "%s, %s. %d coins." % [b.name, HorseDB.COATS[look.coat].name, b.price], func() -> void:
				Game.add_coins(-int(b.price))
				Audio.play("coin")
				Main.me.add_owned(look, nm)
				Main.ui.name_horse(Game.s.horses[-1], "%s is settling into the stable. Keep the name, or choose your own." % nm)))
		bt.disabled = not ok
		var pr := UiKit.row(8, [Icon.make("coin", 24, UiKit.BRASS), UiKit.label(str(b.price), 24, UiKit.INK, UiKit.body(true))])
		pr.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		c.add_child(UiKit.col(6, [UiKit.title(nm, 28), UiKit.label("%s, %s" % [b.name, HorseDB.COATS[look.coat].name], 19, UiKit.BRASS), pv, UiKit.para(b.hint, 18, UiKit.SOFT, 340), UiKit.label("Speed %d   Stamina %d   Agility %d   %s" % [b.speed, b.stamina, b.agility, b.temper], 18), UiKit.row(8, [pr, bt])]))
		g.add_child(c)
	v.add_child(UiKit.scroll(g))
	return f[0]
