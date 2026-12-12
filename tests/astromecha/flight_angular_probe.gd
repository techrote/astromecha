extends SceneTree
## Retained diagnostic: compare authored and native tensor momentum with a bare
## RigidBody3D to separate stock integration drift from the ASTROMECHA controller.
const BODY = preload("res://gameplay/astromecha/flight/mecha_body.gd")
var samples: Dictionary = {}
var bodies: Array[RigidBody3D] = []
var report_path: String = "user://astromecha-angular-probe.json"

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--report="): report_path = arg.trim_prefix("--report=")
	call_deferred("_run")

func vec(v: Vector3) -> Array[float]:
	return [v.x, v.y, v.z]

func read_body(body: RigidBody3D) -> Dictionary:
	var rid: RID = body.get_rid()
	var direct: PhysicsDirectBodyState3D = PhysicsServer3D.body_get_direct_state(rid)
	var frame: Basis = body.global_basis.orthonormalized()
	var velocity: Vector3 = PhysicsServer3D.body_get_state(rid, PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY)
	return {"angular_velocity_rad_s": vec(velocity),
		"authored_angular_momentum": vec(frame * (body.inertia * (frame.transposed() * velocity))),
		"native_angular_momentum": vec(direct.inverse_inertia_tensor.inverse() * velocity),
		"native_inverse_inertia_diagonal": vec(direct.inverse_inertia),
		"basis_determinant": body.global_basis.determinant()}

func _run() -> void:
	for kind in ["bare", "mecha", "bare_coupled", "mecha_coupled"]:
		var body: RigidBody3D
		if kind.begins_with("mecha"):
			body = BODY.new()
			body.configure("industrial")
			body.set_flight_mode("manual")
		else:
			body = RigidBody3D.new()
			body.mass = 14000.0
			body.inertia = Vector3(58000, 65000, 72000)
			body.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
			body.gravity_scale = 0.0
			body.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
			body.angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
			body.linear_damp = 0.0
			body.angular_damp = 0.0
			body.can_sleep = false
			var shape := CollisionShape3D.new()
			var box := BoxShape3D.new()
			box.size = Vector3(4, 4, 4)
			shape.shape = box
			body.add_child(shape)
		body.name = kind
		body.collision_layer = 0
		body.collision_mask = 0
		body.angular_velocity = Vector3(0.20, 0.15, 0.10) if kind.ends_with("coupled") else Vector3(0, 0.09, 0)
		root.add_child(body)
		bodies.append(body)
	for index in range(4):
		await physics_frame
		await process_frame
	for body in bodies:
		samples[str(body.name)] = {"initial": read_body(body)}
	for index in range(600):
		await physics_frame
		await process_frame
	for body in bodies:
		samples[str(body.name)]["final"] = read_body(body)
		body.queue_free()
	await process_frame
	var report: Dictionary = {"backend": PhysicsServer3D.get_class(), "engine": Engine.get_version_info(),
		"duration_s": 10.0, "samples": samples, "classification": "diagnostic_not_general_collision_qualification"}
	var stream := FileAccess.open(report_path, FileAccess.WRITE)
	if stream: stream.store_string(JSON.stringify(report, "\t") + "\n")
	print("ASTROMECHA_ANGULAR_PROBE " + JSON.stringify(report))
	quit(0)
