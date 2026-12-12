extends SceneTree
func _initialize() -> void:
 call_deferred("run")
func tree_inventory(n: Node, p: String, acc: Dictionary) -> void:
 var key := p + "/" + String(n.name) if p!="" else ""
 if n is MeshInstance3D:
  var m: MeshInstance3D = n
  var colors := {}
  for j in range(m.mesh.get_surface_count()):
   var mat := m.mesh.surface_get_material(j)
   if mat is StandardMaterial3D:
    var c: Color = mat.albedo_color
    colors[mat.resource_name] = [c.r,c.g,c.b,c.a]
  acc.mesh[key] = {"world":str(m.global_transform),"aabb":str(m.get_aabb()),"colors":colors, "surfaces":m.mesh.get_surface_count()}
 if n is AnimationPlayer:
  for k in n.get_animation_list():
   var a: Animation=n.get_animation(k)
   var a_sha := HashingContext.new()
   a_sha.start(HashingContext.HASH_SHA256)
   a_sha.update(var_to_bytes([a.length,a.loop_mode]))
   for i in range(a.get_track_count()):
    a_sha.update(var_to_bytes([str(a.track_get_path(i)),a.track_get_type(i),a.track_get_interpolation_type(i)]))
    for j in range(a.track_get_key_count(i)):
     a_sha.update(var_to_bytes([a.track_get_key_time(i,j),a.track_get_key_value(i,j)]))
   acc.anim[k]=a_sha.finish().hex_encode()
 for child in n.get_children():
  tree_inventory(child, "." if key=="" else key, acc)
func run() -> void:
 var results:= []
 for k in ["control","palette"]:
  var resource := load("res://"+k+".glb") as PackedScene
  assert(resource!=null)
  var n:=resource.instantiate()
  root.add_child(n)
  var a:={"mesh":{},"anim":{}}
  tree_inventory(n,"",a)
  assert(a.mesh.size()>100 and a.anim.size()==15)
  results.append(a)
  root.remove_child(n)
  n.free()
 var before: Dictionary=results[0]
 var after: Dictionary=results[1]
 assert(before.anim==after.anim)
 var same:=0
 var affected:=0
 var changes:={}
 for k in before.mesh:
  assert(k in after.mesh)
  var a:Dictionary=before.mesh[k]
  var b:Dictionary=after.mesh[k]
  assert(a.world==b.world and a.aabb==b.aabb and a.surfaces==b.surfaces)
  same+=1
  assert(a.colors.keys()==b.colors.keys())
  if a.colors!=b.colors:affected+=1
  for m in a.colors:
   if a.colors[m]!=b.colors[m]:
    var r=[a.colors[m],b.colors[m]]
    if m in changes: assert(changes[m]==r)
    changes[m]=r
 assert(changes.size()==6 and before.mesh.size()==after.mesh.size())
 print(JSON.stringify({"unchanged_mesh_transforms_bounds_surfaces":same,"nodes_with_color_delta":affected,"exact_animation_track_digests":before.anim,"material_before_after_rgba":changes}))
 quit()

