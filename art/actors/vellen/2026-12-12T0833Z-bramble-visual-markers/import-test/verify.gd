extends SceneTree
func _initialize(): call_deferred("run")
func require(ok:bool, why:String) -> bool:
 if not ok:
  push_error(why)
  quit(2)
 return ok
func run():
 var loader := load("res://loader.gd") as GDScript
 var g := GLTFDocument.new()
 var state := GLTFState.new()
 if not require(g.append_from_file(ProjectSettings.globalize_path("res://bramble-markers.glb"),state)==OK,"GLB import"):return
 var raw := g.generate_scene(state)
 if not require(raw.find_children("*","MeshInstance3D",true,false).size()==118,"changed mesh count"):return
 var pack := PackedScene.new()
 if not require(pack.pack(raw)==OK,"could not pack imported GLB"):return
 raw.free()
 var object := Node3D.new()
 object.set_script(loader)
 object.external_visual_scene=pack
 root.add_child(object)
 if not require(object.find_child("ReactorChassis",true,false)==null,"real loader chose placeholder"):return
 var tool := object.get_hardpoint("tool_mount") as Node3D
 var muzzle := object.get_hardpoint("tool_muzzle") as Node3D
 var camera := object.get_hardpoint("camera_target") as Node3D
 var anim := object.find_child("AnimationPlayer",true,false) as AnimationPlayer
 if not require(tool!=null and muzzle!=null and camera!=null and anim!=null,"markers or player absent"):return
 if not require(tool.get_parent().name=="Mount_L_payload" and muzzle.get_parent().name=="Detach_L_tool","wrong source custody"):return
 if not require(absf(tool.global_position.z+2.03)<0.0001 and absf(muzzle.global_position.z+2.75)<0.0001 and absf(camera.global_position.y-.5)<.0001,"anchor coordinate drift"):return
 var before:=muzzle.global_position
 if not require(anim.get_animation_list().size()==15 and anim.has_animation("operate_L_shoulder"),"existing clips changed"):return
 anim.play("operate_L_shoulder")
 anim.seek(anim.get_animation("operate_L_shoulder").length*.49,true)
 anim.advance(0)
 if not require(muzzle.global_position.distance_to(before)>.40,"muzzle no longer follows arm"):return
 print("PASS real loader, native GLB: 118 meshes, 15 actions, 3 authored markers admitted, arm moved muzzle %.4f m." % muzzle.global_position.distance_to(before))
 print("HOLD: no aim animation retarget, projectile, chase camera motion, or damage gameplay check.")
 quit()
