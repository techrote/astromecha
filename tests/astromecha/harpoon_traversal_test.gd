extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var scene: PackedScene = load("res://scenes/astromecha/asteroid_run.tscn")
	var application: Node3D = scene.instantiate()
	root.add_child(application)
	current_scene = application
	var probe: Node = load("res://tests/astromecha/harpoon_traversal_probe.gd").new()
	application.add_child(probe)
	probe.run(application)
