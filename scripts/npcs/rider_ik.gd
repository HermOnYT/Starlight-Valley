class_name RiderIK
extends SkeletonModifier3D
## Keeps the rider's boots in the stirrups and hands on the reins, whatever the breed's width.

var foot_l := Vector3.ZERO ## world-space targets
var foot_r := Vector3.ZERO
var hand_l := Vector3.ZERO
var hand_r := Vector3.ZERO
var hand_weight := 1.0
var knee_out := 0.55
var fingers := {} ## solved finger positions in skeleton space
var foot_basis := Basis.IDENTITY ## world orientation that keeps soles level with the horse


func _process_modification_with_delta(_delta: float) -> void:
	var sk := get_skeleton()
	var inv := sk.global_transform.affine_inverse()
	var fwd := Vector3(0, 0, 1)
	for s in ["L", "R"]:
		var x := 1.0 if s == "L" else -1.0
		var ft := inv * (foot_l if s == "L" else foot_r)
		_two_bone(sk, "thigh" + s, "shin" + s, "foot" + s, ft + Vector3(0.0, 0.085, -0.07), (fwd * 1.0 + Vector3(x * knee_out, 0.1, 0)).normalized(), 1.0)
		var b := sk.find_bone("foot" + s)
		var g := sk.get_bone_global_pose(b)
		var rest := sk.get_bone_global_rest(b).basis
		g.basis = (inv.basis * foot_basis).orthonormalized() * Basis(Vector3.UP, x * 0.22) * Basis(Vector3.RIGHT, -0.16) * rest
		sk.set_bone_global_pose(b, g)
		if hand_weight > 0.01:
			var ht := inv * (hand_l if s == "L" else hand_r)
			_two_bone(sk, "upperarm" + s, "forearm" + s, "hand" + s, ht, Vector3(x * 0.35, -1.0, -0.55).normalized(), hand_weight)
		fingers[s] = sk.get_bone_global_pose(sk.find_bone("fingers" + s)).origin


func _two_bone(sk: Skeleton3D, a: String, b: String, c: String, target: Vector3, pole: Vector3, w: float) -> void:
	var ia := sk.find_bone(a)
	var ib := sk.find_bone(b)
	var ic := sk.find_bone(c)
	var ga := sk.get_bone_global_pose(ia)
	var gb := sk.get_bone_global_pose(ib)
	var gc := sk.get_bone_global_pose(ic)
	target = gc.origin.lerp(target, w)
	var l1 := ga.origin.distance_to(gb.origin)
	var l2 := gb.origin.distance_to(gc.origin)
	var d := target - ga.origin
	var len_ := clampf(d.length(), 0.08, (l1 + l2) * 0.999)
	d = d.normalized()
	var side := (pole - d * pole.dot(d)).normalized()
	var ca := clampf((l1 * l1 + len_ * len_ - l2 * l2) / (2.0 * l1 * len_), -1.0, 1.0)
	var knee := ga.origin + d * l1 * ca + side * l1 * sqrt(1.0 - ca * ca)
	var end := ga.origin + d * len_
	var hand_basis := gc.basis
	ga.basis = Basis(_arc((gb.origin - ga.origin).normalized(), (knee - ga.origin).normalized())) * ga.basis
	sk.set_bone_global_pose(ia, ga)
	gb = sk.get_bone_global_pose(ib)
	gc = sk.get_bone_global_pose(ic)
	gb.basis = Basis(_arc((gc.origin - gb.origin).normalized(), (end - gb.origin).normalized())) * gb.basis
	sk.set_bone_global_pose(ib, gb)
	gc = sk.get_bone_global_pose(ic)
	gc.basis = hand_basis
	sk.set_bone_global_pose(ic, gc)


static func _arc(from: Vector3, to: Vector3) -> Quaternion:
	if from.dot(to) > 0.99999:
		return Quaternion.IDENTITY
	return Quaternion(from, to)
