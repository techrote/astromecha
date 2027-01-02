extends SceneTree
## Thin application runner for the shared circle-strafe. Explicit --mine only.
const SCENE = preload("res://scenes/astromecha/asteroid_run.tscn")
const STRAFE = preload("res://gameplay/astromecha/flight/circle_strafe.gd")
var options: Dictionary = {}
var fixed_point: Variant = null
var mine := false
var self_test := false

func _initialize() -> void:
	call_deferred("_run")

func _args() -> bool:
	var names := {"radius":"radius_m","speed":"speed_m_s","arc":"arc_deg","timeout":"timeout_s","max-throttle":"max_throttle","corridor":"corridor_m","direction":"direction"}
	var seen := {}
	for arg in OS.get_cmdline_user_args():
		var pair := arg.split("=",false,1)
		if pair.is_empty() or not pair[0].begins_with("--"):
			return false
		var key := pair[0].trim_prefix("--")
		if seen.has(key):
			return false
		seen[key] = true
		if pair.size()==1:
			if arg == "--mine": mine = true
			elif arg == "--self-test": self_test = true
			else: return false
		elif key in ["normal","point"]:
			var csv := pair[1].split(",")
			if csv.size()!=3 or not csv[0].is_valid_float() or not csv[1].is_valid_float() or not csv[2].is_valid_float():
				return false
			var v := Vector3(float(csv[0]),float(csv[1]),float(csv[2]))
			if not v.is_finite(): return false
			if key=="point": fixed_point=v
			else: options.normal=v
		elif names.has(key) and pair[1].is_valid_float():
			options[names[key]]=float(pair[1])
		else:
			return false
	return not (mine and fixed_point != null) and (not self_test or seen.size()==1)

func _checks(profile: Dictionary) -> bool:
	var p = STRAFE.new()
	var checks := []
	checks.append(p.start({},profile))
	var steering: Dictionary = p.step(1.0/60.0,Vector3.BACK*91.0,Vector3.RIGHT*6.0,Basis.IDENTITY)
	checks.append(p.tracking and float(steering.main_throttle)>0 and steering.translation.z==0 and steering.constrained_propulsion)
	p.stop()
	checks.append(not p.active and p.reason=="cancelled" and p.step(1.0/60.0,Vector3.BACK*91.0,Vector3.ZERO,Basis.IDENTITY)==p.neutral())
	checks.append(not p.start({"normal":Vector3.ZERO},profile))
	checks.append(not p.start({"radius_m":NAN},profile))
	checks.append(not p.start({"foo":1},profile))
	checks.append(not p.start({"speed_m_s":20.0,"radius_m":30.0},profile))
	checks.append(p.start({"direction":-1,"arc_deg":1.0},profile))
	p.step(1.0/60.0,Vector3.BACK*91.0,Vector3.LEFT*6.0,Basis.IDENTITY)
	var end_command: Dictionary = {}
	for i in range(1,18):
		var angle := -float(i)*6.0/(91.0*60.0)
		var next := Vector3.BACK.rotated(Vector3.UP,angle)*91.0
		end_command=p.step(1.0/60.0,next,Vector3.LEFT.rotated(Vector3.UP,angle)*6.0,Basis.IDENTITY)
	checks.append(end_command==p.neutral() and p.reason=="complete" and p.angle_rad>0.0)
	checks.append(not p.start({"radius_m":100.0,"speed_m_s":9.6},profile))
	checks.append(p.start({"arc_deg":90.0},profile))
	p.step(1.0/60.0,Vector3.BACK*91.0,Vector3.RIGHT*6.0,Basis.IDENTITY)
	checks.append(p.step(1.0/60.0,Vector3.RIGHT*91.0,Vector3.FORWARD*6.0,Basis.IDENTITY)==p.neutral() and p.reason=="reference_discontinuity" and p.angle_rad==0.0)
	checks.append(p.start({"timeout_s":1.0},profile))
	for i in range(61):
		p.step(1.0/60.0,Vector3.BACK*91.0,Vector3.ZERO,Basis.IDENTITY)
	checks.append(not p.active and p.reason=="timeout")
	checks.append(p.start({},profile))
	checks.append(p.step(1.0/60.0,Vector3.ZERO,Vector3.ZERO,Basis.IDENTITY)==p.neutral() and p.reason=="outside_corridor")
	checks.append(p.start({},profile))
	checks.append(p.step(NAN,Vector3.BACK*91.0,Vector3.ZERO,Basis.IDENTITY)==p.neutral() and p.reason=="invalid_sample")
	checks.append(p.start({},profile))
	p.step(1.0/60.0,Vector3.BACK*91.0,Vector3.RIGHT*6.0,Basis.IDENTITY)
	checks.append(p.step(1.0/60.0,Vector3.BACK*102.0,Vector3.RIGHT*6.0,Basis.IDENTITY)==p.neutral() and p.reason=="outside_corridor")
	var passed: int = checks.count(true)
	print("STRAFE self_check ",JSON.stringify({"passed":passed,"total":checks.size(),"failed_indices":range(checks.size()).filter(func(i): return not checks[i])}))
	return passed==checks.size()

func _run() -> void:
	if not _args():
		printerr("STRAFE invalid_arguments: --radius --speed --arc --normal=x,y,z --direction=1|-1 --point=x,y,z --timeout --max-throttle --corridor, or --mine (landmark only), or --self-test")
		quit(2)
		return
	if self_test:
		var profiles = load("res://gameplay/astromecha/flight/handling_profiles.gd")
		quit(0 if _checks(profiles.make("industrial")) else 1)
		return
	var app = SCENE.instantiate()
	root.add_child(app)
	current_scene = app
	app.rig.set_automation_enabled(true)
	for i in range(12):
		await physics_frame
	var ship = app.ship
	var generation: int = ship.generation
	var seq := 100000
	var quarry = app.field.get_landmarks()[0].body
	var pilot = STRAFE.new()
	if not pilot.start(options,ship.propulsion.profile):
		printerr("STRAFE bad_configuration")
		quit(2)
		return
	ship.propulsion.set_mode("acro")
	var ticks := 0
	var start_tick := -1
	var hits_at_start := 0
	var mass_at_start := 0.0
	var lo := INF
	var hi := 0.0
	var rejected := 0
	while pilot.active:
		if not is_instance_valid(ship) or app.ship!=ship:
			pilot.stop("body_replaced")
			break
		var centre := Vector3.ZERO
		var centre_velocity := Vector3.ZERO
		if fixed_point != null:
			centre = fixed_point
		elif is_instance_valid(quarry):
			centre = quarry.global_position
			centre_velocity = quarry.linear_velocity
		else:
			pilot.stop("target_lost")
		if ship.generation != generation:
			pilot.stop("body_replaced")
		var offset: Vector3 = ship.global_position-centre
		var cmd: Dictionary = pilot.step(1.0/60.0,offset,ship.linear_velocity-centre_velocity,ship.global_basis.orthonormalized())
		if ship.generation == generation:
			seq += 1
			cmd["sequence"] = seq
			cmd["generation"] = generation
			if not ship.submit_command(cmd).get("accepted",false):
				rejected += 1
				pilot.stop("command_rejected")
				var safe: Dictionary = pilot.neutral()
				safe["sequence"] = seq+1
				safe["generation"] = generation
				ship.submit_command(safe)
		if pilot.tracking:
			if start_tick<0:
				start_tick=ticks
				hits_at_start=int(app.rig.tool.total_detached_count)
				mass_at_start=float(app.rig.tool.total_detached_mass_kg)
			lo=minf(lo,offset.length())
			hi=maxf(hi,offset.length())
			if mine and pilot.active and (ticks-start_tick)%420==10:
				app.rig.request_fire_at(centre)
		ticks+=1
		await physics_frame
	var chunks: int = app.rig.tool.total_detached_count-hits_at_start if start_tick>=0 else 0
	var mined_kg: float = app.rig.tool.total_detached_mass_kg-mass_at_start if start_tick>=0 else 0.0
	print("STRAFE result ",JSON.stringify({"reason":pilot.reason,"angle_deg":rad_to_deg(pilot.angle_rad),
		"seconds_tracking":float(ticks-1-start_tick)/60.0 if pilot.tracking else 0.0,
		"min_radius_m":lo if pilot.tracking else null,"max_radius_m":hi if pilot.tracking else null,
		"backend":PhysicsServer3D.get_class(),"chunks":chunks,"detached_kg":mined_kg,"rejected_commands":rejected}))
	quit(0 if pilot.reason=="complete" and rejected==0 and (not mine or mined_kg>0.0) else 1)
