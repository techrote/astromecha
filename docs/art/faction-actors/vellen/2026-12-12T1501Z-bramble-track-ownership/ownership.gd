extends SceneTree
func run():
 var scene=(load("res://fallback.glb") as PackedScene).instantiate()
 root.add_child(scene)
 var p=scene.find_child("AnimationPlayer",true,false) as AnimationPlayer
 var clips=Array(p.get_animation_list())
 var ownership={}
 var dynamic={}
 var shared=[]
 var shared_target=[]
 var dynamic_shared=[]
 var missing=[]
 var rig=p.get_node(p.root_node)
 for c in clips:
  var a=p.get_animation(c)
  var keys={}
  var moving: Array[String]=[]
  for t in a.get_track_count():
   if not a.track_is_enabled(t):continue
   var path=a.track_get_path(t)
   var node_path=NodePath(path.get_concatenated_names())
   var key=str(path)+"|"+str(a.track_get_type(t))
   keys[key]=true
   for j in range(1,a.track_get_key_count(t)):
    if a.track_get_key_value(t,j)!=a.track_get_key_value(t,0):
     moving.append(key)
     break
   if not rig.has_node(node_path):missing.append([c,key])
  ownership[c]=keys.keys()
  dynamic[c]=moving
 for i in clips.size():
  for j in range(i+1,clips.size()):
   var common=ownership[clips[i]].filter(func(k):return k in ownership[clips[j]])
   if not common.is_empty():shared.append([clips[i],clips[j],common.size()])
   var joint=dynamic[clips[i]].filter(func(k):return k in dynamic[clips[j]])
   if not joint.is_empty():dynamic_shared.append([clips[i],clips[j],joint])
   var flat=ownership[clips[j]].map(func(k):return k.get_slice("|",0))
   var targets=ownership[clips[i]].map(func(k):return k.get_slice("|",0)).filter(func(k):return k in flat)
   if not targets.is_empty():shared_target.append([clips[i],clips[j],targets])
 print(JSON.stringify({"clips":clips.size(),"tested_pairs":clips.size()*(clips.size()-1)/2,"missing_tracks":missing,"shared_property_type_pair_count":shared.size(),"shared_target_pair_count":shared_target.size(),"unique_common_property_counts":Array(shared.map(func(x):return x[2])).reduce(func(acc,x):
  if x not in acc: acc.append(x)
  return acc, []),"dynamic_sharing":dynamic_shared,"per_clip_count":ownership.values().map(func(x):return x.size()),"dynamic_tracks":dynamic}))
 quit()
func _initialize():
 run.call_deferred()
