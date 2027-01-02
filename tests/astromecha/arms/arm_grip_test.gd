extends SceneTree
## The complete physical arm/grip mechanism, independent of player input. One
## genuine material asteroid receives all reaction. Browser play is separate.
const ARM = preload("res://gameplay/astromecha/arms/physical_arm.gd")
const GRIP = preload("res://gameplay/astromecha/arms/physical_grip.gd")
const CONFIG = preload("res://gameplay/astromecha/arms/mechanical_config.gd")
const ASTEROID = preload("res://gameplay/astromecha/world/asteroid_body.gd")
const GEOMETRY = preload("res://gameplay/astromecha/world/fracture_geometry.gd")

var checks: int = 0
var failures: Array[String] = []
var cases: Array = []
var report_path: String = "user://astromecha-arm-grip.json"

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--report="): report_path = arg.trim_prefix("--report=")
	call_deferred("_run")

func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures.append(label)
		push_error("ASTROMECHA_ARM_GRIP " + label)

func ticks(count: int) -> void:
	for index in range(count):
		await physics_frame
		await process_frame

func json_value(value: Variant) -> Variant:
	if value is Vector3: return [value.x, value.y, value.z]
	if value is Basis: return [json_value(value.x), json_value(value.y), json_value(value.z)]
	if value is Transform3D: return {"origin": json_value(value.origin), "basis": json_value(value.basis)}
	if value is Array:
		var items: Array = []
		for item in value: items.append(json_value(item))
		return items
	if value is Dictionary:
		var result: Dictionary = {}
		for key in value: result[key] = json_value(value[key])
		return result
	return value

func box_material(half: Vector3) -> Array:
	var faces: Array = GEOMETRY._cube()
	var vertices: Array = []
	for face: Dictionary in faces:
		var points := PackedVector3Array()
		for p: Vector3 in face.points:
			var q: Vector3 = p * half / 1.25
			points.append(q)
			GEOMETRY._unique_add(vertices, q)
		face.points = points
	var props: Dictionary = GEOMETRY.polyhedron_properties(faces)
	return [{"id": 101, "faces": faces, "vertices": PackedVector3Array(vertices),
		"volume_m3": props.volume_m3, "center_m": props.center_m,
		"unit_inertia": props.unit_inertia, "radius_m": half.length(),
		"damage_j": 0.0, "seed": 1221, "fracture_level": 0}]

func make_fixture(target_mass: float, fragment: bool = false, moving: bool = false) -> Dictionary:
	var container := Node3D.new()
	root.add_child(container)
	var hull := RigidBody3D.new()
	hull.name = "IndustrialHull"
	hull.mass = 12800.0
	hull.inertia = Vector3(58000, 65000, 72000) * (12800.0 / 14000.0)
	hull.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	hull.gravity_scale = 0.0
	hull.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	hull.angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	hull.linear_damp = 0.0
	hull.angular_damp = 0.0
	hull.can_sleep = false
	hull.continuous_cd = true
	hull.collision_layer = 1
	hull.collision_mask = 2
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(3.7, 4.4, 3.3)
	shape.shape = box
	hull.add_child(shape)
	container.add_child(hull)
	PhysicsServer3D.body_reset_mass_properties(hull.get_rid())
	PhysicsServer3D.body_set_param(hull.get_rid(), PhysicsServer3D.BODY_PARAM_MASS, hull.mass)
	PhysicsServer3D.body_set_param(hull.get_rid(), PhysicsServer3D.BODY_PARAM_CENTER_OF_MASS, Vector3.ZERO)
	PhysicsServer3D.body_set_param(hull.get_rid(), PhysicsServer3D.BODY_PARAM_INERTIA, hull.inertia)
	PhysicsServer3D.body_apply_central_impulse(hull.get_rid(), Vector3.ZERO)
	var arm = ARM.new()
	container.add_child(arm)
	check(arm.configure(hull), "real_arm_configures")
	var half := Vector3.ONE if fragment else Vector3(4, 4, 3)
	var cells: Array = box_material(half)
	var target = ASTEROID.new()
	target.configure(cells, target_mass / float(cells[0].volume_m3),
		"movable_fragment" if fragment else "massive_anchor", Color.GRAY, fragment)
	target.position = arm.pad_world() + Vector3(0, 0, -half.z - 0.12)
	container.add_child(target)
	if moving:
		target.linear_velocity = Vector3(0.05, 0, 0)
		target.angular_velocity = Vector3(0, 0.015, 0)
		target.can_sleep = false
	var grip = GRIP.new()
	container.add_child(grip)
	check(grip.configure(arm), "real_grip_configures")
	return {"container": container, "hull": hull, "arm": arm, "target": target, "grip": grip}

func closed_snapshot(f: Dictionary) -> Dictionary:
	var assembly: Dictionary = f.arm.assembly_snapshot()
	# Compare both sides of the grip at the same native publication phase.
	# Body node velocity properties can lag PhysicsServer state by one tick.
	var p := Vector3.ZERO
	var l := Vector3.ZERO
	var energy: float = 0.0
	var members: Array = [f.hull] + f.arm.get_bodies()
	for body: RigidBody3D in members:
		var velocity: Vector3 = PhysicsServer3D.body_get_state(body.get_rid(), PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY)
		var spin: Vector3 = PhysicsServer3D.body_get_state(body.get_rid(), PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY)
		var center: Vector3 = body.global_transform * body.center_of_mass
		var tensor: Basis = body.global_basis * Basis.from_scale(body.inertia) * body.global_basis.transposed()
		var linear: Vector3 = velocity * body.mass
		p += linear
		l += center.cross(linear) + tensor * spin
		energy += 0.5 * body.mass * velocity.length_squared() + 0.5 * spin.dot(tensor * spin)
	assembly.linear_momentum_ns = p
	assembly.angular_momentum_world_kg_m2_s = l
	assembly.kinetic_energy_j = energy
	assembly.sampling_phase = "native_physics_server_velocities"
	var rock: Dictionary = f.target.momentum_snapshot()
	return {"linear": assembly.linear_momentum_ns + rock.linear_momentum_ns,
		"angular": assembly.angular_momentum_world_kg_m2_s + rock.angular_momentum_world_nms,
		"kinetic_j": assembly.kinetic_energy_j + rock.kinetic_energy_j,
		"assembly": assembly, "target": rock}

func interaction_case(fragment: bool, moving: bool = false) -> void:
	var label: String = "fragment" if fragment else ("moving_anchor" if moving else "massive_anchor")
	var f: Dictionary = make_fixture(5200.0 if fragment else 400000.0, fragment, moving)
	await ticks(3)
	check(bool(f.grip.refresh_candidate().get("available", false)), label + "_actual_tip_surface_available")
	check(bool(f.grip.try_acquire().accepted), label + "_physically_acquired")
	var initial: Dictionary = closed_snapshot(f)
	var start_hull: Vector3 = f.hull.global_position
	var start_target: Vector3 = f.target.global_position
	var samples: Array = []
	var max_p_error: float = 0.0
	var max_l_error: float = 0.0
	var max_joint_error: float = 0.0
	var max_grip_error: float = 0.0
	var external_p := Vector3.ZERO
	var external_l := Vector3.ZERO
	var pull_position := Vector3.ZERO
	var push_velocity := Vector3.ZERO
	var release_linear_jump: float = INF
	var release_spin_jump: float = INF
	var released_p := Vector3.ZERO
	var coast_p_error: float = 0.0
	var after_release_p_change: float = 0.0
	var clear_ticks: int = 0
	var clear_baseline := Vector3.ZERO
	# Settle, pull, settle, push, release/coast, then finish. The only movement
	# commands enter the real arm actuator's bounded reach controller.
	for tick in range(1200):
		var phase: String = "hold"
		if tick == 120: f.arm.set_extension_input(-1.0)
		if tick >= 120 and tick < 300: phase = "pull"
		if tick == 300:
			f.arm.set_extension_input(0.0)
			pull_position = f.hull.global_position
		if tick == 420: f.arm.set_extension_input(1.0)
		if tick >= 420 and tick < 720: phase = "push"
		if tick == 720:
			push_velocity = f.hull.linear_velocity
			var before_linear: Vector3 = f.hull.linear_velocity
			var before_spin: Vector3 = f.hull.angular_velocity
			f.grip.release("operator")
			# Clear the physical pad using the same bounded retract operation a
			# player can request. Contact impulses after latch release remain real.
			f.arm.set_extension_input(-1.0)
			release_linear_jump = before_linear.distance_to(f.hull.linear_velocity)
			release_spin_jump = before_spin.distance_to(f.hull.angular_velocity)
			released_p = closed_snapshot(f).assembly.linear_momentum_ns
		if tick >= 720: phase = "released_coast"
		if tick >= 720 and tick < 840: phase = "released_retract_clearance"
		if tick == 840: f.arm.set_extension_input(0.0)
		# Small deliberate lateral impulse while anchored supplies a measured
		# swing perturbation through the hull; it is not a launch script.
		if tick >= 330 and tick < 390:
			phase = "lateral_swing_load"
			var force := Vector3(600.0, 0.0, 0.0)
			var point: Vector3 = f.hull.global_position
			f.hull.apply_central_force(force)
			external_p += force / 60.0
			external_l += point.cross(force) / 60.0
		await ticks(1)
		var closed: Dictionary = closed_snapshot(f)
		max_p_error = maxf(max_p_error, (closed.linear - initial.linear - external_p).length())
		max_l_error = maxf(max_l_error, (closed.angular - initial.angular - external_l).length())
		max_joint_error = maxf(max_joint_error, f.arm.constraint_error_m())
		max_grip_error = maxf(max_grip_error, f.grip.constraint_error_m)
		if tick >= 720:
			after_release_p_change = maxf(after_release_p_change, (closed.assembly.linear_momentum_ns - released_p).length())
			if int(f.arm.snapshot().contact_count) == 0:
				clear_ticks += 1
				if clear_ticks == 30:
					clear_baseline = closed.assembly.linear_momentum_ns
				if clear_ticks >= 30:
					coast_p_error = maxf(coast_p_error, (closed.assembly.linear_momentum_ns - clear_baseline).length())
			else:
				clear_ticks = 0
		if tick % 6 == 0:
			samples.append({"t_s": tick / 60.0, "phase": phase, "hull_position_m": f.hull.global_position,
				"hull_velocity_m_s": f.hull.linear_velocity, "hull_spin_rad_s": f.hull.angular_velocity,
				"arm": f.arm.snapshot(), "grip": f.grip.snapshot(), "closed": closed,
				"applied_external_impulse_ns": external_p, "applied_external_angular_impulse_nms": external_l})
	check(f.grip.acquisition_count == 1, label + "_single_attachment")
	check(f.grip.release_count == 1 and f.grip.last_reason == "operator", label + "_held_until_deliberate_release")
	check(pull_position.z < start_hull.z - 0.01, label + "_pull_moves_hull_towards_anchor")
	check(push_velocity.z > 0.01, label + "_extension_produces_outbound_momentum")
	check(release_linear_jump < 0.000001 and release_spin_jump < 0.000001, label + "_release_has_no_velocity_write")
	check(f.target.global_position.distance_to(start_target) > 0.001, label + "_anchor_is_real_moving_participant")
	check(max_joint_error < 0.10, label + "_native_joint_error_bounded_100mm")
	check(max_grip_error < f.grip.maximum_constraint_error_m, label + "_grip_error_inside_mechanical_envelope")
	check(max_p_error < 20.0, label + "_closed_linear_momentum_residual_below_20Ns")
	check(f.arm.enabled, label + "_assembly_structural_health")
	check(clear_ticks >= 60, label + "_at_least_one_second_final_contact_free_coast")
	check(coast_p_error < 0.5, label + "_contact_free_assembly_momentum_preserved_below_0_5Ns")
	cases.append({"case": label, "samples": samples, "max_linear_momentum_residual_ns": max_p_error,
		"max_angular_momentum_residual_nms": max_l_error, "maximum_joint_error_m": max_joint_error,
		"maximum_grip_error_m": max_grip_error, "pull_hull_displacement_m": pull_position - start_hull,
		"push_hull_velocity_m_s": push_velocity, "coast_assembly_momentum_residual_ns": coast_p_error,
		"final_contact_free_coast_s": clear_ticks / 60.0,
		"after_release_contact_exchange_changes_assembly_momentum_ns": after_release_p_change,
		"release_linear_discontinuity_m_s": release_linear_jump, "release_spin_discontinuity_rad_s": release_spin_jump,
		"actual_target_mass_kg": f.target.mass, "assembly_mass_kg": f.arm.assembly_snapshot().total_mass_kg,
		"final_arm": f.arm.snapshot(), "final_grip": f.grip.snapshot(),
		"angular_status": "MEASURED_NATIVE_BOUNDARY_NOT_EXACT_CONSERVATION_CLAIM"})
	f.container.queue_free()
	await ticks(3)

func _run() -> void:
	check(PhysicsServer3D.get_class() == "RapierPhysicsServer3D", "actual_rapier_backend")
	await interaction_case(false)
	await interaction_case(true)
	await interaction_case(false, true)
	check(checks >= 49, "all_combined_cases_executed")
	var report: Dictionary = {"schema": 1, "suite": "physical_arm_grip_loop", "cases": cases,
		"checks": checks, "failures": failures.size(), "failed_assertions": failures,
		"backend_3d": PhysicsServer3D.get_class(), "rapier_version": str(PhysicsServer3D.call("get_version")),
		"engine": Engine.get_version_info(), "passed": failures.is_empty(),
		"scope": "Native physical mechanism only; browser controls and owner feel require separate evidence."}
	var file := FileAccess.open(report_path, FileAccess.WRITE)
	if file: file.store_string(JSON.stringify(json_value(report), "  ") + "\n")
	print("ASTROMECHA_ARM_GRIP_RESULT " + JSON.stringify({"checks": checks, "failures": failures.size(),
		"failed_assertions": failures, "backend_3d": PhysicsServer3D.get_class(),
		"rapier_version": str(PhysicsServer3D.call("get_version")), "engine": Engine.get_version_info(), "report": report_path}))
	quit(0 if failures.is_empty() else 1)
