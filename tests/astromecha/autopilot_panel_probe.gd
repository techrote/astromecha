extends SceneTree
## Native scene and the actual panel buttons, with explicit script parity.
const SCENE = preload("res://scenes/astromecha/asteroid_run.tscn")
const ROUTINE = preload("res://gameplay/astromecha/flight/flight_routine.gd")
var checks := 0
var failures: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func _check(ok: bool, label: String) -> void:
	checks+=1
	if not ok:
		failures.append(label)
		printerr("AUTOPILOT_PROBE fail ",label)

func _ticks(n: int) -> void:
	for i in range(n): await physics_frame

func _until_done(rig: Node, n: int) -> void:
	for i in range(n):
		await physics_frame
		if not rig.get_flight_routine().active: break

func _click(panel: Node, name: String) -> void:
	var b = panel.find_child("Routine_"+name,true,false)
	b.pressed.emit()

func _neutral(rig: Node) -> bool:
	return rig.last_command.main_throttle==0.0 and rig.last_command.translation==Vector3.ZERO and rig.last_command.rotation==Vector3.ZERO

func _fixture_body(app: Node, pixel: Vector2) -> RigidBody3D:
	var b := RigidBody3D.new()
	var shape := CollisionShape3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius=2.8
	shape.shape=sphere
	b.add_child(shape)
	b.freeze=true
	var cam: Camera3D = app.rig.camera
	app.add_child(b)
	b.global_position=cam.project_ray_origin(pixel)+cam.project_ray_normal(pixel)*53.0
	return b

func _aim(rig: Node,pixel: Vector2) -> void:
	var e := InputEventMouseButton.new()
	e.button_index=MOUSE_BUTTON_LEFT
	e.pressed=true
	e.position=pixel
	rig._unhandled_input(e)

func _run() -> void:
	var app = SCENE.instantiate()
	root.add_child(app)
	for i in range(90): await process_frame
	var rig: Node=app.rig
	var ship: RigidBody3D=app.ship
	var panel: Control=rig.mouse_flight_panel.routines
	var shots: int=rig.tool.shots_fired
	_check(not rig.mouse_flight_panel.visible and not panel.visible and not rig.get_flight_routine().active,"defaults hidden and idle")
	_check(not rig.start_flight_routine("match",{}),"script start refused without opt-in")
	rig._set_menu(true)
	rig.hud.action_requested.emit("mouse_flight_panel",true)
	rig.mouse_flight_panel.buttons.routine_open.pressed.emit()
	await _ticks(3)
	_check(panel.visible and not rig._mouse_panel_armed and _neutral(rig),"open is safe and never starts")
	_check(panel.find_child("Routine_circle",true,false).disabled,"circle disabled without a reference")
	var middle := root.get_visible_rect().size*0.5
	var left := middle+Vector2(-60,0)
	var right := middle+Vector2(60,0)
	var a := _fixture_body(app,left)
	var b := _fixture_body(app,right)
	await _ticks(4)
	_aim(rig,left)
	await _ticks(3)
	_check(rig.tool.current_hit.get("collider")==a,"fixture starts with ray on A")
	_aim(rig,right)
	_click(panel,"routine_lock")
	_check(rig._routine_selected_reference()==null and rig.tool.current_hit.get("collider")==a,"lock waits for fresh aim, not stale A")
	await _ticks(3)
	_check(rig._routine_selected_reference()==b,"fresh rendered/muzzle ray agrees on B")
	_click(panel,"circle")
	_check(not rig.get_flight_routine().active and rig.get_flight_routine().reason=="start_outside_range","unsafe circle entry refused")
	a.queue_free()
	b.queue_free()
	await _ticks(3)
	_check(rig._routine_selected_reference()==null,"freed UI reference clears")
	_check(not rig.start_flight_routine("circle",{},ship),"ship cannot be its own target")
	_check(rig.start_flight_routine("circle",{"radius_m":85.0,"speed_m_s":4.0,"arc_deg":25.0},ship.global_position-ship.global_basis.z.normalized()*92.0),
		"scripted fixed-point arc uses opted-in panel authority")
	_check(not rig.start_flight_routine("match",{}),"second routine cannot replace active owner")
	await _until_done(rig,6200)
	var orbit: Dictionary=rig.get_flight_routine()
	var drift: float=ship.linear_velocity.length()
	_check(orbit.reason=="complete" and orbit.progress==1.0 and _neutral(rig) and drift>3.0,"arc completes then neutral, not a hidden brake")
	_click(panel,"match")
	_check(rig.get_flight_routine().active,"same panel button starts drift cancel")
	await _until_done(rig,3000)
	var stopped: float=ship.linear_velocity.length()
	_check(rig.get_flight_routine().reason=="complete" and stopped<=0.125 and _neutral(rig),"actual Rapier drift cancellation")
	var from: Vector3=ship.global_position
	var frame: Basis=ship.global_basis.orthonormalized()
	_click(panel,"step")
	await _until_done(rig,2000)
	var offset: Vector3=frame.transposed()*(ship.global_position-from)
	_check(rig.get_flight_routine().reason=="complete" and Vector2(offset.x-3.0,offset.y).length()<0.15 and absf(offset.z)<0.75,"actual Rapier side step from panel")
	_check(rig.tool.shots_fired==shots,"movement never fires")
	_check(rig.start_flight_routine("match",{},Vector3(0,0,-5)),"nonzero-reference script start")
	await _ticks(4)
	_click(panel,"routine_stop")
	_check(rig.get_flight_routine().reason=="cancelled" and _neutral(rig) and not rig._mouse_panel_armed,"stop sends immediate neutral and disarms")
	_check(rig.start_flight_routine("match",{},Vector3(0,0,-5)),"can explicitly restart after stop")
	var e := InputEventKey.new()
	e.pressed=true
	e.physical_keycode=KEY_F
	rig._input(e)
	_check(rig.get_flight_routine().reason=="manual_override" and _neutral(rig),"flight key overrides and neutralizes")
	_check(rig.start_flight_routine("match",{},Vector3(0,0,-5)),"start prior to pause")
	_click(panel,"console")
	_check(rig.menu_open and not rig.get_flight_routine().active and _neutral(rig),"console kills routine and neutralizes before pause")
	rig._set_menu(false)
	await _ticks(3)
	_check(not rig.get_flight_routine().active and _neutral(rig),"resume never restarts")
	_check(rig.start_flight_routine("match",{},Vector3(0,0,-5)),"start before focus loss")
	rig._handle_focus_loss()
	_check(not rig.get_flight_routine().active and _neutral(rig) and not rig._pending_fire,"focus loss cuts authority")
	var target:=RigidBody3D.new()
	app.add_child(target)
	target.global_position=ship.global_position+Vector3(0,0,95)
	_check(rig.start_flight_routine("circle",{},target),"rigid-body reference admitted")
	target.queue_free()
	await _ticks(2)
	_check(rig.get_flight_routine().reason=="reference_lost" and _neutral(rig),"lost reference safe exit")
	var controller=ROUTINE.new()
	_check(controller.start("match",{},ship),"controller admitted actual current body")
	_check(controller.tick(1.0/60.0,null)==controller.neutral() and controller.reason=="body_replaced","stale body never receives movement")
	_check(rig.start_flight_routine("match",{"timeout_s":1.0},Vector3(0,0,-5)),"bounded timeout arm")
	await _until_done(rig,90)
	_check(rig.get_flight_routine().reason=="timeout" and _neutral(rig),"timeout issues neutral")
	_click(panel,"routine_close")
	_check(not panel.visible and not rig._mouse_panel_armed,"back to mouse controls stays safe")
	print("AUTOPILOT_PROBE ",JSON.stringify({"backend":PhysicsServer3D.get_class(),"checks":checks,"failures":failures,
		"arc_s":orbit.elapsed_s,"arc_exit_m_s":drift,"after_cancel_m_s":stopped,"side_offset_m":str(offset),"shots":rig.tool.shots_fired-shots}))
	quit(0 if failures.is_empty() else 1)
