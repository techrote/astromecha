extends SceneTree
## Source/editor entry for the shared full-budget native stress probe.
## Exported applications invoke the same Node via --astromecha-stress.

const PROBE = preload("res://tests/astromecha/asteroid_stress_probe.gd")

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var probe = PROBE.new()
	root.add_child(probe)
	probe.run()
