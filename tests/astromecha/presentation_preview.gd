extends SceneTree
## Render the actual application's player experience, including real scrollable
## settings and a three-quarter view of the replaceable machinery placeholder.

const MAIN = preload("res://scenes/astromecha/asteroid_run.tscn")
var directory: String = "user://presentation-preview"
var app: Node3D

func _initialize() -> void:
	for argument in OS.get_cmdline_user_args():
		if argument.begins_with("--capture-directory="):
			directory = argument.trim_prefix("--capture-directory=")
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(directory))
	call_deferred("_run")

func _run() -> void:
	app = MAIN.instantiate()
	root.add_child(app)
	current_scene = app
	for tick in range(12):
		await physics_frame
	app.rig.set_automation_enabled(true)
	await _photograph("01-refined-arrival.png")
	app.rig._freelook = true
	app.rig.camera_controller.orbit(Vector2(-2.45 / 0.003, -0.18 / 0.003))
	app.rig.settings.camera_distance = 18.0
	for tick in range(60):
		await physics_frame
	await _photograph("02-mecha-three-quarter.png")
	app.rig._freelook = false
	app.rig._request_camera_recenter()
	app.rig.settings.camera_distance = 24.0
	for tick in range(180):
		await physics_frame
	app.rig.hud.help_visible = true
	await _photograph("03-controls-reference.png")
	app.rig.hud.help_visible = false
	app.rig._set_menu(true)
	for frame in range(5):
		await process_frame
	await _photograph("04-flight-console-top.png")
	app.rig.hud._menu_scroll.scroll_vertical = 100000
	for frame in range(5):
		await process_frame
	await _photograph("05-flight-console-lower.png")
	app.rig._set_menu(false)
	app.ship.submit_command({"sequence": 9999, "main_throttle": 0.0, "brake": true})
	app.rig.request_fire_at(Vector3(0, 0, -140))
	for tick in range(2):
		await physics_frame
	await _photograph("06-mounted-primary.png")
	for tick in range(180):
		await physics_frame
	await _photograph("07-physical-fragment.png")
	print("ASTROMECHA_PRESENTATION_RENDER_RESULT " + JSON.stringify({"backend": PhysicsServer3D.get_class(),
		"adapter": RenderingServer.get_video_adapter_name(), "display": DisplayServer.get_name(),
		"tool": app.rig.tool.get_status(), "owner_acceptance": false}))
	app.queue_free()
	for frame in range(3):
		await process_frame
	quit(0)

func _photograph(filename: String) -> void:
	await process_frame
	await RenderingServer.frame_post_draw
	var result: Error = root.get_texture().get_image().save_png(directory.path_join(filename))
	if result != OK:
		push_error("Presentation screenshot failed: " + filename)
		quit(2)
	print("ASTROMECHA_SCREENSHOT " + directory.path_join(filename))
