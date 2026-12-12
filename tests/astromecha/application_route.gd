extends SceneTree
## A scripted pilot uses the same finite command and mounted-tool interfaces.
## This qualifies integration and routes, not human enjoyment or owner hardware.

const MAIN = preload("res://scenes/astromecha/asteroid_run.tscn")
var app: Node3D
var checks: Array[Dictionary] = []
var failures: int = 0
var sequence: int = 100000
var route: Array[Dictionary] = []
var capture_directory: String = ""
var distance_travelled_m: float = 0.0
var last_position := Vector3.ZERO
var simulation_ticks: int = 0
var worst_angular_rate: float = 0.0
var snapshot_rendering: bool = false

func _initialize() -> void:
    for argument: String in OS.get_cmdline_user_args():
        if argument.begins_with("--capture-directory="):
            capture_directory = argument.trim_prefix("--capture-directory=")
        elif argument == "--render-snapshots":
            snapshot_rendering = true
    if snapshot_rendering and DisplayServer.get_name() != "headless":
        RenderingServer.set_render_loop_enabled(false)
    call_deferred("_run")

func _check(label: String, condition: bool, measured: Variant = null) -> void:
    checks.append({"case": label, "pass": condition, "measured": measured})
    if not condition:
        failures += 1
        push_error("ASTROMECHA route: " + label + " / " + str(measured))

func _command(command: Dictionary) -> void:
    sequence += 1
    command["sequence"] = sequence
    command["generation"] = app.ship.generation
    var receipt: Dictionary = app.ship.submit_command(command)
    if not bool(receipt.get("accepted", false)):
        _check("route command admission", false, receipt)

func _tick() -> void:
    await physics_frame
    simulation_ticks += 1
    var position: Vector3 = app.ship.global_position
    distance_travelled_m += position.distance_to(last_position)
    last_position = position
    worst_angular_rate = maxf(worst_angular_rate, app.ship.angular_velocity.length())
    if simulation_ticks % 120 == 0:
        route.append({"tick": simulation_ticks, "position_m": [position.x, position.y, position.z],
            "speed_m_s": app.ship.linear_velocity.length(), "angular_rad_s": app.ship.angular_velocity.length()})
    if simulation_ticks % 1800 == 0:
        print("ASTROMECHA_ROUTE_PROGRESS ", JSON.stringify(route[-1]))

func _ticks(command: Dictionary, count: int) -> void:
    for tick in range(count):
        _command(command.duplicate())
        await _tick()

func _rotation_request(direction_world: Vector3) -> Vector3:
    var frame: Basis = app.ship.global_basis.orthonormalized()
    var forward: Vector3 = -frame.z
    var desired: Vector3 = direction_world.normalized()
    var axis: Vector3 = forward.cross(desired)
    var angle: float = forward.angle_to(desired)
    if axis.length_squared() < 0.00000001:
        return Vector3.ZERO if angle < 0.01 else Vector3.UP
    return (frame.transposed() * axis.normalized() * minf(1.0, angle * 3.0)).clamp(Vector3(-1, -1, -1), Vector3.ONE)

func _navigate(point: Vector3, heading: Vector3, max_speed: float = 5.0, max_ticks: int = 7200) -> bool:
    var start_tick: int = simulation_ticks
    for tick in range(max_ticks):
        var offset: Vector3 = point - app.ship.global_position
        var velocity: Vector3 = app.ship.linear_velocity
        if offset.length() < 2.0 and velocity.length() < 0.5:
            _command({"brake": true, "rotation": _rotation_request(heading)})
            route.append({"waypoint_m": [point.x, point.y, point.z], "arrival_tick": simulation_ticks,
                "elapsed_ticks": simulation_ticks - start_tick, "error_m": offset.length()})
            print("ASTROMECHA_ROUTE_WAYPOINT ", JSON.stringify(route[-1]))
            return true
        var desired_velocity: Vector3 = (offset * 0.22).limit_length(max_speed)
        var desired_acceleration: Vector3 = (desired_velocity - velocity) * 0.65
        var local_acceleration: Vector3 = app.ship.global_basis.orthonormalized().transposed() * desired_acceleration
        var translation := Vector3(local_acceleration.x / 0.4, local_acceleration.y / 0.3,
            local_acceleration.z / (1.0 if local_acceleration.z >= 0.0 else 0.3))
        _command({"translation": translation.clamp(Vector3(-1, -1, -1), Vector3.ONE),
            "rotation": _rotation_request(heading), "main_throttle": 0.0})
        await _tick()
    print("ASTROMECHA_ROUTE_WAYPOINT_TIMEOUT ", JSON.stringify({"waypoint": point, "position": app.ship.global_position,
        "speed_m_s": app.ship.linear_velocity.length(), "elapsed_ticks": simulation_ticks - start_tick}))
    return false

func _hold_aim(target: Vector3, ticks: int, fire_once: bool = false) -> void:
    if fire_once:
        app.rig.request_fire_at(target)
    for tick in range(ticks):
        var turn: Vector3 = _rotation_request(target - app.ship.global_position)
        # The pilot releases all-axis recovery to change attitude, then braces.
        _command({"brake": turn.length() < 0.035, "rotation": turn})
        await _tick()

func _photograph(filename: String) -> void:
    if capture_directory.is_empty() or DisplayServer.get_name() == "headless":
        return
    DirAccess.make_dir_recursive_absolute(capture_directory)
    await process_frame
    if not RenderingServer.is_render_loop_enabled():
        RenderingServer.force_draw.call_deferred(true, 1.0 / 60.0)
    await RenderingServer.frame_post_draw
    var status: Error = root.get_texture().get_image().save_png(capture_directory.path_join(filename))
    _check("rendered " + filename, status == OK)

func _run() -> void:
    app = MAIN.instantiate()
    root.add_child(app)
    current_scene = app
    app.rig.set_automation_enabled(true)
    last_position = app.ship.global_position
    await _ticks({}, 8)
    _check("normal launch selects asteroid game", app.scene_file_path == "res://scenes/astromecha/asteroid_run.tscn")
    _check("actual Rapier3D drives application", PhysicsServer3D.get_class() == "RapierPhysicsServer3D")
    _check("manual mode is available in rig", app.rig.has_method("_set_mode"))
    _check("body and camera are independent", app.rig.camera.get_parent() != app.ship)
    app.capture.start_capture({"evidence": "scripted_route", "fixed_fps": 60, "human_control": false,
        "rendering_mode": "snapshots" if snapshot_rendering else "continuous"})
    await _photograph("route-01-arrival.png")
    app.rig._set_mode("manual")
    await _ticks({"main_throttle": 1.0}, 180)
    var main_speed: float = app.ship.linear_velocity.length()
    _check("committed main burn builds velocity", main_speed > 9.0 and main_speed < 13.0, main_speed)
    await _photograph("route-02-committed-thrust.png")
    await _ticks({"main_throttle": 0.0}, 90)
    var coast_before: Vector3 = app.ship.linear_velocity
    await _ticks({}, 60)
    _check("manual release retains drift", app.ship.linear_velocity.distance_to(coast_before) < 0.01, app.ship.linear_velocity.distance_to(coast_before))
    var brake_start: Vector3 = app.ship.global_position
    app.rig._set_mode("assisted")
    await _ticks({"brake": true}, 900)
    _check("finite braking settles without velocity overwrite", app.ship.linear_velocity.length() < 0.12, app.ship.linear_velocity.length())
    _check("braking requires consequential distance", app.ship.global_position.distance_to(brake_start) > 40.0, app.ship.global_position.distance_to(brake_start))
    var approach: bool = await _navigate(Vector3(0, 0, -78), Vector3.FORWARD, 3.0, 3600)
    _check("controlled near-surface approach", approach, app.ship.global_position)
    await _hold_aim(Vector3(0, 0, -140), 240)
    _check("useful working position has low closing velocity", app.ship.linear_velocity.length() < 0.08, app.ship.linear_velocity.length())
    await _photograph("route-03-working-position.png")
    var mass_before: float = float(app.field.get_stats().represented_mass_kg)
    var original_shapes: int = int(app.field.get_stats().material_cells)
    var quarry: RigidBody3D = app.field.get_landmarks()[0].body
    var quarry_cells_before: int = quarry.cells.size()
    var detached_positions: Dictionary = {}
    var successful_excavation_shots: int = 0
    var continued_parent_removals: int = 0
    var refinement_cell_increase: int = 0
    var cells_after_previous_shot: int = quarry_cells_before
    var surface_targets: Array[Vector3] = [Vector3(-15, -8, 16), Vector3(15, -8, 16),
        Vector3(-15, 9, 16), Vector3(15, 9, 16), Vector3(0, -15, 16), Vector3(0, 14, 16)]
    for index in range(surface_targets.size()):
        var target: Vector3 = quarry.global_position + surface_targets[index]
        await _hold_aim(target, 720)
        app.rig.request_fire_at(target)
        await _ticks({"brake": true}, 5)
        var shot_receipt: Dictionary = app.rig.tool.last_receipt
        if bool(shot_receipt.get("hit", false)) and int(shot_receipt.get("detached_count", 0)) > 0:
            successful_excavation_shots += 1
        if index > 0 and quarry.cells.size() < cells_after_previous_shot:
            continued_parent_removals += 1
        cells_after_previous_shot = quarry.cells.size()
        refinement_cell_increase += maxi(0, int(shot_receipt.get("refined_cells", 0)) - 1)
        print("ASTROMECHA_ROUTE_SHOT ", JSON.stringify({"index": index, "target": target,
            "position": app.ship.global_position, "forward": -app.ship.global_basis.z,
            "receipt": app.rig.tool.last_receipt}))
        if index == 0:
            await _photograph("route-04-first-impact.png")
        await _hold_aim(target, 160)
        for body: RigidBody3D in app.field.fragments:
            if not detached_positions.has(body.get_instance_id()):
                detached_positions[body.get_instance_id()] = body.global_position
    var after: Dictionary = app.field.get_stats()
    _check("six mounted shots admitted", app.rig.tool.shots_fired >= 6, app.rig.tool.shots_fired)
    _check("separate later shots continue removing parent material", successful_excavation_shots >= 2 and continued_parent_removals >= 1,
        {"destructive_shots": successful_excavation_shots, "later_parent_removals": continued_parent_removals})
    _check("multiple substantial physical pieces detached", int(after.fragments) >= 3, after.fragments)
    _check("continued excavation changes remaining parent", quarry.cells.size() <= quarry_cells_before - 3,
        {"before": quarry_cells_before, "after": quarry.cells.size()})
    _check("material cells account for only explicit subdivision and mass stays conserved", int(after.material_cells) == original_shapes + refinement_cell_increase and absf(float(after.represented_mass_kg) - mass_before) / mass_before < 0.00001,
        {"cell_count": after.material_cells, "explicit_added_cells": refinement_cell_increase,
        "mass_error_kg": float(after.represented_mass_kg) - mass_before})
    _check("bounded body count", int(after.fragments) <= int(after.fragment_limit))
    await _photograph("route-05-excavated-face.png")
    await _ticks({"brake": true}, 120)
    var moving_fragments: int = 0
    for body: RigidBody3D in app.field.fragments:
        if detached_positions.has(body.get_instance_id()) and body.global_position.distance_to(detached_positions[body.get_instance_id()]) > 0.1:
            moving_fragments += 1
    _check("debris persists and moves in navigation space", moving_fragments >= 2, moving_fragments)
    var flank: bool = await _navigate(Vector3(100, 4, -105), Vector3(0.6, 0, -1), 5.0)
    _check("depart around quarry and physical debris", flank, app.ship.global_position)
    var gate_entry: bool = await _navigate(Vector3(100, 4, -230), Vector3.FORWARD, 6.0)
    _check("reach confined formation approach", gate_entry, app.ship.global_position)
    await _photograph("route-06-needle-gate.png")
    var gate_exit: bool = await _navigate(Vector3(100, 4, -312), Vector3.FORWARD, 3.0, 7200)
    _check("pass physical needle formation", gate_exit, app.ship.global_position)
    var second_asteroid: RigidBody3D
    for landmark: Dictionary in app.field.get_landmarks():
        if str(landmark.id) == "turning_stone":
            second_asteroid = landmark.body
    var second_approach: bool = await _navigate(second_asteroid.global_position + Vector3(0, 0, 55), Vector3.FORWARD, 4.0)
    _check("travel to a separate rotating asteroid", second_approach, app.ship.global_position)
    await _hold_aim(second_asteroid.global_position, 720)
    app.rig.request_fire_at(second_asteroid.global_position)
    await _ticks({"brake": true}, 5)
    var second_receipt: Dictionary = app.rig.tool.last_receipt
    _check("mounted tool operates at the second asteroid", bool(second_receipt.get("hit", false)) and str(second_receipt.get("asteroid_id", "")).begins_with("turning_stone") and int(second_receipt.get("detached_count", 0)) > 0,
        second_receipt)
    _check("route covers substantial distance", distance_travelled_m > 450.0, distance_travelled_m)
    _check("presentation remains usable after operation", app.rig.camera.global_transform.is_finite() and not app.rig.menu_open)
    await _photograph("route-07-field-departure.png")
    app.rig._set_mode("precision")
    await _ticks({"translation": Vector3.UP}, 120)
    _check("precision operation remains available", app.ship.flight_mode == "precision" and app.ship.linear_velocity.is_finite())
    app.rig.set_automation_enabled(false)
    await _tick()
    _check("scripted pilot returns control", bool(app.rig.last_command_receipt.get("accepted", false)))
    var performance: Dictionary = app.capture.stop_capture()
    var result: Dictionary = {"suite": "application", "checks": checks.size(), "failures": failures,
        "cases": checks, "backend_3d": PhysicsServer3D.get_class(), "engine": Engine.get_version_info().string,
        "route_ticks": simulation_ticks, "route_simulation_s": float(simulation_ticks) / 60.0,
        "distance_travelled_m": distance_travelled_m, "maximum_angular_rate_rad_s": worst_angular_rate,
        "route": route, "final_field": app.field.get_stats(), "performance": performance,
        "rendering_mode": "snapshots" if snapshot_rendering else "continuous",
        "evidence": "scripted_physical_commands_not_human_acceptance"}
    print("ASTROMECHA_APPLICATION_RESULT ", JSON.stringify(result))
    quit(0 if failures == 0 else 1)
