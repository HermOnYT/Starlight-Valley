class_name ActivityDB
## Every competition and timed ride. Positions are world x/z; yaw is the direction of travel (0 = south, 90 = east).

const ALL := {
	"jump_1": {name = "Meadow Hop", type = "jump", place = "Main Arena", text = "Six inviting fences around the outside track.", height = 0.62, par = 38.0, coins = 60, xp = 60, start = [-22, 195, 90],
		fences = [[-7, 195, 90, "poles"], [13, 195, 90, "plank"], [36, 207, 0, "poles"], [18, 221, -90, "brush"], [-3, 221, -90, "poles"], [-17, 208, 180, "plank"]]},
	"jump_2": {name = "Valley Classic", type = "jump", place = "Main Arena", text = "Nine fences, a diagonal line and an oxer that rewards courage.", height = 0.86, par = 52.0, coins = 120, xp = 110, level = 3, start = [-22, 195, 90],
		fences = [[-7, 194, 90, "poles"], [13, 194, 90, "plank"], [36, 207, 0, "wall"], [19, 222, -90, "oxer"], [0, 222, -90, "brush"], [-17, 209, 180, "poles"], [5, 206, 62, "plank"], [24, 215, 62, "oxer"], [18, 202, -90, "poles"]]},
	"jump_3": {name = "Starlight Grand Prix", type = "jump", place = "Main Arena", text = "The big one. Tall poles, tight turns and no time to admire the view.", height = 1.08, par = 54.0, coins = 260, xp = 220, level = 6, start = [-22, 195, 90],
		fences = [[-7, 194, 90, "poles"], [13, 194, 90, "oxer"], [36, 207, 0, "wall"], [19, 222, -90, "oxer"], [0, 222, -90, "plank"], [-17, 209, 180, "oxer"], [5, 206, 62, "poles"], [24, 215, 62, "oxer"], [18, 202, -90, "wall"], [-3, 202, -90, "oxer"]]},
	"dressage_1": {name = "Novice Test", type = "dressage", place = "Dressage Arena", text = "Halts, twenty-metre circles and one honest walk. Follow the silver line and keep the pace.", coins = 70, xp = 70},
	"dressage_2": {name = "Elementary Test", type = "dressage", place = "Dressage Arena", text = "Serpentines, smaller circles and quicker changes of pace.", coins = 140, xp = 130, level = 3},
	"xc_1": {name = "Skylark Cross-Country", type = "xc", place = "Skylark Meadow", text = "Nine solid fences and a splash through the pond, over nearly a kilometre of open country.", coins = 160, xp = 150, start = [-25, 306, 80]},
	"trail_forest": {name = "Whisperwood Trail", type = "trail", place = "Emberglade Camp", text = "Twist between the oaks from the camp to the forest gate.", coins = 110, xp = 110, road = "forest", from = [-620, 82], to = [-250, -150], long = true},
	"trail_beach": {name = "Pearlwind Gallop", type = "trail", place = "Saltwhistle Pier", text = "Firm sand, out to the river mouth, round the flag and home again.", coins = 120, xp = 120},
	"trail_highland": {name = "Hawkwatch Climb", type = "trail", place = "Gustcap Windmill", text = "Uphill all the way to the ruin. Save something for the last bend.", coins = 180, xp = 170, level = 4, road = "highland", from = [-152, -200], to = [-320, -740]},
}


static func start_point(id: String) -> Vector3:
	var a: Dictionary = ALL[id]
	match a.type:
		"dressage": return World.at(-62, 246)
		"trail":
			var c := trail_points(id)
			return World.at(c[0].x, c[0].y)
	return World.at(a.start[0], a.start[1])


static func shore(z: float) -> float:
	return 735.0 + 35.0 * sin(z / 170.0 + 1.0) + 14.0 * sin(z / 61.0) + 165.0 * exp(-pow((z + 250.0) / 95.0, 2.0))


static func trail_points(id: String) -> PackedVector2Array:
	var a: Dictionary = ALL[id]
	var o := PackedVector2Array()
	if id == "trail_beach":
		for z in range(60, 300, 8):
			o.append(Vector2(shore(z) - 9.0, z))
		for i in 7: # round the last flag and home along the dunes
			var t := PI * i / 6.0
			o.append(Vector2(shore(300) - 18.0 + cos(t) * 9.0, 300.0 + sin(t) * 9.0))
		for z in range(296, 56, -8):
			o.append(Vector2(shore(z) - 27.0, z))
		return o
	var road: Array = World.data.roads[a.road]
	var i0 := _nearest(road, a.from)
	var i1 := _nearest(road, a.to)
	var st := 1 if i1 >= i0 else -1
	var i := i0
	while i != i1 + st:
		o.append(Vector2(road[i][0], road[i][1]))
		i += st
	return o


static func _nearest(road: Array, p: Array) -> int:
	var b := 0
	var bd := 1e9
	for i in road.size():
		var d: float = Vector2(road[i][0] - p[0], road[i][1] - p[1]).length_squared()
		if d < bd:
			bd = d
			b = i
	return b
