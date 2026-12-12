extends SceneTree

func _initialize() -> void:
	call_deferred("test")

func test() -> void:
	var a = load("res://covenant.glb").instantiate()
	var b = load("res://covenant-socket.glb").instantiate()
	root.add_child(a)
	root.add_child(b)
	var marker = b.find_child("Covenant_Grab_Anchor", true, false)
	if not marker or marker.get_parent().name != "Manipulator_wrist" or not marker.position.is_equal_approx(Vector3(0,0,-.19)):
		push_error("Wrist parenting or local origin did not survive import")
		quit(1)
		return
	var ap = a.find_children("*", "AnimationPlayer", true, false)[0]
	var bp = b.find_children("*", "AnimationPlayer", true, false)[0]
	var meshes = a.find_children("*", "MeshInstance3D", true, false)
	var clips = ap.get_animation_list()
	var count = 0
	var marker_travel = 0.0
	var origin = marker.global_position
	if clips != bp.get_animation_list() or clips.size() != 18 or meshes.size() != 252:
		push_error("Clip or mesh count changed")
		quit(1)
		return
	for clip in clips:
		ap.play(clip); bp.play(clip)
		for i in range(5):
			var t = ap.get_animation(clip).length * i / 4.0
			ap.seek(t,true); bp.seek(t,true)
			var expected = marker.get_parent().to_global(Vector3(0,0,-.19))
			if not marker.global_position.is_equal_approx(expected):
				push_error("Anchor detached at " + clip)
				quit(1)
				return
			marker_travel = maxf(marker_travel, origin.distance_to(marker.global_position))
			for m in meshes:
				var other = b.get_node_or_null(a.get_path_to(m))
				if not other or not m.global_transform.is_equal_approx(other.global_transform):
					push_error("Mesh transform mismatch " + str(m.name) + " " + clip)
					quit(1)
					return
				count += 1
	if marker_travel < .02:
		push_error("No moving anchor control")
		quit(1)
		return
	var result = {"samples": 90, "mesh_transform_comparisons": count, "max_anchor_displacement_m": marker_travel, "local_position_m":[marker.position.x, marker.position.y, marker.position.z],"version":Engine.get_version_info()["string"]}
	FileAccess.open("res://../qc-godot.json",FileAccess.WRITE).store_string(JSON.stringify(result,"  ")+"\n")
	print(result)
	quit(0)
