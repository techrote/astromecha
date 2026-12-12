extends SceneTree

func staged() -> Node:
 var n=(load("res://covenant.glb") as PackedScene).instantiate()
 root.add_child(n)
 return n

func rows(p: AnimationPlayer) -> Dictionary:
 var by_name={}
 for name in p.get_animation_list():
  var animation=p.get_animation(name)
  var info={"active":[], "remove":[]}
  for t in range(animation.get_track_count()):
   var kind=animation.track_get_type(t)
   if kind not in [Animation.TYPE_ROTATION_3D,Animation.TYPE_POSITION_3D,Animation.TYPE_SCALE_3D]: continue
   var target=p.get_node(p.root_node).get_node_or_null(animation.track_get_path(t))
   if not target is Node3D or animation.track_get_key_count(t)==0: continue
   var rot=target.quaternion
   var stationary=true
   for j in range(animation.track_get_key_count(t)):
    var val=animation.track_get_key_value(t,j)
    if kind!=Animation.TYPE_ROTATION_3D:
     var neutral:Vector3=target.position if kind==Animation.TYPE_POSITION_3D else target.scale
     if val.distance_to(neutral)>0.000001:
      stationary=false
      break
     continue
    var q:Quaternion=val
    if (Vector4(q.x,q.y,q.z,q.w)-Vector4(rot.x,rot.y,rot.z,rot.w)).length()>0.000001 and (Vector4(q.x,q.y,q.z,q.w)+Vector4(rot.x,rot.y,rot.z,rot.w)).length()>0.000001:
     stationary=false
     break
   if stationary:
    info.remove.append(t)
   else:
    info.active.append(str(animation.track_get_path(t)))
  by_name[name]=info
 return by_name

func matrices(n: Node,prefix: String,out: Dictionary):
 var k=prefix+"/"+n.name
 if n is Node3D: out[k]=n.transform
 for child in n.get_children(): matrices(child,k,out)

func snap(n: Node) -> Dictionary:
 var m={}
 for child in n.get_children(): matrices(child,"",m)
 return m

func reset(n: Node,m: Dictionary,prefix: String):
 var k=prefix+"/"+n.name
 if n is Node3D and m.has(k): n.transform=m[k]
 for child in n.get_children(): reset(child,m,k)

func restore(n: Node,m: Dictionary):
 for child in n.get_children(): reset(child,m,"")

func pose(p: AnimationPlayer,name: StringName,f: float,keep:=false):
 p.stop(keep)
 p.play(name)
 p.seek(p.get_animation(name).length*f,true)
 
func run():
 var base=staged()
 var filtered=staged()
 var orig=base.find_child("AnimationPlayer",true,false) as AnimationPlayer
 var trial=filtered.find_child("AnimationPlayer",true,false) as AnimationPlayer
 var names=orig.get_animation_list()
 var idle_b=snap(base)
 var idle_f=snap(filtered)
 var ownership=rows(trial)
 var library=trial.get_animation_library("").duplicate()
 trial.remove_animation_library("")
 trial.add_animation_library("",library)
 var removed=0
 var dropped=[]
 for name in names:
  var a=trial.get_animation(name).duplicate()
  var skips=ownership[name].remove
  skips.reverse()
  for t in skips: a.remove_track(t); removed+=1
  if a.get_track_count()==0: dropped.append(name)
  library.remove_animation(name)
  library.add_animation(name,a)
 var solo=0
 var solo_err=[]
 var mid={}
 for name in names:
  for f in [0.0,0.25,0.5,0.75,1.0]:
   restore(base,idle_b)
   restore(filtered,idle_f)
   pose(orig,name,f)
   pose(trial,name,f)
   solo+=1
   var expected=snap(base)
   if expected!=snap(filtered): solo_err.append([name,f])
   if f==0.5: mid[name]=expected
 var tested=0
 var keep_on_switch=not OS.get_cmdline_user_args().has("--reset-stop")
 var filtered_errors=[]
 var baseline_fail=0
 var failures=[]
 for a in names:
  for b in names:
   if a==b:continue
   var expected=idle_b.duplicate()
   var overlap=false
   for k in expected:
    var a_diff=mid[a][k]!=idle_b[k]
    var b_diff=mid[b][k]!=idle_b[k]
    if a_diff and b_diff and mid[a][k]!=mid[b][k]: overlap=true
    if a_diff: expected[k]=mid[a][k]
    if b_diff: expected[k]=mid[b][k]
   if overlap: continue
   # Check only the varying nodes for sequential seeks; resampled rest tracks can have sub-ULP differences.
   var gates=[]
   for k in expected:
    if not expected[k].is_equal_approx(idle_b[k]): gates.append(k)
   restore(base,idle_b)
   restore(filtered,idle_f)
   pose(orig,a,.5);pose(orig,b,.5,true)
   pose(trial,a,.5);pose(trial,b,.5,keep_on_switch)
   tested+=1
   var o=snap(base);var t=snap(filtered)
   var bad=false;var misses=[]
   for k in gates:
    if not o[k].is_equal_approx(expected[k]): bad=true
    if not t[k].is_equal_approx(expected[k]): misses.append(k)
   if bad:
    baseline_fail+=1
    if failures.size()<3: failures.append([a,b])
   if not misses.is_empty(): filtered_errors.append([a,b,misses])
 restore(filtered,idle_f)
 var reset_exact=(snap(filtered)==idle_f)
 print(JSON.stringify({"keep_on_switch":keep_on_switch,"clips":names.size(),"removed_tracks":removed,"emptied_clips":dropped,"transform_count":idle_b.size(),"solo_pose_count":solo,"solo_mismatch":solo_err,"ordered_combos":tested,"unfiltered_reset_collisions":baseline_fail,"baseline_examples":failures,"filtered_error_count":filtered_errors.size(),"filtered_examples":filtered_errors.slice(0,3),"explicit_idle_reset_exact":reset_exact}))
 quit(0 if solo_err.is_empty() and filtered_errors.is_empty() and reset_exact else 1)

func _initialize():
 run.call_deferred()
