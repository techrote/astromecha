extends SceneTree
## Actual Rapier camera geometry fixtures; no gameplay-pilot state controls.
const CAMERA = preload("res://presentation/astromecha/camera_controller.gd")
var checks: Array[Dictionary] = []
var failures: int = 0
func _initialize() -> void: _run.call_deferred()
func check(label: String, passed: bool, detail: Variant = null) -> void:
	checks.append({"check":label,"pass":passed,"detail":detail})
	if not passed:
		failures+=1
		push_error(label+": "+str(detail))
func fixture() -> Dictionary:
	var world:=Node3D.new();root.add_child(world)
	var ship:=RigidBody3D.new();ship.freeze=true;world.add_child(ship)
	var view:=Camera3D.new();view.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF;world.add_child(view);view.current=true
	await process_frame
	var c=CAMERA.new();c.initialize(view,ship)
	var settings:Dictionary={"camera_follow":"elastic_3d","camera_omega":2.0,"camera_damping":1.0,"camera_distance":24.0,"camera_max_displacement":3.0}
	c.step(0.0,settings)
	# Prescribed valid presentation state at the configured3m bound.
	c.spring_displacement=Vector3(-3,0,0);c.step(0.0,settings)
	var wall:=StaticBody3D.new();wall.collision_layer=2
	var shape:=CollisionShape3D.new();var box:=BoxShape3D.new();box.size=Vector3(0.2,3,3);shape.shape=box;wall.add_child(shape);wall.position=Vector3(-1.5,3,24);world.add_child(wall)
	await physics_frame;await physics_frame
	return {"world":world,"ship":ship,"controller":c,"settings":settings,"before":c.actual_position}
func _run() -> void:
	check("actual Rapier fixture backend",PhysicsServer3D.get_class()=="RapierPhysicsServer3D",PhysicsServer3D.get_class())
	var f:Dictionary=await fixture();var c=f.controller
	c.clear_transient_input();c.step(1.0/60.0,f.settings)
	check("transient input clear preserves elastic state",c.spring_displacement.length()>2.99 and c.discontinuity_resets==0,c.spring_displacement.length())
	check("transient clear remains position continuous",c.actual_position.distance_to(f.before)<0.01,c.actual_position.distance_to(f.before))
	f.world.queue_free();await process_frame
	for cause in ["ordinary_reset","model_change","large_frame_gap"]:
		f=await fixture();c=f.controller
		var dt:float=1.0/60.0
		match cause:
			"ordinary_reset":c.reset_follow()
			"model_change":f.settings.camera_follow="rigid"
			"large_frame_gap":dt=0.5
		c.step(dt,f.settings)
		var obs:Dictionary=c.get_observation()
		check(cause+" sweeps previous actual camera path",obs.path_blocked and obs.blocked and not obs.clearance_failed,obs.path_sweep_skip_reason)
		check(cause+" stops before known wall",c.actual_position.x<-2.15 and c.actual_position.distance_to(f.before)<0.8251,c.actual_position)
		check(cause+" cannot claim a teleport exception",not obs.craft_teleport_reset and obs.path_sweep_skip_reason=="")
		f.world.queue_free();await process_frame
	f=await fixture();c=f.controller
	# An explicit true new physical initial condition is the only skip exception.
	f.ship.position=Vector3(100,0,0);f.ship.reset_physics_interpolation()
	await physics_frame;await physics_frame
	c.reset_after_craft_teleport();c.step(1.0/60.0,f.settings)
	var teleport:Dictionary=c.get_observation()
	check("true craft teleport exception is explicitly labelled",teleport.craft_teleport_reset and teleport.path_sweep_skip_reason=="explicit_craft_teleport",teleport.path_sweep_skip_reason)
	check("true teleport initializes a clear endpoint near new craft",c.actual_position.distance_to(Vector3(100,3,24))<0.001 and not teleport.clearance_failed,c.actual_position)
	c.step(1.0/60.0,f.settings)
	check("teleport exception lasts only one step",not c.get_observation().craft_teleport_reset and c.get_observation().path_sweep_skip_reason=="")
	print("ASTROMECHA_CAMERA_RESET_PATH_RESULT "+JSON.stringify({"checks":checks,"failures":failures,"backend":PhysicsServer3D.get_class(),"scope":"prescribed presentation-state path fixtures, separate from native Escape pause probe and ordinary browser gameplay"}))
	f.world.queue_free();await process_frame;quit(0 if failures==0 else 1)
