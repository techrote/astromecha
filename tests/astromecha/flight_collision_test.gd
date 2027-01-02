extends SceneTree
## Actual compound mecha vs slow moving convex asteroid at ordinary field speeds.
## Does not replace the donor's adverse 0.1m opposing-bullet CCD predicates.
const BODY = preload("res://gameplay/astromecha/flight/mecha_body.gd")
var checks: int = 0
var failures: int = 0
var failed_checks: Array[String] = []
var cases: Array[Dictionary] = []
var report_path: String = "user://astromecha-flight-collision-qualification.json"

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--report="): report_path = arg.trim_prefix("--report=")
	call_deferred("_run")

func check(predicate: bool, label: String) -> void:
	checks += 1
	if not predicate:
		failures += 1
		failed_checks.append(label)
		push_error("ASTROMECHA_COLLISION " + label)

func vec(value: Vector3) -> Array[float]:
	return [value.x, value.y, value.z]

func rock(at: Vector3, velocity: Vector3, radius: float, mass_kg: float) -> RigidBody3D:
	var body := RigidBody3D.new()
	body.mass = mass_kg
	body.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	body.inertia = Vector3.ONE * (0.4 * mass_kg * radius * radius)
	body.gravity_scale = 0.0
	body.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	body.angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	body.linear_damp = 0.0
	body.angular_damp = 0.0
	body.can_sleep = false
	body.continuous_cd = true
	body.contact_monitor = true
	body.max_contacts_reported = 8
	body.collision_layer = 2
	body.collision_mask = 3
	var shape := CollisionShape3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius = radius
	shape.shape = sphere
	body.add_child(shape)
	body.position = at
	body.linear_velocity = velocity
	var material := PhysicsMaterial.new()
	material.friction = 0.25
	material.bounce = 0.05
	body.physics_material_override = material
	root.add_child(body)
	body.force_update_transform()
	var rid: RID = body.get_rid()
	PhysicsServer3D.body_reset_mass_properties(rid)
	PhysicsServer3D.body_set_param(rid, PhysicsServer3D.BODY_PARAM_MASS, mass_kg)
	PhysicsServer3D.body_set_param(rid, PhysicsServer3D.BODY_PARAM_CENTER_OF_MASS, Vector3.ZERO)
	PhysicsServer3D.body_set_param(rid, PhysicsServer3D.BODY_PARAM_INERTIA, body.inertia)
	PhysicsServer3D.body_apply_central_impulse(rid, Vector3.ZERO)
	return body

func ticks(count: int) -> void:
	for index in range(count):
		await physics_frame
		await process_frame

func run_case(speed: float, variant: String) -> void:
	var label: String = "%s_%dmps" % [variant, roundi(speed)]
	var mecha = BODY.new()
	mecha.configure("industrial")
	mecha.set_flight_mode("manual")
	mecha.position = Vector3(12.0 if variant == "near_miss" else 0.0, 0, 16)
	mecha.linear_velocity = Vector3(0, 0, -speed)
	if variant == "mask_disabled":
		mecha.collision_layer = 0
		mecha.collision_mask = 0
	root.add_child(mecha)
	var target: RigidBody3D = rock(Vector3(0, 0, -16), Vector3(0, 0, 0.18), 5.0, 400000.0)
	var expected_p: Vector3 = Vector3(0, 0, -speed * mecha.mass + 0.18 * target.mass)
	var total_momentum_scale: float = speed * mecha.mass + 0.18 * target.mass
	var min_signed_separation: float = INF
	var contacts: int = 0
	var max_relative_p_error: float = 0.0
	var max_angular_speed: float = 0.0
	var max_contact_angular_momentum_relative_error: float = 0.0
	var ticks_count: int = ceili((32.0 / speed + 2.5) * 60.0)
	for index in range(ticks_count):
		await ticks(1)
		min_signed_separation = minf(min_signed_separation, mecha.global_position.z - target.global_position.z)
		contacts += mecha.get_colliding_bodies().size()
		var p: Vector3 = mecha.linear_velocity * mecha.mass + target.linear_velocity * target.mass
		max_relative_p_error = maxf(max_relative_p_error, (p - expected_p).length() / total_momentum_scale)
		max_angular_speed = maxf(max_angular_speed, mecha.angular_velocity.length())
		var target_frame: Basis = target.global_basis.orthonormalized()
		var angular: Vector3 = mecha.world_angular_momentum_kg_m2_s() + target_frame * (target.inertia * (target_frame.transposed() * target.angular_velocity))
		angular += mecha.global_position.cross(mecha.linear_velocity * mecha.mass) + target.global_position.cross(target.linear_velocity * target.mass)
		# All initial velocities/positions are collinear in head-on cases. Near
		# misses have their known orbital angular momentum about world origin.
		var initial_angular := Vector3(0, 12.0 * speed * mecha.mass if variant == "near_miss" else 0.0, 0)
		max_contact_angular_momentum_relative_error = maxf(max_contact_angular_momentum_relative_error, (angular - initial_angular).length() / (total_momentum_scale * 5.0))
	if variant == "head_on":
		check(contacts > 0, label + "_real_contact_observed")
		check(min_signed_separation > 5.0, label + "_compound_does_not_cross_rock")
		check(mecha.linear_velocity.z > -speed * 0.4, label + "_physical_collision_slows_mecha")
		check(max_relative_p_error < 0.003, label + "_linear_momentum_exchange")
	else:
		check(contacts == 0, label + "_no_false_contact")
		check(absf(mecha.linear_velocity.z + speed) < 0.0001, label + "_unobstructed_velocity_preserved")
		check(min_signed_separation < -5.0, label + "_expected_unimpeded_crossing")
	cases.append({"case": label, "ship_speed_m_s": speed, "target_speed_m_s": 0.18,
		"target_radius_m": 5.0, "ship_mass_kg": mecha.mass, "target_mass_kg": target.mass,
		"ship_collision_shapes": 9, "ccd_both_enabled": true, "sampled_contact_frames": contacts,
		"minimum_signed_separation_m": min_signed_separation, "final_ship_velocity_m_s": vec(mecha.linear_velocity),
		"final_target_velocity_m_s": vec(target.linear_velocity), "max_linear_momentum_relative_error": max_relative_p_error,
		"max_ship_angular_speed_rad_s": max_angular_speed,
		"observed_contact_angular_momentum_relative_error": max_contact_angular_momentum_relative_error,
		"contact_angular_momentum_qualification": "NOT_ASSERTED_GENERAL_BACKEND_ADVERSE_EVIDENCE_RETAINED"})
	mecha.queue_free()
	target.queue_free()
	await process_frame

func _run() -> void:
	check(PhysicsServer3D.get_class() == "RapierPhysicsServer3D", "actual_rapier")
	for speed in [5.0, 20.0, 40.0]:
		await run_case(speed, "head_on")
		await run_case(speed, "near_miss")
		await run_case(speed, "mask_disabled")
	var report: Dictionary = {"schema_version": 1, "suite": "flight_collision", "engine": Engine.get_version_info(),
		"backend": PhysicsServer3D.get_class(), "checks": checks, "failures": failures, "failed_checks": failed_checks,
		"cases": cases, "disposition": "PASS_BOUNDED_COMPOUND_CONTACT" if failures == 0 else "FAIL",
		"scope": "Industrial 9-convex-shape mecha vs 5m radius, 400t slowly moving asteroid, head-on and negative controls at 5/20/40m/s. This does not qualify tiny fast opposing bodies or general dynamic CCD."}
	var stream := FileAccess.open(report_path, FileAccess.WRITE)
	if stream: stream.store_string(JSON.stringify(report, "\t") + "\n")
	print("ASTROMECHA_FLIGHT_COLLISION_RESULT " + JSON.stringify(report))
	quit(0 if failures == 0 else 1)
