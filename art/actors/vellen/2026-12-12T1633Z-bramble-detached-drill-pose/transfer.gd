extends SceneTree

func clip(p: AnimationPlayer,label: StringName,target: StringName) -> Array:
 var a=p.get_animation(label)
 for i in range(a.get_track_count()):
  if a.track_get_type(i)==Animation.TYPE_ROTATION_3D and str(a.track_get_path(i)).get_file()==target:
   return [a,i,a.track_get_path(i)]
 return []

func new_owner(root_obj: Node3D, c: Array, updated_path: NodePath) -> AnimationPlayer:
 var player=AnimationPlayer.new()
 root_obj.add_child(player)
 player.root_node=NodePath("..")
 var a=Animation.new()
 var donor:Animation=c[0]
 a.length=donor.length
 a.loop_mode=donor.loop_mode
 donor.copy_track(c[1],a)
 a.track_set_path(0,updated_path)
 var library=AnimationLibrary.new()
 library.add_animation("owned",a)
 player.add_animation_library("",library)
 return player

func seek(p: AnimationPlayer,time:float):
 p.play("owned")
 p.seek(time,true)

func error(expected: Quaternion,current: Quaternion) -> float:
 var q=expected.normalized()
 var e=current.normalized()
 return min(Vector4(q.x-e.x,q.y-e.y,q.z-e.z,q.w-e.w).length(),Vector4(q.x+e.x,q.y+e.y,q.z+e.z,q.w+e.w).length())

func run():
 var space=Node3D.new()
 root.add_child(space)
 var loose_parent=Node3D.new()
 space.add_child(loose_parent)
 loose_parent.position=Vector3(2.3,-1.1,4.6)
 loose_parent.rotation_degrees=Vector3(26,-55,13)
 var rows=[]
 var acc=true
 for f in [0.0,0.2,0.4,0.6,0.8]:
  var actor=(load("res://bramble.glb") as PackedScene).instantiate()
  space.add_child(actor)
  actor.position=Vector3(3.5,2.4,-1.9)
  actor.rotation_degrees=Vector3(15,32,-21)
  var source=actor.find_child("AnimationPlayer",true,false) as AnimationPlayer
  var tool=actor.find_child("Detach_L_tool",true,false) as Node3D
  var drill=actor.find_child("Drill_spin",true,false) as Node3D
  var wrist=actor.find_child("L_wrist",true,false) as Node3D
  var c=clip(source,"operate_Drill_spin","Drill_spin")
  var w=clip(source,"operate_L_wrist","L_wrist")
  var ar=source.get_node(source.root_node)
  var pre=ar.get_node_or_null(c[2])==drill
  var a:Animation=c[0];var t:float=f*a.length;var t1:float=(f+.15)*a.length
  var q:Quaternion=a.rotation_track_interpolate(c[1],t)
  drill.quaternion=q
  var snap=drill.global_transform
  var transfer_base=tool.global_transform
  var before=drill.quaternion
  source.active=false
  tool.reparent(loose_parent,true)
  var post_missing=ar.get_node_or_null(c[2])==null
  var moved=actor.find_child("Detach_L_tool",true,false)
  var body_anim=new_owner(ar,w,w[2])
  var keeper=new_owner(tool,c,tool.get_path_to(drill))
  seek(keeper,t)
  var handoff=snap.is_equal_approx(drill.global_transform)
  var w0=wrist.quaternion
  seek(body_anim,w[0].length*.5)
  var wrist_moves=error(w0,wrist.quaternion)>.00001
  var e_wrist=error(q,drill.quaternion)
  seek(keeper,t1)
  var expected=a.rotation_track_interpolate(c[1],t1)
  var e_after=error(expected,drill.quaternion)
  var control=error(expected,before)
  var transform_stays=tool.global_transform.is_equal_approx(transfer_base)
  var okay=pre and post_missing and handoff and e_wrist<.00001 and wrist_moves and moved==null and e_after<.00001 and control>.001 and transform_stays
  acc=acc and okay
  rows.append({"phase":f,"original_path_lost":post_missing,"world_pose_preserved_at_transfer":handoff,"wrist_moves":wrist_moves,"drill_error_after_wrist":e_wrist,"drill_error_after_retarget":e_after,"freeze_control_error":control,"tool_base_transform_unchanged":transform_stays,"single_subtree":moved==null})
  tool.free()
  actor.free()
 print(JSON.stringify({"pass":acc,"rounds":rows}))
 quit(0 if acc else 1)

func _initialize():
 run.call_deferred()
