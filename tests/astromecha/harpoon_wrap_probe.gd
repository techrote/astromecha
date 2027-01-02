extends Node
## Native game wrap witness. The raw key latch comes before a new obstacle
## enters the line. The obstacle has only one authored initial pose and velocity.
## The separate mutation arm deliberately removes a material cell to test retirement.
const GEOMETRY = preload("res://gameplay/astromecha/world/fracture_geometry.gd")
const ROCK = preload("res://gameplay/astromecha/world/asteroid_body.gd")
var app: Node3D
var checks := 0
var failures: Array[String] = []

func run(existing_app: Node3D) -> void:
	app = existing_app
	_exercise.call_deferred()

func check(ok: bool, label: String, extra: Variant = null) -> void:
	checks += 1
	if not ok:
		failures.append(label)
	print("HARPOON_WRAP ", "PASS " if ok else "FAIL ", label, " ", extra)

func ticks(count: int) -> void:
	for _tick in range(count):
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

func aim(screen_point: Vector3) -> void:
	var camera: Camera3D = app.rig.get_camera()
	var pixel: Vector2 = camera.unproject_position(screen_point)
	app.rig._accumulate_mouse_motion((pixel - app.rig._aim_screen()) / float(app.rig.settings.mouse_sensitivity))

func state() -> Dictionary:
	return app.harpoon.snapshot()

func add_crossing(middle: Vector3, side: Vector3, initial_s: float, speed: float, seed_value: int) -> RigidBody3D:
	var rock: RigidBody3D = ROCK.new()
	rock.configure(GEOMETRY.make_cells(seed_value, Vector3(2.8, 2.4, 2.1), 14), 1200.0, "wrap_fixture_%d" % seed_value, Color.SLATE_GRAY, false)
	rock.position = middle + side * initial_s + Vector3.UP * 0.3
	rock.basis = rock.principal_to_hull
	app.field.add_child(rock)
	rock.can_sleep = false
	rock.linear_velocity = -side * speed
	rock.angular_velocity = Vector3(0.12, 0.10, 0.16)
	app.field.bodies.append(rock)
	return rock

func flight_exclusions() -> Array[RID]:
	var result: Array[RID] = [app.ship.get_rid()]
	for arm: Node3D in app.physical_arms:
		for body: CollisionObject3D in arm.get_bodies():
			result.append(body.get_rid())
	return result

func ray(a: Vector3, b: Vector3) -> Dictionary:
	var length := a.distance_to(b)
	if length < 0.08:
		return {}
	var vector := (b - a) / length
	return app.ship.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(a + vector * 0.025, b - vector * 0.025, 3, flight_exclusions()))

func path_verified(points: PackedVector3Array) -> bool:
	for i in range(points.size() - 1):
		var hit := ray(points[i], points[i + 1])
		var terminal_touch: bool = i + 2 == points.size() and not hit.is_empty() and hit.get("collider") == app.arm_course_target and (hit.position as Vector3).distance_to(points[i + 1]) <= 0.11
		if not hit.is_empty() and not terminal_touch:
			return false
	return true

func length_of(points: PackedVector3Array) -> float:
	var value := 0.0
	for i in range(points.size() - 1):
		value += points[i].distance_to(points[i + 1])
	return value

func momentum() -> Vector3:
	var assembly: Dictionary = app.get_arm_assembly_observation()
	return assembly.linear_momentum_ns

func finish() -> void:
	print("HARPOON_WRAP_RESULT ", JSON.stringify({"backend": PhysicsServer3D.get_class(), "completed": checks, "failed": failures.size(), "passed": checks - failures.size(), "failures": failures}))
	get_tree().quit(int(not failures.is_empty()))

func _exercise() -> void:
	await ticks(12)
	check(app.backend_valid and PhysicsServer3D.get_class() == "RapierPhysicsServer3D" and str(PhysicsServer3D.call("get_version")) == "0.36.1", "native Rapier")
	app.request_arm_lab("transit")
	await ticks(35)
	var original: RigidBody3D = app.arm_course_target
	var course: Dictionary = app.get_arm_course_observation()
	var spawn: int = app.spawn_generation
	aim(course.surface_world_m)
	await ticks(2)
	tap(KEY_COMMA)
	await ticks(3)
	if not is_instance_valid(app.harpoon):
		check(false, "course harpoon unavailable")
		finish()
		return
	var initial: Dictionary = state()
	check(initial.attached and int(initial.target_id) == original.get_instance_id() and int(initial.cell_id) >= 0 and int(initial.get("bend_count", -1)) == 0 and bool(initial.get("path_clear", false)), "raw ordinary latch to initial real material", initial)
	if not initial.attached or not bool(initial.get("path_clear", false)):
		finish()
		return
	var first: PackedVector3Array = initial.path_m
	if first.size() < 2:
		check(false, "initial path has two endpoints", first)
		finish()
		return
	var id: int = initial.target_id
	var support: int = initial.cell_id
	var midpoint: Vector3 = first[0].lerp(first[-1], 0.52)
	var side: Vector3 = (first[-1] - first[0]).normalized().cross(Vector3.UP).normalized()
	var blocker := add_crossing(midpoint, side, 4.9, 1.85, 7805)
	var previous_momentum := momentum()
	var expected := Vector3.ZERO
	var bending_witness := 0
	var uncertified := 0
	var direct_clear_transition := 0
	var max_detour := 0.0
	var max_tension := 0.0
	var max_transverse_impulse := 0.0
	var stable := true
	var naturally_unwrapped := false
	var rotation_start: Basis = blocker.global_basis
	var witness: Dictionary = {}
	var inspected := false
	for tick in range(410):
		await ticks(1)
		var frame: Dictionary = state()
		if not frame.attached:
			print("HARPOON_WRAP_DIAGNOSTIC crossing dropped @", tick, " ", frame)
			stable = false
			break
		stable = stable and int(frame.target_id) == id and int(frame.cell_id) == support and app.spawn_generation == spawn
		var points: PackedVector3Array = frame.path_m
		var now_momentum := momentum()
		if frame.bend_count > 0 and points.size() > 2 and int(frame.wrap_body_id) == blocker.get_instance_id():
			var direct: Vector3 = (points[-1] - points[0]).normalized()
			var lead: Vector3 = (points[1] - points[0]).normalized()
			var detour: float = length_of(points) - points[0].distance_to(points[-1])
			var blocks: bool = ray(points[0], points[-1]).get("collider") == blocker
			var routed_distance: float = float(frame.distance_m)
			var clear := path_verified(points)
			var matches_length := absf(routed_distance - length_of(points)) < 0.04
			if bool(frame.path_clear) and clear and blocks and bool(frame.direct_blocked) and detour > 0.03 and matches_length:
				bending_witness += 1
				max_detour = maxf(max_detour, detour)
				max_tension = maxf(max_tension, float(frame.tension_n))
				if witness.is_empty():
					witness = {"tick": tick, "points": points, "wrap_queries": frame.get("wrap_queries"), "detour": detour}
			elif bool(frame.path_clear) and (not clear or not matches_length):
				uncertified += 1
				print("HARPOON_WRAP_TRANSITION ", [tick, blocks, path_verified(points), detour, length_of(points), routed_distance, points, ray(points[0], points[-1])])
			elif bool(frame.path_clear) and not blocks and bool(frame.direct_blocked):
				direct_clear_transition += 1
			if not inspected and bool(frame.path_clear) and clear and blocks and float(frame.tension_n) > 1200.0 and DisplayServer.get_name() != "headless" and "--harpoon-wrap-hold-view" in OS.get_cmdline_user_args():
				inspected = true
				print("HARPOON_WRAP_VISIBLE ", {"native_tick": Engine.get_physics_frames(), "points": points, "tension_n": frame.tension_n})
				get_tree().paused = true
				await get_tree().create_timer(14.0, true, false, true).timeout
				get_tree().paused = false
			if float(frame.tension_n) > 300.0:
				expected = lead.slide(direct).normalized()
				if not expected.is_zero_approx():
					max_transverse_impulse = maxf(max_transverse_impulse, (now_momentum - previous_momentum).dot(expected))
		elif bending_witness > 0 and frame.path_clear and not frame.direct_blocked and frame.bend_count == 0 and points.size() == 2 and path_verified(points):
			naturally_unwrapped = true
			break
		previous_momentum = now_momentum
	check(bending_witness >= 2 and max_detour > 0.03, "direct segment blocked and longer routed segments independently Rapier-clear", [bending_witness, max_detour, uncertified, direct_clear_transition, witness])
	check(uncertified == 0, "every reported certified wrapped tick has independently clear segments", uncertified)
	check(max_tension > 300.0 and max_transverse_impulse > 1.0, "finite native hull impulse redirects toward first bend, not straight anchor", [max_tension, max_transverse_impulse])
	check(stable and not blocker.global_basis.is_equal_approx(rotation_start), "same exact original anchor survives moving and rotating obstacle", [blocker.global_position, blocker.angular_velocity])
	check(naturally_unwrapped and stable, "natural motion clears obstacle and returns to physical straight tether", state())
	# Explicitly authored second obstacle; no spawn or original anchor reset.
	if naturally_unwrapped:
		var base: PackedVector3Array = state().path_m
		var motion_side: Vector3 = (base[-1] - base[0]).normalized().cross(Vector3.UP).normalized()
		var second := add_crossing(base[0].lerp(base[-1], 0.49), motion_side, 4.8, 2.0, 7807)
		for _i in range(250):
			await ticks(1)
			if not state().attached or (int(state().wrap_body_id) == second.get_instance_id() and state().path_clear and state().bend_count > 0):
				break
		var entered: bool = state().attached and int(state().wrap_body_id) == second.get_instance_id() and state().path_clear and state().bend_count > 0
		check(entered, "second designed obstruction acquires its own real wrap body", state())
		if entered:
			var old_generation: int = second.generation
			var live_cells: Array[int] = second.exposed_cell_ids()
			var removed_ids: Array[int] = [live_cells[0]]
			second.remove_material_cells(removed_ids)
			await ticks(2)
			var after: Dictionary = state()
			var safe: bool = not after.attached and float(after.tension_n) == 0.0 and int(after.bend_count) == 0 and str(after.reason) == "WRAP LOST"
			check(int(second.generation) != old_generation and safe, "separate wrap-body material mutation drops the stale route force-free", after)
	finish()
