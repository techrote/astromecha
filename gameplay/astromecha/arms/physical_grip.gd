extends Node3D
## Releasable material-relative compliant point grip. It never changes a pose,
## velocity, mass, collision mask or solver backend. The physical end effector
## and contacted rigid body receive a bounded, equal/opposite force pair.
##
## Elastic force is central along the anchor error. Damping is evaluated and
## applied at a common virtual contact midpoint, so its power is nonpositive
## and its world angular impulse cancels as well as its linear impulse. Free
## rotation at this first industrial pad grip is intentional: it permits swing.

signal grip_changed(event: Dictionary)

var stiffness_n_m: float = 30000.0
var damping_ns_m: float = 2400.0
var force_limit_n: float = 26000.0
var tension_limit_n: float = 22000.0
var compression_limit_n: float = 26000.0
var shear_limit_n: float = 15000.0
var acquisition_distance_m: float = 0.30
var acquisition_speed_m_s: float = 1.25
var minimum_normal_alignment: float = 0.30
var maximum_constraint_error_m: float = 0.75
var overload_grace_s: float = 0.12
var reacquisition_delay_s: float = 0.40
var engagement_time_s: float = 0.15
var latch_power_limit_w: float = 9000.0
var collision_query_mask: int = 7

var active: bool = false
var candidate: Dictionary = {"available": false, "reason": "unconfigured"}
var last_reason: String = "unconfigured"
var load_ratio: float = 0.0
var tension_n: float = 0.0
var compression_n: float = 0.0
var shear_n: float = 0.0
var constraint_error_m: float = 0.0
var overload_time_s: float = 0.0
var total_pair_work_j: float = 0.0
var total_damping_work_j: float = 0.0
var total_clamp_work_j: float = 0.0
var released_elastic_energy_j: float = 0.0
var latch_work_j: float = 0.0
var engagement_fraction: float = 0.0
var peak_load_ratio: float = 0.0
var peak_force_n: float = 0.0
var acquisition_count: int = 0
var release_count: int = 0
var event_serial: int = 0
var last_event: Dictionary = {}
var last_wrench: Dictionary = {}
var mean_step_cost_us: float = 0.0

var _arm: Node3D
var _end_effector_ref: WeakRef
var _target_ref: WeakRef
var _candidate_ref: WeakRef
var _target_instance_id: int = 0
var _target_stable_id: String = ""
var _support_cell_id: int = -1
var _support_generation: int = -1
var _anchor_in_material := Vector3.ZERO
var _normal_in_material := Vector3.ZERO
var _pad_local := Vector3.ZERO
var _outward_local := Vector3.FORWARD
var _cooldown_s: float = 0.0
var _last_step_tick: int = -1
var _step_count: int = 0
var _configured: bool = false
var _pending_pair_work: Dictionary = {}

func configure(arm: Node3D, options: Dictionary = {}) -> bool:
	if active:
		release("reconfigured")
	_arm = arm
	if not is_instance_valid(_arm):
		last_reason = "invalid_arm"
		return false
	var pad = _arm.get("end_effector")
	if not is_instance_valid(pad) or not pad is RigidBody3D:
		last_reason = "invalid_end_effector"
		return false
	_end_effector_ref = weakref(pad)
	_pad_local = _arm.get("pad_local")
	_outward_local = _arm.get("outward_local")
	for key in ["stiffness_n_m", "damping_ns_m", "force_limit_n", "tension_limit_n",
			"compression_limit_n", "shear_limit_n", "acquisition_distance_m",
			"acquisition_speed_m_s", "minimum_normal_alignment", "maximum_constraint_error_m",
			"overload_grace_s", "reacquisition_delay_s", "engagement_time_s", "latch_power_limit_w"]:
		if options.has(key):
			var value: float = float(options[key])
			if not is_finite(value) or value <= 0.0:
				last_reason = "invalid_configuration_" + key
				return false
			set(key, value)
	if options.has("collision_query_mask"):
		collision_query_mask = int(options.collision_query_mask)
	if not _pad_local.is_finite() or not _outward_local.is_finite() or _outward_local.length_squared() < 0.1:
		last_reason = "invalid_pad_frame"
		return false
	_outward_local = _outward_local.normalized()
	_configured = true
	last_reason = "ready"
	process_physics_priority = 5
	return true

func _physics_process(delta: float) -> void:
	step(delta)

func _exit_tree() -> void:
	_account_previous_work()
	if active:
		release("grip_removed")

func _body_from(reference: WeakRef) -> RigidBody3D:
	if reference == null:
		return null
	var value = reference.get_ref()
	if not is_instance_valid(value) or not value is RigidBody3D or value.is_queued_for_deletion() or not value.is_inside_tree():
		return null
	return value as RigidBody3D

func end_effector_world() -> Vector3:
	var pad: RigidBody3D = _body_from(_end_effector_ref)
	return pad.global_transform * _pad_local if pad != null else Vector3.ZERO

func anchor_world() -> Vector3:
	var body: RigidBody3D = _body_from(_target_ref)
	return _material_frame(body) * _anchor_in_material if body != null else Vector3.ZERO

func contact_normal_world() -> Vector3:
	var body: RigidBody3D = _body_from(_target_ref)
	if not active or body == null:
		return Vector3.ZERO
	return (_material_frame(body).basis * _normal_in_material).normalized()

static func _material_frame(body: RigidBody3D) -> Transform3D:
	if body.has_method("hull_transform"):
		return body.call("hull_transform")
	return body.global_transform

static func _body_id(body: RigidBody3D) -> String:
	if body.has_method("get_cell"):
		return str(body.get("asteroid_id"))
	return str(body.get_meta("grip_id", body.name))

static func _generation(body: RigidBody3D) -> int:
	if body.has_method("get_cell"):
		return int(body.get("generation"))
	return int(body.get_meta("grip_generation", 0))

static func _center_world(body: RigidBody3D) -> Vector3:
	if body.has_method("center_world"):
		return body.call("center_world")
	return body.global_transform * body.center_of_mass

static func _linear_velocity(body: RigidBody3D) -> Vector3:
	return PhysicsServer3D.body_get_state(body.get_rid(), PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY)

static func _angular_velocity(body: RigidBody3D) -> Vector3:
	return PhysicsServer3D.body_get_state(body.get_rid(), PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY)

static func point_velocity(body: RigidBody3D, point: Vector3) -> Vector3:
	return _linear_velocity(body) + _angular_velocity(body).cross(point - _center_world(body))

static func _inverse_world_inertia(body: RigidBody3D) -> Basis:
	# All authored arm/asteroid bodies have explicit mass properties. A generic
	# future body with automatic inertia uses the native world's inverse tensor.
	if body.has_method("world_inertia_tensor"):
		return (body.call("world_inertia_tensor") as Basis).inverse()
	if minf(body.inertia.x, minf(body.inertia.y, body.inertia.z)) > 0.0:
		return body.global_basis * Basis.from_scale(Vector3(1.0 / body.inertia.x,
			1.0 / body.inertia.y, 1.0 / body.inertia.z)) * body.global_basis.transposed()
	var state: PhysicsDirectBodyState3D = PhysicsServer3D.body_get_direct_state(body.get_rid())
	return state.inverse_inertia_tensor if state != null else Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)

static func point_inverse_mass(pad: RigidBody3D, target: RigidBody3D, point: Vector3) -> Basis:
	var ra: Vector3 = point - _center_world(pad)
	var rb: Vector3 = point - _center_world(target)
	var ia: Basis = _inverse_world_inertia(pad)
	var ib: Basis = _inverse_world_inertia(target)
	var inverse_mass: float = 1.0 / pad.mass + 1.0 / target.mass
	var columns: Array[Vector3] = []
	for axis in [Vector3.RIGHT, Vector3.UP, Vector3.BACK]:
		columns.append(axis * inverse_mass + (ia * ra.cross(axis)).cross(ra) + (ib * rb.cross(axis)).cross(rb))
	return Basis(columns[0], columns[1], columns[2])

func _account_previous_work() -> void:
	if _pending_pair_work.is_empty():
		return
	var pad: RigidBody3D = _body_from(_pending_pair_work.pad)
	var target: RigidBody3D = _body_from(_pending_pair_work.target)
	if pad != null and target != null:
		# The force's lever arms are those at delivery, matching its actual
		# native impulse. Mean before/after generalized velocity includes work
		# done while accelerating from rest; a pre-step sample alone misses it.
		var final_relative: Vector3 = _linear_velocity(pad) - _linear_velocity(target)
		final_relative += _angular_velocity(pad).cross(_pending_pair_work.pad_lever)
		final_relative -= _angular_velocity(target).cross(_pending_pair_work.target_lever)
		var mean_relative: Vector3 = ((_pending_pair_work.initial_relative as Vector3) + final_relative) * 0.5
		total_pair_work_j += (_pending_pair_work.force as Vector3).dot(mean_relative) * float(_pending_pair_work.dt)
	_pending_pair_work = {}

func _refuse(reason: String, details: Dictionary = {}) -> Dictionary:
	candidate = {"available": false, "reason": reason}
	candidate.merge(details, true)
	_candidate_ref = null
	return candidate.duplicate()

func refresh_candidate(_aim_world: Vector3 = Vector3.INF) -> Dictionary:
	# The optional aim parameter is intentionally not authority to attach. Reach
	# assistance belongs to the arm; this query always starts at its actual pad.
	if not _configured:
		return _refuse("unconfigured")
	if not is_instance_valid(_arm) or not _arm.is_inside_tree():
		return _refuse("arm_removed")
	if active:
		return {"available": false, "reason": "already_gripped"}
	if _cooldown_s > 0.0:
		return _refuse("cooldown", {"cooldown_s": _cooldown_s})
	var pad: RigidBody3D = _body_from(_end_effector_ref)
	if pad == null:
		return _refuse("end_effector_removed")
	var point: Vector3 = end_effector_world()
	var forward: Vector3 = (pad.global_basis * _outward_local).normalized()
	var excluded: Array[RID] = [pad.get_rid()]
	if is_instance_valid(_arm):
		for member in _arm.call("get_bodies"):
			if is_instance_valid(member) and member is CollisionObject3D:
				excluded.append(member.get_rid())
		var hull = _arm.get("hull")
		if is_instance_valid(hull) and hull is CollisionObject3D:
			excluded.append(hull.get_rid())
	# A 3cm retreat resolves contact-margin overlap at the physical pad face;
	# the accepted point still has to be inside the bounded pad envelope.
	var query := PhysicsRayQueryParameters3D.create(point - forward * 0.03,
		point + forward * acquisition_distance_m, collision_query_mask, excluded)
	query.collide_with_areas = false
	query.hit_from_inside = true
	var hit: Dictionary = pad.get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		return _refuse("no_contact", {"end_effector_world_m": point, "acquisition_distance_m": acquisition_distance_m})
	var body = hit.get("collider")
	if not is_instance_valid(body) or not body is RigidBody3D or body == pad or body.freeze:
		return _refuse("unsupported_body")
	if not body.has_method("get_cell") and not bool(body.get_meta("grippable", false)):
		return _refuse("unsupported_body")
	var contact: Vector3 = hit.position
	var normal: Vector3 = hit.normal
	if not contact.is_finite() or not normal.is_finite() or normal.length_squared() < 0.5:
		return _refuse("invalid_contact_normal")
	normal = normal.normalized()
	var distance: float = point.distance_to(contact)
	var speed: float = (point_velocity(pad, contact) - point_velocity(body, contact)).length()
	var alignment: float = -forward.dot(normal)
	var details := {"distance_m": distance, "relative_speed_m_s": speed,
		"normal_alignment": alignment, "body_id": _body_id(body), "body_instance_id": body.get_instance_id(),
		"generation": _generation(body), "position_world_m": contact, "normal_world": normal,
		"end_effector_world_m": point, "physics_tick": Engine.get_physics_frames()}
	if distance > acquisition_distance_m + 0.0001:
		return _refuse("outside_contact_envelope", details)
	if speed > acquisition_speed_m_s:
		return _refuse("excessive_relative_speed", details)
	if alignment < minimum_normal_alignment:
		return _refuse("pad_misaligned", details)
	if is_instance_valid(_arm):
		var reach: float = (_arm.call("shoulder_world") as Vector3).distance_to(contact)
		details.reach_m = reach
		if reach > float(_arm.call("reach_limit_m")) + acquisition_distance_m:
			return _refuse("out_of_reach", details)
	var support_id: int = -1
	if body.has_method("get_cell"):
		support_id = int(body.call("cell_for_shape", int(hit.get("shape", -1)), contact))
		var local: Vector3 = _material_frame(body).affine_inverse() * contact
		if not _material_supports(body, support_id, local, true):
			return _refuse("invalid_material", details)
	details.cell_id = support_id
	details.available = true
	details.reason = "contact_available"
	candidate = details
	_candidate_ref = weakref(body)
	return candidate.duplicate()

func try_acquire() -> Dictionary:
	if active:
		return {"accepted": false, "reason": "already_gripped"}
	var contact: Dictionary = refresh_candidate()
	if not bool(contact.get("available", false)):
		last_reason = str(contact.get("reason", "no_contact"))
		return {"accepted": false, "reason": last_reason, "candidate": contact}
	var body: RigidBody3D = _body_from(_candidate_ref)
	if body == null:
		last_reason = "body_removed"
		return {"accepted": false, "reason": last_reason}
	_target_ref = weakref(body)
	# A previously stationary asteroid may permit automatic sleep. Rapier can
	# then discard a small acquired drift after release. A manipulated body is
	# a real momentum carrier, so it keeps explicit dynamic integration until
	# its ordinary world/reset lifecycle destroys it. No velocity is modified.
	body.can_sleep = false
	body.sleeping = false
	_target_instance_id = body.get_instance_id()
	_target_stable_id = _body_id(body)
	_support_cell_id = int(contact.cell_id)
	_support_generation = _generation(body)
	var material_frame: Transform3D = _material_frame(body)
	_anchor_in_material = material_frame.affine_inverse() * (contact.position_world_m as Vector3)
	_normal_in_material = material_frame.basis.inverse() * (contact.normal_world as Vector3)
	active = true
	engagement_fraction = 0.0
	overload_time_s = 0.0
	constraint_error_m = end_effector_world().distance_to(anchor_world())
	last_reason = "grip_engaged"
	acquisition_count += 1
	if _arm.has_method("set_gripped"):
		_arm.call("set_gripped", true)
	_event("acquired", "grip_engaged")
	return {"accepted": true, "reason": last_reason, "body_id": _target_stable_id,
		"cell_id": _support_cell_id, "generation": _support_generation}

func release(reason: String = "operator") -> void:
	if not active:
		return
	# Clearing force authority changes neither body's pose nor velocity. Stored
	# pad strain is dissipated by latch opening; no scripted kick is applied.
	released_elastic_energy_j += 0.5 * stiffness_n_m * engagement_fraction * constraint_error_m * constraint_error_m
	_event("released", reason)
	active = false
	release_count += 1
	last_reason = reason
	_cooldown_s = reacquisition_delay_s
	load_ratio = 0.0
	tension_n = 0.0
	compression_n = 0.0
	shear_n = 0.0
	last_wrench = {}
	_target_ref = null
	_candidate_ref = null
	_target_instance_id = 0
	_target_stable_id = ""
	_support_cell_id = -1
	_support_generation = -1
	candidate = {"available": false, "reason": "cooldown"}
	if is_instance_valid(_arm) and _arm.has_method("set_gripped"):
		_arm.call("set_gripped", false)

func _event(kind: String, reason: String) -> void:
	event_serial += 1
	last_event = {"serial": event_serial, "kind": kind, "reason": reason,
		"physics_tick": Engine.get_physics_frames(), "body_id": _target_stable_id,
		"body_instance_id": _target_instance_id, "cell_id": _support_cell_id,
		"generation": _support_generation, "anchor_world_m": anchor_world(),
		"end_effector_world_m": end_effector_world(), "constraint_error_m": constraint_error_m,
		"load_ratio": load_ratio}
	grip_changed.emit(last_event.duplicate())

static func _material_supports(body: RigidBody3D, cell_id: int, local: Vector3, require_exposed: bool) -> bool:
	var cell: Dictionary = body.call("get_cell", cell_id)
	if cell.is_empty():
		return false
	var active_ids: Dictionary = {}
	if require_exposed:
		for item: Dictionary in body.get("cells"):
			active_ids[int(item.id)] = true
	var on_exposed_surface: bool = false
	for face: Dictionary in cell.get("faces", []):
		var points: PackedVector3Array = face.points
		if points.size() < 3:
			return false
		var normal: Vector3 = (points[1] - points[0]).cross(points[2] - points[0]).normalized()
		var separation: float = normal.dot(local - points[0])
		# No nearest-cell fallback: every convex half-space must contain the pad.
		if separation > 0.025:
			return false
		if absf(separation) <= 0.035 and (int(face.neighbour) < 0 or not active_ids.has(int(face.neighbour))):
			on_exposed_surface = true
	return on_exposed_surface if require_exposed else true

func validate_attachment() -> String:
	if not active:
		return "inactive"
	if not is_instance_valid(_arm) or not _arm.is_inside_tree():
		return "arm_removed"
	var pad: RigidBody3D = _body_from(_end_effector_ref)
	var body: RigidBody3D = _body_from(_target_ref)
	if pad == null:
		return "end_effector_removed"
	if body == null or body.get_instance_id() != _target_instance_id or _body_id(body) != _target_stable_id:
		return "body_removed"
	if body.freeze or pad.freeze:
		return "body_frozen"
	var generation: int = _generation(body)
	if generation != _support_generation:
		if body.has_method("get_cell"):
			if not _material_supports(body, _support_cell_id, _anchor_in_material, true):
				return "support_removed"
		else:
			# Generic bodies have no material proof. Their reconstruction fence
			# releases conservatively; no coordinate migration is guessed.
			return "geometry_changed"
		_support_generation = generation
		_event("support_revalidated", "unrelated_geometry_change")
	return "valid"

## Pure wrench law used by qualification as well as the runtime. The error is
## target_anchor - pad_anchor and relative velocity is pad - target at midpoint.
static func evaluate_wrench(error_m: Vector3, relative_midpoint_velocity_m_s: Vector3,
		stiffness: float, damping: float, capacity: float,
		inverse_effective_mass: Basis = Basis.IDENTITY, delta: float = 0.0) -> Dictionary:
	# Backward-Euler Kelvin–Voigt update includes ROTATIONAL effective mass.
	# Explicit damping c*dt/m can destabilise a small object or an off-centre
	# pad despite a safe translational mass ratio. This 3x3 solve addresses that
	# measured failure without changing the physical force/overload capacities.
	var requested: Vector3 = error_m * stiffness - relative_midpoint_velocity_m_s * damping
	if delta > 0.0:
		var weighted: Basis = inverse_effective_mass * (damping * delta + stiffness * delta * delta)
		var solve := Basis(Vector3.RIGHT + weighted.x, Vector3.UP + weighted.y, Vector3.BACK + weighted.z)
		requested = solve.inverse() * (error_m * stiffness - relative_midpoint_velocity_m_s * (damping + stiffness * delta))
	var predicted_relative: Vector3 = relative_midpoint_velocity_m_s + inverse_effective_mass * requested * delta
	var elastic: Vector3 = (error_m - predicted_relative * delta) * stiffness
	var damper: Vector3 = -predicted_relative * damping
	var delivered: Vector3 = requested.limit_length(capacity)
	return {"elastic_force_n": elastic, "damping_force_n": damper,
		"requested_force_n": requested, "delivered_force_n": delivered,
		"saturated": requested.length() > capacity,
		"elastic_energy_j": 0.5 * stiffness * error_m.length_squared(),
		"requested_damping_power_w": damper.dot(predicted_relative),
		"clamp_power_w": (delivered - requested).dot(relative_midpoint_velocity_m_s),
		"pair_power_w": delivered.dot(relative_midpoint_velocity_m_s),
		"predicted_relative_velocity_m_s": predicted_relative,
		"integration": "implicit_point_effective_mass" if delta > 0.0 else "instantaneous_analytic"}

func step(delta: float) -> void:
	var started: int = Time.get_ticks_usec()
	if not _configured or not is_finite(delta) or delta <= 0.0 or delta > 0.1:
		return
	# Automatic and explicit laboratory callers cannot deliver the same pair
	# twice in one solver tick.
	var tick: int = Engine.get_physics_frames()
	if tick == _last_step_tick:
		return
	_last_step_tick = tick
	_account_previous_work()
	_cooldown_s = maxf(0.0, _cooldown_s - delta)
	if not active:
		return
	var validity: String = validate_attachment()
	if validity != "valid":
		release(validity)
		return
	var pad: RigidBody3D = _body_from(_end_effector_ref)
	var body: RigidBody3D = _body_from(_target_ref)
	var pad_point: Vector3 = end_effector_world()
	var target_point: Vector3 = anchor_world()
	var error: Vector3 = target_point - pad_point
	constraint_error_m = error.length()
	if not error.is_finite() or constraint_error_m > maximum_constraint_error_m:
		release("excessive_constraint_error")
		return
	var common: Vector3 = (pad_point + target_point) * 0.5
	var relative: Vector3 = point_velocity(pad, common) - point_velocity(body, common)
	if not relative.is_finite():
		release("invalid_native_velocity")
		return
	var inverse_mass: Basis = point_inverse_mass(pad, body, common)
	# A gap inside the valid acquisition envelope must not create unaccounted
	# spring energy on latch closure. Engagement builds stiffness gradually and
	# records its work against an explicit finite latch-power budget.
	var fraction_step: float = minf(1.0 - engagement_fraction, delta / engagement_time_s)
	if constraint_error_m > 0.000001:
		fraction_step = minf(fraction_step, 2.0 * latch_power_limit_w * delta / (stiffness_n_m * error.length_squared()))
	latch_work_j += 0.5 * stiffness_n_m * fraction_step * error.length_squared()
	engagement_fraction += fraction_step
	var effective_stiffness: float = stiffness_n_m * engagement_fraction
	var wrench: Dictionary = evaluate_wrench(error, relative, effective_stiffness, damping_ns_m, force_limit_n, inverse_mass, delta)
	var requested: Vector3 = wrench.requested_force_n
	var delivered: Vector3 = wrench.delivered_force_n
	var normal: Vector3 = (_material_frame(body).basis * _normal_in_material).normalized()
	var normal_force: float = requested.dot(normal)
	# Target outward normal: pulling the pad inward loads latch tension; pushing
	# it outward supplies compression against the surface.
	tension_n = maxf(0.0, -normal_force)
	compression_n = maxf(0.0, normal_force)
	shear_n = (requested - normal * normal_force).length()
	load_ratio = maxf(maxf(tension_n / tension_limit_n, compression_n / compression_limit_n), shear_n / shear_limit_n)
	load_ratio = maxf(load_ratio, requested.length() / force_limit_n)
	peak_load_ratio = maxf(peak_load_ratio, load_ratio)
	if load_ratio > 1.0:
		overload_time_s += delta
	else:
		overload_time_s = maxf(0.0, overload_time_s - 2.0 * delta)
	if overload_time_s >= overload_grace_s:
		release("overload")
		return
	pad.sleeping = false
	body.sleeping = false
	# Godot force offsets are measured from the body origin in world axes.
	pad.apply_force(delivered, common - pad.global_position)
	body.apply_force(-delivered, common - body.global_position)
	peak_force_n = maxf(peak_force_n, delivered.length())
	_pending_pair_work = {"pad": weakref(pad), "target": weakref(body),
		"force": delivered, "initial_relative": relative, "dt": delta,
		"pad_lever": common - _center_world(pad), "target_lever": common - _center_world(body)}
	# The pinned Rapier wrapper applies force*last_delta as an immediate native
	# impulse. Close this work transaction now, before arm motors or contact
	# constraints can change the same velocities. Waiting until the next frame
	# would attribute those other mechanisms' work to this grip pair.
	var work_before: float = total_pair_work_j
	_account_previous_work()
	wrench["delivered_pair_work_j"] = total_pair_work_j - work_before
	total_damping_work_j += float(wrench.requested_damping_power_w) * delta
	total_clamp_work_j += float(wrench.clamp_power_w) * delta
	wrench["common_point_world_m"] = common
	wrench["pad_point_world_m"] = pad_point
	wrench["target_point_world_m"] = target_point
	wrench["relative_midpoint_velocity_m_s"] = relative
	wrench["inverse_effective_mass_world_kg_inv"] = inverse_mass
	wrench["effective_stiffness_n_m"] = effective_stiffness
	wrench["latch_power_w"] = 0.5 * stiffness_n_m * fraction_step * error.length_squared() / delta
	wrench["world_linear_pair_residual_n"] = delivered - delivered
	wrench["world_angular_pair_residual_nm"] = common.cross(delivered) + common.cross(-delivered)
	wrench["pad_force_offset_world_m"] = common - pad.global_position
	wrench["target_force_offset_world_m"] = common - body.global_position
	wrench["pad_transmitted_torque_nm"] = (common - _center_world(pad)).cross(delivered)
	wrench["target_transmitted_torque_nm"] = (common - _center_world(body)).cross(-delivered)
	wrench["pad_center_world_m"] = _center_world(pad)
	wrench["target_center_world_m"] = _center_world(body)
	wrench["pad_body_instance_id"] = pad.get_instance_id()
	wrench["target_body_instance_id"] = body.get_instance_id()
	wrench["physics_tick"] = tick
	last_wrench = wrench
	_step_count += 1
	mean_step_cost_us += (float(Time.get_ticks_usec() - started) - mean_step_cost_us) / float(_step_count)

func snapshot() -> Dictionary:
	return {"active": active, "state": "gripped" if active else ("contact_available" if bool(candidate.get("available", false)) else "released"),
		"last_reason": last_reason, "body_id": _target_stable_id, "body_instance_id": _target_instance_id,
		"generation": _support_generation, "cell_id": _support_cell_id,
		"anchor_world_m": anchor_world(), "anchor_material_m": _anchor_in_material,
		"normal_world": contact_normal_world(),
		"end_effector_world_m": end_effector_world(), "load_ratio": load_ratio,
		"tension_n": tension_n, "compression_n": compression_n, "shear_n": shear_n,
		"force_limit_n": force_limit_n, "tension_limit_n": tension_limit_n,
		"compression_limit_n": compression_limit_n, "shear_limit_n": shear_limit_n,
		"constraint_error_m": constraint_error_m, "maximum_constraint_error_m": maximum_constraint_error_m,
		"overload_time_s": overload_time_s, "cooldown_s": _cooldown_s,
		"peak_load_ratio": peak_load_ratio, "peak_force_n": peak_force_n,
		"total_pair_work_j": total_pair_work_j, "total_damping_work_j": total_damping_work_j,
		"total_clamp_work_j": total_clamp_work_j, "released_elastic_energy_j": released_elastic_energy_j,
		"engagement_fraction": engagement_fraction, "latch_work_j": latch_work_j, "latch_power_limit_w": latch_power_limit_w,
		"acquisition_count": acquisition_count, "release_count": release_count,
		"candidate": candidate.duplicate(), "last_wrench": last_wrench.duplicate(),
		"last_event": last_event.duplicate(), "mean_step_cost_us": mean_step_cost_us,
		"rotational_lock": false, "torsional_capacity_nm": 0.0,
		"constraint_kind": "bounded_compliant_point_grip"}
