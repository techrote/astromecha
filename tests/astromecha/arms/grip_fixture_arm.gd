extends Node3D
## Qualification fixture for the grip contract. This is deliberately a free
## physical pad, not a claim that the articulated arm has been qualified.
var hull: RigidBody3D
var end_effector: RigidBody3D
var pad_local := Vector3(0, 0, -0.32)
var outward_local := Vector3.FORWARD
var gripped: bool = false
var shoulder_offset := Vector3(0, 0, 2.0)

func shoulder_world() -> Vector3:
	return end_effector.global_position + shoulder_offset

func pad_world() -> Vector3:
	return end_effector.global_transform * pad_local

func reach_limit_m() -> float:
	return 5.5

func get_bodies() -> Array[RigidBody3D]:
	return [end_effector]

func set_gripped(value: bool) -> void:
	gripped = value
