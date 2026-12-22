class_name Dressage
extends RefCounted
## Arena letters and test sheets, in metres from the arena centre (x east, z south; A is at the south end).

# letter, x, z, yaw of the marker (faces inward)
const LETTERS := [["A", 0.0, 30.0, 180], ["K", -10.0, 24.0, 90], ["V", -10.0, 12.0, 90], ["E", -10.0, 0.0, 90], ["S", -10.0, -12.0, 90], ["H", -10.0, -24.0, 90], ["C", 0.0, -30.0, 0], ["M", 10.0, -24.0, -90], ["R", 10.0, -12.0, -90], ["B", 10.0, 0.0, -90], ["P", 10.0, 12.0, -90], ["F", 10.0, 24.0, -90]]
const CENTRE := Vector2(-62, 205)

# movement: text, gait (0 = halt and salute), points; ["arc", cx, cz, r, from degrees, sweep degrees] draws a circle part (0 deg = east, positive = towards south)
const TESTS := {
	"dressage_1": [
		["Enter at A in trot, down the centre line to X", 2, [[0, 40], [0, 2]]],
		["Halt at X and salute", 0, []],
		["Trot on. Turn left at C, along to E", 2, [[0, 2], [0, -21], ["arc", -4.5, -21, 4.5, 0, -90], ["arc", -4.5, -21, 4.5, -90, -90], [-9, 0]]],
		["Circle left, twenty metres, from E", 2, [["arc", 0, 0, 9, 180, -360]]],
		["Canter on through the corners to B", 3, [[-9, 0], [-9, 20], ["arc", -2.5, 20, 6.5, 180, -90], [2.5, 26.5], ["arc", 2.5, 20, 6.5, 90, -90], [9, 0]]],
		["Circle left in canter from B", 3, [["arc", 0, 0, 9, 0, -360]]],
		["Trot from B, round to H", 2, [[9, 0], [9, -20], ["arc", 2.5, -20, 6.5, 0, -90], [-2.5, -26.5], ["arc", -2.5, -20, 6.5, -90, -90]]],
		["Walk across the diagonal, H to F", 1, [[-9, -20], [8.5, 17]]],
		["Trot at F, turn up the centre line at A", 2, [[8.5, 17], ["arc", 4.4, 18.5, 4.4, 0, 180], [0, 2]]],
		["Halt at X and salute", 0, []],
	],
	"dressage_2": [
		["Enter at A in canter, down the centre line to X", 3, [[0, 44], [0, 2]]],
		["Halt at X and salute", 0, []],
		["Trot on. Turn right at C, along to B", 2, [[0, 2], [0, -21], ["arc", 4.5, -21, 4.5, 180, 180], [9, 0]]],
		["Circle right, twelve metres, from B", 2, [["arc", 3, 0, 6, 0, 360]]],
		["Trot on to F and round to A", 2, [[9, 0], [9, 20], ["arc", 3.5, 20, 5.5, 0, 90], [0, 25.5]]],
		["Serpentine of three loops, A to C", 2, [[0, 25.5], ["arc", 0, 17, 8.5, 90, 180], ["arc", 0, 0, 8.5, 90, -180], ["arc", 0, -17, 8.5, 90, 180]]],
		["Canter from C, round to B", 3, [[0, -25.5], ["arc", 3.5, -20, 5.5, -90, 90], [9, 0]]],
		["Circle right, sixteen metres, in canter", 3, [["arc", 1, 0, 8, 0, 360]]],
		["Trot at B, then walk the diagonal F to H", 1, [[9, 0], [9, 13], ["arc", 5.0, 13, 4.0, 0, 125], [-8.5, -13]]],
		["Trot at H, turn right up the centre line at C", 2, [[-8.5, -13], [-8.5, -21], ["arc", -4.25, -21, 4.25, 180, 180], [0, -2]]],
		["Halt at X and salute", 0, []],
	],
}


static func path(pts: Array) -> PackedVector2Array:
	var o := PackedVector2Array()
	for p: Array in pts:
		if p[0] is String:
			var n := maxi(6, int(absf(p[5]) / 8.0))
			for i in n + 1:
				var a := deg_to_rad(p[4] + p[5] * i / n)
				_push(o, Vector2(p[1] + cos(a) * p[3], p[2] + sin(a) * p[3]))
		else:
			_push(o, Vector2(p[0], p[1]))
	var fine := PackedVector2Array()
	for i in o.size() - 1:
		var n := maxi(1, roundi(o[i].distance_to(o[i + 1]) / 0.8))
		for k in n:
			fine.append(CENTRE + o[i].lerp(o[i + 1], float(k) / n))
	fine.append(CENTRE + o[o.size() - 1])
	return fine


static func _push(o: PackedVector2Array, p: Vector2) -> void:
	if o.is_empty() or o[o.size() - 1].distance_to(p) > 0.05:
		o.append(p)
