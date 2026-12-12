import bpy as b,itertools,json
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.gltf(filepath=str(Path('covenant.glb').absolute()))
s=b.context.scene;M=b.data.objects
joints=['Grab_L','Grab_R','Manipulator_wrist']
acts={n:next(a for a in b.data.actions if a.name.startswith('operate_'+n+'_')) for n in joints}
for e in M:
 if e.animation_data:e.animation_data_clear()
def pose(t):
 for n,f in zip(joints,t):
  a=acts[n];t=a.frame_range[0]+f*(a.frame_range[1]-a.frame_range[0])
  o=M[n];o.rotation_mode='QUATERNION';o.rotation_quaternion=Quaternion([next(c for c in a.fcurves if c.array_index==i).evaluate(t) for i in range(4)]).normalized()
 b.context.view_layer.update()
def tree(name):
 e=M[name].evaluated_get(b.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();p=[e.matrix_world@v.co for v in m.vertices];T=BVHTree.FromPolygons(p,[tuple(f.vertices) for f in m.loop_triangles],all_triangles=True);e.to_mesh_clear();return p,T
N=['Closed chitin grab member','Closed chitin grab member.001','Service tool lower link','Service tool upper link']
from mathutils import Vector
dirs=[Vector(v).normalized() for v in [(1,.123,.319),(.137,1,-.224),(.317,.213,1)]]
def inside(T,q):
 def one(d):
  n=0;v=q.copy()
  for i in range(384):
   h,_,_,_=T.ray_cast(v,d)
   if h is None:return n%2==1
   n+=1;v=h+d*.000001
  raise ValueError("unexpected ray limit")
 return sum(one(d) for d in dirs)>=2
def nearest(ts,p):
 return sorted((T.find_nearest(p)[3],n,inside(T,p)) for n,T in ts)
def center(pts):
 return sum(pts,Vector())/len(pts)
# Each tested center is in open space; derive a wrist-local anchor from the neutral center.
pose((0,0,0))
mount=M['Manipulator_wrist']
neutral=sum((center(tree(n)[0]) for n in N[:2]),Vector())/2
loc=mount.matrix_world.inverted()@neutral
offsets=[(0,0,0)]+[tuple(s*d if i==axis else 0 for i in range(3)) for d in (.003,.006,.009) for axis in range(3) for s in (-1,1)]
sums=[{'offset_m':off,'min_surface_mm':1e9,'fail_30':0,'fail_36':0,'worst_phase':None,'closest_mesh':None} for off in offsets]
extra=[ob for ob in s.objects if ob.type=='MESH' and ob.name not in N]
assert inside(tree(N[0])[1],center(tree(N[0])[0]))
cases=0
for w in (0,.5,1):
 for l,r in itertools.product([i/12 for i in range(13)],repeat=2):
  pose((l,r,w));cases+=1
  Ts=[(n,tree(n)[1]) for n in N]
  q=mount.matrix_world@loc
  for ob in extra:
   corners=[ob.matrix_world@Vector(c) for c in ob.bound_box]
   lows=[min(c[j] for c in corners) for j in range(3)]
   highs=[max(c[j] for c in corners) for j in range(3)]
   ad=sum(max(lows[j]-q[j],q[j]-highs[j],0)**2 for j in range(3))
   if ad<=.06**2:Ts.append((ob.name,tree(ob.name)[1]))
  for row,off in zip(sums,offsets):
   p=mount.matrix_world@(loc+Vector(off))
   d,n=min((T.find_nearest(p)[3],n) for n,T in Ts)
   if any(inside(T,p) for n,T in Ts):d=0
   if 1000*d<row['min_surface_mm']:row.update(min_surface_mm=1000*d,worst_phase=[l,r,w],closest_mesh=n)
   row['fail_30']+=d<=.03
   row['fail_36']+=d<=.036
metrics=dict(wrist_local_m=list(loc),poses=cases,other_meshes=len(extra),results=sums)
Path('offsets.json').write_text(json.dumps(metrics,indent=2)+'\n')
print(json.dumps(metrics,indent=2),flush=True)
