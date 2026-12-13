extends SceneTree
func walk(o:Node, q:Dictionary)->void:
 if o is MeshInstance3D:
  q.meshes+=1
  for i in range(o.mesh.get_surface_count()):
   var a=o.mesh.surface_get_arrays(i)
   var idx=a[Mesh.ARRAY_INDEX]
   q.tris+=int((idx.size() if idx!=null and idx.size()>0 else a[Mesh.ARRAY_VERTEX].size())/3)
 if o is AnimationPlayer: q.clips+=o.get_animation_list().size()
 for c in o.get_children(): walk(c,q)
func _initialize()->void:
 call_deferred("verify")
func verify()->void:
 var doc=GLTFDocument.new()
 var state=GLTFState.new()
 assert(doc.append_from_file(OS.get_cmdline_user_args()[0],state)==OK)
 var actor=doc.generate_scene(state)
 root.add_child(actor)
 var q={"meshes":0,"tris":0,"clips":0,"fit_fixtures":[]}
 walk(actor,q)
 assert(q.clips>0 and q.meshes>=10)
 # These are removable test gauges, not authored faction shells nor collision tests.
 for kit in [
  ["NX-7 canopy and narrow pod face",["Prow_Cassette","Dorsal_Shell","Port_Armour_Rail","Starboard_Armour_Rail"],Vector3(0.55,0.16,0.85)],
  ["SX-S tile carrier and aft service rack",["Port_Armour_Rail","Starboard_Armour_Rail","Port_Utility_Socket","Starboard_Utility_Socket","Aft_Drive_Bridge"],Vector3(0.45,0.24,0.55)],
  ["KD-9 side armour and broad lift plates",["Port_Armour_Rail","Starboard_Armour_Rail","Port_Lift_Pod","Starboard_Lift_Pod","Dorsal_Shell"],Vector3(0.76,0.22,0.82)]
 ]:
  var parts=[]
  for key in kit[1]:
   var a=actor.find_child(key,true,false) as Node3D
   assert(a!=null,key)
   var m=MeshInstance3D.new()
   var g=BoxMesh.new()
   g.size=kit[2]
   m.mesh=g
   a.add_child(m)
   m.force_update_transform()
   assert(m.global_position.distance_to(a.global_position)<0.00001,key)
   parts.append(m)
  for m in parts:
   var a=m.get_parent()
   var t=m.global_transform
   m.reparent(actor,true)
   assert(m.global_position.distance_to(t.origin)<0.00001)
   assert(m.global_transform.basis.is_equal_approx(t.basis))
   assert(a!=m.get_parent())
   m.free()
  q.fit_fixtures.append({"kit":kit[0],"mounts":kit[1].size()})
 var yaw=actor.find_child("Starboard_Nacelle_Yaw",true,false) as Node3D
 var stbd=actor.find_child("Starboard_Lift_Pod",true,false) as Node3D
 var port=actor.find_child("Port_Lift_Pod",true,false) as Node3D
 var s0=stbd.global_position
 var p0=port.global_position
 yaw.rotate_y(.25)
 stbd.force_update_transform()
 port.force_update_transform()
 q.starboard_lift_displacement=stbd.global_position.distance_to(s0)
 q.port_drift=port.global_position.distance_to(p0)
 assert(q.starboard_lift_displacement>0.035 and q.port_drift<0.00001)
 print(JSON.stringify(q))
 quit()
