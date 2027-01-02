extends RefCounted
## Presentation only: this object never writes spacecraft pose, velocity or force.
## Angular orientation is persistent and independent from positional following.

const SPRING = preload("res://presentation/astromecha/camera_spring.gd")
const ORBIT_RADIANS_PER_PIXEL: float = 0.003
const ROLL_RADIANS_PER_SECOND: float = 0.9
const ACQUISITION_MAX_SPEED: float = 2.5
const ACQUISITION_MAX_ACCELERATION: float = 3.0
const ACQUISITION_OMEGA: float = 3.5
const ACQUISITION_POSE_TOLERANCE_RAD: float = 0.00002
const CINEMATIC_OMEGA: float = 2.0
const CINEMATIC_TURN_RATE: float = 0.95
const CINEMATIC_ORBIT_GRACE_S: float = 2.0
const FREE_HEIGHT_M: float = 3.0
const CLEARANCE_RADIUS_M: float = 0.55
const MAX_STEP_S: float = 0.25
const LOCK_POSITION_TRANSITION_S: float = 0.5
# Explicit presentation recovery speed, independent of the physical spring.
const OBSTRUCTION_RETURN_SPEED_M_S: float = 6.0

var camera: Camera3D
var ship: RigidBody3D
var requested_orientation: Quaternion = Quaternion.IDENTITY
var orientation: Quaternion = Quaternion.IDENTITY
var hull_relative_orientation: Quaternion = Quaternion.IDENTITY
var lock_requested: bool = false
var lock_state: String = "free"
var lock_angle_error_rad: float = 0.0
var orbit_input_active: bool = false
var nominal_position := Vector3.ZERO
var actual_position := Vector3.ZERO
var actual_velocity := Vector3.ZERO
var target_velocity := Vector3.ZERO
var tether_displacement := Vector3.ZERO
var relative_velocity := Vector3.ZERO
var rest_distance: float = 24.0
var separation: float = 24.0
var blocked: bool = false
var path_blocked: bool = false
var path_slide_count: int = 0
var path_contact_normal := Vector3.ZERO
var path_sweep_skip_reason: String = ""
var craft_teleport_reset: bool = false
var _craft_teleport_pending: bool = false
var clearance_failed: bool = false
var endpoint_recovered: bool = false
var model_bounds: Dictionary = {}
var obstruction_fraction: float = 1.0
var obstruction_recovering: bool = false
var obstruction_displacement := Vector3.ZERO
var _previous_nominal_position := Vector3.ZERO
var projected_ship_center := Vector2.ZERO
var projected_ship_visible: bool = false
var follow_model: String = "rigid"
var effective_follow_model: String = "rigid"
var discontinuity_resets: int = 0
var state_process_frame: int = -1
var state_engine_us: int = -1
var step_delta_s: float = 0.0
var acquisition_offset := Vector3.ZERO
var acquisition_relative_velocity := Vector3.ZERO
var acquisition_elapsed_s: float = 0.0
var _acquisition_active: bool = false
var _acquisition_start_offset := Vector3.ZERO
var _acquisition_start_velocity := Vector3.ZERO
var spring_displacement := Vector3.ZERO
var spring_relative_velocity := Vector3.ZERO
var _previous_target_velocity := Vector3.ZERO
var _previous_body_position := Vector3.ZERO
var _initialized: bool = false
var _follow_reset_pending: bool = true
var _cinematic_orbit_grace_s: float = 0.0
var _cinematic_steering: bool = false
var _height: float = FREE_HEIGHT_M
var _recovery_fraction: float = 1.0
var _clearance_shape: SphereShape3D
var _path_query: PhysicsShapeQueryParameters3D
var _owned_assembly_bodies: Array[WeakRef] = []
var _last_follow_model: String = "rigid"
var _attitude_acquired: bool = false
var _previous_body_orientation: Quaternion = Quaternion.IDENTITY
var _measured_camera_angular_velocity := Vector3.ZERO
var _acquisition_angular_velocity := Vector3.ZERO
var _acquisition_acceleration := Vector3.ZERO
var _model_local_bounds: AABB
var _model_bounds_available: bool = false
var _model_mesh_count: int = 0

func initialize(view_camera: Camera3D, physical_ship: RigidBody3D) -> void:
	camera = view_camera
	ship = physical_ship
	lock_requested = false
	lock_state = "free"
	_attitude_acquired = false
	_craft_teleport_pending = false
	craft_teleport_reset = false
	orbit_input_active = false
	_cinematic_orbit_grace_s = 0.0
	_cinematic_steering = false
	_height = FREE_HEIGHT_M
	_recovery_fraction = 1.0
	obstruction_recovering = false
	obstruction_displacement = Vector3.ZERO
	_clear_position_acquisition()
	spring_displacement = Vector3.ZERO
	spring_relative_velocity = Vector3.ZERO
	orientation = ship.global_basis.orthonormalized().get_rotation_quaternion().normalized()
	requested_orientation = orientation
	_previous_body_orientation = orientation
	_measured_camera_angular_velocity = Vector3.ZERO
	_acquisition_angular_velocity = Vector3.ZERO
	_acquisition_acceleration = Vector3.ZERO
	_previous_body_position = ship.global_position
	_previous_target_velocity = ship.linear_velocity
	_clearance_shape = SphereShape3D.new()
	_clearance_shape.radius = CLEARANCE_RADIUS_M
	_path_query = PhysicsShapeQueryParameters3D.new()
	_path_query.shape = _clearance_shape
	_path_query.collision_mask = 3
	_path_query.margin = 0.025
	_path_query.exclude = [ship.get_rid()]
	_owned_assembly_bodies.clear()
	_initialized = false
	_follow_reset_pending = true
	_cache_model_bounds()

func set_owned_assembly_bodies(bodies: Array) -> void:
	# Articulated links belong to the same viewed craft as the hull. They must
	# retain all physical collisions, but must not pull the chase camera inside
	# its own craft when a released hull rotates past its arm. The scene supplies
	# only this craft's current assembly; material/grip targets are never added.
	_owned_assembly_bodies.clear()
	for body: Variant in bodies:
		if is_instance_valid(body) and body is RigidBody3D and body != ship:
			_owned_assembly_bodies.append(weakref(body))
	_refresh_owned_collision_exclusions()

func _refresh_owned_collision_exclusions() -> void:
	var excluded: Array[RID] = [ship.get_rid()]
	for index in range(_owned_assembly_bodies.size() - 1, -1, -1):
		var body: Variant = _owned_assembly_bodies[index].get_ref()
		if not is_instance_valid(body) or body.is_queued_for_deletion():
			_owned_assembly_bodies.remove_at(index)
		else:
			excluded.append(body.get_rid())
	_path_query.exclude = excluded

func basis() -> Basis:
	return Basis(orientation).orthonormalized()

func orbit(relative: Vector2, sensitivity: float = 1.0) -> void:
	if not relative.is_finite():
		return
	if lock_requested:
		set_lock(false)
	# Right multiplication applies both increments in the current local frame.
	# There are no Euler accumulators, poles, horizon correction or world-up.
	var yaw: Quaternion = Quaternion(Vector3.UP, -relative.x * ORBIT_RADIANS_PER_PIXEL * sensitivity)
	var pitch: Quaternion = Quaternion(Vector3.RIGHT, relative.y * ORBIT_RADIANS_PER_PIXEL * sensitivity)
	orientation = (orientation * yaw * pitch).normalized()
	requested_orientation = orientation

func set_orbit_active(active: bool) -> void:
	orbit_input_active = active
	if active and lock_requested:
		set_lock(false)

func toggle_lock() -> String:
	set_lock(not lock_requested)
	return status_label()

func is_lock_requested() -> bool:
	return lock_requested

func set_lock(enabled: bool) -> void:
	if enabled:
		_acquisition_angular_velocity = _measured_camera_angular_velocity
	lock_requested = enabled
	_attitude_acquired = false
	lock_state = "acquiring" if enabled else "free"
	requested_orientation = ship.global_basis.orthonormalized().get_rotation_quaternion() if enabled and is_instance_valid(ship) else orientation
	# Unlock preserves the exact current quaternion; it never restores old yaw/pitch.

func clear_transient_input() -> void:
	orbit_input_active = false
	# Pausing/focus loss clears input, not presentation position or spring energy.
	# The paused application preserves elapsed time; resume continues this state.

func reset_follow() -> void:
	_follow_reset_pending = true

func reset_after_craft_teleport() -> void:
	# Game lifecycle exception for a true new physical initial condition only.
	# Ordinary pause, focus, settings, model changes and frame gaps must never
	# bypass the actual previous-camera path sweep.
	_follow_reset_pending = true
	_craft_teleport_pending = true

func status_label() -> String:
	match lock_state:
		"locked": return "HULL LOCKED"
		"acquiring": return "ACQUIRING LOCK"
		"obstructed": return "LOCK OBSTRUCTED"
	if follow_model == "cinematic":
		return "CINEMATIC FOLLOW" if _cinematic_steering else "CINEMATIC · FREE LOOK"
	return "FREE VIEW"

func step(delta: float, settings: Dictionary, roll_input: float = 0.0) -> void:
	if not is_instance_valid(camera) or not is_instance_valid(ship):
		return
	var dt: float = maxf(delta, 0.0)
	step_delta_s = dt
	var pose: Transform3D = ship.get_global_transform_interpolated()
	var body_orientation: Quaternion = pose.basis.orthonormalized().get_rotation_quaternion().normalized()
	var previous_position: Vector3 = actual_position
	var previous_camera_orientation: Quaternion = camera.global_basis.orthonormalized().get_rotation_quaternion().normalized()
	craft_teleport_reset = _craft_teleport_pending
	if not _initialized:
		orientation = body_orientation
		requested_orientation = orientation
	follow_model = str(settings.get("camera_follow", "rigid"))
	if follow_model not in ["rigid", "radial", "elastic_3d", "cinematic"]:
		follow_model = "rigid"
	var step_s: float = minf(dt, MAX_STEP_S)
	_cinematic_steering = false
	if orbit_input_active:
		_cinematic_orbit_grace_s = CINEMATIC_ORBIT_GRACE_S
	else:
		_cinematic_orbit_grace_s = maxf(0.0, _cinematic_orbit_grace_s - step_s)
	if follow_model == "cinematic" and not lock_requested and not orbit_input_active:
		_cinematic_steering = _cinematic_orbit_grace_s <= 0.0
		if _cinematic_steering:
			_advance_cinematic_heading(pose.basis, step_s)
	if orbit_input_active and absf(roll_input) > 0.0001:
		if lock_requested:
			set_lock(false)
		orientation = (orientation * Quaternion(Vector3.BACK, clampf(roll_input, -1.0, 1.0) * ROLL_RADIANS_PER_SECOND * minf(dt, MAX_STEP_S))).normalized()
		requested_orientation = orientation
	if lock_requested:
		requested_orientation = body_orientation
		if _attitude_acquired:
			orientation = body_orientation
		else:
			_advance_attitude_acquisition(minf(dt, MAX_STEP_S), _previous_body_orientation if _initialized else body_orientation, body_orientation)
		_height = move_toward(_height, 0.0, 6.0 * minf(dt, MAX_STEP_S))
	else:
		# Height transition is positional only; deliberate unlock never rotates view.
		_height = move_toward(_height, FREE_HEIGHT_M, 6.0 * minf(dt, MAX_STEP_S))
	var frame: Basis = basis()
	rest_distance = clampf(float(settings.get("camera_distance", 24.0)), 13.0, 45.0)
	effective_follow_model = "radial" if lock_requested and follow_model != "rigid" else ("elastic_3d" if follow_model == "cinematic" else follow_model)
	var model_changed: bool = effective_follow_model != _last_follow_model
	var elastic_transition: bool = model_changed and _initialized and not _follow_reset_pending and dt <= MAX_STEP_S and _last_follow_model != "rigid" and effective_follow_model != "rigid"
	if elastic_transition:
		if effective_follow_model == "radial":
			# R must not erase pre-existing 3D lag in one rendered frame. Retain
			# axial spring energy and acquire the lateral relationship explicitly.
			_acquisition_start_offset = spring_displacement - frame.z * spring_displacement.dot(frame.z)
			_acquisition_start_velocity = spring_relative_velocity - frame.z * spring_relative_velocity.dot(frame.z)
			acquisition_offset = _acquisition_start_offset
			acquisition_relative_velocity = _acquisition_start_velocity
			acquisition_elapsed_s = 0.0
			_acquisition_active = acquisition_offset.length_squared() > 0.00000001 or acquisition_relative_velocity.length_squared() > 0.00000001
			spring_displacement -= acquisition_offset
			spring_relative_velocity -= acquisition_relative_velocity
		else:
			# Unlocking midway also preserves position and relative velocity.
			spring_displacement += acquisition_offset
			spring_relative_velocity += acquisition_relative_velocity
			_clear_position_acquisition()
	var reset_now: bool = _follow_reset_pending or not _initialized or dt > MAX_STEP_S or (model_changed and not elastic_transition)
	if _initialized and pose.origin.distance_to(_previous_body_position) > maxf(50.0, ship.linear_velocity.length() * dt * 2.0 + 5.0):
		reset_now = true
	if reset_now:
		if _initialized:
			discontinuity_resets += 1
		spring_displacement = Vector3.ZERO
		spring_relative_velocity = Vector3.ZERO
		_previous_target_velocity = ship.linear_velocity
		_follow_reset_pending = false
		_clear_position_acquisition()
	var acceleration: Vector3 = (ship.linear_velocity - _previous_target_velocity) / dt if dt > 0.000001 and not reset_now else Vector3.ZERO
	var max_displacement: float = clampf(float(settings.get("camera_max_displacement", 3.0)), 0.0, 8.0)
	if effective_follow_model == "rigid":
		spring_displacement = Vector3.ZERO
		spring_relative_velocity = Vector3.ZERO
	elif dt > 0.0:
		if effective_follow_model == "radial":
			spring_displacement = frame.z * spring_displacement.dot(frame.z)
			spring_relative_velocity = frame.z * spring_relative_velocity.dot(frame.z)
			acceleration = frame.z * acceleration.dot(frame.z)
		var cinematic_tether: bool = follow_model == "cinematic" and not lock_requested
		var state: Array[Vector3] = SPRING.advance(spring_displacement, spring_relative_velocity, acceleration,
			CINEMATIC_OMEGA if cinematic_tether else clampf(float(settings.get("camera_omega", 3.5)), 0.8, 10.0),
			1.0 if cinematic_tether else clampf(float(settings.get("camera_damping", 1.0)), 0.4, 2.0), step_s)
		spring_displacement = state[0]
		spring_relative_velocity = state[1].limit_length(12.0)
		if spring_displacement.length() > max_displacement:
			spring_displacement = spring_displacement.limit_length(max_displacement)
			var outward: Vector3 = spring_displacement.normalized()
			if spring_relative_velocity.dot(outward) > 0.0:
				spring_relative_velocity -= outward * spring_relative_velocity.dot(outward)
	_advance_position_acquisition(minf(dt, MAX_STEP_S))
	var local_offset := Vector3(0.0, _height, rest_distance)
	nominal_position = pose.origin + frame * local_offset
	var elastic_offset: Vector3 = (spring_displacement + acquisition_offset).limit_length(max_displacement)
	var desired: Vector3 = nominal_position + elastic_offset
	blocked = false
	path_blocked = false
	path_slide_count = 0
	path_contact_normal = Vector3.ZERO
	clearance_failed = false
	endpoint_recovered = false
	obstruction_fraction = 1.0
	var space: PhysicsDirectSpaceState3D = ship.get_world_3d().direct_space_state
	_refresh_owned_collision_exclusions()
	var arm_fraction: float = _sweep_fraction(space, pose.origin, desired)
	blocked = arm_fraction < 0.99999
	if arm_fraction < _recovery_fraction or not _initialized:
		_recovery_fraction = arm_fraction
	else:
		_recovery_fraction = move_toward(_recovery_fraction, arm_fraction, minf(dt, MAX_STEP_S) * 1.5)
	var constrained: Vector3 = pose.origin.lerp(desired, _recovery_fraction)
	if _initialized and obstruction_recovering and not craft_teleport_reset:
		# Transport deliberate orbit and nominal craft motion without adding lag.
		# Only restoration of the previously obstructed displacement is limited.
		var carried_position: Vector3 = previous_position + (nominal_position - _previous_nominal_position)
		constrained = carried_position.move_toward(constrained, OBSTRUCTION_RETURN_SPEED_M_S * minf(dt, MAX_STEP_S))
		# This off-axis recovery has its own arm; the desired arm alone is insufficient.
		var recovered_arm_fraction: float = _sweep_fraction(space, pose.origin, constrained)
		if recovered_arm_fraction < 0.99999:
			constrained = pose.origin.lerp(constrained, recovered_arm_fraction)
			blocked = true
	path_sweep_skip_reason = "initialization" if not _initialized else ("explicit_craft_teleport" if craft_teleport_reset else "")
	if _initialized and not craft_teleport_reset:
		constrained = _sweep_and_slide(space, previous_position, constrained)
	blocked = blocked or path_blocked
	# cast_motion ignores an already intersecting start; explicitly check the end.
	if _overlaps(space, constrained):
		blocked = true
		if _initialized and not _overlaps(space, previous_position):
			constrained = previous_position
			endpoint_recovered = true
		else:
			# A reset has no previous safe camera position. Search only the same
			# arm for a clear endpoint; never invent a force or rotate the view.
			for index in range(15, -1, -1):
				var candidate: Vector3 = pose.origin.lerp(constrained, float(index) / 16.0)
				if not _overlaps(space, candidate):
					constrained = candidate
					endpoint_recovered = true
					break
		clearance_failed = _overlaps(space, constrained)
	if blocked:
		# Discard hidden spring energy while contact constrains the view.
		# The separately bounded restoration also covers lateral path blockers.
		spring_displacement = Vector3.ZERO
		spring_relative_velocity = Vector3.ZERO
		_clear_position_acquisition()
	actual_position = constrained
	obstruction_displacement = actual_position - desired
	obstruction_recovering = blocked or ((_initialized and obstruction_recovering and not craft_teleport_reset) and obstruction_displacement.length_squared() > 0.00000001)
	camera.global_position = actual_position
	camera.global_basis = frame
	actual_velocity = (actual_position - previous_position) / dt if _initialized and dt > 0.000001 else ship.linear_velocity
	target_velocity = ship.linear_velocity
	tether_displacement = actual_position - nominal_position
	relative_velocity = actual_velocity - target_velocity
	separation = actual_position.distance_to(pose.origin)
	obstruction_fraction = separation / maxf(desired.distance_to(pose.origin), 0.001)
	hull_relative_orientation = (body_orientation.inverse() * orientation).normalized()
	lock_angle_error_rad = quaternion_angle(orientation, body_orientation)
	if lock_requested:
		var astern_offset: Vector3 = pose.basis.orthonormalized().transposed() * (actual_position - pose.origin)
		var exact_geometry: bool = _attitude_acquired and not _acquisition_active and lock_angle_error_rad < 0.0001 and Vector2(astern_offset.x, astern_offset.y).length() < 0.005 and astern_offset.z > 0.0
		lock_state = "locked" if exact_geometry and not clearance_failed else ("obstructed" if blocked else "acquiring")
	else:
		lock_state = "free"
	projected_ship_visible = not camera.is_position_behind(pose.origin)
	projected_ship_center = camera.unproject_position(pose.origin) if projected_ship_visible else Vector2(-1.0, -1.0)
	_project_model_bounds(pose)
	_measured_camera_angular_velocity = _rotation_vector(orientation * previous_camera_orientation.inverse()) / dt if _initialized and dt > 0.000001 else Vector3.ZERO
	_previous_body_orientation = body_orientation
	_previous_target_velocity = ship.linear_velocity
	_previous_body_position = pose.origin
	_previous_nominal_position = nominal_position
	_last_follow_model = effective_follow_model
	state_process_frame = Engine.get_process_frames()
	state_engine_us = Time.get_ticks_usec()
	_craft_teleport_pending = false
	_initialized = true

func _advance_cinematic_heading(hull_basis: Basis, delta: float) -> void:
	if delta <= 0.0:
		return
	# Transport camera up with the shortest forward swing, without copying hull
	# roll or introducing a world horizon. Never swing around to follow retrograde drift.
	var forward: Vector3 = -hull_basis.z.normalized()
	var velocity: Vector3 = ship.linear_velocity
	if velocity.length_squared() > 0.000001:
		var motion_direction: Vector3 = velocity.normalized()
		var lead: float = 0.28 * smoothstep(1.0, 5.0, velocity.length()) * smoothstep(0.0, 0.65, forward.dot(motion_direction))
		forward = forward.lerp(motion_direction, lead).normalized()
	var frame: Basis = basis()
	var current_forward: Vector3 = -frame.z
	var angle: float = current_forward.angle_to(forward)
	if angle <= 0.00001:
		return
	var swing_axis: Vector3 = current_forward.cross(forward)
	if swing_axis.length_squared() < 0.00000001:
		swing_axis = frame.y # Stable, orthogonal axis for exact reversals.
	var step_angle: float = minf(angle * (1.0 - exp(-1.7 * delta)), CINEMATIC_TURN_RATE * delta)
	orientation = (Quaternion(swing_axis.normalized(), step_angle) * orientation).normalized()
	requested_orientation = orientation

func _advance_attitude_acquisition(delta: float, previous_target: Quaternion, current_target: Quaternion) -> void:
	if delta <= 0.000001:
		return
	var start_orientation: Quaternion = orientation
	var target_velocity: Vector3 = _rotation_vector(current_target * previous_target.inverse()) / delta
	var count: int = maxi(1, int(ceil(delta * 120.0)))
	var h: float = delta / float(count)
	for index in range(count):
		var target: Quaternion = previous_target.slerp(current_target, float(index) / float(count)).normalized()
		var error: Vector3 = _rotation_vector(target * orientation.inverse())
		var acceleration: Vector3 = (error * ACQUISITION_OMEGA * ACQUISITION_OMEGA + (target_velocity - _acquisition_angular_velocity) * 2.0 * ACQUISITION_OMEGA).limit_length(ACQUISITION_MAX_ACCELERATION)
		var next_velocity: Vector3
		if _acquisition_angular_velocity.length() > ACQUISITION_MAX_SPEED:
			# A fast deliberate free orbit can enter lock above the acquisition cap.
			# Decelerate that admitted rate; never instantaneously clip it to the cap.
			next_velocity = _acquisition_angular_velocity.move_toward(_acquisition_angular_velocity.normalized() * ACQUISITION_MAX_SPEED, ACQUISITION_MAX_ACCELERATION * h)
		else:
			next_velocity = (_acquisition_angular_velocity + acceleration * h).limit_length(ACQUISITION_MAX_SPEED)
		acceleration = (next_velocity - _acquisition_angular_velocity) / h
		var mean_velocity: Vector3 = (_acquisition_angular_velocity + next_velocity) * 0.5
		if mean_velocity.length_squared() > 0.000000000001:
			orientation = (Quaternion(mean_velocity.normalized(), mean_velocity.length() * h) * orientation).normalized()
		_acquisition_angular_velocity = next_velocity
		_acquisition_acceleration = acceleration
	# A geometric crossing alone is not an acquired lock. Require a small fixed
	# pose/rate residual plus an explicit bound on the actual final-frame rate
	# change. Bounds apply during acquisition, not the subsequent exact lock.
	var handoff_rate: Vector3 = _rotation_vector(current_target * start_orientation.inverse()) / delta
	var handoff_acceleration: float = handoff_rate.distance_to(_measured_camera_angular_velocity) / delta
	if quaternion_angle(orientation, current_target) < ACQUISITION_POSE_TOLERANCE_RAD and _acquisition_angular_velocity.distance_to(target_velocity) < 0.001 and target_velocity.length() <= ACQUISITION_MAX_SPEED + 0.001 and handoff_acceleration <= ACQUISITION_MAX_ACCELERATION + 0.001:
		orientation = current_target
		_acquisition_angular_velocity = target_velocity
		_attitude_acquired = true

static func _rotation_vector(q: Quaternion) -> Vector3:
	var relative: Quaternion = q.normalized()
	if relative.w < 0.0:
		relative = Quaternion(-relative.x, -relative.y, -relative.z, -relative.w)
	var axis := Vector3(relative.x, relative.y, relative.z)
	var magnitude: float = axis.length()
	return axis * (2.0 * atan2(magnitude, relative.w) / magnitude) if magnitude > 0.000000001 else Vector3.ZERO

func _clear_position_acquisition() -> void:
	_acquisition_active = false
	acquisition_offset = Vector3.ZERO
	acquisition_relative_velocity = Vector3.ZERO
	acquisition_elapsed_s = 0.0
	_acquisition_start_offset = Vector3.ZERO
	_acquisition_start_velocity = Vector3.ZERO

func _advance_position_acquisition(delta: float) -> void:
	if not _acquisition_active:
		return
	acquisition_elapsed_s = minf(acquisition_elapsed_s + delta, LOCK_POSITION_TRANSITION_S)
	var u: float = acquisition_elapsed_s / LOCK_POSITION_TRANSITION_S
	var u2: float = u * u
	var u3: float = u2 * u
	var u4: float = u3 * u
	var u5: float = u4 * u
	# Explicit quintic pose transition, not a replacement physical spring.
	# Preserve initial position and velocity; end at zero position/velocity/
	# acceleration. Its finite duration makes an exact lock state possible.
	acquisition_offset = _acquisition_start_offset * (1.0 - 10.0 * u3 + 15.0 * u4 - 6.0 * u5) + _acquisition_start_velocity * LOCK_POSITION_TRANSITION_S * (u - 6.0 * u3 + 8.0 * u4 - 3.0 * u5)
	acquisition_relative_velocity = _acquisition_start_offset * (-30.0 * u2 + 60.0 * u3 - 30.0 * u4) / LOCK_POSITION_TRANSITION_S + _acquisition_start_velocity * (1.0 - 18.0 * u2 + 32.0 * u3 - 15.0 * u4)
	if acquisition_elapsed_s >= LOCK_POSITION_TRANSITION_S:
		_clear_position_acquisition()

func _cache_model_bounds() -> void:
	_model_bounds_available = false
	_model_mesh_count = 0
	model_bounds = {}
	var artwork: Node3D = ship.get_node_or_null("ReplaceableMechaArtwork") as Node3D
	if not is_instance_valid(artwork):
		return
	var inverse_hull: Transform3D = ship.global_transform.affine_inverse()
	var gimbal: Node3D = artwork.find_child("ToolGimbal", true, false) as Node3D
	var tool_radius: float = 0.0
	var tool_origin: Vector3 = inverse_hull * gimbal.global_position if is_instance_valid(gimbal) else Vector3.ZERO
	for node in artwork.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		if mesh_node.mesh == null:
			continue
		var local_box: AABB = mesh_node.get_aabb()
		var to_hull: Transform3D = inverse_hull * mesh_node.global_transform
		var articulated: bool = is_instance_valid(gimbal) and gimbal.is_ancestor_of(mesh_node)
		for index in range(8):
			var point: Vector3 = to_hull * local_box.get_endpoint(index)
			if not _model_bounds_available:
				_model_local_bounds = AABB(point, Vector3.ZERO)
				_model_bounds_available = true
			else:
				_model_local_bounds = _model_local_bounds.expand(point)
			if articulated:
				tool_radius = maxf(tool_radius, point.distance_to(tool_origin))
		_model_mesh_count += 1
	if tool_radius > 0.0:
		# Conservative swept envelope includes all tool articulation and the
		# authored 0.36m recoil slide. Exhaust plumes are not part of this bound.
		var reach: Vector3 = Vector3.ONE * (tool_radius + 0.36)
		_model_local_bounds = _model_local_bounds.merge(AABB(tool_origin - reach, reach * 2.0))

func _project_model_bounds(pose: Transform3D) -> void:
	if not _model_bounds_available:
		return
	var low := Vector2(INF, INF)
	var high := Vector2(-INF, -INF)
	var near_depth: float = INF
	var count_in_front: int = 0
	for index in range(8):
		var world_point: Vector3 = pose * _model_local_bounds.get_endpoint(index)
		var depth: float = -camera.global_basis.z.dot(world_point - camera.global_position)
		near_depth = minf(near_depth, depth)
		if depth > 0.0001:
			var projected: Vector2 = camera.unproject_position(world_point)
			low = low.min(projected)
			high = high.max(projected)
			count_in_front += 1
	var screen := Rect2(low, high - low) if count_in_front > 0 else Rect2()
	var viewport: Rect2 = camera.get_viewport().get_visible_rect()
	var fraction: float = viewport.intersection(screen).get_area() / screen.get_area() if screen.get_area() > 0.0 else 0.0
	model_bounds = {"kind": "cached_mesh_aabb_with_conservative_tool_sweep", "approximate": true,
		"silhouette": false, "exhaust_included": false, "mesh_count": _model_mesh_count,
		"local_min": _model_local_bounds.position, "local_max": _model_local_bounds.end,
		"screen_min": low if count_in_front > 0 else Vector2.ZERO,
		"screen_max": high if count_in_front > 0 else Vector2.ZERO,
		"visible_envelope_fraction": fraction, "all_corners_in_front": count_in_front == 8,
		"near_plane_clearance_m": near_depth - camera.near,
		"within_viewport": count_in_front == 8 and viewport.encloses(screen)}

func _sweep_fraction(space: PhysicsDirectSpaceState3D, start: Vector3, finish: Vector3) -> float:
	var motion: Vector3 = finish - start
	if motion.length_squared() < 0.000001:
		return 1.0
	_path_query.transform = Transform3D(Basis.IDENTITY, start)
	_path_query.motion = motion
	var result: PackedFloat32Array = space.cast_motion(_path_query)
	if result.size() < 2:
		return 1.0
	var safe: float = clampf(float(result[0]), 0.0, 1.0)
	return maxf(0.0, safe - 0.025 / motion.length()) if safe < 0.99999 else 1.0

func _sweep_and_slide(space: PhysicsDirectSpaceState3D, start: Vector3, finish: Vector3) -> Vector3:
	var current: Vector3 = start
	var motion: Vector3 = finish - start
	# A stopped chord can otherwise trap the view while the independent orbit
	# keeps rotating. Follow the measured contact tangent, with bounded work.
	for iteration in range(3):
		var length: float = motion.length()
		if length < 0.0001:
			break
		_path_query.transform = Transform3D(Basis.IDENTITY, current)
		_path_query.motion = motion
		var result: PackedFloat32Array = space.cast_motion(_path_query)
		if result.size() < 2 or result[0] >= 0.99999:
			current += motion
			break
		path_blocked = true
		var safe: float = maxf(0.0, float(result[0]) - 0.025 / length)
		var contact_position: Vector3 = current + motion * minf(1.0, float(result[1]) + 0.002 / length)
		current += motion * safe
		# get_rest_info ignores motion: query the unsafe contact position itself.
		_path_query.transform = Transform3D(Basis.IDENTITY, contact_position)
		_path_query.motion = Vector3.ZERO
		var contact: Dictionary = space.get_rest_info(_path_query)
		if contact.is_empty():
			break
		var normal: Vector3 = (contact.normal as Vector3).normalized()
		if not normal.is_finite() or normal.length_squared() < 0.99:
			break
		path_contact_normal = normal
		path_slide_count += 1
		motion = (motion * (1.0 - safe)).slide(normal)
	return current

func _overlaps(space: PhysicsDirectSpaceState3D, point: Vector3) -> bool:
	_path_query.transform = Transform3D(Basis.IDENTITY, point)
	_path_query.motion = Vector3.ZERO
	return not space.intersect_shape(_path_query, 1).is_empty()

static func quaternion_angle(a: Quaternion, b: Quaternion) -> float:
	# atan2 of the relative quaternion is well conditioned near zero, unlike acos.
	var relative: Quaternion = (a.inverse() * b).normalized()
	return 2.0 * atan2(Vector3(relative.x, relative.y, relative.z).length(), absf(relative.w))

func get_observation() -> Dictionary:
	var actual_orientation: Quaternion = camera.global_basis.orthonormalized().get_rotation_quaternion() if is_instance_valid(camera) else orientation
	return {"angular_acquisition_model": "bounded_second_order", "acquisition_angular_velocity": _acquisition_angular_velocity, "acquisition_acceleration": _acquisition_acceleration, "acquisition_max_speed": ACQUISITION_MAX_SPEED, "acquisition_max_acceleration": ACQUISITION_MAX_ACCELERATION, "acquisition_pose_tolerance_rad": ACQUISITION_POSE_TOLERANCE_RAD, "acquisition_overspeed_decelerating": lock_requested and not _attitude_acquired and _acquisition_angular_velocity.length() > ACQUISITION_MAX_SPEED, "angular_acquisition_complete": _attitude_acquired, "requested_orientation": requested_orientation, "orientation": actual_orientation,
		"orbital_orientation": orientation, "state_process_frame": state_process_frame, "state_engine_us": state_engine_us, "step_delta_s": step_delta_s,
		"hull_relative_orientation": hull_relative_orientation, "lock_requested": lock_requested,
		"lock_state": lock_state, "lock_angle_error_rad": lock_angle_error_rad,
		"orbit_input_active": orbit_input_active, "nominal_position": nominal_position,
		"actual_position": actual_position, "actual_velocity": actual_velocity,
		"target_velocity": target_velocity, "tether_displacement": tether_displacement,
		"relative_velocity": relative_velocity, "spring_displacement": spring_displacement,
		"position_acquisition_active": _acquisition_active, "acquisition_offset": acquisition_offset,
		"acquisition_relative_velocity": acquisition_relative_velocity, "acquisition_elapsed_s": acquisition_elapsed_s,
		"acquisition_duration_s": LOCK_POSITION_TRANSITION_S, "acquisition_model": "quintic_pose_transition_not_spring",
		"spring_relative_velocity": spring_relative_velocity, "rest_distance": rest_distance,
		"separation": separation, "blocked": blocked, "path_blocked": path_blocked, "path_slide_count": path_slide_count, "path_contact_normal": path_contact_normal, "path_sweep_skip_reason": path_sweep_skip_reason, "craft_teleport_reset": craft_teleport_reset,
		"clearance_failed": clearance_failed, "endpoint_recovered": endpoint_recovered, "obstruction_fraction": obstruction_fraction,
		"owned_assembly_query_exclusion_count": _owned_assembly_bodies.size(),
		"obstruction_recovering": obstruction_recovering, "obstruction_displacement": obstruction_displacement, "obstruction_return_speed_m_s": OBSTRUCTION_RETURN_SPEED_M_S,
		"projected_ship_center": projected_ship_center, "projected_ship_visible": projected_ship_visible,
		"model_bounds": model_bounds if _model_bounds_available else null, "follow_model": follow_model, "effective_follow_model": effective_follow_model,
		"discontinuity_resets": discontinuity_resets, "clearance_radius_m": CLEARANCE_RADIUS_M}
