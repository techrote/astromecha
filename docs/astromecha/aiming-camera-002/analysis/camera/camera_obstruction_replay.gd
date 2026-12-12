extends SceneTree
const CAMERA=preload("res://presentation/astromecha/camera_controller.gd")
const VISUAL=preload("res://presentation/astromecha/mecha_visual.gd")
const FIELD=preload("res://gameplay/astromecha/world/asteroid_field.gd")
func _initialize()->void:_run.call_deferred()
func v(a:Array)->Vector3:return Vector3(a[0],a[1],a[2])
func q(a:Array)->Quaternion:return Quaternion(a[0],a[1],a[2],a[3]).normalized()
func vec(a:Vector3)->Array:return [a.x,a.y,a.z]
func _run()->void:
	root.size=Vector2i(1920,1080)
	var input:Array=JSON.parse_string(FileAccess.get_file_as_string("res://camera-obstruction-recorded-input.json"))
	var world:=Node3D.new();root.add_child(world)
	var field=FIELD.new();world.add_child(field);field.generate(1701,"standard")
	var ship:=RigidBody3D.new();ship.freeze=true;ship.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF;world.add_child(ship)
	var artwork=VISUAL.new();ship.add_child(artwork);artwork.build()
	var camera:=Camera3D.new();camera.fov=64.0;camera.near=0.18;camera.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF;world.add_child(camera);camera.current=true
	var c=CAMERA.new();c.initialize(camera,ship)
	var options:Dictionary={"camera_follow":"radial","camera_omega":3.5,"camera_damping":1.0,"camera_distance":45.0,"camera_max_displacement":3.0}
	var physics_count:int=0;var previous_us:int=input[0].us
	var samples:Array=[];var maximum:float=0;var invisible:int=0;var blocked_count:int=0;var overlap_count:int=0;var cropped_count:int=0;var min_near:float=INF;var max_separation:float=0;var min_fraction:float=1.0;var max_center_offset:float=0;var hull_occluded_count:int=0
	for row:Dictionary in input:
		var target_tick:int=int(round(float(row.time)*60.0))
		while physics_count<target_tick:
			await physics_frame;physics_count+=1
		if row.paused:continue
		ship.position=v(row.body);ship.quaternion=q(row.hull);ship.linear_velocity=v(row.velocity);ship.reset_physics_interpolation()
		options.camera_distance=row.rest;options.camera_follow=row.follow
		c.orientation=q(row.orbit);c.requested_orientation=c.orientation
		var dt:float=clampf(float(int(row.us)-previous_us)/1e6,0.0,0.25);previous_us=int(row.us)
		c.step(dt,options)
		var obs:Dictionary=c.get_observation()
		var ray:=PhysicsRayQueryParameters3D.create(c.actual_position,ship.global_position,3,[ship.get_rid()])
		var hit:Dictionary=ship.get_world_3d().direct_space_state.intersect_ray(ray)
		if not hit.is_empty():hull_occluded_count+=1
		var lag:float=c.tether_displacement.length();maximum=maxf(maximum,lag)
		if not c.projected_ship_visible:invisible+=1
		if c.blocked:blocked_count+=1
		if c.clearance_failed:overlap_count+=1
		if not c.model_bounds.within_viewport:cropped_count+=1
		min_near=minf(min_near,c.model_bounds.near_plane_clearance_m)
		min_fraction=minf(min_fraction,c.model_bounds.visible_envelope_fraction)
		max_separation=maxf(max_separation,c.separation)
		if c.projected_ship_visible:max_center_offset=maxf(max_center_offset,c.projected_ship_center.distance_to(Vector2(960,540))/1080.0)
		samples.append({"time":row.time,"dt":dt,"actual":vec(c.actual_position),"recorded":row.actual,"nominal":vec(c.nominal_position),"lag":lag,"blocked":c.blocked,"path_blocked":c.path_blocked,"visible":c.projected_ship_visible,"slides":obs.get("path_slide_count",0),"normal":vec(obs.get("path_contact_normal",Vector3.ZERO)),"recovery":obs.get("obstruction_recovering",false),"clearance_failed":c.clearance_failed,"cropped":not c.model_bounds.within_viewport,"near_clearance":c.model_bounds.near_plane_clearance_m,"envelope_fraction":c.model_bounds.visible_envelope_fraction,"separation":c.separation,"hull_center_ray_occluded":not hit.is_empty(),"occluding_body":str(hit.collider.name) if not hit.is_empty() else ""})
	var output:Dictionary={"backend":PhysicsServer3D.get_class(),"scope":"prescribed replay of recorded rendered hull/orbit poses and actual field physics; not ordinary-input gameplay; field start-clock phase uncertainty remains","maximum_lag_m":maximum,"unprojectable_samples":invisible,"blocked_samples":blocked_count,"clearance_failed_samples":overlap_count,"cropped_envelope_samples":cropped_count,"minimum_model_near_clearance_m":min_near,"maximum_separation_m":max_separation,"minimum_visible_envelope_fraction":min_fraction,"maximum_projectable_center_offset_height_fraction":max_center_offset,"hull_center_ray_occluded_samples":hull_occluded_count,"samples":samples}
	var f:=FileAccess.open("res://camera-obstruction-replay.json",FileAccess.WRITE);f.store_string(JSON.stringify(output));f.close()
	print("ASTROMECHA_CAMERA_OBSTRUCTION_REPLAY "+JSON.stringify({"maximum_lag_m":maximum,"unprojectable_samples":invisible,"blocked_samples":blocked_count,"clearance_failed_samples":overlap_count,"sample_count":samples.size(),"cropped_envelope_samples":cropped_count,"minimum_model_near_clearance_m":min_near,"maximum_separation_m":max_separation,"minimum_visible_envelope_fraction":min_fraction,"maximum_projectable_center_offset_height_fraction":max_center_offset,"hull_center_ray_occluded_samples":hull_occluded_count}))
	world.queue_free();await process_frame;quit(0)
