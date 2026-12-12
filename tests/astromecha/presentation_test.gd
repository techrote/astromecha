extends SceneTree

const BODY = preload("res://gameplay/astromecha/flight/mecha_body.gd")
const FIELD = preload("res://gameplay/astromecha/world/asteroid_field.gd")
const RIG = preload("res://presentation/astromecha/player_rig.gd")

var checks: Array[Dictionary] = []
var failures: int = 0

func _initialize() -> void:
	call_deferred("_run")

func _check(label: String, condition: bool, detail: Variant = null) -> void:
	checks.append({"check": label, "pass": condition, "detail": detail})
	if not condition:
		failures += 1
		push_error(label + ": " + str(detail))

func _run() -> void:
	var world := Node3D.new()
	root.add_child(world)
	var field = FIELD.new()
	world.add_child(field)
	field.generate(1701, "sparse")
	var ship = BODY.new()
	ship.configure("industrial")
	ship.position = Vector3(0, 0, 45)
	world.add_child(ship)
	var rig = RIG.new()
	world.add_child(rig)
	rig.setup(ship, field)
	for tick in range(8):
		await physics_frame
	_check("actual Rapier3D", PhysicsServer3D.get_class() == "RapierPhysicsServer3D", PhysicsServer3D.get_class())
	_check("rig has independent camera", rig.get_camera() is Camera3D and rig.get_camera().get_parent() == rig)
	_check("required replaceable hardpoints", rig.artwork.hardpoints.has_all(["tool_muzzle", "tool_mount", "camera_target"]), rig.artwork.hardpoints.keys())
	_check("initial command admitted", bool(rig.last_command_receipt.get("accepted", false)), rig.last_command_receipt)
	_check("initial craft remains stationary", ship.linear_velocity.length() < 0.001, ship.linear_velocity)
	_check("zero requested thrust means no generic exhaust", rig.get_status().get("main_output", -1.0) == 0.0)
	# Screen-space mouse aiming must reach the actual mounted ray, not just a
	# decorative cursor. Exercise two separated points on the visible Anvil.
	rig.settings.mouse_sensitivity = 1.0
	rig.settings.invert_y = false
	var aim_directions: Array[Vector3] = []
	for point in [Vector3(-8.0, 4.0, -140.0), Vector3(8.0, 4.0, -140.0)]:
		rig._reset_steering()
		var cursor_target: Vector2 = rig.camera.unproject_position(point)
		rig._accumulate_mouse_motion(cursor_target - rig._aim_screen())
		rig.tool.tick(1.0 / 60.0, false, rig.camera, rig._aim_screen())
		_check("cursor reaches requested visible asteroid point", rig._aim_screen().distance_to(cursor_target) < 1.0, rig._aim_screen())
		var ray_hit: Dictionary = rig.tool.current_hit
		_check("independent aiming actually resolves mounted asteroid ray", not rig.tool.aim_limited and not ray_hit.is_empty() and ray_hit.get("collider") == field.get_landmarks()[0].body, ray_hit.get("position"))
		if not ray_hit.is_empty():
			var actual: Vector2 = rig.camera.unproject_position(ray_hit.position)
			_check("physical impact marker converges on cursor", actual.distance_to(cursor_target) < 8.0, actual.distance_to(cursor_target))
		aim_directions.append(rig.tool.aim_direction_world)
	_check("two cursor positions produce distinct physical tool directions", aim_directions[0].angle_to(aim_directions[1]) > 0.04)
	_check("aim movement alone leaves native hull unpowered", ship.linear_velocity.length() < 0.001 and ship.angular_velocity.length() < 0.001)
	rig._reset_steering()
	var key := InputEventKey.new()
	key.physical_keycode = KEY_SHIFT
	key.keycode = KEY_SHIFT
	key.pressed = true
	Input.parse_input_event(key.duplicate())
	Input.flush_buffered_events()
	for tick in range(8):
		await physics_frame
	_check("Shift actual input requests main thrust", float(rig.last_command.get("main_throttle", 0.0)) == 1.0, rig.last_command)
	_check("main command produces actual output", float(ship.get_telemetry().main_output) > 0.05, ship.get_telemetry().main_output)
	key.pressed = false
	Input.parse_input_event(key.duplicate())
	Input.flush_buffered_events()
	for tick in range(4):
		await physics_frame
	_check("Shift release removes request", float(rig.last_command.get("main_throttle", -1.0)) == 0.0, rig.last_command)
	var tab := InputEventKey.new()
	tab.physical_keycode = KEY_TAB
	tab.keycode = KEY_TAB
	tab.pressed = true
	Input.parse_input_event(tab.duplicate())
	Input.flush_buffered_events()
	await physics_frame
	_check("Tab event changes actual flight mode", ship.flight_mode == "precision", ship.flight_mode)
	tab.pressed = false
	Input.parse_input_event(tab.duplicate())
	Input.flush_buffered_events()
	rig._set_mode("assisted")
	rig.set_automation_enabled(true)
	ship.submit_command({"main_throttle": 0.0, "brake": true, "sequence": 1000})
	for tick in range(60):
		await physics_frame
	var shots_before: int = rig.tool.shots_fired
	rig.request_fire_at(Vector3(0, 0, -140))
	for tick in range(5):
		await physics_frame
	_check("queued tool fires once on fixed tick", rig.tool.shots_fired == shots_before + 1, rig.tool.shots_fired)
	_check("offset cannon recoil is bounded", ship.angular_velocity.length() > 0.005 and ship.angular_velocity.length() < 0.12, ship.angular_velocity)
	_check("physical muzzle defines firing origin", (rig.tool.last_receipt.get("firing_origin", Vector3.ZERO) as Vector3).distance_to(ship.global_position) > 3.0, rig.tool.last_receipt.get("firing_origin"))
	_check("shot receipt records exact configured recoil", absf((rig.tool.last_receipt.get("shooter_recoil_ns", Vector3.ZERO) as Vector3).length() - float(rig.tool.MODES.impact.impulse_ns)) < 0.01, rig.tool.last_receipt.get("shooter_recoil_ns"))
	_check("tool ray hits curated work asteroid", bool(rig.tool.last_receipt.get("ray_hit", false)), rig.tool.last_receipt.get("reason"))
	_check("widened but bounded physical tool gimbal", rig.tool.max_gimbal_degrees == 35.0)
	var position_before_pause: Vector3 = ship.global_position
	rig._set_menu(true)
	for frame in range(5):
		await process_frame
	_check("console pauses simulation without pose write", paused and ship.global_position.distance_to(position_before_pause) < 0.00001)
	_check("console remains accessible while paused", rig.hud.settings_panel.visible)
	rig._set_menu(false)
	_check("resume restores ordinary simulation", not paused)
	rig.set_automation_enabled(false)
	for tick in range(3):
		await physics_frame
	_check("manual control resumes after automation", bool(rig.last_command_receipt.get("accepted", false)), rig.last_command_receipt)
	rig.main_throttle = 0.7
	_send_key(KEY_B, true)
	for tick in range(3):
		await physics_frame
	_check("B cuts latched throttle while requesting finite brake", rig.main_throttle == 0.0 and float(rig.last_command.main_throttle) == 0.0 and bool(rig.last_command.brake), rig.last_command)
	_send_key(KEY_B, false)
	await physics_frame
	_check("releasing brake never resumes stale throttle", rig.main_throttle == 0.0)
	rig.aim_stick = Vector2(0.5, 0.25)
	_send_key(KEY_C, true)
	await physics_frame
	_send_key(KEY_C, false)
	_check("C centres independent cursor without physical reset", rig.aim_stick == Vector2.ZERO)
	var old_translation_assist: bool = bool(rig.settings.translation_assist)
	_send_key(KEY_F4, true)
	await physics_frame
	_send_key(KEY_F4, false)
	_check("translation assist toggle reaches command path", bool(rig.last_command.translation_assist) != old_translation_assist)
	rig.settings.translation_assist = old_translation_assist
	_send_key(KEY_SHIFT, true)
	rig.main_throttle = 0.8
	rig._handle_focus_loss()
	for tick in range(3):
		await physics_frame
	_check("focus loss neutralises held main and latched throttle", rig.main_throttle == 0.0 and float(rig.last_command.main_throttle) == 0.0 and not bool(rig.get_status().input_armed), rig.last_command)
	_send_key(KEY_SHIFT, false)
	for tick in range(3):
		await physics_frame
	_check("controls rearm after held keys are released", bool(rig.get_status().input_armed))
	_send_key(KEY_SHIFT, true)
	for tick in range(3):
		await physics_frame
	_send_key(KEY_X, true)
	for tick in range(3):
		await physics_frame
	_check("X cuts a still-held main command", float(rig.last_command.main_throttle) == 0.0, rig.last_command)
	_send_key(KEY_X, false)
	for tick in range(3):
		await physics_frame
	_check("cut main stays inhibited until input is released", float(rig.last_command.main_throttle) == 0.0)
	_send_key(KEY_SHIFT, false)
	for tick in range(3):
		await physics_frame
	# Deliberately inject a physical angular impulse, rather than writing angular
	# velocity, to verify that a bad collision cannot spin the view uncontrollably.
	rig.set_automation_enabled(true)
	ship.submit_command({"rotation": Vector3.ZERO, "main_throttle": 0.0, "brake": false, "sequence": 2000})
	ship.apply_torque_impulse(Vector3(0.0, 130000.0, 0.0))
	for tick in range(8):
		await physics_frame
	_check("recovery camera decouples a real physical tumble", bool(rig.get_status().recovery_camera) and ship.angular_velocity.length() > 0.8, ship.angular_velocity)
	var camera_basis_before: Basis = rig.get_camera().global_basis
	for tick in range(45):
		await physics_frame
	var camera_rotation: float = camera_basis_before.get_rotation_quaternion().angle_to(rig.get_camera().global_basis.get_rotation_quaternion())
	_check("tumbling craft does not force nausea-speed chase spin", camera_rotation < 0.3, camera_rotation)
	ship.submit_command({"main_throttle": 0.0, "brake": true, "sequence": 2001})
	for tick in range(540):
		await physics_frame
	_check("finite B recovery restores controllable angular speed", ship.angular_velocity.length() < 0.3, ship.angular_velocity)
	_check("camera leaves recovery mode after finite braking", not bool(rig.get_status().recovery_camera))
	# Owner-feedback regressions: actual W main and Z trim, independent aim
	# and an explicitly held alignment action.
	rig.set_automation_enabled(false)
	rig._set_mode("assisted")
	rig.settings.responsive_rotation = true
	rig.settings.rotation_assist = true
	rig.settings.follow_hull = false
	# Explicitly test the hold contract even if a previous console test persisted
	# the separately qualified optional toggle preference in this user profile.
	rig.settings.alignment_activation = "hold"
	_send_key(KEY_W, true)
	await physics_frame
	await physics_frame
	_check("W requests main thrust in ordinary controls", float(rig.last_command.main_throttle) == 1.0)
	_send_key(KEY_W, false)
	_send_key(KEY_Z, true)
	await physics_frame
	await physics_frame
	_check("Z requests camera-forward trim without main engines", float(rig.last_command.main_throttle) == 0.0 and (ship.global_basis.orthonormalized() * (rig.last_command.translation as Vector3)).dot(-rig._view_frame().z) > 0.8)
	_send_key(KEY_Z, false)
	await physics_frame
	# The old retained heading-control predicates are superseded deliberately:
	# no movement of the aiming mouse is ever admitted as hull rotation.
	rig.settings.mouse_sensitivity = 1.0
	rig.settings.invert_y = false
	for flight_mode in ["manual", "assisted", "precision"]:
		rig._set_mode(flight_mode)
		rig._reset_steering()
		var cursor_before: Vector2 = rig._aim_screen()
		var basis_before: Basis = rig.camera.global_basis
		rig._accumulate_mouse_motion(Vector2(100, 45))
		var cursor_after: Vector2 = rig._aim_screen()
		var command: Dictionary = rig._read_command()
		_check("free mouse moves cursor immediately in " + flight_mode, cursor_after.distance_to(cursor_before + Vector2(100, 45)) < 1.0)
		_check("free mouse supplies zero hull turn in " + flight_mode, (command.rotation as Vector3).length() < 0.000001)
		await physics_frame
		_check("mouse release preserves aim without steering in " + flight_mode, rig._aim_screen().distance_to(cursor_after) < 0.01 and (rig.last_command.rotation as Vector3).length() < 0.000001)
		_check("free aim does not change camera orientation in " + flight_mode, basis_before.get_rotation_quaternion().angle_to(rig.camera.global_basis.get_rotation_quaternion()) < 0.01)
	rig._set_mode("assisted")
	rig._reset_steering()
	rig._accumulate_mouse_motion(Vector2(140, 60))
	_send_key(KEY_F, true)
	var align: Dictionary = rig._read_command()
	_check("explicit F requests finite hull alignment", (align.rotation as Vector3).length() > 0.05 and (align.rotation as Vector3).length() <= 1.001)
	_send_key(KEY_F, false)
	_check("releasing alignment cancels its turn request", (rig._read_command().rotation as Vector3).length() < 0.000001)
	# Mission002 replaces private Euler-yaw storage with a quaternion contract.
	# The original predicate and passing baseline remain at instrumented9cd58a7.
	rig.camera_controller.orbit(Vector2(-140.0, 0.0))
	var orbit_before: Quaternion = rig.camera_controller.orientation
	rig._freelook = false
	rig._update_camera(0.016)
	_check("releasing orbit does not spring back", rig.camera_controller.quaternion_angle(orbit_before, rig.camera_controller.orientation) < 0.000001)
	rig.camera_controller.orbit(Vector2(140.0, 0.0))
	rig._update_camera(0.016)
	rig._reset_steering()
	rig.set_automation_enabled(true)
	# Compare the physical wrench contract, not just presentation sensitivity.
	ship.propulsion.command.rotation = Vector3.UP
	ship.propulsion.command.brake = false
	ship.propulsion.command.responsive_rotation = false
	var old_torque: float = ship.propulsion._rotation_request(Vector3.ZERO, 1.0).y
	ship.propulsion.command.responsive_rotation = true
	var new_torque: float = ship.propulsion._rotation_request(Vector3.ZERO, 1.0).y
	_check("responsive turn requests more finite physical torque", new_torque > old_torque * 3.0 and new_torque < float(ship.inertia.y) * 0.50, [old_torque, new_torque])
	ship.submit_command({"sequence": 1000000, "rotation": Vector3.ZERO, "main_throttle": 0.0, "brake": false})
	# Pure roll should not roll the chase reference. A real impulse changes the hull.
	var initial_frame: Basis = rig._camera_reference_basis
	var old_hull: Basis = ship.global_basis
	ship.apply_torque_impulse(old_hull.z * 26000.0)
	for tick in range(30):
		await physics_frame
	_check("physical roll changes hull but not chase roll", old_hull.get_rotation_quaternion().angle_to(ship.global_basis.get_rotation_quaternion()) > 0.05 and initial_frame.get_rotation_quaternion().angle_to(rig._camera_reference_basis.get_rotation_quaternion()) < 0.01)
	var prior_hull: Basis = ship.global_basis
	var prior_view: Basis = rig.camera.global_basis
	ship.apply_torque_impulse(prior_hull.y * 16000.0)
	for tick in range(30):
		await physics_frame
	_check("physical yaw and recoil cannot drag the independent camera", prior_hull.get_rotation_quaternion().angle_to(ship.global_basis.get_rotation_quaternion()) > 0.03 and prior_view.get_rotation_quaternion().angle_to(rig.camera.global_basis.get_rotation_quaternion()) < 0.01)
	# Out-of-arc input cannot fire a misleading off-cursor shot or produce recoil.
	rig.tool.cooldown_s = 0.0
	var shots_before_limit: int = rig.tool.shots_fired
	rig.tool.aim_override_enabled = true
	rig.tool.aim_override_world = ship.global_position + ship.global_basis.x * 100.0
	rig.tool.tick(1.0 / 60.0, true, rig.camera, rig._aim_screen())
	_check("out-of-arc fire is refused", rig.tool.aim_limited and rig.tool.shots_fired == shots_before_limit)
	rig.tool.aim_override_enabled = false
	var camera_local: Vector3 = rig._camera_reference_basis.transposed() * (rig.camera.global_position - ship.get_global_transform_interpolated().origin)
	_check("chase is centered horizontally in its reference frame", absf(camera_local.x) < 0.1, camera_local)
	var report: Dictionary = {"suite": "ASTROMECHA presentation and actual input smoke", "engine": Engine.get_version_info(),
		"backend": PhysicsServer3D.get_class(), "checks": checks.size(), "assertions": checks, "failures": failures,
		"qualification_boundary": "Scripted input and integration; no human feel or physical owner GPU performance claim."}
	print("ASTROMECHA_PRESENTATION_RESULT " + JSON.stringify(report))
	world.queue_free()
	await process_frame
	quit(0 if failures == 0 else 1)

func _send_key(key: Key, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = key
	event.keycode = key
	event.pressed = pressed
	Input.parse_input_event(event)
	Input.flush_buffered_events()
