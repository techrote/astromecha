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
params=[]
cases=[]
extra=[o for o in s.objects if o.type=='MESH' and o.name not in N]
for w in (0,.5,1):
 for l,r in itertools.product([i/8 for i in range(9)],repeat=2):
  pose((l,r,w))
  a=[tree(n) for n in N]
  mid=(center(a[0][0])+center(a[1][0]))/2
  fixed=mount.matrix_world@loc
  T=[(n,v[1]) for n,v in zip(N,a)]
  stat={}
  for k,p in [('track_midpoint',mid),('wrist_fixed',fixed)]:
   other=[]
   for ob in extra:
    corners=[ob.matrix_world@Vector(c) for c in ob.bound_box]
    lows=[min(c[j] for c in corners) for j in range(3)]
    highs=[max(c[j] for c in corners) for j in range(3)]
    ad=sum(max(lows[j]-p[j],p[j]-highs[j],0)**2 for j in range(3))
    if ad<=.05001**2:other.append((ob.name,tree(ob.name)[1]))
   result=nearest(T+other,p);d,n,z=result[0]
   stat[k]=dict(additional_meshes_in_proxy_aabb=[n for n,v in other],nearest_visual_surface=d,containing=[n for d,n,g in result if g],limiting_mesh=n,clear_for_radii=[v for v in [.018,.024,.03,.036,.042,.05] if d>v and not any(a[2] for a in result)],point=list(p))
  cases.append({'phase':[l,r,w],'modes':stat})
pose((0,0,0));pts,T=tree(N[0]);c=center(pts); control=inside(T,c)
assert control, 'positive ray test has to detect known jaw interior'
metrics={'wrist_point_local':list(loc),'posed_samples':len(cases),'mesh_subset':N,'additional_meshes_considered_via_aabb':len(extra),'additional_pose_queries':sum(len(t['additional_meshes_in_proxy_aabb']) for p in cases for t in p['modes'].values()),'control_jaw_center_inside':control,'bounds':{k:min(x['modes'][k]['nearest_visual_surface'] for x in cases) for k in cases[0]['modes']},'radii_pass_counts':{k:{str(v):sum(v in x['modes'][k]['clear_for_radii'] for x in cases) for v in [.018,.024,.03,.036,.042,.05]} for k in cases[0]['modes']}}
Path('radii.json').write_text(json.dumps({'summary':metrics,'poses':cases},separators=(',',':'))+'\n');print(json.dumps(metrics))
