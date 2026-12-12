extends SceneTree
var mesh_count := 0
var anim_names := PackedStringArray()
var colors := {}
var surface_count := 0
func walk(n: Node):
 if n is MeshInstance3D and n.mesh:
  mesh_count += 1
  for i in n.mesh.get_surface_count():
   var m = n.get_active_material(i)
   surface_count += 1
   if m is StandardMaterial3D:
    colors[m.resource_name] = m.albedo_color.to_html()
 if n is AnimationPlayer:
  anim_names.append_array(n.get_animation_list())
 for c in n.get_children():
  walk(c)
func _initialize():
 for id in ["original","fallback"]:
  mesh_count=0
  surface_count=0
  colors={}
  anim_names=[]
  var packed=load("res://"+id+".glb") as PackedScene
  if not packed:
   quit(2)
   return
  var inst=packed.instantiate()
  walk(inst)
  print(JSON.stringify({"asset":id,"meshes":mesh_count,"surfaces":surface_count,"animations":anim_names,"albedo":colors}))
  inst.free()
 quit(0)
