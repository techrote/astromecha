extends Node
## Browser observation and platform focus safety; no physics authority or scripted gameplay control.
var app: Node
var elapsed: float = 0.0
var focus_epoch: int = 0
var lab_samples: Array[Dictionary] = []
var lab_shots: Array[Dictionary] = []
var lab_last_shots: int = 0
var lab_last_generation: int = -1
var lab_dropped: int = 0

func _ready() -> void:
    process_mode = Node.PROCESS_MODE_ALWAYS

func _process(delta: float) -> void:
    elapsed += delta
    if elapsed < 0.2 or not is_instance_valid(app) or not is_instance_valid(app.rig):
        return
    elapsed = 0.0
    if not Engine.has_singleton("JavaScriptBridge"):
        return
    var bridge: Object = Engine.get_singleton("JavaScriptBridge")
    var window: Variant = bridge.call("get_interface", "window")
    var rig: Node = app.rig
    var next_epoch: int = int(window.astromechaFocusEpoch)
    if next_epoch != focus_epoch:
        focus_epoch = next_epoch
        if not rig.automation_enabled and not rig.menu_open:
            rig._handle_focus_loss()
    var ship: RigidBody3D = app.ship
    var camera: Camera3D = rig.get_camera()
    var centered: float = (-camera.global_basis.z).dot((ship.global_position - camera.global_position).normalized())
    window.astromechaTelemetry(JSON.stringify({
        "backend": PhysicsServer3D.get_class(), "rapier": str(PhysicsServer3D.call("get_version")),
        "engine": Engine.get_version_info().string, "scene": app.scene_file_path,
        "physics_tick": Engine.get_physics_frames(), "mode": ship.flight_mode,
        "speed": ship.linear_velocity.length(), "angular_speed": ship.angular_velocity.length(),
        "velocity": [ship.linear_velocity.x, ship.linear_velocity.y, ship.linear_velocity.z],
        "main_throttle": rig.last_command.get("main_throttle", 0.0),
        "brake": rig.last_command.get("brake", false), "centered": centered,
        "aim_cursor": [rig.aim_stick.x, rig.aim_stick.y], "camera_distance": rig.settings.camera_distance,
        "follow_hull": rig.settings.follow_hull, "camera_forward": [-camera.global_basis.z.x, -camera.global_basis.z.y, -camera.global_basis.z.z],
        "hull_forward": [-ship.global_basis.z.x, -ship.global_basis.z.y, -ship.global_basis.z.z],
        "position": [ship.global_position.x, ship.global_position.y, ship.global_position.z],
        "starfield": rig.settings.starfield, "paused": get_tree().paused, "menu": rig.menu_open,
        "armed": rig._input_armed, "shots": rig.tool.shots_fired, "field": app.field.get_stats(),
        "capturing": app.capture.active, "capture_status": app.capture.last_summary.get("save_status", ""),
        "fps": Engine.get_frames_per_second(), "profile": app.selected_profile, "density": app.selected_density,
        "render_lab": app.render_lab.snapshot(),
        "mouse_captured": Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
    }))
    if app.render_lab.measuring:
        window.astromechaRenderBatch(JSON.stringify(app.render_lab.take_batch()))
    # Preserve the original focus handling and 5 Hz observer unchanged.
    # Transfer bounded groups instead of full dictionaries on every physics step.
    if not lab_samples.is_empty() or not lab_shots.is_empty():
        window.astromechaLabBatch(JSON.stringify({"samples": lab_samples, "shots": lab_shots, "dropped_total": lab_dropped}))
        lab_samples.clear()
        lab_shots.clear()

func _lab_v3(value: Vector3) -> Array:
    return [value.x, value.y, value.z]

func _lab_v2(value: Vector2) -> Array:
    return [value.x, value.y]

func _lab_q(value: Quaternion) -> Array:
    return [value.x, value.y, value.z, value.w]

func _physics_process(_delta: float) -> void:
    # Nominal 20 Hz on the 60 Hz physics clock; camera and aim are the most
    # recently produced presentation/tool values, not a simultaneous render.
    var tick: int = Engine.get_physics_frames()
    if get_tree().paused or not is_instance_valid(app):
        return
    var stride: int = app.render_lab.telemetry_stride
    if stride == 0 or tick % stride != 0:
        return
    if not is_instance_valid(app.rig) or not is_instance_valid(app.ship):
        return
    var rig: Node = app.rig
    var ship: RigidBody3D = app.ship
    var tool: Node = rig.tool
    var camera: Camera3D = rig.get_camera()
    if not is_instance_valid(tool) or not is_instance_valid(camera):
        return
    if lab_samples.size() >= 256:
        lab_dropped += 1
        return
    var start_us: int = Time.get_ticks_usec()
    var last: Dictionary = ship.propulsion.last_result
    var selected: RigidBody3D = rig.selected_target
    var point: Vector3 = tool.aim_point_world
    var hit: bool = not tool.current_hit.is_empty()
    var projected: Variant = null
    if hit and not camera.is_position_behind(point):
        projected = _lab_v2(camera.unproject_position(point))
    var hull_projected: Variant = null
    if not camera.is_position_behind(ship.global_position):
        hull_projected = _lab_v2(camera.unproject_position(ship.global_position))
    var sample: Dictionary = {
        "tick": tick, "engine_us": start_us, "render_frames": Engine.get_process_frames(),
        "position": _lab_v3(ship.global_position), "velocity": _lab_v3(ship.linear_velocity),
        "angular_velocity": _lab_v3(ship.angular_velocity),
        "hull_quaternion": _lab_q(ship.global_basis.orthonormalized().get_rotation_quaternion()),
        "requested_rotation": _lab_v3(rig.last_command.get("rotation", Vector3.ZERO)),
        "requested_translation": _lab_v3(rig.last_command.get("translation", Vector3.ZERO)),
        "requested_throttle": float(rig.last_command.get("main_throttle", 0.0)),
        "main_output": float(last.get("main_output", 0.0)),
        "requested_force": _lab_v3(last.get("requested_force_n", Vector3.ZERO)),
        "delivered_force": _lab_v3(last.get("force_n", Vector3.ZERO)),
        "mode": ship.flight_mode, "brake": bool(rig.last_command.get("brake", false)),
        "translation_assist": bool(rig.last_command.get("translation_assist", false)),
        "rotation_assist": bool(rig.last_command.get("rotation_assist", false)),
        "camera_position": _lab_v3(camera.global_position),
        "camera_quaternion": _lab_q(camera.global_basis.orthonormalized().get_rotation_quaternion()),
        "camera_up": _lab_v3(camera.global_basis.y), "camera_forward": _lab_v3(-camera.global_basis.z),
        "camera_orbit": [rig._orbit_yaw, rig._orbit_pitch], "camera_distance": float(rig.settings.camera_distance),
        "camera_actual_arm": float(rig._camera_arm_length), "camera_blocked": bool(rig._camera_blocked),
        "camera_recovery": bool(rig._recovery_camera), "camera_recenter": bool(rig._camera_recenter_pending),
        "camera_freelook": bool(rig._freelook), "hull_projected": hull_projected,
        "viewport": _lab_v2(camera.get_viewport().get_visible_rect().size),
        "aim_screen": _lab_v2(tool.lab_requested_screen), "camera_ray": _lab_v3(tool.lab_view_direction),
        "camera_ray_target": _lab_v3(tool.lab_view_target), "view_hit_id": int(tool.lab_view_hit_id),
        "muzzle_origin": _lab_v3(tool.lab_muzzle_origin), "physical_ray": _lab_v3(tool.aim_direction_world),
        "physical_ray_point": _lab_v3(point), "physical_hit_id": int(tool.lab_muzzle_hit_id),
        "projected_impact": projected, "aim_limited": bool(tool.aim_limited),
        "fire_requested": bool(tool.lab_requested_fire), "fire_eligible": bool(tool.lab_fire_eligible),
        "automation_enabled": bool(rig.automation_enabled), "aim_override_enabled": bool(tool.aim_override_enabled),
        "shots": int(tool.shots_fired), "target_id": selected.get_instance_id() if is_instance_valid(selected) else 0,
        "target_name": str(selected.name) if is_instance_valid(selected) else "",
        "target_center_distance": ship.global_position.distance_to(selected.global_position) if is_instance_valid(selected) else -1.0,
        "detached_mass_kg": float(tool.total_detached_mass_kg),
        "detached_count": int(tool.total_detached_count),
        "render_fps_monitor": Engine.get_frames_per_second(),
        "physics_process_monitor_s": Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)
    }
    sample["observer_sample_us"] = Time.get_ticks_usec() - start_us
    lab_samples.append(sample)
    # At 20 Hz the minimum 0.24 s cadence permits separate shot receipts.
    # Record any unexpected gap explicitly rather than manufacturing receipts.
    var generation: int = ship.generation
    if generation != lab_last_generation:
        lab_last_generation = generation
        lab_last_shots = 0
    var current_shots: int = tool.shots_fired
    if current_shots > lab_last_shots:
        var receipt: Dictionary = tool.last_receipt
        if lab_shots.size() < 64:
            lab_shots.append({
                "tick": int(tool.lab_last_shot_tick), "observed_tick": tick, "shot_id": current_shots,
                "observed_count_delta": current_shots - lab_last_shots,
                "hit": bool(receipt.get("hit", false)), "ray_hit": bool(receipt.get("ray_hit", false)),
                "reason": str(receipt.get("reason", "")), "mode": str(receipt.get("tool_mode", "")),
                "detached_count": int(receipt.get("detached_count", 0)),
                "detached_mass_kg": float(receipt.get("newly_excavated_mass_kg", receipt.get("detached_mass_kg", 0.0))),
                "firing_origin": _lab_v3(receipt.get("firing_origin", Vector3.ZERO))
            })
        else:
            lab_dropped += 1
        lab_last_shots = current_shots
