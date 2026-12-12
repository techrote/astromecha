import bpy as b,json,math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene; M=b.data.objects;s.frame_set(1)
pivot=M['Service_Keeper_RingArc01'];pivot.location=pivot['release_loc_local_xyz'];b.context.view_layer.update()
arc=M['Detach_RingArc_01']; movable=[o for o in arc.children_recursive if o.type=='MESH' and not o.hide_render]
fixed=[o for o in s.objects if o.type=='MESH' and o not in movable and not o.hide_render]
d=b.context.evaluated_depsgraph_get()
def cache(o):
 e=o.evaluated_get(d);m=e.to_mesh(); a=[e.matrix_world@v.co for v in m.vertices];p=[tuple(f.vertices) for f in m.polygons];e.to_mesh_clear();return a,p
def bv(m,v=Vector()):
 a,p=m;return BVHTree.FromPolygons([q+v for q in a],p)
P=[(o.name,cache(o)) for o in movable]; F=[(o.name,bv(cache(o))) for o in fixed]
runs=[]
for deg in [45,0,15,30,60,75,90]:
 for y in [0,0.4,-0.4]:
  w=math.radians(deg);D=Vector((math.cos(w),y,math.sin(w))).normalized()
  bad=[]
  for i in range(23):
   h=set()
   for name,m in P:
    B=bv(m,D*.005*i)
    for n,q in F:
     if B.overlap(q):h.add(n)
   if h:bad.append([5*i,sorted(h)])
  runs.append(dict(angle=deg,y_bias=y,last=max((k for k,_ in bad),default=-1),blocked=len(bad),hits=bad))
best=min(runs,key=lambda x:(x['last'],x['blocked']));print('best',best,'baseline',runs[0])
Path('directions.json').write_text(json.dumps(dict(baseline=runs[0],best=best,all=runs),indent=2)+'\n')
