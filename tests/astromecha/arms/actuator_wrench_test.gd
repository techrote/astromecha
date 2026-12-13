extends "res://tests/astromecha/arm_articulation_test.gd"
## Isolate the actual retained servo's native torque transaction. Native joint
## and contact solving happen outside this immediate before/after boundary.

func native_omega(body: RigidBody3D) -> Vector3:
	return PhysicsServer3D.body_get_state(body.get_rid(),PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY)

func native_v(body: RigidBody3D) -> Vector3:
	return PhysicsServer3D.body_get_state(body.get_rid(),PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY)

func spin(body: RigidBody3D) -> Vector3:
	var frame: Basis = body.global_basis.orthonormalized()
	return frame*(body.inertia*(frame.transposed()*native_omega(body)))

func native_kinetic_energy(body: RigidBody3D) -> float:
	return float(PhysicsServer3D.call("body_get_kinetic_energy",body.get_rid()))

func torque_transaction(axis: Vector3, index: int) -> void:
	var parent: RigidBody3D = make_body(Vector3(40,0,0),650.0,Vector3(0.72,0.72,2.5),Vector3.ZERO,1)
	var child: RigidBody3D = make_body(Vector3(45,0,0),450.0,Vector3(0.62,0.62,2.5),Vector3.ZERO,1)
	parent.global_basis = Basis.from_euler(Vector3(0.25,0.20,-0.10))
	child.global_basis = Basis.from_euler(Vector3(0.30,-0.40,0.20))
	parent.angular_velocity = Vector3(0.10,-0.05,0.03)
	child.angular_velocity = Vector3(-0.15,0.07,0.04)
	var arm = ARM.new()
	root.add_child(arm)
	arm.config = CONFIG.make()
	arm.set_physics_process(false)
	await ticks(2)
	# Observe at the physics-frame boundary after native state synchronization.
	# A process-frame observation can mix the latest native velocity with the
	# preceding node rotation, especially for anisotropic spinning links.
	await physics_frame
	var parent_l: Vector3 = spin(parent)
	var child_l: Vector3 = spin(child)
	var energy_before: float = native_kinetic_energy(parent)+native_kinetic_energy(child)
	var linear_before: Vector3 = parent.mass*native_v(parent)+child.mass*native_v(child)
	var reported_before: float = arm.actuator_work_j-arm.actuator_heat_j
	var desired: Basis = parent.global_basis.transposed()*Basis(axis,0.40)*child.global_basis
	arm._servo(parent,child,desired,"shoulder",1.0/60.0)
	var row: Dictionary = arm._last_actuators[-1]
	var delivered: Vector3 = row.delivered_torque_nm
	var energy_change: float = native_kinetic_energy(parent)+native_kinetic_energy(child)-energy_before
	var reported_work: float = arm.actuator_work_j-arm.actuator_heat_j-reported_before
	var linear_error: float = (parent.mass*native_v(parent)+child.mass*native_v(child)-linear_before).length()
	var child_impulse_error: float = (spin(child)-child_l-delivered/60.0).length()
	var parent_impulse_error: float = (spin(parent)-parent_l+delivered/60.0).length()
	var angular_pair_error: float = (spin(parent)+spin(child)-parent_l-child_l).length()
	var work_error: float = absf(reported_work-energy_change)
	var label: String = "_axis_"+str(index)
	check(delivered.length()<=float(arm.config.shoulder_torque_nm)+0.001,"finite_torque_cap"+label)
	check(linear_error<0.00001,"pure_internal_torque_preserves_linear_momentum"+label)
	check(maxf(child_impulse_error,parent_impulse_error)<0.02,"actual_native_angular_impulse_equals_torque_dt"+label)
	check(angular_pair_error<0.02,"internal_torque_pair_preserves_angular_momentum"+label)
	check(absf(energy_change)>0.001,"nontrivial_native_actuator_energy_change"+label)
	check(work_error<0.01,"reported_actuator_work_matches_immediate_native_kinetic_change"+label)
	cases.append({"case":"immediate_native_torque_transaction","axis_world":axis,"dt_s":1.0/60.0,
		"parent_mass_kg":parent.mass,"child_mass_kg":child.mass,"actuator":row,
		"native_kinetic_change_j":energy_change,"reported_work_j":reported_work,"work_error_j":work_error,
		"linear_pair_residual_ns":linear_error,"angular_pair_residual_kg_m2_s":angular_pair_error,
		"child_angular_impulse_error_kg_m2_s":child_impulse_error,"parent_angular_impulse_error_kg_m2_s":parent_impulse_error,
		"scope":"isolated native torque-call boundary; excludes later joint and contact solving"})
	arm.queue_free()
	parent.queue_free()
	child.queue_free()
	await ticks(2)

func _run() -> void:
	check(PhysicsServer3D.get_class()=="RapierPhysicsServer3D","authenticated_rapier_required")
	check(PhysicsServer3D.has_method("body_get_kinetic_energy"),"native_kinetic_energy_boundary_observable")
	if not failures.is_empty():
		quit(1)
		return
	await torque_transaction(Vector3.RIGHT,0)
	await torque_transaction(Vector3.UP,1)
	await torque_transaction(Vector3.BACK,2)
	var source: Dictionary = {}
	if FileAccess.file_exists("res://astromecha-build.json"):
		source = JSON.parse_string(FileAccess.get_file_as_string("res://astromecha-build.json"))
	var result: Dictionary = {"schema":1,"suite":"arm_actuator_wrench","source":source,
		"backend_3d":PhysicsServer3D.get_class(),"rapier_version":str(PhysicsServer3D.call("get_version")),"engine":Engine.get_version_info(),
		"checks":checks,"failures":failures.size(),"failed_checks":failures,"cases":cases}
	var file := FileAccess.open(report_path,FileAccess.WRITE)
	if file: file.store_string(JSON.stringify(json_value(result),"\t")+"\n")
	print("ARM_ACTUATOR_WRENCH_RESULT "+JSON.stringify({"checks":checks,"failures":failures.size(),"failed_checks":failures,"report":report_path,
		"backend_3d":PhysicsServer3D.get_class(),"rapier_version":str(PhysicsServer3D.call("get_version")),"engine":Engine.get_version_info()}))
	quit(0 if failures.is_empty() else 1)
