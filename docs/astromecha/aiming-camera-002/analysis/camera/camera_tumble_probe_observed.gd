extends SceneTree
const BODY = preload("res://gameplay/astromecha/flight/mecha_body.gd")
const FIELD = preload("res://gameplay/astromecha/world/asteroid_field.gd")
const RIG = preload("res://presentation/astromecha/player_rig.gd")
var samples: Array[Dictionary] = []
var elapsed: float = 0.0
func _initialize() -> void:
	_run.call_deferred()
func key(code: int, pressed: bool) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = pressed
	Input.parse_input_event(event)
	Input.flush_buffered_events()
func sample(ship: RigidBody3D, rig: Node, phase: String) -> void:
	var c: Dictionary = rig.camera_controller.get_observation()
	var rq: Quaternion = ship.get_global_transform_interpolated().basis.get_rotation_quaternion()
	var cq: Quaternion = rig.camera.global_basis.get_rotation_quaternion()
	var p: Vector3 = ship.global_position
	var acq_rate: Vector3 = c.get("acquisition_angular_velocity",Vector3.ZERO)
	var acq_accel: Vector3 = c.get("acquisition_acceleration",Vector3.ZERO)
	samples.append({"acquisition_rate":[acq_rate.x,acq_rate.y,acq_rate.z],"acquisition_acceleration_command":[acq_accel.x,acq_accel.y,acq_accel.z],"angular_acquisition_complete":c.get("angular_acquisition_complete",false),"elapsed_s":elapsed,"phase":phase,"engine_us":Time.get_ticks_usec(),"physics_frame":Engine.get_physics_frames(),"process_frame":Engine.get_process_frames(),"angular_speed_rad_s":ship.angular_velocity.length(),"angular_velocity":[ship.angular_velocity.x,ship.angular_velocity.y,ship.angular_velocity.z],"position":[p.x,p.y,p.z],"requested_rotation":[rig.last_command.rotation.x,rig.last_command.rotation.y,rig.last_command.rotation.z],"lock_state":c.lock_state,"lock_requested":c.lock_requested,"physics_callback_vs_prior_render_hull_error_rad":rig.camera_controller.quaternion_angle(cq,rq),"controller_cached_lock_error_rad":c.lock_angle_error_rad,"camera_state_process_frame":c.state_process_frame,"camera_state_engine_us":c.state_engine_us,"sampling_phase":"physics_frame_before_next_process_camera_update","camera_quaternion":[cq.x,cq.y,cq.z,cq.w],"render_hull_quaternion":[rq.x,rq.y,rq.z,rq.w]})
func _run() -> void:
	var world := Node3D.new()
	root.add_child(world)
	var field = FIELD.new()
	world.add_child(field)
	field.generate(1701,"standard")
	var ship = BODY.new()
	ship.configure("industrial")
	ship.position = Vector3(0,0,45)
	world.add_child(ship)
	var rig = RIG.new()
	world.add_child(rig)
	rig.setup(ship,field)
	# Accessible default control settings are an explicit native fixture condition.
	rig.settings = RIG.DEFAULTS.duplicate(true)
	for tick in range(6): await physics_frame
	key(KEY_1,true)
	key(KEY_1,false)
	for tick in range(6): await physics_frame
	var mode_before: String = ship.flight_mode
	key(KEY_Q,true)
	var achieved: bool = false
	var spin_time: float = 0.0
	for tick in range(1200):
		await physics_frame
		elapsed += 1.0/60.0
		spin_time += 1.0/60.0
		sample(ship,rig,"Q_spinup")
		if ship.angular_velocity.length() > 1.8:
			achieved = true
			break
	key(KEY_Q,false)
	var rate_at_R: float = ship.angular_velocity.length()
	key(KEY_R,true)
	key(KEY_R,false)
	for tick in range(720):
		await physics_frame
		elapsed += 1.0/60.0
		sample(ship,rig,"R_acquisition_tumbling")
	key(KEY_B,true)
	var brake_time: float = 0.0
	for tick in range(1800):
		await physics_frame
		elapsed += 1.0/60.0
		brake_time += 1.0/60.0
		sample(ship,rig,"B_recovery")
		if ship.angular_velocity.length() < 0.05: break
	key(KEY_B,false)
	for tick in range(240):
		await physics_frame
		elapsed += 1.0/60.0
		sample(ship,rig,"post_recovery_lock")
	var result := {"scope":"native actual InputEventKey through rig and finite Rapier actuators; default settings fixture; not browser gameplay", "source_foundation":"7d584370ed3580b4ab5fafafabbdf17489a0415f","scratch_camera_modified":true,"backend":PhysicsServer3D.get_class(),"mode_before":mode_before,"reached_1_8_rad_s":achieved,"spinup_s":spin_time,"angular_speed_at_R":rate_at_R,"brake_s":brake_time,"final_angular_speed":ship.angular_velocity.length(),"final_lock_state":rig.camera_controller.lock_state,"samples":samples}
	var output_name: String = OS.get_cmdline_user_args()[0] if OS.get_cmdline_user_args().size() else "camera-tumble-probe.json"
	var file := FileAccess.open("res://" + output_name,FileAccess.WRITE)
	file.store_string(JSON.stringify(result))
	file.close()
	result.erase("samples")
	print("ASTROMECHA_TUMBLE_PROBE "+JSON.stringify(result))
	world.queue_free()
	await process_frame
	quit(0 if achieved else 1)
