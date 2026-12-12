import bpy as b,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene;M=b.data.objects
s.frame_set(1)
pivot=M['Service_Keeper_RingArc01'];pivot.location=pivot['release_loc_local_xyz'];b.context.view_layer.update()
arc=M['Detach_RingArc_01'];P=[o for o in arc.children_recursive if o.type=='MESH' and not o.hide_render]
fixed=[o for o in s.objects if o.type=='MESH' and o not in P and not o.hide_render]
def B(o,d=Vector()):
 dep=b.context.evaluated_depsgraph_get();e=o.evaluated_get(dep);m=e.to_mesh()
 q=BVHTree.FromPolygons([e.matrix_world@v.co+d for v in m.vertices],[tuple(f.vertices) for f in m.polygons]);e.to_mesh_clear();return q
F=[(o.name,B(o)) for o in fixed]; D=Vector((1,0,1)).normalized()
C={}
for i in range(23):
 for p in P:
  T=B(p,D*.005*i)
  for n,q in F:
   if T.overlap(q):C.setdefault(n,[]).append((i,p.name))
out={n:{'min_advance_mm':5*min(i for i,p in hit),'last_advance_mm':5*max(i for i,p in hit),'arc_meshes':sorted(set(p for i,p in hit))} for n,hit in C.items()}
assert out and all(v['last_advance_mm']<100 for v in out.values()) and 'Carrier machined stop' not in out
print(out);Path('review.json').write_text(json.dumps(out,indent=2)+'\n')
