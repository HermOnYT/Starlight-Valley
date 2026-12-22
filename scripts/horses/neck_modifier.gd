class_name HorseNeckModifier
extends SkeletonModifier3D
## Procedural life layered over the clips: bends into turns and looks at things.

var turn := 0.0 ## -1..1, positive = left
var look_target := Vector3.INF
var _bend := 0.0
var _yaw := 0.0
var _pitch := 0.0
var head_pose := Transform3D.IDENTITY ## after bending; modifiers are rolled back once the frame is skinned
var _bones: PackedInt32Array


func _process_modification_with_delta(delta: float) -> void:
	var sk := get_skeleton()
	if _bones.is_empty():
		for n in ["neck1", "neck2", "neck3", "neck4", "head"]:
			_bones.append(sk.find_bone(n))
	_bend = lerpf(_bend, turn, 1.0 - exp(-4.0 * delta))
	var want_yaw := 0.0
	var want_pitch := 0.0
	if look_target != Vector3.INF:
		var l := sk.global_transform.affine_inverse() * look_target - sk.get_bone_global_pose(_bones[2]).origin
		want_yaw = clampf(atan2(l.x, l.z), -1.25, 1.25)
		want_pitch = clampf(atan2(l.y - 0.3, Vector2(l.x, l.z).length()), -0.5, 0.35)
	_yaw = lerpf(_yaw, want_yaw, 1.0 - exp(-2.6 * delta))
	_pitch = lerpf(_pitch, want_pitch, 1.0 - exp(-2.6 * delta))
	if absf(_bend) + absf(_yaw) + absf(_pitch) < 0.002:
		head_pose = sk.get_bone_global_pose(_bones[4])
		return
	for i in _bones.size():
		var g := sk.get_bone_global_pose(_bones[i])
		var yaw := _bend * 0.11 + _yaw * (0.2 if i < 4 else 0.25)
		var r := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, -_pitch * 0.16)
		g.basis = r * g.basis
		sk.set_bone_global_pose(_bones[i], g)
	head_pose = sk.get_bone_global_pose(_bones[4])
