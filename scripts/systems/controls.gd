class_name Controls
## Input map built in code: keyboard/mouse plus gamepad.

const KEYS := {
	forward = [KEY_W, KEY_UP], back = [KEY_S, KEY_DOWN], left = [KEY_A, KEY_LEFT], right = [KEY_D, KEY_RIGHT], jump = [KEY_SPACE], sprint = [KEY_SHIFT], interact = [KEY_E], care = [KEY_F], whistle = [KEY_Q],
	map = [KEY_M], journal = [KEY_J], inventory = [KEY_I], horse_menu = [KEY_H], stable_menu = [KEY_K], pause = [KEY_ESCAPE], trick_1 = [KEY_1], trick_2 = [KEY_2], trick_3 = [KEY_3], trick_4 = [KEY_4], photo = [KEY_F2],
}
const PAD := {jump = JOY_BUTTON_A, interact = JOY_BUTTON_X, care = JOY_BUTTON_Y, whistle = JOY_BUTTON_DPAD_UP, map = JOY_BUTTON_BACK, pause = JOY_BUTTON_START, sprint = JOY_BUTTON_RIGHT_SHOULDER, journal = JOY_BUTTON_DPAD_RIGHT, horse_menu = JOY_BUTTON_DPAD_LEFT, inventory = JOY_BUTTON_DPAD_DOWN}
const AXES := {forward = [JOY_AXIS_LEFT_Y, -1.0], back = [JOY_AXIS_LEFT_Y, 1.0], left = [JOY_AXIS_LEFT_X, -1.0], right = [JOY_AXIS_LEFT_X, 1.0], look_left = [JOY_AXIS_RIGHT_X, -1.0], look_right = [JOY_AXIS_RIGHT_X, 1.0], look_up = [JOY_AXIS_RIGHT_Y, -1.0], look_down = [JOY_AXIS_RIGHT_Y, 1.0]}


static func setup() -> void:
	for a: String in KEYS.keys() + AXES.keys():
		if not InputMap.has_action(a):
			InputMap.add_action(a, 0.3)
	for a: String in KEYS:
		for k: Key in KEYS[a]:
			var e := InputEventKey.new()
			e.physical_keycode = k
			InputMap.action_add_event(a, e)
	for a: String in PAD:
		var e := InputEventJoypadButton.new()
		e.button_index = PAD[a]
		InputMap.action_add_event(a, e)
	for a: String in AXES:
		var e := InputEventJoypadMotion.new()
		e.axis = AXES[a][0]
		e.axis_value = AXES[a][1]
		InputMap.action_add_event(a, e)


static func key(a: String) -> String:
	return OS.get_keycode_string(DisplayServer.keyboard_get_label_from_physical(KEYS[a][0])) if DisplayServer.get_name() != "headless" else OS.get_keycode_string(KEYS[a][0])
