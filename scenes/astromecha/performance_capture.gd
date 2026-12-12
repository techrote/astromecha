extends Node
## Optional wall-clock sampling. Fixed-fps/scripted results are explicitly labelled.

signal capture_saved(path: String, summary: Dictionary)
signal capture_failed(message: String)

const MAX_FRAMES: int = 36000
var active: bool = false
var app: Node
var samples: Array[Dictionary] = []
var last_summary: Dictionary = {}
var last_path: String = ""
var _last_us: int = 0
var _start_us: int = 0
var _capture_number: int = 0
var _context: Dictionary = {}
var _active_us: int = 0
var _paused_us: int = 0
var _pause_segments: int = 0
var _was_paused: bool = false
var output_directory: String = "user://captures"

func setup(application: Node) -> void:
    app = application
    process_mode = Node.PROCESS_MODE_ALWAYS

func start_capture(context: Dictionary = {}) -> void:
    if active:
        return
    samples.clear()
    _context = context.duplicate(true)
    _capture_number += 1
    _last_us = Time.get_ticks_usec()
    _start_us = _last_us
    _active_us = 0
    _paused_us = 0
    _was_paused = get_tree().paused
    _pause_segments = 1 if _was_paused else 0
    last_path = ""
    active = true
    print("ASTROMECHA_CAPTURE_STARTED ", ProjectSettings.globalize_path(output_directory))

func _process(delta: float) -> void:
    if not active or not is_instance_valid(app) or not is_instance_valid(app.field):
        return
    var now: int = Time.get_ticks_usec()
    var interval_us: int = now - _last_us
    _last_us = now
    if get_tree().paused:
        if not _was_paused:
            _pause_segments += 1
        _was_paused = true
        _paused_us += interval_us
        return
    if _was_paused:
        # The transition interval contains paused time; it is not a gameplay frame.
        _was_paused = false
        _paused_us += interval_us
        return
    _active_us += interval_us
    var elapsed: float = float(_active_us) / 1000000.0
    var frame_ms: float = float(interval_us) / 1000.0
    var stats: Dictionary = app.field.get_stats()
    samples.append({"elapsed_s": elapsed, "wall_frame_ms": frame_ms,
        "simulation_delta_ms": delta * 1000.0,
        "engine_process_ms": Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0,
        "physics_process_ms": Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0,
        "active_bodies": Performance.get_monitor(Performance.PHYSICS_3D_ACTIVE_OBJECTS),
        "collision_pairs": Performance.get_monitor(Performance.PHYSICS_3D_COLLISION_PAIRS),
        "draw_calls": Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
        "visible_objects": Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME),
        "primitives": Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),
        "memory_bytes": Performance.get_monitor(Performance.MEMORY_STATIC),
        "speed_m_s": app.ship.linear_velocity.length(),
        "asteroids": stats.get("asteroids", stats.get("asteroid_count", 0)),
        "fragments": stats.get("fragments", stats.get("fragment_count", 0)),
        "destruction_ms": stats.get("last_destruction_ms", 0.0)})
    if samples.size() >= MAX_FRAMES:
        stop_capture()

func stop_capture() -> Dictionary:
    if not active:
        return last_summary
    active = false
    var frames: Array[float] = []
    var physics: Array[float] = []
    var render_work: Array[float] = []
    for row: Dictionary in samples:
        # Startup and first sample are retained in CSV, excluded from steady summaries.
        if float(row.elapsed_s) >= 1.0:
            frames.append(float(row.wall_frame_ms))
            physics.append(float(row.physics_process_ms))
            render_work.append(float(row.engine_process_ms))
    var source: Dictionary = {"commit": "development_unselected", "dirty": true}
    if FileAccess.file_exists("res://astromecha-build.json"):
        var build_data: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://astromecha-build.json"))
        if build_data is Dictionary:
            source = build_data
    last_summary = {"schema": 2, "source": source, "sample_count": samples.size(),
        "duration_s": float(_active_us) / 1000000.0,
        "wall_duration_s": float(Time.get_ticks_usec() - _start_us) / 1000000.0,
        "excluded_pause_s": float(_paused_us) / 1000000.0, "pause_segments": _pause_segments,
        "frame_ms": _distribution(frames), "physics_process_ms": _distribution(physics),
        "engine_process_ms": _distribution(render_work), "warmup_excluded_s": 1.0,
        "clock": "wall_inter_frame_microseconds", "physics_monitor": "Godot TIME_PHYSICS_PROCESS",
        "engine": Engine.get_version_info(), "backend": PhysicsServer3D.get_class(),
        "display_server": DisplayServer.get_name(), "adapter": RenderingServer.get_video_adapter_name(),
        "os": OS.get_name(), "processor": OS.get_processor_name(),
        "viewport": str(get_viewport().get_visible_rect().size),
        "context": _context, "owner_hardware_acceptance": false,
        "final_field": app.field.get_stats(), "profile": app.selected_profile,
        "density": app.selected_density, "seed": app.field_seed}
    if OS.has_feature("web") and Engine.has_singleton("JavaScriptBridge"):
        var bridge: Object = Engine.get_singleton("JavaScriptBridge")
        var window: Variant = bridge.call("get_interface", "window")
        last_summary["browser"] = str(window.navigator.userAgent)
        last_summary["cross_origin_isolated"] = bool(window.crossOriginIsolated)
        last_summary["rapier_version"] = str(PhysicsServer3D.call("get_version"))
        last_summary["settings"] = app.rig.settings.duplicate(true)
    var directory: String = ProjectSettings.globalize_path(output_directory)
    var directory_status: Error = DirAccess.make_dir_recursive_absolute(directory)
    if directory_status != OK:
        return _save_failed("Cannot create capture folder: " + error_string(directory_status))
    var stem: String = "ASTROMECHA-%d-%02d" % [int(Time.get_unix_time_from_system()), _capture_number]
    var json_path: String = directory.path_join(stem + ".json")
    var csv_path: String = directory.path_join(stem + ".csv")
    var json_file := FileAccess.open(json_path + ".part", FileAccess.WRITE)
    if json_file == null:
        return _save_failed("Cannot open capture JSON: " + error_string(FileAccess.get_open_error()))
    var csv_file := FileAccess.open(csv_path + ".part", FileAccess.WRITE)
    if csv_file == null:
        json_file.close()
        DirAccess.remove_absolute(json_path + ".part")
        return _save_failed("Cannot open capture CSV: " + error_string(FileAccess.get_open_error()))
    if not samples.is_empty():
        var keys: Array = samples[0].keys()
        csv_file.store_csv_line(PackedStringArray(keys))
        for row: Dictionary in samples:
            var cells := PackedStringArray()
            for key: String in keys:
                cells.append(str(row[key]))
            csv_file.store_csv_line(cells)
    csv_file.flush()
    var csv_status: Error = csv_file.get_error()
    csv_file.close()
    last_summary["save_status"] = "SAVED"
    last_summary["files"] = {"json": json_path, "csv": csv_path}
    json_file.store_string(JSON.stringify(last_summary, "  ") + "\n")
    json_file.flush()
    var json_status: Error = json_file.get_error()
    json_file.close()
    if csv_status != OK or json_status != OK:
        DirAccess.remove_absolute(json_path + ".part")
        DirAccess.remove_absolute(csv_path + ".part")
        return _save_failed("Capture write failed: " + error_string(csv_status if csv_status != OK else json_status))
    var csv_move: Error = DirAccess.rename_absolute(csv_path + ".part", csv_path)
    var json_move: Error = DirAccess.rename_absolute(json_path + ".part", json_path)
    if csv_move != OK or json_move != OK:
        return _save_failed("Cannot finalize capture files: " + error_string(csv_move if csv_move != OK else json_move))
    last_path = json_path
    print("ASTROMECHA_CAPTURE_SAVED ", JSON.stringify({"path": last_path, "summary": last_summary}))
    capture_saved.emit(last_path, last_summary)
    return last_summary

func _save_failed(message: String) -> Dictionary:
    last_path = ""
    last_summary["save_status"] = "FAILED"
    last_summary["save_error"] = message
    print("ASTROMECHA_CAPTURE_FAILED ", message)
    capture_failed.emit(message)
    return last_summary

func _distribution(values: Array[float]) -> Dictionary:
    if values.is_empty():
        return {"count": 0}
    values.sort()
    var sum: float = 0.0
    for value: float in values:
        sum += value
    return {"count": values.size(), "p50": values[int((values.size() - 1) * 0.5)],
        "p95": values[int((values.size() - 1) * 0.95)],
        "p99": values[int((values.size() - 1) * 0.99)],
        "max": values[-1], "mean": sum / float(values.size())}

func _exit_tree() -> void:
    if active and is_instance_valid(app) and is_instance_valid(app.field):
        stop_capture()
