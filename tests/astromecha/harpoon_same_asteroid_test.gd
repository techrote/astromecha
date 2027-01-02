extends SceneTree
const SCENE = preload("res://scenes/astromecha/asteroid_run.tscn")
func _initialize() -> void:
	run.call_deferred()
func tap(code: Key) -> void:
	for on: bool in [true,false]:
		var e := InputEventKey.new()
		e.keycode=code
		e.physical_keycode=code
		e.pressed=on
		Input.parse_input_event(e)
		Input.flush_buffered_events()
func run() -> void:
	var app = SCENE.instantiate()
	root.add_child(app)
	current_scene=app
	for i in range(30):
		await physics_frame
	var rock: RigidBody3D
	for body in app.field.bodies:
		if body.asteroid_id == "near_port":
			rock=body
			break
	if rock == null:
		quit(2)
		return
	# Only fixture difference: an initial natural spin before latching.
	rock.sleeping=false
	rock.angular_velocity=Vector3(0.0, 1.6, 0.0)
	var camera: Camera3D=app.rig.get_camera()
	app.rig._accumulate_mouse_motion((camera.unproject_position(rock.global_position)-app.rig._aim_screen())/float(app.rig.settings.mouse_sensitivity))
	await physics_frame
	tap(KEY_COMMA)
	for i in range(3):
		await physics_frame
	var first: Dictionary=app.harpoon.snapshot()
	print("WRAP_SAME_FIRST ",first)
	var max_bends:=0
	var max_query:=0
	var blocked:=0
	var force_seen:=0.0
	var unwrapped:=false
	for i in range(320):
		await physics_frame
		var row: Dictionary=app.harpoon.snapshot()
		max_query=maxi(max_query,row.wrap_queries)
		if row.direct_blocked:
			blocked+=1
		if row.bend_count>0 and row.path_clear and row.wrap_body_id == rock.get_instance_id() and row.target_id==first.target_id and row.cell_id==first.cell_id:
			max_bends=maxi(max_bends,row.bend_count)
			force_seen=maxf(force_seen,row.tension_n)
		if max_bends>0 and row.path_clear and row.bend_count==0 and row.target_id==first.target_id:
			unwrapped=true
			break
		if not row.attached:
			print("WRAP_SAME_DROP ",i," ",row)
			break
	print("WRAP_SAME_RESULT ",JSON.stringify({"max_bends":max_bends,"blocked_ticks":blocked,"peak_force_n":force_seen,"unwrapped":unwrapped,"query_max":max_query}))
	quit(0 if max_bends>0 and unwrapped else 1)
