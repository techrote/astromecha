extends Node
## Native Control input probe: pointer motion and mouse down/up go through Window.push_input.
## Does not invoke pressed signals or the production intent adapter directly.
var app: Node3D
var rig: Node
var checks := 0
var failures: Array[String] = []

func run(existing_app: Node3D) -> void:
	app = existing_app
	_exercise.call_deferred()

func check(ok: bool, label: String, extra: Variant = null) -> void:
	checks += 1
	if not ok:
		failures.append(label)
	print("HARPOON_PANEL ", "PASS " if ok else "FAIL ", label, " ", extra)

func frames(count: int) -> void:
	for _i in range(count):
		await get_tree().process_frame

func ticks(count: int) -> void:
	for _i in range(count):
		await get_tree().physics_frame

func click_point(point: Vector2) -> void:
	var motion := InputEventMouseMotion.new()
	motion.position = point
	motion.global_position = point
	get_window().push_input(motion, true)
	var button := InputEventMouseButton.new()
	button.position = point
	button.global_position = point
	button.button_index = MOUSE_BUTTON_LEFT
	button.button_mask = MOUSE_BUTTON_MASK_LEFT
	button.pressed = true
	get_window().push_input(button, true)
	var up := button.duplicate() as InputEventMouseButton
	up.button_mask = 0
	up.pressed = false
	get_window().push_input(up, true)

func tap_escape() -> void:
	var event := InputEventKey.new()
	event.keycode = KEY_ESCAPE
	event.physical_keycode = KEY_ESCAPE
	event.pressed = true
	get_window().push_input(event, true)
	var up := event.duplicate() as InputEventKey
	up.pressed = false
	get_window().push_input(up, true)

func button(id: String) -> Button:
	return rig.mouse_flight_panel.buttons.get(id) as Button

func click(id: String) -> void:
	var control: Button = button(id)
	if is_instance_valid(control):
		click_point(control.get_global_rect().get_center())

func state() -> Dictionary:
	return app.harpoon.snapshot()

func nominate() -> Vector2:
	var course: Dictionary = app.get_arm_course_observation()
	var camera: Camera3D = rig.get_camera()
	var view_point: Vector2 = camera.unproject_position(course.surface_world_m)
	click_point(view_point)
	return view_point

func finish() -> void:
	print("HARPOON_PANEL_RESULT ", JSON.stringify({"backend": PhysicsServer3D.get_class(), "completed": checks, "failed": failures.size(), "passed": checks - failures.size(), "failures": failures}))
	get_tree().quit(int(not failures.is_empty()))

func _exercise() -> void:
	await ticks(12)
	app.request_arm_lab("landing")
	await ticks(25)
	rig = app.rig
	check(app.backend_valid and PhysicsServer3D.get_class() == "RapierPhysicsServer3D", "exact native backend")
	if not app.backend_valid or not is_instance_valid(app.harpoon):
		finish()
		return
	# This opens the same safe control sheet as the public CLI option, no direct arm action.
	rig._mouse_panel_set_enabled(true)
	await frames(8)
	var controls := ["rope_aim", "rope_hook", "rope_reel", "rope_pay", "arm", "cut", "console"]
	for id: String in controls:
		if not is_instance_valid(button(id)):
			check(false, "missing control " + id)
			finish()
			return
	check(not rig._mouse_panel_armed and button("rope_hook").disabled and button("rope_reel").disabled, "visible safe panel forbids hook and reel before arm")
	click("rope_hook")
	await ticks(2)
	check(not state().attached and float(state().panel_reel_seconds) == 0.0, "unarmed pointer click has no physical effect")
	click("arm")
	await ticks(2)
	check(rig._mouse_panel_armed and not rig.engine_management.engaged, "pointer Arm grants pilot without engine")
	var aim_before: int = rig._aim_revision
	var aimed: Vector2 = nominate()
	await ticks(2)
	check(rig._aim_revision > aim_before, "ordinary viewport click nominates target rather than a panel button", [aimed, rig.mouse_flight_panel.get_global_rect(), get_window().get_visible_rect()])
	click("rope_aim")
	await ticks(2)
	check(state().panel_aim_locked, "lock aim records clicked surface", state())
	click("rope_hook")
	await ticks(2)
	check(state().attached and int(state().target_id) == app.arm_course_target.get_instance_id() and int(state().cell_id) >= 0, "hook clicked native asteroid cell", state())
	if not state().attached:
		finish()
		return
	var start: float = state().length_m
	click("rope_pay")
	await ticks(12)
	var paid: float = state().length_m
	check(paid > start + 0.02 and float(state().panel_reel_seconds) > 0.0, "click Pay-out produces bounded native length increase", state())
	await ticks(200)
	var rest: float = state().length_m
	await ticks(12)
	check(float(state().panel_reel_seconds) == 0.0 and is_equal_approx(float(state().length_m), rest), "timed Pay-out expires without further pointer input", state())
	click("rope_reel")
	await ticks(6)
	check(float(state().length_m) < rest - 0.02 and float(state().panel_reel_seconds) > 0.0, "click Reel physically shortens rope", state())
	click("cut")
	await ticks(3)
	var cut_length: float = state().length_m
	check(not rig._mouse_panel_armed and not state().panel_aim_locked and float(state().panel_reel_seconds) == 0.0 and state().attached, "Cut safes commands and lock yet retains passive rope", state())
	await ticks(6)
	check(is_equal_approx(float(state().length_m), cut_length), "no sticky reel after Cut", state())
	click("arm")
	await ticks(2)
	click("rope_pay")
	await ticks(3)
	check(float(state().panel_reel_seconds) > 0.0, "re-arm can pay out again")
	rig.notification(NOTIFICATION_APPLICATION_FOCUS_OUT)
	await ticks(3)
	var blurred_length: float = state().length_m
	check(not rig._mouse_panel_armed and not state().panel_aim_locked and float(state().panel_reel_seconds) == 0.0 and state().attached, "focus invalidation stops payout without silent detach", state())
	await ticks(6)
	check(is_equal_approx(float(state().length_m), blurred_length), "no sticky payout after focus loss")
	click("arm")
	await ticks(2)
	click("rope_pay")
	await ticks(3)
	click("console")
	await frames(5)
	check(rig.menu_open and not rig.mouse_flight_panel.visible and not rig._mouse_panel_armed and float(state().panel_reel_seconds) == 0.0, "visible Console button safes running payout", state())
	tap_escape()
	await frames(5)
	check(not rig.menu_open and rig.mouse_flight_panel.visible and not rig._mouse_panel_armed and float(state().panel_reel_seconds) == 0.0, "menu exit with Escape remains safe", state())
	click("arm")
	await ticks(2)
	click("rope_hook")
	await ticks(2)
	check(not state().attached and float(state().tension_n) == 0.0 and str(state().reason) == "RELEASED", "Hook button while attached releases onto native coast", state())
	finish()
