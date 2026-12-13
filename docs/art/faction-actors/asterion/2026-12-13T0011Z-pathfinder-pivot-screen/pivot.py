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

# Test numerical surrogate pivots at the two ends of the keeper's longest world axis.
# They are not claimed to be designed hinge locations.
mn,mx=map(Vector,limits(v)); c=(mn+mx)*.5
i=max(range(3),key=lambda i:mx[i]-mn[i]); endpoints=[c.copy(),c.copy()]
endpoints[0][i]=mn[i]; endpoints[1][i]=mx[i]
lo,hi=map(Vector,limits(v+[x+d for x in v]))
lo-=Vector((.60,)*3); hi+=Vector((.60,)*3)
fixed=[]
for o in s.objects:
 if o.type!='MESH' or o.hide_render or o in moving:continue
 vv,ff=geo(o)
 if not vv:continue
 l,h=limits(vv)
 if all(l[i]<=hi[i] and lo[i]<=h[i] for i in range(3)):fixed.append((o.name,BVHTree.FromPolygons(vv,ff,all_triangles=True)))
def score(pivot, ax, rad, straight=False):
 hits={}
 for j in range(241):
  t=j/240
  if straight:q=Quaternion(ax,0);x=t*d
  elif t<.25:q=Quaternion(ax,4*t*rad);x=Vector()
  elif t<.75:q=Quaternion(ax,rad);x=(t-.25)*2*d
  else:q=Quaternion(ax,(1-t)*4*rad);x=d
  vv=[pivot+q@(a-pivot)+x for a in v]
  assert all(lo[i]<=a[i]<=hi[i] for i in range(3) for a in vv)
  B=BVHTree.FromPolygons(vv,f,all_triangles=True)
  for name,F in fixed:
   if B.overlap(F):hits.setdefault(name,[]).append(j)
 return {k:[len(s),s[0],s[-1],sum(0<j<240 for j in s)] for k,s in hits.items()}
baseline=score(c,axis,0,True)
assert baseline['Closed ivory ring segment'][0]==121 and baseline['Front pale marbled rim rail'][0]==202
trials=[]
for j,p in enumerate(endpoints):
 for k,ax in enumerate([axis,other,n]):
  for angle in [-30,-15,-7.5,7.5,15,30]:
   h=score(p,ax,math.radians(angle))
   trials.append(dict(endpoint=j,axis=k,deg=angle,contacts=h,nonmate_interior=sum(q[3] for k,q in h.items() if k!='Independent carrier strut')))
out=dict(pose_samples=241,endpoints=[list(p) for p in endpoints],projected_world_axes=[list(p) for p in [axis,other,n]],candidates=len(fixed),baseline=baseline,clean=sum(not t['nonmate_interior'] for t in trials),best=min(trials,key=lambda t:t['nonmate_interior']),trials=trials)
Path('pivot.json').write_text(json.dumps(out,indent=2)+'\n')
print('RESULT',json.dumps({k:v for k,v in out.items() if k!='trials'}))

