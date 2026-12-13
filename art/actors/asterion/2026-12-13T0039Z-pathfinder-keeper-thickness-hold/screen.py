import bpy as b, json, math
from mathutils import Vector, Quaternion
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


# Screen a thinner moving keeper as an independent direct-stroke variant.
mn,mx=map(Vector,limits(v)); center=(mn+mx)*.5
lo,hi=map(Vector,limits(v+[x+d for x in v])); lo-=Vector((.35,)*3);hi+=Vector((.35,)*3)
fixed=[]
for o in s.objects:
 if o.type!='MESH' or o.hide_render or o in moving:continue
 vv,ff=geo(o)
 if not vv:continue
 l,h=limits(vv)
 if all(l[i]<=hi[i] and lo[i]<=h[i] for i in range(3)):fixed.append((o.name,BVHTree.FromPolygons(vv,ff,all_triangles=True)))
def score(mesh):
 hits={}
 for j in range(241):
  off=d*(j/240)
  T=BVHTree.FromPolygons([p+off for p in mesh],f,all_triangles=True)
  for name,B in fixed:
   if T.overlap(B):hits.setdefault(name,[]).append(j)
 return {k:[len(indices),indices[0],indices[-1]] for k,indices in hits.items()}
base=score(v)
assert base['Closed ivory ring segment'][0]==121 and base['Front pale marbled rim rail'][0]==202
trials=[]
for a in [0,2]:
 for fac in [.9,.7,.5,.33]:
  for anchor in [mn[a],center[a],mx[a]]:
   vv=[q.copy() for q in v]
   for q in vv:q[a]=anchor+(q[a]-anchor)*fac
   c=score(vv)
   trials.append(dict(axis=a,factor=fac,anchor=anchor,contacts=c,nonmate=sum(z[0] for k,z in c.items() if k!='Independent carrier strut')))
best=min(trials,key=lambda q:(q['nonmate'],-q['factor']))
out=dict(trials=trials,base=base,best=best,path_clean=sum(not r['nonmate'] for r in trials),bounds=list(zip(mn,mx)))
Path('results.json').write_text(json.dumps(out,indent=2)+'\n')
print('RESULT',out['best'],out['path_clean'],out['bounds'])

