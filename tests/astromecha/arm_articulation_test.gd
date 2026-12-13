extends SceneTree
## Numerical witnesses use the actual authenticated Rapier runtime. The hull
## never receives a hidden landing or position controller; every arm reaction
## comes from its native constraints and pairwise finite motor torque.
const ARM = preload("res://gameplay/astromecha/arms/physical_arm.gd")
const CONFIG = preload("res://gameplay/astromecha/arms/mechanical_config.gd")

var checks: int = 0
var failures: Array[String] = []
var cases: Array[Dictionary] = []
var report_path: String = "user://arm-articulation.json"

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--report="): report_path = arg.trim_prefix("--report=")
	call_deferred("_run")

func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures.append(label)
		push_error("ARM_ARTICULATION " + label)

func json_value(value: Variant) -> Variant:
	if value is Vector3: return [value.x, value.y, value.z]
	if value is Basis: return [json_value(value.x), json_value(value.y), json_value(value.z)]
	if value is Transform3D: return {"origin": json_value(value.origin), "basis": json_value(value.basis)}
	if value is Array:
		var array: Array = []
		for entry in value: array.append(json_value(entry))
		return array
	if value is Dictionary:
		var result: Dictionary = {}
		for key in value: result[key] = json_value(value[key])
		return result
	return value

func ticks(count: int) -> void:
	for index in range(count):
		await physics_frame
		await process_frame

func make_body(at: Vector3, mass_kg: float, size: Vector3, velocity: Vector3, layer: int) -> RigidBody3D:
	var body := RigidBody3D.new()
	body.mass = mass_kg
	body.inertia = CONFIG.box_inertia(mass_kg, size)
	body.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	body.gravity_scale = 0.0
	body.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	body.angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	body.linear_damp = 0.0
	body.angular_damp = 0.0
	body.can_sleep = false
	body.continuous_cd = true
	body.contact_monitor = true
	body.max_contacts_reported = 8
	body.collision_layer = layer
	body.collision_mask = 3
	var box := BoxShape3D.new()
	box.size = size
	var shape := CollisionShape3D.new()
	shape.shape = box
	body.add_child(shape)
	body.position = at
	body.linear_velocity = velocity
	var material := PhysicsMaterial.new()
	material.friction = 0.65
	material.bounce = 0.0
	body.physics_material_override = material
	root.add_child(body)
	body.force_update_transform()
	var rid: RID = body.get_rid()
	PhysicsServer3D.body_reset_mass_properties(rid)
	PhysicsServer3D.body_set_param(rid, PhysicsServer3D.BODY_PARAM_MASS, body.mass)
	PhysicsServer3D.body_set_param(rid, PhysicsServer3D.BODY_PARAM_CENTER_OF_MASS, body.center_of_mass)
	PhysicsServer3D.body_set_param(rid, PhysicsServer3D.BODY_PARAM_INERTIA, body.inertia)
	PhysicsServer3D.body_apply_central_impulse(rid, Vector3.ZERO)
	return body

func make_hull(velocity: Vector3 = Vector3.ZERO) -> RigidBody3D:
	var body: RigidBody3D = make_body(Vector3.ZERO, 12800.0, Vector3(3.7, 4.4, 3.3), velocity, 1)
	body.inertia = Vector3(58000,65000,72000) * (12800.0 / 14000.0)
	PhysicsServer3D.body_set_param(body.get_rid(), PhysicsServer3D.BODY_PARAM_INERTIA, body.inertia)
	PhysicsServer3D.body_apply_central_impulse(body.get_rid(), Vector3.ZERO)
	return body

func free_articulation() -> void:
	var hull: RigidBody3D = make_hull()
	var arm = ARM.new()
	root.add_child(arm)
	check(arm.configure(hull), "free_arm_configures_on_rapier")
	await ticks(3)
	var initial: Dictionary = arm.assembly_snapshot()
	var initial_com: Vector3 = initial.center_of_mass_world_m
	var max_p: float = 0.0
	var max_l: float = 0.0
	var max_l_scale: float = 0.0
	var max_com_drift: float = 0.0
	var max_error: float = 0.0
	var max_hull_omega: float = 0.0
	var samples: Array[Dictionary] = []
	var targets: Array[Vector3] = [Vector3(0.2, 0.4, -4.8), Vector3(-0.8, -0.7, -3.1), Vector3(0.3, -1.0, -5.0), Vector3(0.0,-1.2,-4.25)]
	for phase in range(targets.size()):
		var request: Dictionary = arm.set_target_world(arm.shoulder_world() + hull.global_basis * targets[phase])
		check(bool(request.accepted), "free_target_accepted_" + str(phase))
		for step in range(240):
			await ticks(1)
			var data: Dictionary = arm.assembly_snapshot()
			max_p = maxf(max_p, (data.linear_momentum_ns as Vector3).length())
			max_l = maxf(max_l, (data.angular_momentum_world_kg_m2_s as Vector3).length())
			max_l_scale = maxf(max_l_scale, float(data.angular_momentum_activity_scale_kg_m2_s))
			max_com_drift = maxf(max_com_drift, initial_com.distance_to(data.center_of_mass_world_m))
			max_error = maxf(max_error, arm.constraint_error_m())
			max_hull_omega = maxf(max_hull_omega, hull.angular_velocity.length())
			if step % 12 == 0:
				samples.append({"t_s": (phase * 240 + step) / 60.0, "assembly": data, "arm": arm.snapshot()})
	check(absf(float(initial.total_mass_kg) - 14000.0) < 0.001, "allocation_preserves_14t_assembly_mass")
	check(max_error < 0.035, "native_pin_error_below_35mm_free_articulation")
	check(max_p < 8.0, "internal_actuation_linear_momentum_below_8Ns")
	check(max_l / maxf(max_l_scale, 1.0) < 0.005, "free_articulation_angular_residual_below_0_5pct_observed_activity_scale")
	check(max_com_drift < 0.02, "free_assembly_com_drift_below_20mm")
	check(max_hull_omega > 0.0001, "arm_actuation_reacts_on_hull")
	check(arm.actuator_work_j > 1.0 and arm.actuator_heat_j > 1.0, "actuator_work_and_dissipation_accounted")
	check(arm.enabled, "free_arm_retains_structural_health")
	for actuation in arm.snapshot().actuators:
		check((actuation.delivered_torque_nm as Vector3).length() <= float(actuation.limit_nm) + 0.01, "finite_" + str(actuation.joint) + "_torque")
	check(not bool(arm.set_target_world(arm.shoulder_world() + Vector3(0,0,4)).accepted), "rear_target_rejected")
	cases.append({"case": "free_articulation", "samples": samples, "max_linear_momentum_error_ns": max_p,
		"max_angular_momentum_error_kg_m2_s": max_l, "max_com_drift_m": max_com_drift,
		"peak_angular_momentum_activity_scale_kg_m2_s": max_l_scale, "angular_momentum_residual_fraction": max_l / maxf(max_l_scale, 1.0),
		"max_constraint_error_m": max_error, "max_hull_angular_velocity_rad_s": max_hull_omega,
		"angular_momentum_scope": "THIS_FREE_ARTICULATION_ONLY_EXISTING_CONTACT_BACKEND_BOUNDARY_RETAINED",
		"final": arm.snapshot(), "initial_mass_properties": arm.authored_initial_mass_properties()})
	arm.queue_free()
	hull.queue_free()
	await ticks(2)

func landing(speed: float) -> void:
	var hull: RigidBody3D = make_hull(Vector3(0,0,-speed))
	var arm = ARM.new()
	root.add_child(arm)
	check(arm.configure(hull), "landing_configures_" + str(speed))
	# Broad asteroid-like face is a moving 400t body, never a frozen anchor.
	# The pad starts 0.70m in front; approach and contact occur without a target
	# force, velocity correction or test-controlled attachment.
	var initial_pad: Vector3 = arm.pad_world()
	var rock: RigidBody3D = make_body(Vector3(initial_pad.x, initial_pad.y, initial_pad.z - 3.70), 400000.0, Vector3(8,8,6), Vector3.ZERO, 2)
	arm.track_contact_body(rock)
	var initial_p := Vector3(0,0,-speed * 14000.0)
	var max_error: float = 0.0
	var peak_deceleration: float = 0.0
	var max_p_error: float = 0.0
	var min_reach: float = INF
	var contacts: int = 0
	var hull_contact_frames: int = 0
	var first_contact: float = -1.0
	var first_contact_rows: Array = []
	var first_force_tick: int = -1
	var max_hull_omega: float = 0.0
	var previous_v: Vector3 = hull.linear_velocity
	var samples: Array[Dictionary] = []
	var steps: int = ceili((0.70 / speed + 8.0) * 60.0)
	for step in range(steps):
		await ticks(1)
		var data: Dictionary = arm.assembly_snapshot()
		var arm_state: Dictionary = arm.snapshot()
		if first_contact_rows.is_empty() and not arm_state.contacts.is_empty():
			first_contact_rows = arm_state.contacts.duplicate(true)
		if first_force_tick<0:
			for contact in arm_state.contacts:
				if (contact.impulse_ns as Vector3).length()>0.000001:
					first_force_tick = int(contact.observation_physics_tick)
					break
		var rock_native_velocity: Vector3 = PhysicsServer3D.body_get_state(rock.get_rid(), PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY)
		if int(arm_state.contact_count) > 0:
			contacts += 1
			if first_contact < 0.0: first_contact = step / 60.0
		if hull.get_colliding_bodies().has(rock): hull_contact_frames += 1
		max_error = maxf(max_error, arm.constraint_error_m())
		min_reach = minf(min_reach, float(arm_state.reach_m))
		peak_deceleration = maxf(peak_deceleration, (hull.linear_velocity - previous_v).length() * 60.0)
		previous_v = hull.linear_velocity
		max_hull_omega = maxf(max_hull_omega, hull.angular_velocity.length())
		var p: Vector3 = data.linear_momentum_ns + rock.mass * rock_native_velocity
		max_p_error = maxf(max_p_error, p.distance_to(initial_p))
		if step % 6 == 0:
			samples.append({"t_s": step / 60.0, "assembly": data, "arm": arm_state,
				"rock_position_m": rock.global_position, "rock_velocity_m_s": rock_native_velocity,
				"closed_momentum_ns": p})
	check(contacts > 0, "genuine_contact_at_" + str(speed))
	check(max_error < 0.10, "landing_native_pin_error_below_100mm_" + str(speed))
	check(max_p_error / maxf(initial_p.length(),1.0) < 0.003, "landing_linear_momentum_relative_error_below_0_3pct_" + str(speed))
	check(hull.linear_velocity.z > -speed * 0.85, "arm_contact_decelerates_hull_" + str(speed))
	var first_approach: float = 0.0
	var antecedent_available: bool = not first_contact_rows.is_empty()
	var native_points_finite: bool = not first_contact_rows.is_empty()
	for contact in first_contact_rows:
		var previous: Dictionary = contact.previous_tick_estimate
		antecedent_available = antecedent_available and bool(previous.available)
		if bool(previous.available): first_approach = maxf(first_approach,float(previous.normal_closing_speed_m_s))
		native_points_finite = native_points_finite and (contact.post_solver_link_point_velocity_m_s as Vector3).is_finite() and (contact.post_solver_collider_point_velocity_m_s as Vector3).is_finite()
	check(antecedent_available,"first_contact_has_immediately_preceding_native_states_"+str(speed))
	check(native_points_finite,"native_post_solver_contact_point_velocity_supported_"+str(speed))
	check(absf(first_approach-speed)<maxf(0.03,speed*0.10),"preceding_point_normal_approach_matches_unforced_initial_motion_"+str(speed))
	var retained: Dictionary = arm.snapshot()
	var first_force: Dictionary = retained.first_force_bearing_contact_receipt
	check(not retained.first_native_contact_receipt.is_empty(),"first_native_manifold_receipt_persists_"+str(speed))
	check(not first_force.is_empty() and int(first_force.get("observation_physics_tick",-2))==first_force_tick,"first_force_receipt_preserves_exact_first_observed_tick_"+str(speed))
	var retained_force_valid: bool = not first_force.is_empty()
	var first_force_approach: float = 0.0
	for contact in first_force.get("contacts",[]):
		retained_force_valid = retained_force_valid and (contact.impulse_ns as Vector3).length()>0.000001 and bool(contact.previous_tick_estimate.available)
		if bool(contact.previous_tick_estimate.available): first_force_approach = maxf(first_force_approach,float(contact.previous_tick_estimate.normal_closing_speed_m_s))
	check(retained_force_valid,"retained_first_force_rows_have_positive_impulse_and_antecedent_"+str(speed))
	cases.append({"case": "compliant_landing", "initial_speed_m_s": speed, "samples": samples,
		"contact_frames": contacts, "first_contact_s": first_contact, "minimum_reach_m": min_reach,
		"first_contact_rows":first_contact_rows,"first_contact_previous_tick_normal_approach_m_s":first_approach,
		"first_force_bearing_previous_tick_normal_approach_m_s":first_force_approach,
		"hull_contact_frames": hull_contact_frames,
		"peak_hull_acceleration_m_s2": peak_deceleration, "max_constraint_error_m": max_error,
		"max_linear_momentum_error_ns": max_p_error, "max_hull_angular_velocity_rad_s": max_hull_omega,
		"final_hull_velocity_m_s": hull.linear_velocity, "final_rock_velocity_m_s": rock.linear_velocity,
		"final": arm.snapshot(), "operating_envelope": "EXPLORATORY_NOT_OWNER_ACCEPTANCE"})
	arm.queue_free()
	hull.queue_free()
	rock.queue_free()
	await ticks(2)

func rotating_contact_velocity() -> void:
	# Rotate the entire fixture away from world axes and let the contacted
	# asteroid spin about a principal axis. A hull-speed proxy cannot pass the
	# material point's known nonzero omega-cross-radius witness.
	var frame := Basis.from_euler(Vector3(0.10,0.70,0.20))
	var hull: RigidBody3D = make_hull(frame*Vector3(0,0,-0.25))
	hull.global_basis = frame
	var arm = ARM.new()
	root.add_child(arm)
	check(arm.configure(hull),"rotated_contact_arm_configures")
	var center: Vector3 = frame*Vector3(0,-0.25,-7.90)
	var rock: RigidBody3D = make_body(center,400000.0,Vector3(10,10,6),Vector3.ZERO,2)
	rock.global_basis = frame
	var initial_omega: Vector3 = frame*Vector3(0,0.025,0)
	rock.angular_velocity = initial_omega
	arm.track_contact_body(rock)
	var observed: Array = []
	for step in range(360):
		await ticks(1)
		var state: Dictionary = arm.snapshot()
		if not state.contacts.is_empty():
			observed = state.contacts.duplicate(true)
			break
	var available: bool = not observed.is_empty()
	var maximum_error: float = 0.0
	var point_rotation_speed: float = 0.0
	var nontrivial_world_normal: bool = false
	for row in observed:
		var previous: Dictionary = row.previous_tick_estimate
		available = available and bool(previous.available)
		if bool(previous.available):
			var expected: Vector3 = initial_omega.cross((previous.collider_point_world_m as Vector3)-center)
			maximum_error = maxf(maximum_error,expected.distance_to(previous.collider_point_velocity_m_s))
			point_rotation_speed = maxf(point_rotation_speed,(previous.collider_point_velocity_m_s as Vector3).length())
			nontrivial_world_normal = nontrivial_world_normal or absf((previous.normal_world as Vector3).x)>0.5
	check(available,"rotating_first_contact_has_previous_native_material_states")
	check(point_rotation_speed>0.05,"rotating_contact_point_speed_includes_target_angular_motion")
	check(maximum_error<0.005,"rotating_contact_point_velocity_matches_omega_cross_radius")
	check(nontrivial_world_normal,"contact_normal_is_world_oriented_in_rotated_fixture")
	cases.append({"case":"rotating_contact_velocity","first_contact_rows":observed,
		"initial_target_center_world_m":center,"initial_target_angular_velocity_rad_s":initial_omega,
		"maximum_target_point_velocity_error_m_s":maximum_error,"target_point_rotation_speed_m_s":point_rotation_speed})
	arm.queue_free()
	hull.queue_free()
	rock.queue_free()
	await ticks(2)

func mechanical_stops(sign_value: float) -> void:
	var hull: RigidBody3D = make_hull()
	var arm = ARM.new()
	root.add_child(arm)
	check(arm.configure(hull), "mechanical_limit_configures_" + str(sign_value))
	arm.set_enabled(false)
	await ticks(3)
	var maximum: float = 0.0
	var max_error: float = 0.0
	var max_p: float = 0.0
	var samples: Array[Dictionary] = []
	for step in range(240):
		# Test-only internal wrench: equal/opposite 10kNm drives the disabled
		# elbow into its physical stop. The actuator is genuinely off.
		var torque: Vector3 = arm.upper.global_basis.x * (10000.0 * sign_value)
		arm.forearm.apply_torque(torque)
		arm.upper.apply_torque(-torque)
		await ticks(1)
		var limits: Array[Dictionary] = arm.mechanical_limits_snapshot()
		var elbow_delta: Basis = limits[1].reference_relative_basis
		var signed_angle: float = atan2(elbow_delta.y.z, elbow_delta.y.y)
		maximum = maxf(maximum, absf(signed_angle))
		max_error = maxf(max_error, arm.constraint_error_m())
		var assembly: Dictionary = arm.assembly_snapshot()
		max_p = maxf(max_p, (assembly.linear_momentum_ns as Vector3).length())
		if step % 6 == 0: samples.append({"t_s": step / 60.0, "elbow_angle_rad": signed_angle, "arm": arm.snapshot(), "assembly": assembly})
	check(maximum > 1.30, "disabled_motor_reaches_real_elbow_stop_" + str(sign_value))
	check(maximum < 1.38, "physical_elbow_stop_within_30mrad_" + str(sign_value))
	check(max_error < 0.035, "loaded_stop_retains_pivots_" + str(sign_value))
	check(max_p < 8.0, "loaded_stop_conserves_closed_linear_momentum_" + str(sign_value))
	cases.append({"case":"mechanical_stop", "torque_sign":sign_value,"applied_internal_torque_nm":10000,
		"motor_enabled":false,"max_elbow_angle_rad":maximum,"elbow_limit_rad":1.35,
		"max_constraint_error_m":max_error,"max_linear_momentum_error_ns":max_p,"samples":samples,
		"final":arm.snapshot()})
	arm.queue_free()
	hull.queue_free()
	await ticks(2)

func _run() -> void:
	check(PhysicsServer3D.get_class() == "RapierPhysicsServer3D", "actual_rapier_backend")
	if not failures.is_empty():
		quit(1)
		return
	await free_articulation()
	for speed in [0.25, 0.5, 1.0, 2.0]: await landing(speed)
	await rotating_contact_velocity()
	for sign_value in [-1.0,1.0]: await mechanical_stops(sign_value)
	var source: Dictionary = {}
	if FileAccess.file_exists("res://astromecha-build.json"):
		source = JSON.parse_string(FileAccess.get_file_as_string("res://astromecha-build.json"))
	var result: Dictionary = {"schema": 1, "suite": "arm_articulation", "backend": PhysicsServer3D.get_class(),
		"source":source,
		"rapier": str(PhysicsServer3D.call("get_version")), "engine": Engine.get_version_info(),
		"checks": checks, "failures": failures.size(), "failed_checks": failures,
		"cases": cases, "status": "PASS" if failures.is_empty() else "FAIL", "owner_acceptance": "NOT_RUN"}
	var file := FileAccess.open(report_path, FileAccess.WRITE)
	if file: file.store_string(JSON.stringify(json_value(result), "\t") + "\n")
	print("ARM_ARTICULATION_RESULT " + JSON.stringify({"checks":checks,"failures":failures.size(),"failed_checks":failures,"report":report_path,
		"backend_3d":PhysicsServer3D.get_class(),"rapier_version":str(PhysicsServer3D.call("get_version")),"engine":Engine.get_version_info()}))
	quit(0 if failures.is_empty() else 1)
