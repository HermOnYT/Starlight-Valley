extends Node
## Pooled sound effects, crossfading music and region ambience.

const GAIN := {snort = -2, eat_crunch = -2, pole_knock = -2, step_hard = -4, whinny = -4, splash_big = -4, jump_takeoff = -4, gate_open = -4, level_up = -4, crowd_applause = -4, nicker = -5, tack_creak = -5, step_grass = -6,
	hoofpick = -6, quest_complete = -6, countdown_go = -6, bell = -6, bond_up = -7, chew = -8, discover = -8, water_pour = -9, quest_new = -9, countdown_tick = -9, breath = -10, brush = -12, ui_click = -12, coin = -12, ui_open = -13, ui_close = -13, ui_error = -13, tack_jingle = -14, ui_hover = -19}
const AMB := {meadow_day = -6, night_crickets = -7, forest = -5, wind_highland = -5, ocean_waves = -4, stream = -5, stable_interior = -11}
var _sets := {}
var _pool: Array[AudioStreamPlayer] = []
var _pool3: Array[AudioStreamPlayer3D] = []
var _i := 0
var _j := 0
var _music: Array[AudioStreamPlayer] = []
var _track := ""
var _amb := {}
var _want := {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for f in ResourceLoader.list_directory("res://assets/audio/sfx"):
		var n := f.get_basename()
		var key := n
		if n.get_slice("_", n.get_slice_count("_") - 1).is_valid_int():
			key = n.substr(0, n.rfind("_"))
		if not _sets.has(key):
			_sets[key] = []
		_sets[key].append(load("res://assets/audio/sfx/" + f))
	for k in 14:
		var p := AudioStreamPlayer.new()
		p.bus = "SFX"
		add_child(p)
		_pool.append(p)
	for k in 28:
		var p := AudioStreamPlayer3D.new()
		p.bus = "SFX"
		p.unit_size = 7.0
		p.max_distance = 70.0
		p.panning_strength = 0.7
		add_child(p)
		_pool3.append(p)
	for k in 2:
		var p := AudioStreamPlayer.new()
		p.bus = "Music"
		p.volume_db = -60.0
		add_child(p)
		_music.append(p)
	for a: String in AMB:
		var p := AudioStreamPlayer.new()
		p.bus = "Ambience"
		p.volume_db = -60.0
		p.stream = load("res://assets/audio/amb/%s.ogg" % a)
		add_child(p)
		_amb[a] = p
		_want[a] = 0.0


func _gain(n: String) -> float:
	var short := n.trim_prefix("horse_")
	return GAIN.get(short, 0.0)


func play(n: String, vol := 0.0, pitch := 1.0) -> void:
	if not _sets.has(n):
		push_warning("no sound " + n)
		return
	var p := _pool[_i]
	_i = (_i + 1) % _pool.size()
	p.stream = _sets[n].pick_random()
	p.volume_db = _gain(n) + vol
	p.pitch_scale = pitch
	p.play()


func play_at(n: String, pos: Vector3, vol := 0.0, vary := 0.06) -> void:
	if not _sets.has(n):
		push_warning("no sound " + n)
		return
	var cam := get_viewport().get_camera_3d()
	if cam == null or cam.global_position.distance_squared_to(pos) > 4900.0:
		return
	var p := _pool3[_j]
	_j = (_j + 1) % _pool3.size()
	p.stream = _sets[n].pick_random()
	p.global_position = pos
	p.volume_db = _gain(n) + vol
	p.pitch_scale = 1.0 + randf_range(-vary, vary)
	p.play()


func music(track: String) -> void:
	if track == _track:
		return
	_track = track
	_music.reverse()
	if track:
		_music[0].stream = load("res://assets/audio/music/%s.ogg" % track)
		_music[0].play()


func ambience(levels: Dictionary) -> void:
	for a: String in _want:
		_want[a] = levels.get(a, 0.0)


func _process(delta: float) -> void:
	_music[0].volume_db = move_toward(_music[0].volume_db, -8.0 if _track else -60.0, delta * 22.0)
	_music[1].volume_db = move_toward(_music[1].volume_db, -60.0, delta * 14.0)
	if _music[1].playing and _music[1].volume_db <= -59.0:
		_music[1].stop()
	for a: String in _amb:
		var p: AudioStreamPlayer = _amb[a]
		var v: float = lerpf(db_to_linear(p.volume_db), _want[a] * db_to_linear(AMB[a]), 1.0 - exp(-1.2 * delta))
		p.volume_db = linear_to_db(maxf(v, 0.0005))
		if v > 0.004 and not p.playing:
			p.play(randf() * p.stream.get_length())
		elif v < 0.002 and p.playing:
			p.stop()
