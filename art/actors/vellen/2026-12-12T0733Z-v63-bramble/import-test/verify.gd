extends SceneTree
func _initialize() -> void:
	call_deferred("check")
func fail(msg: String) -> Node:
	push_error(msg)
	quit(2)
	return null
func demand(condition: bool, msg: String) -> bool:
	if not condition:
		fail(msg)
		return false
	return true
func import_asset(file: String) -> Node:
	var state := GLTFState.new()
	var doc := GLTFDocument.new()
	if doc.append_from_file(ProjectSettings.globalize_path(file), state) != OK:
		return fail("GLTF parse/import failed: " + file)
	var scene := doc.generate_scene(state)
	if scene == null:
		return fail("No scene: " + file)
	return scene
func check() -> void:
	var a := import_asset("res://bramble.glb")
	var b := import_asset("res://scoop.glb")
	if a == null or b == null: return
	root.add_child(a)
	root.add_child(b)
	var body := a.find_child("ActorRoot", true, false) as Node3D
	if not demand(body != null, "actor root lost"): return
	var tool := a.find_child("Detach_L_tool", true, false) as Node3D
	var mount := a.find_child("Mount_L_payload", true, false) as Node3D
	var scoop := b.find_child("Scoop_spare_root", true, false) as Node3D
	if not demand(tool != null and mount != null and scoop != null, "socket or scoop lost"): return
	if not demand(tool.get_parent() == mount, "wrong owner"): return
	if not demand(absf(mount.global_position.z + 2.03) < 0.0001, "forward orientation or scale wrong"): return
	var ap := a.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if not demand(ap != null and ap.get_animation_list().size() == 15, "animation count mismatch"): return
	var shoulder := a.find_child("L_shoulder", true, false) as Node3D
	if not demand(shoulder != null and ap.has_animation("operate_L_shoulder"), "shoulder lost"): return
	ap.play("operate_L_shoulder")
	ap.seek(ap.get_animation("operate_L_shoulder").length * 0.48, true)
	ap.advance(0)
	if not demand(not shoulder.quaternion.is_equal_approx(Quaternion.IDENTITY), "Articulation absent after seek"): return
	var prior := tool.global_transform
	tool.reparent(body, true)
	if not demand(tool.global_transform.is_equal_approx(prior), "Detached world pose drifted"): return
	scoop.global_transform = mount.global_transform
	if not demand(scoop.global_transform.is_equal_approx(mount.global_transform), "Swap pose drifted"): return
	var mesh_count := a.find_children("*", "MeshInstance3D", true, false).size()
	if not demand(mesh_count == 118, "mesh count mismatch"): return
	print("PASS: 118 meshes, 15 actions, −Z mount at ", mount.global_position.z,
		"; tool world pose retained and spare matched socket.")
	quit()
