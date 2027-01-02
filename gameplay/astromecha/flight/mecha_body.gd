extends RigidBody3D
## ASTROMECHA's sole spacecraft movement authority.
## Pilot intent is admitted at a fixed tick; every ordinary movement comes from
## positioned finite force. Camera/presentation must never change this body's pose.

const PROFILES = preload("res://gameplay/astromecha/flight/handling_profiles.gd")
const SIDE_BOOST = preload("res://gameplay/astromecha/flight/side_boost.gd")
const THRUSTERS = preload("res://gameplay/astromecha/flight/thruster_system.gd")

signal profile_requested(profile_id: String)
signal flight_mode_changed(mode: String)
signal command_admitted(sequence: int, physics_tick: int)

var propulsion = THRUSTERS.new()
var side_boost = SIDE_BOOST.new()
var side_boost_force_body_n := Vector3.ZERO
var generation: int = 0
var profile_id: String = "industrial"
var flight_mode: String = "assisted"
var authoritative: bool = true
var last_sequence: int = -1
var control_sample_count: int = 0
var control_elapsed_s: float = 0.0
var cumulative_control_impulse_n_s := Vector3.ZERO
var cumulative_control_angular_impulse_nm_s := Vector3.ZERO
var cumulative_control_world_angular_impulse_nm_s := Vector3.ZERO
var last_control_cost_us: int = 0
var total_control_cost_us: int = 0
var last_admission_tick: int = -1
var last_admission_receipt: Dictionary = {}
var _configured: bool = false
var _pending_command: Dictionary = {}
var _pending_sequence: int = -1
var _reference_velocity_world_m_s := Vector3.ZERO
var _reference_body: WeakRef
var articulated_arm_count: int = 0
var articulated_arm_mass_kg: float = 0.0
var assembly_nominal_mass_kg: float = 0.0

func configure(next_profile_id: String = "industrial", assembly: Dictionary = {}) -> bool:
	# Changing mass properties is a configuration operation, never a midflight
	# handling trick. Parent respawns explicitly when the owner selects a loadout.
	if is_inside_tree() or not propulsion.configure(next_profile_id):
		return false
	profile_id = next_profile_id
	flight_mode = "assisted"
	var profile: Dictionary = propulsion.profile
	articulated_arm_count = clampi(int(assembly.get("articulated_arm_count", 0)), 0, 2)
	articulated_arm_mass_kg = float(assembly.get("arm_mass_kg", 1200.0)) * articulated_arm_count
	assembly_nominal_mass_kg = float(profile.mass_kg)
	if not is_finite(articulated_arm_mass_kg) or articulated_arm_mass_kg < 0.0 or articulated_arm_mass_kg >= assembly_nominal_mass_kg * 0.5:
		return false
	# Explicit assembly construction reserves link mass from the old single-body
	# budget. The residual hull is authored at the same COM with density-scaled
	# inertia. Moving links add their own measured inertia and parallel-axis terms.
	# This is a new loadout, not an assertion of unchanged assembly inertia.
	mass = assembly_nominal_mass_kg - articulated_arm_mass_kg
	center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	center_of_mass = profile.center_of_mass_m
	inertia = (profile.inertia_kg_m2 as Vector3) * (mass / assembly_nominal_mass_kg)
	gravity_scale = 0.0
	linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	linear_damp = 0.0
	angular_damp = 0.0
	continuous_cd = true
	can_sleep = false
	contact_monitor = true
	max_contacts_reported = 8
	collision_layer = 1
	collision_mask = 3
	process_physics_priority = 10
	var contact_material := PhysicsMaterial.new()
	contact_material.friction = 0.25
	contact_material.bounce = 0.05
	physics_material_override = contact_material
	_build_collision()
	_configured = true
	return true

func _build_collision() -> void:
	for child in get_children():
		if child.has_meta("astromecha_collision"):
			remove_child(child)
			child.free()
	_add_box("ChassisCollision", Vector3(3.70, 4.40, 3.30), Vector3(0.0, 0.30, -0.30))
	_add_box("UtilityKeelCollision", Vector3(2.20, 1.20, 1.90), Vector3(0.0, -2.30, 0.25))
	_add_box("BackpackCollision", Vector3(3.90, 2.90, 3.30), Vector3(0.0, 0.25, 2.10))
	for side in [-1.0, 1.0]:
		var shoulder := CollisionShape3D.new()
		shoulder.name = "ShoulderPort" if side < 0.0 else "ShoulderStarboard"
		shoulder.set_meta("astromecha_collision", true)
		var sphere := SphereShape3D.new()
		sphere.radius = 0.95
		shoulder.shape = sphere
		shoulder.position = Vector3(side * 3.05, 0.95, 0.05)
		add_child(shoulder)
		if (side < 0.0 and articulated_arm_count >= 1) or (side > 0.0 and articulated_arm_count >= 2):
			# The moving assembly supplies these collisions; the shoulder shell remains.
			continue
		var arm := CollisionShape3D.new()
		arm.name = "ArmPort" if side < 0.0 else "ArmStarboard"
		arm.set_meta("astromecha_collision", true)
		var capsule := CapsuleShape3D.new()
		capsule.radius = 0.55
		capsule.height = 2.30
		arm.shape = capsule
		arm.position = Vector3(side * 3.15, -0.65, -0.15)
		add_child(arm)
		_add_box("ToolHousing" if side > 0.0 else "ManipulatorHousing", Vector3(1.35, 1.20, 3.10), Vector3(side * 3.15, -1.45, -1.80))

func _add_box(shape_name: String, size_m: Vector3, local_position: Vector3) -> void:
	var collider := CollisionShape3D.new()
	collider.name = shape_name
	collider.set_meta("astromecha_collision", true)
	var box := BoxShape3D.new()
	box.size = size_m
	collider.shape = box
	collider.position = local_position
	add_child(collider)

func _ready() -> void:
	if not _configured:
		# _ready is already inside the tree, so configure through the same private
		# model setup only for incorrectly constructed bodies; ordinary launch
		# configures before insertion and does not use this guard.
		push_error("ASTROMECHA mecha_body must be configured before add_child().")
		set_physics_process(false)
		freeze = true
		return
	_publish_native_mass_properties()
	if PhysicsServer3D.get_class() != "RapierPhysicsServer3D":
		push_error("ASTROMECHA requires the authenticated Rapier3D runtime; built-in physics is not qualified.")
		set_physics_process(false)
		freeze = true

func _publish_native_mass_properties() -> void:
	# Bounded stock Rapier0.36.1 publication workaround authenticated by the
	# donor: reset marks pending native update; restore explicit values and force
	# synchronous recomputation with a zero impulse. This applies no momentum.
	force_update_transform()
	var rid: RID = get_rid()
	PhysicsServer3D.body_reset_mass_properties(rid)
	PhysicsServer3D.body_set_param(rid, PhysicsServer3D.BODY_PARAM_MASS, mass)
	PhysicsServer3D.body_set_param(rid, PhysicsServer3D.BODY_PARAM_CENTER_OF_MASS, center_of_mass)
	PhysicsServer3D.body_set_param(rid, PhysicsServer3D.BODY_PARAM_INERTIA, inertia)
	PhysicsServer3D.body_apply_central_impulse(rid, Vector3.ZERO)

func set_flight_mode(mode: String) -> bool:
	if not propulsion.set_mode(mode):
		return false
	flight_mode = mode
	flight_mode_changed.emit(mode)
	return true

func request_profile(next_profile_id: String) -> Dictionary:
	if not PROFILES.ids().has(next_profile_id):
		return {"accepted": false, "reason": "unknown_profile"}
	profile_requested.emit(next_profile_id)
	return {"accepted": true, "reason": "explicit_respawn_requested", "profile_id": next_profile_id}

func set_tuning(options: Dictionary) -> Dictionary:
	return propulsion.set_tuning(options)

func set_thruster_health(thruster_id: String, health: float) -> bool:
	return propulsion.set_thruster_health(thruster_id, health)

func set_reference_body(body: RigidBody3D) -> void:
	_reference_body = weakref(body) if is_instance_valid(body) and body != self and body.is_inside_tree() else null
	_reference_velocity_world_m_s = Vector3.ZERO

func clear_reference_body() -> void:
	_reference_body = null
	_reference_velocity_world_m_s = Vector3.ZERO

func submit_command(input: Dictionary) -> Dictionary:
	if not _configured or not authoritative:
		return {"accepted": false, "reason": "not_authoritative"}
	if input.has("generation") and (not input.generation is int or int(input.generation) != generation):
		return {"accepted": false, "reason": "stale_or_invalid_generation"}
	if input.has("sequence") and not input.sequence is int:
		return {"accepted": false, "reason": "invalid_sequence"}
	var sequence: int = int(input.get("sequence", last_sequence + 1))
	if sequence <= last_sequence:
		return {"accepted": false, "reason": "duplicate_or_out_of_order"}
	for field in ["translation", "rotation"]:
		if not input.get(field, Vector3.ZERO) is Vector3 or not (input.get(field, Vector3.ZERO) as Vector3).is_finite():
			return {"accepted": false, "reason": "invalid_or_nonfinite_vector", "field": field}
	for field in ["brake", "translation_assist", "rotation_assist", "responsive_rotation", "constrained_propulsion", "rotation_rate_override"]:
		if input.has(field) and not input[field] is bool:
			return {"accepted": false, "reason": "invalid_boolean", "field": field}
	var boost_direction: Variant = input.get("side_boost", Vector3.ZERO)
	if not SIDE_BOOST.valid_direction(boost_direction):
		return {"accepted": false, "reason": "invalid_side_boost_direction"}
	if boost_direction != Vector3.ZERO and (not input.get("constrained_propulsion", false) or input.get("brake", false)):
		return {"accepted": false, "reason": "side_boost_requires_esdf_without_brake"}
	var throttle: Variant = input.get("main_throttle", 0.0)
	if not (throttle is float or throttle is int) or not is_finite(float(throttle)):
		return {"accepted": false, "reason": "invalid_or_nonfinite_throttle"}
	if input.has("reference_velocity_world_m_s"):
		if not input.reference_velocity_world_m_s is Vector3 or not (input.reference_velocity_world_m_s as Vector3).is_finite():
			return {"accepted": false, "reason": "invalid_reference_velocity"}
	var translation: Vector3 = input.get("translation", Vector3.ZERO)
	var rotation: Vector3 = input.get("rotation", Vector3.ZERO)
	_pending_command = {
		"side_boost": boost_direction,
		"translation": translation.clamp(Vector3(-1, -1, -1), Vector3.ONE),
		"rotation": rotation.clamp(Vector3(-1, -1, -1), Vector3.ONE),
		"main_throttle": clampf(float(throttle), 0.0, 1.0), "brake": bool(input.get("brake", false)),
		"translation_assist": bool(input.get("translation_assist", propulsion.command.translation_assist)),
		"rotation_assist": bool(input.get("rotation_assist", propulsion.command.rotation_assist)),
		"responsive_rotation": bool(input.get("responsive_rotation", false)),
		"constrained_propulsion": bool(input.get("constrained_propulsion", false)),
		"rotation_rate_override": bool(input.get("rotation_rate_override", false)),
	}
	if input.has("reference_velocity_world_m_s"):
		_pending_command["reference_velocity_world_m_s"] = input.reference_velocity_world_m_s
	_pending_sequence = sequence
	last_sequence = sequence
	last_admission_receipt = {"accepted": true, "reason": "queued_for_fixed_tick", "sequence": sequence,
		"generation": generation, "received_at_tick": Engine.get_physics_frames()}
	return last_admission_receipt.duplicate()

func _physics_process(delta: float) -> void:
	var start_us: int = Time.get_ticks_usec()
	if not _configured or not authoritative or freeze:
		return
	var boost_demand := Vector3.ZERO
	if not _pending_command.is_empty():
		boost_demand = _pending_command.side_boost
		propulsion.command = _pending_command.duplicate()
		if _pending_command.has("reference_velocity_world_m_s"):
			_reference_velocity_world_m_s = _pending_command.reference_velocity_world_m_s
		_pending_command.clear()
		last_admission_tick = Engine.get_physics_frames()
		command_admitted.emit(_pending_sequence, last_admission_tick)
	if _reference_body != null:
		var reference: Object = _reference_body.get_ref()
		if is_instance_valid(reference) and reference is RigidBody3D:
			_reference_velocity_world_m_s = (reference as RigidBody3D).linear_velocity
		else:
			clear_reference_body()
	var frame: Basis = global_basis.orthonormalized()
	var local_velocity: Vector3 = frame.transposed() * (linear_velocity - _reference_velocity_world_m_s)
	var local_angular: Vector3 = frame.transposed() * angular_velocity
	var result: Dictionary = propulsion.step(delta, local_velocity, local_angular)
	for actuation in result.actuations:
		apply_force(frame * (actuation.force_n as Vector3), frame * (actuation.position_m as Vector3))
	# Renew boost admission each tick. A stale or stopped producer never
	# leaves a discretionary boost firing, even if ordinary flight demand is held.
	var boost_force_n: float = side_boost.step(delta, boost_demand if flight_mode != "precision" else Vector3.ZERO, assembly_nominal_mass_kg)
	side_boost_force_body_n = side_boost.active_direction * boost_force_n
	if boost_force_n > 0.0:
		# Real force pair uses the remaining hull's COM and opposite fore/aft offsets.
		var half_force_world: Vector3 = frame * side_boost_force_body_n * 0.5
		var offset: Vector3 = frame * Vector3(0.0, 0.0, SIDE_BOOST.JET_SPACING_M)
		var center: Vector3 = frame * center_of_mass
		apply_force(half_force_world, center + offset)
		apply_force(half_force_world, center - offset)
	var delivered_force: Vector3 = result.force_n + side_boost_force_body_n
	cumulative_control_impulse_n_s += frame * delivered_force * delta
	cumulative_control_angular_impulse_nm_s += frame * (result.torque_nm as Vector3) * delta
	# The ordinary nozzle ledger is about the hull origin. The boost pair
	# resultant acts at the actual hull COM, which may shift with an arm.
	var ordinary_moment: Vector3 = global_position.cross(frame * (result.force_n as Vector3)) + frame * (result.torque_nm as Vector3)
	var boost_moment: Vector3 = (global_position + frame * center_of_mass).cross(frame * side_boost_force_body_n)
	cumulative_control_world_angular_impulse_nm_s += (ordinary_moment + boost_moment) * delta
	control_elapsed_s += delta
	control_sample_count += 1
	last_control_cost_us = Time.get_ticks_usec() - start_us
	total_control_cost_us += last_control_cost_us

func get_telemetry() -> Dictionary:
	var frame: Basis = global_basis.orthonormalized()
	var relative_velocity: Vector3 = linear_velocity - _reference_velocity_world_m_s
	var local_velocity: Vector3 = frame.transposed() * relative_velocity
	var last: Dictionary = propulsion.last_result
	var stopping: Dictionary = propulsion.stopping_estimate(local_velocity) if _configured else {}
	var reported_command: Dictionary = _pending_command if not _pending_command.is_empty() else propulsion.command
	return {
		"profile_id": profile_id, "profile": profile_id, "title": propulsion.profile.get("title", profile_id),
		"mode": flight_mode, "mass_kg": mass, "inertia_kg_m2": inertia, "center_of_mass_m": center_of_mass,
		"assembly_nominal_mass_kg": assembly_nominal_mass_kg, "articulated_arm_count": articulated_arm_count,
		"reserved_arm_mass_kg": articulated_arm_mass_kg,
		"linear_velocity_m_s": linear_velocity, "velocity_m_s": linear_velocity, "local_velocity_m_s": local_velocity,
		"angular_velocity_rad_s": angular_velocity, "local_angular_velocity_rad_s": frame.transposed() * angular_velocity,
		"speed_m_s": linear_velocity.length(), "relative_speed_m_s": relative_velocity.length(),
		"reference_velocity_world_m_s": _reference_velocity_world_m_s,
		"main_throttle": float(reported_command.get("main_throttle", 0.0)),
		"main_output": float(last.get("main_output", 0.0)),
		"main_spool_fraction": float(last.get("main_spool_fraction", 0.0)),
		"constrained_propulsion": bool(reported_command.get("constrained_propulsion", false)),
		"requested_rcs_force_n": last.get("requested_rcs_force_n", Vector3.ZERO),
		"commanded_rcs_force_n": last.get("commanded_rcs_force_n", Vector3.ZERO),
		"delivered_rcs_force_n": last.get("delivered_rcs_force_n", Vector3.ZERO),
		"brake": bool(reported_command.get("brake", false)),
		"translation_assist": bool(propulsion.command.translation_assist),
		"rotation_assist": bool(propulsion.command.rotation_assist),
		"requested_force_n": last.get("requested_force_n", Vector3.ZERO),
		"delivered_force_n": (last.get("force_n", Vector3.ZERO) as Vector3) + side_boost_force_body_n,
		"side_boost_force_body_n": side_boost_force_body_n,
		"side_boost_remaining_s": side_boost.remaining_s,
		"side_boost_rearm_s": side_boost.rearm_in_s,
		"requested_torque_nm": last.get("requested_torque_nm", Vector3.ZERO),
		"delivered_torque_nm": last.get("torque_nm", Vector3.ZERO),
		"thrusters": last.get("thrusters", []),
		"stopping_distance_m": stopping.get("distance_m", 0.0), "stopping_time_s": stopping.get("time_s", 0.0),
		"stopping_estimate": stopping, "tuning": propulsion.tuning.duplicate(),
		"last_command_sequence": last_sequence, "last_admission_tick": last_admission_tick,
		"control_sample_count": control_sample_count, "last_control_cost_us": last_control_cost_us,
		"mean_control_cost_us": float(total_control_cost_us) / maxi(control_sample_count, 1),
		"advisory_collision_speed_m_s": propulsion.profile.get("advisory_collision_speed_m_s", 40.0),
		"physics_backend": PhysicsServer3D.get_class(),
	}

func velocity_at_local_point(point_m: Vector3) -> Vector3:
	return linear_velocity + angular_velocity.cross(global_basis * (point_m - center_of_mass))

func world_angular_momentum_kg_m2_s() -> Vector3:
	var frame: Basis = global_basis.orthonormalized()
	return frame * (inertia * (frame.transposed() * angular_velocity))
