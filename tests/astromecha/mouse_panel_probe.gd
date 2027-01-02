extends SceneTree

var notes: Array[String] = []
var checks: int = 0

func check(ok: bool, label: String) -> void:
	checks += 1
	if not ok:
		notes.append(label)

func ticks(n: int) -> void:
	for i: int in range(n):
		await physics_frame

func click(rig: Node, action: String) -> void:
	rig.mouse_flight_panel.buttons[action].pressed.emit()

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var app: Node = load("res://scenes/astromecha/asteroid_run.tscn").instantiate()
	root.add_child(app)
	for i: int in range(200):
		if is_instance_valid(app.rig) and is_instance_valid(app.rig.mouse_flight_panel):
			break
		await process_frame
	if not is_instance_valid(app.rig) or not is_instance_valid(app.rig.mouse_flight_panel):
		printerr("MOUSE_PANEL_PROBE: missing application panel")
		quit(2)
		return
	var rig: Node = app.rig
	var ship: RigidBody3D = app.ship
	check(not rig._mouse_panel_enabled and not rig.mouse_flight_panel.visible, "normal flight defaults unchanged")
	rig._set_menu(true)
	rig.hud.action_requested.emit("mouse_flight_panel", true)
	await ticks(4)
	check(rig.mouse_flight_panel.visible and not rig._mouse_panel_armed and not rig.menu_open, "console opens safe panel")
	click(rig, "toggle")
	check(not rig.engine_management.engaged, "disarmed toggle refused")
	click(rig, "arm")
	check(rig._mouse_panel_armed and not rig.engine_management.engaged, "arm does not burn")
	var start_setpoint: float = rig.engine_management.setpoint
	click(rig, "more")
	check(is_equal_approx(rig.engine_management.setpoint, start_setpoint + 0.025), "2.5% setpoint step")
	click(rig, "less")
	check(is_equal_approx(rig.engine_management.setpoint, start_setpoint), "setpoint restores")
	click(rig, "toggle")
	await ticks(18)
	check(rig.engine_management.engaged and float(rig.last_command.main_throttle) > 0.0
		and ship.linear_velocity.length() > 0.01, "engine latch moves actual Rapier body")
	click(rig, "toggle")
	await ticks(2)
	check(not rig.engine_management.engaged and float(rig.last_command.main_throttle) == 0.0, "second toggle cuts command")
	click(rig, "starboard")
	click(rig, "up")
	await ticks(5)
	var translation: Vector3 = rig.last_command.translation
	check(translation.x > 0.0 and translation.y > 0.0, "independent lateral and vertical pulses combine")
	await ticks(50)
	translation = rig.last_command.translation
	check(translation.is_zero_approx(), "pulse ends without release event")
	click(rig, "yaw_left")
	await ticks(3)
	var rotation: Vector3 = rig.last_command.rotation
	check(rotation.y > 0.0, "yaw pulse uses standard attitude command")
	rig._pending_fire = true
	rig._handle_focus_loss()
	check(not rig._mouse_panel_armed and not rig._pending_fire and not rig.engine_management.engaged,
		"blur clears arm, cut and fire")
	check((rig.last_command.rotation as Vector3).is_zero_approx(), "blur clears rotational intent")
	click(rig, "arm")
	click(rig, "starboard")
	click(rig, "console")
	check(rig.menu_open and not rig.mouse_flight_panel.visible and not rig._mouse_panel_armed, "console hides and safes")
	rig._set_menu(false)
	await ticks(3)
	check(rig.mouse_flight_panel.visible and not rig._mouse_panel_armed
		and (rig.last_command.translation as Vector3).is_zero_approx(), "resume stays safe, no old pulse")
	click(rig, "off")
	check(not rig._mouse_panel_enabled and not rig.mouse_flight_panel.visible and rig.menu_open, "back to keyboard through safe console")
	print("MOUSE_PANEL_PROBE ", JSON.stringify({"ok": notes.is_empty(), "checks":checks,"failures":notes,
		"backend":PhysicsServer3D.get_class()}))
	quit(0 if notes.is_empty() else 1)
