extends SceneTree
## Native scripted practice, not a gameplay assist or mouse-input test.
## Run with Godot 4.7.2 + Rapier3D: --headless --fixed-fps 60 --script res://tests/astromecha/orbit_practice.gd
## Starts from the ordinary scene spawn. Never writes transforms or velocities.
const SCENE = preload("res://scenes/astromecha/asteroid_run.tscn")
const RADIUS := 91.0
const SPEED := 6.0
func _initialize() -> void:
	call_deferred("_run")
func _run() -> void:
	var app = SCENE.instantiate()
	root.add_child(app)
	current_scene = app
	app.rig.set_automation_enabled(true)
	var seq := 100000
	for i in range(12):
		await physics_frame
	var ship = app.ship
	ship.propulsion.set_mode("acro")
	var quarry = app.field.get_landmarks()[0].body
	var prev := Vector3.ZERO
	var arc := 0.0
	var lo := INF
	var hi := 0.0
	var cycle := false
	var hits_at_start := 0
	var start_mass := 0.0
	var start_tick := 0
	var rejected := 0
	var tangential_min := INF
	var max_radial := 0.0
	for tick in range(15500):
		# Track the moving quarry in relative coordinates. The XZ projection defines
		# the signed lap angle; the reported radius still uses the full 3D distance.
		var displacement: Vector3 = ship.global_position - quarry.global_position
		var rel: Vector3 = ship.linear_velocity - quarry.linear_velocity
		var horizontal := Vector3(displacement.x, 0.0, displacement.z)
		var n := horizontal.normalized()
		var tangent := Vector3.UP.cross(n)
		var rad := horizontal.length()
		var rv := rel.dot(n)
		var tv := rel.dot(tangent)
		var aim := (-displacement).normalized()
		# Centripetal feed-forward plus feedback on radial error and closing speed.
		# Main thrust is strictly forward; no axial RCS or reverse demand is sent.
		var inward := clampf(tv*tv/maxf(rad, 1.0) + 0.034*(rad-RADIUS) + 0.43*rv, 0.0, 0.9)
		var lateral := clampf((SPEED-tv)*0.4, -0.31, 0.31)
		var vertical := clampf(-0.035*displacement.y-0.5*rel.y, -0.25, 0.25)
		# Fly nose-in. Tangential and height corrections use the real side jets;
		# the engine and hull alignment are bounded by normal propulsion authority.
		var acc := -n*inward + tangent*lateral + Vector3.UP*vertical
		var hull: Basis = ship.global_basis.orthonormalized()
		var forward := -hull.z
		var local := hull.transposed()*acc
		var tr := Vector3(clampf(local.x/0.40,-1,1), clampf(local.y/0.30,-1,1), 0.0)
		var axis := forward.cross(aim)
		var turn := hull.transposed()*(axis*2.3 + Vector3.UP*clampf(tv/maxf(rad,1.0)/0.43,-0.4,0.4))
		var throttle := clampf(-local.z/4.0, 0.0, 0.26) if forward.dot(aim)>0.88 else 0.0
		seq += 1
		var receipt: Dictionary = ship.submit_command({"sequence":seq,"generation":ship.generation,"translation":tr,"rotation":turn.clamp(-Vector3.ONE,Vector3.ONE),"main_throttle":throttle,"translation_assist":false,"rotation_assist":true,"responsive_rotation":true,"constrained_propulsion":true})
		if not receipt.get("accepted",false):
			rejected += 1
		# Exclude the approach from lap metrics. Arm the measurement only once
		# range, radial drift and tangential speed are inside the entry envelope.
		if not cycle and rad < 97.0 and absf(rv)<1.2 and tv > 4.8:
			cycle = true
			start_tick = tick
			hits_at_start = int(app.rig.tool.total_detached_count)
			start_mass = float(app.rig.tool.total_detached_mass_kg)
			prev = n
		if cycle:
			arc += atan2(Vector3.UP.dot(prev.cross(n)),prev.dot(n))
			prev = n
			lo = minf(lo,displacement.length())
			hi = maxf(hi,displacement.length())
			tangential_min = minf(tangential_min,tv)
			max_radial = maxf(max_radial,absf(rv))
			# Aim through the existing mounted-tool test interface; range, cooldown,
			# recoil, contact and fracture are still resolved by the game.
			if (tick-start_tick)%420 == 10:
				app.rig.request_fire_at(quarry.global_position)
			if (tick-start_tick)%600 == 0:
				print("ORBIT sample ", JSON.stringify({"tick":tick,"angle_deg":rad_to_deg(arc),"radius_m":displacement.length(),"radial_m_s":rv,"tangential_m_s":tv,"chunks":int(app.rig.tool.total_detached_count)-hits_at_start}))
			if arc >= TAU:
				print("ORBIT final ", JSON.stringify({"seconds":float(tick-start_tick)/60.0,"angle_deg":rad_to_deg(arc),"min_radius_m":lo,"max_radius_m":hi,"min_tangential_m_s":tangential_min,"max_abs_radial_m_s":max_radial,"chunks":int(app.rig.tool.total_detached_count)-hits_at_start,"detached_mass_kg":float(app.rig.tool.total_detached_mass_kg)-start_mass,"backend":PhysicsServer3D.get_class(),"rejected_commands":rejected}))
				quit(0 if hi<=100 and rejected==0 and app.rig.tool.total_detached_count>hits_at_start else 1)
				return
		elif tick%600 == 0:
			print("ORBIT approach ",JSON.stringify({"tick":tick,"target":quarry.name,"radius_m":rad,"radial_m_s":rv,"tangential_m_s":tv,"heading_dot":forward.dot(aim)}))
		await physics_frame
	print("ORBIT incomplete ",JSON.stringify({"cycle":cycle,"angle_deg":rad_to_deg(arc),"rejected_commands":rejected}))
	quit(2)
