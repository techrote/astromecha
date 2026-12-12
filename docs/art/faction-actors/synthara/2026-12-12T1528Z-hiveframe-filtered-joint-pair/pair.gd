extends SceneTree
func dynamic(a: Animation)->int:
 for t in range(a.get_track_count()):
  for j in range(1,a.track_get_key_count(t)):
   if a.track_get_key_value(t,j)!=a.track_get_key_value(t,0):
    return t
 return -1
func run():
 var s=(load("res://fallback.glb") as PackedScene).instantiate()
 root.add_child(s)
 var p=s.find_child("AnimationPlayer",true,false) as AnimationPlayer
 var rig=p.get_node(p.root_node)
 var x=p.get_animation("Flower_rise_travel")
 var y=p.get_animation("Diaphragm_fold_00_travel")
 var z=p.get_animation("Bell_pitch_travel")
 var xt=dynamic(x); var yt=dynamic(y); var zt=dynamic(z)
 var a=rig.get_node(NodePath(x.track_get_path(xt).get_concatenated_names())) as Node3D
 var b=rig.get_node(NodePath(y.track_get_path(yt).get_concatenated_names())) as Node3D
 var c=rig.get_node(NodePath(z.track_get_path(zt).get_concatenated_names())) as Node3D
 var t=minf(x.length,y.length)*.5
 var rotations=PackedFloat64Array()
 var neutral=c.quaternion
 p.play("Flower_rise_travel")
 p.seek(t,true)
 var ax=a.quaternion
 p.play("Diaphragm_fold_00_travel")
 p.seek(t,true)
 var by=b.quaternion
 var loss=ax.angle_to(a.quaternion)
 var combo=Animation.new()
 combo.length=maxf(x.length,y.length)
 x.copy_track(xt,combo);y.copy_track(yt,combo)
 var lib=AnimationLibrary.new()
 lib.add_animation("flower_fold",combo)
 p.add_animation_library("scratch",lib)
 p.play("scratch/flower_fold")
 p.seek(t,true)
 var errors=[ax.angle_to(a.quaternion),by.angle_to(b.quaternion),neutral.angle_to(c.quaternion)]
 print(JSON.stringify({"seconds":t,"naive_flower_lost_rad":loss,"filtered_flower_fold_and_uninvolved_errors_rad":errors,"merged_channel_count":combo.get_track_count()}))
 quit(0)
func _initialize():
 run.call_deferred()
