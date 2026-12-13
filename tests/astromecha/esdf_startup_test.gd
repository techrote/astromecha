extends SceneTree
## Real default application starts after persisted owner mode choices.
## Run without --esdf-controls: a forced preset masks this regression.

var checks: Array[Dictionary] = []
var failures: int = 0
var observations: Array[Dictionary] = []

func _initialize() -> void:
	_run.call_deferred()

func check(label: String, passed: bool, measured: Variant = null) -> void:
	checks.append({"case": label, "pass": passed, "measured": measured})
	if not passed:
		failures += 1
		push_error("ASTROMECHA_ESDF_STARTUP " + label + " / " + str(measured))

func _run() -> void:
	check("authenticated Rapier3D", PhysicsServer3D.get_class() == "RapierPhysicsServer3D")
	var arguments: PackedStringArray = OS.get_cmdline_user_args()
	check("ordinary launch has no preset override", not arguments.has("--esdf-controls") and not arguments.has("--legacy-controls") and not arguments.has("--astromecha-smoke"))
	var path: String = "user://astromecha_controls-esdf-001.cfg"
	var existed: bool = FileAccess.file_exists(path)
	var original: PackedByteArray = FileAccess.get_file_as_bytes(path) if existed else PackedByteArray()
	for previous: String in ["assisted", "manual", "precision"]:
		var config := ConfigFile.new()
		config.set_value("flight", "controls_revision", 5)
		config.set_value("flight", "control_preset", "esdf")
		config.set_value("flight", "translation_assist", previous in ["assisted", "precision"])
		config.set_value("flight", "rotation_assist", previous != "manual")
		check(previous + " persisted mode fixture saved", config.save(path) == OK)
		var app: Node = load("res://scenes/astromecha/asteroid_run.tscn").instantiate()
		root.add_child(app)
		for tick: int in range(20):
			await physics_frame
		var rig: Node = app.rig
		var row: Dictionary = {"previous_mode": previous, "mode": rig.mode,
			"preset": rig.settings.control_preset,
			"translation_assist": rig.settings.translation_assist,
			"rotation_assist": rig.settings.rotation_assist,
			"command": rig.last_command.duplicate(true),
			"main": rig.engine_management.observation()}
		observations.append(row)
		check(previous + " restart names initial ESDF Acro", row.preset == "esdf" and row.mode == "acro", row)
		check(previous + " restart commands inertial translation and angular-rate assistance", not bool(row.translation_assist) and bool(row.rotation_assist) and not bool(row.command.translation_assist) and bool(row.command.rotation_assist), row)
		check(previous + " restart requires deliberate main engagement", not bool(row.main.engaged) and float(row.command.main_throttle) == 0.0, row.main)
		app.queue_free()
		await process_frame
	if existed:
		var file := FileAccess.open(path, FileAccess.WRITE)
		if file != null:
			file.store_buffer(original)
			file.close()
		else:
			check("original settings restored", false)
	else:
		DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	print("ASTROMECHA_ESDF_STARTUP_RESULT ", JSON.stringify({"backend": PhysicsServer3D.get_class(), "checks": checks, "failures": failures, "observations": observations}))
	quit(0 if failures == 0 else 1)
