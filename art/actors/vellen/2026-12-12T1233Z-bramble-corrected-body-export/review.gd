extends SceneTree
func _initialize():
	var doc = GLTFDocument.new()
	var data = GLTFState.new()
	if doc.append_from_file("res://bramble-review.glb",data) != OK:
		quit(1)
		return
	var root = doc.generate_scene(data)
	var queue = [root]
	var mesh_count = 0
	var clips = 0
	while not queue.is_empty():
		var n = queue.pop_back()
		if n is MeshInstance3D: mesh_count += 1
		if n is AnimationPlayer: clips += n.get_animation_list().size()
		queue.append_array(n.get_children())
	print(JSON.stringify({"mesh_count":mesh_count,"clips":clips}))
	var manifest = JSON.parse_string(FileAccess.get_file_as_string("res://export-audit.json"))
	root.free()
	quit(0 if mesh_count == manifest["visible_meshes"] and clips == manifest["animations"].size() else 2)
