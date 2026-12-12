extends SceneTree
func gather(n: Node,p: String,d: Dictionary):
 var k=p+"/"+n.name
 if n is Node3D:
  d[k]=n
 for c in n.get_children():gather(c,k,d)
func run():
 var base=(load("res://original.glb") as PackedScene).instantiate()
 var cand=(load("res://fallback.glb") as PackedScene).instantiate()
 root.add_child(base);root.add_child(cand)
 var a=base.find_child("AnimationPlayer",true,false) as AnimationPlayer
 var b=cand.find_child("AnimationPlayer",true,false) as AnimationPlayer
 var x={};var y={}
 for c in base.get_children():gather(c,"",x)
 for c in cand.get_children():gather(c,"",y)
 assert(x.keys()==y.keys())
 var removed=0
 var b_root=b.get_node(b.root_node)
 for name in b.get_animation_list():
  var clip=b.get_animation(name)
  for j in range(clip.get_track_count()-1,-1,-1):
   if clip.track_get_type(j)!=Animation.TYPE_ROTATION_3D or clip.track_get_key_count(j)==0:continue
   var node=b_root.get_node(NodePath(clip.track_get_path(j).get_concatenated_names())) as Node3D
   var rest=node.quaternion
   var drop=true
   for k in range(clip.track_get_key_count(j)):
    var q: Quaternion=clip.track_get_key_value(j,k)
    if maxf(absf(q.x-rest.x),maxf(absf(q.y-rest.y),maxf(absf(q.z-rest.z),absf(q.w-rest.w))))>0.000001 and maxf(absf(q.x+rest.x),maxf(absf(q.y+rest.y),maxf(absf(q.z+rest.z),absf(q.w+rest.w))))>0.000001:
     drop=false
     break
   if drop:
    clip.remove_track(j)
    removed+=1
 var neutral={}
 for k in x:neutral[k]=x[k].transform
 var max_error=0.0
 var pairs=0
 var exact_violations=0
 for name in a.get_animation_list():
  for f in [0.0,.25,.50,.75,1.0]:
   a.stop();b.stop()
   for k in x:
    x[k].transform=neutral[k];y[k].transform=neutral[k]
   a.play(name);b.play(name)
   a.seek(a.get_animation(name).length*f,true);b.seek(b.get_animation(name).length*f,true)
   for k in x:
    var xx: Transform3D=x[k].transform
    var yy: Transform3D=y[k].transform
    if xx!=yy:exact_violations+=1
    for i in range(3):max_error=maxf(max_error,(xx.basis[i]-yy.basis[i]).length())
    max_error=maxf(max_error,(xx.origin-yy.origin).length())
   pairs+=1
 # Model actual sequential ownership from a clean neutral, same player, no synthetic clip.
 var p="operate_Drill_spin";var q="operate_Hinge roof hatch"
 var root_b=b.get_node(b.root_node)
 var own=b.get_animation(p);var wat=root_b.get_node(NodePath(own.track_get_path(0).get_concatenated_names())) as Node3D
 b.stop()
 for k in y:y[k].transform=neutral[k]
 b.play(p);b.seek(own.length*.5,true)
 var expected=wat.transform
 b.play(q);b.seek(b.get_animation(q).length*.5,true)
 var preserved=(wat.transform==expected)
 print(JSON.stringify({"pairs":pairs,"removed_immutable_godot_tracks":removed,"transform_nodes":x.size(),"max_transform_error":max_error,"exact_comparison_differences":exact_violations,"sparse_drill_survives_hatch_seek":preserved,"sparse_total_tracks":b.get_animation_list().size()}))
 quit(0 if max_error<0.00001 and preserved else 1)
func _initialize():
 run.call_deferred()
