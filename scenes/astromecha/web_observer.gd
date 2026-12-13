extends Node
## Browser observation and platform focus safety; no physics authority or scripted gameplay control.
var app: Node
var elapsed: float = 0.0
var focus_epoch: int = 0
var laboratory: Node

func _ready() -> void:
    process_mode = Node.PROCESS_MODE_ALWAYS
    laboratory = preload("res://scenes/astromecha/lab_observer.gd").new()
    laboratory.app = app
    add_child(laboratory)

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
    var state: Dictionary = {
        "backend": PhysicsServer3D.get_class(), "rapier": str(PhysicsServer3D.call("get_version")),
        "engine": Engine.get_version_info().string, "scene": app.scene_file_path,
        "physics_tick": Engine.get_physics_frames(), "mode": ship.flight_mode,
        "speed": ship.linear_velocity.length(), "angular_speed": ship.angular_velocity.length(),
        "velocity": [ship.linear_velocity.x, ship.linear_velocity.y, ship.linear_velocity.z],
        "main_throttle": rig.last_command.get("main_throttle", 0.0),
        "brake": rig.last_command.get("brake", false), "centered": centered,
        "aim_cursor": [rig.aim_stick.x, rig.aim_stick.y], "camera_distance": rig.settings.camera_distance,
        "viewport": [camera.get_viewport().get_visible_rect().size.x, camera.get_viewport().get_visible_rect().size.y],
        "follow_hull": rig.settings.follow_hull, "camera_forward": [-camera.global_basis.z.x, -camera.global_basis.z.y, -camera.global_basis.z.z],
        "hull_forward": [-ship.global_basis.z.x, -ship.global_basis.z.y, -ship.global_basis.z.z],
        "position": [ship.global_position.x, ship.global_position.y, ship.global_position.z],
        "starfield": rig.settings.starfield, "paused": get_tree().paused, "menu": rig.menu_open,
        "focus_epoch": focus_epoch,
        "armed": rig._input_armed, "shots": rig.tool.shots_fired, "field": app.field.get_stats(),
        "capturing": app.capture.active, "capture_status": app.capture.last_summary.get("save_status", ""),
        "fps": Engine.get_frames_per_second(), "profile": app.selected_profile, "density": app.selected_density,
        "render_lab": app.render_lab.snapshot(), "render_engine_us": Time.get_ticks_usec(),
        "spawn_generation": app.spawn_generation,
        "mouse_captured": Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
    }
    # Low-frequency pilot decisions remain separate from high-rate measurement.
    if rig.has_method("get_alignment_observation"):
        state["alignment"] = laboratory.serial(rig.get_alignment_observation())
    if rig.has_method("get_settings_observation"):
        state["settings_observation"] = laboratory.serial(rig.get_settings_observation())
        state["menu_controls"] = state["settings_observation"]
    elif is_instance_valid(rig.hud) and rig.hud.has_method("get_settings_observation"):
        state["settings_observation"] = laboratory.serial(rig.hud.get_settings_observation())
        state["menu_controls"] = state["settings_observation"]
    state["settings"] = laboratory.serial(rig.get_effective_settings())
    state["propulsion_management"] = laboratory.serial(rig.get_propulsion_observation())
    state["requested_translation"] = laboratory.serial(rig.last_command.get("translation", Vector3.ZERO))
    state["requested_rotation"] = laboratory.serial(rig.last_command.get("rotation", Vector3.ZERO))
    var status: Dictionary = rig.get_status()
    state["target_range_m"] = status.get("target_distance_m", null)
    state["target_closing_speed_m_s"] = status.get("closing_speed_m_s", null)
    if is_instance_valid(rig.selected_target):
        var target_offset: Vector3 = rig.selected_target.global_position - ship.global_position
        var relative_velocity: Vector3 = ship.linear_velocity - rig.selected_target.linear_velocity
        var radial: Vector3 = target_offset.normalized()
        state["selected_target_position"] = laboratory.serial(rig.selected_target.global_position)
        state["target_center_range_m"] = target_offset.length()
        state["target_hull_angle_deg"] = rad_to_deg((-ship.global_basis.z).angle_to(radial))
        state["target_local_offset"] = laboratory.serial(ship.global_basis.orthonormalized().transposed() * target_offset)
        state["target_relative_radial_speed_m_s"] = relative_velocity.dot(radial)
        state["target_relative_tangential_speed_m_s"] = (relative_velocity - radial * relative_velocity.dot(radial)).length()
    if is_instance_valid(app.arm_controls):
        state["arms"] = laboratory.serial_mechanics(app.arm_controls.snapshot())
        state["arm_course"] = laboratory.serial_mechanics(app.get_arm_course_observation())
        if not app.physical_arms.is_empty():
            state["arm_assembly"] = laboratory.serial_mechanics(app.get_arm_assembly_observation())
    var controller: Variant = rig.get("camera_controller") if "camera_controller" in rig else null
    if is_instance_valid(controller) and controller.has_method("get_observation"):
        state["camera"] = laboratory.serial(controller.get_observation())
    state["lab_enabled"] = laboratory.enabled
    state["lab_totals"] = laboratory.totals
    window.astromechaTelemetry(JSON.stringify(state))
    if app.render_lab.measuring:
        window.astromechaRenderBatch(JSON.stringify(app.render_lab.take_batch()))
