extends SceneTree
## Standalone point-grip qualification on genuine Rapier bodies. This suite
## does not claim articulated-arm gameplay or owner control-feel acceptance.
const GRIP = preload("res://gameplay/astromecha/arms/physical_grip.gd")
const FIXTURE = preload("res://tests/astromecha/arms/grip_fixture_arm.gd")
const ASTEROID = preload("res://gameplay/astromecha/world/asteroid_body.gd")
const GEOMETRY = preload("res://gameplay/astromecha/world/fracture_geometry.gd")

var checks: int = 0
var failures: Array[String] = []
var metrics: Dictionary = {}
var samples: Array = []
var report_path: String = "user://astromecha-grip.json"
var _serial: int = 0
var diagnostic_no_contact: bool = false

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--report="):
			report_path = arg.trim_prefix("--report=")
		if arg == "--diagnostic-no-contact":
			diagnostic_no_contact = true
	call_deferred("_run")

func check(value: bool, label: String) -> void:
	checks += 1
	if not value:
		failures.append(label)
		push_error("ASTROMECHA_GRIP " + label)

func ticks(count: int) -> void:
	for index in range(count):
		await physics_frame
		await process_frame

func make_cell(id: int, center: Vector3 = Vector3.ZERO, half_size: Vector3 = Vector3.ONE) -> Dictionary:
	var faces: Array = GEOMETRY._cube()
	var vertices: Array = []
	for face: Dictionary in faces:
		var points := PackedVector3Array()
		for p: Vector3 in face.points:
			var scaled: Vector3 = p * half_size / 1.25 + center
			points.append(scaled)
			GEOMETRY._unique_add(vertices, scaled)
		face.points = points
	var props: Dictionary = GEOMETRY.polyhedron_properties(faces)
	return {"id": id, "faces": faces, "vertices": PackedVector3Array(vertices),
		"volume_m3": props.volume_m3, "center_m": props.center_m,
		"unit_inertia": props.unit_inertia, "radius_m": half_size.length(),
		"damage_j": 0.0, "seed": 111, "fracture_level": 0}

func make_fixture(target_mass_kg: float = 10000.0, options: Dictionary = {}, two_cells: bool = false) -> Dictionary:
	_serial += 1
	var container := Node3D.new()
	container.name = "GripCase_%d" % _serial
	root.add_child(container)
	var pad := RigidBody3D.new()
	pad.name = "PhysicalPad"
	pad.mass = 180.0
	pad.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	pad.center_of_mass = Vector3.ZERO
	pad.inertia = Vector3.ONE * (0.4 * pad.mass * 0.32 * 0.32)
	pad.gravity_scale = 0.0
	pad.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	pad.angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	pad.linear_damp = 0.0
	pad.angular_damp = 0.0
	pad.can_sleep = false
	pad.continuous_cd = true
	pad.collision_layer = 4
	pad.collision_mask = 2
	var collider := CollisionShape3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius = 0.32
	collider.shape = sphere
	pad.add_child(collider)
	container.add_child(pad)
	# Match the production arm's explicit Rapier mass-publication transaction.
	PhysicsServer3D.body_reset_mass_properties(pad.get_rid())
	PhysicsServer3D.body_set_param(pad.get_rid(), PhysicsServer3D.BODY_PARAM_MASS, pad.mass)
	PhysicsServer3D.body_set_param(pad.get_rid(), PhysicsServer3D.BODY_PARAM_CENTER_OF_MASS, Vector3.ZERO)
	PhysicsServer3D.body_set_param(pad.get_rid(), PhysicsServer3D.BODY_PARAM_INERTIA, pad.inertia)
	PhysicsServer3D.body_apply_central_impulse(pad.get_rid(), Vector3.ZERO)
	var cells: Array = [make_cell(10)]
	if two_cells:
		cells.append(make_cell(11, Vector3(2.0, 0, 0)))
	var asteroid = ASTEROID.new()
	asteroid.name = "MaterialTarget"
	asteroid.configure(cells, target_mass_kg / (8.0 * cells.size()), "grip_target_%d" % _serial, Color.GRAY)
	asteroid.position = Vector3(0, 0, -1.47)
	asteroid.collision_mask = 7
	asteroid.can_sleep = false
	container.add_child(asteroid)
	if diagnostic_no_contact:
		# A separately labelled diagnostic isolates the force-pair integration.
		# Product arm/environment collisions are never disabled by this switch.
		pad.add_collision_exception_with(asteroid)
		asteroid.add_collision_exception_with(pad)
	var arm = FIXTURE.new()
	arm.end_effector = pad
	container.add_child(arm)
	var grip = GRIP.new()
	container.add_child(grip)
	check(grip.configure(arm, options), "fixture_grip_configured_%d" % _serial)
	return {"container": container, "pad": pad, "body": asteroid, "arm": arm, "grip": grip}

func dispose(fixture: Dictionary) -> void:
	if is_instance_valid(fixture.container):
		fixture.container.queue_free()
	await process_frame
	await ticks(2)

func vector(v: Vector3) -> Array:
	return [v.x, v.y, v.z]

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

func pad_snapshot(pad: RigidBody3D) -> Dictionary:
	var velocity: Vector3 = PhysicsServer3D.body_get_state(pad.get_rid(), PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY)
	var spin: Vector3 = PhysicsServer3D.body_get_state(pad.get_rid(), PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY)
	var center: Vector3 = pad.global_transform * pad.center_of_mass
	var tensor: Basis = pad.global_basis * Basis.from_scale(pad.inertia) * pad.global_basis.transposed()
	var p: Vector3 = velocity * pad.mass
	return {"linear": p, "angular": center.cross(p) + tensor * spin,
		"kinetic_j": 0.5 * pad.mass * velocity.length_squared() + 0.5 * spin.dot(tensor * spin),
		"velocity": velocity, "spin": spin, "center": center}

func total_snapshot(fixture: Dictionary) -> Dictionary:
	var pad: Dictionary = pad_snapshot(fixture.pad)
	var target: Dictionary = fixture.body.momentum_snapshot()
	return {"linear": pad.linear + target.linear_momentum_ns,
		"angular": pad.angular + target.angular_momentum_world_nms,
		"kinetic_j": pad.kinetic_j + target.kinetic_energy_j}

func analytic_tests() -> void:
	var highest_residual: float = 0.0
	var highest_shear_couple: float = 0.0
	for index in range(64):
		var error := Vector3(sin(index * 0.73), cos(index * 0.41), sin(index * 1.13)) * 0.24
		var relative := Vector3(cos(index * 0.37), sin(index * 0.61), cos(index * 0.97)) * 0.7
		var wrench: Dictionary = GRIP.evaluate_wrench(error, relative, 30000.0, 2400.0, 26000.0)
		var force: Vector3 = wrench.delivered_force_n
		var p := Vector3(14.0 + index, -4.0, 3.0)
		var a: Vector3 = p - error * 0.5
		var b: Vector3 = p + error * 0.5
		var residual: Vector3 = p.cross(force) + p.cross(-force)
		highest_residual = maxf(highest_residual, residual.length())
		highest_shear_couple = maxf(highest_shear_couple, (a.cross(force) + b.cross(-force)).length())
		check(residual.length() < 0.0001, "common_point_angular_pair_%d" % index)
		check(float(wrench.requested_damping_power_w) <= 0.0001, "damping_nonpositive_power_%d" % index)
		check(force.length() <= 26000.01, "force_finite_%d" % index)
	metrics.analytic = {"common_point_max_angular_residual_nm": highest_residual,
		"uncorrected_separated_anchor_damping_max_couple_nm": highest_shear_couple,
		"interpretation": "The common virtual contact point removes a real parasitic angular couple from noncentral point damping."}
	var clamped: Dictionary = GRIP.evaluate_wrench(Vector3.ONE * 40.0, Vector3.ONE * -80.0, 30000, 2400, 26000)
	check(bool(clamped.saturated), "large_error_demand_saturates")
	check((clamped.delivered_force_n as Vector3).length() <= 26000.01, "saturated_delivered_force_finite")
	var cell: Dictionary = make_cell(1)
	check(absf(float(cell.volume_m3) - 8.0) < 0.0001, "fixture_box_volume_exact")

func acquisition_lifecycle_tests() -> void:
	var f: Dictionary = make_fixture(10000.0, {}, true)
	f.body.can_sleep = true
	await ticks(3)
	var c: Dictionary = f.grip.refresh_candidate(Vector3(1000, 0, -1000))
	check(bool(c.get("available", false)), "actual_pad_bounded_contact_available")
	check(float(c.get("distance_m", INF)) < 0.16, "acquisition_measures_actual_pad_gap")
	var acquired: Dictionary = f.grip.try_acquire()
	check(bool(acquired.accepted), "explicit_grip_acquires_real_material")
	check(not f.body.can_sleep, "manipulated_asteroid_remains_dynamic_momentum_carrier")
	check(f.arm.gripped, "grip_notifies_actuator_contract")
	check(not bool(f.grip.try_acquire().accepted), "duplicate_attachment_rejected")
	var stable_anchor: Vector3 = f.grip.anchor_world()
	var unrelated_ids: Array[int] = [11]
	f.body.remove_material_cells(unrelated_ids)
	check(f.grip.validate_attachment() == "valid", "unrelated_excavation_preserves_supported_material")
	check(f.grip.anchor_world().distance_to(stable_anchor) < 0.0001, "com_principal_rebuild_preserves_authored_anchor")
	check(int(f.grip.snapshot().generation) == f.body.generation, "geometry_generation_fence_revalidated")
	var before_linear: Vector3 = f.pad.linear_velocity
	var before_spin: Vector3 = f.pad.angular_velocity
	f.grip.release("operator")
	check(not f.body.can_sleep, "release_does_not_reenable_velocity_discarding_sleep")
	check(f.pad.linear_velocity == before_linear and f.pad.angular_velocity == before_spin, "release_does_not_write_pad_velocity")
	check(not f.grip.active and not f.arm.gripped, "release_clears_physical_authority")
	check(f.grip.try_acquire().reason == "cooldown", "release_hysteresis_prevents_latch_chatter")
	await dispose(f)

	f = make_fixture(10000.0, {}, true)
	await ticks(3)
	check(bool(f.grip.try_acquire().accepted), "support_removal_fixture_acquired")
	var removed_ids: Array[int] = [10]
	f.body.remove_material_cells(removed_ids)
	check(f.grip.validate_attachment() == "support_removed", "deleted_support_cell_detected")
	await ticks(2)
	check(not f.grip.active and f.grip.last_reason == "support_removed", "deleted_support_safely_released")
	await dispose(f)

	f = make_fixture()
	await ticks(3)
	check(bool(f.grip.try_acquire().accepted), "deleted_body_fixture_acquired")
	f.body.queue_free()
	await ticks(3)
	check(not f.grip.active and f.grip.last_reason == "body_removed", "deleted_body_leaves_no_stale_constraint")
	f.container.queue_free()
	await process_frame

	f = make_fixture()
	f.body.position.z = -5.0
	await ticks(3)
	check(not bool(f.grip.refresh_candidate(Vector3(0, 0, -5)).available), "distant_cursor_target_cannot_acquire")
	await dispose(f)

	f = make_fixture()
	f.pad.linear_velocity = Vector3(2.0, 0, 0)
	await ticks(2)
	check(f.grip.try_acquire().reason == "excessive_relative_speed", "fast_contact_refused")
	await dispose(f)

	# Replay the observed heavy-body sleep loss with a small real drift. Once
	# the latch opens and the pad is retired, no external force remains.
	f = make_fixture()
	f.body.can_sleep = true
	f.body.linear_velocity = Vector3(0.01, 0.0, 0.0)
	f.pad.linear_velocity = Vector3(0.01, 0.0, 0.0)
	await ticks(3)
	check(bool(f.grip.try_acquire().accepted), "slow_dynamic_sleep_regression_acquired")
	await ticks(90)
	f.grip.release("operator")
	f.pad.queue_free()
	await ticks(3)
	var initial_coast: Vector3 = f.body.native_linear_velocity()
	await ticks(180)
	var final_coast: Vector3 = f.body.native_linear_velocity()
	check(initial_coast.length() > 0.005, "sleep_regression_has_meaningful_initial_momentum")
	check(final_coast.distance_to(initial_coast) < 0.000001, "released_target_keeps_low_speed_momentum_past_sleep_timeout")
	metrics.released_target_low_speed_coast = {"initial_velocity_m_s": vector(initial_coast),
		"final_velocity_m_s": vector(final_coast), "elapsed_s": 3.0, "can_sleep": f.body.can_sleep}
	await dispose(f)

func native_momentum_tests() -> void:
	var cases: Array = []
	for ratio in [0.25, 1.0, 10.0, 10000.0]:
		var f: Dictionary = make_fixture(180.0 * ratio)
		f.pad.linear_velocity = Vector3(0.12, 0, 0)
		f.body.linear_velocity = Vector3(0.12, 0, 0)
		await ticks(3)
		check(bool(f.grip.try_acquire().accepted), "mass_ratio_acquired_%s" % ratio)
		await ticks(1)
		var initial: Dictionary = total_snapshot(f)
		var external_p := Vector3.ZERO
		var external_l := Vector3.ZERO
		var maximum_p_error: float = 0.0
		var maximum_l_error: float = 0.0
		var maximum_error_m: float = 0.0
		var maximum_force: float = 0.0
		# A physically external actuator load is applied to the free pad at its
		# real surface; both its force and angular impulse enter the ledger.
		for tick in range(240):
			if tick >= 40 and tick < 100:
				var force := Vector3(25.0, 0.0, -45.0)
				var point: Vector3 = f.arm.pad_world()
				f.pad.apply_force(force, point - f.pad.global_position)
				external_p += force / 60.0
				external_l += point.cross(force) / 60.0
			await ticks(1)
			var current: Dictionary = total_snapshot(f)
			var p_error: float = (current.linear - initial.linear - external_p).length()
			var l_error: float = (current.angular - initial.angular - external_l).length()
			maximum_p_error = maxf(maximum_p_error, p_error)
			maximum_l_error = maxf(maximum_l_error, l_error)
			maximum_error_m = maxf(maximum_error_m, f.grip.constraint_error_m)
			if not f.grip.last_wrench.is_empty():
				maximum_force = maxf(maximum_force, (f.grip.last_wrench.delivered_force_n as Vector3).length())
			if tick % 12 == 0:
				var actual_force: float = (f.grip.last_wrench.get("delivered_force_n", Vector3.ZERO) as Vector3).length()
				samples.append({"case": "mass_ratio_%s" % ratio, "time_s": tick / 60.0,
					"linear_error_ns": p_error, "angular_error_nms": l_error,
					"constraint_error_m": f.grip.constraint_error_m, "delivered_force_n": actual_force,
					"running_peak_force_n": maximum_force,
					"pad_velocity_m_s": vector(f.pad.linear_velocity),
					"target_velocity_m_s": vector(f.body.native_linear_velocity()),
					"kinetic_energy_j": current.kinetic_j, "grip": f.grip.snapshot()})
		check(f.grip.active, "loaded_grip_remains_attached_ratio_%s" % ratio)
		# The one-fixed-step external-force publication allowance is explicit;
		# native tests also report the strict raw residual, never erase it.
		check(maximum_p_error < 2.0, "linear_impulse_ledger_ratio_%s" % ratio)
		check(maximum_l_error < 3.0, "angular_impulse_ledger_ratio_%s" % ratio)
		check(maximum_force <= f.grip.force_limit_n + 0.01, "native_finite_force_ratio_%s" % ratio)
		check(f.body.native_linear_velocity().distance_to(Vector3(0.12, 0, 0)) > 0.000001, "target_receives_reaction_ratio_%s" % ratio)
		var pad_before: Dictionary = pad_snapshot(f.pad)
		var target_before: Dictionary = f.body.momentum_snapshot()
		f.grip.release("operator")
		var pad_released: Dictionary = pad_snapshot(f.pad)
		var target_released: Dictionary = f.body.momentum_snapshot()
		check((pad_before.velocity as Vector3).distance_to(pad_released.velocity) < 0.000001, "pad_release_no_instantaneous_kick_ratio_%s" % ratio)
		check((target_before.linear_velocity_m_s as Vector3).distance_to(target_released.linear_velocity_m_s) < 0.000001, "target_release_no_instantaneous_kick_ratio_%s" % ratio)
		cases.append({"mass_ratio": ratio, "pad_mass_kg": f.pad.mass, "target_mass_kg": f.body.mass,
			"maximum_linear_ledger_residual_ns": maximum_p_error,
			"maximum_angular_ledger_residual_nms": maximum_l_error,
			"maximum_constraint_error_m": maximum_error_m, "maximum_force_n": maximum_force,
			"external_linear_impulse_ns": vector(external_p), "external_angular_impulse_nms": vector(external_l),
			"grip": f.grip.snapshot()})
		await dispose(f)
	metrics.native_mass_ratios = cases

func overload_test() -> void:
	var f: Dictionary = make_fixture(100000.0, {"tension_limit_n": 100.0, "overload_grace_s": 0.08})
	await ticks(3)
	check(bool(f.grip.try_acquire().accepted), "overload_fixture_acquired")
	await ticks(20)
	check(not f.grip.active and f.grip.last_reason == "overload", "sustained_excess_load_releases_predictably")
	check(f.grip.release_count == 1, "overload_does_not_chatter_repeatedly")
	metrics.overload = f.grip.snapshot()
	await dispose(f)

func native_immediate_wrench_tests() -> void:
	var results: Array = []
	for target_mass in [180.0, 5200.0, 400000.0]:
		var f: Dictionary = make_fixture(target_mass, {}, true)
		# Isolate each real force transaction from intervening solver/contact
		# work. Collisions remain enabled; only this test schedules grip.step.
		f.grip.set_physics_process(false)
		f.body.angular_velocity = Vector3(0.0, 0.0, 0.02)
		await ticks(3)
		check(bool(f.grip.try_acquire().accepted), "instant_native_pair_acquired_%s" % target_mass)
		var max_linear: float = 0.0
		var max_angular: float = 0.0
		var max_work: float = 0.0
		var accumulated_absolute_work: float = 0.0
		var rows: Array = []
		for index in range(40):
			await ticks(1)
			var before: Dictionary = total_snapshot(f)
			var old_work: float = f.grip.total_pair_work_j
			f.grip.step(1.0 / 60.0)
			var after: Dictionary = total_snapshot(f)
			var work: float = f.grip.total_pair_work_j - old_work
			var energy_delta: float = after.kinetic_j - before.kinetic_j
			max_linear = maxf(max_linear, (after.linear - before.linear).length())
			max_angular = maxf(max_angular, (after.angular - before.angular).length())
			max_work = maxf(max_work, absf(work - energy_delta))
			accumulated_absolute_work += absf(work)
			rows.append({"tick": Engine.get_physics_frames(), "linear_residual_ns": after.linear - before.linear,
				"angular_residual_nms": after.angular - before.angular, "kinetic_change_j": energy_delta,
				"delivered_work_j": work, "work_residual_j": work - energy_delta,
				"delivered_force_n": f.grip.last_wrench.get("delivered_force_n", Vector3.ZERO)})
		check(max_linear < 0.01, "instant_native_pair_linear_balance_%s" % target_mass)
		check(max_angular < 0.01, "instant_native_pair_angular_balance_%s" % target_mass)
		check(max_work < 0.01, "instant_native_pair_work_matches_kinetic_change_%s" % target_mass)
		check(accumulated_absolute_work > 0.1, "instant_native_work_evidence_is_nonzero_%s" % target_mass)
		results.append({"target_mass_kg": target_mass, "maximum_linear_residual_ns": max_linear,
			"maximum_angular_residual_nms": max_angular, "maximum_work_residual_j": max_work,
			"accumulated_absolute_work_j": accumulated_absolute_work, "samples": rows})
		await dispose(f)
	metrics.instant_native_wrench_transactions = results

func _run() -> void:
	check(PhysicsServer3D.get_class() == "RapierPhysicsServer3D", "actual_rapier_3d_backend")
	check(str(Engine.get_version_info().string).begins_with("4.7.2"), "pinned_godot_472")
	analytic_tests()
	await acquisition_lifecycle_tests()
	await native_momentum_tests()
	await native_immediate_wrench_tests()
	await overload_test()
	check(checks >= 260, "all_planned_cases_executed")
	var report: Dictionary = {"schema": 1, "mission": "ARTICULATED-CONTACT-AND-GRAPPLE-LOCOMOTION-001",
		"suite": "standalone_physical_grip", "engine": Engine.get_version_info(),
		"backend": PhysicsServer3D.get_class(), "backend_3d": PhysicsServer3D.get_class(),
		"rapier_version": str(PhysicsServer3D.call("get_version")),
		"checks": checks, "failures": failures.size(), "failed_assertions": failures,
		"metrics": metrics, "samples": samples, "passed": failures.is_empty(),
		"diagnostic_pad_target_collision_disabled": diagnostic_no_contact,
		"evidence_kind": "analytical_and_native_grip_only_not_arm_or_player_acceptance"}
	var file := FileAccess.open(report_path, FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(json_value(report), "  ") + "\n")
	print("ASTROMECHA_GRIP_RESULT " + JSON.stringify({"checks": checks, "failures": failures.size(),
		"failed_assertions": failures, "report": report_path, "backend_3d": PhysicsServer3D.get_class(),
		"rapier_version": str(PhysicsServer3D.call("get_version")), "engine": Engine.get_version_info()}))
	quit(0 if failures.is_empty() else 1)
