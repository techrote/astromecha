extends Node
## Opt-in read-only research observer. Buffered locally; no gameplay commands.
## Physics samples describe the post-command scene phase, not a solver callback.
## Render samples are taken on RenderingServer.frame_post_draw, not physics ticks.

const STREAM_CAP: int = 1024
const EVENT_CAP: int = 2048
var app: Node
var enabled: bool = false
var samples: Array[Dictionary] = []
var renders: Array[Dictionary] = []
var shots: Array[Dictionary] = []
var collisions: Array[Dictionary] = []
var inputs: Array[Dictionary] = []
var clocks: Array[Dictionary] = []
var dropped: Dictionary = {"physics": 0, "render": 0, "shot": 0, "collision": 0, "input": 0}
var totals: Dictionary = {"physics": 0, "render": 0, "shot": 0, "collision": 0, "input": 0}
var session_simulation_s: float = 0.0
var _ship: RigidBody3D
var _rig: Node
var _tool: Node
var _rig_properties: Dictionary = {}
var _tool_properties: Dictionary = {}
var _input_sequence: int = 0
var _batch_sequence: int = 0
var _window: Variant
var _last_flush_us: int = 0
var _previous_transfer: Dictionary = {}

func _ready() -> void:
    process_mode = Node.PROCESS_MODE_ALWAYS
    process_priority = 10000
    process_physics_priority = 10000
    if not OS.has_feature("web") or not Engine.has_singleton("JavaScriptBridge"):
        set_process(false)
        set_physics_process(false)
        set_process_input(false)
        return
    _window = Engine.get_singleton("JavaScriptBridge").call("get_interface", "window")
    enabled = bool(_window.astromechaLabEnabled)
    set_process(enabled)
    set_physics_process(enabled)
    set_process_input(enabled)
    if enabled:
        RenderingServer.frame_post_draw.connect(_after_render)
        _bind_sources()
        _last_flush_us = Time.get_ticks_usec()

func _exit_tree() -> void:
    if RenderingServer.frame_post_draw.is_connected(_after_render):
        RenderingServer.frame_post_draw.disconnect(_after_render)

func _properties(object: Object) -> Dictionary:
    var result: Dictionary = {}
    for item: Dictionary in object.get_property_list():
        result[item.name] = true
    return result

func _rig_value(key: String, fallback: Variant = null) -> Variant:
    return _rig.get(key) if _rig_properties.has(key) else fallback

func _tool_value(key: String, fallback: Variant = null) -> Variant:
    return _tool.get(key) if _tool_properties.has(key) else fallback

func _bind_sources() -> bool:
    if not is_instance_valid(app) or not is_instance_valid(app.ship) or not is_instance_valid(app.rig):
        return false
    if _ship == app.ship and _rig == app.rig:
        return is_instance_valid(_tool)
    _ship = app.ship
    _rig = app.rig
    _tool = _rig.tool
    _rig_properties = _properties(_rig)
    _tool_properties = _properties(_tool)
    # Existing contact_monitor and max_contacts_reported remain untouched.
    if not _ship.body_entered.is_connected(_body_entered):
        _ship.body_entered.connect(_body_entered)
        _ship.body_exited.connect(_body_exited)
    if not _tool.fired.is_connected(_shot_fired):
        _tool.fired.connect(_shot_fired)
    return true

static func serial(value: Variant) -> Variant:
    if value is Vector3:
        return [value.x, value.y, value.z]
    if value is Vector2:
        return [value.x, value.y]
    if value is Quaternion:
        return [value.x, value.y, value.z, value.w]
    if value is Basis:
        return serial(value.orthonormalized().get_rotation_quaternion())
    if value is Dictionary:
        var copy: Dictionary = {}
        for key: Variant in value:
            copy[str(key)] = serial(value[key])
        return copy
    if value is Array:
        var copy: Array = []
        for item: Variant in value:
            copy.append(serial(item))
        return copy
    return value

static func serial_mechanics(value: Variant) -> Variant:
    # An inertia tensor is a general matrix, never a rotation quaternion. Keep
    # mechanics matrices as explicit column vectors; do not reuse camera serial.
    if value is Basis:
        return [serial(value.x), serial(value.y), serial(value.z)]
    if value is Transform3D:
        return {"origin_m": serial(value.origin), "basis_columns": serial_mechanics(value.basis)}
    if value is Dictionary:
        var copy: Dictionary = {}
        for key: Variant in value:
            copy[str(key)] = serial_mechanics(value[key])
        return copy
    if value is Array:
        var copy: Array = []
        for item: Variant in value:
            copy.append(serial_mechanics(item))
        return copy
    return serial(value)

func _base() -> Dictionary:
    return {"tick": Engine.get_physics_frames(), "engine_us": Time.get_ticks_usec(),
        "simulation_s": session_simulation_s, "craft_simulation_s": float(_ship.control_elapsed_s),
        "generation": int(_ship.generation), "process_frame": Engine.get_process_frames(),
        "render_frame": Engine.get_frames_drawn(), "paused": get_tree().paused,
        "latest_input_sequence": _input_sequence, "render_profile": app.render_lab.profile,
        "render_scale": app.render_lab.scale}

func _project(camera: Camera3D, point: Vector3) -> Variant:
    return null if camera.is_position_behind(point) else serial(camera.unproject_position(point))

func _camera_state(camera: Camera3D) -> Dictionary:
    var camera_basis: Basis = camera.global_basis.orthonormalized()
    var hull_basis: Basis = _ship.global_basis.orthonormalized()
    var hull_render: Transform3D = _ship.get_global_transform_interpolated()
    var state: Dictionary = {
        "camera_position": serial(camera.global_position),
        "camera_quaternion": serial(camera_basis.get_rotation_quaternion()),
        "camera_forward": serial(-camera_basis.z), "camera_right": serial(camera_basis.x),
        "camera_up": serial(camera_basis.y),
        "hull_relative_camera_quaternion": serial((hull_basis.inverse() * camera_basis).get_rotation_quaternion()),
        "render_hull_quaternion": serial(hull_render.basis.orthonormalized().get_rotation_quaternion()),
        "render_hull_position": serial(hull_render.origin),
        "hull_projected": _project(camera, hull_render.origin),
        "hull_physics_projected": _project(camera, _ship.global_position),
        "viewport": serial(camera.get_viewport().get_visible_rect().size),
        "camera_fov_deg": camera.fov, "camera_near_m": camera.near,
        "camera_distance": float(_rig.settings.camera_distance),
        "camera_actual_arm": float(_rig_value("_camera_arm_length", camera.global_position.distance_to(hull_render.origin))),
        "camera_blocked": bool(_rig_value("_camera_blocked", false)),
        "camera_recovery": bool(_rig_value("_recovery_camera", false)),
        "camera_recenter": bool(_rig_value("_camera_recenter_pending", false)),
        "camera_freelook": bool(_rig_value("_freelook", false)),
        "camera_orbit": [float(_rig_value("_orbit_yaw", 0.0)), float(_rig_value("_orbit_pitch", 0.0))],
        "camera_mode": "reference", "camera_experimental": null,
        "projected_model_bounds": null,
    }
    var controller: Variant = _rig_value("camera_controller")
    if is_instance_valid(controller) and controller.has_method("get_observation"):
        var extra: Dictionary = controller.get_observation()
        state.camera_experimental = serial(extra)
        state.camera_mode = str(extra.get("lock_state", "free"))
        state.camera_blocked = bool(extra.get("blocked", state.camera_blocked))
        state.projected_model_bounds = serial(extra.get("model_bounds"))
    return state

func _aim_state(camera: Camera3D) -> Dictionary:
    var viewport: Vector2 = camera.get_viewport().get_visible_rect().size
    var hud_state: Dictionary = _rig.hud.state if is_instance_valid(_rig.hud) else {}
    return {"aim_screen": serial(_tool.lab_requested_screen),
        "aim_cursor": serial(_rig.aim_stick),
        "requested_cursor_screen": serial(viewport * 0.5 + _rig.aim_stick * viewport * 0.5),
        "reticle_screen": serial(hud_state.get("aim_screen")),
        "camera_ray_origin": serial(_tool_value("lab_view_origin", camera.project_ray_origin(_tool.lab_requested_screen))),
        "camera_ray": serial(_tool.lab_view_direction),
        "camera_ray_target": serial(_tool.lab_view_target), "view_hit_id": int(_tool.lab_view_hit_id),
        "effective_world_target": serial(_tool_value("lab_effective_target", _tool.lab_view_target)),
        "retained_world_target": bool(_tool_value("lab_retained_target", false)),
        "muzzle_origin": serial(_tool.lab_muzzle_origin), "physical_ray": serial(_tool.aim_direction_world),
        "physical_ray_point": serial(_tool.aim_point_world), "physical_hit_id": int(_tool.lab_muzzle_hit_id),
        "projected_impact": _project(camera, _tool.aim_point_world) if not _tool.current_hit.is_empty() else null,
        "aim_limited": bool(_tool.aim_limited), "max_gimbal_deg": float(_tool.max_gimbal_degrees),
        "fire_requested": bool(_tool.lab_requested_fire), "fire_eligible": bool(_tool.lab_fire_eligible),
        "aim_update_tick": _tool_value("lab_aim_tick"), "aim_update_engine_us": _tool_value("lab_aim_us"),
        "aim_update_process_frame": _tool_value("lab_aim_render_frame"),
        "automation_enabled": bool(_rig.automation_enabled), "aim_override_enabled": bool(_tool.aim_override_enabled)}

func _alignment_state() -> Variant:
    return serial(_rig.get_alignment_observation()) if _rig.has_method("get_alignment_observation") else null

func _physics_process(delta: float) -> void:
    if not enabled or get_tree().paused or not _bind_sources():
        return
    session_simulation_s += delta
    # Preserve the session clock even when explicitly thinning the physics stream.
    var stride: int = app.render_lab.telemetry_stride
    if stride == 0 or Engine.get_physics_frames() % stride != 0:
        return
    totals.physics += 1
    if samples.size() >= STREAM_CAP:
        dropped.physics += 1
        return
    var begin: int = Time.get_ticks_usec()
    var camera: Camera3D = _rig.get_camera()
    var last: Dictionary = _ship.propulsion.last_result
    var state: Dictionary = _base()
    state.merge({"phase": "post_command_physics_process", "physics_delta_s": delta,
        "physics_hz_configured": Engine.physics_ticks_per_second,
        "position": serial(_ship.global_position), "velocity": serial(_ship.linear_velocity),
        "angular_velocity": serial(_ship.angular_velocity),
        "hull_quaternion": serial(_ship.global_basis.orthonormalized().get_rotation_quaternion()),
        "requested_rotation": serial(_rig.last_command.get("rotation", Vector3.ZERO)),
        "requested_translation": serial(_rig.last_command.get("translation", Vector3.ZERO)),
        "requested_throttle": float(_rig.last_command.get("main_throttle", 0.0)),
        "main_output": float(last.get("main_output", 0.0)),
        "propulsion_management": serial(_rig.get_propulsion_observation()),
        "commanded_rcs_force": serial(last.get("commanded_rcs_force_n", Vector3.ZERO)),
        "delivered_rcs_force": serial(last.get("delivered_rcs_force_n", Vector3.ZERO)),
        "requested_force": serial(last.get("requested_force_n", Vector3.ZERO)),
        "delivered_force": serial(last.get("force_n", Vector3.ZERO)),
        "requested_rcs_force": serial(last.get("requested_rcs_force_n", Vector3.ZERO)),
        "requested_torque": serial(last.get("requested_torque_nm", Vector3.ZERO)),
        "delivered_torque": serial(last.get("torque_nm", Vector3.ZERO)),
        "actuation_basis": "hull_local", "command_admission_tick": int(_ship.last_admission_tick),
        "mode": _ship.flight_mode, "brake": bool(_rig.last_command.get("brake", false)),
        "translation_assist": bool(_rig.last_command.get("translation_assist", false)),
        "rotation_assist": bool(_rig.last_command.get("rotation_assist", false)),
        "armed": bool(_rig._input_armed), "menu": bool(_rig.menu_open),
        "alignment": _alignment_state(), "shots": int(_tool.shots_fired),
        "detached_mass_kg": float(_tool.total_detached_mass_kg), "detached_count": int(_tool.total_detached_count),
        "render_fps_monitor": Engine.get_frames_per_second(),
        "render_frames": Engine.get_process_frames(),
        "physics_process_monitor_s": Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)})
    if is_instance_valid(_rig.selected_target):
        state["selected_target_position"] = serial(_rig.selected_target.global_position)
        state["selected_target_velocity"] = serial(_rig.selected_target.linear_velocity)
    state.merge(_camera_state(camera))
    state.merge(_aim_state(camera))
    if not app.physical_arms.is_empty():
        state["mechanics"] = serial_mechanics(app.get_arm_physics_observation())
        state["arm_course"] = serial_mechanics(app.get_arm_course_observation())
    state["observer_sample_us"] = Time.get_ticks_usec() - begin
    samples.append(state)

func _after_render() -> void:
    if not enabled or not _bind_sources():
        return
    totals.render += 1
    if renders.size() >= STREAM_CAP:
        dropped.render += 1
        return
    var begin: int = Time.get_ticks_usec()
    var camera: Camera3D = _rig.get_camera()
    var state: Dictionary = _base()
    state["phase"] = "frame_post_draw"
    state["alignment"] = _alignment_state()
    state.merge(_camera_state(camera))
    state.merge(_aim_state(camera))
    state["observer_sample_us"] = Time.get_ticks_usec() - begin
    renders.append(state)

func _input(event: InputEvent) -> void:
    if not enabled:
        return
    _input_sequence += 1
    totals.input += 1
    if inputs.size() >= EVENT_CAP:
        dropped.input += 1
        return
    var state: Dictionary = {"sequence": _input_sequence, "engine_us": Time.get_ticks_usec(),
        "tick": Engine.get_physics_frames(), "process_frame": Engine.get_process_frames(),
        "class": event.get_class(), "device": event.device, "observer_marks_handled": false,
        "mouse_captured": Input.mouse_mode == Input.MOUSE_MODE_CAPTURED,
        "input_armed": bool(_rig._input_armed) if is_instance_valid(_rig) else false,
        "menu": bool(_rig.menu_open) if is_instance_valid(_rig) else false}
    if event is InputEventMouseMotion:
        state["relative"] = serial(event.relative)
        state["screen_relative"] = serial(event.screen_relative)
        state["position"] = serial(event.position)
    elif event is InputEventKey:
        state["physical_keycode"] = event.physical_keycode
        state["pressed"] = event.pressed
        state["echo"] = event.echo
    elif event is InputEventMouseButton:
        state["button"] = event.button_index
        state["pressed"] = event.pressed
    inputs.append(state)

func _shot_fired(receipt: Dictionary) -> void:
    totals.shot += 1
    if shots.size() >= EVENT_CAP:
        dropped.shot += 1
        return
    var state: Dictionary = _base()
    var impact: Variant = receipt.get("impact_position")
    var completed: bool = bool(receipt.get("hit", false)) and impact is Vector3
    state.merge({"phase": "tool_fired_signal", "observed_tick": Engine.get_physics_frames(),
        "observed_count_delta": 1, "shot_id": int(receipt.get("shot_id", _tool.shots_fired)),
        "hit": bool(receipt.get("hit", false)), "ray_hit": bool(receipt.get("ray_hit", false)),
        "reason": str(receipt.get("reason", "")), "mode": str(receipt.get("tool_mode", "")),
        "detached_count": int(receipt.get("detached_count", 0)),
        "detached_mass_kg": float(receipt.get("newly_excavated_mass_kg", receipt.get("detached_mass_kg", 0.0))),
        "firing_origin": serial(receipt.get("firing_origin", Vector3.ZERO)),
        "completed_impact": serial(receipt.get("impact_position")) if bool(receipt.get("hit", false)) else null,
        "completed_impact_projected": _project(_rig.get_camera(), impact) if completed else null,
        "receipt": serial(receipt)})
    state.merge(_aim_state(_rig.get_camera()))
    shots.append(state)

func _contact(body: Node, kind: String) -> void:
    totals.collision += 1
    if collisions.size() >= EVENT_CAP:
        dropped.collision += 1
        return
    var state: Dictionary = _base()
    state.merge({"kind": kind, "body_id": body.get_instance_id(), "body_name": str(body.name),
        "velocity": serial(_ship.linear_velocity), "angular_velocity": serial(_ship.angular_velocity),
        "contact_point": null, "contact_impulse": null,
        "scope": "existing body_entered/body_exited; no per-contact solver impulse"})
    collisions.append(state)

func _body_entered(body: Node) -> void:
    _contact(body, "body_entered")

func _body_exited(body: Node) -> void:
    _contact(body, "body_exited")

func _process(_delta: float) -> void:
    var now: int = Time.get_ticks_usec()
    if not enabled or now - _last_flush_us < 200000:
        return
    _last_flush_us = now
    _batch_sequence += 1
    var payload: Dictionary = {"schema": 2, "batch_sequence": _batch_sequence,
        "samples": samples, "renders": renders, "shots": shots,
        "collisions": collisions, "inputs": inputs, "clock_pairs": clocks,
        "totals": totals, "drops": dropped,
        "dropped_total": int(dropped.physics + dropped.render + dropped.shot + dropped.collision + dropped.input),
        "previous_transfer": _previous_transfer, "physics_hz_requested": Engine.physics_ticks_per_second, "physics_sample_stride": app.render_lab.telemetry_stride,
        "render_observation": "RenderingServer.frame_post_draw; not display scanout",
        "flush_engine_us": now, "simulation_s": session_simulation_s}
    var encode_start: int = Time.get_ticks_usec()
    var raw: String = JSON.stringify(payload)
    var encode_us: int = Time.get_ticks_usec() - encode_start
    var before: int = Time.get_ticks_usec()
    var browser_ms: float = float(_window.astromechaLabBatch(raw))
    var after: int = Time.get_ticks_usec()
    samples.clear()
    renders.clear()
    shots.clear()
    collisions.clear()
    inputs.clear()
    clocks.clear()
    clocks.append({"batch_sequence": _batch_sequence, "engine_before_us": before,
        "browser_ms": browser_ms, "engine_after_us": after})
    _previous_transfer = {"batch_sequence": _batch_sequence, "encode_us": encode_us,
        "bridge_us": after - before, "json_characters": raw.length()}
