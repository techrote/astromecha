extends SceneTree
const BODY = preload("res://gameplay/astromecha/flight/mecha_body.gd")
const FIELD = preload("res://gameplay/astromecha/world/asteroid_field.gd")
const RIG = preload("res://presentation/astromecha/player_rig.gd")
func _initialize() -> void: _run.call_deferred()
func key(code: int, down: bool) -> void:
	var e := InputEventKey.new()
	e.keycode=code;e.physical_keycode=code;e.pressed=down
	Input.parse_input_event(e);Input.flush_buffered_events()
func vec(v: Vector3) -> Array: return [v.x,v.y,v.z]
func obs(rig: Node, label: String) -> Dictionary:
	var c: Dictionary=rig.camera_controller.get_observation()
	return {"label":label,"engine_us":Time.get_ticks_usec(),"physics_frame":Engine.get_physics_frames(),"process_frame":Engine.get_process_frames(),"camera_state_process_frame":c.state_process_frame,"paused":paused,"menu":rig.menu_open,"body_position":vec(rig.ship.global_position),"camera_position":vec(c.actual_position),"nominal_position":vec(c.nominal_position),"spring_displacement":vec(c.spring_displacement),"tether_displacement":vec(c.tether_displacement),"path_blocked":c.path_blocked,"blocked":c.blocked,"discontinuity_resets":c.discontinuity_resets}
func _run() -> void:
	var world:=Node3D.new();root.add_child(world)
	var field=FIELD.new();world.add_child(field);field.generate(1701,"standard")
	var ship=BODY.new();ship.configure("industrial");ship.position=Vector3(0,0,45);world.add_child(ship)
	var rig=RIG.new();world.add_child(rig);rig.setup(ship,field)
	rig.settings=RIG.DEFAULTS.duplicate(true);rig.settings.camera_follow="elastic_3d";rig.settings.camera_omega=1.0
	for i in range(6): await physics_frame
	key(KEY_1,true);key(KEY_1,false)
	key(KEY_D,true)
	for i in range(360): await physics_frame
	var rows:Array[Dictionary]=[obs(rig,"before_pause_under_lateral_load")]
	key(KEY_D,false);key(KEY_ESCAPE,true);key(KEY_ESCAPE,false)
	for i in range(6): await process_frame
	rows.append(obs(rig,"paused"))
	key(KEY_ESCAPE,true);key(KEY_ESCAPE,false)
	for i in range(6):
		await process_frame
		rows.append(obs(rig,"resume_frame_%d"%i))
	var result:Dictionary={"source_foundation":"7d584370ed3580b4ab5fafafabbdf17489a0415f","scratch_camera_and_menu_resume_modified":true,"backend":PhysicsServer3D.get_class(),"scope":"native InputEvent D/Escape through actual rig and Rapier, no physical pose/velocity override after spawn; accessible elastic3D omega1 settings fixture","samples":rows}
	var file:=FileAccess.open("res://camera-pause-probe.json",FileAccess.WRITE);file.store_string(JSON.stringify(result));file.close()
	print("ASTROMECHA_PAUSE_PROBE "+JSON.stringify(result))
	world.queue_free();await process_frame;quit(0)
