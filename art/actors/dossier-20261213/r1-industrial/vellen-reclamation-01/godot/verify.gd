extends SceneTree
func _initialize():
	call_deferred("run")
func read_gltf(path: String) -> Node:
	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	assert(doc.append_from_file(path,state)==OK)
	return doc.generate_scene(state)
func err(a:Transform3D,b:Transform3D) -> float:
	return maxf(a.origin.distance_to(b.origin),maxf(a.basis.x.distance_to(b.basis.x),maxf(a.basis.y.distance_to(b.basis.y),a.basis.z.distance_to(b.basis.z))))
func run():
	var source := ProjectSettings.globalize_path("res://../")
	var core := source+"Dossier-R1-Industrial-Skeleton.glb"
	assert(FileAccess.get_sha256(core)=="2502f2662ac83053ff4ac6fd30a11e5734e1b7f56a87cafbc5224a2094e19eb3")
	var body := read_gltf(core)
	var kit := read_gltf(source+"Vellen-Reclamation-Kit.glb")
	var preview := read_gltf(source+"Vellen-Reclamation-Assembled.glb")
	root.add_child(body)
	root.add_child(kit)
	root.add_child(preview)
	var wrappers: Array[Node] = kit.find_children("Kit__*","Node3D",true,false).filter(func(n):return n is Node3D and not n is MeshInstance3D)
	var count: int = wrappers.size()
	var triangles: int = 0
	var surfaces: int = 0
	var max_attach: float = 0.0
	var max_detach: float = 0.0
	var by_name := {}
	var failures: Array[String] = []
	for p in wrappers:
		var target_name: String = str(p.name).trim_prefix("Kit__")
		var mount := body.find_child(target_name,true,false)
		var pm := preview.find_child(str(p.name),true,false)
		if mount == null or pm == null or str(pm.get_parent().name)!=target_name:
			failures.append(target_name)
			continue
		var meshes := p.find_children("*","MeshInstance3D",true,false)
		if meshes.size() != 1:
			failures.append("mesh count at "+target_name)
		for mesh in meshes:
			surfaces += mesh.mesh.get_surface_count()
			triangles += mesh.mesh.get_faces().size()/3
		p.reparent(mount,false)
		p.transform=Transform3D.IDENTITY
		max_attach=maxf(max_attach,err(p.global_transform,mount.global_transform))
		by_name[target_name]=p
	var port: Node3D=by_name["Port_Tool_Socket"]
	var star: Node3D=by_name["Starboard_Tool_Socket"]
	var port_p:=port.global_position
	var star_t:=star.global_transform
	body.find_child("Port_Elbow_Pitch",true,false).rotate_x(.314159)
	var drive_delta:=port.global_position.distance_to(port_p)
	var other_drift:=err(star.global_transform,star_t)
	for p in wrappers:
		var prior: Transform3D=p.global_transform
		p.reparent(root,true)
		max_detach=maxf(max_detach,err(prior,p.global_transform))
	var loose := kit.find_children("*","MeshInstance3D",true,false).size()
	var preview_animations := 0
	for pl in preview.find_children("*","AnimationPlayer",true,false):
		preview_animations += pl.get_animation_list().size()
	print(JSON.stringify({"mounts":count,"shell_triangles":triangles,"shell_surfaces":surfaces,"core_hash_match":true,"mount_error":max_attach,"detach_error":max_detach,"port_motion":drive_delta,"opposite_drift":other_drift,"loose_meshes":loose,"preview_animations":preview_animations,"failures":failures}))
	quit(0 if count==18 and surfaces==18 and loose==0 and drive_delta>.1 and other_drift<.00001 and max_attach<.00001 and max_detach<.00001 and failures.is_empty() else 2)

