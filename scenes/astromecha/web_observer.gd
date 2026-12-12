extends Node
## Browser observation and platform focus safety; no physics authority or scripted gameplay control.
var app: Node
var elapsed: float = 0.0
var focus_epoch: int = 0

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
        "audio_stream_active": rig.machinery_audio.playing and rig.machinery_audio._playback != null,
        "audio_generated_frames": rig.machinery_audio.generated_frames,
        "audio_peak_db": AudioServer.get_bus_peak_volume_left_db(0, 0),
        "mouse_captured": Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
    }))
