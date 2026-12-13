extends SceneTree

const PREFIX = "Kit__"
const EPS = 0.0001

func descend(n: Node) -> Array[Node]:
 var a: Array[Node] = [n]
 for c in n.get_children():
  a.append_array(descend(c))
 return a

func load_actor(path: String) -> Node3D:
 var doc = GLTFDocument.new()
 var state = GLTFState.new()
 assert(doc.append_from_file(path,state)==OK,path)
 var n = doc.generate_scene(state) as Node3D
 assert(n != null,path)
 root.add_child(n)
 return n

func stats(actor: Node) -> Dictionary:
 var m = {"meshes":0, "triangles":0, "surfaces":0}
 for n in descend(actor):
  if n is MeshInstance3D:
   m.meshes += 1
   m.surfaces += n.mesh.get_surface_count()
   for i in range(n.mesh.get_surface_count()):
    var a = n.mesh.surface_get_arrays(i)
    var ix = a[Mesh.ARRAY_INDEX]
    m.triangles += int((ix.size() if ix!=null and ix.size()>0 else a[Mesh.ARRAY_VERTEX].size()) / 3)
 return m

func meshes(actor: Node) -> Array[int]:
 var q: Array[int]=[]
 for n in descend(actor):
  if n is MeshInstance3D:
   q.append(n.get_instance_id())
 return q

func compare_basis(a: Basis, b: Basis) -> float:
 return maxf(maxf(a.x.distance_to(b.x),a.y.distance_to(b.y)),a.z.distance_to(b.z))

func _initialize():
 call_deferred("run")

func run():
 var args=OS.get_cmdline_user_args()
 assert(args.size()==4,"Pass chassis GLB and three separate kit GLBs.")
 var chassis=load_actor(args[0])
 var baseline_meshes=meshes(chassis)
 var baseline_stats=stats(chassis)
 assert(baseline_stats.triangles==2680 and baseline_stats.meshes==19)
 var port=chassis.find_child("Port_Nacelle_Yaw",true,false) as Node3D
 var starboard=chassis.find_child("Starboard_Nacelle_Yaw",true,false) as Node3D
 assert(port!=null and starboard!=null)
 var output={"chassis":baseline_stats,"kits":[]}
 for path in args.slice(1):
  var kit=load_actor(path)
  var sid=kit.name
  var match_count=0
  var parts=[]
  var seen={}
  var worst_position=0.0
  var worst_rotation=0.0
  var totals=stats(kit)
  var kit_meshes=meshes(kit)
  assert(totals.triangles>0)
  for node in descend(kit):
   if String(node.name).begins_with(PREFIX):
    assert(node is Node3D)
    var wrapper=node as Node3D
    var key=String(wrapper.name).trim_prefix(PREFIX)
    assert(not seen.has(key),key)
    seen[key]=true
    var anchor=chassis.find_child(key,true,false) as Node3D
    assert(anchor!=null,key)
    parts.append([wrapper,anchor,wrapper.global_transform])
    match_count+=1
   elif node is MeshInstance3D:
    var p=node.get_parent()
    while p!=null and p!=kit and not String(p.name).begins_with(PREFIX):
     p=p.get_parent()
    assert(p!=null and p!=kit,"Loose kit mesh: "+String(node.name))
  assert(match_count>=4,path)
  for part in parts:
   var w=part[0] as Node3D
   var a=part[1] as Node3D
   var before=part[2] as Transform3D
   worst_position=maxf(worst_position,before.origin.distance_to(a.global_position))
   worst_rotation=maxf(worst_rotation,compare_basis(before.basis,a.global_transform.basis))
   assert(before.origin.distance_to(a.global_position)<EPS,String(w.name))
   assert(compare_basis(before.basis,a.global_transform.basis)<EPS,String(w.name))
   w.reparent(a,true)
   assert(w.position.length()<EPS)
   assert(compare_basis(w.basis,Basis.IDENTITY)<EPS)
  var mounted=meshes(chassis)
  for id in kit_meshes: assert(mounted.has(id))
  for id in baseline_meshes: assert(mounted.has(id))
  assert(stats(chassis).triangles==baseline_stats.triangles+totals.triangles)
  var port_parts=[]
  var stbd_parts=[]
  for part in parts:
   var wr=part[0] as Node3D
   if starboard.is_ancestor_of(wr): stbd_parts.append([wr,wr.global_transform])
   if port.is_ancestor_of(wr): port_parts.append([wr,wr.global_transform])
  assert(port_parts.size()>0 and stbd_parts.size()>0,path+" needs paired nacelle shells")
  var old=starboard.transform
  starboard.rotate_y(.21)
  var stbd_moved=0
  for pair in stbd_parts:
   pair[0].force_update_transform()
   if compare_basis(pair[0].global_transform.basis,pair[1].basis)>0.05: stbd_moved+=1
  for pair in port_parts:
   pair[0].force_update_transform()
   assert(pair[0].global_transform.is_equal_approx(pair[1]))
  assert(stbd_moved==stbd_parts.size())
  starboard.transform=old
  for p in parts:
   var w=p[0] as Node3D
   w.force_update_transform()
   var before=w.global_transform
   w.reparent(kit,true)
   w.force_update_transform()
   assert(w.global_transform.is_equal_approx(before),String(w.name))
  assert(meshes(chassis)==baseline_meshes)
  output.kits.append({"file":path.get_file(),"mounts":match_count,"asset":totals,"mount_position_error_max":worst_position,"mount_basis_error_max":worst_rotation,"starboard_groups_moved":stbd_moved,"port_groups_unchanged":port_parts.size(),"chassis_restored":true})
  kit.free()
 print(JSON.stringify(output))
 quit()
