extends SceneTree
## Actual Rapier and ordinary keyboard input, plus pure wrench/intent checks.
const SYSTEM = preload("res://gameplay/astromecha/flight/thruster_system.gd")
const PROFILES = preload("res://gameplay/astromecha/flight/handling_profiles.gd")
const MANAGEMENT = preload("res://gameplay/astromecha/flight/propulsion_management.gd")
var checks: Array[Dictionary] = []
var failures: int = 0
var metrics: Dictionary = {}

func _initialize() -> void:
	_run.call_deferred()

func check(label: String, passed: bool, measured: Variant = null) -> void:
	checks.append({"case": label, "pass": passed, "measured": measured})
	if not passed:
		failures += 1
		push_error("ASTROMECHA_ESDF " + label + " / " + str(measured))

func key(code: Key, down: bool, echo: bool = false) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = down
	event.echo = echo
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func tap(code: Key) -> void:
	key(code, true)
	key(code, false)

func ticks(count: int) -> void:
	for index in range(count):
		await physics_frame

func command(translation: Vector3, rotation: Vector3, assist: bool = false, brake: bool = false) -> Dictionary:
	return {"translation": translation, "rotation": rotation, "main_throttle": 0.0,
		"brake": brake, "translation_assist": assist, "rotation_assist": true,
		"responsive_rotation": true, "constrained_propulsion": true}

func pure_tests() -> void:
	var pilot = MANAGEMENT.new()
	check("initial standby and retained setpoint", not pilot.engaged and is_equal_approx(pilot.setpoint, 0.5))
	pilot.adjust(0.2)
	check("standby adjustment", is_equal_approx(pilot.setpoint, 0.7) and pilot.effective() == 0.0)
	pilot.toggle(false, false)
	check("explicit engagement", pilot.engaged and is_equal_approx(pilot.effective(), 0.7))
	pilot.cut("test focus")
	check("cut retains setpoint and requires new engagement", not pilot.engaged and is_equal_approx(pilot.setpoint, 0.7))
	check("misaligned retrograde engagement rejected", not pilot.toggle(true, false) and not pilot.engaged)
	check("aligned retrograde engagement admitted", pilot.toggle(true, true) and pilot.retrograde_burn)
	pilot.adjust(20.0)
	check("setpoint bounded", pilot.setpoint == 1.0)
	pilot.adjust(-20.0)
	check("setpoint bounded below", pilot.setpoint == 0.0)
	var repeatable = MANAGEMENT.new()
	repeatable.tap_adjust(1)
	check("fresh E is exactly one tap step", is_equal_approx(repeatable.setpoint, 0.525))
	for tick in range(12):
		repeatable.hold_adjust(1, 1.0 / 60.0)
	check("short physical E hold remains exactly the fresh tap", absf(repeatable.setpoint - 0.525) < 0.000001)
	check("raw held time remains distinct from adjusting time", absf(repeatable.observation().adjustment.up_s - 0.2) < 0.000001 and repeatable.observation().adjustment.up_adjusting_s < 0.000001)
	for tick in range(18):
		repeatable.hold_adjust(1, 1.0 / 60.0)
	check("held E integrates physical time after intentional hold onset", absf(repeatable.setpoint - 0.63) < 0.000001)
	repeatable.tap_adjust(-1)
	for tick in range(30):
		repeatable.hold_adjust(-1, 1.0 / 60.0)
	check("equal held D returns retained setpoint", absf(repeatable.setpoint - 0.5) < 0.000001)
	var receipt: Dictionary = repeatable.observation().adjustment
	check("adjustment receipt counts admitted taps and physical ticks", receipt.sequence == 2 and receipt.up_ticks == 30 and receipt.down_ticks == 30 and receipt.up_taps == 1 and receipt.down_taps == 1)
	check("adjustment receipt identifies explicit hold-onset semantics", receipt.schema == 2 and is_equal_approx(receipt.hold_onset_s, 0.2) and absf(receipt.down_adjusting_s - 0.3) < 0.000001)
	repeatable.hold_adjust(0, 1.0 / 60.0)
	repeatable.tap_adjust(1)
	for tick in range(12):
		repeatable.hold_adjust(1, 1.0 / 60.0)
	check("release and fresh E reset intentional hold onset", absf(repeatable.setpoint - 0.525) < 0.000001)
	for tick in range(12):
		repeatable.hold_adjust(-1, 1.0 / 60.0)
	check("held direction reversal resets onset before continuous adjustment", absf(repeatable.setpoint - 0.525) < 0.000001)
	repeatable.tap_adjust(-1)
	for tick in range(12):
		repeatable.hold_adjust(-1, 1.0 / 60.0)
	check("short physical D hold remains exactly the fresh tap", absf(repeatable.setpoint - 0.5) < 0.000001)
	for profile_id in PROFILES.ids():
		var model = SYSTEM.new()
		check(profile_id + " configured", model.configure(profile_id))
		model.set_mode("assisted")
		model.command = command(Vector3.BACK, Vector3.ZERO, true, true)
		model.command.main_throttle = 0.6
		var result: Dictionary = model.step(1.0 / 60.0, Vector3(0.0, 0.0, -12.0), Vector3.ZERO)
		check(profile_id + " no universal brake or direct axial RCS", (result.requested_rcs_force_n as Vector3).length() < 0.01 and absf(float(result.main_demand) - 0.6) < 0.0001)
		model.command = command(Vector3.ZERO, Vector3.ZERO, true)
		result = model.step(1.0 / 60.0, Vector3(4.0, -3.0, 12.0), Vector3.ZERO)
		var force: Vector3 = result.requested_rcs_force_n
		check(profile_id + " lateral/vertical damping only", force.x < 0.0 and force.y > 0.0 and absf(force.z) < 0.001, str(force))
		model.set_mode("acro")
		model.command = command(Vector3.ZERO, Vector3.ZERO)
		result = model.step(1.0 / 60.0, Vector3(4.0, -3.0, 12.0), Vector3(0.3, -0.2, 0.25))
		check(profile_id + " acro translation coasts", (result.requested_rcs_force_n as Vector3).length() < 0.001)
		check(profile_id + " rate release requests opposing finite torque", (result.requested_torque_nm as Vector3).dot(Vector3(0.3, -0.2, 0.25)) < 0.0)
		model.set_mode("manual")
		result = model.step(1.0 / 60.0, Vector3.ZERO, Vector3(0.3, -0.2, 0.25))
		check(profile_id + " raw manual release requests no torque", (result.requested_torque_nm as Vector3).length() < 0.001)
		for demand in [Vector3.RIGHT, Vector3.UP, Vector3.BACK, Vector3(0.8, -0.6, 0.7)]:
			model.command = command(Vector3(0.5, -0.6, 1.0), demand)
			for tick in range(90):
				result = model.step(1.0 / 60.0, Vector3.ZERO, Vector3.ZERO)
			var torque: Vector3 = result.torque_nm
			var commanded: Vector3 = result.commanded_rcs_force_n
			var delivered: Vector3 = result.delivered_rcs_force_n
			check(profile_id + " longitudinal commanded force balances " + str(demand), absf(commanded.z) < 0.05, str(commanded))
			check(profile_id + " retains physical rotation " + str(demand), torque.dot(demand) > 1.0, str(torque))
			metrics[profile_id + str(demand)] = {"requested_torque": str(result.requested_torque_nm),
				"delivered_torque": str(torque), "commanded_rcs": str(commanded), "delivered_rcs": str(delivered)}
		model.set_thruster_health("rcs_20", 0.0)
		result = model.step(1.0 / 60.0, Vector3.ZERO, Vector3.ZERO)
		check(profile_id + " damaged axial allocation remains balanced", absf((result.commanded_rcs_force_n as Vector3).z) < 0.05)

func actual_application() -> void:
	var app: Node = load("res://scenes/astromecha/asteroid_run.tscn").instantiate()
	root.add_child(app)
	await ticks(12)
	if not app.backend_valid:
		check("authenticated ordinary application", false)
		return
	# These retained free-flight predicates measure the original isolated hull.
	# The cumulative assembly's ordinary arm/COM conservation has its own suite.
	# Select the owner-accessible comparison reset rather than weakening coast.
	var initial_generation: int = app.spawn_generation
	app.request_arm_lab("field_comparison")
	for tick in range(120):
		await physics_frame
		if app.spawn_generation > initial_generation:
			break
	await ticks(12)
	check("historical isolated-hull comparison explicitly selected", app.spawn_generation > initial_generation and app.physical_arms.is_empty() and absf(app.ship.mass - 14000.0) < 0.01)
	var rig: Node = app.rig
	var ship: RigidBody3D = app.ship
	check("ESDF ordinary default", rig.settings.control_preset == "esdf" and rig.mode == "acro")
	check("standby at startup", not rig.engine_management.engaged and absf(float(rig.last_command.main_throttle)) < 0.001)
	key(KEY_X, true)
	await ticks(10)
	check("zero-speed acquisition inhibits instead of turning", rig._retro_blocked and not rig._retro_ready)
	tap(KEY_SHIFT)
	await ticks(4)
	check("X does not grant main propulsion at rest", not rig.engine_management.engaged)
	key(KEY_X, false)
	await ticks(4)
	var original: float = rig.engine_management.setpoint
	tap(KEY_E)
	key(KEY_E, true, true)
	key(KEY_E, false)
	check("fresh throttle press is repeat-safe before physics sampling", absf(rig.engine_management.setpoint - original - 0.025) < 0.000001)
	tap(KEY_D)
	check("fresh D decreases in standby without a held frame", absf(rig.engine_management.setpoint - original) < 0.000001)
	var adjust_before: Dictionary = rig.engine_management.observation().adjustment
	key(KEY_E, true)
	await ticks(24)
	key(KEY_E, false)
	await ticks(4)
	check("ordinary E adjusts in standby", rig.engine_management.setpoint > original + 0.08 and not rig.engine_management.engaged)
	key(KEY_D, true)
	await ticks(24)
	key(KEY_D, false)
	await ticks(4)
	check("ordinary D reduces retained setpoint", absf(rig.engine_management.setpoint - original) < 0.03)
	var adjust_after: Dictionary = rig.engine_management.observation().adjustment
	var expected_adjustment: float = 0.025 * float((int(adjust_after.up_taps) - int(adjust_before.up_taps)) - (int(adjust_after.down_taps) - int(adjust_before.down_taps))) + 0.35 * ((float(adjust_after.up_adjusting_s) - float(adjust_before.up_adjusting_s)) - (float(adjust_after.down_adjusting_s) - float(adjust_before.down_adjusting_s)))
	check("ordinary throttle equals admitted input receipt", absf(rig.engine_management.setpoint - original - expected_adjustment) < 0.000001)
	key(KEY_SHIFT, true)
	key(KEY_SHIFT, true, true)
	await ticks(40)
	check("Shift echo does not retoggle", rig.engine_management.engaged)
	var engaged_setpoint: float = rig.engine_management.setpoint
	tap(KEY_E)
	check("fresh E adjusts while engaged", rig.engine_management.engaged and absf(rig.engine_management.setpoint - engaged_setpoint - 0.025) < 0.000001)
	tap(KEY_D)
	check("fresh D adjusts while engaged", rig.engine_management.engaged and absf(rig.engine_management.setpoint - engaged_setpoint) < 0.000001)
	key(KEY_E, true)
	await ticks(8)
	key(KEY_E, false)
	await ticks(2)
	check("short admitted E hold while engaged remains one fresh step", rig.engine_management.engaged and absf(rig.engine_management.setpoint - engaged_setpoint - 0.025) < 0.000001)
	key(KEY_D, true)
	await ticks(8)
	key(KEY_D, false)
	await ticks(2)
	check("short admitted D hold while engaged remains one fresh step", rig.engine_management.engaged and absf(rig.engine_management.setpoint - engaged_setpoint) < 0.000001)
	key(KEY_SHIFT, false)
	await ticks(100)
	check("release keeps main engaged and finite spool delivers output", rig.engine_management.engaged and float(ship.propulsion.last_result.main_output) > 0.3 and ship.linear_velocity.length() > 1.0)
	tap(KEY_SHIFT)
	await ticks(120)
	check("disengage retains requested setpoint", not rig.engine_management.engaged and absf(rig.engine_management.setpoint - original) < 0.03)
	var coast_velocity: Vector3 = ship.linear_velocity
	await ticks(90)
	check("inertial translation after spool decay", ship.linear_velocity.distance_to(coast_velocity) < 0.03, str(ship.linear_velocity - coast_velocity))
	key(KEY_B, true)
	await ticks(4)
	check("legacy B is not braking in ESDF", not rig.last_command.brake and absf(float(rig.last_command.main_throttle)) < 0.001)
	key(KEY_B, false)
	var reversal_start: Vector3 = ship.global_position
	var reversal_tick: int = Engine.get_physics_frames()
	key(KEY_X, true)
	for tick in range(1800):
		if rig._retro_ready:
			break
		await physics_frame
	var ready: bool = rig._retro_ready
	metrics["turn"] = {"seconds": float(Engine.get_physics_frames() - reversal_tick) / 60.0,
		"distance_m": ship.global_position.distance_to(reversal_start), "error_rad": rig._retro_error,
		"speed_m_s": ship.linear_velocity.length()}
	check("X physically acquires retrograde from opposite attitude", ready and rig._retro_error <= deg_to_rad(12.0), metrics.turn)
	check("retrograde acquisition never auto-engages", not rig.engine_management.engaged)
	if ready:
		var burn_start: Vector3 = ship.global_position
		var burn_velocity: float = ship.linear_velocity.length()
		var burn_tick: int = Engine.get_physics_frames()
		tap(KEY_SHIFT)
		await ticks(8)
		check("aligned Shift deliberately initiates retrograde", rig.engine_management.retrograde_burn)
		for tick in range(1500):
			if not rig.engine_management.engaged:
				break
			await physics_frame
		check("retrograde automatically inhibits at low speed or loss of alignment", not rig.engine_management.engaged)
		await ticks(120)
		metrics["burn"] = {"start_speed_m_s": burn_velocity, "residual_speed_m_s": ship.linear_velocity.length(),
			"distance_m": ship.global_position.distance_to(burn_start),
			"seconds_including_tail": float(Engine.get_physics_frames() - burn_tick) / 60.0,
			"reason": rig.engine_management.inhibition}
		check("retrograde burn reduces actual velocity substantially", ship.linear_velocity.length() < burn_velocity * 0.4 + 0.15, metrics.burn)
		await ticks(60)
		check("no implicit re-engagement", not rig.engine_management.engaged)
	key(KEY_X, false)
	await ticks(4)
	key(KEY_Z, true)
	key(KEY_A, true)
	key(KEY_S, true)
	await ticks(5)
	var trans: Vector3 = rig.last_command.translation
	var rot: Vector3 = rig.last_command.rotation
	check("ordinary simultaneous Z A S maps vertical lateral and yaw only", trans.x < -0.99 and trans.y < -0.99 and absf(trans.z) < 0.001 and rot.y > 0.99, [str(trans), str(rot)])
	key(KEY_Z, false)
	key(KEY_A, false)
	key(KEY_S, false)
	await ticks(5)
	tap(KEY_SHIFT)
	await ticks(10)
	rig._set_menu(true)
	check("pause immediately disarms retained engine", not rig.engine_management.engaged and rig.engine_management.effective() == 0.0)
	rig._set_menu(false)
	await ticks(10)
	check("resume cannot silently re-engage", not rig.engine_management.engaged and float(rig.last_command.main_throttle) == 0.0)
	app.queue_free()
	await process_frame

func _run() -> void:
	check("authenticated Rapier3D", PhysicsServer3D.get_class() == "RapierPhysicsServer3D")
	pure_tests()
	await actual_application()
	print("ASTROMECHA_ESDF_RESULT " + JSON.stringify({"backend": PhysicsServer3D.get_class(), "checks": checks, "failures": failures, "metrics": metrics}))
	quit(0 if failures == 0 else 1)
