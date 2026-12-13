extends RefCounted
## Explicit, reproducible initial conditions. No continuous movement authority.
## Every target uses the normal material-bearing, excavatable asteroid class.

const GEOMETRY = preload("res://gameplay/astromecha/world/fracture_geometry.gd")
const ASTEROID = preload("res://gameplay/astromecha/world/asteroid_body.gd")

static func populate(field: Node3D, scenario: String) -> Dictionary:
	var started: int = Time.get_ticks_usec()
	var small: bool = scenario == "fragment"
	var radii := Vector3(0.9, 0.85, 0.8) if small else Vector3(8.0, 7.0, 5.0)
	var cells: Array = GEOMETRY.make_cells(120131, radii, 6 if small else 32)
	var face: Dictionary = _approach_face(cells)
	var normal: Vector3 = face.normal
	var rotation := Basis(Quaternion(normal, Vector3.BACK))
	var surface := Vector3(-3.05, -0.25, 0.0)
	var asteroid = ASTEROID.new()
	asteroid.name = "ArmCourseTarget"
	asteroid.configure(cells, 650.0, "arm_course_" + scenario, Color(0.36, 0.31, 0.24), small)
	asteroid.display_name = "Free fragment / arm laboratory" if small else "Contact face / arm laboratory"
	asteroid.position = surface - rotation * (face.point as Vector3)
	asteroid.basis = rotation * asteroid.principal_to_hull
	field.add_child(asteroid)
	asteroid.can_sleep = false
	if scenario == "moving":
		asteroid.linear_velocity = Vector3(0.06, 0.0, 0.0)
		asteroid.angular_velocity = Vector3(0.0, 0.0, 0.015)
	field.bodies.append(asteroid)
	if small:
		field.fragments.append(asteroid)
	field.landmarks.append({"id": asteroid.asteroid_id, "name": asteroid.display_name,
		"position": asteroid.position, "radius_m": radii.length() / sqrt(3.0), "body": asteroid})
	field.initial_mass_kg = asteroid.mass
	field._initial_asteroid_count = 0 if small else 1
	field.field_seed = 120131
	field.density_preset = "arm_" + scenario
	field.generation_cost_ms = float(Time.get_ticks_usec() - started) / 1000.0
	var distance_m: float = 32.0 if scenario == "transit" else (6.5 if small or scenario == "moving" else 8.0)
	return {"schema": 1, "scenario": scenario, "seed": 120131,
		"initial_condition": "explicit_operator_reset", "target_body": asteroid,
		"asteroid_id": asteroid.asteroid_id, "support_cell_id": face.cell_id,
		"surface_local_m": face.point, "normal_local": face.normal,
		"surface_world_m": surface, "normal_world": Vector3.BACK,
		"target_mass_kg": asteroid.mass, "ship_position_m": Vector3(0.0, 0.0, distance_m),
		"ship_initial_velocity_m_s": Vector3.ZERO, "arm_count": 2 if scenario == "bracing" else 1,
		"title": "Free fragment" if small else ("Moving asteroid" if scenario == "moving" else "Compliant contact")}

static func _approach_face(cells: Array) -> Dictionary:
	var selected: Dictionary = {}
	var best_score: float = -1.0
	for cell: Dictionary in cells:
		for face: Dictionary in cell.faces:
			if int(face.neighbour) >= 0 or (face.points as PackedVector3Array).size() < 3:
				continue
			var points: PackedVector3Array = face.points
			var normal: Vector3 = (points[1] - points[0]).cross(points[2] - points[0]).normalized()
			if normal.dot(Vector3.BACK) < 0.5:
				continue
			var center := Vector3.ZERO
			for point: Vector3 in points:
				center += point
			center /= points.size()
			var area: float = 0.0
			for index in range(1, points.size() - 1):
				area += (points[index] - points[0]).cross(points[index + 1] - points[0]).length() * 0.5
			var score: float = area * pow(normal.dot(Vector3.BACK), 4.0)
			if score > best_score:
				best_score = score
				selected = {"point": center, "normal": normal, "cell_id": int(cell.id), "area_m2": area}
	return selected
