extends SceneTree
## Exact synchronous profile changes on the real native application.
## This is not a benchmark and not a substitute for ordinary browser play.
const MAIN = preload("res://scenes/astromecha/asteroid_run.tscn")
var app: Node3D
var checks: Array[Dictionary] = []
var failures: int = 0

func _initialize() -> void:
	call_deferred("_run")

func _check(label: String, condition: bool, detail: Variant = null) -> void:
	checks.append({"case": label, "pass": condition, "measured": detail})
	if not condition:
		failures += 1
		push_error("ASTROMECHA render qualification: " + label + " / " + str(detail))

func _vkey(v: Vector3) -> String:
	return "%d,%d,%d" % [roundi(v.x * 100000.0), roundi(v.y * 100000.0), roundi(v.z * 100000.0)]

# Independent multisets of oriented triangles in rigid hull-local coordinates.
# Quantization tolerance is 1e-5 m; tool articulation is intentionally excluded.
func _hull_triangles() -> Dictionary:
	var result: Dictionary = {}
	for child: Node in app.rig.artwork.get_children():
		if not child is MeshInstance3D:
			continue
		var part: MeshInstance3D = child as MeshInstance3D
		if not part.visible or part.mesh == null or part.material_override == null:
			continue
		for surface: int in range(part.mesh.get_surface_count()):
			var arrays: Array = part.mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var indices := PackedInt32Array()
			if arrays[Mesh.ARRAY_INDEX] != null:
				indices = arrays[Mesh.ARRAY_INDEX]
			var count: int = vertices.size() if indices.is_empty() else indices.size()
			for i: int in range(0, count - 2, 3):
				var ia: int = i if indices.is_empty() else indices[i]
				var ib: int = i + 1 if indices.is_empty() else indices[i + 1]
				var ic: int = i + 2 if indices.is_empty() else indices[i + 2]
				var key: String = "%d|%s|%s|%s" % [part.material_override.get_instance_id(),
					_vkey(part.transform * vertices[ia]), _vkey(part.transform * vertices[ib]),
					_vkey(part.transform * vertices[ic])]
				result[key] = int(result.get(key, 0)) + 1
	return result

func _physical_snapshot() -> Array:
	var stats: Dictionary = app.field.get_stats()
	var camera: Camera3D = app.rig.get_camera()
	var muzzle: Node3D = app.rig.artwork.get_hardpoint("tool_muzzle")
	return [app.spawn_generation, app.ship.get_instance_id(), app.ship.mass, app.ship.inertia,
		app.ship.center_of_mass, app.ship.global_transform, app.ship.linear_velocity, app.ship.angular_velocity,
		app.field.get_instance_id(), stats.represented_mass_kg, stats.material_cells,
		stats.collision_shapes, stats.rigid_bodies, stats.fragments, app.rig.tool.shots_fired,
		camera.get_instance_id(), camera.global_transform, camera.fov, camera.near, camera.far,
		camera.projection, camera.keep_aspect, muzzle.get_instance_id(), muzzle.global_transform,
		app.rig.aim_stick, app.rig.get_alignment_observation(), app.rig.camera_controller.get_observation(),
		app.rig.settings.duplicate(true), Engine.physics_ticks_per_second, Engine.get_physics_frames()]

func _count_vertex_materials() -> int:
	var count: int = 0
	for root_node: Node in [app.field, app.rig.artwork]:
		for child: Node in root_node.find_children("*", "MeshInstance3D", true, false):
			var part: MeshInstance3D = child as MeshInstance3D
			var materials: Array = [part.material_override]
			if part.mesh != null:
				for index: int in range(part.mesh.get_surface_count()):
					materials.append(part.get_surface_override_material(index))
			for material: Material in materials:
				if material is StandardMaterial3D and (material as StandardMaterial3D).shading_mode == BaseMaterial3D.SHADING_MODE_PER_VERTEX:
					count += 1
	return count

func _run() -> void:
	app = MAIN.instantiate()
	root.add_child(app)
	current_scene = app
	for i: int in range(8):
		await physics_frame
	_check("native backend remains authenticated", PhysicsServer3D.get_class() == "RapierPhysicsServer3D" and str(PhysicsServer3D.call("get_version")) == "0.36.1")
	_check("60 Hz physical authority", Engine.physics_ticks_per_second == 60)
	var lab: Node = app.render_lab
	lab.apply_profile("standard")
	var original: Dictionary = lab.snapshot()
	var baseline: Array = _physical_snapshot()
	var geometry: Dictionary = _hull_triangles()
	_check("original geometry nonempty", not geometry.is_empty(), geometry.size())
	for name: String in ["fast", "laboratory", "laboratory-batched", "laboratory-vertex",
		"laboratory-nearest", "laboratory-audio-off", "diagnostic-hud-hidden", "diagnostic-minimal", "standard"]:
		lab.apply_profile(name)
		var snap: Dictionary = lab.snapshot()
		var projection: Dictionary = snap.projection_check
		_check(name + ": profile identity and camera projection", snap.profile == name and projection.same_viewport and
			projection.max_ray_origin_error_m <= 0.000001 and projection.max_ray_direction_delta <= 0.000001, projection)
		_check(name + ": exact synchronous physical and tool invariants", _physical_snapshot() == baseline)
		if name == "laboratory-batched":
			var receipt: Dictionary = snap.batching
			_check("batching is effective", receipt.sources > receipt.batches and receipt.triangles > 0, receipt)
			_check("material and oriented hull triangle multiset preserved", _hull_triangles() == geometry)
		if name == "laboratory-vertex":
			_check("per-vertex material isolation really applied", _count_vertex_materials() > 0, _count_vertex_materials())
		if name == "laboratory-audio-off":
			_check("independent audio synthesis isolation", not snap.audio_synthesis)
		if name == "diagnostic-minimal":
			_check("diagnostic visibility isolated", not snap.hud_visible and not snap.world_visible)
	for scale: float in [1.0, 0.75, 0.5, 0.375, 0.25]:
		lab.apply_profile("laboratory", scale)
		var snap: Dictionary = lab.snapshot()
		_check("world scale %.3f readback" % scale, absf(snap.scale_readback - scale) < 0.000001 and snap.projection_check.same_viewport)
		_check("world scale %.3f physics invariance" % scale, _physical_snapshot() == baseline)
	lab.apply_profile("standard")
	var restored: Dictionary = lab.snapshot()
	_check("Standard restores original viewport, light and visibility", restored.scale_readback == original.scale_readback and
		restored.scaling_mode == original.scaling_mode and restored.shadows == original.shadows and
		restored.rim == original.rim and restored.hud_visible and restored.world_visible and restored.audio_synthesis)
	_check("Standard restores material and topology", _count_vertex_materials() == 0 and not restored.batching.requested and _hull_triangles() == geometry)
	_check("no physics world replacement or tick change", _physical_snapshot() == baseline)
	print("ASTROMECHA_RENDER_PROFILE_RESULT ", JSON.stringify({"backend": PhysicsServer3D.get_class(),
		"checks": checks, "failures": failures, "hull_triangle_keys": geometry.size()}))
	quit(0 if failures == 0 else 1)
