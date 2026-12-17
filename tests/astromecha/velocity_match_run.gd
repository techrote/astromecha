extends SceneTree
## Native drift / rendezvous velocity practice. No firing, teleporting or save edits.
const SCENE = preload("res://scenes/astromecha/asteroid_run.tscn")
const MATCH = preload("res://gameplay/astromecha/flight/velocity_match.gd")
const SIDE = preload("res://gameplay/astromecha/flight/planar_step.gd")
const STRAFE = preload("res://gameplay/astromecha/flight/circle_strafe.gd")
const PROFILES = preload("res://gameplay/astromecha/flight/handling_profiles.gd")
const DT := 1.0/60.0
var _seq := 100000
var _generation := 0

func _initialize() -> void:
	call_deferred("_run")

func _submit(ship: Node, command: Dictionary) -> bool:
	_seq+=1
	command.sequence=_seq
	command.generation=_generation
	return ship.submit_command(command).get("accepted",false)

func _checks() -> bool:
	var p = MATCH.new()
	var profile: Dictionary = PROFILES.make("industrial")
	var checks := []
	checks.append(p.start({},profile))
	var c: Dictionary = p.step(DT,Vector3.FORWARD*3,Basis.IDENTITY)
	checks.append(c.main_throttle==0.0 and c.translation.z==0.0 and absf(c.rotation.y)>0.9)
	c=p.step(DT,Vector3.BACK*3,Basis.IDENTITY)
	checks.append(is_equal_approx(c.main_throttle,0.35) and c.translation==Vector3.ZERO)
	checks.append(not p.start({"max_throttle":0,"max_rcs":0},profile))
	checks.append(not p.start({"timeout_s":NAN},profile))
	checks.append(not p.start({"unknown":1},profile))
	checks.append(not p.start({},{}))
	checks.append(p.start({"max_throttle":0.0},profile))
	c=p.step(DT,Vector3.RIGHT,Basis.IDENTITY)
	checks.append(c.main_throttle==0.0 and c.rotation==Vector3.ZERO and c.translation.x<0 and c.translation.z==0)
	p.stop()
	checks.append(p.step(DT,Vector3.RIGHT,Basis.IDENTITY)==p.neutral() and p.reason=="cancelled")
	checks.append(p.start({},profile))
	checks.append(p.step(DT,Vector3.ZERO,Basis.from_scale(Vector3(2,1,0.5)))==p.neutral() and p.reason=="invalid_sample")
	checks.append(p.start({},profile))
	checks.append(p.step(NAN,Vector3.ZERO,Basis.IDENTITY)==p.neutral() and p.reason=="invalid_sample")
	checks.append(p.start({"timeout_s":1.0},profile))
	for i in range(62): p.step(DT,Vector3.FORWARD*3,Basis.IDENTITY)
	checks.append(p.reason=="timeout")
	checks.append(p.start({},profile))
	for i in range(20): p.step(DT,Vector3.ZERO,Basis.IDENTITY)
	p.step(DT,Vector3.BACK,Basis.IDENTITY)
	for i in range(20): p.step(DT,Vector3.ZERO,Basis.IDENTITY)
	checks.append(p.active)
	for i in range(12): p.step(DT,Vector3.ZERO,Basis.IDENTITY)
	checks.append(p.reason=="complete")
	var side = SIDE.new()
	checks.append(not side.start(Vector2.ZERO,Basis.IDENTITY,profile))
	checks.append(side.start(Vector2(2,1),Basis.IDENTITY,profile))
	c=side.step(DT,Vector3.ZERO,Vector3.ZERO,Basis.IDENTITY)
	checks.append(c.main_throttle==0.0 and c.rotation==Vector3.ZERO and c.translation.z==0.0 and c.translation.x>0.0 and c.translation.y>0.0)
	checks.append(side.step(DT,Vector3.BACK,Vector3.ZERO,Basis.IDENTITY)==side.neutral() and side.reason=="left_plane")
	checks.append(side.start(Vector2(2,1),Basis.IDENTITY,profile))
	for i in range(26): side.step(DT,Vector3(2,1,0),Vector3.ZERO,Basis.IDENTITY)
	checks.append(side.reason=="complete")
	print("MATCH self_check ",JSON.stringify({"passed":checks.count(true),"total":checks.size(),"failed_indices":range(checks.size()).filter(func(i): return not checks[i])}))
	return not checks.has(false)

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size()==1 and args[0]=="--self-test":
		quit(0 if _checks() else 1)
		return
	var mode := "retro"
	var ref_velocity := Vector3.ZERO
	var options := {}
	var budget := 60.0
	var side_offset: Variant = null
	var seen := {}
	var valid := true
	for arg in args:
		var pair := arg.split("=",true,1)
		if pair.size()!=2 or seen.has(pair[0]):
			valid=false
			break
		var k := pair[0]
		var v := pair[1]
		seen[k]=true
		if k=="--seed" and v in ["retro","lateral","none","arc"]: mode=v
		elif k=="--offset":
			var xy := v.split(",")
			if xy.size()!=2 or not xy[0].is_valid_float() or not xy[1].is_valid_float():
				valid=false
				break
			side_offset=Vector2(float(xy[0]),float(xy[1]))
		elif k=="--reference":
			var parts := v.split(",")
			if parts.size()!=3 or not parts[0].is_valid_float() or not parts[1].is_valid_float() or not parts[2].is_valid_float():
				valid=false
				break
			ref_velocity=Vector3(float(parts[0]),float(parts[1]),float(parts[2]))
			if not ref_velocity.is_finite() or ref_velocity.length()>10.0: valid=false
		elif k in ["--timeout","--throttle","--rcs","--travel-limit"] and v.is_valid_float() and is_finite(float(v)):
			if k=="--travel-limit":
				budget=float(v)
				if budget<0.5 or budget>150.0: valid=false
			else: options[{"--timeout":"timeout_s","--throttle":"max_throttle","--rcs":"max_rcs"}[k]]=float(v)
		else: valid=false
	if side_offset!=null and (seen.has("--seed") or seen.has("--reference") or seen.has("--rcs") or seen.has("--throttle")): valid=false
	if not valid:
		printerr("MATCH invalid_arguments")
		quit(2)
		return
	var app = SCENE.instantiate()
	root.add_child(app)
	current_scene=app
	app.rig.set_automation_enabled(true)
	for i in range(12): await physics_frame
	var ship = app.ship
	_generation=ship.generation
	var p = MATCH.new()
	if not p.start(options,ship.propulsion.profile):
		printerr("MATCH bad_configuration")
		quit(2)
		return
	ship.propulsion.set_mode("acro")
	if side_offset!=null:
		await _planar(app,ship,side_offset,budget,options.get("timeout_s",30.0))
		return
	# Demonstrate sequential ownership: circle runner submits its neutral exit
	# before the matcher can own the next tick.
	var arc_deg := 0.0
	if mode=="arc":
		var strafe = STRAFE.new()
		var centre := Vector3(0,0,180)
		if not strafe.start({"radius_m":85.0,"speed_m_s":4.0,"arc_deg":45.0},ship.propulsion.profile):
			quit(2)
			return
		while strafe.active:
			if not is_instance_valid(ship) or app.ship!=ship or ship.generation!=_generation:
				quit(1)
				return
			var steer: Dictionary = strafe.step(DT,ship.global_position-centre,ship.linear_velocity,ship.global_basis.orthonormalized())
			if not _submit(ship,steer):
				_submit(ship,p.neutral())
				quit(1)
				return
			await physics_frame
		arc_deg=rad_to_deg(strafe.angle_rad)
		if strafe.reason!="complete":
			printerr("MATCH arc_seed_failed ",strafe.reason)
			quit(1)
			return
	if not is_instance_valid(ship) or app.ship!=ship or ship.generation!=_generation:
		quit(1)
		return
	# Give each remaining run real momentum through the normal input path.
	for i in range(90 if mode in ["retro","lateral"] else 0):
		if not is_instance_valid(ship) or app.ship!=ship or ship.generation!=_generation:
			printerr("MATCH body_replaced_during_seed")
			quit(1)
			return
		var seed: Dictionary = p.neutral()
		if mode=="retro": seed.main_throttle=0.9
		else: seed.translation=Vector3.RIGHT
		if not _submit(ship,seed):
			_submit(ship,p.neutral())
			printerr("MATCH seed_rejected")
			quit(1)
			return
		await physics_frame
	if not is_instance_valid(ship) or app.ship!=ship or ship.generation!=_generation:
		quit(1)
		return
	var origin: Vector3 = ship.global_position
	var initial_error: float = (ship.linear_velocity-ref_velocity).length()
	var seconds := 0.0
	var displacement := 0.0
	var max_displacement := 0.0
	var first_burn_s := -1.0
	var burned_ticks := 0
	var rejected := 0
	var final_error := initial_error
	while p.active:
		if not is_instance_valid(ship) or app.ship!=ship or ship.generation!=_generation:
			p.stop("body_replaced")
			break
		var error: Vector3 = ship.linear_velocity-ref_velocity
		final_error=error.length()
		displacement=(ship.global_position-origin).length()
		max_displacement=maxf(max_displacement,displacement)
		if displacement>=budget: p.stop("travel_limit")
		var cmd: Dictionary = p.step(DT,error,ship.global_basis.orthonormalized())
		if cmd.main_throttle>0.0:
			if first_burn_s<0.0: first_burn_s=seconds
			burned_ticks+=1
		if not _submit(ship,cmd):
			rejected+=1
			p.stop("command_rejected")
			_submit(ship,p.neutral())
		seconds+=DT
		await physics_frame
	print("MATCH result ",JSON.stringify({"reason":p.reason,"seed":mode,"reference":str(ref_velocity),
		"seconds":seconds,"initial_error_m_s":initial_error,"final_error_m_s":final_error,
		"max_displacement_m":max_displacement,"first_main_s":first_burn_s,"main_ticks":burned_ticks,
		"seed_arc_deg":arc_deg,"rejected_commands":rejected,"chunks":app.rig.tool.total_detached_count}))
	quit(0 if p.reason=="complete" and rejected==0 else 1)

func _planar(app: Node, ship: Node, offset: Vector2, budget: float, timeout: float) -> void:
	var side = SIDE.new()
	var start: Vector3 = ship.global_position
	var frame: Basis = ship.global_basis.orthonormalized()
	if not side.start(offset,frame,ship.propulsion.profile,1.0,timeout):
		printerr("PLANAR bad_configuration")
		quit(2)
		return
	var seconds := 0.0
	var displacement := Vector3.ZERO
	var error := INF
	var rejected := 0
	var max_speed := 0.0
	while side.active:
		if not is_instance_valid(ship) or app.ship!=ship or ship.generation!=_generation:
			side.stop("body_replaced")
			break
		displacement=ship.global_position-start
		var velocity: Vector3 = ship.linear_velocity
		max_speed=maxf(max_speed,velocity.length())
		error=(frame*Vector3(offset.x,offset.y,0)-displacement).length()
		if displacement.length()>=budget: side.stop("travel_limit")
		var cmd: Dictionary = side.step(DT,displacement,velocity,ship.global_basis.orthonormalized())
		if not _submit(ship,cmd):
			rejected+=1
			side.stop("command_rejected")
			_submit(ship,side.neutral())
		seconds+=DT
		await physics_frame
	print("PLANAR result ",JSON.stringify({"reason":side.reason,"seconds":seconds,"offset_m":str(offset),
		"local_displacement_m":str(frame.transposed()*displacement),"final_error_m":error,
		"peak_speed_m_s":max_speed,"rejected_commands":rejected,"chunks":app.rig.tool.total_detached_count}))
	quit(0 if side.reason=="complete" and rejected==0 else 1)
