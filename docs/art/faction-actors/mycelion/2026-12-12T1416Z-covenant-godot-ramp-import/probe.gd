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
 var packed=load("res://bramble.glb") as PackedScene
 if not packed:
  quit(2)
  return
 var instance=packed.instantiate()
 walk(instance)
 print(JSON.stringify({"meshes":mesh_count,"surfaces":surface_count,"animation_names":anim_names,"albedo_by_material":colors}))
 instance.free()
 quit(0 if mesh_count>0 and not anim_names.is_empty() else 3)
