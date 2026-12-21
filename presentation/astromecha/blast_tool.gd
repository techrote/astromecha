extends Node3D
## One fixed-step tool authority. Camera chooses an aim point; the physical mount
## supplies the actual firing origin and limited direction. The field owns target
## impulse and fracture; this node owns the equal shooter reaction exactly once.

signal fired(receipt: Dictionary)
signal timing_changed(reason: String)

const MODES: Dictionary = {
	"impact": {"label": "IMPACT DRIVER", "impulse_ns": 1200.0, "energy_j": 4000000.0, "radius_m": 4.0, "cadence_s": 1.35, "range_m": 600.0},
	"chip": {"label": "EXCAVATION PULSE", "impulse_ns": 200.0, "energy_j": 400000.0, "radius_m": 1.8, "cadence_s": 0.24, "range_m": 360.0},
}

var mode: String = "impact"
var cooldown_s: float = 0.0
var shots_fired: int = 0
var cumulative_shooter_recoil_ns := Vector3.ZERO
var cumulative_shooter_world_angular_impulse_nms := Vector3.ZERO
var total_detached_mass_kg: float = 0.0
var total_reworked_mass_kg: float = 0.0
var total_detached_count: int = 0
var last_receipt: Dictionary = {}
var aim_direction_world: Vector3 = Vector3.FORWARD
var aim_point_world: Vector3 = Vector3.ZERO
var aim_limited: bool = false
var current_hit: Dictionary = {}
var ship: RigidBody3D
var field: Node3D
var artwork: Node3D
var max_gimbal_degrees: float = 35.0
var aim_override_enabled: bool = false
var aim_override_world: Vector3 = Vector3.ZERO
var _effects: Array[Dictionary] = []
var _shot_flash: float = 0.0
var _effect_rng := RandomNumberGenerator.new()
var _muzzle_flash: MeshInstance3D
var _suppressed: bool = false
const TIMING_WINDOW_S := 8.0
const TIMING_DROP_WINDOW_S := 2.5
var _timing_ref: WeakRef
var _timing_id := 0
var _timing_generation := -1
var _timing_cell := -1
var _timing_mode := ""
var _timing_seconds := 0.0
var _timing_released := false
var _timing_screen := Vector2.ZERO
var _timing_reason := "SAFE"
var _timing_wait := ""
var _view_hit: Dictionary = {}

# Research observer only. These values never participate in game authority.
var lab_requested_fire: bool = false
var lab_fire_eligible: bool = false
var lab_requested_screen: Vector2 = Vector2.ZERO
var lab_view_direction: Vector3 = Vector3.FORWARD
var lab_view_origin: Vector3 = Vector3.ZERO
var lab_aim_tick: int = -1
var lab_aim_us: int = -1
var lab_aim_render_frame: int = -1
var lab_view_target: Vector3 = Vector3.ZERO
var lab_effective_target: Vector3 = Vector3.ZERO
var lab_retained_target: bool = false
var lab_muzzle_origin: Vector3 = Vector3.ZERO
var lab_view_hit_id: int = 0
var lab_muzzle_hit_id: int = 0
var lab_last_shot_tick: int = -1

func setup(body: RigidBody3D, asteroid_field: Node3D, craft_artwork: Node3D) -> void:
	ship = body
	field = asteroid_field
	artwork = craft_artwork
	_effect_rng.seed = 1993
	name = "MountedImpactTool"
	_muzzle_flash = MeshInstance3D.new()
	var flash := SphereMesh.new()
	flash.radius = 0.38
	flash.height = 0.7
	flash.radial_segments = 8
	flash.rings = 4
	_muzzle_flash.mesh = flash
	_muzzle_flash.material_override = _glow(Color(1.0, 0.67, 0.24))
	_muzzle_flash.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_muzzle_flash.visible = false
	add_child(_muzzle_flash)

func set_mode(new_mode: String) -> void:
	if MODES.has(new_mode):
		if mode != new_mode:
			cancel_timing("TOOL CHANGED")
		mode = new_mode

func cycle_mode() -> void:
	set_mode("chip" if mode == "impact" else "impact")

func toggle_timing(subject: Dictionary, aim_screen: Vector2) -> void:
	if _timing_ref != null:
		cancel_timing("CANCELLED")
		return
	var body = subject.get("body")
	var cell: int = int(subject.get("cell_id", -1))
	if not _timing_valid(body, int(subject.get("generation", -1)), cell):
		_timing_report("HOOK A DETACHED CHUNK")
		return
	_timing_ref = weakref(body)
	_timing_id = body.get_instance_id()
	_timing_generation = int(subject.generation)
	_timing_cell = cell
	_timing_mode = mode
	_timing_seconds = TIMING_WINDOW_S
	_timing_released = false
	_timing_screen = aim_screen
	_timing_wait = "CROSSING"
	_timing_report("ARMED")

func _timing_valid(body: Variant, generation: int, cell: int) -> bool:
	return is_instance_valid(body) and body is RigidBody3D and body.is_inside_tree() and not body.freeze \
		and body.has_method("get_cell") and bool(body.get("is_fragment")) and int(body.get("generation")) == generation \
		and cell >= 0 and not body.get_cell(cell).is_empty()

func _timing_report(reason: String) -> void:
	_timing_reason = reason
	timing_changed.emit(reason)

func cancel_timing(reason: String = "SAFE") -> void:
	if _timing_ref == null:
		return
	_timing_ref = null
	_timing_seconds = 0.0
	_timing_wait = ""
	_timing_report(reason)

func timing_is_armed() -> bool:
	return _timing_ref != null

func timing_snapshot() -> Dictionary:
	return {"armed": _timing_ref != null, "target_id": _timing_id, "cell_id": _timing_cell,
		"seconds": _timing_seconds, "reason": _timing_reason, "released": _timing_released, "waiting_for": _timing_wait}

func _live_hit_cell(hit: Dictionary, body: RigidBody3D) -> int:
	var shape: int = int(hit.get("shape", -1))
	var owners: Array = body.get("_shape_cell_ids")
	if shape < 0 or shape >= owners.size():
		return -1
	var id: int = int(owners[shape])
	return id if not body.get_cell(id).is_empty() else -1

func _timing_foreign_hit(origin: Vector3, direction: Vector3, target: RigidBody3D) -> bool:
	var range_m: float = float(MODES[mode].range_m)
	var query := PhysicsRayQueryParameters3D.create(origin, origin + direction * range_m)
	query.exclude = [ship.get_rid(), target.get_rid()]
	query.hit_from_inside = true
	return not ship.get_world_3d().direct_space_state.intersect_ray(query).is_empty()

func _step_timing(delta: float, aim_screen: Vector2, suppressed: bool, retained_target: Variant,
		tether: Dictionary, allowed: bool) -> void:
	if _timing_ref == null:
		return
	var body = _timing_ref.get_ref()
	if not _timing_valid(body, _timing_generation, _timing_cell):
		cancel_timing("CHUNK CHANGED")
		return
	if not allowed:
		cancel_timing("SAFE")
		return
	if mode != _timing_mode or aim_screen.distance_squared_to(_timing_screen) > 1.0 or retained_target != null or aim_override_enabled:
		cancel_timing("AIM OR TOOL CHANGED")
		return
	var current = tether.get("body")
	if is_instance_valid(current):
		if current != body or _timing_released:
			cancel_timing("TETHER CHANGED")
			return
	elif str(tether.get("reason", "")) == "RELEASED":
		if not _timing_released:
			_timing_released = true
			_timing_seconds = minf(_timing_seconds, TIMING_DROP_WINDOW_S)
			_timing_report("COAST WINDOW")
	else:
		cancel_timing("TETHER LOST")
		return
	_timing_seconds = maxf(0.0, _timing_seconds - delta)
	if _timing_seconds <= 0.0:
		cancel_timing("EXPIRED")
		return
	if suppressed:
		_timing_wait = "UNSUPPRESSED AIM"
		return
	var camera_body = _view_hit.get("collider")
	var muzzle_body = current_hit.get("collider")
	if (is_instance_valid(camera_body) and camera_body != body) or (is_instance_valid(muzzle_body) and muzzle_body != body):
		cancel_timing("OTHER BODY ON LINE")
		return
	if aim_limited or cooldown_s > 0.0 or camera_body != body or muzzle_body != body:
		_timing_wait = "NORMAL ARC" if aim_limited else ("COOLDOWN" if cooldown_s > 0.0 else "CROSSING")
		return
	var view_cell := _live_hit_cell(_view_hit, body)
	if view_cell < 0 or _live_hit_cell(current_hit, body) != view_cell:
		_timing_wait = "BOTH RAYS ON MATERIAL"
		return
	if _timing_foreign_hit(lab_view_origin, lab_view_direction, body) or _timing_foreign_hit(lab_muzzle_origin, aim_direction_world, body):
		cancel_timing("OTHER BODY BEHIND")
		return
	# Disarm before the stock shot: native fracture can retire this body
	# synchronously and no signal/re-entry may request a follow-up.
	_timing_ref = null
	_timing_seconds = 0.0
	_timing_wait = ""
	lab_requested_fire = true
	_fire(true)
	_timing_report("HIT" if bool(last_receipt.get("hit", false)) else "SHOT")

func tick(delta: float, requested_fire: bool, camera: Camera3D, aim_screen: Vector2, suppressed: bool = false,
		retained_target: Variant = null, tether: Dictionary = {}, timing_allowed: bool = false) -> void:
	cooldown_s = maxf(0.0, cooldown_s - delta)
	_suppressed = suppressed
	lab_requested_fire = requested_fire
	lab_fire_eligible = false
	if not is_instance_valid(ship) or not is_instance_valid(field) or not is_instance_valid(camera):
		return
	_update_aim(camera, aim_screen, retained_target)
	lab_fire_eligible = not suppressed and not aim_limited and cooldown_s <= 0.0
	if requested_fire:
		cancel_timing("MANUAL FIRE")
		if not suppressed and not aim_limited and cooldown_s <= 0.0:
			_fire()
	else:
		_step_timing(delta, aim_screen, suppressed, retained_target, tether, timing_allowed)

func _update_aim(camera: Camera3D, aim_screen: Vector2, retained_target: Variant = null) -> void:
	var range_m: float = float(MODES[mode].range_m)
	var view_origin: Vector3 = camera.project_ray_origin(aim_screen)
	lab_view_origin = view_origin
	lab_aim_tick = Engine.get_physics_frames()
	lab_aim_us = Time.get_ticks_usec()
	lab_aim_render_frame = Engine.get_process_frames()
	var view_direction: Vector3 = camera.project_ray_normal(aim_screen)
	var world: PhysicsDirectSpaceState3D = ship.get_world_3d().direct_space_state
	var view_query := PhysicsRayQueryParameters3D.create(view_origin, view_origin + view_direction * range_m)
	view_query.exclude = [ship.get_rid()]
	view_query.hit_from_inside = false
	var view_hit: Dictionary = world.intersect_ray(view_query)
	_view_hit = view_hit
	var view_target: Vector3 = view_hit.get("position", view_origin + view_direction * range_m)
	var lab_view_body: Object = view_hit.get("collider", null)
	lab_view_hit_id = lab_view_body.get_instance_id() if is_instance_valid(lab_view_body) else 0
	lab_requested_screen = aim_screen
	lab_view_direction = view_direction
	lab_view_target = view_target
	lab_retained_target = retained_target is Vector3
	if lab_retained_target:
		# Ordinary F+R world anchor; the HUD reprojects this same point. Ray queries
		# still start at the real muzzle and stop at the first physical obstruction.
		view_target = retained_target
	if aim_override_enabled:
		view_target = aim_override_world
	lab_effective_target = view_target
	var mount: Node3D = artwork.get_hardpoint("tool_mount")
	var mount_origin: Vector3 = mount.global_position if is_instance_valid(mount) else ship.global_position
	var desired: Vector3 = (view_target - mount_origin).normalized()
	var forward: Vector3 = -ship.global_basis.z.normalized()
	if desired.length_squared() < 0.5:
		desired = forward
	var angle: float = forward.angle_to(desired)
	var limit: float = deg_to_rad(max_gimbal_degrees)
	aim_limited = angle > limit
	if aim_limited:
		var axis: Vector3 = forward.cross(desired)
		if axis.length_squared() < 0.00000001:
			axis = ship.global_basis.y
		aim_direction_world = (Basis(axis.normalized(), limit) * forward).normalized()
	else:
		aim_direction_world = desired
	artwork.set_tool_direction(ship.global_basis.inverse() * aim_direction_world)
	var muzzle: Node3D = artwork.get_hardpoint("tool_muzzle")
	var origin: Vector3 = muzzle.global_position if is_instance_valid(muzzle) else mount_origin
	var query := PhysicsRayQueryParameters3D.create(origin, origin + aim_direction_world * range_m)
	query.exclude = [ship.get_rid()]
	query.hit_from_inside = true
	current_hit = world.intersect_ray(query)
	var lab_muzzle_body: Object = current_hit.get("collider", null)
	lab_muzzle_hit_id = lab_muzzle_body.get_instance_id() if is_instance_valid(lab_muzzle_body) else 0
	lab_muzzle_origin = origin
	aim_point_world = current_hit.get("position", origin + aim_direction_world * range_m)

func _fire(timed: bool = false) -> void:
	var spec: Dictionary = MODES[mode]
	var muzzle: Node3D = artwork.get_hardpoint("tool_muzzle")
	var origin: Vector3 = muzzle.global_position if is_instance_valid(muzzle) else ship.global_position
	var impulse: Vector3 = aim_direction_world * float(spec.impulse_ns)
	var shot: Dictionary = {"impulse_world_ns": impulse, "energy_j": float(spec.energy_j),
		"radius_m": float(spec.radius_m), "mode": mode, "source_body": ship,
		"origin_world": origin, "physics_tick": Engine.get_physics_frames(), "shot_id": shots_fired + 1}
	# Position is the world-space offset from the body origin, as required by
	# RigidBody3D.apply_impulse. Recoil torque is consequently real and finite.
	ship.apply_impulse(-impulse, origin - ship.global_position)
	cumulative_shooter_recoil_ns -= impulse
	cumulative_shooter_world_angular_impulse_nms += origin.cross(-impulse)
	var receipt: Dictionary = {"hit": false, "detached_count": 0, "detached_mass_kg": 0.0,
		"reason": "miss", "impulse_world_ns": impulse, "impact_position": aim_point_world}
	if not current_hit.is_empty():
		receipt = field.apply_tool_hit(current_hit, shot)
		receipt["ray_hit"] = true
	shots_fired += 1
	lab_last_shot_tick = Engine.get_physics_frames()
	total_detached_count += int(receipt.get("detached_count", 0))
	# Subdividing an already detached obstruction does not excavate the same
	# material a second time. Keep first removal and subsequent work distinct.
	total_detached_mass_kg += float(receipt.get("newly_excavated_mass_kg", receipt.get("detached_mass_kg", 0.0)))
	total_reworked_mass_kg += float(receipt.get("reworked_mass_kg", 0.0))
	if timed:
		receipt["timing_assist"] = true
		receipt["timing_target_id"] = _timing_id
	receipt["shot_id"] = shots_fired
	receipt["tool_mode"] = mode
	receipt["shooter_recoil_ns"] = -impulse
	receipt["firing_origin"] = origin
	last_receipt = receipt
	cooldown_s = float(spec.cadence_s)
	_shot_flash = 0.08
	artwork.tool_fired(1.0 if mode == "impact" else 0.28)
	_spawn_beam(origin, aim_point_world, mode == "impact")
	if not current_hit.is_empty():
		_spawn_impact(current_hit.get("position", aim_point_world), current_hit.get("normal", -aim_direction_world), mode == "impact")
	fired.emit(receipt)

func _process(delta: float) -> void:
	_shot_flash = maxf(0.0, _shot_flash - delta)
	if is_instance_valid(_muzzle_flash) and is_instance_valid(artwork):
		var muzzle: Node3D = artwork.get_hardpoint("tool_muzzle")
		_muzzle_flash.visible = _shot_flash > 0.0
		if is_instance_valid(muzzle):
			_muzzle_flash.global_position = muzzle.global_position
	for index in range(_effects.size() - 1, -1, -1):
		var effect: Dictionary = _effects[index]
		effect.life -= delta
		var node: Node3D = effect.node
		if effect.life <= 0.0:
			node.queue_free()
			_effects.remove_at(index)
			continue
		if effect.has("velocity"):
			node.position += (effect.velocity as Vector3) * delta
			node.scale = Vector3.ONE * clampf(float(effect.life) / float(effect.total), 0.06, 1.0)
		_effects[index] = effect

func get_status() -> Dictionary:
	return {"mode": mode, "label": MODES[mode].label, "ready": cooldown_s <= 0.0 and not aim_limited,
		"ready_fraction": 1.0 - cooldown_s / float(MODES[mode].cadence_s),
		"cooldown_s": cooldown_s, "shots_fired": shots_fired, "aim_limited": aim_limited,
		"aim_point_world": aim_point_world, "aim_direction_world": aim_direction_world,
		"detached_count": total_detached_count, "detached_mass_kg": total_detached_mass_kg,
		"reworked_mass_kg": total_reworked_mass_kg,
		"last_receipt": last_receipt, "visual_effect_count": _effects.size(), "suppressed": _suppressed}

func _spawn_beam(from: Vector3, to: Vector3, heavy: bool) -> void:
	# A bounded, short-lived luminous tracer is presentation only: no duplicate
	# mass, collision or target impulse lives in this effect.
	if _effects.size() >= 72:
		return
	var length_m: float = from.distance_to(to)
	if length_m < 0.05:
		return
	var beam := MeshInstance3D.new()
	var mesh := CylinderMesh.new()
	mesh.height = length_m
	mesh.top_radius = 0.055 if heavy else 0.025
	mesh.bottom_radius = mesh.top_radius
	mesh.radial_segments = 5
	beam.mesh = mesh
	beam.material_override = _glow(Color("f3be70") if heavy else Color("82c6d1"))
	beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(beam)
	beam.global_position = (from + to) * 0.5
	beam.quaternion = Quaternion(Vector3.UP, (to - from).normalized())
	_effects.append({"node": beam, "life": 0.065 if heavy else 0.035, "total": 0.065})

func _spawn_impact(at: Vector3, normal: Vector3, heavy: bool) -> void:
	var count: int = mini(10 if heavy else 4, 72 - _effects.size())
	for index in range(count):
		var chip := MeshInstance3D.new()
		var mesh := BoxMesh.new()
		var size_m: float = _effect_rng.randf_range(0.06, 0.22) if heavy else _effect_rng.randf_range(0.03, 0.1)
		mesh.size = Vector3(size_m, size_m * 0.7, size_m)
		chip.mesh = mesh
		chip.material_override = _glow(Color("d6a36c") if index < 3 else Color("7f888c"))
		chip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(chip)
		chip.global_position = at + normal * 0.08
		var random_direction := Vector3(_effect_rng.randf_range(-1, 1), _effect_rng.randf_range(-1, 1), _effect_rng.randf_range(-1, 1))
		var velocity: Vector3 = (normal * 1.5 + random_direction).normalized() * _effect_rng.randf_range(2, 9)
		var lifetime: float = _effect_rng.randf_range(0.18, 0.48)
		_effects.append({"node": chip, "life": lifetime, "total": lifetime, "velocity": velocity})

func _glow(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.emission_enabled = true
	material.emission = color
	material.emission_energy_multiplier = 1.0
	return material
