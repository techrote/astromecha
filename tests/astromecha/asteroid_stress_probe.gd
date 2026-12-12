extends Node
## Native world-load stress. Shots use actual space queries and the production
## strike path, from scripted external tool positions. This is not pilot gameplay
## or owner GPU evidence; asteroid_mounted_test covers the ordinary mounted tool.

const FIELD = preload("res://gameplay/astromecha/world/asteroid_field.gd")

var checks: int = 0
var failures: Array[String] = []
var physics_monitor_ms: Array[float] = []
var event_ms: Array[float] = []
var steady_monitor_ms: Array[float] = []
var capacity_refusals: int = 0
var fired: int = 0
var max_fragment_speed_m_s: float = 0.0
var max_collision_pairs: int = 0

var _running: bool = false

func check(condition: bool, label: String) -> void:
	checks += 1
	if not condition:
		failures.append(label)
		push_error("ASTEROID_STRESS: " + label)

func distribution(values: Array[float]) -> Dictionary:
	if values.is_empty():
		return {}
	var sorted: Array[float] = values.duplicate()
	sorted.sort()
	return {"samples": sorted.size(), "p50_ms": sorted[int((sorted.size() - 1) * 0.50)],
		"p95_ms": sorted[int((sorted.size() - 1) * 0.95)], "p99_ms": sorted[int((sorted.size() - 1) * 0.99)],
		"max_ms": sorted[-1]}

func shoot(field, index: int) -> void:
	var body = field.bodies[index % field._initial_asteroid_count]
	var azimuth: float = float(index) * 1.756
	var elevation: float = sin(float(index) * 0.71) * 0.6
	var direction := Vector3(cos(azimuth), elevation, sin(azimuth)).normalized()
	var center: Vector3 = body.center_world()
	var from: Vector3 = center + direction * (float(body.maximum_radius_m) * 1.5 + 8.0)
	var query := PhysicsRayQueryParameters3D.create(from, center, 2)
	var hit: Dictionary = field.get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		return
	var receipt: Dictionary = field.apply_tool_hit(hit, {"impulse_world_ns": -direction * 1200.0,
		"energy_j": 4000000.0, "radius_m": 4.0, "mode": "impact",
		"origin_world": from, "physics_tick": Engine.get_physics_frames(), "source_kind": "scripted_external_stress_tool"})
	fired += 1
	event_ms.append(float(receipt.get("event_cost_ms", 0.0)))
	if "capacity" in str(receipt.get("reason", "")):
		capacity_refusals += 1
	for fragment in field.fragments:
		max_fragment_speed_m_s = maxf(max_fragment_speed_m_s, fragment.native_linear_velocity().length())

func sample_monitor() -> void:
	physics_monitor_ms.append(Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0)
	max_collision_pairs = maxi(max_collision_pairs, int(Performance.get_monitor(Performance.PHYSICS_3D_COLLISION_PAIRS)))

func run(existing_field: Node = null) -> void:
	if _running:
		return
	_running = true
	check(PhysicsServer3D.get_class() == "RapierPhysicsServer3D" and str(PhysicsServer3D.call("get_version")) == "0.36.1", "required_actual_backend")
	var owns_field: bool = not is_instance_valid(existing_field)
	var field = existing_field
	if owns_field:
		field = FIELD.new()
		get_tree().root.add_child(field)
		field.generate(1701, "standard")
	# Godot's monitor is latched; give the initialization sample a full second
	# to age out. Keep generation cost separately instead of calling it a frame.
	for tick in range(90):
		await get_tree().physics_frame
	var start_tick: int = Engine.get_physics_frames()
	var attempt: int = 0
	while field.fragments.size() < field.fragment_limit and attempt < 280:
		shoot(field, attempt)
		attempt += 1
		for tick in range(4):
			await get_tree().physics_frame
			sample_monitor()
	var reached: Dictionary = field.get_stats()
	# Exercise the full live admission boundary, then leave every significant
	# fragment physically present for another ten seconds of actual fixed steps.
	for index in range(24):
		shoot(field, attempt + index)
		for tick in range(4):
			await get_tree().physics_frame
			sample_monitor()
	var saturated_count: int = field.fragments.size()
	for tick in range(600):
		await get_tree().physics_frame
		sample_monitor()
		if tick >= 90:
			steady_monitor_ms.append(Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0)
	var final_stats: Dictionary = field.get_stats()
	check(saturated_count >= 90, "realistic_near_full_96_fragment_load_reached")
	check(saturated_count <= field.fragment_limit, "full_load_body_limit_preserved")
	check(capacity_refusals > 0, "full_load_further_separation_is_explicitly_refused")
	check(field.fragments.size() == saturated_count, "ten_second_full_load_retains_all_significant_debris")
	check(int(final_stats.material_cells) <= field.material_cell_limit, "full_load_material_cell_limit_preserved")
	check(absf(float(final_stats.mass_error_kg)) / field.initial_mass_kg < 0.000005, "full_load_exact_material_custody_with_float_tolerance")
	var finite_bodies: bool = true
	var hierarchy_ok: bool = true
	var minimum_mass_kg: float = INF
	for body in field.bodies:
		finite_bodies = finite_bodies and is_instance_valid(body) and body.native_linear_velocity().is_finite() and body.native_angular_velocity().is_finite() and body.mass > 0.0
		minimum_mass_kg = minf(minimum_mass_kg, body.mass)
		for cell: Dictionary in body.cells:
			hierarchy_ok = hierarchy_ok and int(cell.get("fracture_level", 0)) <= 2
	check(finite_bodies, "all_full_load_bodies_remain_finite_and_mass_bearing")
	check(hierarchy_ok, "full_load_refinement_is_bounded_to_two_levels")
	var result: Dictionary = {"suite": "ASTROMECHA full debris-budget native stress", "checks": checks,
		"failures": failures.size(), "failed_assertions": failures, "passed": failures.is_empty(), "backend_3d": PhysicsServer3D.get_class(),
		"rapier_version": str(PhysicsServer3D.call("get_version")),
		"engine": Engine.get_version_info(), "os": OS.get_name(), "display": DisplayServer.get_name(),
		"debug_feature": OS.has_feature("debug"), "editor_feature": OS.has_feature("editor"),
		"is_exported": not OS.has_feature("editor"),
		"execution_entry": "source_test" if owns_field else "ordinary_application",
		"evidence_kind": "headless_native_load_not_owner_rendering_performance",
		"physics_ticks": Engine.get_physics_frames() - start_tick, "shots": fired,
		"capacity_refusals": capacity_refusals, "reached_load": reached, "final_field": final_stats,
		"destruction_event_cost": distribution(event_ms), "physics_frame_monitor": distribution(physics_monitor_ms),
		"saturated_steady_physics_monitor": distribution(steady_monitor_ms),
		"monitor_note": "Polling observations of Godot's latched physics-frame monitor; repeated values are not independent per-step CPU measurements. Startup and first90 saturated ticks excluded from steady summary.",
		"maximum_collision_pairs": max_collision_pairs, "maximum_fragment_speed_m_s": max_fragment_speed_m_s,
		"minimum_body_mass_kg": minimum_mass_kg, "owner_hardware_acceptance": false}
	var output: String = OS.get_environment("ASTROMECHA_STRESS_RESULT")
	if not output.is_empty():
		var file := FileAccess.open(output, FileAccess.WRITE)
		if file:
			file.store_string(JSON.stringify(result, "  "))
	print("ASTROMECHA_ASTEROID_STRESS_RESULT " + JSON.stringify(result))
	if owns_field:
		field.queue_free()
	await get_tree().process_frame
	get_tree().quit(0 if failures.is_empty() else 1)
