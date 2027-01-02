extends Node3D
## Curated reproducible field and the sole material-destruction authority.
## Meaningful material is never culled: at the debris cap a strike still imparts
## its physical impulse, but new separations are visibly refused.

const GEOMETRY = preload("res://gameplay/astromecha/world/fracture_geometry.gd")
const ASTEROID = preload("res://gameplay/astromecha/world/asteroid_body.gd")
const DENSITY_KG_M3: float = 650.0 # Explicit porous rubble/ice proxy, not solid iron.
const FRACTURE_J_PER_M2: float = 14500.0
const FRACTURE_RELEASE_FRACTION: float = 0.08
const DEFAULT_FRAGMENT_LIMIT: int = 96
const DEFAULT_MATERIAL_CELL_LIMIT: int = 1024
const MAX_SUBDIVISION_LEVEL: int = 2
const MIN_SUBDIVISION_VOLUME_M3: float = 12.0

signal material_detached(receipt: Dictionary)
signal field_generated(seed_value: int, density: String)

var field_seed: int = 1701
var density_preset: String = "standard"
var fragment_limit: int = DEFAULT_FRAGMENT_LIMIT
var material_cell_limit: int = DEFAULT_MATERIAL_CELL_LIMIT
var bodies: Array = []
var fragments: Array = []
var landmarks: Array = []
var initial_mass_kg: float = 0.0
var detached_mass_total_kg: float = 0.0
var hit_count: int = 0
var detached_cells_total: int = 0
var generation_cost_ms: float = 0.0
var maximum_destruction_ms: float = 0.0
var last_destruction_ms: float = 0.0
var last_receipt: Dictionary = {}
var accumulated_tool_impulse_ns := Vector3.ZERO
var accumulated_tool_angular_impulse_nms := Vector3.ZERO
var accumulated_fracture_release_j: float = 0.0
var maximum_split_linear_relative_error: float = 0.0
var maximum_split_angular_relative_error: float = 0.0
var _fragment_serial: int = 0
var _initial_asteroid_count: int = 0

func generate(seed_value: int = 1701, density: String = "standard") -> void:
	var started: int = Time.get_ticks_usec()
	# Explicit environment regeneration is a reset boundary, never distance culling.
	for body: Node in bodies:
		if is_instance_valid(body):
			remove_child(body)
			body.queue_free()
	bodies.clear()
	fragments.clear()
	landmarks.clear()
	field_seed = seed_value
	density_preset = density if density in ["sparse", "standard", "dense"] else "standard"
	initial_mass_kg = 0.0
	detached_mass_total_kg = 0.0
	detached_cells_total = 0
	hit_count = 0
	_fragment_serial = 0
	maximum_destruction_ms = 0.0
	last_destruction_ms = 0.0
	last_receipt = {}
	accumulated_tool_impulse_ns = Vector3.ZERO
	accumulated_tool_angular_impulse_nms = Vector3.ZERO
	accumulated_fracture_release_j = 0.0
	maximum_split_linear_relative_error = 0.0
	maximum_split_angular_relative_error = 0.0
	var configurations: Array = _curated_layout()
	var rng := RandomNumberGenerator.new()
	rng.seed = field_seed + 9067
	var extra_count: int = {"sparse": 4, "standard": 16, "dense": 30}[density_preset]
	for index in range(extra_count):
		var angle: float = float(index) * 2.399963229728653 + rng.randf_range(-0.2, 0.2)
		var lane: float = 135.0 + float(index % 5) * 52.0
		var position_m := Vector3(cos(angle) * lane, rng.randf_range(-115.0, 125.0), -175.0 - float(index) * 24.0)
		var size: float = rng.randf_range(5.5, 14.0)
		# Rejection against a conservative radius keeps seeded additions from
		# starting interpenetrated with curated rocks or obstructing the gate.
		for attempt in range(40):
			var clear: bool = true
			for existing: Dictionary in configurations:
				var radii: Vector3 = existing.radii
				var exclusion: float = maxf(radii.x, maxf(radii.y, radii.z)) * 1.2 + size * 1.6 + 12.0
				if position_m.distance_to(existing.position) < exclusion:
					clear = false
					break
			if clear:
				break
			position_m += Vector3(rng.randf_range(-48, 48), rng.randf_range(-32, 32), -24.0)
		configurations.append({"id": "rubble_%02d" % index, "name": "Drifting rubble %02d" % (index + 1),
			"position": position_m, "radii": Vector3(size, size * rng.randf_range(0.65, 1.2), size * rng.randf_range(0.7, 1.35)),
			"cells": 9 if size < 10.0 else 14, "landmark": false,
			"velocity": Vector3(rng.randf_range(-0.07, 0.07), rng.randf_range(-0.04, 0.04), rng.randf_range(-0.05, 0.05)),
			"spin": Vector3(rng.randf_range(-0.006, 0.006), rng.randf_range(-0.006, 0.006), rng.randf_range(-0.006, 0.006))})
	for index in range(configurations.size()):
		var item: Dictionary = configurations[index]
		var material_cells: Array = GEOMETRY.make_cells(field_seed + index * 7919, item.radii, int(item.cells))
		var body = ASTEROID.new()
		body.name = str(item.id)
		body.configure(material_cells, DENSITY_KG_M3, str(item.id), _rock_color(index))
		body.display_name = str(item.name)
		body.position = item.position
		# Initial placement may orient the authored rock independently of its native
		# principal axes. Later rotation is exclusively solver-owned.
		var authored_rotation := Basis.IDENTITY if str(item.id).begins_with("gate_") else Basis.from_euler(Vector3(float(index % 3) * 0.27, float(index) * 0.47, float(index % 5) * 0.16))
		body.basis = authored_rotation * body.principal_to_hull
		add_child(body)
		body.linear_velocity = item.get("velocity", Vector3.ZERO)
		body.angular_velocity = item.get("spin", Vector3.ZERO)
		body.can_sleep = body.linear_velocity.length_squared() < 0.0000001 and body.angular_velocity.length_squared() < 0.0000001
		bodies.append(body)
		initial_mass_kg += body.mass
		if bool(item.get("landmark", false)):
			landmarks.append({"id": str(item.id), "name": str(item.name), "position": item.position,
				"radius_m": (item.radii as Vector3).length() / sqrt(3.0), "body": body})
	_initial_asteroid_count = bodies.size()
	generation_cost_ms = float(Time.get_ticks_usec() - started) / 1000.0
	field_generated.emit(field_seed, density_preset)

func _curated_layout() -> Array:
	return [
		{"id": "quarry", "name": "The Anvil / excavation face", "position": Vector3(0, 0, -140),
			"radii": Vector3(28, 23, 26), "cells": 88, "landmark": true,
			"velocity": Vector3(0.025, 0.0, 0.0), "spin": Vector3(0.0, 0.003, 0.0)},
		{"id": "gate_port", "name": "Needle Gate / port pillar", "position": Vector3(77, 4, -270),
			"radii": Vector3(12, 31, 18), "cells": 24, "landmark": true,
			"spin": Vector3.ZERO},
		{"id": "gate_starboard", "name": "Needle Gate / starboard pillar", "position": Vector3(123, 4, -270),
			"radii": Vector3(12, 31, 18), "cells": 24, "landmark": false,
			"spin": Vector3.ZERO},
		{"id": "gate_crown", "name": "Needle Gate / crown", "position": Vector3(100, 48, -271),
			"radii": Vector3(32, 8, 20), "cells": 18, "landmark": false,
			"spin": Vector3.ZERO},
		{"id": "cathedral", "name": "Cathedral / deep landmark", "position": Vector3(-230, 58, -475),
			"radii": Vector3(48, 63, 43), "cells": 48, "landmark": true,
			"velocity": Vector3(-0.035, 0.014, 0), "spin": Vector3(0.001, 0.0015, -0.0008)},
		{"id": "crown", "name": "Iron Crown / long burn", "position": Vector3(205, -70, -660),
			"radii": Vector3(42, 31, 39), "cells": 40, "landmark": true,
			"velocity": Vector3(0.045, 0.016, 0), "spin": Vector3(0.002, -0.001, 0.001)},
		{"id": "near_port", "name": "Approach marker / port", "position": Vector3(-48, -17, -47),
			"radii": Vector3(7, 10, 8), "cells": 10, "landmark": false,
			"spin": Vector3(0.004, 0.003, 0)},
		{"id": "near_starboard", "name": "Approach marker / starboard", "position": Vector3(54, 21, -73),
			"radii": Vector3(8, 6, 10), "cells": 10, "landmark": false,
			"spin": Vector3(0.0, -0.005, 0.003)},
		{"id": "undershelf", "name": "Underway / lower shelf", "position": Vector3(-100, -64, -235),
			"radii": Vector3(34, 12, 25), "cells": 24, "landmark": true,
			"spin": Vector3(0.0, 0.002, 0.0)},
		{"id": "turning_stone", "name": "Turning stone", "position": Vector3(31, 66, -375),
			"radii": Vector3(18, 13, 29), "cells": 24, "landmark": true,
			"velocity": Vector3(-0.07, 0.0, 0.04), "spin": Vector3(0.004, 0.002, -0.002)}
	]

func _rock_color(index: int) -> Color:
	var palette: Array[Color] = [Color(0.31, 0.27, 0.22), Color(0.25, 0.29, 0.34),
		Color(0.33, 0.32, 0.29), Color(0.24, 0.31, 0.32), Color(0.37, 0.29, 0.22)]
	return palette[index % palette.size()]

func get_landmarks() -> Array:
	for landmark: Dictionary in landmarks:
		var body: Node3D = landmark.body
		if is_instance_valid(body):
			landmark.position = body.global_position
	return landmarks

func get_stats() -> Dictionary:
	var material_mass: float = 0.0
	var shapes: int = 0
	var sleeping_bodies: int = 0
	var cells: int = 0
	for body in bodies:
		if not is_instance_valid(body):
			continue
		material_mass += float(body.mass)
		shapes += body.cells.size()
		cells += body.cells.size()
		if body.sleeping:
			sleeping_bodies += 1
	return {"seed": field_seed, "density": density_preset, "asteroids": _initial_asteroid_count,
		"asteroid_count": _initial_asteroid_count, "fragments": fragments.size(), "fragment_count": fragments.size(),
		"fragment_limit": fragment_limit, "active_bodies": bodies.size() - sleeping_bodies,
		"material_cell_limit": material_cell_limit,
		"rigid_bodies": bodies.size(), "sleeping_bodies": sleeping_bodies, "collision_shapes": shapes,
		"material_cells": cells, "initial_mass_kg": initial_mass_kg, "represented_mass_kg": material_mass,
		"mass_error_kg": material_mass - initial_mass_kg, "detached_mass_kg": detached_mass_total_kg,
		"detached_cells": detached_cells_total, "hit_count": hit_count, "generation_ms": generation_cost_ms,
		"last_destruction_ms": last_destruction_ms, "maximum_destruction_ms": maximum_destruction_ms,
		"fracture_release_j": accumulated_fracture_release_j,
		"split_linear_relative_error": maximum_split_linear_relative_error,
		"split_angular_relative_error": maximum_split_angular_relative_error}

func apply_tool_hit(hit: Dictionary, shot: Dictionary) -> Dictionary:
	var started: int = Time.get_ticks_usec()
	if hit.is_empty() or not hit.has("collider") or not is_instance_valid(hit.collider) or not bodies.has(hit.collider):
		return {"hit": false, "detached_count": 0, "detached_mass_kg": 0.0, "reason": "not_field_material"}
	var body = hit.collider
	var point: Vector3 = hit.get("position", body.center_world())
	var impulse: Vector3 = shot.get("impulse_world_ns", Vector3.ZERO)
	var energy: float = float(shot.get("energy_j", 0.0))
	var raw_radius: float = float(shot.get("radius_m", 1.0))
	var radius: float = clampf(raw_radius, 0.1, 12.0)
	if not impulse.is_finite() or not is_finite(energy) or energy < 0.0 or not is_finite(raw_radius) or not point.is_finite():
		return {"hit": false, "detached_count": 0, "detached_mass_kg": 0.0, "reason": "invalid_physical_shot"}
	hit_count += 1
	var before: Dictionary = body.momentum_snapshot()
	var cell_id: int = body.cell_for_shape(int(hit.get("shape", -1)), point)
	var refined_cells: int = 0
	var working_cells: Array = body.cells
	var original_cell_id: int = cell_id
	var refinement_refusal: String = ""
	if body.cells.size() == 1:
		if fragments.size() >= fragment_limit:
			refinement_refusal = "fragment_capacity_reached_material_retained"
		elif int(get_stats().material_cells) + 3 > material_cell_limit:
			refinement_refusal = "material_cell_capacity_reached_material_retained"
		elif int(body.cells[0].get("fracture_level", 0)) >= MAX_SUBDIVISION_LEVEL or float(body.cells[0].volume_m3) < MIN_SUBDIVISION_VOLUME_M3:
			refinement_refusal = "minimum_fracture_scale_reached_material_retained"
	if energy > 0.0 and body.cells.size() == 1 and fragments.size() < fragment_limit and int(get_stats().material_cells) + 3 <= material_cell_limit:
		var sole: Dictionary = body.cells[0]
		if int(sole.get("fracture_level", 0)) < MAX_SUBDIVISION_LEVEL and float(sole.volume_m3) >= MIN_SUBDIVISION_VOLUME_M3:
			var children: Array = GEOMETRY.subdivide_cell(sole)
			if children.size() == 4:
				working_cells = children
				refined_cells = 4
				cell_id = body.cell_containing_world_point(point, children)
	var receipt: Dictionary = {"hit": true, "asteroid_id": body.asteroid_id, "cell_id": cell_id,
		"physics_tick": Engine.get_physics_frames(), "impact_position": point, "impact_position_m": point,
		"detached_count": 0, "detached_cell_count": 0, "detached_mass_kg": 0.0, "refined_cells": refined_cells,
		"newly_excavated_mass_kg": 0.0, "reworked_mass_kg": 0.0,
		"supplied_impulse_ns": impulse, "tool_impulse_ns": impulse, "supplied_energy_j": energy,
		"damage_work_j": energy * (1.0 - FRACTURE_RELEASE_FRACTION),
		"fracture_release_budget_j": energy * FRACTURE_RELEASE_FRACTION,
		"fracture_release_j": 0.0, "reason": "surface_damaged", "fragments": []}
	# Damage is irreversible fracture work, not an additional kinetic-energy store.
	# Reserve at most eight percent of this pulse for a visible separation event.
	var candidates: Array = _deposit_local_damage(body, cell_id, point, radius, energy * (1.0 - FRACTURE_RELEASE_FRACTION), working_cells)
	var selected: Array[int] = []
	var per_shot_limit: int = 1 if str(shot.get("mode", "heavy")) in ["chip", "light", "excavate"] else 3
	for item: Dictionary in candidates:
		var cell: Dictionary = _find_cell(working_cells, int(item.id))
		if float(cell.damage_j) >= fracture_threshold(cell) and selected.size() < per_shot_limit and selected.size() < working_cells.size() - 1:
			selected.append(int(cell.id))
	var groups: Array = []
	if not selected.is_empty():
		var remaining: Array = []
		for cell: Dictionary in working_cells:
			if selected.has(int(cell.id)):
				groups.append([cell])
			else:
				remaining.append(cell)
		var connected: Array = _connected_components(remaining)
		connected.sort_custom(func(a: Array, b: Array) -> bool: return _volume(a) > _volume(b))
		for component_index in range(1, connected.size()):
			groups.append(connected[component_index])
	if fragments.size() + groups.size() > fragment_limit:
		groups.clear()
		receipt.reason = "fragment_capacity_reached_material_retained"
		if refined_cells > 0:
			# No native mutation has occurred yet. Refuse the whole refinement
			# transaction and retain the exact unsplit chunk when capacity is short.
			refined_cells = 0
			working_cells = body.cells
			cell_id = original_cell_id
			receipt.cell_id = original_cell_id
			receipt.refined_cells = 0
	if refined_cells > 0:
		body.refine_material_cells(working_cells)
	if groups.is_empty():
		if body.cells.size() == 1 and str(receipt.reason) == "surface_damaged":
			receipt.reason = refinement_refusal if not refinement_refusal.is_empty() else "independent_chunk_impacted"
		body.apply_world_impulse(impulse, point)
		var affected: Dictionary = body.get_cell(cell_id)
		receipt.damage_fraction = minf(1.0, float(affected.get("damage_j", 0.0)) / maxf(1.0, fracture_threshold(affected)))
	else:
		var old_frame: Transform3D = body.hull_transform()
		var old_center: Vector3 = before.center_world_m
		var old_velocity: Vector3 = before.linear_velocity_m_s
		var old_spin: Vector3 = before.angular_velocity_rad_s
		var remove_ids: Array[int] = []
		for group: Array in groups:
			for cell: Dictionary in group:
				remove_ids.append(int(cell.id))
		body.remove_material_cells(remove_ids)
		var new_bodies: Array = []
		var tool_receiver = body
		for group: Array in groups:
			_fragment_serial += 1
			var props: Dictionary = GEOMETRY.aggregate_properties(group, body.density_kg_m3)
			var fragment = ASTEROID.new()
			var new_id: String = str(body.asteroid_id) + "/chunk_%04d" % _fragment_serial
			fragment.name = "Chunk_%04d" % _fragment_serial
			fragment.configure(GEOMETRY.translate_cells(group, props.center_m), body.density_kg_m3,
				new_id, body.external_color, true)
			fragment.display_name = "Detached " + body.display_name
			fragment.transform = Transform3D(old_frame.basis * fragment.principal_to_hull, old_frame * (props.center_m as Vector3))
			add_child(fragment)
			fragment.linear_velocity = old_velocity + old_spin.cross(fragment.center_world() - old_center)
			fragment.angular_velocity = old_spin
			fragment.can_sleep = false
			bodies.append(fragment)
			fragments.append(fragment)
			new_bodies.append(fragment)
			for cell: Dictionary in group:
				if int(cell.id) == cell_id:
					tool_receiver = fragment
			receipt.detached_mass_kg += fragment.mass
			receipt.detached_cell_count += group.size()
			receipt.fragments.append({"id": new_id, "mass_kg": fragment.mass,
				"body": fragment, "center_world_m": fragment.center_world(), "cells": group.size()})
		var split: Dictionary = _sum_momenta([body] + new_bodies)
		receipt.split_mass_error_kg = float(split.mass_kg) - float(before.mass_kg)
		receipt.split_linear_error_ns = (split.linear_momentum_ns as Vector3) - (before.linear_momentum_ns as Vector3)
		receipt.split_angular_error_nms = (split.angular_momentum_world_nms as Vector3) - (before.angular_momentum_world_nms as Vector3)
		var linear_scale: float = maxf(float(before.mass_kg), (before.linear_momentum_ns as Vector3).length())
		var angular_scale: float = maxf(float(before.mass_kg), (before.angular_momentum_world_nms as Vector3).length())
		maximum_split_linear_relative_error = maxf(maximum_split_linear_relative_error, (receipt.split_linear_error_ns as Vector3).length() / linear_scale)
		maximum_split_angular_relative_error = maxf(maximum_split_angular_relative_error, (receipt.split_angular_error_nms as Vector3).length() / angular_scale)
		# The physical tool impulse belongs to exactly one material custodian at the
		# actual hit point. Cell transfer above occurs before this external impulse.
		tool_receiver.apply_world_impulse(impulse, point)
		for fragment in new_bodies:
			var released: float = _release_fracture_energy(body, fragment,
				energy * FRACTURE_RELEASE_FRACTION / float(new_bodies.size()), hit.get("normal", Vector3.ZERO))
			receipt.fracture_release_j += released
		receipt.detached_count = new_bodies.size()
		receipt.reason = "material_detached"
		receipt.damage_fraction = 1.0
		if bool(body.is_fragment):
			receipt.reworked_mass_kg = float(receipt.detached_mass_kg)
		else:
			receipt.newly_excavated_mass_kg = float(receipt.detached_mass_kg)
			detached_mass_total_kg += float(receipt.detached_mass_kg)
		detached_cells_total += int(receipt.detached_cell_count)
		var after: Dictionary = _sum_momenta([body] + new_bodies)
		receipt.final_linear_error_ns = (after.linear_momentum_ns as Vector3) - (before.linear_momentum_ns as Vector3) - impulse
		receipt.final_angular_error_nms = (after.angular_momentum_world_nms as Vector3) - (before.angular_momentum_world_nms as Vector3) - point.cross(impulse)
	accumulated_tool_impulse_ns += impulse
	accumulated_tool_angular_impulse_nms += point.cross(impulse)
	accumulated_fracture_release_j += float(receipt.fracture_release_j)
	receipt.dissipated_energy_j = energy - maxf(0.0, float(receipt.fracture_release_j))
	last_destruction_ms = float(Time.get_ticks_usec() - started) / 1000.0
	maximum_destruction_ms = maxf(maximum_destruction_ms, last_destruction_ms)
	receipt.event_cost_ms = last_destruction_ms
	last_receipt = receipt
	if int(receipt.detached_count) > 0:
		material_detached.emit(receipt)
	return receipt

static func fracture_threshold(cell: Dictionary) -> float:
	return maxf(180000.0, FRACTURE_J_PER_M2 * pow(float(cell.get("volume_m3", 0.0)), 2.0 / 3.0))

func _deposit_local_damage(body, primary_id: int, point: Vector3, radius: float, energy: float, material_cells: Array) -> Array:
	var local: Vector3 = body.hull_transform().affine_inverse() * point
	var active_ids: Dictionary = {}
	for cell: Dictionary in material_cells:
		active_ids[int(cell.id)] = true
	var exposed: Array[int] = []
	for cell: Dictionary in material_cells:
		for face: Dictionary in cell.faces:
			if int(face.neighbour) < 0 or not active_ids.has(int(face.neighbour)):
				exposed.append(int(cell.id))
				break
	var candidates: Array = []
	var weight_sum: float = 0.0
	for cell: Dictionary in material_cells:
		var id: int = int(cell.id)
		if id != primary_id and not exposed.has(id):
			continue
		var distance: float = INF
		for vertex: Vector3 in cell.vertices:
			distance = minf(distance, vertex.distance_to(local))
		var weight: float = 1.0 if id == primary_id else 0.22 * maxf(0.0, 1.0 - distance / radius)
		if weight <= 0.0:
			continue
		candidates.append({"id": id, "weight": weight, "distance": distance})
		weight_sum += weight
	for item: Dictionary in candidates:
		var cell: Dictionary = _find_cell(material_cells, int(item.id))
		cell.damage_j = float(cell.damage_j) + energy * float(item.weight) / maxf(weight_sum, 0.000001)
	candidates.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.weight) > float(b.weight))
	return candidates

static func _find_cell(material_cells: Array, id: int) -> Dictionary:
	for cell: Dictionary in material_cells:
		if int(cell.id) == id:
			return cell
	return {}

static func _connected_components(cells: Array) -> Array:
	var unvisited: Dictionary = {}
	for cell: Dictionary in cells:
		unvisited[int(cell.id)] = cell
	var groups: Array = []
	while not unvisited.is_empty():
		var first: int = int(unvisited.keys()[0])
		var queue: Array[int] = [first]
		var component: Array = []
		while not queue.is_empty():
			var id: int = queue.pop_back()
			if not unvisited.has(id):
				continue
			var cell: Dictionary = unvisited[id]
			unvisited.erase(id)
			component.append(cell)
			for face: Dictionary in cell.faces:
				var neighbour: int = int(face.neighbour)
				if unvisited.has(neighbour):
					queue.append(neighbour)
		groups.append(component)
	return groups

static func _volume(cells: Array) -> float:
	var result: float = 0.0
	for cell: Dictionary in cells:
		result += float(cell.volume_m3)
	return result

static func _sum_momenta(material_bodies: Array) -> Dictionary:
	var mass_kg: float = 0.0
	var linear := Vector3.ZERO
	var angular := Vector3.ZERO
	var energy_j: float = 0.0
	for body in material_bodies:
		var state: Dictionary = body.momentum_snapshot()
		mass_kg += float(state.mass_kg)
		linear += state.linear_momentum_ns as Vector3
		angular += state.angular_momentum_world_nms as Vector3
		energy_j += float(state.kinetic_energy_j)
	return {"mass_kg": mass_kg, "linear_momentum_ns": linear,
		"angular_momentum_world_nms": angular, "kinetic_energy_j": energy_j}

func _release_fracture_energy(parent_body, fragment, energy_j: float, hit_normal: Vector3) -> float:
	if energy_j <= 0.0:
		return 0.0
	var point: Vector3 = fragment.center_world()
	var direction: Vector3 = (point - parent_body.center_world()).normalized()
	if hit_normal.length_squared() > 0.1 and hit_normal.dot(direction) > 0.25:
		direction = (direction + hit_normal.normalized() * 0.4).normalized()
	if direction.length_squared() < 0.5:
		return 0.0
	var lever: Vector3 = point - parent_body.center_world()
	var cross_term: Vector3 = lever.cross(direction)
	var inverse_effective_mass: float = 1.0 / fragment.mass + 1.0 / parent_body.mass + cross_term.dot(parent_body.world_inertia_tensor().inverse() * cross_term)
	var relative_speed: float = (fragment.native_linear_velocity() - parent_body.velocity_at_world(point)).dot(direction)
	var magnitude: float = (-relative_speed + sqrt(relative_speed * relative_speed + 2.0 * inverse_effective_mass * energy_j)) / inverse_effective_mass
	var impulse: Vector3 = direction * magnitude
	var before: Dictionary = _sum_momenta([parent_body, fragment])
	fragment.apply_world_impulse(impulse, point)
	parent_body.apply_world_impulse(-impulse, point)
	var after: Dictionary = _sum_momenta([parent_body, fragment])
	return float(after.kinetic_energy_j) - float(before.kinetic_energy_j)
