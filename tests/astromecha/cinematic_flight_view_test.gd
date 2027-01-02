extends SceneTree
## Exercises ordinary flight, the same settings in scripted mode, and the
## camera kernel on actual Rapier. No screenshot or human playability claim.
const CAMERA = preload("res://presentation/astromecha/camera_controller.gd")
const BODY = preload("res://gameplay/astromecha/flight/mecha_body.gd")
const FIELD = preload("res://gameplay/astromecha/world/asteroid_field.gd")
const RIG = preload("res://presentation/astromecha/player_rig.gd")

var failures: int = 0
var checks: int = 0

func _initialize() -> void:
	_run.call_deferred()

func _check(ok: bool, description: String) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error(description)

func _run() -> void:
	_check(PhysicsServer3D.get_class() == "RapierPhysicsServer3D", "pinned Rapier fixture")
	var world := Node3D.new()
	root.add_child(world)
	var field = FIELD.new()
	world.add_child(field)
	field.generate(1701, "sparse")
	var ship = BODY.new()
	ship.configure("industrial")
	ship.position = Vector3(9, 4, 48)
	world.add_child(ship)
	var rig = RIG.new()
	world.add_child(rig)
	rig.setup(ship, field)
	await process_frame
	var args := OS.get_cmdline_user_args()
	var launched: bool = args.has("--cinematic-camera") and args.has("--flight-readout")
	_check(rig.settings.camera_follow == ("cinematic" if launched else "rigid") and bool(rig.settings.flight_vector_readout) == launched, "opt-in flags or untouched fresh defaults")
	if launched:
		rig._save_settings()
		var saved := ConfigFile.new()
		_check(saved.load(rig._settings_path()) == OK and saved.get_value("flight", "camera_follow") == "rigid" and not saved.get_value("flight", "flight_vector_readout"), "launch flags do not silently persist")
	rig._set_menu(true)
	_check(rig.hud.get_settings_observation().has_all(["camera_follow", "flight_vector_readout"]), "the ordinary flight console exposes both options")
	rig.hud.action_requested.emit("camera_follow", "cinematic")
	rig.hud.action_requested.emit("flight_vector_readout", true)
	rig._set_menu(false)
	ship.linear_velocity = Vector3(1.25, -1.75, 2.5)
	var sample: Dictionary = rig._make_status(ship.get_telemetry()).flight_vector_readout
	_check(sample.position_m.is_equal_approx(ship.global_position) and sample.velocity_m_s.is_equal_approx(ship.linear_velocity), "world XYZ position and velocity copied from the physical body")
	_check(is_equal_approx(sample.forward.length(), 1.0) and is_equal_approx(sample.up.length(), 1.0) and is_zero_approx(sample.forward.dot(sample.up)), "nose and up fully describe an orthonormal attitude")
	_check(rig.hud._vector_components(Vector3(1.25, -1.75, 2.5), 2) == "[+1.25, -1.75, +2.50]", "readout preserves component signs and precision")
	rig._update_camera(1.0 / 60.0)
	_check(rig.camera_controller.status_label() == "CINEMATIC FOLLOW", "manual flight applies selected camera")
	rig.set_automation_enabled(true)
	rig._update_camera(1.0 / 60.0)
	_check(rig.camera_controller.status_label() == "CINEMATIC FOLLOW" and rig._make_status(ship.get_telemetry()).has("flight_vector_readout"), "scripted flight applies same selection")
	rig._on_console_action("camera_follow", "rigid")
	rig._on_console_action("flight_vector_readout", false)
	rig._update_camera(1.0 / 60.0)
	_check(rig.camera_controller.status_label() == "FREE VIEW" and not rig._make_status(ship.get_telemetry()).has("flight_vector_readout"), "both options independently reversible")
	world.queue_free()
	await process_frame

	var fixture := SubViewport.new()
	fixture.size = Vector2i(1280, 720)
	fixture.world_3d = World3D.new()
	root.add_child(fixture)
	var target := RigidBody3D.new()
	target.freeze = true
	fixture.add_child(target)
	var view := Camera3D.new()
	view.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	fixture.add_child(view)
	view.make_current()
	await process_frame
	var controller = CAMERA.new()
	controller.initialize(view, target)
	var options := {"camera_follow": "cinematic", "camera_distance": 24.0}
	var dt: float = 1.0 / 60.0
	controller.step(dt, options)
	target.global_basis = Basis(Vector3.BACK, deg_to_rad(90.0))
	target.reset_physics_interpolation()
	var initial: Quaternion = controller.orientation
	controller.step(dt, options)
	_check(CAMERA.quaternion_angle(initial, controller.orientation) <= 0.00001, "pure hull roll does not roll cinematic camera")
	target.global_basis = Basis(Vector3.UP, PI / 2.0)
	target.reset_physics_interpolation()
	var untouched: Transform3D = target.global_transform
	controller.step(dt, options)
	var angular_step: float = CAMERA.quaternion_angle(initial, controller.orientation)
	_check(angular_step > 0.001 and angular_step < 0.017, "first frame noticeably follows heading with bounded turn")
	for index in range(100):
		controller.step(dt, options)
	_check((-controller.basis().z).dot(-target.global_basis.z) > 0.98 and target.global_transform == untouched, "camera converges to nose without moving hull")
	controller.set_orbit_active(true)
	controller.orbit(Vector2(150.0, 50.0))
	var orbited: Quaternion = controller.orientation
	controller.step(dt, options)
	_check(CAMERA.quaternion_angle(orbited, controller.orientation) < 0.00001, "RMB orbit suspends auto steering")
	controller.set_orbit_active(false)
	for index in range(100):
		controller.step(dt, options)
	_check(CAMERA.quaternion_angle(orbited, controller.orientation) < 0.00001, "release grants free-look grace")
	for index in range(100):
		controller.step(dt, options)
	_check(CAMERA.quaternion_angle(orbited, controller.orientation) > 0.15, "soft follow gracefully returns after orbit")
	controller.set_lock(true)
	for index in range(360):
		controller.step(dt, options)
	_check(controller.status_label() == "HULL LOCKED" and controller.effective_follow_model == "radial", "full hull lock remains authoritative and astern")
	fixture.queue_free()
	await process_frame
	print("ASTROMECHA_CINEMATIC_VIEW_RESULT ", JSON.stringify({"checks":checks, "failures":failures, "backend":PhysicsServer3D.get_class()}))
	print("Cinematic flight view: ", checks - failures, "/", checks, " passed")
	quit(0 if failures == 0 else 1)
