extends Node
## Runs inside the actual ordinary main scene of the extracted application.

var checks: Array[Dictionary] = []
var failures: int = 0
var app: Node3D

func run(application: Node3D) -> void:
    app = application
    _exercise.call_deferred()

func _check(label: String, condition: bool, measured: Variant = null) -> void:
    checks.append({"case": label, "pass": condition, "measured": measured})
    if not condition:
        failures += 1
        push_error("ASTROMECHA exported-main: " + label + " / " + str(measured))

func _key(code: Key, pressed: bool) -> void:
    var event := InputEventKey.new()
    event.keycode = code
    event.physical_keycode = code
    event.pressed = pressed
    Input.parse_input_event(event)
    Input.flush_buffered_events()

func _ticks(count: int) -> void:
    for tick in range(count):
        await get_tree().physics_frame

func _exercise() -> void:
    await _ticks(8)
    _check("ordinary asteroid scene initialized", app.scene_file_path == "res://scenes/astromecha/asteroid_run.tscn", app.scene_file_path)
    _check("actual Rapier3D authority", PhysicsServer3D.get_class() == "RapierPhysicsServer3D", PhysicsServer3D.get_class())
    _check("pinned native version", str(PhysicsServer3D.call("get_version")) == "0.36.1")
    _check("heavy default is fourteen tonnes", absf(app.ship.mass - 14000.0) < 0.1, app.ship.mass)
    _check("ordinary camera and HUD mounted", app.rig.get_camera() is Camera3D and app.rig.hud is Control)
    _check("curated field physically present", int(app.field.get_stats().asteroids) >= 14, app.field.get_stats().asteroids)
    _check("initial body is unpowered", app.ship.linear_velocity.length() < 0.01, app.ship.linear_velocity)
    _key(KEY_1, true)
    _key(KEY_1, false)
    _key(KEY_SHIFT, true)
    await _ticks(45)
    _check("physical keyboard reaches inertial mode", app.ship.flight_mode == "manual", app.ship.flight_mode)
    _check("actual Shift input requests main engines", float(app.rig.last_command.main_throttle) > 0.99)
    _check("finite main propulsion accelerates vehicle", -app.ship.linear_velocity.z > 1.0, app.ship.linear_velocity)
    _key(KEY_SHIFT, false)
    await _ticks(90)
    var coast_velocity: Vector3 = app.ship.linear_velocity
    await _ticks(90)
    _check("release preserves unpowered inertia", app.ship.linear_velocity.distance_to(coast_velocity) < 0.005, app.ship.linear_velocity.distance_to(coast_velocity))
    _key(KEY_B, true)
    await _ticks(300)
    _key(KEY_B, false)
    _check("B brakes through finite available thrust", app.ship.linear_velocity.length() < 0.16, app.ship.linear_velocity.length())
    _key(KEY_2, true)
    _key(KEY_2, false)
    await _ticks(2)
    _check("assistance remains accessible", app.ship.flight_mode == "assisted")
    app.rig.set_automation_enabled(true)
    app.ship.submit_command({"sequence": 20000, "brake": true, "main_throttle": 0.0})
    var mass_before: float = float(app.field.get_stats().represented_mass_kg)
    app.rig.request_fire_at(Vector3(0.0, 0.0, -140.0))
    await _ticks(5)
    var receipt: Dictionary = app.rig.tool.last_receipt
    _check("mounted tool fires in ordinary application", app.rig.tool.shots_fired == 1, app.rig.tool.shots_fired)
    _check("mounted ray hits actual asteroid", bool(receipt.get("hit", false)), receipt.get("reason"))
    _check("asteroid material really detaches", int(receipt.get("detached_count", 0)) > 0, receipt.get("detached_count", 0))
    _check("tool applies a physical shooter reaction", app.ship.angular_velocity.length() > 0.005, app.ship.angular_velocity)
    var fragment: RigidBody3D
    if not app.field.fragments.is_empty():
        fragment = app.field.fragments[0]
    var initial_fragment_position: Vector3 = fragment.global_position if is_instance_valid(fragment) else Vector3.ZERO
    await _ticks(180)
    _check("detached body remains consequential", is_instance_valid(fragment) and fragment.global_position.distance_to(initial_fragment_position) > 0.2)
    var mass_after: float = float(app.field.get_stats().represented_mass_kg)
    _check("material mass retained after fracture", absf(mass_after - mass_before) / maxf(mass_before, 1.0) < 0.00001, mass_after - mass_before)
    app.rig.set_automation_enabled(false)
    _key(KEY_ESCAPE, true)
    _key(KEY_ESCAPE, false)
    for frame in range(3):
        await get_tree().process_frame
    _check("actual Escape opens accessible settings", get_tree().paused and app.rig.menu_open)
    _key(KEY_ESCAPE, true)
    _key(KEY_ESCAPE, false)
    await _ticks(3)
    _check("actual Escape returns control", not get_tree().paused and not app.rig.menu_open)
    _key(KEY_F9, true)
    _key(KEY_F9, false)
    for frame in range(8):
        await get_tree().process_frame
    _check("F9 starts actual timing capture", app.capture.active and app.rig.capturing)
    _key(KEY_ESCAPE, true)
    _key(KEY_ESCAPE, false)
    for frame in range(3):
        await get_tree().process_frame
    var paused_samples: int = app.capture.samples.size()
    for frame in range(5):
        await get_tree().process_frame
    _check("paused menu frames are excluded from gameplay timing", app.capture.samples.size() == paused_samples and app.capture._paused_us > 0)
    _key(KEY_ESCAPE, true)
    _key(KEY_ESCAPE, false)
    for frame in range(5):
        await get_tree().process_frame
    _key(KEY_F9, true)
    _key(KEY_F9, false)
    _check("timing capture writes actual JSON and CSV", app.capture.last_summary.get("save_status") == "SAVED" and FileAccess.file_exists(app.capture.last_path) and FileAccess.file_exists(str(app.capture.last_summary.get("files", {}).get("csv", ""))))
    _check("saving synchronizes capture HUD state", not app.capture.active and not app.rig.capturing)
    var blocker_path: String = "user://astromecha-qualification-write-blocker"
    var blocker := FileAccess.open(blocker_path, FileAccess.WRITE)
    if blocker != null:
        blocker.store_string("Qualification deliberately uses a file where a directory is required.")
        blocker.close()
    app.capture.output_directory = blocker_path
    app._set_capture(true)
    await get_tree().process_frame
    app._set_capture(false)
    _check("capture write failure is reported truthfully", app.capture.last_summary.get("save_status") == "FAILED" and app.capture.last_path.is_empty() and not app.rig.capturing)
    app.capture.output_directory = "user://captures"
    DirAccess.remove_absolute(ProjectSettings.globalize_path(blocker_path))
    var result: Dictionary = {"suite": "exported-main", "checks": checks.size(), "failures": failures,
        "cases": checks, "is_exported": not OS.has_feature("editor"), "main_scene": app.scene_file_path,
        "backend_3d": PhysicsServer3D.get_class(), "rapier": str(PhysicsServer3D.call("get_version")),
        "engine": Engine.get_version_info().string, "field": app.field.get_stats(),
        "evidence": "actual_extracted_main_scene_scripted_inputs", "owner_acceptance": false}
    print("ASTROMECHA_EXPORTED_RESULT ", JSON.stringify(result))
    get_tree().quit(0 if failures == 0 else 1)
