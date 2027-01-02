extends SceneTree
## Real Rapier presentation fixtures. Physical ship state is prescribed here,
## unlike the separate ordinary-input browser obstruction campaign.
const CAMERA=preload("res://presentation/astromecha/camera_controller.gd")
var checks:Array[Dictionary]=[]
var failures:int=0
func _initialize()->void:_run.call_deferred()
func check(label:String,passed:bool,detail:Variant=null)->void:
	checks.append({"check":label,"pass":passed,"detail":detail})
	if not passed:failures+=1;push_error(label+": "+str(detail))
func fixture()->Dictionary:
	var world:=Node3D.new();root.add_child(world)
	var body:=RigidBody3D.new();body.freeze=true;body.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF;world.add_child(body)
	var view:=Camera3D.new();view.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF;world.add_child(view);view.current=true
	await process_frame
	var c=CAMERA.new();c.initialize(view,body)
	var settings:Dictionary={"camera_follow":"elastic_3d","camera_omega":2.0,"camera_damping":1.0,"camera_distance":24.0,"camera_max_displacement":3.0}
	c.step(0.0,settings);c.spring_displacement=Vector3(-3,0,0);c.step(0.0,settings)
	var wall:=StaticBody3D.new();wall.collision_layer=2
	var shape:=CollisionShape3D.new();var box:=BoxShape3D.new();box.size=Vector3(0.2,3,3);shape.shape=box;wall.add_child(shape);wall.position=Vector3(-1.5,3,24);world.add_child(wall)
	await physics_frame;await physics_frame
	c.reset_follow();c.step(1.0/60.0,settings)
	return {"world":world,"body":body,"view":view,"c":c,"settings":settings,"wall":wall}
func _run()->void:
	check("actual Rapier backend",PhysicsServer3D.get_class()=="RapierPhysicsServer3D")
	var f:Dictionary=await fixture();var c=f.c
	check("known lateral wall stops the actual path",c.path_blocked and not c.clearance_failed and c.actual_position.x<-2.15,c.actual_position)
	check("blocked displacement starts explicit recovery",c.obstruction_recovering,c.obstruction_displacement)
	var before:Vector3=c.actual_position
	c.clear_transient_input()
	check("pause/input clearing preserves obstruction displacement",c.actual_position.distance_to(before)<0.001 and c.obstruction_recovering)
	var slide_point:Vector3=c._sweep_and_slide(f.body.get_world_3d().direct_space_state,Vector3(-3,3,24),Vector3(-1,4,24))
	check("actual cast follows a wall tangent",slide_point.y>3.95 and slide_point.x<-2.15 and c.path_slide_count>0,[slide_point,c.path_contact_normal])
	# The desired camera moves along the existing wall. Tangential motion must
	# remain available, with actual casts rather than a camera teleport.
	f.body.position.y+=1.0;f.body.reset_physics_interpolation();c.step(1.0/60.0,f.settings)
	check("moving nominal position retains safe progress",c.actual_position.y>before.y+0.5 and not c.clearance_failed,[c.actual_position,c.path_slide_count])
	check("moving nominal endpoint retains actual clearance",not c._overlaps(f.body.get_world_3d().direct_space_state,c.actual_position),c.actual_position)
	f.wall.queue_free();await physics_frame;await physics_frame
	before=c.actual_position;c.step(1.0/60.0,f.settings)
	check("released lateral obstruction restores at bounded speed",c.actual_position.distance_to(before)<=0.1001 and c.actual_position.distance_to(before)>0.05,c.actual_position.distance_to(before))
	check("clear endpoint can still be explicitly recovering",not c.blocked and c.obstruction_recovering)
	# Deliberate orbit remains direct: transport its entire nominal displacement,
	# while separately bounding the restoration relative to that new nominal.
	before=c.actual_position;var nominal_before:Vector3=c.nominal_position
	c.orbit(Vector2(100,0));c.step(1.0/60.0,f.settings)
	var nominal_delta:Vector3=c.nominal_position-nominal_before
	check("orbit transports nominal movement without recovery-rate lag",nominal_delta.length()>6.0 and ((c.actual_position-before)-nominal_delta).length()<=0.1001,[(c.actual_position-before).length(),nominal_delta.length()])
	check("orbit quaternion stays independent of recovery",CAMERA.quaternion_angle(c.orientation,Quaternion(Vector3.UP,-0.3))<0.000001)
	# One ordinary no-orbit frame establishes released angular rate zero.
	# This isolates positional recovery; immediate R after the prescribed100px
	# one-frame orbit is a separate18rad/s angular-overspeed experiment.
	c.step(1.0/60.0,f.settings)
	c.set_lock(true);c.step(1.0/60.0,f.settings)
	check("off-axis recovery cannot claim exact locked geometry",c.lock_state!="locked",c.lock_state)
	for i in range(240):c.step(1.0/60.0,f.settings)
	var relative:Vector3=f.body.global_basis.transposed()*(c.actual_position-f.body.global_position)
	check("recovery reaches exact astern lock",c.lock_state=="locked" and Vector2(relative.x,relative.y).length()<0.005 and relative.z>0.0,[c.lock_state,relative])
	check("completed recovery has no retained displacement",not c.obstruction_recovering and c.obstruction_displacement.length()<0.0001,c.obstruction_displacement)
	f.world.queue_free();await process_frame
	f=await fixture();c=f.c;f.wall.queue_free();await physics_frame;await physics_frame
	for i in range(40):c.step(1.0/60.0,f.settings)
	before=c.actual_position;nominal_before=c.nominal_position
	f.body.position+=Vector3(2,1,0);f.body.reset_physics_interpolation();c.step(1.0/60.0,f.settings)
	check("unobstructed rigid nominal following remains immediate",c.actual_position.distance_to(c.nominal_position)<0.00001 and ((c.actual_position-before)-(c.nominal_position-nominal_before)).length()<0.00001)
	print("ASTROMECHA_CAMERA_OBSTRUCTION_RECOVERY_RESULT "+JSON.stringify({"backend":PhysicsServer3D.get_class(),"checks":checks,"failures":failures,"scope":"prescribed presentation fixtures with actual Rapier casts; browser route assessed separately"}))
	f.world.queue_free();await process_frame;quit(0 if failures==0 else 1)
