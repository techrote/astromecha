extends Node3D
## Replaceable artwork only. Collision, mass and force ownership stay in flight/.
## All authored coordinates are metres in the +X right, +Y up, -Z forward hull frame.

var hardpoints: Dictionary = {}
@export var external_visual_scene: PackedScene
var replacement_asset_path: String = ""
var tool_pivot: Node3D
var _jet_visuals: Dictionary = {}
var _materials: Dictionary = {}
var _built: bool = false
var _tool_recoil: float = 0.0
var _tool_slide: Node3D
var _placeholder: bool = false
var _batch_enabled: bool = false
var _batch_dirty: bool = false
var _batch_sources: Array[MeshInstance3D] = []
var _batch_nodes: Array[MeshInstance3D] = []
var _batch_triangles: int = 0
var _physical_arm_sides: Array[String] = []

func _ready() -> void:
	if not _built:
		build()

func build() -> void:
	if _built:
		return
	_built = true
	name = "ReplaceableMechaArtwork"
	_materials = {
		"shell": _material(Color("b7b5a4"), 0.48, 0.55),
		"orange": _material(Color("d17136"), 0.42, 0.45),
		"dark": _material(Color("202d36"), 0.65, 0.45),
		"steel": _material(Color("657780"), 0.42, 0.75),
		"joint": _material(Color("111b24"), 0.72, 0.55),
		"glass": _material(Color("163c49"), 0.2, 0.8, Color("4ba8b6"), 0.45),
		"light": _material(Color("a9ebef"), 0.5, 0.0, Color("7cd5de"), 1.8),
		"warning": _material(Color("e0ad52"), 0.62, 0.1),
	}
	if _try_external_asset():
		return
	_placeholder = true
	# Compressed torso, protected low cockpit, open shoulder frame and underslung
	# equipment keel make a zero-gravity industrial machine rather than a walking robot.
	_bevel_box(self, "ReactorChassis", Vector3(3.5, 3.8, 2.6), Vector3(0, 0.25, 0.15), "dark")
	_bevel_box(self, "ChestArmour", Vector3(3.7, 2.15, 1.0), Vector3(0, 0.45, -1.5), "shell")
	_bevel_box(self, "ProtectedCockpit", Vector3(2.45, 1.45, 1.45), Vector3(0, 1.7, -0.8), "orange")
	_box(self, "CanopySlit", Vector3(1.8, 0.36, 0.12), Vector3(0, 1.86, -1.57), "glass")
	_box(self, "BrowRail", Vector3(2.55, 0.18, 0.3), Vector3(0, 2.13, -1.55), "steel")
	_bevel_box(self, "LowerUtilityKeel", Vector3(2.2, 1.1, 1.9), Vector3(0, -2.1, 0.25), "orange")
	_box(self, "DockingCradle", Vector3(1.4, 0.28, 1.7), Vector3(0, -2.76, 0.15), "dark")
	_cylinder(self, "CentralDockingCollar", Vector3(0, -2.92, 0.1), Vector3.DOWN, 0.56, 0.25, "steel", 10)
	_box(self, "Spine", Vector3(0.65, 4.6, 0.55), Vector3(0, 0.05, 1.75), "steel")
	for side in [-1.0, 1.0]:
		var s: String = "Port" if side < 0.0 else "Starboard"
		_box(self, s + "ShoulderBridge", Vector3(2.05, 0.55, 0.85), Vector3(side * 2.2, 1.15, 0.1), "steel")
		_bevel_box(self, s + "Shoulder", Vector3(1.6, 1.5, 2.0), Vector3(side * 3.05, 0.95, 0.05), "orange")
		_cylinder(self, s + "ArmBearing", Vector3(side * 3.1, 0.05, 0.0), Vector3.RIGHT, 0.57, 0.9, "joint", 10)
		_box(self, s + "UpperArm", Vector3(0.75, 1.3, 0.85), Vector3(side * 3.15, -0.65, 0.0), "steel")
		_box(self, s + "ArmArmour", Vector3(1.05, 0.92, 0.95), Vector3(side * 3.15, -0.55, -0.25), "shell")
		_cylinder(self, s + "Elbow", Vector3(side * 3.15, -1.35, -0.12), Vector3.RIGHT, 0.49, 1.12, "joint", 8)
		_bevel_box(self, s + "EnginePod", Vector3(1.1, 2.9, 2.7), Vector3(side * 1.36, 0.25, 2.05), "shell")
		_box(self, s + "EngineSpine", Vector3(0.26, 2.3, 2.85), Vector3(side * 1.36, 0.35, 2.15), "orange")
		var bell: MeshInstance3D = _cylinder(self, s + "MainBell", Vector3(side * 1.36, 0.0, 3.55), Vector3.BACK, 0.67, 0.85, "dark", 12, 0.44)
		(bell.mesh as CylinderMesh).cap_top = false
		(bell.mesh as CylinderMesh).cap_bottom = false
		_ring(self, s + "MainLip", Vector3(side * 1.36, 0.0, 4.0), Vector3.BACK, 0.57, 0.69, "steel")
		_cylinder(self, s + "MainThroat", Vector3(side * 1.36, 0.0, 3.27), Vector3.BACK, 0.43, 0.06, "joint", 12)
		_box(self, s + "NavigationLight", Vector3(0.14, 0.14, 0.3), Vector3(side * 3.94, 1.15, -0.25), "light")
		_box(self, s + "ChestBrace", Vector3(0.22, 1.8, 0.27), Vector3(side * 1.28, -0.35, -2.03), "dark")
		for index in range(3):
			_box(self, s + "CoolingLouvre" + str(index), Vector3(0.72, 0.12, 0.65), Vector3(side * 1.38, 0.95 - index * 0.35, 3.46), "joint")
	# Eight protected corner pods carry the twenty-four real RCS nozzles. The
	# open truss makes their large torque arms legible rather than floating jets.
	for sx in [-1.0, 1.0]:
		for sy in [-1.0, 1.0]:
			for sz in [-1.0, 1.0]:
				var corner := Vector3(sx * 3.86, sy * 2.45, sz * 2.10)
				var anchor := Vector3(sx * 1.65, sy * 1.75, sz * 1.0)
				_box(self, "RCSPod", Vector3(0.34, 0.34, 0.34), corner, "dark")
				_strut(self, "RCSOutrigger", anchor, corner, 0.115, "steel")
				_box(self, "RCSServiceBand", Vector3(0.36, 0.06, 0.36), corner, "orange")
	# Left arm ends in a two-finger mechanical clamp. The tool arm is distinct.
	_bevel_box(self, "ManipulatorForearm", Vector3(1.0, 0.95, 2.1), Vector3(-3.15, -1.55, -1.05), "orange")
	for finger in [-1.0, 1.0]:
		_box(self, "ClampRail", Vector3(0.22, 0.26, 1.3), Vector3(-3.15 + finger * 0.46, -1.5, -2.65), "steel")
		_box(self, "ClampTip", Vector3(0.44, 0.32, 0.26), Vector3(-3.15 + finger * 0.34, -1.5, -3.27), "dark")
	tool_pivot = Node3D.new()
	tool_pivot.name = "ToolGimbal"
	tool_pivot.position = Vector3(3.15, -1.35, -0.65)
	add_child(tool_pivot)
	_tool_slide = Node3D.new()
	_tool_slide.name = "RecoilSlideArtwork"
	tool_pivot.add_child(_tool_slide)
	_bevel_box(_tool_slide, "ExcavatorHousing", Vector3(1.32, 1.12, 2.2), Vector3(0, 0, -0.75), "orange")
	_cylinder(_tool_slide, "ImpactBarrel", Vector3(0, 0.0, -2.25), Vector3.FORWARD, 0.34, 1.35, "steel", 10)
	_cylinder(_tool_slide, "MuzzleCollar", Vector3(0, 0.0, -2.94), Vector3.FORWARD, 0.43, 0.22, "dark", 10)
	_box(_tool_slide, "ToolRail", Vector3(0.2, 0.16, 2.3), Vector3(0, 0.65, -1.05), "steel")
	_box(_tool_slide, "ToolReadyLamp", Vector3(0.4, 0.08, 0.3), Vector3(0.0, 0.74, -0.55), "light")
	# Markers are the stable replacement interface. Tool muzzle follows articulation.
	_marker("tool_muzzle", _tool_slide, Vector3(0, 0, -3.1))
	_marker("tool_mount", self, Vector3(3.15, -1.35, -0.65))
	_marker("manipulator", self, Vector3(-3.15, -1.5, -3.3))
	_marker("shoulder_port", self, Vector3(-3.1, 0.05, 0.0))
	_marker("shoulder_starboard", self, Vector3(3.1, 0.05, 0.0))
	_marker("main_port", self, Vector3(-1.36, 0.0, 4.0))
	_marker("main_starboard", self, Vector3(1.36, 0.0, 4.0))
	_marker("camera_target", self, Vector3(0.0, 1.5, 0.0))
	_marker("docking", self, Vector3(0.0, -3.0, 0.1))
	_marker("deployable_dorsal", self, Vector3(0.0, 2.7, 1.1))
	_marker("deployable_port", self, Vector3(-2.1, 1.4, 1.5))
	_marker("deployable_starboard", self, Vector3(2.1, 1.4, 1.5))
	# A few bolted panels establish scale without pretending to be final topology.
	for side in [-1.0, 1.0]:
		for ypos in [-0.15, 0.55]:
			_cylinder(self, "ArmourFastener", Vector3(side * 1.54, ypos, -2.025), Vector3.FORWARD, 0.075, 0.08, "steel", 6)

func _try_external_asset() -> bool:
	var candidate: PackedScene = external_visual_scene
	var path: String = "res://content/astromecha/mecha.tscn"
	if candidate == null and ResourceLoader.exists(path):
		candidate = load(path) as PackedScene
	if candidate == null:
		return false
	var asset: Node = candidate.instantiate()
	var nodes: Array[Node] = [asset]
	nodes.append_array(asset.find_children("*", "Node", true, false))
	for child in nodes:
		if child is CollisionObject3D or child is CollisionShape3D or child is Joint3D:
			push_warning("ASTROMECHA replacement artwork contains physics nodes; keeping the single-authority placeholder.")
			asset.free()
			return false
	var required: Array[String] = ["tool_muzzle", "tool_mount", "camera_target"]
	var mapped: Dictionary = {}
	for point_name in required:
		var marker: Node = asset.find_child("HP_" + point_name, true, false)
		if not marker is Node3D:
			push_warning("ASTROMECHA artwork missing HP_" + point_name + "; keeping functional placeholder.")
			asset.free()
			return false
		mapped[point_name] = marker
	if not asset is Node3D:
		asset.free()
		return false
	add_child(asset)
	hardpoints = mapped
	for point_name in ["manipulator", "shoulder_port", "shoulder_starboard", "main_port", "main_starboard", "docking", "deployable_dorsal", "deployable_port", "deployable_starboard"]:
		var marker: Node = asset.find_child("HP_" + point_name, true, false)
		if marker is Node3D:
			hardpoints[point_name] = marker
	tool_pivot = asset.find_child("ToolGimbal", true, false) as Node3D
	_tool_slide = asset.find_child("RecoilSlideArtwork", true, false) as Node3D
	replacement_asset_path = candidate.resource_path
	return true

func get_hardpoint(point_name: String) -> Node3D:
	return hardpoints.get(point_name) as Node3D

func set_physical_arm_count(count: int) -> void:
	# Hide only the owned rigid placeholder appendages. External assets retain
	# their published hardpoints and can implement this visual hook themselves.
	# Rebuild batches so a profile switch cannot resurrect obsolete rigid arms.
	_clear_render_batches()
	_physical_arm_sides.clear()
	if count > 0:
		_physical_arm_sides.append("Port")
	if count > 1:
		_physical_arm_sides.append("Starboard")
	for child: Node in get_children():
		if child is MeshInstance3D and _is_replaced_arm_mesh(child):
			(child as MeshInstance3D).visible = false
	if _batch_enabled:
		_rebuild_render_batches()

func _is_replaced_arm_mesh(part: Node) -> bool:
	if not _placeholder:
		return false
	var part_name: String = str(part.name)
	for side: String in _physical_arm_sides:
		for suffix: String in ["ArmBearing", "UpperArm", "ArmArmour", "Elbow"]:
			if part_name.begins_with(side + suffix):
				return true
	if "Port" in _physical_arm_sides:
		for prefix: String in ["ManipulatorForearm", "ClampRail", "ClampTip"]:
			if part_name.begins_with(prefix):
				return true
	return false

func set_tool_direction(local_direction: Vector3) -> void:
	if is_instance_valid(tool_pivot) and local_direction.length_squared() > 0.5:
		tool_pivot.quaternion = Quaternion(Vector3.FORWARD, local_direction.normalized())

func tool_fired(strength: float) -> void:
	_tool_recoil = minf(0.36, maxf(_tool_recoil, strength * 0.28))

func update_visuals(telemetry: Dictionary, delta: float) -> void:
	_tool_recoil = move_toward(_tool_recoil, 0.0, delta * 0.85)
	if is_instance_valid(_tool_slide):
		_tool_slide.position.z = _tool_recoil
	var thrusters: Array = telemetry.get("thrusters", [])
	for index in range(thrusters.size()):
		var jet: Dictionary = thrusters[index]
		var identifier: String = str(jet.get("id", index))
		var position_m: Vector3 = jet.get("position_m", jet.get("position", Vector3.ZERO))
		var direction: Vector3 = jet.get("direction", jet.get("direction_local", Vector3.FORWARD))
		var group: String = str(jet.get("group", "manoeuvre"))
		if not _jet_visuals.has(identifier):
			_jet_visuals[identifier] = _make_jet(position_m, direction, group, identifier)
		var visual: Node3D = _jet_visuals[identifier]
		var output: float = float(jet.get("output", jet.get("actual_output", jet.get("throttle", 0.0))))
		if jet.has("force_n") and jet.has("max_force_n") and jet.force_n is float:
			output = absf(float(jet.force_n)) / maxf(0.001, float(jet.max_force_n))
		output = clampf(output, 0.0, 1.0)
		visual.visible = output > 0.015
		var plume: Node3D = visual.get_node("Plume")
		var main: bool = group == "main"
		var length_m: float = (1.2 + 5.4 * output) if main else (0.14 + 1.05 * output)
		var width_m: float = (0.35 + 0.25 * output) if main else (0.07 + 0.1 * output)
		plume.scale = Vector3(width_m, length_m, width_m)
		plume.position.y = length_m * 0.5
	if _batch_enabled and _batch_dirty:
		_rebuild_render_batches()

func _make_jet(position_m: Vector3, direction: Vector3, group: String, identifier: String) -> Node3D:
	var node := Node3D.new()
	node.name = "FX_" + identifier
	node.position = position_m
	if direction.length_squared() > 0.1:
		node.quaternion = Quaternion(Vector3.UP, -direction.normalized())
	add_child(node)
	var hardpoint := Marker3D.new()
	hardpoint.name = "HP_thruster_" + identifier
	hardpoint.position = position_m
	hardpoint.quaternion = Quaternion(Vector3.FORWARD, direction.normalized())
	add_child(hardpoint)
	hardpoints["thruster_" + identifier] = hardpoint
	# Nozzle marker follows the actual actuator location, even after artwork replacement.
	var nozzle := MeshInstance3D.new()
	var collar := CylinderMesh.new()
	collar.top_radius = 0.16 if group != "main" else 0.55
	collar.bottom_radius = collar.top_radius * 0.7
	collar.height = 0.2
	collar.radial_segments = 8
	collar.cap_top = false
	collar.cap_bottom = false
	nozzle.mesh = collar
	nozzle.material_override = _materials.steel
	# The nozzle remains visible independently of the plume.
	nozzle.position = position_m
	nozzle.quaternion = node.quaternion
	if group == "main" and replacement_asset_path.is_empty():
		# The placeholder already has a proper open engine bell at this location.
		nozzle.free()
	else:
		add_child(nozzle)
		if _batch_enabled:
			_batch_dirty = true
	var plume := MeshInstance3D.new()
	plume.name = "Plume"
	var mesh := CylinderMesh.new()
	mesh.top_radius = 0.015
	mesh.bottom_radius = 1.0
	mesh.height = 1.0
	mesh.radial_segments = 7
	plume.mesh = mesh
	var color := Color("90c9e6") if group == "main" else Color("c8d8df")
	var material := _material(color, 1.0, 0.0, color, 1.65 if group == "main" else 0.8)
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	plume.material_override = material
	plume.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.add_child(plume)
	return node

func _marker(point_name: String, parent_node: Node3D, at: Vector3) -> void:
	var marker := Marker3D.new()
	marker.name = "HP_" + point_name
	marker.position = at
	parent_node.add_child(marker)
	hardpoints[point_name] = marker

func _material(color: Color, roughness: float, metallic: float, emission: Color = Color.BLACK, energy: float = 0.0) -> StandardMaterial3D:
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = roughness
	mat.metallic = metallic
	if ProjectSettings.get_setting("astromecha/lab_vertex_materials", false):
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_PER_VERTEX
	if energy > 0.0:
		mat.emission_enabled = true
		mat.emission = emission
		mat.emission_energy_multiplier = energy
	return mat

func _box(parent_node: Node3D, part_name: String, dimensions: Vector3, at: Vector3, mat_name: String) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = dimensions
	return _mesh(parent_node, part_name, mesh, at, mat_name)

func _bevel_box(parent_node: Node3D, part_name: String, dimensions: Vector3, at: Vector3, mat_name: String) -> MeshInstance3D:
	var x: float = dimensions.x * 0.5
	var y: float = dimensions.y * 0.5
	var z: float = dimensions.z * 0.5
	var bevel: float = minf(x, y) * 0.23
	var ring: Array[Vector2] = [Vector2(-x + bevel, -y), Vector2(x - bevel, -y), Vector2(x, -y + bevel), Vector2(x, y - bevel), Vector2(x - bevel, y), Vector2(-x + bevel, y), Vector2(-x, y - bevel), Vector2(-x, -y + bevel)]
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(8):
		var j: int = (i + 1) % 8
		var a := Vector3(ring[i].x, ring[i].y, -z)
		var b := Vector3(ring[j].x, ring[j].y, -z)
		var c := Vector3(ring[j].x, ring[j].y, z)
		var d := Vector3(ring[i].x, ring[i].y, z)
		# Clockwise front faces in Godot.
		for vertex in [a, c, b, a, d, c]:
			surface.add_vertex(vertex)
		for vertex in [Vector3(0, 0, -z), a, b, Vector3(0, 0, z), c, d]:
			surface.add_vertex(vertex)
	surface.generate_normals()
	return _mesh(parent_node, part_name, surface.commit(), at, mat_name)

func _cylinder(parent_node: Node3D, part_name: String, at: Vector3, direction: Vector3, radius: float, length_m: float, mat_name: String, sides: int = 8, inner_radius: float = -1.0) -> MeshInstance3D:
	var cylinder := CylinderMesh.new()
	cylinder.top_radius = radius
	cylinder.bottom_radius = inner_radius if inner_radius >= 0.0 else radius
	cylinder.height = length_m
	cylinder.radial_segments = sides
	var node: MeshInstance3D = _mesh(parent_node, part_name, cylinder, at, mat_name)
	node.quaternion = Quaternion(Vector3.UP, direction.normalized())
	return node

func _ring(parent_node: Node3D, part_name: String, at: Vector3, direction: Vector3, inner_radius: float, outer_radius: float, mat_name: String) -> void:
	var mesh := TorusMesh.new()
	mesh.inner_radius = inner_radius
	mesh.outer_radius = outer_radius
	mesh.rings = 16
	mesh.ring_segments = 6
	var node: MeshInstance3D = _mesh(parent_node, part_name, mesh, at, mat_name)
	node.quaternion = Quaternion(Vector3.UP, direction.normalized())

func _strut(parent_node: Node3D, part_name: String, from: Vector3, to: Vector3, width: float, mat_name: String) -> void:
	var mesh := BoxMesh.new()
	mesh.size = Vector3(width, from.distance_to(to), width)
	var node: MeshInstance3D = _mesh(parent_node, part_name, mesh, (from + to) * 0.5, mat_name)
	node.quaternion = Quaternion(Vector3.UP, (to - from).normalized())

func _mesh(parent_node: Node3D, part_name: String, mesh: Mesh, at: Vector3, mat_name: String) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.name = part_name
	node.mesh = mesh
	node.position = at
	node.material_override = _materials[mat_name]
	parent_node.add_child(node)
	return node

# Experimental presentation-only batching: built-in rigid hull meshes only.
# Articulation, recoil slide, all hardpoints and actual-output plumes are excluded.
func set_render_batching(enabled: bool) -> void:
	var wanted: bool = enabled and _placeholder
	if wanted == _batch_enabled:
		return
	_batch_enabled = wanted
	if wanted:
		_rebuild_render_batches()
	else:
		_clear_render_batches()

func render_batch_receipt() -> Dictionary:
	return {"requested": _batch_enabled, "placeholder": _placeholder,
		"sources": _batch_sources.size(), "batches": _batch_nodes.size(),
		"triangles": _batch_triangles}

func _clear_render_batches() -> void:
	for original: MeshInstance3D in _batch_sources:
		if is_instance_valid(original):
			original.visible = not _is_replaced_arm_mesh(original)
	for merged: MeshInstance3D in _batch_nodes:
		if is_instance_valid(merged):
			remove_child(merged)
			merged.queue_free()
	_batch_sources.clear()
	_batch_nodes.clear()
	_batch_triangles = 0
	_batch_dirty = false

func _rebuild_render_batches() -> void:
	_clear_render_batches()
	var groups: Dictionary = {}
	for child: Node in get_children():
		if not child is MeshInstance3D:
			continue
		var part: MeshInstance3D = child as MeshInstance3D
		if not part.visible or part.mesh == null or part.mesh.get_surface_count() != 1:
			continue
		# Only the known plain-colour placeholder materials; no external meshes.
		if part.material_override == null or part.material_override not in _materials.values():
			continue
		if part.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_ON:
			continue
		if part.mesh is ArrayMesh and (part.mesh as ArrayMesh).surface_get_primitive_type(0) != Mesh.PRIMITIVE_TRIANGLES:
			continue
		var material: Material = part.material_override
		if not groups.has(material):
			groups[material] = []
		groups[material].append(part)
	for material: Material in groups:
		var parts: Array = groups[material]
		if parts.size() < 2:
			continue
		var vertices := PackedVector3Array()
		var normals := PackedVector3Array()
		var indices := PackedInt32Array()
		var valid: bool = true
		for part: MeshInstance3D in parts:
			var src: Array = part.mesh.surface_get_arrays(0)
			var src_vertices: PackedVector3Array = src[Mesh.ARRAY_VERTEX]
			if src[Mesh.ARRAY_NORMAL] == null:
				valid = false
				break
			var src_normals: PackedVector3Array = src[Mesh.ARRAY_NORMAL]
			if src_vertices.is_empty() or src_normals.size() != src_vertices.size():
				valid = false
				break
			var offset: int = vertices.size()
			var normal_basis: Basis = part.transform.basis.inverse().transposed()
			for i: int in range(src_vertices.size()):
				vertices.append(part.transform * src_vertices[i])
				normals.append((normal_basis * src_normals[i]).normalized())
			var src_indices := PackedInt32Array()
			if src[Mesh.ARRAY_INDEX] != null:
				src_indices = src[Mesh.ARRAY_INDEX]
			if src_indices.is_empty():
				for i: int in range(src_vertices.size()):
					indices.append(offset + i)
				if src_vertices.size() % 3 != 0:
					valid = false
			else:
				if src_indices.size() % 3 != 0:
					valid = false
				for i: int in src_indices:
					if i < 0 or i >= src_vertices.size():
						valid = false
					indices.append(offset + i)
		if not valid or indices.is_empty():
			continue
		# Placeholder materials have no UV textures or tangent-space normal maps.
		# Preserve topology, local transforms, normals and original material.
		var arrays: Array = []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = vertices
		arrays[Mesh.ARRAY_NORMAL] = normals
		arrays[Mesh.ARRAY_INDEX] = indices
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		if mesh.get_surface_count() != 1:
			continue
		var merged := MeshInstance3D.new()
		merged.name = "RenderBatch_%d" % _batch_nodes.size()
		merged.mesh = mesh
		merged.material_override = material
		add_child(merged)
		_batch_nodes.append(merged)
		_batch_triangles += indices.size() / 3
		for part: MeshInstance3D in parts:
			part.visible = false
			_batch_sources.append(part)
