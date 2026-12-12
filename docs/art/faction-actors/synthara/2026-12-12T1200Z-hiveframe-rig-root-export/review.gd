extends SceneTree

func _initialize() -> void:
	var state := GLTFState.new()
	var doc := GLTFDocument.new()
	if doc.append_from_file("res://hiveframe-root-review.glb",state) != OK:
		quit(1)
		return
	var root := doc.generate_scene(state)
	if root == null:
		quit(2)
		return
	var scene_manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://manifest.json"))
	var names: Array[String] = []
	var animation_clips := 0
	var stack: Array[Node] = [root]
	while not stack.is_empty():
		var node: Node = stack.pop_back()
		if node is MeshInstance3D:
			names.append(str(node.name).replace("_"," "))
		if node is AnimationPlayer:
			animation_clips += node.get_animation_list().size()
		for child in node.get_children():
			stack.append(child)
	var miss: Array[String] = []
	for name in scene_manifest["positive_art_witnesses"]:
		if not names.has(str(name).replace("_"," ").replace("."," ")):
			if not names.has(str(name).replace("_"," ")):
				miss.append(name)
	var old := names.has("Broad sculpted thrust bell")
	print(JSON.stringify({"instantiated_meshes":names.size(),"positive_missing":miss,"old_bell_present":old,"animation_clips":animation_clips}))
	root.free()
	quit(0 if names.size() == 205 and miss.is_empty() and not old and animation_clips == 22 else 3)
