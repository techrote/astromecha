import bpy as b, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
s=b.context.scene;s.frame_set(1)
k=b.data.objects['Service_Keeper_RingArc01']; r=Vector(k['rest_loc_local_xyz']);e=Vector(k['release_loc_local_xyz']);k.location=r;b.context.view_layer.update()
d=k.parent.matrix_world.to_3x3()@(e-r) if k.parent else e-r
n=d.normalized();axis=n.cross(Vector((0,0,1))).normalized();other=n.cross(axis).normalized()
dg=b.context.evaluated_depsgraph_get()
moving=[o for o in [k,*k.children_recursive] if o.type=='MESH' and not o.hide_render];assert len(moving)==1
def geo(o):
 ev=o.evaluated_get(dg);m=ev.to_mesh();m.calc_loop_triangles()
 vs=[ev.matrix_world@v.co for v in m.vertices];fs=[tuple(t.vertices) for t in m.loop_triangles];ev.to_mesh_clear();return vs,fs
v,f=geo(moving[0])
def limits(v):return ([min(x[i] for x in v) for i in range(3)],[max(x[i] for x in v) for i in range(3)])
lo,hi=limits(v+[x+d for x in v]);bounds=(Vector(lo)-Vector((.12,)*3),Vector(hi)+Vector((.12,)*3))
fixed=[]
pool=[o for o in s.objects if o.type=='MESH' and not o.hide_render and o not in moving]
for o in pool:
 vv,ff=geo(o)
 if not vv:continue
 l,h=limits(vv)
 if all(l[i]<=bounds[1][i] and bounds[0][i]<=h[i] for i in range(3)):fixed.append((o.name,BVHTree.FromPolygons(vv,ff,all_triangles=True)))
def score(knots):
 hit={}
 for i in range(241):
  p=min(i*len(knots)/240, len(knots)-1e-7);j=int(p)
  x=(Vector() if j==0 else knots[j-1]).lerp(knots[j],p-j) if i<240 else knots[-1]
  tree=BVHTree.FromPolygons([a+x for a in v],f,all_triangles=True)
  for name,B in fixed:
   if tree.overlap(B):hit.setdefault(name,[]).append(i)
 return {name:[len(steps),min(steps),max(steps),sum(0<i<240 for i in steps)] for name,steps in hit.items()}
baseline=score([d]);assert baseline['Closed ivory ring segment'][0]==121 and baseline['Front pale marbled rim rail'][0]==202
trials=[]
for lift in (.02,.04,.08,.12):
 for i in range(8):
  q=lift*(axis*math.cos(i*math.pi/4)+other*math.sin(i*math.pi/4))
  o=score([q,d+q,d])
  trials.append(dict(offset_mm=1000*lift,direction=i,contacts=o,nonmate_contact_samples=sum(v[0] for k,v in o.items() if k!='Independent carrier strut')))
best=min(trials,key=lambda x:x['nonmate_contact_samples'])
out=dict(pose_samples=241,fixed_pool=len(pool),broadphase_objects=[x[0] for x in fixed],comparison='sample count per named mesh, uniform parameter per segment, not path length or continuous safety',baseline=baseline,best=best,trials=trials)
Path('screen.json').write_text(json.dumps(out,indent=2)+'\n');print('HANDOFF',json.dumps({k:v for k,v in out.items() if k!='trials'}))
