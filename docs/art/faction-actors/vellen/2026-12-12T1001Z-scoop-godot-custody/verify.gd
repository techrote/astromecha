extends SceneTree
func _initialize() -> void:
 call_deferred("check")
func read(path:String) -> Node3D:
 var doc:=GLTFDocument.new()
 var st:=GLTFState.new()
 assert(doc.append_from_file(ProjectSettings.globalize_path(path),st)==OK)
 return doc.generate_scene(st) as Node3D
func has_drill(module:Node3D,mount:Node3D) -> bool:
 return module!=null and module.get_parent()==mount and module.find_child("HP_tool_muzzle",true,false)!=null
func check() -> void:
 var a:=read("res://actor.glb")
 var alt:=read("res://scoop.glb")
 root.add_child(a)
 var mount:=a.find_child("Mount_L_payload",true,false) as Node3D
 var drill:=a.find_child("Detach_L_tool",true,false) as Node3D
 var muzzle:=a.find_child("HP_tool_muzzle",true,false) as Node3D
 var s:=alt.find_child("Scoop_spare_root",true,false) as Node3D
 var con:=alt.find_child("HP_scoop_contact",true,false) as Node3D
 var cp:=alt.find_child("HP_scoop_coupler",true,false) as Node3D
 assert(has_drill(drill,mount))
 var x:=drill.global_transform
 drill.reparent(root,true)
 assert(drill.global_transform.is_equal_approx(x) and not has_drill(drill,mount))
 assert(muzzle.get_parent()==drill)
 root.add_child(alt)
 s.reparent(mount,false)
 s.transform=Transform3D.IDENTITY
 var err:=mount.global_position.distance_to(cp.global_position)
 var z:=mount.to_local(con.global_position).z
 assert(not has_drill(s,mount) and err<0.00001 and z< -1.0 and z> -1.05)
 print("PASS mounted drill true; detached drill false; scoop false; detached muzzle retained; coupler error ",err," m; scoop local Z contact ",z," m.")
 quit()
