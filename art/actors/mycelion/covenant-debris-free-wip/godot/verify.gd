extends SceneTree
func walk(o:Node, m:Dictionary)->void:
 if o is MeshInstance3D:
  m.meshes+=1
  m.surfaces+=o.mesh.get_surface_count()
  var mat = o.mesh.surface_get_material(0) as StandardMaterial3D
  assert(mat != null and mat.albedo_texture != null and mat.emission_enabled and mat.emission_texture != null and mat.metallic_texture != null and mat.roughness_texture != null)
  for j in range(o.mesh.get_surface_count()):
   var a=o.mesh.surface_get_arrays(j)
   var inds=a[Mesh.ARRAY_INDEX]
   m.tris+=(inds.size() if inds!=null and inds.size()>0 else a[Mesh.ARRAY_VERTEX].size())/3
 if o is AnimationPlayer:
  m.clips+=o.get_animation_list().size()
 for c in o.get_children(): walk(c,m)
func _initialize() -> void:
 call_deferred("check_asset")
func check_asset() -> void:
 var doc=GLTFDocument.new()
 var s=GLTFState.new()
 var path=OS.get_cmdline_user_args()[0]
 assert(doc.append_from_file(path,s)==OK)
 var actor=doc.generate_scene(s)
 root.add_child(actor)
 var q={"meshes":0,"tris":0,"clips":0,"surfaces":0}
 walk(actor,q)
 var e=actor.find_child("Starboard_elbow", true, false) as Node3D
 var tool=actor.find_child("Starboard_tool_mount",true,false) as Node3D
 var other=actor.find_child("Port_tool_mount",true,false) as Node3D
 assert(e and tool and other and q.clips>0)
 var p=tool.global_position
 var v=other.global_position
 e.rotate_x(0.15); tool.force_update_transform(); other.force_update_transform()
 q.tool_moved=tool.global_position.distance_to(p)
 q.other_drift=other.global_position.distance_to(v)
 assert(q.tool_moved>0.04 and q.other_drift<0.00001)
 var t=tool.global_transform
 tool.reparent(actor,true)
 q.detach_position_error=tool.global_position.distance_to(t.origin)
 assert(q.detach_position_error<0.00001)
 print(JSON.stringify(q)); quit()
