extends SceneTree
## Application integration checks using actual admitted inputs and Rapier bodies.
## These complement, rather than substitute for, the ordinary-browser campaign.

const BODY = preload("res://gameplay/astromecha/flight/mecha_body.gd")
const FIELD = preload("res://gameplay/astromecha/world/asteroid_field.gd")
const RIG = preload("res://presentation/astromecha/player_rig.gd")
var checks: Array[Dictionary] = []
var failures: int = 0

func _initialize() -> void:
	call_deferred("_run")

func check(label: String, passed: bool, detail: Variant = null) -> void:
	checks.append({"check": label, "pass": passed, "detail": detail})
	if not passed:
		failures += 1
		push_error(label + ": " + str(detail))

func key(code: int, down: bool, echo: bool = false) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = down
	event.echo = echo
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func mouse_button(button: int, down: bool) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = button
	event.pressed = down
	Input.parse_input_event(event)
	Input.flush_buffered_events()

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
	rig.settings.alignment_activation = "hold"
	rig.settings.camera_follow = "rigid"
	for tick in range(6):
		await physics_frame
	check("actual Rapier3D authority", PhysicsServer3D.get_class() == "RapierPhysicsServer3D")
	for flight_mode in ["manual", "assisted", "precision"]:
		rig._set_mode(flight_mode)
		rig._reset_steering()
		var view: Quaternion = rig.camera.global_basis.get_rotation_quaternion()
		rig._accumulate_mouse_motion(Vector2(135.0, -65.0))
		for tick in range(5):
			await physics_frame
		check("aim-only command remains zero in " + flight_mode, (rig.last_command.rotation as Vector3).length() < 0.000001)
		check("aim-only leaves view unchanged in " + flight_mode, rig.camera_controller.quaternion_angle(view, rig.camera.global_basis.get_rotation_quaternion()) < 0.00001)
	rig._set_mode("assisted")
	key(KEY_F, true)
	for tick in range(3):
		await physics_frame
	check("F hold activates finite alignment", rig.get_alignment_observation().active and (rig.last_command.rotation as Vector3).length() > 0.01)
	check("F does not cycle the tool", rig.tool.mode == "impact")
	key(KEY_F, false)
	for tick in range(2):
		await physics_frame
	check("F release clears actual alignment request", not rig.get_alignment_observation().active and (rig.last_command.rotation as Vector3).length() < 0.000001)
	key(KEY_G, true)
	key(KEY_G, false)
	check("G changes tool without alignment", rig.tool.mode == "chip" and not rig.get_alignment_observation().active)
	rig.settings.alignment_activation = "toggle"
	key(KEY_F, true)
	key(KEY_F, false)
	await physics_frame
	check("toggle F survives key release", rig._read_command().rotation.length() > 0.01 and rig.get_alignment_observation().latched)
	key(KEY_F, true, true)
	key(KEY_F, false)
	check("keyboard echo cannot toggle active alignment", rig.get_alignment_observation().latched)
	key(KEY_LEFT, true)
	var intervention: Dictionary = rig._read_command()
	check("manual attitude wins and cancels the latch", intervention.rotation.y > 0.99 and not rig.get_alignment_observation().active and not rig.get_alignment_observation().latched)
	key(KEY_LEFT, false)
	check("manual release does not silently re-engage alignment", (rig._read_command().rotation as Vector3).length() < 0.000001)
	key(KEY_F, true)
	key(KEY_F, false)
	rig._read_command()
	rig._set_menu(true)
	check("pause clears alignment latch", not rig.get_alignment_observation().latched and not rig.get_alignment_observation().active)
	check("ordinary console exposes experimental settings", rig.hud.get_settings_observation().has_all(["alignment_activation", "camera_follow", "camera_omega", "camera_damping", "camera_max_displacement"]))
	rig._set_menu(false)
	for tick in range(4):
		await physics_frame
	key(KEY_F, true)
	key(KEY_F, false)
	rig._read_command()
	rig._handle_focus_loss()
	check("focus loss clears alignment activation", not rig.get_alignment_observation().latched and not rig.get_alignment_observation().active)
	for tick in range(4):
		await physics_frame
	# Camera-only roll is exercised through the ordinary input routing.
	var hull_before: Quaternion = ship.global_basis.get_rotation_quaternion()
	var view_before: Quaternion = rig.camera.global_basis.get_rotation_quaternion()
	mouse_button(MOUSE_BUTTON_RIGHT, true)
	check("orbiting with inactive alignment does not claim an interruption", not rig.get_alignment_observation().manual_interrupted)
	key(KEY_Q, true)
	for tick in range(12):
		await physics_frame
	check("RMB Q commands no hull roll", absf(rig.last_command.rotation.z) < 0.000001)
	check("RMB Q deliberately rolls view", rig.camera_controller.quaternion_angle(view_before, rig.camera.global_basis.get_rotation_quaternion()) > 0.05)
	key(KEY_Q, false)
	mouse_button(MOUSE_BUTTON_RIGHT, false)
	key(KEY_Q, true)
	check("Q without RMB retains physical hull roll", rig._read_command().rotation.z > 0.99)
	key(KEY_Q, false)
	# The exact astern lock includes full roll and has a finite acquisition path.
	rig._reset_steering()
	key(KEY_R, true)
	key(KEY_R, false)
	for tick in range(240):
		await physics_frame
	var locked: Dictionary = rig.camera_controller.get_observation()
	check("R reaches exact attitude lock", locked.lock_state == "locked" and locked.lock_angle_error_rad < 0.0001, locked.lock_angle_error_rad)
	check("locked camera is axially astern", (ship.get_global_transform_interpolated().basis.transposed() * (rig.camera.global_position - ship.get_global_transform_interpolated().origin)).cross(Vector3.BACK).length() < 0.002)
	rig._accumulate_mouse_motion(Vector2(160, 30))
	key(KEY_F, true)
	key(KEY_F, false)
	for tick in range(3):
		await physics_frame
	var anchor: Vector3 = rig.get_alignment_observation().target_world
	for tick in range(720):
		await physics_frame
	var alignment: Dictionary = rig.get_alignment_observation()
	check("F plus R retains a world target with stationary mouse", alignment.target_retained and anchor.distance_to(alignment.target_world) < 0.00001)
	check("F plus R cannot feed a moving camera target back into steering", alignment.error_rad < 0.035 and ship.angular_velocity.length() < 0.08, [alignment.error_rad, ship.angular_velocity.length()])
	check("retained aim and actual tool share the requested world point", rig.tool.lab_effective_target.distance_to(anchor) < 0.00001 and not rig.tool.aim_override_enabled)
	var previous_anchor: Vector3 = anchor
	rig._accumulate_mouse_motion(Vector2(35, -20))
	for tick in range(3):
		await physics_frame
	check("deliberate mouse movement updates the retained world target", rig.get_alignment_observation().target_world.distance_to(previous_anchor) > 0.1)
	key(KEY_F, true)
	key(KEY_F, false)
	var unlock_view: Quaternion = rig.camera.global_basis.get_rotation_quaternion()
	key(KEY_R, true)
	key(KEY_R, false)
	rig._update_camera(1.0 / 60.0)
	check("R unlock preserves current attitude", rig.camera_controller.quaternion_angle(unlock_view, rig.camera.global_basis.get_rotation_quaternion()) < 0.00001)
	check("unlock explicitly returns FREE VIEW", rig.camera_controller.status_label() == "FREE VIEW")
	key(KEY_R, true)
	key(KEY_R, false)
	mouse_button(MOUSE_BUTTON_RIGHT, true)
	check("independent orbit explicitly disengages lock", not rig.camera_controller.is_lock_requested())
	mouse_button(MOUSE_BUTTON_RIGHT, false)
	# Retire the first physical world before spawning the independent response trial.
	world.queue_free()
	await process_frame
	await manual_alignment_regression()
	var result := {"schema": 1, "backend": PhysicsServer3D.get_class(), "checks": checks, "failures": failures, "scope": "native_application_input_integration", "human_comfort": "NOT_QUALIFIED"}
	print("ASTROMECHA_CAMERA002_RESULT " + JSON.stringify(result))
	quit(0 if failures == 0 else 1)

func manual_alignment_regression() -> void:
	# The first experimental controller oscillated in manual mode because its
	# normalized rotation command requests finite torque rather than angular rate.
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
	rig.settings = rig.DEFAULTS.duplicate(true)
	# This retained F-key trial explicitly exercises the historical preset.
	rig.settings.control_preset = "legacy"
	rig.settings.translation_frame = "camera"
	rig.settings.translation_assist = true
	rig.settings.rotation_assist = true
	rig._apply_tuning()
	rig._set_mode("manual")
	for tick in range(6):
		await physics_frame
	rig._accumulate_mouse_motion(Vector2(260, 45))
	key(KEY_F, true)
	var peak_requested: float = 0.0
	for tick in range(1200):
		await physics_frame
		var requested: Vector3 = rig.last_command.rotation
		peak_requested = maxf(peak_requested, maxf(absf(requested.x), maxf(absf(requested.y), absf(requested.z))))
	var alignment: Dictionary = rig.get_alignment_observation()
	check("manual F alignment settles through finite actuator commands", alignment.active and alignment.error_rad < 0.02 and ship.angular_velocity.length() < 0.02, [alignment.error_rad, ship.angular_velocity.length()])
	check("manual alignment never exceeds the existing normalized actuator authority", peak_requested <= 1.0 and peak_requested > 0.01, peak_requested)
	key(KEY_F, false)
	await physics_frame
	await physics_frame
	check("manual F release immediately returns command authority to the pilot", not rig.get_alignment_observation().active and (rig.last_command.rotation as Vector3).length() < 0.000001)
	world.queue_free()
	await process_frame
