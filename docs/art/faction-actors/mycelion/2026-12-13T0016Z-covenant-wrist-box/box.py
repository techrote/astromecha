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

axes={'front':[0,1,0],'rear':[0,-1,0],'upper':[0,0,1],'lower':[0,0,-1]}
phases=(0,.25,.5,.75,1)
shapes={'compact':(.014,.030,.018),'broad':(.027,.030,.020),'oversize':(.045,.046,.045)}
cidx=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
faces=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
tot={k:{name:dict(contact_paths=0,contact_samples=0,first=None) for name in axes} for k in shapes}
pose_count=0;probe_count=0
extras=[ob.name for ob in s.objects if ob.type=='MESH' and ob.name not in N]
for w in (0,.5,1):
 for l,r in itertools.product(phases,repeat=2):
  pose((l,r,w));base=marker.matrix_world.translation.copy();pose_count+=1
  orient=mount.matrix_world.to_quaternion()
  inv=orient.inverted()
  objects=[]
  for tag in N+extras:
   ob=M[tag]
   corners=[ob.matrix_world@Vector(x) for x in ob.bound_box]
   lo=Vector([min(x[i] for x in corners) for i in range(3)]);hi=Vector([max(x[i] for x in corners) for i in range(3)])
   if sum(max(lo[i]-base[i],base[i]-hi[i],0)**2 for i in range(3))>.21**2:continue
   verts,T=tree(tag)
   if verts:objects.append((tag,T,verts[0],lo,hi))
  for name,axis in axes.items():
   for kind,half in shapes.items():
    path=False; out=tot[kind][name]
    local=[Vector([a*b for a,b in zip(c,half)]) for c in cidx]
    rotated=[orient@j for j in local]
    for off in reversed(range(31)):
     p=base+(orient@Vector(axis))*(.004*off)
     q=[p+x for x in rotated]
     lo=[min(x[i] for x in q) for i in range(3)];hi=[max(x[i] for x in q) for i in range(3)]
     box=BVHTree.FromPolygons(q,faces,all_triangles=True)
     probe_count+=1
     for tag,T,v,L,H in objects:
      if any(lo[i]>H[i] or hi[i]<L[i] for i in range(3)):continue
      localpt=inv@(v-p)
      if box.overlap(T) or all(abs(localpt[i])<half[i] for i in range(3)) or inside(T,q[0]):
       out['contact_samples']+=1
       if out['first'] is None:out['first']=dict(pose=[l,r,w],offset_mm=off*4,mesh=tag)
       path=True;break
    out['contact_paths']+=int(path)
assert any(x['contact_paths'] for x in tot['oversize'].values())
ans=dict(poses=pose_count,step_mm=4,traverse_mm=120,samples=probe_count,half_extents_mm={k:[int(i*1000) for i in v] for k,v in shapes.items()},paths=tot)
Path('box.json').write_text(json.dumps(ans,indent=2)+'\n')
print('RESULT',ans)
