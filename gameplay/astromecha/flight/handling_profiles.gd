extends RefCounted
## Authored mass properties and physically distinct propulsion loadouts.
## Visual mesh changes never change these SI values implicitly.

static func ids() -> Array[String]:
	return ["industrial", "balanced", "survey"]

static func make(profile_id: String) -> Dictionary:
	var profile: Dictionary = {}
	match profile_id:
		"industrial":
			profile = {
				"title": "Heavy industrial", "mass_kg": 14000.0,
				"inertia_kg_m2": Vector3(58000.0, 65000.0, 72000.0),
				"main_force_n": 56000.0,
				"positive_force_n": Vector3(5600.0, 4200.0, 14000.0),
				"negative_force_n": Vector3(5600.0, 4200.0, 4200.0),
				"angular_acceleration_rad_s2": Vector3(0.055, 0.055, 0.065),
				"brake_angular_acceleration_rad_s2": Vector3(0.40, 0.50, 0.40),
				"assisted_rate_rad_s": Vector3(0.20, 0.18, 0.21),
				"main_spool_up_s": 0.42, "main_spool_down_s": 0.18,
				"rcs_spool_up_s": 0.065, "rcs_spool_down_s": 0.045,
				"translation_gain_s": 0.42, "rotation_gain_s": 0.58, "brake_gain_s": 0.95, "brake_rotation_gain_s": 2.4,
				"precision_scale": 0.24, "precision_rate_scale": 0.28,
				"description": "14 t excavation machine. Main acceleration 4.0 m/s²; lateral 0.4; reverse braking 1.0. Plan your arrival.",
			}
		"balanced":
			profile = {
				"title": "Orbital general purpose", "mass_kg": 10000.0,
				"inertia_kg_m2": Vector3(38000.0, 42000.0, 47000.0),
				"main_force_n": 65000.0,
				"positive_force_n": Vector3(8000.0, 6500.0, 15000.0),
				"negative_force_n": Vector3(8000.0, 6500.0, 6500.0),
				"angular_acceleration_rad_s2": Vector3(0.10, 0.095, 0.12),
				"brake_angular_acceleration_rad_s2": Vector3(0.65, 0.75, 0.60),
				"assisted_rate_rad_s": Vector3(0.31, 0.29, 0.34),
				"main_spool_up_s": 0.30, "main_spool_down_s": 0.14,
				"rcs_spool_up_s": 0.050, "rcs_spool_down_s": 0.035,
				"translation_gain_s": 0.58, "rotation_gain_s": 0.82, "brake_gain_s": 1.20, "brake_rotation_gain_s": 3.0,
				"precision_scale": 0.24, "precision_rate_scale": 0.28,
				"description": "10 t orbital rig. Main acceleration 6.5 m/s²; lateral 0.8; reverse braking 1.5. A more responsive loadout.",
			}
		"survey":
			profile = {
				"title": "Survey / interception", "mass_kg": 6500.0,
				"inertia_kg_m2": Vector3(22000.0, 25000.0, 28000.0),
				"main_force_n": 52000.0,
				"positive_force_n": Vector3(9750.0, 8450.0, 13000.0),
				"negative_force_n": Vector3(9750.0, 8450.0, 8450.0),
				"angular_acceleration_rad_s2": Vector3(0.18, 0.17, 0.21),
				"brake_angular_acceleration_rad_s2": Vector3(1.10, 1.20, 1.00),
				"assisted_rate_rad_s": Vector3(0.45, 0.43, 0.50),
				"main_spool_up_s": 0.20, "main_spool_down_s": 0.10,
				"rcs_spool_up_s": 0.040, "rcs_spool_down_s": 0.030,
				"translation_gain_s": 0.72, "rotation_gain_s": 1.1, "brake_gain_s": 1.40, "brake_rotation_gain_s": 3.6,
				"precision_scale": 0.22, "precision_rate_scale": 0.25,
				"description": "6.5 t survey rig. Main acceleration 8.0 m/s²; lateral 1.5; reverse braking 2.0. Less ballast and larger manoeuvring authority.",
			}
		_:
			return {}
	profile["profile_id"] = profile_id
	profile["center_of_mass_m"] = Vector3.ZERO
	profile["torque_limit_nm"] = (profile.inertia_kg_m2 as Vector3) * (profile.angular_acceleration_rad_s2 as Vector3)
	profile["advisory_collision_speed_m_s"] = 40.0
	return profile

static func make_thrusters(profile: Dictionary) -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	# Two aligned engines straddle the centre of mass. Main propulsion is never
	# borrowed by flight assistance: the pilot explicitly commits to this force.
	for side in [-1.0, 1.0]:
		result.append({
			"id": "main_port" if side < 0.0 else "main_starboard", "group": "main",
			"position_m": Vector3(side * 1.36, 0.0, 4.0), "direction": Vector3.FORWARD,
			"max_force_n": float(profile.main_force_n) * 0.5,
			"spool_up_s": profile.main_spool_up_s, "spool_down_s": profile.main_spool_down_s,
			"health": 1.0,
		})
	# Four nozzles per signed axis. The common RCS allocator therefore has to
	# share real nozzles between translation, rotation and stabilisation.
	var extent := Vector3(3.86, 2.45, 2.10)
	for axis in range(3):
		for sign_value in [-1.0, 1.0]:
			var direction := Vector3.ZERO
			direction[axis] = sign_value
			var total_force: float = (profile.positive_force_n as Vector3)[axis] if sign_value > 0.0 else (profile.negative_force_n as Vector3)[axis]
			var first_axis: int = (axis + 1) % 3
			var second_axis: int = (axis + 2) % 3
			for first_side in [-1.0, 1.0]:
				for second_side in [-1.0, 1.0]:
					var position := Vector3.ZERO
					position[axis] = -sign_value * extent[axis]
					position[first_axis] = first_side * extent[first_axis]
					position[second_axis] = second_side * extent[second_axis]
					result.append({
						"id": "rcs_%02d" % (result.size() - 2),
						"group": "brake" if axis == 2 and sign_value > 0.0 else "maneuver",
						"position_m": position, "direction": direction,
						"max_force_n": total_force / 4.0,
						"spool_up_s": profile.rcs_spool_up_s, "spool_down_s": profile.rcs_spool_down_s,
						"health": 1.0,
					})
	return result
