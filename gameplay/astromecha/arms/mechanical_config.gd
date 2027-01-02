extends RefCounted
## SI mechanical authoring for the experimental industrial manipulator.
## These masses are a redistribution of the loadout, never free extra mass.

static func make(side: float = -1.0) -> Dictionary:
	return {
		"schema": 1, "mechanism": "industrial_two_link_compliant_pin_arm",
		"side": -1.0 if side < 0.0 else 1.0,
		"shoulder_local_m": Vector3((-1.0 if side < 0.0 else 1.0) * 3.05, 0.95, 0.05),
		"upper_length_m": 2.5, "fore_length_m": 2.5,
		"upper_size_m": Vector3(0.72, 0.72, 2.5),
		"fore_size_m": Vector3(0.62, 0.62, 2.5),
		"pad_size_m": Vector3(1.10, 0.85, 0.64),
		"upper_mass_kg": 650.0, "fore_mass_kg": 450.0, "pad_mass_kg": 100.0,
		"pad_depth_m": 0.64, "total_mass_kg": 1200.0,
		"min_reach_m": 2.05, "max_reach_m": 5.42,
		"stowed_offset_m": Vector3(0.0, -1.2, -4.25),
		"extension_speed_m_s": 0.65,
		"target_speed_m_s": 1.20,
		"shoulder_cone_rad": deg_to_rad(78.0),
		"native_angular_limits": true,
		"additional_solver_iterations": 4,
		"shoulder_limit_rad": Vector3(1.70, 1.40, 0.65),
		"elbow_limit_rad": Vector3(1.35, 0.0, 0.0),
		"wrist_limit_rad": Vector3(1.50, 0.50, 0.50),
		"shoulder_torque_nm": 9000.0, "elbow_torque_nm": 6500.0, "wrist_torque_nm": 380.0,
		"shoulder_stiffness_nm_rad": 14000.0, "elbow_stiffness_nm_rad": 11000.0,
		"wrist_stiffness_nm_rad": 420.0,
		"shoulder_damping_nm_s_rad": 4400.0, "elbow_damping_nm_s_rad": 3400.0,
		"wrist_damping_nm_s_rad": 95.0,
		"joint_speed_rad_s": 0.85,
		"max_structural_error_m": 0.35,
		"contact_friction": 0.65, "contact_bounce": 0.0,
		"collision_layer": 1, "collision_mask": 2,
	}

static func box_inertia(mass_kg: float, size_m: Vector3) -> Vector3:
	return mass_kg / 12.0 * Vector3(size_m.y * size_m.y + size_m.z * size_m.z,
		size_m.x * size_m.x + size_m.z * size_m.z, size_m.x * size_m.x + size_m.y * size_m.y)
