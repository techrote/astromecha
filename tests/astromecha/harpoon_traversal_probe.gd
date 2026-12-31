extends Node
## Native gameplay acceptance probe. Only initial fixture assembly writes poses;
## controls thereafter use the ordinary keyboard and the stock headless aim adapter.
const GEOMETRY = preload("res://gameplay/astromecha/world/fracture_geometry.gd")
const ROCK = preload("res://gameplay/astromecha/world/asteroid_body.gd")
const LATCH = KEY_COMMA
const REEL = KEY_PERIOD
const PAY_OUT = KEY_SLASH
var app: Node3D
var failures := 0
var checks := 0

func run(existing_app: Node3D) -> void:
	app = existing_app
	_exercise.call_deferred()

func check(label: String, ok: bool, witness: Variant = null) -> void:
	checks += 1
	failures += int(not ok)
	print("HARPOON_GAME ", "PASS " if ok else "FAIL ", label, " ", str(witness))

func ticks(count: int) -> void:
	for _frame in range(count):
		await get_tree().physics_frame

func key(code: Key, down: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = down
	Input.parse_input_event(event)
	Input.flush_buffered_events()

func tap(code: Key) -> void:
	key(code, true)
	key(code, false)

func aim(point: Vector3) -> void:
	var camera: Camera3D = app.rig.get_camera()
	var desired: Vector2 = camera.unproject_position(point)
	app.rig._accumulate_mouse_motion((desired - app.rig._aim_screen()) / float(app.rig.settings.mouse_sensitivity))

func state() -> Dictionary:
	return app.harpoon.snapshot()

func target_id() -> int:
	return int(state().get("target_id", 0))

func add_rock(point: Vector3, seed_value: int) -> RigidBody3D:
	var rock: RigidBody3D = ROCK.new()
	rock.configure(GEOMETRY.make_cells(seed_value, Vector3(1.4, 1.5, 1.3), 8), 650.0, "harpoon_fixture_%d" % seed_value, Color.SLATE_GRAY, false)
	rock.position = point
	rock.basis = rock.principal_to_hull
	app.field.add_child(rock)
	rock.can_sleep = false
	app.field.bodies.append(rock)
	return rock

func make_fixture() -> Array[RigidBody3D]:
	app.request_arm_lab("landing")
	await ticks(20)
	# Give both comparison arms exactly the same unpowered initial planar drift.
	app.ship.linear_velocity = Vector3(3.0, 0.0, 0.75)
	var next: RigidBody3D = add_rock(Vector3(10.0, 2.3, -0.5), 3352)
	return [app.arm_course_target, next]

func _exercise() -> void:
	check("authenticated Godot and Rapier", Engine.get_version_info().patch == 2 and PhysicsServer3D.get_class() == "RapierPhysicsServer3D" and str(PhysicsServer3D.call("get_version")) == "0.36.1")
	var control: Array[RigidBody3D] = await make_fixture()
	if not app.backend_valid or app.get("harpoon") == null:
		check("installed feature", false)
		_finish()
		return
	aim(Vector3(0.0, 8.0, -5.0))
	await ticks(2)
	var initial: Vector3 = app.ship.global_position
	tap(LATCH)
	await ticks(3)
	check("empty-space press does not attach", not state().get("attached", false), state())
	await ticks(117)
	var control_delta: Vector3 = app.ship.global_position - initial
	var control_target_speed: float = control[0].linear_velocity.length()
	check("unlatched course has no rope force or target drift", float(state().get("tension_n", -1.0)) == 0.0 and control_target_speed < 0.02, [control_delta, control_target_speed])
	var subjects: Array[RigidBody3D] = await make_fixture()
	var first: RigidBody3D = subjects[0]
	var next: RigidBody3D = subjects[1]
	var generation: int = app.spawn_generation
	var from: Vector3 = app.ship.global_position
	var reference: Vector3 = app.get_arm_course_observation().surface_world_m
	aim(reference)
	await ticks(2)
	var radial_initial: Vector3 = (app.ship.global_position - reference).normalized()
	var initial_tangent: float = app.ship.linear_velocity.slide(radial_initial).length()
	tap(LATCH)
	await ticks(3)
	check("real off-axis collider latches first material cell", state().get("attached", false) and target_id() == first.get_instance_id() and int(state().get("cell_id", -1)) >= 0 and initial_tangent > 1.0, [state(), initial_tangent])
	if not state().get("attached", false):
		_finish()
		return
	var latch_length: float = state().length_m
	key(PAY_OUT, true)
	await ticks(8)
	key(PAY_OUT, false)
	var original_length: float = state().length_m
	check("payout creates a slack line without propulsion", state().attached and original_length > latch_length + 0.02 and float(state().tension_n) == 0.0, state())
	var peak_tension := 0.0
	var peak_reaction := 0.0
	await ticks(14)
	key(REEL, true)
	for tick in range(40):
		await ticks(1)
		peak_tension = maxf(peak_tension, float(state().get("tension_n", 0.0)))
		peak_reaction = maxf(peak_reaction, first.linear_velocity.length())
	key(REEL, false)
	var reeled_length: float = state().length_m
	check("hold reel shortens live rope and transports reaction into asteroid", state().attached and reeled_length < original_length - 0.15 and peak_tension > 0.0 and peak_reaction > 0.005, [original_length, reeled_length, peak_tension, peak_reaction])
	await ticks(40)
	var rope_delta: Vector3 = app.ship.global_position - from
	var now_reference: Vector3 = app.get_arm_course_observation().surface_world_m
	var angle: float = radial_initial.angle_to((app.ship.global_position - now_reference).normalized())
	check("hull follows measurable swing rather than matched free drift", rad_to_deg(angle) > 8.0 and rope_delta.distance_to(control_delta * (105.0 / 120.0)) > 0.15, [rad_to_deg(angle), rope_delta, control_delta])
	var pre_payout: float = state().length_m
	key(PAY_OUT, true)
	await ticks(8)
	key(PAY_OUT, false)
	check("payout raises rope length while preserving attachment", state().attached and float(state().length_m) > pre_payout + 0.02, state())
	var release_speed: Vector3 = app.ship.linear_velocity
	tap(LATCH)
	await ticks(2)
	check("explicit release leaves nonzero native momentum", not state().attached and float(state().tension_n) == 0.0 and release_speed.length() > 0.1 and app.ship.linear_velocity.distance_to(release_speed) < 0.6, [state(), release_speed, app.ship.linear_velocity])
	await ticks(10)
	aim(next.global_position)
	await ticks(2)
	tap(LATCH)
	await ticks(3)
	check("continuous same-generation traversal latches distinct next asteroid", state().attached and target_id() == next.get_instance_id() and int(state().get("cell_id", -1)) >= 0 and app.spawn_generation == generation, [state(), generation, app.spawn_generation])
	if state().attached and target_id() == next.get_instance_id():
		next.queue_free()
		await ticks(3)
		check("removed support cannot transmit force or retarget", not state().attached and float(state().tension_n) == 0.0 and target_id() != first.get_instance_id(), state())
	_finish()

func _finish() -> void:
	print("HARPOON_GAME_RESULT ", checks - failures, "/", checks)
	print("HARPOON_GAME_SUMMARY ", JSON.stringify({"backend": PhysicsServer3D.get_class(), "completed": checks, "failed": failures, "passed": checks - failures}))
	get_tree().quit(int(failures > 0))
