extends SceneTree
## Bounded attitude-acquisition geometry on actual Rapier; separate from
## native InputEvent finite-actuator feasibility and ordinary browser footage.
const CAMERA = preload("res://presentation/astromecha/camera_controller.gd")
var checks: Array[Dictionary] = []
var failures: int = 0
func _initialize() -> void: _run.call_deferred()
func check(label: String, passed: bool, detail: Variant = null) -> void:
	checks.append({"check":label,"pass":passed,"detail":detail})
	if not passed:
		failures+=1
		push_error(label+": "+str(detail))
func rotation_vector(q: Quaternion) -> Vector3:
	q=q.normalized()
	if q.w<0.0:q=Quaternion(-q.x,-q.y,-q.z,-q.w)
	var axis:=Vector3(q.x,q.y,q.z)
	return axis.normalized()*2.0*atan2(axis.length(),q.w) if axis.length()>0.000000001 else Vector3.ZERO
func exercise(label: String, intervals: Array) -> void:
	var world:=Node3D.new();root.add_child(world)
	var body:=RigidBody3D.new();body.freeze=true;body.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF;world.add_child(body)
	var view:=Camera3D.new();view.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF;world.add_child(view);view.current=true
	await process_frame
	var c=CAMERA.new();c.initialize(view,body)
	var settings:Dictionary={"camera_follow":"rigid","camera_distance":24.0}
	c.step(0.0,settings)
	# Prescribed acceleration produces the same type of free-view rotating-hull
	# initial condition as the separate native Q-input probe; it is not a pilot.
	for i in range(495):
		var t:float=float(i+1)/60.0
		body.quaternion=Quaternion(Vector3.BACK,0.5*(1.8/8.25)*t*t)
		c.step(1.0/60.0,settings)
	var free_view:Quaternion=view.global_basis.get_rotation_quaternion()
	check(label+" free view stayed independent during hull spinup",CAMERA.quaternion_angle(free_view,Quaternion.IDENTITY)<0.000001)
	c.set_lock(true)
	var elapsed:float=0.0
	var index:int=0
	var previous:Quaternion=free_view
	var previous_rate:=Vector3.ZERO
	var previous_dt:float=float(intervals[0])
	var max_rate:float=0.0
	var max_acceleration:float=0.0
	var max_increment:float=0.0
	var first_lock:float=-1.0
	var handoff_rate_error:float=-1.0
	var handoff_acceleration:float=-1.0
	while elapsed<12.0-0.000001:
		var dt:float=minf(float(intervals[index%intervals.size()]),12.0-elapsed)
		elapsed+=dt
		body.quaternion=Quaternion(Vector3.BACK,0.5*1.8*8.25+1.8*elapsed)
		c.step(dt,settings)
		var actual:Quaternion=view.global_basis.get_rotation_quaternion().normalized()
		var turn:Vector3=rotation_vector(actual*previous.inverse())
		var rate:Vector3=turn/dt
		var acceleration:float=rate.distance_to(previous_rate)/((dt+previous_dt)*0.5)
		max_rate=maxf(max_rate,rate.length())
		max_acceleration=maxf(max_acceleration,acceleration)
		max_increment=maxf(max_increment,turn.length()/dt)
		if c.lock_state=="locked" and first_lock<0.0:
			first_lock=elapsed
			handoff_rate_error=rate.distance_to(Vector3(0,0,1.8))
			handoff_acceleration=acceleration
		previous=actual;previous_rate=rate;previous_dt=dt;index+=1
	check(label+" angular speed is bounded during capture",max_rate<=2.5002,max_rate)
	check(label+" vector angular acceleration is bounded",max_acceleration<=3.02,max_acceleration)
	check(label+" rotating hull is captured within finite interval",first_lock>0.0 and first_lock<10.0,first_lock)
	check(label+" exact handoff matches target angular rate",handoff_rate_error>=0.0 and handoff_rate_error<0.003,handoff_rate_error)
	check(label+" exact handoff introduces no acceleration spike",handoff_acceleration>=0.0 and handoff_acceleration<3.02,handoff_acceleration)
	check(label+" exact locked quaternion is retained",c.lock_state=="locked" and CAMERA.quaternion_angle(c.orientation,body.quaternion)<0.000001,c.lock_angle_error_rad)
	world.queue_free();await process_frame
func overspeed_entry() -> void:
	var world:=Node3D.new();root.add_child(world)
	var body:=RigidBody3D.new();body.freeze=true;body.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF;world.add_child(body)
	var view:=Camera3D.new();view.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF;world.add_child(view);view.current=true
	await process_frame
	var c=CAMERA.new();c.initialize(view,body)
	var settings:Dictionary={"camera_follow":"rigid","camera_distance":24.0}
	c.step(0.0,settings);c.orbit(Vector2(100,0));c.step(1.0/60.0,settings)
	var initial:Vector3=c._measured_camera_angular_velocity
	c.set_lock(true);c.step(1.0/60.0,settings)
	check("fast free orbit enters above acquisition cap",initial.length()>17.9,initial.length())
	check("overspeed entry decelerates without instantaneous clipping",c._acquisition_angular_velocity.length()>17.9 and c._acquisition_angular_velocity.distance_to(initial)<=3.0/60.0+0.0001,c._acquisition_angular_velocity)
	check("overspeed state is explicitly observable",c.get_observation().acquisition_overspeed_decelerating)
	var max_change:float=0.0;var before:Vector3=c._acquisition_angular_velocity
	var braking_to_cap_s:float=(initial.length()-CAMERA.ACQUISITION_MAX_SPEED)/CAMERA.ACQUISITION_MAX_ACCELERATION
	var elapsed:float=1.0/60.0
	for i in range(int(ceil(braking_to_cap_s*60.0))+2):
		c.step(1.0/60.0,settings);elapsed+=1.0/60.0
		max_change=maxf(max_change,c._acquisition_angular_velocity.distance_to(before)*60.0);before=c._acquisition_angular_velocity
	check("overspeed entry reaches cap with bounded angular acceleration",c._acquisition_angular_velocity.length()<=2.5001 and max_change<=3.001,[c._acquisition_angular_velocity.length(),max_change])
	# A declared characterization deadline, not a mathematical worst-case proof:
	# full initial-rate braking time + one full turn at the cap +12/omega settling.
	var capture_deadline_s:float=initial.length()/CAMERA.ACQUISITION_MAX_ACCELERATION+TAU/CAMERA.ACQUISITION_MAX_SPEED+12.0/CAMERA.ACQUISITION_OMEGA
	while elapsed<capture_deadline_s and c.lock_state!="locked":
		c.step(1.0/60.0,settings);elapsed+=1.0/60.0
	check("immediate R after18rad/s orbit eventually captures within declared deadline",c.lock_state=="locked" and elapsed<capture_deadline_s,[elapsed,capture_deadline_s])
	check("overspeed eventual capture reaches exact astern geometry",CAMERA.quaternion_angle(c.orientation,body.quaternion)<0.000001 and Vector2(c.actual_position.x,c.actual_position.y).length()<0.005,c.actual_position)
	world.queue_free();await process_frame

func _run() -> void:
	check("actual Rapier fixture backend",PhysicsServer3D.get_class()=="RapierPhysicsServer3D",PhysicsServer3D.get_class())
	for fps in [30,60,120]:await exercise(str(fps)+"Hz",[1.0/float(fps)])
	await exercise("irregular",[0.011,0.041,0.007,0.025,0.016,0.113])
	await overspeed_entry()
	print("ASTROMECHA_CAMERA_ATTITUDE_ACQUISITION_RESULT "+JSON.stringify({"checks":checks,"failures":failures,"backend":PhysicsServer3D.get_class(),"scope":"prescribed quaternion presentation fixtures; separate finite-actuator native InputEvent and browser experiments"}))
	quit(0 if failures==0 else 1)
