extends "res://tests/astromecha/arms/application_probe.gd"
## Native application mechanics with ordinary keyboard/aim adapters. Mounted
## firing uses the fixed-step intent queue because headless pointer capture is
## unavailable. Actual LMB/pointer behaviour remains a browser predicate.
func _exercise() -> void:
	await _ticks(10)
	_check("ordinary application and pinned backend", app.backend_valid and PhysicsServer3D.get_class() == "RapierPhysicsServer3D")
	_check("ordinary flight remains arm free", app.physical_arms.is_empty() and absf(app.ship.mass - 14000.0) < 0.1)
	_press(KEY_BACKSLASH)
	await _ticks(30)
	_check("ordinary Backslash enters explicit arm course", app.physical_arms.size() == 1 and app.physical_grips.size() == 1)
	if app.physical_arms.size() != 1:
		_finish()
		return
	var arm: Node3D = app.physical_arms[0]
	var grip: Node3D = app.physical_grips[0]
	var aggregate: Dictionary = arm.assembly_snapshot()
	_check("heavy assembly retains fourteen tonnes", absf(float(aggregate.total_mass_kg) - 14000.0) < 0.1, aggregate.total_mass_kg)
	_check("residual hull mass excludes physical links", absf(app.ship.mass - 12800.0) < 0.1, app.ship.mass)
	_check("real arm colliders remain enabled", arm.get_bodies().all(func(body: RigidBody3D) -> bool: return body.collision_mask & 2 != 0 and body.get_shape_owners().size() > 0))
	_check("course starts in manual flight", app.ship.flight_mode == "manual")
	_press(KEY_U)
	await _ticks(3)
	_aim_at_surface()
	_press(KEY_I)
	stage = "reach"
	await _ticks(120)
	_check("ordinary reach request admitted", arm.state == "reaching", app.arm_controls.snapshot())
	stage = "main_burn"
	_key(KEY_W, true)
	await _ticks(18)
	_key(KEY_W, false)
	_press(KEY_X)
	await _ticks(15)
	var burn_speed: float = app.ship.linear_velocity.length()
	_check("finite engines establish approach momentum", burn_speed > 0.2, burn_speed)
	stage = "retrograde"
	_key(KEY_B, true)
	for _tick in range(300):
		await _ticks(1)
		if app.ship.linear_velocity.length() < 0.18:
			break
	_key(KEY_B, false)
	await _ticks(8)
	_check("retrograde burn sheds approach speed", app.ship.linear_velocity.length() < burn_speed * 0.65, app.ship.linear_velocity.length())
	stage = "contact"
	var contact_seen: bool = false
	var acquired: bool = false
	for _tick in range(3000):
		await _ticks(1)
		var state: Dictionary = arm.snapshot()
		contact_seen = contact_seen or int(state.contact_count) > 0
		if bool(grip.candidate.get("available", false)) and (contact_seen or float(grip.candidate.get("distance_m", 1.0)) < 0.015):
			_press(KEY_O)
			await _ticks(3)
			acquired = grip.active
			if acquired:
				break
		if _tick % 18 == 0:
			_key(KEY_Z, app.ship.linear_velocity.length() < 0.15 and not contact_seen)
		elif _tick % 18 == 6:
			_key(KEY_Z, false)
	_key(KEY_Z, false)
	_check("actual arm environment contact observed", contact_seen, arm.snapshot())
	_check("ordinary O acquires bounded physical grip", acquired, grip.snapshot())
	if not acquired:
		_finish()
		return
	stage = "hold"
	await _ticks(240)
	_check("anchored initial state", grip.active, grip.snapshot())
	app.rig.tool.fired.connect(_on_shot)
	_press(KEY_G)
	_check("ordinary G selects low impulse excavation pulse", app.rig.tool.mode == "chip")
	for attempt in range(8):
		stage = "anchored_chip_" + str(attempt)
		var found: bool = await _aim_clear_material()
		_check("tool-accessible material outside grip support " + str(attempt), found,
			{"tool": app.rig.tool.get_status(), "material_selection": _last_aim_receipt})
		if not found: break
		var before: Dictionary = app.get_arm_physics_observation()
		_shot_before = before
		var shots: int = app.rig.tool.shots_fired
		# Headless fire-intent adapter; trusted LMB remains a browser predicate.
		app.rig.request_fire()
		await _ticks(2)
		await _ticks(24)
		_check("fixed-step mounted anchored shot " + str(attempt), app.rig.tool.shots_fired > shots, app.rig.tool.last_receipt)
		_check("attachment validity after excavation " + str(attempt), not grip.active or grip.validate_attachment() == "valid", grip.snapshot())
		if not grip.active: break
	if grip.active:
		await _destroy_support_fixture(grip)
	_finish()

var _shot_before: Dictionary = {}
var shot_records: Array = []
var support_record: Dictionary = {}
var _last_aim_receipt: Dictionary = {}

func _destroy_support_fixture(grip: Node3D) -> void:
	stage = "support_removal_fixture"
	var state: Dictionary = grip.snapshot()
	var target: RigidBody3D = instance_from_id(int(state.body_instance_id))
	var support: int = int(state.cell_id)
	var shape: int = target._shape_cell_ids.find(support)
	var cell: Dictionary = target.get_cell(support)
	_check("destruction fixture resolves exact supporting material", shape >= 0 and not cell.is_empty(), state)
	if shape < 0 or cell.is_empty(): return
	var before: Dictionary = app.get_arm_physics_observation()
	# Deliberate material-lifecycle fixture: this direct destruction transaction
	# is NOT a mounted shot or ordinary player input. It deposits finite damage
	# energy and zero external momentum into the actual supporting shape.
	var receipt: Dictionary = app.field.apply_tool_hit({"collider": target, "shape": shape,
		"position": grip.anchor_world(), "normal": grip.contact_normal_world()}, {
		"mode": "chip", "impulse_world_ns": Vector3.ZERO, "radius_m": 0.1,
		"energy_j": 2.0 * app.field.fracture_threshold(cell) / 0.92})
	var after: Dictionary = app.get_arm_physics_observation()
	var dp: Vector3 = after.closed_system.linear_momentum_ns - before.closed_system.linear_momentum_ns
	var dl: Vector3 = after.closed_system.angular_momentum_world_nms - before.closed_system.angular_momentum_world_nms
	_check("actual field removes supporting cell", int(receipt.detached_count) > 0 and target.get_cell(support).is_empty(), receipt)
	_check("missing supporting material invalidates attachment", grip.validate_attachment() == "support_removed", grip.snapshot())
	_check("support fracture preserves closed linear momentum below 2Ns", dp.length() < 2.0, dp)
	_check("support fracture preserves closed angular momentum below 2Nms", dl.length() < 2.0, dl)
	# The ordinary physics-step entry performs retirement before any new wrench.
	# We invoke it once synchronously to isolate release from the next solver step;
	# its frame fence prevents double actuation by the automatic callback.
	var velocities_before: Dictionary = _native_velocities()
	grip.step(1.0 / 60.0)
	var velocities_after: Dictionary = _native_velocities()
	var largest_linear_change: float = 0.0
	var largest_angular_change: float = 0.0
	for identity: int in velocities_before:
		if velocities_after.has(identity):
			largest_linear_change = maxf(largest_linear_change, (velocities_after[identity].linear - velocities_before[identity].linear).length())
			largest_angular_change = maxf(largest_angular_change, (velocities_after[identity].angular - velocities_before[identity].angular).length())
	_check("invalid grip retired on physical step", not grip.active and grip.last_reason == "support_removed", grip.snapshot())
	_check("support-release causes no instantaneous linear velocity change", largest_linear_change == 0.0, largest_linear_change)
	_check("support-release causes no instantaneous angular velocity change", largest_angular_change == 0.0, largest_angular_change)
	_check("retired grip clears material reference", int(grip.snapshot().body_instance_id) == 0 and int(grip.snapshot().cell_id) == -1, grip.snapshot())
	support_record = {"fixture": "direct_finite_energy_zero_impulse_actual_support_fracture", "support_cell_id": support,
		"receipt": SERIAL.serial_mechanics(receipt), "before": SERIAL.serial_mechanics(before), "after": SERIAL.serial_mechanics(after),
		"linear_residual_ns": SERIAL.serial_mechanics(dp), "angular_residual_nms": SERIAL.serial_mechanics(dl),
		"release_linear_velocity_change_m_s": largest_linear_change, "release_angular_velocity_change_rad_s": largest_angular_change,
		"retired_grip": SERIAL.serial_mechanics(grip.snapshot())}
	await _ticks(30)
	_check("support removal remains released without duplicate acquisition", not grip.active and grip.acquisition_count == 1, grip.snapshot())

func _native_velocities() -> Dictionary:
	var result: Dictionary = {}
	var bodies: Array = [app.ship] + app.physical_arms[0].get_bodies() + app.field.bodies
	for body: RigidBody3D in bodies:
		if is_instance_valid(body):
			result[body.get_instance_id()] = {"linear": PhysicsServer3D.body_get_state(body.get_rid(), PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY),
				"angular": PhysicsServer3D.body_get_state(body.get_rid(), PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY)}
	return result

func _aim_clear_material() -> bool:
	# The earlier fixed screen search could aim at the same broad material cell
	# as the port grip. Support removal is valid mechanics, but it prematurely
	# ended the unrelated-excavation campaign. Inspect actual exposed faces as
	# candidate aim points, then accept only the real mounted ray after ordinary
	# mouse-delta aiming. No target, weapon arc, body or impulse is overridden.
	var points: Array[Dictionary] = []
	var mount: Node3D = app.rig.artwork.get_hardpoint("tool_mount")
	var origin: Vector3 = mount.global_position
	var forward: Vector3 = -app.ship.global_basis.z.normalized()
	var damage_radius: float = float(app.rig.tool.MODES[app.rig.tool.mode].radius_m)
	var grip: Node3D = app.physical_grips[0]
	var support: Dictionary = grip.snapshot()
	for body: RigidBody3D in app.field.bodies:
		var present: Dictionary = {}
		for cell: Dictionary in body.cells:
			present[int(cell.id)] = true
		for cell: Dictionary in body.cells:
			if body.get_instance_id() == int(support.body_instance_id) and int(cell.id) == int(support.cell_id):
				continue
			for face: Dictionary in cell.faces:
				if int(face.neighbour) >= 0 and present.has(int(face.neighbour)):
					continue
				var center := Vector3.ZERO
				for vertex: Vector3 in face.points:
					center += vertex
				center /= face.points.size()
				var point: Vector3 = body.hull_transform() * center
				var angle: float = forward.angle_to((point - origin).normalized())
				if angle < deg_to_rad(app.rig.tool.max_gimbal_degrees - 1.0):
					points.append({"point": point, "angle": angle})
	points.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.angle) < float(b.angle))
	_last_aim_receipt = {"candidate_count": points.size(), "support_cell_id": int(support.cell_id), "reason": "no_safe_actual_ray"}
	for candidate: Dictionary in points:
		var point: Vector3 = candidate.point
		var camera: Camera3D = app.rig.get_camera()
		var desired: Vector2 = camera.unproject_position(point)
		app.rig._accumulate_mouse_motion((desired-app.rig._aim_screen())/float(app.rig.settings.mouse_sensitivity))
		await _ticks(6)
		var hit: Dictionary = app.rig.tool.current_hit
		if app.rig.tool.aim_limited or hit.is_empty() or not app.field.bodies.has(hit.get("collider")) or int(hit.get("shape", -1)) < 0:
			continue
		var body: RigidBody3D = hit.collider
		var hit_cell: int = body.cell_for_shape(int(hit.shape), hit.position)
		var support_distance: float = INF
		if body.get_instance_id() == int(support.body_instance_id):
			if hit_cell == int(support.cell_id):
				continue
			var support_cell: Dictionary = body.get_cell(int(support.cell_id))
			var local: Vector3 = body.hull_transform().affine_inverse() * (hit.position as Vector3)
			for vertex: Vector3 in support_cell.vertices:
				support_distance = minf(support_distance, vertex.distance_to(local))
			# The field distributes neighbour damage by minimum vertex distance.
			# Keep the supporting cell outside that actual authored damage radius.
			if support_distance <= damage_radius + 0.05:
				continue
		_last_aim_receipt = {"body_id": body.get_instance_id(), "cell_id": hit_cell,
			"support_body_id": int(support.body_instance_id), "support_cell_id": int(support.cell_id),
			"support_min_vertex_distance_m": support_distance if is_finite(support_distance) else -1.0,
			"actual_hit_world_m": hit.position, "candidate_world_m": point,
			"reason": "actual_mounted_ray_clear_of_support_damage"}
		return true
	return false

func _on_shot(receipt: Dictionary) -> void:
	var after: Dictionary = app.get_arm_physics_observation()
	var dp: Vector3 = after.closed_system.linear_momentum_ns - _shot_before.closed_system.linear_momentum_ns
	var external: Vector3 = after.external_linear_impulse_ns - _shot_before.external_linear_impulse_ns
	var dl: Vector3 = after.closed_system.angular_momentum_world_nms - _shot_before.closed_system.angular_momentum_world_nms
	var angular: Vector3 = after.external_angular_impulse_world_nms - _shot_before.external_angular_impulse_world_nms
	shot_records.append({"receipt": SERIAL.serial_mechanics(receipt), "before": SERIAL.serial_mechanics(_shot_before),
		"after": SERIAL.serial_mechanics(after), "linear_residual_ns": SERIAL.serial_mechanics(dp-external),
		"angular_residual_nms": SERIAL.serial_mechanics(dl-angular)})
	_check("actual mounted ray hits material", bool(receipt.get("hit", false)), receipt)
	_check("closed instantaneous shot linear residual below 2Ns", (dp-external).length() < 2.0, dp-external)

func _finish() -> void:
	_check("all eight mounted excavation shots executed", shot_records.size() == 8, shot_records.size())
	_check("exact supporting-material removal fixture executed", not support_record.is_empty(), support_record.get("support_cell_id", -1))
	var report: Dictionary = {"suite":"arm_recoil_lifecycle", "checks":cases.size(),"failures":failures,"cases":cases,"samples":samples,"shots":shot_records,
		"support_removal": support_record, "backend_3d":PhysicsServer3D.get_class(),"rapier_version":str(PhysicsServer3D.call("get_version")),"engine":Engine.get_version_info().string,
		"evidence": "native_application_mounted_tool_and_material_lifecycle", "headless_aim_adapter": true, "headless_fire_intent_adapter": true,
		"is_exported": not OS.has_feature("editor"), "main_scene": str(ProjectSettings.get_setting("application/run/main_scene")),
		"actual_pointer_and_LMB": "qualified_separately_in_browser", "support_removal_is_direct_fixture": true, "owner_acceptance": false}
	var file := FileAccess.open(report_path,FileAccess.WRITE)
	if file: file.store_string(JSON.stringify(report)+"\n")
	print("ASTROMECHA_ARM_RECOIL_RESULT "+JSON.stringify({"checks":cases.size(),"failures":failures,"report":report_path,"shots":shot_records.size(),
		"is_exported": not OS.has_feature("editor"), "main_scene": str(ProjectSettings.get_setting("application/run/main_scene")),
		"backend_3d":PhysicsServer3D.get_class(),"rapier_version":str(PhysicsServer3D.call("get_version")),"engine":Engine.get_version_info().string}))
	get_tree().quit(0 if failures == 0 else 1)
