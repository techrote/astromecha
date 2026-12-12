extends SceneTree
## Integrated excavation witness: every shot uses the ordinary mounted tool,
## actual muzzle ray and limited gimbal. No test injects a damage target/cell.

const APPLICATION = preload("res://scenes/astromecha/asteroid_run.tscn")

var checks: int = 0
var failures: Array[String] = []
var shots: Array = []

func _initialize() -> void:
	call_deferred("_run")

func check(condition: bool, label: String) -> void:
	checks += 1
	if not condition:
		failures.append(label)
		push_error("ASTEROID_MOUNTED: " + label)

func _run() -> void:
	var application = APPLICATION.instantiate()
	root.add_child(application)
	check(application.backend_valid and PhysicsServer3D.get_class() == "RapierPhysicsServer3D", "ordinary_application_uses_required_backend")
	application.rig.set_automation_enabled(true)
	application.ship.set_flight_mode("assisted")
	application.ship.submit_command({"sequence": 10000, "generation": application.ship.generation,
		"translation": Vector3.ZERO, "rotation": Vector3.ZERO, "main_throttle": 0.0, "brake": true,
		"translation_assist": true, "rotation_assist": true})
	var tool = application.rig.get_tool()
	tool.set_mode("impact")
	await physics_frame
	await physics_frame
	var targets: Array[Vector3] = [Vector3(0, 0, -140), Vector3(0, 0, -140),
		Vector3(0, 0, -140), Vector3(0, 0, -140), Vector3(-8, 7, -140),
		Vector3(9, -6, -140), Vector3(-9, -7, -140), Vector3(8, 8, -140)]
	var primary_detach_events: int = 0
	var reworked_events: int = 0
	var total_transferred_mass: float = 0.0
	var newly_excavated_mass: float = 0.0
	var previous_shots: int = 0
	for index in range(targets.size()):
		while tool.cooldown_s > 0.0:
			await physics_frame
		application.rig.request_fire_at(targets[index])
		for tick in range(4):
			await physics_frame
		check(tool.shots_fired == previous_shots + 1, "one_finite_cadence_mounted_shot_" + str(index))
		previous_shots = tool.shots_fired
		var receipt: Dictionary = tool.last_receipt
		check(bool(receipt.get("ray_hit", false)), "actual_muzzle_ray_hits_material_" + str(index))
		check((receipt.get("shooter_recoil_ns", Vector3.ZERO) as Vector3).distance_to(-(receipt.get("supplied_impulse_ns", Vector3.ZERO) as Vector3)) < 0.001,
			"tool_reaction_equals_supplied_target_impulse_" + str(index))
		check((receipt.get("firing_origin", Vector3.ZERO) as Vector3).distance_to(application.ship.global_position) > 2.0,
			"firing_origin_belongs_to_tool_mount_" + str(index))
		if int(receipt.get("detached_count", 0)) > 0 and str(receipt.get("asteroid_id", "")) == "quarry":
			primary_detach_events += 1
		if int(receipt.get("refined_cells", 0)) > 0 and float(receipt.get("reworked_mass_kg", 0.0)) > 0.0:
			reworked_events += 1
		total_transferred_mass += float(receipt.get("detached_mass_kg", 0.0))
		newly_excavated_mass += float(receipt.get("newly_excavated_mass_kg", 0.0))
		var stats: Dictionary = application.field.get_stats()
		shots.append({"shot_id": tool.shots_fired, "physics_tick": Engine.get_physics_frames(),
			"asteroid_id": receipt.get("asteroid_id", ""), "cell_id": receipt.get("cell_id", -1),
			"reason": receipt.get("reason", ""), "refined_cells": receipt.get("refined_cells", 0),
			"detached_count": receipt.get("detached_count", 0), "detached_mass_kg": receipt.get("detached_mass_kg", 0),
			"newly_excavated_mass_kg": receipt.get("newly_excavated_mass_kg", 0), "reworked_mass_kg": receipt.get("reworked_mass_kg", 0),
			"aim_limited": tool.aim_limited, "fragment_count": stats.fragments, "material_cells": stats.material_cells,
			"mass_error_kg": stats.mass_error_kg, "event_cost_ms": receipt.get("event_cost_ms", 0)})
	check(primary_detach_events >= 2, "mounted_tool_repeatedly_excavates_remaining_original_asteroid")
	check(reworked_events >= 1, "mounted_tool_subdivides_an_obstructing_detached_chunk")
	check(total_transferred_mass > newly_excavated_mass, "reworked_mass_is_distinguished_from_new_excavation")
	var final_stats: Dictionary = application.field.get_stats()
	check(absf(float(final_stats.mass_error_kg)) / float(final_stats.initial_mass_kg) < 0.000003, "integrated_repeated_excavation_mass_custody")
	check(int(final_stats.material_cells) <= application.field.material_cell_limit, "integrated_material_cell_budget")
	check(int(final_stats.fragments) <= application.field.fragment_limit, "integrated_fragment_body_budget")
	check(absf(float(final_stats.detached_mass_kg) - newly_excavated_mass) < 10.0, "unique_excavated_mass_is_not_double_counted")
	var maximum_level: int = 0
	for body in application.field.bodies:
		for cell: Dictionary in body.cells:
			maximum_level = maxi(maximum_level, int(cell.get("fracture_level", 0)))
	check(maximum_level <= 2, "all_material_cells_have_bounded_fracture_hierarchy")
	var result: Dictionary = {"suite": "ASTROMECHA actual mounted-ray repeated excavation",
		"checks": checks, "failures": failures.size(), "failed_assertions": failures, "passed": failures.is_empty(),
		"backend_3d": PhysicsServer3D.get_class(), "engine": Engine.get_version_info(),
		"rapier_version": str(PhysicsServer3D.call("get_version")),
		"shots": shots, "primary_detach_events": primary_detach_events, "reworked_events": reworked_events,
		"final_field": final_stats, "owner_control_feel_acceptance": false}
	var output: String = OS.get_environment("ASTROMECHA_MOUNTED_RESULT")
	if not output.is_empty():
		var file := FileAccess.open(output, FileAccess.WRITE)
		if file:
			file.store_string(JSON.stringify(result, "  "))
	print("ASTROMECHA_ASTEROID_MOUNTED_RESULT " + JSON.stringify(result))
	application.queue_free()
	await process_frame
	quit(0 if failures.is_empty() else 1)
