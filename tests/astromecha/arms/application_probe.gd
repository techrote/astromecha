extends Node
## Integrated native application loop through ordinary keyboard/mouse events.
## This is synthetic native input evidence; recorded browser input is separate.

const SERIAL = preload("res://scenes/astromecha/lab_observer.gd")
var app: Node3D
var cases: Array[Dictionary] = []
var samples: Array[Dictionary] = []
var failures: int = 0
var report_path: String = "user://arm-application.json"
var tick_index: int = 0
var stage: String = "entry"

func run(application: Node3D) -> void:
	app = application
	for argument: String in OS.get_cmdline_user_args():
		if argument.begins_with("--report="):
			report_path = argument.trim_prefix("--report=")
	_exercise.call_deferred()

func _check(label: String, condition: bool, measured: Variant = null) -> void:
	cases.append({"case": label, "pass": condition, "measured": SERIAL.serial_mechanics(measured)})
	if not condition:
		failures += 1
		push_error("ARM_APPLICATION " + label + " / " + str(measured))

func _key(code: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func _press(code: Key) -> void:
	_key(code, true)
	_key(code, false)

func _ticks(count: int) -> void:
	for _tick in range(count):
		await get_tree().physics_frame
		tick_index += 1
		if is_instance_valid(app.ship) and not app.physical_arms.is_empty() and tick_index % 3 == 0:
			samples.append({"tick": Engine.get_physics_frames(), "test_tick": tick_index, "stage": stage,
				"mechanics": SERIAL.serial_mechanics(app.get_arm_physics_observation()),
				"controls": SERIAL.serial_mechanics(app.arm_controls.snapshot())})

func _aim_at_surface() -> void:
	var camera: Camera3D = app.rig.get_camera()
	var target: Vector3 = app.get_arm_course_observation().surface_world_m
	var desired: Vector2 = camera.unproject_position(target)
	# A headless display cannot capture a physical pointer. Exercise the normal
	# mouse-delta adapter here; actual capture and trusted movement are qualified
	# in the recorded browser campaign. This writes no physical body state.
	app.rig._accumulate_mouse_motion((desired - app.rig._aim_screen()) / float(app.rig.settings.mouse_sensitivity))

func _exercise() -> void:
	await _ticks(10)
	_check("ordinary application and pinned backend", app.backend_valid and PhysicsServer3D.get_class() == "RapierPhysicsServer3D")
	_check("ordinary flight remains arm free", app.physical_arms.is_empty() and absf(app.ship.mass - 14000.0) < 0.1)
	_press(KEY_BACKSLASH)
	await _ticks(30)
	_check("ordinary Backslash enters explicit arm course", app.physical_arms.size() == 1 and app.physical_grips.size() == 1)
	if app.physical_arms.size() != 1:
		_finish()
		return
	var arm: Node3D = app.physical_arms[0]
	var grip: Node3D = app.physical_grips[0]
	var aggregate: Dictionary = arm.assembly_snapshot()
	_check("heavy assembly retains fourteen tonnes", absf(float(aggregate.total_mass_kg) - 14000.0) < 0.1, aggregate.total_mass_kg)
	_check("residual hull mass excludes physical links", absf(app.ship.mass - 12800.0) < 0.1, app.ship.mass)
	_check("real arm colliders remain enabled", arm.get_bodies().all(func(body: RigidBody3D) -> bool: return body.collision_mask & 2 != 0 and body.get_shape_owners().size() > 0))
	_check("course starts in manual flight", app.ship.flight_mode == "manual")
	_press(KEY_U)
	await _ticks(3)
	_aim_at_surface()
	_press(KEY_I)
	stage = "reach"
	await _ticks(120)
	_check("ordinary reach request admitted", arm.state == "reaching", app.arm_controls.snapshot())
	stage = "main_burn"
	_key(KEY_W, true)
	await _ticks(18)
	_key(KEY_W, false)
	_press(KEY_X)
	await _ticks(15)
	var burn_speed: float = app.ship.linear_velocity.length()
	_check("finite engines establish approach momentum", burn_speed > 0.2, burn_speed)
	stage = "retrograde"
	_key(KEY_B, true)
	for _tick in range(300):
		await _ticks(1)
		if app.ship.linear_velocity.length() < 0.18:
			break
	_key(KEY_B, false)
	await _ticks(8)
	_check("retrograde burn sheds approach speed", app.ship.linear_velocity.length() < burn_speed * 0.65, app.ship.linear_velocity.length())
	stage = "contact"
	var contact_seen: bool = false
	var acquired: bool = false
	for _tick in range(3000):
		await _ticks(1)
		var state: Dictionary = arm.snapshot()
		contact_seen = contact_seen or int(state.contact_count) > 0
		if bool(grip.candidate.get("available", false)) and (contact_seen or float(grip.candidate.get("distance_m", 1.0)) < 0.015):
			_press(KEY_O)
			await _ticks(3)
			acquired = grip.active
			if acquired:
				break
		if _tick % 18 == 0:
			_key(KEY_Z, app.ship.linear_velocity.length() < 0.15 and not contact_seen)
		elif _tick % 18 == 6:
			_key(KEY_Z, false)
	_key(KEY_Z, false)
	_check("actual arm environment contact observed", contact_seen, arm.snapshot())
	_check("ordinary O acquires bounded physical grip", acquired, grip.snapshot())
	if acquired:
		stage = "hold"
		await _ticks(240)
		_check("unpowered grip holds for four seconds", grip.active and app.rig.main_throttle == 0.0, grip.snapshot())
		var before_pull: Vector3 = app.ship.global_position
		stage = "pull"
		_key(KEY_BRACKETLEFT, true)
		await _ticks(90)
		_key(KEY_BRACKETLEFT, false)
		_check("pull moves hull through physical reaction", app.ship.global_position.distance_to(before_pull) > 0.04, app.ship.global_position.distance_to(before_pull))
		_check("grip retained during pull", grip.active, grip.snapshot())
		stage = "push"
		_key(KEY_BRACKETRIGHT, true)
		var outward_speed: float = 0.0
		for _tick in range(480):
			await _ticks(1)
			var normal: Vector3 = app.get_arm_course_observation().normal_world
			outward_speed = (app.ship.linear_velocity - app.arm_course_target.linear_velocity).dot(normal)
			if outward_speed >= 0.06 or not grip.active:
				break
		_key(KEY_BRACKETRIGHT, false)
		_check("grip retained during powered extension", grip.active, grip.snapshot())
		_check("extension creates actual outward relative momentum", outward_speed >= 0.06, outward_speed)
		stage = "release"
		_press(KEY_O)
		await _ticks(3)
		_check("ordinary O releases", not grip.active)
		var released_position: Vector3 = app.ship.global_position
		await _ticks(180)
		_check("released body travels with generated momentum", app.ship.global_position.distance_to(released_position) > 0.03, app.ship.global_position.distance_to(released_position))
		_check("release remains released without thrust", not grip.active and app.rig.main_throttle == 0.0)
	stage = "reset"
	var old_ids: Array[int] = []
	for body: RigidBody3D in arm.get_bodies():
		old_ids.append(body.get_instance_id())
	var previous_generation: int = app.spawn_generation
	_press(KEY_BACKSLASH)
	await _ticks(8)
	_check("explicit reset advances generation", app.spawn_generation == previous_generation + 1)
	_check("old physical links retired", old_ids.all(func(identity: int) -> bool: return not is_instance_id_valid(identity)))
	_check("fresh grip has no inherited attachment", not app.physical_grips[0].active and app.physical_grips[0].acquisition_count == 0)
	_finish()

func _finish() -> void:
	var report: Dictionary = {"schema": 1, "suite": "arm_application", "backend_3d": PhysicsServer3D.get_class(),
		"rapier_version": str(PhysicsServer3D.call("get_version")), "engine": Engine.get_version_info().string,
		"checks": cases.size(), "failures": failures, "cases": cases, "samples": samples,
		"is_exported": not OS.has_feature("editor"), "evidence": "integrated_native_keyboard_and_aim_adapter_route",
		"headless_aim_adapter": true, "actual_pointer_capture": "qualified_separately_in_browser", "owner_acceptance": false}
	var file := FileAccess.open(report_path, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(report) + "\n")
	report.erase("samples")
	report["report"] = report_path
	print("ASTROMECHA_ARM_APPLICATION_RESULT ", JSON.stringify(report))
	get_tree().quit(0 if failures == 0 else 1)
