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
for y in [0,-.4]:
 D=Vector((math.sqrt(.5),y,math.sqrt(.5))).normalized()
 last={}; cnt={}; lower={}; upper={}
 for i in range(111):
  for nm,m in P:
   B=bv(m,D*.001*i)
   for n,q in F:
    contact=B.overlap(q)
    if contact:
     last[n]=i
     cnt[n]=cnt.get(n,0)+len(contact)
     vlo=min(m[0][v].y+D.y*.001*i for fi,_ in contact for v in m[1][fi])
     vhi=max(m[0][v].y+D.y*.001*i for fi,_ in contact for v in m[1][fi])
     lower[n]=min(lower.get(n,1e9),vlo);upper[n]=max(upper.get(n,-1e9),vhi)
 runs.append(dict(relative_y=y,obstacles={n:dict(last_mm=last[n],triangle_candidates=cnt[n],moving_polygon_y=[lower[n],upper[n]]) for n in last}))
Path('fine.json').write_text(json.dumps(dict(placements_per_direction=111,step_mm=1,runs=runs),indent=2)+'\n')
