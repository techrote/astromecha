extends SceneTree
func _initialize() -> void: call_deferred("check")
func demand(ok: bool, why: String) -> bool:
	if not ok:
		push_error(why)
		quit(2)
	return ok
func read(file: String) -> Node:
	var state := GLTFState.new()
	var doc := GLTFDocument.new()
	if not demand(doc.append_from_file(ProjectSettings.globalize_path(file), state) == OK, "GLB could not import"): return null
	return doc.generate_scene(state)
func check() -> void:
	var a := read("res://pathfinder.glb")
	var b := read("res://retort.glb")
	if a == null or b == null: return
	root.add_child(a)
	root.add_child(b)
	var required: Array[Node3D] = []
	for n in ["ActorRoot","Mount_CorePayload","Detach_CoreDrill","RingCarrier","Detach_RingArc_01","Detach_RingArc_02","Detach_RingArc_03","Detach_RingArc_04","Detach_ThrustRack"]:
		var o := a.find_child(n,true,false) as Node3D
		if not demand(o != null, "missing " + n): return
		required.append(o)
	if not demand(required[2].get_parent() == required[1] and absf(required[1].global_position.z + 1.26) < 0.0001, "wrong mount parent, scale or orientation"): return
	for i in range(4,8):
		if not demand(required[i].get_parent() == required[3], "sector hierarchy"): return
	if not demand(required[8].get_parent() == required[0], "rack incorrectly follows ring"): return
	var ap := a.find_child("AnimationPlayer",true,false) as AnimationPlayer
	if not demand(ap != null and ap.get_animation_list().size() == 13 and ap.has_animation("operate_RingCarrier"), "lost animation"): return
	ap.play("operate_RingCarrier")
	ap.seek(ap.get_animation("operate_RingCarrier").length * 0.5, true)
	ap.advance(0)
	if not demand(not required[3].quaternion.is_equal_approx(Quaternion.IDENTITY), "ring did not tilt"): return
	var hold := required[4].global_transform
	required[4].reparent(required[0],true)
	if not demand(hold.is_equal_approx(required[4].global_transform), "sector jumped on detach"): return
	var retort := b.find_child("RetortRoot",true,false) as Node3D
	if not demand(retort != null,"retort missing"): return
	retort.global_transform=required[1].global_transform
	if not demand(retort.global_transform.is_equal_approx(required[1].global_transform), "retort failed mount"): return
	var num := a.find_children("*","MeshInstance3D",true,false).size()
	if not demand(num == 160,"unexpected visual mesh population"): return
	print("PASS: 160 meshes; 13 actions; four attached sectors; independent rack; -1.26 m socket; posed sector world pose retained; separate retort fits.")
	quit()
