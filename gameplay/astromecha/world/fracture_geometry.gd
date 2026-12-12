extends RefCounted
## Deterministic convex Voronoi cells inside a clipped asteroid hull.
## Faces retain their neighbour ID, so attached internal faces need not be drawn.
## Volumes and full inertia tensors are integrated over the actual polyhedra.

const MASS_MATH = preload("res://gameplay/spacecraft/spacecraft_model.gd")
const EPS: float = 0.000002

static func outer_product(a: Vector3, b: Vector3) -> Basis:
	return Basis(a * b.x, a * b.y, a * b.z)

static func add_tensor(a: Basis, b: Basis) -> Basis:
	return Basis(a.x + b.x, a.y + b.y, a.z + b.z)

static func subtract_tensor(a: Basis, b: Basis) -> Basis:
	return Basis(a.x - b.x, a.y - b.y, a.z - b.z)

static func parallel_axis(mass_kg: float, offset: Vector3) -> Basis:
	return subtract_tensor(Basis.from_scale(Vector3.ONE * offset.length_squared()), outer_product(offset, offset)) * mass_kg

static func _cube() -> Array:
	var r: float = 1.25
	var result: Array = []
	for axis in range(3):
		for sign_value in [-1.0, 1.0]:
			var normal := Vector3.ZERO
			normal[axis] = sign_value
			var tangent := Vector3.ZERO
			tangent[(axis + 1) % 3] = r
			var bitangent: Vector3 = normal.cross(tangent)
			var center: Vector3 = normal * r
			result.append({"points": PackedVector3Array([center - tangent - bitangent,
				center + tangent - bitangent, center + tangent + bitangent, center - tangent + bitangent]),
				"neighbour": -1})
	return result

static func _unique_add(points: Array, value: Vector3, tolerance: float = EPS) -> void:
	for existing: Vector3 in points:
		if existing.distance_squared_to(value) < tolerance * tolerance:
			return
	points.append(value)

static func clip_polyhedron(faces: Array, normal: Vector3, distance: float, neighbour: int) -> Array:
	var result: Array = []
	var intersections: Array = []
	for face: Dictionary in faces:
		var polygon: PackedVector3Array = face.points
		var clipped := PackedVector3Array()
		for index in range(polygon.size()):
			var a: Vector3 = polygon[index]
			var b: Vector3 = polygon[(index + 1) % polygon.size()]
			var da: float = normal.dot(a) - distance
			var db: float = normal.dot(b) - distance
			var inside_a: bool = da <= EPS
			var inside_b: bool = db <= EPS
			if inside_a:
				clipped.append(a)
			if inside_a != inside_b and absf(da - db) > 0.00000001:
				var point: Vector3 = a.lerp(b, clampf(da / (da - db), 0.0, 1.0))
				clipped.append(point)
				_unique_add(intersections, point)
		var clean: Array = []
		for point: Vector3 in clipped:
			_unique_add(clean, point)
		if clean.size() >= 3:
			result.append({"points": PackedVector3Array(clean), "neighbour": int(face.neighbour)})
	if intersections.size() >= 3:
		var center := Vector3.ZERO
		for point: Vector3 in intersections:
			center += point
		center /= float(intersections.size())
		var tangent: Vector3 = normal.cross(Vector3.UP).normalized()
		if tangent.length_squared() < 0.1:
			tangent = normal.cross(Vector3.RIGHT).normalized()
		var bitangent: Vector3 = normal.cross(tangent).normalized()
		var ordered: Array = []
		for point: Vector3 in intersections:
			var relative: Vector3 = point - center
			ordered.append({"angle": atan2(relative.dot(bitangent), relative.dot(tangent)), "point": point})
		ordered.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.angle) < float(b.angle))
		var cap := PackedVector3Array()
		for item: Dictionary in ordered:
			cap.append(item.point)
		result.append({"points": cap, "neighbour": neighbour})
	return result

static func make_cells(seed_value: int, radii_m: Vector3, cell_count: int) -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var hull: Array = _cube()
	var planes: Array = []
	# A clipped unit hull stays convex even when the support distances vary.
	for index in range(28):
		var y: float = 1.0 - 2.0 * (float(index) + 0.5) / 28.0
		var azimuth: float = float(index) * 2.399963229728653
		var radius: float = sqrt(maxf(0.0, 1.0 - y * y))
		var normal := Vector3(cos(azimuth) * radius, y, sin(azimuth) * radius)
		var distance: float = rng.randf_range(0.84, 1.04)
		planes.append({"normal": normal, "distance": distance})
		hull = clip_polyhedron(hull, normal, distance, -1)
	var seeds: Array[Vector3] = [Vector3.ZERO]
	var separation: float = 0.84 / pow(float(maxi(cell_count, 2)), 1.0 / 3.0)
	var attempts: int = 0
	while seeds.size() < cell_count and attempts < cell_count * 160:
		attempts += 1
		var point := Vector3(rng.randf_range(-0.96, 0.96), rng.randf_range(-0.96, 0.96), rng.randf_range(-0.96, 0.96))
		var accepted: bool = true
		for plane: Dictionary in planes:
			if (plane.normal as Vector3).dot(point) > float(plane.distance) * 0.97:
				accepted = false
				break
		if not accepted:
			continue
		for existing: Vector3 in seeds:
			if existing.distance_to(point) < separation:
				accepted = false
				break
		if accepted:
			seeds.append(point)
	var result: Array = []
	for index in range(seeds.size()):
		var faces: Array = hull.duplicate(true)
		var neighbours: Array = []
		for other_index in range(seeds.size()):
			if other_index != index:
				neighbours.append({"index": other_index, "distance": seeds[index].distance_squared_to(seeds[other_index])})
		neighbours.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.distance) < float(b.distance))
		for neighbour: Dictionary in neighbours:
			var other_index: int = int(neighbour.index)
			var difference: Vector3 = seeds[other_index] - seeds[index]
			var normal: Vector3 = difference.normalized()
			var distance: float = (seeds[other_index].length_squared() - seeds[index].length_squared()) / (2.0 * difference.length())
			faces = clip_polyhedron(faces, normal, distance, other_index)
			if faces.is_empty():
				break
		var vertices: Array = []
		for face: Dictionary in faces:
			var scaled := PackedVector3Array()
			for point: Vector3 in face.points:
				var metres: Vector3 = point * radii_m
				scaled.append(metres)
				_unique_add(vertices, metres, EPS * radii_m.length())
			face.points = scaled
		if vertices.size() < 4:
			continue
		var props: Dictionary = polyhedron_properties(faces)
		if float(props.volume_m3) < 0.00001:
			continue
		var radius: float = 0.0
		for point: Vector3 in vertices:
			radius = maxf(radius, point.distance_to(props.center_m))
		result.append({"id": index, "faces": faces, "vertices": PackedVector3Array(vertices),
			"volume_m3": props.volume_m3, "center_m": props.center_m,
			"unit_inertia": props.unit_inertia, "radius_m": radius,
			"damage_j": 0.0, "seed": seed_value, "fracture_level": 0})
	return result

static func subdivide_cell(cell: Dictionary) -> Array:
	# Four seeded convex children tile this exact existing volume. This is a
	# bounded second-stage material representation, not unrelated spawned debris.
	var faces: Array = cell.faces
	var center: Vector3 = cell.center_m
	var interior_radius: float = INF
	for face: Dictionary in faces:
		var p: PackedVector3Array = face.points
		var normal: Vector3 = (p[1] - p[0]).cross(p[2] - p[0]).normalized()
		interior_radius = minf(interior_radius, absf(normal.dot(center - p[0])))
	if not is_finite(interior_radius) or interior_radius < 0.05:
		return []
	var rng := RandomNumberGenerator.new()
	rng.seed = int(cell.seed) + int(cell.id) * 3967 + int(cell.get("fracture_level", 0)) * 7919
	var rotation: Basis = Basis.from_euler(Vector3(rng.randf_range(-PI, PI), rng.randf_range(-PI, PI), rng.randf_range(-PI, PI)))
	var offsets: Array[Vector3] = [Vector3(1, 1, 1), Vector3(-1, -1, 1), Vector3(-1, 1, -1), Vector3(1, -1, -1)]
	var seeds: Array[Vector3] = []
	for offset: Vector3 in offsets:
		seeds.append(center + rotation * offset.normalized() * interior_radius * 0.45)
	var result: Array = []
	var first_id: int = 100000 + int(cell.id) * 4
	for index in range(4):
		var child_faces: Array = faces.duplicate(true)
		for other in range(4):
			if other == index:
				continue
			var difference: Vector3 = seeds[other] - seeds[index]
			var normal: Vector3 = difference.normalized()
			var distance: float = (seeds[other].length_squared() - seeds[index].length_squared()) / (2.0 * difference.length())
			child_faces = clip_polyhedron(child_faces, normal, distance, first_id + other)
		var vertices: Array = []
		for face: Dictionary in child_faces:
			for vertex: Vector3 in face.points:
				_unique_add(vertices, vertex, EPS * maxf(1.0, float(cell.radius_m)))
		var props: Dictionary = polyhedron_properties(child_faces)
		if vertices.size() < 4 or float(props.volume_m3) <= 0.00001:
			return []
		var radius: float = 0.0
		for vertex: Vector3 in vertices:
			radius = maxf(radius, vertex.distance_to(props.center_m))
		result.append({"id": first_id + index, "faces": child_faces, "vertices": PackedVector3Array(vertices),
			"volume_m3": props.volume_m3, "center_m": props.center_m, "unit_inertia": props.unit_inertia,
			"radius_m": radius, "damage_j": 0.0, "seed": int(cell.seed),
			"fracture_level": int(cell.get("fracture_level", 0)) + 1, "parent_cell_id": int(cell.id)})
	return result

static func polyhedron_properties(faces: Array) -> Dictionary:
	var volume: float = 0.0
	var first_x: float = 0.0
	var first_y: float = 0.0
	var first_z: float = 0.0
	var xx: float = 0.0
	var yy: float = 0.0
	var zz: float = 0.0
	var xy: float = 0.0
	var xz: float = 0.0
	var yz: float = 0.0
	for face: Dictionary in faces:
		var p: PackedVector3Array = face.points
		for i in range(1, p.size() - 1):
			var a: Vector3 = p[0]
			var b: Vector3 = p[i]
			var c: Vector3 = p[i + 1]
			var dv: float = a.dot(b.cross(c)) / 6.0
			volume += dv
			first_x += dv * (a.x + b.x + c.x) / 4.0
			first_y += dv * (a.y + b.y + c.y) / 4.0
			first_z += dv * (a.z + b.z + c.z) / 4.0
			xx += dv * (a.x*a.x + b.x*b.x + c.x*c.x + a.x*b.x + a.x*c.x + b.x*c.x) / 10.0
			yy += dv * (a.y*a.y + b.y*b.y + c.y*c.y + a.y*b.y + a.y*c.y + b.y*c.y) / 10.0
			zz += dv * (a.z*a.z + b.z*b.z + c.z*c.z + a.z*b.z + a.z*c.z + b.z*c.z) / 10.0
			xy += dv * ((a.x+b.x+c.x)*(a.y+b.y+c.y) + a.x*a.y+b.x*b.y+c.x*c.y) / 20.0
			xz += dv * ((a.x+b.x+c.x)*(a.z+b.z+c.z) + a.x*a.z+b.x*b.z+c.x*c.z) / 20.0
			yz += dv * ((a.y+b.y+c.y)*(a.z+b.z+c.z) + a.y*a.z+b.y*b.z+c.y*c.z) / 20.0
	if volume <= 0.0000001:
		return {"volume_m3": 0.0, "center_m": Vector3.ZERO, "unit_inertia": Basis.IDENTITY}
	var center := Vector3(first_x / volume, first_y / volume, first_z / volume)
	var origin_tensor := Basis(Vector3(yy+zz, -xy, -xz), Vector3(-xy, xx+zz, -yz), Vector3(-xz, -yz, xx+yy))
	return {"volume_m3": volume, "center_m": center, "unit_inertia": subtract_tensor(origin_tensor, parallel_axis(volume, center))}

static func aggregate_properties(cells: Array, density_kg_m3: float) -> Dictionary:
	var mass_kg: float = 0.0
	var weighted := Vector3.ZERO
	for cell: Dictionary in cells:
		var cell_mass: float = float(cell.volume_m3) * density_kg_m3
		mass_kg += cell_mass
		weighted += (cell.center_m as Vector3) * cell_mass
	if mass_kg <= 0.0:
		return {}
	var center: Vector3 = weighted / mass_kg
	var tensor := Basis(Vector3.ZERO, Vector3.ZERO, Vector3.ZERO)
	for cell: Dictionary in cells:
		var cell_mass: float = float(cell.volume_m3) * density_kg_m3
		tensor = add_tensor(tensor, add_tensor((cell.unit_inertia as Basis) * density_kg_m3, parallel_axis(cell_mass, (cell.center_m as Vector3) - center)))
	var principal: Dictionary = MASS_MATH.diagonalize_symmetric(tensor)
	# A canonical ascending frame also avoids Rapier0.36.1's observation defect:
	# its inverse-inertia getter combines custom diagonal values with the
	# geometry-derived principal frame even though native torque response uses
	# the correctly authored custom tensor. Preserve the physical tensor while
	# reducing their ordering discrepancy. Small getter residuals remain and are
	# retained separately; actual native torque response is the physical oracle.
	var axes: Basis = principal.axes
	var diagonal: Vector3 = principal.diagonal
	var ordering: Array = [{"value": diagonal.x, "axis": axes.x},
		{"value": diagonal.y, "axis": axes.y}, {"value": diagonal.z, "axis": axes.z}]
	ordering.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.value) < float(b.value))
	var sorted_axes := Basis(ordering[0].axis, ordering[1].axis, ordering[2].axis)
	if sorted_axes.determinant() < 0.0:
		sorted_axes.z = -sorted_axes.z
	principal = {"axes": sorted_axes, "diagonal": Vector3(ordering[0].value, ordering[1].value, ordering[2].value)}
	return {"mass_kg": mass_kg, "center_m": center, "tensor": tensor,
		"principal_axes": principal.axes, "principal_inertia": principal.diagonal}

static func recenter_cell(cell: Dictionary) -> Dictionary:
	var result: Dictionary = cell.duplicate(true)
	var offset: Vector3 = cell.center_m
	var vertices := PackedVector3Array()
	for point: Vector3 in cell.vertices:
		vertices.append(point - offset)
	result.vertices = vertices
	for face: Dictionary in result.faces:
		var polygon := PackedVector3Array()
		for point: Vector3 in face.points:
			polygon.append(point - offset)
		face.points = polygon
	result.center_m = Vector3.ZERO
	return result

static func translate_cells(cells: Array, offset: Vector3) -> Array:
	var result: Array = cells.duplicate(true)
	for cell: Dictionary in result:
		var vertices := PackedVector3Array()
		for point: Vector3 in cell.vertices:
			vertices.append(point - offset)
		cell.vertices = vertices
		cell.center_m = (cell.center_m as Vector3) - offset
		for face: Dictionary in cell.faces:
			var polygon := PackedVector3Array()
			for point: Vector3 in face.points:
				polygon.append(point - offset)
			face.points = polygon
	return result

static func make_mesh(cells: Array, all_faces: bool = false) -> ArrayMesh:
	var active_ids: Dictionary = {}
	for cell: Dictionary in cells:
		active_ids[int(cell.id)] = true
	var mesh := ArrayMesh.new()
	for surface_kind in range(2):
		var vertices := PackedVector3Array()
		var normals := PackedVector3Array()
		var colors := PackedColorArray()
		for cell: Dictionary in cells:
			for face: Dictionary in cell.faces:
				var neighbour: int = int(face.neighbour)
				if not all_faces and neighbour >= 0 and active_ids.has(neighbour):
					continue
				if int(neighbour >= 0) != surface_kind:
					continue
				var polygon: PackedVector3Array = face.points
				var normal: Vector3 = (polygon[1] - polygon[0]).cross(polygon[2] - polygon[0]).normalized()
				var variation: float = 0.80 + float((int(cell.id) * 13 + 11) % 17) / 80.0
				var tint := Color(variation, variation, variation, 1.0)
				for i in range(1, polygon.size() - 1):
					# Godot's front-face winding is clockwise; physical integration above
					# deliberately uses conventional outward counter-clockwise polygons.
					for point: Vector3 in [polygon[0], polygon[i + 1], polygon[i]]:
						vertices.append(point)
						normals.append(normal)
						colors.append(tint)
		if not vertices.is_empty():
			var arrays: Array = []
			arrays.resize(Mesh.ARRAY_MAX)
			arrays[Mesh.ARRAY_VERTEX] = vertices
			arrays[Mesh.ARRAY_NORMAL] = normals
			arrays[Mesh.ARRAY_COLOR] = colors
			mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			mesh.surface_set_name(mesh.get_surface_count() - 1, "fresh_fracture" if surface_kind == 1 else "weathered_surface")
	return mesh
