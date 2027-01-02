extends SceneTree
const CAMERA=preload("res://presentation/astromecha/camera_controller.gd")
func _initialize() -> void: _run.call_deferred()
func vec(v:Vector3)->Array:return [v.x,v.y,v.z]
func _run()->void:
	var world:=Node3D.new();root.add_child(world)
	var ship:=RigidBody3D.new();ship.freeze=true;world.add_child(ship)
	var camera:=Camera3D.new();camera.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF;world.add_child(camera)
	var controller=CAMERA.new();controller.initialize(camera,ship)
	var options:Dictionary={"camera_follow":"elastic_3d","camera_omega":2.0,"camera_damping":1.0,"camera_distance":24.0,"camera_max_displacement":3.0}
	controller.step(0.0,options)
	# Explicit presentation-state fixture, not a gameplay-pilot action.
	controller.spring_displacement=Vector3(-3,0,0)
	controller.step(0.0,options)
	var before:Vector3=controller.actual_position
	var wall:=StaticBody3D.new();wall.collision_layer=2
	var shape:=CollisionShape3D.new();var box:=BoxShape3D.new();box.size=Vector3(0.2,3.0,3.0);shape.shape=box;wall.add_child(shape);wall.position=Vector3(-1.5,3,24);world.add_child(wall)
	await physics_frame;await physics_frame
	var predicted:Vector3=controller.nominal_position
	var space:PhysicsDirectSpaceState3D=ship.get_world_3d().direct_space_state
	var sphere:=SphereShape3D.new();sphere.radius=0.55
	var query:=PhysicsShapeQueryParameters3D.new();query.shape=sphere;query.transform=Transform3D(Basis.IDENTITY,before);query.motion=predicted-before;query.margin=0.025;query.collision_mask=3;query.exclude=[ship.get_rid()]
	var independent_sweep:PackedFloat32Array=space.cast_motion(query)
	controller.reset_follow();controller.step(1.0/60.0,options)
	var obs:Dictionary=controller.get_observation()
	var result:Dictionary={"source_foundation":"7d584370ed3580b4ab5fafafabbdf17489a0415f","scratch_camera_modified":true,"backend":PhysicsServer3D.get_class(),"scope":"prescribed3m presentation offset and real static Rapier obstruction; no ordinary-input browser claim","before":vec(before),"after":vec(controller.actual_position),"jump_m":before.distance_to(controller.actual_position),"independent_old_to_new_sphere_cast":Array(independent_sweep),"reported_blocked":obs.blocked,"reported_path_blocked":obs.path_blocked,"reported_clearance_failed":obs.clearance_failed,"discontinuity_resets":obs.discontinuity_resets}
	var stopped:Vector3=controller.actual_position
	wall.queue_free()
	await physics_frame;await physics_frame
	controller.step(1.0/60.0,options)
	result["obstruction_release_first_step_m"]=stopped.distance_to(controller.actual_position)
	result["obstruction_release_after"]=vec(controller.actual_position)
	result["obstruction_release_blocked"]=controller.blocked
	var file:=FileAccess.open("res://camera-reset-path-probe.json",FileAccess.WRITE);file.store_string(JSON.stringify(result));file.close();print("ASTROMECHA_RESET_PATH_PROBE "+JSON.stringify(result));world.queue_free();await process_frame;quit(0)
