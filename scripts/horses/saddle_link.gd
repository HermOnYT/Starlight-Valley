class_name SaddleLink
extends Node3D
## Glues a HumanVisual to a HorseVisual: seat, stirrups, hands and two sagging reins.

var horse: HorseVisual
var rider: HumanVisual
var lean := 0.0
var _mesh := ImmediateMesh.new()
var _mat := StandardMaterial3D.new()
const HIP_HEIGHT := 0.93


func _init(h: HorseVisual, r: HumanVisual) -> void:
	horse = h
	rider = r


func _ready() -> void:
	top_level = true
	global_transform = Transform3D.IDENTITY
	var mi := MeshInstance3D.new()
	mi.mesh = _mesh
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	mi.extra_cull_margin = 4.0
	add_child(mi)
	_mat.albedo_color = Color("3a2014")
	_mat.roughness = 0.5
	_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	process_priority = 50


func _process(delta: float) -> void:
	if horse.skeleton and rider.ik.active:
		update(delta)


## Call after the horse has moved; places the rider root so the pelvis rests in the saddle.
func update(delta: float) -> void:
	rider.global_transform = seat_transform()
	var hb := horse.global_transform.basis.orthonormalized()
	var ik := rider.ik
	ik.active = true
	ik.foot_basis = hb
	ik.knee_out = clampf((float(horse.info.markers.barrel) - 0.24) * 9.0, 0.5, 1.5)
	ik.foot_l = horse.marker("stirrup_l", "chest")
	ik.foot_r = horse.marker("stirrup_r", "chest")
	var wither := horse.marker("withers", "chest")
	var neck: Vector3 = horse.bone_xform("neck2") * (HorseVisual._v3(horse.info.markers.neck_mid))
	var fwd: Vector3 = neck - wither
	fwd.y *= 0.35
	fwd = fwd.normalized()
	var base: Vector3 = wither + fwd * 0.10 * horse.info.scale + Vector3.UP * 0.17
	ik.hand_l = base + hb.x * 0.085
	ik.hand_r = base - hb.x * 0.085
	_draw_reins()


## Where the rider's root belongs so the pelvis rests in the saddle.
func seat_transform() -> Transform3D:
	var b := horse.bone_xform("chest")
	var up := b.basis.y.normalized()
	var seat := horse.marker("seat", "chest")
	# the rider keeps their own balance: only part of the trunk's pitch reaches the pelvis
	var hb := horse.global_transform.basis.orthonormalized()
	var tb := b.basis.orthonormalized()
	var basis_ := Basis(hb.get_rotation_quaternion().slerp(tb.get_rotation_quaternion(), 0.45))
	basis_ = Basis(basis_.z, -lean * 0.10) * basis_
	var h := HIP_HEIGHT * float(rider.look.height)
	return Transform3D(basis_.scaled(Vector3.ONE * float(rider.look.height)), seat + up * 0.075 - basis_.y * h)


func _draw_reins() -> void:
	_mesh.clear_surfaces()
	if not horse.part("Bridle").visible:
		return
	_mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLES, _mat)
	var side := horse.global_basis.x.normalized()
	for s in [1.0, -1.0]:
		var hand: Vector3 = rider.hand_pos("L" if s > 0 else "R")
		var bit := horse.marker("bit_l" if s > 0 else "bit_r", "head")
		var mid: Vector3 = hand.lerp(bit, 0.45) + side * s * 0.06 + Vector3.DOWN * 0.05
		_ribbon([hand, mid, bit], 12, side * s)
		# the loop hanging between the hands and the withers
		_ribbon([hand, hand.lerp(horse.marker("withers", "chest"), 0.6) + side * s * 0.10 + Vector3.DOWN * 0.16, horse.marker("withers", "chest") + side * s * 0.03 + Vector3.UP * 0.02], 8, side * s)
	_mesh.surface_end()


func _ribbon(p: Array, n: int, side: Vector3) -> void:
	var prev := []
	for i in n + 1:
		var t := float(i) / n
		var q: Vector3 = (p[0] as Vector3).lerp(p[1], t).lerp((p[1] as Vector3).lerp(p[2], t), t)
		var up := Vector3.UP * 0.008
		var cur := [q + up, q - up]
		if i > 0:
			for v in [prev[0], cur[0], prev[1], prev[1], cur[0], cur[1]]:
				_mesh.surface_set_normal(side)
				_mesh.surface_add_vertex(v)
		prev = cur
