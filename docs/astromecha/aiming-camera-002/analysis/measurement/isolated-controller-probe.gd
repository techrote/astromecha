extends SceneTree

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var body := RigidBody3D.new()
	root.add_child(body)
	var rig: Node3D = load("res://tests/astromecha/rejected_player_rig_7113d0ad.gd").new()
	# Add before assigning ship: no historical application setup or live controls.
	root.add_child(rig)
	rig.ship = body
	var rows: Array = []
	for mode: String in ["manual", "assisted", "precision"]:
		rig.mode = mode
		rig._reset_steering()
		rig._accumulate_mouse_motion(Vector2(80.0, 0.0))
		var command: Dictionary = rig._read_command()
		var after: Dictionary = rig._read_command()
		rows.append({"mode": mode, "input_relative": [80.0, 0.0],
			"requested_rotation": _v(command.rotation),
			"following_no_input_rotation": _v(after.rotation),
			"aim_cursor": [rig.aim_stick.x, rig.aim_stick.y],
			"heading_goal": _v(rig._heading_goal),
			"body_quaternion": [0, 0, 0, 1],
			"source_coupling_detected": command.rotation.length() > 0.1})
	var report := {"schema": 1, "source_commit": "7113d0ad4093291851ba0555b0d46bc0d70c9896",
		"source_tree": "4e3abb250ad362e5bcf3747389ebeb09d7622503",
		"controller_sha256": "e6a37f86b8c8c8b7fae025869e2997db2a4a367a42ec9125b35c46c84ed4b3b1",
		"engine": Engine.get_version_info(), "backend": PhysicsServer3D.get_class(),
		"qualification_boundary": "Unchanged historical controller functions on an identity test body; direct test calls, no physics stepping, no input event delivery, no browser execution or camera response measurement.",
		"rows": rows}
	var file := FileAccess.open("/workspace/scratch/f88da66b2bd1/evidence/historical/rejected-coupled-7113d0ad/isolated-controller-results.json", FileAccess.WRITE)
	file.store_string(JSON.stringify(report, "  ") + "\n")
	print(JSON.stringify(report))
	rig.free()
	body.free()
	quit()

func _v(value: Vector3) -> Array:
	return [value.x, value.y, value.z]
