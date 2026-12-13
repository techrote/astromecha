extends "res://fixture.gd"

func _ready() -> void:
 super._ready()
 if "--verify" not in OS.get_cmdline_user_args():
  call_deferred("capture")

func capture():
 var folder=ProjectSettings.globalize_path("res://../captures")
 DirAccess.make_dir_recursive_absolute(folder)
 var camera:Camera3D=get_viewport().get_camera_3d()
 assert(camera)
 var mesh_nodes:Array[MeshInstance3D]=[]
 var light:OmniLight3D
 for v in get_children():
  if v is MeshInstance3D:
   mesh_nodes.append(v)
  elif v is OmniLight3D and light==null:
   light=v
 assert(light and mesh_nodes.size()==2)
 var ext=mesh_nodes[0].mesh.surface_get_material(0) as StandardMaterial3D
 var cut=mesh_nodes[1].mesh.surface_get_material(1) as StandardMaterial3D
 assert(ext and cut)
 var norm=ext.normal_texture
 var flip=norm.get_image()
 flip.decompress()
 flip.clear_mipmaps()
 for y in range(flip.get_height()):
  for x in range(flip.get_width()):
   var v=flip.get_pixel(x,y)
   flip.set_pixel(x,y,Color(v.r,1-v.g,v.b))
 flip.generate_mipmaps(true)
 var flipped=ImageTexture.create_from_image(flip)
 var orm=ext.roughness_texture
 for row in [["stock-left",-3.6,1,5.35],["stock-right",3.6,1,5.35],["flat-left",-3.6,0,5.35],["flip-y-left",-3.6,-1,5.35],["constant-gloss-left",-3.6,1,5.35],["stock-flight",-3.6,1,16.0]]:
  light.position.x=row[1]
  camera.size=row[3]
  for m in [ext,cut]:
   m.normal_enabled=row[2]!=0
   m.normal_texture=flipped if row[2]==-1 else norm
   m.roughness_texture=null if row[0]=="constant-gloss-left" else orm
   m.roughness=.23 if row[0]=="constant-gloss-left" else 1.0
  await RenderingServer.frame_post_draw
  await RenderingServer.frame_post_draw
  var image=get_viewport().get_texture().get_image()
  assert(image and image.save_png(folder+"/"+row[0]+".png")==OK)
 get_tree().quit()
