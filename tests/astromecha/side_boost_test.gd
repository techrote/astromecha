extends SceneTree
## Signed directions, fixed-tick admission and the normal ESDF input path.
const BOOST = preload("res://gameplay/astromecha/flight/side_boost.gd")
var passed := 0
var failed := 0

func _initialize() -> void:
	_run.call_deferred()

func check(label: String, okay: bool) -> void:
	if okay:
		passed += 1
		print("PASS ", label)
	else:
		failed += 1
		push_error("FAIL " + label)

func ticks(n: int) -> void:
	for i in range(n):
		await physics_frame

func key(code: Key, pressed: bool, echo: bool = false) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = pressed
	event.echo = echo
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func tap(code: Key) -> void:
	key(code, true)
	key(code, false)

func pure_cases() -> void:
	for direction in [Vector3.LEFT, Vector3.RIGHT, Vector3.UP, Vector3.DOWN]:
		for dt in [1.0 / 60.0, 0.013]:
			var model = BOOST.new()
			var impulse := Vector3.ZERO
			for n in range(400):
				var force: float = model.step(dt, direction, 14000.0)
				impulse += dt * force * model.active_direction
			check("bounded signed impulse (including partial last tick) %s @ %f" % [direction, dt],
				impulse.distance_to(direction * 16800.0) < 0.05)
			check("constant input cannot retrigger after recharge", model.step(dt, direction, 14000.0) == 0.0)
			model.step(dt, Vector3.ZERO, 14000.0)
			check("fresh press fires after cooldown", model.step(dt, direction, 14000.0) > 0.0)
	var model = BOOST.new()
	check("start", model.step(0.01, Vector3.DOWN, 14000.0) > 0.0)
	check("lost command cancels immediately", model.step(0.01, Vector3.ZERO, 14000.0) == 0.0)
	check("recharge prevents rapid alternate-direction firing", model.step(0.01, Vector3.UP, 14000.0) == 0.0)
	check("axial, diagonal and nonfinite directions rejected",
		not BOOST.valid_direction(Vector3.FORWARD) and not BOOST.valid_direction(Vector3.BACK)
		and not BOOST.valid_direction(Vector3(1, 1, 0)) and not BOOST.valid_direction(Vector3.INF))

func _run() -> void:
	pure_cases()
	check("pinned Rapier backend", PhysicsServer3D.get_class() == "RapierPhysicsServer3D")
	if PhysicsServer3D.get_class() != "RapierPhysicsServer3D":
		quit(1)
		return
	var app = load("res://scenes/astromecha/asteroid_run.tscn").instantiate()
	root.add_child(app)
	await ticks(12)
	var gen: int = app.spawn_generation
	app.request_arm_lab("field_comparison")
	for i in range(120):
		await physics_frame
		if app.spawn_generation > gen:
			break
	await ticks(12)
	var ship: RigidBody3D = app.ship
	var rig: Node = app.rig
	check("actual ESDF Acro comparison scene", rig.settings.control_preset == "esdf" and app.physical_arms.is_empty())
	var expect_enabled := OS.get_cmdline_user_args().has("--side-boosts")
	check("feature matches launch opt-in", rig._side_boost_enabled == expect_enabled)
	for bad in [Vector3.BACK, Vector3.FORWARD, Vector3(1, 1, 0), Vector3.INF, true]:
		check("body rejects invalid direction %s" % bad,
			not ship.submit_command({"side_boost": bad, "constrained_propulsion": true}).accepted)
	check("body rejects boost in legacy context", not ship.submit_command({"side_boost": Vector3.RIGHT}).accepted)
	check("body rejects boost with brake", not ship.submit_command({"side_boost": Vector3.RIGHT, "brake": true, "constrained_propulsion": true}).accepted)
	tap(KEY_B)
	await ticks(2)
	check("B without direction does not fire", ship.side_boost_force_body_n == Vector3.ZERO)
	key(KEY_F, true)
	key(KEY_SPACE, true)
	tap(KEY_B)
	key(KEY_F, false)
	key(KEY_SPACE, false)
	await ticks(2)
	check("ambiguous held directions do not fire", ship.side_boost_force_body_n == Vector3.ZERO)
	var origin_velocity: Vector3 = ship.linear_velocity
	var origin_basis: Basis = ship.global_basis
	var before: Vector3 = ship.cumulative_control_impulse_n_s
	key(KEY_F, true)
	tap(KEY_B)
	key(KEY_F, false)
	await ticks(3)
	if expect_enabled:
		check("normal B chord discharges starboard", ship.side_boost_force_body_n.distance_to(Vector3.RIGHT * 42000.0) < 1.0)
		check("main engine stays off", ship.get_telemetry().main_throttle == 0.0 and ship.get_telemetry().main_output == 0.0)
	else:
		check("same B chord is inert by default", ship.side_boost_force_body_n == Vector3.ZERO)
	await ticks(35)
	var dv: Vector3 = origin_basis.transposed() * (ship.linear_velocity - origin_velocity)
	var impulse: Vector3 = origin_basis.transposed() * (ship.cumulative_control_impulse_n_s - before)
	if expect_enabled:
		check("physical starboard delta v is 1.2 m/s", dv.distance_to(Vector3.RIGHT * 1.20) < 0.014)
		check("finite physical impulse reconciles to 16,800 N s", impulse.distance_to(Vector3.RIGHT * 16800.0) < 3.0)
		check("symmetric pair does not create spin", ship.angular_velocity.length() < 0.002)
		key(KEY_Z, true)
		tap(KEY_B)
		key(KEY_Z, false)
		await ticks(3)
		check("normal chord respects recharge", ship.side_boost_force_body_n == Vector3.ZERO)
		await ticks(125)
		key(KEY_Z, true)
		tap(KEY_B)
		key(KEY_Z, false)
		await ticks(3)
		check("normal chord discharges ventral after recharge", ship.side_boost_force_body_n.distance_to(Vector3.DOWN * 42000.0) < 1.0)
		tap(KEY_M)
		await ticks(3)
		tap(KEY_M)
		await ticks(3)
		check("pause/resume does not restart unfinished pulse", ship.side_boost_force_body_n == Vector3.ZERO)
	else:
		check("opt-out leaves dynamics unchanged", dv.length() < 0.002 and impulse.length() < 3.0)
	rig._mouse_panel_set_enabled(true)
	await ticks(2)
	var panel: Control = rig.mouse_flight_panel
	check("boost row visibility follows launch opt-in", panel._boost_row.visible == expect_enabled)
	panel.buttons.boost_up.pressed.emit()
	await ticks(2)
	check("SAFE mouse panel rejects Boost", ship.side_boost_force_body_n == Vector3.ZERO)
	panel.buttons.arm.pressed.emit()
	await ticks(125)
	panel.buttons.boost_up.pressed.emit()
	await ticks(3)
	check("armed mouse Boost follows opt-in", ship.side_boost_force_body_n.distance_to(
		Vector3.UP * 42000.0 if expect_enabled else Vector3.ZERO) < 1.0)
	panel.buttons.cut.pressed.emit()
	await ticks(2)
	check("mouse SAFE cancels an admitted discharge", ship.side_boost_force_body_n == Vector3.ZERO)
	rig._set_menu(true)
	check("ordinary flight console exposes the boost option", rig.hud.get_settings_observation().has("side_boost_enabled"))
	rig.hud.action_requested.emit("side_boost_enabled", not expect_enabled)
	rig._set_menu(false)
	await ticks(2)
	check("console toggle controls the mouse Boost row", panel._boost_row.visible != expect_enabled)
	print("ASTROMECHA_SIDE_BOOST_JSON ", JSON.stringify({"checks":passed + failed,
		"failures":failed,"backend":PhysicsServer3D.get_class()}))
	print("ASTROMECHA_SIDE_BOOST_RESULT pass=%d fail=%d opt_in=%s dv=%s impulse=%s" % [passed, failed, expect_enabled, dv, impulse])
	quit(0 if failed == 0 else 1)
