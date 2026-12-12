extends SceneTree

func ids(n: Node3D, out: Dictionary):
 out[n.get_instance_id()]=n.global_transform
 for c in n.get_children():
  if c is Node3D:ids(c,out)

func same(a: Dictionary,b: Dictionary) -> bool:
 if a.size()!=b.size():return false
 for k in a:
  if not b.has(k) or not a[k].is_equal_approx(b[k]):return false
 return true

func stage(parent: Node3D)->Node3D:
 var n=(load("res://bramble.glb") as PackedScene).instantiate()
 parent.add_child(n)
 return n

func set_clip(n: Node3D,p: AnimationPlayer,name: String,f: float):
 var a=p.get_animation(name)
 var count=0
 for i in range(a.get_track_count()):
  if a.track_get_type(i)!=Animation.TYPE_ROTATION_3D:continue
  var path=a.track_get_path(i)
  if str(path).get_file()!=name.trim_prefix("operate_"):continue
  var target=p.get_node(p.root_node).get_node_or_null(path)
  if target is Node3D:
   target.quaternion=a.rotation_track_interpolate(i,a.length*f)
   count+=1
 return count

func run():
 var world=Node3D.new()
 root.add_child(world)
 var debris=Node3D.new()
 world.add_child(debris)
 debris.position=Vector3(2.3,-1.1,4.6)
 debris.rotation_degrees=Vector3(26,-55,13)
 var pack=[]
 for keep in [true,false]:
  for f in [0.0,0.25,0.5,0.75,1.0]:
   var actor=stage(world)
   actor.position=Vector3(3.5,2.4,-1.9)
   actor.rotation_degrees=Vector3(15,32,-21)
   var player=actor.find_child("AnimationPlayer",true,false) as AnimationPlayer
   var tool=actor.find_child("Detach_L_tool",true,false) as Node3D
   var mount=tool.get_parent() as Node3D
   var hatch=actor.find_child("Hinge roof hatch",true,false) as Node3D
   var ownership_ready=0
   for name in ["operate_L_shoulder","operate_L_elbow","operate_L_wrist","operate_Drill_spin","operate_Hinge roof hatch"]:
    ownership_ready+=set_clip(actor,player,name,f)
   var aa={}
   ids(tool,aa)
   var before_w=mount.global_transform
   var before_h=hatch.transform
   tool.reparent(debris,keep)
   var bb={}
   ids(tool,bb)
   var survivor=actor.find_child("Detach_L_tool",true,false)
   var new_phase=.9 if f<.6 else .1
   var active_count=set_clip(actor,player,"operate_L_wrist",new_phase)
   var cc={}
   ids(tool,cc)
   var clean_arm=!mount.global_transform.is_equal_approx(before_w)
   var invariant_h=hatch.transform.is_equal_approx(before_h)
   pack.append({"keep_world":keep,"phase":f,"commanded_joints":ownership_ready,"world_retained_on_detach":same(aa,bb),"no_duplicate_under_actor":survivor==null,"reparented_nodes":bb.size(),"remaining_wrist_responded":active_count==1 and clean_arm,"debris_unmoved_by_wrist":same(bb,cc),"hatch_local_preserved":invariant_h})
   tool.free()
   actor.free()
 var good=true
 for r in pack:
  var key=r.world_retained_on_detach==r.keep_world and r.no_duplicate_under_actor and r.commanded_joints==5 and r.remaining_wrist_responded and r.debris_unmoved_by_wrist and r.hatch_local_preserved
  if not key: good=false
 print(JSON.stringify({"passes":good,"rounds":pack}))
 quit(0 if good else 1)

func _initialize():
 run.call_deferred()
