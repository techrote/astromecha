extends Node
## Ordinary-input intent adapter. Physical arm and grip nodes own every force.
## No hull/link pose or velocity is assigned by this presentation controller.

signal laboratory_reset_requested(scenario: String)

const ARM_HUD = preload("res://presentation/astromecha/arms/arm_hud.gd")
const KEY_MODE: int = KEY_U
const KEY_REACH: int = KEY_I
const KEY_GRIP: int = KEY_O
const KEY_RETRACT: int = KEY_BRACKETLEFT
const KEY_EXTEND: int = KEY_BRACKETRIGHT
const KEY_PUNCH: int = KEY_SEMICOLON
const KEY_SELECT: int = KEY_N
const KEY_COURSE: int = KEY_BACKSLASH

var app: Node
var arms: Array[Node] = []
var grips: Array[Node] = []
var selected_index: int = 0
var operation_mode: bool = false
var selected_course: String = "landing"
var hud: Control
var last_reason: String = "Select U for arm operation"
var request_sequence: int = 0
var events: Array[Dictionary] = []
var event_drops: int = 0
var _reaching: Dictionary = {}
var _reach_targets: Dictionary = {}
var _pending: Array[String] = []
var _last_extension: float = 0.0
var _focus_rearm: bool = false
var _cached: Dictionary = {}

func setup(application: Node, physical_arms: Array, physical_grips: Array) -> void:
	app = application
	process_mode = Node.PROCESS_MODE_ALWAYS
	for value: Variant in physical_arms:
		if value is Node:
			arms.append(value)
	for value: Variant in physical_grips:
		if value is Node:
			grips.append(value)
	for index: int in range(grips.size()):
		if grips[index].has_signal("grip_changed"):
			grips[index].connect("grip_changed", _on_grip_changed.bind(index))
	process_physics_priority = 5
	var layer := CanvasLayer.new()
	layer.name = "ArmInstrumentation"
	layer.layer = 9
	add_child(layer)
	hud = ARM_HUD.new()
	layer.add_child(hud)
	_refresh_snapshot()

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		_pending.clear()
		_focus_rearm = true
		_zero_extension()

func _can_operate() -> bool:
	return is_instance_valid(app) and is_instance_valid(app.rig) and not app.rig.menu_open and not get_tree().paused and not app.rig.automation_enabled

func _input(event: InputEvent) -> void:
	if not _can_operate() or not event is InputEventKey or not event.pressed or event.echo:
		return
	var key: int = event.physical_keycode if event.physical_keycode != 0 else event.keycode
	match key:
		KEY_MODE:
			_pending.append("mode")
		KEY_REACH:
			if operation_mode and bool(app.rig._input_armed):
				_pending.append("reach")
		KEY_GRIP:
			# A deliberately available release remains safe outside operation mode.
			if _selected_gripped():
				_pending.append("release")
			elif operation_mode and bool(app.rig._input_armed):
				_pending.append("grip")
		KEY_PUNCH:
			if operation_mode and bool(app.rig._input_armed):
				_pending.append("punch")
		KEY_SELECT:
			if operation_mode:
				_pending.append("select")
		KEY_COURSE:
			_pending.append("course")
		_:
			return
	get_viewport().set_input_as_handled()

func _physics_process(_delta: float) -> void:
	if not is_instance_valid(app):
		return
	if not _can_operate():
		_pending.clear()
		_focus_rearm = true
		_zero_extension()
		_refresh_snapshot()
		return
	if _focus_rearm:
		if Input.is_physical_key_pressed(KEY_RETRACT) or Input.is_physical_key_pressed(KEY_EXTEND) or Input.is_physical_key_pressed(KEY_GRIP) or Input.is_physical_key_pressed(KEY_REACH):
			# Only a newly requested explicit release survives the focus guard.
			# Never defer a fresh reach/acquire until the held key is released.
			for pending_action: String in _pending:
				if pending_action == "release":
					_execute(pending_action)
			_pending.clear()
			_zero_extension()
			_refresh_snapshot()
			return
		_focus_rearm = false
	for action: String in _pending:
		_execute(action)
	_pending.clear()
	var extension: float = 0.0
	if operation_mode and bool(app.rig._input_armed):
		extension = float(Input.is_physical_key_pressed(KEY_EXTEND)) - float(Input.is_physical_key_pressed(KEY_RETRACT))
	var routine_active: bool = bool(app.rig.get_flight_routine().active)
	for index: int in range(arms.size()):
		if is_instance_valid(arms[index]):
			if routine_active: arms[index].cancel_punch()
			arms[index].set_extension_input(extension if index == selected_index else 0.0)
	if absf(extension) > 0.001:
		# Explicit free extension takes over the reference from assisted reach.
		_reach_targets.erase(selected_index)
	if operation_mode:
		_update_reach_targets()
	if extension != _last_extension:
		_record("extension", {"request": extension})
		_last_extension = extension
	var grip: Node = _selected_grip()
	if operation_mode and is_instance_valid(grip) and not bool(grip.active):
		grip.refresh_candidate()
	_refresh_snapshot()

func _process(_delta: float) -> void:
	if not is_instance_valid(hud) or not is_instance_valid(app) or not is_instance_valid(app.rig):
		return
	hud.visible = not app.rig.menu_open and not bool(app.rig.hud.help_visible) and app.rig.hud.visible
	hud.refresh(_cached, app.rig.get_camera())

func _execute(action: String) -> void:
	match action:
		"mode":
			operation_mode = not operation_mode
			if not operation_mode:
				_zero_extension()
			last_reason = "Arm controls enabled" if operation_mode else "Arm controls idle; O releases held grip"
			_record("mode", {"enabled": operation_mode})
		"select":
			_zero_extension()
			selected_index = (selected_index + 1) % maxi(1, arms.size())
			last_reason = "Arm %d selected" % (selected_index + 1)
			_record("selection", {"selected_index": selected_index})
		"punch":
			var arm: Node = _selected_arm()
			if is_instance_valid(arm) and bool(app.rig._input_armed) and not bool(app.rig.get_flight_routine().active) and arm.request_punch():
				_reach_targets.erase(selected_index)
				_reaching[selected_index] = false
				last_reason = "Contact punch requested"
				_record("punch", {"accepted": true})
		"reach":
			if bool(app.rig._input_armed):
				_request_reach()
		"grip", "release":
			var grip: Node = _selected_grip()
			if not is_instance_valid(grip):
				last_reason = "No physical grip is installed"
				return
			if bool(grip.active):
				_reach_targets.erase(selected_index)
				grip.release("operator")
				last_reason = "Released; physical momentum retained"
				_record("release_request", {"reason": "operator"})
			elif action == "grip" and bool(app.rig._input_armed):
				var receipt: Dictionary = grip.try_acquire()
				last_reason = "Grip engaged" if bool(receipt.get("accepted", false)) else _reason_text(str(receipt.get("reason", "no_contact")))
				_record("grip_request", receipt)
		"course":
			_record("explicit_course_reset", {"course": selected_course})
			_zero_extension()
			laboratory_reset_requested.emit(selected_course)

func request_course(scenario: String) -> void:
	# Called by the ordinary flight console; this is an explicit new initial condition.
	selected_course = scenario
	laboratory_reset_requested.emit(scenario)

func _request_reach() -> void:
	var arm: Node = _selected_arm()
	if not is_instance_valid(arm):
		last_reason = "No physical arm is installed"
		return
	if _selected_gripped():
		last_reason = "Grip held; use [ pull or ] push, O release"
		_record("reach_refused", {"reason": "grip_active"})
		return
	if bool(_reaching.get(selected_index, false)):
		_reach_targets.erase(selected_index)
		arm.stow()
		_reaching[selected_index] = false
		last_reason = "Stowing through finite actuators"
		_record("stow_request", {})
		return
	var camera: Camera3D = app.rig.get_camera()
	var screen: Vector2 = app.rig._aim_screen()
	var origin: Vector3 = camera.project_ray_origin(screen)
	var direction: Vector3 = camera.project_ray_normal(screen)
	var query := PhysicsRayQueryParameters3D.create(origin, origin + direction * 1500.0, 2)
	query.hit_from_inside = false
	var hit: Dictionary = app.ship.get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		last_reason = "No surface under aim; point at physical material"
		_record("reach_refused", {"reason": "no_surface"})
		return
	var target: Vector3 = hit.position
	var distance: float = arm.shoulder_world().distance_to(target)
	var receipt: Dictionary = arm.set_target_world(target)
	if not bool(receipt.get("accepted", false)):
		last_reason = _reason_text(str(receipt.get("reason", "invalid_target_or_assembly")))
		_record("reach_refused", receipt)
		return
	_reaching[selected_index] = true
	_remember_reach_target(selected_index, hit, target)
	last_reason = "Reaching; approach slowly until CONTACT" if distance > arm.reach_limit_m() else "Reaching aimed surface through finite actuators"
	receipt["surface_distance_m"] = distance
	receipt["surface_world_m"] = target
	receipt["within_reach"] = distance <= arm.reach_limit_m()
	_record("reach_request", receipt)

func _remember_reach_target(index: int, hit: Dictionary, target_world: Vector3) -> void:
	var body: Node3D = hit.get("collider") as Node3D
	if not is_instance_valid(body) or not body.is_inside_tree() or body.is_queued_for_deletion():
		return
	if body.has_method("cell_for_shape") and int(hit.get("shape", -1)) < 0:
		return # Never invoke an asteroid's nearest-cell fallback for a bad ray.
	var frame: Transform3D = _reach_material_frame(body)
	var cell_id: int = int(body.call("cell_for_shape", int(hit.get("shape", -1)), target_world)) if body.has_method("cell_for_shape") else -1
	_reach_targets[index] = {"body_ref": weakref(body), "body_instance_id": body.get_instance_id(),
		"material_point_m": frame.affine_inverse() * target_world, "generation": _reach_generation(body),
		"cell_id": cell_id, "world_m": target_world}

static func _reach_material_frame(body: Node3D) -> Transform3D:
	return body.call("hull_transform") if body.has_method("hull_transform") else body.global_transform

static func _reach_generation(body: Node3D) -> int:
	return int(body.get("generation")) if body.has_method("get_cell") else int(body.get_meta("grip_generation", 0))

func _update_reach_targets() -> void:
	# I captures one real surface point, not a mouse target updated every frame.
	# Follow that material as body/COM/principal frames move. This updates only
	# the bounded actuator reference; the physical machinery still owns motion.
	for index: int in _reach_targets.keys():
		if index < 0 or index >= arms.size() or not is_instance_valid(arms[index]):
			_reach_targets.erase(index)
			continue
		if index < grips.size() and is_instance_valid(grips[index]) and bool(grips[index].active):
			_reach_targets.erase(index)
			continue
		var reference: Dictionary = _reach_targets[index]
		var body: Node3D = (reference.body_ref as WeakRef).get_ref() as Node3D
		var reason: String = ""
		if not is_instance_valid(body) or not body.is_inside_tree() or body.is_queued_for_deletion():
			reason = "body_removed"
		elif _reach_generation(body) != int(reference.generation):
			# Reach references retire conservatively on reconstruction. The grip
			# subsystem separately revalidates unchanged supporting material.
			reason = "reach_material_changed"
		elif body.has_method("get_cell") and body.call("get_cell", int(reference.cell_id)).is_empty():
			reason = "support_removed"
		if reason.is_empty():
			var target_world: Vector3 = _reach_material_frame(body) * (reference.material_point_m as Vector3)
			var receipt: Dictionary = arms[index].set_target_world(target_world)
			if bool(receipt.get("accepted", false)):
				reference.world_m = target_world
				_reach_targets[index] = reference
				continue
			reason = str(receipt.get("reason", "invalid_target_or_assembly"))
		_reach_targets.erase(index)
		_reaching[index] = false
		arms[index].stow()
		if index == selected_index:
			last_reason = _reason_text(reason)
		_record("reach_tracking_retired", {"arm_index": index, "reason": reason})

func _selected_arm() -> Node:
	return arms[selected_index] if selected_index >= 0 and selected_index < arms.size() and is_instance_valid(arms[selected_index]) else null

func _selected_grip() -> Node:
	return grips[selected_index] if selected_index >= 0 and selected_index < grips.size() and is_instance_valid(grips[selected_index]) else null

func _selected_gripped() -> bool:
	var grip: Node = _selected_grip()
	return is_instance_valid(grip) and bool(grip.active)

func _zero_extension() -> void:
	for arm: Node in arms:
		if is_instance_valid(arm):
			arm.set_extension_input(0.0)
			arm.cancel_punch()
	_last_extension = 0.0

func _record(kind: String, data: Dictionary) -> void:
	request_sequence += 1
	var row: Dictionary = {"tick": Engine.get_physics_frames(), "sequence": request_sequence,
		"kind": kind, "selected_index": selected_index, "data": data.duplicate(true)}
	if events.size() >= 256:
		events.pop_front()
		event_drops += 1
	events.append(row)

func _on_grip_changed(event: Dictionary, index: int) -> void:
	if str(event.get("kind", "")) in ["acquired", "released"]:
		_reach_targets.erase(index)
	if index == selected_index:
		var reason: String = str(event.get("reason", ""))
		last_reason = "Grip engaged" if reason == "grip_engaged" else _reason_text(reason)
	_record("physical_grip_event", {"arm_index": index, "event": event})

func _refresh_snapshot() -> void:
	var arm_rows: Array[Dictionary] = []
	for index: int in range(arms.size()):
		if not is_instance_valid(arms[index]):
			continue
		var row: Dictionary = {"index": index, "arm": arms[index].snapshot()}
		row["grip"] = grips[index].snapshot() if index < grips.size() and is_instance_valid(grips[index]) else {}
		var reference: Dictionary = _reach_targets.get(index, {})
		row["reach_reference"] = {"tracking": not reference.is_empty(), "kind": "material_relative_actuator_reference",
			"body_instance_id": reference.get("body_instance_id", 0), "generation": reference.get("generation", -1),
			"cell_id": reference.get("cell_id", -1), "material_point_m": reference.get("material_point_m", Vector3.ZERO),
			"world_m": reference.get("world_m", Vector3.ZERO)}
		arm_rows.append(row)
	_cached = {"schema": 1, "operation_mode": operation_mode, "selected_index": selected_index,
		"count": arms.size(), "course": selected_course, "last_reason": last_reason,
		"extension_request": _last_extension, "request_sequence": request_sequence,
		"focus_rearm": _focus_rearm, "arms": arm_rows, "event_drops": event_drops,
		"latest_event": events.back().duplicate(true) if not events.is_empty() else {}}

func snapshot() -> Dictionary:
	return _cached.duplicate(true)

func get_events() -> Array[Dictionary]:
	return events.duplicate(true)

static func _reason_text(reason: String) -> String:
	match reason:
		"no_contact": return "No pad contact; reach and approach slowly"
		"excessive_relative_speed": return "Approach too fast; brake before gripping"
		"pad_misaligned": return "Pad faces away from surface; reposition hull"
		"out_of_reach": return "Surface beyond arm reach"
		"unsupported_body": return "Surface cannot support this grip"
		"obstructed": return "Pad path obstructed by nearer material"
		"invalid_material", "support_removed": return "Supporting material removed; grip released"
		"body_removed": return "Attached body retired; grip released"
		"reach_material_changed": return "Reach material changed; aim again and press I"
		"body_frozen": return "Body is fixed; this grip requires simulated material"
		"invalid_contact_normal": return "Pad is deeply overlapped; back away and reapproach"
		"outside_contact_envelope": return "Pad is outside the contact envelope"
		"outside_forward_shoulder_envelope": return "Surface outside shoulder arc; turn or reposition hull"
		"target_at_shoulder": return "Target too close to the shoulder"
		"invalid_target_or_assembly": return "Reach target or arm is unavailable"
		"overload": return "Grip overloaded; released and cooling down"
		"excessive_constraint_error": return "Attachment displaced too far; released"
		"cooldown": return "Grip cooling down after release"
		"operator": return "Released; physical momentum retained"
		_: return reason.replace("_", " ").capitalize()

func _exit_tree() -> void:
	_zero_extension()
