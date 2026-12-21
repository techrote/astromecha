extends Node3D
## Experimental in-game traversal. No damage, target teleport or release impulse.
const MAX_RANGE := 125.0
const MIN_LENGTH := 9.0
const REEL_RATE := 10.0
const PAY_RATE := 15.0
const SPRING := 22000.0
const DAMPING := 16000.0
const MAX_TENSION := 170000.0
const GUIDE_SAMPLES := 24
const QUERY_LIMIT := 192
const MAX_BENDS := 8
const WRAP_RECOVERY_S := 0.24
const WRAP_RETRY_S := 0.075
const FAIRLEAD := Vector3(0.0, 0.0, -1.75)

var _app: Node3D
var _ship: RigidBody3D
var _rig: Node3D
var _target: RigidBody3D
var _generation := -1
var _cell := -1
var _point_material := Vector3.ZERO
var _normal_material := Vector3.ZERO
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
var _wrap_body: RigidBody3D
var _wrap_gen := -1
var _bend_local := PackedVector3Array()
var _path := PackedVector3Array()
var _direct_blocked := false
var _path_clear := false
var _wrap_queries := 0
var _retry_left := 0.0
var _blocked_for := 0.0
var _clear_frames := 0
var _plane_attempt := 0
var _visuals: Array[MeshInstance3D] = []
var _mat: StandardMaterial3D
var _status: Label

func configure(app: Node3D, ship: RigidBody3D, rig: Node3D) -> void:
	_app = app
	_ship = ship
	_rig = rig
	var mesh := CylinderMesh.new()
	mesh.top_radius = 0.060
	mesh.bottom_radius = 0.060
	mesh.height = 1.0
	mesh.radial_segments = 6
	_mat = StandardMaterial3D.new()
	_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	for i in range(MAX_BENDS + 1):
		var segment := MeshInstance3D.new()
		segment.name = "TetherSegment%d" % i
		segment.mesh = mesh
		segment.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		segment.material_override = _mat
		segment.hide()
		add_child(segment)
		_visuals.append(segment)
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
	var frame: Transform3D = body.hull_transform()
	_point_material = frame.affine_inverse() * at
	_normal_material = (frame.basis.transposed() * (hit.normal as Vector3)).normalized()
	_distance = muzzle.distance_to(at)
	_length = maxf(_distance + 0.35, MIN_LENGTH)
	_note("ATTACHED")

func _note(reason: String) -> void:
	_reason = reason
	_show_for = 4.0

func _drop(reason: String) -> void:
	_target = null
	_path.clear()
	_clear_wrap()
	_direct_blocked = false
	_path_clear = false
	_wrap_queries = 0
	_retry_left = 0.0
	_blocked_for = 0.0
	_plane_attempt = 0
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

func _velocity(body: RigidBody3D, point: Vector3, native: bool = false) -> Vector3:
	if native and body.has_method("velocity_at_world"):
		return body.velocity_at_world(point)
	return body.linear_velocity + body.angular_velocity.cross(point - body.to_global(body.center_of_mass))

func _clear_wrap() -> void:
	_wrap_body = null
	_wrap_gen = -1
	_bend_local.clear()
	_clear_frames = 0

func _routing_ray(a: Vector3, b: Vector3, excluded: Array[RID]) -> Dictionary:
	if _wrap_queries >= QUERY_LIMIT:
		# Running out of budget must not be confused with open space.
		return {"query_limited": true}
	_wrap_queries += 1
	var ray := PhysicsRayQueryParameters3D.create(a, b, 3, excluded)
	ray.hit_from_inside = true
	return _ship.get_world_3d().direct_space_state.intersect_ray(ray)

func _obstruction(a: Vector3, b: Vector3, excluded: Array[RID], terminal: bool = false) -> Dictionary:
	if a.distance_squared_to(b) < 0.000001:
		return {}
	var hit := _routing_ray(a, b, excluded)
	if terminal and not hit.is_empty() and hit.get("collider") == _target and (hit.position as Vector3).distance_squared_to(b) <= 0.0121:
		return {}
	return hit

func _certify(path: PackedVector3Array, excluded: Array[RID], buffer: bool = false) -> bool:
	for i in range(path.size() - 1):
		var a := path[i]
		var b := path[i + 1]
		var terminal := i + 2 == path.size()
		if not _obstruction(a, b, excluded, terminal).is_empty():
			return false
		if buffer and a.distance_squared_to(b) > 0.0001:
			# A small parallel cross-section check protects the visible rope.
			# At the actual anchor these offsets converge to its exact metal cell.
			var d := (b - a).normalized()
			var u := d.cross(Vector3.UP if absf(d.y) < 0.90 else Vector3.RIGHT).normalized() * 0.065
			var v := d.cross(u)
			for offset: Vector3 in [u, -u, v, -v]:
				var finish := b if terminal else b + offset
				if not _obstruction(a + offset, finish, excluded, terminal).is_empty():
					return false
	return true

func _cached_path(a: Vector3, b: Vector3) -> PackedVector3Array:
	var route := PackedVector3Array([a])
	if is_instance_valid(_wrap_body):
		var frame: Transform3D = _wrap_body.hull_transform()
		for q in _bend_local:
			route.append(frame * q)
	route.append(b)
	return route

func _plan(a: Vector3, b: Vector3, body: RigidBody3D, excluded: Array[RID], prior: PackedVector3Array) -> PackedVector3Array:
	if not body.has_method("hull_transform") or not body.has_method("center_world") or body.freeze:
		return PackedVector3Array()
	var center: Vector3 = body.center_world()
	var radius := float(body.get("maximum_radius_m")) + 4.0
	if radius <= 4.0 or radius > MAX_RANGE:
		return PackedVector3Array()
	var u := (b - center).normalized()
	if u.length_squared() < 0.5:
		u = (a - center).normalized()
	var normal := u.cross(a - center).normalized()
	if normal.length_squared() < 0.5:
		normal = u.cross(Vector3.UP if absf(u.y) < 0.90 else Vector3.RIGHT).normalized()
	var v := normal.cross(u).normalized()
	if _plane_attempt % 3 == 1:
		v = v.rotated(u, 0.42)
	elif _plane_attempt % 3 == 2:
		v = v.rotated(u, -0.42)
	var guide: Array[Vector3] = []
	var valid: Array[bool] = []
	var entry: Array[bool] = []
	var exit: Array[bool] = []
	var edge: Array[bool] = []
	var neck_exit: Array[bool] = []
	var has_neck := false
	var neck := b
	if body == _target and _normal_material.length_squared() > 0.5:
		var frame: Transform3D = body.hull_transform()
		neck = b + (frame.basis * _normal_material).normalized() * 0.48
		has_neck = _obstruction(neck, b, excluded, true).is_empty()
	for i in range(GUIDE_SAMPLES):
		var angle := TAU * float(i) / GUIDE_SAMPLES
		var direction := u * cos(angle) + v * sin(angle)
		var hit := _routing_ray(center + direction * radius, center, excluded)
		var ok: bool = hit.get("collider") == body
		valid.append(ok)
		var point: Vector3 = hit.get("position", center)
		# A little clearance for chord loss around a tessellated exterior.
		guide.append(point + direction * clampf(center.distance_to(point) * 0.060, 0.26, 2.0))
	for i in range(GUIDE_SAMPLES):
		entry.append(valid[i] and _obstruction(a, guide[i], excluded).is_empty())
		exit.append(valid[i] and _obstruction(guide[i], b, excluded, true).is_empty())
		neck_exit.append(has_neck and valid[i] and not exit[i] and _obstruction(guide[i], neck, excluded).is_empty())
		var j := (i + 1) % GUIDE_SAMPLES
		edge.append(valid[i] and valid[j] and _obstruction(guide[i], guide[j], excluded).is_empty())
	var options: Array[Dictionary] = []
	var seen: Dictionary = {}
	for i in range(GUIDE_SAMPLES):
		if not entry[i]:
			continue
		for sign_value: int in [-1, 1]:
			var path := PackedVector3Array([a])
			var j := i
			var cost := a.distance_to(guide[i])
			for count in range(MAX_BENDS):
				path.append(guide[j])
				if exit[j] or (neck_exit[j] and count + 1 < MAX_BENDS):
					var candidate := path.duplicate()
					if not exit[j]:
						candidate.append(neck)
					candidate.append(b)
					var score := cost + (guide[j].distance_to(b) if exit[j] else guide[j].distance_to(neck) + neck.distance_to(b))
					if prior.size() > 2:
						score += minf(2.0, prior[1].distance_to(path[1]) * 0.12)
					var id := str(candidate)
					if not seen.has(id):
						seen[id] = true
						options.append({"cost": score, "path": candidate})
				var next := posmod(j + sign_value, GUIDE_SAMPLES)
				if not edge[j if sign_value == 1 else next]:
					break
				cost += guide[j].distance_to(guide[next])
				j = next
	options.sort_custom(func(x: Dictionary, y: Dictionary) -> bool: return float(x.cost) < float(y.cost))
	for i in range(mini(6, options.size())):
		var proposed: PackedVector3Array = options[i].path
		if _certify(proposed, excluded, true):
			return proposed
		if _wrap_queries >= QUERY_LIMIT:
			break
	return PackedVector3Array()

func _route(a: Vector3, b: Vector3, dt: float) -> PackedVector3Array:
	_wrap_queries = 0
	_retry_left = maxf(0.0, _retry_left - dt)
	var excluded := _excluded()
	var hit := _obstruction(a, b, excluded, true)
	_direct_blocked = not hit.is_empty()
	if _bend_local.size() > 0 and (not is_instance_valid(_wrap_body) or _wrap_body.freeze or int(_wrap_body.get("generation")) != _wrap_gen):
		_drop("WRAP LOST")
		return PackedVector3Array()
	var cached := _cached_path(a, b)
	if not _direct_blocked:
		_clear_frames += 1
		if cached.size() == 2 or _clear_frames >= 4 or not _certify(cached, excluded, true):
			_clear_wrap()
			_blocked_for = 0.0
			return PackedVector3Array([a, b])
		_blocked_for = 0.0
		return cached
	else:
		_clear_frames = 0
	if cached.size() > 2 and _certify(cached, excluded, true):
		_blocked_for = 0.0
		return cached
	if _retry_left <= 0.0:
		_retry_left = WRAP_RETRY_S
		var body = hit.get("collider")
		if body is RigidBody3D:
			var replanned := _plan(a, b, body, excluded, cached)
			if replanned.size() > 2:
				_wrap_body = body
				_wrap_gen = int(body.get("generation"))
				_bend_local.clear()
				var inverse: Transform3D = body.hull_transform().affine_inverse()
				for i in range(1, replanned.size() - 1):
					_bend_local.append(inverse * replanned[i])
				_blocked_for = 0.0
				return replanned
			_plane_attempt += 1
	# Never load or render an uncertified straight line through a rock.
	_blocked_for += dt
	if _blocked_for >= WRAP_RECOVERY_S:
		_drop("PATH BLOCKED")
	return PackedVector3Array()

func _solve_forces(path: PackedVector3Array, dt: float) -> void:
	var dirs := PackedVector3Array()
	var length_rate := 0.0
	var n := path.size()
	_distance = 0.0
	for i in range(n - 1):
		var delta := path[i + 1] - path[i]
		var d := delta.length()
		var unit := delta / maxf(d, 0.001)
		_distance += d
		dirs.append(unit)
		var body0: RigidBody3D = _ship if i == 0 else _wrap_body
		var body1: RigidBody3D = _target if i + 2 == n else _wrap_body
		length_rate += (_velocity(body1, path[i + 1], n > 2) - _velocity(body0, path[i], n > 2)).dot(unit)
	var extension := _distance - _length
	var target_tension := 0.0
	if extension > 0.0:
		target_tension = clampf(SPRING * extension + DAMPING * length_rate, 0.0, MAX_TENSION)
	_tension = minf(target_tension, _tension + MAX_TENSION * dt * 5.0) if n > 2 else target_tension
	if _tension <= 0.0:
		return
	_ship.apply_force(dirs[0] * _tension, path[0] - _ship.global_position)
	_target.apply_force(-dirs[-1] * _tension, path[-1] - _target.global_position)
	for i in range(1, n - 1):
		# Equal/opposite adjacent span forces react on the actual guide owner.
		var force := (dirs[i] - dirs[i - 1]) * _tension
		_wrap_body.apply_force(force, path[i] - _wrap_body.global_position)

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
		_path = _route(muzzle, at, dt)
		_path_clear = _path.size() >= 2
		if not _path_clear:
			_tension = 0.0
			_distance = 0.0
		elif _path_length(_path) > MAX_RANGE * 1.05:
			_drop("LINE LIMIT")
		else:
			if panel_live or (live and not _suspend_until_clear):
				if reel and not pay:
					var under_load := lerpf(1.0, 0.25, clampf(_tension / MAX_TENSION, 0.0, 1.0))
					_length = maxf(MIN_LENGTH, _length - REEL_RATE * under_load * dt)
				elif pay and not reel:
					_length = minf(MAX_RANGE, _length + PAY_RATE * dt)
			_solve_forces(_path, dt)
	_draw_path()
	_show_for = maxf(0.0, _show_for - dt)
	_status.visible = not bool(_rig.get("menu_open")) and (is_instance_valid(_target) or _show_for > 0.0)
	if is_instance_valid(_target):
		var line_state := "TAUT" if _tension > 0.0 else "SLACK"
		if not _path_clear:
			line_state = "ROUTING"
		elif _path.size() > 2:
			line_state = "WRAP / " + line_state
		_status.modulate = Color("#ffd685") if _tension > 0.0 else Color("#78e7e2")
		_status.text = "TETHER   %s    %.1f m / %.1f m    %.0f kN" % [line_state, _distance, _length, _tension / 1000.0]
	elif _show_for > 0.0:
		_status.modulate = Color("#78e7e2")
		_status.text = "TETHER   " + _reason

func _path_length(p: PackedVector3Array) -> float:
	var total := 0.0
	for i in range(p.size() - 1):
		total += p[i].distance_to(p[i + 1])
	return total

func _draw_path() -> void:
	var visible_segments := maxi(0, _path.size() - 1)
	_mat.albedo_color = Color("#ffc767") if _tension > 0.0 else Color("#57cfc9")
	for i in range(_visuals.size()):
		var segment := _visuals[i]
		if i >= visible_segments:
			segment.hide()
			continue
		var a := _path[i]
		var d := _path[i + 1] - a
		if d.length() < 0.002:
			segment.hide()
			continue
		var y := d.normalized()
		var reference := Vector3.RIGHT if absf(y.dot(Vector3.UP)) > 0.95 else Vector3.UP
		var x := y.cross(reference).normalized()
		var z := x.cross(y)
		segment.global_transform = Transform3D(Basis(x, d, z), a + d * 0.5)
		segment.show()

func timing_subject() -> Dictionary:
	return {"body": _target if is_instance_valid(_target) else null, "cell_id": _cell,
		"generation": _generation, "reason": _reason}

func snapshot() -> Dictionary:
	return {"attached": is_instance_valid(_target), "target_id": _target.get_instance_id() if is_instance_valid(_target) else 0, "cell_id": _cell,
		"length_m": _length, "distance_m": _distance, "tension_n": _tension, "reason": _reason,
		"panel_aim_locked": not _panel_ray.is_empty(), "panel_reel_seconds": _panel_winch_left,
		"path_m": _path.duplicate(), "bend_count": maxi(0, _path.size() - 2), "path_clear": _path_clear,
		"direct_blocked": _direct_blocked, "wrap_queries": _wrap_queries,
		"wrap_body_id": _wrap_body.get_instance_id() if is_instance_valid(_wrap_body) else 0}
