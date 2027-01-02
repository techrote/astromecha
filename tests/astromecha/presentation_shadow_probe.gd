extends SceneTree
## Isolated render diagnosis. Geometry and physical state are held identical;
## only the existing application's key-light shadow parameters change.

const MAIN = preload("res://scenes/astromecha/asteroid_run.tscn")
var directory: String = "user://shadow-probe"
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
	app.rig.set_process(false)
	app.rig.hud.visible = false
	paused = true
	var camera: Camera3D = app.rig.get_camera()
	# Presentation-only inspection viewpoint. No physical body is repositioned.
	camera.global_position = Vector3(0.0, 8.0, -60.0)
	camera.look_at(Vector3(0.0, 0.0, -140.0), Vector3.UP)
	var key: DirectionalLight3D = app.get_node("WarmDistantSun")
	var original_bias: float = key.shadow_bias
	var original_normal_bias: float = key.shadow_normal_bias
	await _photograph("01-current-shadow.png")
	key.shadow_enabled = false
	await _photograph("02-shadow-disabled.png")
	key.shadow_enabled = true
	key.shadow_bias = 0.12
	await _photograph("03-shadow-bias-012.png")
	key.shadow_bias = 0.22
	await _photograph("04-shadow-bias-022.png")
	key.shadow_bias = original_bias
	key.shadow_normal_bias = original_normal_bias * 1.5
	await _photograph("05-normal-bias-150pct.png")
	print("ASTROMECHA_SHADOW_PROBE " + JSON.stringify({"backend": PhysicsServer3D.get_class(),
		"adapter": RenderingServer.get_video_adapter_name(), "original_bias": original_bias,
		"original_normal_bias": original_normal_bias, "physical_state_frozen": true,
		"camera_position": camera.global_position, "parent_settings_modified": false}))
	paused = false
	app.queue_free()
	for frame in range(3):
		await process_frame
	quit(0)

func _photograph(filename: String) -> void:
	for frame in range(4):
		await process_frame
	await RenderingServer.frame_post_draw
	var result: Error = root.get_texture().get_image().save_png(directory.path_join(filename))
	if result != OK:
		push_error("Shadow diagnostic capture failed: " + filename)
		quit(2)
	print("ASTROMECHA_SCREENSHOT " + directory.path_join(filename))
