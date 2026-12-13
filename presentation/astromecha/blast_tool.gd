extends Node3D
## One fixed-step tool authority. Camera chooses an aim point; the physical mount
## supplies the actual firing origin and limited direction. The field owns target
## impulse and fracture; this node owns the equal shooter reaction exactly once.

signal fired(receipt: Dictionary)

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
		mode = new_mode

func cycle_mode() -> void:
	set_mode("chip" if mode == "impact" else "impact")

func tick(delta: float, requested_fire: bool, camera: Camera3D, aim_screen: Vector2, suppressed: bool = false, retained_target: Variant = null) -> void:
	cooldown_s = maxf(0.0, cooldown_s - delta)
	_suppressed = suppressed
	lab_requested_fire = requested_fire
	lab_fire_eligible = false
	if not is_instance_valid(ship) or not is_instance_valid(field) or not is_instance_valid(camera):
		return
	_update_aim(camera, aim_screen, retained_target)
	lab_fire_eligible = not suppressed and not aim_limited and cooldown_s <= 0.0
	if requested_fire and not suppressed and not aim_limited and cooldown_s <= 0.0:
		_fire()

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

func _fire() -> void:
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
