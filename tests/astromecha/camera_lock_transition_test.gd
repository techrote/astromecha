extends SceneTree
## Regression for a measured 3D-to-axial camera acquisition discontinuity.
## These are prescribed presentation fixtures on actual Rapier, not pilot inputs.
const CAMERA = preload("res://presentation/astromecha/camera_controller.gd")
var checks: Array[Dictionary] = []
var failures: int = 0
func _initialize() -> void:
	_run.call_deferred()
func check(label: String, passed: bool, detail: Variant = null) -> void:
	checks.append({"check": label, "pass": passed, "detail": detail})
	if not passed:
		failures += 1
		push_error(label + ": " + str(detail))
func prepare_offset(c: RefCounted, view: Camera3D, ship: RigidBody3D, options: Dictionary) -> void:
	ship.linear_velocity = Vector3.ZERO
	c.initialize(view, ship)
	c.step(0.0, options)
	for tick in range(120):
		ship.linear_velocity = Vector3(2.0 * float(tick + 1) / 60.0, 0, 0)
		c.step(1.0 / 60.0, options)
func _run() -> void:
	check("actual Rapier3D fixture backend", PhysicsServer3D.get_class() == "RapierPhysicsServer3D", PhysicsServer3D.get_class())
	var world := Node3D.new()
	root.add_child(world)
	var ship := RigidBody3D.new()
	ship.freeze = true
	world.add_child(ship)
	var view := Camera3D.new()
	world.add_child(view)
	var c = CAMERA.new()
	var options := {"camera_follow": "elastic_3d", "camera_omega": 2.0, "camera_damping": 1.0, "camera_max_displacement": 3.0, "camera_distance": 24.0}
	prepare_offset(c, view, ship, options)
	var before: Dictionary = c.get_observation()
	check("fixture reaches a meaningful lateral elastic offset", absf(c.spring_displacement.x) > 0.4, c.spring_displacement.x)
	c.set_lock(true)
	c.step(1.0 / 60.0, options)
	var after: Dictionary = c.get_observation()
	var first_step_m: float = (after.actual_position as Vector3).distance_to(before.actual_position)
	var first_lateral_m: float = absf(c.actual_position.x - (before.actual_position as Vector3).x)
	check("R no longer erases existing lateral lag in one frame", first_lateral_m < 0.005, first_lateral_m)
	check("first total step contains bounded ordinary height transition", first_step_m < 0.11, first_step_m)
	check("position acquisition remains explicitly distinguishable from lock", after.position_acquisition_active and after.lock_state == "acquiring")
	var angular_step: float = CAMERA.quaternion_angle(before.orientation, after.orientation)
	check("positional acquisition does not invent angular movement", angular_step < 0.00001, angular_step)
	var largest_lateral_step: float = first_lateral_m
	var previous: Vector3 = c.actual_position
	for index in range(45):
		c.step(1.0 / 60.0, options)
		largest_lateral_step = maxf(largest_lateral_step, absf(c.actual_position.x - previous.x))
		previous = c.actual_position
		if index == 12:
			check("lock label waits for remaining lateral acquisition", c.lock_state == "acquiring" and c.acquisition_offset.length() > 0.1)
	check("lateral acquisition has a bounded continuous trajectory", largest_lateral_step < 0.05, largest_lateral_step)
	check("finite acquisition reaches exact axial lock", c.lock_state == "locked" and c.acquisition_offset == Vector3.ZERO and absf(c.actual_position.x - ship.global_position.x) < 0.00001)
	prepare_offset(c, view, ship, options)
	c.set_lock(true)
	for index in range(12):
		c.step(1.0 / 60.0, options)
	var before_unlock: Vector3 = c.actual_position
	c.set_lock(false)
	c.step(1.0 / 60.0, options)
	var unlock_lateral_step: float = absf(c.actual_position.x - before_unlock.x)
	check("mid-acquisition unlock preserves residual lateral state", unlock_lateral_step < 0.05 and c.spring_displacement.length() > 0.1, unlock_lateral_step)
	check("unlock returns to actual 3D elastic following", c.lock_state == "free" and c.effective_follow_model == "elastic_3d" and c.acquisition_offset == Vector3.ZERO)
	prepare_offset(c, view, ship, options)
	c.set_lock(true)
	c.step(1.0 / 60.0, options)
	var obstruction := StaticBody3D.new()
	obstruction.collision_layer = 2
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(5, 5, 2)
	shape.shape = box
	obstruction.add_child(shape)
	obstruction.position = Vector3(0, 1.5, 12)
	world.add_child(obstruction)
	await physics_frame
	await physics_frame
	c.step(1.0 / 60.0, options)
	check("real obstruction clears stored acquisition energy", c.blocked and not c.get_observation().position_acquisition_active and c.acquisition_offset == Vector3.ZERO and c.spring_relative_velocity == Vector3.ZERO)
	print("ASTROMECHA_LOCK_TRANSITION_RESULT " + JSON.stringify({"scope": "prescribed camera geometry on actual Rapier; ordinary-input paired browser recordings are separate", "checks": checks, "failures": failures, "backend": PhysicsServer3D.get_class(), "first_step_m": first_step_m, "first_lateral_step_m": first_lateral_m, "maximum_lateral_step_m": largest_lateral_step, "mid_acquisition_unlock_lateral_step_m": unlock_lateral_step, "angular_step_rad": angular_step}))
	world.queue_free()
	await process_frame
	quit(0 if failures == 0 else 1)
