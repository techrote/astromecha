extends SceneTree
## Mathematical/presentation geometry fixtures, separate from Rapier gameplay.
## Body poses here are prescribed fixture conditions, never a virtual-pilot API.
const CAMERA = preload("res://presentation/astromecha/camera_controller.gd")
const SPRING = preload("res://presentation/astromecha/camera_spring.gd")
var checks: Array[Dictionary] = []
var failures: int = 0

func _initialize() -> void:
	_run.call_deferred()

func _check(label: String, passed: bool, detail: Variant = null) -> void:
	checks.append({"check": label, "pass": passed, "detail": detail})
	if not passed:
		failures += 1
		push_error(label + ": " + str(detail))

func _run() -> void:
	var world := Node3D.new()
	root.add_child(world)
	var ship := RigidBody3D.new()
	ship.freeze = true
	world.add_child(ship)
	var artwork := Node3D.new()
	artwork.name = "ReplaceableMechaArtwork"
	ship.add_child(artwork)
	var visual := MeshInstance3D.new()
	var visual_mesh := BoxMesh.new()
	visual_mesh.size = Vector3(8, 6, 8)
	visual.mesh = visual_mesh
	artwork.add_child(visual)
	var view := Camera3D.new()
	world.add_child(view)
	view.current = true
	var controller = CAMERA.new()
	controller.initialize(view, ship)
	var settings := {"camera_follow": "rigid", "camera_distance": 24.0}
	controller.step(0.0, settings)
	_check("cached actual mesh envelope is available", controller.model_bounds.get("mesh_count", 0) == 1 and controller.model_bounds.approximate)
	_check("nominal camera keeps envelope beyond near plane", controller.model_bounds.near_plane_clearance_m > 10.0 and controller.model_bounds.within_viewport)
	var initial: Quaternion = controller.orientation
	var angular_travel: float = 0.0
	var largest_step: float = 0.0
	var min_vertical: float = 1.0
	var max_vertical: float = -1.0
	for i in range(720):
		var before: Quaternion = controller.orientation
		controller.orbit(Vector2(0, TAU / (240.0 * 0.003)))
		var step_angle: float = CAMERA.quaternion_angle(before, controller.orientation)
		angular_travel += step_angle
		largest_step = maxf(largest_step, step_angle)
		min_vertical = minf(min_vertical, controller.basis().z.y)
		max_vertical = maxf(max_vertical, controller.basis().z.y)
	_check("three complete vertical revolutions without poles", absf(angular_travel - TAU * 3.0) < 0.0001 and min_vertical < -0.999 and max_vertical > 0.999, [angular_travel, min_vertical, max_vertical])
	_check("local orbit angular steps are continuous", largest_step < 0.02619, largest_step)
	_check("quaternion returns after complete orbits", CAMERA.quaternion_angle(initial, controller.orientation) < 0.0001)
	for i in range(240):
		controller.orbit(Vector2(TAU / (240.0 * 0.003), 0))
	_check("complete horizontal revolution", CAMERA.quaternion_angle(initial, controller.orientation) < 0.0001)
	controller.orbit(Vector2(530, -740))
	controller.set_orbit_active(false)
	var retained: Quaternion = controller.orientation
	for i in range(30):
		controller.step(1.0 / 60.0, settings)
	_check("orbit release preserves orientation", CAMERA.quaternion_angle(retained, controller.orientation) < 0.0001)
	controller.set_orbit_active(true)
	var roll_start: Quaternion = controller.orientation
	for i in range(60):
		controller.step(1.0 / 60.0, settings, 1.0)
	_check("independent camera roll has measured rate", absf(CAMERA.quaternion_angle(roll_start, controller.orientation) - 0.9) < 0.0001)
	_check("camera operations never alter fixture hull", CAMERA.quaternion_angle(ship.quaternion, Quaternion.IDENTITY) < 0.0001)
	controller.set_orbit_active(false)
	controller.toggle_lock()
	var largest_acquire: float = 0.0
	for i in range(240):
		var before: Quaternion = controller.orientation
		controller.step(1.0 / 60.0, settings)
		largest_acquire = maxf(largest_acquire, CAMERA.quaternion_angle(before, controller.orientation))
	_check("lock acquisition is angular-rate bounded", largest_acquire <= 0.02501, largest_acquire)
	_check("acquisition enters exact full attitude lock", controller.lock_state == "locked" and controller.lock_angle_error_rad < 0.0001, controller.lock_state)
	var maximum_lock_error: float = 0.0
	var maximum_off_axis: float = 0.0
	for i in range(360):
		# Prescribed severe tumbling geometry, explicitly not a gameplay measurement.
		ship.quaternion = (Quaternion(Vector3.UP, i * 0.03) * Quaternion(Vector3.RIGHT, i * 0.014) * Quaternion(Vector3.BACK, i * 0.02)).normalized()
		controller.step(1.0 / 60.0, settings)
		maximum_lock_error = maxf(maximum_lock_error, CAMERA.quaternion_angle(controller.orientation, ship.get_global_transform_interpolated().basis.get_rotation_quaternion()))
		var relative: Vector3 = ship.get_global_transform_interpolated().basis.transposed() * (view.global_position - ship.get_global_transform_interpolated().origin)
		maximum_off_axis = maxf(maximum_off_axis, Vector2(relative.x, relative.y).length())
	_check("locked orientation follows complete tumbling basis exactly", maximum_lock_error < 0.0001, maximum_lock_error)
	_check("locked camera remains directly astern", maximum_off_axis < 0.0001, maximum_off_axis)
	retained = controller.orientation
	controller.toggle_lock()
	controller.step(1.0 / 60.0, settings)
	_check("unlock retains exact view quaternion", CAMERA.quaternion_angle(retained, controller.orientation) < 0.0001)
	controller.toggle_lock()
	controller.set_orbit_active(true)
	_check("deliberate orbit visibly disengages lock", not controller.lock_requested and controller.lock_state == "free")
	controller.set_orbit_active(false)
	for damping in [0.7, 1.0, 1.3]:
		for omega in [2.0, 3.5, 6.0]:
			var start := Vector3(0.5, -0.25, 0.7)
			var velocity := Vector3(0.3, 0.2, -0.5)
			var acceleration := Vector3(2.0, -0.5, 1.25)
			var truth: Array[Vector3] = SPRING.advance(start, velocity, acceleration, omega, damping, 2.0)
			var largest_error: float = 0.0
			for frequency in [30, 60, 120]:
				var state: Array[Vector3] = [start, velocity]
				for i in range(frequency * 2):
					state = SPRING.advance(state[0], state[1], acceleration, omega, damping, 1.0 / frequency)
				largest_error = maxf(largest_error, state[0].distance_to(truth[0]) + state[1].distance_to(truth[1]))
			var irregular: Array[Vector3] = [start, velocity]
			var elapsed: float = 0.0
			var step_index: int = 0
			var intervals: Array[float] = [0.011, 0.041, 0.007, 0.025, 0.016, 0.113]
			while elapsed < 2.0:
				var dt: float = minf(intervals[step_index % intervals.size()], 2.0 - elapsed)
				irregular = SPRING.advance(irregular[0], irregular[1], acceleration, omega, damping, dt)
				elapsed += dt
				step_index += 1
			largest_error = maxf(largest_error, irregular[0].distance_to(truth[0]) + irregular[1].distance_to(truth[1]))
			_check("analytic spring rate invariance w=%.1f z=%.1f" % [omega, damping], largest_error < 0.00002, largest_error)
			var coast: Array[Vector3] = SPRING.advance(truth[0], truth[1], Vector3.ZERO, omega, damping, 12.0)
			_check("relative damping removes coasting lag w=%.1f z=%.1f" % [omega, damping], coast[0].length() < 0.0001, coast[0].length())
	ship.quaternion = Quaternion.IDENTITY
	controller.initialize(view, ship)
	controller.step(0.0, settings)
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
	controller.initialize(view, ship)
	controller.step(0.0, settings)
	_check("camera clearance volume shortens obstructed arm", controller.blocked and view.global_position.z < 11.0 and not controller.clearance_failed, controller.get_observation())
	obstruction.queue_free()
	await physics_frame
	await physics_frame
	var prior_distance: float = controller.separation
	controller.step(1.0 / 60.0, settings)
	_check("obstruction release avoids distance snap", controller.separation - prior_distance < 0.7, controller.separation - prior_distance)
	for i in range(90):
		controller.step(1.0 / 60.0, settings)
	_check("obstruction recovery restores nominal distance", controller.actual_position.distance_to(controller.nominal_position) < 0.001)
	settings.camera_follow = "elastic_3d"
	controller.step(0.8, settings)
	_check("large frame interval resets bounded spring", controller.spring_displacement.is_finite() and controller.spring_displacement.length() < 0.001)
	print("ASTROMECHA_CAMERA_RESULT " + JSON.stringify({"suite": "camera presentation geometry and analytical dynamics", "checks": checks, "failures": failures, "qualification_boundary": "prescribed geometry and spring math; actual ordinary-input Rapier/browser campaign is separate"}))
	world.queue_free()
	await process_frame
	quit(0 if failures == 0 else 1)
