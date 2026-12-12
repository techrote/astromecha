import bpy as b,bmesh,math,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene;s.frame_set(1);o=b.data.objects
k=o['Service_Keeper_RingArc01'];arc=o['Detach_RingArc_01'];strut=o['Independent carrier strut']
M={v.name:v.matrix_world.copy() for v in s.objects}; moving=[q for q in arc.children_recursive if q.type=='MESH' and not q.hide_render];fixed=[q for q in s.objects if q.type=='MESH' and not q.hide_render and q not in moving]
D=Vector((math.sqrt(.5),0,math.sqrt(.5)))
def geo(q):
 e=q.evaluated_get(b.context.evaluated_depsgraph_get());v=e.to_mesh();v.calc_loop_triangles();p=[e.matrix_world@z.co for z in v.vertices];t=[tuple(f.vertices) for f in v.loop_triangles];e.to_mesh_clear()
 return p,t
def tree(g,delta=Vector()):
 p,t=g;return BVHTree.FromPolygons([q+delta for q in p],t,all_triangles=True)
def trial():
 A=[(n.name,geo(n)) for n in moving]
 F=[(n.name,tree(geo(n))) for n in fixed]
 return [[i*.25,sorted({(j,k) for j,P in A for U in [tree(P,D*i*.00025)] for k,T in F if U.overlap(T)})] for i in range(241)]
def shot(name):
 s.render.filepath=str(Path(name+'.png').absolute()); b.ops.render.render(write_still=True)
s.camera=o['Ring view'];s.cycles.samples=14;s.cycles.use_denoising=False;s.render.resolution_percentage=48;s.render.film_transparent=True;s.render.image_settings.color_mode='RGBA'
shot('control')
k.location=k['release_loc_local_xyz'];b.context.view_layer.update()
pre=trial()
S=strut.data;original=[v.co.copy() for v in S.vertices]
for v in S.vertices:
 if v.co.z>0:v.co.z-=.065
S.update();b.context.view_layer.update()
post=trial()
k.location=k['rest_loc_local_xyz'];b.context.view_layer.update()
mesh=bmesh.new();mesh.from_mesh(S);closed=all(e.is_manifold for e in mesh.edges);mesh.free()
same=all(o[n].matrix_world==m for n,m in M.items())
cap_count=sum(q.z>0 for q in original)
assert closed and same and cap_count and not any(z[1] for z in post) and any(z[1] for z in pre)
report=dict(control_hits=sum(bool(j[1]) for j in pre),control_last_mm=max(j[0] for j in pre if j[1]),candidate_hits=sum(bool(j[1]) for j in post),checked_count=len(post),moved_vertices=cap_count,other_end_preserved=all(v.co==q for v,q in zip(S.vertices,original) if q.z<0),fixed=len(fixed),moving=len(moving),fixed_transforms=len(M),closed=closed)
Path('accept.json').write_text(json.dumps(report,indent=2)+'\n');print(report,flush=True)
b.ops.wm.save_as_mainfile(filepath=str(Path('pathfinder-strut-relief.blend').absolute()),compress=True)
shot('neutral')
for q in [arc]:q.location+=q.parent.matrix_world.inverted().to_3x3()@(D*.06) if q.parent else D*.06
k.location=k['release_loc_local_xyz'];b.context.view_layer.update()
shot('released')
