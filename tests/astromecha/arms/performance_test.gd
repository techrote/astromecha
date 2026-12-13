extends SceneTree
## Headless native workload comparison. The benchmark explicitly steps the
## actual Rapier space once per Godot physics tick, measuring the entire native
## space_step call and body-state query flush separately from controllers.
## It does not rebuild or instrument the authenticated native binary.
const ARM = preload("res://gameplay/astromecha/arms/physical_arm.gd")
const GRIP = preload("res://gameplay/astromecha/arms/physical_grip.gd")
const FLIGHT = preload("res://gameplay/astromecha/flight/mecha_body.gd")
const CONFIG = preload("res://gameplay/astromecha/arms/mechanical_config.gd")

var report_path: String = "user://arm-native-performance.json"
var sample_count: int = 1200
var warmup_count: int = 180
var repeat_count: int = 3
var checks: int = 0
var failures: Array[String] = []
var cases: Array[Dictionary] = []
var _space: RID
var _automatic_space_disabled: bool = false

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--report="): report_path = arg.trim_prefix("--report=")
		if arg.begins_with("--samples="): sample_count = maxi(60, int(arg.trim_prefix("--samples=")))
		if arg.begins_with("--warmup="): warmup_count = maxi(30, int(arg.trim_prefix("--warmup=")))
		if arg.begins_with("--repeats="): repeat_count = clampi(int(arg.trim_prefix("--repeats=")), 1, 9)
	call_deferred("_run")

func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		failures.append(label)
		push_error("ARM_PERFORMANCE " + label)

func json_value(value: Variant) -> Variant:
	if value is Vector3: return [value.x,value.y,value.z]
	if value is Basis: return [json_value(value.x),json_value(value.y),json_value(value.z)]
	if value is Transform3D: return {"origin":json_value(value.origin),"basis":json_value(value.basis)}
	if value is Array:
		var result: Array = []
		for entry in value: result.append(json_value(entry))
		return result
	if value is Dictionary:
		var result: Dictionary = {}
		for key in value: result[key] = json_value(value[key])
		return result
	return value

func distribution(values: Array[float]) -> Dictionary:
	if values.is_empty(): return {}
	var sorted: Array[float] = values.duplicate()
	sorted.sort()
	var total: float = 0.0
	for value in sorted: total += value
	return {"count":sorted.size(),"mean_us":total/sorted.size(),"p50_us":sorted[floori((sorted.size()-1)*0.50)],
		"p95_us":sorted[floori((sorted.size()-1)*0.95)],"p99_us":sorted[floori((sorted.size()-1)*0.99)],
		"min_us":sorted[0],"max_us":sorted[-1]}

func box(at: Vector3, mass_kg: float, size_m: Vector3) -> RigidBody3D:
	var body := RigidBody3D.new()
	body.mass = mass_kg
	body.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	body.inertia = CONFIG.box_inertia(mass_kg,size_m)
	body.gravity_scale = 0.0
	body.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	body.angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	body.linear_damp = 0.0
	body.angular_damp = 0.0
	body.can_sleep = false
	body.continuous_cd = true
	body.collision_layer = 2
	body.collision_mask = 3
	body.set_meta("grippable",true)
	body.set_meta("grip_id","performance_dynamic_face")
	body.set_meta("grip_generation",0)
	var shape := CollisionShape3D.new()
	var collision := BoxShape3D.new()
	collision.size = size_m
	shape.shape = collision
	body.add_child(shape)
	body.position = at
	root.add_child(body)
	body.force_update_transform()
	var rid: RID = body.get_rid()
	PhysicsServer3D.body_reset_mass_properties(rid)
	PhysicsServer3D.body_set_param(rid,PhysicsServer3D.BODY_PARAM_MASS,body.mass)
	PhysicsServer3D.body_set_param(rid,PhysicsServer3D.BODY_PARAM_CENTER_OF_MASS,Vector3.ZERO)
	PhysicsServer3D.body_set_param(rid,PhysicsServer3D.BODY_PARAM_INERTIA,body.inertia)
	PhysicsServer3D.body_apply_central_impulse(rid,Vector3.ZERO)
	return body

func native_velocity(body: RigidBody3D) -> Vector3:
	return PhysicsServer3D.body_get_state(body.get_rid(),PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY)

func native_momentum(bodies: Array[RigidBody3D]) -> Vector3:
	var value := Vector3.ZERO
	for body in bodies: value += body.mass * native_velocity(body)
	return value

func native_angular_momentum(bodies: Array[RigidBody3D]) -> Vector3:
	var value := Vector3.ZERO
	for body in bodies:
		var center: Vector3 = body.to_global(body.center_of_mass)
		var frame: Basis = body.global_basis.orthonormalized()
		var omega: Vector3 = PhysicsServer3D.body_get_state(body.get_rid(),PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY)
		value += center.cross(body.mass*native_velocity(body)) + frame*(body.inertia*(frame.transposed()*omega))
	return value

func projected_arm_interval(arm: Node3D, axis: Vector3) -> Vector2:
	# A positive gap along any separating axis proves disjoint convex boxes.
	# Expand each authored box by its collision margin for a conservative bound.
	var interval := Vector2(INF,-INF)
	for body in arm.get_bodies():
		for child in body.get_children():
			if not child is CollisionShape3D or not child.shape is BoxShape3D: continue
			var half: Vector3 = child.shape.size*0.5 + Vector3.ONE*child.shape.margin
			var frame: Basis = child.global_basis
			var radius: float = absf(axis.dot(frame.x))*half.x + absf(axis.dot(frame.y))*half.y + absf(axis.dot(frame.z))*half.z
			var center: float = axis.dot(child.global_position)
			interval.x = minf(interval.x,center-radius)
			interval.y = maxf(interval.y,center+radius)
	return interval

func step_and_flush() -> Dictionary:
	var begin: int = Time.get_ticks_usec()
	PhysicsServer3D.call("space_step",_space,1.0/60.0)
	var stepped: int = Time.get_ticks_usec()
	PhysicsServer3D.call("space_flush_queries",_space)
	var flushed: int = Time.get_ticks_usec()
	return {"native_space_step_us":float(stepped-begin),"query_flush_us":float(flushed-stepped)}

func step_integrity() -> void:
	var body: RigidBody3D = box(Vector3(100,0,0),10.0,Vector3.ONE)
	body.linear_velocity = Vector3.RIGHT
	body.force_update_transform()
	PhysicsServer3D.call("space_update_queries",_space)
	var initial: Vector3 = body.global_position
	for index in range(3):
		await physics_frame
		await process_frame
	check(body.global_position.distance_to(initial)<0.000001,"automatic_space_is_inactive")
	for index in range(60):
		await physics_frame
		step_and_flush()
		await process_frame
	var travelled: Vector3 = body.global_position-initial
	check(absf(travelled.x-1.0)<0.001 and absf(travelled.y)+absf(travelled.z)<0.00001,"sixty_manual_native_steps_advance_exactly_one_second")
	check(native_velocity(body).distance_to(Vector3.RIGHT)<0.00001,"manual_native_step_preserves_inertial_velocity")
	cases.append({"case":"step_integrity","manual_steps":60,"dt_s":1.0/60.0,"displacement_m":travelled})
	body.queue_free()
	await process_frame

func measure(arm_count: int, attached: bool, repetition: int) -> void:
	var label: String = "%d_arm_%s_repeat_%d" % [arm_count,"gripped" if attached else "free",repetition]
	var hull = FLIGHT.new()
	check(hull.configure("industrial",{"articulated_arm_count":arm_count,"arm_mass_kg":1200.0}),label+"_hull_configured")
	root.add_child(hull)
	hull.set_physics_process(false)
	hull.set_flight_mode("manual")
	var target: RigidBody3D = box(Vector3(0,-0.25,-7.45 if attached else -20.0),400000.0,Vector3(16,10,6))
	var arms: Array[Node3D] = []
	var grips: Array[Node3D] = []
	var bodies: Array[RigidBody3D] = [hull,target]
	for index in range(arm_count):
		var arm = ARM.new()
		root.add_child(arm)
		check(arm.configure(hull,{"side":-1.0 if index==0 else 1.0,"generation":repetition}),label+"_arm_"+str(index))
		arm.set_physics_process(false)
		arms.append(arm)
		bodies.append_array(arm.get_bodies())
		if attached:
			var grip = GRIP.new()
			root.add_child(grip)
			check(grip.configure(arm),label+"_grip_configures_"+str(index))
			grip.set_physics_process(false)
			grips.append(grip)
	PhysicsServer3D.call("space_update_queries",_space)
	for index in range(grips.size()):
		var receipt: Dictionary = grips[index].try_acquire()
		check(bool(receipt.get("accepted",false)),label+"_grip_acquired_"+str(index)+"_"+str(receipt.get("reason","")))
	var initial_p: Vector3 = native_momentum(bodies)
	var initial_l: Vector3 = native_angular_momentum(bodies)
	var solver_us: Array[float] = []
	var flush_us: Array[float] = []
	var controller_us: Array[float] = []
	var complete_us: Array[float] = []
	var arm_reported_us: Array[float] = []
	var observations: Array[Dictionary] = []
	var max_constraint_error: float = 0.0
	var max_grip_error: float = 0.0
	var max_sampled_grip_error: float = 0.0
	var max_p_error: float = 0.0
	var max_l_error: float = 0.0
	var minimum_opposite_arm_gap: float = INF
	var physical_contact_steps: int = 0
	var lost_grip: bool = false
	var controller_only_started: int = 0
	for step in range(warmup_count+sample_count):
		await physics_frame
		# Every non-baseline variant receives the same finite mechanical intent.
		# One/two grips differ only by the real point constraints and contacts.
		var intent: float = 0.25*sin(TAU*float(step)/480.0)
		for arm in arms: arm.set_extension_input(intent)
		var all_begin: int = Time.get_ticks_usec()
		controller_only_started = all_begin
		for grip in grips: grip.step(1.0/60.0)
		for arm in arms: arm._physics_process(1.0/60.0)
		var controller_end: int = Time.get_ticks_usec()
		var timing: Dictionary = step_and_flush()
		var all_end: int = Time.get_ticks_usec()
		if step>=warmup_count:
			solver_us.append(float(timing.native_space_step_us))
			flush_us.append(float(timing.query_flush_us))
			controller_us.append(float(controller_end-controller_only_started))
			complete_us.append(float(all_end-all_begin))
			var reported: float = 0.0
			for arm in arms: reported += float(arm.last_cost_us)
			arm_reported_us.append(reported)
		# State extraction and JSON-shaped telemetry are outside timed intervals.
		max_p_error = maxf(max_p_error,native_momentum(bodies).distance_to(initial_p))
		max_l_error = maxf(max_l_error,native_angular_momentum(bodies).distance_to(initial_l))
		for arm in arms: max_constraint_error = maxf(max_constraint_error,arm.constraint_error_m())
		if arms.size()==2:
			var axis: Vector3 = hull.global_basis.x.normalized()
			var left: Vector2 = projected_arm_interval(arms[0],axis)
			var right: Vector2 = projected_arm_interval(arms[1],axis)
			minimum_opposite_arm_gap = minf(minimum_opposite_arm_gap,right.x-left.y)
		var contact_this_step: bool = false
		for arm in arms:
			if int(arm.get("_last_contact_count"))>0: contact_this_step = true
		if contact_this_step: physical_contact_steps += 1
		for grip in grips:
			max_grip_error = maxf(max_grip_error,float(grip.constraint_error_m))
			if step>=warmup_count: max_sampled_grip_error = maxf(max_sampled_grip_error,float(grip.constraint_error_m))
			if not grip.active: lost_grip = true
		if step%60==0:
			var rows: Array[Dictionary] = []
			for index in range(arms.size()):
				rows.append({"arm":arms[index].snapshot(),"grip":grips[index].snapshot() if index<grips.size() else {}})
			observations.append({"tick":step,"time_s":step/60.0,"closed_momentum_ns":native_momentum(bodies),
				"closed_angular_momentum_world_kg_m2_s":native_angular_momentum(bodies),
				"hull_position_m":hull.global_position,"hull_velocity_m_s":native_velocity(hull),
				"target_position_m":target.global_position,"target_velocity_m_s":native_velocity(target),"arms":rows})
		await process_frame
	check(solver_us.size()==sample_count,label+"_equal_sample_count")
	check(max_p_error<8.0,label+"_closed_linear_momentum_below_8Ns")
	check(max_constraint_error<0.035,label+"_joint_error_below_35mm")
	if arms.size()==2:
		check(minimum_opposite_arm_gap>0.05,label+"_opposite_arm_boxes_clear_by_at_least_50mm")
	if attached:
		check(not lost_grip,label+"_all_grips_remain_engaged")
		check(max_grip_error<0.30,label+"_initial_capture_stays_in_300mm_acquisition_envelope")
		check(max_sampled_grip_error<0.15,label+"_measured_phase_grip_error_below_150mm")
		check(physical_contact_steps>0,label+"_actual_native_environment_contact_observed")
	var total_mass: float = 0.0
	for body in bodies: total_mass += body.mass
	check(absf(total_mass-414000.0)<0.001,label+"_equal_total_mass")
	cases.append({"case":"native_physics_performance","label":label,"repetition":repetition,
		"arm_count":arm_count,"grip_count":grips.size(),"body_count":bodies.size(),"joint_count":arm_count*3,
		"warmup_steps":warmup_count,"sampled_steps":sample_count,"dt_s":1.0/60.0,
		"total_mass_kg":total_mass,"additional_solver_iterations_per_arm_body":4,
		"native_space_step":distribution(solver_us),"native_query_flush":distribution(flush_us),
		"controller_calls":distribution(controller_us),"controller_plus_native_step_plus_flush":distribution(complete_us),
		"arm_reported_internal_controller":distribution(arm_reported_us),
		"raw_native_step_us":solver_us,"raw_query_flush_us":flush_us,"raw_controller_us":controller_us,"raw_complete_us":complete_us,
		"max_linear_momentum_error_ns":max_p_error,"max_joint_error_m":max_constraint_error,"max_grip_error_m":max_grip_error,
		"max_angular_momentum_error_kg_m2_s":max_l_error,
		"angular_momentum_scope":"observed bounded experiment; does not expand existing general contact admission",
		"max_sampled_grip_error_m":max_sampled_grip_error,
		"minimum_opposite_arm_separating_axis_gap_m":minimum_opposite_arm_gap if arms.size()==2 else null,
		"opposite_arm_gap_method":"convex box projections on instantaneous hull X axis, each box expanded by collision margin; sampled every physical step",
		"actual_native_environment_contact_steps":physical_contact_steps,
		"lost_grip":lost_grip,"observations":observations,
		"scope":"headless actual native pipeline and query synchronization; no rendering or owner hardware claim"})
	for grip in grips:
		grip.release("benchmark_complete")
		grip.queue_free()
	for arm in arms: arm.queue_free()
	hull.queue_free()
	target.queue_free()
	await process_frame
	print("ARM_PERFORMANCE_CASE "+JSON.stringify({"label":label,"native":distribution(solver_us),"complete":distribution(complete_us),"lost_grip":lost_grip}))

func _run() -> void:
	check(PhysicsServer3D.get_class()=="RapierPhysicsServer3D","actual_authenticated_rapier")
	check(PhysicsServer3D.has_method("space_step") and PhysicsServer3D.has_method("space_flush_queries"),"supported_native_space_step_api")
	if not failures.is_empty():
		quit(1)
		return
	_space = root.world_3d.space
	PhysicsServer3D.space_set_active(_space,false)
	_automatic_space_disabled = true
	await step_integrity()
	var variants: Array[Dictionary] = [{"arms":0,"grip":false},{"arms":1,"grip":false},{"arms":2,"grip":false},
		{"arms":1,"grip":true},{"arms":2,"grip":true}]
	for repetition in range(repeat_count):
		var ordered: Array[Dictionary] = variants.duplicate()
		if repetition%2==1: ordered.reverse()
		for variant in ordered: await measure(int(variant.arms),bool(variant.grip),repetition)
	PhysicsServer3D.space_set_active(_space,true)
	_automatic_space_disabled = false
	var source: Dictionary = {}
	if FileAccess.file_exists("res://astromecha-build.json"):
		source = JSON.parse_string(FileAccess.get_file_as_string("res://astromecha-build.json"))
	var result: Dictionary = {"schema":1,"suite":"arm_native_performance","source":source,
		"backend_3d":PhysicsServer3D.get_class(),"rapier_version":str(PhysicsServer3D.call("get_version")),"engine":Engine.get_version_info(),
		"checks":checks,"failures":failures.size(),"failed_checks":failures,"cases":cases,
		"method":"Supported Rapier space_step + space_flush_queries, automatic space stepping disabled; one explicit step per Engine physics tick",
		"dt_s":1.0/60.0,"native_profiling_monitor_present":Performance.has_custom_monitor("rapier/step_ms"),
		"clock":"Time.get_ticks_usec wall clock; 1us resolution; actual native call boundary",
		"order":"alternating forward/reverse case order across equal repetitions",
		"excitation":"same sinusoidal extension intent, amplitude0.25, period8s; no continuous flight thrust",
		"renderer":"headless","two_arm_presentation":"UNQUALIFIED_LABORATORY_ONLY","owner_hardware_acceptance":"NOT_RUN"}
	var file := FileAccess.open(report_path,FileAccess.WRITE)
	if file: file.store_string(JSON.stringify(json_value(result),"\t")+"\n")
	print("ARM_PERFORMANCE_RESULT "+JSON.stringify({"checks":checks,"failures":failures.size(),"failed_checks":failures,"report":report_path,
		"backend_3d":PhysicsServer3D.get_class(),"rapier_version":str(PhysicsServer3D.call("get_version")),"engine":Engine.get_version_info()}))
	quit(0 if failures.is_empty() else 1)
