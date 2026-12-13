extends RefCounted
## One physical actuator model shared by the real body and analytic qualification.
## This model never integrates a body pose or assigns a velocity.

const PROFILES = preload("res://gameplay/astromecha/flight/handling_profiles.gd")
const MODES: Array[String] = ["manual", "assisted", "precision", "acro"]
const ARM_SCALE_M: float = 2.2

var profile: Dictionary = {}
var thrusters: Array[Dictionary] = []
var mode: String = "assisted"
var command: Dictionary = {
	"translation": Vector3.ZERO, "rotation": Vector3.ZERO,
	"main_throttle": 0.0, "brake": false,
	"translation_assist": true, "rotation_assist": true,
}
var tuning: Dictionary = {"assist_strength": 1.0, "precision_scale": 0.24}
var last_result: Dictionary = {}
var _spool: PackedFloat64Array = PackedFloat64Array()
var _columns: Array[Dictionary] = []

func configure(profile_id: String = "industrial") -> bool:
	var next_profile: Dictionary = PROFILES.make(profile_id)
	if next_profile.is_empty():
		return false
	profile = next_profile
	thrusters = PROFILES.make_thrusters(profile)
	_spool.resize(thrusters.size())
	_spool.fill(0.0)
	mode = "assisted"
	command = {"translation": Vector3.ZERO, "rotation": Vector3.ZERO,
		"main_throttle": 0.0, "brake": false,
		"translation_assist": true, "rotation_assist": true}
	tuning = {"assist_strength": 1.0, "precision_scale": float(profile.precision_scale)}
	last_result = {}
	_rebuild_columns()
	return true

func set_mode(next_mode: String) -> bool:
	if not MODES.has(next_mode):
		return false
	mode = next_mode
	return true

func set_tuning(options: Dictionary) -> Dictionary:
	var accepted: Dictionary = {}
	for key in ["assist_strength", "precision_scale"]:
		if not options.has(key):
			continue
		var value: Variant = options[key]
		if not (value is float or value is int) or not is_finite(float(value)):
			continue
		var minimum: float = 0.05 if key == "precision_scale" else 0.10
		var maximum: float = 0.50 if key == "precision_scale" else 2.0
		tuning[key] = clampf(float(value), minimum, maximum)
		accepted[key] = tuning[key]
	return accepted

func set_thruster_health(thruster_id: String, health: float) -> bool:
	if not is_finite(health):
		return false
	for index in range(thrusters.size()):
		if str(thrusters[index].id) != thruster_id:
			continue
		thrusters[index].health = clampf(health, 0.0, 1.0)
		if health <= 0.0:
			_spool[index] = 0.0
		_rebuild_columns()
		return true
	return false

func _rebuild_columns() -> void:
	_columns.clear()
	for index in range(thrusters.size()):
		var nozzle: Dictionary = thrusters[index]
		var force: Vector3 = (nozzle.direction as Vector3) * float(nozzle.max_force_n) * float(nozzle.health)
		var torque: Vector3 = (nozzle.position_m as Vector3).cross(force) / ARM_SCALE_M
		_columns.append({"force": force, "torque": torque, "norm": force.length_squared() + torque.length_squared()})

func _axis_limit(value: float, positive: float, negative: float) -> float:
	return clampf(value, -negative, positive)

func _bounded_force(requested: Vector3, authority: float) -> Vector3:
	var positive: Vector3 = profile.positive_force_n
	var negative: Vector3 = profile.negative_force_n
	return Vector3(
		_axis_limit(requested.x, positive.x * authority, negative.x * authority),
		_axis_limit(requested.y, positive.y * authority, negative.y * authority),
		_axis_limit(requested.z, positive.z * authority, negative.z * authority))

func _translation_request(local_velocity: Vector3, authority: float, main_demand: float) -> Vector3:
	var translation: Vector3 = command.translation
	var positive: Vector3 = profile.positive_force_n
	var negative: Vector3 = profile.negative_force_n
	var force := Vector3.ZERO
	var brake: bool = bool(command.brake) and not bool(command.get("constrained_propulsion", false))
	var constrained: bool = bool(command.get("constrained_propulsion", false))
	var damp: bool = mode not in ["manual", "acro"] and bool(command.translation_assist)
	var gain: float = float(profile.brake_gain_s) if brake else float(profile.translation_gain_s) * float(tuning.assist_strength)
	for axis in range(3):
		# ESDF has no dedicated axial RCS translation or axial damping.
		if constrained and axis == 2:
			continue
		var pilot: float = translation[axis]
		if brake:
			force[axis] = -local_velocity[axis] * float(profile.mass_kg) * gain
		elif absf(pilot) > 0.00001:
			force[axis] = pilot * (positive[axis] if pilot > 0.0 else negative[axis]) * authority
		elif damp:
			# The main engine has independent authority. Do not hide a simultaneous
			# braking burn behind sustained main propulsion or its spool-down tail.
			if axis == 2 and (main_demand > 0.00001 or _spool[0] > 0.002 or _spool[1] > 0.002):
				continue
			force[axis] = -local_velocity[axis] * float(profile.mass_kg) * gain
	return _bounded_force(force, authority)

func _rotation_request(local_angular_velocity: Vector3, authority: float) -> Vector3:
	var rotation: Vector3 = command.rotation
	var torque_limit: Vector3 = profile.torque_limit_nm
	var responsive: bool = bool(command.get("responsive_rotation", false))
	var rotation_gain: float = float(profile.rotation_gain_s)
	var rates: Vector3 = profile.assisted_rate_rad_s
	if responsive:
		# Use existing finite physical RCS authority, below the emergency
		# bracing torque limit. The baseline scripted contract remains available.
		torque_limit = (profile.inertia_kg_m2 as Vector3) * (profile.brake_angular_acceleration_rad_s2 as Vector3) * 0.55
		rotation_gain = maxf(rotation_gain, 2.8)
		rates = (rates * 2.5).clamp(Vector3.ZERO, Vector3.ONE * 0.65)
	var assisted: bool = (mode != "manual" and bool(command.rotation_assist)) or bool(command.get("rotation_rate_override", false))
	var brake: bool = bool(command.brake) and not bool(command.get("constrained_propulsion", false))
	if not assisted and not brake:
		return rotation * torque_limit * authority
	var rate_scale: float = float(profile.precision_rate_scale) if mode == "precision" else 1.0
	var target_rate: Vector3 = rotation * rates * rate_scale
	if brake:
		# B holds relative translation while the pilot can still align the tool.
		# A commanded rotational axis uses ordinary turning authority; an untouched
		# axis recovers through the existing RCS with its explicit bracing gain.
		var pilot_authority: float = float(tuning.precision_scale) if mode == "precision" else 1.0
		var recovery_limit: Vector3 = (profile.inertia_kg_m2 as Vector3) * (profile.brake_angular_acceleration_rad_s2 as Vector3)
		var requested := Vector3.ZERO
		for axis in range(3):
			var pilot_active: bool = absf(rotation[axis]) > 0.00001
			var limit_nm: float = torque_limit[axis] * pilot_authority if pilot_active else recovery_limit[axis]
			var gain: float = rotation_gain * float(tuning.assist_strength) if pilot_active else float(profile.brake_rotation_gain_s)
			var raw_torque: float = (target_rate[axis] - local_angular_velocity[axis]) * (profile.inertia_kg_m2 as Vector3)[axis] * gain
			requested[axis] = clampf(raw_torque, -limit_nm, limit_nm)
		return requested
	var torque: Vector3 = (target_rate - local_angular_velocity) * (profile.inertia_kg_m2 as Vector3)
	torque *= rotation_gain * float(tuning.assist_strength)
	return Vector3(
		clampf(torque.x, -torque_limit.x * authority, torque_limit.x * authority),
		clampf(torque.y, -torque_limit.y * authority, torque_limit.y * authority),
		clampf(torque.z, -torque_limit.z * authority, torque_limit.z * authority))

func _allocate_rcs(requested_force: Vector3, requested_torque: Vector3) -> PackedFloat64Array:
	var fractions := PackedFloat64Array()
	fractions.resize(thrusters.size())
	fractions.fill(0.0)
	if requested_force.length_squared() < 0.000000000001 and requested_torque.length_squared() < 0.000000000001:
		return fractions
	var residual_force: Vector3 = requested_force
	var residual_torque: Vector3 = requested_torque / ARM_SCALE_M
	# Coordinate descent solves the small bounded wrench problem. Starting at zero
	# avoids residual spool state becoming a hidden command. Only 24 RCS variables;
	# main engines are explicitly commanded by the pilot and excluded here.
	for sweep in range(18):
		for index in range(2, thrusters.size()):
			var column: Dictionary = _columns[index]
			var norm_squared: float = column.norm
			if norm_squared < 0.000001:
				continue
			var force: Vector3 = column.force
			var torque: Vector3 = column.torque
			var previous: float = fractions[index]
			var next_value: float = clampf(previous + (force.dot(residual_force) + torque.dot(residual_torque)) / norm_squared, 0.0, 1.0)
			var change: float = next_value - previous
			fractions[index] = next_value
			residual_force -= force * change
			residual_torque -= torque * change
	return fractions

func _balance_longitudinal(fractions: PackedFloat64Array) -> PackedFloat64Array:
	# Project longitudinal RCS commands onto zero net axial force. Preserve the
	# nozzle geometry for pitch/yaw couples; saturation and damage can reduce
	# attainable torque rather than purchasing it with dedicated reverse thrust.
	var positive: float = 0.0
	var negative: float = 0.0
	for index in range(2, thrusters.size()):
		var column_force: Vector3 = _columns[index].force
		var contribution: float = column_force.z * fractions[index]
		positive += maxf(0.0, contribution)
		negative += maxf(0.0, -contribution)
	var common: float = minf(positive, negative)
	for index in range(2, thrusters.size()):
		var column_force: Vector3 = _columns[index].force
		if column_force.z > 0.0:
			fractions[index] *= common / positive if positive > 0.0 else 0.0
		elif column_force.z < 0.0:
			fractions[index] *= common / negative if negative > 0.0 else 0.0
	return fractions

func step(delta: float, local_velocity: Vector3, local_angular_velocity: Vector3) -> Dictionary:
	if profile.is_empty() or delta <= 0.0 or not is_finite(delta) or not local_velocity.is_finite() or not local_angular_velocity.is_finite():
		return {"valid": false, "actuations": [], "force_n": Vector3.ZERO, "torque_nm": Vector3.ZERO}
	var brake: bool = bool(command.brake) and not bool(command.get("constrained_propulsion", false))
	var authority: float = float(tuning.precision_scale) if mode == "precision" and not brake else 1.0
	var main_demand: float = 0.0 if brake else clampf(float(command.main_throttle), 0.0, 1.0)
	var requested_rcs_force: Vector3 = _translation_request(local_velocity, authority, main_demand)
	var requested_torque: Vector3 = _rotation_request(local_angular_velocity, authority)
	var main_force := Vector3.ZERO
	var main_torque := Vector3.ZERO
	for index in range(2):
		var column: Dictionary = _columns[index]
		main_force += (column.force as Vector3) * main_demand
		main_torque += (column.torque as Vector3) * (main_demand * ARM_SCALE_M)
	var fractions: PackedFloat64Array = _allocate_rcs(requested_rcs_force, requested_torque - main_torque)
	if bool(command.get("constrained_propulsion", false)):
		fractions = _balance_longitudinal(fractions)
	var commanded_rcs_force := Vector3.ZERO
	for index in range(2, thrusters.size()):
		commanded_rcs_force += (_columns[index].force as Vector3) * fractions[index]
	fractions[0] = main_demand
	fractions[1] = main_demand
	var actual_force := Vector3.ZERO
	var actual_torque := Vector3.ZERO
	var delivered_rcs_force := Vector3.ZERO
	var actuations: Array[Dictionary] = []
	var reports: Array[Dictionary] = []
	for index in range(thrusters.size()):
		var nozzle: Dictionary = thrusters[index]
		var target: float = fractions[index] if float(nozzle.health) > 0.0 else 0.0
		var previous: float = _spool[index]
		var response: float = float(nozzle.spool_up_s) if target > previous else float(nozzle.spool_down_s)
		var decay: float = exp(-delta / response)
		_spool[index] = target + (previous - target) * decay
		# Exact interval mean for the exponential spool. This prevents a different
		# timestep from inventing additional propulsion impulse for the same burn.
		var mean_output: float = target + (previous - target) * response * (1.0 - decay) / delta
		mean_output = clampf(mean_output, 0.0, 1.0)
		var force: Vector3 = (_columns[index].force as Vector3) * mean_output
		var torque: Vector3 = (nozzle.position_m as Vector3).cross(force)
		actual_force += force
		if index >= 2:
			delivered_rcs_force += force
		actual_torque += torque
		if force.length_squared() > 0.000000001:
			actuations.append({"id": nozzle.id, "position_m": nozzle.position_m, "force_n": force})
		reports.append({
			"id": nozzle.id, "position_m": nozzle.position_m, "direction": nozzle.direction,
			"group": nozzle.group, "demand": target, "output": mean_output,
			"spool_fraction": _spool[index], "force_n": force,
			"max_force_n": nozzle.max_force_n, "health": nozzle.health,
		})
	last_result = {
		"valid": true, "actuations": actuations, "thrusters": reports,
		"requested_force_n": requested_rcs_force + main_force, "requested_torque_nm": requested_torque,
		"force_n": actual_force, "torque_nm": actual_torque,
		"requested_rcs_force_n": requested_rcs_force, "commanded_rcs_force_n": commanded_rcs_force,
		"delivered_rcs_force_n": delivered_rcs_force,
		"residual_force_n": requested_rcs_force + main_force - actual_force,
		"residual_torque_nm": requested_torque - actual_torque,
		"main_demand": main_demand, "main_output": (float(reports[0].output) + float(reports[1].output)) * 0.5,
		"main_spool_fraction": (_spool[0] + _spool[1]) * 0.5,
		"precision_authority": authority,
	}
	return last_result

func stopping_estimate(local_velocity: Vector3) -> Dictionary:
	var speed: float = local_velocity.length()
	if speed < 0.001:
		return {"distance_m": 0.0, "time_s": 0.0, "deceleration_m_s2": 0.0, "kind": "current_orientation_optimistic_bound"}
	var direction: Vector3 = local_velocity / speed
	var force_along_path: float = 0.0
	# The support of the available symmetric translation envelope is an optimistic
	# projected deceleration bound. Concurrent angular corrections, failed jets,
	# spool and a changing orientation can all require more distance.
	for axis in range(3):
		var capacity: float = 0.0
		for nozzle in thrusters:
			if str(nozzle.group) == "main":
				continue
			var thrust_direction: Vector3 = nozzle.direction
			if thrust_direction[axis] * direction[axis] < 0.0:
				capacity += float(nozzle.max_force_n) * float(nozzle.health)
		force_along_path += absf(direction[axis]) * capacity
	var deceleration: float = force_along_path / float(profile.mass_kg)
	if deceleration <= 0.00001:
		return {"distance_m": INF, "time_s": INF, "deceleration_m_s2": 0.0, "kind": "no_braking_authority"}
	return {"distance_m": speed * speed / (2.0 * deceleration), "time_s": speed / deceleration,
		"deceleration_m_s2": deceleration, "kind": "current_orientation_optimistic_bound"}
