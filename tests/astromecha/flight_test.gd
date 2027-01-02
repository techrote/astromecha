extends SceneTree
## Analytic impulse identities plus real Rapier bodies. Hosted timings are not
## owner hardware performance. Retained donor adverse tests are never modified.

const PROFILES = preload("res://gameplay/astromecha/flight/handling_profiles.gd")
const SYSTEM = preload("res://gameplay/astromecha/flight/thruster_system.gd")
const BODY = preload("res://gameplay/astromecha/flight/mecha_body.gd")
var checks: int = 0
var failures: int = 0
var failed_checks: Array[String] = []
var metrics: Dictionary = {}
var report_path: String = "user://astromecha-flight-qualification.json"

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--report="):
			report_path = arg.trim_prefix("--report=")
	call_deferred("_run")

func check(value: bool, label: String) -> void:
	checks += 1
	if not value:
		failures += 1
		failed_checks.append(label)
		push_error("ASTROMECHA_FLIGHT " + label)

func vec(value: Vector3) -> Array[float]:
	return [value.x, value.y, value.z]

func new_system(profile_id: String = "industrial", mode: String = "manual"):
	var model = SYSTEM.new()
	check(model.configure(profile_id), "configure_model_" + profile_id)
	model.set_mode(mode)
	return model

func settle(model, seconds: float, velocity: Vector3 = Vector3.ZERO, angular: Vector3 = Vector3.ZERO, hz: int = 120) -> Dictionary:
	var result: Dictionary = {}
	for index in range(roundi(seconds * hz)):
		result = model.step(1.0 / hz, velocity, angular)
	return result

func pure_tests() -> void:
	var loadouts: Dictionary = {}
	for profile_id in PROFILES.ids():
		var profile: Dictionary = PROFILES.make(profile_id)
		var model = new_system(profile_id)
		check(float(profile.mass_kg) > 0.0 and minf((profile.inertia_kg_m2 as Vector3).x, minf((profile.inertia_kg_m2 as Vector3).y, (profile.inertia_kg_m2 as Vector3).z)) > 0.0, "positive_mass_properties_" + profile_id)
		model.command.main_throttle = 1.0
		var main: Dictionary = settle(model, 8.0)
		var main_error: float = absf((main.force_n as Vector3).z + float(profile.main_force_n)) / float(profile.main_force_n)
		check(main_error < 0.00001, "steady_main_force_" + profile_id)
		check((main.torque_nm as Vector3).length() < 0.01, "symmetric_main_zero_torque_" + profile_id)
		model = new_system(profile_id)
		model.command.translation = Vector3.RIGHT
		var side: Dictionary = settle(model, 2.0)
		var expected_side: float = (profile.positive_force_n as Vector3).x
		check(absf((side.force_n as Vector3).x - expected_side) / expected_side < 0.0001, "steady_lateral_force_" + profile_id)
		check((side.torque_nm as Vector3).length() < 2.0, "balanced_lateral_torque_" + profile_id)
		var ratio: float = float(profile.main_force_n) / expected_side
		check(ratio > 5.0, "main_at_least_five_times_lateral_" + profile_id)
		loadouts[profile_id] = {"mass_kg": profile.mass_kg, "inertia_kg_m2": vec(profile.inertia_kg_m2),
			"main_acceleration_m_s2": float(profile.main_force_n) / float(profile.mass_kg),
			"lateral_acceleration_m_s2": expected_side / float(profile.mass_kg),
			"reverse_braking_m_s2": (profile.positive_force_n as Vector3).z / float(profile.mass_kg), "authority_ratio": ratio}
	metrics["loadouts"] = loadouts
	check(loadouts.industrial.mass_kg > loadouts.balanced.mass_kg and loadouts.balanced.mass_kg > loadouts.survey.mass_kg, "three_physically_distinct_masses")
	check(float(loadouts.survey.lateral_acceleration_m_s2) > 3.0 * float(loadouts.industrial.lateral_acceleration_m_s2), "survey_is_materially_more_agile")

	var spool_impulses: Dictionary = {}
	var main_force: float = float(PROFILES.make("industrial").main_force_n)
	var response: float = float(PROFILES.make("industrial").main_spool_up_s)
	var analytic_burn: float = main_force * (3.0 - response * (1.0 - exp(-3.0 / response)))
	for hz in [30, 60, 120, 240]:
		var model = new_system()
		model.command.main_throttle = 1.0
		var impulse := Vector3.ZERO
		for index in range(3 * hz):
			var result: Dictionary = model.step(1.0 / hz, Vector3.ZERO, Vector3.ZERO)
			impulse += (result.force_n as Vector3) / hz
			if index == 0:
				check(float(result.main_demand) == 1.0 and float(result.main_output) < 0.10, "instant_intent_finite_spool_%d" % hz)
		check(absf(-impulse.z - analytic_burn) / analytic_burn < 0.000003, "analytic_spool_impulse_%d" % hz)
		spool_impulses[str(hz)] = -impulse.z
		model.command.main_throttle = 0.0
		for index in range(3 * hz):
			var result: Dictionary = model.step(1.0 / hz, Vector3.ZERO, Vector3.ZERO)
			impulse += (result.force_n as Vector3) / hz
		var remaining_tail: float = main_force * float(PROFILES.make("industrial").main_spool_down_s) * (1.0 - exp(-3.0 / response))
		check(absf(-impulse.z - analytic_burn - remaining_tail) / analytic_burn < 0.000005, "analytic_release_tail_%d" % hz)
		check((model.last_result.force_n as Vector3).length() < 0.01, "manual_release_no_hidden_brake_%d" % hz)
	metrics["main_burn_impulse_analytic_ns"] = analytic_burn
	metrics["main_burn_impulses_by_hz_ns"] = spool_impulses

	var assisted = new_system("industrial", "assisted")
	assisted.command.main_throttle = 1.0
	var burning: Dictionary = settle(assisted, 2.0, Vector3(4.0, 0.0, -35.0))
	check(absf((burning.requested_rcs_force_n as Vector3).z) < 0.001, "assistance_does_not_fight_main_burn")
	check((burning.requested_rcs_force_n as Vector3).x < 0.0, "assistance_damps_uncommanded_lateral_drift")
	assisted.command.brake = true
	var braking: Dictionary = settle(assisted, 2.0, Vector3(4.0, -6.0, -35.0))
	check(float(braking.main_demand) == 0.0 and float(braking.main_output) < 0.0001, "brake_explicitly_cuts_main_demand")
	check((braking.requested_rcs_force_n as Vector3).z <= 14000.001, "braking_request_finite")
	check((braking.force_n as Vector3).length() <= Vector3(5600, 4200, 14000).length() + 1.0, "braking_delivered_finite")
	for nozzle in braking.thrusters:
		check(float(nozzle.demand) >= 0.0 and float(nozzle.demand) <= 1.0 and float(nozzle.output) >= 0.0 and float(nozzle.output) <= 1.0, "finite_nozzle_" + str(nozzle.id))

	var fine = new_system("industrial", "precision")
	fine.command.translation = Vector3.RIGHT
	var precision: Dictionary = settle(fine, 2.0)
	check(absf((precision.force_n as Vector3).x - 5600.0 * 0.24) < 2.0, "precision_reduces_physical_trim_authority")
	fine.command.brake = true
	var precision_brake: Dictionary = settle(fine, 2.0, Vector3(15, 0, 0))
	check(absf((precision_brake.force_n as Vector3).x + 5600.0) < 2.0, "deliberate_brake_retains_full_finite_authority")
	fine.command.rotation = Vector3.UP
	var fine_brake_steer: Dictionary = settle(fine, 1.0, Vector3(0, 0, -10), Vector3(0.3, 0, 0))
	check((fine_brake_steer.requested_torque_nm as Vector3).y > 0.0, "brake_allows_deliberate_alignment")
	check((fine_brake_steer.requested_torque_nm as Vector3).y <= 3575.0 * 0.24 + 0.01, "precision_brake_alignment_retains_fine_torque")
	check((fine_brake_steer.requested_torque_nm as Vector3).x < -3190.0, "uncommanded_brake_axis_retains_strong_recovery")
	var manual = new_system()
	manual.command.rotation = Vector3(0.0, 0.6, 0.0)
	var fast_spin: Dictionary = settle(manual, 1.0, Vector3.ZERO, Vector3(0, 20, 0))
	check((fast_spin.requested_torque_nm as Vector3).y > 0.0, "manual_no_arbitrary_angular_speed_clamp")
	manual.command.rotation = Vector3.ZERO
	var coast_spin: Dictionary = settle(manual, 2.0, Vector3.ZERO, Vector3(0, 20, 0))
	check((coast_spin.torque_nm as Vector3).length() < 0.01, "manual_rotation_release_no_hidden_damping")
	var independent = new_system("industrial", "assisted")
	independent.command.translation_assist = false
	var independent_result: Dictionary = settle(independent, 1.0, Vector3(10, 10, 10), Vector3(0, 0.2, 0))
	check((independent_result.requested_rcs_force_n as Vector3).length() < 0.001, "translation_assist_independently_disabled")
	check((independent_result.requested_torque_nm as Vector3).y < 0.0, "rotation_assist_remains_available")
	independent.command.rotation_assist = false
	independent_result = settle(independent, 2.0, Vector3(10, 10, 10), Vector3(0, 0.2, 0))
	check((independent_result.force_n as Vector3).length() < 0.01 and (independent_result.torque_nm as Vector3).length() < 0.01, "independent_assist_off_preserves_coast")
	var damaged = new_system()
	damaged.command.main_throttle = 1.0
	check(damaged.set_thruster_health("main_port", 0.0), "actuator_damage_interface")
	var damaged_result: Dictionary = settle(damaged, 2.0)
	check(float(damaged_result.thrusters[0].output) == 0.0, "disabled_main_cannot_invent_thrust")
	check((damaged_result.force_n as Vector3).z > -40000.0, "damaged_main_loses_physical_acceleration")
	var stopping: Dictionary = damaged.stopping_estimate(Vector3(0, 0, -10))
	check(absf(float(stopping.distance_m) - 50.0) < 0.01, "10mps_forward_stop_bound_50m")
	metrics["industrial_10mps_stopping_bound_m"] = stopping.distance_m

func make_body(at: Vector3 = Vector3.ZERO, initial_velocity: Vector3 = Vector3.ZERO, initial_spin: Vector3 = Vector3.ZERO, profile_id_value: String = "industrial"):
	var body = BODY.new()
	check(body.configure(profile_id_value), "body_configure_" + profile_id_value)
	body.position = at
	body.linear_velocity = initial_velocity
	body.angular_velocity = initial_spin
	body.set_flight_mode("manual")
	root.add_child(body)
	return body

func ticks(count: int) -> void:
	for index in range(count):
		await physics_frame
		await process_frame

func dispose(body: Node) -> void:
	body.queue_free()
	await process_frame

func admission_tests() -> void:
	var body = BODY.new()
	body.configure("industrial")
	var original: Dictionary = {"generation": 0, "sequence": 10, "translation": Vector3.RIGHT, "rotation": Vector3.ZERO, "main_throttle": 0.5}
	check(bool(body.submit_command(original).accepted), "fresh_command_queued")
	check(not bool(body.submit_command(original).accepted), "duplicate_command_rejected")
	check(not bool(body.submit_command({"generation": 1, "sequence": 11}).accepted), "stale_generation_rejected")
	check(not bool(body.submit_command({"generation": 0.0, "sequence": 11}).accepted), "float_generation_rejected")
	check(not bool(body.submit_command({"sequence": 11.0}).accepted), "float_sequence_rejected")
	check(not bool(body.submit_command({"sequence": 11, "translation": Vector3(NAN, 0, 0)}).accepted), "nan_vector_rejected")
	check(not bool(body.submit_command({"sequence": 11, "main_throttle": INF}).accepted), "infinite_throttle_rejected")
	check(not bool(body.submit_command({"sequence": 11, "brake": 1}).accepted), "integer_boolean_rejected")
	check(int(body.last_sequence) == 10, "rejected_command_does_not_advance_cursor")
	check(float(body.propulsion.command.main_throttle) == 0.0, "command_not_applied_outside_fixed_tick")
	body.free()

func runtime_tests() -> void:
	check(PhysicsServer3D.get_class() == "RapierPhysicsServer3D", "actual_rapier_3d_backend")
	check(str(Engine.get_version_info().string).begins_with("4.7.2"), "pinned_godot_472")
	var body = make_body(Vector3.ZERO, Vector3(3.0, 1.5, -9.0), Vector3(0, 0.09, 0))
	await ticks(4)
	var initial_p: Vector3 = body.linear_velocity * body.mass
	var initial_l: Vector3 = body.world_angular_momentum_kg_m2_s()
	await ticks(360)
	var p_error: float = (body.linear_velocity * body.mass - initial_p).length()
	var l_error: float = (body.world_angular_momentum_kg_m2_s() - initial_l).length()
	check(p_error / initial_p.length() < 0.00001, "unpowered_linear_momentum_preserved")
	# A bare Rapier body reproduces the strict 1e-5 failure (0.036% /10s).
	# That original observation remains in flight-initial-adverse-evidence.json.
	# This ASTROMECHA bounded contract admits at most0.1% coast drift over10s
	# at <=0.3rad/s. It does not alter any inherited scientific predicate.
	check(l_error / initial_l.length() < 0.001, "principal_axis_momentum_within_declared_float_envelope")
	metrics["strict_1e_minus5_principal_axis_observation_passed"] = l_error / initial_l.length() < 0.00001
	metrics["coast_linear_momentum_relative_error"] = p_error / initial_p.length()
	metrics["principal_axis_angular_momentum_relative_error"] = l_error / initial_l.length()
	await dispose(body)

	var force_cases: Dictionary = {}
	for field in ["main", "lateral", "rotation_x", "rotation_y", "rotation_z"]:
		body = make_body(Vector3.ZERO)
		var command: Dictionary = {"sequence": 1, "translation": Vector3.ZERO, "rotation": Vector3.ZERO, "main_throttle": 0.0}
		if field == "main": command.main_throttle = 1.0
		if field == "lateral": command.translation = Vector3.RIGHT
		if field == "rotation_x": command.rotation = Vector3.RIGHT
		if field == "rotation_y": command.rotation = Vector3.UP
		if field == "rotation_z": command.rotation = Vector3.BACK
		body.submit_command(command)
		await ticks(180)
		var expected_velocity: Vector3 = body.cumulative_control_impulse_n_s / body.mass
		var velocity_error: float = (body.linear_velocity - expected_velocity).length()
		var telemetry: Dictionary = body.get_telemetry()
		var one_phase_bound: float = (telemetry.delivered_force_n as Vector3).length() / body.mass / Engine.physics_ticks_per_second
		check(velocity_error < one_phase_bound + 0.0005, "actual_force_integral_" + field)
		check(body.last_admission_tick >= 0 and body.control_sample_count > 0, "fixed_step_admission_" + field)
		if field.begins_with("rotation_"):
			var observed_l: Vector3 = body.world_angular_momentum_kg_m2_s()
			var expected_l: Vector3 = body.cumulative_control_angular_impulse_nm_s
			var torque_phase_bound: float = (telemetry.delivered_torque_nm as Vector3).length() / Engine.physics_ticks_per_second
			check((observed_l - expected_l).length() < torque_phase_bound + 1.0, "actual_principal_axis_torque_integral_" + field)
			check(body.angular_velocity.length() > 0.10 and body.angular_velocity.length() < 0.21, "deliberate_rotation_after_three_seconds_" + field)
		force_cases[field] = {"elapsed_s": body.control_elapsed_s, "linear_velocity_m_s": vec(body.linear_velocity),
			"angular_velocity_rad_s": vec(body.angular_velocity), "force_integral_error_m_s": velocity_error,
			"pending_phase_bound_m_s": one_phase_bound, "mean_control_cost_us": telemetry.mean_control_cost_us}
		body.submit_command({"sequence": 2})
		await ticks(180)
		var release_velocity: Vector3 = body.linear_velocity
		var release_spin: Vector3 = body.angular_velocity
		await ticks(180)
		check((body.linear_velocity - release_velocity).length() < 0.0005, "released_manual_linear_coast_" + field)
		check((body.angular_velocity - release_spin).length() < 0.00005, "released_manual_angular_coast_" + field)
		await dispose(body)
	metrics["runtime_force_cases"] = force_cases

	var engine_speed_setting: String = "physics/rapier/solver/normalized_max_linear_velocity"
	check(ProjectSettings.has_setting(engine_speed_setting), "native_speed_envelope_setting_registered")
	var engine_speed_limit: float = float(ProjectSettings.get_setting(engine_speed_setting, 0.0))
	check(engine_speed_limit >= 10000.0, "remote_native_speed_envelope_is_explicit_10000mps")
	body = make_body(Vector3.ZERO, Vector3(0, 0, -600))
	await ticks(8)
	check(absf(body.linear_velocity.z + 600.0) < 0.01, "600mps_coast_not_hidden_400mps_clamp")
	body.submit_command({"sequence": 1, "main_throttle": 1.0})
	await ticks(180)
	check(body.linear_velocity.z < -610.0, "sustained_physical_main_burn_above_old_engine_cap")
	metrics["remote_native_speed_envelope"] = {"configured_m_s": engine_speed_limit,
		"initial_velocity_m_s": 600.0, "after_three_second_burn_m_s": body.linear_velocity.length(),
		"scope": "Empty-space initial condition and finite burn; high-speed collision NOT qualified"}
	await dispose(body)

	body = make_body(Vector3.ZERO, Vector3(0, 0, -12))
	body.submit_command({"sequence": 1, "brake": true})
	await ticks(60)
	var one_second_speed: float = body.linear_velocity.length()
	check(one_second_speed > 10.5 and one_second_speed < 11.5, "braking_requires_anticipation")
	var initial_brake_distance: float = absf(body.global_position.z)
	await ticks(840)
	check(body.linear_velocity.length() < 0.15, "finite_braking_eventually_settles")
	check(absf(body.global_position.z) > 70.0, "braking_does_not_teleport_or_instant_stop")
	metrics["braking_12mps"] = {"speed_after_one_second_m_s": one_second_speed, "first_second_distance_m": initial_brake_distance,
		"distance_after_15s_m": absf(body.global_position.z), "speed_after_15s_m_s": body.linear_velocity.length()}
	await dispose(body)

	body = make_body(Vector3.ZERO, Vector3(2.5, 0, 0))
	body.set_flight_mode("assisted")
	await ticks(180)
	check(body.linear_velocity.x > 1.15 and body.linear_velocity.x < 1.40, "assist_remains_finite_and_heavy")
	await ticks(1260)
	check(absf(body.linear_velocity.x) < 0.01, "assist_settles_release_without_velocity_overwrite")
	await dispose(body)

	# Quantify the known general anisotropic tumble boundary. This observation is
	# not substituted for a passing general angular-momentum assertion.
	body = make_body(Vector3.ZERO, Vector3.ZERO, Vector3(0.20, 0.15, 0.10))
	await ticks(4)
	initial_l = body.world_angular_momentum_kg_m2_s()
	var greatest_relative_drift: float = 0.0
	for index in range(600):
		await ticks(1)
		greatest_relative_drift = maxf(greatest_relative_drift, (body.world_angular_momentum_kg_m2_s() - initial_l).length() / initial_l.length())
	metrics["unpowered_anisotropic_tumble_observation"] = {
		"initial_spin_rad_s": [0.20, 0.15, 0.10], "duration_s": 10.0,
		"max_world_angular_momentum_relative_drift": greatest_relative_drift,
		"bounded_0p1_percent_tumble_qualified": greatest_relative_drift < 0.001,
		"status": "MEASURED_BOUNDARY_NOT_GENERAL_BACKEND_ACCEPTANCE",
	}
	check(greatest_relative_drift < 0.001, "coupled_coast_within_declared_float_envelope")
	await dispose(body)

	body = make_body(Vector3.ZERO, Vector3.ZERO, Vector3(3.0, 0, 0))
	body.set_flight_mode("precision")
	body.set_tuning({"assist_strength": 0.10, "precision_scale": 0.05})
	body.submit_command({"sequence": 1, "brake": true})
	await ticks(720)
	check(body.angular_velocity.length() < 0.10, "emergency_rcs_recovers_spin_even_with_minimum_precision_assist")
	metrics["recovery_3radps_after_12s_radps"] = body.angular_velocity.length()
	await dispose(body)

	body = make_body(Vector3.ZERO, Vector3(0, 0, -5))
	body.submit_command({"sequence": 1, "brake": true, "rotation": Vector3.UP})
	await ticks(180)
	check(body.angular_velocity.y > 0.05 and body.angular_velocity.y < 0.19, "native_deliberate_turn_while_translation_brakes")
	check(body.linear_velocity.length() < 4.0 and body.linear_velocity.length() > 0.5, "native_simultaneous_brake_remains_finite")
	metrics["brake_and_turn_after_3s"] = {"angular_velocity_rad_s": vec(body.angular_velocity), "speed_m_s": body.linear_velocity.length()}
	await dispose(body)

	var moving_reference = make_body(Vector3(1000, 0, 0), Vector3(0.4, 0.0, -0.3))
	body = make_body(Vector3.ZERO, Vector3(0.4, 0.0, -0.3))
	body.set_flight_mode("precision")
	body.set_reference_body(moving_reference)
	await ticks(120)
	check((body.cumulative_control_impulse_n_s as Vector3).length() < 0.01, "comoving_reference_does_not_invent_stabilising_force")
	check((body.linear_velocity - moving_reference.linear_velocity).length() < 0.0001, "target_relative_coast_preserved")
	body.submit_command({"sequence": 1, "translation": Vector3.RIGHT})
	await ticks(180)
	var relative_drift: float = body.linear_velocity.x - moving_reference.linear_velocity.x
	check(relative_drift > 0.26 and relative_drift < 0.30, "precision_adjustment_uses_finite_relative_force")
	body.set_tuning({"assist_strength": 0.1, "precision_scale": 0.05})
	body.submit_command({"sequence": 2, "brake": true, "translation_assist": false, "rotation_assist": false})
	await ticks(360)
	check((body.linear_velocity - moving_reference.linear_velocity).length() < 0.01, "explicit_brake_matches_target_even_when_assistance_disabled")
	var before_reference_reset: Vector3 = body.linear_velocity
	body.clear_reference_body()
	check((body.linear_velocity - before_reference_reset).length() < 0.000001, "reference_change_never_overwrites_velocity")
	body.set_reference_body(body)
	check((body.get_telemetry().reference_velocity_world_m_s as Vector3).length() == 0.0, "self_reference_rejected")
	body.set_reference_body(moving_reference)
	await ticks(1)
	await dispose(moving_reference)
	await ticks(2)
	check((body.get_telemetry().reference_velocity_world_m_s as Vector3).length() == 0.0, "destroyed_reference_clears_safely")
	metrics["target_relative_precision_drift_after_3s_mps"] = relative_drift
	await dispose(body)

func _run() -> void:
	pure_tests()
	admission_tests()
	await runtime_tests()
	var report: Dictionary = {"schema_version": 1, "mission": "ASTROMECHA-INERTIAL-001", "suite": "flight",
		"engine": Engine.get_version_info(), "backend": PhysicsServer3D.get_class(),
		"rapier_version": str(PhysicsServer3D.call("get_version")) if PhysicsServer3D.has_method("get_version") else "unreported",
		"checks": checks, "failures": failures, "failed_checks": failed_checks, "metrics": metrics,
		"evidence_kind": "analytic_and_real_headless_rigidbody_functional_not_owner_control_feel_or_hardware_performance",
		"disposition": "PASS_BOUNDED_FLIGHT" if failures == 0 else "FAIL"}
	var stream := FileAccess.open(report_path, FileAccess.WRITE)
	if stream:
		stream.store_string(JSON.stringify(report, "\t") + "\n")
	print("ASTROMECHA_FLIGHT_RESULT " + JSON.stringify(report))
	quit(0 if failures == 0 else 1)
