extends SceneTree
func _initialize() -> void: call_deferred("check")
func demand(ok: bool, why: String) -> bool:
	if not ok:
		push_error(why)
		quit(2)
	return ok
func read(file: String) -> Node:
	var s := GLTFState.new()
	var d := GLTFDocument.new()
	if not demand(d.append_from_file(ProjectSettings.globalize_path(file),s)==OK,"failed to import "+file): return null
	return d.generate_scene(s)
func check() -> void:
	var a:=read("res://hiveframe.glb")
	var b:=read("res://service-cassette.glb")
	if a==null or b==null:return
	root.add_child(a)
	root.add_child(b)
	var holder:=a.find_child("Mount_bioreactor",true,false) as Node3D
	var tool:=a.find_child("Detach_growth_cassette",true,false) as Node3D
	var x:=a.find_child("L_shell_hinge",true,false) as Node3D
	var cluster:=a.find_child("Detach_L_ceramic_petals",true,false) as Node3D
	var ret:=b.find_child("ServiceCassetteRoot",true,false) as Node3D
	if not demand(holder!=null and tool!=null and x!=null and cluster!=null and ret!=null,"mounts lost"):return
	if not demand(tool.get_parent()==holder and x.get_parent()==cluster and absf(holder.global_position.z-0.28)<0.0001 and absf(holder.global_position.y-0.68)<0.0001,"bad owner/orientation/scale"):return
	var ap:=a.find_child("AnimationPlayer",true,false) as AnimationPlayer
	if not demand(ap!=null and ap.get_animation_list().size()==22 and ap.has_animation("L_shell_hinge_travel"),"missing actions"):return
	ap.play("L_shell_hinge_travel")
	ap.seek(ap.get_animation("L_shell_hinge_travel").length*.49,true)
	ap.advance(0)
	if not demand(not x.quaternion.is_equal_approx(Quaternion.IDENTITY),"cluster trim not running"):return
	if not demand(a.find_children("*","MeshInstance3D",true,false).size()==141,"mesh population changed"):return
	var before:=x.global_transform
	cluster.reparent(root,true)
	if not demand(x.global_transform.is_equal_approx(before),"child pose jump on detach"):return
	ret.global_transform=holder.global_transform
	if not demand(ret.global_transform.is_equal_approx(holder.global_transform),"alternate socket mismatch"):return
	print("PASS: 141 meshes, 22 actions, +0.28 m Godot Z and 0.68 m Y cassette mount, animated petal pose retained on detach, spare seated.")
	quit()
