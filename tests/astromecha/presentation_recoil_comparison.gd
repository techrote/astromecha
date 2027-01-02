extends SceneTree
## Physical tuning comparison at the actual neutral muzzle hardpoint. The old
## 4000 N s trial is retained as adverse control, not quietly relabelled a pass.
## Each trial creates a fresh body; continuous motion is exclusively impulses
## plus the same finite propulsion model used in the ordinary application.

const BODY = preload("res://gameplay/astromecha/flight/mecha_body.gd")
const VISUAL = preload("res://presentation/astromecha/mecha_visual.gd")
const TOOL = preload("res://presentation/astromecha/blast_tool.gd")
var cases: Array[Dictionary] = []

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	cases.append(await _case("historical_trial_4000Ns_assisted", 4000.0, false))
	cases.append(await _case("selected_1200Ns_assisted", float(TOOL.MODES.impact.impulse_ns), false))
	cases.append(await _case("selected_1200Ns_B_braced", float(TOOL.MODES.impact.impulse_ns), true))
	var checks: Array[Dictionary] = [
		{"check": "Rapier3D is the actual solver", "pass": PhysicsServer3D.get_class() == "RapierPhysicsServer3D"},
		{"check": "historical recoil trial exceeds routine corrective budget", "pass": float(cases[0].peak_angular_speed_rad_s) > float(cases[1].peak_angular_speed_rad_s) * 3.0},
		{"check": "selected repeated firing remains bounded", "pass": float(cases[1].peak_angular_speed_rad_s) < 0.16},
		{"check": "B bracing materially reduces peak recoil speed", "pass": float(cases[2].peak_angular_speed_rad_s) < float(cases[1].peak_angular_speed_rad_s) * 0.75},
		{"check": "B bracing materially reduces accumulated attitude drift", "pass": float(cases[2].final_orientation_degrees) < float(cases[1].final_orientation_degrees) * 0.5},
		{"check": "selected recoil is physically nonzero", "pass": float(cases[1].peak_angular_speed_rad_s) > 0.02},
	]
	var failures: int = 0
	for check in checks:
		if not bool(check.pass):
			failures += 1
	print("ASTROMECHA_RECOIL_RESULT " + JSON.stringify({"backend": PhysicsServer3D.get_class(), "engine": Engine.get_version_info(),
		"cases": cases, "checks": checks.size(), "assertions": checks, "failures": failures,
		"boundary": "Scripted physical hardpoint recoil comparison; not human subjective feel acceptance."}))
	quit(0 if failures == 0 else 1)

func _case(label: String, impulse_ns: float, braced: bool) -> Dictionary:
	var world := Node3D.new()
	root.add_child(world)
	var ship = BODY.new()
	ship.configure("industrial")
	world.add_child(ship)
	var visual = VISUAL.new()
	ship.add_child(visual)
	visual.build()
	for tick in range(3):
		await physics_frame
	ship.submit_command({"sequence": 0, "main_throttle": 0.0, "brake": braced, "rotation": Vector3.ZERO})
	var peak: float = 0.0
	var peak_speed: float = 0.0
	var cadence_ticks: int = roundi(float(TOOL.MODES.impact.cadence_s) * Engine.physics_ticks_per_second)
	var shot_count: int = 0
	var sampled: Array[Dictionary] = []
	for tick in range(cadence_ticks * 8 + 300):
		if shot_count < 8 and tick % cadence_ticks == 0:
			var muzzle: Node3D = visual.get_hardpoint("tool_muzzle")
			ship.apply_impulse(ship.global_basis * Vector3.BACK * impulse_ns, muzzle.global_position - ship.global_position)
			shot_count += 1
		await physics_frame
		peak = maxf(peak, ship.angular_velocity.length())
		peak_speed = maxf(peak_speed, ship.linear_velocity.length())
		if tick % 60 == 0:
			sampled.append({"time_s": float(tick) / 60.0, "angular_speed_rad_s": ship.angular_velocity.length(), "speed_m_s": ship.linear_velocity.length()})
	var result: Dictionary = {"case": label, "impulse_ns": impulse_ns, "braced": braced, "shots": shot_count,
		"cadence_s": TOOL.MODES.impact.cadence_s, "peak_angular_speed_rad_s": peak,
		"peak_speed_m_s": peak_speed, "final_angular_speed_rad_s": ship.angular_velocity.length(),
		"final_orientation_degrees": rad_to_deg(Quaternion.IDENTITY.angle_to(ship.quaternion)), "samples": sampled}
	world.queue_free()
	await process_frame
	return result
