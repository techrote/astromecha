extends Node3D
## Experimental in-game traversal. No damage, target teleport or release impulse.
const MAX_RANGE := 125.0
const MIN_LENGTH := 9.0
const REEL_RATE := 10.0
const PAY_RATE := 15.0
const SPRING := 22000.0
const DAMPING := 16000.0
const MAX_TENSION := 170000.0
const FAIRLEAD := Vector3(0.0, 0.0, -1.75)

var _app: Node3D
var _ship: RigidBody3D
var _rig: Node3D
var _target: RigidBody3D
var _generation := -1
var _cell := -1
var _point_material := Vector3.ZERO
var _pending := false
var _panel_pending := ""
var _panel_winch := 0
var _panel_winch_left := 0.0
var _panel_ray: Dictionary = {}
var _suspend_until_clear := false
var _length := 0.0
var _distance := 0.0
var _tension := 0.0
var _reason := "READY"
var _show_for := 0.0
var _visual: MeshInstance3D
var _mat: StandardMaterial3D
var _status: Label

func configure(app: Node3D, ship: RigidBody3D, rig: Node3D) -> void:
	_app = app
	_ship = ship
	_rig = rig
	_visual = MeshInstance3D.new()
	_visual.name = "WorldTether"
	var mesh := CylinderMesh.new()
	mesh.top_radius = 0.060
	mesh.bottom_radius = 0.060
	mesh.height = 1.0
	mesh.radial_segments = 6
	_visual.mesh = mesh
	_visual.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_mat = StandardMaterial3D.new()
	_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_visual.material_override = _mat
	_visual.hide()
	add_child(_visual)
	var overlay := CanvasLayer.new()
	overlay.layer = 7
	add_child(overlay)
	var frame := Control.new()
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay.add_child(frame)
	frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_status = Label.new()
	_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_status.add_theme_font_size_override("font_size", 17)
	_status.add_theme_color_override("font_outline_color", Color("#06131a"))
	_status.add_theme_constant_override("outline_size", 6)
	frame.add_child(_status)
	_status.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_status.offset_left = -350.0
	_status.offset_right = 350.0
	_status.offset_top = -175.0
	_status.offset_bottom = -145.0
	_status.hide()

func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_PAUSED]:
		clear_panel_controls()
		_pending = false
		_suspend_until_clear = true

func _unhandled_key_input(event: InputEvent) -> void:
	if not event is InputEventKey or not event.pressed or event.echo:
		return
	if event.physical_keycode != KEY_COMMA and event.keycode != KEY_COMMA:
		return
	if not _controls_live():
		return
	_pending = true
	get_viewport().set_input_as_handled()

func _panel_live() -> bool:
	return is_instance_valid(_rig) and _rig._tether_panel_live()

func clear_panel_controls() -> void:
	_panel_pending = ""
	_panel_winch = 0
	_panel_winch_left = 0.0
	_panel_ray.clear()

func queue_panel(action: String, seconds: float) -> void:
	if not _panel_live():
		return
	if action in ["rope_aim", "rope_hook"]:
		_panel_pending = action
	elif action in ["rope_reel", "rope_pay"] and is_instance_valid(_target):
		_panel_winch = -1 if action == "rope_reel" else 1
		_panel_winch_left = clampf(seconds, 0.0, 3.0)

func _controls_live() -> bool:
	return is_instance_valid(_rig) and bool(_rig.get("_input_armed")) and not bool(_rig.get("_mouse_panel_enabled")) and not bool(_rig.get("menu_open")) and not bool(_rig.get("_freelook")) and not bool(_rig.get_flight_routine().get("active", false))

func _excluded() -> Array[RID]:
	var result: Array[RID] = [_ship.get_rid()]
	for arm: Node3D in _app.physical_arms:
		if is_instance_valid(arm):
			for link: CollisionObject3D in arm.get_bodies():
				result.append(link.get_rid())
	return result

func _ray(from: Vector3, to: Vector3, excluded: Array[RID]) -> Dictionary:
	return _ship.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, to, 3, excluded))

func _capture_aim() -> Dictionary:
	var camera: Camera3D = _rig.get_camera()
	var screen: Vector2 = _rig._aim_screen()
	return {"origin": camera.project_ray_origin(screen), "direction": camera.project_ray_normal(screen)}

func _attempt(nominated: Dictionary = {}) -> void:
	var ray: Dictionary = _capture_aim() if nominated.is_empty() else nominated
	var origin: Vector3 = ray.origin
	var direction: Vector3 = ray.direction
	var excluded := _excluded()
	var cursor_hit := _ray(origin, origin + direction * (MAX_RANGE + 70.0), excluded)
	if cursor_hit.is_empty():
		_note("MISS")
		return
	var muzzle := _ship.to_global(FAIRLEAD)
	var aim_point: Vector3 = cursor_hit.position
	var travel := aim_point - muzzle
	if travel.length() > MAX_RANGE or travel.length() < 0.10:
		_note("OUT OF RANGE")
		return
	var hit := _ray(muzzle, aim_point + travel.normalized() * 0.15, excluded)
	var body = hit.get("collider")
	if not body is RigidBody3D or body != cursor_hit.get("collider") or body.freeze or not body.has_method("hull_transform") or not body.has_method("cell_for_shape"):
		_note("LINE BLOCKED")
		return
	var at: Vector3 = hit.position
	var material_cell: int = body.cell_for_shape(int(hit.shape), at)
	if material_cell < 0 or body.get_cell(material_cell).is_empty():
		_note("NO MATERIAL HOLD")
		return
	_target = body
	_generation = int(body.generation)
	_cell = material_cell
	_point_material = (body.hull_transform() as Transform3D).affine_inverse() * at
	_distance = muzzle.distance_to(at)
	_length = maxf(_distance + 0.35, MIN_LENGTH)
	_note("ATTACHED")

func _note(reason: String) -> void:
	_reason = reason
	_show_for = 4.0

func _drop(reason: String) -> void:
	_target = null
	_cell = -1
	_generation = -1
	_tension = 0.0
	_panel_winch = 0
	_panel_winch_left = 0.0
	_distance = 0.0
	_length = 0.0
	_note(reason)

func _arm_braced() -> bool:
	for grip: Node3D in _app.physical_grips:
		if is_instance_valid(grip) and bool(grip.get("active")):
			return true
	return false

func _velocity(body: RigidBody3D, point: Vector3) -> Vector3:
	return body.linear_velocity + body.angular_velocity.cross(point - body.to_global(body.center_of_mass))

func _physics_process(dt: float) -> void:
	if not is_instance_valid(_ship) or (_cell < 0 and not _pending and _panel_pending.is_empty() and _panel_ray.is_empty() and _show_for <= 0.0):
		return
	var panel_live := _panel_live()
	if not panel_live:
		clear_panel_controls()
	var keyboard_live := _controls_live()
	var reel: bool = keyboard_live and _rig.hold_input(KEY_PERIOD)
	var pay: bool = keyboard_live and _rig.hold_input(KEY_SLASH)
	var live := keyboard_live
	if panel_live:
		if not _panel_pending.is_empty():
			var action := _panel_pending
			_panel_pending = ""
			if action == "rope_aim":
				_panel_ray = _capture_aim()
				if not is_instance_valid(_target):
					_note("AIM LOCKED")
			elif is_instance_valid(_target):
				_drop("RELEASED")
			elif _arm_braced():
				_note("RELEASE ARM GRIP FIRST")
			else:
				_attempt(_panel_ray)
			if action == "rope_hook":
				_panel_ray.clear()
		if _panel_winch_left > 0.0:
			reel = _panel_winch < 0
			pay = _panel_winch > 0
			_panel_winch_left = maxf(0.0, _panel_winch_left - dt)
	if not live:
		_pending = false
		_suspend_until_clear = true
	elif _suspend_until_clear and not reel and not pay and not Input.is_physical_key_pressed(KEY_COMMA):
		_suspend_until_clear = false
	if _pending:
		_pending = false
		if is_instance_valid(_target):
			_drop("RELEASED")
		elif _arm_braced():
			_note("RELEASE ARM GRIP FIRST")
		else:
			_attempt()
	if _cell >= 0 and (not is_instance_valid(_target) or _target.freeze or int(_target.get("generation")) != _generation or _target.get_cell(_cell).is_empty()):
		_drop("ANCHOR LOST")
	if is_instance_valid(_target) and _arm_braced():
		_drop("ARM BRACED")
	if is_instance_valid(_target):
		var muzzle := _ship.to_global(FAIRLEAD)
		var at: Vector3 = _target.hull_transform() * _point_material
		_distance = muzzle.distance_to(at)
		if _distance > MAX_RANGE * 1.05:
			_drop("LINE LIMIT")
		else:
			if panel_live or (live and not _suspend_until_clear):
				if reel and not pay:
					# Let load slow the finite motor, rather than moving the hull.
					var under_load := lerpf(1.0, 0.25, clampf(_tension / MAX_TENSION, 0.0, 1.0))
					_length = maxf(MIN_LENGTH, _length - REEL_RATE * under_load * dt)
				elif pay and not reel:
					_length = minf(MAX_RANGE, _length + PAY_RATE * dt)
			var extension := _distance - _length
			_tension = 0.0
			if extension > 0.0 and _distance > 0.001:
				var direction := (at - muzzle) / _distance
				var separation := (_velocity(_target, at) - _velocity(_ship, muzzle)).dot(direction)
				_tension = clampf(SPRING * extension + DAMPING * separation, 0.0, MAX_TENSION)
				var force := direction * _tension
				_ship.apply_force(force, muzzle - _ship.global_position)
				_target.apply_force(-force, at - _target.global_position)
			_draw_rope(muzzle, at)
	if not is_instance_valid(_target):
		_visual.hide()
	_show_for = maxf(0.0, _show_for - dt)
	_status.visible = not bool(_rig.get("menu_open")) and (is_instance_valid(_target) or _show_for > 0.0)
	if is_instance_valid(_target):
		var line_state := "TAUT" if _tension > 0.0 else "SLACK"
		_status.modulate = Color("#ffd685") if _tension > 0.0 else Color("#78e7e2")
		_status.text = "TETHER   %s    %.1f m / %.1f m    %.0f kN" % [line_state, _distance, _length, _tension / 1000.0]
	elif _show_for > 0.0:
		_status.modulate = Color("#78e7e2")
		_status.text = "TETHER   " + _reason

func _draw_rope(a: Vector3, b: Vector3) -> void:
	var d := b - a
	if d.length() < 0.002:
		_visual.hide()
		return
	var y := d.normalized()
	var reference := Vector3.RIGHT if absf(y.dot(Vector3.UP)) > 0.95 else Vector3.UP
	var x := y.cross(reference).normalized()
	var z := x.cross(y)
	_visual.global_transform = Transform3D(Basis(x, d, z), (a + b) * 0.5)
	_mat.albedo_color = Color("#ffc767") if _tension > 0.0 else Color("#57cfc9")
	_visual.show()

func snapshot() -> Dictionary:
	return {"attached": is_instance_valid(_target), "target_id": _target.get_instance_id() if is_instance_valid(_target) else 0, "cell_id": _cell,
		"length_m": _length, "distance_m": _distance, "tension_n": _tension, "reason": _reason,
		"panel_aim_locked": not _panel_ray.is_empty(), "panel_reel_seconds": _panel_winch_left}
