extends Node3D
## Input and presentation authority, deliberately separate from physical movement.
## Nothing here writes spacecraft transform, orientation or velocity.

signal reset_requested(density: String)
signal profile_requested(profile_id: String)
signal capture_requested(enabled: bool)
signal tool_fired(receipt: Dictionary)

const VISUAL = preload("res://presentation/astromecha/mecha_visual.gd")
const HUD = preload("res://presentation/astromecha/flight_hud.gd")
const TOOL = preload("res://presentation/astromecha/blast_tool.gd")
const AUDIO = preload("res://presentation/astromecha/flight_audio.gd")
const DEFAULTS: Dictionary = {
	"invert_y": false, "mouse_sensitivity": 1.0, "follow_hull": false,
	"controller_deadzone": 0.14, "controller_curve": 1.55, "controller_invert_y": false,
	"translation_assist": true, "rotation_assist": true,
	"assist_strength": 1.0, "precision_scale": 0.24,
	"camera_distance": 24.0, "orbit_sensitivity": 1.0,
	"audio_level": 0.65, "landmark_markers": true, "translation_frame": "camera",
	"responsive_rotation": true, "starfield": false, "wheel_throttle": false,
}

var ship: RigidBody3D
var field: Node3D
var artwork: Node3D
var tool: Node3D
var hud: Control
var camera: Camera3D
var machinery_audio: AudioStreamPlayer
var settings: Dictionary = DEFAULTS.duplicate(true)
var mode: String = "assisted"
var main_throttle: float = 0.0
var capturing: bool = false
var menu_open: bool = false
var automation_enabled: bool = false
var aim_stick: Vector2 = Vector2.ZERO
var selected_target: RigidBody3D
var reference_assist: bool = false
var last_command: Dictionary = {}
var last_command_receipt: Dictionary = {}
var _initialized: bool = false
var _sequence: int = 0
var _orbit_yaw: float = 0.0
var _orbit_pitch: float = 0.0
var _freelook: bool = false
var _camera_initialized: bool = false
var _camera_blocked: bool = false
var _camera_reference_basis: Basis = Basis.IDENTITY
var _recovery_camera: bool = false
var _frame_ms: float = 16.67
var _pending_fire: bool = false
var _initial_target_pending: bool = true
var _save_due: float = -1.0
var _last_notice_shot: int = -1
var _last_status: Dictionary = {}
var _input_armed: bool = true
var _main_inhibited: bool = false
var _camera_recenter_pending: bool = false
var _camera_recenter_goal: Basis = Basis.IDENTITY
var _camera_arm_length: float = 0.0

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT and _initialized and not automation_enabled:
		_handle_focus_loss.call_deferred()

func _handle_focus_loss() -> void:
	main_throttle = 0.0
	_reset_steering()
	_pending_fire = false
	_freelook = false
	_input_armed = false
	_main_inhibited = true
	if is_instance_valid(tool):
		tool.aim_override_enabled = false
	if DisplayServer.get_name() != "headless" and not menu_open:
		_set_menu(true)
		notify("Window focus lost. Release flight controls, then resume.", 6.0)

func _ready() -> void:
	name = "PlayerRig"
	process_mode = Node.PROCESS_MODE_ALWAYS
	process_physics_priority = 0
	if is_instance_valid(ship) and not _initialized:
		_finish_setup()

func setup(body: RigidBody3D, asteroid_field: Node3D) -> void:
	ship = body
	field = asteroid_field
	if is_inside_tree():
		_finish_setup()

func _finish_setup() -> void:
	if _initialized:
		return
	_initialized = true
	_load_settings()
	artwork = VISUAL.new()
	ship.add_child(artwork)
	artwork.build()
	camera = Camera3D.new()
	camera.name = "ChaseCamera"
	camera.fov = 64.0
	camera.near = 0.18
	camera.far = 5000.0
	camera.current = true
	camera.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(camera)
	tool = TOOL.new()
	tool.process_mode = Node.PROCESS_MODE_PAUSABLE
	add_child(tool)
	tool.setup(ship, field, artwork)
	tool.fired.connect(_on_tool_fired)
	machinery_audio = AUDIO.new()
	add_child(machinery_audio)
	machinery_audio.master_level = float(settings.audio_level)
	var canvas := CanvasLayer.new()
	canvas.name = "FlightInstrumentation"
	canvas.layer = 8
	add_child(canvas)
	hud = HUD.new()
	canvas.add_child(hud)
	hud.action_requested.connect(_on_console_action)
	_apply_tuning()
	ship.set_flight_mode(mode)
	_update_camera(0.0)
	if DisplayServer.get_name() != "headless" and not OS.has_feature("web"):
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	hud.show_notice("Mouse aims only  ·  LMB fire  ·  Arrows turn hull  ·  G align  ·  RMB view  ·  F1 controls", 8.0)

func get_camera() -> Camera3D:
	return camera

func get_tool() -> Node3D:
	return tool

func get_status() -> Dictionary:
	return _last_status.duplicate()

func set_automation_enabled(enabled: bool) -> void:
	automation_enabled = enabled
	main_throttle = 0.0
	_reset_steering()
	if not enabled and is_instance_valid(tool):
		tool.aim_override_enabled = false
		_sequence = maxi(_sequence, int(ship.get_telemetry().get("last_command_sequence", _sequence)) + 1)

func request_fire_at(world_position: Vector3) -> void:
	if not is_instance_valid(tool):
		return
	tool.aim_override_enabled = true
	tool.aim_override_world = world_position
	_pending_fire = true

func request_fire() -> void:
	_pending_fire = true

func notify(message: String, duration_s: float = 4.0) -> void:
	if is_instance_valid(hud):
		hud.show_notice(message, duration_s)

func set_capture_state(enabled: bool, message: String = "") -> void:
	capturing = enabled
	if not message.is_empty():
		notify(message, 5.0)

func _physics_process(delta: float) -> void:
	if not _initialized or not is_instance_valid(ship) or menu_open or get_tree().paused:
		return
	if _initial_target_pending:
		_initial_target_pending = false
		_select_target()
	if not automation_enabled:
		last_command = _read_command()
		_sequence += 1
		last_command["sequence"] = _sequence
		last_command["generation"] = ship.generation
		last_command_receipt = ship.submit_command(last_command)
	var fire: bool = _pending_fire
	if not automation_enabled and _input_armed:
		fire = fire or (Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT))
		var pad: int = _controller()
		fire = fire or (pad >= 0 and Input.is_joy_button_pressed(pad, JOY_BUTTON_A))
	_pending_fire = false
	tool.tick(delta, fire, camera, _aim_screen(), _freelook)

func _process(delta: float) -> void:
	if not _initialized or not is_instance_valid(ship):
		return
	_frame_ms = lerpf(_frame_ms, delta * 1000.0, 0.12)
	if not menu_open:
		_update_camera(delta)
	var telemetry: Dictionary = ship.get_telemetry()
	artwork.update_visuals(telemetry, delta if not menu_open else 0.0)
	machinery_audio.update_thrust(telemetry)
	_last_status = _make_status(telemetry)
	hud.refresh(_last_status)
	if _save_due >= 0.0:
		_save_due -= delta
		if _save_due < 0.0:
			_save_settings()

func _input(event: InputEvent) -> void:
	if not _initialized:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		var key: int = event.physical_keycode if event.physical_keycode != 0 else event.keycode
		if OS.has_feature("web"):
			match key:
				KEY_M: key = KEY_ESCAPE
				KEY_H: key = KEY_F1
				KEY_J: key = KEY_F3
				KEY_P: key = KEY_F9
		if key == KEY_ESCAPE:
			_set_menu(not menu_open)
			get_viewport().set_input_as_handled()
			return
		if menu_open:
			return
		match key:
			KEY_TAB:
				_cycle_mode()
			KEY_1:
				_set_mode("manual")
			KEY_2:
				_set_mode("assisted")
			KEY_3:
				_set_mode("precision")
			KEY_X:
				main_throttle = 0.0
				_main_inhibited = true
				notify("Main cut  ·  release W / Shift or trigger before reapplying", 2.5)
			KEY_B:
				main_throttle = 0.0
			KEY_C:
				_reset_steering()
			KEY_R:
				_request_camera_recenter()
			KEY_F:
				tool.cycle_mode()
				notify(str(tool.get_status().label), 2.0)
			KEY_T:
				_select_target()
			KEY_Y:
				_toggle_reference()
			KEY_F1:
				hud.help_visible = not hud.help_visible
			KEY_F3:
				hud.diagnostics_visible = not hud.diagnostics_visible
			KEY_F4:
				settings.translation_assist = not settings.translation_assist
				notify("Translation damping " + ("enabled" if settings.translation_assist else "disabled"))
				_save_due = 0.5
			KEY_F5:
				settings.rotation_assist = not settings.rotation_assist
				notify("Rotation damping " + ("enabled" if settings.rotation_assist else "disabled"))
				_save_due = 0.5
			KEY_F9:
				_toggle_capture()
			KEY_EQUAL, KEY_PLUS:
				settings.camera_distance = clampf(float(settings.camera_distance) - 1.5, 13.0, 45.0)
				_save_due = 0.5
			KEY_MINUS:
				settings.camera_distance = clampf(float(settings.camera_distance) + 1.5, 13.0, 45.0)
				_save_due = 0.5
	if event is InputEventMouseButton and not menu_open:
		if event.button_index == MOUSE_BUTTON_RIGHT:
			_freelook = event.pressed
			if _freelook:
				_camera_recenter_pending = false
		if event.pressed:
			if event.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
				var step: float = 1.0 if event.button_index == MOUSE_BUTTON_WHEEL_UP else -1.0
				if bool(settings.wheel_throttle):
					main_throttle = clampf(main_throttle + step * 0.1, 0.0, 1.0)
					if step > 0.0:
						_main_inhibited = false
				else:
					settings.camera_distance = clampf(float(settings.camera_distance) - step * 1.5, 13.0, 45.0)
					_save_due = 0.5
			elif event.button_index == MOUSE_BUTTON_LEFT and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
				if OS.has_feature("web"):
					_input_armed = false
				Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if event is InputEventMouseMotion and not menu_open and not automation_enabled and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		if _freelook:
			_orbit_yaw = wrapf(_orbit_yaw - event.relative.x * 0.003 * float(settings.orbit_sensitivity), -PI, PI)
			_orbit_pitch = clampf(_orbit_pitch + event.relative.y * 0.003 * float(settings.orbit_sensitivity), -1.22, 1.05)
		else:
			_accumulate_mouse_motion(event.relative)
	if event is InputEventJoypadButton and event.pressed:
		if event.button_index == JOY_BUTTON_START:
			_set_menu(not menu_open)
		elif not menu_open:
			match event.button_index:
				JOY_BUTTON_B:
					tool.cycle_mode()
				JOY_BUTTON_X:
					_select_target()
				JOY_BUTTON_Y:
					_cycle_mode()

func _read_command() -> Dictionary:
	if not _input_armed:
		var held: bool = Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT) or Input.is_mouse_button_pressed(MOUSE_BUTTON_RIGHT)
		for key in [KEY_SHIFT, KEY_W, KEY_Z, KEY_S, KEY_A, KEY_D, KEY_SPACE, KEY_CTRL, KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT, KEY_Q, KEY_E, KEY_B, KEY_G]:
			held = held or Input.is_physical_key_pressed(key)
		if OS.has_feature("web"):
			held = held or Input.is_physical_key_pressed(KEY_V)
		var held_pad: int = _controller()
		if held_pad >= 0:
			for axis in [JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y, JOY_AXIS_RIGHT_X, JOY_AXIS_RIGHT_Y]:
				held = held or absf(Input.get_joy_axis(held_pad, axis)) > float(settings.controller_deadzone)
			held = held or Input.get_joy_axis(held_pad, JOY_AXIS_TRIGGER_RIGHT) > 0.1
			for button in [JOY_BUTTON_A, JOY_BUTTON_LEFT_SHOULDER, JOY_BUTTON_RIGHT_SHOULDER, JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT]:
				held = held or Input.is_joy_button_pressed(held_pad, button)
		if held:
			return {"translation": Vector3.ZERO, "rotation": Vector3.ZERO, "main_throttle": 0.0, "brake": false,
				"translation_assist": bool(settings.translation_assist), "rotation_assist": bool(settings.rotation_assist)}
		_input_armed = true
	var descend: bool = Input.is_physical_key_pressed(KEY_CTRL) or (OS.has_feature("web") and Input.is_physical_key_pressed(KEY_V))
	var translation := Vector3(float(Input.is_physical_key_pressed(KEY_D)) - float(Input.is_physical_key_pressed(KEY_A)),
		float(Input.is_physical_key_pressed(KEY_SPACE)) - float(descend),
		float(Input.is_physical_key_pressed(KEY_S)) - float(Input.is_physical_key_pressed(KEY_Z)))
	var rotation := Vector3(float(Input.is_physical_key_pressed(KEY_UP)) - float(Input.is_physical_key_pressed(KEY_DOWN)),
		float(Input.is_physical_key_pressed(KEY_LEFT)) - float(Input.is_physical_key_pressed(KEY_RIGHT)),
		float(Input.is_physical_key_pressed(KEY_Q)) - float(Input.is_physical_key_pressed(KEY_E)))
	var main_key: bool = Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_SHIFT)
	var throttle: float = maxf(main_throttle, 1.0 if main_key else 0.0)
	var brake: bool = Input.is_physical_key_pressed(KEY_B)
	var pad: int = _controller()
	var main_trigger: float = 0.0
	if pad >= 0:
		translation.x += _pad_axis(Input.get_joy_axis(pad, JOY_AXIS_LEFT_X))
		translation.z += _pad_axis(Input.get_joy_axis(pad, JOY_AXIS_LEFT_Y))
		translation.y += float(Input.is_joy_button_pressed(pad, JOY_BUTTON_RIGHT_SHOULDER)) - float(Input.is_joy_button_pressed(pad, JOY_BUTTON_LEFT_SHOULDER))
		rotation.x -= _pad_axis(Input.get_joy_axis(pad, JOY_AXIS_RIGHT_Y)) * (-1.0 if bool(settings.controller_invert_y) else 1.0)
		rotation.y -= _pad_axis(Input.get_joy_axis(pad, JOY_AXIS_RIGHT_X))
		rotation.z += float(Input.is_joy_button_pressed(pad, JOY_BUTTON_DPAD_LEFT)) - float(Input.is_joy_button_pressed(pad, JOY_BUTTON_DPAD_RIGHT))
		main_trigger = clampf(Input.get_joy_axis(pad, JOY_AXIS_TRIGGER_RIGHT), 0.0, 1.0)
		throttle = maxf(throttle, main_trigger)
		brake = brake or Input.get_joy_axis(pad, JOY_AXIS_TRIGGER_LEFT) > 0.12
	# Free aim NEVER supplies physical rotation. Alignment is a separate,
	# momentary, deliberately held command, subordinate to keyboard/pad turning.
	if Input.is_physical_key_pressed(KEY_G) and not _freelook and Vector2(rotation.x, rotation.y).length() < 0.001:
		rotation += _alignment_rotation()
	if _main_inhibited:
		throttle = 0.0
		if not main_key and main_trigger < 0.05:
			_main_inhibited = false
	if brake:
		main_throttle = 0.0
		throttle = 0.0
		_main_inhibited = main_key or main_trigger >= 0.05
	if str(settings.translation_frame) == "camera" and is_instance_valid(camera):
		# Stable view-relative trim; no hull roll is inherited by the screen axes.
		translation = ship.global_basis.orthonormalized().transposed() * _view_frame() * translation
	return {"translation": translation.clamp(-Vector3.ONE, Vector3.ONE), "rotation": rotation.clamp(-Vector3.ONE, Vector3.ONE),
		"main_throttle": throttle, "brake": brake, "translation_assist": bool(settings.translation_assist),
		"rotation_assist": bool(settings.rotation_assist), "responsive_rotation": bool(settings.responsive_rotation)}

func _reset_steering() -> void:
	# C centers the independent aim cursor. It does not rotate the hull or view.
	aim_stick = Vector2.ZERO

func _accumulate_mouse_motion(relative: Vector2) -> void:
	var invert: float = -1.0 if bool(settings.invert_y) else 1.0
	var view: Vector2 = get_viewport().get_visible_rect().size
	var half_view := Vector2(maxf(view.x * 0.5, 1.0), maxf(view.y * 0.5, 1.0))
	# Immediate screen-space cursor, one input pixel per viewport pixel at 1x.
	# No smoothing, virtual-stick turn request, or heading backlog.
	var motion := Vector2(relative.x, relative.y * invert)
	aim_stick = (aim_stick + motion * float(settings.mouse_sensitivity) / half_view).clamp(Vector2(-0.92, -0.92), Vector2(0.92, 0.92))

func _alignment_rotation() -> Vector3:
	var frame: Basis = ship.global_basis.orthonormalized()
	var forward: Vector3 = -frame.z
	var from: Vector3 = camera.project_ray_origin(_aim_screen())
	var to: Vector3 = from + camera.project_ray_normal(_aim_screen()) * float(tool.MODES[tool.mode].range_m)
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.exclude = [ship.get_rid()]
	var hit: Dictionary = ship.get_world_3d().direct_space_state.intersect_ray(query)
	var target: Vector3 = hit.get("position", to)
	var desired: Vector3 = (target - ship.global_position).normalized()
	if desired.length_squared() < 0.5:
		return Vector3.ZERO
	var angle: float = forward.angle_to(desired)
	if angle < 0.003:
		return Vector3.ZERO
	var axis: Vector3 = forward.cross(desired)
	if axis.length_squared() < 0.00000001:
		axis = frame.y
	var local_axis: Vector3 = frame.transposed() * axis.normalized()
	return Vector3(local_axis.x, local_axis.y, 0.0) * minf(1.0, angle * 4.0)

func _view_frame() -> Basis:
	return (_camera_reference_basis * Basis(Vector3.UP, _orbit_yaw) * Basis(Vector3.RIGHT, _orbit_pitch)).orthonormalized()

func _request_camera_recenter() -> void:
	# Fold the orbit into its actual current reference before clearing it, so
	# recentering cannot snap the viewpoint. Only explicit R starts this move.
	_camera_reference_basis = _view_frame()
	_orbit_yaw = 0.0
	_orbit_pitch = 0.0
	var forward: Vector3 = -ship.global_basis.orthonormalized().z
	var up: Vector3 = Vector3.UP
	if absf(forward.dot(up)) > 0.98:
		up = _camera_reference_basis.y
		if absf(forward.dot(up)) > 0.98:
			up = _camera_reference_basis.x
	_camera_recenter_goal = Basis.looking_at(forward, up)
	_camera_recenter_pending = true

func _pad_axis(value: float) -> float:
	var deadzone: float = float(settings.controller_deadzone)
	return signf(value) * pow(maxf(0.0, (absf(value) - deadzone) / (1.0 - deadzone)), float(settings.controller_curve))

func _controller() -> int:
	var pads: Array[int] = Input.get_connected_joypads()
	return pads[0] if not pads.is_empty() else -1

func _aim_screen() -> Vector2:
	var view: Vector2 = get_viewport().get_visible_rect().size
	return view * 0.5 + aim_stick * view * 0.5

func _update_camera(delta: float) -> void:
	if not is_instance_valid(camera) or not is_instance_valid(ship):
		return
	var body_pose: Transform3D = ship.get_global_transform_interpolated()
	var body_basis: Basis = body_pose.basis.orthonormalized()
	var forward: Vector3 = -body_basis.z
	var spin: float = ship.angular_velocity.length()
	if spin > 1.1:
		_recovery_camera = true
	elif spin < 0.3:
		_recovery_camera = false
	if not _camera_initialized:
		var up: Vector3 = Vector3.UP if absf(forward.dot(Vector3.UP)) < 0.98 else body_basis.y
		_camera_reference_basis = Basis.looking_at(forward, up)
	elif _camera_recenter_pending and not _freelook:
		var angle: float = _camera_reference_basis.get_rotation_quaternion().angle_to(_camera_recenter_goal.get_rotation_quaternion())
		if angle < 0.002:
			_camera_reference_basis = _camera_recenter_goal
			_camera_recenter_pending = false
		else:
			_camera_reference_basis = _camera_reference_basis.slerp(_camera_recenter_goal, minf(1.0, 1.2 * delta / angle)).orthonormalized()
	elif bool(settings.follow_hull) and not _recovery_camera and not _freelook:
		# Opt-in chase mode only. Default orientation is independent of all hull
		# rotation, including recoil and slow drift; roll is never inherited here.
		var old_forward: Vector3 = -_camera_reference_basis.z
		var angle: float = old_forward.angle_to(forward)
		if angle > 0.000001:
			var axis: Vector3 = old_forward.cross(forward)
			if axis.length_squared() < 0.00000001:
				axis = _camera_reference_basis.y
			var step: float = minf(angle, 1.2 * maxf(delta, 0.0))
			_camera_reference_basis = (Basis(axis.normalized(), step) * _camera_reference_basis).orthonormalized()
	var basis: Basis = _view_frame()
	var camera_anchor := Vector3(0.0, 1.5, 0.0)
	var camera_marker: Node3D = artwork.get_hardpoint("camera_target")
	if is_instance_valid(camera_marker):
		camera_anchor = ship.to_local(camera_marker.global_position)
	var pivot: Vector3 = body_pose.origin + basis * camera_anchor
	var offset: Vector3 = basis * Vector3(0.0, 3.0, float(settings.camera_distance))
	var desired_position: Vector3 = pivot + offset
	# Identical framing during orbit and after release: no spring-back or
	# change of look target as a side effect of releasing the mouse button.
	var look_target: Vector3 = pivot + basis * Vector3(0.0, 0.0, -32.0)
	var query := PhysicsRayQueryParameters3D.create(pivot, desired_position)
	query.exclude = [ship.get_rid()]
	query.hit_from_inside = false
	var hit: Dictionary = ship.get_world_3d().direct_space_state.intersect_ray(query)
	_camera_blocked = not hit.is_empty()
	var safe_arm: float = offset.length()
	if _camera_blocked:
		safe_arm = clampf(pivot.distance_to(hit.position) - 0.7, 0.25, safe_arm)
	if not _camera_initialized or safe_arm < _camera_arm_length:
		_camera_arm_length = safe_arm
	else:
		_camera_arm_length = lerpf(_camera_arm_length, safe_arm, 1.0 - exp(-12.0 * minf(delta, 0.1)))
	camera.global_position = pivot + offset.normalized() * _camera_arm_length
	var direction: Vector3 = look_target - camera.global_position
	if direction.length_squared() > 0.01:
		var view_up: Vector3 = basis.y
		if absf(direction.normalized().dot(view_up)) > 0.995:
			view_up = basis.z
		camera.global_basis = Basis.looking_at(direction.normalized(), view_up)
	_camera_initialized = true

func _make_status(telemetry: Dictionary) -> Dictionary:
	var result: Dictionary = {"telemetry": telemetry, "tool": tool.get_status(), "settings": settings,
		"mode": mode, "speed_m_s": ship.linear_velocity.length(), "main_throttle": float(telemetry.get("main_throttle", 0.0)),
		"main_output": float(telemetry.get("main_output", 0.0)), "braking": bool(telemetry.get("brake", false)),
		"frame_ms": _frame_ms, "capturing": capturing, "freelook": _freelook, "camera_blocked": _camera_blocked,
		"recovery_camera": _recovery_camera,
		"aim_screen": _aim_screen(), "world": field.get_stats(), "reference_assist": reference_assist,
		"automation_enabled": automation_enabled, "menu_open": menu_open, "input_sequence": _sequence,
		"input_armed": _input_armed}
	var tool_point: Vector3 = tool.aim_point_world
	result["tool_point_visible"] = not camera.is_position_behind(tool_point)
	if result.tool_point_visible:
		result["tool_screen"] = camera.unproject_position(tool_point)
	var hull_point: Vector3 = camera.global_position - ship.global_basis.orthonormalized().z * 500.0
	if not camera.is_position_behind(hull_point):
		result["heading_screen"] = camera.unproject_position(hull_point)
	else:
		result["hull_off_view"] = true
	var view: Vector2 = get_viewport().get_visible_rect().size
	var local_velocity: Vector3 = camera.global_basis.inverse() * ship.linear_velocity
	var speed: float = ship.linear_velocity.length()
	if speed > 0.1:
		var velocity_point: Vector3 = camera.global_position + ship.linear_velocity.normalized() * 500.0
		var in_front: bool = not camera.is_position_behind(velocity_point)
		var screen := Vector2.ZERO
		if in_front:
			screen = camera.unproject_position(velocity_point)
		result["velocity_visible"] = in_front and Rect2(Vector2(45, 145), view - Vector2(90, 405)).has_point(screen)
		result["velocity_screen"] = screen
		var edge: Vector2 = Vector2(local_velocity.x, -local_velocity.y)
		if edge.length_squared() < 0.01:
			edge = Vector2.DOWN
		result["velocity_edge_direction"] = edge.normalized()
	var markers: Array[Dictionary] = []
	var landmarks: Array = field.get_landmarks()
	for landmark in landmarks:
		var position_world: Vector3 = landmark.position
		var body: Object = landmark.get("body")
		if is_instance_valid(body) and body is Node3D:
			position_world = body.global_position
		if not camera.is_position_behind(position_world) and bool(settings.landmark_markers):
			markers.append({"name": landmark.name, "screen": camera.unproject_position(position_world),
				"distance": ship.global_position.distance_to(position_world), "selected": body == selected_target})
	result["landmark_screens"] = markers
	result["has_target"] = is_instance_valid(selected_target)
	if is_instance_valid(selected_target):
		var target_point: Vector3 = selected_target.global_position
		var target_velocity: Vector3 = selected_target.linear_velocity
		var range_label: String = "OBJECT CENTRE"
		if not tool.current_hit.is_empty() and tool.current_hit.get("collider") == selected_target:
			target_point = tool.current_hit.position
			range_label = "AIMED SURFACE"
			if selected_target.has_method("velocity_at_world"):
				target_velocity = selected_target.velocity_at_world(target_point)
		var delta: Vector3 = target_point - ship.global_position
		var relative_velocity: Vector3 = ship.linear_velocity - target_velocity
		result["target_name"] = _target_name(selected_target, landmarks)
		result["target_distance_m"] = delta.length()
		result["closing_speed_m_s"] = relative_velocity.dot(delta.normalized())
		result["target_range_label"] = range_label
	else:
		reference_assist = false
	return result

func _target_name(body: RigidBody3D, landmarks: Array) -> String:
	for landmark in landmarks:
		if landmark.get("body") == body:
			return str(landmark.name)
	if body.has_meta("asteroid_id"):
		return str(body.get_meta("asteroid_id"))
	return body.name

func _select_target() -> void:
	var next: RigidBody3D
	if is_instance_valid(tool) and not tool.current_hit.is_empty():
		var hit_body: Object = tool.current_hit.get("collider")
		if is_instance_valid(hit_body) and hit_body is RigidBody3D:
			next = hit_body
	if next == null:
		var score: float = INF
		var forward: Vector3 = -ship.global_basis.z
		for landmark in field.get_landmarks():
			var candidate: Object = landmark.get("body")
			if not is_instance_valid(candidate) or not candidate is RigidBody3D:
				continue
			var offset: Vector3 = candidate.global_position - ship.global_position
			var angle: float = forward.angle_to(offset.normalized())
			var candidate_score: float = angle * 800.0 + offset.length()
			if angle < PI * 0.55 and candidate_score < score:
				next = candidate
				score = candidate_score
	selected_target = next
	if reference_assist:
		if is_instance_valid(selected_target):
			ship.set_reference_body(selected_target)
		else:
			ship.clear_reference_body()
	if is_instance_valid(next):
		notify("Reference: " + _target_name(next, field.get_landmarks()), 2.5)

func _toggle_reference() -> void:
	if not is_instance_valid(selected_target):
		_select_target()
	if not is_instance_valid(selected_target):
		notify("Aim at an asteroid and press T to choose a reference")
		return
	reference_assist = not reference_assist
	if reference_assist:
		ship.set_reference_body(selected_target)
	else:
		ship.clear_reference_body()
	notify("Target-relative damping " + ("enabled" if reference_assist else "disabled"))

func _cycle_mode() -> void:
	var modes: Array[String] = ["manual", "assisted", "precision"]
	_set_mode(modes[(modes.find(mode) + 1) % modes.size()])

func _set_mode(next_mode: String) -> void:
	if not ["manual", "assisted", "precision"].has(next_mode):
		return
	mode = next_mode
	ship.set_flight_mode(mode)
	notify(mode.to_upper() + " FLIGHT", 2.5)

func _set_menu(open: bool) -> void:
	menu_open = open
	get_tree().paused = open
	hud.set_menu_open(open)
	machinery_audio.stream_paused = open
	_freelook = false
	_reset_steering()
	if open:
		_input_armed = false
		_pending_fire = false
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	else:
		if DisplayServer.get_name() != "headless" and not OS.has_feature("web"):
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		elif OS.has_feature("web"):
			notify("Click the flight canvas to recapture the pointer.", 4.0)
		_save_settings()

func _toggle_capture() -> void:
	# Root owns capture admission and I/O outcome. Its set_capture_state callback
	# reports actual recording, saved or failed state; a click proves none of them.
	capture_requested.emit(not capturing)

func _on_console_action(action: String, value: Variant) -> void:
	match action:
		"resume":
			_set_menu(false)
		"mode":
			_set_mode(str(value))
		"profile":
			_set_menu(false)
			profile_requested.emit(str(value))
		"recover_craft":
			var current_profile: String = str(ship.get_telemetry().get("profile_id", "industrial"))
			_set_menu(false)
			profile_requested.emit(current_profile)
		"density":
			_set_menu(false)
			reset_requested.emit(str(value))
		"capture":
			_toggle_capture()
		"open_captures":
			if OS.has_feature("web"):
				notify("Use the JSON and CSV download links in the browser toolbar after stopping a capture.", 6.0)
				return
			var directory: String = ProjectSettings.globalize_path("user://captures")
			DirAccess.make_dir_recursive_absolute(directory)
			var result: Error = OS.shell_open(directory)
			if result != OK:
				notify("Captures: " + directory, 6.0)
		"quit":
			if capturing:
				capturing = false
				capture_requested.emit(false)
			_save_settings()
			get_tree().paused = false
			get_tree().quit()
		"diagnostics":
			hud.diagnostics_visible = not hud.diagnostics_visible
		"defaults":
			settings = DEFAULTS.duplicate(true)
			_apply_tuning()
			hud.state.settings = settings
			hud.set_menu_open(true)
			_save_settings()
		_:
			if DEFAULTS.has(action):
				settings[action] = value
				if action == "follow_hull":
					_camera_recenter_pending = false
				_apply_tuning()
				_save_due = 0.4

func _apply_tuning() -> void:
	if is_instance_valid(ship):
		ship.set_tuning({"assist_strength": float(settings.assist_strength), "precision_scale": float(settings.precision_scale)})
	if is_instance_valid(machinery_audio):
		machinery_audio.master_level = float(settings.audio_level)
	if is_instance_valid(ship) and ship.get_world_3d().environment != null:
		var environment: Environment = ship.get_world_3d().environment
		environment.background_mode = Environment.BG_SKY if bool(settings.starfield) else Environment.BG_COLOR

func _on_tool_fired(receipt: Dictionary) -> void:
	machinery_audio.trigger_shot(tool.mode == "impact")
	tool_fired.emit(receipt)
	var reason: String = str(receipt.get("reason", ""))
	if reason.contains("capacity") or reason.contains("limit"):
		notify("Fragment capacity reached; existing physical material is retained", 5.0)
	elif int(receipt.get("detached_count", 0)) > 0:
		var action: String = "REWORKED" if float(receipt.get("reworked_mass_kg", 0.0)) > 0.0 else "DETACHED"
		notify(action + "  %.1f t  /  %d physical chunks" % [float(receipt.get("detached_mass_kg", 0.0)) / 1000.0, int(receipt.detached_count)], 2.0)

func _settings_path() -> String:
	# Version the Web controls schema independently from native user settings.
	return "user://astromecha_controls-web-v3.cfg" if OS.has_feature("web") else "user://astromecha_controls.cfg"

func _load_settings() -> void:
	var config := ConfigFile.new()
	if config.load(_settings_path()) != OK:
		return
	for key in DEFAULTS:
		var value: Variant = config.get_value("flight", key, DEFAULTS[key])
		if typeof(value) == typeof(DEFAULTS[key]) or (DEFAULTS[key] is float and value is int):
			settings[key] = value
	if int(config.get_value("flight", "controls_revision", 1)) < 3:
		# Existing installs must not restore the rejected coupled view or moving sky.
		settings.translation_frame = "camera"
		settings.follow_hull = false
		settings.starfield = false
		settings.mouse_sensitivity = 1.0
		settings.invert_y = false
	settings.camera_distance = clampf(float(settings.camera_distance), 13.0, 45.0)
	settings.mouse_sensitivity = clampf(float(settings.mouse_sensitivity), 0.2, 2.5)
	settings.controller_deadzone = clampf(float(settings.controller_deadzone), 0.05, 0.35)
	settings.controller_curve = clampf(float(settings.controller_curve), 1.0, 2.5)
	settings.orbit_sensitivity = clampf(float(settings.orbit_sensitivity), 0.3, 2.5)
	settings.audio_level = clampf(float(settings.audio_level), 0.0, 1.0)

func _save_settings() -> void:
	var config := ConfigFile.new()
	for key in settings:
		config.set_value("flight", key, settings[key])
	config.set_value("flight", "controls_revision", 3)
	config.save(_settings_path())

func _exit_tree() -> void:
	if menu_open and is_inside_tree():
		get_tree().paused = false
	if is_instance_valid(artwork):
		artwork.queue_free()
