import bpy as b,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene; M=b.data.objects;s.frame_set(1)
pivot=M['Service_Keeper_RingArc01'];pivot.location=pivot['release_loc_local_xyz'];b.context.view_layer.update()
arc=M['Detach_RingArc_01']; movable=[o for o in arc.children_recursive if o.type=='MESH' and not o.hide_render]
fixed=[o for o in s.objects if o.type=='MESH' and o not in movable and not o.hide_render]
dg=b.context.evaluated_depsgraph_get()
def cache(o):
 e=o.evaluated_get(dg);m=e.to_mesh();a=[e.matrix_world@v.co for v in m.vertices];p=[tuple(f.vertices) for f in m.polygons];e.to_mesh_clear();return a,p
def bv(m,v=Vector()):
 a,p=m;return BVHTree.FromPolygons([q+v for q in a],p)
P=[cache(o) for o in movable];F=[(o.name,bv(cache(o))) for o in fixed]
def test(v):
 hit=set()
 for m in P:
  A=bv(m,v)
  for n,B in F:
   if A.overlap(B): hit.add(n)
 return hit

runs=[]
for lift in [0,.004,.008,.012,.016,.020,-.004,-.008,-.012,-.016,-.020]:
 start=Vector((0,0,lift))
 prep=[test(start*k/max(1,round(abs(lift)*1000))) for k in range(round(abs(lift)*1000)+1)] if lift else [test(Vector())]
 hits={}
 for i in range(111):
  for n in test(start+Vector((math.sqrt(.5),0,math.sqrt(.5)))*(i*.001)):
   hits[n]=i
 runs.append(dict(lift_mm=round(lift*1000),prep_overlaps=sum(bool(x) for x in prep),prep_obstacles=sorted(set().union(*prep)),last_hit_mm=hits))
Path('lift.json').write_text(json.dumps(dict(tested_movable=len(P),tested_fixed=len(F),runs=runs),indent=2)+'\n')
