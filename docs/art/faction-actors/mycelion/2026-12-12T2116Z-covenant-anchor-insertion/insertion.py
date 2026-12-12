import bpy as b,itertools,json
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
from pathlib import Path
b.ops.wm.read_factory_settings(use_empty=True)
b.ops.import_scene.gltf(filepath=str(Path('covenant-socket.glb').absolute()))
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
assert (M['Covenant_Grab_Anchor'].location-loc).length<1e-6
import hashlib
raw=Path('covenant-socket.glb').read_bytes()
assert hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()=="d6980a49f53b1d4aeca32dc2403432607fc4b8cf"
marker=M['Covenant_Grab_Anchor']
r0=.030
phases=[0,.25,.5,.75,1]
axes={'front':[0,1,0],'rear':[0,-1,0],'upper':[0,0,1],'lower':[0,0,-1]}
steps=[.004*k for k in range(31)]
sums={n:{'worst_clearance_mm':1e9,'poses_hit30':0,'poses_certified':0,'poses_hit36':0,'poses_hit40':0,'worst':None} for n in axes}
extra=[ob for ob in s.objects if ob.type=='MESH' and ob.name not in N]
assert inside(tree(N[0])[1],center(tree(N[0])[0]))
witnesses=0
for w in (0,.5,1):
 for l,r in itertools.product(phases,repeat=2):
  pose((l,r,w));base=marker.matrix_world.translation.copy()
  Ts=[(n,tree(n)[1]) for n in N]
  for ob in extra:
   cs=[ob.matrix_world@Vector(c) for c in ob.bound_box]
   low=[min(c[j] for c in cs) for j in range(3)]; high=[max(c[j] for c in cs) for j in range(3)]
   ad=sum(max(low[j]-base[j],base[j]-high[j],0)**2 for j in range(3))
   if ad<.18**2:Ts.append((ob.name,tree(ob.name)[1]))
  for name,axis in axes.items():
   D=mount.matrix_world.to_3x3()@Vector(axis)
   assert abs(D.length-1)<1e-6
   worst=(1e9,None,None)
   for along in steps:
    p=base+D*along
    d,n=min((T.find_nearest(p)[3],n) for n,T in Ts)
    if any(inside(T,p) for n,T in Ts):d=0
    witnesses+=1
    if d<worst[0]:worst=(d,n,along)
   info=sums[name];d,n,along=worst
   info['poses_hit30']+=d<=r0; info['poses_hit36']+=d<=.036; info['poses_hit40']+=d<=.040
   # At frozen pose, the distance function cannot decrease faster than the distance moved.
   info['poses_certified']+=d-r0>.002001
   if d*1000<info['worst_clearance_mm']:info.update(worst_clearance_mm=d*1000,worst=dict(phases=[l,r,w],mesh=n,offset_mm=along*1000))
assert all(x['poses_hit40'] for x in sums.values())
result=dict(poses=75,step_mm=4,sampled_travel_mm=120,witnesses=witnesses,radius_mm=30,nearest=sums)
Path('insertion.json').write_text(json.dumps(result,indent=2)+'\n');print(result)

