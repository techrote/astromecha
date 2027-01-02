extends SceneTree
const SCENE = preload("res://scenes/astromecha/asteroid_run.tscn")
const PROBE = preload("res://tests/astromecha/fragment_timing_probe.gd")
func _initialize() -> void:
	run.call_deferred()
func run() -> void:
	var app := SCENE.instantiate()
	root.add_child(app)
	current_scene = app
	var probe := PROBE.new()
	app.add_child(probe)
	probe.run(app)
