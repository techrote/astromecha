extends SceneTree
## Rendered ordinary-application inspection, explicitly not human feel acceptance.

const MAIN = preload("res://scenes/astromecha/asteroid_run.tscn")
var directory: String = "user://render-preview"
var app: Node3D
var failures: int = 0

func _initialize() -> void:
    for argument: String in OS.get_cmdline_user_args():
        if argument.begins_with("--capture-directory="):
            directory = argument.trim_prefix("--capture-directory=")
    DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(directory))
    call_deferred("_run")

func _run() -> void:
    app = MAIN.instantiate()
    root.add_child(app)
    current_scene = app
    for tick in range(10):
        await physics_frame
    await _photograph("01-arrival.png")
    app.rig.set_automation_enabled(true)
    app.ship.submit_command({"sequence": 40000, "main_throttle": 1.0})
    for tick in range(70):
        await physics_frame
    await _photograph("02-main-propulsion.png")
    app.ship.submit_command({"sequence": 40001, "main_throttle": 0.0, "brake": true})
    for tick in range(240):
        await physics_frame
    app.rig.request_fire_at(Vector3(0.0, 0.0, -140.0))
    for tick in range(2):
        await physics_frame
    await _photograph("03-mounted-impact.png")
    for tick in range(90):
        await physics_frame
    await _photograph("04-fragments.png")
    app.rig._set_menu(true)
    for tick in range(3):
        await process_frame
    await _photograph("05-flight-console.png")
    app.rig._set_menu(false)
    if int(app.field.get_stats().fragments) < 1 or int(app.rig.tool.shots_fired) < 1:
        failures += 1
        push_error("Rendered mounted blast did not detach physical material")
    print("ASTROMECHA_RENDER_RESULT ", JSON.stringify({"backend_3d": PhysicsServer3D.get_class(),
        "checks": 6, "failures": failures,
        "display": DisplayServer.get_name(), "adapter": RenderingServer.get_video_adapter_name(),
        "field": app.field.get_stats(), "tool": app.rig.tool.get_status(),
        "evidence": "scripted_rendered_functional", "owner_hardware_acceptance": false}))
    app.queue_free()
    for frame in range(3):
        await process_frame
    quit(0 if failures == 0 else 1)

func _photograph(filename: String) -> void:
    await process_frame
    await RenderingServer.frame_post_draw
    var result: Error = root.get_texture().get_image().save_png(directory.path_join(filename))
    if result != OK:
        failures += 1
        push_error("Screenshot failed: " + filename)
        quit(2)
    print("ASTROMECHA_SCREENSHOT ", directory.path_join(filename))
