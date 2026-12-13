extends RigidBody3D
## One native rigid body owns a set of still-bonded convex material cells.
## Art and collision geometry remain in an authored hull frame; the solver body
## follows principal inertia axes. A split is a discrete custody transaction.

const GEOMETRY = preload("res://gameplay/astromecha/world/fracture_geometry.gd")

var asteroid_id: String = ""
var display_name: String = ""
var generation: int = 0
var is_fragment: bool = false
var cells: Array = []
var density_kg_m3: float = 650.0
var physical_properties: Dictionary = {}
var principal_to_hull: Basis = Basis.IDENTITY
var maximum_radius_m: float = 1.0
var birth_physics_tick: int = 0
var external_color := Color(0.28, 0.29, 0.31)
var _shape_nodes: Dictionary = {}
var _shape_cell_ids: Array[int] = []
var _visual: MeshInstance3D
var _configured: bool = false

func configure(material_cells: Array, density: float, stable_id: String, tint: Color,
		fragment: bool = false) -> void:
	cells = material_cells
	density_kg_m3 = density
	asteroid_id = stable_id
	display_name = stable_id
	external_color = tint
	is_fragment = fragment
	gravity_scale = 0.0
	linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	angular_damp_mode = RigidBody3D.DAMP_MODE_REPLACE
	linear_damp = 0.0
	angular_damp = 0.0
	continuous_cd = true
	can_sleep = true
	collision_layer = 2
	collision_mask = 3
	physics_material_override = PhysicsMaterial.new()
	physics_material_override.friction = 0.45
	physics_material_override.bounce = 0.08
	_configured = true
	_rebuild_mass_and_geometry()

func _ready() -> void:
	birth_physics_tick = Engine.get_physics_frames()
	_publish_native_mass_properties()

func hull_basis() -> Basis:
	return global_basis * principal_to_hull.transposed()

func hull_transform() -> Transform3D:
	return Transform3D(hull_basis(), global_position)

func center_world() -> Vector3:
	return global_position + hull_basis() * (physical_properties.get("center_m", Vector3.ZERO) as Vector3)

func world_inertia_tensor() -> Basis:
	var frame: Basis = hull_basis()
	return frame * (physical_properties.tensor as Basis) * frame.transposed()

func native_linear_velocity() -> Vector3:
	if is_inside_tree():
		return PhysicsServer3D.body_get_state(get_rid(), PhysicsServer3D.BODY_STATE_LINEAR_VELOCITY)
	return linear_velocity

func native_angular_velocity() -> Vector3:
	if is_inside_tree():
		return PhysicsServer3D.body_get_state(get_rid(), PhysicsServer3D.BODY_STATE_ANGULAR_VELOCITY)
	return angular_velocity

func velocity_at_world(point: Vector3) -> Vector3:
	return native_linear_velocity() + native_angular_velocity().cross(point - center_world())

func momentum_snapshot() -> Dictionary:
	var world_center: Vector3 = center_world()
	var velocity: Vector3 = native_linear_velocity()
	var spin: Vector3 = native_angular_velocity()
	var linear: Vector3 = velocity * mass
	return {"mass_kg": mass, "center_world_m": world_center,
		"linear_momentum_ns": linear,
		"angular_momentum_world_nms": world_center.cross(linear) + world_inertia_tensor() * spin,
		"linear_velocity_m_s": velocity, "angular_velocity_rad_s": spin,
		"kinetic_energy_j": 0.5 * mass * velocity.length_squared() + 0.5 * spin.dot(world_inertia_tensor() * spin)}

func get_cell(cell_id: int) -> Dictionary:
	for cell: Dictionary in cells:
		if int(cell.id) == cell_id:
			return cell
	return {}

func cell_for_shape(shape_index: int, world_point: Vector3) -> int:
	if shape_index >= 0 and shape_index < _shape_cell_ids.size():
		return _shape_cell_ids[shape_index]
	var local_point: Vector3 = hull_transform().affine_inverse() * world_point
	var best_id: int = -1
	var best_distance: float = INF
	for cell: Dictionary in cells:
		var distance: float = (cell.center_m as Vector3).distance_squared_to(local_point)
		if distance < best_distance:
			best_distance = distance
			best_id = int(cell.id)
	return best_id

func cell_containing_world_point(world_point: Vector3, material_cells: Array = []) -> int:
	var local: Vector3 = hull_transform().affine_inverse() * world_point
	var candidates: Array = cells if material_cells.is_empty() else material_cells
	for cell: Dictionary in candidates:
		var inside: bool = true
		for face: Dictionary in cell.faces:
			var p: PackedVector3Array = face.points
			var normal: Vector3 = (p[1] - p[0]).cross(p[2] - p[0]).normalized()
			if normal.dot(local - p[0]) > 0.02:
				inside = false
				break
		if inside:
			return int(cell.id)
	var best_id: int = -1
	var best_distance: float = INF
	for cell: Dictionary in candidates:
		var distance: float = (cell.center_m as Vector3).distance_squared_to(local)
		if distance < best_distance:
			best_distance = distance
			best_id = int(cell.id)
	return best_id

func exposed_cell_ids() -> Array[int]:
	var active: Dictionary = {}
	for cell: Dictionary in cells:
		active[int(cell.id)] = true
	var result: Array[int] = []
	for cell: Dictionary in cells:
		for face: Dictionary in cell.faces:
			if int(face.neighbour) < 0 or not active.has(int(face.neighbour)):
				result.append(int(cell.id))
				break
	return result

func remove_material_cells(ids: Array[int]) -> Array:
	var old_center: Vector3 = center_world()
	var old_linear: Vector3 = native_linear_velocity()
	var old_angular: Vector3 = native_angular_velocity()
	var removed: Array = []
	var remaining: Array = []
	for cell: Dictionary in cells:
		if ids.has(int(cell.id)):
			removed.append(cell)
		else:
			remaining.append(cell)
	if remaining.is_empty():
		return []
	cells = remaining
	generation += 1
	_rebuild_mass_and_geometry()
	# A mass partition changes the COM whose velocity RigidBody3D stores. This
	# one-time transfer preserves the pre-split rigid velocity field; it is not a
	# flight/controller velocity override.
	linear_velocity = old_linear + old_angular.cross(center_world() - old_center)
	angular_velocity = old_angular
	sleeping = false
	return removed

func refine_material_cells(refined: Array) -> void:
	# Refinement tiles unchanged material. Preserve the velocity field even if
	# floating-point integration shifts the recomputed COM by a few micrometres.
	var old_center: Vector3 = center_world()
	var old_linear: Vector3 = native_linear_velocity()
	var old_angular: Vector3 = native_angular_velocity()
	cells = refined
	generation += 1
	_rebuild_mass_and_geometry()
	linear_velocity = old_linear + old_angular.cross(center_world() - old_center)
	angular_velocity = old_angular
	sleeping = false

func apply_world_impulse(impulse_ns: Vector3, point_world: Vector3) -> void:
	sleeping = false
	apply_impulse(impulse_ns, point_world - global_position)

func _rebuild_mass_and_geometry() -> void:
	if cells.is_empty():
		return
	var authored_frame: Basis = basis * principal_to_hull.transposed()
	physical_properties = GEOMETRY.aggregate_properties(cells, density_kg_m3)
	principal_to_hull = physical_properties.principal_axes
	basis = authored_frame * principal_to_hull
	mass = float(physical_properties.mass_kg)
	center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	var inverse_frame: Basis = principal_to_hull.transposed()
	center_of_mass = inverse_frame * (physical_properties.center_m as Vector3)
	inertia = physical_properties.principal_inertia
	var active: Dictionary = {}
	maximum_radius_m = 0.0
	for cell: Dictionary in cells:
		var id: int = int(cell.id)
		active[id] = true
		maximum_radius_m = maxf(maximum_radius_m, (cell.center_m as Vector3).length() + float(cell.radius_m))
		if not _shape_nodes.has(id):
			var collision := CollisionShape3D.new()
			collision.name = "MaterialCell_%03d" % id
			var shape := ConvexPolygonShape3D.new()
			shape.points = cell.vertices
			shape.margin = 0.002
			collision.shape = shape
			add_child(collision)
			_shape_nodes[id] = collision
		(_shape_nodes[id] as CollisionShape3D).transform = Transform3D(inverse_frame, Vector3.ZERO)
	for id in _shape_nodes.keys():
		if not active.has(id):
			var retired: CollisionShape3D = _shape_nodes[id]
			remove_child(retired)
			retired.queue_free()
			_shape_nodes.erase(id)
	# Shape owner order, not cell array index, is the ray-query shape index.
	_shape_cell_ids.clear()
	for owner_id in get_shape_owners():
		var owner: Object = shape_owner_get_owner(owner_id)
		for id in _shape_nodes:
			if _shape_nodes[id] == owner:
				for shape_index in range(shape_owner_get_shape_count(owner_id)):
					var global_index: int = shape_owner_get_shape_index(owner_id, shape_index)
					while _shape_cell_ids.size() <= global_index:
						_shape_cell_ids.append(-1)
					_shape_cell_ids[global_index] = id
	if not is_instance_valid(_visual):
		_visual = MeshInstance3D.new()
		_visual.name = "RockSurface"
		add_child(_visual)
	_visual.mesh = GEOMETRY.make_mesh(cells)
	_visual.transform = Transform3D(inverse_frame, Vector3.ZERO)
	for surface_index in range(_visual.mesh.get_surface_count()):
		var material := StandardMaterial3D.new()
		var interior: bool = _visual.mesh.surface_get_name(surface_index) == "fresh_fracture"
		material.albedo_color = external_color.lightened(0.22) if interior else external_color
		material.vertex_color_use_as_albedo = true
		material.roughness = 1.0
		material.metallic = 0.05
		# Presentation-only setting; collision, fracture geometry and mass are unchanged.
		if ProjectSettings.get_setting("astromecha/lab_vertex_materials", false):
			material.shading_mode = BaseMaterial3D.SHADING_MODE_PER_VERTEX
		_visual.set_surface_override_material(surface_index, material)
	_publish_native_mass_properties()

func _publish_native_mass_properties() -> void:
	if not is_inside_tree() or not _configured:
		return
	# Retained bounded Rapier0.36.1 publication correction from the donor body.
	# Native explicit properties otherwise remain stale until a later solver tick.
	force_update_transform()
	var rid: RID = get_rid()
	PhysicsServer3D.body_reset_mass_properties(rid)
	PhysicsServer3D.body_set_param(rid, PhysicsServer3D.BODY_PARAM_MASS, mass)
	PhysicsServer3D.body_set_param(rid, PhysicsServer3D.BODY_PARAM_CENTER_OF_MASS, center_of_mass)
	PhysicsServer3D.body_set_param(rid, PhysicsServer3D.BODY_PARAM_INERTIA, inertia)
	PhysicsServer3D.body_apply_central_impulse(rid, Vector3.ZERO)
