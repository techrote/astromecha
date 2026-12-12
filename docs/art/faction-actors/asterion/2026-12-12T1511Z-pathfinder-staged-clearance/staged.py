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
for pre in [0,-.01,-.02,.01,.02]:
 for bias in [0,-.4,.4]:
  D=Vector((math.sqrt(.5),bias,math.sqrt(.5))).normalized()
  prep=[test(Vector((0,pre*(k/4),0))) for k in range(5)] if pre else []
  hits={};samples={}
  for i in range(111):
   pos=Vector((0,pre,0))+D*(i*.001)
   for n in test(pos):hits[n]=i;samples[n]=samples.get(n,0)+1
  runs.append(dict(pre_mm=round(pre*1000),y_bias=bias,pre_overlap_positions=sum(bool(x) for x in prep),pre_obstacles=sorted(set().union(*prep)),last_hit_mm=hits,blocked_counts=samples))
Path('checks.json').write_text(json.dumps(dict(tested_movable=len(P),tested_fixed=len(F),runs=runs),indent=2)+'\n')
