extends SceneTree

const SCENE = preload("res://scenes/astromecha/asteroid_run.tscn")
var app: Node3D
var checks := 0
var failed := 0

func _initialize() -> void:
	run.call_deferred()

func check(what: String, ok: bool) -> void:
	checks += 1
	failed += int(not ok)
	print("HELD_TOGGLE ", "PASS " if ok else "FAIL ", what)

func ticks(n: int) -> void:
	for i in range(n):
		await physics_frame

func key(code: Key, pressed: bool, echo := false) -> void:
	var e := InputEventKey.new()
	e.physical_keycode = code
	e.keycode = code
	e.pressed = pressed
	e.echo = echo
	Input.parse_input_event(e)
	Input.flush_buffered_events()

func tap(code: Key) -> void:
	key(code, true)
	key(code, false)

func run() -> void:
	app = SCENE.instantiate()
	root.add_child(app)
	current_scene = app
	await ticks(20)
	var rig: Node3D = app.rig
	check("default is hold-to-move", not rig.settings.keyboard_toggle_hold)
	tap(KEY_F)
	await ticks(3)
	check("default released translation produces neutral request", absf(rig.last_command.translation.x) < 0.01)
	rig._on_console_action("keyboard_toggle_hold", true)
	await ticks(3)
	tap(KEY_F)
	await ticks(3)
	check("lateral tap survives physical release with real game command", rig.last_command.translation.x > 0.9)
	key(KEY_F, true, true)
	key(KEY_F, false)
	await ticks(3)
	check("autorepeat does not flip latch", rig.last_command.translation.x > 0.9)
	tap(KEY_F)
	await ticks(3)
	check("second tap returns yaw/translation demand to neutral", absf(rig.last_command.translation.x) < 0.01)
	tap(KEY_V)
	await ticks(3)
	check("pitch tap survives physical release", absf(rig.last_command.rotation.x) > 0.9)
	tap(KEY_X)
	await ticks(3)
	check("X clears rotation latch", rig._latched_keys.is_empty())
	tap(KEY_SPACE)
	await ticks(3)
	check("vertical key latches", rig.last_command.translation.y > 0.9)
	tap(KEY_ESCAPE)
	await process_frame
	tap(KEY_ESCAPE)
	await ticks(3)
	check("pause and resume do not restore movement", rig._latched_keys.is_empty() and rig.last_command.translation.length() < 0.01)
	tap(KEY_F)
	await ticks(3)
	rig.notification(NOTIFICATION_APPLICATION_FOCUS_OUT)
	await ticks(4)
	check("focus loss clears movement latch", rig._latched_keys.is_empty() and rig.last_command.translation.length() < 0.01)
	var body: RigidBody3D
	for rock in app.field.bodies:
		if rock.asteroid_id == "near_port":
			body = rock
			break
	if is_instance_valid(body):
		var camera: Camera3D = rig.get_camera()
		rig._accumulate_mouse_motion((camera.unproject_position(body.global_position) - rig._aim_screen()) / float(rig.settings.mouse_sensitivity))
	await ticks(3)
	tap(KEY_COMMA)
	await ticks(3)
	var length: float = app.harpoon.snapshot().length_m
	tap(KEY_PERIOD)
	await ticks(8)
	check("real starter rock reels on a period tap", app.harpoon.snapshot().attached and app.harpoon.snapshot().length_m < length - 0.4)
	tap(KEY_PERIOD)
	await ticks(4)
	length = app.harpoon.snapshot().length_m
	await ticks(10)
	check("second period tap stops winch", absf(app.harpoon.snapshot().length_m - length) < 0.001)
	tap(KEY_SLASH)
	await ticks(8)
	check("slash taps pay out", app.harpoon.snapshot().length_m > length + 0.6)
	rig._on_console_action("keyboard_toggle_hold", false)
	await ticks(4)
	length = app.harpoon.snapshot().length_m
	await ticks(7)
	check("disable wipes all stored key and reel requests", rig._latched_keys.is_empty() and absf(app.harpoon.snapshot().length_m - length) < 0.001)
	tap(KEY_COMMA)
	await ticks(3)
	check("comma remains one-shot release", not app.harpoon.snapshot().attached)
	print("HELD_TOGGLE_RESULT ", JSON.stringify({"backend": PhysicsServer3D.get_class(), "checks": checks, "failures": failed}))
	quit(int(failed > 0))
