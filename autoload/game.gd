extends Node
## Save state and progression. Everything the player owns lives in `s`; systems talk to each other through event().

signal toast(text: String, icon: String)
signal coins_changed
signal xp_changed
signal level_up(level: int)
signal quest_changed(id: String)
signal quest_done(id: String)
signal horse_changed
signal look_changed
signal location_found(loc: Dictionary)
signal happened(type: String, id: String, amount: float)

var FILE := "user://save.json" ## the playtester points this elsewhere
const VERSION := 1
const SKILLS := {
	"balance": {name = "Balance", text = "Quicker, tighter turns at every pace.", max = 5},
	"feel": {name = "Feel", text = "Horses tire more slowly and recover faster.", max = 5},
	"eye": {name = "Eye for a Fence", text = "A wider take-off window and higher jumps.", max = 5},
	"kindness": {name = "Kindness", text = "Care and company build trust faster.", max = 5},
}
const BOND_TIERS := [[0, "Strangers", ""], [15, "Acquainted", "Whistle to call your horse from further away"], [35, "Trusting", "Your horse can bow"], [60, "Devoted", "Your horse can rear, and turns more freely"], [85, "Soulbound", "Your horse can lie down beside you, and tires more slowly"]]

var s := {}
var playing := false
var save_blocked := false
var _autosave := 0.0


func fresh() -> Dictionary:
	return {
		version = VERSION, name = "Rider", look = {skin = "d09a7c", hair = "Hair_ponytail", hair_color = "5a3a22", eyes = "4d7082", freckles = 0.4, beard = 0.0, lips = "b0625a", height = 1.0},
		outfit = {top = "polo_sky", vest = "vest_none", bottom = "breeches_cream", boots = "boots_brown", gloves = "gloves_none", helmet = "helmet_ink"},
		pos = [2.0, 0.0, 150.0], yaw = 180.0, hour = 9.2, coins = 120, xp = 0, level = 1, points = 0, skills = {"balance": 0, "feel": 0, "eye": 0, "kindness": 0},
		inv = {"hay": 5, "apple": 4, "carrot": 4, "oats": 1}, owned = Items.STARTER.duplicate(), horses = [], active = 0, next_id = 1,
		quests = {}, done = [], locations = ["estate"], shrines = [], records = {}, medals = {}, tracked = "", stats = {"distance": 0.0, "jumps": 0, "rides": 0},
	}


func new_game(horse_look: Dictionary, horse_name: String) -> void:
	var keep_name: String = s.get("name", "Rider")
	var keep_look: Dictionary = s.get("look", {})
	s = fresh()
	if keep_name:
		s.name = keep_name
	if keep_look:
		s.look = keep_look
	add_horse(horse_look, horse_name)
	start_quest("welcome")
	save()


func has_save() -> bool:
	return FileAccess.file_exists(FILE) or FileAccess.file_exists(FILE + ".bak")


func save() -> bool:
	if s.is_empty() or s.horses.is_empty() or save_blocked:
		return false
	happened.emit("before_save", "", 0)
	var f := FileAccess.open(FILE + ".tmp", FileAccess.WRITE)
	if f == null:
		toast.emit("Could not write the save file", "error")
		return false
	f.store_string(JSON.stringify(s))
	f.close()
	if FileAccess.file_exists(FILE):
		DirAccess.copy_absolute(FILE, FILE + ".bak")
	return DirAccess.rename_absolute(FILE + ".tmp", FILE) == OK


func load_game() -> bool:
	for p in [FILE, FILE + ".bak"]:
		if not FileAccess.file_exists(p):
			continue
		var d: Variant = JSON.parse_string(FileAccess.get_file_as_string(p))
		if d is Dictionary and d.get("horses") is Array and not d.horses.is_empty():
			s = fresh()
			for k: String in d:
				if s.has(k) and (typeof(s[k]) == typeof(d[k]) or (s[k] is int and d[k] is float)):
					s[k] = int(d[k]) if s[k] is int else d[k]
			for h: Dictionary in s.horses:
				h.id = int(h.id)
				h.level = int(h.level)
			s.active = clampi(s.active, 0, s.horses.size() - 1)
			return true
	return false


func _process(delta: float) -> void:
	if not playing:
		return
	_autosave += delta
	if _autosave > 60.0:
		_autosave = 0.0
		save()


# ------------------------------------------------------------------ horses
func add_horse(look: Dictionary, name_: String) -> Dictionary:
	var used: Array = s.horses.map(func(h: Dictionary) -> int: return int(h.stall))
	var stall := 0
	while stall in used:
		stall += 1
	var h := {id = s.next_id, name = name_, look = look, level = 1, xp = 0.0, bond = 5.0, trained = {"speed": 0.0, "stamina": 0.0, "agility": 0.0}, points = 0, age = 4 + (s.next_id * 7) % 9,
		care = {"food": 70.0, "water": 70.0, "clean": 55.0, "hooves": 60.0}, energy = 100.0, tack = {saddle = "saddle_chestnut", bridle = "bridle_chestnut", pad = "pad_slate"}, stall = stall}
	s.next_id += 1
	s.horses.append(h)
	horse_changed.emit()
	return h


func horse() -> Dictionary:
	return s.horses[s.active]


func stat(h: Dictionary, k: String) -> float:
	var v: float = HorseDB.BREEDS[h.look.breed][k] + float(h.trained[k]) + (h.level - 1) * 0.12
	for slot: String in h.tack:
		if Items.ALL.get(h.tack[slot], {}).get("bonus", "") == k:
			v += 0.7
	return v


func mood(h: Dictionary) -> float:
	return (h.care.food + h.care.water + h.care.clean + h.care.hooves) / 400.0


func bond_tier(h: Dictionary) -> int:
	var t := 0
	for i in BOND_TIERS.size():
		if h.bond >= BOND_TIERS[i][0]:
			t = i
	return t


func add_bond(h: Dictionary, amount: float) -> void:
	var t := bond_tier(h)
	h.bond = minf(100.0, h.bond + amount * (1.0 + 0.12 * s.skills.kindness))
	if bond_tier(h) > t:
		Audio.play("bond_up")
		toast.emit("%s and you are now %s. %s." % [h.name, BOND_TIERS[t + 1][1].to_lower(), BOND_TIERS[t + 1][2]], "heart")
	horse_changed.emit()


func horse_xp_need(level: int) -> float:
	return 60.0 + 45.0 * level


func add_horse_xp(h: Dictionary, amount: float) -> void:
	h.xp += amount * (0.8 + 0.4 * mood(h))
	while h.xp >= horse_xp_need(h.level) and h.level < 20:
		h.xp -= horse_xp_need(h.level)
		h.level += 1
		h.points += 1
		Audio.play("level_up")
		toast.emit("%s reached level %d. One training point to spend." % [h.name, h.level], "horse")
	horse_changed.emit()


# ------------------------------------------------------------------ rider
func xp_need(level: int) -> int:
	return 80 + 60 * level


func add_xp(n: int) -> void:
	s.xp += n
	while s.xp >= xp_need(s.level):
		s.xp -= xp_need(s.level)
		s.level += 1
		s.points += 1
		Audio.play("level_up")
		level_up.emit(s.level)
		toast.emit("Rider level %d. One skill point to spend." % s.level, "star")
	xp_changed.emit()


func add_coins(n: int) -> void:
	s.coins = maxi(0, s.coins + n)
	coins_changed.emit()


func give(id: String, n := 1) -> void:
	if Items.ALL[id].kind == "feed":
		s.inv[id] = int(s.inv.get(id, 0)) + n
	elif not id in s.owned:
		s.owned.append(id)


func buy(id: String) -> String:
	var it: Dictionary = Items.ALL[id]
	if it.kind != "feed" and id in s.owned:
		return "Already owned"
	if s.level < it.get("level", 0):
		return "Needs rider level %d" % it.level
	if s.coins < it.price:
		return "Not enough coins"
	add_coins(-it.price)
	give(id)
	Audio.play("coin")
	event("buy", id)
	return ""


# ------------------------------------------------------------------ quests
func start_quest(id: String) -> void:
	if s.quests.has(id) or id in s.done:
		return
	s.quests[id] = {step = 0, n = 0.0}
	s.tracked = id
	Audio.play("quest_new")
	toast.emit("New quest: " + QuestDB.ALL[id].title, "quest")
	_skip_won.call_deferred(id)
	quest_changed.emit(id)


func quest_step(id: String) -> Dictionary:
	return QuestDB.ALL[id].steps[int(s.quests[id].step)]


func event(type: String, id := "any", amount := 1.0) -> void:
	happened.emit(type, id, amount)
	if s.is_empty():
		return
	for q: String in s.quests.keys():
		var st := quest_step(q)
		if st.t != type or (st.id != "any" and st.id != id):
			continue
		if type == "reach" and not playing:
			continue
		s.quests[q].n = float(s.quests[q].n) + amount
		if s.quests[q].n >= st.get("n", 1):
			_advance(q)
		quest_changed.emit(q)


## Medals won before the quest asked for them still count.
func _skip_won(q: String) -> void:
	if s.quests.has(q) and quest_step(q).t == "medal" and s.medals.has(quest_step(q).id):
		_advance(q)
		quest_changed.emit(q)


func _advance(q: String) -> void:
	var def: Dictionary = QuestDB.ALL[q]
	s.quests[q].step = int(s.quests[q].step) + 1
	s.quests[q].n = 0.0
	if int(s.quests[q].step) < def.steps.size():
		var st := quest_step(q)
		# places already visited still need a visit, but found shrines count
		if st.t == "shrine":
			s.quests[q].n = float(s.shrines.size())
		Audio.play("ui_open")
		_skip_won.call_deferred(q)
		return
	s.quests.erase(q)
	s.done.append(q)
	if s.tracked == q:
		s.tracked = ""
	add_coins(def.coins)
	add_xp(def.xp)
	for i: String in def.get("items", {}):
		give(i, def.items[i])
	Audio.play("quest_complete")
	quest_done.emit(q)
	for n: String in def.next:
		var ready_ := true
		for o: String in QuestDB.ALL:
			if n in QuestDB.ALL[o].next and n == "show_day" and not o in s.done:
				ready_ = false
		if ready_:
			start_quest(n)
			if n == "stars":
				s.quests.stars.n = float(s.shrines.size())
	if s.tracked == "" and not s.quests.is_empty():
		s.tracked = s.quests.keys()[0]
	save()


func discover(loc: Dictionary) -> void:
	if not loc.id in s.locations:
		s.locations.append(loc.id)
		add_xp(25)
		Audio.play("discover")
		location_found.emit(loc)
	event("reach", loc.id)
