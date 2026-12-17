extends SceneTree
## Visible in-game comparison drill. Seeds velocities once at scene setup.
## Every subsequent control action uses the normal panel and native physics.
const SCENE = preload("res://scenes/astromecha/asteroid_run.tscn")
const OBS = preload("res://gameplay/astromecha/flight/flight_observation.gd")
var _app: Node
var _beacon: RigidBody3D
var _label: Label
var _was_active := false
var _last_result := ""
var _shift := 1.5
var _cross_drift := 0.0
var _begin: Dictionary = {}
var _min_range := INF
var _peak_rel := 0.0
var _peak_main := 0.0

func _initialize() -> void:
	call_deferred("_open")

func _open() -> void:
	var seen := {}
	for arg in OS.get_cmdline_user_args():
		var pair := arg.split("=",true,1)
		if pair.size()!=2 or seen.has(pair[0]) or not pair[1].is_valid_float() or not is_finite(float(pair[1])):
			printerr("PILOT_DRILL invalid or repeated option")
			quit(2)
			return
		seen[pair[0]]=true
		var value := float(pair[1])
		if pair[0]=="--beacon-speed" and absf(value)>=0.5 and absf(value)<=3.0: _shift=value
		elif pair[0]=="--cross-drift" and absf(value)<=0.24: _cross_drift=value
		else:
			printerr("PILOT_DRILL expected signed beacon speed 0.5–3 or cross drift no greater than 0.24 m/s")
			quit(2)
			return
	_app=SCENE.instantiate()
	_app.selected_profile="balanced" # no articulated arms to alter the coast fixture
	root.add_child(_app)
	current_scene=_app
	root.title="ASTROMECHA Stand-off Practice" if OS.get_environment("ASTROMECHA_GATE_PRACTICE")=="1" else "ASTROMECHA Moving Reference Drill"
	if OS.get_environment("ASTROMECHA_QUEUE_PRACTICE")=="1": root.title="ASTROMECHA Flight Director Practice"
	var ship: RigidBody3D=_app.ship
	# Initial state only. Use a quiet sector outside the asteroid field.
	ship.global_position=Vector3(5000,0,0)
	ship.reset_physics_interpolation()
	ship.linear_velocity=Vector3.RIGHT*(_shift+_cross_drift)
	_app.rig.selected_target=null
	_app.rig._initial_target_pending=false
	_app.rig.camera_controller.reset_after_craft_teleport()
	_app.rig._update_camera(1.0/60.0)
	_beacon=RigidBody3D.new()
	_beacon.name="Cyan drift beacon"
	_beacon.mass=2000
	_beacon.can_sleep=false
	_beacon.gravity_scale=0.0
	_beacon.linear_damp_mode=RigidBody3D.DAMP_MODE_REPLACE
	_beacon.linear_damp=0.0
	var shape:=CollisionShape3D.new()
	var sphere:=SphereShape3D.new()
	sphere.radius=3.5
	shape.shape=sphere
	_beacon.add_child(shape)
	var mesh:=MeshInstance3D.new()
	var ball:=SphereMesh.new()
	ball.radius=3.5
	ball.height=7.0
	mesh.mesh=ball
	var material:=StandardMaterial3D.new()
	material.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
	material.albedo_color=Color("4de8f4")
	mesh.material_override=material
	_beacon.add_child(mesh)
	_app.add_child(_beacon)
	_beacon.global_position=ship.global_position+Vector3(10,0,-60)
	_beacon.linear_velocity=Vector3.RIGHT*_shift
	_beacon.reset_physics_interpolation()
	var canvas:=CanvasLayer.new()
	canvas.layer=5
	_app.add_child(canvas)
	_label=Label.new()
	_label.position=Vector2(24,145)
	_label.mouse_filter=Control.MOUSE_FILTER_IGNORE
	_label.add_theme_font_size_override("font_size",19)
	_label.add_theme_color_override("font_color",Color("acf7ff"))
	_label.add_theme_color_override("font_shadow_color",Color.BLACK)
	_label.add_theme_constant_override("shadow_offset_x",2)
	_label.add_theme_constant_override("shadow_offset_y",2)
	canvas.add_child(_label)
	process_frame.connect(_sample)
	_app.rig._set_menu(true)
	_sample()

func _sample() -> void:
	if not is_instance_valid(_beacon) or not is_instance_valid(_app.ship) or not is_instance_valid(_app.rig): return
	var ship: RigidBody3D=_app.ship
	var run: Dictionary=_app.rig.get_flight_routine()
	var m:=OBS.sample(ship.global_position,ship.linear_velocity,_beacon.global_position,_beacon.linear_velocity)
	m["beacon_speed_m_s"]=_beacon.linear_velocity.length()
	m["reason"]=run.reason
	m["action"]="match_beacon" if run.kind=="match" and run.matching_body else ("world_brake" if run.kind=="match" else run.kind)
	m["duration_s"]=run.elapsed_s
	m["shots"]=_app.rig.tool.shots_fired
	m["stand_off_m"]=run.stand_off_m
	if run.active and not _was_active:
		_begin=m.duplicate()
		_min_range=float(m.range_m)
		_peak_rel=float(m.relative_speed_m_s)
		_peak_main=0.0
		print("PILOT_DRILL start ",JSON.stringify(_begin))
	if run.active or _was_active:
		_min_range=minf(_min_range,float(m.range_m))
		_peak_rel=maxf(_peak_rel,float(m.relative_speed_m_s))
		_peak_main=maxf(_peak_main,float(_app.rig.last_command.get("main_throttle",0.0)))
	if _was_active and not run.active:
		m["min_range_m"]=_min_range
		m["peak_relative_speed_m_s"]=_peak_rel
		m["peak_main_demand"]=_peak_main
		_last_result="%s: %.2f world / %.2f relative" % [m.action,float(m.world_speed_m_s),float(m.relative_speed_m_s)]
		print("PILOT_DRILL outcome ",JSON.stringify({"begin":_begin,"end":m}))
	_was_active=run.active
	var current: String="World %.2f · Beacon %.2f · Relative %.2f m/s · Closing %+.2f m/s" % [
		float(m.world_speed_m_s),m.beacon_speed_m_s,float(m.relative_speed_m_s),float(m.closing_m_s)]
	_label.text="MOVING REFERENCE DRILL  |  Cyan beacon at %.1f m\n%s\n%s" % [
		float(m.range_m),current,_last_result if not _last_result.is_empty() else "Lock the cyan beacon. Try world brake, body match, or stand-off."]
