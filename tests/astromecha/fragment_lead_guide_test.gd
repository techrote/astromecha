extends SceneTree

const Guide = preload("res://presentation/astromecha/fragment_lead_guide.gd")
var checks := 0
var failures := 0


func _initialize() -> void:
	call_deferred("_run")


func check(label: String, ok: bool) -> void:
	checks += 1
	if not ok:
		failures += 1
		push_error(label)


func _run() -> void:
	var layer := CanvasLayer.new()
	var camera := Camera3D.new()
	camera.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	root.add_child(camera)
	camera.make_current()
	root.add_child(layer)
	layer.transform = Transform2D(0.0, Vector2(1.7, 1.35), 0.0, Vector2(25.0, 12.0))
	var guide := Guide.new()
	layer.add_child(guide)
	await process_frame
	check("HUD does not read mouse", guide.mouse_filter == Control.MOUSE_FILTER_IGNORE)
	for i in range(10):
		guide.sample(camera, 7, Vector3(i * 0.06, 0.0, -7.0), 1.0 / 60.0, false)
	check("opt-out leaves no guide", guide.projected_marker() == null)
	for i in range(3):
		guide.sample(camera, 7, Vector3(i * 0.06, 0.0, -7.0), 1.0 / 60.0, true)
	check("requires at least four fresh samples", guide.projected_marker() == null)
	for i in range(3, 10):
		guide.sample(camera, 7, Vector3(i * 0.06, 0.0, -7.0), 1.0 / 60.0, true)
	var actual: Variant = guide.projected_marker()
	var current := camera.unproject_position(Vector3(0.54, 0.0, -7.0))
	var raw_future := camera.unproject_position(Vector3(0.54 + 0.06 * 60.0 * 0.35, 0.0, -7.0))
	check("moving guide is ahead with finite damped lead", actual is Vector2 and actual.x > lerpf(current.x, raw_future.x, 0.5) and actual.x < raw_future.x and is_equal_approx(actual.y, current.y))
	if actual is Vector2:
		var canvas := guide.get_global_transform_with_canvas()
		check("translated scaled HUD conversion preserves exact viewport point", (canvas * (canvas.affine_inverse() * actual)).distance_to(actual) < 0.001)
	guide.sample(camera, 8, Vector3(0.54, 0.0, -7.0), 1.0 / 60.0, true)
	check("changing target clears velocity immediately", guide.projected_marker() == null)
	for i in range(8):
		guide.sample(camera, 8, Vector3(0.54, 0.0, -7.0), 1.0 / 60.0, true)
	check("stationary fragment has no marker", guide.projected_marker() == null)
	for i in range(8):
		camera.position.x = i * 0.10
		guide.sample(camera, 8, Vector3(0.54, 0.0, -7.0), 1.0 / 60.0, true)
	check("steady camera-only pan cannot show stationary fragment", guide.projected_marker() == null)
	camera.position = Vector3.ZERO
	for i in range(8):
		guide.sample(camera, 9, Vector3(i * 0.06, 0.0, -7.0), 1.0 / 60.0, true)
	check("back on a valid moving subject shows lead", guide.projected_marker() != null)
	guide.sample(camera, 9, Vector3(0.5, 0.0, 7.0), 1.0 / 60.0, true)
	check("behind camera clears", guide.projected_marker() == null)
	for i in range(8):
		guide.sample(camera, 9, Vector3(i * 0.06, 0.0, -7.0), 1.0 / 60.0, true)
	guide.sample(camera, 9, Vector3(0.5, 0.0, -7.0), 0.4, true)
	check("pause/frame gap clears", guide.projected_marker() == null)
	for i in range(8):
		guide.sample(camera, 10, Vector3(i * 0.06, 0.0, -7.0), 1.0 / 60.0, true)
	camera.rotate_y(deg_to_rad(18.0))
	camera.force_update_transform()
	await process_frame
	guide.sample(camera, 10, Vector3(0.48, 0.0, -7.0), 1.0 / 60.0, true)
	check("camera snap clears", guide.projected_marker() == null)
	camera.rotation = Vector3.ZERO
	for i in range(8):
		guide.sample(camera, 11, Vector3(i * 0.06, 0.0, -7.0), 1.0 / 60.0, true)
	guide.sample(camera, 11, Vector3(100.0, 0.0, -7.0), 1.0 / 60.0, true)
	check("outside viewport clears", guide.projected_marker() == null)
	guide.reset()
	check("explicit reset suppresses", guide.projected_marker() == null)
	print("FRAGMENT_LEAD_GUIDE_RESULT ", JSON.stringify({"backend": PhysicsServer3D.get_class(), "checks": checks, "failures": failures}))
	quit(0 if failures == 0 else 1)
