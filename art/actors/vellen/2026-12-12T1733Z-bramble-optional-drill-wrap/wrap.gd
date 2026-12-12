extends SceneTree
func angle(a:Quaternion,b:Quaternion)->float:
 var p=Vector4(a.x,a.y,a.z,a.w);var q=Vector4(b.x,b.y,b.z,b.w)
 return rad_to_deg(4.*asin(clampf(.5*min((p-q).length(),(p+q).length()),0.,1.)))
func example(mode:int):
 var actor=(load("res://bramble.glb") as PackedScene).instantiate()
 root.add_child(actor)
 var source=actor.find_child("AnimationPlayer",true,false) as AnimationPlayer
 var root_node=source.get_node(source.root_node)
 var tool=actor.find_child("Detach_L_tool",true,false) as Node3D
 var drill=actor.find_child("Drill_spin",true,false) as Node3D
 var a=source.get_animation("operate_Drill_spin")
 var k=-1
 for i in range(a.get_track_count()):
  if a.track_get_type(i)==Animation.TYPE_ROTATION_3D and root_node.get_node_or_null(a.track_get_path(i))==drill:k=i
 assert(k>=0)
 var end=a.track_get_key_time(k,a.track_get_key_count(k)-1)
 var first=a.track_get_key_time(k,0)
 if mode==0:
  var ls=[]
  for idx in [0,1,2,3,a.track_get_key_count(k)-4,a.track_get_key_count(k)-3,a.track_get_key_count(k)-2,a.track_get_key_count(k)-1]:ls.append([a.track_get_key_time(k,idx),angle(a.track_get_key_value(k,0),a.track_get_key_value(k,idx))])
  print("KEY ",ls)
 var loose=Node3D.new()
 root.add_child(loose)
 loose.rotation_degrees=Vector3(16,-12,21)
 var before=tool.global_transform
 tool.reparent(loose,true)
 var stable=tool.global_transform.is_equal_approx(before)
 var p=AnimationPlayer.new()
 tool.add_child(p);p.root_node=NodePath("..");p.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
 var c=Animation.new()
 if mode==2:
  var skip=a.track_get_key_time(k,1)
  assert(angle(a.track_get_key_value(k,0),a.track_get_key_value(k,1))<.001)
  c.add_track(Animation.TYPE_ROTATION_3D)
  c.track_set_path(0,tool.get_path_to(drill))
  c.length=end-skip
  for i in range(1,a.track_get_key_count(k)):
   c.rotation_track_insert_key(0,a.track_get_key_time(k,i)-skip,a.track_get_key_value(k,i))
 else:
  a.copy_track(k,c);c.track_set_path(0,tool.get_path_to(drill));c.length=a.length
 c.loop_mode=Animation.LOOP_NONE if mode==0 else Animation.LOOP_LINEAR
 var lib=AnimationLibrary.new();lib.add_animation("drill",c);p.add_animation_library("",lib)
 p.play("drill"); p.seek(c.length-.05,true)
 var max_jump=0.; var skipped=0; var angles=[]
 for i in range(30):
  var q=drill.quaternion
  p.advance(.004)
  var d=angle(q,drill.quaternion)
  max_jump=max(d,max_jump);skipped+=int(d<.02);angles.append(d)
 var o={"mode":mode,"godot_clip":a.length,"first_key":first,"last_key":end,"wrap_duration":c.length,"max_step_deg":max_jump,"zero_step_count":skipped,"steps":angles,"world_stable":stable}
 tool.free();actor.free();loose.free()
 return o
func run():
 var v=[example(0),example(1),example(2)]
 print(JSON.stringify(v))
 var ok:bool=v[2].max_step_deg<1.05 and v[2].zero_step_count==0 and v[2].world_stable
 quit(0 if ok else 5)
func _initialize():
 run.call_deferred()
