extends SceneTree
func fetch(parent:Node, out:Dictionary, model:Node):
 for c in parent.get_children():
  if c is Node3D:
   out[str(model.get_path_to(c))]=c
  fetch(c,out,model)
func qerr(a:Quaternion,b:Quaternion)->float:
 var p=Vector4(a.x,a.y,a.z,a.w);var q=Vector4(b.x,b.y,b.z,b.w)
 return min((p-q).length(),(p+q).length())
func err(a:Transform3D,b:Transform3D)->float:
 return max(a.origin.distance_to(b.origin),a.basis.x.distance_to(b.basis.x),a.basis.y.distance_to(b.basis.y),a.basis.z.distance_to(b.basis.z))
func snap(p:AnimationPlayer,clip:StringName,f:float):
 p.stop()
 p.play(clip)
 p.seek(f*p.get_animation(clip).length,true)
func run():
 var a=(load("res://control.glb") as PackedScene).instantiate()
 var b=(load("res://quarter.glb") as PackedScene).instantiate()
 root.add_child(a);root.add_child(b)
 a.transform=Transform3D(Basis.from_euler(Vector3(.1,.2,-.3)),Vector3(1.3,1.5,-.5))
 b.transform=a.transform
 var H={}
 var J={}
 fetch(a,H,a);fetch(b,J,b)
 var p=a.find_child("AnimationPlayer",true,false) as AnimationPlayer
 var q=b.find_child("AnimationPlayer",true,false) as AnimationPlayer
 var ya=a.find_child("Bell_yaw",true,false) as Node3D
 var yb=b.find_child("Bell_yaw",true,false) as Node3D
 var f0=Quaternion.IDENTITY;var g0=Quaternion.IDENTITY
 var delta_max=0.;var unaffected_max=0.;var algebra_max=0.;var original_max=0.;var quarter_max=0.;var other_max=0.;var non_yaw_mesh_checks=0;var outside_mesh_checks=0;var descendant_checks=0
 var names=p.get_animation_list()
 var control=q.get_animation_list()==names and H.size()==J.size()
 var rest_max=0.
 for k in H:rest_max=max(rest_max,err(H[k].transform,J[k].transform))
 for n in names:
  if n=="Bell_yaw_travel":continue
  for f in [0.,.219,.495,.713,.999]:
   snap(p,n,f);snap(q,n,f)
   for k in H:
    other_max=max(other_max,err(H[k].global_transform,J[k].global_transform))
    non_yaw_mesh_checks+=1
 for f_i in range(41):
  var f=minf(float(f_i)/40.,.9999)
  snap(p,"Bell_yaw_travel",f);snap(q,"Bell_yaw_travel",f)
  if f_i==0:
   f0=ya.quaternion;g0=yb.quaternion
  algebra_max=max(algebra_max,qerr(yb.quaternion,f0.slerp(ya.quaternion,.25)))
  original_max=max(original_max,rad_to_deg(2.*acos(clampf(abs(f0.dot(ya.quaternion)),0.,1.))))
  quarter_max=max(quarter_max,rad_to_deg(2.*acos(clampf(abs(g0.dot(yb.quaternion)),0.,1.))))
  var inv_a=ya.global_transform.affine_inverse()
  var inv_b=yb.global_transform.affine_inverse()
  for k in H:
   if H[k]==ya:continue
   if ya.is_ancestor_of(H[k]):
    delta_max=max(delta_max,err(inv_a*H[k].global_transform,inv_b*J[k].global_transform))
    descendant_checks+=1
   else:
    unaffected_max=max(unaffected_max,err(H[k].global_transform,J[k].global_transform))
    outside_mesh_checks+=1
 var passed=control and rest_max<.00001 and delta_max<.00002 and unaffected_max<.00001 and algebra_max<.00015 and other_max<.00001 and quarter_max>2.
 print(JSON.stringify({"pass":passed,"nodes":H.size(),"clips":names.size(),"non_yaw_global_checks":non_yaw_mesh_checks,"non_yaw_max":other_max,"rest_max_local":rest_max,"boresight_fit_quat_norm":algebra_max,"original_degrees":original_max,"quarter_degrees":quarter_max,"descendant_checks":descendant_checks,"descendants_yaw_local_max":delta_max,"outside_global_checks":outside_mesh_checks,"outside_global_max":unaffected_max}))
 quit(0 if passed else 3)
func _initialize():
 run.call_deferred()
