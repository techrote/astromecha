extends SceneTree

func _initialize():
	call_deferred("run")

func run():
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	if doc.append_from_file("res://Dossier-R3-Heavy-Skeleton.glb", state) != OK:
		quit(1)
		return
	var actor = doc.generate_scene(state)
	root.add_child(actor)
	var manifest = JSON.parse_string(FileAccess.get_file_as_string("res://hardpoints.json"))
	var errors: Array[String] = []
	var max_error: float = 0.0
	for label in manifest:
		var node = actor.find_child(label, true, false)
		if node == null:
			errors.append("Missing: " + label)
			continue
		var p = manifest[label].local_translate_blender_xyz
		max_error = maxf(max_error, node.position.distance_to(Vector3(p[0], p[2], -p[1])))
		var parent_name = manifest[label].parent
		if parent_name != null and node.get_parent().name != parent_name:
			errors.append("Wrong parent: " + label)
	if max_error > .00001:
		errors.append("Bad rest transform")
	var port = actor.find_child("Port_Elbow", true, false)
	var port_tip = actor.find_child("Port_Tool_Seat", true, false)
	var star_tip = actor.find_child("Starboard_Tool_Seat", true, false)
	var ap = actor.find_children("*", "AnimationPlayer", true, false)
	var tracks: int = 0
	var motion: float = 0.0
	var opposite: float = 0.0
	var detach: float = 0.0
	if ap.is_empty() or port == null or port_tip == null or star_tip == null:
		errors.append("Missing animation player or arm nodes")
	else:
		for clip in ap[0].get_animation_list():
			tracks += ap[0].get_animation(clip).get_track_count()
		var x: Vector3 = port_tip.global_position
		var y: Vector3 = star_tip.global_position
		port.rotate_x(.314159)
		motion = x.distance_to(port_tip.global_position)
		opposite = y.distance_to(star_tip.global_position)
		var before: Transform3D = port_tip.global_transform
		port_tip.reparent(root, true)
		detach = before.origin.distance_to(port_tip.global_position)
		if motion < .10 or opposite > .00001 or detach > .00001 or tracks < 6:
			errors.append("Articulation, imported clip, or detach failed")
	print(JSON.stringify({"anchors":manifest.size(),"rest_error":max_error,"animation_tracks":tracks,"port_motion":motion,"opposite_drift":opposite,"detach_drift":detach,"errors":errors}))
	quit(0 if errors.is_empty() else 1)
