extends "res://fixture.gd"
func _ready():
 super._ready()
 call_deferred("compare")

func compare():
 var mats: Array[StandardMaterial3D] = []
 for node in get_children():
  if node is MeshInstance3D:
   for i in range(node.mesh.get_surface_count()):
    var m: StandardMaterial3D = node.mesh.surface_get_material(i)
    if m not in mats:
     mats.append(m)
 assert(mats.size() == 2)
 for m in mats:
  assert(not m.uv1_triplanar and m.metallic_texture_channel == BaseMaterial3D.TEXTURE_CHANNEL_BLUE)
  m.uv1_triplanar=true
  m.uv1_world_triplanar=false
  m.uv1_scale=Vector3.ONE/1.5
  m.uv1_triplanar_sharpness=2.0
  assert(m.uv1_triplanar and not m.uv1_world_triplanar)
 print(JSON.stringify({"controls_pass":true,"projection_scale":mats[0].uv1_scale.x,"triplanar_sharpness":mats[0].uv1_triplanar_sharpness,"application":"stock StandardMaterial3D; local XYZ, no micro"}))
 if "--verify" in OS.get_cmdline_user_args():
  get_tree().quit()
  return
 var l: OmniLight3D
 for node in get_children():
  if node is OmniLight3D and node.position.x != 0:
   l=node
   break
 assert(l)
 var c:=get_viewport().get_camera_3d()
 var folder:=ProjectSettings.globalize_path("res://../captures")
 DirAccess.make_dir_recursive_absolute(folder)
 for v in [["keyleft",Vector3(-3.6,3.8,4.2),Vector3(0,3.3,7.6),5.35],["keyright",Vector3(3.6,3.8,4.2),Vector3(0,3.3,7.6),5.35],["grazing",Vector3(-3.6,3.8,4.2),Vector3(5.2,1.35,4.3),6.4],["flight",Vector3(-3.6,3.8,4.2),Vector3(0,3.3,7.6),15.0]]:
  l.position=v[1]
  c.position=v[2]
  c.look_at(Vector3(0,.14,0))
  c.size=v[3]
  for tri in [false,true]:
   for m in mats:
    m.uv1_triplanar=tri
    m.uv1_scale=Vector3.ONE/1.5 if tri else Vector3.ONE
   await RenderingServer.frame_post_draw
   await RenderingServer.frame_post_draw
   var image=get_viewport().get_texture().get_image()
   assert(image and image.save_png(folder+"/"+v[0]+("-triplanar" if tri else "-uv")+".png")==OK)
 get_tree().quit()
