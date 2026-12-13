extends Node3D
## Three genuine Rapier rigid bodies, three native limited joints and bounded
## internal torque actuators. IK is a reference for actuators, never body motion.
## All components are siblings under this inertial service, not children of hull.

const CONFIG = preload("res://gameplay/astromecha/arms/mechanical_config.gd")
const PAD_LOCAL := Vector3(0.0, 0.0, -0.32)
const PAD_FORWARD := Vector3.FORWARD

signal state_changed(state: String)

var hull: RigidBody3D
var upper: RigidBody3D
var forearm: RigidBody3D
var end_effector: RigidBody3D
var pad_local := PAD_LOCAL
var outward_local := PAD_FORWARD
var config: Dictionary = {}
var arm_id: String = "port"
var generation: int = 0
var enabled: bool = true
var gripped: bool = false
var state: String = "unconfigured"
var last_reason: String = "unconfigured"
var actuator_work_j: float = 0.0
var actuator_heat_j: float = 0.0
var max_constraint_error_m: float = 0.0
var last_cost_us: int = 0
var total_cost_us: int = 0
var fixed_ticks: int = 0
var saturation: float = 0.0
var _joints: Array[Joint3D] = []
var _joint_references: Array[Dictionary] = []
var _configured: bool = false
var _target_local := Vector3.ZERO
var _command_target_local := Vector3.ZERO
var _extension_input: float = 0.0
var _last_actuators: Array[Dictionary] = []
var _last_contact_bodies: Array[int] = []
var _last_contact_count: int = 0
var _last_contacts: Array[Dictionary] = []
var _peak_contact_force_n: float = 0.0
var _initial_link_transforms: Array[Transform3D] = []
var _retired: bool = false
var _pending_work: Array[Dictionary] = []

func configure(parent_hull: RigidBody3D, options: Dictionary = {}) -> bool:
	if _configured or not is_inside_tree() or not is_instance_valid(parent_hull) or not parent_hull.is_inside_tree():
		return false
	if PhysicsServer3D.get_class() != "RapierPhysicsServer3D":
		last_reason = "authenticated_rapier_required"
		return false
	hull = parent_hull
	config = CONFIG.make(float(options.get("side", -1.0)))
	arm_id = str(options.get("arm_id", "port" if float(config.side) < 0.0 else "starboard"))
	generation = int(options.get("generation", 0))
	# Only explicitly authored scalar tuning is admitted. Geometry and mass stay
	# a single versioned contract; loadout changes happen at assembly creation.
	for key in ["shoulder_torque_nm", "elbow_torque_nm", "wrist_torque_nm", "target_speed_m_s"]:
		if options.has(key):
			var value: Variant = options[key]
			if not (value is float or value is int) or not is_finite(float(value)) or float(value) <= 0.0:
				last_reason = "invalid_mechanical_option"
				return false
			config[key] = minf(float(value), float(config[key]))
	_target_local = config.shoulder_local_m + config.stowed_offset_m
	_command_target_local = _target_local
	var frames: Array[Transform3D] = _desired_local_frames(_target_local)
	_initial_link_transforms = frames.duplicate()
	upper = _make_link("Upper", float(config.upper_mass_kg), config.upper_size_m, frames[0], Color(0.39, 0.43, 0.43))
	forearm = _make_link("Forearm", float(config.fore_mass_kg), config.fore_size_m, frames[1], Color(0.56, 0.47, 0.27))
	end_effector = _make_link("ContactPad", float(config.pad_mass_kg), config.pad_size_m, frames[2], Color(0.25, 0.57, 0.57))
	var bodies: Array[RigidBody3D] = get_bodies()
	for body in bodies:
		body.add_collision_exception_with(hull)
		hull.add_collision_exception_with(body)
		for other in bodies:
			if body != other:
				body.add_collision_exception_with(other)
	_make_joint("shoulder", hull, upper, shoulder_world())
	_make_joint("elbow", upper, forearm, upper.to_global(Vector3(0.0, 0.0, -float(config.upper_length_m) * 0.5)))
	_make_joint("wrist", forearm, end_effector, forearm.to_global(Vector3(0.0, 0.0, -float(config.fore_length_m) * 0.5)))
	process_physics_priority = 15
	_configured = true
	_set_state("stowed")
	last_reason = "physical_assembly_created"
	return true

func _make_link(link_name: String, mass_kg: float, size_m: Vector3, local_frame: Transform3D, colour: Color) -> RigidBody3D:
	var body := RigidBody3D.new()
	body.name = arm_id.capitalize() + link_name
	body.mass = mass_kg
	body.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	body.center_of_mass = Vector3.ZERO
	body.inertia = CONFIG.box_inertia(mass_kg, size_m)
	body.gravity_scale = 0.0
	body.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	body.angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	body.linear_damp = 0.0
	body.angular_damp = 0.0
	body.can_sleep = false
	body.continuous_cd = true
	body.contact_monitor = true
	body.max_contacts_reported = 8
	body.collision_layer = int(config.collision_layer)
	body.collision_mask = int(config.collision_mask)
	body.set_meta("astromecha_arm", arm_id)
	body.set_meta("astromecha_arm_generation", generation)
	var material := PhysicsMaterial.new()
	material.friction = float(config.contact_friction)
	material.bounce = float(config.contact_bounce)
	body.physics_material_override = material
	var collider := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size_m
	collider.shape = box
	body.add_child(collider)
	var mesh := BoxMesh.new()
	mesh.size = size_m
	var visual := MeshInstance3D.new()
	visual.mesh = mesh
	var paint := StandardMaterial3D.new()
	paint.albedo_color = colour
	paint.metallic = 0.58
	paint.roughness = 0.72
	visual.material_override = paint
	body.add_child(visual)
	# Geometry is directly parented to its physical body; it cannot disagree
	# with link contact. Collars are decorative and stay inside the box extent.
	if link_name != "ContactPad":
		var collar_mesh := BoxMesh.new()
		collar_mesh.size = Vector3(size_m.x, size_m.y, 0.18)
		var collar := MeshInstance3D.new()
		collar.mesh = collar_mesh
		collar.position.z = size_m.z * 0.30
		collar.material_override = paint
		body.add_child(collar)
	add_child(body)
	body.global_transform = hull.global_transform * local_frame
	# Creation only: inherited rigid motion accounts for the allocated arm mass.
	# No later actuation or release writes body poses or velocities.
	var hull_com: Vector3 = hull.to_global(hull.center_of_mass)
	body.linear_velocity = hull.linear_velocity + hull.angular_velocity.cross(body.global_position - hull_com)
	body.angular_velocity = hull.angular_velocity
	body.force_update_transform()
	var rid: RID = body.get_rid()
	PhysicsServer3D.body_reset_mass_properties(rid)
	PhysicsServer3D.body_set_param(rid, PhysicsServer3D.BODY_PARAM_MASS, body.mass)
	PhysicsServer3D.body_set_param(rid, PhysicsServer3D.BODY_PARAM_CENTER_OF_MASS, Vector3.ZERO)
	PhysicsServer3D.body_set_param(rid, PhysicsServer3D.BODY_PARAM_INERTIA, body.inertia)
	PhysicsServer3D.body_apply_central_impulse(rid, Vector3.ZERO)
	# Supported pinned backend API, scoped to this arm's connected island.
	# Four extra iterations reduce loaded angular-stop overshoot; global scene
	# solver settings and unrelated ships remain unchanged.
	var extra_param: int = ClassDB.class_get_integer_constant("RapierPhysicsServer3D", "BODY_PARAM_ADDITIONAL_SOLVER_ITERATIONS")
	PhysicsServer3D.call("body_set_extra_param", rid, extra_param, int(config.additional_solver_iterations))
	return body

func _make_joint(joint_name: String, a: RigidBody3D, b: RigidBody3D, at_world: Vector3) -> void:
	# The pinned Rapier0.36.1 backend implements Generic6DOF angular limits,
	# including locked axes. Its PinJoint bias/damping/impulse-clamp settings are
	# stored but ignored; actuator compliance therefore never relies on them.
	var joint := Generic6DOFJoint3D.new()
	joint.name = arm_id.capitalize() + joint_name.capitalize() + "Joint"
	add_child(joint)
	joint.global_position = at_world
	joint.global_basis = a.global_basis.orthonormalized()
	var limits: Vector3 = config[joint_name + "_limit_rad"]
	for axis in range(3):
		var suffix: String = ["x","y","z"][axis]
		joint.call("set_flag_" + suffix, Generic6DOFJoint3D.FLAG_ENABLE_LINEAR_LIMIT, true)
		joint.call("set_param_" + suffix, Generic6DOFJoint3D.PARAM_LINEAR_LOWER_LIMIT, 0.0)
		joint.call("set_param_" + suffix, Generic6DOFJoint3D.PARAM_LINEAR_UPPER_LIMIT, 0.0)
		joint.call("set_flag_" + suffix, Generic6DOFJoint3D.FLAG_ENABLE_ANGULAR_LIMIT, true)
		joint.call("set_param_" + suffix, Generic6DOFJoint3D.PARAM_ANGULAR_LOWER_LIMIT, -limits[axis])
		joint.call("set_param_" + suffix, Generic6DOFJoint3D.PARAM_ANGULAR_UPPER_LIMIT, limits[axis])
		joint.call("set_flag_" + suffix, Generic6DOFJoint3D.FLAG_ENABLE_MOTOR, false)
		joint.call("set_flag_" + suffix, Generic6DOFJoint3D.FLAG_ENABLE_ANGULAR_SPRING, false)
	joint.node_a = joint.get_path_to(a)
	joint.node_b = joint.get_path_to(b)
	joint.exclude_nodes_from_collision = true
	_joints.append(joint)
	_joint_references.append({"name": joint_name, "parent": weakref(a), "child": weakref(b),
		"child_joint_basis": b.global_basis.orthonormalized().transposed() * a.global_basis.orthonormalized(), "limit_rad": limits})

func get_bodies() -> Array[RigidBody3D]:
	var result: Array[RigidBody3D] = []
	for body in [upper, forearm, end_effector]:
		if is_instance_valid(body): result.append(body)
	return result

func shoulder_world() -> Vector3:
	return hull.to_global(config.shoulder_local_m) if is_instance_valid(hull) and not config.is_empty() else global_position

func pad_world() -> Vector3:
	return end_effector.to_global(pad_local) if is_instance_valid(end_effector) else shoulder_world()

func reach_limit_m() -> float:
	return float(config.get("max_reach_m", 5.42))

func set_enabled(active: bool) -> void:
	enabled = active
	if not enabled: _extension_input = 0.0

func set_gripped(active: bool) -> void:
	gripped = active
	if active:
		# Preserve the current actuator reference. The attachment reaction must
		# move the hull; snapping a reference to contact would erase compliance.
		_set_state("gripped")
	elif _configured:
		_set_state("reaching")

func set_extension_input(value: float) -> void:
	_extension_input = clampf(value, -1.0, 1.0) if is_finite(value) else 0.0

func set_target_world(target: Vector3) -> Dictionary:
	if not _configured or not target.is_finite() or not is_instance_valid(hull):
		return {"accepted": false, "reason": "invalid_target_or_assembly"}
	var local_target: Vector3 = hull.to_local(target)
	var offset: Vector3 = local_target - (config.shoulder_local_m as Vector3)
	if offset.length() < 0.001:
		return {"accepted": false, "reason": "target_at_shoulder"}
	var forward_angle: float = Vector3.FORWARD.angle_to(offset.normalized())
	if forward_angle > float(config.shoulder_cone_rad):
		last_reason = "outside_forward_shoulder_envelope"
		return {"accepted": false, "reason": last_reason, "angle_rad": forward_angle}
	var requested_reach: float = offset.length()
	var clamped_reach: float = clampf(requested_reach, float(config.min_reach_m), float(config.max_reach_m))
	_command_target_local = config.shoulder_local_m + offset.normalized() * clamped_reach
	_set_state("gripped" if gripped else "reaching")
	last_reason = "reach_clamped_to_mechanical_limit" if absf(clamped_reach - requested_reach) > 0.001 else "physical_reach_requested"
	return {"accepted": true, "reason": last_reason, "requested_reach_m": requested_reach,
		"target_reach_m": clamped_reach, "within_reach": absf(clamped_reach - requested_reach) <= 0.001}

func stow() -> void:
	if not _configured or gripped:
		return
	_command_target_local = config.shoulder_local_m + config.stowed_offset_m
	_extension_input = 0.0
	_set_state("stowed")

func _set_state(next_state: String) -> void:
	if state == next_state: return
	state = next_state
	state_changed.emit(state)

func _desired_local_frames(tip_local: Vector3) -> Array[Transform3D]:
	var shoulder: Vector3 = config.shoulder_local_m
	var offset: Vector3 = tip_local - shoulder
	var direction: Vector3 = offset.normalized()
	var wrist: Vector3 = tip_local - direction * float(config.pad_depth_m)
	var distance: float = clampf(shoulder.distance_to(wrist), 0.05, float(config.upper_length_m) + float(config.fore_length_m) - 0.02)
	var a: float = float(config.upper_length_m)
	var b: float = float(config.fore_length_m)
	var along: float = (a * a - b * b + distance * distance) / (2.0 * distance)
	var height: float = sqrt(maxf(0.0, a * a - along * along))
	var bend: Vector3 = Vector3.DOWN - direction * Vector3.DOWN.dot(direction)
	if bend.length_squared() < 0.001: bend = Vector3.RIGHT * float(config.side)
	bend = bend.normalized()
	var elbow: Vector3 = shoulder + direction * along + bend * height
	var upper_basis: Basis = Basis.looking_at((elbow - shoulder).normalized(), Vector3.UP)
	var fore_basis: Basis = Basis.looking_at((wrist - elbow).normalized(), Vector3.UP)
	var pad_basis: Basis = Basis.looking_at(direction, Vector3.UP)
	return [Transform3D(upper_basis, (shoulder + elbow) * 0.5),
		Transform3D(fore_basis, (elbow + wrist) * 0.5), Transform3D(pad_basis, wrist + direction * float(config.pad_depth_m) * 0.5)]

func _physics_process(delta: float) -> void:
	if not _configured or _retired or delta <= 0.0: return
	var begin: int = Time.get_ticks_usec()
	if not is_instance_valid(hull) or not hull.is_inside_tree():
		retire("hull_retired")
		return
	fixed_ticks += 1
	_account_previous_work()
	_last_actuators.clear()
	saturation = 0.0
	if enabled:
		if absf(_extension_input) > 0.001:
			var offset: Vector3 = _command_target_local - (config.shoulder_local_m as Vector3)
			var next_length: float = clampf(offset.length() + _extension_input * float(config.extension_speed_m_s) * delta,
				float(config.min_reach_m), float(config.max_reach_m))
			_command_target_local = config.shoulder_local_m + offset.normalized() * next_length
			_set_state("gripped" if gripped else "reaching")
		_target_local = _target_local.move_toward(_command_target_local, float(config.target_speed_m_s) * delta)
		var desired: Array[Transform3D] = _desired_local_frames(_target_local)
		_servo(hull, upper, desired[0].basis, "shoulder", delta)
		_servo(upper, forearm, desired[0].basis.transposed() * desired[1].basis, "elbow", delta)
		_servo(forearm, end_effector, desired[1].basis.transposed() * desired[2].basis, "wrist", delta)
	var error: float = constraint_error_m()
	max_constraint_error_m = maxf(max_constraint_error_m, error)
	_last_contact_count = 0
	_last_contact_bodies.clear()
	_last_contacts.clear()
	for body in get_bodies():
		for contacted in body.get_colliding_bodies():
			_last_contact_count += 1
			var identity: int = contacted.get_instance_id()
			if not _last_contact_bodies.has(identity): _last_contact_bodies.append(identity)
		var direct: PhysicsDirectBodyState3D = PhysicsServer3D.body_get_direct_state(body.get_rid())
		if direct != null:
			var contact_impulse_magnitudes: float = 0.0
			for contact in range(direct.get_contact_count()):
				var impulse: Vector3 = direct.get_contact_impulse(contact)
				contact_impulse_magnitudes += impulse.length()
				_last_contacts.append({"link_id": body.get_instance_id(), "link": str(body.name),
					"collider_id": direct.get_contact_collider_id(contact), "impulse_ns": impulse,
					"step_mean_force_n": impulse.length() / delta,
					"reported_local_position_m": direct.get_contact_local_position(contact),
					"reported_local_normal": direct.get_contact_local_normal(contact),
					"collider_world_position_m": direct.get_contact_collider_position(contact)})
			_peak_contact_force_n = maxf(_peak_contact_force_n, contact_impulse_magnitudes / delta)
	if error > float(config.max_structural_error_m):
		enabled = false
		last_reason = "structural_constraint_error_actuators_disabled"
		_set_state("fault")
	last_cost_us = Time.get_ticks_usec() - begin
	total_cost_us += last_cost_us

func _servo(parent: RigidBody3D, child: RigidBody3D, desired_relative: Basis, joint_name: String, delta: float) -> void:
	var desired_world: Basis = parent.global_basis.orthonormalized() * desired_relative
	var difference: Quaternion = (desired_world * child.global_basis.orthonormalized().transposed()).get_rotation_quaternion().normalized()
	if difference.w < 0.0: difference = -difference
	var angle: float = difference.get_angle()
	var rotation_error := Vector3.ZERO
	if angle > 0.000001: rotation_error = difference.get_axis() * angle
	var relative_omega: Vector3 = child.angular_velocity - parent.angular_velocity
	var stiffness: float = float(config[joint_name + "_stiffness_nm_rad"])
	var damping: float = float(config[joint_name + "_damping_nm_s_rad"])
	var torque_limit: float = float(config[joint_name + "_torque_nm"])
	# Rate-limited proportional reference provides finite commanded joint speed.
	# External impacts can drive faster; damping and torque remain bounded.
	var desired_rate: Vector3 = (rotation_error * (stiffness / damping)).limit_length(float(config.joint_speed_rad_s))
	var request: Vector3 = damping * (desired_rate - relative_omega)
	# An explicit isotropic damper is unstable around a long link's small axial
	# inertia at 60 Hz. Solve its local backward-Euler response using the actual
	# pair's world inverse inertia. This changes a torque request, not velocity.
	# Native joint coupling adds effective inertia, making this a conservative
	# implicit correction; the independent finite torque clamp still applies.
	var parent_inv: Basis = _world_inverse_inertia(parent)
	var child_inv: Basis = _world_inverse_inertia(child)
	var pair_inv := Basis(parent_inv.x + child_inv.x, parent_inv.y + child_inv.y, parent_inv.z + child_inv.z)
	var response_scale: float = damping * delta + stiffness * delta * delta
	var response := Basis(Vector3.RIGHT + pair_inv.x * response_scale,
		Vector3.UP + pair_inv.y * response_scale, Vector3.BACK + pair_inv.z * response_scale)
	var stable_request: Vector3 = response.inverse() * request
	var delivered: Vector3 = stable_request.limit_length(torque_limit)
	child.apply_torque(delivered)
	parent.apply_torque(-delivered)
	_pending_work.append({"parent": weakref(parent), "child": weakref(child), "torque_nm": delivered,
		"initial_relative_omega": relative_omega, "dt": delta})
	var ratio: float = delivered.length() / torque_limit
	saturation = maxf(saturation, ratio)
	_last_actuators.append({"joint": joint_name, "requested_torque_nm": request, "delivered_torque_nm": delivered,
		"limit_nm": torque_limit, "relative_angular_velocity_rad_s": relative_omega,
		"angular_error_rad": angle, "stable_requested_torque_nm": stable_request, "saturation": ratio})

func _world_inverse_inertia(body: RigidBody3D) -> Basis:
	var frame: Basis = body.global_basis.orthonormalized()
	var inverse_values := Vector3(1.0 / maxf(body.inertia.x, 0.0001), 1.0 / maxf(body.inertia.y, 0.0001), 1.0 / maxf(body.inertia.z, 0.0001))
	return frame * Basis.from_scale(inverse_values) * frame.transposed()

func _account_previous_work() -> void:
	# Integrate delivered torque against the measured mean angular speed across
	# its solver step, including acceleration from rest. Sampling only the speed
	# before applying a force incorrectly reports zero startup work.
	for row in _pending_work:
		var parent: Object = (row.parent as WeakRef).get_ref()
		var child: Object = (row.child as WeakRef).get_ref()
		if not is_instance_valid(parent) or not is_instance_valid(child): continue
		var final_relative: Vector3 = child.angular_velocity - parent.angular_velocity
		var work: float = (row.torque_nm as Vector3).dot(((row.initial_relative_omega as Vector3) + final_relative) * 0.5) * float(row.dt)
		actuator_work_j += maxf(0.0, work)
		actuator_heat_j += maxf(0.0, -work)
	_pending_work.clear()

func constraint_error_m() -> float:
	if not is_instance_valid(hull) or not is_instance_valid(end_effector): return 0.0
	var shoulder_error: float = shoulder_world().distance_to(upper.to_global(Vector3(0, 0, float(config.upper_length_m) * 0.5)))
	var elbow_error: float = upper.to_global(Vector3(0, 0, -float(config.upper_length_m) * 0.5)).distance_to(forearm.to_global(Vector3(0, 0, float(config.fore_length_m) * 0.5)))
	var wrist_error: float = forearm.to_global(Vector3(0, 0, -float(config.fore_length_m) * 0.5)).distance_to(end_effector.to_global(Vector3(0, 0, float(config.pad_depth_m) * 0.5)))
	return maxf(shoulder_error, maxf(elbow_error, wrist_error))

func mechanical_limits_snapshot() -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	for row in _joint_references:
		var parent: Object = (row.parent as WeakRef).get_ref()
		var child: Object = (row.child as WeakRef).get_ref()
		if not is_instance_valid(parent) or not is_instance_valid(child): continue
		var delta_frame: Basis = parent.global_basis.orthonormalized().transposed() * child.global_basis.orthonormalized() * (row.child_joint_basis as Basis)
		result.append({"joint": row.name, "reference_relative_basis": delta_frame,
			"relative_euler_yxz_rad": delta_frame.get_euler(), "limits_about_initial_frame_rad": row.limit_rad,
			"constraint": "native_generic6dof_angular_limit"})
	return result

func authored_initial_mass_properties() -> Dictionary:
	var rows: Array[Dictionary] = []
	for index in range(_initial_link_transforms.size()):
		var mass_value: float = [float(config.upper_mass_kg), float(config.fore_mass_kg), float(config.pad_mass_kg)][index]
		var sizes: Array = [config.upper_size_m, config.fore_size_m, config.pad_size_m]
		rows.append({"mass_kg": mass_value, "hull_local_transform": _initial_link_transforms[index],
			"local_inertia_kg_m2": CONFIG.box_inertia(mass_value, sizes[index])})
	return {"total_mass_kg": config.get("total_mass_kg", 0.0), "bodies": rows}

func assembly_snapshot() -> Dictionary:
	var bodies: Array[RigidBody3D] = get_bodies()
	if is_instance_valid(hull): bodies.push_front(hull)
	var total_mass: float = 0.0
	var weighted_com := Vector3.ZERO
	var linear_p := Vector3.ZERO
	var angular_l := Vector3.ZERO
	var angular_scale: float = 0.0
	var kinetic_j: float = 0.0
	var rows: Array[Dictionary] = []
	for body in bodies:
		var center: Vector3 = body.to_global(body.center_of_mass)
		var frame: Basis = body.global_basis.orthonormalized()
		# Use the same authoritative native velocity reads as asteroid_body's
		# momentum_snapshot. Mixing a cached node velocity with native target
		# velocity can create an apparent impulse at different observation phases.
		var linear_velocity: Vector3 = PhysicsServer3D.body_get_state(body.get_rid(), PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY)
		var angular_velocity: Vector3 = PhysicsServer3D.body_get_state(body.get_rid(), PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY)
		var spin: Vector3 = frame * (body.inertia * (frame.transposed() * angular_velocity))
		var momentum: Vector3 = body.mass * linear_velocity
		total_mass += body.mass
		weighted_com += center * body.mass
		linear_p += momentum
		angular_l += center.cross(momentum) + spin
		angular_scale += center.cross(momentum).length() + spin.length()
		kinetic_j += 0.5 * body.mass * linear_velocity.length_squared() + 0.5 * angular_velocity.dot(spin)
		rows.append({"id": body.get_instance_id(), "name": str(body.name), "rid_id": body.get_rid().get_id(),
			"mass_kg": body.mass, "local_com_m": body.center_of_mass, "world_com_m": center,
			"inertia_kg_m2": body.inertia, "transform": body.global_transform,
			"linear_velocity_m_s": linear_velocity, "angular_velocity_rad_s": angular_velocity})
	var assembly_com: Vector3 = weighted_com / maxf(total_mass, 0.001)
	var inertia_x := Vector3.ZERO
	var inertia_y := Vector3.ZERO
	var inertia_z := Vector3.ZERO
	for body in bodies:
		var frame: Basis = body.global_basis.orthonormalized()
		var native_tensor: Basis = frame * Basis.from_scale(body.inertia) * frame.transposed()
		var r: Vector3 = body.to_global(body.center_of_mass) - assembly_com
		# Parallel-axis theorem with all off-diagonal components retained.
		inertia_x += native_tensor.x + body.mass * Vector3(r.y*r.y+r.z*r.z, -r.x*r.y, -r.x*r.z)
		inertia_y += native_tensor.y + body.mass * Vector3(-r.y*r.x, r.x*r.x+r.z*r.z, -r.y*r.z)
		inertia_z += native_tensor.z + body.mass * Vector3(-r.z*r.x, -r.z*r.y, r.x*r.x+r.y*r.y)
	return {"total_mass_kg": total_mass, "center_of_mass_world_m": assembly_com,
		"inertia_about_assembly_com_world_kg_m2": Basis(inertia_x, inertia_y, inertia_z),
		"linear_momentum_ns": linear_p, "angular_momentum_world_kg_m2_s": angular_l,
		"angular_momentum_activity_scale_kg_m2_s": angular_scale,
		"kinetic_energy_j": kinetic_j, "bodies": rows}

func snapshot() -> Dictionary:
	var result: Dictionary = {"arm_id": arm_id, "generation": generation, "state": state,
		"enabled": enabled, "gripped": gripped, "last_reason": last_reason,
		"reach_m": shoulder_world().distance_to(pad_world()),
		"target_reach_m": (_command_target_local - (config.get("shoulder_local_m", Vector3.ZERO) as Vector3)).length(),
		"max_reach_m": reach_limit_m(), "min_reach_m": config.get("min_reach_m", 0.0),
		"pad_world_m": pad_world(), "shoulder_world_m": shoulder_world(),
		"target_world_m": hull.to_global(_command_target_local) if is_instance_valid(hull) else Vector3.ZERO,
		"constraint_error_m": constraint_error_m(), "max_constraint_error_m": max_constraint_error_m,
		"saturation": saturation, "actuator_work_j": actuator_work_j, "actuator_heat_j": actuator_heat_j,
		"actuators": _last_actuators.duplicate(true), "contact_count": _last_contact_count,
		"mechanical_limits": mechanical_limits_snapshot(),
		"contact_body_ids": _last_contact_bodies.duplicate(), "fixed_ticks": fixed_ticks,
		"contacts": _last_contacts.duplicate(true), "peak_contact_force_n": _peak_contact_force_n,
		"contact_force_measurement": "sum_of_native_contact_impulse_magnitudes_per_link_per_step_divided_by_dt",
		"last_cost_us": last_cost_us, "mean_cost_us": float(total_cost_us) / maxi(fixed_ticks, 1),
		"physical_joint_count": _joints.size(), "body_count": get_bodies().size(),
		"joint_architecture": "native_generic6dof_hard_limits_with_explicit_finite_torque_motors",
		"physics_backend": PhysicsServer3D.get_class()}
	return result

func retire(reason: String = "assembly_reset") -> void:
	if _retired: return
	_retired = true
	enabled = false
	gripped = false
	last_reason = reason
	_set_state("retired")
	for joint in _joints:
		if is_instance_valid(joint): joint.queue_free()
	_joints.clear()
	for body in get_bodies(): body.queue_free()
	_configured = false

func _exit_tree() -> void:
	# Joint children are destroyed with this service before a new assembly can
	# reuse its logical ID. No detached references survive an application reset.
	_retired = true
	_configured = false
