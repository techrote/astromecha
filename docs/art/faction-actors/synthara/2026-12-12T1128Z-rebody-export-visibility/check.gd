extends SceneTree

func _initialize() -> void:
	var summary := {}
	for test in ["unfiltered","renderable","visible_and_renderable"]:
		var state := GLTFState.new()
		var doc := GLTFDocument.new()
		if doc.append_from_file("res://%s.glb" % test,state) != OK:
			quit(1)
			return
		var root := doc.generate_scene(state)
		if root == null:
			quit(2)
			return
		var names: Array[String] = []
		var clips := 0
		var stack: Array[Node] = [root]
		while not stack.is_empty():
			var n: Node = stack.pop_back()
			if n is MeshInstance3D:
				names.append(str(n.name))
			if n is AnimationPlayer:
				clips += n.get_animation_list().size()
			for child in n.get_children():
				stack.append(child)
		var bell := false
		for n in names:
			if n.begins_with("Broad sculpted thrust bell") or n.begins_with("Broad_sculpted_thrust_bell"):
				bell = true
		summary[test] = {"mesh_instances": names.size(),"old_bell_present":bell,"animation_clips":clips}
		root.free()
	print(JSON.stringify(summary))
	quit()
