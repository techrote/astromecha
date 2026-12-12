import bpy as b,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene;M=b.data.objects;s.frame_set(1)
keeper=M['Service_Keeper_RingArc01'];arc=M['Detach_RingArc_01']
mov=[o for o in arc.children_recursive if o.type=='MESH' and not o.hide_render]
km=[o for o in keeper.children_recursive if o.type=='MESH' and not o.hide_render]
rest,release=(Vector(keeper[k]) for k in ('rest_loc_local_xyz','release_loc_local_xyz'))
fixed=[q for q in s.objects if q.type=='MESH' and not q.hide_render and q not in km and q not in mov]
D=Vector((math.sqrt(.5),0,math.sqrt(.5)))
dg=b.context.evaluated_depsgraph_get()
def cached(o,v=Vector()):
 e=o.evaluated_get(dg);me=e.to_mesh();me.calc_loop_triangles()
 p=[e.matrix_world@q.co+v for q in me.vertices];t=[tuple(q.vertices) for q in me.loop_triangles]
 e.to_mesh_clear()
 return BVHTree.FromPolygons(p,t,all_triangles=True),p,t
def capture(A,B):
 hits=[]
 for an,(av,ap,at) in A:
  for bn,(bv,bp,bt) in B:
   p=av.overlap(bv)
   if not p:continue
   w=[sum((ap[x] for x in at[i]),Vector())/3 for i in sorted(set(k for k,j in p))]
   low=[round(min(a[d] for a in w),5) for d in range(3)]
   hi=[round(max(a[d] for a in w),5) for d in range(3)]
   hits.append(dict(moving=an,fixed=bn,triangle_pairs=len(p),moving_triangle_centroid_world_aabb_m=[low,hi]))
 return hits
F=[(o.name,cached(o)) for o in fixed]
A=[(o.name,cached(o)) for o in mov]
st=[]
for i in range(21):
 k=i/20;keeper.location=rest.lerp(release,k);b.context.view_layer.update()
 K=[(o.name,cached(o)) for o in km]
 st.append(dict(stroke_fraction=k,against_arc=capture(K,A),against_rest_of_actor=capture(K,F)))
K=[(o.name,cached(o)) for o in km]
exit=[]
for i in range(0,61):
 A=[(o.name,cached(o,D*i*.001)) for o in mov]
 h=capture(A,F+K)
 exit.append(dict(axis_mm=i,intersections=h))
first=next((p['axis_mm'] for p in exit if not p['intersections']),None)
Path('contacts.json').write_text(json.dumps(dict(keeper_rest_m=list(rest),keeper_release_m=list(release),fixed=len(F),keeper=len(K),arc_meshes=len(mov),stroke=st,arc_exit_samples=exit,first_sampled_empty_mm=first),separators=(',',':'))+'\n')
print('Keeper versus arc',sum(bool(s['against_arc']) for s in st),'keeper fixed',sum(bool(s['against_rest_of_actor']) for s in st),'first empty',first)
print('Zero',exit[0])
