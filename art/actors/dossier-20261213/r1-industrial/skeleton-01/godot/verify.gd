extends SceneTree

func walk(n:Node, d:Dictionary)->void:
 if n is MeshInstance3D:
  d.meshes+=1
  d.surfaces+=n.mesh.get_surface_count()
  for i in range(n.mesh.get_surface_count()):
   var ar=n.mesh.surface_get_arrays(i)
   var ix=ar[Mesh.ARRAY_INDEX]
   d.tris+=int((ix.size() if ix!=null and ix.size()>0 else ar[Mesh.ARRAY_VERTEX].size())/3)
 if n is AnimationPlayer:
  d.clips+=n.get_animation_list().size()
 for c in n.get_children(): walk(c,d)
func _initialize(): call_deferred("check")
func node(actor:Node, n:String)->Node3D:
 var x=actor.find_child(n,true,false) as Node3D
 assert(x!=null,n)
 return x
func check()->void:
 var args=OS.get_cmdline_user_args()
 var doc=GLTFDocument.new()
 var state=GLTFState.new()
 assert(doc.append_from_file(args[0],state)==OK)
 var actor=doc.generate_scene(state)
 root.add_child(actor)
 var headers=JSON.parse_string(FileAccess.get_file_as_string(args[1]))
 var d={"meshes":0,"surfaces":0,"tris":0,"clips":0,"anchors_checked":0,"rest_error_max":0.0}
 walk(actor,d)
 # Blender (x,y,z) -> glTF (x,z,-y).
 for key in headers.keys():
  var n=node(actor,key)
  var w=headers[key].world_blender_xyz
  d.rest_error_max=maxf(d.rest_error_max,n.global_position.distance_to(Vector3(w[0],w[2],-w[1])))
  if headers[key].parent!=null: assert(String(n.get_parent().name)==headers[key].parent,key)
  d.anchors_checked+=1
 assert(d.rest_error_max<0.00001 and d.tris<3000 and d.clips>0)
 var e=node(actor,"Starboard_Elbow_Pitch")
 var s=node(actor,"Starboard_Tool_Socket")
 var p=node(actor,"Port_Tool_Socket")
 var ps=s.global_position
 var pp=p.global_position
 e.rotate_x(.31)
 s.force_update_transform()
 p.force_update_transform()
 d.starboard_motion=s.global_position.distance_to(ps)
 d.port_drift=p.global_position.distance_to(pp)
 assert(d.starboard_motion>.05 and d.port_drift<0.00001)
 var module=Node3D.new()
 s.add_child(module)
 module.force_update_transform()
 var tr=module.global_transform
 module.reparent(actor,true)
 module.force_update_transform()
 d.detach_drift=tr.origin.distance_to(module.global_position)
 assert(tr.is_equal_approx(module.global_transform))
 print(JSON.stringify(d))
 quit()
