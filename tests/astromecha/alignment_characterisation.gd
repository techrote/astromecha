extends SceneTree
## Offline real-Rapier response experiment. Input requests remain finite; no pose
## or velocity writes after initial spawn. Ordinary browser evidence is separate.
const BODY = preload("res://gameplay/astromecha/flight/mecha_body.gd")
const FIELD = preload("res://gameplay/astromecha/world/asteroid_field.gd")
const RIG = preload("res://presentation/astromecha/player_rig.gd")
var results: Array[Dictionary] = []

func _initialize() -> void:
	call_deferred("_run")

func key(code: int, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.physical_keycode = code
	event.keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func _trial(mode: String, antipode: bool = false) -> void:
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
	rig._apply_tuning()
	rig._set_mode(mode)
	for tick in range(6):
		await physics_frame
	if antipode:
		rig.camera_controller.orbit(Vector2(PI / 0.003, 0.0))
		rig._update_camera(1.0 / 60.0)
	else:
		rig._accumulate_mouse_motion(Vector2(260.0, 45.0))
	key(KEY_F, true)
	var samples: Array[Dictionary] = []
	for tick in range(1800 if antipode else 1200):
		await physics_frame
		var observation: Dictionary = rig.get_alignment_observation()
		var requested: Vector3 = rig.last_command.get("rotation", Vector3.ZERO)
		var omega: Vector3 = ship.angular_velocity
		var forward: Vector3 = -ship.global_basis.orthonormalized().z
		samples.append({"t": float(tick) / 60.0, "error_rad": float(observation.error_rad),
			"omega": [omega.x, omega.y, omega.z], "request": [requested.x, requested.y, requested.z],
			"forward": [forward.x, forward.y, forward.z], "active": bool(observation.active)})
	key(KEY_F, false)
	await physics_frame
	await physics_frame
	results.append({"mode": mode, "antipode": antipode, "samples": samples,
		"released_rotation_request": str(rig.last_command.rotation),
		"final_error_rad": samples[-1].error_rad, "final_angular_speed": ship.angular_velocity.length()})
	world.queue_free()
	await process_frame

func _run() -> void:
	for mode in ["manual", "assisted", "precision"]:
		await _trial(mode)
	await _trial("assisted", true)
	var report := {"backend": PhysicsServer3D.get_class(), "physics_hz": Engine.physics_ticks_per_second,
		"scope": "offline real-physics response experiment, not browser or human acceptance", "trials": results}
	var destination := "user://alignment-characterisation.json"
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		destination = args[0]
	var file := FileAccess.open(destination, FileAccess.WRITE)
	if file == null:
		push_error("Failed to write alignment response evidence")
		quit(1)
		return
	file.store_string(JSON.stringify(report))
	file.close()
	for trial: Dictionary in results:
		print("ASTROMECHA_ALIGNMENT_RESPONSE " + JSON.stringify({"mode": trial.mode, "antipode": trial.antipode, "final_error_rad": trial.final_error_rad, "final_angular_speed": trial.final_angular_speed}))
	quit()
