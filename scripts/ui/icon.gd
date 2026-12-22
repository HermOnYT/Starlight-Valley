class_name Icon
extends Control
## Small line-and-fill icons drawn in code, so they stay crisp at every size.

var kind := "star"
var color := Color.WHITE


static func make(k: String, s: float, c: Color) -> Icon:
	var i := Icon.new()
	i.kind = k
	i.color = c
	i.custom_minimum_size = Vector2(s, s)
	i.size = Vector2(s, s)
	i.mouse_filter = Control.MOUSE_FILTER_IGNORE
	i.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return i


func set_kind(k: String, c := color) -> void:
	kind = k
	color = c
	queue_redraw()


## Flat glowing star for the 3D world (gates and shrines).
static func star_mesh(r: float, inner: Color, outer: Color) -> Mesh:
	var im := ImmediateMesh.new()
	var pts := star(8, r, r * 0.36, Vector2.ZERO)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.vertex_color_use_as_albedo = true
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	im.surface_begin(Mesh.PRIMITIVE_TRIANGLES, m)
	for i in pts.size():
		for q: Vector2 in [Vector2.ZERO, pts[i], pts[(i + 1) % pts.size()]]:
			im.surface_set_color(inner if q == Vector2.ZERO else outer)
			im.surface_add_vertex(Vector3(q.x, -q.y, 0))
	im.surface_end()
	return im


static func star(n: int, r0: float, r1: float, c: Vector2, rot := -PI / 2) -> PackedVector2Array:
	var p := PackedVector2Array()
	for i in n * 2:
		var r := r0 if i % 2 == 0 else r1
		if n == 8 and i % 4 == 2:
			r = r0 * 0.62
		p.append(c + Vector2.from_angle(rot + PI * i / n) * r)
	return p


func _poly(pts: Array) -> void:
	var p := PackedVector2Array()
	for q: Array in pts:
		p.append(Vector2(q[0], q[1]) * size)
	draw_colored_polygon(p, color)
	p.append(p[0])
	draw_polyline(p, color, 1.0, true)


func _path(pts: Array, w := 0.09) -> void:
	var p := PackedVector2Array()
	for q: Array in pts:
		p.append(Vector2(q[0], q[1]) * size)
	draw_polyline(p, color, w * size.x, true)


func _draw() -> void:
	var s := size.x
	var c := size * 0.5
	match kind:
		"star":
			draw_colored_polygon(star(8, s * 0.5, s * 0.17, c), color)
		"heart":
			var p := PackedVector2Array()
			for i in 40:
				var t := TAU * i / 40.0
				p.append(c + Vector2(16 * pow(sin(t), 3), -(13 * cos(t) - 5 * cos(2 * t) - 2 * cos(3 * t) - cos(4 * t))) * s / 36.0)
			draw_colored_polygon(p, color)
		"coin":
			draw_circle(c, s * 0.46, color, true, -1, true)
			draw_colored_polygon(star(8, s * 0.30, s * 0.11, c), Color(0.25, 0.17, 0.06, 0.75))
		"horse": # horseshoe
			draw_arc(c + Vector2(0, -s * 0.04), s * 0.34, PI * 0.80, PI * 2.20, 30, color, s * 0.17, true)
			for a in [0.95, 1.2, 1.5, 1.8, 2.05]:
				draw_circle(c + Vector2(0, -s * 0.04) + Vector2.from_angle(PI * a) * s * 0.34, s * 0.028, Color(0, 0, 0, 0.45))
		"apple":
			draw_circle(c + Vector2(-s * 0.13, s * 0.08), s * 0.29, color, true, -1, true)
			draw_circle(c + Vector2(s * 0.13, s * 0.08), s * 0.29, color, true, -1, true)
			_path([[0.5, 0.35], [0.52, 0.18], [0.62, 0.07]], 0.07)
		"drop":
			_poly([[0.5, 0.04], [0.68, 0.36], [0.78, 0.58], [0.74, 0.78], [0.6, 0.92], [0.4, 0.92], [0.26, 0.78], [0.22, 0.58], [0.32, 0.36]])
		"brush":
			_poly([[0.12, 0.28], [0.88, 0.28], [0.88, 0.50], [0.12, 0.50]])
			for i in 7:
				_path([[0.17 + i * 0.11, 0.52], [0.17 + i * 0.11, 0.78]], 0.06)
		"hoof":
			_poly([[0.30, 0.18], [0.70, 0.18], [0.88, 0.82], [0.12, 0.82]])
		"bolt":
			_poly([[0.58, 0.04], [0.20, 0.56], [0.46, 0.56], [0.38, 0.96], [0.80, 0.40], [0.53, 0.40]])
		"quest":
			_path([[0.22, 0.12], [0.78, 0.12], [0.78, 0.88], [0.22, 0.88], [0.22, 0.12]], 0.08)
			for y in [0.34, 0.5, 0.66]:
				_path([[0.35, y], [0.65, y]], 0.06)
		"pin":
			draw_circle(c + Vector2(0, -s * 0.12), s * 0.30, color, true, -1, true)
			_poly([[0.26, 0.52], [0.74, 0.52], [0.5, 0.97]])
			draw_circle(c + Vector2(0, -s * 0.12), s * 0.11, Color(0, 0, 0, 0.45), true, -1, true)
		"medal":
			_poly([[0.28, 0.02], [0.45, 0.02], [0.56, 0.42], [0.40, 0.42]])
			_poly([[0.72, 0.02], [0.55, 0.02], [0.44, 0.42], [0.60, 0.42]])
			draw_circle(c + Vector2(0, s * 0.18), s * 0.30, color, true, -1, true)
			draw_colored_polygon(star(8, s * 0.20, s * 0.07, c + Vector2(0, s * 0.18)), Color(0, 0, 0, 0.35))
		"flag":
			_path([[0.24, 0.05], [0.24, 0.97]], 0.08)
			_poly([[0.28, 0.08], [0.88, 0.24], [0.28, 0.50]])
		"bag":
			_poly([[0.16, 0.36], [0.84, 0.36], [0.92, 0.92], [0.08, 0.92]])
			draw_arc(c + Vector2(0, -s * 0.12), s * 0.18, PI, TAU, 16, color, s * 0.08, true)
		"rider":
			draw_circle(c + Vector2(0, -s * 0.18), s * 0.21, color, true, -1, true)
			_poly([[0.14, 0.95], [0.20, 0.70], [0.36, 0.60], [0.64, 0.60], [0.80, 0.70], [0.86, 0.95]])
		"gear":
			draw_colored_polygon(star(8, s * 0.48, s * 0.34, c), color)
			draw_circle(c, s * 0.15, Color(0, 0, 0, 0.5), true, -1, true)
		"barn":
			_poly([[0.5, 0.08], [0.94, 0.42], [0.86, 0.42], [0.86, 0.92], [0.14, 0.92], [0.14, 0.42], [0.06, 0.42]])
			draw_rect(Rect2(s * 0.38, s * 0.56, s * 0.24, s * 0.36), Color(0, 0, 0, 0.4))
		"error":
			_path([[0.2, 0.2], [0.8, 0.8]], 0.12)
			_path([[0.8, 0.2], [0.2, 0.8]], 0.12)
		"check":
			_path([[0.14, 0.54], [0.40, 0.80], [0.88, 0.22]], 0.13)
		"arrow":
			_poly([[0.5, 0.05], [0.86, 0.92], [0.5, 0.70], [0.14, 0.92]])
