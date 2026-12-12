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
 player.callback_mode_process=AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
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
 for phase in [0.0,0.31,0.63,0.95]:
  for rate in [0.0,0.5,1.0]:
   for split in [false,true]:
    var actor=(load("res://bramble.glb") as PackedScene).instantiate()
    space.add_child(actor)
    actor.rotation_degrees=Vector3(15,32,-21)
    var source=actor.find_child("AnimationPlayer",true,false) as AnimationPlayer
    var tool=actor.find_child("Detach_L_tool",true,false) as Node3D
    var drill=actor.find_child("Drill_spin",true,false) as Node3D
    var c=clip(source,"operate_Drill_spin","Drill_spin")
    var a:Animation=c[0]
    var start:float=phase*a.length
    var elapsed:=0.0
    drill.quaternion=a.rotation_track_interpolate(c[1],start)
    var before:Transform3D=drill.global_transform
    source.active=false
    tool.reparent(loose_parent,true)
    var keeper=new_owner(tool,c,tool.get_path_to(drill))
    keeper.play("owned",-1.0,rate)
    keeper.seek(start,true)
    var world_ok:bool=before.is_equal_approx(drill.global_transform)
    var errs=[]
    for dt in [0.019,0.061,0.023,0.071,0.149,0.089]:
     if split:
      keeper.advance(dt*.375)
      keeper.advance(dt*.625)
     else:
      keeper.advance(dt)
     elapsed+=dt*rate
     var t=minf(start+elapsed,a.length)
     if a.loop_mode==Animation.LOOP_LINEAR:
      t=fposmod(start+elapsed,a.length)
     elif a.loop_mode==Animation.LOOP_PINGPONG:
      t=pingpong(start+elapsed,a.length)
     errs.append(error(a.rotation_track_interpolate(c[1],t),drill.quaternion))
    var ok:bool=world_ok and errs.max()<.00001 and actor.find_child("Detach_L_tool",true,false)==null
    acc=acc and ok
    rows.append({"phase":phase,"rate":rate,"split":split,"loop":a.loop_mode,"length":a.length,"phase_change_expected":elapsed,"preserved_world":world_ok,"errors":errs,"pass":ok})
    tool.free()
    actor.free()
 print(JSON.stringify({"pass":acc,"rounds":rows}))
 quit(0 if acc else 1)

func _initialize():
 run.call_deferred()
