extends SceneTree
## Shared with the extracted native release through --astromecha-cumulative-smoke.
func _initialize() -> void:
    _run.call_deferred()

func _run() -> void:
    var app: Node3D = load("res://scenes/astromecha/asteroid_run.tscn").instantiate()
    root.add_child(app)
    var probe: Node = load("res://tests/astromecha/arms/cumulative_probe.gd").new()
    app.add_child(probe)
    probe.run(app)
